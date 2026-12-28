import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from desktop import launch_command, entries, within, preview_text
APPS={"gimp":{"command":"gimp","flatpak":"org.gimp.GIMP"},"python":{"command":"python3"}}
class DesktopTests(unittest.TestCase):
    def test_launch_apt(self):
        with patch("shutil.which",return_value="/usr/bin/gimp"):
            self.assertEqual(launch_command("gimp","apt",APPS),["/usr/bin/gimp"])
    def test_launch_flatpak(self):
        with patch("shutil.which",return_value="/usr/bin/flatpak"):
            self.assertEqual(launch_command("gimp","flatpak",APPS),["/usr/bin/flatpak","run","org.gimp.GIMP"])
    def test_missing(self):
        with patch("shutil.which",return_value=None):
            with self.assertRaises(FileNotFoundError): launch_command("gimp","apt",APPS)
    def test_unapproved(self):
        with self.assertRaises(ValueError): launch_command("python","apt",APPS)
    def test_manager(self):
        with self.assertRaises(ValueError): launch_command("gimp","other",APPS)
    def test_workspace(self):
        with tempfile.TemporaryDirectory() as d:
            r=Path(d); (r/"folder").mkdir();(r/"note.txt").write_text("hello")
            self.assertEqual(entries(r,r),[("folder",True),("note.txt",False)])
            self.assertEqual(preview_text(r,r/"note.txt"),"hello")
            with self.assertRaises(ValueError): within(r,r/"..")
    def test_outside_link(self):
        with tempfile.TemporaryDirectory() as d:
            r=Path(d);(r/"outside").symlink_to(r.parent,target_is_directory=True)
            self.assertEqual(entries(r,r),[])
            with self.assertRaises(ValueError): within(r,r/"outside")
    def test_preview_bounds(self):
        with tempfile.TemporaryDirectory() as d:
            r=Path(d);p=r/"large.txt";p.write_text("x"*70000)
            self.assertTrue(preview_text(r,p).endswith("[Preview truncated]"))
            q=r/"app.sh";q.write_text("echo hi")
            with self.assertRaises(ValueError): preview_text(r,q)
if __name__=="__main__": unittest.main()
