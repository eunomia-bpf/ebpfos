#!/usr/bin/env python3
"""Two source variants; stock KVM verifier logs and three execution cohorts."""
import argparse
import json
import re
import shutil
import sys
import tarfile
from pathlib import Path

ROOT = next(p for p in Path(__file__).resolve().parents if (p / 'tools/jobs/__init__.py').is_file())
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT / 'tools/eval/whole_image'))
import run as wk
NAMES = ['inline_cold', 'outlined_cold']


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--out', type=Path, required=True)
    out = parser.parse_args().out.resolve()
    out.mkdir(parents=True, exist_ok=False)
    work = out / 'work'; work.mkdir()

    def invoke(argv, name):
        rc, raw = wk.invoke(argv, out / (name + '.gz'))
        if rc:
            raise RuntimeError(raw)
        return raw

    invoke(['clang-18', '--version'], 'compiler')
    modules = []
    for mode, name in enumerate(NAMES):
        module = work / (name + '.bc'); modules.append(module)
        invoke(['clang-18', '-target', 'bpf', '-mcpu=v3', '-O2', '-g', '-emit-llvm',
                f'-DOUTLINED={mode}', f'-Dentry={name}',
                '-Dhot_work=' + ('outlined_hot' if mode else 'inline_hot'),
                '-Dcold_error=' + ('outlined_error' if mode else 'inline_error'),
                '-c', HERE / 'work.bpf.c', '-o', module], name + '-compile')
        invoke(['llvm-dis-18', module, '-o', '-'], name + '-optimized-ir')
    module = work / 'globals.bc'; modules.append(module)
    invoke(['clang-18', '-target', 'bpf', '-mcpu=v3', '-O2', '-g', '-emit-llvm',
            '-c', HERE / 'globals.bpf.c', '-o', module], 'globals-compile')
    invoke(['llvm-link-18', *modules, '-o', work / 'combined.bc'], 'link')
    invoke(['llc-18', '-mtriple=bpf', '-mcpu=v3', '-stack-size-section', '-filetype=obj',
            work / 'combined.bc', '-o', work / 'work.o'], 'bpf-build')
    invoke(['llvm-objdump-18', '-dr', work / 'work.o'], 'bpf-disassembly')
    stack = invoke(['llvm-readobj-18', '--stack-sizes', work / 'work.o'], 'bpf-stack-sizes')
    invoke(['clang++-18', '-O2', '-static', '-I', ROOT / 'kernel/tools/lib',
            '-I', ROOT / 'kernel/tools/include', HERE / 'bench.cpp',
            wk.CANONICAL / 'libbpf-current-cc0b.a', '-lelf', '-lz', '-lzstd',
            '-o', work / 'loader'], 'harness-build')
    wk.packed(out / 'loader.gz', (work / 'loader').read_bytes())
    wk.packed(out / 'load-objects/0.o.gz', (work / 'work.o').read_bytes())
    (out / 'kvm').mkdir()
    records = wk.guest(work, out, [0], 'timing', 1)
    if 0 not in records or records[0]['rc'] != 0:
        raise RuntimeError('missing or failed timing record')
    with tarfile.open(out / 'kvm/timing.tar.gz', 'r:gz') as archive:
        contents = {m.name.removeprefix('./'): archive.extractfile(m).read()
                    for m in archive if m.isfile()}
    raw = contents['0.libbpf'].decode()
    wk.packed(out / 'timing.txt.gz', raw.encode())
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
            text = invoke(['objdump', '-D', '-b', 'binary', '-m', 'i386:x86-64',
                           '--adjust-vma=' + str(fn['address']), path],
                          f'{name}-f{fn["index"]}-jit-disassembly')
            fn['stack_mode'] = 'private' if '%gs:' in text else 'task'
    rows, samples = [], {}
    for line in raw.splitlines():
        if line.startswith('sample '):
            fields = dict(part.split('=', 1) for part in line.split()[1:])
            samples.setdefault(fields['cohort'], {}).setdefault(int(fields['trial']), {})[
                fields['name']] = int(fields['cycles_entry'])
        elif line.startswith('result '):
            rows.append(dict(part.split('=', 1) for part in line.split()[1:]))
    savings = {}
    for cohort, trials in samples.items():
        values = sorted((row['inline_cold'] - row['outlined_cold']) / 4096 for row in trials.values())
        if len(values) != 101:
            raise RuntimeError('missing timing samples')
        savings[cohort] = dict(median=values[50], q25=values[25], q75=values[75],
                              positive_pairs=sum(value > 0 for value in values))
    frames = {name: int(size, 16) for name, size in re.findall(
        r'Functions: \[([^\]]+)\]\s+Size: (0x[0-9a-f]+)', stack)}
    summary = dict(timings=rows, paired_outlining_saving_cycles=savings, jit=metadata,
                   verification=verification, bpf_stack_bytes=frames)
    wk.packed(out / 'results.json.gz', json.dumps(summary, indent=2).encode())
    shutil.rmtree(work)
    print(json.dumps(summary, indent=2))


if __name__ == '__main__':
    main()
