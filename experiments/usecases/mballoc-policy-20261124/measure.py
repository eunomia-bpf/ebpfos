"""Extents per PostgreSQL file in one guest's ext4 image, read-only (debugfs, e2freefrag)."""
import argparse
import csv
import json
import re
import subprocess
from pathlib import Path

LEAF = re.compile(r'^\s*\d+/\s*\d+\s+\d+/\s*\d+\s')


def debugfs(image, commands):
    """Run commands read-only; return each command's output."""
    # coordinator 2026-11-25: -c (catastrophic, read-only) reads an image whose guest stopped before the
    # journal checkpoint; the block-bitmap checksum then mismatches and plain debugfs refuses to open it.
    text = subprocess.run(['debugfs', '-c', '-f', '-', str(image)], input='\n'.join(commands)+'\n',
                          capture_output=True, text=True, check=True).stdout
    parts, current = {}, None
    for line in text.splitlines():
        if line.startswith('debugfs: '):
            current = line[len('debugfs: '):]
            parts[current] = []
        elif current is not None:
            parts[current].append(line)
    return parts


def walk(image, roots):
    files, pending = [], list(roots)
    while pending:
        listed = debugfs(image, ['ls -p '+d for d in pending])
        pending = []
        for command, lines in listed.items():
            directory = command[len('ls -p '):]
            for line in lines:
                field = line.strip().strip('/').split('/')
                if len(field) < 5 or field[4] in ('.', '..'):  # directories print no size field
                    continue
                path = directory.rstrip('/')+'/'+field[4]
                mode = int(field[1], 8) & 0o170000  # debugfs prints 040700 and 100600
                if mode == 0o040000:
                    pending.append(path)
                elif mode == 0o100000:
                    files.append(dict(path=path, size=int(field[5]) if len(field) > 5 and field[5] else 0))
    return files


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--image', type=Path, required=True)
    p.add_argument('--arm', required=True)
    p.add_argument('--out', type=Path, required=True)
    a = p.parse_args()
    a.out.mkdir(parents=True, exist_ok=True)
    rel, wal = f'/{a.arm}-rel/data', f'/{a.arm}-wal/pg_wal'
    files = walk(a.image, [rel+'/base', rel+'/global', wal])
    extents = debugfs(a.image, ['ex -l '+f['path'] for f in files])
    for f in files:
        f['extents'] = sum(1 for line in extents.get('ex -l '+f['path'], []) if LEAF.match(line))
        f['class'] = 'wal' if f['path'].startswith(wal) else 'relation'
    with (a.out/'extents.csv').open('w') as stream:
        writer = csv.DictWriter(stream, fieldnames=['class', 'path', 'size', 'extents'])
        writer.writeheader()
        writer.writerows(files)
    free = subprocess.run(['e2freefrag', str(a.image)], capture_output=True, text=True).stdout
    (a.out/'e2freefrag.txt').write_text(free)
    summary = {}
    for kind in ('relation', 'wal'):
        rows = [f for f in files if f['class'] == kind and f['size'] > 65536]
        summary[kind] = dict(files_over_64k=len(rows), extents=sum(f['extents'] for f in rows),
                             bytes=sum(f['size'] for f in rows),
                             max_extents=max((f['extents'] for f in rows), default=0),
                             top=sorted(rows, key=lambda f: -f['size'])[:6])
    summary['all_files'] = len(files)
    (a.out/'summary.json').write_text(json.dumps(summary, indent=2)+'\n')
    print(json.dumps({k: (v if k == 'all_files' else {x: v[x] for x in v if x != 'top'}) for k, v in summary.items()}))


if __name__ == '__main__':
    main()
