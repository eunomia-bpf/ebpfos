"""Reduce one ros2-load-pilot --ros2-diagnostic arm to measured values.

usage: python3 -m tools.eval.workloads.ros2_diagnostic_report ARM_DIR [OUTPUT.json]

ARM_DIR holds the arm's run/ folder. Nothing is filtered or excluded: every
loop cycle in the traced interval is counted.
"""
import bisect
import gzip
import io
import json
import re
import sys
from collections import Counter, defaultdict
from pathlib import Path

LINE = re.compile(r'^\s*(?P<comm>.+)-(?P<pid>\d+)\s+(?:\([^)]*\)\s+)?\[(?P<cpu>\d+)\]\s+\S+\s+'
                  r'(?P<sec>\d+)\.(?P<frac>\d+):\s+(?P<event>[^: ]+):\s*(?P<detail>.*)$')
FIELDS = re.compile(r'(\w+)=(\S+)')
SYSCALLS = {0: 'read', 1: 'write', 7: 'poll', 24: 'sched_yield', 35: 'nanosleep', 202: 'futex',
            228: 'clock_gettime', 230: 'clock_nanosleep', 232: 'epoll_wait', 281: 'epoll_pwait',
            271: 'ppoll', 270: 'pselect6', 44: 'sendto', 45: 'recvfrom', 46: 'sendmsg', 47: 'recvmsg',
            16: 'ioctl', 3: 'close', 20: 'writev', 19: 'readv', 17: 'pread64', 18: 'pwrite64',
            23: 'select', 9: 'mmap', 11: 'munmap', 12: 'brk', 28: 'madvise', 334: 'rseq',
            435: 'clone3', 56: 'clone', 61: 'wait4', 39: 'getpid', 186: 'gettid', 200: 'tkill', 234: 'tgkill'}


def read(run, name):
    return gzip.decompress((run/(name+'.gz')).read_bytes()).decode(errors='replace')


def opened(path):
    stream = gzip.open(path, 'rb')
    if str(path).endswith('.gz.gz'):
        stream = gzip.GzipFile(fileobj=stream, mode='rb')
    return io.TextIOWrapper(stream, encoding='utf-8', errors='replace')


def stats(values):
    if not values:
        return dict(n=0)
    values = sorted(values)
    n = len(values)
    pick = lambda q: values[min(n-1, int(q*n))]
    return dict(n=n, mean=sum(values)/n, p50=pick(.5), p99=pick(.99), p999=pick(.999), max=values[-1])


def load_events(run):
    events = []
    for part in sorted(run.glob('ros2diag.cpu*.trace.gz.gz')) or sorted(run.glob('ros2diag.cpu*.trace.gz')):
        with opened(part) as stream:
            for line in stream:
                found = LINE.match(line)
                if not found:
                    continue
                timestamp = int(found['sec'])*1000000000+int(found['frac'].ljust(9, '0')[:9])
                events.append((timestamp, int(found['cpu']), found['comm'], int(found['pid']),
                               found['event'], found['detail']))
    events.sort(key=lambda e: e[0])
    return events


def overlap_sum(starts, ends, begin, end):
    """Total length of the sorted non-overlapping intervals inside [begin, end)."""
    total, index = 0, max(0, bisect.bisect_right(ends, begin)-0)
    while index < len(starts) and starts[index] < end:
        total += max(0, min(ends[index], end)-max(starts[index], begin))
        index += 1
    return total


