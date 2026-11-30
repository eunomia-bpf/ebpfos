#!/usr/bin/env python3
"""Eight resident loads of each unchanged source variant in stock KVM."""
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


def describe_jit(text, base, size):
    """Read-only placement/shape report. Exact bytes remain in the guest archive."""
    shape, backedges, private_addresses, map_addresses = [], [], [], []
    for line in text.splitlines():
        fields = line.split('\t')
        if len(fields) < 3 or not re.fullmatch(r'\s*[0-9a-f]+:', fields[0]):
            continue
        address = int(fields[0].strip().rstrip(':'), 16)
        assembly = fields[-1].strip()
        if not assembly:
            continue
        offset = address - base
        branch = re.match(r'(j\w+|call)\s+0x([0-9a-f]+)$', assembly)
        if branch:
            opcode, target = branch.group(1), int(branch.group(2), 16)
            if opcode != 'call' and target < address:
                backedges.append(dict(source_offset=offset, target_offset=target-base,
                                      target_mod_64=target % 64, source_mod_64=address % 64,
                                      opcode=opcode))
            destination = f'offset:{target-base}' if base <= target < base + size else 'external-target'
            assembly = opcode + ' ' + destination
        elif re.match(r'mov\s+\$0x[0-9a-f]+,%r9$', assembly):
            value = int(re.search(r'\$0x([0-9a-f]+)', assembly).group(1), 16)
            private_addresses.append(value)
            assembly = 'mov private-frame-end,%r9'
        elif assembly.startswith('movabs'):
            value = int(re.search(r'\$0x([0-9a-f]+)', assembly).group(1), 16)
            map_addresses.append(value)
            assembly = re.sub(r'\$0x[0-9a-f]+', 'map-address', assembly)
        shape.append([offset, assembly])
    return dict(instruction_shape=shape, loop_backedges=backedges,
                private_frame_addresses=private_addresses, map_addresses=map_addresses)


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
    invoke(['lscpu'], 'host-cpu')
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
    for replica in range(8):
        for name in NAMES:
            label = f'r{replica}.{name}'
            prefix = '0.' + label
            meta = json.loads(contents[prefix + '.meta.json']); metadata[label] = meta
            log = contents[prefix + '.verifier'].decode()
            stats = re.findall(r'processed (\d+) insns \(limit (\d+)\) max_states_per_insn (\d+) '
                               r'total_states (\d+) peak_states (\d+) mark_read (\d+)', log)
            verification[label] = [dict(zip(
                ['processed', 'limit', 'max_states_per_insn', 'total_states', 'peak_states', 'mark_read'],
                map(int, values))) for values in stats]
            for fn in meta['functions']:
                path = work / f'{label}-f{fn["index"]}.bin'
                path.write_bytes(contents[prefix + f'.f{fn["index"]}.bin'])
                text = invoke(['objdump', '-D', '-b', 'binary', '-m', 'i386:x86-64',
                               '--adjust-vma=' + str(fn['address']), '--insn-width=16', path],
                              f'{label}-f{fn["index"]}-jit-disassembly')
                fn.update(describe_jit(text, fn['address'], fn['bytes']))
                fn['stack_mode'] = 'private' if '%gs:' in text else 'task'
                fn['address_mod_64'] = fn['address'] % 64
                fn['address_mod_4096'] = fn['address'] % 4096
    rows, samples = [], {}
    for line in raw.splitlines():
        if line.startswith('sample '):
            fields = dict(part.split('=', 1) for part in line.split()[1:])
            key = (fields['cohort'], int(fields['replica']))
            samples.setdefault(key, {}).setdefault(int(fields['trial']), {})[
                fields['name']] = int(fields['cycles_entry'])
        elif line.startswith('result '):
            rows.append(dict(part.split('=', 1) for part in line.split()[1:]))
    savings = {}
    for (cohort, replica), trials in samples.items():
        values = sorted((row['inline_cold'] - row['outlined_cold']) / 4096 for row in trials.values())
        if len(values) != 101:
            raise RuntimeError('missing timing samples')
        savings[f'{cohort}.r{replica}'] = dict(median=values[50], q25=values[25], q75=values[75],
                                             positive_pairs=sum(value > 0 for value in values))
    frames = {name: int(size, 16) for name, size in re.findall(
        r'Functions: \[([^\]]+)\]\s+Size: (0x[0-9a-f]+)', stack)}
    shapes = {f'{name}.f{index}': len({json.dumps(
        metadata[f'r{replica}.{name}']['functions'][index]['instruction_shape'])
        for replica in range(8)})
        for name, count in [('inline_cold', 2), ('outlined_cold', 3)] for index in range(count)}
    summary = dict(timings=rows, paired_outlining_saving_cycles=savings, jit=metadata,
                   distinct_instruction_shapes=shapes,
                   verification=verification, bpf_stack_bytes=frames)
    wk.packed(out / 'results.json.gz', json.dumps(summary, indent=2).encode())
    shutil.rmtree(work)
    print(json.dumps(summary, indent=2))


if __name__ == '__main__':
    main()
