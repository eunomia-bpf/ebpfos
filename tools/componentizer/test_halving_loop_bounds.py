#!/usr/bin/env python3
"""Guard obligations and native boundary semantics for the geometric bound."""
import argparse
from pathlib import Path
import subprocess


def function(name, *, guarded=True, adjusted=True, width=64, shift='lshr',
             decrement_two=False, wrong_exit=False, reversed_guard=False):
    ty = f'i{width}'
    condition = 'ne' if reversed_guard else 'eq'
    edges = 'label %loop, label %empty' if reversed_guard else 'label %empty, label %loop'
    entry = f'%zero = icmp {condition} {ty} %initial, 0\n  br i1 %zero, {edges}' if guarded else 'br label %loop'
    if decrement_two:
        step = f'%adjusted = sub {ty} %n, 2'
    elif adjusted:
        step = f'%delta = sext i1 %decrement to {ty}\n  %adjusted = add {ty} %n, %delta'
    else:
        step = f'%adjusted = add {ty} %n, 0'
    operand = '%adjusted' if adjusted or decrement_two else '%n'
    exit_edges = 'label %loop, label %done' if wrong_exit else 'label %done, label %loop'
    return f'''
define i64 @{name}({ty} %initial, i1 %decrement) {{
entry:
  {entry}
loop:
  %n = phi {ty} [ %initial, %entry ], [ %next, %loop ]
  %visits = phi i64 [ 0, %entry ], [ %visited, %loop ]
  %visited = add i64 %visits, 1
  {step}
  %next = {shift} {ty} {operand}, 1
  %end = icmp eq {ty} %next, 0
  br i1 %end, {exit_edges}
done:
  ret i64 %visited
empty:
  ret i64 0
}}
'''


def main():
    parser = argparse.ArgumentParser(__doc__)
    parser.add_argument('--plugin', type=Path, required=True)
    parser.add_argument('--out', type=Path, required=True)
    args = parser.parse_args()
    args.out.mkdir(parents=True, exist_ok=True)
    controls = {
        'positive': {}, 'plain': {'adjusted': False},
        'reversed': {'reversed_guard': True},
        'unguarded': {'guarded': False},
        'step_two': {'decrement_two': True},
        'signed_shift': {'shift': 'ashr'},
        'wrong_exit': {'wrong_exit': True}, 'wide': {'width': 128},
    }
    source = args.out/'source.ll'
    source.write_text('target triple = "x86_64-linux-gnu"\n' +
                      ''.join(function(name, **options) for name, options in controls.items()))
    fixed = args.out/'fixed.ll'
    result = subprocess.run(['opt-18', '-load-pass-plugin='+str(args.plugin.resolve()),
        '-passes=function(ebpfos-exact-loop-counts),verify', '-S', str(source), '-o', str(fixed)],
        capture_output=True, text=True, check=True)
    (args.out/'transform.log').write_text(result.stderr)
    matched = {line.split()[1] for line in result.stderr.splitlines()
               if line.startswith('halving_loop_bound ')}
    assert matched == {'positive', 'plain', 'reversed', 'unguarded'}, result.stderr
    # Initial zero can decrement and wrap on the first iteration. The first
    # shift still removes one bit; the full 64-iteration boundary is required.
    values = [0, 1, 2, 3, 7, 8, 255, 256, (1 << 63), (1 << 64)-1]
    harness = args.out/'control.cpp'
    names = ['positive', 'plain', 'reversed', 'unguarded']
    harness.write_text('#include <cstdio>\n#include <cstdint>\n' +
        ''.join(f'extern "C" uint64_t {name}(uint64_t,bool);\n' for name in names) +
        'int main(){uint64_t values[]={' + ','.join(str(v)+'ULL' for v in values) + '};\n' +
        ''.join(f'for(auto n:values)for(bool d:{{false,true}})printf("{name},%llu,%u,%llu\\n",'
                f'(unsigned long long)n,d,(unsigned long long){name}(n,d));\n' for name in names) +
        'return 0;}\n')
    # Native diagnostics, separate from KVM admission/execution evidence.
    outputs = []
    for name, ir in [('original', source), ('fixed', fixed)]:
        obj = args.out/(name+'.o')
        subprocess.run(['llc-18', '-filetype=obj', str(ir), '-o', str(obj)], check=True)
        binary = args.out/name
        subprocess.run(['clang++-18', '-include', 'initializer_list', str(harness), str(obj),
                        '-o', str(binary)], check=True)
        text = subprocess.check_output([str(binary.resolve())], text=True)
        (args.out/(name+'.csv')).write_text(text)
        outputs.append(text)
    assert outputs[0] == outputs[1]
    for line in outputs[1].splitlines():
        name, n, decrement, actual = line.split(',')
        n, decrement, actual = int(n), int(decrement), int(actual)
        adjusted = name != 'plain' and decrement
        expected = ((n+1).bit_length()-1 if adjusted else n.bit_length()) if n else 0
        if name == 'unguarded' and n == 0:
            expected = 64 if adjusted else 1
        assert actual == expected, line
    print('8 guard controls; 80 native boundary comparisons pass (host diagnostics)')


if __name__ == '__main__':
    main()
