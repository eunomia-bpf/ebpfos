#!/usr/bin/env python3
"""Run/report C++ analysis partition; trace parsing is report input only."""
import argparse
from collections import Counter
import json
from pathlib import Path
import re
import shlex
import subprocess
from canonical import selection

ROOT = Path(__file__).resolve().parents[2]


def edges(trace):
    found = Counter(); malformed = []
    for line in trace.splitlines():
        if not line.strip() or line.lstrip().startswith('#'):
            continue
        m = re.search(r': (\S+) <[0-9a-f]+> <-(\S+) <[0-9a-f]+>$', line)
        if not m:
            malformed.append(line)
            continue
        callee, caller = m.groups()
        found[caller, callee] += 1
    return found, malformed


def markdown(data, manifest, raw):
    base, final = data['initial'], data['refined']
    lengths = sorted(len(c['functions']) for c in final['components'])
    sizes = sorted(final['components'], key=lambda c: (-len(c['functions']), c['id']))
    lines = ['# Minimal BusyBox: partition diagnostic', '',
        f"Pin `{manifest['cohort']}`; 20,965 original LLVM bodies. **Analysis grouping, not a verified component package.** No native binding or code generation.", '',
        '## Grouping and scope', '',
        'The C++ structure pass recovers each function’s original debug compilation unit, the callback tables and their declared members, stores/atomic stores/assembly outputs and IR instruction size. Each configured source compilation unit seeds a group. Only objects present in the matching LTO configuration participate. The C++ partitioner merges two groups when their measured mutual edge exceeds half of **both** groups’ incident calls, including internal calls. This is a locality heuristic. It does not merge merely to eliminate field-sharing counts, which are function/type obligations.', '',
        'This is a source-object and measured-call partition baseline. Ops-table membership is recorded across groups, including generic/shared helpers. Exact Kbuild object-to-Kconfig expression attribution, syscall/export annotations, and source/BTF field-path recovery are not implemented here. Configured-unit presence establishes feature selection, not which Kconfig declaration owns every body. These omissions prevent calling this the final functional-unit partition.', '',
        '## Observed call rate and size', '',
        '| Mode | Groups | Traced mapped calls | Cross-group calls | Cross-group share | Multi-group IR write paths | Multi-group known global objects |',
        '| --- | ---: | ---: | ---: | ---: | ---: | ---: |']
    for label, row in [('source objects', base), ('mutual-hot-edge refinement', final)]:
        n = row['mapped_calls']
        lines.append(f"| {label} | {len(row['components'])} | {n} | {row['cross_calls']} | {row['cross_calls']/n:.2%} | {len(row['shared_ir_paths'])} | {len(row['shared_global_objects'])} |")
    lines += ['', f"Unmapped trace calls: {data['unmapped_calls']}; parse failures: {data['trace_parse_failures']}. Merges: {len(data['merges'])}. This is the share of ftrace-visible calls on the recorded BusyBox workload, not all calls: inlined bodies, notrace code and unrecorded callers are outside it. It is not an end-state performance result.", '',
        f"Group sizes: minimum {lengths[0]}, median {lengths[len(lengths)//2]}, maximum {lengths[-1]} source functions. Size below is source functions and original LLVM instructions, not BPF instructions or JIT bytes. Full memberships, all table associations and all write intersections are in the raw JSON.", '',
        '| Largest group (representative function) | Source functions | LLVM instructions | Source compilation units |',
        '| --- | ---: | ---: | --- |']
    for component in sizes[:15]:
        lines.append(f"| {component['id']} | {len(component['functions'])} | {component['ir_instructions']} | {', '.join(component['units'])} |")
    lines += ['', '## Writes shared between groups', '',
        f"{final['unresolved_write_sites']} store/atomic/assembly-output sites cannot be assigned a known object/field path. IR struct types can be folded across unrelated C structures (observed in the console/pipe inventory), so the {len(final['shared_ir_paths'])} shared IR paths are **candidates**, not a BTF ownership proof. Array indices can be dynamic and offsets can overlap without identical paths. The global-object count identifies known GlobalVariable bases, not disjoint byte-range writes; different fields of one global may have different owners. No zero-conflict claim is made.", '',
        '| Known global object (first 20) | Writer groups |', '| --- | --- |']
    for item in final['shared_global_objects'][:20]:
        lines.append(f"| {item['global']} | {', '.join(item['components'][:8])}{' …' if len(item['components']) > 8 else ''} ({len(item['components'])} groups) |")
    lines += ['', f"Raw: `results/{raw.name}.tar.gz`; matching IR/config/trace in [canonical inputs](canonical.json). Product-path partition analysis is C++; Python only parses the recorded trace, invokes tools and reports. This diagnostic supplies no admission evidence; the current closure headline is in [STATUS.md](STATUS.md).", '']
    return '\n'.join(lines)


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--out', type=Path, required=True)
    p.add_argument('--publish', action='store_true')
    args = p.parse_args(); raw = args.out.resolve(); raw.mkdir(parents=True, exist_ok=True)
    manifest, _ = selection()
    counts, malformed = edges(Path(manifest['trace']).read_text())
    (raw/'edges.tsv').write_text(''.join(f'{a}\t{b}\t{n}\n' for (a,b),n in sorted(counts.items())))
    (raw/'unparsed-trace.txt').write_text('\n'.join(malformed))
    binary = ROOT/'.build/m2-idiom-census/partition'
    flags = shlex.split(subprocess.check_output(['llvm-config-18','--cxxflags','--ldflags','--libs','support'],text=True))
    commands = [['clang++-18',str(ROOT/'tools/componentizer/idioms/partition.cpp'),'-o',str(binary),*flags],
                [str(binary),str(raw/'structure.json'),str(raw/'edges.tsv'),str(raw/'partition.json')]]
    (raw/'partition-commands.json').write_text(json.dumps(commands,indent=2)+'\n')
    for command in commands:
        with (raw/('partition-build.log' if command[0]=='clang++-18' else 'partition.log')).open('w') as log:
            subprocess.run(command,stdout=log,stderr=subprocess.STDOUT,check=True)
    data=json.loads((raw/'partition.json').read_text())
    data['trace_parse_failures']=len(malformed)
    data['trace_events']=sum(counts.values())
    (raw/'partition.json').write_text(json.dumps(data,indent=2)+'\n')
    report=markdown(data,manifest,raw)
    (raw/'PARTITION.md').write_text(report)
    if args.publish: Path(__file__).with_name('PARTITION.md').write_text(report)
    print(json.dumps({label:{'groups':len(data[label]['components']), 'calls':data[label]['mapped_calls'],
          'cross':data[label]['cross_calls'], 'shared_paths':len(data[label]['shared_ir_paths']),
          'shared_globals':len(data[label]['shared_global_objects'])} for label in ['initial','refined']}))


if __name__ == '__main__': main()
