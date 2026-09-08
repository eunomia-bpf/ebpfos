"""Source table sizes must drive runtime pools without pointer retagging."""
from pathlib import Path
import sys
import tempfile
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / 'tools/component-gen'))
import target_successor_runtime as runtime


def source(sizes=(0, 96, 192), count=3):
    entries = ', '.join(f'%struct.kmalloc_info_struct {{ [1 x ptr] [ptr @name], i32 {size} }}' for size in sizes)
    return ('%struct.kmalloc_info_struct = type { [1 x ptr], i32 }\n'
            f'@kmalloc_caches = global [1 x [{count} x ptr]] zeroinitializer, align 8\n'
            f'@kmalloc_info = constant [{len(sizes)} x %struct.kmalloc_info_struct] [{entries}], section ".init.rodata"\n')


class SizeTests(unittest.TestCase):
    def parse(self, text):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / 'source.ll'
            path.write_text(text)
            return runtime.compiled_kmalloc_sizes(path)

    def test_compiled_values_not_formula(self):
        self.assertEqual(self.parse(source()), {1: 96, 2: 192})
        self.assertEqual(self.parse(source((0, 80, 208))), {1: 80, 2: 208})
        self.assertEqual(self.parse(source((0, 96, 192, 16384))), {1: 96, 2: 192})

    def test_reject_missing_or_unproved_size(self):
        original = source()
        variants = [original.replace('constant [3', 'global [3'),
                    original.replace('i32 192', 'i32 undef'),
                    original.replace('i32 192', 'i32 -1'),
                    original.replace('i32 192', 'i32 0'),
                    original.replace('i32 0', 'i32 8', 1),
                    original.replace('constant [3', 'constant [4'),
                    original.replace('global [1 x [3', 'global [1 x [4'),
                    original.replace('[1 x ptr], i32 }', '[1 x ptr], i64 }'),
                    original + original, source((0, 96, 16384))]
        for text in variants:
            with self.subTest(text=text), self.assertRaises(runtime.RuntimeError):
                self.parse(text)

if __name__ == '__main__':
    unittest.main()
