"""Compose real LLVM argument packets with finite static-data results."""

import argparse

import csv

import json

import re

import subprocess

from pathlib import Path

commands=[]

def run(label,argv,fail=False):
    q=subprocess.run(list(map(str,argv)),capture_output=True,text=True)
    (a.out/(label+'.log')).write_text(q.stdout+q.stderr)
    commands.append(dict(label=label,argv=list(map(str,argv)),rc=q.returncode))
    (a.out/'commands.json').write_text(json.dumps(commands,indent=2))
    assert (q.returncode!=0)==fail,(label,q.stdout,q.stderr)
    return q.stdout

source=r'''
typedef unsigned long word;
volatile word effects,choice_effects,choice_bits,observed_identity;
const char witness[16]="external-data";
__attribute__((noinline)) const char *pick(word a,word b,word c,word d,word e,word f) {
 word n=(a*3+b*5+c*7+d*11+e*13+f*17);
 effects=effects*19+n;
 word selector=(n^(n>>11)^(f>>31))&3;choice_bits=selector;
 return selector==3 ? witness : (selector&1 ? "first-packet-result"+2 : (selector&2 ? 0 : "second-packet-result"+3));
}
__attribute__((noinline)) const char *choose(unsigned n,unsigned other) {
 choice_effects=choice_effects*23+n+other;
 return n&1 ? "first-choice" : "second-choice";
}
const char *pointer_input(void *p,word a,word b,word c,word d,word e,word f) {
 return a+b+c+d+e+f ? "pointer-interface" : 0;
}
const char *callback(word a,word b,word c,word d,word e,word f) {
 return a+b+c+d+e+f ? "callback-interface" : 0;
}
const char *(*address)(word,word,word,word,word,word)=callback;
word observe(word n) {
 const char *x=pick(n,n*29,n^31,n+37,n*41,n-43);
 const char *y=choose((unsigned)n,(unsigned)(n>>32));
 observed_identity=x==witness ? 2 : (x!=0);
 word v=x!=0;
 if(x)for(unsigned i=0;i<5;i++)v=v*131+(unsigned char)x[i];
 for(unsigned i=0;i<5;i++)v=v*137+(unsigned char)y[i];
 return v;
}
'''

indices={}

ir={}

harness='#include <stdio.h>\nextern unsigned long observe(unsigned long);extern volatile unsigned long effects,choice_effects,choice_bits,observed_identity;int main(void){for(unsigned long n=0;n<4097;n++){unsigned long x=n*0x9e3779b97f4a7c15UL;unsigned long value=observe(x);printf("%lu:%lu:%lu:%lu:%lu:%lu\\n",x,value,effects,choice_effects,choice_bits,observed_identity);}}\n'

checks=[]

def link(label,caller,provider_map,fail=False):
    table='function\tunit\nobserve\t'+str(caller.resolve())+'\n'+''.join(n+'\t'+str(f.resolve())+'\n'for n,f in provider_map.items())
    (a.out/(label+'.tsv')).write_text(table)
    run(label+'-link',[a.linker.resolve(),'--compiled-units','--units',a.out/(label+'.tsv'),'--members',a.out/'members','--entry','observe','--out',a.out/(label+'.bc'),'--graph',a.out/(label+'-graph.tsv')],fail)
    checks.append(dict(case=label,rejected=fail))
    if not fail:
        run(label+'-verify',['opt-18','-passes=verify',a.out/(label+'.bc'),'-disable-output'])
        run(label+'-object',['llc-18','-mtriple=bpf','-mcpu=v3','-filetype=obj',a.out/(label+'.bc'),'-o',a.out/(label+'.o')])
        run(label+'-host',['clang-18','-O2','-Wno-override-module','-target','x86_64-linux-gnu',a.out/(label+'.bc'),a.out/'host.c','-o',a.out/(label+'.host')])
        assert run(label+'-execute',[a.out/(label+'.host')])==expected

summary=dict(positive_layouts=3,negative_imports=4,pointer_input_preserved=True,idempotent=True,host_pairs=12291)


