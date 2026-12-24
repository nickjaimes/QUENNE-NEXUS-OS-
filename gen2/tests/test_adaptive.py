"""Deterministic planning, approval guard, and local API integration tests."""
import json
import sys
import threading
import unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from engine import Engine, PolicyError
from planner import MIB, PlanningError, cpu_plan, memory_budget, model_plan, validate_profiles
from server import NexusServer
from test_alpha import wait_for
import test_alpha

PROFILES={"small:1":{"estimated_memory_mib":1024,"quality_rank":2},
          "large:1":{"estimated_memory_mib":4096,"quality_rank":5},
          "missing:1":{"estimated_memory_mib":512,"quality_rank":5}}
def sample(cpu=20, available=8000):
    return {"cpu_percent":cpu,"memory":{"total_bytes":16000*MIB,"available_bytes":available*MIB}}
class FakeTelemetry:
    def __init__(self): self.current=sample()
    def sample(self): return self.current
class FakeAdapter:
    allowed=frozenset(PROFILES)
    def __init__(self): self.calls=[]
    def models(self): return ["small:1","large:1"]
    def chat(self,model,prompt):
        self.calls.append((model,prompt));return {"text":"mock only","model":model}
class PlannerTests(unittest.TestCase):
    def test_cpu_bands(self):
        for cpu,expected in [(0,1000),(49.9,1000),(50,250),(75,100),(89.9,100)]:
            self.assertEqual(cpu_plan(sample(cpu),1000)[0]["milliseconds"],expected)
        for cpu in [90,100,None,float("nan"),-1,True]:
            with self.assertRaises(PlanningError):cpu_plan(sample(cpu),1000)
    def test_cpu_bounds(self):
        for v in [True,99,1001,100.5]:
            with self.assertRaises(PlanningError):cpu_plan(sample(),v)
    def test_headroom(self):
        self.assertEqual(memory_budget(sample()),(4800,3200))
        self.assertEqual(memory_budget(sample(available=1000)),(0,3200))
        with self.assertRaises(PlanningError):memory_budget({"memory":{}})
    def test_ranking_and_installed_filter(self):
        installed=["small:1","large:1"]
        self.assertEqual(model_plan(sample(),PROFILES,installed,"fast")[0],"small:1")
        self.assertEqual(model_plan(sample(),PROFILES,installed,"balanced")[0],"large:1")
        self.assertEqual(model_plan(sample(),PROFILES,installed,"quality")[0],"large:1")
        self.assertEqual(model_plan(sample(available=5000),PROFILES,installed,"quality")[0],"small:1")
        with self.assertRaises(PlanningError):model_plan(sample(available=4000),PROFILES,installed,"quality")
    def test_invalid_profiles(self):
        for profiles in [{"other":PROFILES["small:1"]},{"small:1":{"estimated_memory_mib":True,"quality_rank":2}},{"small:1":{"estimated_memory_mib":500,"quality_rank":6}}]:
            with self.assertRaises(PlanningError):validate_profiles(profiles,PROFILES)
class AdaptiveEngineTests(unittest.TestCase):
    def setUp(self):
        self.t=FakeTelemetry();self.a=FakeAdapter()
        self.e=Engine(self.t,self.a,profiles=PROFILES)
    def tearDown(self):self.e.close()
    def test_concrete_plan_approval(self):
        p=self.e.plan("model",{"strategy":"quality","prompt":"private test phrase"})
        j=p["job"];self.assertEqual(p["parameters"]["model"],"large:1")
        self.assertEqual(self.a.calls,[])
        self.assertNotIn("private test phrase",json.dumps(j))
        with self.assertRaises(PolicyError):self.e.approve(j["id"],"wrong")
        self.e.approve(j["id"],j["digest"])
        r=wait_for(self.e,j["id"]);self.assertEqual(r["state"],"COMPLETED")
        self.assertEqual(self.a.calls,[("large:1","private test phrase")])
        self.assertNotIn("private test phrase",json.dumps(self.e.audit()))
    def test_changed_memory_fails_without_fallback(self):
        p=self.e.plan("model",{"strategy":"quality","prompt":"never sent"})
        j=p["job"];self.t.current=sample(available=5000)
        self.e.approve(j["id"],j["digest"])
        r=wait_for(self.e,j["id"]);self.assertEqual(r["state"],"FAILED")
        self.assertIn("preflight",r["error"]);self.assertEqual(self.a.calls,[])
    def test_changed_cpu_rejected(self):
        p=self.e.plan("cpu",{"milliseconds":1000})
        self.t.current=sample(80)
        j=p["job"];self.e.approve(j["id"],j["digest"])
        self.assertEqual(wait_for(self.e,j["id"])["state"],"FAILED")
    def test_guard_cannot_be_injected(self):
        with self.assertRaises(PolicyError):
            self.e.propose("cpu_trial",{"milliseconds":100,"adaptive_guard":{}})
    def test_mutated_review_does_not_mutate_stored_guard(self):
        p=self.e.plan("model",{"strategy":"quality","prompt":"x"})
        p["parameters"]["adaptive_guard"]["estimated_memory_mib"]=128
        p["job"]["adaptive_plan"]["estimated_memory_mib"]=128
        self.assertEqual(self.e.get_job(p["job"]["id"])["adaptive_plan"]["estimated_memory_mib"],4096)
    def test_admission_state(self):
        self.e.plan("cpu",{"milliseconds":100})
        status=self.e.admission()
        self.assertEqual(status["pending"],1);self.assertEqual(status["queue_capacity"],4)
        self.assertEqual(len(status["profiles"]),3)
class AdaptiveAPITests(unittest.TestCase):
    def setUp(self):
        self.server=NexusServer(0,token="test-only",engine=Engine(FakeTelemetry(),FakeAdapter(),profiles=PROFILES))
        self.thread=threading.Thread(target=self.server.serve_forever,daemon=True)
        self.thread.start()
    def tearDown(self):
        self.server.shutdown();self.server.server_close();self.thread.join()
    request=test_alpha.TestAPI.request
    def test_plan_api_and_guarded_execution(self):
        body={"kind":"model","request":{"strategy":"fast","prompt":"fixture"}}
        self.assertEqual(self.request("/api/v2/plan","POST",body,token=False)[0],401)
        code,_,raw=self.request("/api/v2/plan","POST",body)
        self.assertEqual(code,201);r=json.loads(raw);j=r["job"]
        self.assertEqual(r["parameters"]["model"],"small:1")
        self.assertEqual(self.request(f"/api/v2/jobs/{j['id']}/approve","POST",{"digest":j["digest"]})[0],200)
        self.assertEqual(wait_for(self.server.engine,j["id"])["state"],"COMPLETED")
        self.assertEqual(self.request("/api/v2/adaptive")[0],200)
if __name__=="__main__":unittest.main()
