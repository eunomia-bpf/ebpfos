"""Native public exports use ordinary C declarations and original storage."""
import json
import os
import subprocess
import tempfile
import unittest
from pathlib import Path
from runtime.native.native_imports import extra_symbols


class PublicExports(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();self.addCleanup(self.tmp.cleanup)
        self.root=Path(self.tmp.name)
        self.tool=os.environ.get('RT_NATIVE_IMPORT_GENERATOR')
        if not self.tool:self.skipTest('set RT_NATIVE_IMPORT_GENERATOR to the native export tool')

    def export(self,source,names,imports='',frontend=False):
        (self.root/'original.c').write_text(source)
        subprocess.run(['clang-18','-g','-O2','-emit-llvm',*(['-Xclang','-disable-llvm-passes'] if frontend else []),'-c',self.root/'original.c','-o',self.root/'source.bc'],check=True,capture_output=True)
        (self.root/'imports').write_text(imports);(self.root/'exports').write_text(names)
        return subprocess.run([self.tool,str(self.root/'source.bc'),str(self.root/'imports'),str(self.root/'original.c'),str(self.root/'wrapper.c'),str(self.root/'report.json'),str(self.root/'exports')],capture_output=True)

    def test_boolean_source_exports_the_original_c_byte_before_globalopt(self):
        source='static _Bool shared;void set(int x){shared=x;}int root(void){return shared;}'
        q=self.export(source,'','shared\n',frontend=True);self.assertEqual(q.returncode,0,q.stderr)
        ir=subprocess.check_output(['llvm-dis-18',self.root/'source.bc','-o','-'],text=True)
        self.assertRegex(ir,r'@shared = internal[^\n]*global i8 ')
        header=self.root/'linux';header.mkdir();(header/'export.h').write_text('#define EXPORT_SYMBOL_GPL(name)\n')
        (self.root/'main.c').write_text('extern _Bool __ebpfos_native_import_shared;int root(void);void set(int);int main(void){set(9);if(!__ebpfos_native_import_shared||root()!=1)return 1;__ebpfos_native_import_shared=0;return root()!=0;}')
        q=subprocess.run(['clang-18','-O2','-I'+str(self.root),self.root/'wrapper.c',self.root/'main.c','-o',self.root/'check'],capture_output=True)
        self.assertEqual(q.returncode,0,q.stderr)
        self.assertEqual(subprocess.run([self.root/'check']).returncode,0)

    def test_private_padding_record_export_preserves_original_address_and_state(self):
        source='struct __attribute__((aligned(64))) record {int count;};static struct record shared={7};int entry(void){return shared.count;}'
        q=self.export(source,'','shared\n',frontend=True)
        self.assertEqual(q.returncode,0,q.stderr)
        self.assertEqual(json.loads((self.root/'report.json').read_text())['imports'],[dict(variable='shared',alias='__ebpfos_native_import_shared')])
        header=self.root/'linux';header.mkdir();(header/'export.h').write_text('#define EXPORT_SYMBOL_GPL(name)\n')
        (self.root/'main.c').write_text('#include <stdint.h>\nstruct __attribute__((aligned(64))) record {int count;};extern struct record __ebpfos_native_import_shared;int entry(void);int main(void){if((uintptr_t)&__ebpfos_native_import_shared%64||entry()!=7)return 1;__ebpfos_native_import_shared.count=31;return entry()!=31;}')
        q=subprocess.run(['clang-18','-O2','-I'+str(self.root),self.root/'wrapper.c',self.root/'main.c','-o',self.root/'check'],capture_output=True)
        self.assertEqual(q.returncode,0,q.stderr)
        self.assertEqual(subprocess.run([self.root/'check']).returncode,0)

    def test_private_union_and_bitfield_export_preserves_original_state(self):
        source=('union value {unsigned long word;void *pointer;};'
                'struct record {union value value;unsigned enabled:1,count:7;};'
                'static struct record shared={.value.word=7,.enabled=1,.count=5};'
                'unsigned long entry(void){return shared.value.word+shared.enabled+shared.count;}')
        q=self.export(source,'','shared\n',frontend=True)
        self.assertEqual(q.returncode,0,q.stderr)
        header=self.root/'linux';header.mkdir();(header/'export.h').write_text('#define EXPORT_SYMBOL_GPL(name)\n')
        (self.root/'main.c').write_text('union value {unsigned long word;void *pointer;};struct record {union value value;unsigned enabled:1,count:7;};extern struct record __ebpfos_native_import_shared;unsigned long entry(void);int main(void){if(entry()!=13)return 1;__ebpfos_native_import_shared.value.word=31;__ebpfos_native_import_shared.count=9;return entry()!=41;}')
        q=subprocess.run(['clang-18','-O2','-I'+str(self.root),self.root/'wrapper.c',self.root/'main.c','-o',self.root/'check'],capture_output=True)
        self.assertEqual(q.returncode,0,q.stderr)
        self.assertEqual(subprocess.run([self.root/'check']).returncode,0)

    def test_public_function_and_array_share_original_storage(self):
        q=self.export('int shared[2]={7,9};int entry(int x){return shared[0]+x;}','shared\nentry\n')
        self.assertEqual(q.returncode,0,q.stderr)
        report=json.loads((self.root/'report.json').read_text())
        self.assertEqual(report,dict(imports=[],exports=[dict(symbol='shared',kind='data'),dict(symbol='entry',kind='function')]))
        header=self.root/'linux';header.mkdir();(header/'export.h').write_text('#define EXPORT_SYMBOL_GPL(name)\n')
        (self.root/'main.c').write_text('extern int shared[2];int entry(int);int main(void){if(entry(2)!=9)return 1;shared[0]=40;return entry(3)!=43;}')
        q=subprocess.run(['clang-18','-I'+str(self.root),self.root/'wrapper.c',self.root/'main.c','-o',self.root/'check'],capture_output=True)
        self.assertEqual(q.returncode,0,q.stderr)
        self.assertEqual(subprocess.run([self.root/'check']).returncode,0)

    def test_public_record_export_keeps_its_complex_original_storage(self):
        q=self.export('struct item {union {int number;char bytes[4];} cell;};struct item shared __attribute__((section(".data..percpu")));void set(int x){shared.cell.number=x;}int entry(void){return shared.cell.number;}', 'shared\n', frontend=True)
        self.assertEqual(q.returncode,0,q.stderr)
        self.assertEqual(json.loads((self.root/'report.json').read_text())['exports'],[dict(symbol='shared',kind='data')])
        text=(self.root/'wrapper.c').read_text();self.assertIn('EXPORT_SYMBOL_GPL(shared)',text);self.assertNotIn('__ebpfos_native_import_shared',text)
        header=self.root/'linux';header.mkdir();(header/'export.h').write_text('#define EXPORT_SYMBOL_GPL(name)\n')
        (self.root/'main.c').write_text('struct item {union {int number;char bytes[4];} cell;};extern struct item shared;void set(int);int entry(void);int main(void){set(19);if(shared.cell.number!=19)return 1;shared.cell.number=31;return entry()!=31;}')
        q=subprocess.run(['clang-18','-I'+str(self.root),self.root/'wrapper.c',self.root/'main.c','-o',self.root/'check'],capture_output=True)
        self.assertEqual(q.returncode,0,q.stderr);self.assertEqual(subprocess.run([self.root/'check']).returncode,0)

    def test_private_definition_needs_alias(self):
        q=self.export('static int shared=7;void set(int x){shared=x;}int entry(void){return shared;}','shared\n')
        self.assertNotEqual(q.returncode,0);self.assertIn(b'original public C definition',q.stderr)
        self.assertFalse((self.root/'wrapper.c').exists())

    def test_constant_storage_exports_use_original_const_declarations(self):
        q=self.export('const unsigned char public_data[2]={1,2};static const int shared[2]={7,9};unsigned long entry(void){return (unsigned long)shared;}','public_data\n',imports='shared\n')
        self.assertEqual(q.returncode,0,q.stderr)
        text=(self.root/'wrapper.c').read_text();self.assertIn('typeof(shared)',text)
        report=json.loads((self.root/'report.json').read_text());self.assertEqual(report['exports'],[dict(symbol='public_data',kind='data')])

    def test_private_enum_export_uses_original_allocation(self):
        q=self.export('enum mode { OFF=-1, ON=1 };static enum mode shared=ON;void set(int x){shared=x;}int entry(void){return shared;}','',imports='shared\n')
        self.assertEqual(q.returncode,0,q.stderr)
        self.assertEqual(json.loads((self.root/'report.json').read_text())['imports'],[dict(variable='shared',alias='__ebpfos_native_import_shared')])
        header=self.root/'linux';header.mkdir();(header/'export.h').write_text('#define EXPORT_SYMBOL_GPL(name)\n')
        (self.root/'main.c').write_text('enum mode { OFF=-1, ON=1 };extern enum mode __ebpfos_native_import_shared;int entry(void);int main(void){if(entry()!=ON)return 1;__ebpfos_native_import_shared=OFF;return entry()!=OFF;}')
        q=subprocess.run(['clang-18','-I'+str(self.root),self.root/'wrapper.c',self.root/'main.c','-o',self.root/'check'],capture_output=True)
        self.assertEqual(q.returncode,0,q.stderr);self.assertEqual(subprocess.run([self.root/'check']).returncode,0)

    def test_external_declaration_cannot_supply_storage(self):
        q=self.export('extern int shared;int entry(void){return shared;}','shared\n')
        self.assertNotEqual(q.returncode,0);self.assertIn(b'original public C definition',q.stderr)

    def test_duplicate_public_export_refuses(self):
        q=self.export('int shared;int entry(void){return shared;}','shared\nshared\n')
        self.assertNotEqual(q.returncode,0);self.assertIn(b'duplicate or invalid',q.stderr)

    def test_alias_and_direct_name_cannot_repeat(self):
        q=self.export('int shared;int entry(void){return shared;}','shared\n',imports='shared\n')
        self.assertNotEqual(q.returncode,0);self.assertIn(b'duplicate or invalid',q.stderr)

    def test_pointer_export_keeps_original_cell_and_live_target(self):
        q=self.export('static int a=7,b=11;static int *shared=&a;void set(void){shared=&b;}int entry(void){return *shared;}','',imports='shared\n')
        self.assertEqual(q.returncode,0,q.stderr)
        header=self.root/'linux';header.mkdir();(header/'export.h').write_text('#define EXPORT_SYMBOL_GPL(name)\n')
        (self.root/'main.c').write_text('extern int *__ebpfos_native_import_shared;int entry(void);void set(void);int main(void){if(entry()!=7||*__ebpfos_native_import_shared!=7)return 1;set();if(*__ebpfos_native_import_shared!=11)return 2;*__ebpfos_native_import_shared=19;return entry()!=19;}')
        q=subprocess.run(['clang-18','-I'+str(self.root),self.root/'wrapper.c',self.root/'main.c','-o',self.root/'check'],capture_output=True)
        self.assertEqual(q.returncode,0,q.stderr);self.assertEqual(subprocess.run([self.root/'check']).returncode,0)

    def test_stock_symbol_file_includes_alias_and_public_names(self):
        manifest=self.root/'manifest';manifest.write_text(json.dumps(dict(imports=[dict(variable='private',alias='public_alias')],exports=[dict(symbol='shared',kind='data'),dict(symbol='entry',kind='function')])))
        symbols=self.root/'symbols';symbols.write_text('0 public_alias vmlinux EXPORT_SYMBOL_GPL\n0 shared vmlinux EXPORT_SYMBOL_GPL\n0 entry vmlinux EXPORT_SYMBOL_GPL\n0 unrelated vmlinux EXPORT_SYMBOL\n')
        dest=self.root/'extra';extra_symbols(manifest,symbols,dest)
        self.assertEqual(len(dest.read_text().splitlines()),3)
        symbols.write_text('0 public_alias vmlinux EXPORT_SYMBOL_GPL\n')
        with self.assertRaisesRegex(ValueError,'missing from stock modpost'):extra_symbols(manifest,symbols,dest)


if __name__=='__main__':unittest.main()
