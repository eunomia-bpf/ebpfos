"""Real Clang/LLVM controls for native source entry extraction (host diagnostics)."""
import json
import os
import subprocess
import tempfile
import unittest
from pathlib import Path
from runtime.native_build import compiler_command, objtool_command


class NativeSource(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)
        self.tool = os.environ.get('RT_NATIVE_VERSION_EXTRACTOR')
        if not self.tool:
            self.skipTest('set RT_NATIVE_VERSION_EXTRACTOR to the compiled LLVM tool')

    def run_command(self, *argv):
        return subprocess.run(list(map(str, argv)), capture_output=True)

    def extract(self, source, root='entry'):
        (self.root/'input.c').write_text(source)
        (self.root/'roots').write_text(root+'\n')
        q = self.run_command('clang-18', '-O2', '-g', '-emit-llvm', '-Xclang', '-disable-llvm-passes', '-c', self.root/'input.c', '-o', self.root/'source.bc')
        self.assertEqual(q.returncode, 0, q.stderr)
        q = self.run_command(self.tool, 'prepare', self.root/'source.bc', self.root/'roots', 'version', self.root/'prepared.bc', self.root/'prepare.json')
        if q.returncode:
            return q, ''
        q = self.run_command('opt-18', '-passes=default<O2>', self.root/'prepared.bc', '-o', self.root/'optimized.bc')
        self.assertEqual(q.returncode, 0, q.stderr)
        q = self.run_command(self.tool, 'extract', self.root/'optimized.bc', self.root/'roots', 'version', self.root/'extracted.bc', self.root/'extract.json')
        if q.returncode:
            return q, ''
        q = self.run_command('opt-18', '-passes=globaldce,strip-dead-prototypes', '-S', self.root/'extracted.bc', '-o', self.root/'final.ll')
        self.assertEqual(q.returncode, 0, q.stderr)
        return q, (self.root/'final.ll').read_text()

    def test_existing_storage_and_callee_are_imports(self):
        q, ir = self.extract('int shared=7; __attribute__((noinline)) int helper(int x){return x+1;} int entry(int x){return helper(x)+shared;}')
        self.assertEqual(q.returncode, 0, q.stderr)
        self.assertIn('@shared = external', ir)
        self.assertIn('declare', ir)
        self.assertIn('@helper(', ir)
        self.assertNotIn('define dso_local i32 @helper', ir)
        self.assertIn('@version_0(', ir)

    def test_private_mutable_storage_refused(self):
        q, _ = self.extract('static volatile int shared=7; int entry(int x){return x+shared;}')
        self.assertNotEqual(q.returncode, 0)
        self.assertIn(b'private mutable storage', q.stderr)

    def test_private_entry_refused(self):
        q, _ = self.extract('static __attribute__((used)) int entry(int x){return x+1;}')
        self.assertNotEqual(q.returncode, 0)
        self.assertIn(b'external, fixed C ABI', q.stderr)

    def test_missing_entry_refused(self):
        q, _ = self.extract('int other(int x){return x+1;}')
        self.assertNotEqual(q.returncode, 0)
        self.assertIn(b'missing source definition', q.stderr)

    def test_literal_storage_is_kept(self):
        q, ir = self.extract('const char *entry(int x){return x?"one":"two";}')
        self.assertEqual(q.returncode, 0, q.stderr)
        self.assertIn('c"one', ir)
        self.assertIn('c"two', ir)

    def test_module_assembly_code_refused(self):
        q, _ = self.extract('asm(".text; .globl hidden; hidden: ret"); int entry(int x){return x+1;}')
        self.assertNotEqual(q.returncode, 0)
        self.assertIn(b'module assembly needs retained code/storage', q.stderr)

    def test_module_export_record_can_be_removed(self):
        q, ir = self.extract(r'asm(".section \".export_symbol\",\"a\"; .quad entry; .previous"); int entry(int x){return x+1;}')
        self.assertEqual(q.returncode, 0, q.stderr)
        self.assertNotIn('module asm', ir)

    def test_unreferenced_boot_initcall_is_not_repeated(self):
        q, ir = self.extract(r'''
__attribute__((section(".init.text"),used)) int boot(void){return 0;}
asm(".section .initcall5.init,\"a\"; init_record: .long boot - .; .previous");
int entry(int x){return x+1;}
''')
        self.assertEqual(q.returncode,0,q.stderr)
        self.assertNotIn('module asm',ir)
        self.assertNotIn('define dso_local i32 @boot',ir)

    def test_initcall_record_referenced_by_selected_code_refuses(self):
        q, _ = self.extract(r'''
__attribute__((section(".init.text"),used)) int boot(void){return 0;}
asm(".section .initcall5.init,\"a\"; init_record: .long boot - .; .previous");
extern volatile int init_record;
int entry(int x){return x+init_record;}
''')
        self.assertNotEqual(q.returncode,0)
        self.assertIn(b'uses its initcall record',q.stderr)

    def test_arbitrary_storage_cannot_masquerade_as_boot_record(self):
        q, _ = self.extract(r'asm(".section .initcall5.init,\"a\"; init_record: .long 17; .previous"); int entry(int x){return x+1;}')
        self.assertNotEqual(q.returncode,0)
        self.assertIn(b'needs retained code/storage',q.stderr)

    def test_boot_record_cannot_hide_selected_function_dependency(self):
        q, _ = self.extract(r'''
__attribute__((section(".init.text"),used,noinline)) int boot(int x){return x+1;}
asm(".section .initcall5.init,\"a\"; init_record: .long boot - .; .previous");
int entry(int x){return boot(x);}
''')
        self.assertNotEqual(q.returncode,0)
        self.assertIn(b'needs retained code/storage',q.stderr)

    def test_recipe_stops_before_objtool(self):
        recipe = self.root/'cmd'
        recipe.write_text('savedcmd_x.o := clang-18 -Ipath -DVALUE=\'"a b"\' -Wp,-MMD,x.d -pg -c -o x.o /source/x.c ; ./objtool --orc x.o\n')
        self.assertEqual(compiler_command(recipe), ['clang-18', '-Ipath', '-DVALUE="a b"'])

    def test_delayed_objtool_requires_saved_final_link_recipe(self):
        recipe = self.root/'cmd'
        recipe.write_text('savedcmd_x.o := clang-18 -flto -c -o x.o /source/x.c\n')
        with self.assertRaisesRegex(ValueError, 'saved objtool'):
            objtool_command(recipe, 'version.o', self.root)
        (self.root/'.vmlinux.o.cmd').write_text('savedcmd_vmlinux.o := ld.lld-18 -r -o vmlinux.o x.o ; ./tools/objtool/objtool --orc --ibt --link vmlinux.o\n')
        self.assertIsNone(objtool_command(recipe, 'version.o', self.root))
        # An ordinary early invocation must still run on the supplied object.
        recipe.write_text('savedcmd_x.o := clang-18 -c -o x.o /source/x.c ; ./objtool --orc x.o\n')
        self.assertEqual(objtool_command(recipe, 'version.o', self.root),
                         ['./objtool', '--orc', '--module', 'version.o'])


if __name__ == '__main__':
    unittest.main()
