#!/usr/bin/env python3
"""Native x86 versus LLVM LOCK arithmetic: returned flags and memory together."""
import argparse
import json
import os
import subprocess
from pathlib import Path


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--plugin', type=Path, required=True)
    parser.add_argument('--out', type=Path, required=True)
    args = parser.parse_args()
    out = args.out.resolve()
    out.mkdir(parents=True, exist_ok=True)
    (out / 'table.tsv').write_text('')
    environment = dict(os.environ, P_X86_TABLE=str(out / 'table.tsv'))
    commands = []

    def run(label, argv):
        argv = list(map(str, argv)); commands.append(argv)
        result = subprocess.run(argv, capture_output=True, text=True, env=environment)
        (out / (label + '.log')).write_text(result.stdout + result.stderr)
        (out / 'commands.json').write_text(json.dumps(commands, indent=2) + '\n')
        result.check_returncode()
        return result

    bodies, cases = [], []
    for bits, suffix in ((32, 'l'), (64, 'q')):
        for operation in ('add', 'sub', 'or', 'inc', 'dec'):
            for flag in ('e', 's'):
                name = f'{operation}{bits}_{flag}'
                binary = operation in ('add', 'sub', 'or')
                parameters = f'ptr align {bits // 8} %p' + (f', i{bits} %n' if binary else '')
                operands = f'ptr elementtype(i{bits}) %p' + (f', i{bits} %n' if binary else '') + f', ptr elementtype(i{bits}) %p'
                assembly = f'lock {operation}{suffix} ' + ('$2,$0' if binary else '$0')
                constraints = f'=*m,={{@cc{flag}}},' + ('er,' if binary else '') + '*m,~{memory},~{dirflag},~{fpsr},~{flags}'
                bodies.append(f'define i8 @lift_{name}({parameters}) {{\n'
                    f'%flag = call i8 asm sideeffect "{assembly}", "{constraints}"({operands})\nret i8 %flag\n}}\n')
                cases.append((name, bits, binary))
    source = 'target triple = "x86_64-pc-linux-gnu"\n' + ''.join(bodies)
    (out / 'input.ll').write_text(source)
    (out / 'native.ll').write_text(source.replace('@lift_', '@native_'))
    run('lower', ['opt-18', '-load-pass-plugin=' + str(args.plugin.resolve()),
        '-passes=p-x86-lower,verify', '-S', out / 'input.ll', '-o', out / 'lowered.ll'])
    lowered = (out / 'lowered.ll').read_text()
    assert lowered.count('atomicrmw volatile ') == 20
    assert lowered.count('seq_cst') == 20
    assert 'load volatile' not in lowered and 'store volatile' not in lowered
    assert lowered.count('asm sideeffect "", "~{memory}"') == 40
    assert 'icmp eq' in lowered and 'icmp slt' in lowered
    for arm in ('native', 'lowered'):
        run(arm + '-codegen', ['llc-18', '-mtriple=x86_64-pc-linux-gnu', '-filetype=obj',
            out / (arm + '.ll'), '-o', out / (arm + '.o')])
    run('bpf-codegen', ['llc-18', '-mtriple=bpf', '-mcpu=v3', '-filetype=obj',
        out / 'lowered.ll', '-o', out / 'bpf.o'])
    declarations, checks = [], []
    for name, bits, binary in cases:
        word = 'unsigned' if bits == 32 else 'unsigned long'
        signature = word + '*' + (',' + word if binary else '')
        declarations.append(f'extern unsigned char lift_{name}({signature}), native_{name}({signature});')
        actual = '&a' + (',(' + word + ')operand' if binary else '')
        expected = actual.replace('&a', '&b')
        checks.append(f'{{{word} a=initial,b=initial; unsigned char x=lift_{name}({actual}),y=native_{name}({expected});'
            f'if(a!=b || x!=y){{fprintf(stderr,"{name} initial=%lx operand=%lx mem=%lx/%lx flag=%u/%u\\n",initial,operand,(unsigned long)a,(unsigned long)b,x,y);return 1;}}++comparisons;}}')
    harness = '#include <stdio.h>\n' + '\n'.join(declarations) + '''
static unsigned long seed=0x93427ad8b65dcf01UL;
static unsigned long random_word(void){seed^=seed<<13;seed^=seed>>7;seed^=seed<<17;return seed;}
int main(void){unsigned long comparisons=0;
unsigned long edges[]={0,1,2,0xffffffffUL,0x7fffffffUL,0x80000000UL,0x7fffffffffffffffUL,0x8000000000000000UL,~0UL,~0UL-1};
for(unsigned i=0;i<100100;++i){unsigned long initial=i<100?edges[i/10]:random_word(),operand=i<100?edges[i%10]:random_word();
''' + '\n'.join(checks) + '\n}printf("LOCKED_FLAGS_HOST_PASS comparisons=%lu\\n",comparisons);return 0;}\n'
    (out / 'harness.c').write_text(harness)
    run('host-link', ['clang-18', '-O2', out / 'harness.c', out / 'native.o',
        out / 'lowered.o', '-o', out / 'compare'])
    run('host-compare', [out / 'compare'])
    baseline = bodies[0]
    negatives = {
        'unaligned': baseline.replace('ptr align 4 %p', 'ptr %p'),
        'no_barrier': baseline.replace('~{memory},', ''),
        'wrong_width': baseline.replace('elementtype(i32)', 'elementtype(i64)'),
        'different_address': baseline.replace('i32 %n)', 'i32 %n, ptr %other)').replace('i32 %n, ptr elementtype(i32) %p', 'i32 %n, ptr elementtype(i32) %other'),
        'percpu_without_context': baseline.replace('$2,$0', '$2,%gs:$0'),
        'extra_instruction': baseline.replace('lock addl $2,$0', 'lock addl $2,$0; addl $2,$0'),
        'overflow_flag': baseline.replace('{@cce}', '{@cco}'),
        'subword': baseline.replace('32', '16').replace('align 4', 'align 2').replace('addl', 'addw'),
    }
    for name, body in negatives.items():
        path = out / (name + '.ll'); path.write_text('target triple = "x86_64-pc-linux-gnu"\n' + body)
        run(name, ['opt-18', '-load-pass-plugin=' + str(args.plugin.resolve()),
            '-passes=p-x86-lower,verify', '-S', path, '-o', out / (name + '-out.ll')])
        assert 'lock add' in (out / (name + '-out.ll')).read_text(), name
    summary = dict(shapes=20, negative_controls=len(negatives), host_pairs=2002000,
        stock_admission_claim=False)
    (out / 'summary.json').write_text(json.dumps(summary, indent=2) + '\n')
    print(json.dumps(summary))


if __name__ == '__main__':
    main()
