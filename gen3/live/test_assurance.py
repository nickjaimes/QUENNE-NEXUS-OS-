import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from boot_contract import VERSION,marker
from prepare import PROBE
from assurance import inventory,receipt,write_report

class AssuranceTests(unittest.TestCase):
    def test_guest_protocol_matches(self):
        self.assertIn(marker("bios").decode().replace("bios","%s"),PROBE)
        self.assertIn("v"+VERSION,PROBE)
        self.assertNotIn("beta.6.1",PROBE)
    def test_inventory_unknown_and_no_serial(self):
        with tempfile.TemporaryDirectory() as d:
            r=inventory(Path(d)/"sys",Path(d)/"proc")
            self.assertIsNone(r["pci_classes"])
            self.assertIsNone(r["memory_kib"])
            self.assertEqual(r["secure_boot_setting"],"unknown")
            self.assertFalse(r["compatibility_certified"])
    def test_classes(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d);dev=root/"bus/pci/devices/a";dev.mkdir(parents=True)
            (dev/"class").write_text("0x030000")
            (root/"driver").mkdir();(dev/"driver").symlink_to(root/"driver")
            r=inventory(root,root)
            self.assertEqual(r["pci_classes"],{"03":{"observed":1,"driver_bound":1}})
    def test_receipt_requires_marker_and_exit(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d);iso=root/"x.iso";iso.write_bytes(b"iso");log=root/"log"
            def fake(*args):
                log.write_bytes(marker("bios")+b"\n");return 0
            with patch("assurance.smoke",side_effect=fake):
                self.assertEqual(receipt(iso,"bios",log,30)["outcome"],"candidate-user-space-marker")
                self.assertEqual(receipt(iso,"uefi",log,30)["outcome"],"not-verified")
    def test_receipt_blocks_mutated_iso(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d);iso=root/"x.iso";iso.write_bytes(b"iso");log=root/"log"
            def fake(*args):
                log.write_bytes(marker("bios")+b"\n");iso.write_bytes(b"changed");return 0
            with patch("assurance.smoke",side_effect=fake):
                self.assertEqual(receipt(iso,"bios",log,30)["outcome"],"not-verified")
    def test_exclusive_report(self):
        with tempfile.TemporaryDirectory() as d:
            path=Path(d)/"report";write_report(path,{"x":1})
            with self.assertRaises(FileExistsError):write_report(path,{"x":2})

if __name__=="__main__":
    unittest.main()
