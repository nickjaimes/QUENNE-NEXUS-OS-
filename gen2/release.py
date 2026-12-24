"""Offline release signature verification and staging pointer, never auto-install or execute."""
import argparse
import fcntl
import hashlib
import json
import os
from pathlib import Path, PurePosixPath
import re
import shutil
import stat
import subprocess
import tempfile

MAX_TOTAL=8*1024**2
class ReleaseError(Exception):pass

def bounded(path,limit):
    try:
        fd=os.open(path,os.O_RDONLY|os.O_NOFOLLOW|os.O_NONBLOCK)
        with os.fdopen(fd,"rb") as f:
            mode=os.fstat(f.fileno()).st_mode
            if not stat.S_ISREG(mode):raise ReleaseError("Not a regular file.")
            data=f.read(limit+1)
    except OSError:raise ReleaseError("Cannot read release input.") from None
    if len(data)>limit:raise ReleaseError("Release input too large.")
    return data

def safe_id(value):
    if not isinstance(value,str) or not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9._-]{0,63}",value):
        raise ReleaseError("Invalid release identifier.")
    return value

def verify_signature(manifest,sig,public_key):
    binary=shutil.which("openssl")
    if not binary:raise ReleaseError("OpenSSL required.")
    with tempfile.TemporaryDirectory() as temp:
        p=Path(temp);(p/"manifest").write_bytes(manifest);(p/"signature").write_bytes(sig)
        # The operator supplies the trusted Ed25519 public key locally.
        try:
            result=subprocess.run([binary,"pkeyutl","-verify","-pubin","-inkey",str(Path(public_key).resolve()),
               "-rawin","-in",str(p/"manifest"),"-sigfile",str(p/"signature")],
               stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL,timeout=5)
        except (OSError,subprocess.TimeoutExpired):raise ReleaseError("Signature verification unavailable.") from None
        if result.returncode!=0:raise ReleaseError("Invalid signature.")

def verify_bundle(bundle,public_key):
    root=Path(bundle)
    manifest=bounded(root/"manifest.json",65536);sig=bounded(root/"manifest.sig",8192)
    verify_signature(manifest,sig,public_key)
    try: data=json.loads(manifest)
    except ValueError:raise ReleaseError("Invalid manifest.") from None
    if not isinstance(data,dict) or set(data)!={"release","files"}:raise ReleaseError("Incorrect manifest fields.")
    release=safe_id(data["release"]);entries=data["files"]
    if not isinstance(entries,list) or not 1<=len(entries)<=64:raise ReleaseError("Incorrect file count.")
    copied={};total=0
    for item in entries:
        if not isinstance(item,dict) or set(item)!={"path","sha256","size"}:raise ReleaseError("Incorrect file entry.")
        path=item["path"];size=item["size"];digest=item["sha256"]
        if not isinstance(path,str) or len(path)>240 or not re.fullmatch(r"gen2/[A-Za-z0-9_.-]+(?:/[A-Za-z0-9_.-]+)*",path):
            raise ReleaseError("Only relative gen2 source paths supported.")
        parts=PurePosixPath(path).parts
        if any(x in (".","..") or x.startswith(".") for x in path.split("/")) or path in copied:
            raise ReleaseError("Unsafe or duplicate release path.")
        if type(size) is not int or not 0<=size<=MAX_TOTAL or not isinstance(digest,str) or not re.fullmatch(r"[0-9a-f]{64}",digest):
            raise ReleaseError("Incorrect file size or checksum.")
        total+=size
        if total>MAX_TOTAL:raise ReleaseError("Release too large.")
        file=root
        for part in parts:
            file=file/part
            if file.is_symlink():raise ReleaseError("Symlink rejected.")
        content=bounded(file,size)
        if len(content)!=size or hashlib.sha256(content).hexdigest()!=digest:
            raise ReleaseError("File checksum or size mismatch.")
        copied[path]=content
    return release,manifest,sig,copied

class Store:
    """Local release staging; activation selects a verified directory, never runs code."""
    def __init__(self,path,key):
        self.root=Path(path).expanduser();self.key=key
        self.root.mkdir(mode=0o700,parents=True,exist_ok=True)
        info=self.root.lstat()
        if not stat.S_ISDIR(info.st_mode) or info.st_uid!=os.getuid() or info.st_mode & 0o077:
            raise ReleaseError("Release store must be a private directory.")
        self.fd=os.open(self.root/"lock",os.O_CREAT|os.O_RDWR|os.O_NOFOLLOW,0o600)
        try:fcntl.flock(self.fd,fcntl.LOCK_EX|fcntl.LOCK_NB)
        except OSError:
            os.close(self.fd);raise ReleaseError("Release store in use.") from None
    def close(self):os.close(self.fd)
    def state(self):
        path=self.root/"selection.json"
        if not path.exists():return {"active":None,"previous":None}
        try:data=json.loads(bounded(path,1024))
        except ValueError:raise ReleaseError("Invalid selection state.") from None
        if not isinstance(data,dict) or set(data)!={"active","previous"}:raise ReleaseError("Invalid selection state.")
        for v in data.values():
            if v is not None:safe_id(v)
        return data
    def stage(self,bundle):
        ident,manifest,sig,files=verify_bundle(bundle,self.key)
        target=self.root/("release-"+ident)
        if target.exists() or target.is_symlink():raise ReleaseError("Release already staged.")
        with tempfile.TemporaryDirectory(dir=self.root) as temp:
            stage=Path(temp)/"stage";stage.mkdir(mode=0o700)
            (stage/"manifest.json").write_bytes(manifest);(stage/"manifest.sig").write_bytes(sig)
            for path,content in files.items():
                p=stage/path;p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(content)
            stage.rename(target)
        return ident
    def _verified(self,ident):
        target=self.root/("release-"+safe_id(ident))
        if target.is_symlink() or not target.is_dir():raise ReleaseError("Release not staged.")
        if verify_bundle(target,self.key)[0]!=ident:raise ReleaseError("Release identity mismatch.")
        return target
    def _select(self,active,previous):
        with tempfile.NamedTemporaryFile(dir=self.root,delete=False) as f:
            temp=Path(f.name);f.write(json.dumps({"active":active,"previous":previous}).encode());f.flush();os.fsync(f.fileno())
        try:os.replace(temp,self.root/"selection.json")
        finally:
            if temp.exists():temp.unlink()
        return self.state()
    def activate(self,ident):
        self._verified(ident);state=self.state()
        if state["active"]==ident:return state
        return self._select(ident,state["active"])
    def rollback(self):
        state=self.state()
        if state["previous"] is None:raise ReleaseError("No previous selection.")
        self._verified(state["previous"])
        return self._select(state["previous"],state["active"])

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--store",required=True);p.add_argument("--public-key",required=True)
    sp=p.add_subparsers(dest="command",required=True)
    sp.add_parser("status");sp.add_parser("rollback")
    sp.add_parser("stage").add_argument("bundle");sp.add_parser("activate").add_argument("release")
    a=p.parse_args()
    try:
        store=Store(a.store,a.public_key)
        try:
            if a.command=="stage": result={"staged":store.stage(a.bundle)}
            elif a.command=="activate":result=store.activate(a.release)
            elif a.command=="rollback":result=store.rollback()
            else:result=store.state()
            print(json.dumps(result))
        finally:store.close()
    except (OSError,ReleaseError) as exc:p.error(str(exc))
if __name__=="__main__":main()
