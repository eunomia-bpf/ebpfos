#!/usr/bin/env python3
"""Private indexed loads retain their selected bytes, without pointer OR."""
import argparse
import ctypes
import json
import random
import re
import subprocess
from pathlib import Path


def main():
    parser = argparse.ArgumentParser(__doc__)
    for name in ('plugin', 'baseline', 'out'):
        parser.add_argument('--' + name, type=Path, required=True)
    a = parser.parse_args(); a.out.mkdir(parents=True, exist_ok=True)
    commands = []

    def run(label, argv):
        argv = list(map(str, argv)); p = subprocess.run(argv, capture_output=True, text=True)
        (a.out / (label + '.log')).write_text(p.stdout + p.stderr)
        commands.append(dict(label=label, argv=argv, rc=p.returncode))
        (a.out / 'commands.json').write_text(json.dumps(commands, indent=2) + '\n')
        p.check_returncode(); return p.stdout

    source = Path(__file__).resolve().parent / 'fixtures/stack_array_reads.c'
    run('source', ['clang-18', '-target', 'bpf', '-O2', '-g', '-emit-llvm', '-c', source,
                   '-o', a.out / 'source.bc'])
    opt = ['opt-18', '-load-pass-plugin=' + str(a.plugin.resolve()), '-passes=ebpfos-abi-debug,verify']
    for name, plugin in [('before', a.baseline), ('after', a.plugin)]:
        run(name, ['opt-18', '-load-pass-plugin=' + str(plugin.resolve()),
                   '-passes=ebpfos-abi-debug,verify', a.out / 'source.bc', '-o', a.out / (name + '.bc')])
        run(name + '-object', ['llc-18', '-mcpu=v3', '-filetype=obj', a.out / (name + '.bc'),
                              '-o', a.out / (name + '.o')])
    before = run('before-ir', ['llvm-dis-18', a.out / 'before.bc', '-o', '-'])
    after = run('after-ir', ['llvm-dis-18', a.out / 'after.bc', '-o', '-'])
    assert 'finite_stack_reads array_selected reads=1' in (a.out / 'after.log').read_text()
    assert 'array.read.value' not in before and 'array.read.value' in after
    run('repeat', [*opt, a.out / 'after.bc', '-o', a.out / 'twice.bc'])
    assert (a.out / 'after.bc').read_bytes() == (a.out / 'twice.bc').read_bytes()
    libraries = []
    for name in ('before', 'after'):
        text = run(name + '-host-ir', ['llvm-dis-18', a.out / (name + '.bc'), '-o', '-'])
        text = re.sub(r'target datalayout = .*\n', '', text).replace('target triple = "bpf"',
                                                                  'target triple = "x86_64-pc-linux-gnu"')
        (a.out / (name + '-host.ll')).write_text(text)
        run(name + '-library', ['clang-18', '-shared', '-fPIC', '-O2', a.out / (name + '-host.ll'),
                               '-o', a.out / (name + '.so')])
        library = ctypes.CDLL(str((a.out / (name + '.so')).resolve()))
        library.array_selected.argtypes = [ctypes.c_uint64, ctypes.c_uint64]
        library.array_selected.restype = ctypes.c_uint32; libraries.append(library)
    rng = random.Random(1071474)
    for _ in range(1024):
        seed = rng.getrandbits(64)
        for index in range(6):
            assert libraries[0].array_selected(index, seed) == libraries[1].array_selected(index, seed)
    ir = 'target triple = "bpf"\ntarget datalayout = "e-p:64:64-i64:64-n32:64"\n'
    for name, count, alloc, address, operation, load in [
        ('selected', 4, '[4 x i32]', '[4 x i32]', 'load', 'i32'),
        ('volatile', 4, '[4 x i32]', '[4 x i32]', 'load volatile', 'i32'),
        ('atomic', 4, '[4 x i32]', '[4 x i32]', 'load atomic', 'i32'),
        ('large', 33, '[33 x i32]', '[33 x i32]', 'load', 'i32'),
        ('multiple', 4, '[4 x i32], i64 2', '[4 x i32]', 'load', 'i32'),
        ('dynamic', 4, '[4 x i32], i64 %index', '[4 x i32]', 'load', 'i32'),
        ('partial', 4, '[4 x i32]', '[4 x i32]', 'load', 'i16'),
        ('view', 4, '[4 x i32]', '[8 x i16]', 'load', 'i16'),
        ('pointers', 4, '[4 x ptr]', '[4 x ptr]', 'load', 'ptr'),
    ]:
        suffix = ' monotonic, align 4' if name == 'atomic' else ''
        ir += f'''define {load} @{name}(i64 %index) {{
  %values = alloca {alloc}, align 16
  %cell = getelementptr {address}, ptr %values, i64 0, i64 %index
  %value = {operation} {load}, ptr %cell{suffix}
  ret {load} %value
}}
'''
    # Only the selected cell is initialized; the lowering must not read any
    # other cell speculatively. The store itself remains unchanged.
    ir = ir.replace('  %value = load i32, ptr %cell\n  ret i32 %value\n}',
                    '  store i32 7, ptr %cell\n  %value = load i32, ptr %cell\n  ret i32 %value\n}', 1)
    (a.out / 'shapes.ll').write_text(ir)
    run('shapes', [*opt, a.out / 'shapes.ll', '-o', a.out / 'shapes.bc'])
    shapes = run('shapes-ir', ['llvm-dis-18', a.out / 'shapes.bc', '-o', '-'])
    selected = shapes.split('@selected(', 1)[1].split('\n}', 1)[0]
    assert selected.count('load i32') == 4 and selected.count('store i32') == 1
    assert 'switch ' in selected and 'phi i32' in selected
    for name in ('volatile', 'atomic', 'large', 'multiple', 'dynamic', 'partial', 'view', 'pointers'):
        body = shapes.split('@' + name + '(', 1)[1].split('\n}', 1)[0]
        assert body.count('load ') == 1 and 'switch ' not in body, name
    run('native-source', ['clang-18', '-O2', '-g', '-emit-llvm', '-c', source,
                         '-o', a.out / 'native.bc'])
    run('native', [*opt, a.out / 'native.bc', '-o', a.out / 'native-fixed.bc'])
    run('native-baseline', ['opt-18', '-passes=verify', a.out / 'native.bc',
                           '-o', a.out / 'native-baseline.bc'])
    assert (a.out / 'native-fixed.bc').read_bytes() == (a.out / 'native-baseline.bc').read_bytes()
    summary = dict(host_pairs=6144, differences=0, selected_load_only=True,
                   exclusions=8, idempotent=True, native_unchanged=True)
    (a.out / 'summary.json').write_text(json.dumps(summary, indent=2) + '\n'); print(json.dumps(summary))


if __name__ == '__main__':
    main()
