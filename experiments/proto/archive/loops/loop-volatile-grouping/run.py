#!/usr/bin/env python3
"""Eight loop-volatile-grouping fixtures; no whole-image compilation or load."""
import argparse
import json
import importlib.util
import re
import tarfile
from pathlib import Path
ROOT = next(p for p in Path(__file__).resolve().parents if (p / 'AGENTS.md').is_file())
HERE = Path(__file__).resolve().parent
# Load only the shared transport helpers; keep local module lookup unchanged.
spec = importlib.util.spec_from_file_location(
    'wk_prototype_helpers', ROOT / 'experiments/wk-whole-kernel/run.py')
wk = importlib.util.module_from_spec(spec)
spec.loader.exec_module(wk)
from audit import audit


def code_bytes(text):
    return b''.join(bytes.fromhex(chunk) for chunk in
                    re.findall(r'^\s*\d+:\s+((?:[0-9a-f]{2} ?)+)\s+', text, re.M))


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--out', type=Path, required=True)
    out = parser.parse_args().out.resolve()
    out.mkdir(parents=True, exist_ok=False)
    work = out / 'work'; work.mkdir()
    def invoke(argv, name):
        rc, raw = wk.invoke(argv, out / (name + '.gz'))
        if rc: raise RuntimeError(raw)
        return raw
    invoke(['clang-18', '--version'], 'compiler')
    for name in ['shared.h', 'work.bpf.c', 'loader.cpp', 'run.py', 'audit.py', 'extract.py']:
        wk.packed(out / (name + '.gz'), (HERE / name).read_bytes())
    cases, emitted, bodies, callers = [], [], [], []
    for shape, label in enumerate(['ascending', 'descending']):
        for thirtytwo in [0, 1]:
            for global_linkage in [0, 1]:
                mode = len(cases)
                case = f"{'global' if global_linkage else 'static'}_{'thirtytwo' if thirtytwo else 'sixteen'}_{label}"
                cases.append(case)
                module, obj = work / f'{mode}.bc', work / f'{mode}.o'
                invoke(['clang-18', '-target', 'bpf', '-mcpu=v3', '-O2', '-g',
                        f'-DSHAPE={shape}', f'-DTHIRTYTWO={thirtytwo}', f'-DGLOBAL={global_linkage}',
                        '-emit-llvm', '-c', HERE / 'work.bpf.c', '-o', module], case + '-compile')
                ir = invoke(['llvm-dis-18', module, '-o', '-'], case + '-optimized-ir')
                invoke(['llc-18', '-mtriple=bpf', '-mcpu=v3', '-filetype=obj', module, '-o', obj],
                       case + '-codegen')
                text = invoke(['llvm-objdump-18', '-dr', obj], case + '-disassembly')
                invoke(['llvm-readelf-18', '-s', obj], case + '-symbols')
                callee = text.split('Disassembly of section .text:', 1)[1].split('Disassembly of section raw_tp', 1)[0]
                caller = text.split('Disassembly of section raw_tp/sys_enter:', 1)[1]
                body = code_bytes(callee); bodies.append(body); callers.append(code_bytes(caller))
                observed_calls = len(re.findall(r'^\s*\d+:\s+85 10 .*\bcall ', caller, re.M))
                callee_ir = re.search(r'^define[^\n]*@recurrence\([^\n]*\).*?^}',
                                      ir, re.M | re.S)[0]
                args = re.search(r'^define .*@recurrence\((.*?)\)', ir, re.M)[1]
                emitted.append(dict(case=case, paths=8, shape=label, global_linkage=global_linkage,
                                    style='thirtytwo' if thirtytwo else 'sixteen',
                                    steps_per_iteration=32 if thirtytwo else 16,
                                    source_count_mask=127,
                                    source_max_groups=3 if thirtytwo else 7, source_counter_type='u32',
                                    optimized_callee_arguments=len(args.split(',')),
                                    observed_calls=observed_calls,
                                    callee_phi_integer_types=re.findall(r'phi (i[0-9]+)', callee_ir),
                                    callee_icmp_forms=re.findall(r'icmp ([a-z]+ i[0-9]+)', callee_ir),
                                    recurrence_multipliers=re.findall(r'mul i64 [^,\n]+, (-?\d+)', callee_ir),
                                    recurrence_addends=re.findall(r'= add i64 [^,\n]+, (-?\d+)', callee_ir),
                                    optimized_ir_calls=len(re.findall(r'call.*@recurrence\(', ir)),
                                    emitted_slots=len(code_bytes(text)) // 8, callee_slots=len(body) // 8))
                wk.packed(out / 'load-objects' / f'{mode}.o.gz', obj.read_bytes())
    invoke(['clang++-18', '-O2', '-static', '-I', ROOT / 'kernel/tools/lib',
            '-I', ROOT / 'kernel/tools/include', HERE / 'loader.cpp',
            wk.CANONICAL / 'libbpf-current-cc0b.a', '-lelf', '-lz', '-lzstd', '-o', work / 'loader'],
           'loader-build')
    wk.packed(out / 'loader.gz', (work / 'loader').read_bytes())
    (out / 'kvm').mkdir()
    results = wk.guest(work, out, list(range(len(cases))), 'loop-volatile-grouping', 1)
    if set(results) != set(range(len(cases))): raise RuntimeError('missing guest records')
    rows = []
    for mode, case in enumerate(cases):
        row = results[mode]
        raw, libbpf = row.pop('verifier_log'), row.pop('libbpf_log')
        wk.packed(out / (case + '-verifier.txt.gz'), raw.encode())
        wk.packed(out / (case + '-loader.txt.gz'), libbpf.encode())
        if row['rc'] == 0 and row['comparisons'] != 1024 * emitted[mode]['paths']:
            raise RuntimeError('incomplete executed comparisons: ' + case)
        row.update(emitted[mode], verifier_statistics=re.findall(r'processed .*', raw),
                   named_global_safe=bool(re.search(r"Func#\d+ \('recurrence'\) is safe", raw)))
        if row['rc']:
            row['diagnostic'], row['instruction'] = wk.verifier_failure(raw)
        rows.append(row)
    summary = dict(cases=rows, callee_pairs_equal=[bodies[i] == bodies[i+1] for i in [0, 2, 4, 6]],
                   caller_pairs_equal_before_relocation=[callers[i] == callers[i+1] for i in [0, 2, 4, 6]],
                   style_callee_pairs_equal=[bodies[i] == bodies[i+2] for i in [0, 1, 4, 5]],
                   style_caller_pairs_equal_before_relocation=[callers[i] == callers[i+2] for i in [0, 1, 4, 5]],
                   comparisons=sum(row['comparisons'] for row in rows),
                   scope='eight prototype programs, stock verifier, no product admission credit')
    wk.packed(out / 'results.json.gz', json.dumps(summary, indent=2).encode())
    # Keep originals until the analysis and CSV have been pushed.
    with tarfile.open(out / 'derived-work.tar.gz', 'w:gz', compresslevel=6) as archive:
        archive.add(work, arcname='work')
    checked = audit(out)
    print(json.dumps(dict(guest=checked['guest_identity'], comparisons=summary['comparisons'],
                          cases=[{key: row[key] for key in ['case', 'rc', 'comparisons', 'callee_slots',
                                 'translated_slots', 'jit_bytes', 'verifier_statistics']} for row in rows]), indent=2))
if __name__ == '__main__': main()
