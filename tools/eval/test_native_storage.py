"""Real Clang controls for the read-only storage diagnostic (no guest)."""
import json
import os
from pathlib import Path
import subprocess
import tempfile
import unittest


class NativeStorage(unittest.TestCase):
    def setUp(self):
        self.tool = os.environ.get('RT_NATIVE_STORAGE_DIAGNOSTIC')
        if not self.tool:
            self.skipTest('set RT_NATIVE_STORAGE_DIAGNOSTIC to the LLVM diagnostic')
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)

    def compare(self, source, native=None):
        for label, text in [('source', source), ('native', native or source)]:
            path = self.root / (label + '.c')
            path.write_text(text)
            subprocess.run(['clang-18', '-g', '-O2', '-emit-llvm', '-c', path,
                            '-o', path.with_suffix('.bc')], check=True, capture_output=True)
        report = self.root / 'report.json'
        subprocess.run([self.tool, self.root / 'source.bc', self.root / 'native.bc',
                        report], check=True, capture_output=True)
        return {r['variable']: r for r in json.loads(report.read_text())}

    def test_unchanged_callback_table_uses_original_allocation(self):
        text = ('static __attribute__((noinline)) int callback(int x){return x+1;}'
                'struct ops {int (*run)(int);void *next;};'
                'const struct ops shared={callback,0};')
        row = self.compare(text)['shared']
        self.assertTrue(all(row[k] for k in ['native_present', 'native_public',
                        'source_type', 'physical_storage', 'section', 'alignment']))
        self.assertTrue(row['accepted'])
        self.assertEqual(row['initializer_refusals'], [])
        other = 'static __attribute__((noinline)) int other(int x){return x+2;}'
        row = self.compare(text, other + text.replace('shared={callback,0}', 'shared={other,0}'))['shared']
        self.assertFalse(row['accepted'])
        self.assertEqual([r['source_kind'] for r in row['initializer_refusals']], ['function_address'])
        function = row['initializer_refusals'][0]
        self.assertEqual(function['source_function']['c_name'], 'callback')
        self.assertNotEqual(function['source_function']['unit'], function['native_function']['unit'])

    def test_changed_storage_is_not_just_an_initializer_refusal(self):
        text = 'struct data {int left,right;};const struct data shared={7,9};'
        row = self.compare(text, text.replace('left,right', 'right,left'))['shared']
        self.assertTrue(row['physical_storage'])
        self.assertFalse(row['source_type'])
        self.assertFalse(row['accepted'])

    def test_mergeable_literal_bytes_and_changed_embedded_byte(self):
        text='const char *const shared="a\\0b";'
        row=self.compare(text)['shared']
        self.assertTrue(row['accepted'])
        self.assertEqual(row['initializer_refusals'],[])
        row=self.compare(text,text.replace('a\\0b','a\\0c'))['shared']
        self.assertFalse(row['accepted'])
        leaf,=row['initializer_refusals']
        self.assertFalse(leaf['mergeable_bytes_equal'])
        self.assertTrue(leaf['source_data']['global_unnamed_address'])
        self.assertTrue(leaf['native_data']['constant'])

    def test_record_padding_and_union_storage(self):
        record='struct __attribute__((aligned(64))) item {int value;};const struct item shared={7};'
        self.assertTrue(self.compare(record)['shared']['accepted'])
        union='union item {char byte;unsigned long word;};const union item shared={.byte=7};'
        row=self.compare(union)['shared']
        self.assertFalse(row['accepted'])
        self.assertTrue(row['initializer_refusals'])
        self.assertTrue(all(not x['padding_undef_equal']for x in row['initializer_refusals']))

    def test_mutable_initializer_is_not_live_state(self):
        row = self.compare('volatile int shared=19;', 'volatile int shared=7;')['shared']
        self.assertTrue(row['accepted'])
        self.assertFalse(row['readonly'])
        self.assertEqual(row['initializer_refusals'], [])

    def test_absent_native_allocation_is_recorded(self):
        for native in ['const int other=7;',
                       'extern const int shared;const int *entry(void){return &shared;}']:
            with self.subTest(native=native):
                row = self.compare('const int shared=7;', native)['shared']
                self.assertFalse(row['native_present'])
                self.assertFalse(row['accepted'])


if __name__ == '__main__':
    unittest.main()
