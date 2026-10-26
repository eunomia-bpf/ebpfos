"""Real LLVM/native checks of resident versions and their shared source data."""
import json
import os
from pathlib import Path
import subprocess
import tempfile
import unittest
import struct


class ImageVersions(unittest.TestCase):
    def test_stock_resolution_selects_weak_bodies_without_making_them_strong(self):
        tool=os.environ.get('RT_NATIVE_IMAGE_VERSIONS');reserve=os.environ.get('RT_NATIVE_ENTRY_RESERVER')
        if not tool or not reserve:self.skipTest('set native compiler tools')
        for override in ['none','asm_reference','not_final','bitcode','native']:
            with self.subTest(override=override),tempfile.TemporaryDirectory()as directory:
                root=Path(directory)
                def run(*args):return subprocess.run(list(map(str,args)),capture_output=True,check=True)
                (root/'source.c').write_text('__attribute__((weak,noinline)) int entry(void){return 7;} int anchor(void){return entry();}'+
                    (' __asm__(".pushsection .rodata.refs,\\\"a\\\"\\n.quad entry\\n.popsection");'if override=='asm_reference'else''))
                (root/'roots').write_text('entry\nanchor\n')
                flags=['clang-18','-O2','-g','-fno-pie','-fno-pic','-fcf-protection=branch',
                       *([]if override=='not_final'else['-fvisibility=hidden'])]
                run(*flags,'-emit-llvm','-c',root/'source.c','-o',root/'source.bc')
                run(reserve,root/'source.bc',root/'roots',root/'reserved.bc')
                inputs=[root/'reserved.bc']
                (root/'strong.c').write_text('int entry(void){return 9;}')
                if override in ['bitcode','native']:
                    strong=root/('strong.bc'if override=='bitcode'else'strong.o')
                    run(*flags,*(['-emit-llvm']if override=='bitcode'else[]),'-c',root/'strong.c','-o',strong);inputs.append(strong)
                run('ld.lld-18','-r','--save-temps=resolution','--lto-O0','--plugin-opt=emit-llvm',*inputs,'-o',root/'link.bc')
                run(tool,root/'reserved.bc',root/'roots',root/'versions.bc',root/'manifest',root/'report',
                    '--resolution',root/'link.bc.resolution.txt')
                rows={r['function']:r for r in json.loads((root/'report').read_text())['functions']}
                accepted=override in ['none','asm_reference']
                self.assertEqual(rows['entry']['status'],'compiled_ir'if accepted else'source_not_prevailing')
                ir=run('llvm-dis-18',root/'versions.bc','-o','-').stdout.decode()
                self.assertIn('define weak',ir)
                if accepted:
                    self.assertTrue(rows['entry']['prevailing_weak_definition'])
                    expected=7;names=[rows['entry']['first'],rows['entry']['second']]
                else:expected=7 if override=='not_final'else 9;names=[]
                declarations=''.join('int '+n+'(void);'for n in names)
                conditions='||'.join(n+'()!=7'for n in names)or'0'
                (root/'main.c').write_text(declarations+'int entry(void),anchor(void);int main(void){return entry()!='+str(expected)+'||anchor()!='+str(expected)+'||'+conditions+';}')
                run('clang-18','-no-pie',root/'versions.bc',*inputs[1:],root/'main.c','-o',root/'check');run(root/'check')
                run('ld.lld-18','-r','--save-temps=resolution','--lto-O0','--plugin-opt=emit-llvm',root/'versions.bc',*inputs[1:],'-o',root/'final.bc')
                run(tool,'--check-resolution',root/'versions.bc',root/'manifest',root/'final.bc.resolution.txt',root/'final-report')
                if override=='none':
                    # An overriding definition added after preparation changes
                    # the winner; the final-link check must refuse that drift.
                    run(*flags,'-emit-llvm','-c',root/'strong.c','-o',root/'strong.bc')
                    run('ld.lld-18','-r','--save-temps=resolution','--lto-O0','--plugin-opt=emit-llvm',root/'versions.bc',root/'strong.bc','-o',root/'changed.bc')
                    refused=subprocess.run([tool,'--check-resolution',str(root/'versions.bc'),str(root/'manifest'),str(root/'changed.bc.resolution.txt'),str(root/'changed-report')],capture_output=True)
                    self.assertNotEqual(refused.returncode,0)
                    self.assertFalse(json.loads((root/'changed-report').read_text())['valid'])

    def test_native_variadic_version_keeps_the_c_argument_registers(self):
        tool=os.environ.get('RT_NATIVE_IMAGE_VERSIONS');reserve=os.environ.get('RT_NATIVE_ENTRY_RESERVER')
        if not tool or not reserve:self.skipTest('set native compiler tools')
        with tempfile.TemporaryDirectory() as directory:
            root=Path(directory)
            def run(*args):return subprocess.run(list(map(str,args)),capture_output=True,check=True)
            (root/'source.c').write_text('#include <stdarg.h>\nint entry(int n,...){va_list a;va_start(a,n);int x=va_arg(a,int);double y=va_arg(a,double);va_end(a);return n+x+(int)y;}')
            (root/'roots').write_text('entry\n')
            run('clang-18','-O2','-g','-fcf-protection=branch','-emit-llvm','-c',root/'source.c','-o',root/'source.bc')
            run(reserve,root/'source.bc',root/'roots',root/'reserved.bc')
            run(tool,root/'reserved.bc',root/'roots',root/'versions.bc',root/'functions',root/'report')
            row=json.loads((root/'report').read_text())['functions'][0]
            self.assertEqual(row['status'],'compiled_ir')
            (root/'main.c').write_text('int entry(int,...);int '+row['first']+'(int,...);int '+row['second']+'(int,...);int main(void){return entry(2,3,4.0)!=9||'+row['first']+'(2,3,4.0)!=9||'+row['second']+'(2,3,4.0)!=9;}')
            run('clang-18',root/'versions.bc',root/'main.c','-o',root/'check');run(root/'check')

    def test_call_invariant_audit_keeps_the_compiler_assertion(self):
        tool=os.environ.get('RT_NATIVE_IMAGE_VERSIONS')
        if not tool:self.skipTest('set RT_NATIVE_IMAGE_VERSIONS')
        with tempfile.TemporaryDirectory() as directory:
            root=Path(directory)
            source='declare void @source_error() #0\ndefine i32 @closed(i32 %x) { call void @source_error()\n ret i32 %x }\ndefine i32 @ordinary(i32 %x) { ret i32 %x }\nattributes #0 = { "dontcall-error"="caller invariant required" }\n'
            (root/'source.ll').write_text(source);(root/'roots').write_text('closed\nordinary\n')
            q=subprocess.run([str(tool),'--callable-roots',str(root/'source.ll'),str(root/'roots'),str(root/'supported'),str(root/'report')],capture_output=True)
            self.assertEqual(q.returncode,0,q.stderr)
            self.assertEqual((root/'supported').read_text(),'ordinary\n')
            self.assertEqual((root/'source.ll').read_text(),source)
            self.assertEqual(json.loads((root/'report').read_text())['functions'][0]['status'],'source_requires_closed_call_invariants')

    def test_versions_share_original_storage_and_call_original_entries(self):
        tool = os.environ.get('RT_NATIVE_IMAGE_VERSIONS')
        reserve = os.environ.get('RT_NATIVE_ENTRY_RESERVER')
        if not tool or not reserve:
            self.skipTest('set RT_NATIVE_IMAGE_VERSIONS and RT_NATIVE_ENTRY_RESERVER')
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            def run(*args):
                return subprocess.run(list(map(str, args)), capture_output=True, check=True)
            (root/'source.c').write_text('static volatile int state; __attribute__((noinline)) int f(int x){state+=x;return state;} int g(int x){return f(x)+1;} int read_state(void){return state;} extern typeof(f) alias __attribute__((weak,alias("f"))); int unreserved(int x){return x;} __attribute__((optnone,noinline)) int labels(int x){static void *table[]={&&one,&&two};goto *table[x&1];one:return 3;two:return 7;}')
            (root/'reserve').write_text('f\ng\nlabels\n')
            run('clang-18', '-O2', '-g', '-fcf-protection=branch', '-emit-llvm', '-c', root/'source.c', '-o', root/'source.bc')
            run(reserve, root/'source.bc', root/'reserve', root/'reserved.bc')
            (root/'roots').write_text('f\ng\nalias\nunreserved\nlabels\n')
            run(tool, root/'reserved.bc', root/'roots', root/'versions.bc', root/'functions.tsv', root/'report.json')
            report = json.loads((root/'report.json').read_text())
            self.assertEqual(report['versioned'], 2)
            rows = {row['function']:row for row in report['functions']}
            self.assertEqual(rows['alias']['status'], 'source_definition_absent')
            self.assertEqual(rows['unreserved']['status'], 'source_entry_not_reserved')
            self.assertEqual(rows['labels']['status'], 'source_block_address')
            ir = run('llvm-dis-18', root/'versions.bc', '-o', '-').stdout.decode()
            self.assertEqual(sum(line.startswith('@state =') for line in ir.splitlines()), 1)
            for name in ['f','g']:
                self.assertIn('!DISubprogram(name: "'+name+'"',ir)
                for generation in ['first','second']:
                    self.assertIn('!DISubprogram(name: "'+rows[name][generation]+'"',ir)
            for generation in ['first','second']:
                body = ir.split('@'+rows['g'][generation]+'(', 1)[1].split('\n}',1)[0]
                self.assertIn('@f(', body)
                self.assertNotIn('@'+rows['f'][generation]+'(', body)
            declarations = ''.join('int '+rows[name][gen]+'(int);' for name in ['f','g'] for gen in ['first','second'])
            calls = [rows['f']['first'], rows['g']['first'], rows['f']['second'], rows['g']['second']]
            checks = ''.join('if('+name+'(2)!='+str(2*(i+1)+(i%2))+')return '+str(i+1)+';' for i,name in enumerate(calls))
            (root/'main.c').write_text(declarations+'int read_state(void);int main(void){'+checks+'return read_state()!=8;}')
            run('clang-18', root/'versions.bc', root/'main.c', '-o', root/'check')
            run(root/'check')


