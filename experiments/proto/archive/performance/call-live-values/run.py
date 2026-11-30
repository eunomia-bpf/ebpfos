#!/usr/bin/env python3
"""Ten small fixtures, one stock KVM guest; no canonical IR extraction."""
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
LIVE = [0, 2, 4, 8, 16]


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
    for name in ['globals', 'touch']:
        module = work / (name + '.bc'); modules.append(module)
        invoke(['clang-18', '-target', 'bpf', '-mcpu=v3', '-O2', '-g', '-emit-llvm',
                '-c', HERE / (name + '.bpf.c'), '-o', module], name + '-compile')
    for live in LIVE:
        for called in [0, 1]:
            name = ('call_' if called else 'inline_') + str(live)
            module = work / (name + '.bc'); modules.append(module)
            invoke(['clang-18', '-target', 'bpf', '-mcpu=v3', '-O2', '-g',
                    f'-DLIVE={live}', f'-DCALLED={called}', '-emit-llvm', '-c',
                    HERE / 'work.bpf.c', '-o', module], name + '-compile')
    invoke(['llvm-link-18', *modules, '-o', work / 'combined.bc'], 'link')
    # No optimizing pass after the link: each caller compiled with an opaque
    # effectful declaration. The real callee remains in the same BPF object.
    invoke(['llc-18', '-mtriple=bpf', '-mcpu=v3', '-stack-size-section', '-filetype=obj',
            work / 'combined.bc', '-o', work / 'work.o'], 'bpf-build')
    disassembly = invoke(['llvm-objdump-18', '-dr', work / 'work.o'], 'bpf-disassembly')
    invoke(['llvm-readelf-18', '-s', work / 'work.o'], 'bpf-symbols')
    stack_sizes = invoke(['llvm-readobj-18', '--stack-sizes', work / 'work.o'], 'bpf-stack-sizes')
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
    rows, samples, metadata = [], {}, {}
    for live in LIVE:
        for kind in ['inline', 'call']:
            name = f'{kind}_{live}'; prefix = '0.' + name
            meta = json.loads(contents[prefix + '.meta.json']); metadata[name] = meta
            for fn in meta['functions']:
                path = work / f'{name}-f{fn["index"]}.bin'
                path.write_bytes(contents[prefix + f'.f{fn["index"]}.bin'])
                text = invoke(['objdump', '-D', '-b', 'binary', '-m', 'i386:x86-64',
                               '--adjust-vma=' + str(fn['address']), path],
                              f'{name}-f{fn["index"]}-jit-disassembly')
                if fn['index'] == 0:
                    meta['stack_mode'] = 'private' if '%gs:' in text else 'task'
    for line in raw.splitlines():
        if line.startswith('sample '):
            fields = dict(part.split('=', 1) for part in line.split()[1:])
            samples.setdefault(int(fields['trial']), {})[fields['name']] = int(fields['cycles_entry'])
        elif line.startswith('result '):
            rows.append(dict(part.split('=', 1) for part in line.split()[1:]))
    deltas = {}
    for live in LIVE:
        values = sorted((row[f'call_{live}'] - row[f'inline_{live}']) / 1024
                        for row in samples.values())
        if len(values) != 101:
            raise RuntimeError('missing timing samples')
        deltas[live] = dict(median=values[50], q25=values[25], q75=values[75],
                           positive_pairs=sum(value > 0 for value in values))
    spills = {}
    frames = {name: int(size, 16) for name, size in re.findall(
        r'Functions: \[([^\]]+)\]\s+Size: (0x[0-9a-f]+)', stack_sizes)}
    for live in LIVE:
        for kind in ['inline', 'call']:
            name = f'{kind}_{live}'
            body = disassembly.split('<' + name + '>:', 1)[1]
            next_root = re.search(r'\n[0-9a-f]+ <(?:inline|call)_\d+>:', body)
            if next_root:
                body = body[:next_root.start()]
            accesses = [line.split('\t')[-1] for line in body.splitlines() if 'r10 -' in line]
            spills[name] = dict(frame_bytes=frames[name],
                               stores=sum(line.startswith('*(u64 *)(r10') for line in accesses),
                               loads=sum(' = *(u64 *)(r10' in line for line in accesses))
    summary = dict(timings=rows, paired_extra_cycles=deltas, jit=metadata, spills=spills)
    wk.packed(out / 'results.json.gz', json.dumps(summary, indent=2).encode())
    shutil.rmtree(work)
    print(json.dumps(dict(timings=rows, paired_extra_cycles=deltas), indent=2))


if __name__ == '__main__':
    main()
