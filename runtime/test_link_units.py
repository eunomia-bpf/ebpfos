"""Real C/LLVM/DWARF controls for source-based transaction expansion."""
import json
import os
import subprocess
import tempfile
import unittest
from pathlib import Path
from runtime.link_units import transaction, units


class LinkUnits(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.temporary = tempfile.TemporaryDirectory()
        cls.root = Path(cls.temporary.name)
        cls.reader = Path(os.environ['RT_LINK_UNITS_READER']).resolve()
        source = cls.root/'source.c'
        source.write_text('''
static __attribute__((always_inline)) inline long helper(long x) { return (x*17)^73; }
static __attribute__((always_inline)) inline long middle(long x) { return helper(x)+8; }
__attribute__((noinline)) long first(long x) { return middle(x)+1; }
__attribute__((noinline)) long second(long x) { return helper(x)-9; }
__attribute__((noinline)) long other(long x) { return x*97; }
int main(int argc,char **argv) { return first(argc)+second(argc)+other(argc); }
const void *__start_mcount_loc[] __attribute__((section(".sites"),used)) = { first, second, other, main };
const void *__stop_mcount_loc[0] __attribute__((section(".sites"),used));
''')
        subprocess.run(['clang-18', '-g', '-O2', '-fno-pie', '-no-pie', source,
                        '-o', cls.root/'image'], check=True)
        subprocess.run(['clang-18', '-g', '-O2', '-Xclang', '-disable-llvm-passes',
                        '-emit-llvm', '-c', source, '-o', cls.root/'source.bc'], check=True)
        cls.inventory = json.loads(subprocess.check_output([
            cls.reader, cls.root/'source.bc', cls.root/'image']))
        cls.prepared = units(cls.inventory)
        cls.by_name = {r['function']: r for r in cls.prepared}

    @classmethod
    def tearDownClass(cls):
        cls.temporary.cleanup()

    def test_inline_only_helper_includes_every_container(self):
        helper = self.by_name['helper']
        self.assertEqual(helper['native_definitions'], [])
        self.assertEqual(helper['symbols'], ['first', 'second'])
        self.assertEqual(transaction(self.prepared, ['helper'])['symbols'], ['first', 'second'])

    def test_nested_inline_copy_is_a_unit(self):
        self.assertEqual(self.by_name['middle']['symbols'], ['first'])

    def test_directional_units_do_not_merge_other_helper_callers(self):
        self.assertEqual(transaction(self.prepared, ['first'])['symbols'], ['first'])
        self.assertEqual(transaction(self.prepared, ['middle', 'other'])['symbols'], ['first', 'other'])

    def test_unknown_function_blocks_whole_transaction(self):
        plan = transaction(self.prepared, ['first', 'absent'])
        self.assertEqual(plan['status'], 'blocked')
        self.assertEqual(plan['symbols'], [])

    def test_relocatable_file_is_not_an_image(self):
        native = self.root/'relocatable.o'
        subprocess.run(['clang-18', '-g', '-O2', '-c', self.root/'source.c', '-o', native], check=True)
        result = subprocess.run([self.reader, self.root/'source.bc', native], capture_output=True)
        self.assertNotEqual(result.returncode, 0)
        self.assertIn(b'linked executable ELF', result.stderr)

    def test_missing_site_blocks_all_inline_owners(self):
        inventory = json.loads(json.dumps(self.inventory))
        for row in inventory['entries']:
            if row['symbol'] == 'second':
                row['entry_kind'] = 'missing_entry'
        plan = transaction(units(inventory), ['helper', 'other'])
        self.assertEqual(plan['symbols'], [])
        self.assertEqual(plan['refusals'], [dict(function='helper', symbol='second', reason='missing_entry')])

    def test_same_static_name_in_different_files_stays_separate(self):
        modules = []
        for number in [1, 2]:
            source = self.root/('local'+str(number)+'.c')
            source.write_text('static __attribute__((always_inline)) inline long same(long x) { return x*'+str(11+number)+'; }\n'
                              'long container'+str(number)+'(long x) { return same(x)+1; }\n')
            target = source.with_suffix('.bc')
            subprocess.run(['clang-18', '-g', '-O2', '-Xclang', '-disable-llvm-passes',
                            '-emit-llvm', '-c', source, '-o', target], check=True)
            modules.append(target)
        merged = self.root/'locals.bc'
        subprocess.run(['llvm-link-18', *modules, '-o', merged], check=True)
        native = self.root/'locals.o'
        subprocess.run(['clang-18', '-g', '-O2', '-r', self.root/'local1.c', self.root/'local2.c',
                        '-o', native], check=True)
        # Use a final linked ELF: relocatable DWARF addresses are not native
        # execution addresses and must not be used as a linking inventory.
        driver = self.root/'driver.c'
        driver.write_text('long container1(long); long container2(long);\n'
                          'int main(int x,char **v) { return container1(x)+container2(x); }\n')
        image = self.root/'locals-image'
        subprocess.run(['clang-18', '-g', '-O2', '-no-pie', driver, native, '-o', image], check=True)
        rows = json.loads(subprocess.check_output([self.reader, merged, image]))['functions']
        same = [r for r in rows if r['source_name'] == 'same']
        self.assertEqual(len(same), 2)
        self.assertEqual({tuple(r['native_copies']) for r in same}, {('container1',), ('container2',)})


if __name__ == '__main__':
    unittest.main()
