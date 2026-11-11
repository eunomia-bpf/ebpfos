"""Control that parallel discovery reproduces the single-thread catalog.

Runs one discovery binary over the tree's inputs, twice (or once per
binary), and compares the catalog and the report byte for byte. The
parallel worker count and the wall/CPU time of each run are recorded, so the
control is also the before/after measurement.

usage: discovery-control.py --tree T [--serial BIN] [--parallel BIN]
                            [--jobs N] [--out DIR]
"""
import argparse
import json
import os
import resource
import shutil
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]


def run(binary, tree, out, jobs, extra=()):
    """One discovery run, with its wall time, CPU time and peak memory."""
    out.mkdir(parents=True, exist_ok=True)
    command = [str(binary), str(tree/'inputs/linked-ir.bc'),
               str(tree/'inputs/native.vmlinux'), '--both-scopes',
               '--inline-inputs', str(tree/'inputs/link.json'),
               '--after-initmem',
               '--component-report', str(out), '--component-source', '/fs/ext4/']
    for module in json.loads((tree/'inputs/source-modules.json').read_text())[1:]:
        command += ['--source-module', module]
    command += list(extra)
    before = resource.getrusage(resource.RUSAGE_CHILDREN)
    start = time.monotonic()
    with (out.parent/(out.name+'.stdout')).open('wb') as stdout, \
            (out.parent/(out.name+'.stderr')).open('wb') as stderr:
        status = subprocess.run(command, stdout=stdout, stderr=stderr,
                                env=dict(os.environ, COMPONENT_JOBS=str(jobs))).returncode
    wall = time.monotonic() - start
    after = resource.getrusage(resource.RUSAGE_CHILDREN)
    return dict(binary=str(binary), jobs=jobs, rc=status, wall_seconds=round(wall, 2),
                cpu_seconds=round((after.ru_utime+after.ru_stime)
                                  - (before.ru_utime+before.ru_stime), 2),
                max_rss_kib=after.ru_maxrss, command=command)


def main():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument('--tree', type=Path, required=True)
    parser.add_argument('--serial', type=Path, required=True)
    parser.add_argument('--parallel', type=Path, required=True)
    parser.add_argument('--jobs', type=int, default=0)
    parser.add_argument('--out', type=Path, required=True)
    args = parser.parse_args()
    tree, out = args.tree.resolve(), args.out.resolve()
    jobs = args.jobs or (os.cpu_count() or 1)
    out.mkdir(parents=True, exist_ok=True)
    runs = [run(args.serial, tree, out/'serial', 1),
            run(args.parallel, tree, out/'parallel', jobs)]
    # Every artifact the reader writes, compared as bytes.
    compared = {}
    for name in ('components/components.csv', 'components/coverage.csv',
                 'components/function-sources.csv',
                 'components-view/components.csv', 'components-view/coverage.csv',
                 'components-view/function-sources.csv'):
        one, two = out/'serial'/name, out/'parallel'/name
        compared[name] = dict(present=one.is_file() and two.is_file(),
                              identical=(one.read_bytes() == two.read_bytes()
                                         if one.is_file() and two.is_file() else None))
    result = dict(runs=runs, compared=compared,
                  identical=all(row['identical'] for row in compared.values()))
    (out/'control.json').write_text(json.dumps(result, indent=2)+chr(10))
    print(json.dumps(dict(identical=result['identical'],
                          serial_axis=[runs[0]['wall_seconds'], runs[0]['cpu_seconds']],
                          parallel_axis=[runs[1]['wall_seconds'], runs[1]['cpu_seconds']],
                          jobs=jobs,
                          differing=[name for name, row in compared.items()
                                     if row['identical'] is False])))
    return 0 if result['identical'] else 1


if __name__ == '__main__':
    raise SystemExit(main())