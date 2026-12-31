"""Deterministic artifact bundles and independently pinned release verification.

Only explicitly selected regular files are copied. No source builds, archive
extraction, package installation, network transfer or private-key generation.
"""
import argparse
import hashlib
import io
import json
import os
import re
import stat
import subprocess
import tempfile
import zipfile
from pathlib import Path

MANIFEST="quenne-package-manifest-v1"; RELEASE="quenne-package-release-v1"
MAX_ARTIFACT=16*1024*1024; MAX_TOTAL=32*1024*1024; MAX_ARCHIVE=MAX_TOTAL+1024*1024; MAX_JSON=128*1024; MAX_FILES=32
HEX=re.compile(r"[0-9a-f]{64}"); SHA=re.compile(r"[0-9a-f]{40}"); ID=re.compile(r"[1-9][0-9]{0,23}")
SLUG=re.compile(r"[a-z0-9][a-z0-9-]{0,62}"); VERSION=re.compile(r"(?:0|[1-9][0-9]{0,8})\.(?:0|[1-9][0-9]{0,8})\.(?:0|[1-9][0-9]{0,8})(?:-[a-zA-Z0-9][a-zA-Z0-9.-]{0,31})?")
FILENAME=re.compile(r"[a-zA-Z0-9][a-zA-Z0-9._-]{0,127}")
ED25519_PREFIX=bytes.fromhex("302a300506032b6570032100")
def digest(data):return hashlib.sha256(data).hexdigest()
def canonical(obj):return (json.dumps(obj,sort_keys=True,separators=(",",":"),ensure_ascii=True)+"\n").encode("ascii")
def decode(data):
    if len(data)>MAX_JSON:raise ValueError("Metadata exceeds limit")
    def unique(pairs):
        result={}
        for k,v in pairs:
            if k in result:raise ValueError("Duplicate JSON key")
            result[k]=v
        return result
    return json.loads(data,object_pairs_hook=unique)
def read_regular(path,limit):
    fd=os.open(path,os.O_RDONLY|os.O_NOFOLLOW|os.O_NONBLOCK)
    with os.fdopen(fd,"rb") as f:
        info=os.fstat(f.fileno())
        if not stat.S_ISREG(info.st_mode) or info.st_size>limit:raise ValueError("Expected bounded regular file")
        data=f.read(limit+1)
        if len(data)>limit or len(data)!=info.st_size:raise ValueError("File changed or exceeded limit")
        return data
def string_match(value,pattern):return isinstance(value,str) and pattern.fullmatch(value) is not None
def filename(n):return string_match(n,FILENAME) and ".." not in n and not n.endswith(".") and n.split(".")[0].upper() not in {"CON","PRN","AUX","NUL",*[f"COM{i}" for i in range(1,10)],*[f"LPT{i}" for i in range(1,10)]}
def identity(name,version,repo_id=None,commit=None,fixture=False):
    if not string_match(name,SLUG) or not string_match(version,VERSION):raise ValueError("Invalid package slug or semantic version")
    if fixture:
        if repo_id is not None or commit is not None:raise ValueError("Fixture cannot assert repository identity")
        return {"name":name,"version":version,"repositoryId":None,"commit":None,"sourceBinding":"development-fixture"}
    if not string_match(repo_id,ID) or not string_match(commit,SHA):raise ValueError("Full repository ID and 40-character commit required")
    return {"name":name,"version":version,"repositoryId":repo_id,"commit":commit,"sourceBinding":"operator-asserted"}
def checked_identity(obj):
    if not isinstance(obj,dict):raise ValueError("Invalid package identity")
    value=identity(obj.get("name"),obj.get("version"),obj.get("repositoryId"),obj.get("commit"),obj.get("sourceBinding")=="development-fixture")
    if any(obj.get(k)!=v for k,v in value.items()):raise ValueError("Invalid source binding")
    return value
def validate_manifest(obj):
    ident=checked_identity(obj)
    if obj.get("schema")!=MANIFEST or set(obj)!=set(ident)|{"schema","artifacts"}:raise ValueError("Invalid manifest schema")
    rows=obj["artifacts"]
    if not isinstance(rows,list) or not 1<=len(rows)<=MAX_FILES:raise ValueError("Invalid artifact list")
    names=set();total=0
    for row in rows:
        if not isinstance(row,dict) or set(row)!={"name","size","sha256"} or not filename(row.get("name")) or row["name"].lower() in names or type(row.get("size")) is not int or not 0<row["size"]<=MAX_ARTIFACT or not string_match(row.get("sha256"),HEX):raise ValueError("Invalid or duplicate artifact")
        names.add(row["name"].lower());total+=row["size"]
    if total>MAX_TOTAL or rows!=sorted(rows,key=lambda r:r["name"]):raise ValueError("Unsorted artifacts or total size exceeds limit")
    return obj
