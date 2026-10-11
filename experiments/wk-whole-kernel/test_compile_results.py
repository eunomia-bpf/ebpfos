"""Terminal reuse must retain real outputs and invalidate relevant passes."""
import gzip
import json
from pathlib import Path
from types import SimpleNamespace
import tempfile
import unittest
from unittest.mock import patch

from cache import Cache, content, key
from compile_results import CompileResults
import run


class TerminalCompilation(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)
        self.cache = Cache(self.root/'cache', self.root/'origin')
        self.addCleanup(self.cache.close)
        self.cache.context = {'canonical': 'fixed'}
        for name in ['opt-18', 'llc-18', 'early.so', 'late.so', 'btf']:
            (self.root/name).write_bytes(name.encode())
        self.runner = SimpleNamespace(CACHE=self.cache, packed=run.packed,
            stages=lambda *_: [('early', ['early'], 'first,verify'),
                               ('types', ['late'], 'second,verify')],
            environment=lambda: {'EBPFOS_TYPE_BTF': str(self.root/'btf')})

    def plan(self):
        with patch('compile_results.shutil.which', side_effect=lambda name: str(self.root/name)):
            return CompileResults(self.runner, self.root)

    def row(self, compiled=True):
        return dict(id=7, function='body', compiled=compiled,
                    compiler_stage='compiled' if compiled else 'early',
                    compiler_message='' if compiled else 'LLVM ERROR: actual failure',
                    instructions=4 if compiled else None, admitted=False,
                    verification='pending', input_ir_hash=content(b'IR body'))

    def logs(self, compiled=True, rc=1):
        names = ['early', 'types', 'codegen'] if compiled else ['early']
        return {name+'.gz': gzip.compress(json.dumps(dict(rc=0 if compiled else rc)).encode()+b'\nraw compiler output')
                for name in names}

    def test_success_restores_only_terminal_outputs_and_exact_logs(self):
        plan = self.plan(); row = self.row()
        self.assertTrue(plan.save(row, b'ELF body', b'typed IR', self.logs()))
        result = self.root/'restored'
        with patch.object(self.runner, 'packed', side_effect=AssertionError('unchanged output recompressed')):
            actual = plan.restore(row['input_ir_hash'], 9, 'body', result)
        self.assertEqual(actual['id'], 9)
        self.assertEqual(actual['instructions'], 4)
        self.assertFalse(actual['admitted'])
        self.assertEqual(gzip.decompress((result/'objects/9.o.gz').read_bytes()), b'ELF body')
        self.assertEqual(gzip.decompress((result/'units/9.bc.gz').read_bytes()), b'typed IR')
        for name, data in self.logs().items():
            self.assertEqual((result/'compile/9'/name).read_bytes(), data)
        self.assertIsNone(plan.restore(content(b'changed IR'), 9, 'body', result))
        (self.root/'late.so').write_bytes(b'changed late compiler')
        self.assertIsNone(self.plan().restore(row['input_ir_hash'], 9, 'body', result))

    def test_early_failure_survives_later_change_but_not_earlier_change(self):
        row = self.row(False)
        self.assertTrue(self.plan().save(row, None, None, self.logs(False)))
        (self.root/'late.so').write_bytes(b'changed unreachable later compiler')
        actual = self.plan().restore(row['input_ir_hash'], 7, 'body', self.root/'restored')
        self.assertEqual(actual['compiler_message'], row['compiler_message'])
        (self.root/'early.so').write_bytes(b'changed reached compiler')
        self.assertIsNone(self.plan().restore(row['input_ir_hash'], 7, 'body', self.root/'restored'))

    def test_missing_or_damaged_outputs_and_transient_failures_are_not_reused(self):
        row = self.row(False)
        for rc in [-9, 124]:
            self.assertFalse(self.plan().save(row, None, None, self.logs(False, rc)))
        plan = self.plan(); row = self.row()
        self.assertTrue(plan.save(row, b'ELF body', b'typed IR', self.logs()))
        blob = self.cache.path('blobs', content(b'ELF body'), '.gz')
        blob.write_bytes(b'')
        self.assertIsNone(plan.restore(row['input_ir_hash'], 7, 'body', self.root/'restored'))
        self.assertFalse((self.root/'restored/objects/7.o.gz').exists())
        self.assertEqual(gzip.decompress((self.root/'origin/invalid-cache-outputs'/content(b'ELF body')/'bytes.gz').read_bytes()), b'')
        blob.unlink()
        self.assertIsNone(plan.restore(row['input_ir_hash'], 7, 'body', self.root/'restored'))

    def test_settings_and_midrun_binary_changes_invalidate_results(self):
        plan = self.plan(); row = self.row()
        self.assertTrue(plan.save(row, b'ELF body', b'typed IR', self.logs()))
        (self.root/'btf').write_bytes(b'changed actual BTF')
        self.assertIsNone(self.plan().restore(row['input_ir_hash'], 7, 'body', self.root/'restored'))
        self.assertIsNone(plan.restore(row['input_ir_hash'], 7, 'body', self.root/'restored'))
        self.assertFalse(plan.save(row, b'ELF body', b'typed IR', self.logs()))


