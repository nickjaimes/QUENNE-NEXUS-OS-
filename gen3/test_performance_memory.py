import copy,json,tempfile,unittest
from pathlib import Path
from unittest.mock import patch
import performance_memory as pm
import multiworkload_intelligence as mw

class MemoryTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):cls.profile=mw.calibrate()
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();self.path=Path(self.tmp.name)/"memory.db"
        self.m=pm.Memory(self.path,create=True);self.m.initialize(self.profile)
    def tearDown(self):self.m.close();self.tmp.cleanup()
    def candidate(self):
        p=copy.deepcopy(self.profile);key="probability:16"
        p["payload"]["choices"][key]=next(m for m in mw.METHODS if m!=p["payload"]["choices"][key])
        p["digest"]=mw.digest(p["payload"]);return p
    def propose(self,eligible=True):
        # Fault-injected gate for deterministic lifecycle tests, not benchmark evidence.
        with patch.object(pm,"compare_profiles",return_value={"eligible":eligible,"reason":"eligible" if eligible else "regression"}):
            return self.m.propose(self.candidate())
    def test_reopen_and_execute(self):
        self.m.close();self.m=pm.Memory(self.path)
        self.assertEqual(self.m.status()["active_version"],1)
        self.assertTrue(self.m.run("probability",[0,60,90,180])["quality_pass"])
    def test_rejected(self):
        p=self.propose(False);self.assertIsNone(p["approval"])
        with self.assertRaises(ValueError):self.m.promote(p["version"],"wrong")
        self.assertEqual(self.m.status()["active_version"],1)
    def test_promote_rollback_and_stale(self):
        p=self.propose();q=self.propose()
        with self.assertRaises(ValueError):self.m.promote(p["version"],"wrong")
        self.m.promote(p["version"],p["approval"])
        with self.assertRaises(ValueError):self.m.promote(p["version"],p["approval"])
        with self.assertRaises(ValueError):self.m.promote(q["version"],q["approval"])
        approval=self.m.rollback_preview()["approval"]
        with self.assertRaises(ValueError):self.m.rollback("wrong")
        self.assertEqual(self.m.rollback(approval),1)
        with self.assertRaises(ValueError):self.m.promote(q["version"],q["approval"])
        with self.assertRaises(ValueError):self.m.rollback(approval)
        self.assertEqual(self.m.status()["active_version"],1)
    def test_monitor(self):
        p=self.propose();self.m.promote(p["version"],p["approval"])
        with patch.object(pm,"compare_profiles",return_value={"regression":True,"quality_pass":True}):
            self.assertTrue(self.m.monitor()["regression"])
        self.assertEqual(self.m.status()["active_version"],p["version"])
    def test_tampering(self):
        self.m.db.execute("UPDATE events SET body='{}' WHERE id=1")
        with self.assertRaises(ValueError):self.m.status()
    def test_real_identical_routes(self):
        g=pm.compare_profiles(self.profile,self.profile,20400101)
        self.assertTrue(g["quality_pass"]);self.assertFalse(g["eligible"]);self.assertEqual(g["reason"],"no_route_change")
        self.assertEqual(len(g["contexts"]),8)
    def test_invalid_profile(self):
        p=copy.deepcopy(self.profile);p["digest"]="fake"
        with self.assertRaises(ValueError):self.m.propose(p)
        self.assertEqual(len(self.m.status()["events"]),1)
if __name__=="__main__":unittest.main()
