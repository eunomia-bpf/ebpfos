#!/usr/bin/env python3
"""Merge independent ready snapshots without dropping resident bindings."""
import argparse
import gzip
import json
import tempfile
from pathlib import Path


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--manifest', type=Path, action='append', required=True,
                        help='resident snapshot first, then completed arrivals')
    parser.add_argument('--out', type=Path, required=True)
    parser.add_argument('--report', type=Path, required=True)
    args = parser.parse_args()
    merged, receipts = {}, []
    for path in args.manifest:
        data = path.read_bytes()
        rows = json.loads(gzip.decompress(data) if path.suffix == '.gz' else data)
        added, retained, unready = [], [], []
        for row in rows:
            name = row['function']
            if row['status'] != 'emitted':
                unready.append(name)
            elif name in merged:
                # A ready snapshot is an arrival feed, not authorization to
                # replace an existing graph. Explicit version pairs belong to
                # the controller's checked update interface.
                retained.append(name)
            else:
                merged[name] = row
                added.append(name)
        receipts.append(dict(manifest=str(path), added=added,
                             retained_resident=retained, unready=unready))
    args.out.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile(mode='w', dir=args.out.parent,
                                     prefix=args.out.name + '.', delete=False) as stream:
        temporary = Path(stream.name)
        json.dump(list(merged.values()), stream)
    temporary.replace(args.out)
    args.report.parent.mkdir(parents=True, exist_ok=True)
    args.report.write_bytes(gzip.compress(json.dumps(receipts).encode(), mtime=0))
    print(json.dumps(dict(ready=len(merged), sources=len(receipts))))


if __name__ == '__main__':
    main()
