import unittest
import practical_benchmarks as pb
class PracticalTests(unittest.TestCase):
    def test_binary(self): self.assertEqual(pb.binary_workload(),pb.binary_reference())
    def test_photonic(self):
        for run,ref in zip(pb.photon_workload(),pb.photon_reference()):
            self.assertAlmostEqual(run["intensities"][1],ref,places=10)
            self.assertAlmostEqual(run["power_residual"],0,places=10)
    def test_quantum(self):
        for run,ref in zip(pb.quantum_workload(),pb.quantum_reference()):
            self.assertAlmostEqual(run["probabilities"]["111"],ref,places=10)
            self.assertEqual(sum(run["counts"].values()),4096)
            self.assertLess(abs(run["counts"].get("111",0)/4096-ref),.04)
    def test_neuromorphic(self): self.assertEqual(pb.neuro_workload(),pb.neuro_reference())
    def test_fusion(self):
        rows=pb.results()
        self.assertTrue(all(row["passed"] for row in rows),rows)
        self.assertEqual(len(rows),5)
    def test_custom_application(self):
        r=pb.run_application({"pairs":[[100,100],[800,0]],"angles_deg":[90],"drives":[0,60]})
        self.assertEqual(r["smoothed_pairs"],[[100,100],[600,200]])
        self.assertAlmostEqual(r["differential_intensity"][1],.32)
        self.assertEqual([x["event"] for x in r["sustained_event_detector"]],[False,True])
        self.assertAlmostEqual(r["probability_scenarios"][0]["theoretical"],.5)
        for v in (True, -1, 1001):
            self.assertRaises(ValueError,pb.run_application,{"pairs":[[v,0]],"angles_deg":[90],"drives":[60]})
    def test_report(self):
        report=pb.report(5)
        self.assertTrue(report["all_passed"])
        for row in report["rows"]:
            t=row["timing"]
            self.assertEqual(len(t["samples_ms"]),5)
            self.assertGreater(t["median_ms"],0)
            self.assertGreaterEqual(t["p95_ms"],t["median_ms"])
        self.assertRaises(ValueError,pb.report,0)
if __name__=="__main__":unittest.main()
