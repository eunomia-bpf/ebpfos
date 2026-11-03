"""Terminal reuse must retain real outputs and invalidate relevant passes."""
from runtime.link.pipeline import PipelineBug
import gzip
import json
from pathlib import Path
from types import SimpleNamespace
import tempfile
import unittest
from unittest.mock import patch
import compile_results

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
            codegen_flags=lambda: ['-mtriple=bpf','-mcpu=v3','-filetype=obj'],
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
        return {name+'.gz': gzip.compress(json.dumps(dict(rc=0 if compiled else rc)).encode()+b'\nraw compiler output', mtime=0)
                for name in names}

    def test_legacy_runner_keeps_v3_recipe(self):
        expected=self.plan().prefixes
        del self.runner.codegen_flags
        self.assertEqual(expected,self.plan().prefixes)

    def test_source_control_invalidates_unguarded_terminal_results(self):
        before=self.plan();row=self.row()
        self.assertTrue(before.save(row,b'unguarded ELF',b'optimized IR',self.logs()))
        (self.root/'source-control.so').write_bytes(b'early source control audit')
        previous=self.runner.stages
        self.runner.stages=lambda *args: [
            ('source-control',['source-control'],'ebpfos-source-control,verify'),
            *previous(*args)]
        after=self.plan()
        self.assertIsNone(after.restore(row['input_ir_hash'],9,'body',self.root/'restored'))
        self.assertTrue(set(before.prefixes).isdisjoint(after.prefixes))

    def test_source_control_precedes_native_and_optimizer_passes(self):
        for native in [None,Path('selected-native.def')]:
            with self.subTest(native=native),patch.object(run,'FROZEN_STAGES',None), \
                 patch.object(run,'NATIVE_SET',native), \
                 patch.object(run,'KERNEL_BUILD',None):
                stages=run.stages(self.root,None,None)
            self.assertEqual(stages[0],
                ('source-control',['source-control'],'ebpfos-source-control,verify'))
            self.assertEqual(stages[1][0],'native-boundary'if native else'idioms')

    def test_late_native_inline_handoff_invalidates_its_old_failure_only(self):
        self.runner.stages = lambda *_: [('early', ['early'], 'first,verify'),
                                        ('types', ['late'], 'ebpfos-native-set,verify')]
        before = self.plan()
        failed = self.row(False); failed['compiler_stage'] = 'types'
        logs = {'early.gz': gzip.compress(b'{"rc":0}\nprior successful pass'),
                'types.gz': gzip.compress(b'{"rc":1}\nnative inline frames require EBPFOS_NATIVE_INLINE_IR')}
        self.assertTrue(before.save(failed, None, None, logs))
        early_failure = dict(self.row(False), input_ir_hash=content(b'other original unit'))
        self.assertTrue(before.save(early_failure, None, None, self.logs(False)))
        inline = self.root/'native-inline.bc'; inline.write_bytes(b'real retained frame fixture')
        self.runner.lowering_environment = run.lowering_environment
        with patch.object(run, 'environment', self.runner.environment), \
             patch.object(run, 'native_inline_ir', return_value=inline):
            after = self.plan()
            self.assertEqual(before.prefixes[0], after.prefixes[0])
            self.assertNotEqual(before.prefixes[1], after.prefixes[1])
            self.assertIsNone(after.restore(failed['input_ir_hash'], 9, 'body', self.root/'restored'))
            with self.assertRaises(PipelineBug):
                after.restore(early_failure['input_ir_hash'], 10, 'other', self.root/'restored')
            inline.write_bytes(b'changed actual frame fixture')
            changed = self.plan()
        self.assertFalse(after.stable())
        self.assertEqual(after.prefixes[0], changed.prefixes[0])
        self.assertNotEqual(after.prefixes[1], changed.prefixes[1])

    def test_native_inline_environment_preserves_per_unit_source_and_absence(self):
        original = {'EBPFOS_NATIVE_INLINE_IR': '/actual/per-unit/frame.bc'}
        with patch.object(run, 'environment', return_value=original.copy()), \
             patch.object(run, 'native_inline_ir', side_effect=AssertionError('per-unit input replaced')):
            self.assertEqual(run.lowering_environment(self.root, 'ebpfos-native-set,verify'), original)
        with patch.object(run, 'environment', return_value={}), \
             patch.object(run, 'native_inline_ir', side_effect=AssertionError('unrelated pass acquired input')):
            self.assertEqual(run.lowering_environment(self.root, 'other,verify'), {})
        with patch.object(run, 'environment', return_value={}), \
             patch.object(run, 'native_inline_ir', return_value=None):
            self.assertEqual(run.lowering_environment(self.root, 'ebpfos-native-set,verify'), {})

    def test_codegen_replacement_invalidates_elf_but_preserves_ir_prefix(self):
        before=self.plan();row=self.row()
        self.assertTrue(before.save(row,b'old ELF',b'same IR',self.logs()))
        emitter=self.root/'bpf-codegen';emitter.write_bytes(b'new LLVM frame layout')
        self.runner.codegen_binary=lambda build:build/'bpf-codegen'
        after=self.plan()
        self.assertEqual(before.prefixes[:-1],after.prefixes[:-1])
        self.assertNotEqual(before.prefixes[-1],after.prefixes[-1])
        self.assertIsNone(after.restore(row['input_ir_hash'],9,'body',self.root/'restored'))
        emitter.write_bytes(b'changed frame layout')
        self.assertFalse(after.stable())
        self.assertNotEqual(after.prefixes[-1],self.plan().prefixes[-1])

    def test_isa_change_invalidates_terminal_output_but_not_ir_prefix(self):
        before=self.plan();row=self.row()
        self.assertTrue(before.save(row,b"v3 ELF",b"same IR",self.logs()))
        self.runner.codegen_flags=lambda:["-mtriple=bpf","-mcpu=v4","-filetype=obj"]
        after=self.plan()
        self.assertEqual(before.prefixes[:-1],after.prefixes[:-1])
        self.assertNotEqual(before.prefixes[-1],after.prefixes[-1])
        self.assertIsNone(after.restore(row["input_ir_hash"],9,"body",self.root/"restored"))

    def test_success_restores_only_terminal_outputs_and_exact_logs(self):
        plan = self.plan(); row = self.row(); logs = self.logs()
        self.assertTrue(plan.save(row, b'ELF body', b'typed IR', logs))
        result = self.root/'restored'
        with patch.object(self.runner, 'packed', side_effect=AssertionError('unchanged output recompressed')):
            actual = plan.restore(row['input_ir_hash'], 9, 'body', result)
        self.assertEqual(actual['id'], 9)
        self.assertEqual(actual['instructions'], 4)
        self.assertFalse(actual['admitted'])
        self.assertEqual(gzip.decompress((result/'objects/9.o.gz').read_bytes()), b'ELF body')
        self.assertEqual(gzip.decompress((result/'units/9.bc.gz').read_bytes()), b'typed IR')
        for name, data in logs.items():
            self.assertEqual((result/'compile/9'/name).read_bytes(), data)
        self.assertIsNone(plan.restore(content(b'changed IR'), 9, 'body', result))
        (self.root/'late.so').write_bytes(b'changed late compiler')
        self.assertIsNone(self.plan().restore(row['input_ir_hash'], 9, 'body', result))

    def test_pre_check_unit_receipt_cannot_restore_after_retention_changes(self):
        # Reproduce the old producer: identical passes and checked ELF, but its
        # retained unit predates the late checked edge. This is not a usable
        # terminal result under the final-IR contract.
        self.runner.stages=lambda *_:[('types',['early'],'typed,verify'),
                                     ('loop-checks',['late'],'checked,verify')]
        row=self.row();logs={n+'.gz':gzip.compress(b'{"rc":0}\nactual fixture receipt')
                            for n in ['types','loop-checks','codegen']}
        current_key=compile_results.key
        def legacy_key(recipe):
            def strip(value):
                if isinstance(value,dict):
                    return {k:strip(v)for k,v in value.items()if k!='retained_ir_stage'}
                if isinstance(value,list):return [strip(v)for v in value]
                return value
            return current_key(strip(recipe))
        with patch.object(compile_results,'key',legacy_key):
            before=self.plan()
            self.assertTrue(before.save(row,b'checked ELF',b'IR without the late escape',logs))
        after=self.plan()
        self.assertIsNone(after.restore(row['input_ir_hash'],7,'body',self.root/'old-miss'))
        self.assertTrue(after.save(row,b'checked ELF',b'IR with checked edge and failure',logs))
        self.assertIsNotNone(after.restore(row['input_ir_hash'],7,'body',self.root/'current'))
        self.assertEqual(gzip.decompress((self.root/'current/units/7.bc.gz').read_bytes()),
                         b'IR with checked edge and failure')

    def test_early_failure_survives_later_change_but_not_earlier_change(self):
        row = self.row(False)
        self.assertTrue(self.plan().save(row, None, None, self.logs(False)))
        (self.root/'late.so').write_bytes(b'changed unreachable later compiler')
        with self.assertRaises(PipelineBug):
            self.plan().restore(row['input_ir_hash'], 7, 'body', self.root/'restored')
        (self.root/'early.so').write_bytes(b'changed reached compiler')
        self.assertIsNone(self.plan().restore(row['input_ir_hash'], 7, 'body', self.root/'restored'))

    def test_changed_restore_preserves_old_blobs_and_open_reader(self):
        plan = self.plan(); first = self.row(); second = dict(first, input_ir_hash=content(b'changed IR'))
        self.assertTrue(plan.save(first, b'first ELF', b'first typed IR', self.logs()))
        self.assertTrue(plan.save(second, b'second ELF', b'second typed IR', self.logs()))
        result = self.root/'restored'
        self.assertIsNotNone(plan.restore(first['input_ir_hash'], 7, 'body', result))
        target = result/'objects/7.o.gz'
        self.assertFalse(target.is_symlink())
        with target.open('rb') as reader:
            self.assertIsNotNone(plan.restore(second['input_ir_hash'], 7, 'body', result))
            self.assertEqual(gzip.decompress(reader.read()), b'first ELF')
        self.assertEqual(gzip.decompress(target.read_bytes()), b'second ELF')
        self.assertEqual(gzip.decompress((result/'units/7.bc.gz').read_bytes()), b'second typed IR')
        self.assertEqual(self.cache.read_blob(content(b'first ELF')), b'first ELF')
        self.assertEqual(self.cache.read_blob(content(b'first typed IR')), b'first typed IR')

    def test_image_and_loader_library_change_reuses_exact_compilation(self):
        self.cache.context.update(image='before image', libbpf='before loader library',
                                  btf='descriptor', llvm='shared LLVM')
        row = self.row()
        self.assertTrue(self.plan().save(row, b'ELF body', b'typed IR', self.logs()))
        self.cache.context.update(image='after image', libbpf='after loader library')
        actual = self.plan().restore(row['input_ir_hash'], 7, 'body', self.root/'restored')
        self.assertIsNotNone(actual)
        self.assertTrue(actual['compilation_cached'])
        self.assertEqual(gzip.decompress((self.root/'restored/objects/7.o.gz').read_bytes()),
                         b'ELF body')
        for name, data in self.logs().items():
            self.assertEqual((self.root/'restored/compile/7'/name).read_bytes(), data)
        for field in ('btf', 'llvm'):
            with self.subTest(field=field):
                previous = self.cache.context[field]
                self.cache.context[field] = 'changed consumed input'
                self.assertIsNone(self.plan().restore(row['input_ir_hash'], 7, 'body',
                                                     self.root/'invalidated'))
                self.cache.context[field] = previous

    def test_legacy_receipt_migrates_without_recompiling_or_changing_logs(self):
        self.cache.context.update(image='current image', libbpf='current loader library')
        plan = self.plan(); row = self.row()
        self.assertTrue(plan.save(row, b'ELF body', b'typed IR', self.logs()))
        identity = plan.identity(row['input_ir_hash'], plan.prefixes[-1])
        legacy = plan.identity(row['input_ir_hash'], plan.legacy_prefixes[-1])
        self.assertNotEqual(identity, legacy)
        saved = self.cache.read(identity)
        self.cache.put(legacy, *saved)
        self.cache.path('records', identity, '.zip').unlink()
        restored = plan.restore(row['input_ir_hash'], 7, 'body', self.root/'migrated')
        self.assertIsNotNone(restored)
        self.assertEqual(self.cache.read(identity), saved)
        self.cache.context.update(image='next image', libbpf='next loader library')
        self.assertIsNotNone(self.plan().restore(row['input_ir_hash'], 7, 'body',
                                               self.root/'next-image'))

    def test_missing_or_damaged_outputs_and_transient_failures_are_not_reused(self):
        row = self.row(False)
        for rc, diagnostic in [(-2, 'interrupted'), (-9, 'interrupted'), (-15, 'interrupted'),
                               (124, 'interrupted'), (1, 'LLVM ERROR: IO failure on output stream: No space left on device')]:
            logs = self.logs(False, rc)
            logs['early.gz'] = gzip.compress(json.dumps(dict(rc=rc)).encode()+b'\n'+diagnostic.encode())
            self.assertFalse(self.plan().save(row, None, None, logs))
            plan = self.plan()
            identity = plan.identity(row['input_ir_hash'], plan.prefixes[0])
            self.cache.put(identity, dict(kind='function-compilation', row=row, outputs={},
                                          origin='older interrupted producer'), logs)
            self.assertIsNone(plan.restore(row['input_ir_hash'], 7, 'body', self.root/'retry'))
        plan = self.plan(); row = self.row()
        self.assertTrue(plan.save(row, b'ELF body', b'typed IR', self.logs()))
        blob = self.cache.path('blobs', content(b'ELF body'), '.gz')
        blob.write_bytes(b'')
        self.assertIsNone(plan.restore(row['input_ir_hash'], 7, 'body', self.root/'restored'))
        self.assertFalse((self.root/'restored/objects/7.o.gz').exists())
        self.assertEqual(gzip.decompress((self.root/'origin/invalid-cache-outputs'/content(b'ELF body')/'bytes.gz').read_bytes()), b'')
        blob.unlink()
        self.assertIsNone(plan.restore(row['input_ir_hash'], 7, 'body', self.root/'restored'))

    def test_interrupted_commands_are_executed_again(self):
        for rc, diagnostic in [(-2, 'interrupted'), (-9, 'interrupted'), (-15, 'interrupted'),
                               (124, 'interrupted'), (1, 'No space left on device')]:
            with self.subTest(rc=rc):
                calls = []
                log = self.root/'interrupted.log.gz'
                def interrupted(argv, output_log, env, timeout, input_bytes):
                    calls.append(argv)
                    Path(output_log).write_bytes(gzip.compress(
                        (json.dumps(dict(rc=rc))+'\n'+diagnostic).encode()))
                    return rc, diagnostic
                recipe = dict(kind='test/compiler-interruption', observed_exit=rc)
                self.cache.put(key(recipe), dict(rc=rc, outputs={}),
                    {'log.gz': gzip.compress(json.dumps(dict(rc=rc)).encode()+b'\n'+diagnostic.encode())})
                for _ in range(2):
                    result = self.cache.command(recipe, ['compiler'], log,
                        dict(unit=self.root/'absent.bc'), interrupted)
                    self.assertEqual(result, (rc, diagnostic))
                self.assertEqual(len(calls), 2)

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

    def seed_prefix(self, plan=None, rc=0, native_graph=None):
        plan = plan or self.plan()
        logdir = self.root/'prefix-logs'; logdir.mkdir(exist_ok=True)
        logs = self.logs()
        logs['memory-lowering.gz'] = gzip.compress(json.dumps(dict(rc=rc)).encode()+b'\nactual prefix log')
        if native_graph is not None:
            logs['native-source-graph.json.gz'] = gzip.compress(json.dumps(native_graph).encode())
        for name, data in logs.items():
            (logdir/name).write_bytes(data)
        output = self.root/'memory-lowering.bc'
        self.cache.defer(output, self.cache.blob(b'actual lowered IR'), b'actual lowered IR')
        plan.capture_prefix(self.row()['input_ir_hash'], logdir)('memory-lowering', output)
        self.cache.discard_deferred([output])
        return logs

    def test_prefix_replay_preserves_native_edges_for_closure(self):
        graph = dict(function='body', callees='', native_callees='original_native')
        self.seed_prefix(native_graph=graph)
        work = self.root/'work'; work.mkdir()
        logdir = self.root/'resumed-logs'
        self.assertIsNotNone(self.plan().resume(self.row()['input_ir_hash'], work, logdir))
        restored = json.loads(gzip.decompress((logdir/'native-source-graph.json.gz').read_bytes()))
        self.assertEqual(restored, graph)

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

    def test_prefix_survives_image_and_loader_library_change(self):
        self.cache.context.update(image='before image', libbpf='before loader library')
        logs = self.seed_prefix()
        self.cache.context.update(image='after image', libbpf='after loader library')
        source, suffix = self.plan().resume(self.row()['input_ir_hash'], self.root/'work',
                                            self.root/'resumed')
        self.assertEqual([stage for stage, _, _ in suffix], ['types'])
        self.assertEqual(self.cache.file(source), content(b'actual lowered IR'))
        self.assertEqual((self.root/'resumed/early.gz').read_bytes(), logs['early.gz'])

    def test_legacy_prefix_migrates_only_after_blob_validation(self):
        self.cache.context.update(image='current image', libbpf='current loader library')
        plan = self.plan(); self.seed_prefix(plan)
        identity = plan.prefix_identity(self.row()['input_ir_hash'])
        legacy = key(dict(kind='function-lowering-prefix', input=self.row()['input_ir_hash'],
                          pipeline=plan.legacy_prefixes[plan.checkpoint]))
        saved = self.cache.read(identity)
        self.cache.put(legacy, *saved)
        self.cache.path('records', identity, '.zip').unlink()
        blob = self.cache.path('blobs', content(b'actual lowered IR'), '.gz')
        blob.write_bytes(b'corrupt legacy prefix')
        self.assertIsNone(plan.resume(self.row()['input_ir_hash'], self.root/'work',
                                     self.root/'corrupt-logs'))
        self.assertIsNone(self.cache.read(identity))
        self.cache.blob(b'actual lowered IR')
        self.assertIsNotNone(plan.resume(self.row()['input_ir_hash'], self.root/'work',
                                        self.root/'migrated-logs'))
        self.assertEqual(self.cache.read(identity), saved)
        self.cache.context.update(image='next image', libbpf='next loader library')
        self.assertIsNotNone(self.plan().resume(self.row()['input_ir_hash'], self.root/'next',
                                               self.root/'next-logs'))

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
        with self.assertRaises(PipelineBug):
            plan.restore(row['input_ir_hash'], 7, 'body', self.root/'restored')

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
             patch.object(run, 'stages', self.runner.stages), \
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
