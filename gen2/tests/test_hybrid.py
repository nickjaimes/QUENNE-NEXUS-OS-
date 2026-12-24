"""Beta 2: real TLS transport, mock model inference, hardware fixtures, classical demos."""
import json
from pathlib import Path
import shutil
import sys
import tempfile
import threading
import time
import unittest
import uuid
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from engine import Engine,PolicyError
from hardware import Hardware
from research import quantum,neuromorphic
from mesh import Mesh,MeshError,NodeServer,tls_context
from telemetry import Telemetry
from test_mesh import certificates
import test_alpha

MIB=1024**2
class TestHardware(unittest.TestCase):
    def test_missing_metrics_no_fabrication(self):
        with tempfile.TemporaryDirectory() as temp:
            sample=Hardware(temp).sample()
            self.assertEqual(sample["pci_candidates"],[])
            self.assertIsNone(sample["package_power_w"])
            self.assertFalse(sample["accelerator_execution_verified"])
    def test_pci_and_power_from_fixture(self):
        with tempfile.TemporaryDirectory() as temp:
            root=Path(temp);p=root/"bus/pci/devices/0000:00:01.0";p.mkdir(parents=True)
            for key,value in {"class":"0x030000","vendor":"0x1234","device":"0x5678"}.items():(p/key).write_text(value)
            power=root/"class/powercap/intel-rapl:0";power.mkdir(parents=True)
            (power/"name").write_text("package-0");(power/"energy_uj").write_text("1000000")
            now=[1.0];hw=Hardware(root,lambda:now[0]);first=hw.sample()
            self.assertIsNone(first["package_power_w"]);self.assertEqual(first["pci_candidates"][0]["kind"],"display_candidate")
            now[0]=2.0;(power/"energy_uj").write_text("4000000")
            self.assertEqual(hw.sample()["package_power_w"],3.0)
            now[0]=3.0;(power/"energy_uj").write_text("20")
            self.assertIsNone(hw.sample()["package_power_w"])

class TestResearch(unittest.TestCase):
    def test_bell_probabilities(self):
        r=quantum("bell",2048,7)
        self.assertEqual(r["probabilities"],{"00":.5,"01":0,"10":0,"11":.5})
        self.assertEqual(sum(r["counts"].values()),2048)
        self.assertEqual(set(r["counts"]),{"00","11"})
        self.assertEqual(r,quantum("bell",2048,7))
        self.assertFalse(r["physical_quantum_hardware"])
    def test_ghz_probabilities(self):
        r=quantum("ghz",2048,10)
        self.assertEqual(set(r["counts"]),{"000","111"})
        self.assertEqual(r["probabilities"]["000"],.5)
        self.assertEqual(r["probabilities"]["111"],.5)
    def test_neuron_behavior(self):
        self.assertEqual(neuromorphic(100,0)["spike_count"],0)
        self.assertEqual(neuromorphic(100,100)["spike_count"],100)
        self.assertLess(neuromorphic(100,40)["spike_count"],100)
        self.assertFalse(neuromorphic(100,40)["physical_neuromorphic_hardware"])
    def test_strict_bounds_and_approval(self):
        eng=Engine(Telemetry())
        try:
            for op,p in [("quantum_demo",{"circuit":"bell","shots":4097,"seed":1}),("neuromorphic_demo",{"steps":501,"drive":100}),("mesh_model_chat",{"model":"x","prompt":"y"})]:
                with self.assertRaises(PolicyError):eng.propose(op,p)
            j=eng.propose("quantum_demo",{"circuit":"bell","shots":100,"seed":42})
            self.assertEqual(eng.get_job(j["id"])["state"],"PROPOSED")
            eng.approve(j["id"],j["digest"])
            self.assertEqual(test_alpha.wait_for(eng,j["id"])["result"]["shots"],100)
            j=eng.propose("neuromorphic_demo",{"steps":50,"drive":50})
            eng.approve(j["id"],j["digest"])
            self.assertEqual(test_alpha.wait_for(eng,j["id"])["result"]["steps"],50)
        finally:eng.close()

class Pressure:
    def __init__(self):self.available=10000*MIB
    def sample(self):return {"cpu_percent":20,"memory":{"total_bytes":16000*MIB,"available_bytes":self.available}}
class FixtureHardware:
    def __init__(self,power):self.power=power
    def sample(self):return {"package_power_w":self.power,"pci_candidates":[]}
class FakeModel:
    def __init__(self,name):self.allowed=frozenset({name});self.name=name;self.calls=[]
    def models(self):return [self.name]
    def chat(self,model,prompt):self.calls.append((model,prompt));return {"text":"mock remote response","model":model}

