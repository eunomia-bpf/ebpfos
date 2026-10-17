#!/usr/bin/env python3
"""Retired-parent controls for the shared host runner; no compiler or KVM."""
import importlib.util,tempfile,unittest
from pathlib import Path
spec=importlib.util.spec_from_file_location('typed_boundary_entries',Path(__file__).with_name('run.py'))
m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)

class RetainedParent(unittest.TestCase):
 def test_new_scope_resolves_its_retained_parent_at_call_time(self):
  with tempfile.TemporaryDirectory()as d:
   p=Path(d);(p/'replay-inputs.zip').write_bytes(b'controlled existence')
   old=m.runner.BASE
   try:
    m.runner.BASE=p
    self.assertEqual(m.runner.parent_raw(),p)
   finally:m.runner.BASE=old

 def test_explicit_parent_remains_explicit(self):
  with tempfile.TemporaryDirectory()as d:
   p=Path(d);(p/'replay-inputs.zip').write_bytes(b'controlled existence')
   self.assertEqual(m.runner.parent_raw(p),p)

if __name__=='__main__':unittest.main()
