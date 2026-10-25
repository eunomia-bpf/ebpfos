"""Real Clang and opt inlining records retain the emitted bitcode bytes."""
import os
import json
from pathlib import Path
import subprocess
import tempfile
import unittest

from runtime.link.inlining_records import clang_command, opt_command
from runtime.native.native_entries import compile_source_entries
from runtime.link.link_units import units, transaction


class InliningRecords(unittest.TestCase):
    def test_copied_headers_keep_one_unit_without_changing_file_strings_or_code(self):
        from runtime.tests.test_image_support import image
        self.check_copied_headers(lambda base, copied, original, target:
            image.support_command(base, copied, original, 'second', target))

    def test_relinker_helpers_keep_the_same_source_unit(self):
        import importlib.util
        path = Path(__file__).resolve().parents[2]/'tools/componentizer/native_set/relink_registered_image.py'
        spec = importlib.util.spec_from_file_location('relinker_source_paths', path)
        linker = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(linker)
        self.check_copied_headers(lambda base, copied, original, target:
            linker.configured_dependencies(['clang-18', '-O2', '-g', '-fno-pie',
                '-c', '-o', str(target), str(original/'second.c')], base, copied))

    def check_copied_headers(self, configure):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            original, copied, base = root/'original', root/'copy', root/'build'
            for tree in [original, copied, base]:
                tree.mkdir()
            (base/'source').symlink_to(original, target_is_directory=True)
            header = 'static inline long helper(long x) { return (x*17)^73; }\n'
            for tree in [original, copied]:
                (tree/'helper.h').write_text(header)
            (original/'first.c').write_text('#include "helper.h"\nlong first(long x) { return helper(x)+1; }\n')
            source = '#include "helper.h"\nlong second(long x) { return helper(x)+2; }\nconst char *origin(void) { return __FILE__; }\n'
            (original/'second.c').write_text(source)
            (copied/'second.c').write_text(source)
            (base/'.second.o.cmd').write_text('savedcmd := clang-18 -O2 -g -fno-pie -c '+
                str(original/'second.c')+' -o '+str(base/'second.o')+'\n')
            command = configure(base, copied, original, root/'after.o')
            mapping = '-fdebug-prefix-map='+str(copied)+'='+str(original)
            self.assertIn(mapping, command)
            without = [arg for arg in command if arg != mapping]
            without[without.index('-o')+1] = str(root/'before.o')
            first_record = root/'first.yaml'
            self.run_tool(clang_command(['clang-18', '-O2', '-g', '-fno-pie', '-c',
                original/'first.c', '-o', root/'first.o'], first_record))
            self.run_tool(clang_command(without, root/'before.yaml'))
            self.run_tool(clang_command(command, root/'after.yaml'))
            # Clang may omit the callee location and print relative caller paths.
            self.assertIn('/original/second.c', (root/'after.yaml').read_text())
            self.assertNotIn('/copy/second.c', (root/'after.yaml').read_text())
            (root/'driver.c').write_text('''
#include <string.h>
long first(long); long second(long); const char *origin(void);
int main(int argc,char **argv) {
 return argc!=2 || strcmp(origin(),argv[1]) || first(3)!=((3*17)^73)+1 || second(4)!=((4*17)^73)+2;
}
const void *__start_mcount_loc[] __attribute__((section(".sites"),used))={first,second,origin,main};
const void *__stop_mcount_loc[0] __attribute__((section(".sites"),used));
''')
            (root/'unrelated.c').write_text('int unrelated(void) { return 0; }\n')
            self.run_tool(['clang-18', '-g', '-emit-llvm', '-c', root/'unrelated.c', '-o', root/'source.bc'])
            plans = []
            for arm in ['before', 'after']:
                executable = root/arm
                self.run_tool(['clang-18', '-g', '-fno-pie', '-no-pie', root/'first.o',
                               root/(arm+'.o'), root/'driver.c', '-o', executable])
                self.run_tool([executable, copied/'second.c'])
                inventory = json.loads(self.run_tool([os.environ['RT_LINK_UNITS_READER'],
                    root/'source.bc', executable, first_record, root/(arm+'.yaml')]).stdout)
                plans.append(transaction(units(inventory), ['helper']))
                for section in ['.text', '.rodata']:
                    self.run_tool(['llvm-objcopy-18', '--dump-section',
                                   section+'='+str(root/(arm+section)), executable])
            self.assertEqual(plans[0]['refusals'][0]['reason'], 'ambiguous_source_function')
            self.assertEqual(plans[1]['status'], 'prepared')
            self.assertEqual(plans[1]['symbols'], ['first', 'second'])
            for section in ['.text', '.rodata']:
                self.assertEqual((root/('before'+section)).read_bytes(),
                                 (root/('after'+section)).read_bytes())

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
