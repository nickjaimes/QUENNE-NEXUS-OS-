"""Beta 3: advisory logic, approval-safe replan, benchmark protocol and deterministic packaging."""
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import tarfile
import tempfile
import unittest
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from engine import Engine,PolicyError,OllamaAdapter
from mesh import MeshError
from monitor import HealthMonitor
from package import build
from telemetry import Telemetry
import test_alpha

class HealthFixture:
    def __init__(self):self.value=10
    def sample(self):return {"cpu_percent":self.value,"memory":{"used_percent":40},"disk":{"used_percent":20}}
class EngineHealth:
    def health(self):return {"worker_alive":True,"storage_fault":False,"model_cooldown_seconds":0}
class MonitorTests(unittest.TestCase):
    def test_pressure_and_forecast(self):
        t=HealthFixture();clock=[0.0]
        m=HealthMonitor(t,EngineHealth(),clock=lambda:clock[0],autostart=False)
        for v in [30,40,50,60]:
            t.value=v;clock[0]+=2;m.collect()
        s=m.status()
        self.assertEqual(s["forecasts"]["cpu_percent"]["projected_30s_percent"],100)
        self.assertIn("cpu_percent_trend",[x["code"] for x in s["alerts"]])
        for _ in range(3):t.value=90;clock[0]+=2;m.collect()
        self.assertIn("cpu_percent_sustained",[x["code"] for x in m.status()["alerts"]])
        self.assertFalse(m.status()["automatic_host_actions"])
    def test_missing_and_bounded_history(self):
        t=HealthFixture();t.value=None;m=HealthMonitor(t,EngineHealth(),autostart=False)
        for _ in range(70):m.collect()
        self.assertEqual(m.status()["sample_count"],60)
        self.assertNotIn("cpu_percent",m.status()["forecasts"])
    def test_faults(self):
        class Fault:
            def health(self):return {"worker_alive":False,"storage_fault":True,"model_cooldown_seconds":10}
        m=HealthMonitor(HealthFixture(),Fault(),autostart=False)
        self.assertEqual({a["code"] for a in m.status()["alerts"]},{"worker_stopped","journal_fault","model_cooldown"})
class FakeMesh:
    def __init__(self):self.calls=[];self.available=True
    def plan(self,milliseconds,exclude=None):
        if not self.available:raise MeshError("No alternate.")
        node="node-b" if exclude=="node-a" else "node-a"
        return {"node":node,"milliseconds":milliseconds,"requested_ms":milliseconds,"node_fingerprint":"a"*64,"protocol":"nexus-mesh-v1","observed_cpu_percent":10}
    def plan_model(self,prompt,strategy,exclude=None):
        result=self.plan(100,exclude);result.update(model="fake:1",prompt=prompt,strategy=strategy)
        return result
    def run(self,p,job_id):self.calls.append((p["node"],job_id));return {"node":p["node"]}
    def run_model(self,p,job_id):self.calls.append((p["node"],job_id));return {"node":p["node"]}
class ReplanTests(unittest.TestCase):
    def setUp(self):self.mesh=FakeMesh();self.e=Engine(Telemetry(),mesh=self.mesh)
    def tearDown(self):self.e.close()
    def test_replacement_requires_new_approval(self):
        old=self.e.plan("mesh_cpu",{"milliseconds":100})["job"]
        result=self.e.replan(old["id"]);new=result["job"]
        self.assertEqual(result["parameters"]["node"],"node-b")
        self.assertEqual(self.e.get_job(old["id"])["state"],"CANCELLED")
        self.assertEqual(new["replaces_job_id"],old["id"])
        self.assertNotEqual(old["id"],new["id"]);self.assertNotEqual(old["digest"],new["digest"])
        self.assertEqual(self.mesh.calls,[])
        with self.assertRaises(PolicyError):self.e.approve(old["id"],old["digest"])
        with self.assertRaises(PolicyError):self.e.approve(new["id"],old["digest"])
        self.e.approve(new["id"],new["digest"])
        self.assertEqual(test_alpha.wait_for(self.e,new["id"])["state"],"COMPLETED")
        self.assertEqual(self.mesh.calls,[("node-b",new["id"])])
    def test_no_alternative_preserves_old(self):
        old=self.e.plan("mesh_cpu",{"milliseconds":100})["job"];self.mesh.available=False
        with self.assertRaises(PolicyError):self.e.replan(old["id"])
        self.assertEqual(self.e.get_job(old["id"])["state"],"PROPOSED")
    def test_replan_prompt_not_in_public_job(self):
        old=self.e.plan("mesh_model",{"prompt":"PRIVATE_PROMPT_FIXTURE","strategy":"fast"})["job"]
        new=self.e.replan(old["id"])
        self.assertEqual(new["parameters"]["prompt"],"PRIVATE_PROMPT_FIXTURE")
        self.assertNotIn("PRIVATE_PROMPT_FIXTURE",json.dumps(self.e.list_jobs()))
    def test_cannot_replan_terminal(self):
        old=self.e.plan("mesh_cpu",{"milliseconds":100})["job"];self.e.approve(old["id"],old["digest"])
        test_alpha.wait_for(self.e,old["id"])
        with self.assertRaises(PolicyError):self.e.replan(old["id"])
class BenchmarkTests(unittest.TestCase):
    def test_backend_fields_and_output_redaction(self):
        a=OllamaAdapter(["fixture:1"]);calls=[]
        def request(path,payload=None,timeout=4):
            calls.append((path,payload))
            if path=="/api/tags":return {"models":[{"name":"fixture:1"}]}
            return {"message":{"content":"never retain this"},"eval_count":10,"eval_duration":1000000000}
        a.request=request
        e=Engine(Telemetry(),a)
        try:
            j=e.propose("model_benchmark",{"model":"fixture:1"})
            self.assertEqual(calls,[])
            e.approve(j["id"],j["digest"]);r=test_alpha.wait_for(e,j["id"])
            self.assertEqual(r["state"],"COMPLETED")
            self.assertEqual(r["result"]["backend_tokens_per_second"],10)
            self.assertNotIn("never retain this",json.dumps(r))
            self.assertEqual(calls[-1][1]["options"]["num_predict"],64)
            with self.assertRaises(PolicyError):e.propose("model_benchmark",{"model":"other"})
        finally:e.close()
    def test_missing_backend_metrics(self):
        a=OllamaAdapter(["x"])
        a.request=lambda path,*args:{"models":[{"name":"x"}]} if path=="/api/tags" else {"message":{"content":"fixture"}}
        self.assertIsNone(a.benchmark("x")["backend_tokens_per_second"])
class PackageTests(unittest.TestCase):
    def test_reproducible_hash_and_manifest(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(__file__).resolve().parents[1];a=Path(d)/"one.tar.gz";b=Path(d)/"two.tar.gz"
            self.assertEqual(build(root,a),build(root,b))
            self.assertEqual(a.read_bytes(),b.read_bytes())
            with tarfile.open(a,"r:gz") as t:
                manifest=json.load(t.extractfile("manifest.json"))
                self.assertEqual(manifest["release"],"0.2.0-beta.3")
                self.assertEqual(len(t.getnames()),len(manifest["files"])+1)
                for entry in manifest["files"]:
                    self.assertEqual(hashlib.sha256(t.extractfile(entry["path"]).read()).hexdigest(),entry["sha256"])
                self.assertTrue(all("key" not in n and "__pycache__" not in n for n in t.getnames()))
            with self.assertRaises(FileExistsError):build(root,a)
if __name__=="__main__":unittest.main()
