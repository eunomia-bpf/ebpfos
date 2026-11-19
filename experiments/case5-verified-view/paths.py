"""Verified share over the call paths a real service walks (case study 5).

Whole-image coverage says how much of the kernel is verified. This says how
much of the code one service's syscall path actually reaches is verified,
which is the number the case's own risk paragraph asks for.

The join is by definition name, after stripping the compiler's local-copy
suffixes, against a census's own rows and against `objdump -d` call targets of
the image those rows describe.

    python3 -m experiments.case5-verified-view.paths \
        --vmlinux /workspaces/store/trees/edit-loop-native/inputs/native.vmlinux \
        --census /workspaces/store/trees/edit-loop-native/raw/verified-census-20261118T040227Z \
        --root ovl_read_iter --root ovl_write_iter --root ovl_fsync \
        --out experiments/case5-verified-view/paths.csv
"""
import argparse
import collections
import csv
import json
import re
import subprocess
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

SUFFIX = re.compile(r'\.(isra|constprop|cold|part|clone)\.\d+$|\.llvm\.\d+$')
TRANSFER = re.compile(r'\b(callq?|jmpq?)\s+[0-9a-f]+ <(.+?)(?:\+0x[0-9a-f]+)?>')


def definition(name):
    """A definition name, with the compiler's local-copy decorations removed."""
    return SUFFIX.sub('', name)


def call_graph(vmlinux, indirect=None, indirect_jumps=None):
    """Named calls and tail jumps in the image: caller -> set of callees."""
    text = subprocess.run(['objdump', '-d', vmlinux], capture_output=True,
                          text=True, check=True).stdout
    edges, current = collections.defaultdict(set), None
    for line in text.splitlines():
        header = re.match(r'^[0-9a-f]+ <(.+)>:$', line)
        if header:
            current = header.group(1)
            edges[current]  # A leaf is still a real entry and reachable node.
            continue
        target = TRANSFER.search(line)
        if target and current:
            # An intra-function jump is control flow within this node. A
            # jump to another symbol is also a real way to enter that body.
            if target.group(1).startswith('call') or target.group(2) != current:
                edges[current].add(target.group(2))
        elif current and indirect is not None and re.search(r'\bcallq?\s+\*', line):
            indirect[current].append(line.strip())
        elif current and indirect_jumps is not None and re.search(r'\bjmpq?\s+\*', line):
            indirect_jumps[current].append(line.strip())
    return edges


def verdicts(census):
    """Each definition's terminating status, from the census's own rows."""
    rows = {}
    with open(census + '/entries.csv') as handle:
        for row in csv.DictReader(handle):
            rows.setdefault(definition(row['function']), row['status'])
    return rows


def closure(edges, roots):
    """Every function reachable from the roots through static calls."""
    seen, stack = set(), [root for root in roots if root in edges]
    while stack:
        name = stack.pop()
        if name in seen:
            continue
        seen.add(name)
        stack.extend(callee for callee in edges.get(name, ()) if callee not in seen)
    return seen


def measure(reached, status):
    """Counts over one path: definitions the census covers, and their verdicts."""
    counts = collections.Counter(status.get(definition(name), 'not-in-census')
                                for name in reached)
    covered = sum(count for name, count in counts.items() if name != 'not-in-census')
    return dict(reachable=len(reached), covered=covered,
                verified=counts['verified'],
                share=(counts['verified'] / covered if covered else 0.0),
                rejected=counts['rejected'], incomplete=counts['incomplete'],
                budget_exceeded=counts['budget_exceeded'], counts=counts)


