"""Tables that already have a BPF hook, read from the image's own source.

The claim is about replacing code *below* existing hooks, so a component whose
operations table already is a struct_ops type the kernel registers for BPF is
excluded: upstream can replace those implementations through struct_ops
already. The set of such types is not listed here; it is read from the image's
kernel source, where every registration names its type:

    register_bpf_struct_ops(&bpf_tcp_congestion_ops, tcp_congestion_ops)

A component is excluded when the BTF type of one of its operations tables is
in that set. With no catalog argument the tool prints the registered types and
counts how many of a scope's selection uses them.

usage: hooked.py --tree T [--scope components] [--kernel kernel] [--out DIR]
"""
import argparse
import csv
import gzip
import json
import re
from pathlib import Path
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT))

REGISTRATION = re.compile(r'register_bpf_struct_ops\s*\(\s*&?\w+\s*,\s*(\w+)\s*\)')


def hooked_types(kernel):
    """Every type the image registers for BPF struct_ops, from its own source."""
    names = subprocess.run(['git', '-C', str(kernel), 'grep', '-l', '-e',
                            'register_bpf_struct_ops(', '--', '*.c'],
                           capture_output=True, text=True, check=True).stdout.split()
    found = {}
    for name in names:
        text = subprocess.run(['git', '-C', str(kernel), 'show', 'HEAD:'+name],
                              capture_output=True, text=True, check=True).stdout
        for match in REGISTRATION.finditer(text):
            found.setdefault(match.group(1), name)
    return found


def tables(component):
    """The BTF types of a component's operations tables."""
    return {table.get('type') for table in component.get('operations_tables') or []
            if table.get('type')}


def main():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument('--tree', type=Path, required=True)
    parser.add_argument('--scope', default='components')
    parser.add_argument('--catalog', type=Path, help='a component catalog to classify')
    parser.add_argument('--kernel', type=Path, default=ROOT/'kernel')
    parser.add_argument('--out', type=Path)
    args = parser.parse_args()
    tree = args.tree.resolve()
    out = (args.out or tree/'raw/components/hooked').resolve()
    out.mkdir(parents=True, exist_ok=True)
    types = hooked_types(args.kernel)
    rows = []
    if args.catalog:
        with gzip.open(args.catalog, 'rt') as stream:
            catalog = json.load(stream)
        for component in catalog.get('components') or []:
            seen = tables(component)
            hooked = sorted(seen & set(types))
            rows.append(dict(component=component['id'], tables=';'.join(sorted(seen)),
                             hooked_types=';'.join(hooked),
                             registered_in=';'.join(sorted({types[name] for name in hooked}))))
    with (out/'hooked.csv').open('w', newline='') as stream:
        writer = csv.DictWriter(stream, fieldnames=list(rows[0]) if rows else ['component'])
        writer.writeheader()
        writer.writerows(rows)
    result = dict(scope=args.scope, catalog=str(args.catalog or ''), kernel=str(args.kernel),
                  registered=len(types), types=sorted(types),
                  tables_seen=len(rows), excluded=sum(1 for row in rows if row['hooked_types']),
                  csv=str(out/'hooked.csv'))
    (out/'hooked.json').write_text(json.dumps(result, indent=2)+chr(10))
    print(json.dumps({key: result[key] for key in
                      ('registered', 'tables_seen', 'excluded')}))
    print(json.dumps(result['types']))
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
