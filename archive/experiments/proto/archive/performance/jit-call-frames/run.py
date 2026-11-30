#!/usr/bin/env python3
"""One small stock KVM load; timing plus read-only exported JIT disassembly."""
import argparse
import json
import shutil
import sys
import tarfile
from pathlib import Path

ROOT = next(p for p in Path(__file__).resolve().parents if (p / 'tools/jobs/__init__.py').is_file())
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT / 'tools/eval/whole_image'))
import run as wk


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
    invoke(['clang-18', '-target', 'bpf', '-mcpu=v3', '-O2', '-g', '-c',
            HERE / 'work.bpf.c', '-o', work / 'work.o'], 'bpf-build')
    invoke(['llvm-objdump-18', '-dr', work / 'work.o'], 'bpf-disassembly')
    invoke(['clang++-18', '-O2', '-static', '-I', ROOT / 'kernel/tools/lib',
            '-I', ROOT / 'kernel/tools/include', HERE / 'bench.cpp',
            wk.CANONICAL / 'libbpf-current-cc0b.a', '-lelf', '-lz', '-lzstd',
            '-o', work / 'loader'], 'harness-build')
    wk.packed(out / 'loader.gz', (work / 'loader').read_bytes())
    wk.packed(out / 'load-objects/0.o.gz', (work / 'work.o').read_bytes())
    (out / 'kvm').mkdir()
    results = wk.guest(work, out, [0], 'timing', 1)
    if 0 not in results or results[0]['rc'] != 0:
        raise RuntimeError('missing or failed timing record')
    with tarfile.open(out / 'kvm/timing.tar.gz', 'r:gz') as archive:
        contents = {m.name.removeprefix('./'): archive.extractfile(m).read()
                    for m in archive if m.isfile()}
    raw = contents['0.libbpf'].decode()
    wk.packed(out / 'timing.txt.gz', raw.encode())
    metadata = {}
    for name in ['inline_work', 'one_call', 'two_calls']:
        prefix = '0.' + name
        meta = json.loads(contents[prefix + '.meta.json'])
        metadata[name] = meta
        for fn in meta['functions']:
            path = work / f'{name}-f{fn["index"]}.bin'
            path.write_bytes(contents[prefix + f'.f{fn["index"]}.bin'])
            invoke(['objdump', '-D', '-b', 'binary', '-m', 'i386:x86-64',
                    '--adjust-vma=' + str(fn['address']), path],
                   f'{name}-f{fn["index"]}-jit-disassembly')
    rows, samples = [], {}
    for line in raw.splitlines():
        if line.startswith('sample '):
            fields = dict(part.split('=', 1) for part in line.split()[1:])
            samples.setdefault(int(fields['trial']), {})[fields['name']] = int(fields['cycles_entry'])
        elif line.startswith('result '):
            rows.append(dict(part.split('=', 1) for part in line.split()[1:]))
    deltas = {}
    for name, lhs, rhs in [('first_call', 'one_call', 'inline_work'),
                           ('second_call', 'two_calls', 'one_call')]:
        values = sorted((row[lhs] - row[rhs]) / 4096 for row in samples.values())
        if len(values) != 101:
            raise RuntimeError('missing timing samples')
        deltas[name] = dict(median=values[50], q25=values[25], q75=values[75],
                            positive_pairs=sum(value > 0 for value in values))
    summary = dict(timings=rows, paired_extra_cycles=deltas, jit=metadata)
    wk.packed(out / 'results.json.gz', json.dumps(summary, indent=2).encode())
    shutil.rmtree(work)
    print(json.dumps(summary, indent=2))


if __name__ == '__main__':
    main()
