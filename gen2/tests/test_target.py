import contextlib
import io
import json
import unittest
from unittest.mock import patch
from validate_target import main

class TargetTests(unittest.TestCase):
    def test_default_requires_explicit_authorization(self):
        with contextlib.redirect_stderr(io.StringIO()), self.assertRaises(SystemExit):
            main([])

    def test_model_requires_separate_authorization(self):
        with contextlib.redirect_stderr(io.StringIO()), self.assertRaises(SystemExit):
            main(["--run", "--model", "example"])

    def test_real_local_cpu_no_model(self):
        with contextlib.redirect_stdout(io.StringIO()) as out:
            self.assertEqual(main(["--run"]), 0)
        report = json.loads(out.getvalue())
        self.assertEqual(report["cpu"]["state"], "COMPLETED")
        self.assertGreater(report["cpu"]["result"]["iterations"], 0)
        self.assertEqual(report["model"]["state"], "NOT_REQUESTED")
        self.assertFalse(report["stable_release_certified"])

    def test_failed_cpu_evidence_returns_nonzero(self):
        with patch("validate_target.approved_observation", return_value={"state":"FAILED","result":None}):
            with contextlib.redirect_stdout(io.StringIO()) as out:
                self.assertEqual(main(["--run"]), 1)
        self.assertEqual(json.loads(out.getvalue())["cpu"]["state"], "FAILED")
