import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from lifecycle import cpu_usage,memory_snapshot,process_usage,process_snapshot,recommend,sample,runtime_report,update_report
from runtime import prepare,select

class LifecycleTests(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory();self.root=Path(self.temp.name)/"runtimes"
    def tearDown(self):self.temp.cleanup()
    def test_cpu_delta(self):
        self.assertEqual(cpu_usage((100,70),(200,110)),60.0)
        with self.assertRaises(ValueError):cpu_usage((100,70),(100,70))
    def test_memory(self):
        proc=Path(self.temp.name);(proc/"meminfo").write_text("MemTotal: 1000 kB\nMemAvailable: 250 kB\n")
        self.assertEqual(memory_snapshot(proc)["usedPercent"],75)
    def test_process_counter_and_reuse(self):
        before={"ticks":100,"start":20,"rssBytes":400};after={"ticks":150,"start":20,"rssBytes":500}
        self.assertEqual(process_usage(before,after,.5,100)["cpuPercentOneCore"],100)
        with self.assertRaises(ValueError):process_usage(before,{**after,"start":21},.5,100)
    def test_foreign_process_rejected(self):
        p=Path(self.temp.name)/"123";p.mkdir();(p/"status").write_text("Uid: 42 42 42 42\n")
        with self.assertRaises(PermissionError):process_snapshot(123,Path(self.temp.name),uid=43)
    def test_recommendations(self):
        r=recommend(86,86,92,"quantum");self.assertEqual(len(r["pressure"]),3);self.assertFalse(r["automaticChanges"]);self.assertIn("Classical simulator",r["route"])
        self.assertEqual(recommend(10,10,10,"general")["pressure"],[])
        with self.assertRaises(ValueError):recommend(float("nan"),1,1,"general")
    def test_actual_local_sample(self):
        r=sample(.1,pid=os.getpid(),disk_path=Path(self.temp.name))
        self.assertTrue(0<=r["cpuUsedPercent"]<=100)
        self.assertEqual(r["source"],"linux-local")
        self.assertEqual(r["process"]["pid"],os.getpid())
    def test_lifecycle_states(self):
        a,b,c="a"*40,"b"*40,"c"*40
        prepare("demo",a,self.root);prepare("demo",b,self.root);select("demo",b,self.root);(self.root/"demo"/c).mkdir()
        r=runtime_report("demo",self.root)
        self.assertEqual(r["selectedCommit"],b)
        self.assertEqual([v["state"] for v in r["versions"]],["prepared","selected","incomplete"])
        self.assertTrue(all(v["running"] is None for v in r["versions"]))
    def test_missing_no_creation(self):
        self.assertEqual(runtime_report("demo",self.root)["versions"],[])
        self.assertFalse(self.root.exists())
    def test_update_different_not_approved(self):
        a="a"*40;b="b"*40
        prepare("demo",a,self.root);select("demo",a,self.root)
        r=update_report("demo",self.root,lambda _:{"commit":b})
        self.assertEqual(r["status"],"Different commit; review required")
        self.assertFalse(r["approved"]);self.assertFalse(r["installed"])
    def test_symlink_rejected(self):
        self.root.mkdir();(self.root/"demo").symlink_to(Path(self.temp.name))
        with self.assertRaises(ValueError):runtime_report("demo",self.root)
    def test_missing_process_nonfatal(self):
        r=sample(.1,pid=2147483647,disk_path=Path(self.temp.name))
        self.assertIsNone(r["process"]);self.assertTrue(r["processError"])
if __name__=="__main__":unittest.main()
