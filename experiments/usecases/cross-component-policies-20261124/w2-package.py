"""Prepare selected W2 or W3 source participants with the existing producer.

Each unit goes through the existing producer (`runtime.link.source_proposal`
with the tree's own Kbuild recipe), its changed translation unit built from the
retained policy patches, and the resulting entries are
bound to the frozen image with the existing binder and packaged by
`runtime.link.image.prepare`. No new mechanism, no image or kernel build.

usage: w2-package.py --tree T --out DIR [--policy W2|W3b] [--unit UNIT ...]
"""
import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT))
HERE = Path(__file__).resolve().parent

# Retained lowering inputs for the current source layers. The obsolete
# recvmsg, scheduler-neighbor, folio-wait and transmit-time lease adoption
# bodies are omitted. Same-source bodies still need header/holder closure;
# omission here is not a compatibility or installation proof.
# CPU selection now has its own source version; the clear setter is current.
RUNS = {
    # Every common coalescer carries the bytes' existing aggregate. TCP's
    # wrapper is now unchanged; do not reintroduce its historical adoption.
    'raw/W2-coalesce-owner-source-20261127': ['net/core/skbuff.c'],
    # Explicit send payload; common initialization/copy/split is above.
    'raw/W2-send-copy-source-20261126': ['net/ipv4/tcp.c'],
    # Queued work and worker borrow/restore use the current source family.
    'raw/W2-writeback-initiator-source-20261126': ['fs/fs-writeback.c'],
    'raw/W2-cpu-current-headers-20261126': ['kernel/sched/fair.c'],
    # The ordering half: the comparator and the request/bio lease carriers.
    'raw/cross-policy-W2-1626p': ['block/blk-mq-sched.c', 'block/blk-merge.c',
                                   'block/blk-flush.c', 'block/blk-mq.c',
                                   'block/bio.c', 'block/blk-core.c',
                                   'kernel/fork.c'],
    # The explicit setter: without it nothing writes a lease, so the carriers
    # would carry zeros and the arm would measure a no-op.
    'raw/W2-lease-clear-20261126': ['kernel/sys.c'],
}

# Current W3 source layers share the inline charging-scope accessor. Reclaim
# has no policy change; migration has no emitted root in the frozen config.
W3_RUNS = {
    'raw/W3-active-owner-inline-source-20261126': ['mm/memcontrol.c'],
    'raw/W3-default-page-source-20261126': ['mm/page_alloc.c'],
    'raw/W3-nolock-source-20261126': ['mm/slub.c'],
    'raw/W3-vmalloc-source-20261126': ['mm/vmalloc.c'],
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
    parser.add_argument('--policy', choices=('W2', 'W3b'), default='W2')
    parser.add_argument('--unit', action='append',
                        help='restrict to these units; default is every selected policy unit')
    parser.add_argument('--dry-run', action='store_true')
    args = parser.parse_args()
    runs = RUNS if args.policy == 'W2' else W3_RUNS

    plan = []
    for run, units in runs.items():
        for unit in units:
            if args.unit and unit not in args.unit:
                continue
            plan.append(dict(run=run, unit=unit, entries=entries_for(args.tree, unit, run)))
    total = sum(len(p['entries']) for p in plan)
    if not plan or not total:
        raise SystemExit('no lowered policy unit selected')
    record = dict(policy=args.policy, tree=str(args.tree), units=[dict(run=p['run'], unit=p['unit'],
                    functions=[e['function'] for e in p['entries']]) for p in plan],
                  entries=total, compile=True, image_build=False,
                  original_field_facts=True,
                  source_identity='canonical kernel path with the retained projection overlay')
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
    for run, units in runs.items():
        for unit in units:
            if args.unit and unit not in args.unit:
                continue
            folder = Path(args.tree) / run / 'units' / unit
            # The proposed contents of this unit are the projection's output
            # for the same file, which the lowering used.
            projected_source = Path(args.tree) / run / 'projection/new' / unit
            if not projected_source.is_file():
                raise SystemExit(f'{unit}: no projected source at {projected_source}')
            entry_work = Path(args.out) / 'units' / unit.replace('/', '__')
            recipe = Path(unit).parent / ('.' + Path(unit).stem + '.o.cmd')
            functions = [u['function'] for u in
                         json.loads((folder / 'result.json').read_text())['units']]
            # The unit needs the policy's changed headers as well as its own
            # changed body, so the same overlay the lowering used is passed.
            overlay = Path(args.tree) / run / 'overlay.json'
            # The overlay supplies changed contents under the original logical
            # source name, as in the single-function producer. Staging paths
            # must not become Native literal/import names. Only original
            # unchecked field facts are carried into the changed body.
            entries = propose(args.tree, recipe, functions, entry_work,
                              source=ROOT / 'kernel' / unit,
                              overlay=overlay, original=True)
            bind(entries, resolver, entry_work / 'bound',
                 codegen=compiler / 'bpf-codegen', bind_pools=True)
            descriptors.extend(json.loads((entry_work / 'bound/entries.json').read_text()))
    args.out.mkdir(parents=True, exist_ok=True)
    # The loaders take a package folder the way every other arm's does:
    # <out>/package holds files.json and the image tables it names.
    target = args.out / 'package'
    package = prepare(descriptors, target, pack_objects=False)
    record['package'] = str(target)
    marker = 'w2-package.json' if args.policy == 'W2' else 'w3-package.json'
    (args.out / marker).write_text(json.dumps(record, indent=2) + '\n')
    print(json.dumps(dict(record, package_entries=len(package.get('entries', []))
                          if isinstance(package, dict) else None)))


if __name__ == '__main__':
    main()
