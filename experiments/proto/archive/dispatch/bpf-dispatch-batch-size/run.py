#!/usr/bin/env python3
"""Compare three runtime batch lengths on the same loaded BPF dispatch."""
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
NAMES = [dispatch + '_' + style for style in STYLES for dispatch in DISPATCHES]
spec = importlib.util.spec_from_file_location('wk_boolean_transport', ROOT / 'experiments/wk-whole-kernel/run.py')
wk = importlib.util.module_from_spec(spec)
spec.loader.exec_module(wk)


def entry_text(disassembly):
    """BPF instruction addresses are decimal slots; relocations are hex byte offsets."""
    instructions, relocations = {}, []
    for line in disassembly.splitlines():
        match = re.match(r'^\s*([0-9]+):\s+((?:[0-9a-f]{2}\s+)+)', line)
        if match:
            start = int(match[1]) * 8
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
    wk.packed(out / 'parameters.json.gz', json.dumps(dict(batch_sizes=[64,128,256], base_records=64, counts=[0,112], trials=101, warmups=4, warmup_batch=256, permutation_seed=0x72616e646f6d0601,
        dispatches=DISPATCHES, styles=STYLES, distributions=['hot0', 'hot7'],
        base_target_counts={'hot0': [57]+[1]*7, 'hot7': [1]*7+[57]},
        expected_target=0, probability=0.890625, timing=True)).encode())
    def invoke(argv, name):
        rc, raw = wk.invoke(argv, out / (name + '.gz'))
        if rc: raise RuntimeError(raw)
        return raw
    invoke(['clang-18', '--version'], 'compiler')
    for name in ['shared.h', 'globals.bpf.c', 'bodies.c', 'entries.c', 'bench.cpp', 'run.py', 'extract.py']:
        wk.packed(out / (name + '.gz'), (HERE / name).read_bytes())
    modules, native_objects, ir_rows, frontend_rows, texts = [], [], [], [], {}
    for index, style in enumerate(STYLES):
        module = work / (style + '.bodies.bc'); modules.append(module)
        body_flags = [f'-DSTYLE={index}', f'-DPREFIX={style}_']
        invoke(['clang-18', '-target', 'bpf', '-mcpu=v3', '-O2', '-g', '-emit-llvm', *body_flags,
                '-c', HERE / 'bodies.c', '-o', module], style + '-body-build')
        invoke(['llvm-dis-18', module, '-o', '-'], style + '-body-ir')
        if style == 'inline':
            obj = work / (style + '.native.o'); native_objects.append(obj)
            invoke(['clang-18', '-O2', '-g', '-DNATIVE', '-Ddata=native_data', *body_flags,
                    '-c', HERE / 'bodies.c', '-o', obj], style + '-native-build')
        for mode, dispatch in enumerate(DISPATCHES):
            name = dispatch + '_' + style; entry_module = work / (name + '.entry.bc'); modules.append(entry_module)
            flags = ['-fno-jump-tables', f'-DMODE={mode}', f'-DPREFIX={style}_', f'-DENTRY={name}_entry']
            invoke(['clang-18', '-target', 'bpf', '-mcpu=v3', '-O2', '-g', '-emit-llvm', *flags,
                    '-c', HERE / 'entries.c', '-o', entry_module], name + '-entry-build')
            ir = invoke(['llvm-dis-18', entry_module, '-o', '-'], name + '-optimized-ir')
            weights = re.findall(r'!\{!"branch_weights", ([^}]+)\}', ir)
            ir_rows.append(dict(entry=name + '_entry', dispatch=dispatch, style=style,
                                switches=len(re.findall(r'^\s*switch ', ir, re.M)), profile_weights=';'.join(weights)))
            frontend = invoke(['clang-18', '-target', 'bpf', '-mcpu=v3', '-O2', '-g', *flags,
                    '-Xclang', '-disable-llvm-passes', '-S', '-emit-llvm', HERE / 'entries.c', '-o', '-'], name + '-frontend-ir')
            calls = re.findall(r'\bcall[^\n]*@llvm\.expect\.with\.probability[^\n]*', frontend)
            frontend_rows.append(dict(entry=name + '_entry', expect_calls=len(calls),
                probability_values=';'.join(re.findall(r'double ([^,)]+)', '\n'.join(calls)))))
            obj = work / (name + '.entry.o')
            invoke(['llc-18', '-mtriple=bpf', '-mcpu=v3', '-filetype=obj', entry_module, '-o', obj], name + '-codegen')
            dump = invoke(['llvm-objdump-18', '-dr', obj], name + '-entry-disassembly')
            texts[(style, dispatch)] = entry_text(dump)
            if name == 'guard_inline':
                obj = work / (name + '.native.o'); native_objects.append(obj)
                invoke(['clang-18', '-O2', '-g', '-DNATIVE', '-Ddata=native_data', *flags,
                        '-c', HERE / 'entries.c', '-o', obj], name + '-native-build')
    module = work / 'globals.bc'; modules.append(module)
    invoke(['clang-18', '-target', 'bpf', '-mcpu=v3', '-O2', '-g', '-emit-llvm',
            '-c', HERE / 'globals.bpf.c', '-o', module], 'globals-build')
    invoke(['llvm-link-18', *modules, '-o', work / 'combined.bc'], 'link')
    invoke(['llc-18', '-mtriple=bpf', '-mcpu=v3', '-stack-size-section', '-filetype=obj',
            work / 'combined.bc', '-o', work / 'work.o'], 'bpf-build')
    invoke(['llvm-objdump-18', '-dr', work / 'work.o'], 'bpf-disassembly')
    invoke(['llvm-readobj-18', '--stack-sizes', work / 'work.o'], 'bpf-stack-sizes')
    invoke(['clang++-18', '-O2', '-static', '-I', ROOT / 'kernel/tools/lib', '-I', ROOT / 'kernel/tools/include',
            HERE / 'bench.cpp', *native_objects, wk.CANONICAL / 'libbpf-current-cc0b.a',
            '-lelf', '-lz', '-lzstd', '-o', work / 'loader'], 'harness-build')
    native_functions = []
    symbols = invoke(['nm', '-S', '--defined-only', '--radix=d', work / 'loader'], 'native-symbols')
    for line in symbols.splitlines():
        parts = line.split()
        if len(parts) != 4: continue
        address, size, kind, name = parts
        if not re.fullmatch(r'(guard_inline_entry|inline_rec[0-7])', name): continue
        dump = invoke(['objdump', '-d', '--disassemble=' + name, work / 'loader'], 'native-' + name)
        ops = re.findall(r'^\s*[0-9a-f]+:\s+(?:[0-9a-f]{2}\s+)+\s*([a-z][a-z0-9]*)\s*(.*)$', dump, re.M)
        native_functions.append(dict(name=name, address=int(address), bytes=int(size),
            direct_calls=sum(op.startswith('call') and not arg.startswith('*') for op,arg in ops),
            conditional_branches=sum(op.startswith('j') and not op.startswith('jmp') for op,arg in ops),
            indirect_jumps=sum(op.startswith('jmp') and arg.startswith('*') for op,arg in ops),
            pushes=sum(op.startswith('push') for op,arg in ops), pops=sum(op.startswith('pop') for op,arg in ops)))
    wk.packed(out / 'loader.gz', (work / 'loader').read_bytes())
    wk.packed(out / 'load-objects/0.o.gz', (work / 'work.o').read_bytes())
    (out / 'kvm').mkdir()
    records = wk.guest(work, out, [0], 'bpf-dispatch-batch-size', 1)
    if 0 not in records or records[0]['rc'] != 0: raise RuntimeError('missing or failed semantic record')
    with tarfile.open(out / 'kvm/bpf-dispatch-batch-size.tar.gz', 'r:gz') as archive:
        contents = {m.name.removeprefix('./'): archive.extractfile(m).read() for m in archive if m.isfile()}
    wk.packed(out / 'timing.txt.gz', contents['0.libbpf'])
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
    code_rows = []
    for style in STYLES:
        for left, right in [('guard', 'tree'), ('hint', 'guard'), ('hint', 'tree')]:
            lb, lr = texts[(style, left)]; rb, rr = texts[(style, right)]
            code_rows.append(dict(style=style, comparison=left + '_minus_' + right,
                left_text_bytes=len(lb), right_text_bytes=len(rb), equal_unlinked_text=int(lb == rb),
                left_relocations=len(lr), right_relocations=len(rr), equal_relocations=int(lr == rr)))
    serial = gzip.decompress((out / 'kvm/bpf-dispatch-batch-size.serial.gz').read_bytes()).decode()
    summary = dict(record=records[0], jit=metadata, verification=verification, ir=ir_rows, frontend=frontend_rows,
        code=code_rows, native_functions=native_functions, timer_lines=[line for line in contents['0.libbpf'].decode().splitlines() if line.startswith('timer ')], guest_identity=re.findall(r'Linux \([^)]*\) [^\r\n]+', serial),
        scope='six toy BPF dispatches at three runtime batch lengths with untimed native checks; no native timing, kernel-function or WK admission credit')
    summary['record'].pop('libbpf_log', None); summary['record'].pop('verifier_log', None)
    wk.packed(out / 'results.json.gz', json.dumps(summary, indent=2).encode())
    with tarfile.open(out / 'derived-work.tar.gz', 'w:gz', compresslevel=6) as archive:
        archive.add(work, arcname='work')
    checked = extract(out, None)
    print(json.dumps(dict(guest=checked['guest'], checked_batches=checked['checked_batches'])))


if __name__ == '__main__': main()
