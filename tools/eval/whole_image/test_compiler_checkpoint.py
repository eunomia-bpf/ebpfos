"""Joined compile feedback keeps source names and descriptor comparisons honest."""
import gzip
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

import compiler_checkpoint as checkpoint
from evidence import metadata, render
from run import packed


class Checkpoint(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory(); self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)
        self.before = self.root/'wk-20261011T010000Z'
        self.run = self.root/'wk-20261011T020000Z'; self.run.mkdir()
        self.inputs = {'linked-ir.bc': 'IR', 'vmlinux.btf': 'BTF', 'image.bzImage': 'image'}
        packed(self.run/'identity.json.gz', json.dumps({'input': self.inputs}).encode())
        self.inventory = [dict(id='0', function='generated', callees='', indirect='0'),
                          dict(id='1', function='root', callees='callee,external', indirect='0'),
                          dict(id='2', function='callee', callees='', indirect='0')]
        self.rows = {int(row['id']): dict(id=int(row['id']), function=row['function'],
                    compiled=row['function'] != 'callee', compiler_stage='compiled' if row['function'] != 'callee' else 'types',
                    compiler_message='', admitted=False, verification='pending') for row in self.inventory}
        packed(self.run/'compile/2/types.gz', b'{"rc":1}\nLLVM ERROR: unimplemented opcode retained')
        self.metrics = dict(elapsed_seconds=12.5, operations={'function_result_reused': 1, 'function_result_executed': 2})

    def record(self):
        return checkpoint.record(self.run, {'root', 'callee'}, self.inventory, self.rows, self.metrics)

    def test_native_declaration_keeps_denominator_without_compiler_failure(self):
        from native_dependencies import native_rows
        self.inventory[1]['native_callees'] = 'callee'
        self.inventory[1]['callees'] = 'callee'
        self.inventory[2]['native_entry'] = 'callee'
        self.rows.update(native_rows(self.inventory))
        data, saved = self.record()
        self.assertEqual(data['original_denominator'], 2)
        self.assertEqual(data['compiled_originals'], 1)
        self.assertEqual(data['native_entries'], ['callee'])
        self.assertEqual(data['compiler_failure_causes'], [])
        self.assertEqual(data['blocking_callees'], [])
        row = next(r for r in saved if r['function']=='callee')
        self.assertFalse(row['compiled'])
        self.assertFalse(row['admitted'])

    def baseline(self, inputs=None):
        self.before.mkdir()
        packed(self.before/'summary.json.gz', json.dumps(dict(raw='results/'+self.before.name,
            diagnostic=False, benchmark=False, comparison_inputs=inputs or self.inputs)).encode())
        packed(self.before/'per-function.jsonl.gz', b'{"function":"root","compiled":false,"admitted":false,"closure_complete":false}\n'
            b'{"function":"callee","compiled":true,"admitted":true,"closure_complete":true}\n')

    def test_original_names_not_prepared_ids_and_no_admission_mutation(self):
        self.baseline()
        data, saved = self.record()
        self.assertEqual(data['compiled_originals'], 1)
        self.assertEqual(data['compiled_auxiliary'], 1)
        self.assertEqual(data['delta'], dict(net=0, gained=['root'], lost=['callee']))
        self.assertEqual(data['source_roots_with_uncompiled_callees'], 1)
        self.assertEqual(data['blocking_callees'], [dict(callee='callee', functions=1, state='not compiled'),
            dict(callee='external', functions=1, state='unavailable body or binding')])
        self.assertEqual(data['compiler_failure_causes'][0]['cause'], 'types: unimplemented opcode')
        self.assertTrue(all(row['verification']=='pending' and not row['admitted'] for row in saved))
        self.assertNotIn('compiler_cause', self.rows[2])

    def test_changed_canonical_ir_image_or_btf_has_no_delta(self):
        self.baseline()
        for name in self.inputs:
            with self.subTest(name=name):
                packed(self.run/'identity.json.gz', json.dumps({'input':dict(self.inputs, **{name:'changed'})}).encode())
                data, _ = self.record()
                self.assertIsNone(data['baseline']); self.assertIsNone(data['delta'])

    def test_missing_terminal_row_refuses_partial_compilation(self):
        del self.rows[2]
        with self.assertRaisesRegex(ValueError, 'every prepared terminal row'):
            self.record()

    def test_same_context_archived_baseline_remains_comparable(self):
        from retention import preserve_metadata
        import shutil
        self.baseline(); (self.root/'wk-history').mkdir()
        preserve_metadata(self.before, self.root/'wk-history')
        shutil.rmtree(self.before)
        data, _ = self.record()
        self.assertEqual(data['delta']['gained'], ['root'])
        self.assertEqual(data['delta']['lost'], ['callee'])

    def test_abandoned_history_without_summary_is_not_a_completed_baseline(self):
        import tarfile, io
        self.baseline()
        history = self.root/'wk-history'; history.mkdir()
        with tarfile.open(history/'wk-20261011T015000Z.tar.gz', 'w:gz') as archive:
            payload = gzip.compress(b'{"KVM_loads":0,"reason":"abandoned setup"}')
            member = tarfile.TarInfo('abandoned.json.gz'); member.size = len(payload)
            archive.addfile(member, io.BytesIO(payload))
        data, _ = self.record()
        self.assertEqual(data['baseline'], str(self.before))
        self.assertEqual(data['delta']['gained'], ['root'])

    def test_publication_has_only_compile_projection_and_explicit_pending_claims(self):
        with patch('evidence.publish') as publish:
            checkpoint.publish_checkpoint(self.run, {'root', 'callee'}, self.inventory, self.rows, self.metrics)
        publish.assert_called_once_with(self.root, [self.run])
        text, table = render(self.run.name, metadata(self.root, self.run))
        self.assertIn('no compiler delta is inferred', text)
        self.assertIn('not complete incremental latency', text)
        self.assertIn('dependency not compiled', table)
        self.assertIn('types: unimplemented opcode', table)
        saved = [json.loads(line) for line in gzip.decompress((self.run/'compilation-only.jsonl.gz').read_bytes()).splitlines()]
        self.assertEqual(len(saved), 3)
        self.assertTrue(all('admitted' not in row and 'closure_complete' not in row for row in saved))
        self.assertLess(len(table.encode()), 1_000_000)
        packed(self.run/'summary.json.gz', b'{}')
        with patch('evidence.publish') as publish:
            checkpoint.publish_checkpoint(self.run, {'root', 'callee'}, self.inventory, self.rows, self.metrics)
        publish.assert_not_called()

    def test_git_failure_retains_checkpoint_and_does_not_stop_load_phase(self):
        with patch('evidence.publish', side_effect=RuntimeError('git push failed')):
            result = checkpoint.publish_checkpoint(self.run, {'root', 'callee'}, self.inventory, self.rows, self.metrics)
        self.assertFalse(result)
        self.assertTrue((self.run/'compiler-checkpoint.json.gz').is_file())
        self.assertTrue((self.run/'compilation-only.jsonl.gz').is_file())
        failure = json.loads(gzip.decompress((self.run/'compiler-checkpoint-publication-failure.json.gz').read_bytes()))
        self.assertEqual(failure, dict(error='git push failed', raw_retained=True))

    def test_emitted_call_refusals_are_host_preparation_feedback(self):
        packed(self.run/'load-dependency-refusals.json.gz', b'{"functions":1,"rows":[]}')
        with patch('evidence.publish'):
            checkpoint.publish_checkpoint(self.run, {'root', 'callee'}, self.inventory, self.rows, self.metrics)
        text, table = render(self.run.name, metadata(self.root, self.run))
        self.assertIn('1 load preparations stop at actual emitted calls', text)
        self.assertIn('No placeholder or KVM rejection', text)
        self.assertIn('host load preparation,known uncompiled emitted callees,1,functions', table)
        self.assertTrue(all(row['verification'] == 'pending' for row in self.rows.values()))

    def test_shared_inputs_and_outcome_submit_in_one_publication(self):
        from unittest.mock import Mock
        observed=[]
        def publication(*args):observed.append('publish');return True
        def links(*args):
            self.assertEqual(observed,[]);observed.append('link')
            return dict(linked=2,released_bytes=8192)
        with patch('evidence.publish',side_effect=publication),patch('cache_input_links.link_inputs',side_effect=links):
            self.assertTrue(checkpoint.publish_checkpoint(self.run,{'root','callee'},self.inventory,self.rows,self.metrics))
        self.assertEqual(observed,['link','publish'])
        text,table=render(self.run.name,metadata(self.root,self.run))
        self.assertIn('byte-identical existing compressed CAS',text)
        self.assertIn('released_bytes,8192',table)

    def test_failed_publication_retains_shared_consumed_inputs_and_outcome(self):
        with patch('evidence.publish',side_effect=RuntimeError('not pushed')),patch('cache_input_links.link_inputs',return_value=dict(linked=2,released_bytes=8192)) as links:
            self.assertFalse(checkpoint.publish_checkpoint(self.run,{'root','callee'},self.inventory,self.rows,self.metrics))
        links.assert_called_once_with(self.run)
        self.assertTrue((self.run/'compiler-checkpoint.json.gz').exists())

    def test_legacy_checkpoint_without_cause_census_is_not_reported_as_zero(self):
        data, _ = self.record()
        del data['compiler_failure_causes']
        _, table = render(self.run.name, {'compiler-checkpoint.json.gz': data})
        self.assertNotIn('unimplemented opcode', table)
        data['compiler_failure_causes'] = []
        _, table = render(self.run.name, {'compiler-checkpoint.json.gz': data})
        self.assertIn('unimplemented opcode,0', table)


if __name__ == '__main__': unittest.main()
