"""Build the W2 package: one component version per carrier unit, one package.

Each unit goes through the existing producer (`runtime.link.source_proposal`
with the tree's own Kbuild recipe), its changed translation unit built from the
policy patches this experiment already validated, and the resulting entries are
bound to the frozen image with the existing binder and packaged by
`runtime.link.image.prepare`. No new mechanism, no image or kernel build.

usage: package.py --tree T --out DIR [--unit net/ipv4/tcp.c ...]
"""
import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT))
HERE = Path(__file__).resolve().parent

# Retained lowering runs that carry W2: the block/task/sock layers and the
# page-cache layer. Each entry names the unit and the run that produced it.
# The old scheduler bodies copied leases between unrelated tasks. They are
# omitted: the canonical scheduler preserves each task's existing lease.
RUNS = {
    'raw/cross-policy-W2receive-1626k': [
        'net/ipv4/tcp.c', 'net/ipv4/tcp_input.c', 'net/ipv4/tcp_output.c',
        'net/core/sock.c',
    ],
    'raw/cross-policy-W2cache-1626j': ['mm/filemap.c'],
    # The ordering half: the comparator and the request/bio lease carriers.
    'raw/cross-policy-W2-1626p': ['block/blk-mq-sched.c', 'block/blk-merge.c',
                                   'block/blk-flush.c', 'block/blk-mq.c',
                                   'block/bio.c', 'block/blk-core.c'],
    # The explicit setter: without it nothing writes a lease, so the carriers
    # would carry zeros and the arm would measure a no-op.
    'raw/cross-policy-W2setter-1626j': ['kernel/sys.c'],
}


def entries_for(tree, unit, run):
    folder = Path(tree) / run / 'units' / unit
    result = json.loads((folder / 'result.json').read_text())
    if result.get('status') != 'lowered':
        raise SystemExit(f'{unit} in {run} is {result.get("status")}, not lowered')
    rows = []
    for item in result.get('units') or []:
        path = Path(item['object'])
        if not path.is_file():
            raise SystemExit(f'{unit}: object missing for {item["function"]}: {path}')
        rows.append(dict(function=item['function'], object=str(path), unit=unit))
    return rows


def main():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument('--tree', type=Path, required=True)
    parser.add_argument('--out', type=Path, required=True)
    parser.add_argument('--unit', action='append',
                        help='restrict to these units; default is every W2 unit')
    parser.add_argument('--dry-run', action='store_true')
    args = parser.parse_args()

    plan = []
    for run, units in RUNS.items():
        for unit in units:
            if args.unit and unit not in args.unit:
                continue
            plan.append(dict(run=run, unit=unit, entries=entries_for(args.tree, unit, run)))
    total = sum(len(p['entries']) for p in plan)
    if not plan or not total:
        raise SystemExit('no lowered W2 unit selected')
    record = dict(tree=str(args.tree), units=[dict(run=p['run'], unit=p['unit'],
                    functions=[e['function'] for e in p['entries']]) for p in plan],
                  entries=total, compile=False, image_build=False)
    if args.dry_run:
        print(json.dumps(record))
        return
    # Bind each unit's lowered entries to the frozen image with the existing
    # binder, exactly as the single-candidate path does, then package them.
    from tools.aot.bind_koperations import TargetBindings, prepare as bind
    from runtime.link.image import prepare
    from runtime.link.source_proposal import prepare as propose
    compiler = args.tree / 'compiler'
    image = args.tree / 'inputs/native.vmlinux'
    resolver = TargetBindings(image, census=compiler / 'census-unit',
                              ids=compiler / 'koperation-ids')
    descriptors = []
    for run, units in RUNS.items():
        for unit in units:
            if args.unit and unit not in args.unit:
                continue
            folder = Path(args.tree) / run / 'units' / unit
            # The proposed contents of this unit are the projection's output
            # for the same file, which the lowering used.
            source = Path(args.tree) / run / 'projection/new' / unit
            if not source.is_file():
                raise SystemExit(f'{unit}: no projected source at {source}')
            entry_work = Path(args.out) / 'units' / unit.replace('/', '__')
            recipe = Path(unit).parent / ('.' + Path(unit).stem + '.o.cmd')
            functions = [u['function'] for u in
                         json.loads((folder / 'result.json').read_text())['units']]
            # The unit needs the policy's changed headers as well as its own
            # changed body, so the same overlay the lowering used is passed.
            overlay = Path(args.tree) / run / 'overlay.json'
            entries = propose(args.tree, recipe, functions, entry_work,
                              source=Path(source),
                              overlay=overlay if overlay.is_file() else None)
            bind(entries, resolver, entry_work / 'bound',
                 codegen=compiler / 'bpf-codegen', bind_pools=True)
            descriptors.extend(json.loads((entry_work / 'bound/entries.json').read_text()))
    args.out.mkdir(parents=True, exist_ok=True)
    # The loaders take a package folder the way every other arm's does:
    # <out>/package holds files.json and the image tables it names.
    target = args.out / 'package'
    package = prepare(descriptors, target, pack_objects=False)
    record['package'] = str(target)
    (args.out / 'w2-package.json').write_text(json.dumps(record, indent=2) + '\n')
    print(json.dumps(dict(record, package_entries=len(package.get('entries', []))
                          if isinstance(package, dict) else None)))


if __name__ == '__main__':
    main()