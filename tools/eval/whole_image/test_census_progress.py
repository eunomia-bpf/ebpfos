"""Completed compiler counts must not be replaced by the last log sample."""
import gzip
import json
from pathlib import Path
import tempfile
import unittest

from tools.eval.whole_image.census_progress import observation


class CensusProgressTest(unittest.TestCase):
    def observe(self,root,*,complete=True,checkpoint=True):
        source=root/'source';source.mkdir()
        raw=root/'raw';raw.mkdir()
        log=f'run {source}; compiler start\ncompiled attempts 100/110; emitted 70\n'
        if complete:
            log+='compiler checkpoint queued: 72/105 originals; KVM pending\nload preparation 40/110\n'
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
            self.assertEqual(progress['phase'],'source load preparation')
            self.assertTrue(progress['source_compile_counts_source'].endswith('/compiler-checkpoint.json.gz'))

    def test_missing_final_totals_leave_sample_counts_unreported(self):
        with tempfile.TemporaryDirectory()as directory:
            progress=self.observe(Path(directory),checkpoint=False)
            self.assertNotIn('source_compile_attempts',progress)
            self.assertNotIn('source_emitted_units',progress)
            self.assertEqual(progress['phase'],'source load preparation')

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


if __name__=='__main__':
    unittest.main()
