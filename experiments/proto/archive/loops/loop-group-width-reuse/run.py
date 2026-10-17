#!/usr/bin/env python3
"""Twelve small group-width/caller-sharing controls, compiled and checked in KVM."""
import argparse
import gzip
import importlib.util
import json
import re
import tarfile
from pathlib import Path
ROOT = next(p for p in Path(__file__).resolve().parents if (p / 'AGENTS.md').is_file())
HERE = Path(__file__).resolve().parent
NAMES = [style + str(n) for n in [1, 2, 4, 8] for style in ['inline', 'eight', 'sixteen']]
spec = importlib.util.spec_from_file_location('wk_prototype_helpers', ROOT / 'experiments/wk-whole-kernel/run.py')
wk = importlib.util.module_from_spec(spec)
spec.loader.exec_module(wk)
from extract import extract


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--out', type=Path, required=True)
    parser.add_argument('--iterations', type=int, default=256)
    args = parser.parse_args()
    out = args.out.resolve()
    out.mkdir(parents=True, exist_ok=False)
    work = out / 'work'; work.mkdir()
    wk.packed(out / 'parameters.json.gz', json.dumps(dict(iterations=args.iterations)).encode())
    def invoke(argv, name):
        rc, raw = wk.invoke(argv, out / (name + '.gz'))
        if rc: raise RuntimeError(raw)
        return raw
    invoke(['clang-18', '--version'], 'compiler')
    for name in ['shared.h', 'globals.bpf.c', 'work.c', 'bench.cpp', 'run.py', 'extract.py']:
        wk.packed(out / (name + '.gz'), (HERE / name).read_bytes())
    modules, native_objects = [], []
    for name in NAMES:
        style = 0 if name.startswith('inline') else 1 if name.startswith('eight') else 2
        callers = int(name[-1])
        module = work / (name + '.bc'); modules.append(module)
        invoke(['clang-18', '-target', 'bpf', '-mcpu=v3', '-O2', '-g', '-emit-llvm',
                f'-DSTYLE={style}', f'-DCALLERS={callers}', f'-DPREFIX={name}_', f'-DITERATIONS={args.iterations}',
                '-c', HERE / 'work.c', '-o', module], name + '-compile')
        invoke(['llvm-dis-18', module, '-o', '-'], name + '-optimized-ir')
        obj = work / (name + '.native.o'); native_objects.append(obj)
        invoke(['clang-18', '-O2', '-g', '-DNATIVE', '-Ddata=native_data',
                f'-DSTYLE={style}', f'-DCALLERS={callers}', f'-DPREFIX={name}_', f'-DITERATIONS={args.iterations}',
                '-c', HERE / 'work.c', '-o', obj], name + '-native-compile')
        invoke(['llvm-objdump-18', '-dr', obj], name + '-native-disassembly')
    globals_module = work / 'globals.bc'; modules.append(globals_module)
    invoke(['clang-18', '-target', 'bpf', '-mcpu=v3', '-O2', '-g', '-emit-llvm',
            f'-DITERATIONS={args.iterations}', '-c', HERE / 'globals.bpf.c', '-o', globals_module], 'globals-compile')
    invoke(['llvm-link-18', *modules, '-o', work / 'combined.bc'], 'link')
    invoke(['llc-18', '-mtriple=bpf', '-mcpu=v3', '-stack-size-section', '-filetype=obj',
            work / 'combined.bc', '-o', work / 'work.o'], 'bpf-build')
    invoke(['llvm-objdump-18', '-dr', work / 'work.o'], 'bpf-disassembly')
    invoke(['llvm-readobj-18', '--stack-sizes', work / 'work.o'], 'bpf-stack-sizes')
    invoke(['clang++-18', '-O2', '-static', '-I', ROOT / 'kernel/tools/lib',
            '-I', ROOT / 'kernel/tools/include', f'-DITERATIONS={args.iterations}', HERE / 'bench.cpp', *native_objects,
            wk.CANONICAL / 'libbpf-current-cc0b.a', '-lelf', '-lz', '-lzstd', '-o', work / 'loader'], 'harness-build')
    for name in NAMES:
        functions = ['entry'] + ['rec' + str(i) for i in range(int(name[-1]))]
        if not name.startswith('inline'): functions.append('body')
        for function in functions:
            invoke(['objdump', '-d', '--disassemble=' + name + '_' + function, work / 'loader'],
                   name + '-linked-native-' + function)
    wk.packed(out / 'loader.gz', (work / 'loader').read_bytes())
    wk.packed(out / 'load-objects/0.o.gz', (work / 'work.o').read_bytes())
    (out / 'kvm').mkdir()
    records = wk.guest(work, out, [0], 'loop-group-width-reuse', 1)
    if 0 not in records or records[0]['rc'] != 0: raise RuntimeError('missing or failed semantic record')
    with tarfile.open(out / 'kvm/loop-group-width-reuse.tar.gz', 'r:gz') as archive:
        contents = {m.name.removeprefix('./'): archive.extractfile(m).read() for m in archive if m.isfile()}
    raw = contents['0.libbpf'].decode()
    wk.packed(out / 'checks.txt.gz', raw.encode())
    metadata, verification = {}, {}
    for name in NAMES:
        prefix = '0.' + name
        meta = json.loads(contents[prefix + '.meta.json']); metadata[name] = meta
        log = contents[prefix + '.verifier'].decode()
        stats = re.findall(r'processed (\d+) insns \(limit (\d+)\) max_states_per_insn (\d+) '
                           r'total_states (\d+) peak_states (\d+) mark_read (\d+)', log)
        verification[name] = dict(statistics=[dict(zip(
            ['processed', 'limit', 'max_states_per_insn', 'total_states', 'peak_states', 'mark_read'],
            map(int, values))) for values in stats],
            safe_globals=re.findall(r"Func#\d+ \('([^']+)'\) is safe", log))
        for fn in meta['functions']:
            path = work / f'{name}-f{fn["index"]}.bin'
            path.write_bytes(contents[prefix + f'.f{fn["index"]}.bin'])
            invoke(['objdump', '-D', '-b', 'binary', '-m', 'i386:x86-64',
                    '--adjust-vma=' + str(fn['address']), path], f'{name}-f{fn["index"]}-jit-disassembly')
    serial = gzip.decompress((out / 'kvm/loop-group-width-reuse.serial.gz').read_bytes()).decode()
    summary = dict(record=records[0], jit=metadata, verification=verification,
        guest_identity=re.findall(r'Linux \([^)]*\) [^\r\n]+', serial),
        scope='twelve toy group-width/caller-sharing controls; no timing or WK admission credit')
    # Logs are already in the compressed complete archive.
    summary['record'].pop('libbpf_log', None); summary['record'].pop('verifier_log', None)
    wk.packed(out / 'results.json.gz', json.dumps(summary, indent=2).encode())
    with tarfile.open(out / 'derived-work.tar.gz', 'w:gz', compresslevel=6) as archive:
        archive.add(work, arcname='work')
    checked = extract(out, None)
    print(json.dumps(dict(guest=checked['guest'], checked_batches=checked['checked_batches'])))


if __name__ == '__main__': main()
