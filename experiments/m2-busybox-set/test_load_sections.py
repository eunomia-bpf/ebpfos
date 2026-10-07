"""Diagnostic comparator must retain code, BTF and input bytes."""
import hashlib
from pathlib import Path
import subprocess
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[2]


class ObjectComparison(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.temp = tempfile.TemporaryDirectory()
        cls.root = Path(cls.temp.name)
        cls.tool = cls.root/'compare'
        subprocess.run(['clang++-18', '-O2', '-std=c++17',
                        str(ROOT/'tools/componentizer/idioms/compare_load_sections.cpp'),
                        '-lelf', '-o', str(cls.tool)], check=True, capture_output=True)

    @classmethod
    def tearDownClass(cls):
        cls.temp.cleanup()

    def object(self, name, argument='unsigned', result=0, target='bpf'):
        source = self.root/(name+'.c')
        source.write_text(f'__attribute__((section("syscall"))) int entry({argument} *x)'
                          f' {{ return {result}; }}\n')
        obj = self.root/(name+'.o')
        subprocess.run(['clang-18', '-target', target, '-O2', '-g', '-c', str(source),
                        '-o', str(obj)], check=True, capture_output=True)
        return obj

    def compare(self, left, right):
        return subprocess.run([str(self.tool), str(left), str(right)], capture_output=True, text=True)

    def test_identical_object_is_read_only(self):
        obj = self.object('same')
        before = hashlib.sha256(obj.read_bytes()).hexdigest()
        self.assertEqual(self.compare(obj, obj).returncode, 0)
        self.assertEqual(hashlib.sha256(obj.read_bytes()).hexdigest(), before)

    def test_executable_difference_is_not_ignored_as_metadata(self):
        result = self.compare(self.object('zero'), self.object('one', result=1))
        self.assertEqual(result.returncode, 1)
        self.assertIn('syscall\trequired\t0\t', result.stdout)

    def test_btf_difference_matters_even_when_instructions_match(self):
        result = self.compare(self.object('u32'), self.object('u64', argument='unsigned long'))
        self.assertEqual(result.returncode, 1)
        self.assertIn('syscall\trequired\t1\t', result.stdout)
        self.assertIn('.BTF\trequired\t0\t', result.stdout)

    def test_native_object_is_not_a_bpf_comparison(self):
        native = self.object('native', target='x86_64-linux-gnu')
        result = self.compare(native, native)
        self.assertEqual(result.returncode, 2)
        self.assertIn('relocatable BPF ELF', result.stderr)


if __name__ == '__main__':
    unittest.main()
