"""Which verified functions re-verify as their own changed version under option B?

A changed version gets only its original's unchecked set, by field path
(bpf-codegen --source-invariants-from). The original function is the control: its
tags under that rule must equal its tags as part of the unmodified image
(--source-invariants), or the unchanged source is refused and no refusal of a change
means anything. For every verified function this compares both tag sets.

usage: python3 scope_scan.py --tree T --out out.csv [--jobs 24]
"""
import argparse
import csv
import glob
import json
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT))
from tools.common import thread_map  # noqa: E402


def tags(output):
    text = subprocess.run(['strings', '-a', str(output)], capture_output=True, text=True).stdout
    return sorted(line for line in text.splitlines() if line.startswith('source:unchecked:'))


def scan(job):
    tree, row, scratch = job
    base = tree/'inputs/prepared'/row['id']
    codegen = str(tree/'compiler/bpf-codegen')
    flags = ['-mtriple=bpf', '-mcpu=v4', '-filetype=obj']
    with tempfile.TemporaryDirectory(dir=scratch) as work:
        work = Path(work)
        facts, own, version = work/'facts.json', work/'own.o', work/'version.o'
        run = lambda *extra: subprocess.run([codegen, *flags, *extra, str(base/'load.bc')],
                                            capture_output=True, text=True)
        first = run('--source-invariants', '--source-invariant-facts='+str(facts), '-o', str(own))
        second = run('--source-invariants-from='+str(facts), '-o', str(version))
        if first.returncode or second.returncode or not facts.is_file():
            return dict(function=row['function'], status='codegen_failed')
        paths = json.loads(facts.read_text())['functions'].get(row['function'])
        return dict(function=row['function'], status='ok', facts=len(paths or []),
                    own=len(tags(own)), version=len(tags(version)),
                    same=tags(own) == tags(version))


def main():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument('--tree', type=Path, required=True)
    parser.add_argument('--out', type=Path, required=True)
    parser.add_argument('--jobs', type=int, default=24)
    args = parser.parse_args()
    tree = args.tree.resolve()
    verified = set()
    latest = max(Path(name).stem for name in glob.glob(str(tree/'measure/rungs/04-isolation/2026-11-*.csv'))
                 if Path(name).stem.count('-') == 3)
    for name in sorted(glob.glob(str(tree/'measure/rungs/04-isolation')+'/%s*.csv' % latest)):
        for row in csv.DictReader(open(name)):
            if row.get('record') == 'function' and row['tier'] == 'verified':
                verified.add(row['function'])
    rows = [row for row in csv.DictReader((tree/'inputs/prepared/preparation.csv').open())
            if row['function'] in verified and row['status'] == 'prepared']
    with tempfile.TemporaryDirectory(dir='/var/tmp') as scratch:
        with thread_map(scan, [(tree, row, scratch) for row in rows], jobs=args.jobs) as results:
            results = list(results)
    with args.out.open('w', newline='') as stream:
        writer = csv.DictWriter(stream, fieldnames=['function', 'status', 'facts', 'own', 'version', 'same'])
        writer.writeheader()
        writer.writerows(results)
    ok = [r for r in results if r['status'] == 'ok']
    print(json.dumps(dict(verified=len(rows), compared=len(ok), same=sum(r['same'] for r in ok),
                          differ=sum(not r['same'] for r in ok))))


if __name__ == '__main__':
    main()