def validate_release(obj):
    ident=checked_identity(obj)
    if obj.get("schema")!=RELEASE or set(obj)!=set(ident)|{"schema","archive","size","sha256","manifestSha256"}:raise ValueError("Invalid release schema")
    if not filename(obj.get("archive")) or not obj["archive"].endswith(".zip") or type(obj.get("size")) is not int or not 0<obj["size"]<=MAX_ARCHIVE or not string_match(obj.get("sha256"),HEX) or not string_match(obj.get("manifestSha256"),HEX):raise ValueError("Invalid release metadata")
    return obj
def zip_member(z,name,data):
    info=zipfile.ZipInfo(name,(1980,1,1,0,0,0));info.create_system=3;info.external_attr=(stat.S_IFREG|0o644)<<16;info.compress_type=zipfile.ZIP_STORED
    z.writestr(info,data)
def make_bundle(ident,artifacts,archive_name):
    ident=checked_identity(ident)
    if not filename(archive_name) or not archive_name.endswith(".zip"):raise ValueError("Safe .zip archive name required")
    if not 1<=len(artifacts)<=MAX_FILES:raise ValueError("Select 1–32 explicit artifact files")
    content={};names=set();total=0
    for path in artifacts:
        path=Path(path);name=path.name
        if not filename(name) or name.lower() in names:raise ValueError("Unsafe or duplicate artifact basename")
        data=read_regular(path,MAX_ARTIFACT)
        total+=len(data)
        if not data or total>MAX_TOTAL:raise ValueError("Empty artifact or total size exceeds limit")
        names.add(name.lower());content[name]=data
    manifest=validate_manifest({"schema":MANIFEST,**ident,"artifacts":[{"name":n,"size":len(content[n]),"sha256":digest(content[n])} for n in sorted(content)]})
    manifest_bytes=canonical(manifest);buf=io.BytesIO()
    with zipfile.ZipFile(buf,"w",compression=zipfile.ZIP_STORED) as z:
        zip_member(z,"manifest.json",manifest_bytes)
        for n in sorted(content):zip_member(z,"artifacts/"+n,content[n])
    archive=buf.getvalue()
    desc=validate_release({"schema":RELEASE,**ident,"archive":archive_name,"size":len(archive),"sha256":digest(archive),"manifestSha256":digest(manifest_bytes)})
    return archive,canonical(desc)
def verify_bundle(archive,descriptor):
    desc=validate_release(decode(descriptor))
    if len(archive)!=desc["size"] or len(archive)>MAX_ARCHIVE or digest(archive)!=desc["sha256"]:raise ValueError("Archive size or SHA-256 mismatch")
    try:
        with zipfile.ZipFile(io.BytesIO(archive)) as z:
            info=z.infolist();names=[i.filename for i in info]
            if len(info)>MAX_FILES+1 or len(set(names))!=len(names) or "manifest.json" not in names:raise ValueError("Unexpected or duplicate ZIP entries")
            for i in info:
                if i.compress_type!=zipfile.ZIP_STORED or i.flag_bits&1 or i.is_dir() or i.create_system!=3 or stat.S_IFMT(i.external_attr>>16)!=stat.S_IFREG or i.file_size>MAX_ARTIFACT or i.compress_size!=i.file_size:raise ValueError("Unsupported ZIP entry")
            mi=z.getinfo("manifest.json")
            if mi.file_size>MAX_JSON:raise ValueError("Manifest too large")
            raw=z.read(mi);manifest=validate_manifest(decode(raw))
            if raw!=canonical(manifest) or digest(raw)!=desc["manifestSha256"] or checked_identity(manifest)!=checked_identity(desc):raise ValueError("Manifest digest, canonical format or identity mismatch")
            expected={"manifest.json",*("artifacts/"+r["name"] for r in manifest["artifacts"])}
            if expected!=set(names):raise ValueError("Unexpected archive member")
            for row in manifest["artifacts"]:
                m=z.getinfo("artifacts/"+row["name"])
                if m.file_size!=row["size"] or digest(z.read(m))!=row["sha256"]:raise ValueError("Artifact digest or size mismatch")
    except (zipfile.BadZipFile,RuntimeError,KeyError) as e:raise ValueError("Invalid package archive") from e
    return {"schema":"quenne-package-verification-v1","name":desc["name"],"version":desc["version"],"sha256":desc["sha256"],"artifacts":len(manifest["artifacts"]),"integrity":"match","publisherTrust":"not-established","installed":False}
