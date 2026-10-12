#!/usr/bin/env python3
"""Source bitmap/index pairs and counterexamples; host compiler controls."""
import argparse
import json
from pathlib import Path
import subprocess


def expanded(prefix, word, bits, vector=False):
    lines, conditions, weights = [], [], []
    work, count = word, '0'
    for step in (bits >> n for n in range(1, bits.bit_length())):
        mask = (1 << step) - 1
        tag = prefix + str(step)
        lines += [f'%{tag}mask = and i{bits} {work}, {mask}',
                  f'%{tag}zero = icmp eq i{bits} %{tag}mask, 0']
        if vector and step == 1:
            break
        lines += [f'%{tag}shift = lshr i{bits} {work}, {step}',
                  f'%{tag}work = select i1 %{tag}zero, i{bits} %{tag}shift, i{bits} {work}']
        conditions.append('%' + tag + 'zero')
        weights.append(step)
        if not vector:
            lines += [f'%{tag}bit = select i1 %{tag}zero, i{bits} {step}, i{bits} 0',
                      f'%{tag}count = add i{bits} {count}, %{tag}bit']
            count = '%' + tag + 'count'
        work = '%' + tag + 'work'
    if vector:
        lanes = len(conditions)
        previous = 'poison'
        for lane, condition in enumerate(conditions):
            name = '%' + prefix + 'lane' + str(lane)
            lines.append(f'{name} = insertelement <{lanes} x i1> {previous}, i1 {condition}, i64 {lane}')
            previous = name
        constants = ', '.join(f'i{bits} {weight}' for weight in weights)
        lines += [f'%{prefix}choices = select <{lanes} x i1> {previous}, '
                  f'<{lanes} x i{bits}> <{constants}>, <{lanes} x i{bits}> zeroinitializer',
                  f'%{prefix}sum = call i{bits} @llvm.vector.reduce.or.v{lanes}i{bits}('
                  f'<{lanes} x i{bits}> %{prefix}choices)',
                  f'%{prefix}last = and i{bits} {work}, 1',
                  f'%{prefix}raw = or i{bits} %{prefix}sum, %{prefix}last',
                  f'%{prefix}index = xor i{bits} %{prefix}raw, 1']
    else:
        lines.append(f'%{prefix}index = add i{bits} {count}, 0')
    return '\n'.join(lines), '%' + prefix + 'index'


