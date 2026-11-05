#!/usr/bin/env python3
"""Locked memory arithmetic stays atomic and preserves source barriers."""
import argparse
import os
import subprocess
import tempfile
from pathlib import Path


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--plugin',required=True,type=Path)
    args=parser.parse_args()
    with tempfile.TemporaryDirectory(prefix='locked-rmw-') as directory:
        out=Path(directory)
        (out/'opcodes.tsv').write_text('')
        env=dict(os.environ,P_X86_TABLE=str(out/'opcodes.tsv'))
        definitions=[]; names=[]
        for bits,suffix in ((32,'l'),(64,'q')):
            for opcode in ('add','sub','or','inc','dec'):
                name=opcode+str(bits); names.append(name)
                binary=opcode in ('add','sub','or')
                signature=f'ptr align {bits//8} %p'+(f',i{bits} %n' if binary else '')
                assembly=f'lock {opcode}{suffix} '+('$1,$0' if binary else '$0')
                constraints='=*m,'+('er,' if binary else '')+'*m,~{memory},~{dirflag},~{fpsr},~{flags}'
                operands=f'ptr elementtype(i{bits}) %p'+(f',i{bits} %n' if binary else '')+f',ptr elementtype(i{bits}) %p'
                definitions.append(f'define void @lift_{name}({signature}) {{\n'
                    f'call void asm sideeffect "{assembly}","{constraints}"({operands})\nret void\n}}\n')
        source='target triple = "x86_64-pc-linux-gnu"\n'+''.join(definitions)
        (out/'source.ll').write_text(source)
        (out/'native.ll').write_text(source.replace('@lift_','@native_'))

        def run(*argv,**kwargs):
            return subprocess.run(list(map(str,argv)),check=True,env=env,**kwargs)

        result=subprocess.run(list(map(str, ('opt-18', '-load-pass-plugin=' + str(args.plugin.resolve()), '-passes=p-x86-lower,verify', '-S', out / 'source.ll', '-o', out / 'lowered.ll'))), check=True, env=env, capture_output=True, text=True)
        print(result.stderr,end='')
        text=(out/'lowered.ll').read_text()
        assert text.count('atomicrmw ')==10 and text.count('seq_cst')==10
        assert text.count('asm sideeffect "", "~{memory}"')==20
        assert 'store volatile' not in text and 'load volatile' not in text
        for bits in (32,64):
            assert f'align {bits//8}' in text
        for arm in ('native','lowered'):
            subprocess.run(list(map(str, ('llc-18', '-mtriple=x86_64-pc-linux-gnu', '-filetype=obj', out / (arm + '.ll'), '-o', out / (arm + '.o')))), check=True, env=env)
        subprocess.run(list(map(str, ('llc-18', '-mtriple=bpf', '-mcpu=v3', '-filetype=obj', out / 'lowered.ll', '-o', out / 'bpf.o'))), check=True, env=env)
        declarations=[]; checks=[]
        for name in names:
            bits=32 if name.endswith('32') else 64
            word='unsigned' if bits==32 else 'unsigned long'
            binary=name.startswith(('add','sub','or'))
            signature=word+' *'+(','+word if binary else '')
            declarations.append(f'extern void lift_{name}({signature}),native_{name}({signature});')
            arguments='&a,('+word+')delta' if binary else '&a'
            native_arguments=arguments.replace('&a','&b')
            checks.append(f'{{{word} a=initial,b=initial;lift_{name}({arguments});'
                          f'native_{name}({native_arguments});if(a!=b)return 1;}}')
        harness='''#include <stdio.h>
#include <pthread.h>
'''+ '\n'.join(declarations)+'''
static unsigned long random_state=0x936adc497e1b0258UL;
static unsigned long random_word(void){random_state^=random_state<<13;random_state^=random_state>>7;random_state^=random_state<<17;return random_state;}
static unsigned long counter;
static void *worker(void *arm){for(unsigned i=0;i<100000;++i){if(arm)native_add64(&counter,1);else lift_add64(&counter,1);}return 0;}
int main(void){for(unsigned i=0;i<100000;++i){unsigned long initial=random_word(),delta=random_word();
'''+ '\n'.join(checks)+'''
}for(unsigned arm=0;arm<2;++arm){pthread_t threads[4];counter=0;for(unsigned i=0;i<4;++i)if(pthread_create(&threads[i],0,worker,(void *)(unsigned long)arm))return 2;for(unsigned i=0;i<4;++i)if(pthread_join(threads[i],0))return 3;if(counter!=400000)return 4;}
puts("LOCKED_RMW_HOST_PASS ten operations x 100000 comparisons; both four-thread sums 400000");}
'''
        (out/'harness.c').write_text(harness)
        subprocess.run(list(map(str, ('clang-18', '-O2', '-pthread', out / 'harness.c', out / 'native.o', out / 'lowered.o', '-o', out / 'compare'))), check=True, env=env)
        subprocess.run(list(map(str, (out / 'compare',))), check=True, env=env)
        baseline=definitions[0]
        negatives={
            'unaligned':baseline.replace('ptr align 4 %p','ptr %p'),
            'mismatched_element':baseline.replace('elementtype(i32)','elementtype(i64)'),
            'different_address':baseline.replace('i32 %n)','i32 %n,ptr %other)').replace('i32 %n,ptr elementtype(i32) %p','i32 %n,ptr elementtype(i32) %other'),
            'segment':baseline.replace('$1,$0','$1,%gs:$0'),
            'extra_instruction':baseline.replace('lock addl $1,$0','lock addl $1,$0; addl $1,$0'),
        }
        for name,body in negatives.items():
            (out/'negative.ll').write_text('target triple = "x86_64-pc-linux-gnu"\n'+body)
            result=subprocess.run(list(map(str, ('opt-18', '-load-pass-plugin=' + str(args.plugin.resolve()), '-passes=p-x86-lower,verify', '-S', out / 'negative.ll', '-o', out / 'negative-out.ll'))), check=True, env=env, capture_output=True, text=True)
            assert 'unmapped=1' in result.stderr and 'lock addl' in (out/'negative-out.ll').read_text(),(name,result.stderr)
            print('LOCKED_RMW_UNSUPPORTED',name)
