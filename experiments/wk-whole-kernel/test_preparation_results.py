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


if __name__ == '__main__':
    unittest.main()
