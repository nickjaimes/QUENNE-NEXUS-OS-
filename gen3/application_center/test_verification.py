import json
import subprocess
import tempfile
import unittest
from pathlib import Path
from unittest.mock import Mock
from verification import probe, container_plan, container_test, identity, main, TOKEN
ID="123456"; COMMIT="a"*40; IMAGE="registry.example.org/app@sha256:"+"b"*64

class VerificationTests(unittest.TestCase):
    def test_real_fixed_probe(self):
        r=probe()
        self.assertEqual(r["outcome"],"probe-pass")
        self.assertEqual(r["exitCode"],0)
        self.assertNotIn("repositoryId",r)
    def test_probe_requires_expected_output(self):
        r=probe(runner=Mock(return_value=Mock(returncode=0,stdout='{}')))
        self.assertEqual(r["outcome"],"probe-fail")
    def test_probe_timeout_no_pass(self):
        r=probe(runner=Mock(side_effect=subprocess.TimeoutExpired(["fixture"],10)))
        self.assertEqual(r["outcome"],"blocked-or-error")
        self.assertIsNone(r["exitCode"])
    def test_fixed_probe_command_isolated(self):
        run=Mock(return_value=Mock(returncode=0,stdout=json.dumps(TOKEN)))
        self.assertEqual(probe(runner=run)["outcome"],"probe-pass")
        self.assertEqual(run.call_args.args[0][1:4],["-I","-S","-c"])
        self.assertEqual(run.call_args.kwargs["env"],{})
        self.assertEqual(run.call_args.kwargs["timeout"],10)
    def test_plan_has_identity_and_limits(self):
        r=container_plan(ID,COMMIT,IMAGE)
        self.assertEqual(r["repositoryId"],ID)
        self.assertFalse(r["executed"])
        self.assertIn("--pull=never",r["argv"])
        self.assertEqual(r["imageBinding"],"operator-asserted")
    def test_invalid_identity(self):
        for args in [("0",COMMIT,IMAGE),(ID,"HEAD",IMAGE),(ID,COMMIT,IMAGE+";id")]:
            with self.assertRaises(ValueError):identity(*args)
    def test_no_approval_no_launch(self):
        launcher=Mock()
        with self.assertRaises(ValueError):container_test(ID,COMMIT,IMAGE,launcher=launcher)
        launcher.assert_not_called()
    def test_container_exit_semantics(self):
        for code,expected in [(0,"exit-zero"),(1,"exit-nonzero"),(125,"engine-or-command-error"),(126,"engine-or-command-error"),(127,"engine-or-command-error"),(-9,"exit-nonzero")]:
            launcher=Mock(return_value=code)
            r=container_test(ID,COMMIT,IMAGE,approved=True,launcher=launcher)
            self.assertEqual((r["outcome"],r["exitCode"],r["commit"]),(expected,code,COMMIT))
            launcher.assert_called_once_with(IMAGE,approved=True)
    def test_container_guard_errors_fail_closed(self):
        r=container_test(ID,COMMIT,IMAGE,approved=True,launcher=Mock(side_effect=ValueError("No delegated controller")))
        self.assertEqual(r["outcome"],"blocked-or-error")
        self.assertIsNone(r["exitCode"])
    def test_real_probe_file_exclusive(self):
        with tempfile.TemporaryDirectory() as directory:
            p=Path(directory)/"report.json"
            self.assertEqual(main(["probe","--output",str(p)]),0)
            self.assertEqual(json.loads(p.read_text())["outcome"],"probe-pass")
            before=p.read_bytes()
            with self.assertRaises(SystemExit):main(["probe","--output",str(p)])
            self.assertEqual(p.read_bytes(),before)
if __name__=="__main__":unittest.main()
