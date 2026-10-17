#!/usr/bin/env python3
"""Twelve loop-branch-likelihood fixtures; no whole-image compilation or load."""
import argparse
import json
import importlib.util
import re
import shutil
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
    for name in ['shared.h', 'work.bpf.c', 'loader.cpp', 'run.py', 'audit.py']:
        wk.packed(out / (name + '.gz'), (HERE / name).read_bytes())
    cases, emitted, bodies, callers = [], [], [], []
    for shape, label in enumerate(['ascending', 'descending']):
        for hint, hint_name in enumerate(['none', 'likely', 'unlikely']):
            for global_linkage in [0, 1]:
                mode = len(cases)
                case = f"{'global' if global_linkage else 'static'}_{hint_name}_{label}"
                cases.append(case)
                module, obj = work / f'{mode}.bc', work / f'{mode}.o'
                invoke(['clang-18', '-target', 'bpf', '-mcpu=v3', '-O2', '-g',
                        f'-DSHAPE={shape}', f'-DHINT={hint}', f'-DGLOBAL={global_linkage}',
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
                                    hint=hint_name,
                                    optimized_callee_arguments=len(args.split(',')),
                                    observed_calls=observed_calls,
                                    callee_phi_integer_types=re.findall(r'phi (i[0-9]+)', callee_ir),
                                    callee_branch_profiles=[re.search(r'^!' + ident + r' = (.*)$', ir, re.M)[1]
                                                            for ident in re.findall(r'!prof !(\d+)', callee_ir)],
                                    optimized_ir_calls=len(re.findall(r'call.*@recurrence\(', ir)),
                                    emitted_slots=len(code_bytes(text)) // 8, callee_slots=len(body) // 8))
                wk.packed(out / 'load-objects' / f'{mode}.o.gz', obj.read_bytes())
    invoke(['clang++-18', '-O2', '-static', '-I', ROOT / 'kernel/tools/lib',
            '-I', ROOT / 'kernel/tools/include', HERE / 'loader.cpp',
            wk.CANONICAL / 'libbpf-current-cc0b.a', '-lelf', '-lz', '-lzstd', '-o', work / 'loader'],
           'loader-build')
    wk.packed(out / 'loader.gz', (work / 'loader').read_bytes())
    (out / 'kvm').mkdir()
    results = wk.guest(work, out, list(range(len(cases))), 'branch-likelihood', 1)
    if set(results) != set(range(len(cases))): raise RuntimeError('missing guest records')
    rows = []
    for mode, case in enumerate(cases):
        row = results[mode]
        raw, libbpf = row.pop('verifier_log'), row.pop('libbpf_log')
        wk.packed(out / (case + '-verifier.txt.gz'), raw.encode())
        wk.packed(out / (case + '-loader.txt.gz'), libbpf.encode())
        if row['rc'] == 0 and row['comparisons'] != 512 * emitted[mode]['paths']:
            raise RuntimeError('incomplete executed comparisons: ' + case)
        row.update(emitted[mode], verifier_statistics=re.findall(r'processed .*', raw),
                   named_global_safe=bool(re.search(r"Func#\d+ \('recurrence'\) is safe", raw)))
        if row['rc']:
            row['diagnostic'], row['instruction'] = wk.verifier_failure(raw)
        rows.append(row)
    summary = dict(cases=rows, callee_pairs_equal=[bodies[i] == bodies[i+1] for i in range(0, 12, 2)],
                   caller_pairs_equal_before_relocation=[callers[i] == callers[i+1] for i in range(0, 12, 2)],
                   hint_comparisons=[dict(shape=shape, global_linkage=global_linkage,
                                          none_likely_callee_equal=bodies[base] == bodies[base+2],
                                          none_unlikely_callee_equal=bodies[base] == bodies[base+4],
                                          none_likely_caller_equal_before_relocation=callers[base] == callers[base+2],
                                          none_unlikely_caller_equal_before_relocation=callers[base] == callers[base+4])
                                     for shape, start in [('ascending', 0), ('descending', 6)]
                                     for global_linkage in [0, 1]
                                     for base in [start + global_linkage]],
                   comparisons=sum(row['comparisons'] for row in rows),
                   scope='twelve prototype programs, stock verifier, no product admission credit')
    wk.packed(out / 'results.json.gz', json.dumps(summary, indent=2).encode())
    shutil.rmtree(work)
    print(json.dumps(audit(out), indent=2))
    print(json.dumps(summary, indent=2))
if __name__ == '__main__': main()
