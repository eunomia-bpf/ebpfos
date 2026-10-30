"""Real Clang/LLVM controls for native source entry extraction (host diagnostics)."""
import json
import os
import re
import subprocess
import tempfile
import unittest
from pathlib import Path
from runtime.native.native_build import compiler_command, objtool_command, native_link_commands, complete_entries, additional_symbols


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

    def extract(self, source, root='entry', native=None, imports=None, partial=False):
        (self.root/'input.c').write_text(source)
        (self.root/'roots').write_text(root+'\n')
        q = self.run_command('clang-18', '-O2', '-g', '-emit-llvm', '-Xclang', '-disable-llvm-passes', '-c', self.root/'input.c', '-o', self.root/'source.bc')
        self.assertEqual(q.returncode, 0, q.stderr)
        q = self.run_command(self.tool, 'prepare-part' if partial else 'prepare', self.root/'source.bc', self.root/'roots', 'version', self.root/'prepared.bc', self.root/'prepare.json',*([native] if native else []),*([imports] if imports else []))
        if q.returncode:
            return q, ''
        q = self.run_command('opt-18', '-passes=default<O2>', self.root/'prepared.bc', '-o', self.root/'optimized.bc')
        self.assertEqual(q.returncode, 0, q.stderr)
        q = self.run_command(self.tool, 'extract-part' if partial else 'extract', self.root/'optimized.bc', self.root/'roots', 'version', self.root/'extracted.bc', self.root/'extract.json')
        if q.returncode:
            return q, ''
        q = self.run_command('opt-18', '-passes=globaldce,strip-dead-prototypes', '-S', self.root/'extracted.bc', '-o', self.root/'final.ll')
        self.assertEqual(q.returncode, 0, q.stderr)
        return q, (self.root/'final.ll').read_text()

    def native_reference(self, source, roots='entry'):
        reserver=os.environ.get('RT_NATIVE_ENTRY_RESERVER')
        if not reserver:self.skipTest('set RT_NATIVE_ENTRY_RESERVER to the compiled native image reservation tool')
        (self.root/'original.c').write_text(source)
        (self.root/'roots').write_text(roots+'\n')
        q=self.run_command('clang-18','-O2','-g','-emit-llvm','-c',self.root/'original.c','-o',self.root/'original.bc')
        self.assertEqual(q.returncode,0,q.stderr)
        q=self.run_command(reserver,self.root/'original.bc',self.root/'roots',self.root/'native.bc')
        self.assertEqual(q.returncode,0,q.stderr)
        return self.root/'native.bc'

    def public_data_fixture(self, original, changed=None):
        native=self.native_reference(original)
        imports=self.root/'public-imports.json'
        imports.write_text(json.dumps(dict(imports=[dict(variable='shared',alias='shared')])))
        return self.extract(changed or original,native=native,imports=imports)

    def test_public_union_definition_uses_original_storage(self):
        text='union item {unsigned number;unsigned char bytes[4];};volatile union item shared={.number=7};void set(unsigned x){shared.number=x;}unsigned entry(void){return shared.number;}'
        q,ir=self.public_data_fixture(text)
        self.assertEqual(q.returncode,0,q.stderr)
        self.assertRegex(ir,r'@shared = external')
        self.assertNotIn('__ebpfos_native_import_shared',ir)
        self.assertEqual(json.loads((self.root/'prepare.json').read_text())['native_public_definitions_bound'],1)
        (self.root/'main.c').write_text('void set(unsigned);unsigned entry(void),version_0(void);int main(void){if(entry()!=7||version_0()!=7)return 1;set(31);return entry()!=31||version_0()!=31;}')
        q=self.run_command('clang-18',self.root/'native.bc',self.root/'final.ll',self.root/'main.c','-o',self.root/'check')
        self.assertEqual(q.returncode,0,q.stderr)
        self.assertEqual(self.run_command(self.root/'check').returncode,0)

    def test_public_bitfields_keep_the_original_layout(self):
        text='struct item {unsigned value:3;unsigned other:5;};volatile struct item shared={5,3};unsigned entry(void){return shared.value+shared.other;}'
        q,_=self.public_data_fixture(text)
        self.assertEqual(q.returncode,0,q.stderr)
        q,_=self.public_data_fixture(text,text.replace('value:3','value:4').replace('other:5','other:4'))
        self.assertNotEqual(q.returncode,0)
        self.assertIn(b'original source storage',q.stderr)

    def test_public_same_sized_field_permutation_refuses(self):
        text='struct item {int left,right;};volatile struct item shared={7,9};int entry(void){return shared.left;}'
        q,_=self.public_data_fixture(text,text.replace('left,right','right,left'))
        self.assertNotEqual(q.returncode,0)
        self.assertIn(b'original source storage',q.stderr)

    def test_public_opaque_pointer_pointee_change_refuses(self):
        text='static int value=7;int *shared=&value;int entry(void){return *shared;}'
        q,_=self.public_data_fixture(text,text.replace('int *shared','char *shared').replace('=&value','=(char *)&value'))
        self.assertNotEqual(q.returncode,0)
        self.assertIn(b'original source storage',q.stderr)

    def test_public_mutable_initializer_does_not_replace_live_state(self):
        text='volatile int shared=7;int entry(void){return shared;}'
        q,ir=self.public_data_fixture(text,text.replace('shared=7','shared=19'))
        self.assertEqual(q.returncode,0,q.stderr)
        self.assertRegex(ir,r'@shared = external')
        (self.root/'main.c').write_text('extern volatile int shared;int version_0(void);int main(void){if(version_0()!=7)return 1;shared=31;return version_0()!=31;}')
        q=self.run_command('clang-18',self.root/'native.bc',self.root/'final.ll',self.root/'main.c','-o',self.root/'check')
        self.assertEqual(q.returncode,0,q.stderr)
        self.assertEqual(self.run_command(self.root/'check').returncode,0)

    def test_public_readonly_initializer_change_refuses(self):
        text='const int shared=7;int entry(void){return *(volatile const int *)&shared;}'
        q,_=self.public_data_fixture(text,text.replace('shared=7','shared=19'))
        self.assertNotEqual(q.returncode,0)
        self.assertIn(b'original source storage',q.stderr)

    def public_callback_text(self):
        return ('static volatile int value=7;'
                'static __attribute__((noinline)) int callback(int x){return value+x;}'
                'struct ops {int (*run)(int);void *next;};'
                'const struct ops shared={callback,0};'
                'void set(int x){value=x;}'
                'int entry(int x){return ((const volatile struct ops *)&shared)->run(x);}')

    def public_bytes_text(self, value='sample'):
        return ('const char *const shared="'+value+'";'
                'const char *entry(void){return *(const char *volatile const *)&shared;}')

    def public_padding_text(self):
        return ('static volatile int value=7;'
                'static __attribute__((noinline)) int callback(int x){return value+x;}'
                'struct __attribute__((aligned(64))) item {int (*run)(int);int tag;};'
                'const struct item shared={callback,3};'
                'void set(int x){value=x;}'
                'int entry(int x){return ((const volatile struct item *)&shared)->run(x)+shared.tag;}')

    def test_public_record_padding_keeps_original_code_and_state(self):
        q,ir=self.public_data_fixture(self.public_padding_text())
        self.assertEqual(q.returncode,0,q.stderr)
        self.assertRegex(ir,r'@shared = external')
        self.assertNotIn('@callback',ir)
        (self.root/'main.c').write_text('void set(int);int version_0(int);int main(void){if(version_0(2)!=12)return 1;set(31);return version_0(2)!=36;}')
        q=self.run_command('clang-18',self.root/'native.bc',self.root/'final.ll',self.root/'main.c','-o',self.root/'check')
        self.assertEqual(q.returncode,0,q.stderr)
        self.assertEqual(self.run_command(self.root/'check').returncode,0)

    def test_public_record_interior_padding(self):
        text=('struct item {char first;char second __attribute__((aligned(8)));};'
              'const struct item shared={1,2};'
              'int entry(void){return ((const volatile struct item *)&shared)->first+shared.second;}')
        q,_=self.public_data_fixture(text)
        self.assertEqual(q.returncode,0,q.stderr)

    def test_public_record_padding_keeps_changed_fields(self):
        text=self.public_padding_text()
        q,_=self.public_data_fixture(text,text.replace('{callback,3}','{callback,4}'))
        self.assertNotEqual(q.returncode,0)
        self.assertIn(b'original source storage',q.stderr)

    def prepare_padding_ir(self,text,edit,private=False):
        native=self.native_reference(text)
        source=self.root/'input.c';source.write_text(text)
        q=self.run_command('clang-18','-O2','-g','-Xclang','-disable-llvm-passes','-S','-emit-llvm','-c',source,'-o',self.root/'source.ll')
        self.assertEqual(q.returncode,0,q.stderr)
        q=self.run_command('llvm-dis-18',native,'-o',self.root/'native.ll')
        self.assertEqual(q.returncode,0,q.stderr)
        for name in ['source','native']:
            p=self.root/(name+'.ll');ir=p.read_text();line=next(l for l in ir.splitlines()if l.startswith(('@shared =','@__ebpfos_native_import_shared =')) and ' alias ' not in l)
            changed=edit(line)
            self.assertNotEqual(changed,line)
            p.write_text(ir.replace(line,changed))
        request=dict(variable='shared',alias='__ebpfos_native_import_shared',owner='entry') if private else dict(variable='shared',alias='shared')
        imports=self.root/'imports.json';imports.write_text(json.dumps(dict(imports=[request])))
        return self.run_command(self.tool,'prepare',self.root/'source.ll',self.root/'roots','version',self.root/'prepared.bc',self.root/'prepare.json',self.root/'native.ll',imports)

    def test_public_padding_refuses_poison(self):
        q=self.prepare_padding_ir(self.public_padding_text(),lambda line:line.replace(' undef',' poison'))
        self.assertNotEqual(q.returncode,0)
        self.assertIn(b'original source storage',q.stderr)

    def test_public_padding_refuses_live_undefined_bytes(self):
        text=('struct item {unsigned char bytes[64];};const struct item shared={{0}};'
              'int entry(void){return ((const volatile struct item *)&shared)->bytes[0];}')
        def change(line):
            prefix,value=line.split('constant %struct.item ',1)
            _,suffix=value.rsplit(', align ',1)
            return prefix+'constant %struct.item { [64 x i8] undef }, align '+suffix
        q=self.prepare_padding_ir(text,change)
        self.assertNotEqual(q.returncode,0)
        self.assertIn(b'original source storage',q.stderr)

    def test_public_padding_keeps_union_and_nested_member_extents(self):
        for text in [
            'union item {unsigned char byte;unsigned long word;};const union item shared={.byte=7};int entry(void){return ((const volatile union item *)&shared)->byte;}',
            'struct __attribute__((aligned(16))) inner {char byte;};struct item {struct inner nested;};const struct item shared={{7}};int entry(void){return ((const volatile struct item *)&shared)->nested.byte;}'
        ]:
            with self.subTest(text=text):
                q,_=self.public_data_fixture(text)
                self.assertNotEqual(q.returncode,0)
                self.assertIn(b'original source storage',q.stderr)

    def test_public_mergeable_bytes_use_original_storage(self):
        for value in ['sample', 'a\\0b', '']:
            with self.subTest(value=value):
                q,ir=self.public_data_fixture(self.public_bytes_text(value))
                self.assertEqual(q.returncode,0,q.stderr)
                self.assertRegex(ir,r'@shared = external')
                self.assertNotIn('@.str',ir)
                (self.root/'main.c').write_text('const char *entry(void),*version_0(void);int main(void){return entry()!=version_0();}')
                q=self.run_command('clang-18',self.root/'native.bc',self.root/'final.ll',self.root/'main.c','-o',self.root/'check')
                self.assertEqual(q.returncode,0,q.stderr)
                self.assertEqual(self.run_command(self.root/'check').returncode,0)

    def test_public_mergeable_bytes_keep_all_bytes_and_length(self):
        for original,changed in [('sample','samplf'),('sample','samples'),('a\\0b','a\\0c')]:
            with self.subTest(original=original,changed=changed):
                q,_=self.public_data_fixture(self.public_bytes_text(original),self.public_bytes_text(changed))
                self.assertNotEqual(q.returncode,0)
                self.assertIn(b'original source storage',q.stderr)

    def test_public_mergeable_bytes_do_not_need_a_matching_ir_name(self):
        text=self.public_bytes_text()
        native=self.native_reference(text)
        q=self.run_command('llvm-dis-18',native,'-o',self.root/'native.ll')
        self.assertEqual(q.returncode,0,q.stderr)
        ir=(self.root/'native.ll').read_text()
        self.assertIn('@.str',ir)
        (self.root/'renamed.ll').write_text(ir.replace('@.str','@different_literal'))
        imports=self.root/'imports.json';imports.write_text(json.dumps(dict(imports=[dict(variable='shared',alias='shared')])))
        q,_=self.extract(text,native=self.root/'renamed.ll',imports=imports)
        self.assertEqual(q.returncode,0,q.stderr)

    def test_public_mergeable_bytes_keep_storage_and_address_requirements(self):
        text=self.public_bytes_text()
        for replacement in ['private unnamed_addr global']:
            with self.subTest(replacement=replacement):
                native=self.native_reference(text)
                q=self.run_command('llvm-dis-18',native,'-o',self.root/'native.ll')
                self.assertEqual(q.returncode,0,q.stderr)
                ir=(self.root/'native.ll').read_text()
                self.assertIn('private unnamed_addr constant',ir)
                (self.root/'changed.ll').write_text(ir.replace('private unnamed_addr constant',replacement))
                imports=self.root/'imports.json';imports.write_text(json.dumps(dict(imports=[dict(variable='shared',alias='shared')])))
                q,_=self.extract(text,native=self.root/'changed.ll',imports=imports)
                self.assertNotEqual(q.returncode,0)
                self.assertIn(b'original source storage',q.stderr)
        native=self.native_reference(text)
        imports=self.root/'imports.json';imports.write_text(json.dumps(dict(imports=[dict(variable='shared',alias='shared')])))
        q,_=self.extract(text,native=native,imports=imports)
        self.assertEqual(q.returncode,0,q.stderr)
        q=self.run_command('llvm-dis-18',self.root/'source.bc','-o',self.root/'source.ll')
        self.assertEqual(q.returncode,0,q.stderr)
        ir=(self.root/'source.ll').read_text()
        for replacement in ['private constant','private local_unnamed_addr constant']:
            with self.subTest(source_address=replacement):
                self.assertIn('private unnamed_addr constant',ir)
                changed=self.root/'changed-source.ll';changed.write_text(ir.replace('private unnamed_addr constant',replacement))
                q=self.run_command(self.tool,'prepare',changed,self.root/'roots','version',self.root/'refused.bc',self.root/'refused.json',native,imports)
                self.assertNotEqual(q.returncode,0)
                self.assertIn(b'original source storage',q.stderr)

    def test_public_literal_can_merge_into_original_named_bytes(self):
        text=self.public_bytes_text()
        native=self.native_reference(text+'\nconst char named[]="sample";')
        merged=self.root/'merged.bc'
        q=self.run_command('opt-18','-passes=constmerge',native,'-o',merged)
        self.assertEqual(q.returncode,0,q.stderr)
        q=self.run_command('llvm-dis-18',merged,'-o',self.root/'merged.ll')
        self.assertEqual(q.returncode,0,q.stderr)
        ir=(self.root/'merged.ll').read_text()
        self.assertRegex(ir,r'@shared = .*constant ptr @named')
        self.assertRegex(ir,r'@named = .*constant \[7 x i8\]')
        self.assertNotRegex(ir,r'@named = .*\bunnamed_addr\b')
        imports=self.root/'imports.json';imports.write_text(json.dumps(dict(imports=[dict(variable='shared',alias='shared')])))
        q,ir=self.extract(text,native=merged,imports=imports)
        self.assertEqual(q.returncode,0,q.stderr)
        self.assertRegex(ir,r'@shared = external')

    def test_public_named_constant_bytes_keep_their_identity(self):
        text=('static const char bytes[]={1,2,3},other[]={1,2,3};const char *const shared=bytes;'
              'const char *entry(void){return *(const char *volatile const *)&shared;}')
        q,ir=self.public_data_fixture(text)
        self.assertEqual(q.returncode,0,q.stderr)
        self.assertNotIn('@bytes',ir)
        for changed in [text.replace('shared=bytes','shared=other'),text.replace('bytes[]={1,2,3}','bytes[]={1,2,4}')]:
            with self.subTest(changed=changed):
                q,_=self.public_data_fixture(text,changed)
                self.assertNotEqual(q.returncode,0)
                self.assertIn(b'original source storage',q.stderr)

    def public_address_text(self):
        return ('volatile int target=7;volatile int other=7;'
                'volatile int *const shared=&target;'
                'int entry(void){return **(volatile int *volatile const *)&shared;}void set_target(int x){target=x;}')

    def test_public_data_address_keeps_original_live_allocation(self):
        text=self.public_address_text()
        q,ir=self.public_data_fixture(text,text.replace('target=7','target=99'))
        self.assertEqual(q.returncode,0,q.stderr)
        self.assertNotIn('@target',ir)
        (self.root/'main.c').write_text('void set_target(int);int entry(void),version_0(void);int main(void){if(version_0()!=7)return 1;set_target(31);return entry()!=31||version_0()!=31;}')
        q=self.run_command('clang-18',self.root/'native.bc',self.root/'final.ll',self.root/'main.c','-o',self.root/'check')
        self.assertEqual(q.returncode,0,q.stderr)
        self.assertEqual(self.run_command(self.root/'check').returncode,0)

    def test_public_data_address_accepts_declaration_of_original(self):
        text=self.public_address_text()
        q,_=self.public_data_fixture(text,text.replace('volatile int target=7;','extern volatile int target;'))
        self.assertEqual(q.returncode,0,q.stderr)

    def test_public_data_address_refuses_changed_allocation_and_weak_target(self):
        text=self.public_address_text()
        q,_=self.public_data_fixture(text,text.replace('shared=&target','shared=&other'))
        self.assertNotEqual(q.returncode,0)
        self.assertIn(b'original source storage',q.stderr)
        weak=text.replace('volatile int target=7','__attribute__((weak)) volatile int target=7')
        q,_=self.public_data_fixture(weak)
        self.assertNotEqual(q.returncode,0)
        self.assertIn(b'original source storage',q.stderr)

    def test_public_data_address_requires_original_definition(self):
        text=self.public_address_text().replace('volatile int target=7;','extern volatile int target;')
        q,_=self.public_data_fixture(text)
        self.assertNotEqual(q.returncode,0)
        self.assertIn(b'original source storage',q.stderr)

    def test_public_data_address_preserves_readonly_target_values_and_types(self):
        text=('const int target=7;const void *const shared=&target;'
              'int entry(void){return *(const volatile int *)shared;}')
        q,_=self.public_data_fixture(text)
        self.assertEqual(q.returncode,0,q.stderr)
        for changed in [text.replace('target=7','target=8'),text.replace('const int target','const unsigned int target')]:
            with self.subTest(changed=changed):
                q,_=self.public_data_fixture(text,changed)
                self.assertNotEqual(q.returncode,0)
                self.assertIn(b'original source storage',q.stderr)

    def test_public_data_address_keeps_opaque_pointer_target_fields(self):
        text=('struct item {int left,right;};const struct item target={7,9};'
              'const void *const shared=&target;int entry(void){return ((const volatile struct item *)shared)->left;}')
        q,_=self.public_data_fixture(text,text.replace('left,right','right,left'))
        self.assertNotEqual(q.returncode,0)
        self.assertIn(b'original source storage',q.stderr)

    def test_public_data_address_cycles_compare_every_value(self):
        text=('struct node {const struct node *next;int value;};extern const struct node b;'
              'const struct node a={&b,7};const struct node b={&a,9};'
              'const struct node *const shared=&a;int entry(void){return shared->next->value;}')
        q,ir=self.public_data_fixture(text)
        self.assertEqual(q.returncode,0,q.stderr)
        self.assertNotIn('@a =',ir)
        self.assertNotIn('@b =',ir)
        (self.root/'main.c').write_text('int entry(void),version_0(void);int main(void){return entry()!=9||version_0()!=9;}')
        q=self.run_command('clang-18',self.root/'native.bc',self.root/'final.ll',self.root/'main.c','-o',self.root/'check')
        self.assertEqual(q.returncode,0,q.stderr)
        self.assertEqual(self.run_command(self.root/'check').returncode,0)
        for changed in [text.replace('b={&a,9}','b={&a,10}'),text.replace('b={&a,9}','b={&b,9}')]:
            with self.subTest(changed=changed):
                q,_=self.public_data_fixture(text,changed)
                self.assertNotEqual(q.returncode,0)
                self.assertIn(b'original source storage',q.stderr)

    def test_private_data_address_preserves_original_target_identity(self):
        text=('int target=7;static int *const shared=&target;'
              'int *entry(void){return *(int *volatile const *)&shared;}'
              'extern typeof(shared) __ebpfos_native_import_shared __attribute__((alias("shared")));')
        source,native,imports=self.record_fixture(text)
        q,ir=self.extract(source,native=native,imports=imports)
        self.assertEqual(q.returncode,0,q.stderr)
        self.assertNotIn('@target',ir)
        (self.root/'main.c').write_text('extern int target;int *version_0(void);int main(void){return version_0()!=&target;}')
        q=self.run_command('clang-18',native,self.root/'final.ll',self.root/'main.c','-o',self.root/'check')
        self.assertEqual(q.returncode,0,q.stderr)
        self.assertEqual(self.run_command(self.root/'check').returncode,0)

    def private_address_text(self):
        return ('static volatile int target=7;static volatile int other=7;'
                'volatile int *const shared=&target;'
                'volatile int *entry(void){return *(volatile int *volatile const *)&shared;}'
                'void set_target(int x){target=x;}')

    def address_integer_text(self):
        return ('static volatile int cells[3]={7,9,11};static volatile int other[3]={7,9,11};'
                'const unsigned long shared=(unsigned long)(cells+1);'
                'unsigned long entry(void){return *(const volatile unsigned long *)&shared;}'
                'void set_target(int x){cells[1]=x;}')

    def test_pointer_integer_initializer_uses_original_live_allocation(self):
        text=self.address_integer_text()
        q,ir=self.public_data_fixture(text,text.replace('{7,9,11}','{7,99,11}'))
        self.assertEqual(q.returncode,0,q.stderr)
        self.assertNotIn('@cells',ir)
        (self.root/'main.c').write_text('unsigned long entry(void),version_0(void);void set_target(int);int main(void){if(entry()!=version_0()||*(volatile int *)version_0()!=9)return 1;set_target(31);return *(volatile int *)version_0()!=31;}')
        q=self.run_command('clang-18',self.root/'native.bc',self.root/'final.ll',self.root/'main.c','-o',self.root/'check')
        self.assertEqual(q.returncode,0,q.stderr)
        self.assertEqual(self.run_command(self.root/'check').returncode,0)

    def test_pointer_integer_initializer_keeps_original_target_and_offset(self):
        text=self.address_integer_text()
        for changed in [text.replace('(cells+1)','(other+1)'),text.replace('(cells+1)','(cells+2)'),
                        text.replace('(cells+1)','(cells-1)'),text.replace('(cells+1)','(cells+4)')]:
            with self.subTest(changed=changed):
                q,_=self.public_data_fixture(text,changed)
                self.assertNotEqual(q.returncode,0)
                self.assertIn(b'original source storage',q.stderr)

    def test_pointer_integer_initializer_keeps_readonly_values_and_fields(self):
        text=self.address_integer_text().replace('static volatile int','static const int').replace('void set_target(int x){cells[1]=x;}','')
        q,_=self.public_data_fixture(text)
        self.assertEqual(q.returncode,0,q.stderr)
        for changed in [text.replace('{7,9,11}','{8,9,11}'),text.replace('static const int','static const unsigned int')]:
            with self.subTest(changed=changed):
                q,_=self.public_data_fixture(text,changed)
                self.assertNotEqual(q.returncode,0)
                self.assertIn(b'original source storage',q.stderr)

    def test_pointer_integer_initializer_uses_original_private_import(self):
        text=self.address_integer_text().replace('const unsigned long shared','static const unsigned long shared')
        text+='extern typeof(shared) __ebpfos_native_import_shared __attribute__((alias("shared")));'
        source,native,imports=self.record_fixture(text)
        q,ir=self.extract(source,native=native,imports=imports)
        self.assertEqual(q.returncode,0,q.stderr)
        self.assertNotIn('@cells',ir)
        self.assertIn('@__ebpfos_native_import_shared',ir)

    def test_integer_pointer_initializer_keeps_exact_markers(self):
        for marker in ['1','-1']:
            with self.subTest(marker=marker):
                text=('const void *const shared=(void *)'+marker+';'
                      'const void *entry(void){return *(const void *volatile const *)&shared;}')
                q,_=self.public_data_fixture(text)
                self.assertEqual(q.returncode,0,q.stderr)
                q,_=self.public_data_fixture(text,text.replace('(void *)'+marker,'(void *)2'))
                self.assertNotEqual(q.returncode,0)
                self.assertIn(b'original source storage',q.stderr)

    def test_address_cast_initializer_refuses_pointer_width_mismatch(self):
        text=self.address_integer_text();native=self.native_reference(text)
        q=self.run_command('llvm-dis-18',native,'-o',self.root/'native.ll')
        self.assertEqual(q.returncode,0,q.stderr)
        (self.root/'input.c').write_text(text)
        q=self.run_command('clang-18','-O2','-g','-Xclang','-disable-llvm-passes','-S','-emit-llvm',self.root/'input.c','-o',self.root/'source.ll')
        self.assertEqual(q.returncode,0,q.stderr)
        for name in ['source','native']:
            p=self.root/(name+'.ll');ir=p.read_text()
            self.assertIn('ptrtoint (ptr',ir)
            # Keep the integer field at 64 bits while the target pointer
            # representation becomes 32 bits. Matching casts alone is unsafe.
            ir=ir.replace('target datalayout = "','target datalayout = "p:32:32-')
            p.write_text(ir)
        imports=self.root/'imports.json';imports.write_text(json.dumps(dict(imports=[dict(variable='shared',alias='shared')])))
        q=self.run_command(self.tool,'prepare',self.root/'source.ll',self.root/'roots','version',self.root/'prepared.bc',self.root/'prepare.json',self.root/'native.ll',imports)
        self.assertNotEqual(q.returncode,0)
        self.assertIn(b'original source storage',q.stderr)

    def offset_text(self):
        return ('static volatile int cells[3]={7,9,11};static volatile int other[3]={7,9,11};'
                'volatile int *const shared=cells+1;'
                'volatile int *entry(void){return *(volatile int *volatile const *)&shared;}'
                'void set_target(int x){cells[1]=x;}')

    def test_constant_offset_uses_original_address_and_live_state(self):
        text=self.offset_text()
        q,ir=self.public_data_fixture(text,text.replace('cells[3]={7,9,11}','cells[3]={7,99,11}'))
        self.assertEqual(q.returncode,0,q.stderr)
        self.assertNotIn('@cells',ir)
        (self.root/'main.c').write_text('volatile int *entry(void),*version_0(void);void set_target(int);int main(void){if(entry()!=version_0()||*version_0()!=9)return 1;set_target(31);return *version_0()!=31;}')
        q=self.run_command('clang-18',self.root/'native.bc',self.root/'final.ll',self.root/'main.c','-o',self.root/'check')
        self.assertEqual(q.returncode,0,q.stderr)
        self.assertEqual(self.run_command(self.root/'check').returncode,0)

    def test_constant_offset_keeps_the_target_and_index(self):
        text=self.offset_text()
        for changed in [text.replace('shared=cells+1','shared=cells+2'),
                        text.replace('shared=cells+1','shared=other+1'),
                        text.replace('shared=cells+1','shared=cells')]:
            with self.subTest(changed=changed):
                q,_=self.public_data_fixture(text,changed)
                self.assertNotEqual(q.returncode,0)
                self.assertIn(b'original source storage',q.stderr)

    def test_constant_offset_requires_a_bounded_original_allocation(self):
        for expression in ['cells-1','cells+4']:
            with self.subTest(expression=expression):
                q,_=self.public_data_fixture(self.offset_text().replace('shared=cells+1','shared='+expression))
                self.assertNotEqual(q.returncode,0)
                self.assertIn(b'original source storage',q.stderr)

    def test_constant_offset_accepts_the_original_one_past_address(self):
        text=self.offset_text().replace('shared=cells+1','shared=cells+3')
        q,_=self.public_data_fixture(text)
        self.assertEqual(q.returncode,0,q.stderr)
        (self.root/'main.c').write_text('volatile int *entry(void),*version_0(void);int main(void){return entry()!=version_0();}')
        q=self.run_command('clang-18',self.root/'native.bc',self.root/'final.ll',self.root/'main.c','-o',self.root/'check')
        self.assertEqual(q.returncode,0,q.stderr)
        self.assertEqual(self.run_command(self.root/'check').returncode,0)

    def test_constant_offset_keeps_the_complete_readonly_target(self):
        text=('static const int cells[3]={7,9,11};const int *const shared=cells+1;'
              'const int *entry(void){return *(const int *volatile const *)&shared;}')
        q,_=self.public_data_fixture(text)
        self.assertEqual(q.returncode,0,q.stderr)
        for changed in [text.replace('{7,9,11}','{8,9,11}'),text.replace('cells[3]','cells[4]'),
                        text.replace('const int cells','const unsigned int cells')]:
            with self.subTest(changed=changed):
                q,_=self.public_data_fixture(text,changed)
                self.assertNotEqual(q.returncode,0)
                self.assertIn(b'original source storage',q.stderr)

    def test_constant_offset_uses_the_original_private_import(self):
        text=self.offset_text().replace('volatile int *const shared','static volatile int *const shared')
        text+='extern typeof(shared) __ebpfos_native_import_shared __attribute__((alias("shared")));'
        source,native,imports=self.record_fixture(text)
        q,ir=self.extract(source,native=native,imports=imports)
        self.assertEqual(q.returncode,0,q.stderr)
        self.assertNotIn('@cells',ir)
        self.assertIn('@__ebpfos_native_import_shared',ir)

    def test_constant_offset_proves_both_bounded_inbounds_forms(self):
        text=self.offset_text();native=self.native_reference(text)
        q=self.run_command('llvm-dis-18',native,'-o',self.root/'native.ll')
        self.assertEqual(q.returncode,0,q.stderr)
        ir=(self.root/'native.ll').read_text()
        line=next(l for l in ir.splitlines()if l.startswith('@shared ='))
        self.assertIn('getelementptr inbounds (',line)
        ir=ir.replace(line,line.replace('getelementptr inbounds (','getelementptr ('))
        (self.root/'changed.ll').write_text(ir)
        imports=self.root/'imports.json';imports.write_text(json.dumps(dict(imports=[dict(variable='shared',alias='shared')])))
        q,_=self.extract(text,native=self.root/'changed.ll',imports=imports)
        self.assertEqual(q.returncode,0,q.stderr)

    def test_constant_offset_refuses_unproved_inrange_subobjects(self):
        text=self.offset_text();native=self.native_reference(text)
        q=self.run_command('llvm-dis-18',native,'-o',self.root/'native.ll')
        self.assertEqual(q.returncode,0,q.stderr)
        ir=(self.root/'native.ll').read_text()
        line=next(l for l in ir.splitlines()if l.startswith('@shared ='))
        self.assertIn('i64 0, i64 1)',line)
        ir=ir.replace(line,line.replace('i64 0, i64 1)','i64 0, inrange i64 1)'))
        (self.root/'changed.ll').write_text(ir)
        q=self.run_command('llvm-as-18',self.root/'changed.ll','-o',self.root/'changed.bc')
        self.assertEqual(q.returncode,0,q.stderr)
        imports=self.root/'imports.json';imports.write_text(json.dumps(dict(imports=[dict(variable='shared',alias='shared')])))
        q,_=self.extract(text,native=self.root/'changed.bc',imports=imports)
        self.assertNotEqual(q.returncode,0)
        self.assertIn(b'original source storage',q.stderr)

    def test_constant_offset_refuses_a_wrapping_index_recipe(self):
        text=self.offset_text();native=self.native_reference(text)
        q=self.run_command('llvm-dis-18',native,'-o',self.root/'native.ll')
        self.assertEqual(q.returncode,0,q.stderr)
        ir=(self.root/'native.ll').read_text()
        line=next(l for l in ir.splitlines()if l.startswith('@shared ='))
        self.assertIn('i64 0, i64 1)',line)
        imports=self.root/'imports.json';imports.write_text(json.dumps(dict(imports=[dict(variable='shared',alias='shared')])))
        # The final byte offset wraps to four, but the retained first typed
        # index does not establish a bounded original-allocation address.
        changed=line.replace('getelementptr inbounds (','getelementptr (').replace('i64 0, i64 1)','i64 1537228672809129301, i64 2)')
        (self.root/'changed.ll').write_text(ir.replace(line,changed))
        q=self.run_command('llvm-as-18',self.root/'changed.ll','-o',self.root/'changed.bc')
        self.assertEqual(q.returncode,0,q.stderr)
        q=self.run_command('llvm-dis-18',self.root/'changed.bc','-o',self.root/'retained.ll')
        self.assertEqual(q.returncode,0,q.stderr)
        self.assertIn('i64 1537228672809129301',(self.root/'retained.ll').read_text())
        q,_=self.extract(text,native=self.root/'changed.bc',imports=imports)
        self.assertNotEqual(q.returncode,0)
        self.assertIn(b'original source storage',q.stderr)

    def test_private_target_address_keeps_original_live_state(self):
        text=self.private_address_text()
        q,ir=self.public_data_fixture(text,text.replace('target=7','target=99'))
        self.assertEqual(q.returncode,0,q.stderr)
        self.assertNotIn('@target',ir)
        (self.root/'main.c').write_text('volatile int *entry(void),*version_0(void);void set_target(int);int main(void){if(entry()!=version_0()||*version_0()!=7)return 1;set_target(31);return *version_0()!=31;}')
        q=self.run_command('clang-18',self.root/'native.bc',self.root/'final.ll',self.root/'main.c','-o',self.root/'check')
        self.assertEqual(q.returncode,0,q.stderr)
        self.assertEqual(self.run_command(self.root/'check').returncode,0)

    def test_private_target_address_refuses_another_allocation(self):
        text=self.private_address_text()
        q,_=self.public_data_fixture(text,text.replace('shared=&target','shared=&other'))
        self.assertNotEqual(q.returncode,0)
        self.assertIn(b'original source storage',q.stderr)

    def test_private_target_address_keeps_storage_and_source_type(self):
        text=self.private_address_text()
        for changed in [text.replace('int target','unsigned int target'),
                        text.replace('target=7','target __attribute__((aligned(64)))=7'),
                        text.replace('target=7','target __attribute__((section(".other")))=7')]:
            with self.subTest(changed=changed):
                q,_=self.public_data_fixture(text,changed)
                self.assertNotEqual(q.returncode,0)
                self.assertIn(b'original source storage',q.stderr)

    def test_private_target_address_preserves_readonly_graph(self):
        text=('struct item {int left,right;};static const struct item target={7,9};'
              'const void *const shared=&target;int entry(void){return ((const volatile struct item *)shared)->left;}')
        q,_=self.public_data_fixture(text)
        self.assertEqual(q.returncode,0,q.stderr)
        for changed in [text.replace('target={7,9}','target={7,10}'),text.replace('left,right','right,left')]:
            with self.subTest(changed=changed):
                q,_=self.public_data_fixture(text,changed)
                self.assertNotEqual(q.returncode,0)
                self.assertIn(b'original source storage',q.stderr)

    def test_private_target_cycles_compare_remaining_values(self):
        text=('struct node {const struct node *next;int value;};static const struct node b;'
              'static const struct node a={&b,7};static const struct node b={&a,9};'
              'const struct node *const shared=&a;int entry(void){return shared->next->value;}')
        q,ir=self.public_data_fixture(text)
        self.assertEqual(q.returncode,0,q.stderr)
        self.assertNotIn('@a =',ir)
        self.assertNotIn('@b =',ir)
        for changed in [text.replace('b={&a,9}','b={&a,10}'),text.replace('b={&a,9}','b={&b,9}')]:
            with self.subTest(changed=changed):
                q,_=self.public_data_fixture(text,changed)
                self.assertNotEqual(q.returncode,0)
                self.assertIn(b'original source storage',q.stderr)

    def test_private_target_address_needs_the_same_source_declaration(self):
        text=self.private_address_text()
        q,_=self.public_data_fixture(text,'\n'+text)
        self.assertNotEqual(q.returncode,0)
        self.assertIn(b'original source storage',q.stderr)

    def test_private_target_address_uses_original_private_import_graph(self):
        text=self.private_address_text().replace('volatile int *const shared','static volatile int *const shared')
        text+='extern typeof(shared) __ebpfos_native_import_shared __attribute__((alias("shared")));'
        source,native,imports=self.record_fixture(text)
        q,ir=self.extract(source,native=native,imports=imports)
        self.assertEqual(q.returncode,0,q.stderr)
        self.assertNotIn('@target',ir)
        self.assertIn('@__ebpfos_native_import_shared',ir)

    def test_private_target_address_refuses_another_owning_unit(self):
        text='#line 1 "target.h"\n'+self.private_address_text()
        native=self.native_reference(text)
        (self.root/'other.c').write_text('#line 1 "target.h"\nstatic __attribute__((used)) volatile int target=7;')
        q=self.run_command('clang-18','-g','-O2','-emit-llvm','-c',self.root/'other.c','-o',self.root/'other.bc')
        self.assertEqual(q.returncode,0,q.stderr)
        q=self.run_command('llvm-link-18',native,self.root/'other.bc','-S','-o',self.root/'linked.ll')
        self.assertEqual(q.returncode,0,q.stderr)
        ir=(self.root/'linked.ll').read_text()
        names=re.findall(r'^@(target(?:\.[0-9]+)?) =',ir,re.M)
        self.assertEqual(len(names),2)
        other=next(n for n in names if n!='target')
        line=next(l for l in ir.splitlines()if l.startswith('@shared ='))
        ir=ir.replace(line,line.replace('@target','@'+other))
        (self.root/'wrong-unit.ll').write_text(ir)
        imports=self.root/'imports.json';imports.write_text(json.dumps(dict(imports=[dict(variable='shared',alias='shared')])))
        q,_=self.extract(text,native=self.root/'wrong-unit.ll',imports=imports)
        self.assertNotEqual(q.returncode,0)
        self.assertIn(b'original source storage',q.stderr)
        # A real LLVM link may rename the right private target. Its own C
        # declaration/unit still identifies it; do not strip an IR suffix.
        q=self.run_command('llvm-link-18',self.root/'other.bc',native,'-o',self.root/'right-unit.bc')
        self.assertEqual(q.returncode,0,q.stderr)
        q,_=self.extract(text,native=self.root/'right-unit.bc',imports=imports)
        self.assertEqual(q.returncode,0,q.stderr)

    def test_public_callback_initializer_uses_original_code_and_state(self):
        q,ir=self.public_data_fixture(self.public_callback_text())
        self.assertEqual(q.returncode,0,q.stderr)
        self.assertRegex(ir,r'@shared = external')
        self.assertNotIn('@callback',ir)
        self.assertNotIn('@value',ir)
        (self.root/'main.c').write_text('void set(int);int version_0(int);int main(void){if(version_0(2)!=9)return 1;set(31);return version_0(2)!=33;}')
        q=self.run_command('clang-18',self.root/'native.bc',self.root/'final.ll',self.root/'main.c','-o',self.root/'check')
        self.assertEqual(q.returncode,0,q.stderr)
        self.assertEqual(self.run_command(self.root/'check').returncode,0)

    def test_public_table_import_retains_its_private_method_abi(self):
        text=('struct ops {int (*run)(int);void *next;};'
              'static int callback(int);const struct ops shared={callback,0};'
              'static __attribute__((noinline)) int callback(int x){return '
              '((const volatile struct ops *)&shared)->next?x:x+7;}'
              'int entry(int x){return shared.run(x);}')
        native=self.native_reference(text)
        imports=self.root/'imports.json'
        imports.write_text(json.dumps(dict(imports=[dict(variable='shared',alias='shared')])))
        q,ir=self.extract(text,root='callback',native=native,imports=imports)
        self.assertEqual(q.returncode,0,q.stderr)
        self.assertRegex(ir,r'@shared = external')
        receipt=json.loads((self.root/'prepare.json').read_text())
        self.assertEqual(receipt['private_native_table_entries'],1)
        self.assertEqual(receipt['native_public_definitions_bound'],1)

    def test_public_callback_initializer_accepts_original_public_declaration(self):
        text=self.public_callback_text().replace('static __attribute__((noinline)) int callback','__attribute__((noinline)) int callback')
        candidate=text.replace('__attribute__((noinline)) int callback(int x){return value+x;}','int callback(int);')
        q,ir=self.public_data_fixture(text,candidate)
        self.assertEqual(q.returncode,0,q.stderr)
        self.assertNotIn('@callback',ir)

    def test_public_callback_initializer_refuses_changed_target_or_null(self):
        text=self.public_callback_text()
        text=text.replace('struct ops {','static __attribute__((used,noinline)) int other(int x){return value-x;}struct ops {')
        for initializer in ['{other,0}','{0,0}']:
            with self.subTest(initializer=initializer):
                q,_=self.public_data_fixture(text,text.replace('{callback,0}',initializer))
                self.assertNotEqual(q.returncode,0)
                self.assertIn(b'original source storage',q.stderr)

    def test_public_callback_initializer_preserves_literal_assembler_name(self):
        text=self.public_callback_text().replace('static __attribute__((noinline)) int callback',
            'static int callback(int) __asm__("callback.73");static __attribute__((noinline)) int callback')
        q,_=self.public_data_fixture(text)
        self.assertEqual(q.returncode,0,q.stderr)

    def test_public_callback_initializer_follows_actual_native_export_alias(self):
        text=self.public_callback_text()+'extern typeof(callback) __ebpfos_native_import_callback __attribute__((alias("callback")));'
        q,_=self.public_data_fixture(text,self.public_callback_text())
        self.assertEqual(q.returncode,0,q.stderr)

    def test_public_callback_initializer_refuses_weak_target(self):
        text=self.public_callback_text().replace('static __attribute__((noinline)) int callback','__attribute__((weak,noinline)) int callback')
        q,_=self.public_data_fixture(text)
        self.assertNotEqual(q.returncode,0)
        self.assertIn(b'original source storage',q.stderr)

    def test_public_callback_initializer_keeps_private_data_offsets(self):
        text=self.public_callback_text().replace('struct ops {','static int cells[2];struct ops {')
        q,ir=self.public_data_fixture(text.replace('{callback,0}','{callback,cells+1}'))
        self.assertEqual(q.returncode,0,q.stderr)
        self.assertNotIn('@cells',ir)

    def test_public_callback_initializer_keeps_private_data_address(self):
        text=self.public_callback_text().replace('struct ops {','static int cells[2];struct ops {')
        q,ir=self.public_data_fixture(text.replace('{callback,0}','{callback,cells}'))
        self.assertEqual(q.returncode,0,q.stderr)
        self.assertNotIn('@cells',ir)

    def test_public_callback_initializer_keeps_complete_table_type(self):
        text=self.public_callback_text()
        candidate=text.replace('(*run)(int)','(*run)(unsigned int)').replace('callback(int x)','callback(unsigned int x)')
        q,_=self.public_data_fixture(text,candidate)
        self.assertNotEqual(q.returncode,0)
        self.assertIn(b'original source storage',q.stderr)

    def test_public_callback_initializer_refuses_another_owning_unit(self):
        text='#line 1 "callback.h"\n'+self.public_callback_text()
        native=self.native_reference(text)
        (self.root/'other.c').write_text('#line 1 "callback.h"\nstatic volatile int value=99;static __attribute__((used,noinline)) int callback(int x){return value+x;}')
        q=self.run_command('clang-18','-g','-O2','-emit-llvm','-c',self.root/'other.c','-o',self.root/'other.bc')
        self.assertEqual(q.returncode,0,q.stderr)
        q=self.run_command('llvm-link-18',native,self.root/'other.bc','-S','-o',self.root/'linked.ll')
        self.assertEqual(q.returncode,0,q.stderr)
        ir=(self.root/'linked.ll').read_text()
        names=re.findall(r'^define [^\n]* @(callback(?:\.[0-9]+)?)\(',ir,re.M)
        self.assertEqual(len(names),2)
        other=next(n for n in names if n!='callback')
        ir=ir.replace('@'+other,'@wrong_callback').replace('@callback','@right_callback').replace('@wrong_callback','@callback')
        # The initializer now names the same literal symbol/C declaration in
        # the other unit. Its public object's unit must still reject it.
        line=next(l for l in ir.splitlines()if l.startswith('@shared ='))
        self.assertIn('@right_callback',line)
        ir=ir.replace(line,line.replace('@right_callback','@callback'))
        (self.root/'wrong-unit.ll').write_text(ir)
        imports=self.root/'imports.json';imports.write_text(json.dumps(dict(imports=[dict(variable='shared',alias='shared')])))
        q,_=self.extract(text,native=self.root/'wrong-unit.ll',imports=imports)
        self.assertNotEqual(q.returncode,0)
        self.assertIn(b'original source storage',q.stderr)

    def test_public_section_change_refuses(self):
        text='int shared __attribute__((section(".data..percpu")))=7;int entry(void){return shared;}'
        q,_=self.public_data_fixture(text,text.replace('.data..percpu','.data..read_mostly'))
        self.assertNotEqual(q.returncode,0)
        self.assertIn(b'original source storage',q.stderr)

    def test_public_union_alternative_type_change_refuses(self):
        text='union item {unsigned value;unsigned char bytes[4];};volatile union item shared={7};int entry(void){return shared.value;}'
        q,_=self.public_data_fixture(text,text.replace('unsigned char bytes','signed char bytes'))
        self.assertNotEqual(q.returncode,0)
        self.assertIn(b'original source storage',q.stderr)

    def import_fixture(self, alias=True, wrong=False):
        source='static volatile int shared=7; static __attribute__((used,noinline)) int helper(int x){return shared+x;} void set_shared(int x){shared=x;} int entry(int x){return helper(x)*3;}'
        if wrong:source+='static __attribute__((used)) int other(int x){return 99+x;}'
        if alias:source+='extern typeof(helper) __ebpfos_native_import_helper __attribute__((alias("'+('other' if wrong else 'helper')+'")));'
        native=self.native_reference(source,roots='helper')
        imports=self.root/'imports.json';imports.write_text(json.dumps(dict(imports=[dict(function='helper',alias='__ebpfos_native_import_helper')])))
        return source,native,imports

    def test_native_import_uses_original_private_storage(self):
        source,native,imports=self.import_fixture()
        q,ir=self.extract(source.replace('helper(x)*3','helper(x)*3+1'),native=native,imports=imports)
        self.assertEqual(q.returncode,0,q.stderr)
        self.assertNotIn('@shared',ir)
        self.assertNotIn('define internal',ir)
        self.assertIn('@__ebpfos_native_import_helper',ir)
        self.assertEqual(json.loads((self.root/'prepare.json').read_text())['native_imports_bound'],1)
        (self.root/'main.c').write_text('int entry(int),version_0(int); void set_shared(int); int main(void){if(entry(2)!=27||version_0(2)!=28)return 1;set_shared(11);return entry(2)!=39||version_0(2)!=40;}')
        q=self.run_command('clang-18',native,self.root/'final.ll',self.root/'main.c','-o',self.root/'check')
        self.assertEqual(q.returncode,0,q.stderr)
        self.assertEqual(self.run_command(self.root/'check').returncode,0)

    def exported_import_fixture(self, declaration='int x'):
        source='static volatile int shared=7;void set_shared(int x){shared=x;}static __attribute__((noinline)) int helper('+declaration+'){return shared+x;}int entry(int x){return helper(x)*3;}extern typeof(helper) __ebpfos_native_import_helper __attribute__((alias("helper")));'
        native=self.callback_image(source)
        imports=self.root/'imports.json';imports.write_text(json.dumps(dict(imports=[dict(function='helper',alias='__ebpfos_native_import_helper')])))
        return source,native,imports

    def test_exported_native_import_needs_no_entry_reservation(self):
        source,native,imports=self.exported_import_fixture()
        q,ir=self.extract(source,native=native,imports=imports)
        self.assertEqual(q.returncode,0,q.stderr)
        self.assertNotIn('@shared',ir)
        self.assertIn('@__ebpfos_native_import_helper',ir)
        self.assertEqual(json.loads((self.root/'prepare.json').read_text())['native_imports_bound'],1)
        (self.root/'main.c').write_text('int entry(int),version_0(int);void set_shared(int);int main(void){if(entry(2)!=27||version_0(2)!=27)return 1;set_shared(11);return entry(2)!=39||version_0(2)!=39;}')
        q=self.run_command('clang-18',native,self.root/'final.ll',self.root/'main.c','-o',self.root/'check')
        self.assertEqual(q.returncode,0,q.stderr)
        self.assertEqual(self.run_command(self.root/'check').returncode,0)

    def test_exported_native_import_refuses_changed_signedness(self):
        source,native,imports=self.exported_import_fixture()
        q,_=self.extract(source.replace('helper(int x)','helper(unsigned int x)'),native=native,imports=imports)
        self.assertNotEqual(q.returncode,0)

    def test_exported_native_import_refuses_changed_pointee(self):
        source='struct data{int x;};static __attribute__((noinline)) int helper(struct data *p){return p->x;}int entry(struct data *p){return helper(p);}extern typeof(helper) __ebpfos_native_import_helper __attribute__((alias("helper")));'
        native=self.callback_image(source)
        imports=self.root/'imports.json';imports.write_text(json.dumps(dict(imports=[dict(function='helper',alias='__ebpfos_native_import_helper')])))
        q,_=self.extract(source.replace('struct data{int x;}','struct data{long x;}'),native=native,imports=imports)
        self.assertNotEqual(q.returncode,0)

    def test_exported_native_import_refuses_non_c_calling_convention(self):
        source,native,imports=self.exported_import_fixture()
        q=self.run_command('llvm-dis-18',native,'-o',self.root/'native.ll');self.assertEqual(q.returncode,0,q.stderr)
        text=(self.root/'native.ll').read_text()
        self.assertIn('define dso_local i32 @__ebpfos_native_import_helper',text)
        text=text.replace('define dso_local i32 @__ebpfos_native_import_helper','define dso_local fastcc i32 @__ebpfos_native_import_helper').replace('call i32 @__ebpfos_native_import_helper','call fastcc i32 @__ebpfos_native_import_helper')
        (self.root/'native.ll').write_text(text)
        q,_=self.extract(source,native=self.root/'native.ll',imports=imports)
        self.assertNotEqual(q.returncode,0)

    def data_fixture(self):
        source='static int shared=7; void set_shared(int x){shared=x;} int read_shared(void){return shared;} int entry(int x){shared+=x;return shared;} extern typeof(shared) __ebpfos_native_import_shared __attribute__((alias("shared")));'
        native=self.native_reference(source)
        imports=self.root/'imports.json';imports.write_text(json.dumps(dict(imports=[dict(variable='shared',alias='__ebpfos_native_import_shared',owner='entry')])))
        return source,native,imports

    def test_native_data_import_keeps_original_reads_and_writes(self):
        source,native,imports=self.data_fixture()
        q,ir=self.extract(source.replace('shared+=x;return shared;', 'shared+=x;return shared+1;'),native=native,imports=imports)
        self.assertEqual(q.returncode,0,q.stderr)
        self.assertIn('@__ebpfos_native_import_shared = external',ir)
        self.assertNotIn('@shared =',ir)
        (self.root/'main.c').write_text('int entry(int),version_0(int),read_shared(void);void set_shared(int);int main(void){if(version_0(2)!=10||read_shared()!=9)return 1;set_shared(11);if(version_0(3)!=15||read_shared()!=14)return 2;return entry(2)!=16||version_0(0)!=17;}')
        q=self.run_command('clang-18',native,self.root/'final.ll',self.root/'main.c','-o',self.root/'check');self.assertEqual(q.returncode,0,q.stderr)
        self.assertEqual(self.run_command(self.root/'check').returncode,0)

    def test_partial_unit_does_not_bind_another_units_data_declaration(self):
        native=self.callback_image('int shared=9;int owner(void){return shared;}extern typeof(shared) __ebpfos_native_import_shared __attribute__((alias("shared")));')
        imports=self.root/'imports.json';imports.write_text(json.dumps(dict(imports=[dict(variable='shared',alias='__ebpfos_native_import_shared',owner='owner')])))
        q,ir=self.extract('extern int shared;int entry(void){return shared;}',native=native,imports=imports,partial=True)
        self.assertEqual(q.returncode,0,q.stderr)
        self.assertIn('@shared = external',ir)
        self.assertNotIn('@__ebpfos_native_import_shared',ir)
        self.assertEqual(json.loads((self.root/'prepare.json').read_text())['native_imports_bound'],0)
        q,_=self.extract('extern int shared;int entry(void){return shared;}',native=native,imports=imports)
        self.assertNotEqual(q.returncode,0)

    def test_native_data_import_rejects_signedness_change(self):
        source,native,imports=self.data_fixture()
        q,_=self.extract(source.replace('static int shared','static unsigned int shared'),native=native,imports=imports)
        self.assertNotEqual(q.returncode,0);self.assertIn(b'original source storage',q.stderr)

    def boolean_fixture(self, declaration='static _Bool shared'):
        source=declaration+'; void set_shared(int x){shared=x;} int read_shared(void){return shared;} int entry(void){shared=!shared;return shared;} extern typeof(shared) __ebpfos_native_import_shared __attribute__((alias("shared")));'
        native=self.native_reference(source)
        imports=self.root/'imports.json';imports.write_text(json.dumps(dict(imports=[dict(variable='shared',alias='__ebpfos_native_import_shared',owner='entry')])))
        return source,native,imports

    def test_native_boolean_import_keeps_original_reads_and_writes(self):
        source,native,imports=self.boolean_fixture()
        q,ir=self.extract(source.replace('shared=!shared;return shared;', 'shared=!shared;return shared+4;'),native=native,imports=imports)
        self.assertEqual(q.returncode,0,q.stderr)
        self.assertIn('@__ebpfos_native_import_shared = external',ir)
        self.assertNotIn('@shared =',ir)
        (self.root/'main.c').write_text('int entry(void),version_0(void),read_shared(void);void set_shared(int);int main(void){set_shared(0);if(version_0()!=5||read_shared()!=1)return 1;if(entry()!=0||read_shared()!=0)return 2;set_shared(9);return version_0()!=4||read_shared()!=0;}')
        q=self.run_command('clang-18',native,self.root/'final.ll',self.root/'main.c','-o',self.root/'check');self.assertEqual(q.returncode,0,q.stderr)
        self.assertEqual(self.run_command(self.root/'check').returncode,0)

    def test_native_boolean_import_refuses_character_storage(self):
        source,native,imports=self.boolean_fixture()
        q,_=self.extract(source.replace('_Bool shared','unsigned char shared'),native=native,imports=imports)
        self.assertNotEqual(q.returncode,0);self.assertIn(b'original source storage',q.stderr)

    def test_native_boolean_import_refuses_qualifier_change(self):
        source,native,imports=self.boolean_fixture()
        q,_=self.extract(source.replace('_Bool shared','volatile _Bool shared'),native=native,imports=imports)
        self.assertNotEqual(q.returncode,0);self.assertIn(b'original source storage',q.stderr)

    def test_native_boolean_array_and_record_keep_original_cells(self):
        source='struct state {_Bool flag;_Bool cells[2];int count;};static struct state shared;void set_shared(int x){shared.flag=x;shared.cells[1]=!x;shared.count=7;}int read_shared(void){return shared.flag+2*shared.cells[1]+shared.count;}int entry(void){shared.flag=!shared.flag;shared.cells[1]=!shared.cells[1];return shared.flag+2*shared.cells[1]+shared.count;}extern typeof(shared) __ebpfos_native_import_shared __attribute__((alias("shared")));'
        native=self.native_reference(source)
        imports=self.root/'imports.json';imports.write_text(json.dumps(dict(imports=[dict(variable='shared',alias='__ebpfos_native_import_shared',owner='entry')])))
        q,ir=self.extract(source.replace('return shared.flag+2*shared.cells[1]+shared.count;}extern','return shared.flag+2*shared.cells[1]+shared.count+4;}extern'),native=native,imports=imports)
        self.assertEqual(q.returncode,0,q.stderr)
        self.assertNotIn('@shared =',ir)
        (self.root/'main.c').write_text('int entry(void),version_0(void),read_shared(void);void set_shared(int);int main(void){set_shared(0);if(version_0()!=12||read_shared()!=8)return 1;return entry()!=9||read_shared()!=9;}')
        q=self.run_command('clang-18',native,self.root/'final.ll',self.root/'main.c','-o',self.root/'check');self.assertEqual(q.returncode,0,q.stderr)
        self.assertEqual(self.run_command(self.root/'check').returncode,0)

    def test_native_data_import_rejects_alignment_change(self):
        source,native,imports=self.data_fixture()
        q,_=self.extract(source.replace('shared=7','shared __attribute__((aligned(32)))=7'),native=native,imports=imports)
        self.assertNotEqual(q.returncode,0);self.assertIn(b'original source storage',q.stderr)

    def test_native_data_import_rejects_another_allocation(self):
        source,native,imports=self.data_fixture()
        wrong=source.replace('extern typeof(shared)', 'static int other=9; extern typeof(shared)').replace('alias("shared")','alias("other")')
        native=self.native_reference(wrong)
        q,_=self.extract(source,native=native,imports=imports)
        self.assertNotEqual(q.returncode,0);self.assertIn(b'original source storage',q.stderr)

    def test_native_data_import_needs_exported_alias(self):
        source,native,imports=self.data_fixture()
        native=self.native_reference(source[:source.index(' extern typeof')])
        q,_=self.extract(source,native=native,imports=imports)
        self.assertNotEqual(q.returncode,0);self.assertIn(b'original source storage',q.stderr)

    def test_native_data_import_rejects_volatile_change(self):
        source,native,imports=self.data_fixture()
        q,_=self.extract(source.replace('static int shared','static volatile int shared'),native=native,imports=imports)
        self.assertNotEqual(q.returncode,0);self.assertIn(b'original source storage',q.stderr)

    def test_native_data_import_rejects_another_source_file(self):
        source,native,imports=self.data_fixture()
        source='#line 1 "state.h"\n'+source.replace(' void set_shared','\n#line 1 "owner.c"\nvoid set_shared')
        q,_=self.extract(source,native=native,imports=imports)
        self.assertNotEqual(q.returncode,0);self.assertIn(b'original source storage',q.stderr)

    def array_fixture(self):
        source='static int shared[2][3]={{1,2,3},{4,5,6}}; void set_shared(int i,int x){shared[i/3][i%3]=x;} int read_shared(int i){return shared[i/3][i%3];} int entry(int x){shared[1][x]+=1;return shared[1][x];} extern typeof(shared) __ebpfos_native_import_shared __attribute__((alias("shared")));'
        native=self.native_reference(source)
        imports=self.root/'imports.json';imports.write_text(json.dumps(dict(imports=[dict(variable='shared',alias='__ebpfos_native_import_shared',owner='entry')])))
        return source,native,imports

    def constant_fixture(self):
        source='static const int shared[4]={1,2,3,4}; unsigned long original_address(void){return (unsigned long)shared;} unsigned long entry(int x){return (unsigned long)(shared+x);} extern typeof(shared) __ebpfos_native_import_shared __attribute__((alias("shared")));'
        native=self.native_reference(source)
        imports=self.root/'imports.json';imports.write_text(json.dumps(dict(imports=[dict(variable='shared',alias='__ebpfos_native_import_shared',owner='entry')])))
        return source,native,imports

    def test_native_constant_import_preserves_original_address(self):
        source,native,imports=self.constant_fixture()
        q,ir=self.extract(source.replace('(shared+x);','(shared+x)+1;'),native=native,imports=imports)
        self.assertEqual(q.returncode,0,q.stderr);self.assertIn('@__ebpfos_native_import_shared = external',ir);self.assertNotIn('@shared =',ir)
        (self.root/'main.c').write_text('unsigned long entry(int),version_0(int),original_address(void);int main(void){unsigned long base=original_address();for(int i=0;i<4;++i){if(entry(i)!=base+4*i||version_0(i)!=base+4*i+1)return 1;if(*(const int *)(version_0(i)-1)!=i+1)return 2;}return 0;}')
        q=self.run_command('clang-18',native,self.root/'final.ll',self.root/'main.c','-o',self.root/'check');self.assertEqual(q.returncode,0,q.stderr)
        self.assertEqual(self.run_command(self.root/'check').returncode,0)

    def test_native_constant_import_refuses_changed_initializer(self):
        source,native,imports=self.constant_fixture()
        q,_=self.extract(source.replace('{1,2,3,4}','{1,2,30,4}'),native=native,imports=imports)
        self.assertNotEqual(q.returncode,0);self.assertIn(b'original initializer',q.stderr)

    def test_native_constant_import_refuses_removed_const(self):
        source,native,imports=self.constant_fixture()
        q,_=self.extract(source.replace('static const int','static int'),native=native,imports=imports)
        self.assertNotEqual(q.returncode,0);self.assertIn(b'original source storage',q.stderr)

    def test_native_constant_record_import_compares_every_cell(self):
        source='struct record{long count;int cells[2][2];};static const struct record shared={7,{{1,2},{3,4}}};long entry(int x){return shared.count+shared.cells[x][1];}extern typeof(shared) __ebpfos_native_import_shared __attribute__((alias("shared")));'
        native=self.native_reference(source);imports=self.root/'imports.json';imports.write_text(json.dumps(dict(imports=[dict(variable='shared',alias='__ebpfos_native_import_shared',owner='entry')])))
        q,_=self.extract(source.replace('+shared.cells[x][1];','+shared.cells[x][1]+1;'),native=native,imports=imports);self.assertEqual(q.returncode,0,q.stderr)
        q,_=self.extract(source.replace('{3,4}','{3,5}'),native=native,imports=imports)
        self.assertNotEqual(q.returncode,0);self.assertIn(b'original initializer',q.stderr)

    def test_native_constant_record_zero_initializer_is_supported(self):
        source='struct record{long count;int cells[2];};static const struct record shared={0};long entry(int x){return shared.count+shared.cells[x];}extern typeof(shared) __ebpfos_native_import_shared __attribute__((alias("shared")));'
        native=self.native_reference(source);imports=self.root/'imports.json';imports.write_text(json.dumps(dict(imports=[dict(variable='shared',alias='__ebpfos_native_import_shared',owner='entry')])))
        q,_=self.extract(source,native=native,imports=imports);self.assertEqual(q.returncode,0,q.stderr)

    def test_native_mutable_import_keeps_live_state_despite_changed_initializer(self):
        source,native,imports=self.data_fixture()
        q,_=self.extract(source.replace('shared=7','shared=99'),native=native,imports=imports);self.assertEqual(q.returncode,0,q.stderr)
        (self.root/'main.c').write_text('int version_0(int);int main(void){return version_0(0)!=7;}')
        q=self.run_command('clang-18',native,self.root/'final.ll',self.root/'main.c','-o',self.root/'check');self.assertEqual(q.returncode,0,q.stderr)
        self.assertEqual(self.run_command(self.root/'check').returncode,0)

    def enum_fixture(self):
        source='enum mode { OFF=-1, HOLD=0, ON=1, ALSO_ON=1 }; static enum mode shared=HOLD; void set_shared(int x){shared=x;} int read_shared(void){return shared;} int entry(int x){shared=x;return shared+7;} extern typeof(shared) __ebpfos_native_import_shared __attribute__((alias("shared")));'
        native=self.native_reference(source)
        imports=self.root/'imports.json';imports.write_text(json.dumps(dict(imports=[dict(variable='shared',alias='__ebpfos_native_import_shared',owner='entry')])))
        return source,native,imports

    def test_native_enum_import_keeps_original_reads_and_writes(self):
        source,native,imports=self.enum_fixture()
        q,ir=self.extract(source.replace('return shared+7;','return shared+8;'),native=native,imports=imports)
        self.assertEqual(q.returncode,0,q.stderr);self.assertIn('@__ebpfos_native_import_shared = external',ir)
        self.assertNotIn('@shared =',ir)
        (self.root/'main.c').write_text('int entry(int),version_0(int),read_shared(void);void set_shared(int);int main(void){if(version_0(1)!=9||read_shared()!=1)return 1;set_shared(-1);if(read_shared()!=-1)return 2;return entry(-1)!=6||version_0(0)!=8||read_shared()!=0;}')
        q=self.run_command('clang-18',native,self.root/'final.ll',self.root/'main.c','-o',self.root/'check');self.assertEqual(q.returncode,0,q.stderr)
        self.assertEqual(self.run_command(self.root/'check').returncode,0)

    def test_native_enum_import_allows_reordered_explicit_constants(self):
        source,native,imports=self.enum_fixture()
        q,_=self.extract(source.replace('OFF=-1, HOLD=0, ON=1, ALSO_ON=1','ALSO_ON=1, ON=1, HOLD=0, OFF=-1'),native=native,imports=imports)
        self.assertEqual(q.returncode,0,q.stderr)

    def test_native_enum_import_refuses_changed_values(self):
        source,native,imports=self.enum_fixture()
        q,_=self.extract(source.replace('ON=1,','ON=2,'),native=native,imports=imports)
        self.assertNotEqual(q.returncode,0);self.assertIn(b'original source storage',q.stderr)

    def test_native_enum_import_refuses_renamed_constant(self):
        source,native,imports=self.enum_fixture()
        q,_=self.extract(source.replace('ALSO_ON','OTHER_ON'),native=native,imports=imports)
        self.assertNotEqual(q.returncode,0);self.assertIn(b'original source storage',q.stderr)

    def test_native_enum_import_refuses_removed_constant(self):
        source,native,imports=self.enum_fixture()
        q,_=self.extract(source.replace(', ALSO_ON=1',''),native=native,imports=imports)
        self.assertNotEqual(q.returncode,0);self.assertIn(b'original source storage',q.stderr)

    def test_native_enum_import_refuses_changed_tag(self):
        source,native,imports=self.enum_fixture()
        q,_=self.extract(source.replace('enum mode','enum different'),native=native,imports=imports)
        self.assertNotEqual(q.returncode,0);self.assertIn(b'original source storage',q.stderr)

    def test_native_enum_import_refuses_changed_width(self):
        source,native,imports=self.enum_fixture()
        q,_=self.extract(source.replace('enum mode {','enum __attribute__((packed)) mode {'),native=native,imports=imports)
        self.assertNotEqual(q.returncode,0);self.assertIn(b'original source storage',q.stderr)

    def test_native_enum_import_refuses_plain_integer_substitution(self):
        source,native,imports=self.enum_fixture()
        q,_=self.extract(source.replace('static enum mode shared','static int shared'),native=native,imports=imports)
        self.assertNotEqual(q.returncode,0);self.assertIn(b'original source storage',q.stderr)

    def test_native_enum_array_in_record_shares_original_storage(self):
        source='enum mode { OFF=-1, ON=1 }; struct record { enum mode cells[2]; }; static struct record shared={{OFF,ON}}; void set_shared(int x){shared.cells[0]=x;} int read_shared(void){return shared.cells[1];} int entry(int x){shared.cells[1]=x;return shared.cells[0]+shared.cells[1]+7;} extern typeof(shared) __ebpfos_native_import_shared __attribute__((alias("shared")));'
        native=self.native_reference(source);imports=self.root/'imports.json';imports.write_text(json.dumps(dict(imports=[dict(variable='shared',alias='__ebpfos_native_import_shared',owner='entry')])))
        q,_=self.extract(source.replace('+7;','+8;'),native=native,imports=imports);self.assertEqual(q.returncode,0,q.stderr)
        (self.root/'main.c').write_text('int entry(int),version_0(int),read_shared(void);void set_shared(int);int main(void){if(version_0(0)!=7||read_shared()!=0)return 1;set_shared(1);return version_0(-1)!=8||read_shared()!=-1||entry(1)!=9;}')
        q=self.run_command('clang-18',native,self.root/'final.ll',self.root/'main.c','-o',self.root/'check');self.assertEqual(q.returncode,0,q.stderr)
        self.assertEqual(self.run_command(self.root/'check').returncode,0)

    def test_native_wide_enum_import_checks_untruncated_constants(self):
        source,_,imports=self.enum_fixture();source=source.replace('ALSO_ON=1','HIGH=1099511627776ULL')
        native=self.native_reference(source)
        q,_=self.extract(source,native=native,imports=imports);self.assertEqual(q.returncode,0,q.stderr)
        q,_=self.extract(source.replace('1099511627776ULL','1099511627777ULL'),native=native,imports=imports)
        self.assertNotEqual(q.returncode,0);self.assertIn(b'original source storage',q.stderr)

    def test_native_array_import_keeps_original_reads_and_writes(self):
        source,native,imports=self.array_fixture()
        q,ir=self.extract(source.replace('return shared[1][x];','return shared[1][x]+1;'),native=native,imports=imports)
        self.assertEqual(q.returncode,0,q.stderr)
        self.assertIn('@__ebpfos_native_import_shared = external',ir);self.assertNotIn('@shared =',ir)
        (self.root/'main.c').write_text('int entry(int),version_0(int),read_shared(int);void set_shared(int,int);int main(void){if(version_0(0)!=6||read_shared(3)!=5)return 1;set_shared(4,40);if(version_0(1)!=42||read_shared(4)!=41)return 2;return entry(1)!=42||version_0(1)!=44;}')
        q=self.run_command('clang-18',native,self.root/'final.ll',self.root/'main.c','-o',self.root/'check');self.assertEqual(q.returncode,0,q.stderr)
        self.assertEqual(self.run_command(self.root/'check').returncode,0)

    def test_native_array_import_rejects_reshaping(self):
        source,native,imports=self.array_fixture()
        q,_=self.extract(source.replace('shared[2][3]={{1,2,3},{4,5,6}}','shared[3][2]={{1,2},{3,4},{5,6}}'),native=native,imports=imports)
        self.assertNotEqual(q.returncode,0);self.assertIn(b'original source storage',q.stderr)

    def test_native_array_import_rejects_signedness_change(self):
        source,native,imports=self.array_fixture()
        q,_=self.extract(source.replace('static int shared','static unsigned int shared'),native=native,imports=imports)
        self.assertNotEqual(q.returncode,0);self.assertIn(b'original source storage',q.stderr)

    def test_native_array_import_rejects_volatile_change(self):
        source,native,imports=self.array_fixture()
        q,_=self.extract(source.replace('static int shared','static volatile int shared'),native=native,imports=imports)
        self.assertNotEqual(q.returncode,0);self.assertIn(b'original source storage',q.stderr)

    def test_native_array_import_rejects_alignment_change(self):
        source,native,imports=self.array_fixture()
        q,_=self.extract(source.replace('shared[2][3]=','shared[2][3] __attribute__((aligned(64)))='),native=native,imports=imports)
        self.assertNotEqual(q.returncode,0);self.assertIn(b'original source storage',q.stderr)

    def test_native_array_import_rejects_percpu_section(self):
        source,native,imports=self.array_fixture()
        q,_=self.extract(source.replace('shared[2][3]=','shared[2][3] __attribute__((section(".data..percpu")))='),native=native,imports=imports)
        self.assertNotEqual(q.returncode,0);self.assertIn(b'original source storage',q.stderr)

    def test_native_array_import_keeps_read_mostly_storage(self):
        source,_,imports=self.array_fixture()
        source=source.replace('shared[2][3]=','shared[2][3] __attribute__((section(".data..read_mostly")))=')
        native=self.native_reference(source)
        q,ir=self.extract(source,native=native,imports=imports)
        self.assertEqual(q.returncode,0,q.stderr)
        self.assertIn('@__ebpfos_native_import_shared = external',ir)

    def test_native_array_import_rejects_changed_section(self):
        source,native,imports=self.array_fixture()
        q,_=self.extract(source.replace('shared[2][3]=','shared[2][3] __attribute__((section(".data..read_mostly")))='),native=native,imports=imports)
        self.assertNotEqual(q.returncode,0);self.assertIn(b'original source storage',q.stderr)

    def test_native_array_import_keeps_pointer_elements(self):
        source='static int *shared[2]; int entry(int x){return shared[x]!=0;} extern typeof(shared) __ebpfos_native_import_shared __attribute__((alias("shared")));'
        native=self.native_reference(source);imports=self.root/'imports.json';imports.write_text(json.dumps(dict(imports=[dict(variable='shared',alias='__ebpfos_native_import_shared',owner='entry')])))
        q,_=self.extract(source,native=native,imports=imports)
        self.assertEqual(q.returncode,0,q.stderr)

    def test_native_array_import_rejects_empty_dimension(self):
        source='static int shared[0]; int entry(int x){return shared[x];} extern typeof(shared) __ebpfos_native_import_shared __attribute__((alias("shared")));'
        native=self.native_reference(source);imports=self.root/'imports.json';imports.write_text(json.dumps(dict(imports=[dict(variable='shared',alias='__ebpfos_native_import_shared',owner='entry')])))
        q,_=self.extract(source,native=native,imports=imports)
        self.assertNotEqual(q.returncode,0);self.assertIn(b'original source storage',q.stderr)

    def record_fixture(self,source=None):
        source=source or 'struct inner{int low;unsigned int high;};struct record{int count;long total;struct inner limits;unsigned short bins[2];};static struct record shared={2,10,{3,4},{5,6}};void set_shared(long x){shared.total=x;}long read_shared(void){return shared.total;}long entry(int x){shared.count+=x;shared.total+=shared.count;shared.bins[1]+=x;return shared.total+shared.limits.low+shared.bins[1];}extern typeof(shared) __ebpfos_native_import_shared __attribute__((alias("shared")));'
        native=self.native_reference(source)
        imports=self.root/'imports.json';imports.write_text(json.dumps(dict(imports=[dict(variable='shared',alias='__ebpfos_native_import_shared',owner='entry')])))
        return source,native,imports

    def check_record_storage(self,source,native,imports):
        q,ir=self.extract(source.replace('shared.bins[1];','shared.bins[1]+1;').replace('shared[1].bins[1];','shared[1].bins[1]+1;'),native=native,imports=imports)
        self.assertEqual(q.returncode,0,q.stderr);self.assertIn('@__ebpfos_native_import_shared = external',ir);self.assertNotIn('@shared =',ir)
        (self.root/'main.c').write_text('long entry(int),version_0(int),read_shared(void);void set_shared(long);int main(void){if(version_0(1)!=24||read_shared()!=13)return 1;set_shared(100);return entry(2)!=117||version_0(0)!=123||read_shared()!=110;}')
        q=self.run_command('clang-18',native,self.root/'final.ll',self.root/'main.c','-o',self.root/'check');self.assertEqual(q.returncode,0,q.stderr)
        self.assertEqual(self.run_command(self.root/'check').returncode,0)

    def test_native_record_import_keeps_original_reads_and_writes(self):
        self.check_record_storage(*self.record_fixture())

    def padded_private_record(self):
        return ('struct __attribute__((aligned(64))) record {int count;};'
                'static struct record shared={7};void set_shared(int x){shared.count=x;}'
                'int entry(int x){return shared.count+=x;}'
                'extern typeof(shared) __ebpfos_native_import_shared __attribute__((alias("shared")));')

    def test_native_private_record_padding_keeps_live_original_state(self):
        source,native,imports=self.record_fixture(self.padded_private_record())
        q,ir=self.extract(source,native=native,imports=imports)
        self.assertEqual(q.returncode,0,q.stderr)
        self.assertIn('@__ebpfos_native_import_shared = external',ir)
        self.assertNotIn('@shared =',ir)
        (self.root/'main.c').write_text('void set_shared(int);int entry(int),version_0(int);int main(void){if(version_0(2)!=9||entry(3)!=12)return 1;set_shared(31);return version_0(3)!=34||entry(0)!=34;}')
        q=self.run_command('clang-18',native,self.root/'final.ll',self.root/'main.c','-o',self.root/'check')
        self.assertEqual(q.returncode,0,q.stderr)
        self.assertEqual(self.run_command(self.root/'check').returncode,0)

    def test_native_private_record_interior_and_trailing_padding(self):
        source=('struct record {char first;char second __attribute__((aligned(8)));};'
                'static struct record shared={1,2};int entry(int x){return (shared.first+=x)+shared.second;}'
                'extern typeof(shared) __ebpfos_native_import_shared __attribute__((alias("shared")));')
        source,native,imports=self.record_fixture(source)
        q,_=self.extract(source,native=native,imports=imports)
        self.assertEqual(q.returncode,0,q.stderr)

    def test_native_private_record_padding_keeps_field_identity(self):
        source,native,imports=self.record_fixture(self.padded_private_record())
        for changed in [source.replace('int count;','unsigned int count;'),
                        source.replace('int count;','int count;unsigned char named[60];')]:
            with self.subTest(changed=changed):
                q,_=self.extract(changed,native=native,imports=imports)
                self.assertNotEqual(q.returncode,0)
                self.assertIn(b'original source storage',q.stderr)

    def test_native_private_record_padding_compares_readonly_fields(self):
        source=('struct __attribute__((aligned(64))) record {int count;};'
                'static const struct record shared={7};'
                'int entry(void){return ((const volatile struct record *)&shared)->count;}'
                'extern typeof(shared) __ebpfos_native_import_shared __attribute__((alias("shared")));')
        source,native,imports=self.record_fixture(source)
        q,_=self.extract(source,native=native,imports=imports)
        self.assertEqual(q.returncode,0,q.stderr)
        q,_=self.extract(source.replace('shared={7}','shared={8}'),native=native,imports=imports)
        self.assertNotEqual(q.returncode,0)
        self.assertIn(b'original initializer',q.stderr)

    def private_callback_fixture(self,changed=None):
        text=('static volatile int value=7;'
              'static __attribute__((noinline)) int callback(int x){return value+x;}'
              'struct __attribute__((aligned(64))) ops {int(*run)(int);void *next;int count;};'
              'static const struct ops shared={callback,0,3};'
              'void set_value(int x){value=x;}int entry(int x){return shared.run(x)+shared.count;}'
              'unsigned long original_address(void){return (unsigned long)&shared;}'
              'extern typeof(shared) __ebpfos_native_import_shared __attribute__((alias("shared")));')
        return self.record_fixture(changed or text)

    def test_native_private_callback_uses_original_code_state_and_address(self):
        source,native,imports=self.private_callback_fixture()
        q,ir=self.extract(source,native=native,imports=imports)
        self.assertEqual(q.returncode,0,q.stderr)
        self.assertIn('@__ebpfos_native_import_shared = external',ir)
        self.assertNotIn('@callback',ir)
        self.assertNotIn('@value',ir)
        (self.root/'main.c').write_text('void set_value(int);int entry(int),version_0(int);unsigned long original_address(void);extern const char __ebpfos_native_import_shared[];int main(void){if(original_address()!=(unsigned long)__ebpfos_native_import_shared||version_0(2)!=12)return 1;set_value(31);return entry(4)!=38||version_0(4)!=38;}')
        q=self.run_command('clang-18',native,self.root/'final.ll',self.root/'main.c','-o',self.root/'check')
        self.assertEqual(q.returncode,0,q.stderr)
        self.assertEqual(self.run_command(self.root/'check').returncode,0)

    def test_native_private_callback_keeps_target_null_and_scalar_values(self):
        source,native,imports=self.private_callback_fixture()
        for changed in [source.replace('{callback,0,3}','{0,0,3}'),
                        source.replace('{callback,0,3}','{callback,0,4}'),
                        source.replace('struct __attribute__','static int other(int x){return x;}struct __attribute__').replace('{callback,0,3}','{other,0,3}')]:
            with self.subTest(changed=changed):
                q,_=self.extract(changed,native=native,imports=imports)
                self.assertNotEqual(q.returncode,0)
                self.assertIn(b'original initializer',q.stderr)

    def test_native_private_callback_refuses_weak_target(self):
        source,_,imports=self.private_callback_fixture()
        source=source.replace('static __attribute__((noinline)) int callback','__attribute__((weak,noinline)) int callback')
        q,_=self.extract(source,native=self.native_reference(source),imports=imports)
        self.assertNotEqual(q.returncode,0)
        self.assertIn(b'original initializer',q.stderr)

    def test_native_private_null_pointer_keeps_original_cell(self):
        source,native,imports=self.record_fixture('static int *const shared=0;int entry(void){return shared!=0;}extern typeof(shared) __ebpfos_native_import_shared __attribute__((alias("shared")));')
        q,ir=self.extract(source,native=native,imports=imports)
        self.assertEqual(q.returncode,0,q.stderr)

    def test_native_private_callback_refuses_another_owning_unit(self):
        source,native,imports=self.private_callback_fixture()
        (self.root/'other.c').write_text('static volatile int value=99;static __attribute__((used,noinline)) int callback(int x){return value+x;}')
        q=self.run_command('clang-18','-g','-O2','-emit-llvm','-c',self.root/'other.c','-o',self.root/'other.bc')
        self.assertEqual(q.returncode,0,q.stderr)
        q=self.run_command('llvm-link-18',native,self.root/'other.bc','-S','-o',self.root/'linked.ll')
        self.assertEqual(q.returncode,0,q.stderr)
        ir=(self.root/'linked.ll').read_text()
        names=re.findall(r'^define [^\n]* @(callback(?:\.[0-9]+)?)\(',ir,re.M)
        self.assertEqual(len(names),2)
        other=next(n for n in names if n!='callback')
        ir=ir.replace('@'+other,'@wrong_callback').replace('@callback','@right_callback').replace('@wrong_callback','@callback')
        line=next(l for l in ir.splitlines()if l.startswith(('@shared =','@__ebpfos_native_import_shared =')) and ' alias ' not in l)
        self.assertIn('@right_callback',line)
        (self.root/'wrong-unit.ll').write_text(ir.replace(line,line.replace('@right_callback','@callback')))
        q,_=self.extract(source,native=self.root/'wrong-unit.ll',imports=imports)
        self.assertNotEqual(q.returncode,0)
        self.assertIn(b'original initializer',q.stderr)

    def test_native_private_padding_refuses_poison(self):
        source,_,_=self.private_callback_fixture()
        q=self.prepare_padding_ir(source,lambda line:line.replace(' undef',' poison'),private=True)
        self.assertNotEqual(q.returncode,0)
        self.assertIn(b'original initializer',q.stderr)

    def test_native_private_padding_refuses_live_undefined_bytes(self):
        text=('struct item {unsigned char bytes[64];};static const struct item shared={{0}};'
              'int entry(void){return ((const volatile struct item *)&shared)->bytes[0];}'
              'extern typeof(shared) __ebpfos_native_import_shared __attribute__((alias("shared")));')
        def change(line):
            prefix,value=line.split('constant %struct.item ',1)
            _,suffix=value.rsplit(', align ',1)
            return prefix+'constant %struct.item { [64 x i8] undef }, align '+suffix
        q=self.prepare_padding_ir(text,change,private=True)
        self.assertNotEqual(q.returncode,0)
        self.assertIn(b'original initializer',q.stderr)

    def test_native_record_array_import_keeps_original_storage(self):
        source,_,_=self.record_fixture()
        source=source.replace('shared={2,10,{3,4},{5,6}}','shared[2]={{0},{2,10,{3,4},{5,6}}}').replace('shared.','shared[1].')
        self.check_record_storage(*self.record_fixture(source))

    def test_native_record_import_rejects_renamed_field(self):
        source,native,imports=self.record_fixture()
        q,_=self.extract(source.replace('int low;','int renamed;').replace('.low','.renamed'),native=native,imports=imports)
        self.assertNotEqual(q.returncode,0);self.assertIn(b'original source storage',q.stderr)

    def test_native_record_import_rejects_field_signedness(self):
        source,native,imports=self.record_fixture()
        q,_=self.extract(source.replace('unsigned int high','int high'),native=native,imports=imports)
        self.assertNotEqual(q.returncode,0);self.assertIn(b'original source storage',q.stderr)

    def test_native_record_import_rejects_member_reordering(self):
        source,native,imports=self.record_fixture()
        q,_=self.extract(source.replace('int low;unsigned int high;','unsigned int high;int low;'),native=native,imports=imports)
        self.assertNotEqual(q.returncode,0);self.assertIn(b'original source storage',q.stderr)

    def test_native_record_import_rejects_packed_layout_change(self):
        source,native,imports=self.record_fixture()
        q,_=self.extract(source.replace('struct record{','struct __attribute__((packed)) record{'),native=native,imports=imports)
        self.assertNotEqual(q.returncode,0);self.assertIn(b'original source storage',q.stderr)

    def test_native_record_import_rejects_nested_qualifier_change(self):
        source,native,imports=self.record_fixture()
        q,_=self.extract(source.replace('unsigned short bins','volatile unsigned short bins'),native=native,imports=imports)
        self.assertNotEqual(q.returncode,0);self.assertIn(b'original source storage',q.stderr)

    def pointer_fixture(self,source=None):
        return self.record_fixture(source or 'static int a=7,b=11;static int *shared=&a;void set_shared(void){shared=&b;}int entry(int x){*shared+=x;return *shared;}extern typeof(shared) __ebpfos_native_import_shared __attribute__((alias("shared")));')

    def test_native_pointer_import_keeps_original_cell_and_live_pointee(self):
        source,native,imports=self.pointer_fixture()
        q,ir=self.extract(source.replace('return *shared;','return *shared+1;'),native=native,imports=imports)
        self.assertEqual(q.returncode,0,q.stderr)
        self.assertIn('@__ebpfos_native_import_shared = external',ir)
        self.assertNotIn('@a =',ir);self.assertNotIn('@b =',ir)
        (self.root/'main.c').write_text('int entry(int),version_0(int);void set_shared(void);int main(void){if(version_0(2)!=10||entry(0)!=9)return 1;set_shared();return version_0(3)!=15||entry(0)!=14;}')
        q=self.run_command('clang-18',native,self.root/'final.ll',self.root/'main.c','-o',self.root/'check')
        self.assertEqual(q.returncode,0,q.stderr);self.assertEqual(self.run_command(self.root/'check').returncode,0)

    def test_native_record_pointer_array_keeps_original_cells(self):
        source,native,imports=self.pointer_fixture('struct cell{int value;};static struct cell a={7},b={11};struct record{struct cell *p[2];long count;};static struct record shared={{&a,&b},0};int read_shared(void){return shared.p[1]->value;}int entry(int x){shared.p[1]->value+=x;return shared.p[1]->value;}extern typeof(shared) __ebpfos_native_import_shared __attribute__((alias("shared")));')
        q,_=self.extract(source.replace('return shared.p[1]->value;}extern','return shared.p[1]->value+1;}extern'),native=native,imports=imports)
        self.assertEqual(q.returncode,0,q.stderr)
        (self.root/'main.c').write_text('int entry(int),version_0(int),read_shared(void);int main(void){return version_0(3)!=15||read_shared()!=14||entry(2)!=16;}')
        q=self.run_command('clang-18',native,self.root/'final.ll',self.root/'main.c','-o',self.root/'check')
        self.assertEqual(q.returncode,0,q.stderr);self.assertEqual(self.run_command(self.root/'check').returncode,0)

    def test_native_pointer_pointee_signedness_change_refuses(self):
        source,native,imports=self.pointer_fixture()
        q,_=self.extract(source.replace('static int a=','static unsigned int a=').replace('static int *shared','static unsigned int *shared'),native=native,imports=imports)
        self.assertNotEqual(q.returncode,0);self.assertIn(b'original source storage',q.stderr)

    def test_native_pointer_pointee_qualifier_change_refuses(self):
        source,native,imports=self.pointer_fixture()
        q,_=self.extract(source.replace('static int *shared','static volatile int *shared'),native=native,imports=imports)
        self.assertNotEqual(q.returncode,0);self.assertIn(b'original source storage',q.stderr)

    def test_native_pointer_record_layout_change_refuses(self):
        source,native,imports=self.pointer_fixture('struct cell{int low,high;};static struct cell a={7,11};static struct cell *shared=&a;int entry(void){return shared->low;}extern typeof(shared) __ebpfos_native_import_shared __attribute__((alias("shared")));')
        q,_=self.extract(source.replace('int low,high;','int high,low;'),native=native,imports=imports)
        self.assertNotEqual(q.returncode,0);self.assertIn(b'original source storage',q.stderr)

    def test_native_pointer_recursive_record_matches(self):
        source,native,imports=self.pointer_fixture('struct cell{int value;struct cell *next;};static struct cell a={7,0};static struct cell *shared=&a;int entry(void){return shared->value;}extern typeof(shared) __ebpfos_native_import_shared __attribute__((alias("shared")));')
        q,_=self.extract(source,native=native,imports=imports)
        self.assertEqual(q.returncode,0,q.stderr)
        q,_=self.extract(source.replace('int value;','unsigned int value;'),native=native,imports=imports)
        self.assertNotEqual(q.returncode,0);self.assertIn(b'original source storage',q.stderr)

    def test_native_pointer_callback_prototype_change_refuses(self):
        source,native,imports=self.pointer_fixture('static int callback(int x){return x+7;}static int (*shared)(int)=callback;int entry(void){return shared(1);}extern typeof(shared) __ebpfos_native_import_shared __attribute__((alias("shared")));')
        q,_=self.extract(source,native=native,imports=imports)
        self.assertEqual(q.returncode,0,q.stderr)
        q,_=self.extract(source.replace('callback(int x)','callback(long x)').replace('(*shared)(int)','(*shared)(long)'),native=native,imports=imports)
        self.assertNotEqual(q.returncode,0);self.assertIn(b'original source storage',q.stderr)

    def test_native_pointer_cell_cannot_be_integer(self):
        source,native,imports=self.pointer_fixture('static int *shared;int entry(void){return shared!=0;}extern typeof(shared) __ebpfos_native_import_shared __attribute__((alias("shared")));')
        q,_=self.extract(source.replace('int *shared','unsigned long shared'),native=native,imports=imports)
        self.assertNotEqual(q.returncode,0);self.assertIn(b'original source storage',q.stderr)

    def test_native_constant_pointer_still_requires_initializer_binding(self):
        source,native,imports=self.pointer_fixture('static int a=7,b=7;static int *const shared=&a;int entry(void){return *shared;}extern typeof(shared) __ebpfos_native_import_shared __attribute__((alias("shared")));')
        q,_=self.extract(source,native=native,imports=imports)
        self.assertEqual(q.returncode,0,q.stderr)
        q,_=self.extract(source.replace('shared=&a','shared=&b'),native=native,imports=imports)
        self.assertNotEqual(q.returncode,0);self.assertIn(b'original initializer',q.stderr)

    def test_native_record_import_keeps_union_field_contract(self):
        source,native,imports=self.record_fixture('struct record{union{int a,b;}value;};static struct record shared;int entry(void){return shared.value.a;}extern typeof(shared) __ebpfos_native_import_shared __attribute__((alias("shared")));')
        q,_=self.extract(source,native=native,imports=imports)
        self.assertEqual(q.returncode,0,q.stderr)
        q,_=self.extract(source.replace('int a,b','unsigned a,b'),native=native,imports=imports)
        self.assertNotEqual(q.returncode,0);self.assertIn(b'original source storage',q.stderr)

    def test_native_record_import_keeps_bitfield_contract(self):
        source,native,imports=self.record_fixture('struct record{unsigned a:3;};static struct record shared;int entry(void){return shared.a;}extern typeof(shared) __ebpfos_native_import_shared __attribute__((alias("shared")));')
        q,_=self.extract(source,native=native,imports=imports)
        self.assertEqual(q.returncode,0,q.stderr)
        q,_=self.extract(source.replace('a:3','a:4'),native=native,imports=imports)
        self.assertNotEqual(q.returncode,0);self.assertIn(b'original source storage',q.stderr)

    def private_aggregate_text(self):
        return ('struct item {int left,right;};union value {unsigned long word;struct item *pointer;};'
                'struct state {union value value;unsigned enabled:1,count:7;};'
                'static struct state shared={.value.word=7,.enabled=1,.count=5};'
                'void set_shared(unsigned long x){shared.value.word=x;shared.count=9;}'
                'unsigned long entry(void){return shared.value.word+shared.enabled+shared.count;}'
                'extern typeof(shared) __ebpfos_native_import_shared __attribute__((alias("shared")));')

    def test_private_aggregate_import_uses_original_live_state(self):
        source,native,imports=self.record_fixture(self.private_aggregate_text())
        q,ir=self.extract(source.replace('.value.word=7','.value.word=99'),native=native,imports=imports)
        self.assertEqual(q.returncode,0,q.stderr)
        self.assertIn('@__ebpfos_native_import_shared = external',ir)
        self.assertNotIn('@shared =',ir)
        (self.root/'main.c').write_text('unsigned long entry(void),version_0(void);void set_shared(unsigned long);int main(void){if(entry()!=13||version_0()!=13)return 1;set_shared(31);return entry()!=41||version_0()!=41;}')
        q=self.run_command('clang-18',native,self.root/'final.ll',self.root/'main.c','-o',self.root/'check')
        self.assertEqual(q.returncode,0,q.stderr)
        self.assertEqual(self.run_command(self.root/'check').returncode,0)

    def test_private_aggregate_import_checks_all_union_pointees(self):
        source,native,imports=self.record_fixture(self.private_aggregate_text())
        q,_=self.extract(source.replace('left,right','right,left'),native=native,imports=imports)
        self.assertNotEqual(q.returncode,0)
        self.assertIn(b'original source storage',q.stderr)

    def test_private_aggregate_import_refuses_a_weak_definition(self):
        text=self.private_aggregate_text().replace('static struct state shared=',
                                                 'struct state shared __attribute__((weak))=')
        source,native,imports=self.record_fixture(text)
        q,_=self.extract(source,native=native,imports=imports)
        self.assertNotEqual(q.returncode,0)
        self.assertIn(b'original source storage',q.stderr)

    def check_private_data_compilation_unit(self,text):
        text='#line 1 "shared-record.h"\n'+text
        source,native,imports=self.record_fixture(text)
        q=self.run_command('llvm-dis-18',native,'-o',self.root/'native.ll')
        self.assertEqual(q.returncode,0,q.stderr)
        # Preserve the first unit's definition and source declaration while
        # moving its linker names out of the way for a second header instance.
        ir=(self.root/'native.ll').read_text().replace('@__ebpfos_native_import_shared','@right_alias')
        ir=re.sub(r'@shared(?=[\s,)])','@right_storage',ir)
        (self.root/'right.ll').write_text(ir)
        other=text.replace('entry(void)','other_entry(void)').replace('set_shared(unsigned long','other_set(unsigned long')
        (self.root/'other.c').write_text(other)
        q=self.run_command('clang-18','-g','-O2','-emit-llvm','-c',self.root/'other.c','-o',self.root/'other.bc')
        self.assertEqual(q.returncode,0,q.stderr)
        q=self.run_command('llvm-link-18',self.root/'right.ll',self.root/'other.bc','-o',self.root/'wrong-unit.bc')
        self.assertEqual(q.returncode,0,q.stderr)
        q,_=self.extract(source,native=self.root/'wrong-unit.bc',imports=imports)
        evidence=os.environ.get('RT_NATIVE_AGGREGATE_UNIT_EVIDENCE')
        if evidence:
            destination=Path(evidence);destination.mkdir(parents=True,exist_ok=True)
            for path in self.root.iterdir():
                if path.is_file(): (destination/path.name).write_bytes(path.read_bytes())
            (destination/'verdict.json').write_text(json.dumps(dict(returncode=q.returncode,
                stdout=q.stdout.decode(errors='replace'),stderr=q.stderr.decode(errors='replace'))))
        self.assertNotEqual(q.returncode,0)
        self.assertIn(b'original source storage',q.stderr)

    def test_private_aggregate_import_requires_its_owning_compilation_unit(self):
        self.check_private_data_compilation_unit(self.private_aggregate_text())

    def test_private_scalar_import_requires_its_owning_compilation_unit(self):
        self.check_private_data_compilation_unit('static unsigned long shared=7;void set_shared(unsigned long x){shared=x;}unsigned long entry(void){return shared;}extern typeof(shared) __ebpfos_native_import_shared __attribute__((alias("shared")));')

    def test_private_aggregate_import_keeps_bit_positions_and_qualifiers(self):
        source,native,imports=self.record_fixture(self.private_aggregate_text())
        for changed in [source.replace('enabled:1,count:7','enabled:2,count:6'),
                        source.replace('unsigned enabled:1','signed enabled:1'),
                        source.replace('static struct state shared','static volatile struct state shared')]:
            with self.subTest(changed=changed):
                q,_=self.extract(changed,native=native,imports=imports)
                self.assertNotEqual(q.returncode,0)
                self.assertIn(b'original source storage',q.stderr)

    def test_private_readonly_union_import_keeps_values(self):
        text=('union value {unsigned long word;void *pointer;};'
              'static const union value shared={.word=7};'
              'unsigned long entry(void){return *(const volatile unsigned long *)&shared.word;}'
              'extern typeof(shared) __ebpfos_native_import_shared __attribute__((alias("shared")));')
        source,native,imports=self.record_fixture(text)
        q,_=self.extract(source,native=native,imports=imports)
        self.assertEqual(q.returncode,0,q.stderr)
        q,_=self.extract(source.replace('.word=7','.word=9'),native=native,imports=imports)
        self.assertNotEqual(q.returncode,0)
        self.assertIn(b'original initializer',q.stderr)

    def test_private_aggregate_import_keeps_lifetime_and_alignment(self):
        source,native,imports=self.record_fixture(self.private_aggregate_text())
        for changed in [source.replace('static struct state shared','static struct state __attribute__((section(".init.data"))) shared'),
                        source.replace('static struct state shared','static _Thread_local struct state shared').replace('extern typeof(shared)','extern _Thread_local typeof(shared)'),
                        source.replace('static struct state shared','static struct state __attribute__((aligned(64))) shared')]:
            with self.subTest(changed=changed):
                q,_=self.extract(changed,native=native,imports=imports)
                self.assertNotEqual(q.returncode,0)
                self.assertIn(b'original source storage',q.stderr)

    def test_native_import_without_exported_alias_refuses(self):
        source,native,imports=self.import_fixture(alias=False)
        q,_=self.extract(source,native=native,imports=imports)
        self.assertNotEqual(q.returncode,0)
        self.assertIn(b'native import needs',q.stderr)

    def test_native_import_alias_cannot_bind_another_function(self):
        source,native,imports=self.import_fixture(wrong=True)
        q,_=self.extract(source,native=native,imports=imports)
        self.assertNotEqual(q.returncode,0)
        self.assertIn(b'native import needs',q.stderr)

    def test_native_import_does_not_allow_private_data_copies(self):
        source,native,imports=self.import_fixture()
        q,_=self.extract(source.replace('helper(x)*3','helper(x)*3+shared'),native=native,imports=imports)
        self.assertNotEqual(q.returncode,0)
        self.assertIn(b'private mutable storage',q.stderr)

    def test_changed_function_cannot_be_imported(self):
        source,native,imports=self.import_fixture()
        q,_=self.extract(source,root='helper',native=native,imports=imports)
        self.assertNotEqual(q.returncode,0)
        self.assertIn(b'both changed and imported',q.stderr)

    def callback_image(self, source):
        (self.root/'image.c').write_text(source)
        native=self.root/'constant-image.bc'
        q=self.run_command('clang-18','-O2','-g','-emit-llvm','-c',self.root/'image.c','-o',native)
        self.assertEqual(q.returncode,0,q.stderr)
        return native

    def test_immutable_callback_keeps_abi_when_llvm_retains_exported_alias_name(self):
        source='#line 1 "callback.c"\nstruct ops{int(*method)(int*);};static int entry(int *p){return *p+7;}const struct ops methods={entry};'
        native=self.callback_image(source+'extern typeof(entry) public_entry __attribute__((alias("entry")));')
        q,ir=self.extract(source,native=native)
        self.assertEqual(q.returncode,0,q.stderr)
        self.assertEqual(json.loads((self.root/'prepare.json').read_text())['private_native_table_entries'],1)

    def test_immutable_callback_refuses_another_declarations_exported_alias(self):
        source='#line 1 "callback.c"\nstruct ops{int(*method)(int*);};static int entry(int *p){return *p+7;}const struct ops methods={entry};'
        native=self.callback_image(source.replace('entry','other')+'extern typeof(other) public_other __attribute__((alias("other")));')
        q,_=self.extract(source,native=native)
        self.assertNotEqual(q.returncode,0)

    def test_static_constant_callback_needs_no_argument_transport(self):
        source='struct ops{int(*method)(int*);};static int entry(int*unused){return 7;}struct ops methods={entry};'
        native=self.callback_image(source)
        q,ir=self.extract(source,native=native)
        self.assertEqual(q.returncode,0,q.stderr)
        self.assertEqual(json.loads((self.root/'prepare.json').read_text())['private_native_constant_entries'],1)
        (self.root/'main.c').write_text('int version_0(int*);int main(void){return version_0((void*)0)!=7;}')
        self.assertEqual(self.run_command('clang-18',self.root/'main.c',self.root/'final.ll','-o',self.root/'check').returncode,0)
        self.assertEqual(self.run_command(self.root/'check').returncode,0)

    def test_static_constant_callback_with_source_abi_can_change_its_result(self):
        source='struct ops{int(*method)(int*);};static int entry(int*unused){return 7;}struct ops methods={entry};'
        q,_=self.extract(source.replace('return 7;','return 8;'),native=self.callback_image(source))
        self.assertEqual(q.returncode,0,q.stderr)
        self.assertEqual(json.loads((self.root/'prepare.json').read_text())['private_native_source_abis'],1)
        (self.root/'main.c').write_text('int version_0(int*);int main(void){return version_0((void*)0)!=8;}')
        self.assertEqual(self.run_command('clang-18',self.root/'main.c',self.root/'final.ll','-o',self.root/'check').returncode,0)
        self.assertEqual(self.run_command(self.root/'check').returncode,0)

    def test_static_constant_callback_with_source_abi_can_read_arguments(self):
        source='struct ops{int(*method)(int*);};static int entry(int*unused){return 7;}struct ops methods={entry};'
        q,_=self.extract(source.replace('return 7;','return *unused;'),native=self.callback_image(source))
        self.assertEqual(q.returncode,0,q.stderr)
        self.assertEqual(json.loads((self.root/'prepare.json').read_text())['private_native_source_abis'],1)
        (self.root/'main.c').write_text('int version_0(int*);int main(void){int value=83;return version_0(&value)!=value;}')
        self.assertEqual(self.run_command('clang-18',self.root/'main.c',self.root/'final.ll','-o',self.root/'check').returncode,0)
        self.assertEqual(self.run_command(self.root/'check').returncode,0)

    def table_callback(self):
        source='struct ops{int(*method)(int*,int);};static int entry(int *a,int b){return *a*17+b;}const struct ops methods={entry};'
        return source,self.callback_image(source)

    def test_immutable_table_preserves_nonconstant_c_argument_transport(self):
        source,native=self.table_callback()
        q,ir=self.extract(source.replace('*a*17+b','*a*17+b+1'),native=native)
        self.assertEqual(q.returncode,0,q.stderr)
        self.assertEqual(json.loads((self.root/'prepare.json').read_text())['private_native_table_entries'],1)
        (self.root/'main.c').write_text('struct ops{int(*method)(int*,int);};extern const struct ops methods;int version_0(int*,int);int main(void){int x=2;return methods.method(&x,3)!=37||version_0(&x,3)!=38;}')
        q=self.run_command('clang-18',native,self.root/'final.ll',self.root/'main.c','-o',self.root/'check')
        self.assertEqual(q.returncode,0,q.stderr)
        self.assertEqual(self.run_command(self.root/'check').returncode,0)

    def test_immutable_table_keeps_abi_after_original_data_export(self):
        source='struct ops{int(*method)(int*,int);};static int entry(int *a,int b){return *a*17+b;}static const struct ops methods={entry};const struct ops *expose(void){return &methods;}'
        native=self.callback_image(source+'extern typeof(methods) __ebpfos_native_import_methods __attribute__((alias("methods")));')
        q,_=self.extract(source.replace('*a*17+b','*a*17+b+1'),native=native)
        self.assertEqual(q.returncode,0,q.stderr)
        self.assertEqual(json.loads((self.root/'prepare.json').read_text())['private_native_table_entries'],1)
        (self.root/'main.c').write_text('int version_0(int*,int);int main(void){int x=2;return version_0(&x,3)!=38;}')
        q=self.run_command('clang-18',native,self.root/'final.ll',self.root/'main.c','-o',self.root/'check')
        self.assertEqual(q.returncode,0,q.stderr)
        self.assertEqual(self.run_command(self.root/'check').returncode,0)

    def test_source_abi_does_not_depend_on_a_table_export(self):
        source='struct ops{int(*method)(int*,int);};static int entry(int *a,int b){return *a*17+b;}static const struct ops methods={entry};const struct ops *expose(void){return &methods;}'
        wrong=source.replace('methods','different')+'extern typeof(different) __ebpfos_native_import_methods __attribute__((alias("different")));'
        q,_=self.extract(source,native=self.callback_image(wrong))
        self.assertEqual(q.returncode,0,q.stderr)
        report=json.loads((self.root/'prepare.json').read_text())
        self.assertEqual(report['private_native_source_abis'],1)
        self.assertEqual(report['private_native_table_entries'],0)

    def test_table_callback_without_native_image_is_refused(self):
        source,_=self.table_callback()
        q,_=self.extract(source)
        self.assertNotEqual(q.returncode,0)

    def test_mutable_table_keeps_the_actual_source_abi(self):
        source,_=self.table_callback();source=source.replace('const struct ops methods','struct ops methods')
        q,_=self.extract(source,native=self.callback_image(source))
        self.assertEqual(q.returncode,0,q.stderr)
        self.assertEqual(json.loads((self.root/'prepare.json').read_text())['private_native_source_abis'],1)

    def test_changed_table_field_keeps_the_actual_source_abi(self):
        source,native=self.table_callback()
        q,_=self.extract(source.replace('methods={entry}','different={entry}'),native=native)
        self.assertEqual(q.returncode,0,q.stderr)
        self.assertEqual(json.loads((self.root/'prepare.json').read_text())['private_native_source_abis'],1)

    def test_table_callback_fastcc_is_not_called_as_c(self):
        source,native=self.table_callback()
        text=self.run_command('llvm-dis-18',native,'-o','-').stdout.decode()
        (self.root/'wrong.ll').write_text(text.replace('define internal ', 'define internal fastcc ',1))
        q,_=self.extract(source,native=self.root/'wrong.ll')
        self.assertNotEqual(q.returncode,0)

    def test_table_callback_argument_order_requires_native_debug_bindings(self):
        source='struct ops{int(*method)(int,int);};static int entry(int a,int b){return a*17+b;}const struct ops methods={entry};'
        native=self.callback_image(source)
        text=self.run_command('llvm-dis-18',native,'-o','-').stdout.decode()
        wrong=text.replace('metadata i32 %0,','metadata i32 %swap,').replace('metadata i32 %1,','metadata i32 %0,').replace('metadata i32 %swap,','metadata i32 %1,')
        self.assertNotEqual(wrong,text)
        (self.root/'wrong.ll').write_text(wrong)
        q,_=self.extract(source,native=self.root/'wrong.ll')
        self.assertNotEqual(q.returncode,0)

    def test_table_callback_return_extension_must_match(self):
        source='struct ops{signed char(*method)(signed char);};static signed char entry(signed char x){return x+1;}const struct ops methods={entry};'
        native=self.callback_image(source)
        q,_=self.extract(source.replace('signed char','unsigned char'),native=native)
        self.assertNotEqual(q.returncode,0)

    def test_static_parameters_follow_the_prepared_native_source_abi(self):
        source='static __attribute__((used,noinline)) int entry(int a,int b){return a*17+b;}'
        native=self.native_reference(source)
        q,ir=self.extract(source.replace('a*17+b','a*17+b+1'),native=native)
        self.assertEqual(q.returncode,0,q.stderr)
        self.assertNotIn('define internal',ir)
        self.assertEqual(json.loads((self.root/'prepare.json').read_text())['private_native_source_abis'],1)
        (self.root/'main.c').write_text('int version_0(int,int); int main(void){return version_0(2,3)!=38;}')
        q=self.run_command('clang-18',self.root/'main.c',self.root/'final.ll','-o',self.root/'check')
        self.assertEqual(q.returncode,0,q.stderr)
        self.assertEqual(self.run_command(self.root/'check').returncode,0)

    def test_unused_callback_parameter_keeps_its_original_register(self):
        source='static int entry(int *value,void *unused){return *value;} int (*volatile callback)(int *,void *)=entry;'
        native=self.native_reference(source)
        q,ir=self.extract(source.replace('return *value;','return *value+1;'),native=native)
        self.assertEqual(q.returncode,0,q.stderr)
        self.assertEqual(json.loads((self.root/'prepare.json').read_text())['private_native_source_abis'],1)
        (self.root/'main.c').write_text('int version_0(int *,void *);extern int(*volatile callback)(int *,void *);int main(void){int x=41;return callback(&x,(void *)1)!=41||version_0(&x,(void *)1)!=42;}')
        q=self.run_command('clang-18',native,self.root/'final.ll',self.root/'main.c','-o',self.root/'check')
        self.assertEqual(q.returncode,0,q.stderr)
        self.assertEqual(self.run_command(self.root/'check').returncode,0)

    def test_static_native_abi_does_not_require_entry_padding(self):
        source='static __attribute__((used,noinline)) int entry(int a,int b){return a*17+b;}'
        self.native_reference(source)
        q,_=self.extract(source,native=self.root/'original.bc')
        self.assertEqual(q.returncode,0,q.stderr)

    def test_static_native_formal_bindings_can_follow_stack_allocations(self):
        source='static __attribute__((used,noinline)) int entry(int a,int b){volatile int slot[2];slot[0]=a;slot[1]=b;return slot[0]*17+slot[1];}'
        native=self.native_reference(source)
        q,_=self.extract(source,native=native)
        self.assertEqual(q.returncode,0,q.stderr)
        self.assertEqual(json.loads((self.root/'prepare.json').read_text())['private_native_source_abis'],1)

    def test_static_native_fastcc_is_not_called_as_c(self):
        source='static __attribute__((used,noinline)) int entry(int a,int b){return a*17+b;}'
        native=self.native_reference(source)
        q=self.run_command('llvm-dis-18',native,'-o','-');self.assertEqual(q.returncode,0,q.stderr)
        (self.root/'wrong.ll').write_bytes(q.stdout.replace(b'define internal ',b'define internal fastcc ',1))
        q,_=self.extract(source,native=self.root/'wrong.ll')
        self.assertNotEqual(q.returncode,0)
        self.assertIn(b'external, fixed C ABI',q.stderr)

    def test_static_native_source_argument_order_must_be_retained(self):
        source='static __attribute__((used,noinline)) int entry(int a,int b){return a*17+b;}'
        native=self.native_reference(source)
        q=self.run_command('llvm-dis-18',native,'-o','-');self.assertEqual(q.returncode,0,q.stderr)
        text=q.stdout.decode().replace('metadata i32 %0,','metadata i32 %swap,').replace('metadata i32 %1,','metadata i32 %0,').replace('metadata i32 %swap,','metadata i32 %1,')
        self.assertNotEqual(text,q.stdout.decode())
        (self.root/'wrong.ll').write_text(text)
        q,_=self.extract(source,native=self.root/'wrong.ll')
        self.assertNotEqual(q.returncode,0)
        self.assertIn(b'external, fixed C ABI',q.stderr)

    def test_static_native_return_extension_must_match(self):
        source='static __attribute__((used,noinline)) signed char entry(signed char a){return a;}'
        native=self.native_reference(source)
        q,_=self.extract(source.replace('signed char entry','unsigned char entry'),native=native)
        self.assertNotEqual(q.returncode,0)
        self.assertIn(b'external, fixed C ABI',q.stderr)

    def test_static_native_pointer_is_not_a_by_value_argument(self):
        source='static __attribute__((used,noinline)) int entry(void *a,int b){return *(int *)a+b;}'
        native=self.native_reference(source)
        q,_=self.extract('struct big {long v[4];}; static __attribute__((used,noinline)) int entry(struct big a,int b){return a.v[0]+b;}',native=native)
        self.assertNotEqual(q.returncode,0)
        self.assertIn(b'external, fixed C ABI',q.stderr)

    def test_existing_storage_and_callee_are_imports(self):
        q, ir = self.extract('int shared=7; __attribute__((noinline)) int helper(int x){return x+1;} int entry(int x){return helper(x)+shared;}')
        self.assertEqual(q.returncode, 0, q.stderr)
        self.assertIn('@shared = external', ir)
        self.assertIn('declare', ir)
        self.assertIn('@helper(', ir)
        self.assertNotIn('define dso_local i32 @helper', ir)
        self.assertIn('@version_0(', ir)

    def test_multi_unit_calls_follow_the_selected_generation(self):
        # The header edit reaches two separately compiled translation units.
        # Different target defines and private constants stay in their units;
        # a call to another selected root must not reach the old image body.
        (self.root/'changed.h').write_text('static inline int local(int x){return x+3;}\n')
        sources = [
            '#include "changed.h"\nextern int helper(int); extern int unchanged(int); extern int shared; int entry(int x){return local(x)+helper(x)+unchanged(x)+shared;}\n',
            '#include "changed.h"\nint helper(int x){return local(x)*FACTOR;}\n']
        (self.root/'roots').write_text('entry\nhelper\n')
        receipts, objects = [], []
        for part, source in enumerate(sources):
            base = self.root/str(part)
            base.with_suffix('.c').write_text(source)
            q = self.run_command('clang-18', '-O2', '-g', '-DFACTOR='+str(part+1), '-emit-llvm', '-Xclang', '-disable-llvm-passes', '-c', base.with_suffix('.c'), '-o', base.with_suffix('.bc'))
            self.assertEqual(q.returncode, 0, q.stderr)
            q = self.run_command(self.tool, 'prepare-part', base.with_suffix('.bc'), self.root/'roots', 'version', base.with_suffix('.prepared.bc'), base.with_suffix('.prepare.json'))
            self.assertEqual(q.returncode, 0, q.stderr)
            q = self.run_command('opt-18', '-passes=default<O2>', base.with_suffix('.prepared.bc'), '-o', base.with_suffix('.optimized.bc'))
            self.assertEqual(q.returncode, 0, q.stderr)
            q = self.run_command(self.tool, 'extract-part', base.with_suffix('.optimized.bc'), self.root/'roots', 'version', base.with_suffix('.extracted.bc'), base.with_suffix('.json'))
            self.assertEqual(q.returncode, 0, q.stderr)
            receipts.append(json.loads(base.with_suffix('.json').read_text()))
            q = self.run_command('opt-18', '-passes=globaldce,strip-dead-prototypes', base.with_suffix('.extracted.bc'), '-o', base.with_suffix('.final.bc'))
            self.assertEqual(q.returncode, 0, q.stderr)
            q = self.run_command('clang-18', '-c', base.with_suffix('.final.bc'), '-o', base.with_suffix('.o'))
            self.assertEqual(q.returncode, 0, q.stderr)
            objects.append(base.with_suffix('.o'))
        entries = complete_entries(receipts, ['entry','helper'])
        self.assertEqual([r['target'] for r in entries], ['version_0','version_1'])
        with self.assertRaisesRegex(ValueError, 'incomplete native generation'):
            complete_entries(receipts[:1], ['entry','helper'])
        with self.assertRaisesRegex(ValueError, 'duplicate source definition'):
            complete_entries(receipts+receipts, ['entry','helper'])
        (self.root/'main.c').write_text('int shared=5; int unchanged(int x){return x+15;} int helper(int x){return 1000;} int version_0(int); int version_1(int); int main(void){return version_0(2)!=37 || version_1(2)!=10;}\n')
        q = self.run_command('clang-18', self.root/'main.c', *objects, '-o', self.root/'check')
        self.assertEqual(q.returncode, 0, q.stderr)
        self.assertEqual(self.run_command(self.root/'check').returncode, 0)

    def test_private_mutable_storage_refused(self):
        q, _ = self.extract('static volatile int shared=7; int entry(int x){return x+shared;}')
        self.assertNotEqual(q.returncode, 0)
        self.assertIn(b'private mutable storage', q.stderr)

    def test_private_entry_refused(self):
        q, _ = self.extract('static __attribute__((used)) int entry(int x){return x+1;}')
        self.assertNotEqual(q.returncode, 0)
        self.assertIn(b'external, fixed C ABI', q.stderr)

    def test_private_no_argument_entry_keeps_the_source_return_type(self):
        q, ir = self.extract('enum kind { FIRST=32, SECOND=64 }; static __attribute__((used)) enum kind entry(void){return SECOND+1;}')
        self.assertEqual(q.returncode, 0, q.stderr)
        self.assertRegex(ir, r'define dso_local (?:noundef )?i32 @version_0\(\)')
        self.assertNotIn('define internal', ir)
        self.assertIn('ret i32 65', ir)

    def test_private_pointer_result_still_refuses(self):
        q, _ = self.extract('static __attribute__((used)) const char *entry(void){return "kept";}')
        self.assertNotEqual(q.returncode, 0)
        self.assertIn(b'external, fixed C ABI', q.stderr)

    def test_private_wide_result_still_refuses(self):
        q, _ = self.extract('static __attribute__((used)) __int128 entry(void){return 17;}')
        self.assertNotEqual(q.returncode, 0)
        self.assertIn(b'external, fixed C ABI', q.stderr)

    def test_unused_source_parameter_does_not_become_a_no_argument_entry(self):
        q, _ = self.extract('static __attribute__((used)) int entry(int unused){return 17;}')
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

    def test_unreferenced_static_call_text_is_not_repeated(self):
        q, ir = self.extract(r'asm(".pushsection .static_call.text,\"ax\"; hidden: ret; .popsection"); int entry(int x){return x+1;}')
        self.assertEqual(q.returncode, 0, q.stderr)
        self.assertNotIn('module asm', ir)

    def test_referenced_static_call_text_still_refuses(self):
        q, _ = self.extract(r'asm(".pushsection .static_call.text,\"ax\"; hidden: ret; .popsection"); extern int hidden(int); int entry(int x){return hidden(x);}')
        self.assertNotEqual(q.returncode, 0)
        self.assertIn(b'static-call trampoline', q.stderr)

    def test_body_asm_does_not_hide_a_static_call_reference(self):
        q, _ = self.extract(r'asm(".pushsection .static_call.text,\"ax\"; hidden: ret; .popsection"); int entry(int x){asm volatile("call hidden");return x;}')
        self.assertNotEqual(q.returncode, 0)
        self.assertIn(b'needs retained code/storage', q.stderr)

    def tracepoint_fixture(self,body):
        return r'int point __attribute__((section("__tracepoints")))=9; asm(".pushsection __tracepoints_ptrs,\"a\"; .long point - .; .popsection"); '+body

    def test_unreferenced_tracepoint_registration_is_not_repeated(self):
        q,ir=self.extract(self.tracepoint_fixture('int entry(int x){return x+1;}'))
        self.assertEqual(q.returncode,0,q.stderr);self.assertNotIn('@point',ir);self.assertNotIn('module asm',ir)
        self.assertEqual(json.loads((self.root/'extract.json').read_text())['source_translation_unit_tracepoint_records'],1)

    def test_tracepoint_registration_used_by_selected_body_refuses(self):
        q,_=self.extract(self.tracepoint_fixture('int entry(int x){return x+point;}'))
        self.assertNotEqual(q.returncode,0);self.assertIn(b'retained code/storage',q.stderr)

    def test_tracepoint_collection_boundary_cannot_be_dropped(self):
        q,_=self.extract(self.tracepoint_fixture('extern int __start___tracepoints_ptrs[]; int entry(int x){return x+__start___tracepoints_ptrs[0];}'))
        self.assertNotEqual(q.returncode,0);self.assertIn(b'retained code/storage',q.stderr)

    def test_tracepoint_body_assembly_cannot_be_dropped(self):
        q,_=self.extract(self.tracepoint_fixture('int entry(int x){asm volatile("nop");return x;}'))
        self.assertNotEqual(q.returncode,0);self.assertIn(b'retained code/storage',q.stderr)

    def test_malformed_tracepoint_record_refuses(self):
        q,_=self.extract(self.tracepoint_fixture('int entry(int x){return x+1;}').replace('point - .','point - . + 1'))
        self.assertNotEqual(q.returncode,0);self.assertIn(b'retained code/storage',q.stderr)

    def test_empty_compiler_barrier_cannot_reference_static_call_text(self):
        q, ir = self.extract(r'asm(".pushsection .static_call.text,\"ax\"; hidden: ret; .popsection"); int entry(int x){asm volatile("":::"memory");return x;}')
        self.assertEqual(q.returncode,0,q.stderr)
        self.assertNotIn('module asm',ir)
        self.assertIn('asm sideeffect ""',ir)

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

    def test_additional_exports_omit_only_identical_kbuild_records(self):
        existing=self.root/'Module.symvers';requested=self.root/'requested';out=self.root/'additional'
        existing.write_text('0x00 same vmlinux EXPORT_SYMBOL_GPL\n0x01 mismatch vmlinux EXPORT_SYMBOL_GPL NS\n')
        requested.write_text('0x00\tsame\tvmlinux\tEXPORT_SYMBOL_GPL\t\n0x02 mismatch vmlinux EXPORT_SYMBOL_GPL NS\n0x00 fresh provider EXPORT_SYMBOL_GPL\n')
        additional_symbols(requested,existing,out)
        self.assertEqual(out.read_text(),'0x02 mismatch vmlinux EXPORT_SYMBOL_GPL NS\n0x00 fresh provider EXPORT_SYMBOL_GPL\n')
        existing.unlink();additional_symbols(requested,existing,out)
        self.assertEqual(out.read_text(),requested.read_text())

    def test_blank_additional_export_file_has_no_records(self):
        requested=self.root/'requested';existing=self.root/'Module.symvers';out=self.root/'additional'
        requested.write_text('\n  \n');existing.write_text('0x00 same vmlinux EXPORT_SYMBOL_GPL\n')
        additional_symbols(requested,existing,out)
        self.assertEqual(out.read_bytes(),b'')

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

    def test_single_object_lto_module_keeps_link_and_defers_objtool(self):
        recipe = self.root/'cmd'
        recipe.write_text('savedcmd_x.o := clang-18 -flto -c -o x.o /source/x.c ; '
                          'ld.lld-18 -m elf_x86_64 -mllvm -import-instr-limit=5 -r -o .tmp_x.o x.o ; '
                          'mv .tmp_x.o x.o ; ./objtool --orc --ibt --link --module x.o\n')
        obj = self.root/'version.o'
        self.assertEqual(native_link_commands(recipe, obj), [
            ['ld.lld-18', '-m', 'elf_x86_64', '-mllvm', '-import-instr-limit=5', '-r',
             '-o', str(self.root/'.tmp_version.o'), str(obj)],
            ['mv', str(self.root/'.tmp_version.o'), str(obj)]])
        self.assertIsNone(objtool_command(recipe, obj, self.root))
        # An unrelated post-compile command cannot silently disappear.
        recipe.write_text(recipe.read_text().replace('mv .tmp_x.o x.o', 'other .tmp_x.o x.o'))
        with self.assertRaisesRegex(ValueError, 'saved objtool'):
            objtool_command(recipe, obj, self.root)
        recipe.write_text('savedcmd_x.o := clang-18 -c -o x.o /source/x.c ; '
                          './objtool --orc --ibt --link --module x.o\n')
        self.assertIsNone(objtool_command(recipe, obj, self.root))
