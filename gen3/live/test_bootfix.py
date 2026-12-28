import tempfile
import unittest
from pathlib import Path
from bootfix import patch_isolinux,patch_grub,apply
from smoke import marker,observed,command
class BootRepairTests(unittest.TestCase):
    def test_finite_bios(self):
        self.assertIn("timeout 50",patch_isolinux("include menu.cfg\ntimeout 0\n"))
    def test_ambiguous_deny(self):
        with self.assertRaises(ValueError):patch_isolinux("timeout 0\ntimeout 20")
    def test_grub(self):
        self.assertIn("set timeout=5",patch_grub("set default=0"))
        self.assertIn("set timeout=5",patch_grub("set timeout=-1\n"))
    def test_copy(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d);source=root/"templates";work=root/"build"
            for folder,name,content in [("isolinux","isolinux.cfg","timeout 0"),("grub-pc","config.cfg","set default=0")]:
                path=source/folder/name;path.parent.mkdir(parents=True);path.write_text(content)
            apply(work,source)
            self.assertIn("timeout 50",(work/"config/bootloaders/isolinux/isolinux.cfg").read_text())
            self.assertEqual((source/"isolinux/isolinux.cfg").read_text(),"timeout 0")
    def test_firmware_exact(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/"log";p.write_bytes(marker("bios")+b"\r\n")
            self.assertTrue(observed(p,"bios"));self.assertFalse(observed(p,"uefi"))
            p.write_bytes(b"echo "+marker("bios")+b"\n");self.assertFalse(observed(p,"bios"))
    def test_qmp(self):
        c=command("iso","log","bios",qmp="socket");self.assertIn("-qmp",c);self.assertNotIn("-drive",c)
if __name__=="__main__":unittest.main()
