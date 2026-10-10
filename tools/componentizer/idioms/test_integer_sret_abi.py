#!/usr/bin/env python3
"""Check integer hidden-result storage and separately parsed component ABIs."""
import argparse
import json
from pathlib import Path
import re
import subprocess


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ('plugin', 'units', 'linker', 'out'):
        parser.add_argument('--' + name, type=Path, required=True)
    a = parser.parse_args()
    a.out.mkdir(parents=True, exist_ok=True)
    commands = []

    def run(label, argv, failure=False):
        argv = list(map(str, argv))
        p = subprocess.run(argv, capture_output=True, text=True)
        (a.out / (label + '.log')).write_text(p.stdout + p.stderr)
        commands.append(dict(label=label, argv=argv, rc=p.returncode))
        (a.out / 'commands.json').write_text(json.dumps(commands, indent=2) + '\n')
        if failure:
            assert p.returncode and 'component unit source type mismatch: shared' in p.stderr
        else:
            p.check_returncode()
        return p.stdout

    lower = ['opt-18', '-mtriple=bpf', '-load-pass-plugin=' + str(a.plugin.resolve()),
             '-passes=ebpfos-abi-debug,verify']
    record = 'typedef unsigned long long u64; struct result { u64 low, high, extra; }; '
    definition = '__attribute__((noinline)) struct result shared(u64 x) { return (struct result){x,~x,x*3}; } '
    caller = 'u64 caller(u64 x) { struct result p=shared(x); return p.low^p.high^p.extra; } '
    extra = 'struct nine { int v[9]; }; struct nine other(int x) { return (struct nine){{x,x+1,x+2,x+3,x+4,x+5,x+6,x+7,x+8}}; }'
    (a.out / 'source.c').write_text(record + definition + caller + extra)
    run('source', ['clang-18', '-O2', '-g', '-emit-llvm', '-c', a.out / 'source.c', '-o', a.out / 'source.bc'])
    before = run('before', ['llvm-dis-18', a.out / 'source.bc', '-o', '-'])
    assert 'sret(' in before
    run('lower', [*lower, a.out / 'source.bc', '-o', a.out / 'fixed.bc'])
    after = run('after', ['llvm-dis-18', a.out / 'fixed.bc', '-o', '-'])
    assert 'integer_sret_abi shared bytes=24' in (a.out / 'lower.log').read_text()
    assert 'integer_sret_abi other bytes=36' in (a.out / 'lower.log').read_text()
    assert 'sret(' not in after and after.count('!ebpfos.source.value-abi') >= 2
    assert re.search(r'DILocalVariable\(name: "x", arg: 2,', after)
    run('repeat', [*lower, a.out / 'fixed.bc', '-o', a.out / 'twice.bc'])
    twice = run('twice', ['llvm-dis-18', a.out / 'twice.bc', '-o', '-'])
    assert after.splitlines()[1:] == twice.splitlines()[1:]
    run('codegen', ['llc-18', '-mtriple=bpf', '-mcpu=v3', '-filetype=obj', a.out / 'fixed.bc', '-o', a.out / 'fixed.o'])
    run('native-pass', ['opt-18', '-load-pass-plugin=' + str(a.plugin.resolve()),
        '-passes=ebpfos-abi-debug,verify', a.out / 'source.bc', '-o', a.out / 'native-pass.bc'])
    native = run('native-ir', ['llvm-dis-18', a.out / 'native-pass.bc', '-o', '-'])
    assert before.splitlines()[1:] == native.splitlines()[1:]
    exclusions = []
    for name, text in (
        ('wrong-extent', before.replace('size: 192,', 'size: 184,', 1)),
        ('capture', before.replace('noalias nocapture', 'noalias', 1)),
        ('read-result', before.replace('writable writeonly', 'writable', 1)),
    ):
        assert text != before, name
        (a.out / (name + '.ll')).write_text(text)
        run(name, [*lower, a.out / (name + '.ll'), '-o', a.out / (name + '.bc')])
        assert 'integer_sret_abi shared ' not in (a.out / (name + '.log')).read_text(), name
        exclusions.append(name)
    run('strip-debug', ['opt-18', '-strip-debug', a.out / 'source.bc', '-o', a.out / 'no-debug-source.bc'])
    run('no-debug', [*lower, a.out / 'no-debug-source.bc', '-o', a.out / 'no-debug.bc'])
    assert 'integer_sret_abi shared ' not in (a.out / 'no-debug.log').read_text()
    exclusions.append('no-debug')
    negative = '''typedef unsigned long long u64;
struct pointer { u64 x,y; void *p; }; struct pointer pointer(void *p,u64 x){return (struct pointer){x,~x,p};}
struct floating { u64 x,y; double z; }; struct floating floating(double z,u64 x){return (struct floating){x,~x,z};}
struct escaped { u64 x,y,z; }; struct escaped escaped(u64 x){return (struct escaped){x,x,x};}
struct escaped (*address)(u64)=escaped;
'''
    (a.out / 'negative.c').write_text(negative)
    run('negative-source', ['clang-18', '-O2', '-g', '-emit-llvm', '-c', a.out / 'negative.c', '-o', a.out / 'negative.bc'])
    run('negative', [*lower, a.out / 'negative.bc', '-o', a.out / 'negative-fixed.bc'])
    for name in ('pointer', 'floating', 'escaped'):
        assert 'integer_sret_abi ' + name not in (a.out / 'negative.log').read_text()
        exclusions.append(name)
    # Product extraction preserves the real callee's native result description.
    # Both units are parsed and lowered independently, then the real linker
    # checks both logical result layout and explicit physical storage.
    run('extract', [a.units.resolve(), '--input', a.out / 'source.bc', '--out', a.out / 'extracted', '--select=1'])
    run('caller-lower', [*lower, a.out / 'extracted/1.bc', '-o', a.out / 'caller.bc'])
    assert 'integer_sret_abi shared bytes=24' in (a.out / 'caller-lower.log').read_text()
    (a.out / 'members').write_text('caller\nshared\n')
    for name, source in (
        ('matching', record + definition),
        ('logical-mismatch', (record + definition).replace('extra', 'different')),
    ):
        (a.out / (name + '.c')).write_text(source)
        run(name + '-source', ['clang-18', '-O2', '-g', '-emit-llvm', '-c', a.out / (name + '.c'), '-o', a.out / (name + '-source.bc')])
        run(name + '-lower', [*lower, a.out / (name + '-source.bc'), '-o', a.out / (name + '.bc')])
        (a.out / 'units.tsv').write_text('function\tunit\ncaller\tcaller.bc\nshared\t' + name + '.bc\n')
        run(name + '-link', [a.linker.resolve(), '--units', (a.out / 'units.tsv').resolve(), '--members', (a.out / 'members').resolve(),
            '--out', (a.out / (name + '-linked.bc')).resolve(), '--graph', (a.out / (name + '-graph.tsv')).resolve()], failure=name != 'matching')
    original = run('matching-ir', ['llvm-dis-18', a.out / 'matching-source.bc', '-o', '-'])
    physical = original.replace('%struct.result = type { i64, i64, i64 }',
                                '%struct.result = type { i32, i32, i64, i64 }')
    assert physical != original
    (a.out / 'physical-mismatch.ll').write_text(physical)
    run('physical-mismatch-lower', [*lower, a.out / 'physical-mismatch.ll', '-o', a.out / 'physical-mismatch.bc'])
    (a.out / 'units.tsv').write_text('function\tunit\ncaller\tcaller.bc\nshared\tphysical-mismatch.bc\n')
    run('physical-mismatch-link', [a.linker.resolve(), '--units', (a.out / 'units.tsv').resolve(),
        '--members', (a.out / 'members').resolve(), '--out', (a.out / 'physical-mismatch-linked.bc').resolve(),
        '--graph', (a.out / 'physical-mismatch-graph.tsv').resolve()], failure=True)
    summary = dict(integer_sret_sizes=[24, 36], native_abi_unchanged=True,
        idempotent=True, exclusions=exclusions, matching_link=1, incompatible_links_rejected=2,
        parameter_indices_shifted=True, stock_admission_claim=False)
    (a.out / 'summary.json').write_text(json.dumps(summary, indent=2) + '\n')
    print(json.dumps(summary))


if __name__ == '__main__':
    main()
