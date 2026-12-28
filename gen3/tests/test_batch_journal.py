"""Durable recovery, write-ahead dispatch gating, explicit replanning."""
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import time
import unittest
from unittest.mock import patch
ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/"gen3"))
from batch import Batch
from batch_journal import BatchJournal, JournalError

class MeshFixture:
    def __init__(self):self.nodes={"a":{"fingerprint":"a"*64},"b":{"fingerprint":"b"*64}};self.cpu={"a":10,"b":10};self.calls=[]
    def discover(self):
        return [{"id":n,"online":True,"busy":False,"observed_at":time.time(),"cpu_percent":self.cpu[n],
                 "total_memory_bytes":8*1024**3,"available_memory_bytes":6*1024**3} for n in self.nodes]
    def run(self,p,task_id):
        self.calls.append(p["job"]);return {"iterations":1,"elapsed_ms":100}

def job(id):return {"id":id,"milliseconds":100,"priority":3}

class JournalTests(unittest.TestCase):
    def setUp(self):self.tmp=tempfile.TemporaryDirectory();self.path=Path(self.tmp.name)/"private";self.mesh=MeshFixture()
    def tearDown(self):self.tmp.cleanup()
    def states(self,journal):return {r["job_id"]:r["state"] for r in journal.status()["checkpoints"]}
    def test_completion_and_redacted_record(self):
        with BatchJournal(self.path) as j:
            b=Batch(self.mesh,journal=j);p=b.propose([job("a")])
            r=b.execute(p["approval_digest"])
            self.assertEqual(r["results"][0]["state"],"COMPLETED")
            self.assertEqual(self.states(j),{"a":"COMPLETED"})
            report=json.dumps(j.status())
            for secret in (p["approval_digest"],p["placements"][0]["node_fingerprint"],p["placements"][0]["remote_task_id"]):
                self.assertNotIn(secret,report)
            self.assertNotIn("milliseconds",report)
        with BatchJournal(self.path) as j:self.assertEqual(j.recovered,0)
    def test_real_process_exit_recovery_distinguishes_intent(self):
        code="""from batch_journal import BatchJournal
import os,sys
j=BatchJournal(sys.argv[1])
j.create({'batch_id':'test','placements':[{'job':'not-sent','node':'a'},{'job':'ambiguous','node':'b'}],'deferred':[]})
j.approve('test')
j.transition('test','ambiguous','APPROVED','DISPATCH_INTENT')
os._exit(0)
"""
        p=subprocess.run([sys.executable,"-c",code,str(self.path)],cwd=str(ROOT/"gen3"),timeout=5)
        self.assertEqual(p.returncode,0)
        with BatchJournal(self.path) as j:
            self.assertEqual(j.recovered,2)
            self.assertEqual(self.states(j),{"not-sent":"INTERRUPTED_BEFORE_DISPATCH","ambiguous":"INTERRUPTED_OUTCOME_UNKNOWN"})
            self.assertFalse(j.status()["automatic_replay"])
        with BatchJournal(self.path) as j:self.assertEqual(j.recovered,0)
    def test_dispatch_intent_write_failure_blocks_network(self):
        with BatchJournal(self.path) as j:
            b=Batch(self.mesh,journal=j);p=b.propose([job("a")])
            with patch.object(j,"transition",side_effect=JournalError("fault")):
                r=b.execute(p["approval_digest"])
            self.assertEqual(r["results"][0]["state"],"STORAGE_FAULT_BEFORE_DISPATCH")
            self.assertFalse(self.mesh.calls);self.assertTrue(b.status()["storage_fault"])
    def test_approval_write_failure_blocks_network(self):
        with BatchJournal(self.path) as j:
            b=Batch(self.mesh,journal=j);p=b.propose([job("a")])
            with patch.object(j,"approve",side_effect=JournalError("fault")),self.assertRaises(JournalError):
                b.execute(p["approval_digest"])
            self.assertFalse(self.mesh.calls)
    def test_post_dispatch_storage_failure_is_unknown(self):
        with BatchJournal(self.path) as j:
            b=Batch(self.mesh,journal=j);p=b.propose([job("a")]);real=j.transition
            def fail_terminal(*args):
                if args[-1]=="COMPLETED":raise JournalError("fault")
                return real(*args)
            with patch.object(j,"transition",side_effect=fail_terminal):
                r=b.execute(p["approval_digest"])
            self.assertEqual(r["results"][0]["state"],"OUTCOME_UNKNOWN_STORAGE_FAULT")
            self.assertEqual(self.states(j),{"a":"DISPATCH_INTENT"})
        with BatchJournal(self.path) as j:self.assertEqual(self.states(j),{"a":"INTERRUPTED_OUTCOME_UNKNOWN"})
    def test_replanning_requires_new_approval_and_excludes_cancelled(self):
        with BatchJournal(self.path) as j:
            b=Batch(self.mesh,journal=j);p=b.propose([job("a"),job("b")]);b.cancel("b")
            self.mesh.cpu["a"]=95
            replacement,new=b.replan()
            self.assertNotEqual(p["approval_digest"],new["approval_digest"])
            self.assertEqual([(x["job"],x["node"]) for x in new["placements"]],[("a","b")])
            with self.assertRaises(ValueError):b.execute(p["approval_digest"])
            with self.assertRaises(ValueError):replacement.execute(p["approval_digest"])
            self.assertFalse(self.mesh.calls)
            self.assertEqual(replacement.execute(new["approval_digest"])["results"][0]["state"],"COMPLETED")
    def test_private_directory_and_single_owner(self):
        self.path.mkdir(mode=0o755)
        with self.assertRaises(JournalError):BatchJournal(self.path)
        self.path.chmod(0o700)
        with BatchJournal(self.path):
            with self.assertRaises(JournalError):BatchJournal(self.path)
    def test_second_active_batch_rejected(self):
        with BatchJournal(self.path) as j:
            Batch(self.mesh,journal=j).propose([job("a")])
            with self.assertRaises(JournalError):Batch(self.mesh,journal=j).propose([job("b")])
            self.assertFalse(self.mesh.calls)
