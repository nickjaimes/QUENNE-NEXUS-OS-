"""Alpha 3 persistence, recovery and constrained-worker checks."""
import json
import os
import subprocess
import sys
import tempfile
import threading
import time
import unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from resilience import Journal, StorageError, WorkerError, cpu_trial
from engine import Engine, PolicyError
from telemetry import Telemetry
from server import NexusServer
import test_alpha

class FlakyAdapter:
    allowed=frozenset({"test:1"})
    def __init__(self):self.calls=0;self.failing=True
    def models(self):return ["test:1"]
    def chat(self,model,prompt):
        self.calls+=1
        if self.failing:raise RuntimeError("private upstream exception")
        return {"text":"private model response"}

def approved(engine,operation,params):
    j=engine.propose(operation,params)
    engine.approve(j["id"],j["digest"])
    return test_alpha.wait_for(engine,j["id"])

class JournalTests(unittest.TestCase):
    def test_durable_redaction_and_reopen(self):
        with tempfile.TemporaryDirectory() as root:
            j=Journal(root)
            e=Engine(Telemetry(),test_alpha.FakeAdapter(),journal=j)
            result=approved(e,"model_chat",{"model":"test:1","prompt":"DO_NOT_STORE_PROMPT"})
            self.assertEqual(result["state"],"COMPLETED")
            e.close()
            j=Journal(root)
            try:
                checkpoints=j.checkpoints()
                self.assertEqual(checkpoints[0]["state"],"COMPLETED")
                self.assertEqual(j.recovered,0)
                db=(Path(root)/"journal.sqlite3").read_bytes()
                self.assertNotIn(b"DO_NOT_STORE_PROMPT",db)
                self.assertNotIn(b"fixture response",db)
                self.assertEqual(len(j.events()),4)
                self.assertEqual((Path(root)/"journal.sqlite3").stat().st_mode & 0o777,0o600)
            finally:j.close()
    def test_single_owner(self):
        with tempfile.TemporaryDirectory() as root:
            with self.subTest("lock"):
                j=Journal(root)
                try:
                    with self.assertRaises(StorageError):Journal(root)
                finally:j.close()
            Journal(root).close()
    def test_reject_public_directory(self):
        with tempfile.TemporaryDirectory() as root:
            p=Path(root)/"public";p.mkdir(mode=0o755);p.chmod(0o755)
            with self.assertRaises(StorageError):Journal(p)
    def test_crash_recovery_no_replay(self):
        with tempfile.TemporaryDirectory() as root:
            # Actual child exits abruptly after writing an approved/RUNNING checkpoint.
            code="""import os,sys,time
from resilience import Journal
j=Journal(sys.argv[1])
job={"id":"crashed-job","operation":"cpu_trial","state":"RUNNING","created_at":time.time()}
j.append({"time":time.time(),"event":"running","job_id":"crashed-job","operation":"cpu_trial"},job)
os._exit(0)
"""
            subprocess.run([sys.executable,"-c",code,root],cwd=str(Path(__file__).resolve().parents[1]),check=True,timeout=5)
            j=Journal(root)
            e=Engine(Telemetry(),journal=j)
            try:
                self.assertEqual(e.health()["recovered_interrupted"],1)
                self.assertEqual(e.checkpoints()[0]["state"],"INTERRUPTED")
                self.assertEqual(e.list_jobs(),[])
                self.assertEqual(e.audit()[0]["event"],"interrupted_on_restart")
                with self.assertRaises(PolicyError):e.approve("crashed-job","old-digest")
            finally:e.close()
            j=Journal(root)
            try:self.assertEqual(j.recovered,0)
            finally:j.close()
    def test_write_failure_rejects_approval(self):
        with tempfile.TemporaryDirectory() as root:
            j=Journal(root);e=Engine(Telemetry(),journal=j)
            try:
                proposal=e.propose("cpu_trial",{"milliseconds":100})
                def fail(*args):raise OSError("fixture storage failure")
                j.append=fail
                with self.assertRaises(PolicyError) as error:e.approve(proposal["id"],proposal["digest"])
                self.assertEqual(error.exception.status,503)
                self.assertEqual(e.get_job(proposal["id"])["state"],"FAILED")
                self.assertFalse(e.health()["accepting_work"])
                self.assertEqual(e.admission()["queue_depth"],0)
            finally:e.close()
    def test_running_checkpoint_failure_never_dispatches(self):
        with tempfile.TemporaryDirectory() as root:
            j=Journal(root);adapter=FlakyAdapter()
            e=Engine(Telemetry(),adapter,journal=j)
            original=j.append
            def fail_running(event,job=None):
                if event["event"]=="running":raise OSError("fixture")
                return original(event,job)
            j.append=fail_running
            try:
                result=approved(e,"model_chat",{"model":"test:1","prompt":"never dispatch"})
                self.assertEqual(result["state"],"FAILED")
                self.assertEqual(adapter.calls,0)
                self.assertTrue(e.health()["storage_fault"])
            finally:e.close()
    def test_retention_bounds(self):
        with tempfile.TemporaryDirectory() as root:
            j=Journal(root)
            try:
                for i in range(270):
                    job={"id":str(i),"operation":"cpu_trial","state":"COMPLETED","created_at":i}
                    j.append({"time":i,"event":"completed","job_id":str(i),"operation":"cpu_trial"},job)
                self.assertEqual(j.connection.execute("SELECT count(*) FROM checkpoints").fetchone()[0],256)
                self.assertEqual(len(j.checkpoints()),64)
            finally:j.close()

