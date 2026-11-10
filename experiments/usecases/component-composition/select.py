"""Choose components by what the application executes, not by closure size.

Inputs are all measured, none listed:
  reach.csv    which holders' entries the running application's kprobes hit
               (reach.py), and how often;
  hooked.json  the struct_ops types the image registers for BPF (hooked.py);
  components   the discovery scope's catalog and its per-component tables.

A holder is eligible when the application reached at least one of its entries
and none of its operations tables is an already-hooked struct_ops type. The
order is by entry hits, so the components the workload actually runs come
first. Nothing here names a function, a file or a subsystem.

usage: select.py --tree T --reach DIR/reach.csv --scope components-view \
    --related DIR/relatives.csv --out DIR [--wanted 8]
"""
import argparse
import csv
import gzip
import json
from pathlib import Path
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT))
HERE = Path(__file__).resolve().parent


def reachable(path):
    """Holders with at least one reached entry, by hits."""
    rows = {}
    for row in csv.DictReader(open(path)):
        if int(row['reached_entries'] or 0) > 0:
            rows[row['holder']] = dict(family=row['family'], members=int(row['members']),
                                       entry_points=int(row['entry_points']),
                                       reached=int(row['reached_entries']),
                                       hits=int(row['entry_hits']))
    return rows


def hooked(path):
    """Operations table types the image registers for BPF struct_ops."""
    return set(json.loads(Path(path).read_text())['types'])


def tables(catalog, holders):
    """Component id -> its operations table types, from the selection catalog."""
    found = {}
    for component in catalog:
        if component['id'] in holders:
            found[component['id']] = sorted({table.get('type') for table in
                                             component.get('operations_tables') or []
                                             if table.get('type')})
    return found


def main():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument('--tree', type=Path, required=True)
    parser.add_argument('--reach', type=Path, required=True)
    parser.add_argument('--hooked', type=Path, required=True)
    parser.add_argument('--scope', default='components-view')
    parser.add_argument('--related', type=Path, help='relatives.csv for version candidates')
    parser.add_argument('--out', type=Path, required=True)
    parser.add_argument('--wanted', type=int, default=8)
    args = parser.parse_args()
    tree, out = args.tree.resolve(), args.out.resolve()
    out.mkdir(parents=True, exist_ok=True)
    reach = reachable(args.reach)
    registered = hooked(args.hooked)
    with gzip.open(tree/'inputs'/args.scope/'selection/catalog.json.gz', 'rt') as stream:
        catalog = json.load(stream).get('components') or []
    held = tables(catalog, set(reach))
    versions = {}
    if args.related and args.related.is_file():
        for row in csv.DictReader(open(args.related)):
            if row['holder'] in reach:
                versions.setdefault(row['holder'], set()).add(row['release'])
    rows = []
    for holder, data in reach.items():
        seen = held.get(holder, [])
        blocked = sorted(set(seen) & registered)
        rows.append(dict(**data, holder=holder, tables=';'.join(seen),
                         hooked_types=';'.join(blocked),
                         versions=len(versions.get(holder, ())),
                         selected=not blocked))
    rows.sort(key=lambda row: (not row['selected'], -row['hits'], row['holder']))
    with (out/'selected.csv').open('w', newline='') as stream:
        writer = csv.DictWriter(stream, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)
    chosen = [row for row in rows if row['selected']][:args.wanted]
    result = dict(scope=args.scope, reach=str(args.reach), reachable=len(rows),
                  excluded_hooked=sum(1 for row in rows if row['hooked_types']),
                  selected=[dict(holder=row['holder'], family=row['family'],
                                 hits=row['hits'], members=row['members'],
                                 versions=row['versions']) for row in chosen],
                  csv=str(out/'selected.csv'))
    (out/'selected.json').write_text(json.dumps(result, indent=2)+chr(10))
    print(json.dumps({key: result[key] for key in
                      ('reachable', 'excluded_hooked')} | {'selected': [
                          row['holder'] for row in result['selected']]}))
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
