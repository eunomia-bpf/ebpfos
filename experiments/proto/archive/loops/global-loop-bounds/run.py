#!/usr/bin/env python3
"""Six stock verification controls; no whole-image compilation or load."""
import argparse
import gzip
import json
import re
import shutil
import sys
from pathlib import Path
ROOT = next(p for p in Path(__file__).resolve().parents if (p / 'AGENTS.md').is_file())
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT / 'experiments/wk-whole-kernel'))
import run as wk
CASES = ['global_caller_mask', 'static_caller_mask', 'global_caller_constant',
         'static_caller_constant', 'global_source_guard', 'global_source_mask']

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
    for name in ['shared.h', 'work.bpf.c', 'loader.cpp']:
        wk.packed(out / (name + '.gz'), (HERE / name).read_bytes())
    static, callee_bytes = [], {}
    for mode, case in enumerate(CASES):
        module, obj = work / f'{mode}.bc', work / f'{mode}.o'
        invoke(['clang-18', '-target', 'bpf', '-mcpu=v3', '-O2', '-g', f'-DMODE={mode}',
                '-emit-llvm', '-c', HERE / 'work.bpf.c', '-o', module], case + '-compile')
        invoke(['llvm-dis-18', module, '-o', '-'], case + '-optimized-ir')
        invoke(['llc-18', '-mtriple=bpf', '-mcpu=v3', '-filetype=obj', module, '-o', obj], case + '-codegen')
        text = invoke(['llvm-objdump-18', '-dr', obj], case + '-disassembly')
        invoke(['llvm-readelf-18', '-s', obj], case + '-symbols')
        instructions = re.findall(r'^\s*\d+:\s+(?:[0-9a-f]{2} ){7}[0-9a-f]{2}\s+', text, re.M)
        # LDDW has two 8-byte slots on one disassembler row.
        def code_bytes(section):
            chunks = re.findall(r'^\s*\d+:\s+((?:[0-9a-f]{2} ?)+)\s+', section, re.M)
            return b''.join(bytes.fromhex(chunk) for chunk in chunks)
        callee = text.split('Disassembly of section .text:', 1)[1].split('Disassembly of section raw_tp', 1)[0]
        callee_bytes[case] = code_bytes(callee)
        static.append(dict(case=case, disassembler_rows=len(instructions),
                           emitted_slots=len(code_bytes(text)) // 8, callee_slots=len(code_bytes(callee)) // 8))
        wk.packed(out / 'load-objects' / f'{mode}.o.gz', obj.read_bytes())
    invoke(['clang++-18', '-O2', '-static', '-I', ROOT / 'kernel/tools/lib',
            '-I', ROOT / 'kernel/tools/include', HERE / 'loader.cpp',
            wk.CANONICAL / 'libbpf-current-cc0b.a', '-lelf', '-lz', '-lzstd', '-o', work / 'loader'],
           'loader-build')
    wk.packed(out / 'loader.gz', (work / 'loader').read_bytes())
    (out / 'kvm').mkdir()
    results = wk.guest(work, out, list(range(6)), 'bounds', 1)
    if set(results) != set(range(6)): raise RuntimeError('missing guest records')
    rows = []
    for mode, case in enumerate(CASES):
        row = results[mode]
        raw, libbpf = row.pop('verifier_log'), row.pop('libbpf_log')
        wk.packed(out / (case + '-verifier.txt.gz'), raw.encode())
        wk.packed(out / (case + '-loader.txt.gz'), libbpf.encode())
        if row['rc'] == 0 and row['comparisons'] != 2048:
            raise RuntimeError('incomplete executed comparisons: ' + case)
        row.update(case=case, verifier_statistics=re.findall(r'processed .*', raw),
                   named_global_safe=bool(re.search(r"Func#\d+ \('recurrence'\) is safe", raw)))
        if row['rc']:
            row['diagnostic'], row['instruction'] = wk.verifier_failure(raw)
        rows.append(row)
    # Level-one diagnostics exhausted the log buffer in the initial measured
    # round. Re-load just those two fixtures with stock statistics-only logging.
    stats = out / 'stats-only'; stats.mkdir()
    stats_work = stats / 'work'; stats_work.mkdir()
    rc, raw = wk.invoke(['clang++-18', '-O2', '-static', '-DVERIFIER_LOG_LEVEL=4',
                         '-DVERIFIER_LOG_BYTES=1048576', '-I', ROOT / 'kernel/tools/lib',
                         '-I', ROOT / 'kernel/tools/include', HERE / 'loader.cpp',
                         wk.CANONICAL / 'libbpf-current-cc0b.a', '-lelf', '-lz', '-lzstd',
                         '-o', stats_work / 'loader'], stats / 'loader-build.gz')
    if rc: raise RuntimeError(raw)
    wk.packed(stats / 'loader.cpp.gz', (HERE / 'loader.cpp').read_bytes())
    wk.packed(stats / 'loader.gz', (stats_work / 'loader').read_bytes())
    for mode in [0, 2]:
        wk.packed(stats / 'load-objects' / f'{mode}.o.gz',
                  gzip.decompress((out / 'load-objects' / f'{mode}.o.gz').read_bytes()))
    (stats / 'kvm').mkdir()
    stats_rows = wk.guest(stats_work, stats, [0, 2], 'bounds-stats', 1)
    if set(stats_rows) != {0, 2}: raise RuntimeError('missing statistics-only records')
    compact = []
    for mode in [0, 2]:
        row = stats_rows[mode]
        raw, libbpf = row.pop('verifier_log'), row.pop('libbpf_log')
        wk.packed(stats / (CASES[mode] + '-verifier.txt.gz'), raw.encode())
        wk.packed(stats / (CASES[mode] + '-loader.txt.gz'), libbpf.encode())
        row.update(case=CASES[mode], verifier_statistics=re.findall(r'processed .*', raw),
                   diagnostic=wk.verifier_failure(raw)[0])
        compact.append(row)
    shutil.rmtree(stats_work)
    summary = dict(cases=rows, stats_only=compact, static=static,
                   masked_callee_bytes_equal=callee_bytes['global_caller_mask'] == callee_bytes['static_caller_mask'],
                   comparisons=sum(row['comparisons'] for row in rows),
                   scope='six prototype programs, stock verifier, no product admission credit')
    wk.packed(out / 'results.json.gz', json.dumps(summary, indent=2).encode())
    shutil.rmtree(work)
    print(json.dumps(summary, indent=2))
if __name__ == '__main__': main()
