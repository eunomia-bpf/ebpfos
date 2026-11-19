"""Build one rung once the tree's previous measurements say it is free.

The tree holds one image and one base at a time (operator, 2026-11-11), so a
rung switch must wait until the measurements that read the current image have
finished reading it. This waits on a marker the measuring lane writes when it
is done, then switches the tree's rung and builds that rung's image.

The marker is a file, not a queue dependency: a queued `--after` follows a job
id, and the isolation measurements are several jobs whose last one is not
known when this is queued.

usage: wait-and-build.py --tree TREE --rung RUNG --wait-for MARKER \
         [--timeout SECONDS] --out RAW_STEPS_DIR [TARGET...]

Writes the marker check and every step's outcome to RAW_STEPS_DIR/wait.json, so
a run that waited records how long it waited and what it found. The record is
written before the first poll, so a waiting job is distinguishable from a stuck
one.

The marker records an instant, not a state: once written it stays, so a later
queueing against the same path starts at once. That is intended for one
measurement round; a second round needs its own marker path (name it for the
round), or it will not wait at all.
"""
import argparse
import json
import os
import subprocess
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]


def wait_for(marker, timeout, interval=30):
    started, polls = time.monotonic(), 0
    while not marker.exists():
        elapsed = time.monotonic()-started
        remaining = timeout-elapsed if timeout else None
        if remaining is not None and remaining <= 0:
            return dict(found=False, polls=polls, waited_seconds=round(elapsed, 1))
        polls += 1
        time.sleep(interval if remaining is None else min(interval, remaining))
    return dict(found=True, polls=polls, waited_seconds=round(time.monotonic()-started, 1))


def step_times(path):
    """Read tree_steps.sh's own record: "target=NAME rc=N seconds=N start=N"."""
    steps = []
    if not path.is_file():
        return steps
    for line in path.read_text().splitlines():
        fields = dict(field.split('=', 1) for field in line.split() if '=' in field)
        if 'target' not in fields or 'rc' not in fields:
            continue
        steps.append(dict(target=fields['target'], rc=int(fields['rc']),
                          seconds=float(fields['seconds'])))
    return steps


def main():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument('--tree', type=Path, required=True)
    parser.add_argument('--rung', required=True)
    parser.add_argument('--wait-for', type=Path, required=True)
    parser.add_argument('--timeout', type=int, default=0,
                        help='seconds to wait; 0 waits without limit')
    parser.add_argument('--out', type=Path, required=True)
    parser.add_argument('--jobs', default='24')
    parser.add_argument('targets', nargs='*', default=['config', 'boot'])
    args = parser.parse_args()

    args.out.mkdir(parents=True, exist_ok=True)
    record = dict(rung=args.rung, marker=str(args.wait_for), tree=str(args.tree),
                  targets=args.targets,
                  commit=subprocess.check_output(['git', '-C', str(ROOT), 'rev-parse', 'HEAD'],
                                                 text=True).strip(),
                  kernel=subprocess.check_output(['git', '-C', str(ROOT/'kernel'), 'rev-parse', 'HEAD'],
                                                 text=True).strip(),
                  started_utc=time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime()))
    record['wait'] = dict(found=False, polls=0, waited_seconds=0.0, state='waiting')
    (args.out/'wait.json').write_text(json.dumps(record, indent=2)+'\n')
    waited = wait_for(args.wait_for, args.timeout)
    record['wait'] = waited
    (args.out/'wait.json').write_text(json.dumps(record, indent=2)+'\n')
    print('waited %s seconds, marker found %s' % (waited['waited_seconds'], waited['found']),
          flush=True)
    if not waited['found']:
        print('marker did not appear: a rung switch now would take the image the measuring '
              'lane is still reading', flush=True)
        return 3

    # The rung switch and the build through the tree's one image entry point,
    # so this lane does not carry a second copy of the target loop. tree.mk's
    # `image` target runs the same targets through tree_steps.sh and records
    # each step's rc and wall time in OUT/times.txt, which is read back into
    # wait.json below.
    environment = dict(os.environ, RUNG=args.rung, JOBS=str(args.jobs))
    started = time.time()
    code = subprocess.call(['make', '-f', 'tools/aot/tree.mk', 'T='+str(args.tree),
                            'JOBS='+str(args.jobs), 'image', 'OUT='+str(args.out)],
                           cwd=str(ROOT), env=environment)
    steps = step_times(args.out/'times.txt')
    if not steps:
        steps = [dict(target=target, rc=code, seconds=None) for target in args.targets]
    for step in steps:
        record.setdefault('steps', []).append(step)
        (args.out/'wait.json').write_text(json.dumps(record, indent=2)+'\n')
        print('target=%s rc=%s' % (step['target'], step['rc']), flush=True)
    print('steps finished in %.1f s, rc %d' % (time.time()-started, code), flush=True)
    return code


if __name__ == '__main__':
    raise SystemExit(main())