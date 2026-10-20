#!/usr/bin/env python3
"""Retained callback register ABIs survive extraction and ordinary unit joins."""
import argparse
import json
from pathlib import Path
import subprocess
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]/'component_link'))
from test_callback_imports import case


def main():
    p = argparse.ArgumentParser(description=__doc__)
    for name in ['marker', 'plugin', 'previous-plugin', 'units', 'linker', 'out']:
        p.add_argument('--'+name, type=Path, required=True)
    a = p.parse_args(); a.out.mkdir(parents=True, exist_ok=True)
    checks = []; pairs = 0

    def run(argv, accept=True):
        q = subprocess.run(list(map(str, argv)), capture_output=True, text=True)
        receipt = dict(argv=list(map(str, argv)), rc=q.returncode,
                       stdout=q.stdout, stderr=q.stderr)
        assert (q.returncode == 0) == accept, receipt
        return receipt

    for profile in ['unused', 'read', 'write', 'numeric']:
        for mode in ['forward', 'table', 'store', 'returned']:
            d = a.out/(profile+'-'+mode); d.mkdir()
            caller, _, original, shim = case(2, {0}, 32, mode)
            if profile == 'read':
                original = original.replace(' %sum0 = add i64 17, 0',
                    ' %loaded = load i64, ptr %a0\n %sum0 = add i64 17, %loaded')
            elif profile == 'write':
                original = original.replace(' %sum0 =',
                    ' %stored = zext i32 %a1 to i64\n store i64 %stored, ptr %a0\n %sum0 =')
            elif profile == 'numeric':
                original = original.replace(' %sum0 = add i64 17, 0',
                    ' %bits = ptrtoint ptr %a0 to i64\n %low = and i64 %bits, 7\n %sum0 = add i64 17, %low')
            # Keep one common metadata graph while replacing the source import
            # by its actual body. The source callback address remains live.
            body = original.split('!llvm.module.flags', 1)[0].split('define ', 1)[1]
            source = caller.split('!llvm.module.flags', 1)[0]
            source = '\n'.join(l for l in source.splitlines() if not l.startswith('declare !dbg !14'))
            source += '\ndefine '+body+'!llvm.module.flags'+original.split('!llvm.module.flags', 1)[1]
            if profile == 'read':
                source = source.replace('ptr %a0)', 'ptr "ebpfos.address.value"="read" %a0)')
                source = source.replace('ptr %a0,', 'ptr "ebpfos.address.value"="read" %a0,')
            (d/'source.ll').write_text(source)
            run(['llvm-as-18', d/'source.ll', '-o', d/'source.bc'])
            receipt = run(['opt-18', '-load-pass-plugin', a.marker,
                           '-passes=test-source-callable,verify', d/'source.bc', '-o', d/'marked.bc'])
            (d/'mark.json').write_text(json.dumps(receipt, indent=2)+'\n')
            assert 'SOURCE_CALLABLE provider\n' in receipt['stderr']
            run(['opt-18', '-load-pass-plugin', a.marker, '-passes=test-source-callable,verify',
                 d/'marked.bc', '-o', d/'twice.bc'])
            assert (d/'marked.bc').read_bytes() == (d/'twice.bc').read_bytes()
            source_names = ['provider', 'root']+(['get_callback'] if mode == 'returned' else [])
            statuses = {}
            for arm, plugin, source_name in [('before', a.previous_plugin, 'source.bc'),
                                               ('after', a.plugin, 'marked.bc')]:
                w = d/arm
                run([a.units, '--input', d/source_name, '--out', w,
                     '--select-function', ','.join(source_names)])
                import csv
                rows = list(csv.DictReader((w/'functions-0.tsv').open(), delimiter='\t'))
                units = {}
                for row in rows:
                    name = row['function']; output = w/(name+'.bc')
                    run(['opt-18', '-load-pass-plugin', plugin,
                         '-passes=ebpfos-scalar-arg-packets,verify', w/(row['id']+'.bc'), '-o', output])
                    units[name] = output
                (w/'members').write_text('\n'.join(source_names)+'\n')
                (w/'units.tsv').write_text('function\tunit\n'+''.join(
                    name+'\t'+str(path.resolve())+'\n' for name, path in units.items()))
                argv = [a.linker, '--compiled-units', '--units', w/'units.tsv', '--members', w/'members',
                        '--entry', 'root', '--out', w/'joined.bc', '--graph', w/'graph.tsv']
                q = subprocess.run(list(map(str, argv)), capture_output=True, text=True)
                (w/'link.json').write_text(json.dumps(dict(argv=list(map(str, argv)), rc=q.returncode,
                    stdout=q.stdout, stderr=q.stderr), indent=2)+'\n')
                statuses[arm] = q.returncode == 0
                if arm == 'after':
                    assert q.returncode == 0, (profile, mode, q.stderr)
                    run(['opt-18', '-passes=verify', w/'joined.bc', '-disable-output'])
                    run(['llc-18', '-mtriple=bpf', '-mcpu=v3', '-filetype=obj',
                         w/'joined.bc', '-o', w/'joined.o'])
                    run(['llvm-diff-18', w/'provider.bc', w/'joined.bc', 'provider'])
            driver = '''#include <stdio.h>
extern unsigned long root(void *,unsigned long);
int main(void){for(unsigned long i=0;i<257;++i){unsigned long x=i*0x9e3779b97f4a7c15UL;
unsigned long memory=x;void *p=POINTER;unsigned long y=root(p,x);printf("%lu:%lu\\n",y,memory);}return 0;}
'''.replace('POINTER', '&memory' if profile in ['read', 'write'] else '(i&1?&memory:0)')
            (d/'driver.c').write_text(driver); (d/'shim.c').write_text(shim)
            outputs = []
            for label, bitcode in [('source', d/'source.bc'), ('after', d/'after/joined.bc')]:
                run(['clang-18', '-Wno-override-module', '-target', 'x86_64-linux-gnu', '-O2',
                     bitcode, d/'driver.c', d/'shim.c', '-o', d/(label+'.host')])
                outputs.append(run([d/(label+'.host')])['stdout'])
            assert outputs[0] == outputs[1], (profile, mode)
            pairs += 257
            checks.append(dict(profile=profile, mode=mode, before=statuses['before'],
                               after=statuses['after'], host_pairs=257))
    # Retention and metadata witnesses are not callable values. Wider,
    # variadic and non-register interfaces keep their existing ABI rules.
    facts = '''target triple = "bpf"
@hold = global [6 x ptr] [ptr @fixed, ptr @wide, ptr @variadic, ptr @floating, ptr @external, ptr @alias]
@llvm.used = appending global [1 x ptr] [ptr @retained], section "llvm.metadata"
@alias = alias i64 (i64), ptr @aliased
define i64 @fixed(i64 %x) { ret i64 %x }
define i64 @direct(i64 %x) { ret i64 %x }
define i64 @root(i64 %x) { %y=call i64 @direct(i64 %x) ret i64 %y }
define i64 @retained(i64 %x) { ret i64 %x }
define i64 @wide(i64 %a,i64 %b,i64 %c,i64 %d,i64 %e,i64 %f) { ret i64 %f }
define i64 @variadic(i64 %x,...) { ret i64 %x }
define double @floating(double %x) { ret double %x }
declare i64 @external(i64)
define i64 @aliased(i64 %x) { ret i64 %x }
define i64 @metadata_only(i64 %x) { ret i64 %x }
!witness = !{!0}
!0 = !{ptr @metadata_only}
'''
    (a.out/'facts.ll').write_text(facts)
    receipt = run(['opt-18', '-load-pass-plugin', a.marker, '-passes=test-source-callable,verify',
                   a.out/'facts.ll', '-o', a.out/'facts.bc'])
    marked = {line.split(' ', 1)[1] for line in receipt['stderr'].splitlines()
              if line.startswith('SOURCE_CALLABLE ')}
    assert marked == {'fixed', 'aliased'}, marked
    for name in ['fixed', 'aliased', 'direct', 'root', 'retained', 'wide',
                 'variadic', 'floating', 'external', 'metadata_only']:
        checks.append(dict(source_fact=name, retained=name in marked))
    (a.out/'facts.json').write_text(json.dumps(receipt, indent=2)+'\n')
    prepared = a.out/'product-prepare'
    receipt = run([a.units, '--input', a.out/'read-forward/source.bc', '--out', prepared,
                   '--prepare', '--preserve-source-bodies'])
    assert 'SOURCE_CALLABLE_REGISTERS functions=1' in receipt['stderr']
    text = run(['llvm-dis-18', prepared/'linked.bc', '-o', '-'])['stdout']
    assert '"ebpfos.source.callable-registers"' in text
    checks.append(dict(product_preparation=True))
    (a.out/'product-prepare.json').write_text(json.dumps(receipt, indent=2)+'\n')
    summary = dict(controls=len(checks), checks=checks, host_pairs=pairs, kvm=False)
    (a.out/'summary.json').write_text(json.dumps(summary, indent=2)+'\n')
    print(json.dumps(summary))


if __name__ == '__main__':
    main()