class SourcePrototypes(unittest.TestCase):
    def fixture(self, root):
        strings=bytearray(b'\0')
        def name(value):
            offset=len(strings);strings.extend(value.encode()+b'\0');return offset
        integer,tag,source,first,second,param=map(name,['int','kernel_arg','source','first','second','p'])
        def item(label,kind,count,value,tail=b''):
            return struct.pack('<III',label,(kind<<24)|count,value)+tail
        types=b''.join([item(integer,1,0,4,struct.pack('<I',0x01000020)),
            item(0,2,0,0),item(tag,18,0,2),
            item(0,13,1,1,struct.pack('<II',param,3)),
            item(0,13,1,1,struct.pack('<II',param,2)),
            item(source,12,1,4),item(first,12,1,5),item(second,12,1,5)])
        blob=struct.pack('<HBBIIIII',0xeb9f,1,0,24,0,len(types),len(types),len(strings))+types+strings
        (root/'input.btf').write_bytes(blob)
        (root/'manifest').write_text('source first second\n')
        return blob

    def invoke(self, different):
        tool=os.environ.get('RT_NATIVE_VERSION_BTF')
        if not tool:self.skipTest('set RT_NATIVE_VERSION_BTF')
        with tempfile.TemporaryDirectory() as directory:
            root=Path(directory);before=self.fixture(root)
            body='(ptr %p) { %c = icmp ne ptr %p, null\n %r = zext i1 %c to i32\n ret i32 %r }\n'
            text='define i32 @source'+body+'define i32 @first'+('(ptr %p) { ret i32 123 }\n' if different else body)+'define i32 @second'+body
            (root/'versions.ll').write_text(text)
            q=subprocess.run([tool,str(root/'versions.ll'),str(root/'input.btf'),str(root/'manifest'),str(root/'output.btf'),str(root/'report')],capture_output=True)
            if different:
                self.assertNotEqual(q.returncode,0);self.assertIn(b'native source body differs',q.stderr)
                self.assertFalse((root/'output.btf').exists())
            else:
                self.assertEqual(q.returncode,0,q.stderr)
                after=(root/'output.btf').read_bytes();self.assertEqual(len(after),len(before))
                self.assertEqual(sum(a!=b for a,b in zip(before,after)),2)
                self.assertEqual(json.loads((root/'report').read_text())['updated_functions'],2)

    def test_completed_prototype_is_carried_to_identical_bodies(self):
        self.invoke(False)

    def test_a_changed_body_cannot_borrow_the_source_prototype(self):
        self.invoke(True)


if __name__ == '__main__':
    unittest.main()