class LoweringPrefix(TerminalCompilation):
    def setUp(self):
        super().setUp()
        self.runner.stages = lambda *_: [
            ('early', ['early'], 'first,verify'),
            ('memory-lowering', ['early'], 'memory,verify'),
            ('types', ['late'], 'second,verify')]

    def logs(self, compiled=True, rc=1):
        logs = super().logs(compiled, rc)
        if compiled:
            logs['memory-lowering.gz'] = logs['early.gz']
        return logs

    def seed_prefix(self, plan=None, rc=0):
        plan = plan or self.plan()
        logdir = self.root/'prefix-logs'; logdir.mkdir(exist_ok=True)
        logs = self.logs()
        logs['memory-lowering.gz'] = gzip.compress(json.dumps(dict(rc=rc)).encode()+b'\nactual prefix log')
        for name, data in logs.items():
            (logdir/name).write_bytes(data)
        output = self.root/'memory-lowering.bc'
        self.cache.defer(output, self.cache.blob(b'actual lowered IR'), b'actual lowered IR')
        plan.capture_prefix(self.row()['input_ir_hash'], logdir)('memory-lowering', output)
        self.cache.discard_deferred([output])
        return logs

    def test_late_change_resumes_exact_prefix_and_reaches_changed_suffix(self):
        plan = self.plan(); logs = self.seed_prefix(plan)
        plan.save(self.row(), b'old ELF', b'old typed IR', logs)
        (self.root/'late.so').write_bytes(b'changed late compiler')
        changed = self.plan()
        self.assertIsNone(changed.restore(self.row()['input_ir_hash'], 7, 'body', self.root/'result'))
        work = self.root/'work'; work.mkdir()
        logdir = self.root/'resumed-logs'
        source, suffix = changed.resume(self.row()['input_ir_hash'], work, logdir)
        self.assertEqual([stage for stage, _, _ in suffix], ['types'])
        self.assertFalse(source.exists())
        self.cache.materialize(source)
        self.assertEqual(source.read_bytes(), b'actual lowered IR')
        self.assertEqual({p.name:p.read_bytes() for p in logdir.iterdir()},
                         {name:logs[name] for name in ['early.gz', 'memory-lowering.gz']})

    def test_input_earlier_pass_and_context_changes_miss(self):
        self.seed_prefix()
        work, logs = self.root/'work', self.root/'logs'
        self.assertIsNone(self.plan().resume(content(b'changed input'), work, logs))
        (self.root/'early.so').write_bytes(b'changed prefix compiler')
        self.assertIsNone(self.plan().resume(self.row()['input_ir_hash'], work, logs))
        (self.root/'early.so').write_bytes(b'early.so')
        self.cache.context = {'canonical': 'changed'}
        self.assertIsNone(self.plan().resume(self.row()['input_ir_hash'], work, logs))
        self.assertFalse(logs.exists())

    def test_failed_prefix_and_midrun_binary_change_are_not_published(self):
        self.seed_prefix(rc=1)
        self.assertIsNone(self.plan().resume(self.row()['input_ir_hash'], self.root/'work', self.root/'logs'))
        plan = self.plan()
        (self.root/'early.so').write_bytes(b'changed while compiling')
        self.seed_prefix(plan)
        self.assertIsNone(self.plan().resume(self.row()['input_ir_hash'], self.root/'work', self.root/'logs'))

    def test_corrupt_checkpoint_falls_back_without_restoring_logs_or_ir(self):
        self.seed_prefix()
        blob = self.cache.path('blobs', content(b'actual lowered IR'), '.gz')
        blob.write_bytes(b'corrupt prefix')
        self.assertIsNone(self.plan().resume(self.row()['input_ir_hash'], self.root/'work', self.root/'logs'))
        self.assertFalse(self.cache.deferred)
        self.assertFalse((self.root/'logs').exists())

    def test_resumed_refusal_retains_first_failure_and_releases_deferred_ir(self):
        self.seed_prefix()
        work = self.root/'work'; work.mkdir()
        logdir = self.root/'logs'
        plan = self.plan()
        source, suffix = plan.resume(self.row()['input_ir_hash'], work, logdir)
        def refusal(recipe, argv, log, *args, **kwargs):
            self.assertEqual(recipe, 'lower/types')
            self.assertEqual(self.cache.file(source), content(b'actual lowered IR'))
            log.write_bytes(gzip.compress(b'{"rc":1}\nLLVM ERROR: actual suffix refusal'))
            return 1, 'LLVM ERROR: actual suffix refusal'
        with patch.object(run, 'CACHE', self.cache), patch.object(run, 'cached_command', refusal):
            actual = run.lower(self.root, source, work, logdir, suffix,
                               plan.capture_prefix(self.row()['input_ir_hash'], logdir))
        self.assertEqual(actual, ('types', 'LLVM ERROR: actual suffix refusal', None))
        self.assertFalse(self.cache.deferred)
        row = dict(self.row(False), compiler_stage='types', compiler_message=actual[1])
        logs = {p.name:p.read_bytes() for p in logdir.iterdir()}
        self.assertTrue(plan.save(row, None, None, logs))
        restored = plan.restore(row['input_ir_hash'], 7, 'body', self.root/'restored')
        self.assertEqual(restored['compiler_message'], actual[1])

    def test_compile_all_resumes_prefix_without_writing_the_original_unit(self):
        self.seed_prefix()
        prepared = self.root/'prepared.bc'; prepared.write_bytes(b'prepared fixture')
        reader = self.root/'units'; reader.write_bytes(b'unit reader fixture')
        inventory = [dict(id='7', function='body')]
        input_hash = self.cache.blob(b'IR body')
        extraction = key(dict(kind='extraction', input=self.cache.file(prepared),
                             reader=self.cache.file(reader), inventory=inventory,
                             limit=0, context=self.cache.context))
        self.cache.put(extraction, dict(kind='extraction', units={'7':input_hash}))
        def refusal(recipe, argv, log, inputs, *args, **kwargs):
            self.assertEqual(recipe, 'lower/types')
            source = inputs['unit']
            self.assertEqual(source.name, 'memory-lowering.bc')
            self.assertFalse((self.root/'source-units/7.bc').exists())
            self.cache.materialize(source)
            self.assertEqual(source.read_bytes(), b'actual lowered IR')
            log.write_bytes(gzip.compress(b'{"rc":1}\nLLVM ERROR: actual suffix refusal'))
            return 1, 'LLVM ERROR: actual suffix refusal'
        with patch.object(run, 'CACHE', self.cache), \
             patch.object(run, 'FROZEN_STAGES', self.runner.stages()), \
             patch.object(run, 'environment', self.runner.environment), \
             patch('compile_results.shutil.which', side_effect=lambda name:str(self.root/name)), \
             patch.object(run, 'cached_command', refusal):
            rows = run.compile_all(self.root, self.root/'result', prepared, inventory, 1, 0)
        self.assertFalse(rows[7]['compiled'])
        self.assertEqual(rows[7]['compiler_stage'], 'types')
        self.assertEqual(self.cache.counts['function_prefix_reused'], 1)
        self.assertFalse(self.cache.deferred)
        self.assertFalse((self.root/'source-units/7').exists())
        self.assertFalse((self.root/'source-units/7.bc').exists())


if __name__ == '__main__':
    unittest.main()