@unittest.skipUnless(shutil.which("openssl") and sys.platform.startswith("linux"),"OpenSSL and Linux required")
class TestRemoteInference(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp=tempfile.TemporaryDirectory();cls.root=Path(cls.tmp.name);cls.pins=certificates(cls.root)
        cls.node_data=[];cls.entries=[]
        for ident,model,mem,rank,power in [("node-a","small:1",1024,2,8.0),("node-b","large:1",4096,5,25.0)]:
            pressure=Pressure();adapter=FakeModel(model);hardware=FixtureHardware(power)
            srv=NodeServer("127.0.0.1",0,ident,cls.ctx(ident,True),cls.pins["coordinator"],pressure,
                   adapter=adapter,profiles={model:{"estimated_memory_mib":mem,"quality_rank":rank}},hardware=hardware)
            t=threading.Thread(target=srv.serve_forever,daemon=True);t.start()
            cls.node_data.append((srv,t,pressure,adapter,hardware))
            cls.entries.append({"id":ident,"host":"127.0.0.1","port":srv.server_port,"fingerprint":cls.pins[ident],"allow_inference":True})
    @classmethod
    def ctx(cls,ident,server=False):return tls_context(cls.root/"ca.crt",cls.root/(ident+".crt"),cls.root/(ident+".key"),server)
    @classmethod
    def tearDownClass(cls):
        for srv,t,*_ in cls.node_data:srv.shutdown();srv.server_close();t.join()
        cls.tmp.cleanup()
    def setUp(self):
        self.mesh=Mesh(self.entries,self.ctx("coordinator"))
        for (_,_,pressure,adapter,hardware),power in zip(self.node_data,(8.0,25.0)):
            pressure.available=10000*MIB;adapter.calls.clear();hardware.power=power
    def test_strategy_ranking(self):
        self.assertEqual(self.mesh.plan_model("test","fast")["node"],"node-a")
        self.assertEqual(self.mesh.plan_model("test","balanced")["node"],"node-b")
        self.assertEqual(self.mesh.plan_model("test","quality")["node"],"node-b")
        self.assertEqual(self.mesh.plan_model("test","energy")["node"],"node-a")
    def test_energy_requires_measurement(self):
        for *_,hw in self.node_data:hw.power=None
        with self.assertRaises(MeshError):self.mesh.plan_model("test","energy")
    def test_dual_opt_in(self):
        disabled=Mesh([dict(n,allow_inference=False) for n in self.entries],self.ctx("coordinator"))
        with self.assertRaises(MeshError):disabled.plan_model("test","fast")
        self.assertTrue(all(not n["model_profiles"] for n in disabled.discover()))
    def test_human_bound_approval_and_redaction(self):
        e=Engine(Telemetry(),mesh=self.mesh)
        try:
            p=e.plan("mesh_model",{"prompt":"private fixture prompt","strategy":"quality"})
            j=p["job"];self.assertEqual(p["parameters"]["node"],"node-b")
            self.assertNotIn("private fixture prompt",json.dumps(j))
            self.assertEqual(self.node_data[1][3].calls,[])
            with self.assertRaises(PolicyError):e.approve(j["id"],"bad")
            e.approve(j["id"],j["digest"])
            result=test_alpha.wait_for(e,j["id"])
            self.assertEqual(result["state"],"COMPLETED")
            self.assertEqual(result["result"]["text"],"mock remote response")
            self.assertFalse(result["result"]["offline_verified"])
            self.assertEqual(self.node_data[1][3].calls,[("large:1","private fixture prompt")])
            self.assertNotIn("private fixture prompt",json.dumps(e.audit()))
            self.assertNotIn("private fixture prompt",json.dumps(e.list_jobs()))
        finally:e.close()
    def test_pressure_change_refuses_no_fallback(self):
        e=Engine(Telemetry(),mesh=self.mesh)
        try:
            j=e.plan("mesh_model",{"prompt":"never sent","strategy":"quality"})["job"]
            self.node_data[1][2].available=3500*MIB
            e.approve(j["id"],j["digest"])
            self.assertEqual(test_alpha.wait_for(e,j["id"])["state"],"FAILED")
            self.assertTrue(all(not x[3].calls for x in self.node_data))
        finally:e.close()
    def test_node_rejects_changed_profile_and_unlisted_model(self):
        body={"task_id":str(uuid.uuid4()),"expires_at":int(time.time())+20,
              "model":"small:1","prompt":"fixture","estimated_memory_mib":128,"quality_rank":2}
        with self.assertRaises(MeshError):self.mesh._request("node-a","/v1/infer",body)
        with self.assertRaises(MeshError):self.mesh._request("node-a","/v1/infer",dict(body,model="unlisted"))
        self.assertEqual(self.node_data[0][3].calls,[])
if __name__=="__main__":unittest.main()
