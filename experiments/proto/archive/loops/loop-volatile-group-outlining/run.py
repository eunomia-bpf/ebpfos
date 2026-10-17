#!/usr/bin/env python3
"""Eight volatile-group controls; use WK's transport, never its image batch."""
import argparse
import importlib.util
import json
import re
import tarfile
from pathlib import Path
ROOT = next(p for p in Path(__file__).resolve().parents if (p / 'AGENTS.md').is_file())
HERE = Path(__file__).resolve().parent
spec = importlib.util.spec_from_file_location(
    'wk_prototype_helpers', ROOT / 'experiments/wk-whole-kernel/run.py')
wk = importlib.util.module_from_spec(spec)
spec.loader.exec_module(wk)
from audit import audit, code_bytes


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
    facts, helper_bytes, caller_bytes = [], [], []
    for shape, label in enumerate(['ascending', 'descending']):
        for grouped in [0, 1]:
            for global_linkage in [0, 1]:
                mode = len(facts)
                case = f"{'global' if global_linkage else 'static'}_{'group' if grouped else 'step'}_{label}"
                module, obj = work / f'{mode}.bc', work / f'{mode}.o'
                invoke(['clang-18', '-target', 'bpf', '-mcpu=v3', '-O2', '-g',
                        f'-DSHAPE={shape}', f'-DGROUPED={grouped}', f'-DGLOBAL={global_linkage}',
                        '-emit-llvm', '-c', HERE / 'work.bpf.c', '-o', module], case + '-compile')
                ir = invoke(['llvm-dis-18', module, '-o', '-'], case + '-optimized-ir')
                invoke(['llc-18', '-mtriple=bpf', '-mcpu=v3', '-filetype=obj', module, '-o', obj],
                       case + '-codegen')
                text = invoke(['llvm-objdump-18', '-dr', obj], case + '-disassembly')
                symbols = invoke(['llvm-readelf-18', '-s', obj], case + '-symbols')
                helpers = text.split('Disassembly of section .text:', 1)[1].split('Disassembly of section raw_tp', 1)[0]
                caller = text.split('Disassembly of section raw_tp/sys_enter:', 1)[1]
                body = code_bytes(helpers); helper_bytes.append(body); caller_bytes.append(code_bytes(caller))
                functions = {}
                for address, size, name in re.findall(
                        r'^\s*\d+:\s+([0-9a-f]+)\s+(\d+)\s+FUNC\s+(?:LOCAL|GLOBAL)\s+DEFAULT\s+\d+\s+(recurrence|step|group16)\s*$', symbols, re.M):
                    start, length = int(address, 16), int(size)
                    emitted = body[start:start + length]
                    optimized = re.search(r'^define[^\n]*@' + name + r'\([^\n]*\).*?^}', ir, re.M | re.S)[0]
                    functions[name] = dict(emitted_offset=start // 8, slots=length // 8,
                        calls=sum(emitted[i] == 0x85 and emitted[i+1] >> 4 == 1 for i in range(0, length, 8)),
                        stores=sum(emitted[i] == 0x7b for i in range(0, length, 8)),
                        volatile_ir_stores=len(re.findall(r'^  store volatile i64 ', optimized, re.M)),
                        step_ir_calls=len(re.findall(r'call.*@step\(', optimized)),
                        group_ir_calls=len(re.findall(r'call.*@group16\(', optimized)),
                        phi_types=re.findall(r'phi (i[0-9]+)', optimized))
                assert 'recurrence' in functions
                facts.append(dict(mode=mode, case=case, shape=label, grouped=grouped,
                                  global_linkage=global_linkage, functions=functions,
                                  emitted_slots=len(code_bytes(text)) // 8,
                                  helper_slots=len(body) // 8, caller_slots=len(code_bytes(caller)) // 8))
                wk.packed(out / 'load-objects' / f'{mode}.o.gz', obj.read_bytes())
    invoke(['clang++-18', '-O2', '-static', '-I', ROOT / 'kernel/tools/lib',
            '-I', ROOT / 'kernel/tools/include', HERE / 'loader.cpp',
            wk.CANONICAL / 'libbpf-current-cc0b.a', '-lelf', '-lz', '-lzstd', '-o', work / 'loader'],
           'loader-build')
    wk.packed(out / 'loader.gz', (work / 'loader').read_bytes())
    (out / 'kvm').mkdir()
    results = wk.guest(work, out, list(range(8)), 'loop-volatile-group-outlining', 1)
    if set(results) != set(range(8)): raise RuntimeError('missing guest records')
    rows = []
    for mode, fact in enumerate(facts):
        row = results[mode]
        raw, libbpf = row.pop('verifier_log'), row.pop('libbpf_log')
        wk.packed(out / (fact['case'] + '-verifier.txt.gz'), raw.encode())
        wk.packed(out / (fact['case'] + '-loader.txt.gz'), libbpf.encode())
        if row['rc'] == 0 and row['comparisons'] != 8192:
            raise RuntimeError('incomplete executed comparisons: ' + fact['case'])
        row.update(fact, verifier_statistics=re.findall(r'processed .*', raw),
                   named_global_safe=re.findall(r"Func#\d+ \('([^']+)'\) is safe", raw))
        if row['rc']: row['diagnostic'], row['instruction'] = wk.verifier_failure(raw)
        rows.append(row)
    summary = dict(cases=rows,
                   helper_linkage_pairs_equal=[helper_bytes[i] == helper_bytes[i+1] for i in [0, 2, 4, 6]],
                   caller_linkage_pairs_equal=[caller_bytes[i] == caller_bytes[i+1] for i in [0, 2, 4, 6]],
                   caller_style_pairs_equal=[caller_bytes[i] == caller_bytes[i+2] for i in [0, 1, 4, 5]],
                   comparisons=sum(row['comparisons'] for row in rows),
                   scope='eight toy controls; unchanged stock verifier and JIT; no WK admission credit')
    wk.packed(out / 'results.json.gz', json.dumps(summary, indent=2).encode())
    with tarfile.open(out / 'derived-work.tar.gz', 'w:gz', compresslevel=6) as archive:
        archive.add(work, arcname='work')
    checked = audit(out)
    print(json.dumps(dict(guest=checked['guest_identity'], comparisons=summary['comparisons'],
        cases=[{key: row[key] for key in ['case', 'rc', 'comparisons', 'helper_slots',
               'translated_slots', 'jit_bytes', 'function_offsets', 'verifier_statistics']} for row in rows]), indent=2))


if __name__ == '__main__': main()
