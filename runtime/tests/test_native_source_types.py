"""Actual Clang C types and native ELF pointers; host compiler diagnostics."""
import json
import os
import re
from pathlib import Path
import subprocess
import tempfile
import unittest

from runtime.native.native_entries import source_type_command


class NativeSourceTypes(unittest.TestCase):
    def setUp(self):
        names=['RT_NATIVE_SOURCE_DECLARATIONS','RT_NATIVE_TABLE_TYPES','RT_NATIVE_PAHOLE',
               'RT_NATIVE_LIBBPF','RT_NATIVE_SDK']
        if any(not os.environ.get(name)for name in names):self.skipTest('set native source-type compiler tools')
        self.plugin,self.complete,self.pahole,self.library,self.sdk=[Path(os.environ[name])for name in names]
        self.temporary=tempfile.TemporaryDirectory();self.addCleanup(self.temporary.cleanup)
        self.root=Path(self.temporary.name)

    def run_command(self,*command):
        return subprocess.run(list(map(str,command)),capture_output=True,check=True)

    def compile(self,source,selected):
        r=self.root;(r/'source.c').write_text(source)
        command=source_type_command(['clang-18','-O2','-g','-fcf-protection=branch','-fno-eliminate-unused-debug-types',
            '-emit-llvm','-c',str(r/'source.c'),'-o',str(r/'source.bc')],selected,self.plugin,r)
        self.run_command(*command)
        return self.run_command('llvm-dis-18',r/'source.bc','-o','-').stdout.decode()

    def omit_function_record(self,image,name):
        # Model the observed absent FUNC without changing any C type, function
        # body or allocation: FUNC and TYPEDEF both have a 12-byte BTF header.
        r=self.root
        (r/'omit.c').write_text(r'''
#include <bpf/btf.h>
#include <bpf/libbpf.h>
#include <linux/btf.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
int main(int argc,char **argv){
 struct btf *b=btf__parse(argv[1],NULL);if(libbpf_get_error(b))return 1;
 int id=btf__find_by_name_kind(b,argv[3],BTF_KIND_FUNC);
 unsigned size;const void *raw=btf__raw_data(b,&size);char *copy=malloc(size);memcpy(copy,raw,size);
 if(id>0){struct btf_header *h=(void*)copy;const char *first=(void*)btf__type_by_id(b,1),*found=(void*)btf__type_by_id(b,id);
  struct btf_type *t=(void*)(copy+h->hdr_len+h->type_off+(found-first));t->info=BTF_KIND_TYPEDEF<<24;}
 FILE *f=fopen(argv[2],"wb");if(!f)return 3;int bad=fwrite(copy,1,size,f)!=size;fclose(f);free(copy);btf__free(b);return bad;
}''')
        self.run_command('cc','-O2','-I'+str(self.sdk/'tools/lib'),r/'omit.c',self.library,
                         '-lelf','-lz','-lzstd','-o',r/'omit')
        self.run_command(r/'omit',image,r/'omitted.btf',name)
        output=r/('without-'+name)
        self.run_command('llvm-objcopy-18','--update-section','.BTF='+str(r/'omitted.btf'),image,output)
        return output

    def linked_image(self):
        r=self.root
        (r/'main.c').write_text('struct pair{long first,second;};struct pair entry(long,const struct pair*);'
            'int main(void){struct pair input={2,3};struct pair result=entry(9,&input);return result.first!=11||result.second!=3;}')
        self.run_command('clang-18','-g','-no-pie',r/'source.bc',r/'main.c','-o',r/'image')
        self.run_command(r/'image')
        self.run_command(self.pahole,'-J','--btf_features=var,global_var',r/'image')
        image=self.omit_function_record(r/'image','entry');self.run_command(image)
        return image

    def test_aggregate_return_and_used_pointer_keep_the_actual_C_type(self):
        text=self.compile('struct pair{long first,second;};'
            'struct pair entry(long x,const struct pair*p){return(struct pair){x+p->first,p->second};}'
            'int tagged(int*p __attribute__((btf_decl_tag("__arg_trusted")))){return *p;}',
            ['entry','tagged'])
        self.assertEqual(sum(line.startswith('@__ebpfos_source_function_type_')for line in text.splitlines()),1)
        image=self.linked_image();r=self.root
        self.run_command(self.complete,r/'source.bc',image,r/'completed.btf',r/'report.json')
        report=json.loads((r/'report.json').read_text());self.assertEqual(report['added'],1)
        row,=report['rows'];self.assertEqual(row['function'],'entry');self.assertEqual(row['status'],'retained')
        self.assertEqual(row['prototype_source'],'C function declaration pointer VAR')

    def test_a_cast_pointer_with_the_marker_is_not_a_source_declaration(self):
        self.compile('struct pair{long first,second;};struct other{int word;};'
            'struct pair entry(long x,const struct pair*p){return(struct pair){x+p->first,p->second};}'
            'long(*const __ebpfos_source_function_type_bad)(long,const struct other*)=(void*)entry;'
            'int unrelated(void){return 42;}',['unrelated'])
        image=self.linked_image();r=self.root
        self.run_command(self.complete,r/'source.bc',image,r/'completed.btf',r/'report.json')
        report=json.loads((r/'report.json').read_text())
        refused=[row for row in report['rows']if row['function']=='entry']
        self.assertEqual(len(refused),1);self.assertEqual(refused[0]['reason'],'source_declaration_type_differs')
        self.assertEqual(refused[0]['status'],'refused')

    def test_default_extern_declaration_mode_keeps_its_existing_output(self):
        r=self.root;(r/'source.c').write_text('extern int peer(const char*,long);int entry(const char*p){return peer(p,3);}')
        self.run_command('clang-18','-g','-O2','-emit-llvm','-c',r/'source.c','-o',r/'source.bc',
            '-Xclang','-load','-Xclang',self.plugin,'-Xclang','-add-plugin','-Xclang','ebpfos-source-declarations')
        text=self.run_command('llvm-dis-18',r/'source.bc','-o','-').stdout.decode()
        self.assertIn('@__ebpfos_source_decl_peer',text)
        self.assertNotIn('@__ebpfos_source_function_type_',text)

    def test_variadic_source_and_table_keep_ellipsis_and_reject_a_fixed_table(self):
        for route in ['source','variadic_table','fixed_table']:
            with self.subTest(route=route):
                table=('long(*const callbacks[])(long'+(',...'if route=='variadic_table'else'')+')={(void*)entry};'
                       if route!='source'else'')
                self.compile('#include <stdarg.h>\n'
                    'long entry(long n,...){va_list ap;va_start(ap,n);long result=n;'
                    'for(long i=0;i<n;++i)result+=va_arg(ap,long);va_end(ap);return result;}'+table,
                    ['entry']if route=='source'else[])
                r=self.root
                (r/'main.c').write_text('long entry(long,...);int main(void)'
                    '{return entry(7L,1L,2L,3L,4L,5L,6L,7L)!=35L;}')
                self.run_command('clang-18','-g','-no-pie',r/'source.bc',r/'main.c','-o',r/'image')
                self.run_command(r/'image')
                self.run_command(self.pahole,'-J','--btf_features=var,global_var',r/'image')
                image=self.omit_function_record(r/'image','entry')
                self.run_command(self.complete,r/'source.bc',image,r/'completed.btf',r/'report.json')
                report=json.loads((r/'report.json').read_text());row,=report['rows']
                self.assertEqual(row['function'],'entry')
                self.assertEqual(row['status'],'refused'if route=='fixed_table'else'retained')
                self.assertEqual(row['reason'],'physical_signature'if route=='fixed_table'else'')

    def test_missing_versions_keep_the_source_aggregate_ABI(self):
        names=['RT_NATIVE_ENTRY_RESERVER','RT_NATIVE_IMAGE_VERSIONS','RT_NATIVE_VERSION_BTF']
        if any(not os.environ.get(name)for name in names):self.skipTest('set native version compiler tools')
        reserve,versions,contracts=[Path(os.environ[name])for name in names];r=self.root
        self.compile('struct pack{long a,b,c,d;};struct pack entry(long x,const struct pack*p)'
            '{return(struct pack){x+p->a,p->b,p->c,p->d};}',['entry'])
        (r/'functions').write_text('entry\n')
        self.run_command(reserve,r/'source.bc',r/'functions',r/'reserved.bc')
        self.run_command(versions,r/'reserved.bc',r/'functions',r/'versions.bc',r/'manifest',r/'versions.json')
        source,first,second=(r/'manifest').read_text().split()
        (r/'main.c').write_text('struct pack{long a,b,c,d;};'+
            ''.join('struct pack '+n+'(long,const struct pack*);'for n in [source,first,second])+
            'int main(void){struct pack input={2,3,5,7};struct pack result;'+
            ''.join('result='+n+'(9,&input);if(result.a!=11||result.b!=3||result.c!=5||result.d!=7)return 1;'
                    for n in [source,first,second])+'return 0;}')
        self.run_command('clang-18','-g','-no-pie',r/'versions.bc',r/'main.c','-o',r/'image')
        self.run_command(r/'image');self.run_command(self.pahole,'-J','--btf_features=var,global_var',r/'image')
        image=self.omit_function_record(r/'image',first);image=self.omit_function_record(image,second)
        self.run_command(self.complete,r/'versions.bc',image,r/'source-types.btf',r/'source-types.json')
        self.run_command(contracts,r/'versions.bc',r/'source-types.btf',r/'manifest',
                         r/'versions.btf',r/'contracts.json','--native-image',image)
        report=json.loads((r/'contracts.json').read_text());self.assertEqual(report['added_functions'],2)
        self.assertTrue(report['type_ids_preserved']);self.assertEqual(report['missing_name_rows'],0)
        # Hidden aggregate-return attributes are part of the physical C ABI.
        # Equal opaque-pointer IR types and instruction bodies are insufficient.
        text=self.run_command('llvm-dis-18',r/'versions.bc','-o','-').stdout.decode();lines=text.splitlines()
        index=next(i for i,line in enumerate(lines)if line.startswith('define ')and'@'+first+'('in line)
        self.assertIn('sret(',lines[index]);lines[index]=re.sub(r'sret\([^)]*\)\s*','',lines[index],count=1)
        (r/'bad.ll').write_text('\n'.join(lines)+'\n')
        bad=subprocess.run(list(map(str,[contracts,r/'bad.ll',r/'source-types.btf',r/'manifest',
            r/'bad.btf',r/'bad.json','--native-image',image])),capture_output=True)
        self.assertNotEqual(bad.returncode,0);self.assertFalse((r/'bad.btf').exists())

    def test_variadic_fixed_prefix_and_results_keep_the_native_value_ABI(self):
        from tests.toolchain import build
        tool=build('component_link/entry_abi.cpp');r=self.root
        source='''
struct pair {long a,b;};struct big {long a,b,c;};struct empty {};
#define API __attribute__((noinline))
API long scalar(long a,...){return a;}
API long wide(long a,long b,long c,long d,long e,long f,long g,...){return a+b+c+d+e+f+g;}
API long pointer(const long*p,...){return *p;}
API long record_argument(struct pair p,...){return p.a+p.b;}
API long memory_argument(struct big p,...){return p.a+p.b+p.c;}
API struct pair record_result(long a,...){return(struct pair){a,a+1};}
API struct big memory_result(long a,...){return(struct big){a,a+1,a+2};}
API void nothing(long a,...){(void)a;}
API struct empty empty_result(long a,...){(void)a;return(struct empty){};}
API long last_empty(long a,struct empty e,...){(void)e;return a;}
API unsigned __int128 wide_result(unsigned __int128 a,...){return a;}
long caller(struct big*p,long x){struct big r=memory_result(x,x+1);return memory_argument(*p,x)+r.a;}
'''
        self.compile(source,[])
        self.run_command('clang-18','-c',r/'source.bc','-o',r/'native.o')
        self.run_command(self.pahole,'-J',r/'native.o')
        (r/'entries').write_text('scalar\nwide\npointer\nrecord_argument\nmemory_argument\nrecord_result\nmemory_result\nnothing\nempty_result\nlast_empty\nwide_result\n')
        self.run_command(tool,r/'source.bc',r/'native.o',r/'entries',r/'abi.json')
        report=json.loads((r/'abi.json').read_text())
        self.assertTrue(all(row['status']=='compatible'for row in report['functions']))
        # The production importer must retain the ellipsis in the subroutine
        # type, without inventing a DILocalVariable for its type-zero marker.
        plugin=build('btf_type_pass.cpp',plugin=True)
        (r/'imports.def').write_text(''.join('NATIVE_FUNCTION('+name+','+name+',0)\n'
            for name in (r/'entries').read_text().splitlines()))
        env={**os.environ,'EBPFOS_NATIVE_SET':str(r/'imports.def'),'EBPFOS_TYPE_BTF':str(r/'native.o')}
        for pipeline in ['ebpfos-native-set','ebpfos-native-preparation']:
            imported=subprocess.run(['opt-18','-load-pass-plugin='+str(plugin),'-passes='+pipeline+',verify',
                str(r/'source.bc'),'-o',str(r/'imported.bc')],env=env,capture_output=True)
            self.assertEqual(imported.returncode,0,(imported.stdout+imported.stderr).decode())
            text=self.run_command('llvm-dis-18',r/'imported.bc','-o','-').stdout.decode()
            for name in (r/'entries').read_text().splitlines():
                self.assertRegex(text,r'declare[^\n]*@'+name+r'\([^\n]*\.\.\.\)')
                self.assertNotRegex(text,r'define[^\n]*@'+name+r'\(')
        original=self.run_command('llvm-dis-18',r/'source.bc','-o','-').stdout.decode()
        for target,attribute,change in [('memory_argument','byval','remove'),
                                      ('memory_argument','byval','alignment'),
                                      ('memory_result','sret','remove')]:
            with self.subTest(target=target,change=change):
                lines=original.splitlines()
                index=next(i for i,line in enumerate(lines)if 'call 'in line and '@'+target+'('in line)
                self.assertIn(attribute+'(',lines[index])
                if change=='alignment':
                    self.assertIn('align 8',lines[index]);lines[index]=lines[index].replace('align 8','align 16')
                else:lines[index]=re.sub(attribute+r'\([^)]*\)\s*','',lines[index],count=1)
                (r/'bad-call.ll').write_text('\n'.join(lines)+'\n')
                bad=subprocess.run(['opt-18','-load-pass-plugin='+str(plugin),'-passes=ebpfos-native-set,verify',
                    str(r/'bad-call.ll'),'-disable-output'],env=env,capture_output=True)
                self.assertNotEqual(bad.returncode,0)
                self.assertIn(b'callsite ABI differs',bad.stderr)
        with (r/'imports.def').open('a')as stream:
            stream.write('NATIVE_ARG(scalar,1,"arg:trusted")\n')
        bad=subprocess.run(['opt-18','-load-pass-plugin='+str(plugin),'-passes=ebpfos-native-set,verify',
            str(r/'source.bc'),'-disable-output'],env=env,capture_output=True)
        self.assertNotEqual(bad.returncode,0)
        self.assertIn(b'contract argument index is invalid',bad.stderr)
        # A same-register fixed function is still incompatible with ellipsis.
        self.compile(source.replace('long scalar(long a,...)','long scalar(long a)'),[])
        bad=subprocess.run(list(map(str,[tool,r/'source.bc',r/'native.o',r/'entries',r/'bad.json'])),capture_output=True)
        self.assertNotEqual(bad.returncode,0)
