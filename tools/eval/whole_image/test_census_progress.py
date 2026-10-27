"""Completed compiler counts must not be replaced by the last log sample."""
import gzip
import json
from pathlib import Path
import tempfile
import unittest

from tools.eval.whole_image.census_progress import observation


class CensusProgressTest(unittest.TestCase):
    def observe(self,root,*,complete=True,checkpoint=True,summary=None):
        source=root/'source';source.mkdir()
        raw=root/'raw';raw.mkdir()
        log=f'run {source}; compiler start\ncompiled attempts 100/110; emitted 70\n'
        if complete:
            log+='compiler checkpoint queued: 72/105 originals; KVM pending\nload preparation 40/110\n'
            log+='retry 11 killed/timed-out preparations with the saved compiler\n'
            log+='stock verdict cache: 70 reused; 4 need KVM\nKVM batch complete; admitted 17\n'
        if summary is not None:
            (source/'summary.json.gz').write_bytes(gzip.compress(json.dumps(summary).encode()))
        (raw/'source.log.gz').write_bytes(gzip.compress(log.encode()))
        if checkpoint:
            counts=dict(inventory=110,compiled_total=76,compiled_originals=72,original_denominator=105)
            (source/'compiler-checkpoint.json.gz').write_bytes(gzip.compress(json.dumps(counts).encode()))
        state=root/'state.json'
        state.write_text(json.dumps(dict(raw=str(raw),source_emitted_units=70)))
        before=state.read_bytes()
        result=observation(state)
        self.assertEqual(state.read_bytes(),before)
        self.assertEqual(result['state']['source_emitted_units'],70)
        self.assertEqual((result['compiler_calls'],result['kvm_calls']),(0,0))
        return result['source_progress']

    def test_final_totals_replace_stale_sample_without_rewinding_phase(self):
        with tempfile.TemporaryDirectory()as directory:
            progress=self.observe(Path(directory))
            self.assertEqual(progress['source_compile_attempts'],110)
            self.assertEqual(progress['source_emitted_units'],76)
            self.assertEqual(progress['source_originals_compiled'],72)
            self.assertEqual(progress['phase'],'source global verification in KVM')
            self.assertTrue(progress['source_compile_counts_source'].endswith('/compiler-checkpoint.json.gz'))

    def test_missing_final_totals_leave_sample_counts_unreported(self):
        with tempfile.TemporaryDirectory()as directory:
            progress=self.observe(Path(directory),checkpoint=False)
            self.assertNotIn('source_compile_attempts',progress)
            self.assertNotIn('source_emitted_units',progress)
            self.assertEqual(progress['phase'],'source global verification in KVM')

    def test_in_progress_sample_remains_a_sample(self):
        with tempfile.TemporaryDirectory()as directory:
            progress=self.observe(Path(directory),complete=False,checkpoint=False)
            self.assertEqual(progress['source_compile_attempts'],100)
            self.assertEqual(progress['source_emitted_units'],70)
            self.assertEqual(progress['phase'],'source compilation')

    def test_saved_totals_survive_a_log_missing_the_completion_line(self):
        with tempfile.TemporaryDirectory()as directory:
            progress=self.observe(Path(directory),complete=False)
            self.assertTrue(progress['source_compilation_complete'])
            self.assertEqual(progress['source_emitted_units'],76)
            self.assertEqual(progress['phase'],'source field metadata preparation')

    def test_complete_source_results_retire_stale_retry_and_KVM_samples(self):
        with tempfile.TemporaryDirectory()as directory:
            progress=self.observe(Path(directory),summary=dict(denominator=105,measured=105,
                compiled=72,admitted=19,closure_complete=15,
                auxiliary=dict(measured=5,compiled=4,admitted=2)))
            self.assertEqual(progress['phase'],'source results complete')
            self.assertTrue(progress['source_results_complete'])
            self.assertEqual(progress['source_independent_original_bodies'],19)
            self.assertEqual(progress['source_complete_call_closures'],15)
            self.assertEqual(progress['source_added_units']['admitted'],2)
            self.assertNotIn('source_resource_retries',progress)
            self.assertNotIn('source_need_kvm',progress)
            self.assertNotIn('source_admitted_programs',progress)
            self.assertEqual(progress['source_last_log_sample']['source_resource_retries'],11)
            self.assertEqual(progress['source_last_log_sample']['source_need_kvm'],4)
            self.assertEqual(progress['source_last_log_sample']['source_admitted_programs'],17)

    def test_partial_or_diagnostic_summary_keeps_work_pending(self):
        for summary in [dict(denominator=105,measured=100),
                        dict(denominator=105,measured=105,diagnostic=True)]:
            with self.subTest(summary=summary),tempfile.TemporaryDirectory()as directory:
                progress=self.observe(Path(directory),summary=summary)
                self.assertNotIn('source_results_complete',progress)
                self.assertEqual(progress['source_need_kvm'],4)
                self.assertEqual(progress['source_resource_retries'],11)

    def test_complete_summary_supplies_counts_without_compile_checkpoint(self):
        for complete in [False,True]:
            with self.subTest(log_complete=complete),tempfile.TemporaryDirectory()as directory:
                progress=self.observe(Path(directory),complete=complete,checkpoint=False,
                    summary=dict(denominator=105,measured=105,compiled=72,
                                 admitted=19,closure_complete=15))
                self.assertTrue(progress['source_compilation_complete'])
                self.assertEqual(progress['source_originals_compiled'],72)
                self.assertEqual(progress['source_originals_measured'],105)
                self.assertNotIn('source_compile_attempts',progress)
                self.assertNotIn('source_emitted_units',progress)
                self.assertNotIn('source_need_kvm',progress)


if __name__=='__main__':
    unittest.main()
