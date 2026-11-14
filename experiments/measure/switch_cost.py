"""What one configuration switch costs, stage by stage, from the tree's own stamps.

A switch rewrites `kernel.config`, and every lowering stage edge names it
(`tools/aot/units.mk`: `$(CONFIG)`), so make reruns each stage of each unit.
The cost has two parts, and the tree records both without any hash of ours:

  runs    `units/<unit>/<stage>.stamp` moved, so the stage process ran for
          that unit.
  changed the product the stage publishes (`<stage>.bc`, or `program.o` for
          codegen) differs, so every later stage reran on new bytes. A stage
          whose output came out byte-identical keeps its file and its time
          (`tools/aot/outputs.py`), so runs with unchanged products are
          exactly the saving a cache of the switch could make.

The switch's window decides: run this after it with the window's start and
the same end. Nothing is deleted or recomputed, and nothing needs a baseline
or a saved copy: this only reads mtimes make already maintains.

usage:
  python3 experiments/measure/switch_cost.py --tree T --since 2026-11-15T00:02Z \
      --csv experiments/measure/rungs/02-network/switch-cost.csv
"""
import argparse
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path

PRODUCTS = {'codegen': 'program.o'}


def stamps(tree):
    """Every stage's stamp, and the product it publishes, per unit."""
    for unit in (Path(tree)/'units').iterdir():
        if not unit.is_dir():
            continue
        for stamp in unit.glob('*.stamp'):
            product = unit/PRODUCTS.get(stamp.stem, stamp.stem+'.bc')
            yield (unit.name, stamp.stem, stamp.stat().st_mtime,
                   product.stat().st_mtime if product.exists() else None)


def instant(text):
    return datetime.fromisoformat(text.replace('Z', '+00:00')).timestamp()


def main():
    parser = argparse.ArgumentParser(description=__doc__,
                                     formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument('--tree', type=Path, required=True)
    parser.add_argument('--since', help='window start, a UTC timestamp (report mode)')
    parser.add_argument('--until', help='window end; default: now')
    parser.add_argument('--csv', type=Path, help='append one row per stage here')
    args = parser.parse_args()
    current = list(stamps(args.tree))
    since, until = instant(args.since), (
        instant(args.until) if args.until else datetime.now(timezone.utc).timestamp())

    def in_window(time):
        return time is not None and since <= time <= until

    rerun, changed, total = Counter(), Counter(), Counter()
    for unit, stage, stamp, product in current:
        total[stage] += 1
        rerun[stage] += in_window(stamp)
        changed[stage] += in_window(product)
    print(f'window {args.since} .. {args.until}')
    print(f'units in the tree: {len({unit for unit, *_ in current})}')
    print('stage,runs,products_changed,stamps_in_tree')
    rows = [(stage, rerun[stage], changed[stage], total[stage])
            for stage in sorted(total, key=lambda name: (-rerun[name], name))]
    for row in rows:
        print(','.join(map(str, row)))
    if args.csv:
        new = not args.csv.is_file()
        with args.csv.open('a') as stream:
            if new:
                stream.write('since,stage,runs,products_changed,stamps_in_tree\n')
            for stage, runs, changes, in_tree in rows:
                stream.write(f'{args.since},{stage},{runs},{changes},{in_tree}\n')


if __name__ == '__main__':
    main()