def summarize_table(path, published=None, sources=None, source_root='/ebpfos/source'):
    """Describe a retained path table, without treating missing rows as verified.

    This preserves the historical covered-definition share. Complete static
    coverage additionally needs every reached row, including not-in-census.
    Neither statement establishes a container's dynamic execution boundary.
    """
    with path.open() as handle:
        rows = list(csv.DictReader(handle))
    counts = collections.Counter(row['status'] for row in rows)
    covered = len(rows) - counts['not-in-census']
    result = dict(table=str(path), reachable=len(rows), covered=covered,
                verified=counts['verified'], counts=dict(counts),
                share=counts['verified'] / covered if covered else 0.0,
                all_static_reachable_verified=bool(rows) and counts['verified'] == len(rows),
                container_execution='unmeasured', image_identity='inherited_from_table_producer')
    if published is not None:
        matched = []
        for row in rows:
            candidates = published.get(row['function'], [])
            current = candidates[0] if len(candidates) == 1 else {}
            origins = sources.get(row['function'], []) if sources is not None else []
            source = origins[0]['source'] if len(origins) == 1 else ''
            relative = source.removeprefix(source_root.rstrip('/') + '/')
            parts = Path(relative).parts[:-1] if relative != source else ()
            subsystem = '/'.join(parts[:2]) if parts else 'unknown-source'
            matched.append(dict(function=row['function'], historical_status=row['status'],
                                match='exact' if current else 'multiple' if candidates else 'absent',
                                published_verified=current.get('verified', ''),
                                published_tier=current.get('tier', ''),
                                published_cause=current.get('cause', ''),
                                source=source, subsystem=subsystem))
        groups = collections.defaultdict(list)
        for row in matched:
            groups[row['subsystem']].append(row)
        def totals(rows):
            counts = collections.Counter(row['published_tier'] for row in rows if row['match'] == 'exact')
            exact = sum(row['match'] == 'exact' for row in rows)
            return dict(retained_rows=len(rows), exact_matches=exact,
                        absent=sum(row['match'] == 'absent' for row in rows),
                        multiple=sum(row['match'] == 'multiple' for row in rows),
                        verified=counts['verified'], trusted=counts['trusted'], unknown=counts['unknown'],
                        verified_share_matched=counts['verified'] / exact if exact else None)
        result['published_comparison'] = dict(
            scope='historical_reachable_cohort_exact_names',
            graph_remeasured=False,
            matches=dict(collections.Counter(row['match'] for row in matched)),
            verified=sum(row['published_verified'] == '1' for row in matched),
            totals=totals(matched),
            subsystems={name: totals(rows) for name, rows in sorted(groups.items())},
            rows=matched)
    return result


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--vmlinux')
    parser.add_argument('--census')
    parser.add_argument('--out')
    parser.add_argument('--root', action='append', default=[],
                        help='entry function; repeatable, all roots share one path')
    parser.add_argument('--graph', help='reuse a retained graph instead of disassembling')
    parser.add_argument('--table', type=Path, action='append', default=[],
                        help='summarize retained historical path tables without an image rebuild')
    parser.add_argument('--summary-out', type=Path)
    parser.add_argument('--published-verification', type=Path,
                        help='compare retained names with the common measurement verification table')
    parser.add_argument('--source-definitions', type=Path,
                        help='common compilation-stage table supplying original C source paths')
    parser.add_argument('--source-root', default='/ebpfos/source')
    parser.add_argument('--scan-only', action='store_true',
                        help='retain a graph and its unresolved-call observations without census verdicts')
    args = parser.parse_args(argv)

    if args.table:
        published, sources = None, None
        if args.published_verification:
            # Reuse the common reader so every paginated definition row is
            # included. Exact names preserve the publisher's definition unit;
            # missing and multiple matches remain explicit observations.
            from tools.aot.link import read_tiers
            published = collections.defaultdict(list)
            for row in read_tiers(args.published_verification):
                if row['record'] == 'function':
                    published[row['function']].append(row)
            if args.source_definitions:
                sources = collections.defaultdict(list)
                for row in read_tiers(args.source_definitions):
                    if row['record'] == 'function':
                        sources[row['function']].append(row)
        with ThreadPoolExecutor(max_workers=len(args.table)) as pool:
            summaries = list(pool.map(lambda path: summarize_table(path, published, sources, args.source_root), args.table))
        report = dict(scope='retained_static_path_tables',
                      measurement_definitions='unchanged', paths=summaries)
        if args.published_verification:
            report['published_verification'] = str(args.published_verification)
        if args.source_definitions:
            report['source_definitions'] = str(args.source_definitions)
            report['subsystem_grouping'] = 'first two original C source directory components below ' + args.source_root
        text = json.dumps(report, indent=2) + '\n'
        if args.summary_out:
            args.summary_out.parent.mkdir(parents=True, exist_ok=True)
            args.summary_out.write_text(text)
        print(text, end='')
        return 0
    if not args.vmlinux or (not args.census and not args.scan_only):
        parser.error('--vmlinux and --census are required when not summarizing tables')

    indirect = collections.defaultdict(list)
    indirect_jumps = collections.defaultdict(list)
    edges = json.load(open(args.graph)) if args.graph else call_graph(args.vmlinux, indirect, indirect_jumps)
    if args.graph is None and args.out:
        with open(args.out + '.graph.json', 'w') as handle:
            json.dump({name: sorted(callees) for name, callees in edges.items()}, handle)
    reached = closure(edges, args.root)
    observations = dict(
        image=None if args.graph else dict(
            path=args.vmlinux, bytes=Path(args.vmlinux).stat().st_size,
            mtime_ns=Path(args.vmlinux).stat().st_mtime_ns),
        graph_reused=bool(args.graph),
        symbols=len(edges), leaf_symbols=sum(not targets for targets in edges.values()),
        missing_roots=[root for root in args.root if root not in edges],
        leaf_roots=[root for root in args.root if root in edges and not edges[root]],
        reachable=len(reached),
        indirect_calls=None if args.graph else {
            name: indirect[name] for name in sorted(reached) if name in indirect},
        indirect_jumps=None if args.graph else {
            name: indirect_jumps[name] for name in sorted(reached) if name in indirect_jumps},
        static_graph_only=True, container_execution='unmeasured',
        limits=['Indirect call and jump targets are not resolved.',
                'Static reachability does not establish a dynamic execution boundary.'])
    if args.out:
        with open(args.out + '.graph-info.json', 'w') as handle:
            json.dump(observations, handle, indent=2)
    if args.scan_only:
        print(json.dumps(observations, indent=2))
        return 0
    status = verdicts(args.census)
    result = measure(reached, status)
    print(f'{len(args.root)} root(s), {result["reachable"]} reachable, '
          f'{result["covered"]} covered by the census, '
          f'{result["verified"]} verified = {100 * result["share"]:.1f}%')
    print('  ' + ', '.join(f'{name} {count}'
                           for name, count in result['counts'].most_common()))
    if args.out:
        with open(args.out, 'w', newline='') as handle:
            writer = csv.writer(handle)
            writer.writerow(['function', 'status'])
            for name in sorted(reached):
                writer.writerow([name, status.get(definition(name), 'not-in-census')])
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
