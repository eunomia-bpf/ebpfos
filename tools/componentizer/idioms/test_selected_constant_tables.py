#!/usr/bin/env python3
"""Selected frozen allocations retain complete modular addresses and exclusions."""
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

    def run(name, argv):
        argv = list(map(str, argv))
        r = subprocess.run(argv, capture_output=True, text=True)
        (a.out / (name + '.log')).write_text(r.stdout + r.stderr)
        commands.append(dict(name=name, argv=argv, rc=r.returncode))
        (a.out / 'commands.json').write_text(json.dumps(commands, indent=2) + '\n')
        r.check_returncode()
        return r.stdout

    source = '''target datalayout = "e-m:e-p:64:64-i64:64-i128:128-n32:64-S128"
target triple = "bpf"
@a = internal constant [4 x i64] [i64 17, i64 31, i64 59, i64 101]
@b = internal constant [3 x i64] [i64 19, i64 37, i64 61]
@rows = internal constant [2 x [2 x i64]] [[2 x i64] [i64 7, i64 11], [2 x i64] [i64 13, i64 23]]
@mutable = internal global [4 x i64] zeroinitializer
@weak = weak constant [4 x i64] zeroinitializer
@late = internal externally_initialized constant [4 x i64] zeroinitializer
@poisoned = internal constant [4 x i64] [i64 1, i64 poison, i64 3, i64 4]
@oversize = internal constant [33 x i64] zeroinitializer
@effects = global i64 0
define i64 @direct(i64 %condition, i64 %index) {
 %c = icmp ne i64 %condition, 0
 %base = select i1 %c, ptr @a, ptr @b
 %p = getelementptr [0 x i64], ptr %base, i64 0, i64 %index
 %v = load i64, ptr %p
 ret i64 %v
}
define i64 @chain(i64 %condition, i64 %row, i64 %column) {
 %c = icmp ne i64 %condition, 0
 %base = select i1 %c, ptr @rows, ptr @a
 %r = getelementptr [2 x [2 x i64]], ptr %base, i64 0, i64 %row
 %p = getelementptr i64, ptr %r, i64 %column
 %v = load i64, ptr %p
 ret i64 %v
}
define i64 @phi_direct(i64 %condition, i64 %index) {
 %c = icmp ne i64 %condition, 0
 br i1 %c, label %left, label %right
left:
 br label %join
right:
 br label %join
join:
 %base = phi ptr [@a, %left], [@b, %right]
 %p = getelementptr [0 x i64], ptr %base, i64 0, i64 %index
 %v = load i64, ptr %p
 ret i64 %v
}
define i64 @produce(i64 %seed) {
 %old = load volatile i64, ptr @effects
 %next = add i64 %old, %seed
 store volatile i64 %next, ptr @effects
 ret i64 %next
}
define i64 @effectful(i64 %seed, i64 %index) {
 %condition = call i64 @produce(i64 %seed)
 %answer = call i64 @phi_direct(i64 %condition, i64 %index)
 ret i64 %answer
}
'''
    source += '''define i64 @keep_phi_dynamic(i1 %c, i64 %index) {
 br i1 %c, label %left, label %right
left:
 %local = getelementptr [4 x i64], ptr @a, i64 0, i64 %index
 br label %join
right:
 br label %join
join:
 %base = phi ptr [%local, %left], [@b, %right]
 %p = getelementptr i64, ptr %base, i64 %index
 %v = load i64, ptr %p
 ret i64 %v
}
define i64 @keep_phi_three(i64 %condition, i64 %index) {
 switch i64 %condition, label %third [i64 0, label %left i64 1, label %right]
left:
 br label %join
right:
 br label %join
third:
 br label %join
join:
 %base = phi ptr [@a, %left], [@b, %right], [@rows, %third]
 %p = getelementptr i64, ptr %base, i64 %index
 %v = load i64, ptr %p
 ret i64 %v
}
'''
    exclusions = ['mutable', 'weak', 'late', 'poisoned', 'oversize', 'unknown', 'volatile', 'atomic']
    for name in exclusions:
        arm = '%foreign' if name == 'unknown' else '@' + name if name not in ['volatile', 'atomic'] else '@b'
        operation = 'load volatile' if name == 'volatile' else 'load atomic' if name == 'atomic' else 'load'
        suffix = ' monotonic, align 8' if name == 'atomic' else ', align 8'
        source += f'''define i64 @keep_{name}(i1 %c, i64 %index, ptr %foreign) {{
 %base = select i1 %c, ptr @a, ptr {arm}
 %p = getelementptr [0 x i64], ptr %base, i64 0, i64 %index
 %v = {operation} i64, ptr %p{suffix}
 ret i64 %v
}}
'''
        source += f'''define i64 @keep_phi_{name}(i1 %c, i64 %index, ptr %foreign) {{
 br i1 %c, label %left, label %right
left:
 br label %join
right:
 br label %join
join:
 %base = phi ptr [@a, %left], [{arm}, %right]
 %p = getelementptr [0 x i64], ptr %base, i64 0, i64 %index
 %v = {operation} i64, ptr %p{suffix}
 ret i64 %v
}}
'''
    (a.out / 'source.ll').write_text(source)
    run('assemble', ['llvm-as-18', a.out / 'source.ll', '-o', a.out / 'source.bc'])
    opt = ['opt-18', '-load-pass-plugin=' + str(a.plugin.resolve()), '-passes=ebpfos-constant-table-loads,verify']
    counts = json.loads(run('lower', [*opt, a.out / 'source.bc', '-o', a.out / 'fixed.bc']))
    assert counts['integer_table_loads'] == 6 and counts['functions'] == 3, counts
    after = run('fixed-ir', ['llvm-dis-18', a.out / 'fixed.bc', '-o', '-'])
    for name in ['direct', 'chain', 'phi_direct']:
        assert 'load ' not in after.split('@' + name + '(', 1)[1].split('\n}', 1)[0]
    for name in exclusions:
        for prefix in ['keep_', 'keep_phi_']:
            body = after.split('@' + prefix + name + '(', 1)[1].split('\n}', 1)[0]
            assert 'load ' in body and 'table.selected.address' not in body, prefix + name
    for name in ['dynamic', 'three']:
        body = after.split('@keep_phi_' + name + '(', 1)[1].split('\n}', 1)[0]
        assert 'load ' in body and 'table.selected.edge' not in body, name
    assert 'call i64 @produce' in after and 'load volatile i64, ptr @effects' in after
    assert not any(json.loads(run('repeat', [*opt, a.out / 'fixed.bc', '-o', a.out / 'twice.bc'])).values())
    twice = run('twice-ir', ['llvm-dis-18', a.out / 'twice.bc', '-o', '-'])
    assert after.splitlines()[1:] == twice.splitlines()[1:]
    libs = []
    for name in ['source', 'fixed']:
        run(name + '-object', ['llc-18', '-mtriple=x86_64-pc-linux-gnu', '-relocation-model=pic', '-filetype=obj', a.out / (name + '.bc'), '-o', a.out / (name + '.o')])
        run(name + '-library', ['clang-18', '-shared', a.out / (name + '.o'), '-o', a.out / (name + '.so')])
        libs.append(ctypes.CDLL(str((a.out / (name + '.so')).resolve())))
    cases = 0
    for condition in [0, 1, -1, 1 << 63]:
        expected = [17, 31, 59, 101] if condition else [19, 37, 61]
        for wrap in [0, 1 << 61, -(1 << 61)]:
            for cell, value in enumerate(expected):
                for lib in libs:
                    for name in ['direct', 'phi_direct']:
                        f = getattr(lib, name); f.argtypes = [ctypes.c_uint64] * 2; f.restype = ctypes.c_uint64
                        assert f(condition, wrap + cell) == value
                cases += 2
        expected = [7, 11, 13, 23] if condition else [17, 31, 59, 101]
        for row in [-3, 0, 1, 4, 1 << 62, -(1 << 62)]:
            for cell, value in enumerate(expected):
                for lib in libs:
                    f = lib.chain; f.argtypes = [ctypes.c_uint64] * 3; f.restype = ctypes.c_uint64
                    assert f(condition, row, cell - 2*row) == value
                cases += 1
    for seed in [0, 1, -1, 17, 31]:
        answers = []
        for lib in libs:
            f = lib.effectful; f.argtypes = [ctypes.c_uint64] * 2; f.restype = ctypes.c_uint64
            answers.append((f(seed, 2), ctypes.c_uint64.in_dll(lib, 'effects').value))
        assert answers[0] == answers[1]
        cases += 1
    run('native', ['opt-18', '-mtriple=x86_64-pc-linux-gnu', a.out / 'source.bc', '-o', a.out / 'native.bc'])
    run('native-after', [*opt, a.out / 'native.bc', '-o', a.out / 'native-after.bc'])
    assert (a.out / 'native.bc').read_bytes() == (a.out / 'native-after.bc').read_bytes()
    (a.out / 'summary.json').write_text(json.dumps(dict(host_pairs=cases, excluded=2*len(exclusions)+2, idempotent=True, native_unchanged=True), indent=2) + '\n')
    print(json.dumps(dict(host_pairs=cases, excluded=2*len(exclusions)+2)))


if __name__ == '__main__':
    main()
