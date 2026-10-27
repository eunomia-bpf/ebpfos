"""Host controls for initializer diagnostics; these do not admit bindings."""
import json
import os
from pathlib import Path
import subprocess
import tempfile
import unittest


class PrivateValues(unittest.TestCase):
    def setUp(self):
        self.tool = os.environ.get('RT_NATIVE_PRIVATE_VALUES_DIAGNOSTIC')
        if not self.tool:
            self.skipTest('set RT_NATIVE_PRIVATE_VALUES_DIAGNOSTIC to the LLVM diagnostic')
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)

    def compare(self, source, native):
        for label, text in [('source', source), ('native', native)]:
            path = self.root / (label + '.c')
            path.write_text(text)
            subprocess.run(['clang-18', '-g', '-O2', '-emit-llvm', '-c', path,
                            '-o', path.with_suffix('.bc')], check=True, capture_output=True)
        report = self.root / 'report.json'
        subprocess.run([self.tool, self.root / 'source.bc', self.root / 'native.bc',
                        report, '--addresses'], check=True, capture_output=True)
        return {row['variable']: row for row in json.loads(report.read_text())}

    def test_genuine_export_retains_original_allocation_description(self):
        text = 'static const int shared __attribute__((used))=7;'
        native = text + 'extern typeof(shared) __ebpfos_native_import_shared __attribute__((alias("shared")));'
        row = self.compare(text, native)['shared']
        self.assertTrue(row['original_present'])
        self.assertTrue(row['candidate_value'])
        self.assertEqual(row['initializer_refusals'], [])
        ir = subprocess.check_output(['llvm-dis-18', self.root / 'native.bc', '-o', '-'], text=True)
        self.assertIn('@__ebpfos_native_import_shared =', ir)

    def test_export_spelling_cannot_substitute_another_c_variable(self):
        source = 'static const int shared __attribute__((used))=7;'
        for storage in ['static ', '']:
            with self.subTest(storage=storage):
                native = (storage + 'const int other=7;'
                          'extern typeof(other) __ebpfos_native_import_shared __attribute__((alias("other")));')
                self.assertFalse(self.compare(source, native)['shared']['original_present'])

    def test_original_name_keeps_precedence_over_export_fallback(self):
        source = 'static const int shared __attribute__((used))=7;'
        native = ('static const int shared __attribute__((used))=9;static const int other=7;'
                  'extern typeof(other) __ebpfos_native_import_shared __attribute__((alias("other")));')
        row = self.compare(source, native)['shared']
        self.assertTrue(row['original_present'])
        self.assertFalse(row['candidate_value'])

    def test_nested_leaf_offsets_follow_allocated_storage(self):
        text = 'struct pair {int left,right;};const struct pair shared[2]={{1,2},{3,4}};'
        row = self.compare(text, text.replace('{3,4}', '{3,5}'))['shared']
        self.assertFalse(row['candidate_value'])
        leaf, = row['initializer_refusals']
        self.assertEqual((leaf['source_offset'], leaf['original_offset']), (12, 12))

    def test_integer_width_mismatch_is_a_refusal(self):
        row = self.compare('const int shared=7;', 'const long shared=7;')['shared']
        self.assertTrue(row['original_present'])
        self.assertFalse(row['old_value'])
        self.assertFalse(row['candidate_value'])


if __name__ == '__main__':
    unittest.main()
