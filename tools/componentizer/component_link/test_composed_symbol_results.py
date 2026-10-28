"""Compose a finite result ABI after separately compiled provider import."""

from pathlib import Path

import argparse

import subprocess

import json

import csv

import re

commands = []

def run(label, argv, fails=False):
    argv = list(map(str, argv))
    result = subprocess.run(argv, capture_output=True, text=True)
    (out / (label + '.log')).write_text(result.stdout + result.stderr)
    commands.append(dict(label=label, argv=argv, rc=result.returncode))
    (out / 'commands.json').write_text(json.dumps(commands, indent=2))
    assert (result.returncode != 0) == fails, (label, result.stderr)
    return result.stdout

source=r'''typedef unsigned long word;
word effects;
char mutable_bytes[32]="mutable source storage";
__attribute__((noinline)) const char *choose(word n){effects+=n;return n&1 ? mutable_bytes+3 : "constant source bytes";}
__attribute__((noinline)) const char *forward(word n){return choose(n);}
__attribute__((noinline)) const char *joined(word n){return n&2 ? forward(n) : "joined source bytes";}
const char *loaded_pointer;
__attribute__((noinline)) const char *loaded(void){return loaded_pointer;}
__attribute__((noinline)) const char *offset(word n){return forward(n)+1;}
__attribute__((noinline)) word observe(word n){const char *a=joined(n),*b=offset(n);word v=0;for(word i=0;i<8;i++)v=v*131+(unsigned char)a[i]+(unsigned char)b[i];return v;}
'''

names=['choose','forward','joined','loaded','offset','observe']

values=[]


def main():
    global args, arm, changed, indices, ir, l, label, line, linker, malformed, n, name, original, out, parser, provider, v, x
    parser = argparse.ArgumentParser()
    for name in ['before-linker', 'after-linker', 'abi', 'units', 'out']:
        parser.add_argument('--' + name, type=Path, required=True)
    args = parser.parse_args()
    out = args.out.resolve()
    out.mkdir(parents=True, exist_ok=True)
    (out/'source.c').write_text(source)
    run('source',['clang-18','-O1','-g','-fno-delete-null-pointer-checks','-emit-llvm','-S',out/'source.c','-o',out/'source.ll'])
    v=(out/'source.ll').read_text()
    v=re.sub(r'^target datalayout = .*$', 'target datalayout = "e-m:e-p:64:64-i64:64-i128:128-n32:64-S128"',v,flags=re.M)
    v=re.sub(r'^target triple = .*$', 'target triple = "bpf"',v,flags=re.M)
    (out/'input.ll').write_text(v)
    run('callee-abi',['opt-18','-load-pass-plugin='+str(args.abi),'-passes=ebpfos-abi-debug,verify',out/'input.ll','-o',out/'provider.bc'])
    run('old-units',[args.units,'--input',out/'input.ll','--out',out/'old-units'])
    run('provider-units',[args.units,'--input',out/'provider.bc','--out',out/'provider-units'])
    indices={arm:{x['function']:x['id']for x in csv.DictReader(open(out/(arm+'-units/functions-0.tsv')),delimiter='\t')}for arm in ['old','provider']}
    (out/'members').write_text('\n'.join(names)+'\n')
    (out/'units.tsv').write_text('function\tunit\n'+''.join(n+'\t'+str(out/('provider-units'if n=='choose'else'old-units')/(indices['provider'if n=='choose'else'old'][n]+'.bc'))+'\n'for n in names))
    (out/'main.c').write_text('#include <stdio.h>\nextern unsigned long effects,observe(unsigned long);int main(void){for(unsigned long n=0;n<1024;n++)printf("%lu:%lu:%lu\\n",n,observe(n*0x9e3779b97f4a7c15UL),effects);}\n')
    for arm in ['before','after']:
     linker=args.before_linker if arm=='before'else args.after_linker;run(arm+'-link',[linker,'--compiled-units','--units',out/'units.tsv','--members',out/'members','--entry','observe','--entry','forward','--entry','joined','--entry','loaded','--entry','offset','--out',out/(arm+'.bc'),'--graph',out/(arm+'.tsv')]);ir=run(arm+'-ir',['llvm-dis-18',out/(arm+'.bc'),'-o','-'])
     for n in ['forward','joined']:
      line=next(l for l in ir.splitlines()if l.startswith('define ')and '@'+n+'('in l);assert ('i32 @'+n+'('in line)==(arm=='after'),(arm,n,line)
     for n in ['loaded','offset']:
      line=next(l for l in ir.splitlines()if l.startswith('define ')and '@'+n+'('in l);assert 'ptr @'+n+'('in line,(arm,n,line)
     run(arm+'-native',['clang-18','-O2','-Wno-override-module','-target','x86_64-linux-gnu',out/(arm+'.bc'),out/'main.c','-o',out/(arm+'.host')]);values.append(run(arm+'-execute',[out/(arm+'.host')]))
    assert values[0] == values[1] and len(values[0].splitlines()) == 1024
    provider = run('provider-ir', ['llvm-dis-18', out/'provider-units'/(indices['provider']['choose']+'.bc'), '-o', '-'])
    for label, malformed in [
        ('outside-object', re.sub(r'(:)\d+;', r'\g<1>999999;', provider)),
        ('missing-object', re.sub(r'"ebpfos.symbol.results"="[^"]*"',
            '"ebpfos.symbol.results"="7:missing:0;"', provider)),
    ]:
        (out/(label+'.ll')).write_text(malformed)
        original = (out/'units.tsv').read_text()
        changed = original.replace(str(out/'provider-units'/
            (indices['provider']['choose']+'.bc')), str(out/(label+'.ll')))
        (out/(label+'.tsv')).write_text(changed)
        run(label, [args.after_linker, '--compiled-units', '--units',
            out/(label+'.tsv'), '--members', out/'members', '--entry', 'observe',
            '--out', out/(label+'.bc'), '--graph', out/(label+'-graph.tsv')], fails=True)
    print('1024 observations; two finite results, two dynamic exclusions, two bad descriptors')
