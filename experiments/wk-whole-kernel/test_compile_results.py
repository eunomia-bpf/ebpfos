"""Terminal reuse must retain real outputs and invalidate relevant passes."""
import gzip
import json
from pathlib import Path
from types import SimpleNamespace
import tempfile
import unittest
from unittest.mock import patch

from cache import Cache, content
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


if __name__ == '__main__':
    unittest.main()
