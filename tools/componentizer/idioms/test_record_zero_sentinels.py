#!/usr/bin/env python3
"""Exact wide-zero and NULL sentinels, including live payload uses."""
import argparse
import ctypes
import json
from pathlib import Path
import subprocess


def main():
    p = argparse.ArgumentParser(__doc__)
    p.add_argument('--plugin', type=Path, required=True)
    p.add_argument('--out', type=Path, required=True)
    a = p.parse_args()
    a.out.mkdir(parents=True, exist_ok=True)
    commands = []

    def run(label, argv):
        argv = list(map(str, argv))
        r = subprocess.run(argv, text=True, capture_output=True)
        (a.out / (label + '.log')).write_text(r.stdout + r.stderr)
        commands.append(dict(label=label, argv=argv, rc=r.returncode))
        (a.out / 'commands.json').write_text(json.dumps(commands, indent=2) + '\n')
        r.check_returncode()
        return r.stdout

    text = 'target datalayout = "e-m:e-p:64:64-i64:64-i128:128-n32:64-S128"\ntarget triple = "bpf"\n'
    text += '@marker = internal constant i8 17\n@maybe = extern_weak global i8\n'
    positive, negative = [], []

    def case(name, typ, stop=3, live=False, qualifier='internal constant',
             read='', start=0, step=1, bad=None, equal=False):
        nonlocal text
        record = '{ ' + typ + ', i64 }'
        values = ['@marker' if typ == 'ptr' else str(1 << (int(typ[1:]) - 1))] * 4
        if stop is not None:
            values[stop] = 'null' if typ == 'ptr' else '0'
        if bad:
            values[1] = bad
        rows = ', '.join(record + ' { ' + typ + ' ' + v + ', i64 ' + str(17*i+3) + ' }'
                         for i, v in enumerate(values))
        text += f'@{name}_table = {qualifier} [4 x {record}] [{rows}]\n'
        zero = 'null' if typ == 'ptr' else '0'
        initial = values[start]
        consume = '''  %same = icmp eq ptr %payload, @marker
  %extra = zext i1 %same to i64
  %used = add i64 %value, %extra
''' if live else '  %used = add i64 %value, 0\n'
        phi = f'  %payload = phi ptr [ {initial}, %entry ], [ %tag, %header ]\n' if live else ''
        alignment = 8 if typ == 'ptr' else max(1, int(typ[1:])//8)
        order = ' monotonic' if read == 'atomic ' else ''
        predicate = 'eq' if equal else 'ne'
        targets = 'label %done, label %header' if equal else 'label %header, label %done'
        text += f'''define i64 @{name}(i64 %salt) {{
entry:
  %first = getelementptr {record}, ptr @{name}_table, i64 {start}
  br label %header
header:
  %cursor = phi ptr [ %first, %entry ], [ %next, %header ]
  %sum = phi i64 [ %salt, %entry ], [ %added, %header ]
{phi}  %field = getelementptr {record}, ptr %cursor, i64 0, i32 1
  %value = load i64, ptr %field
{consume}  %added = add i64 %sum, %used
  %next = getelementptr {record}, ptr %cursor, i64 {step}
  %tag = load {read}{typ}, ptr %next{order}, align {alignment}
  %more = icmp {predicate} {typ} %tag, {zero}
  br i1 %more, {targets}
done:
  ret i64 %added
}}
'''

    for typ in ['i8', 'i16', 'i32', 'i64', 'ptr']:
        for stop in [1, 3]:
            name = f'zero_{typ}_{stop}'
            case(name, typ, stop=stop, equal=stop == 1)
            positive.append(name)
    case('live_null', 'ptr', live=True)
    positive.append('live_null')
    controls = dict(mutable=dict(qualifier='internal global'), weak=dict(qualifier='weak constant'),
        external_init=dict(qualifier='internal externally_initialized constant'),
        tls=dict(qualifier='internal thread_local constant'), volatile=dict(read='volatile '),
        atomic=dict(read='atomic '), missing=dict(stop=None), middle=dict(start=1),
        skip=dict(step=2), reverse=dict(start=2, step=-1), poison=dict(bad='poison'),
        undef=dict(bad='undef'), weak_address=dict(bad='@maybe'))
    for suffix, opts in controls.items():
        name = 'keep_' + suffix
        case(name, 'ptr', **opts)
        negative.append(name)
    (a.out / 'source.ll').write_text(text)
    run('assemble', ['llvm-as-18', a.out/'source.ll', '-o', a.out/'source.bc'])
    opt = ['opt-18', '-load-pass-plugin=' + str(a.plugin.resolve()),
           '-passes=ebpfos-constant-table-loads,verify']
    run('lower', [*opt, a.out/'source.bc', '-o', a.out/'fixed.bc'])
    fixed = run('fixed-ir', ['llvm-dis-18', a.out/'fixed.bc', '-o', '-'])
    def body(name):
        return fixed.split('@' + name + '(', 1)[1].split('\n}', 1)[0]
    for name in positive:
        assert 'record.sentinel.more' in body(name), name
    for name in negative:
        assert 'record.sentinel.more' not in body(name), name
        assert 'load ptr' in body(name) or 'load volatile ptr' in body(name) or 'load atomic ptr' in body(name), name
    assert 'load ptr' in body('live_null') and '%payload = phi ptr' in body('live_null')
    assert 'ptrtoint' not in fixed and 'inttoptr' not in fixed
    run('repeat', [*opt, a.out/'fixed.bc', '-o', a.out/'twice.bc'])
    twice = run('repeat-ir', ['llvm-dis-18', a.out/'twice.bc', '-o', '-'])
    assert fixed.splitlines()[1:] == twice.splitlines()[1:]
    libraries = []
    for label in ['source', 'fixed']:
        run(label+'-object', ['llc-18', '-mtriple=x86_64-pc-linux-gnu', '-relocation-model=pic',
            '-filetype=obj', a.out/(label+'.bc'), '-o', a.out/(label+'.o')])
        run(label+'-library', ['clang-18', '-shared', a.out/(label+'.o'), '-o', a.out/(label+'.so')])
        libraries.append(ctypes.CDLL(str((a.out/(label+'.so')).resolve())))
    pairs = 0
    for name in positive:
        for salt in [0, 1, 17, 255, 1 << 32, (1 << 64) - 1]:
            values = []
            for lib in libraries:
                f = getattr(lib, name)
                f.argtypes, f.restype = [ctypes.c_uint64], ctypes.c_uint64
                values.append(f(salt))
            assert values[0] == values[1], (name, salt, values)
            pairs += 1
    run('native-input', ['opt-18', '-mtriple=x86_64-pc-linux-gnu', a.out/'source.bc', '-o', a.out/'native.bc'])
    run('native-preservation', [*opt, a.out/'native.bc', '-o', a.out/'native-fixed.bc'])
    native = run('native-ir', ['llvm-dis-18', a.out/'native.bc', '-o', '-'])
    native_fixed = run('native-fixed-ir', ['llvm-dis-18', a.out/'native-fixed.bc', '-o', '-'])
    assert native.splitlines()[1:] == native_fixed.splitlines()[1:]
    summary = dict(host_pairs=pairs, differences=0, positive=positive, exclusions=negative,
                   live_payload_preserved=True, native_unchanged=True, repeat_stable=True)
    (a.out/'summary.json').write_text(json.dumps(summary, indent=2)+'\n')
    print(json.dumps(summary))


if __name__ == '__main__':
    main()
