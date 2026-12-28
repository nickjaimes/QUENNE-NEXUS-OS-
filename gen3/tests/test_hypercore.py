import copy
import sys
import unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from hypercore import plan

def node(id,cpu=10,**kw):
    return dict(id=id,online=True,busy=False,observed_at=100,cpu_percent=cpu,
                total_mib=8192,available_mib=6144,capabilities=["cpu_trial","model_chat"]) | kw

def job(id,priority=3,memory=1000,kind="cpu_trial"):
    return dict(id=id,priority=priority,memory_mib=memory,kind=kind)

class Planning(unittest.TestCase):
    def test_priority_and_single_slot(self):
        r=plan([node("a"),node("b",20)],[job("low",1),job("high",5),job("middle",3)],100)
        self.assertEqual([(x["job"],x["node"]) for x in r["placements"]],[("high","a"),("middle","b")])
        self.assertEqual(r["deferred"][0]["job"],"low")
        self.assertFalse(r["execution_authorized"])
    def test_busy_offline_stale_and_high_pressure(self):
        r=plan([node("a",busy=True),node("b",online=False),node("c",observed_at=60),node("d",90)],[job("x")],100)
        self.assertEqual(len(r["excluded_nodes"]),4)
        self.assertFalse(r["placements"])
    def test_memory_reserve(self):
        r=plan([node("a",available_mib=2000)],[job("x",memory=500)],100)
        self.assertFalse(r["placements"])
    def test_capability_gate(self):
        r=plan([node("a",capabilities=["cpu_trial"])],[job("x",kind="model_chat")],100)
        self.assertFalse(r["placements"])
    def test_snapshot_age_future_or_unknown(self):
        r=plan([node("a",observed_at=101),node("b",cpu=None)],[job("x")],100)
        self.assertFalse(r["placements"])
    def test_digest_deterministic_and_input_unmodified(self):
        ns=[node("a"),node("b")];js=[job("x"),job("y")];before=copy.deepcopy((ns,js))
        a=plan(ns,js,100);b=plan(ns[::-1],js[::-1],100)
        self.assertEqual(a["plan_sha256"],b["plan_sha256"])
        self.assertEqual((ns,js),before)
        self.assertFalse(a["telemetry_authenticated_by_planner"])
    def test_reject_malformed_and_duplicate(self):
        for nodes,jobs in [([node("a"),node("a")],[job("x")]),([node("a",cpu=float("nan"))],[job("x")]),
                           ([node("a")],[dict(job("x"),prompt="forbidden")]),([node("a")],[job("x",memory=True)])]:
            with self.assertRaises(ValueError):plan(nodes,jobs,100)
    def test_capacity_bounds(self):
        with self.assertRaises(ValueError):plan([node(str(x)) for x in range(5)],[job("x")],100)
        with self.assertRaises(ValueError):plan([node("a")],[job(str(x)) for x in range(17)],100)
