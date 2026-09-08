import ctypes
from pathlib import Path
import subprocess
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[2]
SOURCE = '''target datalayout = "e-p:64:64-i64:64"
%cache = type { i32, i32, i32, i32, i32 }
declare ptr @allocate(ptr, i64)
define noalias ptr @forward(ptr %cache) {
  %field = getelementptr %cache, ptr %cache, i64 0, i32 4
  %size = load i32, ptr %field, align 4
  %wide = zext i32 %size to i64
  %result = call ptr @allocate(ptr %cache, i64 %wide)
  ret ptr %result
}
define ptr @consumer(ptr %cache) {
  %result = call ptr @forward(ptr %cache)
  ret ptr %result
}
'''

class ForwardingTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory()
        cls.path = Path(cls.tmp.name)
        cls.transform = cls.path / 'transform'
        flags = subprocess.check_output(['llvm-config', '--cxxflags', '--ldflags'], text=True).split()
        subprocess.run(['clang++', '-std=c++17', '-I' + str(ROOT / 'tools/component-gen'),
                        str(Path(__file__).with_name('transform.cpp')), *flags,
                        '-l:libLLVM.so.18.1', '-o', str(cls.transform)], check=True)

    @classmethod
    def tearDownClass(cls):
        cls.tmp.cleanup()

    def lower(self, source):
        src, marked, dst = [self.path / n for n in ['in.ll', 'marked.ll', 'out.ll']]
        src.write_text(source)
        count = int(subprocess.check_output([str(self.transform), str(src), str(marked)], text=True))
        subprocess.run(['opt', '-passes=always-inline,verify', '-S', str(marked), '-o', str(dst)], check=True)
        return count, dst.read_text()

    def test_live_size_read_and_allocation_retained(self):
        count, ir = self.lower(SOURCE)
        self.assertEqual(count, 1)
        caller = ir.split('define ptr @consumer', 1)[1]
        self.assertNotIn('call ptr @forward', caller)
        self.assertIn('load i32', caller)
        self.assertIn('call noalias ptr @allocate', caller)
        self.assertNotIn('allocsize', caller)
        helper = self.path / 'allocator.c'
        helper.write_text('#include <stdlib.h>\nunsigned long observed;\nvoid *allocate(void *cache, unsigned long size) { observed=size; return malloc(size); }\n')
        lib = self.path / 'test.so'
        subprocess.run(['clang', '-shared', '-fPIC', str(self.path / 'out.ll'), str(helper), '-o', str(lib)], check=True, capture_output=True)
        api = ctypes.CDLL(str(lib))
        api.consumer.argtypes = [ctypes.c_void_p]
        api.consumer.restype = ctypes.c_void_p
        libc = ctypes.CDLL(None)
        libc.free.argtypes = [ctypes.c_void_p]
        cache = (ctypes.c_uint32 * 5)()
        for size in [17, 33]:
            cache[4] = size
            result = api.consumer(cache)
            self.assertTrue(result)
            self.assertEqual(ctypes.c_ulong.in_dll(api, 'observed').value, size)
            libc.free(result)

    def test_unsupported_boundaries_remain(self):
        variants = [SOURCE.replace('define noalias', 'define'),
                    SOURCE.replace('call ptr @allocate', 'call ptr %cache'),
                    SOURCE.replace('  %result = call ptr @allocate', '  %extra = call ptr @allocate(ptr %cache, i64 %wide)\n  %result = call ptr @allocate'),
                    SOURCE.replace('load i32', 'load volatile i32'),
                    SOURCE.replace('  ret ptr %result\n}', '  ret ptr null\n}', 1),
                    SOURCE.replace('  %wide =', '  store i32 0, ptr %field\n  %wide ='),
                    SOURCE.replace('ptr @forward(ptr %cache) {', 'ptr @forward(ptr %cache) noinline {'),
                    SOURCE.replace('call ptr @forward(ptr %cache)', 'call ptr @forward(ptr %cache) noinline')]
        for source in variants:
            with self.subTest(source=source):
                self.assertEqual(self.lower(source)[0], 0)

if __name__ == '__main__':
    unittest.main()