def exclusive(path,data):
    with Path(path).open("xb") as f:f.write(data)
def openssl(args):
    return subprocess.run(["/usr/bin/openssl",*args],check=True,capture_output=True,timeout=15).stdout
def trusted_public_der(pub):
    der=openssl(["pkey","-pubin","-in",str(pub),"-outform","DER"])
    if len(der)!=44 or not der.startswith(ED25519_PREFIX):raise ValueError("Ed25519 public key required")
    return der
def sign_release(descriptor,private):
    validate_release(decode(descriptor))
    public=openssl(["pkey","-in",str(private),"-pubout","-outform","DER"])
    if len(public)!=44 or not public.startswith(ED25519_PREFIX):raise ValueError("Ed25519 signing key required")
    # The supplied key is local; never serialize or transmit it.
    with tempfile.TemporaryDirectory() as directory:
        d=Path(directory)/"release.json";d.write_bytes(descriptor)
        sig=openssl(["pkeyutl","-sign","-rawin","-inkey",str(private),"-in",str(d)])
    if len(sig)!=64:raise ValueError("Expected Ed25519 signature")
    return sig
def verify_signature(descriptor,signature,pub,pin):
    validate_release(decode(descriptor))
    if not string_match(pin,HEX) or len(signature)!=64:raise ValueError("Valid independent SHA-256 key pin and Ed25519 signature required")
    der=trusted_public_der(pub)
    if digest(der)!=pin:raise ValueError("Public key does not match independently supplied fingerprint")
    with tempfile.TemporaryDirectory() as directory:
        d=Path(directory)/"release.json";s=Path(directory)/"release.sig";k=Path(directory)/"key.der"
        d.write_bytes(descriptor);s.write_bytes(signature);k.write_bytes(der)
        openssl(["pkeyutl","-verify","-rawin","-pubin","-keyform","DER","-inkey",str(k),"-in",str(d),"-sigfile",str(s)])
    return "signature-valid-for-pinned-key"
def main(argv=None):
    p=argparse.ArgumentParser(description=__doc__);sub=p.add_subparsers(dest="action",required=True)
    b=sub.add_parser("build");b.add_argument("--name",required=True);b.add_argument("--version",required=True);b.add_argument("--repo-id");b.add_argument("--commit");b.add_argument("--fixture",action="store_true");b.add_argument("--output",type=Path,required=True);b.add_argument("artifacts",nargs="+",type=Path)
    for action in ("verify","sign"):
        q=sub.add_parser(action);q.add_argument("archive",type=Path);q.add_argument("descriptor",type=Path)
        if action=="sign":q.add_argument("--private-key",type=Path,required=True);q.add_argument("--output",type=Path,required=True)
        else:q.add_argument("--signature",type=Path);q.add_argument("--public-key",type=Path);q.add_argument("--key-sha256")
    q=sub.add_parser("fingerprint");q.add_argument("public_key",type=Path)
    a=p.parse_args(argv)
    try:
        if a.action=="fingerprint":print(digest(trusted_public_der(a.public_key)));return 0
        if a.action=="build":
            archive,desc=make_bundle(identity(a.name,a.version,a.repo_id,a.commit,a.fixture),a.artifacts,a.output.name)
            descriptor=a.output.with_suffix(".release.json")
            if a.output.exists() or descriptor.exists() or a.output.is_symlink() or descriptor.is_symlink():raise ValueError("Output already exists")
            exclusive(a.output,archive);exclusive(descriptor,desc)
            print(json.dumps({"archive":str(a.output),"descriptor":str(descriptor),"sha256":digest(archive),"installed":False}));return 0
        archive=read_regular(a.archive,MAX_ARCHIVE);desc=read_regular(a.descriptor,MAX_JSON);receipt=verify_bundle(archive,desc)
        if a.action=="sign":exclusive(a.output,sign_release(desc,a.private_key));print("Signature written; distribute public-key fingerprint independently.");return 0
        opts=(a.signature,a.public_key,a.key_sha256)
        if any(opts):
            if not all(opts):raise ValueError("Signature, public key and independently obtained key fingerprint must all be supplied")
            receipt["publisherTrust"]=verify_signature(desc,read_regular(a.signature,64),a.public_key,a.key_sha256)
        print(json.dumps(receipt,indent=2));return 0
    except (ValueError,OSError,TypeError,AttributeError,subprocess.SubprocessError) as e:p.exit(2,"Packaging blocked: "+str(e)+"\n")
if __name__=="__main__":raise SystemExit(main())
