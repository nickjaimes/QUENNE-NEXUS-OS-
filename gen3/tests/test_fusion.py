import copy
import json
from pathlib import Path
import sys
import unittest
from unittest.mock import patch
ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/"gen3"))
from fusion import run_fusion,FusionController,CAPS
BASE={"signal_a":80,"signal_b":40,"profile":"balanced","seed":42}

class TestFusion(unittest.TestCase):
    def test_chain(self):
        r=run_fusion(BASE)
        self.assertEqual([s["engine"] for s in r["stages"]],["binary","photonic","quantum","neuromorphic"])
        self.assertEqual(r["transfers"]["binary_to_photonic"],[70,50])
        self.assertEqual(r["stages"][1]["parameters"]["inputs"],[[700,0],[500,0]])
        self.assertEqual(r["stages"][2]["parameters"]["angle_deg"],r["transfers"]["photonic_to_quantum"]["angle_deg"])
        self.assertEqual(r["stages"][3]["parameters"]["drives"],r["transfers"]["quantum_to_neuromorphic"]["drives"])
        self.assertAlmostEqual(r["summary"]["optical_power_residual"],0)
        self.assertEqual(r["summary"]["quantum_probability_sum"],1)
        self.assertFalse(r["physical_acceleration_verified"])
    def test_profiles_and_routes(self):
        for profile,(shots,steps,qubits) in CAPS.items():
            lo=run_fusion(dict(BASE,profile=profile,signal_a=50,signal_b=50))["route"]
            hi=run_fusion(dict(BASE,profile=profile,signal_a=100,signal_b=0))["route"]
            self.assertEqual((lo["shots"],lo["steps"],lo["qubits"],lo["mix_deg"]),(shots//2,steps//2,2,45))
            self.assertEqual((hi["shots"],hi["steps"],hi["qubits"],hi["mix_deg"]),(shots,steps,qubits,30))
    def test_zero_signal(self):
        r=run_fusion(dict(BASE,signal_a=0,signal_b=0))
        self.assertEqual(r["summary"]["spike_counts"],[0,0])
        self.assertEqual(r["transfers"]["photonic_to_quantum"]["port_b_power_fraction"],0)
    def test_real_data_changes_output(self):
        a=run_fusion(BASE);b=run_fusion(dict(BASE,signal_a=0,signal_b=100))
        self.assertNotEqual(a["transfers"]["quantum_to_neuromorphic"],b["transfers"]["quantum_to_neuromorphic"])
    def test_seed_determinism(self):
        self.assertEqual(run_fusion(BASE)["stages"][2]["result"],run_fusion(BASE)["stages"][2]["result"])
    def test_strict_bounds(self):
        for p in [dict(BASE,signal_a=-1),dict(BASE,signal_b=True),dict(BASE,profile="fast"),dict(BASE,seed=2**31),dict(BASE,command="shell")]:
            with self.assertRaises(ValueError):run_fusion(p)
    def test_digest_and_mutation(self):
        c=FusionController();p=copy.deepcopy(BASE);plan=c.propose(p);p["signal_a"]=0;plan["inputs"]["signal_a"]=0
        with patch("fusion.run_fusion",wraps=run_fusion) as f:
            with self.assertRaises(ValueError):c.execute("wrong")
            f.assert_not_called()
            r=c.execute(plan["approval_digest"]);self.assertEqual(r["inputs"],BASE)
        with self.assertRaises(ValueError):c.execute(plan["approval_digest"])
    def test_expiry(self):
        now=[0];c=FusionController(clock=lambda:now[0]);p=c.propose(BASE);now[0]=60
        with self.assertRaises(ValueError):c.execute(p["approval_digest"])
    def test_stage_failure_no_fallback(self):
        with patch("fusion.execute_kernel",side_effect=RuntimeError("fixture")) as f:
            with self.assertRaises(RuntimeError):run_fusion(BASE)
            self.assertEqual(f.call_count,1)
    def test_mid_pipeline_expiry(self):
        now=[0];c=FusionController(clock=lambda:now[0]);p=c.propose(BASE)
        from virtual_engines import execute_kernel
        def slow(*args):
            now[0]=61;return execute_kernel(*args)
        with patch("fusion.execute_kernel",side_effect=slow) as f:
            with self.assertRaises(ValueError):c.execute(p["approval_digest"])
            self.assertEqual(f.call_count,1)
if __name__=="__main__":unittest.main()
