"""Real C/LLVM/DWARF controls for source-based transaction expansion."""
import json
import os
import subprocess
import tempfile
import unittest
from pathlib import Path
from runtime.link.link_units import transaction, units, selection, check_manifest, write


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

    def record_fixture(self, directory, *, thin=False, strip_debug=False, noinline=False, alwaysinline=False):
        root=Path(directory)
        attribute='__attribute__((always_inline)) ' if alwaysinline else '__attribute__((noinline)) ' if noinline else ''
        (root/'callee.c').write_text('static _Bool ready;void set_ready(int x){ready=x;} '+attribute+'_Bool helper(void){return ready;}\n')
        (root/'middle.c').write_text('extern _Bool helper(void);_Bool middle(void){return !helper();}\n')
        (root/'caller.c').write_text('extern _Bool helper(void),middle(void);void set_ready(int);__attribute__((noinline))long first(long x){return middle()?x+1:-19;}__attribute__((noinline))long second(long x){return helper()?x+3:-17;}int main(int n,char **v){set_ready(n);return first(n)+second(n);}const void *__start_mcount_loc[] __attribute__((section(".sites"),used))={helper,middle,first,second,main};const void *__stop_mcount_loc[0] __attribute__((section(".sites"),used));\n')
        lto='-flto=thin' if thin else '-flto'
        for stem in ['callee','middle','caller']:
            subprocess.run(['clang-18','-g','-Os',lto,'-fno-pie','-c',root/(stem+'.c'),'-o',root/(stem+'.o')],check=True,capture_output=True)
        subprocess.run(['clang-18','-g','-Os',lto,'-fno-pie','-no-pie','-fuse-ld=lld-18',root/'callee.o',root/'middle.o',root/'caller.o','-Wl,--opt-remarks-filename,'+str(root/'inline.yaml'),'-Wl,--opt-remarks-format,yaml','-Wl,--opt-remarks-passes,(inline|always-inline)','-o',root/'image'],check=True,capture_output=True)
        for stem in ['callee','middle','caller']:
            subprocess.run(['clang-18','-g','-O2','-emit-llvm','-Xclang','-disable-llvm-passes','-c',root/(stem+'.c'),'-o',root/(stem+'.bc')],check=True,capture_output=True)
        subprocess.run(['llvm-link-18',root/'callee.bc',root/'middle.bc',root/'caller.bc','-o',root/'source.bc'],check=True,capture_output=True)
        (root/'callee.bc').write_bytes((root/'source.bc').read_bytes())
        if strip_debug:
            subprocess.run(['llvm-objcopy-18','--remove-section=.debug_info',root/'image'],check=True,capture_output=True)
        return root,sorted(root.glob('*.yaml'))

    def test_inlining_records_restore_erased_inline_scopes_and_nested_callers(self):
        with tempfile.TemporaryDirectory() as directory:
            root,records=self.record_fixture(directory,strip_debug=True)
            old=json.loads(subprocess.check_output([self.reader,root/'callee.bc',root/'image']))
            new=json.loads(subprocess.check_output([self.reader,root/'callee.bc',root/'image',*records]))
            before,=[r for r in units(old) if r['function']=='helper']
            after,=[r for r in units(new) if r['function']=='helper']
            self.assertEqual(before['symbols'],['helper'])
            self.assertEqual(after['symbols'],['first','helper','middle','second'])
            self.assertEqual(after['status'],'prepared')
            self.assertGreater(new['optimization_inline_records'],0)
            duplicated=json.loads(subprocess.check_output([self.reader,root/'callee.bc',root/'image',*records,*records]))
            self.assertEqual(transaction(units(duplicated),['helper'])['symbols'],after['symbols'])

    def test_thin_lto_records_include_all_backend_files(self):
        with tempfile.TemporaryDirectory() as directory:
            root,records=self.record_fixture(directory,thin=True,strip_debug=True)
            self.assertGreater(len(records),1)
            result=json.loads(subprocess.check_output([self.reader,root/'callee.bc',root/'image',*records]))
            self.assertEqual(transaction(units(result),['helper'])['symbols'],['first','helper','middle','second'])

    def test_default_record_directory_includes_nested_compiler_outputs(self):
        from runtime.link.link_units import main, read
        with tempfile.TemporaryDirectory() as directory:
            root,records=self.record_fixture(directory,thin=True,strip_debug=True)
            nested=root/'inlining'/'kernel'/'subsystem'
            nested.mkdir(parents=True)
            for record in records:record.rename(nested/record.name)
            output=root/'readback'
            main(['--reader',str(self.reader),'--source',str(root/'source.bc'),
                  '--image',str(root/'image'),'--out',str(output)])
            plan=transaction(read(output/'units.json.gz'),['helper'])
            self.assertEqual(plan['status'],'prepared')
            self.assertEqual(plan['symbols'],['first','helper','middle','second'])

    def test_missed_inlining_records_do_not_turn_calls_into_copies(self):
        with tempfile.TemporaryDirectory() as directory:
            root,records=self.record_fixture(directory,noinline=True,strip_debug=True)
            self.assertTrue(any('!Missed' in p.read_text() for p in records))
            result=json.loads(subprocess.check_output([self.reader,root/'callee.bc',root/'image',*records]))
            self.assertEqual(transaction(units(result),['helper'])['symbols'],['helper'])

    def test_always_inline_passed_records_restore_callers(self):
        with tempfile.TemporaryDirectory() as directory:
            root,records=self.record_fixture(directory,alwaysinline=True,strip_debug=True)
            self.assertTrue(any('AlwaysInline' in p.read_text() for p in records))
            result=json.loads(subprocess.check_output([self.reader,root/'callee.bc',root/'image',*records]))
            self.assertEqual(transaction(units(result),['helper'])['symbols'],['first','helper','middle','second'])

    def test_inlined_private_definition_cannot_bind_another_files_static_name(self):
        with tempfile.TemporaryDirectory() as directory:
            root=Path(directory)
            (root/'a.c').write_text('static __attribute__((always_inline)) inline int helper(int x){return x*3+7;}__attribute__((noinline)) int first(int x){return helper(x)+1;}\n')
            (root/'b.c').write_text('static __attribute__((used,noinline)) int helper(int x){return x+100;}int second(int x){return helper(x);}\n')
            (root/'main.c').write_text('int first(int),second(int);int main(int n,char **v){return first(n)+second(n);}\n')
            for stem in ['a','b','main']:
                subprocess.run(['clang-18','-g','-O2','-fno-pie','-fsave-optimization-record','-foptimization-record-file='+str(root/(stem+'.yaml')),'-c',root/(stem+'.c'),'-o',root/(stem+'.o')],check=True,capture_output=True)
            subprocess.run(['clang-18','-fno-pie','-no-pie',root/'a.o',root/'b.o',root/'main.o','-o',root/'image'],check=True,capture_output=True)
            subprocess.run(['clang-18','-g','-O2','-emit-llvm','-Xclang','-disable-llvm-passes','-c',root/'a.c','-o',root/'source.bc'],check=True,capture_output=True)
            result=json.loads(subprocess.check_output([self.reader,root/'source.bc',root/'image']))
            helper,=[r for r in result['functions'] if r['function']=='helper']
            self.assertEqual(helper['native_definitions'],[])
            self.assertNotIn('helper',helper['native_copies'])
            restored=json.loads(subprocess.check_output([self.reader,root/'source.bc',root/'image',root/'a.yaml']))
            helper,=[r for r in restored['functions'] if r['function']=='helper']
            self.assertEqual(helper['native_definitions'],[])
            self.assertEqual(helper['native_copies'],['first'])

    def test_inlining_record_with_unresolved_native_owner_refuses_entire_unit(self):
        with tempfile.TemporaryDirectory() as directory:
            root,records=self.record_fixture(directory,strip_debug=True)
            subprocess.run(['llvm-objcopy-18','--strip-symbol=first',root/'image'],check=True,capture_output=True)
            result=json.loads(subprocess.check_output([self.reader,root/'callee.bc',root/'image',*records]))
            plan=transaction(units(result),['helper'])
            self.assertEqual(plan['symbols'],[])
            self.assertIn('unresolved_inline_record',{r['reason'] for r in plan['refusals']})

    def test_discarded_weak_source_cannot_bind_the_winning_definition(self):
        with tempfile.TemporaryDirectory() as directory:
            root=Path(directory)
            (root/'weak.c').write_text('__attribute__((weak,noinline)) int helper(int x){return x*3+7;}int first(int x){return helper(x)+1;}\n')
            (root/'winner.c').write_text('__attribute__((noinline)) int helper(int x){return x+100;}\n')
            (root/'main.c').write_text('int first(int),helper(int);int main(void){return first(3)!=104 || helper(7)!=107;}const void *__start_mcount_loc[] __attribute__((section(".sites"),used))={helper,first,main};const void *__stop_mcount_loc[0] __attribute__((section(".sites"),used));\n')
            subprocess.run(['clang-18','-O2','-g','-fno-pie','-no-pie',root/'weak.c',root/'winner.c',root/'main.c','-o',root/'image'],check=True,capture_output=True)
            subprocess.run([root/'image'],check=True)
            subprocess.run(['clang-18','-O2','-g','-emit-llvm','-Xclang','-disable-llvm-passes','-c',root/'weak.c','-o',root/'source.bc'],check=True,capture_output=True)
            inventory=json.loads(subprocess.check_output([self.reader,root/'source.bc',root/'image']))
            prepared=units(inventory)
            weak,=[r for r in prepared if r['function']=='helper']
            self.assertEqual(weak['native_definitions'],[])
            self.assertEqual(weak['native_copies'],[])
            self.assertEqual(transaction(prepared,['helper','first'])['symbols'],[])
            winner,=[r for r in prepared if r['source_name']=='helper' and r['file']==str(root/'winner.c')]
            self.assertEqual(transaction(prepared,[winner['function']])['symbols'],['helper'])
            self.assertEqual(transaction(prepared,['first'])['symbols'],['first'])
            (root/'external.c').write_text('int helper(int x){return x*9;}\n')
            subprocess.run(['clang-18','-O2','-g','-emit-llvm','-c',root/'external.c','-o',root/'external.bc'],check=True,capture_output=True)
            mismatched=units(json.loads(subprocess.check_output([self.reader,root/'external.bc',root/'image'])))
            external,=[r for r in mismatched if r['function']=='helper']
            self.assertEqual(external['native_definitions'],[])
            self.assertEqual(transaction(mismatched,['helper'])['symbols'],[])
            stripped=root/'stripped'
            subprocess.run(['llvm-objcopy-18','--remove-section=.debug_info',root/'image',stripped],check=True,capture_output=True)
            missing=units(json.loads(subprocess.check_output([self.reader,root/'source.bc',stripped])))
            weak,=[r for r in missing if r['function']=='helper']
            self.assertEqual(weak['native_definitions'],[])
            self.assertEqual(weak['unresolved_native_ranges'],1)
            self.assertEqual(transaction(missing,['helper'])['symbols'],[])

    def test_bad_inlining_record_refuses_before_inventory_publication(self):
        with tempfile.TemporaryDirectory() as directory:
            root,records=self.record_fixture(directory)
            bad=root/'bad.yaml';bad.write_text('--- !Passed\nPass: inline\nName: Inlined\nFunction: first\nArgs: []\n...\n')
            result=subprocess.run([self.reader,root/'callee.bc',root/'image',bad],capture_output=True)
            self.assertNotEqual(result.returncode,0)
            self.assertIn(b'lacks caller/callee',result.stderr)
            self.assertEqual(result.stdout,b'')

    def test_record_input_disambiguates_equal_static_names_without_callee_locations(self):
        with tempfile.TemporaryDirectory() as directory:
            root=Path(directory)
            records=[];modules=[]
            for stem,entry,factor in [('a','first',3),('b','second',7)]:
                source=root/(stem+'.c')
                source.write_text('static __attribute__((always_inline)) inline int helper(int x){return x*'
                    +str(factor)+';}\nint '+entry+'(int x){return helper(x)+1;}\n')
                module=root/(stem+'.bc');modules.append(module)
                subprocess.run(['clang-18','-O2','-g','-emit-llvm','-Xclang','-disable-llvm-passes',
                    '-c',source,'-o',module],check=True,capture_output=True)
                record=root/(stem+'.yaml');records.append(record)
                # This is the observed compiler-record shape: an actual caller
                # location, with no CalleeLoc for its static inline definition.
                record.write_text('--- !Passed\nPass: inline\nName: Inlined\nFunction: '+entry
                    +'\nArgs:\n  - Callee: helper\n  - Caller: '+entry
                    +'\n    DebugLoc: { File: '+str(source)+', Line: 2, Column: 0 }\n...\n')
            (root/'main.c').write_text('int first(int),second(int);int main(void){return first(2)+second(3);}'
                'const void *__start_mcount_loc[] __attribute__((section(".sites"),used))={first,second,main};'
                'const void *__stop_mcount_loc[0] __attribute__((section(".sites"),used));')
            subprocess.run(['clang-18','-O2','-g','-fno-pie','-no-pie',root/'a.c',root/'b.c',
                root/'main.c','-o',root/'image'],check=True,capture_output=True)
            subprocess.run(['llvm-link-18',*modules,'-o',root/'source.bc'],check=True,capture_output=True)
            command=[self.reader,root/'source.bc',root/'image',*records]
            before=units(json.loads(subprocess.check_output(command)))
            self.assertEqual(transaction(before,['helper'])['status'],'blocked')
            arguments=[word for record,module in zip(records,modules)
                       for word in ['--inline-input',record,module]]
            inventory=json.loads(subprocess.check_output([*command,*arguments]));after=units(inventory)
            self.assertEqual(inventory['inline_record_input_modules'],2)
            self.assertEqual(transaction(after,['helper'])['symbols'],['first'])
            other,=[row for row in after if row['source_name']=='helper'and row['function']!='helper']
            self.assertEqual(transaction(after,[other['function']])['symbols'],['second'])
            ambiguous=units(json.loads(subprocess.check_output([*command,*arguments,
                '--inline-input',records[0],modules[1]])))
            self.assertEqual(transaction(ambiguous,['helper'])['status'],'blocked')
            mapping=root/'inputs.json';mapping.write_text(json.dumps([
                dict(record=str(record),input=str(module))for record,module in zip(records,modules)]))
            from runtime.link.link_units import main,read
            main(['--reader',str(self.reader),'--source',str(root/'source.bc'),'--image',str(root/'image'),
                '--inlining-record',str(records[0]),'--inlining-record',str(records[1]),
                '--inline-input-map',str(mapping),'--out',str(root/'out')])
            self.assertEqual(transaction(read(root/'out/units.json.gz'),['helper'])['symbols'],['first'])

    def test_discarded_weak_owner_needs_actual_input_and_live_strong_definition(self):
        with tempfile.TemporaryDirectory() as directory:
            root=Path(directory);weak=root/'weak.c'
            text=('static __attribute__((always_inline)) inline int leaf(int x){return x+7;}\n'
                  '__attribute__((weak)) int fallback(int x){return leaf(x)+3;}\n'
                  '__attribute__((noinline)) int live(int x){return leaf(x)+5;}\n')
            weak.write_text(text)
            (root/'winner.c').write_text('__attribute__((noinline)) int fallback(int x){return x+90;}\n')
            (root/'main.c').write_text('int fallback(int),live(int);int main(void){return fallback(2)+live(3);}'
                'const void *__start_mcount_loc[] __attribute__((section(".sites"),used))={fallback,live,main};'
                'const void *__stop_mcount_loc[0] __attribute__((section(".sites"),used));')
            for stem in ['weak','winner']:
                subprocess.run(['clang-18','-O2','-g','-emit-llvm','-Xclang','-disable-llvm-passes',
                    '-c',root/(stem+'.c'),'-o',root/(stem+'.bc')],check=True,capture_output=True)
            subprocess.run(['llvm-link-18',root/'weak.bc',root/'winner.bc','-o',root/'source.bc'],
                check=True,capture_output=True)
            subprocess.run(['clang-18','-O2','-g','-flto','-fuse-ld=lld-18','-fno-pie','-no-pie',weak,
                root/'winner.c',root/'main.c','-o',root/'image'],check=True,capture_output=True)
            record=root/'inline.yaml'
            record.write_text(''.join('--- !Passed\nPass: inline\nName: Inlined\nFunction: '+caller
                +'\nArgs:\n  - Callee: leaf\n    DebugLoc: { File: '+str(weak)
                +', Line: 1, Column: 0 }\n  - Caller: '+caller+'\n    DebugLoc: { File: '
                +str(weak)+', Line: '+str(line)+', Column: 0 }\n...\n'
                for caller,line in [('fallback',2),('live',3)]))
            command=[self.reader,root/'source.bc',root/'image',record]
            before=units(json.loads(subprocess.check_output(command)))
            self.assertEqual(transaction(before,['leaf'])['status'],'blocked')
            result=json.loads(subprocess.check_output([*command,'--inline-input',record,root/'weak.bc']))
            self.assertEqual(transaction(units(result),['leaf'])['symbols'],['live'])
            self.assertEqual([r['symbol']for r in result['discarded_weak_inline_owners']],['fallback'])
            # An address-taken weak input cannot use this narrow elimination
            # rule, even though ordinary strong binding may still discard it.
            weak.write_text(text+'int(*keep_fallback)(int)=fallback;\n')
            subprocess.run(['clang-18','-O2','-g','-emit-llvm','-Xclang','-disable-llvm-passes',
                '-c',weak,'-o',root/'weak-address.bc'],check=True,capture_output=True)
            refused=json.loads(subprocess.check_output([*command,'--inline-input',record,root/'weak-address.bc']))
            self.assertEqual(refused['discarded_weak_inline_owners'],[])
            self.assertEqual(transaction(units(refused),['leaf'])['status'],'blocked')
            stripped=root/'stripped-image'
            subprocess.run(['llvm-objcopy-18','--strip-symbol=fallback',root/'image',stripped],
                check=True,capture_output=True)
            missing=json.loads(subprocess.check_output([self.reader,root/'source.bc',stripped,record,
                '--inline-input',record,root/'weak.bc']))
            self.assertEqual(missing['discarded_weak_inline_owners'],[])
            self.assertEqual(transaction(units(missing),['leaf'])['status'],'blocked')

    def test_actual_typed_and_assembler_aliases_share_only_the_same_physical_entry(self):
        with tempfile.TemporaryDirectory() as directory:
            root=Path(directory)
            source=root/'aliases.c'
            source.write_text('__attribute__((noinline)) long original(long x){return x*7;}\n'
                'extern typeof(original) typed_alias __attribute__((alias("original")));\n'
                'extern int incompatible_alias(void) __attribute__((alias("original")));\n'
                '__asm__(".weak asm_alias\\n.set asm_alias,original");\n'
                'long caller(long x){return original(x)+5;}\n'
                'int main(int n,char **v){return caller(n);}\n'
                'const void *__start_mcount_loc[] __attribute__((section(".sites"),used))={original,caller,main};'
                'const void *__stop_mcount_loc[0] __attribute__((section(".sites"),used));')
            subprocess.run(['clang-18','-O2','-g','-fno-pie','-no-pie',source,'-o',root/'image'],
                check=True,capture_output=True)
            subprocess.run(['clang-18','-O2','-g','-emit-llvm','-Xclang','-disable-llvm-passes',
                '-c',source,'-o',root/'source.bc'],check=True,capture_output=True)
            result=json.loads(subprocess.check_output([self.reader,root/'source.bc',root/'image']))
            entries={row['symbol']:row for row in result['entries']}
            self.assertEqual(entries['typed_alias']['equivalent_entry'],'original')
            self.assertEqual(entries['asm_alias']['equivalent_entry'],'original')
            self.assertNotIn('equivalent_entry',entries['incompatible_alias'])
            self.assertEqual(transaction(units(result),['original'])['symbols'],['incompatible_alias','original'])
            # The original assembler assignment is still present in this input,
            # but the stock native link selects the strong override instead.
            (root/'override.c').write_text('long asm_alias(long x){return x+99;}')
            subprocess.run(['clang-18','-O2','-g','-fno-pie','-no-pie',source,root/'override.c',
                '-o',root/'overridden'],check=True,capture_output=True)
            overridden=json.loads(subprocess.check_output([self.reader,root/'source.bc',root/'overridden']))
            row,=[row for row in overridden['entries']if row['symbol']=='asm_alias']
            self.assertNotIn('equivalent_entry',row)

    def test_freed_init_copies_need_a_running_kernel_and_do_not_admit_init_only_bodies(self):
        with tempfile.TemporaryDirectory() as directory:
            root=Path(directory);source=root/'source.c'
            source.write_text('static __attribute__((always_inline)) inline int helper(int x){return (x*17)^73;}\n'
                '__attribute__((section(".init.text"),noinline)) int init_caller(int x){return helper(x)+3;}\n'
                '__attribute__((noinline)) int live(int x){return helper(x)+5;}\n'
                'int main(int n,char **v){return live(n);}\n'
                'const void *__start_mcount_loc[] __attribute__((section(".sites"),used))={init_caller,live,main};'
                'const void *__stop_mcount_loc[0] __attribute__((section(".sites"),used));')
            subprocess.run(['clang-18','-O2','-g','-fno-pie','-no-pie',source,
                '-Wl,--defsym,__init_begin=ADDR(.init.text)',
                '-Wl,--defsym,__init_end=ADDR(.init.text)+SIZEOF(.init.text)',
                '-o',root/'image'],check=True,capture_output=True)
            subprocess.run(['clang-18','-O2','-g','-emit-llvm','-Xclang','-disable-llvm-passes',
                '-c',source,'-o',root/'source.bc'],check=True,capture_output=True)
            command=[self.reader,root/'source.bc',root/'image']
            before=units(json.loads(subprocess.check_output(command)))
            self.assertEqual(transaction(before,['helper'])['status'],'blocked')
            self.assertIn('discarded_text',{r['reason']for r in transaction(before,['helper'])['refusals']})
            after=units(json.loads(subprocess.check_output([*command,'--after-initmem'])))
            plan=transaction(after,['helper'])
            self.assertEqual(plan['symbols'],['live'])
            self.assertTrue(plan['requires_system_running'])
            self.assertEqual(transaction(after,['init_caller'])['status'],'blocked')
            write(root/'units.gz',after);(root/'names').write_text('helper\n')
            self.assertTrue(selection(root/'units.gz',root/'names')['requires_system_running'])
            (root/'manifest').write_text('live first second\n')
            from runtime.native.native_link import main as native_link
            arguments=['--mode','native-comparison','--units',str(root/'units.gz'),
                       '--functions',str(root/'names'),'--manifest',str(root/'manifest')]
            for name in ['sdk','libbpf','image','work','out','workload']:
                arguments+=['--'+name,str(root/name)]
            with self.assertRaises(SystemExit):
                native_link(arguments)
            self.assertFalse((root/'work').exists())
            subprocess.run(['llvm-objcopy-18','--strip-symbol=__init_begin',root/'image',root/'no-bounds'],
                check=True,capture_output=True)
            missing=subprocess.run([self.reader,root/'source.bc',root/'no-bounds','--after-initmem'],capture_output=True)
            self.assertNotEqual(missing.returncode,0);self.assertEqual(missing.stdout,b'')

    def test_shared_command_discovers_record_directory(self):
        from runtime.link.link_units import main,read
        import importlib.util,shutil
        path=Path(__file__).resolve().parents[2]/'tools/componentizer/native_set/relink_registered_image.py'
        spec=importlib.util.spec_from_file_location('inline_record_retention',path)
        linker=importlib.util.module_from_spec(spec);spec.loader.exec_module(linker)
        with tempfile.TemporaryDirectory() as directory:
            root,records=self.record_fixture(directory,strip_debug=True)
            image=root/'metadata-image';image.mkdir();(image/'inlining').mkdir()
            (image/'inlining/stale.yaml').write_text('stale from an older object')
            raw=root/'raw';raw.mkdir()
            linker.retain_inlining_records(records,image,raw,replace=True)
            self.assertFalse((image/'inlining/stale.yaml').exists())
            shutil.copyfile(root/'image',image/'image')
            (root/'changed').write_text('helper\n')
            main(['--reader',str(self.reader),'--source',str(root/'callee.bc'),'--image',str(image/'image'),'--functions',str(root/'changed'),'--out',str(root/'out')])
            self.assertEqual(read(root/'out/transaction.json.gz')['symbols'],['first','helper','middle','second'])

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
        from runtime.native.native_link import main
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
        from runtime.native.native_build import main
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
        from runtime.native.native_link import main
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
        from runtime.native.native_link import main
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
