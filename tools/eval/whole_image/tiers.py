#!/usr/bin/env python3
"""Project saved census outcomes by explicitly recorded verifier options A-F."""
import argparse
from collections import Counter
import csv
import gzip
import json
from pathlib import Path

OPTIONS = frozenset('ABCDEF')
FIELDS = ['tier', 'functions', 'compiled', 'own_body_admitted', 'closure_complete', 'verified_linked']


def tier(row):
    # An old row lacking the new compiler record establishes no option tier.
    value = row.get('verifier_scope_options')
    if value is None:
        return 'unrecorded'
    if not isinstance(value, list) or any(option not in OPTIONS for option in value):
        return 'unrecorded'
    return '+'.join(sorted(set(value))) or 'no_scope_options'


def project(source, entries, out, frozen=None):
    out.mkdir(parents=True, exist_ok=True)
    links = {}
    if entries is not None:
        with gzip.open(entries, 'rt') as stream:
            for line in stream:
                row = json.loads(line)
                links[row['function']] = bool(row.get('linked'))
    groups = {}
    parts, writer, stream = [], None, None
    seen = set()
    try:
        with gzip.open(source, 'rt') as records:
            for index, line in enumerate(records):
                row = json.loads(line);name = row['function']
                if name in seen:raise ValueError('duplicate census name: ' + name)
                seen.add(name)
                value = tier(row)
                group = groups.setdefault(value, Counter())
                record = dict(function=name, tier=value, compiled=int(bool(row.get('compiled'))),
                    own_body_admitted=int(bool(row.get('admitted'))),
                    closure_complete=int(bool(row.get('closure_complete'))),
                    verified_linked=int(links.get(name, False)) if entries is not None else '')
                group['functions'] += 1
                group.update({key: record[key] for key in FIELDS[2:] if record[key] != ''})
                if index % 4000 == 0:
                    if stream is not None:stream.close()
                    path = out / f'functions-{index // 4000 + 1:02d}.csv';parts.append(path)
                    stream = path.open('w')
                    writer = csv.DictWriter(stream, fieldnames=list(record), lineterminator='\n')
                    writer.writeheader()
                writer.writerow(record)
    finally:
        if stream is not None:stream.close()
    if set(links) - seen:raise ValueError('entry table contains names outside the source census')
    with (out / 'results.csv').open('w') as stream:
        writer = csv.DictWriter(stream, fieldnames=FIELDS, lineterminator='\n');writer.writeheader()
        for value, counts in sorted(groups.items()):
            record=dict(tier=value, **counts)
            if entries is None:record['verified_linked']=''
            writer.writerow(record)
    for path in parts:
        if path.stat().st_size > 1_000_000:raise ValueError('CSV exceeds repository limit: ' + str(path))
    if frozen is not None and entries is not None:
        cohorts=json.loads(gzip.decompress(frozen.read_bytes()))
        summary=[]
        for label,names in cohorts.items():
            retained=0
            with (out/('frozen-'+label+'.csv')).open('w') as stream:
                writer=csv.writer(stream,lineterminator='\n')
                writer.writerow(['function','present_in_census','verified_linked'])
                for name in names:
                    retained+=int(links.get(name,False))
                    writer.writerow([name,int(name in seen),int(links.get(name,False))])
            summary.append([label,len(names),retained,len(names)-retained,len(set(names)-seen)])
        with (out/'frozen.csv').open('w') as stream:
            writer=csv.writer(stream,lineterminator='\n')
            writer.writerow(['cohort','names','retained_bindings','lost_bindings','absent_names'])
            writer.writerows(summary)
    return dict(functions=len(seen), groups={key:dict(value) for key,value in groups.items()},
        entries_supplied=entries is not None, source=str(source), entries=str(entries) if entries else None,
        fully_proven='not inferred from option metadata; retains the original proof definition')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--source', type=Path, required=True)
    parser.add_argument('--entries', type=Path)
    parser.add_argument('--out', type=Path, required=True)
    parser.add_argument('--frozen',type=Path,help='saved JSON old/new name lists; report both without changing the cohort')
    args = parser.parse_args()
    print(json.dumps(project(args.source, args.entries, args.out,args.frozen), sort_keys=True))


if __name__ == '__main__':
    main()
