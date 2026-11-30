#!/usr/bin/env python3
"""Six small source controls in one stock KVM guest; no whole-image work."""
import argparse
import json
import re
import shutil
import sys
import tarfile
from pathlib import Path

ROOT = next(p for p in Path(__file__).resolve().parents if (p / 'tools/jobs/__init__.py').is_file())
HERE = Path(__file__).resolve().parent
FIXTURE = HERE / '../call-live-values'
sys.path.insert(0, str(ROOT / 'tools/eval/whole_image'))
import run as wk
LIVE = [4, 16]
MODES = ['opaque', 'visible', 'inlined']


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

    def compile(source, name, defines=()):
        module = work / (name + '.bc')
        invoke(['clang-18', '-target', 'bpf', '-mcpu=v3', '-O2', '-g',
                '-Rpass=inline', '-Rpass-missed=inline', *defines, '-emit-llvm',
                '-c', source, '-o', module], name + '-compile')
        invoke(['llvm-dis-18', module, '-o', '-'], name + '-optimized-ir')
        return module

    invoke(['clang-18', '--version'], 'compiler')
    modules = [compile(FIXTURE / 'globals.bpf.c', 'globals'),
               compile(FIXTURE / 'touch.bpf.c', 'opaque-touch', ['-Dtouch=opaque_touch'])]
    for live in LIVE:
        for mode in MODES:
            name = f'{mode}_{live}'
            defines = [f'-DLIVE={live}', '-DCALLED=1', f'-Dcall_{live}={name}']
            if mode == 'opaque':
                defines += ['-Dtouch=opaque_touch']
                source = FIXTURE / 'work.bpf.c'
            else:
                defines += [f'-Dtouch={mode}_touch_{live}',
                            '-DKEEP_CALL=' + ('1' if mode == 'visible' else '0')]
                source = HERE / 'visible.bpf.c'
            modules.append(compile(source, name, defines))
    invoke(['llvm-link-18', *modules, '-o', work / 'combined.bc'], 'link')
    # Same frontend O2 pipeline for all callers, no further optimizer after
    # linking. The opaque caller gains no body visibility before codegen.
    invoke(['llc-18', '-mtriple=bpf', '-mcpu=v3', '-stack-size-section', '-filetype=obj',
            work / 'combined.bc', '-o', work / 'work.o'], 'bpf-build')
    disassembly = invoke(['llvm-objdump-18', '-dr', work / 'work.o'], 'bpf-disassembly')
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
        for mode in MODES:
            name = f'{mode}_{live}'; prefix = '0.' + name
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
        deltas[live] = {}
        for label, lhs, rhs in [('visibility_saving', 'opaque', 'visible'),
                                ('inlining_saving', 'visible', 'inlined')]:
            values = sorted((row[f'{lhs}_{live}'] - row[f'{rhs}_{live}']) / 1024
                            for row in samples.values())
            if len(values) != 101:
                raise RuntimeError('missing timing samples')
            deltas[live][label] = dict(median=values[50], q25=values[25], q75=values[75],
                                      positive_pairs=sum(value > 0 for value in values))
    spills = {}
    frames = {name: int(size, 16) for name, size in re.findall(
        r'Functions: \[([^\]]+)\]\s+Size: (0x[0-9a-f]+)', stack_sizes)}
    for live in LIVE:
        for mode in MODES:
            name = f'{mode}_{live}'
            body = disassembly.split('<' + name + '>:', 1)[1]
            next_root = re.search(r'\n[0-9a-f]+ <(?:opaque|visible|inlined)_\d+>:', body)
            if next_root:
                body = body[:next_root.start()]
            accesses = [line.split('\t')[-1] for line in body.splitlines() if 'r10 -' in line]
            spills[name] = dict(frame_bytes=frames[name],
                               stores=sum(line.startswith('*(u64 *)(r10') for line in accesses),
                               loads=sum(' = *(u64 *)(r10' in line for line in accesses))
    summary = dict(timings=rows, paired_cycle_savings=deltas, jit=metadata, spills=spills)
    # Compare the emitted caller bytes before relocation, without modifying
    # either object or the stock verifier input.
    def caller_bytes(name):
        body = disassembly.split('<' + name + '>:', 1)[1]
        next_root = re.search(r'\n[0-9a-f]+ <(?:opaque|visible|inlined)_\d+>:', body)
        if next_root:
            body = body[:next_root.start()]
        result = bytearray()
        for line in body.splitlines():
            match = re.match(r'\s*\d+:\t((?:[0-9a-f]{2} ?)+)\t', line)
            if match:
                result.extend(bytes.fromhex(match[1]))
        return bytes(result)
    summary['caller_comparison'] = {
        live: dict(caller_bytes_equal_before_relocation=caller_bytes(f'opaque_{live}') ==
                   caller_bytes(f'visible_{live}'), caller_bytes=len(caller_bytes(f'opaque_{live}')))
        for live in LIVE}
    wk.packed(out / 'results.json.gz', json.dumps(summary, indent=2).encode())
    shutil.rmtree(work)
    print(json.dumps(summary, indent=2))


if __name__ == '__main__':
    main()
