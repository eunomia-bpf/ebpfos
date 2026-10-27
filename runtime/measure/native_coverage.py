"""Separate native body-entry evidence from entries into containing callers."""
import argparse
from collections import Counter, defaultdict
import csv
import gzip
import json
from pathlib import Path

from runtime.link.link_units import read


def observed(directory, aliases, providers):
    sources = set()
    for path in sorted(directory.glob('executed-generation-*.trace.gz')):
        if path.name == 'executed-generation-0.trace.gz':
            continue
        for line in gzip.decompress(path.read_bytes()).decode().splitlines():
            if line.startswith('#') or ': ' not in line:
                continue
            event = line.split(': ', 1)[1].split(' <-', 1)[0].strip()
            if event in aliases:
                sources.add(providers[aliases[event]])
    return sources


def evidence(units, references, observed_sources):
    by_name = {row['function']: row for row in units}
    by_source = defaultdict(list)
    for row in units:
        by_source[row['source_name']].append(row)
    rows, ranking = [], Counter()
    for name in sorted(references):
        unit = by_name.get(name)
        if unit is None and len(by_source[name]) == 1:
            unit = by_source[name][0]
        if unit is None:
            status, filename, own, containing = 'unresolved_source_unit', 'unknown', set(), set()
        else:
            filename = unit['file']
            own = set(unit['native_definitions'])
            containing = set(unit['native_copies'])
            status = ('own_native_body_observed' if own & observed_sources else
                      'only_containing_body_observed' if containing & observed_sources else
                      'no_retained_body_entry')
        rows.append([name, status, len(own & observed_sources), len(containing & observed_sources)])
        if status != 'own_native_body_observed':
            relative = filename.split('/source/', 1)[-1]
            group = '/'.join(relative.split('/')[:2]) if not relative.startswith('/') else 'other-source-path'
            ranking[group, status] += 1
    return rows, ranking


def main(arguments=None):
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ['current', 'previous', 'versions', 'units', 'out']:
        parser.add_argument('--'+name, type=Path, required=True)
    parser.add_argument('--reference-plans', type=Path, action='append', required=True)
    args = parser.parse_args(arguments)
    providers = {provider: row[0] for line in (args.versions/'functions.tsv').read_text().splitlines()
                 for row in [line.split()] for provider in row[1:]}
    aliases = {row[0]: row[3] for line in (args.versions/'body-aliases.tsv').read_text().splitlines()
               for row in [line.split()] if row}
    old = observed(args.previous, aliases, providers)
    new = observed(args.current, aliases, providers)
    references = {row['function'] for file in args.reference_plans
                  for row in csv.DictReader(file.open()) if row['status'] == 'prepared'}
    rows, ranking = evidence(read(args.units), references, new)
    counts = Counter(row[1] for row in rows)
    args.out.mkdir(parents=True, exist_ok=True)

    def write(name, header, records):
        with (args.out/name).open('w') as stream:
            writer = csv.writer(stream, lineterminator='\n')
            writer.writerow(header)
            writer.writerows(records)

    metrics = [('previous_distinct_source_bodies', len(old)), ('current_distinct_source_bodies', len(new)),
               ('newly_observed_source_bodies', len(new-old)), ('previous_bodies_not_retained', len(old-new)),
               ('union_distinct_source_bodies', len(old | new)), *counts.items()]
    write('coverage-summary.csv', ['metric', 'value', 'scope'],
          [[key, value, 'stock retained entry observations; no claim of every call or inline branch']
           for key, value in metrics])
    for index, start in enumerate(range(0, len(rows), 5000), 1):
        write('invocation-evidence-'+str(index)+'.csv',
              ['function', 'status', 'own_entries_observed', 'containing_entries_observed'], rows[start:start+5000])
    write('unobserved-classes.csv', ['source_directory', 'status', 'historical_selections', 'scope'],
          [[group, status, count, 'absence of retained own-entry evidence; not proof of nonexecution']
           for (group, status), count in ranking.most_common()])
    write('observed-bodies.csv', ['function', 'previous', 'current'],
          [[name, int(name in old), int(name in new)] for name in sorted(old | new)])
    print(json.dumps(dict(previous=len(old), current=len(new), newly_observed=len(new-old), counts=counts)))


if __name__ == '__main__':
    main()
