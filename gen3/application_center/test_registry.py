import unittest
from registry import validate_register,reconcile
from native_launch import launch_plan,execute
from unittest.mock import patch,Mock
import json
CAT={"owner":"nickjaimes","repositories":[{"id":"1","name":"Renamed","status":"Source available"},{"id":"2","name":"Unused","status":"Empty"}]}
REG={"schema":"quenne-official-register-v1","records":[{"number":187,"title":"Original","kind":"Python","repositoryId":"1"},{"number":188,"title":"New","repositoryId":None},{"number":190,"title":"Unavailable","repositoryId":"9"}]}
IMAGE="registry.example.org/app@sha256:"+"a"*64
class RegistryTests(unittest.TestCase):
    def test_exact_id(self):
        r=reconcile(REG,CAT)
        self.assertEqual((r["officialRecords"],r["mappedRecords"],r["unmappedRecords"],r["notInPublicCatalog"],r["unlinkedPublicRepositories"]),(3,1,1,1,1))
        self.assertEqual(r["records"][0]["repository"],"Renamed")
        self.assertEqual(r["nativeVerified"],0)
    def test_duplicate_and_invalid(self):
        for row in [{"number":187,"title":"Duplicate"},{"number":True,"title":"Boolean"},{"number":4,"title":"Name","repositoryId":1},{"number":4,"title":"Name","repositoryId":"0"},{"number":4,"title":"Name","kind":"Executable"}]:
            with self.assertRaises(ValueError):validate_register({**REG,"records":[*REG["records"],row]})
    def test_empty_register(self):
        self.assertEqual(reconcile({**REG,"records":[]},CAT)["officialRecords"],0)
    def test_no_fuzzy_match(self):
        r=reconcile({**REG,"records":[{"number":4,"title":"Renamed"}]},CAT)
        self.assertEqual(r["mappedRecords"],0)
class LaunchTests(unittest.TestCase):
    def test_pinned_plan(self):
        argv=launch_plan(IMAGE)
        for flag in ["--remote=false","--network=none","--pull=never","--read-only","--cap-drop=ALL","--pids-limit=128","--memory=512m","--cpus=1","--timeout=60","--image-volume=ignore","--systemd=false","--cgroups=enabled"]:
            self.assertIn(flag,argv)
        self.assertEqual(argv[-1],IMAGE)
    def test_injection_rejected(self):
        for image in ["--privileged","registry.example.org/app:latest",IMAGE+";id","app/test@sha256:"+"a"*64]:
            with self.assertRaises(ValueError):launch_plan(image)
    @patch("native_launch.os.geteuid",return_value=1000)
    def test_requires_approval(self,_):
        runner=Mock()
        with self.assertRaises(ValueError):execute(IMAGE,runner=runner)
        runner.assert_not_called()
    @patch("native_launch.os.geteuid",return_value=0)
    def test_root_refused(self,_):
        runner=Mock()
        with self.assertRaises(ValueError):execute(IMAGE,approved=True,runner=runner)
        runner.assert_not_called()
    @patch("native_launch.os.geteuid",return_value=1000)
    def test_rootless_required(self,_):
        runner=Mock(return_value=Mock(stdout=json.dumps({"host":{"security":{"rootless":False},"cgroupVersion":"v2","cgroupControllers":["cpu","memory","pids"]}})))
        with self.assertRaises(ValueError):execute(IMAGE,approved=True,runner=runner)
        self.assertEqual(runner.call_count,1)
    @patch("native_launch.os.geteuid",return_value=1000)
    def test_missing_cgroup_controllers_refused(self,_):
        runner=Mock(return_value=Mock(stdout=json.dumps({"host":{"security":{"rootless":True},"cgroupVersion":"v2","cgroupControllers":["memory"]}})))
        with self.assertRaises(ValueError):execute(IMAGE,approved=True,runner=runner)
        self.assertEqual(runner.call_count,1)
    @patch("native_launch.os.geteuid",return_value=1000)
    def test_approved_command_handoff(self,_):
        runner=Mock(side_effect=[Mock(stdout=json.dumps({"host":{"security":{"rootless":True},"cgroupVersion":"v2","cgroupControllers":["cpu","memory","pids"]}})),Mock(returncode=7)])
        self.assertEqual(execute(IMAGE,approved=True,runner=runner),7)
        self.assertEqual(runner.call_args.args[0],launch_plan(IMAGE))
if __name__=="__main__":unittest.main()
