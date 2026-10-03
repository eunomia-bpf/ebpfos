#!/usr/bin/env python3
"""Project compiled/native call edges onto a real native function-graph trace."""
import argparse
from collections import Counter, defaultdict
import csv
from pathlib import Path
import re

LINE = re.compile(r'^\s*(\d+)\)\s+(.+?)\s+\|[^|]*\|(.*)$')
CALL = re.compile(r'^(\s*)([\w.$]+)\(\)\s*([;{])\s*$')
RETURN = re.compile(r'^(\s*)}\s*/\* ([\w.$]+) \*/\s*$')


def call_edges(trace):
    stacks = defaultdict(dict)
    edges, roots, calls = Counter(), Counter(), Counter()
    mismatches = []
    for number, line in enumerate(trace.splitlines(), 1):
        match = LINE.match(line)
        if not match:
            continue
        cpu, task, body = match.groups()
        pid = task.rsplit('-', 1)[-1].strip()
        # Idle PID 0 is per CPU; ordinary tasks retain their stack on migration.
        key = (pid, cpu if pid == '0' else '')
        frames = stacks[key]
        call = CALL.match(body)
        returned = RETURN.match(body)
        if call:
            spaces, name, kind = call.groups()
            depth = len(spaces)
            parent = frames.get(depth - 2)
            calls[name] += 1
            if parent:
                edges[parent, name] += 1
            else:
                roots[name] += 1
            for level in list(frames):
                if level >= depth:
                    del frames[level]
            if kind == '{':
                frames[depth] = name
        elif returned:
            spaces, name = returned.groups()
            depth = len(spaces)
            current = frames.pop(depth, None)
            if current is not None and current != name:
                mismatches.append((number, current, name))
    if mismatches:
        raise ValueError(f'graph stack mismatches: {mismatches[:10]}')
    return edges, roots, calls


def selected(path, field='verified'):
    with path.open() as stream:
        rows = list(csv.DictReader(stream, delimiter='\t'))
    return {row['function'] for row in rows if row[field] == 'pass'}


def count(edges, roots, compiled):
    counts = Counter()
    for (caller, callee), weight in edges.items():
        counts[('C' if caller in compiled else 'N') + ('C' if callee in compiled else 'N')] += weight
    return dict(nn=counts['NN'], nc=counts['NC'], cn=counts['CN'], cc=counts['CC'],
                boundaries=counts['NC'] + counts['CN'],
                compiled_roots=sum(weight for name, weight in roots.items() if name in compiled))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--trace', type=Path, required=True)
    parser.add_argument('--coverage', action='append', default=[], metavar='LABEL=PATH')
    parser.add_argument('--compiled-file', action='append', default=[], metavar='LABEL=PATH',
                        help='actual loaded symbol set recorded by a composed guest')
    parser.add_argument('--cumulative', action='store_true',
                        help='also project nested unions of the historical admitted sets')
    parser.add_argument('--out', type=Path, required=True)
    args = parser.parse_args()
    args.out.mkdir(parents=True, exist_ok=True)
    edges, roots, calls = call_edges(args.trace.read_text())
    with (args.out/'edges.tsv').open('w') as stream:
        stream.write('caller\tcallee\tcalls\n')
        for (caller, callee), weight in sorted(edges.items()):
            stream.write(f'{caller}\t{callee}\t{weight}\n')
    with (args.out/'roots.tsv').open('w') as stream:
        stream.write('function\tcalls_parent_unobserved\n')
        for name, weight in sorted(roots.items()):
            stream.write(f'{name}\t{weight}\n')
    scenarios = [('native', set(), '')]
    for value in args.compiled_file:
        label, path = value.split('=', 1)
        scenarios.append((label, set(Path(path).read_text().split()), path))
    cumulative = set()
    sources = []
    for value in args.coverage:
        label, path = value.split('=', 1)
        compiled = selected(Path(path))
        scenarios.append((label, compiled, path))
        if args.cumulative:
            cumulative |= compiled
            sources.append(path)
            scenarios.append((label+'_cumulative_projection', cumulative.copy(), ';'.join(sources)))
    if args.coverage:
        path = args.coverage[-1].split('=', 1)[1]
        scenarios.append(('codegen_only_projection', selected(Path(path), 'bpf_codegen'), path))
    scenarios.append(('all_visible_ideal', set(calls), ''))
    summary = []
    for label, compiled, source in scenarios:
        summary.append(dict(scenario=label, compiled_functions=len(compiled),
                            compiled_visible=len(compiled & calls.keys()),
                            **count(edges, roots, compiled), coverage=source))
    with (args.out/'boundaries.tsv').open('w') as stream:
        writer = csv.DictWriter(stream, fieldnames=list(summary[0]), delimiter='\t', lineterminator='\n')
        writer.writeheader()
        writer.writerows(summary)
    lines = ['# Native BusyBox graph boundary projections', '',
             f'Trace: `{args.trace}`. {sum(calls.values()):,} visible calls, '
             f'{len(calls):,} function names, {sum(edges.values()):,} calls with an observed parent, '
             f'{sum(roots.values()):,} calls whose parent is unobserved.', '',
             'The same native trace is classified under each proposed compiled set. '
             'These are potential call-edge counts, not measured substitutions or D_L. '
             'Each historical set contains exactly its named admitted roots; their admission '
             'uses diagnostic inputs and does not prove live-argument admission. Compiled '
             'closures, inlining and uninstrumented calls can change actual boundaries. '
             'The graph sees dynamic indirect edges but does not establish that they can '
             'be directly linked. Cumulative rows are nested unions of historical names, '
             'not admission of that union in one guest. Roots with an unobserved parent '
             'are reported separately.', '',
             '| Set | Functions in set / visible | N→C | C→N | C→C | Crossing call edges | Compiled roots, unknown parent |',
             '| --- | ---: | ---: | ---: | ---: | ---: | ---: |']
    for row in summary:
        lines.append(f"| {row['scenario']} | {row['compiled_functions']} / {row['compiled_visible']} | "
                     f"{row['nc']} | {row['cn']} | {row['cc']} | {row['boundaries']} | {row['compiled_roots']} |")
    lines += ['', 'N→C needs native-entry redirection; C→N needs the typed native import boundary. '
              'C→C needs neither when it is a resolved direct link inside the same compiled root. '
              'An ordinary returning crossing also crosses back on return; twice the crossing '
              'call-edge count is the corresponding entry-plus-return transition projection. '
              'The all-visible row is an ideal endpoint, not an achieved compiled set. '
              'The codegen row includes verifier failures and is not runnable.', '',
              'Coverage inputs:', '']
    lines.extend(f'- `{label}`: `{source}`' for label, _, source in scenarios if source)
    (args.out/'boundaries.md').write_text('\n'.join(lines)+'\n')
    print('\n'.join(lines))


if __name__ == '__main__':
    main()
