"""Identity control for the parallel reader, with its memory and timing.

Runs the SAME binary twice over the same inputs, once with one worker and
once with the pool's own count, and compares every catalog artifact byte for
byte. Peak RSS is reported for each run, because the parallel reader's
memory is what the coordinator bounds.

The run itself is heavy: submit it through the queue, never directly.

usage: python3 -m tools.jobs submit --heavy --lane COMPOSE -- \
    python3 experiments/usecases/component-composition/discovery-control.py \
      --tree T --binary B --out DIR [--jobs N]
"""
import argparse
import gzip
import json
import os
import resource
import subprocess
import time
from pathlib import Path


def command(tree, binary, out, jobs, extra=()):
    argv = [str(binary), str(tree/'inputs/linked-ir.bc'),
            str(tree/'inputs/native.vmlinux'), '--both-scopes',
            '--inline-inputs', str(tree/'inputs/link.json'), '--after-initmem',
            '--component-report', str(out), '--component-source', '/fs/ext4/']
    for module in json.loads((tree/'inputs/source-modules.json').read_text())[1:]:
        argv += ['--source-module', module]
    return argv, dict(os.environ, COMPONENT_JOBS=str(jobs), **dict(item.split('=', 1) for item in extra))


def run(binary, tree, out, jobs, extra=()):
    out.mkdir(parents=True, exist_ok=True)
    argv, env = command(tree, binary, out, jobs, extra)
    before = resource.getrusage(resource.RUSAGE_CHILDREN)
    start = time.monotonic()
    with (out.parent/(out.name+'.stderr')).open('wb') as err, subprocess.Popen(
            argv, stdout=subprocess.PIPE, stderr=err, env=env) as process:
        # One line per scope is the selection catalog, stored exactly as
        # Components.discover stores it (gzip, mtime 0) so it can be compared.
        for line in process.stdout:
            scope = json.loads(line)['binding_scope']
            target = out/('components' if scope == 'global' else 'components-view')/'selection'
            target.mkdir(parents=True, exist_ok=True)
            with (target/'catalog.json.gz').open('wb') as raw, gzip.GzipFile(
                    filename='', mode='wb', fileobj=raw, mtime=0) as output:
                output.write(line)
        status = process.wait()
    wall = time.monotonic() - start
    after = resource.getrusage(resource.RUSAGE_CHILDREN)
    pools = [line for line in (out.parent/(out.name+'.stderr')).read_text(
        errors='replace').splitlines() if line.startswith(('COMPONENT_POOL', 'COMPONENT_PROFILE'))]
    return dict(jobs=jobs, rc=status, wall_seconds=round(wall, 1),
                cpu_seconds=round((after.ru_utime+after.ru_stime)
                                  - (before.ru_utime+before.ru_stime), 1),
                max_rss_kib=after.ru_maxrss, pools=pools)


def main():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument('--tree', type=Path, required=True)
    parser.add_argument('--binary', type=Path, required=True)
    parser.add_argument('--out', type=Path, required=True)
    parser.add_argument('--jobs', type=int, default=0, help='0 uses the pool default')
    parser.add_argument('--env', action='append', default=[], help='KEY=VALUE for the run, e.g. COMPONENT_STOP_AFTER=build-pool')
    parser.add_argument('--serial', type=int, default=1, help='0 skips the serial run; --reference then names the catalog to compare with')
    parser.add_argument('--reference', type=Path, help='an earlier catalog folder (components, components-view) to compare with')
    parser.add_argument('--reference-only', action='store_true', help='run only the single-worker pass, to make a reference catalog for later runs')
    args = parser.parse_args()
    tree, out = args.tree.resolve(), args.out.resolve()
    out.mkdir(parents=True, exist_ok=True)
    jobs = args.jobs or (os.cpu_count() or 1)
    reference = args.reference.resolve() if args.reference else out/'serial'
    runs = ([run(args.binary, tree, out/'serial', args.serial)] if args.serial else [])
    if args.reference_only:
        print(json.dumps(dict(reference=str(out/'serial'), run=runs[0])))
        return 0
    runs.append(run(args.binary, tree, out/'parallel', jobs, args.env))
    compared = {}
    # Every artifact is compared, the selection catalog included: a missing
    # file on either side is a failure, never a skip.
    for scope in ('components', 'components-view'):
        for name in ('components.csv', 'coverage.csv', 'function-sources.csv',
                     'selection/catalog.json.gz'):
            one, two = reference/scope/name, out/'parallel'/scope/name
            compared[f'{scope}/{name}'] = dict(
                present=one.is_file() and two.is_file(),
                identical=(one.read_bytes() == two.read_bytes()
                           if one.is_file() and two.is_file() else None))
    result = dict(binary=str(args.binary), runs=runs, compared=compared,
                  identical=all(row['identical'] for row in compared.values()))
    (out/'control.json').write_text(json.dumps(result, indent=2)+chr(10))
    print(json.dumps(dict(identical=result['identical'],
                          serial=([runs[0]['wall_seconds'], runs[0]['cpu_seconds'],
                                   runs[0]['max_rss_kib']] if args.serial else None),
                          parallel=[runs[-1]['wall_seconds'], runs[-1]['cpu_seconds'],
                                    runs[-1]['max_rss_kib']],
                          differing=[name for name, row in compared.items()
                                     if row['identical'] is False])))
    return 0 if result['identical'] else 1


if __name__ == '__main__':
    raise SystemExit(main())