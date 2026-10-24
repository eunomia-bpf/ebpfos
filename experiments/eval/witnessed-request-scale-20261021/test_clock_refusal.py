#!/usr/bin/env python3
"""Clock refusal may reboot once; admission/transport failures must stay failures."""
import gzip,importlib.util,subprocess,tempfile,unittest
from pathlib import Path
spec=importlib.util.spec_from_file_location('request_clock_runner',Path(__file__).with_name('run.py'));runner=importlib.util.module_from_spec(spec);spec.loader.exec_module(runner)
class ClockRefusal(unittest.TestCase):
 def check(self,values,expected):
  with tempfile.TemporaryDirectory()as temporary:
   root=Path(temporary);guest=root/'guest';guest.mkdir()
   for name,code in values.items():(guest/(name+'-control.rc.gz')).write_bytes(gzip.compress(str(code).encode()))
   self.assertEqual(runner.refused_clock(root,'guest',['a','b']),expected)
 def test_clock_refusal(self):self.check({'a':4},True)
 def test_admitted_then_refusal(self):self.check({'a':0,'b':4},False)
 def test_verifier_failure(self):self.check({'a':3},False)
 def test_missing_transport(self):self.check({},False)
 def test_shell_stops_after_first_failure(self):
  with tempfile.TemporaryDirectory()as temporary:
   root=Path(temporary)
   for name,text in [('a','#!/bin/sh\nexit 4\n'),('b','#!/bin/sh\ntouch '+str(root/'unexpected')+'\n')]:
    p=root/(name+'-control');p.write_text(text);p.chmod(0o755)
   script=runner.launch(1,['a','b'],'tsc').replace('/$wk_fixture-control ',str(root)+'/$wk_fixture-control ').replace('/output/',str(root)+'/');subprocess.run(['/bin/sh','-c',script],check=True,capture_output=True)
   self.assertEqual((root/'a-control.rc').read_text().strip(),'4');self.assertFalse((root/'b-control.rc').exists());self.assertFalse((root/'unexpected').exists())
if __name__=='__main__':unittest.main()
