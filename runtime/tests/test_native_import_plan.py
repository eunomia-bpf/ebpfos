"""Real configured-source import discovery; no effects or verification claims."""
import gzip
import json
import os
import subprocess
import tempfile
import unittest
from pathlib import Path
from runtime.native.native_imports import main, merge_plans, write_plan_requests


class NativeImportPlan(unittest.TestCase):
    def setUp(self):
        self.tool = os.environ.get('RT_NATIVE_IMPORT_GENERATOR')
        if not self.tool:
            self.skipTest('set RT_NATIVE_IMPORT_GENERATOR')
        self.tmp = tempfile.TemporaryDirectory(); self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)

    def fixture(self, source, roots='root', exports='', other='', linked_original=False):
        source += '\nint main(void){return 0;}\n'
        (self.root/'source.c').write_text(source)
        (self.root/'other.c').write_text(other)
        subprocess.run(['clang-18', '-g', '-O2', '-emit-llvm', '-Xclang', '-disable-llvm-passes', '-c', self.root/'source.c', '-o', self.root/'source.bc'], check=True, capture_output=True)
        subprocess.run(['clang-18', '-g', '-O2', '-emit-llvm', '-c', self.root/'source.c', '-o', self.root/'original.bc'], check=True, capture_output=True)
        if linked_original:
            subprocess.run(['clang-18', '-g', '-O2', '-emit-llvm', '-c', self.root/'other.c', '-o', self.root/'other.bc'], check=True, capture_output=True)
            subprocess.run(['llvm-link-18', self.root/'original.bc', self.root/'other.bc', '-o', self.root/'linked.bc'], check=True, capture_output=True)
            (self.root/'original.bc').write_bytes((self.root/'linked.bc').read_bytes())
        subprocess.run(['clang-18', '-g', '-O2', self.root/'source.c', self.root/'other.c', '-o', self.root/'image'], check=True, capture_output=True)
        (self.root/'roots').write_text(roots+'\n')
        (self.root/'symbols').write_text(''.join('0 '+name+' vmlinux EXPORT_SYMBOL_GPL\n' for name in exports.split()))
        q = subprocess.run([self.tool, '--plan', self.root/'source.bc', self.root/'original.bc', self.root/'image', self.root/'roots', self.root/'symbols', self.root/'part.json'], capture_output=True)
        self.assertEqual(q.returncode, 0, q.stderr)
        return json.loads((self.root/'part.json').read_text())

    def test_private_helpers_stop_before_their_original_storage(self):
        part = self.fixture('static volatile int private_state=7;static int shared=9;void set(int x){shared=x;}static __attribute__((noinline,used)) int helper(int x){return private_state+x;}static __attribute__((always_inline)) inline int folded(int x){return x+1;}int root(int x){return helper(x)+folded(x)+shared;}')
        self.assertEqual(part['functions'], ['helper'])
        self.assertEqual(part['data'], [dict(variable='shared', owner='root')])
        self.assertEqual(part['inline_helpers'], ['folded'])
        self.assertEqual(part['status'], 'prepared')

    def test_private_padding_record_requests_its_original_alias(self):
        part=self.fixture('struct __attribute__((aligned(64))) record {int count;};static struct record shared={7};int root(int x){return shared.count+=x;}')
        self.assertEqual(part['status'],'prepared')
        self.assertEqual(part['data'],[dict(variable='shared',owner='root')])

    def test_new_public_padding_shape_keeps_ordinary_export_route(self):
        part=self.fixture('struct __attribute__((aligned(64))) record {int count;};struct record shared={7};int root(void){return ((volatile struct record *)&shared)->count;}')
        self.assertEqual(part['status'],'prepared')
        self.assertEqual(part['data'],[])
        self.assertEqual(part['ordinary_definitions'],['shared'])
        self.assertEqual([x['variable']for x in part['exports']],['shared'])

    def test_exported_alias_keeps_the_original_private_callee_boundary(self):
        part=self.fixture('static union {int value;char bytes[4];} hidden;static __attribute__((noinline)) int helper(int x){return hidden.value+x;}int root(int x){return helper(x);}extern typeof(helper) __ebpfos_native_import_helper __attribute__((alias("helper")));',exports='__ebpfos_native_import_helper')
        self.assertEqual(part['status'],'prepared')
        self.assertEqual(part['functions'],['helper'])
        self.assertEqual(part['data'],[])
        self.assertNotIn('helper',part['inline_helpers'])

    def test_unexported_alias_does_not_supply_an_import(self):
        part=self.fixture('static union {int value;char bytes[4];} hidden __attribute__((section(".init.data")));static __attribute__((noinline)) int helper(int x){return hidden.value+x;}int root(int x){return helper(x);}extern typeof(helper) __ebpfos_native_import_helper __attribute__((alias("helper")));')
        self.assertEqual(part['status'],'blocked')
        self.assertEqual(part['functions'],[])

    def test_another_declarations_alias_cannot_hide_private_storage(self):
        part=self.fixture('static union {int value;char bytes[4];} hidden __attribute__((section(".init.data")));static int helper(int x){return hidden.value+x;}int root(int x){return helper(x);}static int other(int x){return x+1;}extern typeof(other) __ebpfos_native_import_helper __attribute__((alias("other")));',exports='__ebpfos_native_import_helper')
        self.assertEqual(part['status'],'blocked')
        self.assertEqual(part['functions'],[])

    def test_selected_callee_is_not_an_original_import(self):
        part = self.fixture('int second(int x){return x+1;}int root(int x){return second(x);}', roots='root second')
        self.assertEqual(part['roots_found'], ['root', 'second'])
        self.assertEqual(part['functions'], [])
        self.assertEqual(part['exports'], [])
        roots={row['function']:row for row in part['root_plans']}
        self.assertEqual(roots['root']['selected_functions'], ['second'])
        self.assertEqual(roots['second']['selected_functions'], [])

    def test_each_root_keeps_shared_imports_and_its_own_refusals(self):
        part=self.fixture('extern int old(int);static union {int value;char bytes[4];} shared __attribute__((section(".init.data")));int first(int x){return old(x);}int second(int x){return old(x)+shared.value;}', roots='first second', exports='old', other='int old(int x){return x+1;}')
        roots={row['function']:row for row in part['root_plans']}
        self.assertEqual(roots['first']['ordinary_functions'], ['old'])
        self.assertEqual(roots['second']['ordinary_functions'], ['old'])
        self.assertEqual(roots['first']['status'], 'prepared')
        self.assertEqual(roots['second']['status'], 'blocked')
        self.assertEqual(part['status'], 'blocked')

    def test_always_inline_helper_is_not_imported_even_with_a_native_symbol(self):
        part = self.fixture('static __attribute__((always_inline,used)) inline int folded(int x){return x+1;}int root(int x){return folded(x);}')
        self.assertEqual(part['functions'], [])
        self.assertEqual(part['inline_helpers'], ['folded'])

    def test_inlined_private_helper_cannot_import_another_units_same_name(self):
        source = 'static int helper(int x){return x+1;}int root(int x){return helper(x);}'
        other = 'static __attribute__((used,noinline)) int helper(int x){return x+99;}int other(void){return helper(1);}'
        part = self.fixture(source, other=other)
        self.assertEqual(part['functions'], [])
        self.assertEqual(part['inline_helpers'], ['helper'])
        extractor = os.environ.get('RT_NATIVE_VERSION_EXTRACTOR')
        if not extractor:self.skipTest('set RT_NATIVE_VERSION_EXTRACTOR for host execution')
        def run(*args):return subprocess.run(list(map(str,args)),capture_output=True,check=True)
        run(extractor, 'prepare', self.root/'source.bc', self.root/'roots', 'planned', self.root/'prepared.bc', self.root/'prepare.json')
        run('opt-18', '-passes=default<O2>', self.root/'prepared.bc', '-o', self.root/'optimized.bc')
        run(extractor, 'extract', self.root/'optimized.bc', self.root/'roots', 'planned', self.root/'version.bc', self.root/'extract.json')
        run('opt-18', '-passes=globaldce,strip-dead-prototypes', self.root/'version.bc', '-o', self.root/'final.bc')
        run('clang-18', '-O2', '-Dmain=baseline_main', '-c', self.root/'source.c', '-o', self.root/'baseline.o')
        (self.root/'main.c').write_text('int root(int),planned_0(int),other(void);int main(void){return root(2)!=3||planned_0(2)!=3||other()!=100;}')
        run('clang-18', self.root/'baseline.o', self.root/'final.bc', self.root/'other.c', self.root/'main.c', '-o', self.root/'check')
        run(self.root/'check')

    def test_dead_assertion_call_is_removed_before_requests(self):
        part = self.fixture('extern void compile_error(void);int root(void){int zero=0;if(zero)compile_error();return 7;}')
        self.assertEqual(part['status'], 'blocked')
        self.assertEqual(part['refusals'][0]['reason'], 'no_original_native_function')
        out = self.root/'out'
        main(['--tool', self.tool, '--image', str(self.root/'image'), '--symbols', str(self.root/'symbols'), '--roots', str(self.root/'roots'), '--source-ir', str(self.root/'source.bc'), '--original-ir', str(self.root/'original.bc'), '--work', str(self.root/'work'), '--out', str(out)])
        self.assertEqual(json.loads((out/'plan.json').read_text())['status'], 'prepared')
        self.assertEqual(json.loads((out/'exports.json').read_text()), [])
        # The configured object is routinely rebuilt after exporting imports.
        # The plan must retain the exact bytes it read, including on refusal.
        for name,path in [('source-0',self.root/'source.bc'),('original-0',self.root/'original.bc'),('image',self.root/'image'),('symbols',self.root/'symbols')]:
            before=path.read_bytes();path.write_bytes(b'rebuilt after planning')
            self.assertEqual(gzip.decompress((out/('input-'+name+'.gz')).read_bytes()),before)

    def test_stock_and_new_public_function_exports_are_distinct(self):
        part = self.fixture('extern int old(int),fresh(int);int root(int x){return old(x)+fresh(x);}', exports='old', other='int old(int x){return x;}int fresh(int x){return x+1;}')
        self.assertEqual(part['ordinary_functions'], ['old'])
        self.assertEqual(part['exports'], [dict(function='fresh')])

    def test_pointer_cell_initializer_is_not_copied_or_traversed(self):
        part = self.fixture('static int a=7;static int *shared=&a;void set(int *p){shared=p;}int root(void){return *shared;}')
        self.assertEqual(part['data'], [dict(variable='shared', owner='root')])
        self.assertEqual(part['module_constants'], [])
        self.assertEqual(part['functions'], [])

    def test_anonymous_literal_keeps_existing_module_constant_path(self):
        part = self.fixture('const char *root(void){return "retained";}')
        self.assertEqual(part['data'], [])
        self.assertTrue(part['module_constants'])
        self.assertEqual(part['status'], 'prepared')

    def test_unsupported_storage_still_refuses_with_symbol_free_asm(self):
        part = self.fixture('static union {int value;char bytes[4];} shared __attribute__((section(".init.data")));void set(int x){shared.value=x;}int root(void){asm volatile("nop");return shared.value;}')
        self.assertEqual(part['status'], 'blocked')
        self.assertEqual({r['reason'] for r in part['refusals']}, {'unsupported_source_storage'})

    def test_boolean_storage_uses_its_original_byte(self):
        part = self.fixture('static _Bool shared;void set(int x){shared=x;}int root(void){return shared;}')
        self.assertEqual(part['status'], 'prepared')
        self.assertEqual(part['data'], [dict(variable='shared', owner='root')])

    def test_register_assembly_has_no_hidden_imports(self):
        part = self.fixture('unsigned root(unsigned x){unsigned r;asm("bsrl %1,%0":"=r"(r):"r"(x):"cc");return r;}')
        self.assertEqual(part['status'], 'prepared')
        self.assertEqual(part['functions'], [])
        self.assertEqual(part['data'], [])

    def test_memory_operand_keeps_its_typed_original_storage(self):
        part = self.fixture('int shared=7;int root(void){int x;asm("movl %1,%0":"=r"(x):"m"(shared));return x;}')
        self.assertEqual(part['status'], 'prepared')
        self.assertEqual(part['data'], [dict(variable='shared', owner='root')])

    def test_void_assembly_external_reference_is_not_skipped(self):
        part = self.fixture('int hidden=7;int root(void){asm volatile("movl hidden(%%rip),%%eax":::"eax");return 1;}')
        self.assertEqual(part['status'], 'blocked')
        self.assertIn('native assembly external symbol: hidden', [r['reason'] for r in part['refusals']])

    def test_assembly_function_uses_its_existing_module_export(self):
        part = self.fixture('int root(void){asm volatile("call old":::"memory");return 1;}',
                            exports='old', other='void old(void){}')
        self.assertEqual(part['status'], 'prepared')
        self.assertEqual(part['assembly_functions'], ['old'])
        self.assertEqual(part['root_plans'][0]['assembly_functions'], ['old'])
        self.assertEqual(part['functions'], [])
        self.assertEqual(part['ordinary_functions'], [])

    def test_unexported_assembly_function_still_refuses(self):
        part = self.fixture('int root(void){asm volatile("call old":::"memory");return 1;}',
                            other='void old(void){}')
        self.assertEqual(part['status'], 'blocked')
        self.assertIn('native assembly external symbol: old', [r['reason'] for r in part['refusals']])

    def test_extracted_assembly_calls_the_original_exported_body(self):
        extractor = os.environ.get('RT_NATIVE_VERSION_EXTRACTOR')
        if not extractor: self.skipTest('set RT_NATIVE_VERSION_EXTRACTOR')
        part = self.fixture('void root(void){asm volatile("call old":::"memory","cc");}',
                            exports='old', other='volatile int shared;void old(void){++shared;}')
        self.assertEqual(part['status'], 'prepared')
        def run(*args): return subprocess.run(list(map(str, args)), check=True, capture_output=True)
        run(extractor, 'prepare', self.root/'source.bc', self.root/'roots', 'planned', self.root/'prepared.bc', self.root/'prepare.json')
        run('opt-18', '-passes=default<O2>', self.root/'prepared.bc', '-o', self.root/'optimized.bc')
        run(extractor, 'extract', self.root/'optimized.bc', self.root/'roots', 'planned', self.root/'version.bc', self.root/'extract.json')
        run('opt-18', '-passes=globaldce,strip-dead-prototypes', self.root/'version.bc', '-o', self.root/'final.bc')
        run('clang-18', '-O2', '-Dmain=baseline_main', '-c', self.root/'source.c', '-o', self.root/'baseline.o')
        (self.root/'control.c').write_text('extern volatile int shared;void root(void),planned_0(void);int main(void){shared=0;root();planned_0();return shared!=2;}')
        run('clang-18', '-O2', self.root/'baseline.o', self.root/'other.c', self.root/'final.bc', self.root/'control.c', '-o', self.root/'control')
        run(self.root/'control')

    def test_exported_assembly_data_is_not_a_function_import(self):
        part = self.fixture('int hidden=7;int root(void){asm volatile("movl hidden(%%rip),%%eax":::"eax");return 1;}',
                            exports='hidden')
        self.assertEqual(part['status'], 'blocked')
        self.assertIn('native assembly external symbol: hidden', [r['reason'] for r in part['refusals']])

    def test_export_record_needs_a_defined_image_function(self):
        self.fixture('int root(void){asm volatile("call old":::"memory");return 1;}',
                     exports='old', other='void old(void){}')
        subprocess.run(['llvm-objcopy-18', '--strip-symbol=old', self.root/'image'], check=True, capture_output=True)
        q = subprocess.run([self.tool, '--plan', self.root/'source.bc', self.root/'original.bc', self.root/'image',
                            self.root/'roots', self.root/'symbols', self.root/'part.json'], capture_output=True)
        self.assertEqual(q.returncode, 0, q.stderr)
        part = json.loads((self.root/'part.json').read_text())
        self.assertEqual(part['status'], 'blocked')
        self.assertIn('native assembly external symbol: old', [r['reason'] for r in part['refusals']])

    def test_register_dependent_directive_cannot_hide_a_symbol(self):
        part = self.fixture('int hidden=7;int root(void){int r;asm(".ifc %0,%%eax\\nmovl hidden(%%rip),%0\\n.else\\nmovl $1,%0\\n.endif":"=r"(r));return r;}')
        self.assertEqual(part['status'], 'blocked')
        self.assertIn('native assembly directives need binding', [r['reason'] for r in part['refusals']])

    def test_smp_lock_record_keeps_the_original_memory_operand(self):
        part = self.fixture('int shared;void root(void){asm volatile(".pushsection .smp_locks,\\"a\\"\\n.balign 4\\n.long 671f - .\\n.popsection\\n671: lock incl %0":"+m"(shared)::"memory","cc");}')
        self.assertEqual(part['status'], 'prepared')
        self.assertEqual(part['data'], [dict(variable='shared', owner='root')])

    def test_fixed_metadata_does_not_hide_an_external_reference(self):
        part = self.fixture('int hidden;void root(void){asm volatile(".pushsection .records,\\"a\\"\\n.quad hidden\\n.popsection\\nnop");}')
        self.assertEqual(part['status'], 'blocked')
        self.assertIn('native assembly external symbol: hidden', [r['reason'] for r in part['refusals']])

    def test_fixed_metadata_resolves_an_exported_function(self):
        part = self.fixture('void root(void){asm volatile(".pushsection .records,\\"a\\"\\n.quad old\\n.popsection\\nnop");}',
                            exports='old', other='void old(void){}')
        self.assertEqual(part['status'], 'prepared')
        self.assertEqual(part['assembly_functions'], ['old'])

    def test_local_named_labels_are_not_directives(self):
        part = self.fixture('void root(void){asm volatile(".Lstart: nop\\njmp .Ldone\\n.Ldone: nop");}')
        self.assertEqual(part['status'], 'prepared')

    def test_macro_body_cannot_hide_a_register_dependent_import(self):
        part = self.fixture('int hidden;void root(void){asm volatile(".macro hidden_call\\nmovl hidden(%%rip),%%eax\\n.endm\\n.if 0\\nhidden_call\\n.endif":::"eax");}')
        self.assertEqual(part['status'], 'blocked')
        self.assertIn('native assembly directives need binding', [r['reason'] for r in part['refusals']])

    def test_assembler_symbol_assignment_stays_unresolved(self):
        part = self.fixture('void root(void){asm volatile(".Llocal = 1\\nnop");}')
        self.assertEqual(part['status'], 'blocked')
        self.assertIn('native assembly directives need binding', [r['reason'] for r in part['refusals']])

    def test_extracted_smp_lock_record_updates_original_storage(self):
        extractor = os.environ.get('RT_NATIVE_VERSION_EXTRACTOR')
        if not extractor: self.skipTest('set RT_NATIVE_VERSION_EXTRACTOR')
        part = self.fixture('extern volatile int shared;void root(void){asm volatile(".pushsection .smp_locks,\\"a\\"\\n.balign 4\\n.long 671f - .\\n.popsection\\n671: lock incl %0":"+m"(shared)::"memory","cc");}',
                            exports='shared', other='volatile int shared;')
        self.assertEqual(part['status'], 'prepared')
        def run(*args): return subprocess.run(list(map(str, args)), check=True, capture_output=True)
        run(extractor, 'prepare', self.root/'source.bc', self.root/'roots', 'planned', self.root/'prepared.bc', self.root/'prepare.json')
        run('opt-18', '-passes=default<O2>', self.root/'prepared.bc', '-o', self.root/'optimized.bc')
        run(extractor, 'extract', self.root/'optimized.bc', self.root/'roots', 'planned', self.root/'version.bc', self.root/'extract.json')
        run('opt-18', '-passes=globaldce,strip-dead-prototypes', self.root/'version.bc', '-o', self.root/'final.bc')
        run('clang-18', '-O2', '-Dmain=baseline_main', '-c', self.root/'source.c', '-o', self.root/'baseline.o')
        (self.root/'control.c').write_text('extern volatile int shared;void root(void),planned_0(void);int main(void){shared=0;root();planned_0();return shared!=2;}')
        run('clang-18', '-O2', self.root/'baseline.o', self.root/'other.c', self.root/'final.bc', self.root/'control.c', '-o', self.root/'control')
        run(self.root/'control')
        sections = run('llvm-readelf-18', '-S', self.root/'control').stdout
        self.assertIn(b'.smp_locks', sections)

    def test_symbolic_immediate_is_not_a_synthetic_import(self):
        part = self.fixture('int shared=7;unsigned long root(void){unsigned long p;asm("leaq %c1(%%rip),%0":"=r"(p):"i"(&shared));return p;}')
        self.assertEqual(part['status'], 'blocked')
        self.assertIn('native assembly symbolic immediate needs binding', [r['reason'] for r in part['refusals']])

    def test_assembly_successors_keep_an_explicit_refusal(self):
        part = self.fixture('int root(void){asm goto("jmp %l0":::: done);done:return 7;}')
        self.assertEqual(part['status'], 'blocked')
        self.assertIn('native assembly successors need binding', [r['reason'] for r in part['refusals']])

    def test_function_local_mutable_state_is_not_silently_private(self):
        part = self.fixture('int root(void){static int counter;return ++counter;}')
        self.assertEqual(part['status'], 'blocked')
        self.assertEqual(part['refusals'][0]['reason'], 'unresolved_private_storage')

    def test_unexported_external_data_needs_a_real_source_owner(self):
        part = self.fixture('extern int shared;int root(void){return shared;}', other='int shared=7;')
        self.assertEqual(part['status'], 'blocked')
        self.assertEqual(part['refusals'][0]['reason'], 'unresolved_external_data_owner')

    def test_stock_external_data_uses_ordinary_module_binding(self):
        part = self.fixture('extern int shared;int root(void){return shared;}', exports='shared', other='int shared=7;')
        self.assertEqual(part['status'], 'prepared')
        self.assertEqual(part['ordinary_data'], ['shared'])

    def test_exported_public_definition_is_bound_instead_of_copied(self):
        part = self.fixture('union item {int number;char bytes[4];};union item shared;int root(void){return shared.number;}', exports='shared')
        self.assertEqual(part['status'], 'prepared')
        self.assertEqual(part['ordinary_data'], ['shared'])
        self.assertEqual(part['ordinary_definitions'], ['shared'])
        self.assertEqual(part['data'], [])
        plan = merge_plans([('one',part)], ['root'])
        write_plan_requests(plan,self.root)
        imports=json.loads((self.root/'imports.json').read_text())
        self.assertEqual(imports['imports'], [dict(variable='shared',alias='shared')])
        self.assertEqual(imports['exports'], [])

    def test_exported_public_definition_needs_the_actual_data_symbol(self):
        self.fixture('union item {int number;char bytes[4];};union item shared;int root(void){return shared.number;}', exports='shared')
        subprocess.run(['llvm-objcopy-18','--strip-symbol=shared',self.root/'image'],check=True,capture_output=True)
        q=subprocess.run([self.tool,'--plan',self.root/'source.bc',self.root/'original.bc',self.root/'image',self.root/'roots',self.root/'symbols',self.root/'part.json'],capture_output=True)
        self.assertEqual(q.returncode,0,q.stderr)
        part=json.loads((self.root/'part.json').read_text())
        self.assertEqual(part['status'],'blocked')
        self.assertNotIn('ordinary_definitions',part)

    def test_existing_private_alias_plan_keeps_its_request(self):
        part=self.fixture('int shared;void set(int x){shared=x;}int root(void){return shared;}extern typeof(shared) __ebpfos_native_import_shared __attribute__((alias("shared")));',exports='__ebpfos_native_import_shared')
        self.assertEqual(part['status'],'prepared')
        self.assertEqual(part['data'],[dict(variable='shared',owner='root')])
        self.assertEqual(part['exports'],[])
        self.assertNotIn('ordinary_definitions',part)

    def test_unexported_public_definition_requests_its_ordinary_export(self):
        part=self.fixture('union item {int number;char bytes[4];};union item shared;int root(void){return shared.number;}')
        self.assertEqual(part['status'],'prepared')
        self.assertEqual(part['data'], [])
        self.assertEqual(part['ordinary_definitions'], ['shared'])
        self.assertEqual(part['exports'], [dict(variable='shared',owner='main')])
        plan=merge_plans([('source',part)],['root'])
        write_plan_requests(plan,self.root)
        self.assertEqual(json.loads((self.root/'imports.json').read_text()),
                         dict(imports=[dict(variable='shared',alias='shared')],
                              exports=[dict(symbol='shared',kind='data')]))

    def replan(self):
        q=subprocess.run([self.tool,'--plan',self.root/'source.bc',self.root/'original.bc',self.root/'image',self.root/'roots',self.root/'symbols',self.root/'part.json'],capture_output=True)
        self.assertEqual(q.returncode,0,q.stderr)
        return json.loads((self.root/'part.json').read_text())

    def test_unexported_definition_needs_an_actual_data_symbol(self):
        self.fixture('union item {int number;char bytes[4];};union item shared;int root(void){return shared.number;}')
        subprocess.run(['llvm-objcopy-18','--strip-symbol=shared',self.root/'image'],check=True,capture_output=True)
        part=self.replan()
        self.assertEqual(part['status'],'blocked')
        self.assertNotIn('ordinary_definitions',part)

    def test_unexported_definition_needs_an_actual_source_owner(self):
        self.fixture('union item {int number;char bytes[4];};union item shared;int root(void){return shared.number;}')
        subprocess.run(['llvm-objcopy-18','--strip-symbol=main','--strip-symbol=root',self.root/'image'],check=True,capture_output=True)
        part=self.replan()
        self.assertEqual(part['status'],'blocked')
        self.assertEqual(part['exports'],[])

    def test_weak_definition_cannot_request_strong_public_storage(self):
        part=self.fixture('union item {int number;char bytes[4];};union item shared __attribute__((weak));int root(void){return shared.number;}')
        self.assertEqual(part['status'],'blocked')
        self.assertNotIn('ordinary_definitions',part)

    def test_linked_definition_uses_its_own_source_unit(self):
        self.fixture('extern int shared;int root(void){return shared;}',
                     other='int shared=7;void owner(int x){shared=x;}',linked_original=True)
        (self.root/'source.bc').write_bytes((self.root/'original.bc').read_bytes())
        part=self.replan()
        self.assertEqual(part['status'],'prepared')
        self.assertEqual(part['exports'],[dict(variable='shared',owner='owner')])
        self.assertEqual(part['ordinary_definitions'],['shared'])
        self.assertEqual(part['data'],[])

    def test_public_data_owner_requests_the_original_allocation(self):
        part = self.fixture('extern int shared;int root(void){return shared;}',
                            other='int shared=7;void owner(int x){shared=x;}', linked_original=True)
        self.assertEqual(part['status'], 'prepared')
        self.assertEqual(part['exports'], [dict(variable='shared', owner='owner')])
        self.assertEqual(part['data'], [])
        self.assertEqual(part['root_plans'][0]['public_data'], part['exports'])
        plan=merge_plans([('source',part)],['root'])
        write_plan_requests(plan,self.root)
        self.assertEqual(json.loads((self.root/'imports.json').read_text()),
                         dict(imports=[],exports=[dict(symbol='shared',kind='data')]))

    def test_different_public_storage_owners_cannot_merge(self):
        part=self.fixture('extern int shared;int root(void){return shared;}',
                          other='int shared=7;void owner(int x){shared=x;}',linked_original=True)
        other=dict(part,roots_found=['second'],exports=[dict(variable='shared',owner='different')])
        plan=merge_plans([('source',part),('other',other)],['root','second'])
        self.assertEqual(plan['status'],'blocked')
        with self.assertRaisesRegex(ValueError,'ambiguous_public_storage_owner'):
            write_plan_requests(plan,self.root)

    def test_record_and_percpu_storage_need_no_private_alias(self):
        declaration='struct value {union {int number;char bytes[4];} cell;};'
        part=self.fixture(declaration+'extern struct value shared;int root(void){return shared.cell.number;}',
            other=declaration+'struct value shared __attribute__((section(".data..percpu")));void owner(int x){shared.cell.number=x;}', linked_original=True)
        self.assertEqual(part['status'], 'prepared')
        self.assertEqual(part['exports'], [dict(variable='shared', owner='owner')])
        self.assertEqual(part['data'], [])

    def test_public_data_without_an_owner_function_stays_refused(self):
        part=self.fixture('extern int shared;int root(void){return shared;}',other='int shared=7;', linked_original=True)
        self.assertEqual(part['status'], 'blocked')
        self.assertEqual(part['exports'], [])

    def test_public_image_does_not_replace_the_private_translation_unit(self):
        (self.root/'shared.h').write_text('static int hidden;static int helper(int x){return hidden+x;}\n')
        self.fixture('#include "shared.h"\nvoid set(int x){hidden=x;}int root(int x){return helper(x);}',
                     other='#include "shared.h"\nint (*other(void))(int){return helper;}void set_other(int x){hidden=x;}')
        subprocess.run(['clang-18','-g','-O2','-emit-llvm','-c',self.root/'other.c','-o',self.root/'other.bc'],check=True,capture_output=True)
        subprocess.run(['llvm-link-18',self.root/'original.bc',self.root/'other.bc','-o',self.root/'image.bc'],check=True,capture_output=True)
        q=subprocess.run([self.tool,'--plan',self.root/'source.bc',self.root/'original.bc',self.root/'image',self.root/'roots',self.root/'symbols',self.root/'part.json',self.root/'image.bc'],capture_output=True)
        self.assertEqual(q.returncode,0,q.stderr)
        part=json.loads((self.root/'part.json').read_text())
        self.assertEqual(part['functions'],[])
        self.assertIn('helper',part['inline_helpers'])
        self.assertEqual(part['status'],'blocked')

    def test_public_data_must_keep_the_actual_storage_shape(self):
        part=self.fixture('extern long shared;long root(void){return shared;}',
            other='int shared=7;void owner(int x){shared=x;}',linked_original=True)
        self.assertEqual(part['status'], 'blocked')
        self.assertEqual(part['exports'], [])

    def test_weak_data_does_not_supply_a_fixed_original_owner(self):
        part=self.fixture('extern int shared;int root(void){return shared;}',
            other='__attribute__((weak)) int shared=7;void owner(int x){shared=x;}',linked_original=True)
        self.assertEqual(part['status'], 'blocked')
        self.assertEqual(part['exports'], [])

    def test_public_data_request_cannot_drop_readonly_storage(self):
        part=self.fixture('extern int shared;int root(void){return shared;}',
            other='const int shared=7;int owner(void){return shared;}',linked_original=True)
        self.assertEqual(part['status'], 'blocked')
        self.assertEqual(part['exports'], [])

    def test_alias_root_is_not_reimported_through_recursion(self):
        part = self.fixture('int base(int x){return x?base(x-1)+1:0;}extern typeof(base) root __attribute__((alias("base")));')
        self.assertEqual(part['roots_found'], ['root'])
        self.assertEqual(part['functions'], [])

    def test_missing_or_duplicate_unit_cannot_publish_requests(self):
        part = self.fixture('int root(int x){return x+1;}')
        plan = merge_plans([('one', part)], ['root', 'second'])
        self.assertEqual(plan['status'], 'blocked')
        with self.assertRaisesRegex(ValueError, 'missing_source_root'):
            write_plan_requests(plan, self.root)
        plan = merge_plans([('one', part), ('two', part)], ['root'])
        with self.assertRaisesRegex(ValueError, 'duplicate_source_root'):
            write_plan_requests(plan, self.root)
        self.assertFalse((self.root/'imports.json').exists())

    def test_cli_removes_old_requests_before_a_new_refusal(self):
        self.fixture('int root(void){static int counter;return ++counter;}')
        out = self.root/'out';out.mkdir()
        for name in ['imports.json', 'data.json', 'exports.json', 'functions.txt']:
            (out/name).write_text('old')
        with self.assertRaisesRegex(ValueError, 'unresolved_private_storage'):
            main(['--tool', self.tool, '--image', str(self.root/'image'), '--symbols', str(self.root/'symbols'), '--roots', str(self.root/'roots'), '--source-ir', str(self.root/'source.bc'), '--original-ir', str(self.root/'original.bc'), '--work', str(self.root/'work'), '--out', str(out)])
        self.assertEqual(json.loads((out/'plan.json').read_text())['status'], 'blocked')
        self.assertFalse((out/'imports.json').exists())

    def test_equal_local_import_names_from_different_units_refuse(self):
        part = self.fixture('static int shared=7;void set(int x){shared=x;}int root(void){return shared;}')
        second = dict(part, roots_found=['second'], data=[dict(variable='shared', owner='second')])
        plan = merge_plans([('one', part), ('two', second)], ['root', 'second'])
        self.assertEqual(plan['status'], 'blocked')
        self.assertIn('ambiguous_import_storage', [r['reason'] for r in plan['refusals']])


if __name__ == '__main__':
    unittest.main()