class WorkerTests(unittest.TestCase):
    @unittest.skipUnless(sys.platform.startswith("linux"),"Linux resource limits")
    def test_real_subprocess(self):
        result=cpu_trial(100,threading.Event())
        self.assertEqual(result["worker"],"resource-limited-subprocess")
        self.assertGreater(result["iterations"],0)
    def test_cancel_before_launch(self):
        cancel=threading.Event();cancel.set()
        with self.assertRaises(WorkerError):cpu_trial(100,cancel)
    @unittest.skipUnless(sys.platform.startswith("linux"),"Linux resource limits")
    def test_cancel_running_subprocess_then_recover(self):
        cancel=threading.Event()
        timer=threading.Timer(.10,cancel.set);timer.start()
        try:
            started=time.monotonic()
            with self.assertRaises(WorkerError):cpu_trial(1000,cancel)
            self.assertLess(time.monotonic()-started,2)
        finally:timer.cancel()
        self.assertGreater(cpu_trial(100,threading.Event())["iterations"],0)
    def test_circuit_breaker_and_recovery(self):
        adapter=FlakyAdapter();e=Engine(Telemetry(),adapter)
        try:
            for _ in range(3):self.assertEqual(approved(e,"model_chat",{"model":"test:1","prompt":"fixture"})["state"],"FAILED")
            self.assertGreater(e.health()["model_cooldown_seconds"],0)
            self.assertEqual(approved(e,"model_chat",{"model":"test:1","prompt":"blocked"})["state"],"FAILED")
            self.assertEqual(adapter.calls,3)
            adapter.failing=False
            with e.lock:e.model_cooldown_until=time.monotonic()-1
            self.assertEqual(approved(e,"model_chat",{"model":"test:1","prompt":"new approved job"})["state"],"COMPLETED")
            self.assertEqual(e.health()["model_consecutive_failures"],0)
        finally:e.close()

class HealthAPITest(unittest.TestCase):
    request=test_alpha.TestAPI.request
    def test_authenticated_health_and_checkpoints(self):
        with tempfile.TemporaryDirectory() as root:
            self.server=NexusServer(0,token="test-only",journal=Journal(root))
            thread=threading.Thread(target=self.server.serve_forever,daemon=True);thread.start()
            try:
                self.assertEqual(self.request("/api/v2/health",token=False)[0],401)
                code,_,body=self.request("/api/v2/health")
                self.assertEqual(code,200);self.assertTrue(json.loads(body)["durable"])
                code,_,body=self.request("/api/v2/checkpoints")
                self.assertEqual(code,200);self.assertFalse(json.loads(body)["replay_enabled"])
            finally:self.server.shutdown();self.server.server_close();thread.join()

if __name__=="__main__":unittest.main()