def main():
    global a, alt, arm, caller, changed, expected, indices, input_file, ir, l, label, legacy, line, n, name, p, plugin, provider, providers, text, x
    p=argparse.ArgumentParser()
    for n in ['before','after','legacy-abi','packets','linker','units','out']:
        p.add_argument('--'+n,type=Path,required=True)
    a=p.parse_args()
    a.out.mkdir(parents=True,exist_ok=True)
    (a.out/'source.c').write_text(source)
    run('source',['clang-18','-target','bpf','-O1','-g','-fno-delete-null-pointer-checks','-emit-llvm','-c',a.out/'source.c','-o',a.out/'source.bc'])
    run('legacy',['opt-18','-load-pass-plugin='+str(a.legacy_abi.resolve()),'-passes=ebpfos-abi-debug,verify',a.out/'source.bc','-o',a.out/'legacy.bc'])
    legacy=run('legacy-ir',['llvm-dis-18',a.out/'legacy.bc','-o','-'])
    alt=legacy
    for name in ['pick','choose']:
        line=next(l for l in alt.splitlines()if l.startswith('define ')and'@'+name+'('in l)
        changed=re.sub(r'(@'+name+r'\(i(?:32|64))([^,%]*)( %0)',r'\1\2 "ebpfos.scalar.index-tail"\3',line)
        assert changed!=line,(name,line)
        alt=alt.replace(line,changed)
    (a.out/'alternate.ll').write_text(alt)
    for arm,plugin,input_file in [('before',a.before,a.out/'legacy.bc'),('after',a.after,a.out/'legacy.bc'),('alternate',a.before,a.out/'alternate.ll')]:
        run(arm,['opt-18','-load-pass-plugin='+str(a.packets.resolve()),'-load-pass-plugin='+str(plugin.resolve()),'-passes=ebpfos-scalar-arg-packets,ebpfos-abi-debug,verify',input_file,'-o',a.out/(arm+'.bc')])
        ir[arm]=run(arm+'-ir',['llvm-dis-18',a.out/(arm+'.bc'),'-o','-'])
        line=next(l for l in ir[arm].splitlines()if l.startswith('define ')and'@pick('in l)
        assert ('i32 @pick('in line)==(arm=='after'),(arm,line)
        line=next(l for l in ir[arm].splitlines()if l.startswith('define ')and'@pointer_input('in l)
        assert 'ptr @pointer_input('in line,line
    for arm in ['legacy','before','after','alternate']:
        run(arm+'-units',[a.units.resolve(),'--input',a.out/(arm+'.bc'),'--out',a.out/(arm+'-units')])
        indices[arm]={x['function']:x['id']for x in csv.DictReader(open(a.out/(arm+'-units/functions-0.tsv')),delimiter='\t')}
    providers={n:a.out/'after-units'/(indices['after'][n]+'.bc')for n in ['pick','choose']}
    (a.out/'members').write_text('observe\npick\nchoose\n')
    (a.out/'host.c').write_text(harness)
    run('native-original',['clang-18','-O2','-Wno-override-module','-target','x86_64-linux-gnu',a.out/'legacy.bc',a.out/'host.c','-o',a.out/'original.host'])
    expected=run('native-original-run',[a.out/'original.host'])
    assert {int(x.split(':')[-2])for x in expected.splitlines()}=={0,1,2,3}
    assert all(int(x.split(':')[-1])==({3:2,2:0}.get(int(x.split(':')[-2]),1))for x in expected.splitlines())
    for arm in ['legacy','before','alternate']:
        caller=a.out/(arm+'-units')/(indices[arm]['observe']+'.bc')
        link(arm,caller,providers)
    provider=run('provider-ir',['llvm-dis-18',providers['pick'],'-o','-'])
    caller=a.out/'legacy-units'/(indices['legacy']['observe']+'.bc')
    for label,text in [
        ('bad-layout',provider.replace('4:i64;','4:i32;')),
        ('bad-index',re.sub(r'"ebpfos.symbol.results"="[^"]*"','"ebpfos.symbol.results"="A4;"',provider)),
        ('missing-data',re.sub(r'"ebpfos.symbol.results"="[^"]*"','"ebpfos.symbol.results"="7:missing:0;"',provider)),
        ('different-source',provider.replace('name: "char", size: 8','name: "char", size: 16')),
    ]:
        assert text!=provider,label
        (a.out/(label+'.ll')).write_text(text)
        run(label+'-parse',['opt-18','-passes=verify',a.out/(label+'.ll'),'-o',a.out/(label+'-provider.bc')])
        link(label,caller,{**providers,'pick':a.out/(label+'-provider.bc')},True)
    run('repeat',['opt-18','-load-pass-plugin='+str(a.after.resolve()),'-passes=ebpfos-abi-debug,verify',a.out/'after.bc','-o',a.out/'twice.bc'])
    run('repeat-diff',['llvm-diff-18',a.out/'after.bc',a.out/'twice.bc'])
    (a.out/'checks.json').write_text(json.dumps(checks,indent=2))
    (a.out/'summary.json').write_text(json.dumps(summary,indent=2))
    print(summary)