def reduce(run):
    tids = [int(t) for t in read(run, 'diag-loop-tids').split()]
    events = load_events(run)
    result = dict(loop_tids=tids, events=len(events), thread_table=read(run, 'diag-threads').splitlines())
    if not events:
        return result
    marks = {e[5].strip(): e[0] for e in events if e[4] == 'print' or e[4].startswith('tracing_mark')}
    window_start = min((e[0] for e in events if 'diag_window_start' in e[5]), default=events[0][0])
    window_end = max((e[0] for e in events if 'diag_window_end' in e[5]), default=events[-1][0])
    result['trace_window_ms'] = (window_end-window_start)/1e6
    result['events_by_name'] = Counter(e[4] for e in events)

    # interrupt, softirq and hrtimer intervals per CPU
    pending, intervals = {}, defaultdict(lambda: defaultdict(list))
    by_name = defaultdict(lambda: defaultdict(list))
    for timestamp, cpu, comm, pid, event, detail in events:
        if event in ('irq_handler_entry', 'softirq_entry', 'hrtimer_expire_entry'):
            kind = event.split('_')[0]
            if kind == 'irq':
                key = (kind, cpu)
                label = FIELDS.findall(detail)
                label = dict(label).get('name', '?')
            elif kind == 'softirq':
                key = (kind, cpu)
                label = detail.split('action=')[-1].strip()
            else:
                key = (kind, cpu)
                label = dict(FIELDS.findall(detail)).get('function', '?')
            pending[key] = (timestamp, label)
        elif event in ('irq_handler_exit', 'softirq_exit', 'hrtimer_expire_exit'):
            kind = event.split('_')[0]
            key = (kind, cpu)
            if key in pending:
                begin, label = pending.pop(key)
                intervals[cpu][kind].append((begin, timestamp))
                by_name[kind][label].append(timestamp-begin)
    # irq + softirq union per CPU (softirq can run inside irq exit path, never nested in the trace)
    union = {}
    for cpu, kinds in intervals.items():
        merged = sorted(kinds['irq']+kinds['softirq'])
        out = []
        for begin, end in merged:
            if out and begin <= out[-1][1]:
                out[-1][1] = max(out[-1][1], end)
            else:
                out.append([begin, end])
        union[cpu] = ([b for b, _ in out], [e for _, e in out])
    result['irq_softirq_by_cpu_ms'] = {str(cpu): dict(
        irq_ms=sum(e-b for b, e in intervals[cpu]['irq'])/1e6,
        softirq_ms=sum(e-b for b, e in intervals[cpu]['softirq'])/1e6,
        hrtimer_callbacks_ms=sum(e-b for b, e in intervals[cpu]['hrtimer'])/1e6,
        irq_count=len(intervals[cpu]['irq']), softirq_count=len(intervals[cpu]['softirq']),
        max_irq_us=max([e-b for b, e in intervals[cpu]['irq']], default=0)/1e3,
        max_softirq_us=max([e-b for b, e in intervals[cpu]['softirq']], default=0)/1e3)
        for cpu in sorted(intervals)}
    result['irq_softirq_by_name'] = {kind: {name: dict(count=len(v), total_us=sum(v)/1e3, max_us=max(v)/1e3)
        for name, v in sorted(names.items(), key=lambda item: -sum(item[1]))[:15]}
        for kind, names in by_name.items()}

    # loop thread cycles
    per_thread = {}
    for tid in tids:
        wake = None
        cycle = None
        wake_latency, run_cycles, late = [], [], []
        preempted = Counter()
        preempt_time = Counter()
        cpus_on = Counter()
        migrations = 0
        off_since = None
        for timestamp, cpu, comm, pid, event, detail in events:
            if event == 'sched_wakeup':
                f = dict(FIELDS.findall(detail))
                if int(f.get('pid', -1)) == tid:
                    wake = timestamp
            elif event == 'sched_migrate_task':
                f = dict(FIELDS.findall(detail))
                if int(f.get('pid', -1)) == tid:
                    migrations += 1
            elif event == 'sched_switch':
                f = dict(FIELDS.findall(detail))
                prev, nxt = int(f['prev_pid']), int(f['next_pid'])
                if nxt == tid:
                    cpus_on[cpu] += 1
                    if cycle is None:
                        if wake is not None:
                            wake_latency.append(timestamp-wake)
                        cycle = dict(first_in=timestamp, wake=wake, on=0, off=0, segs=[], preemptors=[], cpu=cpu)
                        wake = None
                    else:
                        cycle['off'] += timestamp-off_since
                    cycle['seg_begin'] = timestamp
                    cycle['seg_cpu'] = cpu
                elif prev == tid and cycle is not None:
                    begin = cycle.pop('seg_begin')
                    cycle['on'] += timestamp-begin
                    cycle['segs'].append((begin, timestamp, cpu))
                    state = f.get('prev_state', '')
                    if state.startswith('R'):
                        off_since = timestamp
                        cycle['preemptors'].append((f['next_comm'], timestamp))
                        preempted[f['next_comm']] += 1
                    else:
                        total = timestamp-cycle['first_in']
                        cycle['wall'] = total
                        cycle['end'] = timestamp
                        run_cycles.append(cycle)
                        cycle = None
        # decompose
        for item in run_cycles:
            if item['preemptors']:
                # off-CPU time of this cycle is attributed to the preemptors of its segments
                for index, (name, when) in enumerate(item['preemptors']):
                    following = next((seg[0] for seg in item['segs'] if seg[0] > when), item['end'])
                    preempt_time[name] += following-when
        def irq_in(item):
            return sum(overlap_sum(*union.get(seg[2], ([], [])), seg[0], seg[1]) for seg in item['segs'])
        walls = [item['wall'] for item in run_cycles]
        late = [item for item in run_cycles if item['wall'] > 1000000]
        summary = dict(
            wakeup_to_run_ns=stats(wake_latency),
            wakeup_to_run_counts={f'over_{us}us': sum(1 for v in wake_latency if v > us*1000)
                                  for us in (20, 50, 100, 200, 500, 1000)},
            cycles=len(run_cycles),
            cycle_run_wall_ns=stats(walls),
            cycle_on_cpu_ns=stats([i['on'] for i in run_cycles]),
            cycles_run_wall_over_1000us=len(late),
            cycles_with_preemption=sum(1 for i in run_cycles if i['preemptors']),
            preempted_by_count=dict(preempted.most_common(12)),
            preempted_by_off_cpu_us={k: v/1e3 for k, v in preempt_time.most_common(12)},
            cpus_switched_in=dict(cpus_on),
            migrations=migrations,
            irq_softirq_ns_during_on_cpu_segments=sum(irq_in(i) for i in run_cycles),
            on_cpu_ns_total=sum(i['on'] for i in run_cycles))
        summary['late_cycles'] = [dict(wall_us=i['wall']/1e3, on_cpu_us=i['on']/1e3,
            off_cpu_us=i['off']/1e3, irq_softirq_on_cpu_us=irq_in(i)/1e3, segments=len(i['segs']),
            preemptors=[p[0] for p in i['preemptors']], first_cpu=i['cpu'],
            wake_to_run_us=((i['first_in']-i['wake'])/1e3 if i['wake'] else None))
            for i in sorted(late, key=lambda i: -i['wall'])[:40]]
        late_sum = Counter()
        for i in late:
            late_sum['cycles'] += 1
            late_sum['wall_us'] += i['wall']/1e3
            late_sum['on_cpu_us'] += i['on']/1e3
            late_sum['off_cpu_us'] += i['off']/1e3
            late_sum['irq_softirq_on_cpu_us'] += irq_in(i)/1e3
            late_sum['with_preemption'] += bool(i['preemptors'])
        summary['late_cycle_totals'] = dict(late_sum)
        per_thread[str(tid)] = summary
    result['loop_threads'] = per_thread

    # system calls and probed bodies
    enter, durations = {}, defaultdict(list)
    probe_hits = defaultdict(Counter)
    for timestamp, cpu, comm, pid, event, detail in events:
        if event == 'sys_enter' and pid in tids:
            enter[pid] = (timestamp, int(detail.split()[1]))
        elif event == 'sys_exit' and pid in tids and pid in enter:
            begin, number = enter.pop(pid)
            durations[(pid, number)].append(timestamp-begin)
        elif event.startswith('diagkp_'):
            probe_hits[event[7:]]['loop' if pid in tids else 'other'] += 1
    result['loop_syscalls'] = {f'{tid}:{SYSCALLS.get(number, number)}': stats(values)
                               for (tid, number), values in sorted(durations.items(), key=lambda i: -len(i[1]))[:25]}
    result['probed_original_body_hits'] = {k: dict(v) for k, v in sorted(probe_hits.items())}
    return result


