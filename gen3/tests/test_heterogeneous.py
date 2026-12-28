"""Mixed batches over real pinned TLS; inference is a fixture, not an actual LLM."""
import json
from pathlib import Path
import shutil
import ssl
import sys
import tempfile
import threading
import unittest
ROOT=Path(__file__).resolve().parents[2]
for path in ("gen3","gen2","gen2/tests"):
    sys.path.insert(0,str(ROOT/path))
from batch import Batch,jobs_checked
from batch_journal import BatchJournal
from mesh import Mesh,NodeServer,tls_context
from test_mesh import certificates

MIB=1024**2
def model_job(strategy="balanced",model="local:1",prompt="private test prompt"):
    return dict(id="model",kind="model_chat",model=model,prompt=prompt,priority=5,strategy=strategy)

class Pressure:
    def __init__(self):self.available=10000*MIB
    def sample(self):return {"cpu_percent":20,"memory":{"total_bytes":16000*MIB,"available_bytes":self.available}}
class Hardware:
    def __init__(self,power,gpu,accel):self.reset(power,gpu,accel)
    def reset(self,power,gpu,accel):
        self.power=power;self.hints={"drm_render":["fixture"]*gpu,"compute_accelerator":["fixture"]*accel}
    def sample(self):return {"package_power_w":self.power,"pci_candidates":[],"kernel_device_candidates":self.hints}
class Adapter:
    allowed=frozenset({"local:1"})
    def __init__(self):self.calls=[]
    def models(self):return ["local:1"]
    def chat(self,model,prompt):self.calls.append((model,prompt));return {"text":"fixture reply","model":model}