def source(bits=32, shape='intrinsic'):
    if shape == 'intrinsic':
        initial = f'%initial = call i{bits} @llvm.cttz.i{bits}(i{bits} %input, i1 false)'
        following = f'%following = call i{bits} @llvm.cttz.i{bits}(i{bits} %next, i1 false)'
        first, second = '%initial', '%following'
    else:
        initial, first = expanded('initial', '%input', bits, shape == 'vector')
        following, second = expanded('following', '%next', bits, shape == 'vector')
    return f'''declare i{bits} @llvm.cttz.i{bits}(i{bits}, i1 immarg)
declare i{bits} @llvm.ctlz.i{bits}(i{bits}, i1 immarg)
declare i{bits} @llvm.vector.reduce.or.v{bits.bit_length()-2}i{bits}(<{bits.bit_length()-2} x i{bits}>)
@effects = global i{bits} 0
define void @scan(i{bits} %input, i{bits} %other) {{
entry:
 {initial}
 %empty = icmp eq i{bits} %input, 0
 br i1 %empty, label %exit, label %header
header:
 %word = phi i{bits} [%input, %entry], [%next, %header]
 %index = phi i{bits} [{first}, %entry], [{second}, %header]
 store volatile i{bits} %word, ptr @effects
 %bit = shl i{bits} 1, %index
 %complement = xor i{bits} %bit, -1
 %next = and i{bits} %word, %complement
 {following}
 %done = icmp eq i{bits} %next, 0
 br i1 %done, label %exit, label %header
exit:
 ret void
}}
'''


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--plugin', type=Path, required=True)
    parser.add_argument('--out', type=Path, required=True)
    args = parser.parse_args()
    args.out.mkdir(parents=True, exist_ok=True)
    base = source()
    scalar = source(shape='scalar')
    vector = source(shape='vector')
    cases = [('intrinsic32', base, 1), ('intrinsic64', source(64), 1),
             ('scalar32', scalar, 1), ('scalar64', source(64, 'scalar'), 1),
             ('vector32', vector, 1), ('vector64', source(64, 'vector'), 1),
             ('wrong-first-word', base.replace('i32 %input, i1 false', 'i32 %other, i1 false'), 0),
             ('stale-following-word', base.replace('i32 %next, i1 false', 'i32 %input, i1 false'), 0),
             ('wrong-scan', base.replace('call i32 @llvm.cttz', 'call i32 @llvm.ctlz'), 0),
             ('wrong-entry-check', base.replace('icmp eq i32 %input, 0', 'icmp eq i32 %other, 0'), 0),
             ('wrong-backedge-check', base.replace('icmp eq i32 %next, 0', 'icmp eq i32 %word, 0'), 0),
             ('wrong-clear-word', base.replace('and i32 %word, %complement', 'and i32 %other, %complement'), 0),
             ('adds-bit', base.replace('and i32 %word, %complement', 'or i32 %word, %complement'), 0),
             ('wrong-bit-value', base.replace('shl i32 1, %index', 'shl i32 2, %index'), 0),
             ('wrong-complement', base.replace('xor i32 %bit, -1', 'xor i32 %bit, -2'), 0),
             ('undefined-initial-word', base.split('entry:\n')[0]+'entry:\n'+
                 base.split('entry:\n')[1].replace('%input', 'undef'), 0),
             ('poison-initial-word', base.split('entry:\n')[0]+'entry:\n'+
                 base.split('entry:\n')[1].replace('%input', 'poison'), 0),
             ('scalar-wrong-choice', scalar.replace('%initial16zero, i32 %initial16shift, i32 %input',
                 '%initial16zero, i32 %input, i32 %initial16shift'), 0),
             ('scalar-wrong-weight', scalar.replace('%following8zero, i32 8, i32 0',
                 '%following8zero, i32 4, i32 0'), 0),
             ('vector-wrong-weight', vector.replace('<i32 16, i32 8, i32 4, i32 2>',
                 '<i32 16, i32 8, i32 4, i32 4>'), 0),
             ('vector-missing-lane', vector.replace('i1 %following2zero, i64 3',
                 'i1 %following2zero, i64 2'), 0),
             ('vector-missing-complement', vector.replace('%followingindex = xor i32 %followingraw, 1',
                 '%followingindex = add i32 %followingraw, 0'), 0)]
    rows = []
    for name, text, expected in cases:
        before, after = args.out / (name + '.ll'), args.out / (name + '.bc')
        before.write_text(text)
        argv = ['opt-18', '-load-pass-plugin=' + str(args.plugin.resolve()),
                '-passes=ebpfos-lower-cttz,ebpfos-lower-cttz,verify', before, '-o', after]
        result = subprocess.run(list(map(str, argv)), capture_output=True)
        (args.out / (name + '.log')).write_bytes(result.stdout + result.stderr)
        result.check_returncode()
        assert result.stderr.count(b'bitmap_word_bound ') == expected, (name, result.stderr)
        output = subprocess.check_output(['llvm-dis-18', str(after), '-o', '-'])
        assert output.count(b'store volatile ') == 1
        assert (b'bitmap.word.iteration' in output) == bool(expected)
        rows.append(dict(case=name, bounds=expected, source_effects=1, replay_stable=True))
    (args.out / 'summary.json').write_text(json.dumps(rows, indent=2))
    print('BITMAP_WORD_CONTROLS', len(rows))


if __name__ == '__main__':
    main()
