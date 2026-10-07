#!/usr/bin/env python3
"""Report structured C++ indirect-call discovery. No compiler transformations."""
import argparse
from collections import Counter
import json
from pathlib import Path


def main():
    p = argparse.ArgumentParser()
    p.add_argument('--data', type=Path, required=True)
    p.add_argument('--report', type=Path, default=Path(__file__).with_name('INDIRECT.md'))
    args = p.parse_args()
    data = json.loads(args.data.read_text())
    plugin=args.data.parent/'lower.so'
    calls, fields = data['calls'], data['fields']
    counts = Counter(reason for row in calls for reason in row['unknown'])
    lines = ['# Indirect-call discovery', '',
             'Saved canonical BusyBox `20261006-2d3e88d9f` linked IR and raw BTF; LLVM '+data['llvm']+'.', '',
             f"**{len(calls):,} indirect call sites in {len({r['function'] for r in calls}):,} source functions. "
             f"{sum(bool(r['fields']) for r in calls):,} sites have a recovered nominal field; "
             f"{sum(r['closed'] for r in calls):,} have a closed, prototype-compatible target set.**", '',
             'The C++ pass reads LLVM operands and BTF records. A field is identified by its '
             'nominal BTF record and member, through nested records/constant array offsets. '
             'All matching global initializer leaves and IR stores (including atomic writes) '
             'contribute values. Every known function is checked against the field BTF '
             'prototype and the actual call ABI. Non-field calls retain their value flow. '
             'NULL values remain distinct from function candidates.', '',
             'Private helpers whose address is not taken have a closed set of direct IR callers. '
             'Their callback parameters collect the actual arguments from those callers. '
             'Call results follow the defined body’s return values using that call’s own '
             'actual arguments; constant conditions retain only their selected arm. '
             'Externally supplied or address-taken helper parameters remain open. '
             'Static-call updates and tracepoint registrations keep the destination and '
             'stored callback paired through private wrappers.', '',
             'Callback field copies form explicit source-effect dependencies. '
             'Initializer/store targets, NULL and unresolved inputs propagate '
             'through those dependencies to a fixed point, including cycles. '
             'Partial callback loads/stores remain unresolved; field-copy '
             'analysis does not remove unattributed write or registration obligations.', '',
             'A copy from one known global object uses that object’s initializer and '
             'all stores that can reach it, following private caller arguments. '
             'A store with an unresolved destination still contributes to every '
             'matching object. Calls retain the whole nominal field target set. '
             f"The report includes {len(data.get('object_effects', [])):,} object-specific source summaries. "
             'They do not close unresolved writes or registrations.', '',
             'Completeness is conservative. Unknown stored operands, parameters, unsupported '
             'encodings, cycles and analysis limits stay open. Erased store destinations '
             'and memory intrinsics or opaque call effects can clobber callback storage: until their source field/span '
             'effects are resolved, all field sets remain open. Direct callback arguments are '
             'recorded with their interface and producing value, but this is not a closed '
             'registration effect ledger. No observed target is granted permission by this report.', '',
             f"{len(fields):,} nominal callback fields, {len(data['callback_arguments']):,} direct "
             f"callback-argument sites, {len(data['unattributed_writes']):,} unresolved write/copy/call-effect sites "
             '(including integer writes that can carry encoded code values).', '',
             '| Open call-set reason | Sites |', '| --- | ---: |']
    lines += [f'| `{reason}` | {count:,} |' for reason,count in sorted(counts.items())]
    lines += ['', f'Full per-site locations, value flows, fields, target compatibility, initializer/store '
              f'sources, writers and callback arguments: `{args.data}`. This is discovery, not admission.', '',
              '| Source function | Indirect sites | Field sites | Closed sites |', '| --- | ---: | ---: | ---: |']
    grouped = {}
    for row in calls:
        grouped.setdefault(row['function'],[]).append(row)
    for name, rows in sorted(grouped.items()):
        lines.append(f"| `{name}` | {len(rows)} | {sum(bool(r['fields']) for r in rows)} | {sum(r['closed'] for r in rows)} |")
    lines += ['', 'Reproduce:', '', '```sh',
              f'sh tools/componentizer/static_calls/build.sh {plugin}',
              'EBPFOS_STATIC_CALL_BTF=/workspaces/canonical/20261006-2d3e88d9f/vmlinux.btf \\',
              f'EBPFOS_INDIRECT_OUT={args.data} \\',
              f'opt -load-pass-plugin={plugin} \\',
              '  -passes=ebpfos-indirect-discovery,verify -disable-output \\',
              '  /workspaces/canonical/20261006-2d3e88d9f/linked-ir.bc',
              'python3 experiments/sc-static-calls/indirect.py \\',
              f'  --data {args.data}', '```']
    args.report.write_text('\n'.join(lines)+'\n')
    print(lines[4])


if __name__ == '__main__':
    main()
