#!/usr/bin/env python3
"""Source-width index ABI diagnostics. Whole-image admission belongs to WK."""
import argparse
import csv
import ctypes
import json
from pathlib import Path
import random
import re
import subprocess


def main():
    p = argparse.ArgumentParser(__doc__)
    for name in ('plugin', 'units', 'out'):
        p.add_argument('--' + name, type=Path, required=True)
    a = p.parse_args()
    a.out = a.out.resolve()
    a.out.mkdir(parents=True, exist_ok=True)
    commands = []

    def run(label, argv):
        argv = list(map(str, argv))
        r = subprocess.run(argv, capture_output=True, text=True)
        (a.out / (label + '.log')).write_text(r.stdout + r.stderr)
        commands.append(dict(label=label, argv=argv, rc=r.returncode))
        (a.out / 'commands.json').write_text(json.dumps(commands, indent=2) + '\n')
        r.check_returncode()
        return r.stdout

    source = a.out / 'control.c'
    text = 'typedef unsigned long long word;\nstatic volatile word table[32][4];\n'
    text += 'volatile word effects; void configure(word x) { effects=0; for(unsigned i=0;i<32;i++) for(unsigned j=0;j<4;j++) table[i][j]=x^(i*65537ULL+j*257ULL); }\n'
    for width, ty in ((8, 'unsigned char'), (16, 'unsigned short'), (32, 'unsigned')):
        text += f'__attribute__((noinline)) word index{width}({ty} x, {ty} y) {{ effects++; if(x>31 || y>3) return ~0ULL; return table[x][y]; }}\n'
        text += f'word probe{width}(word x,word y) {{ return index{width}(({ty})x,({ty})y); }}\n'
    text += '__attribute__((noinline)) word escaped(unsigned char x) { if(x>31)return 9; return table[x][0]; }\n'
    text += 'word (*callback)(unsigned char)=escaped;\n'
    text += 'word variable(unsigned char x,unsigned char bound) { if(x>=bound)return 9; return table[x][0]; }\n'
    text += 'word wide(word x) { if(x>31)return 9; return table[x][0]; }\n'
    source.write_text(text)
    original, fixed, twice = [a.out / (x + '.bc') for x in ('source', 'fixed', 'twice')]
    opt = ['opt-18', '-load-pass-plugin=' + str(a.plugin.resolve()),
           '-passes=ebpfos-scalar-arg-packets,verify']
    run('source', ['clang-18', '-target', 'bpf', '-O1', '-g', '-emit-llvm', '-c', source, '-o', original])
    run('lower', [*opt, original, '-o', fixed])
    run('repeat', [*opt, fixed, '-o', twice])
    assert fixed.read_bytes() == twice.read_bytes()
    ir = run('ir', ['llvm-dis-18', fixed, '-o', '-'])
    for width in (8, 16, 32):
        header = next(x for x in ir.splitlines() if x.startswith('define') and f'@index{width}(' in x)
        assert 'ptr nocapture readonly %scalar_tail' in header
        body = ir.split(header, 1)[1].split('\n}', 1)[0]
        assert len(re.findall(r'load i' + str(width) + r',', body)) == 2
        assert 'trunc i64' not in body
    for name in ('escaped', 'variable', 'wide'):
        header = next(x for x in ir.splitlines() if x.startswith('define') and '@' + name + '(' in x)
        assert 'scalar_tail' not in header

    # Existing packets store a full word; big-endian source values live in its
    # low bytes at offsets 7/6/4. Keep this layout when loading narrow fields.
    big = a.out / 'big.bc'
    run('big-source', ['clang-18', '-target', 'bpfeb', '-O1', '-g', '-emit-llvm', '-c', source, '-o', big])
    run('big-lower', [*opt, big, '-o', a.out / 'big-fixed.bc'])
    big_ir = run('big-ir', ['llvm-dis-18', a.out / 'big-fixed.bc', '-o', '-'])
    for width in (8, 16, 32):
        header = next(x for x in big_ir.splitlines() if x.startswith('define') and f'@index{width}(' in x)
        body = big_ir.split(header, 1)[1].split('\n}', 1)[0]
        assert 'getelementptr i8, ptr' in body and f'i32 {8 - width // 8}' in body
        assert len(re.findall(r'load i' + str(width) + r',', body)) == 2
    run('big-codegen', ['llc-18', '-mtriple=bpfeb', '-mcpu=v3', '-filetype=obj',
                        a.out / 'big-fixed.bc', '-o', a.out / 'big.o'])

    # Unchanged public word wrappers exercise the changed private ABI, including
    # source truncation, invalid indices and argument-producing side effects.
    libraries = []
    for label, bc in (('before', original), ('after', fixed)):
        body = run(label + '-ir', ['llvm-dis-18', bc, '-o', '-'])
        body = re.sub(r'target datalayout = .*\n', '', body)
        body = body.replace('target triple = "bpf"', 'target triple = "x86_64-pc-linux-gnu"')
        ll = a.out / (label + '.ll'); ll.write_text(body)
        library = a.out / (label + '.so')
        run(label + '-native-diagnostic', ['clang-18', '-O0', '-shared', '-fPIC', ll, '-o', library])
        libraries.append(ctypes.CDLL(str(library)))
    for lib in libraries:
        lib.configure.argtypes = [ctypes.c_uint64]
        for width in (8, 16, 32):
            f = getattr(lib, 'probe' + str(width))
            f.argtypes = [ctypes.c_uint64, ctypes.c_uint64]; f.restype = ctypes.c_uint64
    values = [0, 1, 3, 4, 7, 31, 32, 63, 127, 128, 255, 256, 65535, 65536,
              (1 << 32) - 1, 1 << 32, 1 << 63, (1 << 64) - 1]
    pairs = [(x, y) for x in values for y in values]
    rng = random.Random(120510)
    pairs += [(rng.getrandbits(64), rng.getrandbits(64)) for _ in range(1024)]
    checked = 0
    for x, y in pairs:
        for width in (8, 16, 32):
            observed = []
            for lib in libraries:
                lib.configure(x ^ y)
                observed.append((getattr(lib, 'probe' + str(width))(x, y),
                                 ctypes.c_uint64.in_dll(lib, 'effects').value))
            assert observed[0] == observed[1], (width, x, y, observed)
            checked += 1

    # Global preparation and extraction must preserve the physical slot choice
    # on both the declaration and its call, even without the callee body.
    prepared, extracted = a.out / 'prepared', a.out / 'extracted'
    run('prepare', [a.units.resolve(), '--prepare', '--input', original, '--out', prepared])
    run('extract', [a.units.resolve(), '--input', prepared / 'linked.bc', '--out', extracted])
    with (extracted / 'functions-0.tsv').open() as f:
        rows = {r['function']: r for r in csv.DictReader(f, delimiter='\t')}
    for width in (8, 16, 32):
        unit = extracted / (rows['probe' + str(width)]['id'] + '.bc')
        lowered = a.out / ('probe' + str(width) + '.bc')
        run('extracted-lower-' + str(width), [*opt, unit, '-o', lowered])
        unit_ir = run('extracted-ir-' + str(width), ['llvm-dis-18', lowered, '-o', '-'])
        declaration = next(x for x in unit_ir.splitlines() if x.startswith('declare') and f'@index{width}(' in x)
        assert 'ptr nocapture readonly' in declaration
        assert 'call i64 @index' + str(width) + '(ptr' in unit_ir

    # Native compilation has no packet ABI change.
    native = a.out / 'native.bc'
    run('native-source', ['clang-18', '-O1', '-g', '-emit-llvm', '-c', source, '-o', native])
    run('native-pass', [*opt, native, '-o', a.out / 'native-fixed.bc'])
    assert native.read_bytes() == (a.out / 'native-fixed.bc').read_bytes()
    summary = dict(host_pairs=checked, differences=0, source_widths=[8, 16, 32],
                   extracted_callers=3, unchanged_controls=3, idempotent=True,
                   native_unchanged=True, big_endian_fields=True,
                   execution='host diagnostic; not KVM evidence')
    (a.out / 'summary.json').write_text(json.dumps(summary, indent=2) + '\n')
    print(json.dumps(summary))


if __name__ == '__main__':
    main()
