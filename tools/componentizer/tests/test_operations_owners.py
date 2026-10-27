"""Shared table entry binding covers only the table's closed caller graph."""
import json
from pathlib import Path
import shlex
import subprocess
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[3]


class OperationsOwners(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.scratch = tempfile.TemporaryDirectory(prefix='rt-owner-', dir='/var/tmp')
        cls.work = Path(cls.scratch.name);cls.tool = cls.work/'owners'
        flags = shlex.split(subprocess.check_output(['llvm-config-18', '--cxxflags', '--ldflags', '--system-libs', '--libs', 'core', 'irreader', 'object'], text=True))
        subprocess.run(['clang++-18', '-O2', ROOT/'tools/componentizer/operations_owners.cpp', *flags, '-std=c++17', '-o', cls.tool], check=True)

    @classmethod
    def tearDownClass(cls):
        cls.scratch.cleanup()

    def analyze(self, extra='', second='g', mutable=False, peer='0', f='return x+3;', g='return x+4;', h='return x+5;', disassembly_tail='', private=False, native_extra=''):
        source = self.work/'case.c'
        source.write_text('struct ops {int (*method)(int);int (*peer)(int);};\n'
                          'static int g(int);static int h(int);\n'
                          'static int f(int x) {'+f+'}\n'
                          'static int g(int x) {'+g+'}\n'
                          'static int h(int x) {'+h+'}\n'
                          'static int j(int x) {return x+6;}\n'
                          + ('static ' if private else '') + ('struct' if mutable else 'const struct') + ' ops one={f,'+peer+'};\n'
                          'const struct ops two={'+second+',0};int main(void) {return 0;}\n'+extra)
        ir, elf = self.work/'case.bc', self.work/'case'
        subprocess.run(['clang-18', '-O1', '-fno-inline', '-g', '-emit-llvm', '-c', source, '-o', ir], check=True)
        native=ir
        if native_extra:
            source.write_text(source.read_text()+native_extra)
            native=self.work/'native.bc'
            subprocess.run(['clang-18', '-O1', '-fno-inline', '-g', '-emit-llvm', '-c', source, '-o', native],check=True)
        subprocess.run(['clang-18', '-no-pie', native, '-o', elf], check=True)
        disassembly = self.work/'native.dis'
        symbols = subprocess.check_output(['llvm-nm-18', '-S', elf], text=True).splitlines()
        address = next(line.split()[0] for line in symbols if line.split()[-1]=='f')
        tail = disassembly_tail.replace('{f_address}', address)
        disassembly.write_bytes(subprocess.check_output(['objdump', '-d', '-z', '--no-show-raw-insn', elf])+tail.encode())
        return json.loads(subprocess.check_output([self.tool, ir, native, elf, '--native-calls', disassembly, 'ops']))['methods']

    def test_original_data_export_keeps_one_allocation_owner(self):
        rows=self.analyze('const struct ops *expose(void){return &one;}',private=True,
                          native_extra='extern typeof(one) __ebpfos_native_import_one __attribute__((alias("one")));')
        row=next(r for r in rows if r['table']=='one')
        self.assertTrue(row['eligible'])
        self.assertEqual(row['owners'],['one'])

    def test_original_data_export_keeps_second_owner_refusal(self):
        rows=self.analyze('const struct ops *expose(void){return &one;}',private=True,second='f',
                          native_extra='extern typeof(one) __ebpfos_native_import_one __attribute__((alias("one")));')
        self.assertTrue(all(not r['eligible']for r in rows))
        self.assertTrue(all('multiple_or_unresolved_owners'in r['barriers']for r in rows))

    def test_one_immutable_owner(self):
        self.assertTrue(all(row['eligible'] for row in self.analyze()))

    def test_shared_function_cannot_be_claimed_for_one_table(self):
        self.assertTrue(all(not row['eligible'] for row in self.analyze(second='f')))

    def test_direct_caller_keeps_binding_global(self):
        rows = self.analyze('int direct(int x) {return f(x);}')
        self.assertIn('direct_call', next(row for row in rows if row['table']=='one')['barriers'])

    def test_function_address_escape(self):
        rows = self.analyze('int (*escape(void))(int) {return f;}')
        self.assertFalse(next(row for row in rows if row['table']=='one')['eligible'])

    def test_mutable_owner(self):
        rows = self.analyze(mutable=True)
        self.assertIn('mutable_owner', next(row for row in rows if row['table']=='one')['barriers'])

    def test_native_symbol_alias(self):
        rows = self.analyze('__asm__(".globl alias\\n.type alias,@function\\n.set alias,f\\n");')
        self.assertIn('native_address_alias', next(row for row in rows if row['table']=='one')['barriers'])

    def test_owned_sibling_direct_call_is_allowed(self):
        rows = self.analyze(second='h', peer='g', g='return f(x);')
        self.assertTrue(all(row['eligible'] for row in rows))

    def test_private_helper_chain_closes_in_one_owner(self):
        rows = self.analyze(second='j', peer='g', g='return h(x);', h='return f(x);')
        self.assertTrue(all(row['eligible'] for row in rows))

    def test_recursive_owned_component_is_allowed(self):
        rows = self.analyze(second='h', peer='g', f='return x>0?g(x-1):x+3;', g='return x>0?f(x-1):x+4;')
        self.assertTrue(all(row['eligible'] for row in rows))

    def test_direct_call_from_another_table_stays_refused(self):
        rows = self.analyze(g='return f(x);')
        self.assertFalse(next(row for row in rows if row['table']=='one')['eligible'])

    def test_externally_called_sibling_cannot_close_a_method(self):
        rows = self.analyze('int outside(int x) {return g(x);}', second='h', peer='g', g='return f(x);')
        self.assertTrue(all(not row['eligible'] for row in rows if row['table']=='one'))

    def test_escaped_private_helper_cannot_close_a_method(self):
        rows = self.analyze('int (*outside(void))(int) {return h;}', second='j', peer='g', g='return h(x);', h='return f(x);')
        self.assertFalse(next(row for row in rows if row['table']=='one' and row['function']=='f')['eligible'])

    def test_native_assembly_caller_is_not_hidden_by_ir(self):
        rows = self.analyze('int outside(int x) {int r;__asm__ volatile("call g":"=a"(r):"D"(x):"memory");return r;}', second='h', peer='g', g='return f(x);')
        self.assertTrue(all(not row['eligible'] for row in rows if row['table']=='one'))

    def test_unknown_native_instruction_keeps_ownership_unproved(self):
        self.assertTrue(all(not row['eligible'] for row in self.analyze(disassembly_tail='(bad)\n')))

    def test_native_assembly_address_can_escape_without_an_ir_use(self):
        rows = self.analyze('void *outside(void) {void *p;__asm__ volatile("lea g(%%rip),%0":"=r"(p));return p;}', second='h', peer='g', g='return f(x);')
        self.assertTrue(all(not row['eligible'] for row in rows if row['table']=='one'))

    def test_native_absolute_address_can_escape_without_an_ir_use(self):
        rows = self.analyze('void *outside(void) {void *p;__asm__ volatile("mov $g,%0":"=r"(p));return p;}', second='h', peer='g', g='return f(x);')
        self.assertTrue(all(not row['eligible'] for row in rows if row['table']=='one'))

    def test_out_of_range_displayed_symbol_is_not_a_function_entry(self):
        rows = self.analyze(disassembly_tail='ffffffffffffffff: jmp ffffffffffffffff <f+0xffffffffffffffff>\n')
        self.assertTrue(all(row['eligible'] for row in rows))

    def test_new_allowance_requires_a_known_native_context(self):
        rows = self.analyze(second='h', peer='g', g='return f(x);',
                            disassembly_tail='ffffffffffffffff: jmp {f_address} <f>\n')
        self.assertFalse(next(row for row in rows if row['table']=='one' and row['function']=='f')['eligible'])
