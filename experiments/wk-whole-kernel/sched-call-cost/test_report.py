#!/usr/bin/env python3
"""Controls for the observed/primary boundary and actual entry/phase checks."""
import copy,unittest
from pathlib import Path
import importlib.util
spec=importlib.util.spec_from_file_location('cost_report',Path(__file__).with_name('report.py'));report=importlib.util.module_from_spec(spec);spec.loader.exec_module(report)
class Controls(unittest.TestCase):
 def trials(self):
  return [dict(phase=str(p),requested_copy=str([0,1,0,2,0][p]),active_copy=str([0,1,0,2,0][p]),trial=str(t),calls='8192',errors='0',return_sum='0',cpu_before='0',cpu_after='0',start_ns='1',end_ns='2')for p in range(5)for t in range(31)]
 def test_active_cannot_be_native_sham(self):
  with self.assertRaises(AssertionError):report.checked_trials(self.trials(),'sham','forward')
 def test_mixed_copy_phase_refuses(self):
  rr=self.trials();rr[31]['active_copy']='2'
  with self.assertRaises(AssertionError):report.checked_trials(rr,'active','forward')
 def test_unequal_calls_refuse(self):
  rr=self.trials();rr[0]['calls']='8191'
  with self.assertRaises(AssertionError):report.checked_trials(rr,'active','forward')
 def test_changed_entry_target_refuses(self):
  with self.assertRaises(AssertionError):report.checked_patch(dict(matched='1',function='do_sched_yield',version='1',word0=str(0xe9),trace_address='10',target='16'))
if __name__=='__main__':unittest.main()
