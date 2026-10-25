"""Real Clang and opt inlining records retain the emitted bitcode bytes."""
import os
from pathlib import Path
import subprocess
import tempfile
import unittest

from runtime.inlining_records import clang_command, opt_command
from runtime.native_entries import compile_source_entries


class InliningRecords(unittest.TestCase):
    def fixture(self, root):
        source = root/'source.c'
        source.write_text('static int helper(int n) { return n*13+7; }\n'
                          'int entry(int n) { return helper(n)+1; }\n')
        return source

    def run_tool(self, command):
        return subprocess.run(list(map(str, command)), check=True, capture_output=True)

    def check_record(self, record):
        text = record.read_text()
        self.assertRegex(text, r'(?m)^Pass:\s+(inline|always-inline)$')
        self.assertRegex(text, r'(?m)^Name:\s+(Inlined|AlwaysInline)$')
        self.assertIn('helper', text)
        self.assertIn('entry', text)

    def test_clang_record_does_not_change_bitcode(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            source = self.fixture(root)
            command = ['clang-18', '-O2', '-g', '-emit-llvm', '-c', source]
            self.run_tool([*command, '-o', root/'before.bc'])
            record = root/'records/clang.yaml'
            self.run_tool(clang_command([*command, '-o', root/'after.bc'], record))
            self.check_record(record)
            self.assertEqual((root/'before.bc').read_bytes(), (root/'after.bc').read_bytes())

    def test_opt_record_does_not_change_bitcode(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            self.run_tool(['clang-18', '-O2', '-g', '-emit-llvm', '-Xclang',
                           '-disable-llvm-passes', '-c', self.fixture(root), '-o', root/'raw.bc'])
            command = ['opt-18', '-passes=default<O2>', root/'raw.bc']
            self.run_tool([*command, '-o', root/'before.bc'])
            record = root/'records/opt.yaml'
            self.run_tool(opt_command([*command, '-o', root/'after.bc'], record))
            self.check_record(record)
            self.assertEqual((root/'before.bc').read_bytes(), (root/'after.bc').read_bytes())

    def test_source_entry_preparation_retains_optimizer_records(self):
        tool = os.environ['RT_NATIVE_ENTRY_RESERVER']
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            source = self.fixture(root)
            def run(label, command, **kwargs):
                return subprocess.run(list(map(str, command)), check=True, capture_output=True, **kwargs).stdout
            outputs = []
            for arm in ['before', 'after']:
                output = root/(arm+'.bc')
                record = root/'records/source-entry.yaml' if arm == 'after' else None
                compile_source_entries(['clang-18', '-O2', '-g', '-c', source, '-o', output],
                                       ['entry'], tool, root/arm, arm, run, root, inlining=record)
                outputs.append(output.read_bytes())
            self.check_record(record)
            self.assertEqual(*outputs)


if __name__ == '__main__':
    unittest.main()
