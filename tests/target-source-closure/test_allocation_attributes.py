#!/usr/bin/env python3
"""Allocation contracts survive direct edges and are removed from typed frames."""
import pathlib
import subprocess
import sys
import tempfile
import unittest

ROOT = pathlib.Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / 'tools/component-gen'))
import target_source_closure as closure


class AllocationAttributes(unittest.TestCase):
    def verify(self, text):
        with tempfile.TemporaryDirectory() as directory:
            source = pathlib.Path(directory) / 'contracts.ll'
            source.write_text(text)
            subprocess.run(['opt-18', '-passes=verify', '-disable-output', str(source)],
                           check=True, capture_output=True, text=True)

    def test_shared_group_direct_and_packed_edges(self):
        source = '''declare noalias ptr @direct(i64) #0
declare noalias ptr @wide(i64, i64, i64, i64, i64, i64) #0
define ptr @use(i64 %size) {
entry:
  %first = call noalias ptr @direct(i64 %size) #0
  %second = call noalias ptr @wide(i64 %size, i64 0, i64 0, i64 0, i64 0, i64 0) #0
  ret ptr %second
}
attributes #0 = { nounwind allocsize(0) }
'''
        lowered, bindings = closure.lower_wide_function_abi(source)
        result = closure.strip_invalid_abi_optimizer_attributes(
            lowered, {item['symbol'] for item in bindings})
        self.assertIn('declare noalias ptr @direct(i64) #0', result)
        self.assertIn('@direct(i64 %size) #0', result)
        self.assertIn('attributes #0 = { nounwind allocsize(0) }', result)
        self.assertIn('declare noalias ptr @wide(ptr noundef) #1', result)
        self.assertRegex(result, r'@wide\(ptr nonnull %[^)]+\) #1')
        self.assertIn('attributes #1 = { nounwind }', result)
        self.verify(result)

    def test_definition_product_and_inline_contracts(self):
        source = '''declare noalias ptr @product(i64, i64) #3
define noalias ptr @wide(i64 %a, i64 %b, i64 %c, i64 %d, i64 %e, i64 %f) #3 {
entry:
  %p = call noalias ptr @product(i64 %a, i64 %b) allocsize(0, 1)
  ret ptr %p
}
attributes #3 = { nounwind allocsize(0, 1) }
'''
        lowered, bindings = closure.lower_wide_function_abi(source)
        result = closure.strip_invalid_abi_optimizer_attributes(
            lowered, {item['symbol'] for item in bindings})
        self.assertIn('@product(i64, i64) #3', result)
        self.assertIn('allocsize(0, 1)', result)
        self.assertRegex(result, r'define noalias ptr @wide\(ptr[^)]+\) #4')
        self.verify(result)

    def test_indirect_packed_call_keeps_direct_group(self):
        source = """declare ptr @direct(i64) #0
define ptr @use(ptr %target) {
entry:
  %p = call ptr %target(i64 8, i64 0, i64 0, i64 0, i64 0, i64 0) #0
  ret ptr %p
}
attributes #0 = { nounwind allocsize(0) }
"""
        lowered, bindings = closure.lower_wide_indirect_calls(source)
        result = closure.strip_invalid_abi_optimizer_attributes(
            lowered, {item['symbol'] for item in bindings})
        self.assertIn('declare ptr @direct(i64) #0', result)
        self.assertIn('attributes #1 = { nounwind }', result)
        self.verify(result)

    def test_unmodified_edges_and_unknown_syntax_are_preserved(self):
        source = 'declare ptr @opaque(ptr) #0\nattributes #0 = { allocsize(0) }\n'
        self.assertEqual(closure.strip_invalid_abi_optimizer_attributes(source, set()), source)
        inline = 'declare ptr @packed(ptr) allocsize(0) nounwind\n'
        self.assertEqual(closure.strip_invalid_abi_optimizer_attributes(inline, {'packed'}),
                         'declare ptr @packed(ptr) nounwind\n')


if __name__ == '__main__':
    unittest.main()
