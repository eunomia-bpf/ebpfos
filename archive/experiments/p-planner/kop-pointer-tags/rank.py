#!/usr/bin/env python3
"""Join source mask candidates to the measured cut admissions and failures."""
import argparse
import collections
import csv
from pathlib import Path


def read(path):
    return list(csv.DictReader(path.open(), delimiter='\t'))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--tags', type=Path, required=True)
    parser.add_argument('--decisions', type=Path, required=True)
    parser.add_argument('--coverage', type=Path, required=True)
    parser.add_argument('--source-audit', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True)
    parser.add_argument('--roots', type=Path, required=True)
    args = parser.parse_args()
    decisions = {row['function']: row for row in read(args.decisions)}
    coverage = {row['function']: row for row in read(args.coverage)}
    source_audit = {row['function']: row for row in read(args.source_audit)}
    groups = collections.defaultdict(lambda: collections.defaultdict(set))
    roots = []
    for row in read(args.tags):
        name = row['function']
        decision = decisions.get(name, {})
        first = (decision.get('cluster') == 'pointer_integer_operation' and
                 'bitwise operator' in decision.get('terminal_message', ''))
        secondary = (decision.get('typed_next_cluster') == 'pointer_integer_operation' and
                     'bitwise operator' in decision.get('typed_entry_terminal', ''))
        # Ordinary scalar masks alone are not evidence of a pointer tag.
        if not (row['origin'] == 'pointer_ssa' or row['pointer_use'] == '1'
                or first or secondary):
            continue
        key = (int(row['mask']), row['op'])
        group = groups[key]
        group['roots'].add(name)
        if coverage.get(name, {}).get('verified') == 'pass':
            group['accepted'].add(name)
            if source_audit.get(name, {}).get('status') == 'source_body':
                group['source'].add(name)
        if first:
            group['first'].add(name)
        if secondary:
            group['secondary'].add(name)
        if row['origin'] == 'pointer_ssa' and int(row['known_alignment']) > int(row['mask']):
            group['aligned'].add(name)
        roots.append(dict(row, first_pointer_bitwise_failure=int(first),
                          secondary_tag_failure=int(secondary),
                          baseline_admitted=int(name in group['accepted'])))
    fields = ['mask', 'op', 'candidate_roots', 'baseline_source_bearing', 'baseline_admitted',
              'first_pointer_bitwise_failure', 'after_typed_entry', 'known_aligned_ssa',
              'first_failure_roots']
    with args.output.open('w') as stream:
        writer = csv.DictWriter(stream, fields, delimiter='\t', lineterminator='\n')
        writer.writeheader()
        for (mask, op), group in sorted(groups.items(), key=lambda item:
                (-len(item[1]['source']), -len(item[1]['accepted']), -len(item[1]['first']),
                 -len(item[1]['secondary']), item[0])):
            writer.writerow(dict(mask=mask, op=op, candidate_roots=len(group['roots']),
                                 baseline_source_bearing=len(group['source']),
                                 baseline_admitted=len(group['accepted']),
                                 first_pointer_bitwise_failure=len(group['first']),
                                 after_typed_entry=len(group['secondary']),
                                 known_aligned_ssa=len(group['aligned']),
                                 first_failure_roots=','.join(sorted(group['first'])) or '-'))
    with args.roots.open('w') as stream:
        writer = csv.DictWriter(stream, list(roots[0]) if roots else [],
                                delimiter='\t', lineterminator='\n')
        writer.writeheader()
        writer.writerows(roots)


if __name__ == '__main__':
    main()
