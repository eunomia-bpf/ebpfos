"""Wall time against CPU use of a tree run, from the sampler's cpu.log.

tree_steps.sh appends "epoch cpu user nice system idle iowait irq softirq steal"
every 5 s. The stages of the pipeline end at known products; the time between two
consecutive product times is one stage, and its mean busy cores (busy jiffies over
wall time, 100 jiffies a second per core) say whether it used the machine.
usage: python3 -m tools.aot.step_profile TREE CPU_LOG [--first EPOCH]
"""
import argparse
import csv
import json
import os
from pathlib import Path
import subprocess
import sys
import time
import shlex
from concurrent.futures import ThreadPoolExecutor

PRODUCTS = ['build/vmlinux', 'inputs/native.vmlinux', 'inputs/linked-ir.bc', 'inputs/native-readers.bc',
            'inputs/link.json', 'features.stamp', 'units/compilation.json', 'inputs/percpu-layout.tsv',
            'inputs/native.btf', 'raw/native-entry-roles.stamp', 'raw/bindings.stamp', 'inputs/prepared',
            'inputs/export', 'inputs/tiers.csv', 'inputs/aot.vmlinux', 'inputs/measurement.json',
            'inputs/components/components.csv', 'inputs/components-view/components.csv']


def process_tree_memory(pid, *, proportional=True):
    """Sample descendants, keeping raw RSS and proportional resident charge.

    Forked extractors share their parsed module. Summed RSS counts those
    pages once per worker; summed PSS apportions them across their mappings.
    An unreadable PSS uses that process's RSS as a conservative estimate.
    """
    pending, seen, rss, pss, fallbacks = [pid], set(), 0, 0, 0
    while pending:
        current = pending.pop()
        if current in seen:
            continue
        seen.add(current)
        base = Path('/proc')/str(current)
        try:
            resident = int((base/'statm').read_text().split()[1])
            resident = resident*os.sysconf('SC_PAGE_SIZE')//1024
            rss += resident
            if proportional:
                try:
                    charge = int(next(line.split()[1] for line in
                        (base/'smaps_rollup').read_text().splitlines() if line.startswith('Pss:')))
                except (OSError, StopIteration, IndexError, ValueError):
                    charge = resident
                    fallbacks += 1
                pss += charge
            # Linux records children under the thread that forked them.
            # The census spawns compilers from ThreadPoolExecutor threads.
            for task in (base/'task').iterdir():
                try:
                    pending.extend(map(int, (task/'children').read_text().split()))
                except (OSError, ValueError):
                    continue
        except (OSError, IndexError, ValueError):
            continue  # A sampled process can finish between either read.
    return dict(rss_kib=rss, pss_kib=pss if proportional else None,
                pss_fallback_processes=fallbacks, processes=len(seen))


def process_tree_rss(pid):
    """Raw RSS diagnostic, including shared pages once per process."""
    sample = process_tree_memory(pid, proportional=False)
    return sample['rss_kib'], sample['processes']


def step_transition(output, target=None, code=0):
    """Retain stage boundaries from one serial orchestration make graph."""
    output = Path(output); output.mkdir(parents=True, exist_ok=True)
    path = output/'step-state.json'
    state = json.loads(path.read_text()) if path.is_file() else dict(completed=[])
    active = state.get('active')
    if target is not None and active and active['target'] == target:
        return
    now = int(time.time())
    if active:
        row = dict(active, rc=code, seconds=now-active['start'])
        with (output/'times.txt').open('a') as stream:
            stream.write('{target} rc={rc} seconds={seconds} start={start}\n'.format(**row))
        state['completed'].append(row)
    state['active'] = dict(target=target, start=now) if target is not None else None
    if target is not None:
        with (output/(target.replace('/', '_')+'.log')).open('ab') as stream:
            stream.write(f'target={target} start={now}\n'.encode())
    path.write_text(json.dumps(state)+'\n')


def finish_steps(output, code=0):
    """Close the final stage; repeated finalization does not duplicate it."""
    output = Path(output)
    step_transition(output, code=code)
    state = json.loads((output/'step-state.json').read_text())
    if not code:
        seen = {row['target'] for row in state['completed']}
        for target in state.get('requested', []):
            if target not in seen:
                step_transition(output, target)
                step_transition(output)
    waiting = output/'wait.json'
    if waiting.is_file():
        state = json.loads((output/'step-state.json').read_text())
        record = json.loads(waiting.read_text())
        record['steps'] = state['completed']
        waiting.write_text(json.dumps(record, indent=2)+'\n')


def stage_shell(output, target, shell, flags, command):
    """Tee a recipe's streams without changing shell expansion or exit status."""
    output = Path(output)
    step_transition(output, target)
    with (output/(target.replace('/', '_')+'.log')).open('ab', buffering=0) as log:
        child = subprocess.Popen([shell, *shlex.split(flags), command],
                                 stdout=subprocess.PIPE, stderr=subprocess.PIPE)
        def forward(source, destination):
            while data := source.read1(65536):
                log.write(data); destination.write(data); destination.flush()
        with ThreadPoolExecutor(max_workers=2) as streams:
            futures = [streams.submit(forward, child.stdout, sys.stdout.buffer),
                       streams.submit(forward, child.stderr, sys.stderr.buffer)]
            for future in futures:
                future.result()
        code = child.wait()
    if code:
        finish_steps(output, 2)  # GNU make's recipe-failure status.
    return code


