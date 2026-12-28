"""Real mutually authenticated TLS connections, fixture pressure, real CPU subprocess."""
import hashlib
import json
import os
from pathlib import Path
import shutil
import ssl
import subprocess
import sys
import tempfile
import threading
import time
import unittest
import uuid
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from mesh import Mesh,MeshError,NodeServer,tls_context,private_ip
from engine import Engine,PolicyError
from telemetry import Telemetry
import test_alpha

def openssl(*args):
    subprocess.run(["openssl",*map(str,args)],stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL,check=True,timeout=15)

def certificates(root):
    root=Path(root)
    openssl("req","-x509","-newkey","rsa:2048","-nodes","-days","1","-subj","/CN=Nexus test CA",
            "-addext","basicConstraints=critical,CA:TRUE,pathlen:0",
            "-addext","keyUsage=critical,keyCertSign,cRLSign",
            "-addext","subjectKeyIdentifier=hash","-keyout",root/"ca.key","-out",root/"ca.crt")
    pins={}
    for identifier in ("coordinator","node-a","node-b","rogue"):
        openssl("req","-new","-newkey","rsa:2048","-nodes","-subj","/CN="+identifier,
                "-keyout",root/(identifier+".key"),"-out",root/(identifier+".csr"))
        ext=root/(identifier+".ext")
        ext.write_text("basicConstraints=critical,CA:FALSE\nkeyUsage=critical,digitalSignature,keyEncipherment\nsubjectKeyIdentifier=hash\nauthorityKeyIdentifier=keyid,issuer\nsubjectAltName=IP:127.0.0.1\nextendedKeyUsage="+("serverAuth" if identifier.startswith("node") else "clientAuth")+"\n")
        openssl("x509","-req","-in",root/(identifier+".csr"),"-CA",root/"ca.crt","-CAkey",root/"ca.key","-CAcreateserial",
                "-days","1","-extfile",ext,"-out",root/(identifier+".crt"))
        pins[identifier]=hashlib.sha256(ssl.PEM_cert_to_DER_cert((root/(identifier+".crt")).read_text())).hexdigest()
    # Validate both roles with strict X.509 rules, independent of Python defaults.
    for identifier in pins:
        purpose = "sslserver" if identifier.startswith("node") else "sslclient"
        openssl("verify","-x509_strict","-purpose",purpose,"-CAfile",root/"ca.crt",root/(identifier+".crt"))
    return pins

class Pressure:
    def __init__(self,cpu):self.cpu=cpu
    def sample(self):return {"cpu_percent":self.cpu,"memory":{"available_bytes":8*1024**3}}

@unittest.skipUnless(shutil.which("openssl") and sys.platform.startswith("linux"),"OpenSSL and Linux required")
class MeshTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.temp=tempfile.TemporaryDirectory();cls.root=Path(cls.temp.name)
        cls.pins=certificates(cls.root)
        cls.pressure=[Pressure(60),Pressure(20)]
        cls.servers=[];cls.threads=[];cls.entries=[]
        for ident,telemetry in zip(("node-a","node-b"),cls.pressure):
            s=NodeServer("127.0.0.1",0,ident,cls.ctx(ident,True),cls.pins["coordinator"],telemetry)
            t=threading.Thread(target=s.serve_forever,daemon=True);t.start()
            cls.servers.append(s);cls.threads.append(t)
            cls.entries.append({"id":ident,"host":"127.0.0.1","port":s.server_port,"fingerprint":cls.pins[ident]})
    @classmethod
    def ctx(cls,ident,server=False):
        ctx = tls_context(cls.root/"ca.crt",cls.root/(ident+".crt"),cls.root/(ident+".key"),server)
        ctx.verify_flags |= ssl.VERIFY_X509_STRICT
        return ctx
    @classmethod
    def tearDownClass(cls):
        for s,t in zip(cls.servers,cls.threads):s.shutdown();s.server_close();t.join()
        cls.temp.cleanup()
    def setUp(self):
        self.mesh=Mesh(self.entries,self.ctx("coordinator"))
        self.pressure[0].cpu=60;self.pressure[1].cpu=20
    def test_discovery_and_selection(self):
        nodes=self.mesh.discover();self.assertTrue(all(n["online"] for n in nodes))
        plan=self.mesh.plan(1000);self.assertEqual(plan["node"],"node-b");self.assertEqual(plan["milliseconds"],1000)
    def test_wrong_pin(self):
        entry=dict(self.entries[0],fingerprint="0"*64)
        self.assertFalse(Mesh([entry],self.ctx("coordinator")).discover()[0]["online"])
    def test_unenrolled_client_with_valid_ca(self):
        self.assertFalse(Mesh([self.entries[0]],self.ctx("rogue")).discover()[0]["online"])
    def test_node_identity_mismatch(self):
        entry=dict(self.entries[0],id="not-node-a")
        self.assertFalse(Mesh([entry],self.ctx("coordinator")).discover()[0]["online"])
    def test_public_and_duplicate_endpoints_rejected(self):
        with self.assertRaises(MeshError):private_ip("8.8.8.8")
        with self.assertRaises(MeshError):Mesh([self.entries[0],dict(self.entries[0],id="two")],self.ctx("coordinator"))
    def test_approved_real_remote_trial(self):
        e=Engine(Telemetry(),mesh=self.mesh)
        try:
            j=e.plan("mesh_cpu",{"milliseconds":100})["job"]
            with self.assertRaises(PolicyError):e.approve(j["id"],"incorrect")
            self.assertEqual(e.get_job(j["id"])["state"],"PROPOSED")
            e.approve(j["id"],j["digest"])
            result=test_alpha.wait_for(e,j["id"])
            self.assertEqual(result["state"],"COMPLETED")
            self.assertEqual(result["result"]["execution_mode"],"authenticated_remote_report")
            self.assertEqual(result["result"]["node"],"node-b")
            self.assertGreater(result["result"]["iterations"],0)
        finally:e.close()
    def test_replay_expiry_and_unexpected_field(self):
        task={"task_id":str(uuid.uuid4()),"milliseconds":100,"expires_at":int(time.time())+20}
        self.mesh._request("node-b","/v1/trial",task)
        with self.assertRaises(MeshError):self.mesh._request("node-b","/v1/trial",task)
        with self.assertRaises(MeshError):self.mesh._request("node-b","/v1/trial",dict(task,task_id=str(uuid.uuid4()),expires_at=0))
        with self.assertRaises(MeshError):self.mesh._request("node-b","/v1/trial",dict(task,task_id=str(uuid.uuid4()),command="unapproved"))
    def test_pressure_changed_no_other_node(self):
        e=Engine(Telemetry(),mesh=self.mesh)
        try:
            j=e.plan("mesh_cpu",{"milliseconds":1000})["job"]
            self.pressure[1].cpu=90
            e.approve(j["id"],j["digest"])
            result=test_alpha.wait_for(e,j["id"])
            self.assertEqual(result["state"],"FAILED")
            self.assertNotIn("result",result)
        finally:e.close()
    def test_direct_remote_operation_not_allowed(self):
        e=Engine(Telemetry(),mesh=self.mesh)
        try:
            with self.assertRaises(PolicyError):e.propose("mesh_cpu_trial",{"node":"node-a","milliseconds":100})
        finally:e.close()
    def test_mesh_disabled(self):
        e=Engine(Telemetry())
        try:
            with self.assertRaises(PolicyError):e.plan("mesh_cpu",{"milliseconds":100})
        finally:e.close()

if __name__=="__main__":unittest.main()
