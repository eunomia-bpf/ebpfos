#!/usr/bin/env python3
"""Count same-name-same-offset VAR duplicates per DATASEC in a built image's BTF.

The failing image at kernel c6426300d8 has 12 such pairs; the kernel's own
datasec order check rejects the one in .data, so a fixed image must report 0.

usage: btf-duplicate-vars.py <image-or-btf.o>
The file may be a vmlinux/bzImage/ELF with a .BTF section, or already a
.BTF-only object; both are handled by bpftool.
"""
import collections
import re
import subprocess
import sys
from pathlib import Path

TOOL = Path('/workspaces/store/trees/edit-loop-native/features.capture/bpftool/bootstrap/bpftool')


def dump(path):
    out = subprocess.run([str(TOOL), 'btf', 'dump', 'file', str(path), 'format', 'raw'],
                         capture_output=True, text=True)
    if out.returncode:
        raise SystemExit(f'bpftool failed on {path}: {out.stderr.strip()[:300]}')
    return out.stdout.splitlines()


def duplicates(lines):
    section = None
    members = collections.defaultdict(list)   # (name, offset) -> [(type_id, size)]
    names = collections.defaultdict(list)     # name -> [offsets]
    for line in lines:
        if line.startswith('[') and 'DATASEC' in line:
            section = re.search(r"DATASEC '([^']+)'", line).group(1)
            continue
        if section is None:
            continue
        match = re.search(r"type_id=(\d+) offset=(\d+) size=(\d+) \(VAR '([^']+)'\)", line)
        if match:
            tid, off, size, name = (int(match.group(1)), int(match.group(2)),
                                     int(match.group(3)), match.group(4))
            members[(section, name, off)].append((tid, size))
            names[(section, name)].append(off)
    same = {k: v for k, v in members.items() if len(v) > 1}
    moved = {k: v for k, v in names.items() if len(v) > 1 and len(set(v)) > 1}
    return same, moved


def main():
    if len(sys.argv) != 2:
        raise SystemExit(__doc__)
    same, moved = duplicates(dump(sys.argv[1]))
    same_only = {k: v for k, v in same.items() if k not in moved}
    print(f'{sys.argv[1]}')
    print(f'  same name at the same offset: {len(same_only)}')
    for (section, name, off), copies in sorted(same_only.items()):
        ids = ', '.join(str(t) for t, _ in copies)
        print(f'    {section} {name} @{off}: {len(copies)} copies (type ids {ids})')
    print(f'  same name at different offsets (legitimate, e.g. per-TU statics): {len(moved)}')
    return 1 if same_only else 0


if __name__ == '__main__':
    sys.exit(main())