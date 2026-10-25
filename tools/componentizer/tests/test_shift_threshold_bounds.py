#!/usr/bin/env python3
"""Logical shifts terminate at unsigned thresholds; retain every source effect."""
import argparse
import gzip
import json
from pathlib import Path
import subprocess


def function(name, width, step, *, header=True, opcode='lshr', predicate='ugt', swapped=False, old_test=False):
    ty = 'i' + str(width)
    tested = '%n' if header or old_test else '%next'
    left, right = ('%limit', tested) if swapped else (tested, '%limit')
    test = f'%again = icmp {predicate} {ty} {left}, {right}'
    start = f'br label %loop'
    phis = f'%n = phi {ty} [%input,%entry],[%next,%body]\n %sum = phi i64 [0,%entry],[%added,%body]'
    work = f'%wide = zext {ty} %n to i64' if width < 64 else '%wide = add i64 %n,0'
    work += f'\n %term = add i64 %wide,1\n %added = add i64 %sum,%term\n %next = {opcode} {ty} %n,{step}'
    if header:
        body = f'loop:\n {phis}\n {test}\n br i1 %again,label %body,label %exit\nbody:\n {work}\n br label %loop\nexit:\n ret i64 %sum'
    else:
        phis = phis.replace('%body', '%loop')
        body = f'loop:\n {phis}\n {work}\n {test}\n br i1 %again,label %loop,label %exit\nexit:\n ret i64 %added'
    return f'define i64 @{name}({ty} %input,{ty} %limit) {{\nentry:\n {start}\n{body}\n}}\n'


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--plugin', type=Path, required=True)
    parser.add_argument('--out', type=Path, required=True)
    parser.add_argument('--image', type=Path, help='also compare native and BPF loop effects in KVM')
    parser.add_argument('--libbpf', type=Path, help='static libbpf archive for the optional KVM loader')
    args = parser.parse_args()
    out = args.out.resolve()
    out.mkdir(parents=True, exist_ok=True)
    commands = []
    def run(label, argv):
        argv = list(map(str, argv))
        p = subprocess.run(argv, capture_output=True)
        commands.append(dict(label=label, argv=argv, rc=p.returncode))
        (out/(label+'.log.gz')).write_bytes(gzip.compress(p.stdout+p.stderr))
        (out/'commands.json.gz').write_bytes(gzip.compress(json.dumps(commands).encode()))
        p.check_returncode()
        return p.stdout
    cases = {}
    for width, step in [(8,1),(8,2),(8,3),(8,7),(64,2),(64,17)]:
        for header in [True,False]:
            name = f'shift_{width}_{step}_' + ('header' if header else 'tail')
            cases[name] = (width, step, dict(header=header))
        cases[f'shift_{width}_{step}_rotated'] = (width,step,dict(header=False,old_test=True))
    cases['swapped'] = (8,2,dict(header=True,predicate='ult',swapped=True))
    negatives = dict(signed=(8,2,dict(predicate='sgt')),
        arithmetic=(8,2,dict(opcode='ashr')), zero_shift=(8,0,{}),
        includes_zero=(8,2,dict(predicate='uge')))
    source = 'target triple = "x86_64-pc-linux-gnu"\n' + ''.join(
        function(name, width, step, **options)
        for name,(width,step,options) in {**cases,**negatives}.items())
    (out/'source.ll').write_text(source)
    run('bounds',['opt-18','-load-pass-plugin='+str(args.plugin.resolve()),
        '-passes=function(ebpfos-exact-loop-counts),verify','-S',out/'source.ll','-o',out/'bounded.ll'])
    # The pass must reject the nonterminating controls before an executable
    # diagnostic is run. They are never called by the native comparison.
    import re
    bounded = (out/'bounded.ll').read_text()
    transformed = {m[1] for m in re.finditer(r'^define [^\n]*@(\w+)\([^\n]*\).*?^}', bounded,re.M|re.S)
        if 'halving.iteration' in m[0]}
    assert transformed == set(cases), transformed
    declarations = ''.join(f'extern "C" unsigned long {name}(' +
        ('unsigned char' if width==8 else 'unsigned long') + ', ' +
        ('unsigned char' if width==8 else 'unsigned long') + ');\n'
        for name,(width,_,_) in cases.items())
    calls = ''
    for name,(width,_,_) in cases.items():
        if width==8:
            calls += f'for(unsigned i=0;i<256;i++)for(unsigned j=0;j<256;j++)printf("{name},%u,%u,%lu\\n",i,j,{name}(i,j));\n'
        else:
            calls += f'for(auto i:values)for(auto j:values)printf("{name},%lu,%lu,%lu\\n",i,j,{name}(i,j));\n'
    (out/'oracle.cpp').write_text('#include <cstdio>\n#include <initializer_list>\n'+declarations+
        'int main(){unsigned long values[]={0,1,2,3,7,255,256,1UL<<63,~0UL};\n'+calls+'}\n')
    results=[]
    for label,ir in [('original',out/'source.ll'),('bounded',out/'bounded.ll')]:
        run(label+'-build',['clang++-18','-O1',ir,out/'oracle.cpp','-o',out/label])
        results.append(run(label,[out/label]))
    assert results[0] == results[1]
    summary=dict(positive_loops=len(cases),negative_loops=len(negatives),
        host_return_effect_pairs=results[0].count(b'\n'),KVM=False)
    if args.image:
        import sys
        root=Path(__file__).resolve().parents[3]
        fixture=root/'tools/componentizer/idioms/fixtures'
        run('guest-source',['clang-18','-target','bpf','-D__BPF__','-O2','-g',
            '-x','c','-emit-llvm','-c',fixture/'shift_bounds_control.h','-o',out/'guest.bc'])
        run('guest-bounds',['opt-18','-load-pass-plugin='+str(args.plugin.resolve()),
            '-passes=function(ebpfos-exact-loop-counts),verify',out/'guest.bc','-o',out/'guest-bounded.bc'])
        for label in ['guest','guest-bounded']:
            run(label+'-codegen',['llc-18','-mtriple=bpf','-mcpu=v3','-filetype=obj',out/(label+'.bc'),'-o',out/(label+'.o')])
        run('loader-build',['clang-18','-O2','-static','-I'+str(root/'kernel/tools/lib'),
            '-I'+str(root/'kernel/tools/include'),fixture/'run_shift_bounds.c',
            args.libbpf.resolve() if args.libbpf else '-lbpf','-lelf','-lz','-lzstd','-o',out/'loader'])
        sys.path.insert(0,str(root))
        from runtime.link.pipeline import guest
        files={'loader':out/'loader','before.o':out/'guest.o','after.o':out/'guest-bounded.o'}
        launch=''
        for label in ['before','after']:
            launch+='/bin/busybox timeout 90 /loader /'+label+'.o > /output/'+label+'.stdout 2> /output/'+label+'.stderr\necho $? > /output/'+label+'.rc\n'
        guest(out/'work',out/'kvm',args.image.resolve(),files,launch,'shift-bounds',
              memory_mib=2048,timeout_seconds=240,retire_staging=True)
        for label in ['before','after']:
            logs=out/'kvm/shift-bounds'
            assert gzip.decompress((logs/(label+'.rc.gz')).read_bytes()).strip()==b'0',label
            assert b'native_bpf_pairs,196608' in gzip.decompress((logs/(label+'.stdout.gz')).read_bytes()),label
        summary.update(KVM=True,KVM_native_bpf_pairs=393216)
    (out/'summary.json').write_text(json.dumps(summary)+'\n')
    print(json.dumps(summary))


if __name__=='__main__': main()
