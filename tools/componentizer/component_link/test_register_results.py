#!/usr/bin/env python3
"""Check private aggregate-call placement, refusals and native LLVM semantics."""
import argparse
import subprocess
import tempfile
from pathlib import Path


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--plugin',type=Path,required=True)
    plugin=parser.parse_args().plugin.resolve()
    with tempfile.TemporaryDirectory(prefix='register-results-') as directory:
        build=Path(directory)
        for name,linkage,attributes,extra,body,selected in (
            ('local','internal ','','',None,True),
            ('public','','','',None,False),
            ('bound_public','dso_local ','','',None,True),
            ('bound_public_noinline','dso_local ',' noinline','',None,True),
            ('weak_public','weak dso_local ','','',None,False),
            ('bound_public_escaped','dso_local ','','@slot = global ptr @pair\n',None,False),
            ('noinline','internal ',' noinline','',None,True),
            ('optnone','internal ',' noinline optnone','',None,False),
            ('public_noinline','',' noinline','',None,False),
            ('escaped','internal ','','@slot = global ptr @pair\n',None,False),
            ('self_recursive','internal ','','',
                '%r=call {i64,i64} @pair(i64 %x)\nret {i64,i64} %r',False),
            ('mutual_recursive','internal ','',
                'define internal {i64,i64} @other(i64 %x) {\n%r=call {i64,i64} @pair(i64 %x)\nret {i64,i64} %r\n}\n',
                '%r=call {i64,i64} @other(i64 %x)\nret {i64,i64} %r',False),
            ('unresolved','internal ','','declare i64 @unknown(i64)\n',
                '%v=call i64 @unknown(i64 %x)\n%r=insertvalue {i64,i64} zeroinitializer,i64 %v,0\nret {i64,i64} %r',True),
            ('indirect','internal ','','@callback=global ptr null\n',
                '%p=load ptr,ptr @callback\n%v=call i64 %p(i64 %x)\n%r=insertvalue {i64,i64} zeroinitializer,i64 %v,0\nret {i64,i64} %r',True),
            ('compiled_callee','internal ','','define internal i64 @leaf(i64 %x) {\n%v=add i64 %x,1\nret i64 %v\n}\n',
                '%v=call i64 @leaf(i64 %x)\n%r=insertvalue {i64,i64} zeroinitializer,i64 %v,0\nret {i64,i64} %r',True),
            ('source_effect','internal ','','@count=global i64 0,align 8\n',
                '%v=atomicrmw add ptr @count,i64 1 monotonic,align 8\n%r=insertvalue {i64,i64} zeroinitializer,i64 %v,0\nret {i64,i64} %r',True),
            ('bound_public_effect','dso_local ','','@count=global i64 0,align 8\n',
                '%v=atomicrmw add ptr @count,i64 1 monotonic,align 8\n%r=insertvalue {i64,i64} zeroinitializer,i64 %v,0\nret {i64,i64} %r',True),
            ('musttail','internal ','','',None,False),
        ):
            normal='%a=insertvalue {i64,i64} poison,i64 %x,0\n%b=xor i64 %x,-1\n%r=insertvalue {i64,i64} %a,i64 %b,1\nret {i64,i64} %r'
            ir='target datalayout="e-m:e-p:64:64-i64:64-n32:64-S128"\n'+extra
            ir+='define '+linkage+'{i64,i64} @pair(i64 %x)'+attributes+' {\n'+(body or normal)+'\n}\n'
            if name in ('source_effect','bound_public_effect'):
                ir=ir.replace('@pair(i64 %x) {','@pair(i64 %x) !ebpfos.source.write.fields !0 !ebpfos.source.write.ranges !1 !ebpfos.source.write.globals !2 {')
                ir+='!0=!{}\n!1=!{!\"range-declaration\"}\n!2=!{!\"global-declaration\"}\n'
            if name in ('source_effect','bound_public_effect'):
                ir=ir.replace('!ebpfos.source.write.globals !2 {',
                    '!ebpfos.source.write.globals !2 !ebpfos.source.write.bitfields !3 {')
                ir+='!3=!{!"bits-declaration"}\n'
            if name=='musttail':
                ir+='define {i64,i64} @entry(i64 %x) {\n%v=musttail call {i64,i64} @pair(i64 %x)\nret {i64,i64} %v\n}\n'
            else:
                ir+='define i64 @entry(i64 %x) {\n%v=call {i64,i64} @pair(i64 %x)\n%a=extractvalue {i64,i64} %v,0\nret i64 %a\n}\n'
            (build/'input.ll').write_text(ir)
            subprocess.run(['opt-18','-load-pass-plugin='+str(plugin),
                '-passes=ebpfos-inline-register-results,verify',build/'input.ll','-S','-o',build/'output.ll'],check=True)
            after=(build/'output.ll').read_text().split('@entry(',1)[1]
            assert ('call { i64, i64 } @pair' not in after)==selected,(name,after)
            if name in ('source_effect','bound_public_effect'):
                assert 'atomicrmw add' in after and '!ebpfos.source.write.function' in after,after
                assert '!\"range-declaration\"' in after and '!\"global-declaration\"' in after,after
            if name in ('source_effect','bound_public_effect'):assert '!"bits-declaration"' in after,after
            if name=='compiled_callee':assert 'call i64 @leaf' in after,after
            if name=='unresolved':assert 'call i64 @unknown' in after,after
            if name=='indirect':assert 'call i64 %' in after and '@callback' in after,after
            print(name,'PASS',flush=True)
        source=build/'semantic.c'
        source.write_text('''#include <stdio.h>
#include <stdint.h>
extern uint64_t counter;
extern uint64_t entry(uint64_t);
int main(void) {uint64_t cases[]={0,1,~0ULL,1ULL<<63,(1ULL<<63)-1};
for(unsigned i=0;i<1024;i++) {uint64_t x=i<5?cases[i]:i*0x9e3779b97f4a7c15ULL;uint64_t value=entry(x);
printf("%llu %llu\\n",(unsigned long long)value,(unsigned long long)counter);}return 0;}
''')
        # Use a callable aggregate IR producer: Clang -O0 adds noinline, while
        # optimized C can inline it before this pass and make the check vacuous.
        (build/'semantic.ll').write_text('''@counter=global i64 0,align 8
 define internal {i64,i64} @pair(i64 %x) {
 %old=load volatile i64,ptr @counter,align 8
 %next=add i64 %old,1
 store volatile i64 %next,ptr @counter,align 8
 %a=mul i64 %x,3
 %b=xor i64 %x,-1
 %p=insertvalue {i64,i64} poison,i64 %a,0
 %q=insertvalue {i64,i64} %p,i64 %b,1
 ret {i64,i64} %q
 }
 define i64 @entry(i64 %x) {
 %p=call {i64,i64} @pair(i64 %x)
 %a=extractvalue {i64,i64} %p,0
 %b=extractvalue {i64,i64} %p,1
 %r=xor i64 %a,%b
 ret i64 %r
 }
''')
        subprocess.run(['llvm-as-18',build/'semantic.ll','-o',build/'input.bc'],check=True)
        result=subprocess.run(['opt-18','-load-pass-plugin='+str(plugin),
            '-passes=ebpfos-inline-register-results,verify',build/'input.bc','-o',build/'output.bc'],
            check=True,capture_output=True,text=True)
        assert result.stderr.count('REGISTER_RESULT_INLINE pair')==1,result.stderr
        for version in ('input','output'):
            subprocess.run(['clang-18',source,build/(version+'.bc'),'-o',build/version],check=True)
        before=subprocess.check_output([build/'input'])
        assert subprocess.check_output([build/'output'])==before
        assert len(before.splitlines())==1024
        print('native_semantics_1024 PASS',flush=True)


if __name__=='__main__':
    main()
