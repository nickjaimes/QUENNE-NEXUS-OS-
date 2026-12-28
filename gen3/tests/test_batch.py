"""Authenticated batch orchestration; real loopback TLS plus fixed CPU subprocesses."""
import shutil
import ssl
import sys
import tempfile
import threading
import time
import unittest
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/"gen3"))
sys.path.insert(0,str(ROOT/"gen2"))
sys.path.insert(0,str(ROOT/"gen2"/"tests"))
from batch import Batch, jobs_checked
from batch_journal import BatchJournal
from mesh import Mesh, MeshError, NodeServer, tls_context
from resilience import cpu_trial
from test_mesh import certificates

def job(id,ms=100,priority=3):
    return dict(id=id,milliseconds=ms,priority=priority)

class Fixture:
    def __init__(self):self.cpu=10
    def sample(self):
        return {"cpu_percent":self.cpu,"memory":{"total_bytes":8*1024**3,"available_bytes":6*1024**3}}

@unittest.skipUnless(shutil.which("openssl") and sys.platform.startswith("linux"),"Linux and OpenSSL required")
class BatchTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp=tempfile.TemporaryDirectory();root=Path(cls.tmp.name)
        pins=certificates(root)
        def ctx(i,server=False):
            c=tls_context(root/"ca.crt",root/(i+".crt"),root/(i+".key"),server)
            c.verify_flags |= ssl.VERIFY_X509_STRICT
            return c
        cls.pressures=[Fixture(),Fixture()];cls.servers=[];cls.threads=[]
        entries=[]
        for i,t in zip(("node-a","node-b"),cls.pressures):
            s=NodeServer("127.0.0.1",0,i,ctx(i,True),pins["coordinator"],t)
            th=threading.Thread(target=s.serve_forever,daemon=True);th.start()
            cls.servers.append(s);cls.threads.append(th)
            entries.append({"id":i,"host":"127.0.0.1","port":s.server_port,"fingerprint":pins[i]})
        cls.mesh=Mesh(entries,ctx("coordinator"))
    @classmethod
    def tearDownClass(cls):
        for s,t in zip(cls.servers,cls.threads):
            s.shutdown();s.server_close();t.join()
        cls.tmp.cleanup()
    def setUp(self):
        for p in self.pressures:p.cpu=10
        for s in self.servers:s.runner=cpu_trial
    def test_real_parallel_cpu_subprocesses(self):
        # Barrier proves overlapping node runner entry, not a speedup measurement.
        barrier=threading.Barrier(2,timeout=4)
        def runner(ms,cancel):
            barrier.wait()
            return cpu_trial(ms,cancel)
        for s in self.servers:s.runner=runner
        b=Batch(self.mesh);p=b.propose([job("a"),job("b")])
        self.assertFalse(p["execution_authorized"])
        with self.assertRaises(ValueError):b.execute("wrong")
        with self.assertRaises(ValueError):b.execute("誤")
        r=b.execute(p["approval_digest"])
        self.assertEqual({x["state"] for x in r["results"]},{"COMPLETED"})
        self.assertTrue(all(x["result"]["iterations"]>0 for x in r["results"]))
        self.assertFalse(r["speedup_verified"])
        with self.assertRaises(ValueError):b.execute(p["approval_digest"])
    def test_durable_real_parallel_cpu(self):
        barrier=threading.Barrier(2,timeout=4)
        def runner(ms,cancel):
            barrier.wait()
            return cpu_trial(ms,cancel)
        for s in self.servers:s.runner=runner
        with tempfile.TemporaryDirectory() as tmp:
            with BatchJournal(Path(tmp)/"journal") as j:
                b=Batch(self.mesh,journal=j);p=b.propose([job("a"),job("b")])
                r=b.execute(p["approval_digest"])
                self.assertTrue(all(x["state"]=="COMPLETED" for x in r["results"]))
                self.assertEqual({x["state"] for x in j.status()["checkpoints"]},{"COMPLETED"})
            with BatchJournal(Path(tmp)/"journal") as j:self.assertEqual(j.recovered,0)
    def test_changed_pressure_no_reassignment(self):
        b=Batch(self.mesh);p=b.propose([job("a",1000),job("b",100)])
        self.pressures[0].cpu=95
        r=b.execute(p["approval_digest"])
        self.assertEqual([x["state"] for x in r["results"]],["REJECTED_BEFORE_DISPATCH","COMPLETED"])
    def test_cancel_child_before_dispatch(self):
        b=Batch(self.mesh);p=b.propose([job("a"),job("b")])
        self.assertTrue(b.cancel("a"))
        r=b.execute(p["approval_digest"])
        self.assertEqual([x["state"] for x in r["results"]],["CANCELLED_BEFORE_DISPATCH","COMPLETED"])
        self.assertFalse(b.cancel("b"))
    def test_wrong_pin_cannot_place(self):
        n=self.mesh.nodes["node-a"]
        wrong=Mesh([{"id":"node-a","host":n["host"],"port":n["port"],"fingerprint":"0"*64}],self.mesh.context)
        p=Batch(wrong).propose([job("a")])
        self.assertEqual(p["placements"],[])
        self.assertEqual(p["deferred"][0]["job"],"a")
    def test_running_remote_cannot_be_claimed_cancelled(self):
        entered=threading.Event();release=threading.Event();results=[]
        def runner(ms,cancel):
            entered.set()
            if not release.wait(3):raise RuntimeError("fixture timeout")
            return cpu_trial(ms,cancel)
        self.servers[0].runner=runner
        b=Batch(self.mesh);p=b.propose([job("a")])
        t=threading.Thread(target=lambda:results.append(b.execute(p["approval_digest"])))
        t.start()
        try:
            self.assertTrue(entered.wait(2))
            self.assertFalse(b.cancel("a"))
        finally:
            release.set();t.join(5)
        self.assertFalse(t.is_alive())
        self.assertEqual(results[0]["results"][0]["state"],"COMPLETED")
    def test_expired_approval(self):
        clock=[0]
        b=Batch(self.mesh,clock=lambda:clock[0]);p=b.propose([job("a")])
        clock[0]=31
        with self.assertRaises(ValueError):b.execute(p["approval_digest"])
    def test_deferred_not_silently_reassigned(self):
        b=Batch(self.mesh);p=b.propose([job("low",priority=1),job("high",priority=5),job("mid")])
        self.assertEqual([j["job"] for j in p["placements"]],["high","mid"])
        self.assertEqual(p["deferred"][0]["job"],"low")
    def test_remote_error_is_unknown_no_retry(self):
        calls=[]
        def bad(ms,cancel):
            calls.append(ms);raise RuntimeError("fixture")
        self.servers[0].runner=bad
        b=Batch(self.mesh);p=b.propose([job("a")])
        r=b.execute(p["approval_digest"])
        self.assertEqual(r["results"][0]["state"],"OUTCOME_UNKNOWN_NO_RETRY")
        self.assertEqual(calls,[100])

class SchemaTests(unittest.TestCase):
    def test_strict_jobs(self):
        for jobs in ([dict(job("a"),command="bad")],[job("a",True)],[job("a"),job("a")],[]):
            with self.assertRaises(ValueError):jobs_checked(jobs)
