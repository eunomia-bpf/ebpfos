"""Count the RIP samples of a run by function, from the image's symbol table.

usage: symbolize.py RAW_DIR TREE   (RAW_DIR holds cycleN/{native,aot}/rips.txt)
A compiled body name `.__bpf_native_F_i_j`, `F__batch_NNN_entry_M` or `.F_i_j` counts for F.
"""
import bisect, collections, re, subprocess, sys
from pathlib import Path

def base(name):
    name = name.lstrip('.')
    name = re.sub(r'^__bpf_native_', '', name)
    name = re.sub(r'__batch_\d+_entry_\d+', '', name)
    return re.sub(r'(_\d+)+$', '', name) if name.startswith(('_',)) is False or True else name

def table(image):
    rows = []
    for line in subprocess.run(['nm', '-n', str(image)], capture_output=True, text=True).stdout.splitlines():
        part = line.split()
        if len(part) == 3 and part[1] in 'tTwW':
            rows.append((int(part[0], 16), part[2]))
    return rows, [r[0] for r in rows]

raw, tree = Path(sys.argv[1]), Path(sys.argv[2])
total = {}
counts = {}
for image in ('native', 'aot'):
    rows, starts = table(tree/'inputs'/(image+'.vmlinux'))
    c, n = collections.Counter(), 0
    for path in sorted(raw.glob(f'cycle*/{image}/rips.txt')):
        for line in path.read_text().split():
            rip = int(line, 16); n += 1
            i = bisect.bisect_right(starts, rip)-1
            c[base(rows[i][1]) if i >= 0 else '?'] += 1
    counts[image], total[image] = c, n
print('samples', total)
nat, aot = counts['native'], counts['aot']
keys = sorted(set(nat)|set(aot), key=lambda k: -(aot[k]/total['aot']-nat[k]/total['native']))
print('function,native_samples,native_percent,aot_samples,aot_percent')
for k in keys[:int(sys.argv[3]) if len(sys.argv) > 3 else 40]:
    print(f'{k},{nat[k]},{100*nat[k]/total["native"]:.2f},{aot[k]},{100*aot[k]/total["aot"]:.2f}')
