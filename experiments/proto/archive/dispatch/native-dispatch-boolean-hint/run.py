#!/usr/bin/env python3
"""Measure a Boolean hot-target guard and its probability hint in native KVM."""
import argparse
import gzip
import importlib.util
import json
import re
import tarfile
from pathlib import Path
from extract import extract

ROOT = next(p for p in Path(__file__).resolve().parents if (p / 'AGENTS.md').is_file())
HERE = Path(__file__).resolve().parent
STYLES = ['inline', 'shared']
DISPATCHES = ['tree', 'guard', 'hint']
spec = importlib.util.spec_from_file_location('wk_native_transport', ROOT / 'experiments/wk-whole-kernel/run.py')
wk = importlib.util.module_from_spec(spec)
spec.loader.exec_module(wk)


def entry_text(disassembly):
    instructions, relocations = {}, []
    for line in disassembly.splitlines():
        match = re.match(r'^\s*([0-9a-f]+):\s+((?:[0-9a-f]{2}\s+)+)', line)
        if match:
            start = int(match[1], 16)
            for offset, byte in enumerate(bytes.fromhex(match[2])):
                assert start + offset not in instructions
                instructions[start + offset] = byte
        match = re.match(r'^\s*([0-9a-f]+):\s+(R_\S+)\s+(\S+)', line)
        if match: relocations.append((int(match[1], 16), match[2], match[3]))
    assert sorted(instructions) == list(range(len(instructions)))
    return bytes(instructions[i] for i in range(len(instructions))), relocations


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--out', type=Path, required=True)
    args = parser.parse_args()
    out = args.out.resolve(); out.mkdir(parents=True, exist_ok=False)
    work = out / 'work'; work.mkdir()
    wk.packed(out / 'parameters.json.gz', json.dumps(dict(iterations=256, trials=101, warmups=4,
        counts=[0, 112], dispatches=DISPATCHES, styles=STYLES, distributions=['hot0', 'hot7'],
        target_counts={'hot0': [228]+[4]*7, 'hot7': [4]*7+[228]}, bpf_loads=0, jump_tables=False, expected_target=0, probability=0.890625)).encode())
    def invoke(argv, name):
        rc, raw = wk.invoke(argv, out / (name + '.gz'))
        if rc: raise RuntimeError(raw)
        return raw
    invoke(['clang-18', '--version'], 'compiler')
    for name in ['shared.h', 'bodies.c', 'entries.c', 'bench.cpp', 'run.py', 'extract.py']:
        wk.packed(out / (name + '.gz'), (HERE / name).read_bytes())
    objects, ir_rows, frontend_rows, texts = [], [], [], {}
    for index, style in enumerate(STYLES):
        obj = work / (style + '.bodies.o'); objects.append(obj)
        invoke(['clang-18', '-O2', '-g', '-Ddata=native_data', f'-DSTYLE={index}', f'-DPREFIX={style}_',
                '-c', HERE / 'bodies.c', '-o', obj], style + '-body-build')
        invoke(['llvm-objdump-18', '-dr', obj], style + '-body-disassembly')
        for dispatch in DISPATCHES:
            name = dispatch + '_' + style; entry_obj = work / (name + '.entry.o'); objects.append(entry_obj)
            flags = ['-fno-jump-tables', '-DMODE=' + str(DISPATCHES.index(dispatch))]
            invoke(['clang-18', '-O2', '-g', *flags, '-Ddata=native_data', f'-DPREFIX={style}_',
                    f'-DENTRY={name}_entry', '-c', HERE / 'entries.c', '-o', entry_obj], name + '-entry-build')
            dump = invoke(['llvm-objdump-18', '-dr', entry_obj], name + '-entry-disassembly')
            texts[(style, dispatch)] = entry_text(dump)
            ir = invoke(['clang-18', '-O2', '-g', *flags, '-Ddata=native_data', f'-DPREFIX={style}_',
                         f'-DENTRY={name}_entry', '-S', '-emit-llvm', HERE / 'entries.c', '-o', '-'], name + '-optimized-ir')
            weights = re.findall(r'!\{!"branch_weights", ([^}]+)\}', ir)
            ir_rows.append(dict(entry=name + '_entry', dispatch=dispatch, style=style,
                                switches=len(re.findall(r'^\s*switch ', ir, re.M)), profile_weights=';'.join(weights)))
            frontend = invoke(['clang-18', '-O2', '-g', *flags, '-Ddata=native_data', f'-DPREFIX={style}_',
                         f'-DENTRY={name}_entry', '-Xclang', '-disable-llvm-passes', '-S', '-emit-llvm',
                         HERE / 'entries.c', '-o', '-'], name + '-frontend-ir')
            calls = re.findall(r'\bcall[^\n]*@llvm\.expect\.with\.probability[^\n]*', frontend)
            frontend_rows.append(dict(entry=name + '_entry', dispatch=dispatch, style=style, host_build_rc=0,
                expect_calls=len(calls), probability_values=';'.join(re.findall(r'double ([^,)]+)', '\n'.join(calls)))))
    invoke(['clang++-18', '-O2', '-static', HERE / 'bench.cpp', *objects, '-o', work / 'loader'], 'harness-build')
    symbols = invoke(['nm', '-S', '--defined-only', '--radix=d', work / 'loader'], 'native-symbols')
    invoke(['readelf', '-h', work / 'loader'], 'native-elf-header')
    functions = []
    for line in symbols.splitlines():
        parts = line.split()
        if len(parts) != 4: continue
        address, size, kind, name = parts
        if not re.fullmatch(r'((tree|guard|hint)_(inline|shared)_entry|(inline|shared)_rec[0-7]|shared_group8)', name): continue
        disassembly = invoke(['objdump', '-d', '--disassemble=' + name, work / 'loader'], 'native-' + name)
        instructions = []
        for text in disassembly.splitlines():
            match = re.match(r'^\s*[0-9a-f]+:\s+(?:[0-9a-f]{2}\s+)+\s*([a-z][a-z0-9]*)\s*(.*)$', text)
            if match: instructions.append(match.groups())
        calls = [operand for opcode, operand in instructions if opcode.startswith('call')]
        functions.append(dict(name=name, address=int(address), bytes=int(size),
            role='entry' if name.endswith('_entry') else 'group' if name.endswith('_group8') else 'recurrence',
            style='shared' if 'shared' in name else 'inline',
            dispatch=name.split('_')[0] if name.endswith('_entry') else 'common',
            direct_calls=sum(not operand.startswith('*') for operand in calls),
            indirect_jumps=sum(opcode.startswith('jmp') and operand.startswith('*') for opcode, operand in instructions),
            conditional_branches=sum(opcode.startswith('j') and not opcode.startswith('jmp') for opcode, _ in instructions),
            pushes=sum(opcode.startswith('push') for opcode, _ in instructions),
            pops=sum(opcode.startswith('pop') for opcode, _ in instructions),
            call_targets=[operand.split('<', 1)[-1].rstrip('>') for operand in calls]))
    wk.packed(out / 'loader.gz', (work / 'loader').read_bytes())
    # Only a native ELF carrier for the shared transport's argv[1]; the benchmark ignores it.
    wk.packed(out / 'load-objects/0.o.gz', (work / 'inline.bodies.o').read_bytes())
    (out / 'kvm').mkdir()
    records = wk.guest(work, out, [0], 'native-dispatch-boolean-hint', 1)
    if 0 not in records or records[0]['rc'] != 0: raise RuntimeError('missing or failed native timing record')
    with tarfile.open(out / 'kvm/native-dispatch-boolean-hint.tar.gz', 'r:gz') as archive:
        contents = {m.name.removeprefix('./'): archive.extractfile(m).read() for m in archive if m.isfile()}
    raw = contents['0.libbpf'].decode()
    wk.packed(out / 'timing.txt.gz', raw.encode())
    serial = gzip.decompress((out / 'kvm/native-dispatch-boolean-hint.serial.gz').read_bytes()).decode()
    code_rows = []
    for style in STYLES:
        for left, right in [("guard", "tree"), ("hint", "guard"), ("hint", "tree")]:
            lb, lr = texts[(style, left)]; rb, rr = texts[(style, right)]
            code_rows.append(dict(style=style, comparison=left + "_minus_" + right,
                left_text_bytes=len(lb), right_text_bytes=len(rb), equal_unlinked_text=int(lb == rb),
                left_relocations=len(lr), right_relocations=len(rr), equal_relocations=int(lr == rr)))
    summary = dict(record=records[0], functions=functions, ir=ir_rows, frontend=frontend_rows, code=code_rows,
        guest_identity=re.findall(r'Linux \([^)]*\) [^\r\n]+', serial),
        timer_lines=[line for line in raw.splitlines() if line.startswith('timer ')],
        scope='native user-space dispatch entries with common recurrence bodies; no BPF load, verifier or kernel-function speed claim')
    summary['record'].pop('libbpf_log', None); summary['record'].pop('verifier_log', None)
    wk.packed(out / 'results.json.gz', json.dumps(summary, indent=2).encode())
    with tarfile.open(out / 'derived-work.tar.gz', 'w:gz', compresslevel=6) as archive:
        archive.add(work, arcname='work')
    checked = extract(out, None)
    print(json.dumps(dict(guest=checked['guest'], checked_batches=checked['checked_batches'])))


if __name__ == '__main__': main()