def table(text):
    rows = [line.split('\t') for line in text.splitlines() if line.count('\t') == 5]
    return {r[0]: dict(calls=int(r[1]), mean_ns=float(r[2]), p50_ns=int(r[3]), p99_ns=int(r[4]), max_ns=int(r[5]))
            for r in rows}


def counters(run):
    out = {}
    for name in ('interrupts', 'softirqs'):
        before, after = read(run, f'diag-{name}-start'), read(run, f'diag-{name}-end')
        def parse(text):
            rows = {}
            for line in text.splitlines()[1:]:
                parts = line.split()
                if not parts:
                    continue
                label = parts[0].rstrip(':')
                numbers = []
                for item in parts[1:]:
                    if item.isdigit():
                        numbers.append(int(item))
                    else:
                        break
                rows[label+' '+' '.join(parts[1+len(numbers):])[:40]] = numbers
            return rows
        a, b = parse(before), parse(after)
        out[name] = {label: [y-x for x, y in zip(a.get(label, [0]*len(v)), v)] for label, v in b.items()
                     if any(y != x for x, y in zip(a.get(label, [0]*len(v)), v))}
    def cpu_rows(text):
        return {line.split()[0]: list(map(int, line.split()[1:])) for line in text.splitlines()
                if re.match(r'cpu\d', line)}
    a, b = cpu_rows(read(run, 'diag-stat-start')), cpu_rows(read(run, 'diag-stat-end'))
    names = ('user', 'nice', 'system', 'idle', 'iowait', 'irq', 'softirq', 'steal')
    out['stat_ticks'] = {cpu: dict(zip(names, [y-x for x, y in zip(a[cpu], b[cpu])][:8])) for cpu in b}
    return out


