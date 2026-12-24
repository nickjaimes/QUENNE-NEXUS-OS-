"""Real Ed25519 verification; stage/selection only, no execution."""
import hashlib
import json
from pathlib import Path
import shutil
import sys
import tempfile
import unittest
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from release import Store,ReleaseError,verify_bundle
from test_mesh import openssl

@unittest.skipUnless(shutil.which("openssl"),"OpenSSL required")
class ReleaseTests(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory();self.root=Path(self.temp.name)
        self.key=self.root/"key.pem";self.pub=self.root/"pub.pem"
        openssl("genpkey","-algorithm","ED25519","-out",self.key)
        openssl("pkey","-in",self.key,"-pubout","-out",self.pub)
        self.store=Store(self.root/"store",self.pub)
    def tearDown(self):self.store.close();self.temp.cleanup()
    def bundle(self,ident="v1",path="gen2/fixture.txt"):
        root=self.root/("bundle-"+ident);root.mkdir()
        content=b"test release contents"
        if path=="gen2/fixture.txt":
            f=root/path;f.parent.mkdir();f.write_bytes(content)
        manifest={"release":ident,"files":[{"path":path,"sha256":hashlib.sha256(content).hexdigest(),"size":len(content)}]}
        (root/"manifest.json").write_text(json.dumps(manifest))
        openssl("pkeyutl","-sign","-inkey",self.key,"-rawin","-in",root/"manifest.json","-out",root/"manifest.sig")
        return root
    def test_stage_activate_rollback(self):
        one=self.bundle("v1");two=self.bundle("v2")
        self.assertEqual(self.store.stage(one),"v1")
        self.assertEqual(self.store.stage(two),"v2")
        self.assertEqual(self.store.activate("v1")["active"],"v1")
        self.assertEqual(self.store.activate("v2")["previous"],"v1")
        self.assertEqual(self.store.rollback()["active"],"v1")
    def test_tampered_content(self):
        b=self.bundle();(b/"gen2/fixture.txt").write_text("bad")
        with self.assertRaises(ReleaseError):self.store.stage(b)
    def test_tampered_manifest(self):
        b=self.bundle();(b/"manifest.json").write_text('{"release":"v2","files":[]}')
        with self.assertRaises(ReleaseError):self.store.stage(b)
    def test_signed_path_traversal_rejected(self):
        b=self.bundle(path="gen2/../escape")
        with self.assertRaises(ReleaseError):self.store.stage(b)
    def test_rollback_revalidates(self):
        self.store.stage(self.bundle("v1"));self.store.activate("v1")
        self.store.stage(self.bundle("v2"));self.store.activate("v2")
        (self.root/"store/release-v1/gen2/fixture.txt").write_text("tampered")
        with self.assertRaises(ReleaseError):self.store.rollback()
        self.assertEqual(self.store.state()["active"],"v2")
if __name__=="__main__":unittest.main()
