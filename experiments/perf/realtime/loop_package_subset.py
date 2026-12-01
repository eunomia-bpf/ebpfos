"""Derive a scoped-version package from a prepared one by listing entries to leave Native.

usage: loop_package_subset.py SOURCE_PACKAGE DEST_PACKAGE FUNCTION...

Nothing is compiled: the destination holds its own image.tsv (the source plan
without the named functions) and files.json, and links every other source file.
"""
import json
import os
import sys
from pathlib import Path

source, destination, names = Path(sys.argv[1]), Path(sys.argv[2]), set(sys.argv[3:])
destination.mkdir(parents=True)
plan = source.joinpath('image.tsv').read_text().splitlines()
kept, dropped = [], []
for line in plan:
    fields = line.split('\t')
    (dropped if fields[1] in names or fields[2] in names else kept).append(line)
missing = names-{line.split('\t')[1] for line in dropped}-{line.split('\t')[2] for line in dropped}
destination.joinpath('image.tsv').write_text('\n'.join(kept)+'\n')
files = json.loads(source.joinpath('files.json').read_text())
files['image.tsv'] = str(destination/'image.tsv')
destination.joinpath('files.json').write_text(json.dumps(files, indent=1)+'\n')
for item in source.iterdir():
    if item.name not in ('image.tsv', 'files.json'):
        os.symlink(item, destination/item.name)
print(json.dumps(dict(source_entries=len(plan), kept=len(kept), dropped=[l.split('\t')[1] for l in dropped],
                      not_in_plan=sorted(missing))))
