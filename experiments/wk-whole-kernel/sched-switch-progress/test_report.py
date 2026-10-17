#!/usr/bin/env python3
"""Actual evidence boundaries:completions/labels are not full contained pairs."""
import importlib.util,unittest
from pathlib import Path
s=importlib.util.spec_from_file_location('progress_report',Path(__file__).with_name('report.py'));m=importlib.util.module_from_spec(s);s.loader.exec_module(m)
class Controls(unittest.TestCase):
 def test_completion_inside_without_entry_inside_is_not_progress_pair(self):
  self.assertFalse(m.contained(dict(begin_ns='9',end_ns='15'),dict(start_ns='10',end_ns='20')))
 def test_pair_exiting_after_request_is_not_contained(self):
  self.assertFalse(m.contained(dict(begin_ns='11',end_ns='21'),dict(start_ns='10',end_ns='20')))
 def test_full_pair_is_contained_and_overlap_keeps_full_endpoints(self):
  w=dict(start_ns='10',end_ns='20');p=dict(begin_ns='11',end_ns='18');self.assertTrue(m.contained(p,w));self.assertEqual(m.span(p),7)
  p=dict(begin_ns='9',end_ns='25');self.assertTrue(m.overlaps(p,w));self.assertEqual(m.span(p),16)
 def test_overflow_withholds_complete_slow_event_claim(self):
  self.assertFalse(m.slow_coverage(dict(events='1',capacity='1',dropped='2',threshold_ns='2'),[dict(index='0',begin_ns='1',end_ns='4')]))
if __name__=='__main__':unittest.main()
