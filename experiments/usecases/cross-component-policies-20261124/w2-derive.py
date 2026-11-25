"""Derive a W2 package variant that drops named entries (USECASE, 2026-11-25).

The W2 candidate breaks TCP receive in `tcp_recvmsg_locked`: five separate
boots WARNed in that compiled body and none reached the end of the realtime
window (see uc2-agent-self-change/will-agent-20261124/case2-result.md). This
tool republishes the same admission set without the named functions, through the
same `runtime.link.image.prepare` the original package used, so the remaining
entries are byte-identical and only the dropped ones differ.

usage: w2-derive.py --from SOURCE --out DIR --drop tcp_recvmsg_locked [--drop ...]
"""
import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT))


def descriptors(source):
    """Every bound entry of a package, in the package's own order."""
    rows = []
    for folder in sorted((source / 'units').glob('*/bound')):
        path = folder / 'entries.json'
        if not path.is_file():
            raise SystemExit(f'{folder}: no entries.json')
        rows.extend(json.loads(path.read_text()))
    return rows


def main():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument('--from', dest='source', type=Path, required=True)
    parser.add_argument('--out', type=Path, required=True)
    parser.add_argument('--drop', action='append', default=[],
                        help='program name to leave out; repeatable')
    parser.add_argument('--dry-run', action='store_true')
    args = parser.parse_args()

    rows = descriptors(args.source)
    kept = [r for r in rows if r['program'] not in set(args.drop)]
    dropped = [r['program'] for r in rows if r['program'] in set(args.drop)]
    if not dropped:
        raise SystemExit(f'none of {args.drop} is in the package')
    record = dict(source=str(args.source), dropped=sorted(dropped), kept=len(kept),
                  of=len(rows), image_build=False, compile=False)
    if args.dry_run:
        print(json.dumps(record))
        return

    from runtime.link.image import prepare
    target = args.out / 'package'
    prepare(kept, target, pack_objects=False)
    (args.out / 'w2-derived.json').write_text(json.dumps(record, indent=2) + '\n')
    print(json.dumps(record))


if __name__ == '__main__':
    main()