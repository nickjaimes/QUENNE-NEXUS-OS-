import io
import json
import os
import shutil
import stat
import subprocess
import tempfile
import unittest
import zipfile
from pathlib import Path
from distribution import *
from build_demo_package import build_deb

class DistributionTests(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory();self.root=Path(self.temp.name)
        self.art=self.root/"app.deb";self.art.write_bytes(b"reviewed example bytes")
        self.ident=identity("app","1.0.0","123","a"*40)
        self.archive,self.desc=make_bundle(self.ident,[self.art],"app.zip")
    def tearDown(self):self.temp.cleanup()
    def test_deterministic(self):
        self.assertEqual(make_bundle(self.ident,[self.art],"app.zip"),(self.archive,self.desc))
        self.assertEqual(verify_bundle(self.archive,self.desc)["integrity"],"match")
    def test_tampered_bytes(self):
        with self.assertRaises(ValueError):verify_bundle(self.archive[:-1]+b"X",self.desc)
    def test_repository_binding_not_certified(self):
        self.assertEqual(json.loads(self.desc)["sourceBinding"],"operator-asserted")
        self.assertEqual(verify_bundle(self.archive,self.desc)["publisherTrust"],"not-established")
    def test_unsafe_identity(self):
        for args in [("app;id","1.0.0","123","a"*40),("app","latest","123","a"*40),("app","1.0.0","0","a"*40)]:
            with self.assertRaises(ValueError):identity(*args)
        with self.assertRaises(ValueError):identity("app","1.0.0","123","a"*40,fixture=True)
    def test_symlink_rejected(self):
        sym=self.root/"link.deb";sym.symlink_to(self.art)
        with self.assertRaises((ValueError,OSError)):make_bundle(self.ident,[sym],"app.zip")
    def test_case_duplicate_rejected(self):
        other=self.root/"APP.deb";other.write_bytes(b"other")
        with self.assertRaises(ValueError):make_bundle(self.ident,[self.art,other],"app.zip")
    def test_empty_file_rejected(self):
        empty=self.root/"empty.deb";empty.touch()
        with self.assertRaises(ValueError):make_bundle(self.ident,[empty],"app.zip")
    def test_invalid_names(self):
        for n in ["../evil.zip","aux.zip","bad name.zip","name..zip","foo\n.zip"]:
            with self.assertRaises(ValueError):make_bundle(self.ident,[self.art],n)
    def forged(self, name, data):
        buf=io.BytesIO()
        with zipfile.ZipFile(io.BytesIO(self.archive)) as a,zipfile.ZipFile(buf,"w") as b:
            for info in a.infolist():b.writestr(info,a.read(info))
            zip_member(b,name,data)
        raw=buf.getvalue();d=json.loads(self.desc);d.update(size=len(raw),sha256=digest(raw));return raw,canonical(d)
    def test_traversal_even_with_recomputed_outer_digest(self):
        with self.assertRaises(ValueError):verify_bundle(*self.forged("../escape",b"bad"))
    def test_duplicate_members_rejected(self):
        import warnings
        with warnings.catch_warnings():
            warnings.simplefilter("ignore")
            a,d=self.forged("artifacts/app.deb",b"bad")
        with self.assertRaises(ValueError):verify_bundle(a,d)
    def test_duplicate_json_key_rejected(self):
        raw=self.desc.replace(b'"name":"app"',b'"name":"bad","name":"app"')
        with self.assertRaises(ValueError):verify_bundle(self.archive,raw)
    def test_inner_payload_tampered_even_with_recomputed_outer_digest(self):
        buf=io.BytesIO()
        with zipfile.ZipFile(io.BytesIO(self.archive)) as a,zipfile.ZipFile(buf,"w") as b:
            for info in a.infolist():b.writestr(info,b"fake" if info.filename.startswith("artifacts/") else a.read(info))
        raw=buf.getvalue();d=json.loads(self.desc);d.update(size=len(raw),sha256=digest(raw))
        with self.assertRaises(ValueError):verify_bundle(raw,canonical(d))
    def test_exclusive_output(self):
        path=self.root/"out";exclusive(path,b"original")
        with self.assertRaises(FileExistsError):exclusive(path,b"replacement")
        self.assertEqual(path.read_bytes(),b"original")
    @unittest.skipUnless(Path("/usr/bin/openssl").is_file(),"OpenSSL required")
    def test_real_ed25519_signature_and_wrong_pin(self):
        key=self.root/"private.pem";pub=self.root/"public.pem"
        subprocess.run(["/usr/bin/openssl","genpkey","-algorithm","ED25519","-out",str(key)],check=True,capture_output=True)
        subprocess.run(["/usr/bin/openssl","pkey","-in",str(key),"-pubout","-out",str(pub)],check=True,capture_output=True)
        sig=sign_release(self.desc,key);pin=digest(trusted_public_der(pub))
        self.assertEqual(verify_signature(self.desc,sig,pub,pin),"signature-valid-for-pinned-key")
        with self.assertRaises(ValueError):verify_signature(self.desc,sig,pub,"0"*64)
        with self.assertRaises(subprocess.CalledProcessError):verify_signature(self.desc,bytes([sig[0]^1])+sig[1:],pub,pin)
    @unittest.skipUnless(Path("/usr/bin/dpkg-deb").is_file(),"dpkg-deb required")
    def test_actual_demo_deb_reproducible_extracted_probe(self):
        a=self.root/"a.deb";b=self.root/"b.deb"
        r=build_deb(a);self.assertEqual(r["fixtureExecution"],"pass")
        self.assertFalse(r["installed"]);build_deb(b)
        self.assertEqual(a.read_bytes(),b.read_bytes())
if __name__=="__main__":unittest.main()
