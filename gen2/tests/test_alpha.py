"""Standard-library tests. Model backend is a fake, never a live service."""
import http.client
import json
import sys
import tempfile
import threading
import time
import unittest
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from engine import Engine, PolicyError, OllamaAdapter
from telemetry import Telemetry
from server import NexusServer

class FakeAdapter:
    allowed = frozenset({"test:1"})
    def models(self): return ["test:1"]
    def chat(self, model, prompt): return {"text":"fixture response", "model":model}

def wait_for(engine, key, terminal=True):
    until = time.monotonic()+3
    while time.monotonic()<until:
        job=engine.get_job(key)
        if (job["state"] in engine.terminal if terminal else job["state"]=="RUNNING"):
            return job
        time.sleep(.01)
    raise AssertionError("Timed out waiting for job")

class TestTelemetry(unittest.TestCase):
    def test_missing_linux_sources(self):
        with tempfile.TemporaryDirectory() as root:
            t=Telemetry(root, root).sample()
            self.assertIsNone(t["cpu_percent"])
            self.assertIsNone(t["memory"]["used_percent"])
            self.assertEqual(t["temperatures"],[])
    def test_cpu_delta_and_memory(self):
        with tempfile.TemporaryDirectory() as root:
            p=Path(root)
            (p/"stat").write_text("cpu  10 0 10 80 0 0 0 0\n")
            (p/"meminfo").write_text("MemTotal: 1000 kB\nMemAvailable: 600 kB\n")
            t=Telemetry(root,root)
            self.assertIsNone(t.sample()["cpu_percent"])
            (p/"stat").write_text("cpu  20 0 10 90 0 0 0 0\n")
            s=t.sample()
            self.assertEqual(s["cpu_percent"],50)
            self.assertEqual(s["memory"]["used_percent"],40)

class TestEngine(unittest.TestCase):
    def setUp(self):
        self.now=100
        self.engine=Engine(Telemetry(),FakeAdapter(),lambda:self.now)
    def tearDown(self): self.engine.close()
    def propose(self,op="sample_telemetry",params=None):
        return self.engine.propose(op,{} if params is None else params)
    def test_capability_allowlist(self):
        for op,p in [("shell",{}),("cpu_trial",{"milliseconds":True}),("cpu_trial",{"milliseconds":1001}),("model_chat",{"model":"other","prompt":"hi"})]:
            with self.subTest(op=op,p=p), self.assertRaises(PolicyError): self.propose(op,p)
    def test_approval_digest_and_replay(self):
        j=self.propose()
        with self.assertRaises(PolicyError): self.engine.approve(j["id"],"wrong")
        self.assertEqual(self.engine.get_job(j["id"])["state"],"PROPOSED")
        self.engine.approve(j["id"],j["digest"])
        with self.assertRaises(PolicyError): self.engine.approve(j["id"],j["digest"])
        self.assertEqual(wait_for(self.engine,j["id"])["state"],"COMPLETED")
    def test_expiry(self):
        j=self.propose()
        self.now+=120
        with self.assertRaises(PolicyError): self.engine.approve(j["id"],j["digest"])
        self.assertEqual(self.engine.get_job(j["id"])["state"],"EXPIRED")
    def test_proposal_capacity(self):
        for _ in range(16): self.propose()
        with self.assertRaises(PolicyError): self.propose()
    def test_cpu_trial(self):
        j=self.propose("cpu_trial",{"milliseconds":100})
        self.engine.approve(j["id"],j["digest"])
        r=wait_for(self.engine,j["id"])
        self.assertEqual(r["state"],"COMPLETED")
        self.assertGreater(r["result"]["iterations"],0)
        self.assertGreaterEqual(r["result"]["elapsed_ms"],99)
    def test_queue_limits_and_cancellation(self):
        j=self.propose("cpu_trial",{"milliseconds":1000})
        self.engine.approve(j["id"],j["digest"])
        wait_for(self.engine,j["id"],False)
        queued=[]
        for _ in range(4):
            q=self.propose()
            self.engine.approve(q["id"],q["digest"])
            queued.append(q)
        overflow=self.propose()
        with self.assertRaises(PolicyError): self.engine.approve(overflow["id"],overflow["digest"])
        self.engine.cancel(queued[0]["id"])
        self.engine.cancel(j["id"])
        self.assertEqual(wait_for(self.engine,j["id"])["state"],"CANCELLED")
        self.assertEqual(self.engine.get_job(queued[0]["id"])["state"],"CANCELLED")
    def test_model_redaction(self):
        j=self.propose("model_chat",{"model":"test:1","prompt":"SENSITIVE_TEST_VALUE"})
        self.assertNotIn("SENSITIVE_TEST_VALUE",json.dumps(j))
        self.engine.approve(j["id"],j["digest"])
        self.assertEqual(wait_for(self.engine,j["id"])["result"]["text"],"fixture response")
        self.assertNotIn("SENSITIVE_TEST_VALUE",json.dumps(self.engine.audit()))
        self.assertNotIn("fixture response",json.dumps(self.engine.list_jobs()))
    def test_ollama_disabled_default(self):
        self.assertEqual(OllamaAdapter().models(),[])
        with self.assertRaises(PolicyError): OllamaAdapter().chat("x","y")

