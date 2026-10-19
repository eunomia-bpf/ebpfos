"""Real own-body positives must not erase a rejected helper/load stop."""
import copy,gzip,json,tempfile,unittest
from pathlib import Path
from unittest.mock import patch
from checkpoint_delta import compare,first_stop,comparison_sources


class CheckpointDelta(unittest.TestCase):
    def row(self,**changes):
        row=dict(function='root',compiled=True,rc=-22,verification='admitted',
                 own_body_verdict='admitted',verifier_class=None,verifier_message='',
                 verifier_instruction=None,load_verification='verifier_failure',
                 load_verifier_class='offset_bounds',load_verifier_message='math between trusted_ptr_ pointer and register with unbounded min value is not allowed',
                 load_verifier_instruction=84)
        row.update(changes);return row
    def test_helper_refusal_survives_own_admission(self):
        row=self.row();before=copy.deepcopy(row)
        self.assertEqual(first_stop(row,'own'),'')
        self.assertTrue(first_stop(row,'complete').startswith('offset_bounds:'))
        self.assertEqual(row,before)
    def test_own_positive_to_complete_positive_counts_only_complete_gain(self):
        before=self.row();after=self.row(rc=0,load_verification='admitted',load_verifier_class=None,load_verifier_instruction=None)
        data,summary,classes=compare([before],[after],{'root'},{'root'})
        self.assertEqual(summary[0]['newly_own_admitted'],0)
        self.assertEqual(summary[0]['newly_complete_admitted'],1)
        self.assertEqual(classes[0]['verdict'],'complete')
        self.assertEqual(data[0]['before_load_PC'],84)
    def test_complete_regression_is_visible_with_same_own_flag(self):
        before=self.row(rc=0,load_verification='admitted');after=self.row()
        _,summary,_=compare([before],[after])
        self.assertEqual(summary[0]['own_admission_lost'],0)
        self.assertEqual(summary[0]['complete_admission_lost'],1)
    def test_unchecked_root_is_not_an_own_rejection_or_admission(self):
        row=self.row(own_body_verdict='not_checked',verification='not_checked',verifier_class=None)
        data,summary,_=compare([row],[row])
        self.assertEqual(summary[0]['after_own'],0)
        self.assertEqual(data[0]['after_own_verdict'],'not_checked')
        self.assertEqual(first_stop(row,'own'),'not_checked')
    def test_missing_and_duplicate_names_refuse_comparison(self):
        with self.assertRaisesRegex(ValueError,'duplicate'):compare([self.row(),self.row()],[self.row()])
        with self.assertRaisesRegex(ValueError,'unmatched'):compare([],[self.row()])
    def test_explicit_replay_never_follows_live_state(self):
        before,after=Path('/before'),Path('/after')
        self.assertEqual(comparison_sources(before,after),(before,after))
    def test_follow_uses_previous_completed_epoch_not_pending_or_future_run(self):
        with tempfile.TemporaryDirectory()as directory:
            root=Path(directory)
            def epoch(name,pending):
                raw=root/name;raw.mkdir()
                (raw/'result.json.gz').write_bytes(gzip.compress(json.dumps(dict(pending=pending)).encode()))
                return raw
            older=epoch('wk-open-image-01',0);previous=epoch('wk-open-image-02',0)
            epoch('wk-open-image-03',7);current=epoch('wk-open-image-04',0)
            epoch('wk-open-image-05',0)
            with patch('open_image_watch.published_run',return_value=current):
                self.assertEqual(comparison_sources(older,previous,True),(previous,current))
    def test_follow_keeps_existing_baseline_when_no_other_completed_corpus_exists(self):
        with tempfile.TemporaryDirectory()as directory:
            current=Path(directory)/'wk-open-image-02';current.mkdir();before=Path('/retained-baseline')
            with patch('open_image_watch.published_run',return_value=current):
                self.assertEqual(comparison_sources(before,current,True),(before,current))


if __name__=='__main__':unittest.main()
