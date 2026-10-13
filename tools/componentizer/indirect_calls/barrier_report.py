#!/usr/bin/env python3
"""Rank call-target barriers from completed WK records; never compile an image."""
import argparse
from collections import Counter, defaultdict
import csv
import gzip
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / 'experiments/wk-whole-kernel'))
from busybox_coverage import trace_names
from reachability import Reachability


def read_json(path):
    with gzip.open(path, 'rt') as stream:
        return json.load(stream)


def rank(run, core, trace, output):
    summary = read_json(run / 'summary.json.gz')
    with gzip.open(run / 'per-function.jsonl.gz', 'rt') as stream:
        rows = [json.loads(line) for line in stream]
    originals = {row['function'] for row in rows}
    assert len(originals) == len(rows) == summary['denominator']
    with gzip.open(run / 'functions.tsv.gz', 'rt') as stream:
        graph = {row['function']: row for row in csv.DictReader(stream, delimiter='\t')}
    with core.open() as stream:
        core_names = {row['function'] for row in csv.DictReader(stream)
                      if row['image_function'] == '1'}
    busybox = trace_names(trace)
    compiled = {row['function'] for row in rows if row['compiled']}
    # WK owns failure classification, dependency counts and closure verdicts.
    candidates = {row['callee']: row for row in summary['blocking_callees']
                  if row['owner'] == 'SC'}
    bindings = read_json(run / 'field-bindings.json.gz')
    static = read_json(run / 'static-bindings.json.gz')
    static_names = {}
    for binding in static['bindings']:
        static_names[binding['entry']] = binding
        # Linux's declared static-call symbol family, as emitted by its
        # headers. This joins reports; it neither decodes nor lowers code.
        key = binding['key']
        if key.startswith('__SCK__'):
            static_names['__SCT__' + key[len('__SCK__'):]] = binding
    fields, reasons, targets = defaultdict(set), defaultdict(set), defaultdict(set)
    for row in bindings['unresolved_calls']:
        name = row['function']
        fields[name].update(row['fields'])
        reasons[name].update(row['unknown'])
        targets[name].update(row['targets'])
    counts = {key: Counter() for key in ('image', 'core', 'busybox', 'compiled_original')}
    reach = Reachability(graph)
    for root in sorted(originals | busybox):
        members, external, _ = reach(root)
        blocked = (members | external) & candidates.keys()
        for group, selected in [('image', root in originals),
                                ('core', root in core_names),
                                ('busybox', root in busybox),
                                ('compiled_original', root in compiled)]:
            if selected:
                counts[group].update(blocked)
    ranked = []
    for name, row in candidates.items():
        binding = static_names.get(name)
        # A native inventory row has no compiled body. An ordinary source
        # reference to its code value remains an obligation even when marked
        # direct native calls are satisfied; it is not an open callback call.
        native_value = bool(graph.get(name, {}).get('native_entry'))
        source_targets = set(targets[name])
        source_unknown = set(reasons[name])
        if binding:
            source_targets.update(binding['targets'])
            source_unknown.update(binding['unknown'])
        ranked.append(dict(function=name,
            kind='native function value' if native_value else
                 'static' if binding else 'indirect' if name in reasons else 'other SC dependency',
            binding_key=binding['key'] if binding else '',
            busybox=counts['busybox'][name], core=counts['core'][name],
            image=counts['image'][name], compiled_original=counts['compiled_original'][name],
            wk_compiled_blockers=row['functions'], state=row['state'],
            fields=';'.join(sorted(fields[name])), known_targets=len(source_targets),
            unknown=';'.join(sorted(source_unknown)), cause=row.get('compiler_cause') or row['state']))
    ranked.sort(key=lambda row: (-row['busybox'], -row['core'], -row['image'], row['function']))
    # An independent reverse traversal checks the leading source counts.
    reverse = defaultdict(set)
    for caller, callees in reach.edges.items():
        for callee in callees:
            reverse[callee].add(caller)
    for row in ranked[:10]:
        seen, pending = set(), [row['function']]
        while pending:
            name = pending.pop()
            if name not in seen:
                seen.add(name)
                pending.extend(reverse[name])
        for group, roots in [('image', originals), ('core', originals & core_names),
                             ('busybox', busybox), ('compiled_original', compiled)]:
            assert row[group] == len(seen & roots), (row['function'], group)
    with output.open('w', newline='') as stream:
        writer = csv.DictWriter(stream, fieldnames=list(ranked[0]), lineterminator='\n')
        writer.writeheader()
        writer.writerows(ranked)
    assert output.stat().st_size <= 1_000_000
    audit = dict(run=str(run), headline={key: summary[key] for key in
        ('denominator', 'compiled', 'own_body_admitted', 'closure_complete')},
        candidates=len(ranked), core_members=len(core_names), busybox_roots=len(busybox),
        kinds=dict(Counter(row['kind'] for row in ranked)),
        reverse_checks=min(10, len(ranked)), csv_bytes=output.stat().st_size,
        scope='saved WK records; overlapping reach counts; no compiler or KVM invocation',
        top=ranked[:10])
    return audit


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--run', type=Path, required=True)
    parser.add_argument('--core', type=Path, default=ROOT / 'experiments/m2-busybox-set/CORE-132432.csv')
    parser.add_argument('--trace', type=Path,
                        default=Path('/workspaces/canonical/20261006-2d3e88d9f/canonical-executed.tsv'))
    parser.add_argument('--out', type=Path, required=True)
    args = parser.parse_args()
    print(json.dumps(rank(args.run, args.core, args.trace, args.out), indent=2))
