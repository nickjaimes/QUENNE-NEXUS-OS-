import io
import unittest
from unittest.mock import patch
from software_center import APPS, command, main

class SoftwareCenterTests(unittest.TestCase):
    def test_catalog(self):
        self.assertEqual(len(APPS),12)
    def test_apt_install(self):
        self.assertEqual(command("gimp","apt","install"),["sudo","apt-get","install","--","gimp"])
    def test_apt_plan(self):
        self.assertEqual(command("git","apt","plan"),["apt-get","-s","install","--","git"])
    def test_flatpak(self):
        self.assertEqual(command("gimp","flatpak","install"),["flatpak","install","--user","flathub","org.gimp.GIMP"])
    def test_unknown(self):
        with self.assertRaises(ValueError): command("evil; ls","apt","install")
    def test_unsupported(self):
        with self.assertRaises(ValueError): command("git","flatpak","install")
    def test_flatpak_preview_no_execution(self):
        with patch("subprocess.run") as run, patch("sys.stdout",new=io.StringIO()):
            self.assertEqual(main(["plan","gimp","--manager","flatpak"]),0)
            run.assert_not_called()
    def test_noninteractive_install_rejected(self):
        with patch("platform.system",return_value="Linux"),patch("shutil.which",return_value="/bin/tool"),patch("sys.stdin",new=io.StringIO()),patch("subprocess.call") as call:
            self.assertEqual(main(["install","gimp"]),2)
            call.assert_not_called()
    def test_cancel(self):
        with patch("platform.system",return_value="Linux"),patch("shutil.which",return_value="/bin/tool"),patch("sys.stdin.isatty",return_value=True),patch("builtins.input",return_value="no"),patch("subprocess.call") as call:
            self.assertEqual(main(["install","gimp"]),1)
            call.assert_not_called()
    def test_confirmed_execution_mock(self):
        with patch("platform.system",return_value="Linux"),patch("shutil.which",return_value="/bin/tool"),patch("sys.stdin.isatty",return_value=True),patch("builtins.input",return_value="INSTALL"),patch("subprocess.call",return_value=0) as call:
            self.assertEqual(main(["install","gimp"]),0)
            call.assert_called_once_with(["sudo","apt-get","install","--","gimp"])
if __name__=="__main__": unittest.main()
