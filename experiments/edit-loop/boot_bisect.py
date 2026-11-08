"""Find the smallest prefix of A's programs whose AOT image fails B.

The bound manifest is cut into programs (an entry with its subprogram copies,
which only that entry calls). A prefix of programs is linked into the tree's
AOT image and booted with the tree's measurement; a prefix of none is the
native image, which passes. Each step costs one link and one boot, about
three minutes, so the search over the whole image takes about thirteen steps.
The program at the end of the smallest failing prefix is needed for the
failure; the last step boots it alone, which says whether it needs the
programs before it. The whole image is linked again at the end.

The result names a body to read for the compiler's mistake: fixes go to the
compiler or JIT, for the whole class (docs/design: nothing one by one).

usage: python3 experiments/edit-loop/boot_bisect.py --tree TREE --out OUT
"""
import argparse
import csv
import gzip
import json
import os
import re
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]


def programs(rows):
    groups = {}
    for row in rows:
        path = Path(row['object'])
        groups.setdefault((path.parent.parent.name, path.stem.rsplit('-', 1)[0]), []).append(row)
    return list(groups.values())


def link(tree, rows, out):
    out.mkdir(parents=True, exist_ok=True)
    manifest = out/'manifest.json'
    manifest.write_text(json.dumps(rows, indent=1) + '\n')
    with (out/'link.log').open('w') as log:
        return subprocess.run(
            [sys.executable, '-m', 'tools.aot.build', '--kernel-source', str(tree/'kernel'), '--work', str(tree/'build'),
             '--inputs', str(tree/'inputs'), '--config', str(tree/'kernel.config'), '--manifest', str(manifest),
             '--pahole', 'scripts/pahole-globals.sh', '--link-only', '--jobs', '16'],
            cwd=ROOT, stdout=log, stderr=subprocess.STDOUT, env=dict(os.environ, PAHOLE_BINARY=str(tree/'pahole'))).returncode


def boot(tree, out):
    raw = out/'raw'
    with (out/'boot.log').open('w') as log:
        code = subprocess.run([sys.executable, '-m', 'tools.eval.measure', '--config', str(tree/'inputs/measurement.json'),
                               '--out', str(out/'measure'), '--raw', str(raw)],
                              cwd=ROOT, stdout=log, stderr=subprocess.STDOUT).returncode
    signature = ''
    serial = raw/'boot/00-aot-serial.log.gz'
    if serial.is_file():
        text = gzip.open(serial, 'rb').read().decode(errors='replace')
        found = re.search(r'^RIP: 0010:\S+|Kernel panic[^\n]*', text, re.M)
        signature = found.group(0) if found else ''
    return code, signature


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument('--tree', type=Path, required=True)
    parser.add_argument('--out', type=Path, required=True)
    args = parser.parse_args()
    tree, out = args.tree.resolve(), args.out.resolve()
    out.mkdir(parents=True, exist_ok=True)
    groups = programs(json.loads((tree/'inputs/export/bound-manifest.json').read_text()))
    with (out/'steps.csv').open('w', newline='') as stream:
        writer = csv.writer(stream, lineterminator='\n')
        writer.writerow(['step', 'programs', 'link', 'boot', 'seconds', 'signature'])

        def trial(name, chosen):
            start = time.monotonic()
            step = out/name
            linked = link(tree, [row for group in chosen for row in group], step)
            code, signature = boot(tree, step) if linked == 0 else (-1, '')
            writer.writerow([name, len(chosen), linked, code, round(time.monotonic() - start), signature])
            stream.flush()
            return linked, code, signature

        result = dict(programs=len(groups))
        linked, code, signature = trial('all', groups)
        result.update(whole=dict(link=linked, boot=code, signature=signature))
        if linked == 0 and code != 0:
            low, high, step = 0, len(groups), 0
            while high - low > 1 and result.get('stopped') is None:
                middle, step = (low + high) // 2, step + 1
                linked, code, signature = trial(f'step-{step:02d}', groups[:middle])
                if linked:
                    result['stopped'] = f'link failed at step {step}'
                elif code:
                    high = middle
                else:
                    low = middle
            culprit = groups[high - 1]
            linked, code, signature = trial('alone', [culprit])
            result.update(prefix=high, culprit=[row['function'] for row in culprit],
                          objects=sorted({row['object'] for row in culprit}),
                          alone=dict(link=linked, boot=code, signature=signature))
        result['relink'] = link(tree, [row for group in groups for row in group], out/'final')
        (out/'result.json').write_text(json.dumps(result, indent=2) + '\n')
        print(json.dumps(result, indent=2))


if __name__ == '__main__':
    main()
