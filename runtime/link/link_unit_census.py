"""Compare source-unit preparation on frozen name cohorts, without claiming execution."""
import argparse
import csv
import gzip
import json
from collections import Counter
from pathlib import Path

from runtime.link.link_units import read, transactions, units


def compare(before, after, names, *, reserve_entries=False):
    selections = [[name] for name in names]
    old = transactions(before, selections, reserve_entries=reserve_entries)
    new = transactions(after, selections, reserve_entries=reserve_entries)
    rows = []
    for name, previous, current in zip(names, old, new):
        was, now = previous['status'] == 'prepared', current['status'] == 'prepared'
        change = ('retained' if was else 'gained') if now else ('lost' if was else 'blocked')
        rows.append(dict(function=name, change=change, before=previous, after=current,
                         added=sorted(set(current['symbols']) - set(previous['symbols'])),
                         removed=sorted(set(previous['symbols']) - set(current['symbols']))))
    return rows


def main(arguments=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--before', type=Path, required=True, help='reader inventory JSON[.gz]')
    parser.add_argument('--after', type=Path, required=True, help='reader inventory JSON[.gz]')
    parser.add_argument('--cohort', action='append', required=True, help='LABEL=one-name-per-line file')
    parser.add_argument('--reserve-entries', action='store_true',
                        help='also count units needing entry reservation; default requires existing entries')
    parser.add_argument('--out', type=Path, required=True)
    args = parser.parse_args(arguments)
    before, after = units(read(args.before)), units(read(args.after))
    args.out.mkdir(parents=True, exist_ok=True)
    summary = {}
    summary_rows = []
    with gzip.open(args.out/'functions.csv.gz', 'wt') as stream:
        writer = csv.writer(stream, lineterminator='\n')
        writer.writerow(['cohort', 'function', 'change', 'before', 'after', 'before_entries',
                         'after_entries', 'added_entries', 'removed_entries', 'reason'])
        with gzip.open(args.out/'details.jsonl.gz', 'wt') as details:
            for specification in args.cohort:
                label, filename = specification.split('=', 1)
                names = [line.strip() for line in Path(filename).read_text().splitlines()
                         if line.strip() and not line.lstrip().startswith('#')]
                rows = compare(before, after, names, reserve_entries=args.reserve_entries)
                counts = Counter(row['change'] for row in rows)
                summary[label] = dict(names=len(names), **counts)
                metrics = dict(names=len(names), reserve_entries=int(args.reserve_entries),
                               before_prepared=counts['retained'] + counts['lost'],
                               after_prepared=counts['retained'] + counts['gained'],
                               **{key: counts[key] for key in ['retained', 'blocked', 'gained', 'lost']})
                summary_rows.extend([label, key, '', value, ''] for key, value in metrics.items())
                for row in rows:
                    previous, current = row['before'], row['after']
                    if row['change'] == 'lost':
                        summary_rows.append([label, 'lost_name', row['function'], 1,
                                             json.dumps(current['refusals'])])
                    writer.writerow([label, row['function'], row['change'], previous['status'],
                                     current['status'], len(previous['symbols']), len(current['symbols']),
                                     len(row['added']), len(row['removed']),
                                     ';'.join(sorted({r['reason'] for r in current['refusals']}))])
                    details.write(json.dumps(dict(cohort=label, **row))+'\n')
    with (args.out/'results.csv').open('w') as stream:
        writer = csv.writer(stream, lineterminator='\n')
        writer.writerow(['cohort', 'metric', 'function', 'value', 'reason'])
        writer.writerows(summary_rows)
    (args.out/'summary.json').write_text(json.dumps(dict(
        scope='source-unit preparation; no compile, admission or execution claim',
        reserve_entries=args.reserve_entries,
        cohorts=summary), indent=2)+'\n')


if __name__ == '__main__':
    main()
