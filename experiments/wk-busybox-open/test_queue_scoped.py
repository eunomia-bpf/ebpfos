import gzip
import hashlib
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

import queue_scoped
import scoped


class SerializedRerun(unittest.TestCase):
    def test_new_named_admissions_leave_native_set_while_failed_bodies_stay(self):
        with tempfile.TemporaryDirectory() as directory:
            previous = Path(directory)
            queue_scoped.packed(previous / 'audit.json.gz', {'own_body_evidence_matches': True})
            rows = [dict(function='newly_checked', admitted=True, own_body_verdict='admitted'),
                    dict(function='failed', admitted=False, own_body_verdict='rejected'),
                    dict(function='unchecked', admitted=True, own_body_verdict='not_checked'),
                    dict(function='provided', admitted=True, own_body_verdict='admitted', native_entry='provided'),
                    dict(function='metadata_only', admitted=True, own_body_verdict='admitted', compilation_attempted=False)]
            (previous / 'per-function.jsonl.gz').write_bytes(gzip.compress(
                '\n'.join(json.dumps(row) for row in rows).encode()))
            support = scoped.admitted_support(previous)
            self.assertEqual(support, {'newly_checked'})
            entries = [{'macro': 'NATIVE_FUNCTION', 'arguments': [name, name, '0']}
                       for name in ('newly_checked', 'failed')]
            definition = previous / 'next.def'
            remaining = scoped.definition({'entries': entries, 'sources': [], 'contracts': []},
                                          definition, excluded=support)
            self.assertEqual(remaining, {'failed'})
            self.assertNotIn('newly_checked', definition.read_text())

    def test_unfinished_admission_table_cannot_extend_ebpf_support(self):
        with tempfile.TemporaryDirectory() as directory:
            with self.assertRaises(FileNotFoundError):
                scoped.admitted_support(directory)

    def test_process_completion_without_audited_push_does_not_launch(self):
        with tempfile.TemporaryDirectory() as directory:
            previous = Path(directory) / 'previous'; previous.mkdir()
            (previous / 'result.json.gz').write_bytes(b'finished')
            with patch.object(queue_scoped.subprocess, 'Popen') as start:
                self.assertIsNone(queue_scoped.launch({'previous_raw': str(previous)}))
                start.assert_not_called()

    def test_retirement_receipt_must_refer_to_pushed_evidence(self):
        with tempfile.TemporaryDirectory() as directory:
            previous = Path(directory)
            for name in ('result.json.gz', 'audit.json.gz'):
                (previous / name).write_bytes(b'finished')
            queue_scoped.packed(previous / 'intermediate-retirement.json.gz',
                                {'pushed_evidence': {'analysis.md': 'actual digest'}})
            with patch.object(queue_scoped, 'published', return_value=False) as check:
                self.assertFalse(queue_scoped.ready(previous))
                check.assert_called_once_with(queue_scoped.ROOT, {'analysis.md': 'actual digest'})

    def test_retired_or_replaced_candidate_cannot_allocate_a_run(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory); image = root / 'image'; image.write_bytes(b'changed')
            plan = {'previous_raw': 'previous', 'inputs': {str(image): 'original digest'}}
            with patch.object(queue_scoped, 'ready', return_value=True):
                with self.assertRaisesRegex(ValueError, 'queued input changed'):
                    queue_scoped.launch(plan, root)
            self.assertFalse((root / 'results').exists())

    def test_published_predecessor_launches_one_fixed_compiler_and_comparison(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            for path in ('results', '.build', 'docs/history/wk-runs'):
                (root / path).mkdir(parents=True, exist_ok=True)
            metadata = root / 'definition.json.gz'
            metadata.write_bytes(gzip.compress(b'{"entries":[]}'))
            plan = dict(previous_raw=str(root / 'previous'), inputs={str(metadata):
                hashlib.sha256(metadata.read_bytes()).hexdigest()}, definition_json=str(metadata),
                kernel_build='image', native_set='native.def', revision='committed compiler',
                jobs=2, load_jobs=6, inventory_reader='metadata-only reader')
            with patch.object(queue_scoped, 'ready', return_value=True), \
                    patch.object(queue_scoped, 'submit') as publish, \
                    patch.object(queue_scoped.subprocess, 'Popen') as start:
                start.return_value.pid = 42
                record = queue_scoped.launch(plan, root)
                self.assertEqual(start.call_count, 2)
                compiler_argv = start.call_args_list[0].args[0]
                self.assertEqual(compiler_argv[compiler_argv.index('--revision') + 1], plan['revision'])
                self.assertEqual(compiler_argv[compiler_argv.index('--admitted-baseline') + 1], plan['previous_raw'])
                self.assertEqual(compiler_argv[compiler_argv.index('--jobs') + 1], '2')
                self.assertEqual(compiler_argv[compiler_argv.index('--load-jobs') + 1], '6')
                publisher_argv = start.call_args_list[1].args[0]
                self.assertEqual(publisher_argv[publisher_argv.index('--previous-scoped') + 1], plan['previous_raw'])
                self.assertEqual(record['compiled'], 'pending')
                self.assertTrue(record['whole_image_inputs_unchanged'])
                publish.assert_called_once()
                self.assertTrue((root / record['raw'] / 'launch-processes.json.gz').exists())
                self.assertEqual(gzip.decompress((root / record['raw'] / 'controller.py.gz').read_bytes()),
                                 Path(scoped.__file__).read_bytes())


if __name__ == '__main__':
    unittest.main()
