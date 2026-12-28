import json
import tempfile
import unittest
from pathlib import Path
from prepare import prepare,CONFIG,NATIVE
from smoke import command
from hardware import inventory
class LiveTests(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory();self.root=Path(self.temp.name)
        self.src=self.root/"source"; self.work=self.root/"build"
        for f in NATIVE:
            p=self.src/f;p.parent.mkdir(parents=True,exist_ok=True);p.write_text("fixture")
        web=self.src/"gen3/software_center/web";web.mkdir()
        for n in ("index.html","desktop.mjs","test-desktop.mjs"): (web/n).write_text("fixture")
    def tearDown(self): self.temp.cleanup()
    def test_config(self):
        p=prepare(self.src,self.work);plan=json.loads((p/"quenne-build-plan.json").read_text())
        self.assertEqual(plan["config"],list(CONFIG));self.assertFalse(plan["installer"])
        self.assertIn("iso-hybrid",plan["config"])
    def test_stage(self):
        p=prepare(self.src,self.work)/"config/includes.chroot"
        for f in NATIVE:self.assertTrue((p/"opt/quenne"/f).is_file())
        self.assertTrue((p/"usr/local/bin/quenne-desktop").stat().st_mode&0o111)
        self.assertTrue((p/"opt/quenne/web/index.html").is_file())
        self.assertFalse((p/"opt/quenne/web/test-desktop.mjs").exists())
        self.assertTrue((p/"etc/systemd/system/graphical.target.wants/quenne-boot-probe.service").is_symlink())
    def test_existing_dir(self):
        self.work.mkdir();(self.work/"sentinel").write_text("keep")
        with self.assertRaises(ValueError):prepare(self.src,self.work)
        self.assertEqual((self.work/"sentinel").read_text(),"keep")
    def test_missing_source(self):
        (self.src/NATIVE[0]).unlink()
        with self.assertRaises(FileNotFoundError):prepare(self.src,self.work)
        self.assertFalse(self.work.exists())
    def test_root_rejected(self):
        with self.assertRaises(ValueError):prepare(self.src,self.src)
    def test_bios(self):
        c=command(Path("image.iso"),Path("serial.log"),"bios")
        self.assertIn("-cdrom",c);self.assertIn("-nic",c);self.assertNotIn("-hda",c);self.assertNotIn("-drive",c)
    def test_uefi(self):
        c=command(Path("image.iso"),Path("serial.log"),"uefi",Path("vars.fd"))
        self.assertEqual(c.count("-drive"),2);self.assertTrue(any("readonly=on" in a for a in c))
    def test_invalid_firmware(self):
        with self.assertRaises(ValueError):command("a","b","uefi")
    def test_hardware_fixture(self):
        sys=self.root/"sys";proc=self.root/"proc";proc.mkdir();(proc/"meminfo").write_text("MemTotal: 2048 kB\n")
        (sys/"firmware/efi").mkdir(parents=True);(sys/"bus/pci/devices/a").mkdir(parents=True);(sys/"block/vda").mkdir(parents=True)
        i=inventory(sys,proc);self.assertEqual(i["memory_kib"],2048);self.assertTrue(i["uefi_visible"]);self.assertEqual(i["block_device_names"],["vda"])
if __name__=="__main__":unittest.main()