@unittest.skipUnless(shutil.which("openssl") and sys.platform.startswith("linux"),"OpenSSL and Linux required")
class MixedTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp=tempfile.TemporaryDirectory();root=Path(cls.tmp.name);pins=certificates(root)
        def ctx(i,server=False):
            c=tls_context(root/"ca.crt",root/(i+".crt"),root/(i+".key"),server)
            c.verify_flags |= ssl.VERIFY_X509_STRICT
            return c
        cls.context=ctx("coordinator");cls.entries=[];cls.data=[]
        for i,p,g,a in (("node-a",8,0,1),("node-b",25,1,0)):
            pressure=Pressure();adapter=Adapter();hw=Hardware(p,g,a)
            server=NodeServer("127.0.0.1",0,i,ctx(i,True),pins["coordinator"],pressure,
                              adapter=adapter,profiles={"local:1":{"estimated_memory_mib":1024,"quality_rank":3}},hardware=hw)
            t=threading.Thread(target=server.serve_forever,daemon=True);t.start()
            cls.data.append((server,t,pressure,adapter,hw))
            cls.entries.append(dict(id=i,host="127.0.0.1",port=server.server_port,fingerprint=pins[i],allow_inference=True))
    @classmethod
    def tearDownClass(cls):
        for server,t,*_ in cls.data:server.shutdown();server.server_close();t.join()
        cls.tmp.cleanup()
    def setUp(self):
        self.mesh=Mesh(self.entries,self.context)
        for (server,_,pressure,adapter,hw),(p,g,a) in zip(self.data,((8,0,1),(25,1,0))):
            pressure.available=10000*MIB;adapter.calls.clear();hw.reset(p,g,a)
            server.profiles={"local:1":{"estimated_memory_mib":1024,"quality_rank":3}}
    def test_mixed_dispatch_and_private_journal(self):
        with tempfile.TemporaryDirectory() as d, BatchJournal(Path(d)/"state") as journal:
            b=Batch(self.mesh,journal=journal)
            p=b.propose([model_job("gpu_hint"),dict(id="cpu",milliseconds=100,priority=2)])
            self.assertEqual([v["node"] for v in p["placements"]],["node-b","node-a"])
            self.assertFalse(p["placements"][0]["accelerator_execution_verified"])
            self.assertFalse(any(a.calls for _,_,_,a,_ in self.data))
            with self.assertRaises(ValueError):b.execute("wrong")
            r=b.execute(p["approval_digest"])
            self.assertEqual([v["state"] for v in r["results"]],["COMPLETED","COMPLETED"])
            self.assertEqual(r["results"][0]["result"]["text"],"fixture reply")
            self.assertGreater(r["results"][1]["result"]["iterations"],0)
            self.assertEqual(self.data[1][3].calls,[("local:1","private test prompt")])
            self.assertNotIn("private test prompt",json.dumps(journal.status()))
            self.assertNotIn("fixture reply",json.dumps(journal.status()))
            self.assertNotIn("local:1",json.dumps(journal.status()))
            with self.assertRaises(ValueError):b.execute(p["approval_digest"])
    def test_placement_strategies(self):
        for strategy,node in (("balanced","node-a"),("energy","node-a"),("gpu_hint","node-b"),("accelerator_hint","node-a")):
            p=Batch(self.mesh).propose([model_job(strategy)])
            self.assertEqual(p["placements"][0]["node"],node)
    def test_no_measured_power_or_hint(self):
        for *_,hw in self.data:hw.power=None;hw.hints=None
        for strategy in ("energy","gpu_hint","accelerator_hint"):
            self.assertFalse(Batch(self.mesh).propose([model_job(strategy)])["placements"])
    def test_exact_model_and_dual_consent(self):
        self.assertFalse(Batch(self.mesh).propose([model_job(model="other:1")])["placements"])
        disabled=Mesh([dict(e,allow_inference=False) for e in self.entries],self.context)
        self.assertFalse(Batch(disabled).propose([model_job()])["placements"])
    def test_profile_change_rejected_without_fallback(self):
        b=Batch(self.mesh);p=b.propose([model_job()])
        self.data[0][0].profiles["local:1"]["quality_rank"]=4
        self.assertEqual(b.execute(p["approval_digest"])["results"][0]["state"],"REJECTED_BEFORE_DISPATCH")
        self.assertFalse(any(a.calls for _,_,_,a,_ in self.data))
    def test_memory_change_rejected(self):
        b=Batch(self.mesh);p=b.propose([model_job()])
        self.data[0][2].available=3000*MIB
        self.assertEqual(b.execute(p["approval_digest"])["results"][0]["state"],"REJECTED_BEFORE_DISPATCH")
        self.assertFalse(any(a.calls for _,_,_,a,_ in self.data))
    def test_hint_disappears_rejected(self):
        b=Batch(self.mesh);p=b.propose([model_job("gpu_hint")])
        self.data[1][4].hints["drm_render"]=[]
        self.assertEqual(b.execute(p["approval_digest"])["results"][0]["state"],"REJECTED_BEFORE_DISPATCH")
        self.assertFalse(any(a.calls for _,_,_,a,_ in self.data))
    def test_consent_change_after_proposal(self):
        b=Batch(self.mesh);p=b.propose([model_job()])
        self.mesh.nodes["node-a"]["allow_inference"]=False
        self.assertEqual(b.execute(p["approval_digest"])["results"][0]["state"],"REJECTED_BEFORE_DISPATCH")
        self.assertFalse(any(a.calls for _,_,_,a,_ in self.data))
    def test_malformed_hardware_hints_fail_closed(self):
        self.data[0][4].hints["compute_accelerator"]=["fixture"]*33
        self.assertFalse(self.mesh.discover()[0]["online"])
        self.assertFalse(Batch(self.mesh).propose([model_job("accelerator_hint")])["placements"])
    def test_schema_validation(self):
        for j in (dict(model_job(),strategy="unknown"),dict(model_job(),prompt=""),dict(model_job(),command="arbitrary")):
            with self.assertRaises(ValueError):jobs_checked([j])
if __name__=="__main__":unittest.main()
