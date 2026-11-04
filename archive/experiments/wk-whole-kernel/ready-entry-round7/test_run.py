#!/usr/bin/env python3
"""Retired-parent controls for the shared host runner; no compiler or KVM."""
import importlib.util,csv,gzip,json,tempfile,unittest
from pathlib import Path
spec=importlib.util.spec_from_file_location('entry_round7',Path(__file__).with_name('run.py'))
m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)

class RetainedParent(unittest.TestCase):
 def test_committed_actual_faults_survive_producer_raw_retirement(self):
  with tempfile.TemporaryDirectory()as d:
   raw=Path(d);committed=m.runner.ROOT/'archive/experiments/rt-live/image-intake-data/runtime-failures.csv'
   with committed.open()as source:expected=list(csv.DictReader(source))
   index=m.runner.runtime_failure_index(raw,committed)
   actual=json.loads(gzip.decompress(index.read_bytes()))
   self.assertEqual({(r['function'],r['object_sha256'])for r in actual},{(r['function'],r['object_sha256'])for r in expected})
   self.assertIn(('will_become_orphaned_pgrp','067e010461e9278e238e0c157403c2df68cda6f7d897d9b1980229942ecaff06'),{(r['function'],r['object_sha256'])for r in actual})
   self.assertEqual(json.loads(gzip.decompress(m.runner.runtime_failure_index(raw,committed).read_bytes())),actual)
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