def record_memory(output, command, *, interval=1, steps=None):
    """Retain whole-job sampled RSS peaks and the host memory low-water mark."""
    from tools.kvm_guest import available_memory_mib
    output = Path(output);output.mkdir(parents=True, exist_ok=True)
    path = output/'memory.csv'
    header = not path.is_file() or not path.stat().st_size
    started = time.time_ns(); clock = time.monotonic()
    peak = processes = samples_count = 0
    lowest = None
    log = None
    if steps is not None:
        (output/'step-state.json').write_text(json.dumps(dict(completed=[], requested=steps))+'\n')
        if steps:
            step_transition(output, steps[0])
        log = (output/'make.log').open('ab')
    child = subprocess.Popen(command, **(dict(stdout=log, stderr=subprocess.STDOUT) if log else {}))
    cpu_sample = 0
    try:
        with path.open('a', newline='') as stream:
            writer = csv.writer(stream, lineterminator='\n')
            if header:
                writer.writerow(['attempt_started_ns','elapsed_seconds','tree_rss_kib','processes','available_mib'])
            while True:
                if steps is not None and time.monotonic()-cpu_sample >= 5:
                    with (output/'cpu.log').open('a') as cpu:
                        cpu.write(str(int(time.time()))+' '+Path('/proc/stat').read_text().splitlines()[0]+'\n')
                    cpu_sample = time.monotonic()
                rss, count = process_tree_rss(child.pid)
                available = available_memory_mib()
                peak, processes = max(peak, rss), max(processes, count)
                if available is not None:
                    lowest = available if lowest is None else min(lowest, available)
                writer.writerow([started, round(time.monotonic()-clock,3), rss, count, available])
                stream.flush();samples_count += 1
                if child.poll() is not None:
                    break
                time.sleep(interval)
    finally:
        if log:
            log.close()
        if steps is not None and child.poll() is not None:
            finish_steps(output, child.returncode)
        result = dict(attempt_started_ns=started, peak_tree_rss_kib=peak,
            min_available_mib=lowest, peak_processes=processes, samples=samples_count,
            interval_seconds=interval, returncode=child.poll(),
            method='sampled sum of RSS for the job process tree; shared pages count once per process; host available memory includes peer jobs')
        with (output/'memory.jsonl').open('a') as stream:
            stream.write(json.dumps(result)+'\n')
        print('TREE_MEMORY '+json.dumps(result), flush=True)
    return child.returncode


def samples(path):
    rows = []
    for line in Path(path).read_text().splitlines():
        parts = line.split()
        if len(parts) >= 9 and parts[1] == 'cpu':
            values = list(map(int, parts[2:10]))
            rows.append((int(parts[0]), sum(values) - values[3] - values[4], sum(values)))
    return rows


def window(rows, begin, end):
    inside = [row for row in rows if begin <= row[0] <= end]
    if len(inside) < 2:
        return None
    wall = inside[-1][0] - inside[0][0]
    return wall, (inside[-1][1] - inside[0][1]) / 100 / max(wall, 1)


def main():
    if sys.argv[1:2] == ['shell']:
        return stage_shell(*sys.argv[2:])
    if sys.argv[1:2] == ['finish']:
        finish_steps(sys.argv[2])
        return 0
    if sys.argv[1:2] == ['record']:
        parser = argparse.ArgumentParser(description=record_memory.__doc__)
        parser.add_argument('output', type=Path)
        parser.add_argument('--steps', help='requested make goals, in their existing order')
        parser.add_argument('command', nargs=argparse.REMAINDER)
        args = parser.parse_args(sys.argv[2:])
        return record_memory(args.output, args.command[1:] if args.command[:1] == ['--'] else args.command,
                             steps=args.steps.split() if args.steps is not None else None)
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('tree', type=Path)
    parser.add_argument('cpu_log', type=Path)
    parser.add_argument('--first', type=int)
    args = parser.parse_args()
    rows = samples(args.cpu_log)
    start = args.first or rows[0][0]
    marks = sorted((int((args.tree/name).stat().st_mtime), name) for name in PRODUCTS
                   if (args.tree/name).exists() and int((args.tree/name).stat().st_mtime) >= start)
    previous = start
    print('stage_end\twall_s\tbusy_cores')
    for when, name in marks:
        result = window(rows, previous, when)
        if result:
            print('%s\t%d\t%.1f' % (name, result[0], result[1]))
        previous = when
    result = window(rows, start, rows[-1][0])
    print('run\t%d\t%.1f' % result)


if __name__ == '__main__':
    raise SystemExit(main())