def main():
    arm = Path(sys.argv[1])
    run = arm/'run'
    result = reduce(run)
    for who in ('scoped', 'plain'):
        try:
            result[f'scope_probe_{who}'] = table(read(run, f'scope-probe-{who}.txt'))
            result[f'scope_probe_{who}_rc'] = read(run, f'scope-probe-{who}.rc').strip()
        except FileNotFoundError:
            result[f'scope_probe_{who}'] = None
    try:
        result['counters'] = counters(run)
    except FileNotFoundError:
        pass
    try:
        result['kprobe_registration'] = read(run, 'diag-kprobe-rc').splitlines()
    except FileNotFoundError:
        pass
    metrics = json.loads((arm/'metrics.json').read_text())
    statistics = metrics.get('controller_statistics', {})
    result['controller_statistics'] = dict(execution_us=statistics.get('execution_us'),
        over_period=statistics.get('observed_execution_over_period'),
        inter_completion_us=statistics.get('inter_completion_us'))
    result['publication'] = {k: metrics.get('publication', {}).get(k)
                             for k in ('loaded_programs', 'linked_entries', 'restored_entries', 'publication_error',
                                       'restoration_error', 'returncode')}
    result['host'] = {k: metrics.get('contention', {}).get(k) for k in ('host_load1_max', 'host_vcpu_runqueue_wait_ms')}
    text = json.dumps(result, indent=1, default=str)
    if len(sys.argv) > 2:
        Path(sys.argv[2]).write_text(text+'\n')
    print(text)


if __name__ == '__main__':
    main()
