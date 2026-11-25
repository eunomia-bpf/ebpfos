"""Package the 14 update-stream candidates for live publication (USECASE, 2026-11-25).

Item 21: apply and roll back, at run time, each of the update stream's
`new_runtime_candidate` commits on the Native image with the three services
running. VERIFY's stages already hold each stage's bound entries
(`stage-NN/component-version/entries.json`); this tool turns those entries into
the package folder shape the switch runner's `--switch-package` takes
(`files.json` + the tables it names), through the same
`runtime.link.image.prepare` every other arm uses.

A stage with no bound entry is not an error here: it is a recorded outcome
(stage-01's 45 components all failed at link with
`component unit source type mismatch: _raw_spin_lock`, so it has an empty
`entries.json` - the candidate exists in source but has nothing to load).

usage: packages.py --tree T --out DIR [--stage 12 ...]
"""
import argparse
import csv
import json
import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT))

STREAM = 'raw/update-stream-c642-20261124'



def main():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument('--tree', type=Path, required=True)
    parser.add_argument('--out', type=Path, required=True)
    parser.add_argument('--stage', action='append', default=[])
    parser.add_argument('--dry-run', action='store_true')
    args = parser.parse_args()

    results = {r['order']: r for r in
               csv.DictReader((args.tree/STREAM/'results.csv').open())}
    if args.stage:
        wanted = [int(s) for s in args.stage]
    else:
        wanted = [int(o) for o, r in results.items()
                  if r['status'] in ('projected', 'patch_did_not_apply')]
    record = []
    for order in sorted(wanted):
        stage = f'stage-{order:02d}'
        result = results[str(order)]
        entries_path = args.tree/STREAM/stage/'component-version/entries.json'
        entries = json.loads(entries_path.read_text()) if entries_path.is_file() else []
        record.append(dict(order=order, stage=stage, commit=result['commit'],
                           status=result['status'], entries=len(entries),
                           prefix_complete=result['candidate_is_complete_prefix']))
    if args.dry_run:
        print(json.dumps(record, indent=1))
        return

    from runtime.link.image import prepare
    built = []
    for item in record:
        stage = item['stage']
        entries = json.loads((args.tree/STREAM/stage/'component-version/entries.json').read_text())
        target = args.out/stage/'package'
        if entries:
            prepare(entries, target, pack_objects=False)
        item['package'] = str(target) if entries else None
        item['files'] = sum(1 for _ in (target/'files.json').open()) if entries else 0
        built.append(item)
    (args.out/'packages.json').write_text(json.dumps(built, indent=1) + '\n')
    for b in built:
        print(b['stage'], b['commit'][:10], 'entries', b['entries'],
              'package', 'yes' if b['package'] else 'none')


if __name__ == '__main__':
    main()