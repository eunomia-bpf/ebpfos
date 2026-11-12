"""Run one chain-loading probe inside the queue, under a job memory budget.

A probe that loads a whole chain (a census-unit call on the 169 MB IR, a
packaging arm) allocates several GB and, run from a turn shell, competes with
whatever else the queue is doing: on 2026-11-12 two such probes left the
container with about 1 GB free twice. This wrapper submits the probe as a queued
job with an explicit `--memory-gib` budget, waits on its own job only, and prints
the probe's stdout plus its peak RSS and the job's memory records.

usage:
  chain_probe.py --label NAME [--group heavy] [--memory-gib 30] -- COMMAND...
  chain_probe.py --label NAME --self PEAK_JSON -- COMMAND...   (inside the job)

With --self the wrapper samples its own process tree's peak RSS while the
command runs and writes it to PEAK_JSON; without it, it submits the same call
as a queued job and reads the result back.
"""
import argparse
import json
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))


def tree_peak_rss_kib(pid):
    """Sum of RSS over a process and its descendants, in KiB."""
    children = {}
    for entry in Path('/proc').iterdir():
        if not entry.name.isdigit():
            continue
        try:
            stat = (entry/'stat').read_text()
            ppid = int(stat.rsplit(')', 1)[1].split()[1])
        except (OSError, ValueError, IndexError):
            continue
        children.setdefault(ppid, []).append(int(entry.name))
    total, stack = 0, [pid]
    seen = set()
    while stack:
        current = stack.pop()
        if current in seen:
            continue
        seen.add(current)
        try:
            for line in (Path('/proc')/str(current)/'status').read_text().splitlines():
                if line.startswith('VmRSS:'):
                    total += int(line.split()[1])
                    break
        except OSError:
            continue
        stack.extend(children.get(current, ()))
    return total


def sample(command, peak_path):
    process = subprocess.Popen(command)
    peak = 0
    while process.poll() is None:
        peak = max(peak, tree_peak_rss_kib(process.pid))
        time.sleep(0.5)
    Path(peak_path).write_text(json.dumps(dict(peak_rss_kib=peak, returncode=process.returncode))+'\n')
    return process.returncode


def main():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument('--label', required=True)
    parser.add_argument('--group', default='heavy', choices=('heavy', 'light', 'kvm'))
    parser.add_argument('--memory-gib', type=float, default=30)
    parser.add_argument('--self', type=Path, help='inside the job: write my own peak RSS here')
    parser.add_argument('command', nargs=argparse.REMAINDER)
    args = parser.parse_args()
    command = args.command[1:] if args.command[:1] == ['--'] else args.command
    if not command:
        parser.error('a command is required after --')
    if args.self:
        return sample(command, args.self)
    request = [sys.executable, str(Path(__file__)), '--label', args.label,
               '--group', args.group, '--memory-gib', str(args.memory_gib),
               '--self', '/tmp/chain-probe-'+args.label+'.json', '--', *command]
    submission = subprocess.run([sys.executable, '-m', 'tools.jobs', 'submit',
                                 '--'+args.group, '--lane', 'CORE',
                                 '--memory-gib', str(args.memory_gib),
                                 '--', *request], cwd=ROOT, capture_output=True, text=True)
    if submission.returncode:
        print(submission.stdout + submission.stderr)
        return submission.returncode
    identity = json.loads(submission.stdout.strip().splitlines()[-1])['job']
    print(json.dumps(dict(job=identity, label=args.label, memory_gib=args.memory_gib)))
    return 0


if __name__ == '__main__':
    raise SystemExit(main())