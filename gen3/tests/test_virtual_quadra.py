"""Mathematical and governance acceptance tests for all four virtual engines."""
import copy
import json
from pathlib import Path
import subprocess
import sys
import threading
import unittest
from unittest.mock import patch
ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/"gen3"))
from virtual_engines import execute_kernel
from virtual_quadra import ControlPlane,capabilities,checked_jobs

DEMO=ROOT/"gen3/examples/virtual-quadra.json"
def jobs():return json.loads(DEMO.read_text())

class KernelTests(unittest.TestCase):
    def test_integer_matrix_exact(self):
        r=execute_kernel("binary.matmul",jobs()[0]["parameters"])
        self.assertEqual(r["matrix"],[[19,22],[43,50]])
        self.assertEqual(r["scalar_products"],8)
    def test_matrix_rectangular_and_sign(self):
        r=execute_kernel("binary.matmul",{"left":[[-2,3,4]],"right":[[3],[1],[-2]]})
        self.assertEqual(r["matrix"],[[-11]])
    def test_quantum_ghz_normalization_seed(self):
        p=jobs()[1]["parameters"]
        r=execute_kernel("quantum.entangle",p)
        self.assertEqual(r,execute_kernel("quantum.entangle",p))
        self.assertEqual(r["probability_sum"],1)
        self.assertEqual(r["probabilities"]["000"],.5)
        self.assertEqual(r["probabilities"]["111"],.5)
        self.assertEqual(set(r["counts"]),{"000","111"})
        self.assertEqual(sum(r["counts"].values()),1024)
    def test_quantum_rotation_boundaries_and_partial(self):
        p=jobs()[1]["parameters"]
        for angle,expected in [(0,0),(60,.25),(180,1)]:
            r=execute_kernel("quantum.entangle",dict(p,angle_deg=angle,qubits=5))
            self.assertAlmostEqual(r["probabilities"]["11111"],expected)
            self.assertEqual(r["probability_sum"],1)
    def test_optical_equal_split(self):
        r=execute_kernel("photonic.interferometer",jobs()[2]["parameters"])
        self.assertEqual(r["intensities"],[.5,.5])
        self.assertEqual(r["input_normalized_power"],1)
        self.assertEqual(r["power_residual"],0)
    def test_optical_phase_interference(self):
        p={"inputs":[[1000,0],[1000,0]],"stages":[{"a":0,"b":1,"mix_deg":45,"phase_deg":0}]}
        self.assertEqual(execute_kernel("photonic.interferometer",p)["intensities"],[2,0])
        p["stages"][0]["phase_deg"]=180
        self.assertEqual(execute_kernel("photonic.interferometer",p)["intensities"],[0,2])
    def test_multichannel_optical_conservation(self):
        p={"inputs":[[600,800],[1000,0],[0,-500]],"stages":[
            {"a":0,"b":1,"mix_deg":31,"phase_deg":19},
            {"a":1,"b":2,"mix_deg":73,"phase_deg":-86},
            {"a":0,"b":2,"mix_deg":64,"phase_deg":13}]*10}
        r=execute_kernel("photonic.interferometer",p)
        self.assertAlmostEqual(r["input_normalized_power"],2.25)
        self.assertAlmostEqual(r["output_normalized_power"],2.25)
        self.assertEqual(r["power_residual"],0)
    def test_spiking_delayed_synapses(self):
        p=jobs()[3]["parameters"];r=execute_kernel("neuromorphic.spiking_network",p)
        self.assertEqual(r["spike_counts"],[20,19])
        self.assertEqual(r["spike_steps"][1],list(range(1,20)))
    def test_spiking_inhibition_and_zero_drive(self):
        p=jobs()[3]["parameters"]
        self.assertEqual(execute_kernel("neuromorphic.spiking_network",dict(p,drives=[0,0]))["spike_counts"],[0,0])
        r=execute_kernel("neuromorphic.spiking_network",dict(p,drives=[100,100],weights=[[0,0],[-100,0]]))
        self.assertEqual(r["spike_counts"],[20,1])
    def test_bounds_and_schema(self):
        invalid=[
            ("binary.matmul",{"left":[[1,2]],"right":[[1]]}),
            ("binary.matmul",{"left":[[True]],"right":[[1]]}),
            ("quantum.entangle",dict(jobs()[1]["parameters"],qubits=6)),
            ("quantum.entangle",dict(jobs()[1]["parameters"],shots=4097)),
            ("photonic.interferometer",{"inputs":[[1,0],[1,0]],"stages":[{"a":0,"b":0,"mix_deg":45,"phase_deg":0}]}),
            ("photonic.interferometer",dict(jobs()[2]["parameters"],stages=jobs()[2]["parameters"]["stages"]*33)),
            ("neuromorphic.spiking_network",dict(jobs()[3]["parameters"],steps=501)),
            ("neuromorphic.spiking_network",dict(jobs()[3]["parameters"],weights=[[1]])),
        ]
        for op,p in invalid:
            with self.subTest(op=op,p=p):
                with self.assertRaises(ValueError):execute_kernel(op,p)

