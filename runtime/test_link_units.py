"""Real C/LLVM/DWARF controls for source-based transaction expansion."""
import json
import os
import subprocess
import tempfile
import unittest
from pathlib import Path
from runtime.link_units import transaction, units, selection, check_manifest, write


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

    def test_optimized_away_definition_is_selected_from_native_inline_ranges(self):
        optimized = self.root/'optimized-source.bc'
        subprocess.run(['clang-18', '-g', '-O2', '-emit-llvm', '-c',
                        self.root/'source.c', '-o', optimized], check=True)
        inventory = json.loads(subprocess.check_output([
            self.reader, optimized, self.root/'image']))
        prepared = units(inventory)
        helper, = [row for row in prepared if row['source_name'] == 'helper']
        self.assertEqual(helper['origin'], 'dwarf_inline')
        self.assertEqual(helper['native_definitions'], [])
        self.assertEqual(helper['symbols'], ['first', 'second'])
        self.assertEqual(transaction(prepared, ['helper'])['symbols'], ['first', 'second'])
        self.assertEqual(transaction(prepared, [helper['function']])['symbols'], ['first', 'second'])
        self.assertGreater(len(prepared), inventory['llvm_definitions'])

    def test_nested_inline_copy_is_a_unit(self):
        self.assertEqual(self.by_name['middle']['symbols'], ['first'])

    def test_directional_units_do_not_merge_other_helper_callers(self):
        self.assertEqual(transaction(self.prepared, ['first'])['symbols'], ['first'])
        self.assertEqual(transaction(self.prepared, ['middle', 'other'])['symbols'], ['first', 'other'])

    def stripped_inventory(self, *symbols, optimized=False):
        """Keep real inline DWARF while removing an owner's ELF symbol."""
        image = self.root/('stripped-'+'-'.join(symbols))
        subprocess.run(['llvm-objcopy-18', *['--strip-symbol='+name for name in symbols],
                        self.root/'image', image], check=True)
        source = self.root/'source.bc'
        if optimized:
            source = self.root/'stripped-source-optimized.bc'
            subprocess.run(['opt-18', '-passes=default<O2>', self.root/'source.bc',
                            '-o', source], check=True)
        return json.loads(subprocess.check_output([self.reader, source, image]))

    def test_missing_inline_owner_refuses_the_whole_change(self):
        prepared = units(self.stripped_inventory('second'))
        helper, = [r for r in prepared if r['function'] == 'helper']
        self.assertEqual(helper['symbols'], ['first'])
        self.assertEqual(helper['unresolved_native_ranges'], 1)
        plan = transaction(prepared, ['helper', 'other'])
        self.assertEqual(plan['symbols'], [])
        self.assertEqual(plan['refusals'], [dict(function='helper', symbol='helper',
                                               reason='unresolved_native_range')])

    def test_missing_inline_owner_cannot_be_fixed_by_reserving_known_entries(self):
        plan = transaction(units(self.stripped_inventory('second')), ['helper'],
                           reserve_entries=True)
        self.assertEqual(plan['status'], 'blocked')
        self.assertEqual(plan['symbols'], [])
        self.assertEqual(plan['refusals'][0]['reason'], 'unresolved_native_range')

    def test_missing_owner_does_not_block_unrelated_source_units(self):
        prepared = units(self.stripped_inventory('second'))
        for name in ['first', 'middle', 'other']:
            self.assertEqual(transaction(prepared, [name])['status'], 'prepared')
        self.assertEqual(transaction(prepared, ['middle'])['symbols'], ['first'])

    def test_missing_nested_inline_owner_is_retained(self):
        prepared = units(self.stripped_inventory('first'))
        middle, = [r for r in prepared if r['function'] == 'middle']
        self.assertEqual(middle['unresolved_native_ranges'], 1)
        self.assertEqual(middle['status'], 'blocked')
        self.assertEqual(transaction(prepared, ['helper'])['symbols'], [])

    def test_optimized_away_helper_with_no_resolved_owners_is_still_reported(self):
        inventory = self.stripped_inventory('first', 'second', optimized=True)
        prepared = units(inventory)
        helper, = [r for r in prepared if r['source_name'] == 'helper']
        self.assertEqual(helper['origin'], 'dwarf_inline')
        self.assertEqual(helper['symbols'], [])
        self.assertEqual(helper['unresolved_native_ranges'], 2)
        reasons = {r['reason'] for r in transaction(prepared, ['helper'])['refusals']}
        self.assertEqual(reasons, {'no_surviving_native_copy', 'unresolved_native_range'})

    def test_missing_owner_refuses_before_native_build_or_load(self):
        from runtime.native_link import main
        with tempfile.TemporaryDirectory(dir=self.root) as directory:
            root = Path(directory)
            write(root/'units.json.gz', units(self.stripped_inventory('second')))
            (root/'changed').write_text('helper\n')
            (root/'manifest').write_text('first a b\n')
            args = ['--mode', 'native-comparison', '--units', str(root/'units.json.gz'),
                    '--functions', str(root/'changed'), '--manifest', str(root/'manifest')]
            for name in ['sdk', 'libbpf', 'image', 'work', 'out', 'workload']:
                args += ['--'+name, str(root/name)]
            with self.assertRaisesRegex(ValueError, 'unresolved_native_range'):
                main(args)
            self.assertFalse((root/'work').exists())
            self.assertFalse((root/'out').exists())

    def test_old_reader_inventory_requires_new_owner_accounting(self):
        inventory = json.loads(json.dumps(self.inventory))
        inventory['schema'] = 2
        for row in inventory['functions']:
            row.pop('unresolved_native_ranges')
        plan = transaction(units(inventory), ['helper'], reserve_entries=True)
        self.assertEqual(plan['symbols'], [])
        self.assertEqual(plan['refusals'], [dict(function='helper', symbol='helper',
                                               reason='missing_native_range_accounting')])

    def test_old_saved_units_cannot_bypass_owner_accounting(self):
        prepared = json.loads(json.dumps(self.prepared))
        for row in prepared:
            row.pop('unresolved_native_ranges')
        plan = transaction(prepared, ['helper'])
        self.assertEqual(plan['symbols'], [])
        self.assertEqual(plan['refusals'][0]['reason'], 'missing_native_range_accounting')

    def test_missing_owner_refuses_before_compiling_a_native_generation(self):
        from runtime.native_build import main
        with tempfile.TemporaryDirectory(dir=self.root) as directory:
            root = Path(directory)
            write(root/'units.json.gz', units(self.stripped_inventory('second')))
            (root/'changed').write_text('helper\n')
            args = ['--units', str(root/'units.json.gz'), '--functions', str(root/'changed')]
            for name in ['build', 'source-tree', 'extractor', 'out', 'source', 'recipe']:
                args += ['--'+name, str(root/name)]
            with self.assertRaisesRegex(ValueError, 'unresolved_native_range'):
                main(args)
            self.assertFalse((root/'out').exists())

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

    def test_missing_inline_container_can_request_complete_reservation(self):
        inventory = json.loads(json.dumps(self.inventory))
        for row in inventory['entries']:
            if row['symbol'] == 'second':
                row['entry_kind'] = 'missing_entry'
        requested = transaction(units(inventory), ['helper'], reserve_entries=True)
        self.assertEqual(requested['status'], 'prepared')
        self.assertEqual(requested['symbols'], ['first', 'second'])
        self.assertEqual(transaction(units(inventory), ['helper'])['symbols'], [])

    def test_discarded_container_still_refuses_reservation(self):
        inventory = json.loads(json.dumps(self.inventory))
        for row in inventory['entries']:
            if row['symbol'] == 'second':
                row['entry_kind'] = 'discarded_text'
        requested = transaction(units(inventory), ['helper', 'other'], reserve_entries=True)
        self.assertEqual(requested['symbols'], [])
        self.assertEqual(requested['refusals'], [dict(function='helper', symbol='second', reason='discarded_text')])

    def test_native_manifest_cannot_omit_an_inline_container(self):
        plan = transaction(self.prepared, ['helper'])
        with self.assertRaisesRegex(ValueError, 'second'):
            check_manifest(plan, ['first new_first other_first'])
        with self.assertRaisesRegex(ValueError, 'duplicate'):
            check_manifest(plan, ['first new_first other_first'] * 2)
        with self.assertRaisesRegex(ValueError, 'extra'):
            check_manifest(plan, ['first a b', 'second c d', 'other e f'])
        check_manifest(plan, ['second c d', 'first a b'])

    def test_changed_inline_body_rebuilds_both_native_entries(self):
        tool = os.environ['RT_NATIVE_VERSION_EXTRACTOR']
        write(self.root/'units.json.gz', self.prepared)
        (self.root/'changed.txt').write_text('# source change\nhelper\n')
        plan = selection(self.root/'units.json.gz', self.root/'changed.txt')
        (self.root/'roots.txt').write_text('\n'.join(plan['symbols'])+'\n')
        source = (self.root/'source.c').read_text().replace('(x*17)^73', '(x*19)^73')
        (self.root/'changed.c').write_text(source)
        subprocess.run(['clang-18', '-g', '-O2', '-Xclang', '-disable-llvm-passes',
                        '-emit-llvm', '-c', self.root/'changed.c', '-o', self.root/'changed.bc'], check=True)
        subprocess.run([tool, 'prepare', self.root/'changed.bc', self.root/'roots.txt',
                        'changed', self.root/'prepared.bc', self.root/'prepare.json'], check=True)
        subprocess.run(['opt-18', '-passes=default<O2>', self.root/'prepared.bc',
                        '-o', self.root/'optimized.bc'], check=True)
        subprocess.run([tool, 'extract', self.root/'optimized.bc', self.root/'roots.txt',
                        'changed', self.root/'extracted.bc', self.root/'extracted.json'], check=True)
        entries = json.loads((self.root/'extracted.json').read_text())['entries']
        self.assertEqual([r['source'] for r in entries], ['first', 'second'])
        driver = self.root/'changed-driver.c'
        driver.write_text('long changed_0(long); long changed_1(long);\n'
                          'int main(void){for(long x=-100;x<100;++x){long h=(x*19)^73;'
                          'if(changed_0(x)!=h+9||changed_1(x)!=h-9)return 1;}return 0;}\n')
        subprocess.run(['clang-18', '-O2', self.root/'extracted.bc', driver,
                        '-o', self.root/'changed-test'], check=True)
        subprocess.run([self.root/'changed-test'], check=True)

    def test_native_link_refuses_incomplete_unit_before_build_or_load(self):
        from runtime.native_link import main
        with tempfile.TemporaryDirectory(dir=self.root) as directory:
            root = Path(directory)
            write(root/'units.json.gz', self.prepared)
            (root/'changed').write_text('helper\n')
            (root/'manifest').write_text('first a b\n')
            args = ['--mode', 'native-comparison', '--units', str(root/'units.json.gz'),
                    '--functions', str(root/'changed'), '--manifest', str(root/'manifest')]
            for name in ['sdk', 'libbpf', 'image', 'work', 'out', 'workload']:
                args += ['--'+name, str(root/name)]
            with self.assertRaisesRegex(ValueError, 'second'):
                main(args)
            self.assertFalse((root/'work').exists())
            self.assertFalse((root/'out').exists())

    def test_appended_native_manifest_must_keep_all_inline_containers(self):
        from runtime.native_link import main
        with tempfile.TemporaryDirectory(dir=self.root) as directory:
            root = Path(directory)
            write(root/'units.json.gz', self.prepared)
            (root/'changed').write_text('helper\n')
            (root/'manifest').write_text('first a b\nsecond c d\n')
            (root/'later').write_text('first e f\n')
            (root/'generations').write_text('/later.ko /later.tsv\n')
            args = ['--mode', 'native-comparison', '--units', str(root/'units.json.gz'),
                    '--functions', str(root/'changed'), '--manifest', str(root/'manifest'),
                    '--generations', str(root/'generations'), '--file', 'later.tsv='+str(root/'later')]
            for name in ['sdk', 'libbpf', 'image', 'work', 'out', 'workload']:
                args += ['--'+name, str(root/name)]
            with self.assertRaisesRegex(ValueError, 'second'):
                main(args)
            self.assertFalse((root/'work').exists())
            self.assertFalse((root/'out').exists())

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
        # Real optimized source no longer has either static definition. A
        # bare C name is now ambiguous; each declaration remains selectable.
        optimized = self.root/'locals-optimized.bc'
        subprocess.run(['opt-18', '-passes=default<O2>', merged, '-o', optimized], check=True)
        prepared = units(json.loads(subprocess.check_output([self.reader, optimized, image])))
        same = [r for r in prepared if r['source_name'] == 'same']
        self.assertEqual(len(same), 2)
        self.assertTrue(all(r['origin'] == 'dwarf_inline' for r in same))
        plan = transaction(prepared, ['same'])
        self.assertEqual(plan['symbols'], [])
        self.assertEqual(plan['refusals'][0]['reason'], 'ambiguous_source_function')
        self.assertEqual(len(plan['refusals'][0]['candidates']), 2)
        for row in same:
            plan = transaction(prepared, [row['function']], reserve_entries=True)
            self.assertEqual(plan['symbols'], row['native_copies'])


if __name__ == '__main__':
    unittest.main()
