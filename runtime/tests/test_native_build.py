"""Real Clang/LLVM controls for native source entry extraction (host diagnostics)."""
import json
import re
import subprocess
import tempfile
import unittest
from pathlib import Path
from runtime.native.native_build import complete_entries
from tests.toolchain import build


class NativeSource(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)
        self.tool = build('component_link/native_version.cpp')


    def extract(self, source, root='entry', native=None, imports=None, partial=False):
        (self.root/'input.c').write_text(source)
        (self.root/'roots').write_text(root+'\n')
        q = subprocess.run(list(map(str, ('clang-18', '-O2', '-g', '-emit-llvm', '-Xclang', '-disable-llvm-passes', '-c', self.root / 'input.c', '-o', self.root / 'source.bc'))), capture_output=True)
        self.assertEqual(q.returncode, 0, q.stderr)
        q = subprocess.run(list(map(str, (self.tool, 'prepare-part' if partial else 'prepare', self.root / 'source.bc', self.root / 'roots', 'version', self.root / 'prepared.bc', self.root / 'prepare.json', *([native] if native else []), *([imports] if imports else [])))), capture_output=True)
        if q.returncode:
            return q, ''
        q = subprocess.run(list(map(str, ('opt-18', '-passes=default<O2>', self.root / 'prepared.bc', '-o', self.root / 'optimized.bc'))), capture_output=True)
        self.assertEqual(q.returncode, 0, q.stderr)
        q = subprocess.run(list(map(str, (self.tool, 'extract-part' if partial else 'extract', self.root / 'optimized.bc', self.root / 'roots', 'version', self.root / 'extracted.bc', self.root / 'extract.json'))), capture_output=True)
        if q.returncode:
            return q, ''
        q = subprocess.run(list(map(str, ('opt-18', '-passes=globaldce,strip-dead-prototypes', '-S', self.root / 'extracted.bc', '-o', self.root / 'final.ll'))), capture_output=True)
        self.assertEqual(q.returncode, 0, q.stderr)
        return q, (self.root/'final.ll').read_text()

    def native_reference(self, source, roots='entry'):
        reserver=build('native_set/reserve_entry_slots.cpp')
        (self.root/'original.c').write_text(source)
        (self.root/'roots').write_text(roots+'\n')
        q=subprocess.run(list(map(str, ('clang-18', '-O2', '-g', '-emit-llvm', '-c', self.root / 'original.c', '-o', self.root / 'original.bc'))), capture_output=True)
        self.assertEqual(q.returncode,0,q.stderr)
        q=subprocess.run(list(map(str, (reserver, self.root / 'original.bc', self.root / 'roots', self.root / 'native.bc'))), capture_output=True)
        self.assertEqual(q.returncode,0,q.stderr)
        return self.root/'native.bc'

    def public_data_fixture(self, original, changed=None):
        native=self.native_reference(original)
        imports=self.root/'public-imports.json'
        imports.write_text(json.dumps(dict(imports=[dict(variable='shared',alias='shared')])))
        return self.extract(changed or original,native=native,imports=imports)





    def test_public_mutable_initializer_does_not_replace_live_state(self):
        text='volatile int shared=7;int entry(void){return shared;}'
        q,ir=self.public_data_fixture(text,text.replace('shared=7','shared=19'))
        self.assertEqual(q.returncode,0,q.stderr)
        self.assertRegex(ir,r'@shared = external')
        (self.root/'main.c').write_text('extern volatile int shared;int version_0(void);int main(void){if(version_0()!=7)return 1;shared=31;return version_0()!=31;}')
        q=subprocess.run(list(map(str, ('clang-18', self.root / 'native.bc', self.root / 'final.ll', self.root / 'main.c', '-o', self.root / 'check'))), capture_output=True)
        self.assertEqual(q.returncode,0,q.stderr)
        self.assertEqual(subprocess.run(list(map(str, (self.root / 'check',))), capture_output=True).returncode,0)
        # Source preservation emits the actual module even when requested
        # names repeat, are absent, or identify no callable entry.
        reserver=build('native_set/reserve_entry_slots.cpp')
        for label,names in [('empty',''),('repeated','entry\nentry\n'),('missing','unavailable\n')]:
            request=self.root/(label+'-names');request.write_text(names)
            for mode in ['--prepare-source','native']:
                output=self.root/(label+'-'+mode.replace('--','')+'.bc')
                args=[reserver,self.root/'original.bc',request,output]
                if mode!='native':args.insert(1,mode)
                result=subprocess.run(list(map(str,args)),capture_output=True)
                self.assertEqual(result.returncode,0,result.stderr)
                report=json.loads(result.stdout)
                subprocess.run(['opt-18','-passes=verify',output,'-disable-output'],check=True)
                if label=='empty':self.assertEqual(report.get('pinned',report.get('prepared')),0)
                if label=='missing':
                    records=report.get('source_entries',report.get('functions'))
                    self.assertIn('absent',records[0]['status'])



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




    def prepare_padding_ir(self,text,edit,private=False):
        native=self.native_reference(text)
        source=self.root/'input.c';source.write_text(text)
        q=subprocess.run(list(map(str, ('clang-18', '-O2', '-g', '-Xclang', '-disable-llvm-passes', '-S', '-emit-llvm', '-c', source, '-o', self.root / 'source.ll'))), capture_output=True)
        self.assertEqual(q.returncode,0,q.stderr)
        q=subprocess.run(list(map(str, ('llvm-dis-18', native, '-o', self.root / 'native.ll'))), capture_output=True)
        self.assertEqual(q.returncode,0,q.stderr)
        for name in ['source','native']:
            p=self.root/(name+'.ll');ir=p.read_text();line=next(l for l in ir.splitlines()if l.startswith(('@shared =','@__ebpfos_native_import_shared =')) and ' alias ' not in l)
            changed=edit(line)
            self.assertNotEqual(changed,line)
            p.write_text(ir.replace(line,changed))
        request=dict(variable='shared',alias='__ebpfos_native_import_shared',owner='entry') if private else dict(variable='shared',alias='shared')
        imports=self.root/'imports.json';imports.write_text(json.dumps(dict(imports=[request])))
        return subprocess.run(list(map(str, (self.tool, 'prepare', self.root / 'source.ll', self.root / 'roots', 'version', self.root / 'prepared.bc', self.root / 'prepare.json', self.root / 'native.ll', imports))), capture_output=True)










    def public_address_text(self):
        return ('volatile int target=7;volatile int other=7;'
                'volatile int *const shared=&target;'
                'int entry(void){return **(volatile int *volatile const *)&shared;}void set_target(int x){target=x;}')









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







    def offset_text(self):
        return ('static volatile int cells[3]={7,9,11};static volatile int other[3]={7,9,11};'
                'volatile int *const shared=cells+1;'
                'volatile int *entry(void){return *(volatile int *volatile const *)&shared;}'
                'void set_target(int x){cells[1]=x;}')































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
        q=subprocess.run(list(map(str, ('clang-18', native, self.root / 'final.ll', self.root / 'main.c', '-o', self.root / 'check'))), capture_output=True)
        self.assertEqual(q.returncode,0,q.stderr)
        self.assertEqual(subprocess.run(list(map(str, (self.root / 'check',))), capture_output=True).returncode,0)

    def exported_import_fixture(self, declaration='int x'):
        source='static volatile int shared=7;void set_shared(int x){shared=x;}static __attribute__((noinline)) int helper('+declaration+'){return shared+x;}int entry(int x){return helper(x)*3;}extern typeof(helper) __ebpfos_native_import_helper __attribute__((alias("helper")));'
        native=self.callback_image(source)
        imports=self.root/'imports.json';imports.write_text(json.dumps(dict(imports=[dict(function='helper',alias='__ebpfos_native_import_helper')])))
        return source,native,imports





    def data_fixture(self):
        source='static int shared=7; void set_shared(int x){shared=x;} int read_shared(void){return shared;} int entry(int x){shared+=x;return shared;} extern typeof(shared) __ebpfos_native_import_shared __attribute__((alias("shared")));'
        native=self.native_reference(source)
        imports=self.root/'imports.json';imports.write_text(json.dumps(dict(imports=[dict(variable='shared',alias='__ebpfos_native_import_shared',owner='entry')])))
        return source,native,imports




    def boolean_fixture(self, declaration='static _Bool shared'):
        source=declaration+'; void set_shared(int x){shared=x;} int read_shared(void){return shared;} int entry(void){shared=!shared;return shared;} extern typeof(shared) __ebpfos_native_import_shared __attribute__((alias("shared")));'
        native=self.native_reference(source)
        imports=self.root/'imports.json';imports.write_text(json.dumps(dict(imports=[dict(variable='shared',alias='__ebpfos_native_import_shared',owner='entry')])))
        return source,native,imports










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







    def enum_fixture(self):
        source='enum mode { OFF=-1, HOLD=0, ON=1, ALSO_ON=1 }; static enum mode shared=HOLD; void set_shared(int x){shared=x;} int read_shared(void){return shared;} int entry(int x){shared=x;return shared+7;} extern typeof(shared) __ebpfos_native_import_shared __attribute__((alias("shared")));'
        native=self.native_reference(source)
        imports=self.root/'imports.json';imports.write_text(json.dumps(dict(imports=[dict(variable='shared',alias='__ebpfos_native_import_shared',owner='entry')])))
        return source,native,imports





















    def record_fixture(self,source=None):
        source=source or 'struct inner{int low;unsigned int high;};struct record{int count;long total;struct inner limits;unsigned short bins[2];};static struct record shared={2,10,{3,4},{5,6}};void set_shared(long x){shared.total=x;}long read_shared(void){return shared.total;}long entry(int x){shared.count+=x;shared.total+=shared.count;shared.bins[1]+=x;return shared.total+shared.limits.low+shared.bins[1];}extern typeof(shared) __ebpfos_native_import_shared __attribute__((alias("shared")));'
        native=self.native_reference(source)
        imports=self.root/'imports.json';imports.write_text(json.dumps(dict(imports=[dict(variable='shared',alias='__ebpfos_native_import_shared',owner='entry')])))
        return source,native,imports

    def check_record_storage(self,source,native,imports):
        q,ir=self.extract(source.replace('shared.bins[1];','shared.bins[1]+1;').replace('shared[1].bins[1];','shared[1].bins[1]+1;'),native=native,imports=imports)
        self.assertEqual(q.returncode,0,q.stderr);self.assertIn('@__ebpfos_native_import_shared = external',ir);self.assertNotIn('@shared =',ir)
        (self.root/'main.c').write_text('long entry(int),version_0(int),read_shared(void);void set_shared(long);int main(void){if(version_0(1)!=24||read_shared()!=13)return 1;set_shared(100);return entry(2)!=117||version_0(0)!=123||read_shared()!=110;}')
        q=subprocess.run(list(map(str, ('clang-18', native, self.root / 'final.ll', self.root / 'main.c', '-o', self.root / 'check'))), capture_output=True);self.assertEqual(q.returncode,0,q.stderr)
        self.assertEqual(subprocess.run(list(map(str, (self.root / 'check',))), capture_output=True).returncode,0)


    def padded_private_record(self):
        return ('struct __attribute__((aligned(64))) record {int count;};'
                'static struct record shared={7};void set_shared(int x){shared.count=x;}'
                'int entry(int x){return shared.count+=x;}'
                'extern typeof(shared) __ebpfos_native_import_shared __attribute__((alias("shared")));')





    def private_callback_fixture(self,changed=None):
        text=('static volatile int value=7;'
              'static __attribute__((noinline)) int callback(int x){return value+x;}'
              'struct __attribute__((aligned(64))) ops {int(*run)(int);void *next;int count;};'
              'static const struct ops shared={callback,0,3};'
              'void set_value(int x){value=x;}int entry(int x){return shared.run(x)+shared.count;}'
              'unsigned long original_address(void){return (unsigned long)&shared;}'
              'extern typeof(shared) __ebpfos_native_import_shared __attribute__((alias("shared")));')
        return self.record_fixture(changed or text)














    def pointer_fixture(self,source=None):
        return self.record_fixture(source or 'static int a=7,b=11;static int *shared=&a;void set_shared(void){shared=&b;}int entry(int x){*shared+=x;return *shared;}extern typeof(shared) __ebpfos_native_import_shared __attribute__((alias("shared")));')












    def private_aggregate_text(self):
        return ('struct item {int left,right;};union value {unsigned long word;struct item *pointer;};'
                'struct state {union value value;unsigned enabled:1,count:7;};'
                'static struct state shared={.value.word=7,.enabled=1,.count=5};'
                'void set_shared(unsigned long x){shared.value.word=x;shared.count=9;}'
                'unsigned long entry(void){return shared.value.word+shared.enabled+shared.count;}'
                'extern typeof(shared) __ebpfos_native_import_shared __attribute__((alias("shared")));')




    def check_private_data_compilation_unit(self,text, *, evidence=None):
        text='#line 1 "shared-record.h"\n'+text
        source,native,imports=self.record_fixture(text)
        q=subprocess.run(list(map(str, ('llvm-dis-18', native, '-o', self.root / 'native.ll'))), capture_output=True)
        self.assertEqual(q.returncode,0,q.stderr)
        # Preserve the first unit's definition and source declaration while
        # moving its linker names out of the way for a second header instance.
        ir=(self.root/'native.ll').read_text().replace('@__ebpfos_native_import_shared','@right_alias')
        ir=re.sub(r'@shared(?=[\s,)])','@right_storage',ir)
        (self.root/'right.ll').write_text(ir)
        other=text.replace('entry(void)','other_entry(void)').replace('set_shared(unsigned long','other_set(unsigned long')
        (self.root/'other.c').write_text(other)
        q=subprocess.run(list(map(str, ('clang-18', '-g', '-O2', '-emit-llvm', '-c', self.root / 'other.c', '-o', self.root / 'other.bc'))), capture_output=True)
        self.assertEqual(q.returncode,0,q.stderr)
        q=subprocess.run(list(map(str, ('llvm-link-18', self.root / 'right.ll', self.root / 'other.bc', '-o', self.root / 'wrong-unit.bc'))), capture_output=True)
        self.assertEqual(q.returncode,0,q.stderr)
        q,_=self.extract(source,native=self.root/'wrong-unit.bc',imports=imports)
        if evidence:
            destination=Path(evidence);destination.mkdir(parents=True,exist_ok=True)
            for path in self.root.iterdir():
                if path.is_file(): (destination/path.name).write_bytes(path.read_bytes())
            (destination/'verdict.json').write_text(json.dumps(dict(returncode=q.returncode,
                stdout=q.stdout.decode(errors='replace'),stderr=q.stderr.decode(errors='replace'))))
        self.assertNotEqual(q.returncode,0)
        self.assertIn(b'original source storage',q.stderr)










    def callback_image(self, source):
        (self.root/'image.c').write_text(source)
        native=self.root/'constant-image.bc'
        q=subprocess.run(list(map(str, ('clang-18', '-O2', '-g', '-emit-llvm', '-c', self.root / 'image.c', '-o', native))), capture_output=True)
        self.assertEqual(q.returncode,0,q.stderr)
        return native






    def table_callback(self):
        source='struct ops{int(*method)(int*,int);};static int entry(int *a,int b){return *a*17+b;}const struct ops methods={entry};'
        return source,self.callback_image(source)

    def test_immutable_table_preserves_nonconstant_c_argument_transport(self):
        source,native=self.table_callback()
        q,ir=self.extract(source.replace('*a*17+b','*a*17+b+1'),native=native)
        self.assertEqual(q.returncode,0,q.stderr)
        self.assertEqual(json.loads((self.root/'prepare.json').read_text())['private_native_table_entries'],1)
        (self.root/'main.c').write_text('struct ops{int(*method)(int*,int);};extern const struct ops methods;int version_0(int*,int);int main(void){int x=2;return methods.method(&x,3)!=37||version_0(&x,3)!=38;}')
        q=subprocess.run(list(map(str, ('clang-18', native, self.root / 'final.ll', self.root / 'main.c', '-o', self.root / 'check'))), capture_output=True)
        self.assertEqual(q.returncode,0,q.stderr)
        self.assertEqual(subprocess.run(list(map(str, (self.root / 'check',))), capture_output=True).returncode,0)













    def test_native_source_compilation_defers_admission_to_backend(self):
        source='static __attribute__((used,noinline)) int entry(int a,int b){return a*17+b;}'
        native=self.native_reference(source)
        q=subprocess.run(list(map(str, ('llvm-dis-18', native, '-o', '-'))), capture_output=True);self.assertEqual(q.returncode,0,q.stderr)
        (self.root/'wrong.ll').write_bytes(q.stdout.replace(b'define internal ',b'define internal fastcc ',1))
        q,ir=self.extract(source,native=self.root/'wrong.ll')
        self.assertEqual(q.returncode,0,q.stderr)
        (self.root/'main.c').write_text('int version_0(int,int);int main(void){return version_0(3,5)!=56;}')
        subprocess.run(['clang-18',self.root/'final.ll',self.root/'main.c','-o',self.root/'check'],check=True)
        subprocess.run([self.root/'check'],check=True)
        # Missing original private bindings remain actual native link errors.
        q,ir=self.extract('extern int source_value;static __attribute__((noinline)) int helper(int x){return source_value+x;}int entry(int x){return helper(x);}')
        self.assertEqual(q.returncode,0,q.stderr)
        (self.root/'main.c').write_text('int source_value=7;int version_0(int);int main(void){return version_0(3)!=10;}')
        q=subprocess.run(['clang-18',self.root/'final.ll',self.root/'main.c','-o',self.root/'unbound'],capture_output=True)
        self.assertNotEqual(q.returncode,0);self.assertIn(b'helper',q.stderr)
        # Assembly storage is passed to the real assembler, rather than omitted.
        q,ir=self.extract('__asm__(".data\\n.globl custom_storage\\ncustom_storage: .long 31\\n.text\\n");extern int custom_storage;int entry(void){return custom_storage;}')
        self.assertEqual(q.returncode,0,q.stderr)
        self.assertGreater(json.loads((self.root/'extract.json').read_text())['source_translation_unit_asm_bytes'],0)
        (self.root/'main.c').write_text('int version_0(void);int main(void){return version_0()!=31;}')
        subprocess.run(['clang-18',self.root/'final.ll',self.root/'main.c','-o',self.root/'check'],check=True)
        subprocess.run([self.root/'check'],check=True)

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
            q = subprocess.run(list(map(str, ('clang-18', '-O2', '-g', '-DFACTOR=' + str(part + 1), '-emit-llvm', '-Xclang', '-disable-llvm-passes', '-c', base.with_suffix('.c'), '-o', base.with_suffix('.bc')))), capture_output=True)
            self.assertEqual(q.returncode, 0, q.stderr)
            q = subprocess.run(list(map(str, (self.tool, 'prepare-part', base.with_suffix('.bc'), self.root / 'roots', 'version', base.with_suffix('.prepared.bc'), base.with_suffix('.prepare.json')))), capture_output=True)
            self.assertEqual(q.returncode, 0, q.stderr)
            q = subprocess.run(list(map(str, ('opt-18', '-passes=default<O2>', base.with_suffix('.prepared.bc'), '-o', base.with_suffix('.optimized.bc')))), capture_output=True)
            self.assertEqual(q.returncode, 0, q.stderr)
            q = subprocess.run(list(map(str, (self.tool, 'extract-part', base.with_suffix('.optimized.bc'), self.root / 'roots', 'version', base.with_suffix('.extracted.bc'), base.with_suffix('.json')))), capture_output=True)
            self.assertEqual(q.returncode, 0, q.stderr)
            receipts.append(json.loads(base.with_suffix('.json').read_text()))
            q = subprocess.run(list(map(str, ('opt-18', '-passes=globaldce,strip-dead-prototypes', base.with_suffix('.extracted.bc'), '-o', base.with_suffix('.final.bc')))), capture_output=True)
            self.assertEqual(q.returncode, 0, q.stderr)
            q = subprocess.run(list(map(str, ('clang-18', '-c', base.with_suffix('.final.bc'), '-o', base.with_suffix('.o')))), capture_output=True)
            self.assertEqual(q.returncode, 0, q.stderr)
            objects.append(base.with_suffix('.o'))
        entries = complete_entries(receipts, ['entry','helper'])
        self.assertEqual([r['target'] for r in entries], ['version_0','version_1'])
        (self.root/'main.c').write_text('int shared=5; int unchanged(int x){return x+15;} int helper(int x){return 1000;} int version_0(int); int version_1(int); int main(void){return version_0(2)!=37 || version_1(2)!=10;}\n')
        q = subprocess.run(list(map(str, ('clang-18', self.root / 'main.c', *objects, '-o', self.root / 'check'))), capture_output=True)
        self.assertEqual(q.returncode, 0, q.stderr)
        self.assertEqual(subprocess.run(list(map(str, (self.root / 'check',))), capture_output=True).returncode, 0)













    def tracepoint_fixture(self,body):
        return r'int point __attribute__((section("__tracepoints")))=9; asm(".pushsection __tracepoints_ptrs,\"a\"; .long point - .; .popsection"); '+body
