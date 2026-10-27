#!/usr/bin/env python3
"""Build/invoke C++ discovery and report its structured records."""
import argparse
from collections import Counter
import json
import os
from pathlib import Path
import subprocess

ROOT = Path(__file__).resolve().parents[2]


def render(data, output, raw):
    rows = sorted(data['bindings'], key=lambda r: r['key'])
    unresolved = Counter(reason for r in rows for reason in r['unknown'])
    text = ['# Static-call discovery', '',
            'Canonical BusyBox `20261006-2d3e88d9f`, Linux `2d3e88d9f`, LLVM '+data['llvm']+'.', '',
            f"The C++ LLVM pass discovers **{len(rows)} keys**, "
            f"{sum(bool(r['tracepoint']) for r in rows)} tracepoint bindings, "
            f"{sum(len(r['call_sites']) for r in rows)} call sites and "
            f"{data['update_site_count']} source update sites. "
            f"{sum(bool(r['btf_prototype']) for r in rows)} bindings have a recovered BTF prototype; "
            f"{sum(not r['unknown'] for r in rows)} have no unresolved value-flow obligation.", '',
            'Discovery reads LLVM operands, Linux macro symbol conventions and BTF declarations. '
            'It does not parse source, IR or assembly text. The saved canonical linked IR and raw '
            'BTF are the inputs; the changed persistent vmlinux is not used.', '',
            'The key variable supplies its BTF storage definition. Its func field is void *, '
            'so a variable record alone does not define a call prototype. Trampoline declarations '
            'have no FUNC record in the saved image BTF. The prototype is recovered from a '
            'type-compatible initial target, or a typed update field/target, and its origin stays '
            'explicit. Missing prototypes remain unresolved.', '',
            'Constant functions, NULL and every PHI/select alternative are retained. For loads '
            'the report records the producing instruction, address, base, constant byte offset '
            'and BTF field type. Mutable memory remains open even when an initializer names a '
            'function. Typed field loads also retain matching global initializers and '
            'pointer stores, including their source locations and stored operands. '
            'Fields are distinguished by source record and byte offset; an explicit '
            'global excludes stores to other explicit objects. Unknown object pointers '
            'conservatively include every matching object/store. Optimized helper '
            'arguments use debug value mappings to source parameters when their arity '
            'changes; duplicate BTF function records must agree on the source prototype. '
            'Argument flows retain the parameter and observed caller operands; '
            'external parameters, memory flows, cycles and analysis limits remain open. '
            'Observed functions are candidate dependencies, not an exhaustive permitted set.', '',
            'Tracepoints are associated through BTF tracepoint initializer fields '
            '(static_call_key and iterator). Registration and unregistration calls record '
            'tracepoint and probe operands. A dynamic tracepoint operand conservatively applies '
            'to every discovered tracepoint and remains open; the source effect ledger must '
            'supply registered functions before publication. Linux uses an int-returning '
            'iterator prototype with void-returning probes; incompatible targets are recorded '
            'as such, never treated as typed executable links.', '',
            'Private caller contexts retain exact object addresses and paired store values. '
            'Reads from constant descriptor fields follow their initializer; mutable fields '
            'remain open. Nested BTF records and union members contribute initializer leaves '
            'at their declared byte offsets. Source fields use nominal record identity '
            'through nested projections.', '',
            f"{len(data.get('registration_effects', [])):,} contextual registration/unregistration effects "
            f"are recorded; {sum(r['destination_closed'] for r in data.get('registration_effects', [])):,} "
            'have an exact destination. The interfaces include '
            '`tracepoint_probe_register_prio_may_exist`. Shared `registration_effects` '
            'records retain complete producing value flows and caller paths; each binding’s '
            'registration row refers to that record and summarizes its probe candidates. '
            'An exact destination does not establish a closed effect ledger.', '',
            f"Unassociated update sites: {len(data['unassociated_updates'])}. "
            'These remain a global uncertainty rather than being silently omitted.', '',
            '| Unresolved flow | Bindings |', '| --- | ---: |']
    text += [f'| `{name}` | {count} |' for name, count in sorted(unresolved.items())]
    text += ['', 'Every key is listed below. Long candidate lists show the first twelve; '
             'every candidate is retained in the raw JSON. Full instruction positions, debug locations, '
             'initializers, update operand provenance, direct stores, caller sites and probe '
             f'registration operands are in `{raw}/discovery.json`. '
             'The pass preserves the module; host controls compare bitcode before/after. '
             'This discovery establishes no compiler admission or KVM execution.', '',
             '| Key | BTF VAR / prototype | Initial | Known candidate functions | Updates (containing functions) | Call sites | Tracepoint / iterator |',
             '| --- | --- | --- | --- | --- | ---: | --- |']
    for r in rows:
        initial = r['initial']['operand'] if r['initial'] else 'missing'
        candidates = sorted(r['known_targets'],key=lambda t:t['function'])
        targets = ', '.join('`'+t['function']+'`'+(' (ABI mismatch)' if not t['ir_prototype_matches'] else '') for t in candidates[:12])
        if len(candidates) > 12:
            targets += f", +{len(candidates)-12} in raw JSON ({len(candidates)} total)"
        updates = ', '.join('`'+n+'`' for n in sorted({s['function'] for s in r['update_sites']}))
        trace = ('`'+r['tracepoint']+'` / `'+r['iterator']+'`') if r['tracepoint'] else '—'
        text.append(f"| `{r['key']}` | {r['btf_variable']} / {r['btf_prototype'] or 'unresolved'} | `{initial}` | {targets or '—'} | {updates or '—'} | {len(r['call_sites'])} | {trace} |")
    output.write_text('\n'.join(text)+'\n')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--canonical', type=Path, default=Path('/workspaces/canonical/20261006-2d3e88d9f'))
    parser.add_argument('--out', type=Path, required=True)
    parser.add_argument('--report', type=Path, default=Path(__file__).with_name('DISCOVERY.md'))
    parser.add_argument('--reuse', action='store_true')
    args = parser.parse_args()
    out = args.out.resolve()
    out.mkdir(parents=True, exist_ok=True)
    if not args.reuse:
        with (out/'build.log').open('w') as log:
            subprocess.run(['python3', ROOT/'tools/compiler.py', 'static-calls', 'build', out/'static_calls.so'],
                           stdout=log, stderr=subprocess.STDOUT, check=True)
        with (out/'discovery.log').open('w') as log:
            subprocess.run(['opt', '-load-pass-plugin='+str(out/'static_calls.so'),
                            '-passes=ebpfos-static-call-discovery,verify', '-disable-output',
                            args.canonical/'linked-ir.bc'], stdout=log, stderr=subprocess.STDOUT,
                           env={**os.environ, 'EBPFOS_STATIC_CALL_BTF': str(args.canonical/'vmlinux.btf'),
                                'EBPFOS_STATIC_CALL_OUT': str(out/'discovery.json')}, check=True)
    render(json.loads((out/'discovery.json').read_text()), args.report, args.out)

if __name__ == '__main__':
    main()
