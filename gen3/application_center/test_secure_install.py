import io
import unittest
from unittest.mock import patch
from types import SimpleNamespace
from secure_install import build_plan,main

CAT=[{'id':'git','apt':'git'}]
class SecureInstallTests(unittest.TestCase):
    def test_plan(self):
        p=build_plan('git',CAT)
        self.assertIn('--no-remove',p['install'])
        self.assertIn('APT::Get::AllowUnauthenticated=false',p['install'])
        self.assertNotIn('-y',p['install'])
        self.assertEqual(p['simulation'][:2],['apt-get','-s'])
    def test_injection(self):
        with self.assertRaises(ValueError):build_plan('git; ls',CAT)
        with self.assertRaises(ValueError):build_plan('git',[{'id':'git','apt':'--evil'}])
    def test_plan_no_execution(self):
        self.assertEqual(main(['plan','git'],CAT,runner=lambda *a,**k:self.fail('executed')),0)
    @patch('platform.system',return_value='Linux')
    @patch('shutil.which',return_value='/usr/bin/tool')
    @patch('sys.stdin.isatty',return_value=True)
    def test_gates(self,*_):
        for rc,approval,expected,calls in [(1,'INSTALL git',2,1),(0,'no',1,1),(0,'INSTALL git',0,2)]:
            actions=[]
            def run(args,**kwargs):
                actions.append(args)
                return SimpleNamespace(returncode=rc if len(actions)==1 else 0)
            self.assertEqual(main(['install','git'],CAT,runner=run,confirm=lambda _:approval),expected)
            self.assertEqual(len(actions),calls)
            if calls==2:self.assertEqual(actions[1][:2],['sudo','apt-get'])
    @patch('platform.system',return_value='Linux')
    @patch('sys.stdin.isatty',return_value=False)
    def test_noninteractive(self,*_):
        self.assertEqual(main(['install','git'],CAT,runner=lambda *a,**k:self.fail('executed')),2)
if __name__=='__main__':unittest.main()
