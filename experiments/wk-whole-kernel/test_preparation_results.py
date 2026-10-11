"""Terminal preparation reuse retains exact loaded bodies and dependencies."""
import gzip
import json
from pathlib import Path
from types import SimpleNamespace
import tempfile
import unittest
from unittest.mock import patch

from cache import Cache, content
from preparation_results import PreparationResults
import run


class TerminalPreparation(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)
        self.cache = Cache(self.root/'cache', self.root/'origin')
        self.addCleanup(self.cache.close)
        self.cache.context = {'canonical': 'fixed'}
        for name in ['opt-18', 'llc-18', 'pass.so', 'driver', 'linker', 'vmlinux.btf']:
            (self.root/name).write_bytes(name.encode())
        self.runner = SimpleNamespace(CACHE=self.cache, packed=run.packed,
            CANONICAL=self.root,
            stages=lambda *_: [('types', ['pass'], 'lower,verify')],
            environment=lambda: {'EBPFOS_TYPE_BTF': str(self.root/'vmlinux.btf')})

    def plan(self):
        with patch('compile_results.shutil.which', side_effect=lambda name: str(self.root/name)):
            return PreparationResults(self.runner, self.root)

    def identity(self, plan, standalone=False, source=b'real source bodies/prototypes/data'):
        return plan.identity(content(source), 'root', ['root', 'callee'], standalone)

    def logs(self, rc=0):
        return {'codegen.gz': gzip.compress(json.dumps(dict(rc=rc)).encode()+b'\nactual compiler output')}

    def test_exact_loaded_object_and_logs_restored_without_intermediates_or_admission(self):
        plan = self.plan(); identity = self.identity(plan)
        self.assertTrue(plan.save(identity, b'real loaded ELF', self.logs()))
        result = self.root/'restored'
        with patch.object(self.runner, 'packed', side_effect=AssertionError('unchanged object recompressed')):
            self.assertTrue(plan.restore(identity, 17, result))
        self.assertEqual(gzip.decompress((result/'load-objects/17.o.gz').read_bytes()), b'real loaded ELF')
        self.assertEqual((result/'link/17/codegen.gz').read_bytes(), self.logs()['codegen.gz'])
        self.assertEqual(sorted(p.name for p in result.iterdir()), ['link', 'load-objects'])

    def test_body_prototype_data_and_selected_callee_changes_miss(self):
        plan = self.plan(); identity = self.identity(plan)
        self.assertTrue(plan.save(identity, b'ELF', self.logs()))
        for source in [b'changed callee body', b'changed prototype', b'changed initialized data']:
            self.assertFalse(plan.restore(self.identity(plan, source=source), 0, self.root/'restored'))
        changed = plan.identity(content(b'real source bodies/prototypes/data'), 'root', ['root', 'other'], False)
        self.assertFalse(plan.restore(changed, 0, self.root/'restored'))
        self.assertFalse(plan.restore(self.identity(plan, True), 0, self.root/'restored'))

    def test_relevant_binaries_btf_context_and_pass_lists_invalidate(self):
        for name in ['driver', 'linker', 'pass.so', 'vmlinux.btf', 'llc-18']:
            plan = self.plan(); identity = self.identity(plan)
            self.assertTrue(plan.save(identity, b'ELF', self.logs()))
            p = self.root/name; original = p.read_bytes(); p.write_bytes(original+b'changed')
            self.assertFalse(self.plan().restore(self.identity(self.plan()), 0, self.root/'restored'))
            self.assertFalse(plan.restore(identity, 0, self.root/'restored'))
            p.write_bytes(original)
        plan = self.plan(); identity = self.identity(plan)
        self.assertTrue(plan.save(identity, b'ELF', self.logs()))
        self.cache.context = {'canonical': 'changed'}
        self.assertFalse(self.plan().restore(self.identity(self.plan()), 0, self.root/'restored'))
        self.cache.context = {'canonical': 'fixed'}
        self.runner.stages = lambda *_: [('types', ['pass'], 'changed,verify')]
        self.assertFalse(self.plan().restore(self.identity(self.plan()), 0, self.root/'restored'))

    def test_unreached_lowering_changes_do_not_invalidate_direct_unit_codegen(self):
        plan = self.plan(); identity = self.identity(plan, True)
        self.assertTrue(plan.save(identity, b'ELF', self.logs()))
        (self.root/'pass.so').write_bytes(b'changed unreached image lowering')
        new = self.plan()
        self.assertTrue(new.restore(self.identity(new, True), 0, self.root/'restored'))

    def test_transient_failed_missing_and_damaged_outputs_fall_back(self):
        plan = self.plan(); identity = self.identity(plan)
        for rc in [-9, 124, 1]:
            self.assertFalse(plan.save(identity, None, self.logs(rc)))
        self.assertFalse(plan.save(identity, b'ELF', {}))
        self.assertTrue(plan.save(identity, b'ELF', self.logs()))
        blob = self.cache.path('blobs', content(b'ELF'), '.gz')
        blob.write_bytes(b'')
        self.assertFalse(plan.restore(identity, 0, self.root/'restored'))
        self.assertFalse((self.root/'restored/load-objects/0.o.gz').exists())
        blob.unlink()
        self.assertFalse(plan.restore(identity, 0, self.root/'restored'))

    def test_warm_open_graph_skips_working_directory_but_miss_uses_real_body(self):
        inventory = [dict(id='0', function='root', callees='callee', indirect='0'),
                     dict(id='1', function='callee', callees='', indirect='0')]
        rows = {0: dict(function='root', compiled=True, verification='pending'),
                1: dict(function='callee', compiled=False, verification='pending')}
        result = self.root/'prepared'
        body = b'actual typed root with unresolved callee'
        run.packed(result/'units/0.bc.gz', body)
        stages = [('types', ['pass'], 'lower,verify')]
        with patch.object(run, 'CACHE', self.cache), patch.object(run, 'CANONICAL', self.root), \
             patch.object(run, 'FROZEN_STAGES', stages), \
             patch.object(run, 'environment', return_value={}), \
             patch('compile_results.shutil.which', side_effect=lambda name: str(self.root/name)):
            plan = PreparationResults(run, self.root)
            identity = plan.identity(content(body), 'root', ['root', 'callee'], True)
            self.assertTrue(plan.save(identity, b'actual load object', self.logs()))
            mkdir = Path.mkdir
            def forbid_work(path, *args, **kwargs):
                self.assertNotEqual(path, self.root/'loads/0')
                return mkdir(path, *args, **kwargs)
            with patch.object(Path, 'mkdir', forbid_work), \
                 patch.object(run, 'cached_command', side_effect=AssertionError('warm preparation ran compiler')):
                self.assertEqual(run.assemble_all(self.root, result, None, inventory, rows, 1), [0])
            self.assertEqual(rows[0]['blocking_callees'], ['callee'])
            self.assertEqual(rows[0]['closure_blocker'], 'uncompiled_callee')
            self.assertEqual(gzip.decompress((result/'load-objects/0.o.gz').read_bytes()), b'actual load object')
            self.assertFalse((self.root/'loads/0').exists())

            self.cache.path('blobs', content(b'actual load object'), '.gz').write_bytes(b'')
            rows[0]['verification'] = 'pending'
            observed = []
            def compile_real(_, argv, log, inputs, outputs):
                observed.append(next(iter(inputs.values())).read_bytes())
                for output in outputs.values(): output.write_bytes(body if 'driver' in str(output) else b'actual load object')
                log.parent.mkdir(parents=True, exist_ok=True)
                log.write_bytes(self.logs()['codegen.gz'])
                return 0, ''
            with patch.object(run, 'cached_command', compile_real):
                self.assertEqual(run.assemble_all(self.root, result, None, inventory, rows, 1), [0])
            self.assertEqual(observed, [body, body])
            self.assertFalse((self.root/'loads/0').exists())


if __name__ == '__main__':
    unittest.main()
