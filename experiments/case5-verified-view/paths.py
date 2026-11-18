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

SUFFIX = re.compile(r'\.(isra|constprop|cold|part|clone)\.\d+$|\.llvm\.\d+$')
CALL = re.compile(r'\bcall\s+[0-9a-f]+ <(.+?)(?:\+0x[0-9a-f]+)?>')


def definition(name):
    """A definition name, with the compiler's local-copy decorations removed."""
    return SUFFIX.sub('', name)


def call_graph(vmlinux):
    """Every static call edge in the image: caller -> set of callees."""
    text = subprocess.run(['objdump', '-d', vmlinux], capture_output=True,
                          text=True, check=True).stdout
    edges, current = collections.defaultdict(set), None
    for line in text.splitlines():
        header = re.match(r'^[0-9a-f]+ <(.+)>:$', line)
        if header:
            current = header.group(1)
            continue
        target = CALL.search(line)
        if target and current:
            edges[current].add(target.group(1))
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


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--vmlinux', required=True)
    parser.add_argument('--census', required=True)
    parser.add_argument('--out')
    parser.add_argument('--root', action='append', default=[],
                        help='entry function; repeatable, all roots share one path')
    parser.add_argument('--graph', help='reuse a retained graph instead of disassembling')
    args = parser.parse_args(argv)

    edges = json.load(open(args.graph)) if args.graph else call_graph(args.vmlinux)
    if args.graph is None and args.out:
        with open(args.out + '.graph.json', 'w') as handle:
            json.dump({name: sorted(callees) for name, callees in edges.items()}, handle)
    status = verdicts(args.census)
    reached = closure(edges, args.root)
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