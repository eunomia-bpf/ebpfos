"""Rename a tree's units from module-function to module_number, keeping every built file and its time.

The first tree named units after their functions; those names reached BTF
names through constant pools, where '-' and '.' are not identifier
characters, and the guest kernel rejected that BTF (experiments/edit-loop,
2026-11-07). usage: rename_units.py TREE
"""
import json
import os
import sys
from pathlib import Path

tree = Path(sys.argv[1])
sources, units, prepared = tree/'src', tree/'units', tree/'inputs/prepared'
rows = json.loads((sources/'index.json').read_text())
ids, renames = {}, {}
for number, row in enumerate(sorted(rows, key=lambda row: row['name'])):
    ids[f"{row['module']}:{row['function']}"] = number
    renames[row['name']] = f"{row['module']}_{number}"


def keep_time(path, write):
    status = path.stat()
    write()
    os.utime(path, ns=(status.st_atime_ns, status.st_mtime_ns))


for old, new in renames.items():
    if (sources/(old+'.bc')).exists():
        os.rename(sources/(old+'.bc'), sources/(new+'.bc'))
    if (units/old).is_dir():
        os.rename(units/old, units/new)
        unit = units/new
        link = unit/'source.bc'
        if link.is_symlink():
            link.unlink()
            link.symlink_to(os.path.relpath(sources/(new+'.bc'), unit))
        result = unit/'result.json'
        if result.is_file():
            data = json.loads(result.read_text())
            data['id'] = new
            data.pop('function', None)
            if data.get('object'):
                data['object'] = str(unit/'program.o')
            keep_time(result, lambda: result.write_text(json.dumps(data, indent=2)+'\n'))
    if (prepared/old).is_dir():
        os.rename(prepared/old, prepared/new)
for row in rows:
    row['name'] = renames[row['name']]
rows.sort(key=lambda row: row['name'])
(sources/'ids.json').write_text(json.dumps(ids, indent=1, sort_keys=True)+'\n')
index = sources/'index.json'
keep_time(index, lambda: index.write_text(json.dumps(rows, indent=1)+'\n'))
print(json.dumps(dict(renamed=len(renames))))
