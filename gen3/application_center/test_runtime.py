import tempfile
import unittest
from pathlib import Path
import subprocess
from runtime import prepare,select,list_versions,container_plan

class RuntimeTests(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory();self.root=Path(self.temp.name)/"runtimes"
    def tearDown(self):self.temp.cleanup()
    def test_real_empty_runtime_and_selection(self):
        a="a"*40;b="b"*40
        result=prepare("Demo",a,self.root)
        self.assertEqual(result["packagesInstalled"],0)
        env=self.root/"demo"/a/"venv"
        self.assertEqual(subprocess.check_output([str(env/"bin/python"),"-I","-c","import importlib.util; print(importlib.util.find_spec('pip') is None)"],text=True).strip(),"True")
        prepare("Demo",b,self.root)
        self.assertEqual(len(list_versions("Demo",self.root)),2)
        self.assertEqual(select("Demo",b,self.root)["commit"],b)
        self.assertEqual(select("Demo",a,self.root)["commit"],a)
        self.assertTrue((self.root/"demo"/b/"venv"/"pyvenv.cfg").is_file())
    def test_reject_duplicate(self):
        prepare("demo","a"*40,self.root)
        with self.assertRaises(ValueError):prepare("demo","a"*40,self.root)
    def test_reject_incomplete(self):
        p=self.root/"demo"/("a"*40);p.mkdir(parents=True)
        with self.assertRaises(ValueError):select("demo","a"*40,self.root)
    def test_path_injection(self):
        with self.assertRaises(ValueError):prepare("../bad","a"*40,self.root)
    def test_symlink_rejected(self):
        self.root.mkdir();(self.root/"demo").symlink_to(Path(self.temp.name))
        with self.assertRaises(ValueError):prepare("demo","a"*40,self.root)
    def test_container_plan(self):
        p=container_plan("registry.example/project/image@sha256:"+"a"*64)
        self.assertIn("--network=none",p["argv"]);self.assertIn("--pull=never",p["argv"]);self.assertFalse(p["executed"])
    def test_unpinned_rejected(self):
        with self.assertRaises(ValueError):container_plan("registry.example/project/image:latest")
if __name__=="__main__":unittest.main()
