import unittest
import tempfile
from unittest.mock import patch
from pathlib import Path
import open_image_watch as watch

class Cadence(unittest.TestCase):
 def test_only_completed_controller_logs_are_bundled_and_reader_bytes_survive(self):
  import gzip,json
  from retention import RawDirectory
  with tempfile.TemporaryDirectory()as temporary:
   raw=Path(temporary);source=raw/'compile/7/codegen.gz';source.parent.mkdir(parents=True)
   diagnostic=gzip.compress(b'{"rc":1}\nerror: actual compiler refusal\n');source.write_bytes(diagnostic)
   self.assertFalse(watch.bundle_completed_logs(raw));self.assertEqual(source.read_bytes(),diagnostic)
   result=raw/'result.json.gz';result.write_bytes(gzip.compress(json.dumps(dict(pending=1)).encode()))
   self.assertFalse(watch.bundle_completed_logs(raw));self.assertTrue(source.is_file())
   result.write_bytes(gzip.compress(json.dumps(dict(pending=0)).encode()))
   self.assertTrue(watch.bundle_completed_logs(raw));self.assertFalse(source.exists())
   with RawDirectory(raw/'compile')as logs:self.assertEqual(logs.read('7/codegen.gz'),diagnostic)
   self.assertFalse(watch.bundle_completed_logs(raw))
 def test_safe_path_launch_keeps_late_publication_import_available(self):
  import subprocess,sys
  result=subprocess.run([sys.executable,'-P','-c','import runpy; runpy.run_path('+repr(str(Path(watch.__file__).resolve()))+'); import publication'],cwd=watch.ROOT,capture_output=True,text=True)
  self.assertEqual(result.returncode,0,result.stderr)
 def test_reporters_keep_completed_epoch_until_successor_publishes(self):
  import json
  with tempfile.TemporaryDirectory()as temporary,patch.object(watch,'ROOT',Path(temporary)):
   root=Path(temporary);old=root/'old';new=root/'new';old.mkdir();new.mkdir();state=root/'state.json'
   self.assertEqual(watch.published_run(old,state),old)
   state.write_text(json.dumps(dict(raw='new')))
   self.assertEqual(watch.published_run(old,state),old)
   (new/'stream-publication.json.gz').write_bytes(b'published')
   self.assertEqual(watch.published_run(old,state),new)
   # Both epochs may publish batch zero: the cursor must include the raw path.
   self.assertNotEqual((str(old),0),(str(watch.published_run(old,state)),0))
 def test_retirement_keeps_consumer_source_when_new_epoch_has_no_batch(self):
  import json,sys
  import retire_open_intermediates as retire
  with tempfile.TemporaryDirectory()as temporary:
   root=Path(temporary);old=root/'results/old';new=root/'results/new';old.mkdir(parents=True);new.mkdir()
   state=root/'.build/wk-whole-kernel/open-image-current.json';state.parent.mkdir(parents=True);state.write_text(json.dumps(dict(raw='results/new')))
   with patch.object(watch,'ROOT',root),patch.object(retire,'ROOT',root),patch.object(sys,'argv',['retire','old']):
    with self.assertRaisesRegex(AssertionError,'active RT-offer source'):retire.main()
   self.assertTrue(old.is_dir());self.assertTrue(new.is_dir())
 def test_duplicate_supervisor_lease_refuses_without_wait_and_releases(self):
  with tempfile.TemporaryDirectory()as temporary:
   first=watch.supervisor_lease(Path(temporary));self.assertIsNotNone(first)
   try:self.assertIsNone(watch.supervisor_lease(Path(temporary)))
   finally:first.close()
   replacement=watch.supervisor_lease(Path(temporary));self.assertIsNotNone(replacement);replacement.close()
 def test_reporting_and_tests_do_not_change_compiler_projection(self):
  def row(name,blob):return b'100644 blob '+blob+b'\t'+name.encode()+b'\0'
  compiler=row('tools/componentizer/native_set/native_pointer_contracts.h',b'compiler')
  reports=(row('tools/eval/whole_image/linked_coverage.py',b'report')+
           row('tools/eval/whole_image/report.py',b'cause-normalizer')+
           row('tools/eval/whole_image/checkpoint_delta.py',b'receipt-comparison')+
           row('tools/eval/whole_image/epoch_status.py',b'same-cohort-status')+
           row('tools/eval/whole_image/object_closure.py',b'closure-reader')+
           row('tools/eval/whole_image/full_detail.py',b'completed-data-reader')+
           row('tools/eval/whole_image/headline_changes.py',b'named-headline-delta-reader')+
           row('tools/eval/whole_image/headline_attribution.py',b'frozen-withdrawal-reader')+
           row('tools/eval/whole_image/context_readmission.py',b'scoped-shared-pipeline-caller')+
           row('tools/eval/whole_image/retire_open_intermediates.py',b'published-data-cleanup')+
           row('tools/eval/whole_image/publication.py',b'publication-only')+
           row('tools/eval/whole_image/owned_rows.py',b'owned-git-hunks')+
           row('tools/eval/whole_image/scope_rank.py',b'finished-scope-ranking')+
           row('tools/eval/whole_image/scope_interval.py',b'saved-scope-comparisons')+
           row('tools/eval/whole_image/scope_failures.py',b'saved-failure-command-reader')+
           row('tools/eval/whole_image/retire_eval_raw.py',b'recursive-data-retirement')+
           row('tools/eval/whole_image/scheduler_current_gap.py',b'saved-scheduler-link-join')+
           row('tools/eval/whole_image/test_linked_coverage.py',b'test'))
  self.assertEqual(watch.compiler_entries(compiler+reports),watch.compiler_entries(compiler))
  self.assertNotEqual(watch.compiler_entries(compiler),watch.compiler_entries(row('tools/componentizer/native_set/native_pointer_contracts.h',b'changed')))
 def test_actual_receipt_commits_do_not_schedule_a_compiler_epoch(self):
  for revision in ['d67df550d','70d259d82','0ccf95c3bc','bebf25e83b','eeccb81b2d']:
   self.assertEqual(*self.historical_compiler_keys(revision))
 def historical_compiler_keys(self,revision):
  import os,subprocess
  history=Path(os.environ.get('EBPFOS_TEST_HISTORY',watch.ROOT))
  with patch.object(watch,'ROOT',history):
   parent=subprocess.check_output(['git','rev-parse',revision+'^'],cwd=history,text=True).strip()
   return watch.compiler_key(parent),watch.compiler_key(revision)
 def test_actual_native_storage_rule_still_changes_compiler_key(self):
  self.assertNotEqual(*self.historical_compiler_keys('6650a97c0'))
 def test_changed_compiler_waits_twelve_hours(self):
  self.assertFalse(watch.refresh_ready(100,43299,43200,'old','new'))
  self.assertTrue(watch.refresh_ready(100,43300,43200,'old','new'))
 def test_unchanged_compiler_keeps_cached_census(self):
  self.assertFalse(watch.refresh_ready(100,90000,43200,'same','same'))
 def test_live_census_is_adopted_without_a_second_launch(self):
  record=dict(pid=123,raw='results/live')
  def read(path):
   return ('123 (python) S 1 0'if path.name=='stat'else'')
  with patch.object(Path,'read_bytes',return_value=b'python\0'+str(watch.ROOT/'results/live').encode()+b'\0'),patch.object(Path,'read_text',read):
   self.assertTrue(watch.adopted_alive(record))
 def test_reused_pid_is_not_adopted(self):
  with patch.object(Path,'read_bytes',return_value=b'python\0other\0'),patch.object(Path,'read_text',return_value='123 (python) S 1 0'):
   self.assertFalse(watch.adopted_alive(dict(pid=123,raw='results/live')))
 def test_completed_zombie_does_not_block_next_epoch(self):
  with patch.object(Path,'read_bytes',return_value=b'python\0'+str(watch.ROOT/'results/live').encode()+b'\0'),patch.object(Path,'read_text',return_value='123 (python) Z 1 0'):
   self.assertFalse(watch.adopted_alive(dict(pid=123,raw='results/live')))
