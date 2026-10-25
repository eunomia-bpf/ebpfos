"""Host controls for terminal-cohort reporting; these never execute a guest."""
import gzip,json,tempfile,unittest
from pathlib import Path
from unittest.mock import patch
import open_image_watch as watch


class CompletedClosure(unittest.TestCase):
 def setUp(self):
  self.temp=tempfile.TemporaryDirectory();self.root=Path(self.temp.name)
  self.override=patch.object(watch,'ROOT',self.root);self.override.start()
  self.raw=self.root/'results/wk-open-image-20261018T152115Z';self.raw.mkdir(parents=True)
  self.status=self.root/'experiments/wk-whole-kernel/STATUS.md';self.status.parent.mkdir(parents=True)
  self.status.write_text('Linked headline stays intact.\nCurrent emitted closure: partial.\n')
  self.counts=dict(total=3,completed=3,pending=0,compiled=2,own_body_admitted=2,complete_load_admitted=2)
  self.result=dict(published_originals=3,current_complete_loads_examined=2,
    reused_same_receipt_closures=1,freshly_audited_emitted_closures=1,
    current_emitted_closures=2,remaining_without_established_closure=1,real_helper_instances=1)
  self.out=self.status.parent/'open-image'/self.raw.name/'closure-completed'
  self.capsule=self.raw/'object-closure/closure-completed/completion.json.gz'
  self.publish=patch('publication.submit_locked',return_value=False);self.submitted=self.publish.start()
 def tearDown(self):
  self.publish.stop();self.override.stop();self.temp.cleanup()
 def terminal(self,counts=None,publication=None):
  watch.write_packed(self.raw/'result.json.gz',self.counts if counts is None else counts)
  watch.write_packed(self.raw/'stream-publication.json.gz',dict(batch=0,counts=self.counts if publication is None else publication))
 def measured(self,*args,**kwargs):
  self.out.mkdir(parents=True,exist_ok=True)
  (self.out/'counts.csv').write_text('current_emitted_closures\n2\n')
  return self.result
 def test_pending_and_absent_results_never_start_audit(self):
  with patch('object_closure.measure')as audit:
   self.assertIsNone(watch.finish_closures(self.raw))
   self.terminal(dict(self.counts,pending=1,completed=2))
   self.assertIsNone(watch.finish_closures(self.raw));audit.assert_not_called()
  self.assertFalse(self.out.exists());self.submitted.assert_not_called()
 def test_finished_controller_with_partial_publication_gets_no_final_credit(self):
  self.terminal(publication=dict(self.counts,completed=2,pending=1))
  with patch('object_closure.measure')as audit:
   with self.assertRaisesRegex(ValueError,'published whole-image cohort differ'):watch.finish_closures(self.raw)
   audit.assert_not_called()
  self.assertFalse(self.capsule.exists());self.submitted.assert_not_called()
 def test_auditor_prefix_mismatch_cannot_be_promoted(self):
  self.terminal()
  with patch('object_closure.measure',return_value=dict(self.result,published_originals=2)):
   with self.assertRaisesRegex(ValueError,'completed published cohort'):watch.finish_closures(self.raw)
  self.assertFalse(self.capsule.exists());self.submitted.assert_not_called()
 def test_self_consistent_subset_is_not_the_whole_canonical_inventory(self):
  self.terminal()
  with patch('object_closure.measure',return_value=dict(self.result,remaining_without_established_closure=17)):
   with self.assertRaisesRegex(ValueError,'canonical original inventory'):watch.finish_closures(self.raw)
  self.assertFalse(self.capsule.exists());self.submitted.assert_not_called()
 def test_complete_audit_uses_earlier_terminal_sources_and_one_queue(self):
  self.terminal()
  prior=self.raw.parent/'wk-open-image-20261018T032107Z';prior.mkdir()
  watch.write_packed(prior/'result.json.gz',self.counts)
  later=self.raw.parent/'wk-open-image-20261019T032107Z';later.mkdir()
  watch.write_packed(later/'result.json.gz',self.counts)
  with patch('object_closure.measure',side_effect=self.measured)as audit:
   self.assertEqual(watch.finish_closures(self.raw),self.result)
   self.assertEqual(audit.call_args.kwargs['reuse_from'],[prior])
  self.assertEqual(json.loads(gzip.decompress(self.capsule.read_bytes())),self.result)
  self.assertIn('Linked headline stays intact.',self.status.read_text())
  self.assertIn('2 artifact closures',self.status.read_text())
  self.assertIn('zero live links',(self.out/'analysis.md').read_text())
  self.assertEqual(self.submitted.call_count,1)
  paths=self.submitted.call_args.args[2]
  self.assertIn(str(self.status.relative_to(self.root)),paths)
  self.assertIn(str((self.out/'counts.csv').relative_to(self.root)),paths)
 def test_restart_requeues_finished_tables_without_reauditing_or_relabeling_current(self):
  self.terminal()
  with patch('object_closure.measure',side_effect=self.measured):watch.finish_closures(self.raw,update_status=False)
  before=self.status.read_bytes()
  with patch('object_closure.measure')as audit:watch.finish_closures(self.raw,update_status=False);audit.assert_not_called()
  self.assertEqual(self.status.read_bytes(),before)
  self.assertEqual(self.submitted.call_count,2)
 def test_failed_export_has_no_completion_marker_and_retries(self):
  self.terminal()
  with patch('object_closure.measure',side_effect=OSError('CSV export failed')):
   with self.assertRaisesRegex(OSError,'CSV export failed'):watch.finish_closures(self.raw)
  self.assertFalse(self.capsule.exists());self.submitted.assert_not_called()
  with patch('object_closure.measure',side_effect=self.measured):watch.finish_closures(self.raw)
  self.assertTrue(self.capsule.is_file());self.assertEqual(self.submitted.call_count,1)
 def test_reporting_failure_is_published_separately_from_verifier_counts(self):
  self.terminal();before=(self.raw/'result.json.gz').read_bytes()
  with patch.object(watch,'finish_closures',side_effect=OSError('saved receipt unavailable')),patch('publication.submit',return_value=False)as submit:
   watch.finish_completed_run(self.raw)
   self.assertEqual(submit.call_count,1)
   files=submit.call_args.args[1]
   self.assertTrue(any(p.endswith('closure-finalization-error.csv')for p in files))
  self.assertEqual((self.raw/'result.json.gz').read_bytes(),before)
  self.assertFalse(self.capsule.exists())
  error=self.status.parent/'open-image'/self.raw.name/'closure-finalization-error.md'
  self.assertIn('No final closure count is established',error.read_text())


if __name__=='__main__':unittest.main()
