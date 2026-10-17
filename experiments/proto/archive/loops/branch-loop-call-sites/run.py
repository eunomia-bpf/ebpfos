#!/usr/bin/env python3
"""Twelve small branch/call fixtures; no whole-image compilation or load."""
import argparse
import json
import re
import shutil
import sys
from pathlib import Path
ROOT = next(p for p in Path(__file__).resolve().parents if (p / 'AGENTS.md').is_file())
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT / 'experiments/wk-whole-kernel'))
import run as wk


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
    for name in ['shared.h', 'cases.h', 'work.bpf.c', 'loader.cpp', 'run.py']:
        wk.packed(out / (name + '.gz'), (HERE / name).read_bytes())
    header = (HERE / 'shared.h').read_text()
    counts = [int(n) for n in re.search(r'#define PATH_COUNTS (.*)', header)[1].split(',')]
    cases, emitted, bodies = [], [], []
    for paths in counts:
        for global_linkage, common in [(0, 0), (0, 1), (1, 0), (1, 1)]:
            mode = len(cases)
            case = f"{'global' if global_linkage else 'static'}_{'common' if common else 'separate'}_{paths}"
            cases.append(case)
            module, obj = work / f'{mode}.bc', work / f'{mode}.o'
            invoke(['clang-18', '-target', 'bpf', '-mcpu=v3', '-O2', '-g',
                    f'-DPATHS={paths}', f'-DGLOBAL={global_linkage}', f'-DCOMMON={common}',
                    '-emit-llvm', '-c', HERE / 'work.bpf.c', '-o', module], case + '-compile')
            invoke(['llvm-dis-18', module, '-o', '-'], case + '-optimized-ir')
            invoke(['llc-18', '-mtriple=bpf', '-mcpu=v3', '-filetype=obj', module, '-o', obj],
                   case + '-codegen')
            text = invoke(['llvm-objdump-18', '-dr', obj], case + '-disassembly')
            invoke(['llvm-readelf-18', '-s', obj], case + '-symbols')
            callee = text.split('Disassembly of section .text:', 1)[1].split('Disassembly of section raw_tp', 1)[0]
            caller = text.split('Disassembly of section raw_tp/sys_enter:', 1)[1]
            body = code_bytes(callee); bodies.append(body)
            observed_calls = len(re.findall(r'^\s*\d+:\s+85 10 .*\bcall ', caller, re.M))
            emitted.append(dict(case=case, paths=paths, global_linkage=global_linkage,
                                common=common, observed_calls=observed_calls,
                                emitted_slots=len(code_bytes(text)) // 8, callee_slots=len(body) // 8))
            wk.packed(out / 'load-objects' / f'{mode}.o.gz', obj.read_bytes())
    invoke(['clang++-18', '-O2', '-static', '-I', ROOT / 'kernel/tools/lib',
            '-I', ROOT / 'kernel/tools/include', HERE / 'loader.cpp',
            wk.CANONICAL / 'libbpf-current-cc0b.a', '-lelf', '-lz', '-lzstd', '-o', work / 'loader'],
           'loader-build')
    wk.packed(out / 'loader.gz', (work / 'loader').read_bytes())
    (out / 'kvm').mkdir()
    results = wk.guest(work, out, list(range(len(cases))), 'branches', 1)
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
    summary = dict(cases=rows, all_callee_bytes_equal=all(body == bodies[0] for body in bodies),
                   comparisons=sum(row['comparisons'] for row in rows),
                   scope='twelve prototype programs, stock verifier, no product admission credit')
    wk.packed(out / 'results.json.gz', json.dumps(summary, indent=2).encode())
    shutil.rmtree(work)
    print(json.dumps(summary, indent=2))
if __name__ == '__main__': main()
