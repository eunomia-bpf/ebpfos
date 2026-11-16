"""Shared guest-window host contention observations; no argv or environments."""
import gzip
import json
import os
from pathlib import Path
import subprocess
import time


def host_snapshot(pinned, include_processes=False):
    """Observe visible host scheduling without reading argv or environments."""
    result = dict(wall_ns=time.time_ns(), monotonic_ns=time.monotonic_ns(),
                  loadavg=Path('/proc/loadavg').read_text().strip(),
                  cpu_stat=[line for line in Path('/proc/stat').read_text().splitlines()
                            if line.split()[0].startswith('cpu')], vcpus=[])
    try:
        result['cpu_pressure'] = Path('/proc/pressure/cpu').read_text()
    except OSError as error:
        result['cpu_pressure_error'] = str(error)
    for pin in tuple(pinned):
        row = dict(pin)
        try:
            row['schedstat'] = list(map(int, (Path('/proc')/str(pin['tid'])/'schedstat').read_text().split()))
            row['actual_host_cpus'] = sorted(os.sched_getaffinity(pin['tid']))
        except OSError as error:
            row['observation_error'] = str(error)
        result['vcpus'].append(row)
    if include_processes:
        # Only process IDs, command names and CPU use. The process namespace
        # may hide host Kata/CI guests; absence here cannot prove exclusivity.
        for key, command in (
            ('visible_processes', ['ps', '-e', '-o', 'pid,ppid,comm,psr,pcpu']),
            ('running_queue_jobs', ['pueue', '-c', '/workspaces/store/queue/pueue.yml',
                                    'status', 'columns=id,status,label,start', 'status=running'])):
            try:
                observed = subprocess.run(command, capture_output=True, text=True, timeout=2)
                result[key] = dict(returncode=observed.returncode, stdout=observed.stdout,
                                   stderr=observed.stderr)
            except (OSError, subprocess.TimeoutExpired) as error:
                result[key] = dict(observation_error=str(error))
    return result


def cpu_counters(text):
    return {row[0]: list(map(int, row[1:])) for line in text.splitlines()
            if (row := line.split()) and (row[0] == 'cpu' or row[0][3:].isdigit())}


def contention_metrics(output):
    """Keep steal counters and vCPU runqueue delay separate from kernel time."""
    result = dict(scope='guest marker window; visible host process namespace; no outlier exclusion')
    run = output/'run'
    if all((run/(name+'.gz')).is_file() for name in ('contention-start.stat', 'contention-end.stat')):
        start, end = (cpu_counters(gzip.decompress((run/(name+'.gz')).read_bytes()).decode()) for name in
                      ('contention-start.stat', 'contention-end.stat'))
        rows = {}
        for cpu in start.keys() & end.keys():
            # guest/guest_nice are already included in user/nice. Linux's
            # first eight fields include steal and count each tick once.
            delta = [b-a for a, b in zip(start[cpu][:8], end[cpu][:8])]
            total = sum(delta)
            rows[cpu] = dict(delta_ticks=delta, steal_ticks=delta[7] if len(delta) > 7 else None,
                             steal_fraction=delta[7]/total if len(delta) > 7 and total > 0 else None)
        result['guest_cpu_counters'] = rows
    else:
        result['guest_cpu_counters'] = None
    path = output/'host-contention.jsonl'
    samples = [json.loads(line) for line in path.read_text().splitlines()] if path.is_file() else []
    observed = [row for row in samples if 'loadavg' in row]
    result['host_samples'] = len(observed)
    result['host_load1_max'] = max((float(row['loadavg'].split()[0]) for row in observed), default=None)
    delays = []
    if len(observed) >= 2:
        first, last = observed[0], observed[-1]
        result['host_window_seconds'] = (last['monotonic_ns']-first['monotonic_ns'])/1e9
        tids = {pin['tid'] for row in observed for pin in row['vcpus']}
        for tid in sorted(tids):
            # QEMU can exit before the final serial marker is delivered to
            # the host. Retain each thread's last readable sample and state
            # its exact covered span instead of discarding all earlier data.
            available = [(row, pin) for row in observed for pin in row['vcpus']
                         if pin['tid'] == tid and 'schedstat' in pin]
            if len(available) < 2:
                continue
            (begin, pin), (finish, final) = available[0], available[-1]
            deltas = [b-a for a, b in zip(pin['schedstat'], final['schedstat'])]
            delays.append(dict(vcpu=pin['vcpu'], tid=tid, runtime_ns=deltas[0],
                               runqueue_wait_ns=deltas[1], timeslices=deltas[2],
                               sampled_span_seconds=(finish['monotonic_ns']-begin['monotonic_ns'])/1e9,
                               first_sample_offset_seconds=(begin['monotonic_ns']-first['monotonic_ns'])/1e9,
                               last_sample_offset_seconds=(finish['monotonic_ns']-first['monotonic_ns'])/1e9,
                               final_window_sample_readable=finish is last))
    result['host_vcpu_scheduler_deltas'] = delays
    result['host_vcpu_runqueue_wait_ms'] = sum(row['runqueue_wait_ns'] for row in delays)/1e6 if delays else None
    return result


def observe_host(output, pinned, started, stop):
    while not started.wait(.1):
        if stop.is_set():
            return
    with (output/'host-contention.jsonl').open('w') as stream:
        index = 0
        while True:
            try:
                row = host_snapshot(pinned, include_processes=index % 5 == 0 or stop.is_set())
            except Exception as error:
                row = dict(wall_ns=time.time_ns(), observation_error=str(error))
            stream.write(json.dumps(row)+'\n');stream.flush()
            if stop.is_set():
                break
            stop.wait(1)
            index += 1

