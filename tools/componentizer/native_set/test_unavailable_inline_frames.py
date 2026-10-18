#!/usr/bin/env python3
"""Keep unavailable native inline frames executable as their original source."""
import argparse
import csv
import gzip
import json
import os
from pathlib import Path
import subprocess


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    for name in ['before','after','pahole','out']:
        parser.add_argument('--'+name,type=Path,required=True)
    args=parser.parse_args();out=args.out.resolve();out.mkdir(parents=True,exist_ok=True)
    def run(label,argv,env=None,good=True):
        result=subprocess.run(list(map(str,argv)),capture_output=True,text=True,env=env)
        (out/(label+'.json.gz')).write_bytes(gzip.compress(json.dumps(dict(
            argv=list(map(str,argv)),rc=result.returncode,stdout=result.stdout,stderr=result.stderr)).encode()))
        assert (result.returncode==0)==good,(label,result.stderr)
        return result
    source=out/'frame.c'
    source.write_text('''
static __attribute__((always_inline)) inline _Bool native_boolean_frame(unsigned value) {
    asm volatile("incl %0" : "+r"(value) : : "cc", "memory");
    return (value & 7) == 0;
}
#ifdef RETAIN_ORIGINAL
static __typeof__(&native_boolean_frame) const __attribute__((used)) retained = &native_boolean_frame;
#endif
_Bool caller(unsigned value) { return native_boolean_frame(value); }
''')
    for name,extra in [('source',[]),('retained',['-DRETAIN_ORIGINAL'])]:
        run(name,['clang-18','-O1','-g',*extra,'-emit-llvm','-c',source,'-o',out/(name+'.bc')])
    run('image',['clang-18','-O1','-g','-DRETAIN_ORIGINAL','-c',source,'-o',out/'present.o'])
    run('present-btf',[args.pahole,'-j1','-J',out/'present.o'])
    other=out/'other.c';other.write_text('unsigned unrelated(unsigned x){return x+1;}\n')
    run('absent-image',['clang-18','-O1','-g','-c',other,'-o',out/'absent.o'])
    run('absent-btf',[args.pahole,'-j1','-J',out/'absent.o'])
    registry=out/'native.def';registry.write_text('NATIVE_INLINE_FUNCTION(native_boolean_frame, native_boolean_frame, 0)\n')
    clean={k:v for k,v in os.environ.items()if not k.startswith('EBPFOS_')}
    env=dict(clean,EBPFOS_NATIVE_SET=str(registry),EBPFOS_NATIVE_INLINE_IR=str(out/'retained.bc'))
    checks=[]
    def check(name,value):
        assert value,name
        checks.append(dict(check=name,result='pass'))
    def invoke(label,plugin,image,good=True,template=None):
        selected=dict(env,EBPFOS_TYPE_BTF=str(image))
        if template is not None:selected['EBPFOS_NATIVE_INLINE_IR']=str(template)
        return run(label,['opt-18','-load-pass-plugin='+str(plugin.resolve()),
            '-passes=ebpfos-native-set,verify',out/'source.bc','-o',out/(label+'.bc')],selected,good)
    old=invoke('before-absent',args.before,out/'absent.o',False)
    check('old missing boolean target aborts before ordinary source lowering',
          'unsupported source scalar result'in old.stderr)
    new=invoke('after-absent',args.after,out/'absent.o')
    check('absent target keeps its original graph', '"native_inline_frames":0'in new.stdout and
          'unavailable image boundary keeps original source instructions'in new.stderr)
    run('exact-source-body',['llvm-diff-18',out/'source.bc',out/'after-absent.bc','caller'])
    checks.append(dict(check='LLVM original caller graph is unchanged',result='pass'))
    no_template=invoke('absent-without-template',args.after,out/'absent.o',template=out/'missing.bc')
    check('absent boundary needs no irrelevant retained template','"native_inline_frames":0'in no_template.stdout)
    for arm,plugin in [('before',args.before),('after',args.after)]:
        result=invoke(arm+'-present',plugin,out/'present.o')
        check(arm+' present exact effect frame still imports','"native_inline_frames":1'in result.stdout)
    run('same-present-body',['llvm-diff-18',out/'before-present.bc',out/'after-present.bc','caller'])
    checks.append(dict(check='present-boundary replacement graph unchanged',result='pass'))
    invoke('present-without-template',args.after,out/'present.o',False,template=out/'missing.bc')
    checks.append(dict(check='present boundary still requires retained-body evidence',result='pass'))
    driver=out/'main.c';driver.write_text('''#include <stdio.h>
extern _Bool caller(unsigned);
int main(void){unsigned count=0;for(unsigned x=0;x<10000;++x)count+=caller(x);count+=caller(0xffffffffu);count+=caller(0xfffffffeu);printf("%u\\n",count);}
''')
    outputs=[]
    for label,unit in [('native','source.bc'),('compiled','after-absent.bc')]:
        run(label+'-build',['clang-18',out/unit,driver,'-o',out/label])
        outputs.append(run(label+'-execute',[out/label]).stdout)
    check('10002 host-native cases including32bit wrap match',outputs[0]==outputs[1] and outputs[0].strip()=='1251')
    with(out/'controls.csv').open('w')as f:
        writer=csv.DictWriter(f,['check','result'],lineterminator='\n');writer.writeheader();writer.writerows(checks)
    print(json.dumps(checks))


if __name__=='__main__':main()