class TestAPI(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.server=NexusServer(0,token="test-only",engine=Engine(Telemetry(),FakeAdapter()))
        cls.thread=threading.Thread(target=cls.server.serve_forever,daemon=True)
        cls.thread.start()
    @classmethod
    def tearDownClass(cls):
        cls.server.shutdown();cls.server.server_close();cls.thread.join()
    def request(self,path,method="GET",body=None,token=True,origin=True,host=None):
        h={"Host":host or f"127.0.0.1:{self.server.server_port}"}
        if token: h["Authorization"]="Bearer test-only"
        if origin: h["Origin"]="http://"+h["Host"] if origin is True else origin
        if body is not None: h["Content-Type"]="application/json"
        c=http.client.HTTPConnection("127.0.0.1",self.server.server_port,timeout=3)
        try:
            c.request(method,path,body=json.dumps(body) if body is not None else None,headers=h)
            r=c.getresponse(); data=r.read(); return r.status,r.headers,data
        finally: c.close()
    def test_auth_and_origin(self):
        self.assertEqual(self.request("/api/v2/status",token=False)[0],401)
        self.assertEqual(self.request("/api/v2/status",host="evil.example")[0],403)
        self.assertEqual(self.request("/api/v2/jobs","POST",{},origin="https://evil.example")[0],403)
        self.assertEqual(self.request("/api/v2/jobs","POST",{},origin=False)[0],403)
    def test_static_and_headers(self):
        code,headers,data=self.request("/",token=False)
        self.assertEqual(code,200);self.assertIn(b"NEXUS",data)
        self.assertIn("frame-ancestors 'none'",headers["Content-Security-Policy"])
        self.assertEqual(self.request("/engine.py")[0],404)
    def test_api_lifecycle(self):
        self.assertEqual(self.request("/api/v2/telemetry")[0],200)
        code,_,data=self.request("/api/v2/jobs","POST",{"operation":"sample_telemetry","parameters":{}})
        self.assertEqual(code,201)
        j=json.loads(data)
        self.assertEqual(self.request(f"/api/v2/jobs/{j['id']}/approve","POST",{"digest":j["digest"]})[0],200)
        result=wait_for(self.server.engine,j["id"])
        self.assertEqual(result["state"],"COMPLETED")
        self.assertEqual(self.request("/api/v2/audit")[0],200)
        self.assertEqual(self.request("/api/v2/jobs","POST",[])[0],400)
    def test_model_inventory(self):
        code,_,data=self.request("/api/v2/models")
        self.assertEqual(code,200)
        self.assertEqual(json.loads(data)["models"],["test:1"])

if __name__=="__main__": unittest.main()
