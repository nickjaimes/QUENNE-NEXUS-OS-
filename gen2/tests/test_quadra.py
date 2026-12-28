"""Beta 4 tests: real binary worker and bounded classical research evidence."""
import json
import tempfile
import threading
import unittest
from pathlib import Path
from unittest.mock import patch
import test_alpha
from engine import Engine, PolicyError
from hardware import Hardware
from quadra import optical, run, validate
from resilience import WorkerError
from telemetry import Telemetry

PARAMS = dict(milliseconds=100, shots=1024, seed=42, tx_dbm=0, length_m=10000,
              loss_db_per_km_tenths=3, fixed_loss_db=2, sensitivity_dbm=-20, steps=100, drive=40)

class QuadraTests(unittest.TestCase):
    def test_strict_parameter_schema(self):
        for key, val in [("milliseconds", True), ("shots", 0), ("length_m", 100001),
                         ("tx_dbm", float("nan")), ("drive", 101)]:
            with self.subTest(key=key), self.assertRaises(ValueError):
                validate(dict(PARAMS, **{key: val}))
        for params in [dict(PARAMS, command="unsafe"), {}, None]:
            with self.assertRaises(ValueError): validate(params)

    def test_optical_budget_and_negative_margin(self):
        r = optical(PARAMS)
        self.assertEqual(r["fiber_loss_db"], 3)
        self.assertEqual(r["received_dbm"], -5)
        self.assertEqual(r["margin_db"], 15)
        self.assertTrue(r["within_assumed_budget"])
        self.assertFalse(optical(dict(PARAMS, sensitivity_dbm=-4))["within_assumed_budget"])
        self.assertFalse(r["physical_photonic_hardware"])

    def test_approved_workload_and_labels(self):
        with patch("engine.run_quadra", wraps=run) as workload:
            e = Engine(Telemetry(), test_alpha.FakeAdapter())
            try:
                j = e.propose("quadra_demo", PARAMS)
                self.assertEqual(j["state"], "PROPOSED")
                with self.assertRaises(PolicyError): e.approve(j["id"], "wrong")
                workload.assert_not_called()
                e.approve(j["id"], j["digest"])
                job = test_alpha.wait_for(e, j["id"])
                self.assertEqual(job["state"], "COMPLETED")
                r = job["result"]
                self.assertGreater(r["binary"]["observation"]["iterations"], 0)
                self.assertEqual(sum(r["quantum"]["counts"].values()), 1024)
                self.assertEqual(set(r["quantum"]["counts"]), {"00", "11"})
                self.assertEqual(r["photonic"]["margin_db"], 15)
                self.assertGreater(r["neuromorphic"]["spike_count"], 0)
                self.assertFalse(r["physical_hybrid_execution_verified"])
                self.assertFalse(r["cross_layer_speedup_verified"])
                self.assertNotIn("received_dbm", json.dumps(e.audit()))
                workload.assert_called_once()
                with self.assertRaises(PolicyError): e.approve(j["id"], j["digest"])
            finally: e.close()

    def test_cancel_before_first_stage(self):
        cancel = threading.Event(); cancel.set()
        with patch("quadra.cpu_trial") as cpu:
            with self.assertRaises(WorkerError): run(PARAMS, cancel)
            cpu.assert_not_called()

    def test_cancel_between_stages(self):
        cancel = threading.Event()
        def cpu(*args):
            cancel.set()
            return {}
        with patch("quadra.cpu_trial", side_effect=cpu), patch("quadra.quantum") as q:
            with self.assertRaises(WorkerError): run(PARAMS, cancel)
            q.assert_not_called()

    def test_missing_and_present_kernel_hints(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d); h=Hardware(root)
            self.assertEqual(h.sample()["kernel_device_candidates"]["compute_accelerator"], [])
            for rel in ["class/drm/card0","class/drm/renderD128","class/drm/card0-DP-1","class/accel/accel0"]:
                (root/rel).mkdir(parents=True)
            r=h.sample()
            self.assertEqual(r["kernel_device_candidates"],
                {"drm_card":["card0"],"drm_render":["renderD128"],"compute_accelerator":["accel0"]})
            self.assertFalse(r["accelerator_execution_verified"])
