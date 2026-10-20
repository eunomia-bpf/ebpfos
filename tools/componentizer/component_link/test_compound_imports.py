#!/usr/bin/env python3
"""Compose erased pointer registers with checked narrow scalar extensions."""
import argparse
import hashlib
import json
from pathlib import Path
import subprocess
from test_callback_imports import case, packet_case


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--linker', type=Path, required=True)
    p.add_argument('--previous-linker', type=Path, required=True)
    p.add_argument('--out', type=Path, required=True)
    a = p.parse_args(); a.out.mkdir(parents=True, exist_ok=True)
    checks = []; pairs = 0; composition_cases = 0

    def run(args, accept=True):
        q = subprocess.run(list(map(str, args)), capture_output=True, text=True)
        receipt = dict(argv=list(map(str, args)), rc=q.returncode, stdout=q.stdout, stderr=q.stderr)
        assert (q.returncode == 0) == accept, receipt
        return receipt

    def link(name, caller, provider, accept=True, tool=None, extra=None):
        d = a.out/name; d.mkdir()
        for label, text in [('caller', caller), ('provider', provider)]:
            (d/(label+'.ll')).write_text(text)
            run(['llvm-as-18', d/(label+'.ll'), '-o', d/(label+'.bc')])
        units = {'root': d/'caller.bc', 'provider': d/'provider.bc'}
        for symbol, text in (extra or {}).items():
            (d/(symbol+'.ll')).write_text(text)
            run(['llvm-as-18', d/(symbol+'.ll'), '-o', d/(symbol+'.bc')])
            units[symbol] = d/(symbol+'.bc')
        (d/'members').write_text('\n'.join(units)+'\n')
        (d/'units.tsv').write_text('function\tunit\n'+''.join(
            symbol+'\t'+str(path.resolve())+'\n' for symbol, path in units.items()))
        receipt = run([tool or a.linker, '--compiled-units', '--units', d/'units.tsv',
                       '--members', d/'members', '--entry', 'root', '--out', d/'joined.bc',
                       '--graph', d/'graph.tsv'], accept)
        (d/'receipt.json').write_text(json.dumps(receipt, indent=2)+'\n')
        checks.append(dict(case=name, accepted=accept))
        return d

    driver = '''#include <stdio.h>
#include <stdint.h>
extern unsigned long root(void *,unsigned long);
int main(void) { const unsigned long fixed[]={0,2,~0UL,1,0x80000000UL,0xffffffffUL,1UL<<32,1UL<<63};
unsigned long p=0;for(unsigned long i=0;i<257;i++) {
unsigned long x=i<8?fixed[i]:i*0x9e3779b97f4a7c15UL;
printf("%lu:%lu:%lu\\n",i,root(i&1?&p:0,x),p); }return 0; }
'''
    shapes = []
    for extension in ['zeroext', 'signext']:
        for mode in ['forward', 'table', 'store', 'returned', 'direct']:
            caller, provider, original, shim = case(2, {0}, 32, mode)
            if mode == 'direct':
                caller = caller.replace(' %r = call i64 @invoke(ptr @provider, ptr %p, i64 %x)',
                                        ' %n = trunc i64 %x to i32\n %r = call i64 @provider(ptr %p, i32 %n)')
            caller = caller.replace('@provider(ptr, i32)', '@provider(ptr, i32 '+extension+')')
            shapes.append((extension+'-'+mode, caller, provider, original, shim))
    caller, provider, original, shim = case(2, {0}, 32)
    def boolean(text):
        body, metadata = text.split('!llvm.module.flags', 1)
        return body.replace('i32', 'i1')+'!llvm.module.flags'+metadata.replace(
            'name: "unsigned int", size: 32, encoding: DW_ATE_unsigned',
            'name: "_Bool", size: 8, encoding: DW_ATE_boolean')
    shapes.append(('boolean', boolean(caller).replace('@provider(ptr, i1)', '@provider(ptr, i1 zeroext)'),
                   boolean(provider), boolean(original), shim.replace('unsigned int', '_Bool')))
    for number, registers in enumerate([(0,1,2,3), (4,1,0,5)]):
        caller, provider, original, shim = packet_case(registers, 32)
        caller = caller.replace('@provider(ptr, i32,', '@provider(ptr, i32 zeroext,')
        shapes.append(('packet-'+str(number), caller, provider, original, shim))
    for name, caller, provider, original, shim in shapes:
        d = link(name, caller, provider)
        run(['opt-18', '-passes=verify', d/'joined.bc', '-disable-output'])
        run(['llc-18', '-mtriple=bpf', '-mcpu=v3', '-filetype=obj', d/'joined.bc', '-o', d/'joined.o'])
        run(['llvm-diff-18', d/'provider.bc', d/'joined.bc', 'provider'])
        (d/'original.ll').write_text(original); (d/'driver.c').write_text(driver); (d/'shim.c').write_text(shim)
        run(['llvm-as-18', d/'original.ll', '-o', d/'original.bc'])
        run(['llvm-link-18', d/'caller.bc', d/'original.bc', '-o', d/'reference.bc'])
        outputs = []
        for arm in ['reference', 'joined']:
            run(['clang-18', '-O2', '-Wno-override-module', '-target', 'x86_64-linux-gnu',
                 d/(arm+'.bc'), d/'driver.c', d/'shim.c', '-o', d/arm])
            outputs.append(run([d/arm])['stdout'])
        assert outputs[0] == outputs[1], name
        pairs += 257
        (d/'host.json').write_text(json.dumps(dict(pairs=257, equal=True,
            sha256=hashlib.sha256(outputs[0].encode()).hexdigest()))+'\n')
        link('previous-'+name, caller, provider, False, a.previous_linker)
    caller, provider, _, _ = case(2, {0}, 32)
    caller = caller.replace('@provider(ptr, i32)', '@provider(ptr, i32 zeroext)')
    # A scalar import can precede the callback restoration or follow the
    # restored pointer definition. Keep its real argument-producing call.
    for scalar_name in ['aa_scalar', 'zz_scalar']:
        scalar = ('target triple = "bpf"\ntarget datalayout = "e-m:e-p:64:64-i64:64-i128:128-n32:64-S128"\n'
                  'define i64 @'+scalar_name+'(i64 %word, i32 %x) {\n'
                  ' %produced=call i64 @produce(i64 %word)\n'
                  ' %r=call i64 @provider(i64 %produced,i32 %x)\n ret i64 %r }\n'
                  'declare i64 @produce(i64)\n'
                  'declare !dbg !19 !ebpfos.source.value-abi !13 i64 @provider(i64,i32 zeroext)\n')
        scalar += provider[provider.index('!llvm.module.flags'):]
        scalar += '\n!19 = !DISubprogram(name: "provider", scope: !3, file: !3, line: 1, type: !16, flags: DIFlagPrototyped, spFlags: 0)\n'
        d = link('composition-'+scalar_name, caller, provider, extra={scalar_name: scalar})
        run(['opt-18', '-passes=verify', d/'joined.bc', '-disable-output'])
        run(['llc-18', '-mtriple=bpf', '-mcpu=v3', '-filetype=obj', d/'joined.bc', '-o', d/'joined.o'])
        run(['llvm-diff-18', d/'provider.bc', d/'joined.bc', 'provider'])
        shim = case(2, {0}, 32)[3]+'\nunsigned produced_count; unsigned long produce(unsigned long x) { ++produced_count;return x; }\n'
        (d/'shim.c').write_text(shim)
        (d/'driver.c').write_text('extern unsigned long '+scalar_name+'(unsigned long,unsigned int);extern unsigned produced_count;'
            'int main(void){for(unsigned long i=0;i<257;i++){unsigned int x=(unsigned int)(i*0x9e3779b97f4a7c15UL);'
            'produced_count=0;if('+scalar_name+'(~i,x)!=17UL+x || produced_count!=1)return 1;}return 0;}\n')
        run(['clang-18', '-O2', '-Wno-override-module', '-target', 'x86_64-linux-gnu',
             d/'joined.bc', d/'driver.c', d/'shim.c', '-o', d/'host'])
        run([d/'host']); composition_cases += 257
    negatives = {
        'observed': provider.replace(' %sum0 =', ' %observed = icmp eq i64 %a0, 0\n %sum0 ='),
        'provider-extension': provider.replace('i32 %a1)', 'i32 signext %a1)'),
        'physical-witness': provider.replace('__ebpfos_unused_argument', 'unproved_word'),
        'source-layout': provider.replace('name: "record", file: !3, size: 64', 'name: "record", file: !3, size: 128'),
        'native-provider': provider.replace(' !dbg !15', ' section ".ksyms" !dbg !15', 1),
        'result-extension': provider.replace('define i64 @provider', 'define zeroext i64 @provider'),
    }
    for name, other in negatives.items():
        link(name, caller, other, False)
    link('native-import', caller.replace('@provider(ptr, i32 zeroext)', '@provider(ptr, i32 zeroext) section ".ksyms"'), provider, False)
    link('storage-contract', caller.replace('@provider(ptr, i32 zeroext)', '@provider(ptr byref(i64), i32 zeroext)'), provider, False)
    summary = dict(controls=len(checks), positive_shapes=len(shapes), host_pairs=pairs,
                   composition_cases=composition_cases, checks=checks, kvm=False)
    (a.out/'summary.json').write_text(json.dumps(summary, indent=2)+'\n')
    print(json.dumps({k:v for k,v in summary.items() if k!='checks'}))


if __name__ == '__main__':
    main()
