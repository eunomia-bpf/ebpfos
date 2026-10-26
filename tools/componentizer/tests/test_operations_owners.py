"""Shared table entry binding must not affect another object or direct caller."""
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

    def analyze(self, extra='', second='g', mutable=False):
        source = self.work/'case.c'
        source.write_text('''
struct ops {int (*method)(int);};
static int f(int x) {return x+3;}
static int g(int x) {return x+4;}
''' + ('struct' if mutable else 'const struct') + ''' ops one = {f};
const struct ops two = {''' + second + '''};
int main(void) {return 0;}
''' + extra)
        ir, elf = self.work/'case.bc', self.work/'case'
        subprocess.run(['clang-18', '-O1', '-fno-inline', '-g', '-emit-llvm', '-c', source, '-o', ir], check=True)
        subprocess.run(['clang-18', '-no-pie', ir, '-o', elf], check=True)
        return json.loads(subprocess.check_output([self.tool, ir, ir, elf, 'ops']))['methods']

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
