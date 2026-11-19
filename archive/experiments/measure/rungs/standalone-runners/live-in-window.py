"""Run one rung's live transaction inside the image the rung just built.

A rung is one image at a time (operator, 2026-11-11), so its live transaction
must run before the next rung's `config` replaces the image. `make ... live`
does that, but its `live: boot` prerequisite rebuilds and re-boots a tree the
caller already booted, which doubles the wall time of every rung. This runs the
same two commands `live` runs -- live-config, then tools.eval.measure -- for a
boot this caller already measured, in that boot's own raw folder, so the six
numbers come out of one attempt and one image.

The boot's raw folder is the one the rung's own `boot` target published, so
this reads it from the rung's latest report instead of a caller-supplied path:
the boot target stamps its raw with a fresh timestamp every time it runs.

usage: live-in-window.py --tree TREE --rung RUNG [--census PATH] [--raw RAW]
                          [--verdicts PATH] [--verdict-fallback PATH]
"""
import argparse
import json
import os
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]


def main():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument('--tree', type=Path, required=True)
    parser.add_argument('--rung', required=True)
    parser.add_argument('--raw', type=Path,
                        help="the boot's raw folder; default: the one the rung's latest report names")
    parser.add_argument('--census', type=Path,
                        help="verdict record the live plan names (default: the tree's export manifest)")
    parser.add_argument('--verdicts', type=Path,
                        help="verdict record the measurement labels bodies with")
    parser.add_argument('--verdict-fallback', type=Path,
                        help="second verdict record, for definitions the first never answered")
    parser.add_argument('--out', type=Path, default=ROOT/'experiments/measure')
    parser.add_argument('--jobs', default='24')
    parser.add_argument('--resume-live', action='store_true',
                        help='continue completed pieces of this same installed-image live run')
    args = parser.parse_args()

    tree = args.tree.resolve()
    raw = args.raw
    if raw is None:
        reports = sorted((args.out/'rungs'/args.rung).glob('????-??-??*/result.json'),
                         key=lambda path: json.loads(path.read_text())['timestamp'])
        if not reports:
            print('%s has no measured attempt to run a live transaction in' % args.rung, flush=True)
            return 2
        raw = Path(json.loads(reports[-1].read_text())['raw'])
    raw = raw.resolve()
    print('live transaction in the boot raw %s' % raw, flush=True)
    inputs = tree/'inputs'
    steps = []

    def step(name, command, **kwargs):
        started = time.time()
        print('%s: %s' % (name, ' '.join(map(str, command))), flush=True)
        code = subprocess.call([str(argument) for argument in command], cwd=str(ROOT), **kwargs)
        steps.append(dict(step=name, rc=code, seconds=round(time.time()-started, 1)))
        (raw/'live-in-window.json').write_text(json.dumps(steps, indent=2)+'\n')
        if code:
            return code
        return 0

    # The plan's tier column decides whether a guest runs the verifier at all,
    # so it is never left to the export's `auto`: the record named here answers
    # it. Default: this tree's own export manifest, the record of which bodies
    # this rung admitted and at which tier.
    # A rung has no verification census of its own; its export directory is
    # the record of the tier each body was admitted at. The manifest beside
    # the batches is not: the image-link path writes it and labels every
    # admitted body `trusted` (cont.md, 2026-11-19 -- it cost the isolation
    # row its verified column). Offline, a census or manifest may be named.
    census = args.census or inputs/'export'
    config = [sys.executable, '-m', 'tools.aot.tree', 'live-config', '--tree', str(tree),
              '--census', str(census)]
    if step('live-config', config):
        return 1
    if args.resume_live:
        from tools.aot.outputs import write_if_changed
        live_config = inputs/'measurement-live.json'
        content = json.loads(live_config.read_text())
        if '--resume' not in content['live']['command']:
            content['live']['command'].append('--resume')
        write_if_changed(live_config, json.dumps(content, indent=2)+'\n')
    if not (raw/'boot.json').is_file():
        print('no boot in %s: the live transaction has no oracle to compare with' % raw, flush=True)
        return 2
    # --resume finishes the boot's own attempt: every stage whose command is
    # unchanged is reused from that raw, and the live stage -- which that
    # attempt did not have -- runs and is published into the same report. A
    # fresh run would re-boot the same image and file the boot a second time.
    measure = [sys.executable, '-m', 'tools.eval.measure',
               '--config', str(inputs/'measurement-live.json'),
               '--out', str(args.out), '--rung', args.rung, '--resume']
    if args.verdicts:
        measure += ['--verdicts', str(args.verdicts)]
    if args.verdict_fallback:
        measure += ['--verdict-fallback', str(args.verdict_fallback)]
    return step('live', measure, env=dict(os.environ, JOBS=str(args.jobs)))


if __name__ == '__main__':
    raise SystemExit(main())