class ControllerTests(unittest.TestCase):
    def test_all_four_approved(self):
        c=ControlPlane();p=c.propose(jobs())
        self.assertFalse(p["execution_authorized"])
        self.assertEqual(set(c.status()["states"].values()),{"PROPOSED"})
        with patch("virtual_quadra.execute_kernel",wraps=execute_kernel) as kernel:
            with self.assertRaises(ValueError):c.execute("wrong")
            kernel.assert_not_called()
            r=c.execute(p["approval_digest"])
            self.assertEqual(kernel.call_count,4)
        self.assertEqual(r["summary"],dict.fromkeys(("binary","quantum","photonic","neuromorphic"),1))
        self.assertFalse(r["physical_acceleration_verified"])
        self.assertFalse(r["speedup_verified"])
        self.assertTrue(all(x["state"]=="COMPLETED" for x in r["results"]))
        with self.assertRaises(ValueError):c.execute(p["approval_digest"])
    def test_plan_copy_digest_and_priority(self):
        c=ControlPlane();items=jobs();p=c.propose(items[::-1])
        original=p["approval_digest"];p["jobs"][0]["parameters"]["left"][0][0]=1000
        items[0]["parameters"]["left"][0][0]=1000
        r=c.execute(original)
        self.assertEqual(r["results"][0]["result"]["matrix"],[[19,22],[43,50]])
        self.assertEqual([x["engine"] for x in r["results"]],["binary","quantum","photonic","neuromorphic"])
    def test_expired_approval(self):
        now=[0];c=ControlPlane(clock=lambda:now[0]);p=c.propose(jobs());now[0]=60
        with patch("virtual_quadra.execute_kernel") as kernel:
            with self.assertRaises(ValueError):c.execute(p["approval_digest"])
            kernel.assert_not_called()
    def test_changes_require_different_approval(self):
        a=ControlPlane();b=ControlPlane();p=a.propose(jobs());other=b.propose(jobs())
        self.assertNotEqual(p["approval_digest"],other["approval_digest"])
        with self.assertRaises(ValueError):b.execute(p["approval_digest"])
    def test_cancel_before_execution(self):
        c=ControlPlane();p=c.propose(jobs());self.assertTrue(c.cancel("photonic"))
        r=c.execute(p["approval_digest"])
        self.assertEqual(r["summary"]["photonic"],0)
        self.assertEqual(c.status()["states"]["photonic"],"CANCELLED_BEFORE_EXECUTION")
        self.assertFalse(c.cancel("binary"))
    def test_failure_stops_other_work(self):
        c=ControlPlane();p=c.propose(jobs())
        with patch("virtual_quadra.execute_kernel",side_effect=RuntimeError("fixture")) as kernel:
            r=c.execute(p["approval_digest"])
        self.assertEqual(kernel.call_count,1)
        self.assertEqual([v["state"] for v in r["results"]],["FAILED"]+["SKIPPED_AFTER_FAILURE"]*3)
    def test_expiry_during_batch(self):
        now=[0];c=ControlPlane(clock=lambda:now[0]);p=c.propose(jobs())
        def kernel(*args):
            now[0]=61
            return execute_kernel(*args)
        with patch("virtual_quadra.execute_kernel",side_effect=kernel) as f:r=c.execute(p["approval_digest"])
        self.assertEqual(f.call_count,1)
        self.assertEqual([v["state"] for v in r["results"]],["COMPLETED"]+["EXPIRED_BEFORE_EXECUTION"]*3)
    def test_concurrent_approval_single_use(self):
        c=ControlPlane();p=c.propose(jobs());started=threading.Event();release=threading.Event();results=[]
        def kernel(*args):
            started.set()
            if not release.wait(2):raise RuntimeError("test timed out")
            return execute_kernel(*args)
        with patch("virtual_quadra.execute_kernel",side_effect=kernel):
            t=threading.Thread(target=lambda:results.append(c.execute(p["approval_digest"])))
            t.start()
            try:
                self.assertTrue(started.wait(2))
                with self.assertRaises(ValueError):c.execute(p["approval_digest"])
                self.assertFalse(c.cancel("binary"))
                self.assertTrue(c.cancel("photonic"))
            finally:release.set();t.join(3)
        self.assertFalse(t.is_alive())
        self.assertEqual(results[0]["summary"]["photonic"],0)
    def test_invalid_envelopes(self):
        for items in ([],jobs()*5,[dict(jobs()[0],operation="shell")],[dict(jobs()[0],x="extra")],
                      [jobs()[0],jobs()[0]],[dict(jobs()[0],priority=True)]):
            with self.assertRaises(ValueError):checked_jobs(items)
    def test_capabilities_truthful(self):
        r=capabilities()
        self.assertEqual(len(r["engines"]),4)
        self.assertFalse(r["distributed_execution"])
        self.assertTrue(all(not v["physical_specialized_hardware_verified"] for v in r["engines"]))
    def test_cli_capabilities_and_refused_approval(self):
        cmd=[sys.executable,str(ROOT/"gen3/virtual_quadra.py")]
        r=subprocess.run(cmd+["--capabilities"],capture_output=True,text=True,timeout=5)
        self.assertEqual(r.returncode,0)
        self.assertEqual(len(json.loads(r.stdout)["engines"]),4)
        r=subprocess.run(cmd+["--jobs",str(DEMO)],input="wrong\n",capture_output=True,text=True,timeout=5)
        self.assertNotEqual(r.returncode,0)
        self.assertIn("Approval digest mismatch",r.stderr)
    def test_cli_approved_full_suite(self):
        cmd=[sys.executable,str(ROOT/"gen3/virtual_quadra.py"),"--jobs",str(DEMO)]
        proc=subprocess.Popen(cmd,stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=subprocess.PIPE,text=True)
        try:
            lines=[]
            for line in proc.stdout:
                lines.append(line)
                if line=="}\n":break
            p=json.loads("".join(lines))
            out,err=proc.communicate(p["approval_digest"]+"\n",timeout=5)
            self.assertEqual(proc.returncode,0,err)
            r=json.loads(out[out.index("{"):])
            self.assertEqual(sum(r["summary"].values()),4)
        finally:
            if proc.poll() is None:proc.kill();proc.communicate()

if __name__=="__main__":unittest.main()
