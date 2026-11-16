"""Read retained stock function traces without retaining all their lines."""
import gzip
import re
import shlex


def capture_start(event_names, *, filters=None, stack_events=(), buffer_kb=4096):
    """Prepare the guest's existing tracefs events for an untimed diagnostic."""
    lines = ['trace_root=/sys/kernel/tracing',
             '/bin/busybox mkdir -p "$trace_root"',
             'if [ ! -e "$trace_root/tracing_on" ]; then',
             ' /bin/busybox mount -t tracefs tracefs "$trace_root"', 'fi',
             'echo 0 > "$trace_root/tracing_on"',
             'echo nop > "$trace_root/current_tracer"',
             'echo mono > "$trace_root/trace_clock"',
             f'echo {int(buffer_kb)} > "$trace_root/buffer_size_kb"',
             'echo 0 > "$trace_root/events/enable"']
    for name, expression in (filters or {}).items():
        lines.append('echo '+shlex.quote(expression)+' > "$trace_root/events/"'+
                     shlex.quote(name)+'/filter')
    for name in stack_events:
        lines.append('echo stacktrace > "$trace_root/events/"'+shlex.quote(name)+'/trigger')
    for name in event_names:
        lines.append('echo 1 > "$trace_root/events/"'+shlex.quote(name)+'/enable')
    lines.append('echo 1 > "$trace_root/tracing_on"')
    return '\n'.join(lines)+'\n'


def capture_end(prefix):
    """Freeze and retain the trace and per-CPU loss/overrun accounting."""
    return ('echo 0 > "$trace_root/tracing_on"\n'
            '/bin/busybox cat "$trace_root/trace" > '+shlex.quote('/output/'+prefix+'.trace')+'\n'
            'for trace_stats in "$trace_root"/per_cpu/cpu*/stats; do\n'
            ' echo "$trace_stats"\n /bin/busybox cat "$trace_stats"\n'
            'done > '+shlex.quote('/output/'+prefix+'.trace-stats')+'\n')


def events(path):
    """Stream ordinary tracefs events with integer monotonic timestamps.

    Preserve the source line and event payload: task, timer and IRQ consumers
    can correlate the same trace without guessing a function from samples.
    Stack continuation lines and trace headers remain in the original file.
    """
    pattern = re.compile(
        r'^\s*(?P<comm>.+)-(?P<pid>\d+)\s+(?:\([^)]*\)\s+)?'
        r'\[(?P<cpu>\d+)\]\s+\S+\s+'
        r'(?P<seconds>\d+)\.(?P<fraction>\d+):\s+'
        r'(?P<event>[^: ]+):\s*(?P<detail>.*)$')
    with gzip.open(path, 'rt', encoding='utf-8') as stream:
        for number, line in enumerate(stream, 1):
            found = pattern.match(line)
            if found is None:
                continue
            fields = found.groupdict()
            yield dict(line=number, comm=fields['comm'].strip(),
                       pid=int(fields['pid']), cpu=int(fields['cpu']),
                       monotonic_ns=int(fields['seconds'])*1000000000+
                                    int(fields['fraction'].ljust(9, '0')[:9]),
                       event=fields['event'], detail=fields['detail'])


def wakeup_context(path, comm, *, priority=None):
    """Correlate a task's retained wakeups, timer callbacks and run events.

    Missing start/wakeup events stay absent. Timer callbacks are associated
    only while enclosing a wakeup on that CPU; a deadline delay is reported
    only when this target thread also started that timer. This is diagnostic
    evidence from an instrumented run, not a bound or admission decision.
    """
    timers, active, pending, resumed = {}, {}, {}, {}
    markers, worst, worst_deadline, wakeups, runs, deadlines = [], None, None, 0, 0, 0
    for row in events(path):
        fields = dict(re.findall(r'(\w+)=([^\s]+)', row['detail']))
        kind, cpu = row['event'], row['cpu']
        if kind == 'hrtimer_start':
            timers[fields['hrtimer']] = dict(row, fields=fields)
        elif kind == 'hrtimer_expire_entry':
            active.setdefault(cpu, []).append(dict(row, fields=fields))
        elif kind == 'hrtimer_expire_exit':
            stack = active.get(cpu, [])
            if stack:
                stack.pop()
        elif kind == 'sched_wakeup' and fields.get('comm') == comm and (
                priority is None or int(fields['prio']) == priority):
            pid = int(fields['pid'])
            wake = dict(wakeup=row, timer_start=None, timer_expiry=None,
                        timer_deadline_delay_us=None)
            stack = active.get(cpu, [])
            if stack:
                expiry = stack[-1]
                start = timers.get(expiry['fields']['hrtimer'])
                wake.update(timer_start=start, timer_expiry=expiry)
                if start is not None and start['pid'] == pid:
                    wake['timer_deadline_delay_us'] = (
                        int(expiry['fields']['now'])-int(start['fields']['softexpires']))/1000
            pending[pid] = wake
            wakeups += 1
        elif kind == 'sched_switch' and fields.get('next_comm') == comm:
            pid = int(fields['next_pid'])
            wake = pending.pop(pid, None)
            if wake is not None:
                record = dict(wake, switch=row, wakeup_to_run_us=(
                    row['monotonic_ns']-wake['wakeup']['monotonic_ns'])/1000)
                resumed[pid] = record
                runs += 1
                if worst is None or record['wakeup_to_run_us'] > worst['wakeup_to_run_us']:
                    worst = record
                delay = record['timer_deadline_delay_us']
                if delay is not None:
                    deadlines += 1
                    if worst_deadline is None or delay > worst_deadline['timer_deadline_delay_us']:
                        worst_deadline = record
        elif 'hit latency threshold (' in row['detail']:
            match = re.search(r'hit latency threshold \((\d+) > (\d+)\)', row['detail'])
            markers.append(dict(marker=row, latency_us=int(match[1]),
                                trigger_us=int(match[2]), cycle=resumed.get(row['pid'])))
    return dict(comm=comm, priority=priority, retained_wakeups=wakeups, matched_reschedules=runs,
                worst_wakeup_to_run=worst, matched_deadlines=deadlines,
                worst_timer_deadline_delay=worst_deadline, overrun_markers=markers,
                buffer_entries=list(buffer_counts(path)),
                scope='instrumented retained event correlation; missing events are not zero delay')


def body_entries(path, aliases):
    """Yield the recorded provider for each exact, known body alias."""
    with gzip.open(path, 'rt', encoding='utf-8') as stream:
        for line in stream:
            if line.startswith('#') or ': ' not in line:
                continue
            event = line.split(': ', 1)[1].split(' <-', 1)[0].strip()
            if event in aliases:
                yield aliases[event]


def body_counts(path, aliases):
    count, bodies = 0, set()
    for provider in body_entries(path, aliases):
        count += 1
        bodies.add(provider)
    return count, bodies


def buffer_counts(path):
    """Yield every retained/written header, including appended windows."""
    pattern = re.compile(r'entries-in-buffer/entries-written: (\d+)/(\d+)')
    with gzip.open(path, 'rt', encoding='utf-8') as stream:
        for line in stream:
            for match in pattern.finditer(line):
                yield tuple(map(int, match.groups()))
