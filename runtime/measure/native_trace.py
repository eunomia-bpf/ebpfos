"""Read retained stock function traces without retaining all their lines."""
import gzip
import heapq
import io
import itertools
import json
import multiprocessing
import os
import re
import shlex
from collections import Counter, defaultdict, deque
from contextlib import ExitStack, contextmanager

EVENT_LINE = re.compile(
    r'^\s*(?P<comm>.+)-(?P<pid>\d+)\s+(?:\([^)]*\)\s+)?'
    r'\[(?P<cpu>\d+)\]\s+\S+\s+'
    r'(?P<seconds>\d+)\.(?P<fraction>\d+):\s+'
    r'(?P<event>[^: ]+):\s*(?P<detail>.*)$')
DETAIL_FIELDS = re.compile(r'(\w+)=([^\s]+)')
SERIAL_JSON_MARKERS = ('LOADER_JIT_FUNCTIONS\t','LOADER_RELEASE_TRACE\t','LOADER_CALLBACK_TRACE\t')


def serial_json_record(line, marker):
    """Read one metadata value while preserving an appended console fragment."""
    payload = line.split(marker, 1)[1].lstrip()
    value, end = json.JSONDecoder().raw_decode(payload)
    return value, payload[end:]


def tracefs_mount():
    """Expose the guest's existing tracefs without changing trace settings."""
    return '\n'.join(['trace_root=/sys/kernel/tracing',
        '/bin/busybox mkdir -p "$trace_root"',
        'if [ ! -e "$trace_root/tracing_on" ]; then',
        ' /bin/busybox mount -t tracefs tracefs "$trace_root"', 'fi'])+'\n'


def capture_start(event_names, *, filters=None, stack_events=(), buffer_kb=4096,
                  stream_prefix=None, parallel=False):
    """Prepare the guest's existing tracefs events for an untimed diagnostic."""
    lines = tracefs_mount().splitlines()+['echo 0 > "$trace_root/tracing_on"',
             'echo nop > "$trace_root/current_tracer"',
             'echo mono > "$trace_root/trace_clock"',
             f'echo {int(buffer_kb)} > "$trace_root/buffer_size_kb"',
             'echo 0 > "$trace_root/events/enable"']
    for name, expression in (filters or {}).items():
        lines.append('echo '+shlex.quote(expression)+' > "$trace_root/events/"'+
                     shlex.quote(name)+'/filter')
    for name in stack_events:
        # Event-output filters and trigger filters are independent in tracefs.
        # Otherwise filtered-out wakeups still produce unrelated stack records.
        expression = (filters or {}).get(name)
        trigger = 'stacktrace'+(' if '+expression if expression else '')
        lines.append('echo '+shlex.quote(trigger)+' > "$trace_root/events/"'+shlex.quote(name)+'/trigger')
    for name in event_names:
        lines.append('echo 1 > "$trace_root/events/"'+shlex.quote(name)+'/enable')
    if stream_prefix is not None:
        lines.append('{')
        for name in event_names:
            lines.append('echo '+shlex.quote(name))
            for setting in ('filter', 'trigger'):
                lines.append('/bin/busybox cat "$trace_root/events/"'+shlex.quote(name)+'/'+setting)
        lines.append('} > '+shlex.quote('/output/'+stream_prefix+'.trace-setup'))
    lines.append('echo 1 > "$trace_root/tracing_on"')
    if stream_prefix is not None and parallel:
        lines.extend(['trace_prefix='+shlex.quote(stream_prefix),
            'trace_reader_pids=', 'trace_separator=',
            'echo "[" > "/output/$trace_prefix.trace-parts.json"',
            'for trace_cpu in "$trace_root"/per_cpu/cpu*; do',
            ' trace_cpu_name=${trace_cpu##*/}',
            ' trace_name="$trace_prefix.$trace_cpu_name.trace.gz"',
            ' /usr/local/bin/trace-drain "$trace_cpu/trace_pipe" "$trace_root/tracing_on" '+
                '"/output/$trace_prefix.$trace_cpu_name.reader.rc" | /bin/busybox gzip -1 > "/output/$trace_name" &',
            ' trace_reader_pids="$trace_reader_pids $!"',
            ' printf \'%s"%s"\' "$trace_separator" "$trace_name" >> "/output/$trace_prefix.trace-parts.json"',
            ' trace_separator=,',
            'done', 'echo "]" >> "/output/$trace_prefix.trace-parts.json"'])
    elif stream_prefix is not None:
        # trace_pipe returns EOF after tracing stops and its data is drained
        # (trace.c:tracing_wait_pipe). A marker guarantees an initial record.
        lines.extend(['echo trace_stream_start > "$trace_root/trace_marker"',
                      '/bin/busybox gzip -1 < "$trace_root/trace_pipe" > '+
                      shlex.quote('/output/'+stream_prefix+'.trace.gz')+' &',
                      'trace_reader_pid=$!'])
    return '\n'.join(lines)+'\n'


def capture_end(prefix, *, streamed=False, parallel=False):
    """Freeze and retain the trace and per-CPU loss/overrun accounting."""
    retain = ('wait "$trace_reader_pid"\necho $? > '+
              shlex.quote('/output/'+prefix+'.trace-reader.rc')+'\n' if streamed else
              '/bin/busybox cat "$trace_root/trace" > '+shlex.quote('/output/'+prefix+'.trace')+'\n')
    if streamed and parallel:
        retain = ('trace_reader_rc=0\nfor trace_reader_pid in $trace_reader_pids; do\n'
                  ' wait "$trace_reader_pid" || trace_reader_rc=$?\ndone\n'
                  'for trace_cpu in "$trace_root"/per_cpu/cpu*; do\n'
                  ' trace_cpu_name=${trace_cpu##*/}\n'
                  ' if read -r trace_drain_rc < "/output/'+prefix+'.$trace_cpu_name.reader.rc"; then\n'
                  '  [ "$trace_drain_rc" = 0 ] || trace_reader_rc=$trace_drain_rc\n'
                  ' else trace_reader_rc=1; fi\ndone\n'
                  'echo "$trace_reader_rc" > '+shlex.quote('/output/'+prefix+'.trace-reader.rc')+'\n')
    return ('echo 0 > "$trace_root/tracing_on"\n'+retain+
            'for trace_stats in "$trace_root"/per_cpu/cpu*/stats; do\n'
            ' echo "$trace_stats"\n /bin/busybox cat "$trace_stats"\n'
            'done > '+shlex.quote('/output/'+prefix+'.trace-stats')+'\n')


def captured_path(folder, prefix):
    """Guest collection wraps already compressed streams in its usual gzip."""
    parts = folder/(prefix+'.trace-parts.json.gz')
    if parts.is_file():
        return parts
    streamed = folder/(prefix+'.trace.gz.gz')
    return streamed if streamed.exists() else folder/(prefix+'.trace.gz')


@contextmanager
def trace_text(path):
    """Decode retained snapshots and continuously compressed captures lazily."""
    with ExitStack() as stack:
        def text(source):
            stream = stack.enter_context(gzip.open(source, 'rb'))
            if str(source).endswith('.gz.gz'):
                stream = stack.enter_context(gzip.GzipFile(fileobj=stream, mode='rb'))
            return stack.enter_context(io.TextIOWrapper(stream, encoding='utf-8'))
        if str(path).endswith('.trace-parts.json.gz'):
            def blocks(stream):
                timestamp, pending = -1, []
                for line in stream:
                    found = EVENT_LINE.match(line)
                    if found:
                        if pending:
                            yield timestamp, pending
                        timestamp = int(found['seconds'])*1000000000+int(found['fraction'].ljust(9,'0')[:9])
                        pending = []
                    pending.append(line)
                if pending:
                    yield timestamp, pending
            # Keep stack continuation lines with their event. Each CPU's
            # order survives; cross-CPU ties have only printed clock precision.
            merged = heapq.merge(*(blocks(text(source)) for source in trace_part_paths(path)),
                                 key=lambda block: block[0])
            yield itertools.chain.from_iterable(lines for _, lines in merged)
        else:
            yield text(path)


def trace_part_paths(path):
    """Resolve guest export wrappers and directly retained host CPU streams."""
    with gzip.open(path, 'rt') as stream:
        parts = json.load(stream)
    if isinstance(parts, dict):
        return [path.parent/name for name in parts['paths']]
    return [path.parent/(name+'.gz') for name in parts]


def trace_statistics(path):
    stats = path.with_name(path.name.split('.trace', 1)[0]+'.trace-stats.gz')
    if not stats.exists():
        return {}
    cpus, current = {}, None
    with gzip.open(stats, 'rt') as stream:
        for line in stream:
            match = re.search(r'/cpu(\d+)/stats', line)
            if match:
                current = cpus.setdefault(match[1], {})
            elif current is not None and ':' in line:
                key, value = line.split(':', 1)
                current[key.strip()] = value.strip()
    return dict(per_cpu=cpus, **{key.replace(' ', '_')+'_total':
                sum(int(cpu.get(key, '0')) for cpu in cpus.values())
                for key in ('overrun', 'commit overrun', 'dropped events', 'read events')})


def trace_lossless(statistics):
    """Missing counters or observed loss leave event associations unqualified."""
    return bool(statistics) and not any(statistics[key] for key in
        ('overrun_total', 'commit_overrun_total', 'dropped_events_total'))


def _decode_part(source, event_names, decode_fields, sender):
    """Decode one independent gzip stream; send bounded batches, not files."""
    try:
        batch = []
        for row in events(source, event_names=event_names, decode_fields=decode_fields):
            batch.append((row['monotonic_ns'], row['line'], row['comm'], row['pid'],
                          row['cpu'], row['event'], row['detail'], row.get('_fields')))
            if len(batch) == 512:
                sender.send(('rows', batch)); batch = []
        if batch:
            sender.send(('rows', batch))
        sender.send(('done', None))
    except (BrokenPipeError, ConnectionResetError):
        pass  # The consumer closed; no output or source file is removed.
    except Exception as error:
        try:
            sender.send(('error', repr(error)))
        except OSError:
            pass
    finally:
        sender.close()


def _part_records(receiver, source, decode_fields):
    while True:
        try:
            kind, payload = receiver.recv()
        except EOFError as error:
            raise RuntimeError('trace decoder exited before completion: '+str(source)) from error
        if kind == 'done':
            return
        if kind == 'error':
            raise RuntimeError('trace decoder failed for '+str(source)+': '+payload)
        for timestamp, number, comm, pid, cpu, event, detail, fields in payload:
            row = dict(monotonic_ns=timestamp, line=number, comm=comm, pid=pid,
                       cpu=cpu, event=event, detail=detail, trace_part=str(source))
            if decode_fields:
                row['_fields'] = fields
            yield row


def events(path, *, event_names=None, decode_fields=False):
    """Stream ordinary tracefs events with integer monotonic timestamps.

    Preserve the source line and event payload: task, timer and IRQ consumers
    can correlate the same trace without guessing a function from samples.
    Stack continuation lines and trace headers remain in the original file.
    """
    if str(path).endswith('.trace-parts.json.gz'):
        # Each CPU's decompression, header and field parsing is independent.
        # Only timestamp merging and causal association stay in the consumer;
        # cross-CPU timer/wakeup edges are not reduced in separate contexts.
        context = multiprocessing.get_context('spawn')
        streams, workers = [], []
        try:
            for source in trace_part_paths(path):
                receiver, sender = context.Pipe(duplex=False)
                worker = context.Process(target=_decode_part,
                    args=(source, event_names, decode_fields, sender))
                workers.append((worker, receiver))
                try:
                    worker.start()
                finally:
                    sender.close()
                streams.append(_part_records(receiver, source, decode_fields))
            yield from heapq.merge(*streams, key=lambda row: row['monotonic_ns'])
        finally:
            for _, receiver in workers:
                receiver.close()
            for worker, _ in workers:
                if worker.pid is not None:
                    worker.join()
        return
    with trace_text(path) as stream:
        for number, line in enumerate(stream, 1):
            # Independent console writers can append a stock event directly
            # after a complete metadata JSON value. Keep its physical source
            # line number instead of dropping that event or inventing a line.
            for marker in SERIAL_JSON_MARKERS:
                if line.startswith(marker):
                    try:
                        _, line = serial_json_record(line, marker)
                    except json.JSONDecodeError:
                        pass
                    break
            # Skip unrelated high-rate IRQ events before parsing task/timestamp
            # fields. Raw capture retains them for later causal inspection.
            if event_names is not None and line.partition(': ')[2].partition(':')[0] not in event_names and 'hit latency threshold (' not in line:
                continue
            found = EVENT_LINE.match(line)
            if found is None:
                continue
            fields = found.groupdict()
            row = dict(line=number, comm=fields['comm'].strip(),
                       pid=int(fields['pid']), cpu=int(fields['cpu']),
                       monotonic_ns=int(fields['seconds'])*1000000000+
                                    int(fields['fraction'].ljust(9, '0')[:9]),
                       event=fields['event'], detail=fields['detail'])
            if decode_fields:
                row['_fields'] = dict(DETAIL_FIELDS.findall(row['detail']))
                # Stock workqueue start/end print "function NAME", while
                # queue_work prints "function=NAME". Retain one field spelling
                # for the same callback identity across the three events.
                if row['event'] in ('workqueue_execute_start','workqueue_execute_end'):
                    function = row['detail'].partition(' function ')[2].split()
                    if function:
                        row['_fields']['function'] = function[0]
            yield row


def workqueue_intervals(rows, *, queue_after_ns=None, writes=(), witness_pid=None,
                        witness_files=()):
    """Pair retained stock queue/start/end events by their printed work ID."""
    pending=defaultdict(deque);running=defaultdict(deque);completed=[];unmatched=Counter()
    calls=defaultdict(list);objects={};boundaries=Counter()
    wanted={(f['inode'],os.major(f['device']),os.minor(f['device'])):f for f in witness_files}
    for row in sorted(rows,key=lambda item:(item['monotonic_ns'],item['line'])):
        event=row['event'];context=(row['cpu'],row['pid'])
        if event=='queue':
            calls[context].append(dict(entry=row,stock=[]));continue
        if event=='queue_return':
            if not calls[context]:boundaries['return_without_entry']+=1;continue
            call=calls[context].pop();entry=call['entry'];fields=entry['_fields']
            # Only complete matching call boundaries establish the raw-pointer
            # to printed stock-event ID association. No nearest-time fallback.
            if any(fields.get(k)!=row['_fields'].get(k)
                   for k in ('work','callback','inode_number','device')):
                boundaries['changed_return_fields']+=1;continue
            if len(call['stock'])!=1:
                boundaries['ambiguous_stock_event_count']+=1;continue
            if not all(k in fields for k in ('work','callback','inode_number','device')):
                boundaries['missing_object_fields']+=1;continue
            try:device=int(fields['device']);inode=int(fields['inode_number'])
            except ValueError:boundaries['unreadable_object_fields']+=1;continue
            identity=(inode,device>>20,device&((1<<20)-1))
            objects[call['stock'][0]['line']]=dict(raw_work=fields['work'],
                callback_address=fields['callback'],inode_number=inode,kernel_device=device,
                device_major=identity[1],device_minor=identity[2],
                witness_inode_match=identity in wanted,
                witness_path=wanted.get(identity,{}).get('path'),
                entry_line=entry['line'],return_line=row['line'],
                entry_ns=entry['monotonic_ns'],return_ns=row['monotonic_ns'])
            boundaries['object_call_joins']+=1;continue
        if event=='workqueue_queue_work' and calls[context]:calls[context][-1]['stock'].append(row)
        work=row['detail'].split('work struct',1)[1].lstrip('= ').split()[0].rstrip(':')
        if event=='workqueue_queue_work':pending[work].append(row)
        elif event=='workqueue_execute_start':
            if pending[work]:running[work].append((pending[work].popleft(),row))
            else:unmatched['start_without_queue']+=1
        elif event=='workqueue_execute_end':
            if not running[work]:unmatched['end_without_start']+=1;continue
            queue,start=running[work].popleft()
            if queue_after_ns is None or queue['monotonic_ns']<queue_after_ns:continue
            linked=[w for w in writes if queue['pid']==witness_pid and
                    w['begin_ns']<=queue['monotonic_ns']<=w['end_ns']]
            completed.append(dict(work=work,queue_pid=queue['pid'],queue_ns=queue['monotonic_ns'],
                start_ns=start['monotonic_ns'],end_ns=row['monotonic_ns'],
                queue_line=queue['line'],start_line=start['line'],end_line=row['line'],
                witness_write_matches=len(linked),inode=linked[0]['inode']if len(linked)==1 else None))
    for row in completed:
        if objects:
            row.update(dict.fromkeys(('raw_work','callback_address','inode_number','kernel_device',
                'device_major','device_minor','witness_inode_match','witness_path','entry_line',
                'return_line','entry_ns','return_ns','object_write_matches')))
        observed=objects.get(row['queue_line'])
        if observed:
            row.update(observed)
            # I/O completion can queue work in another task or IRQ context.
            # Keep PID/time correlation separate from observed object identity.
            row['object_write_matches']=sum(w['inode']==row['inode_number']and
                os.major(w['device'])==row['device_major']and os.minor(w['device'])==row['device_minor']and
                w['begin_ns']<=row['queue_ns']<=w['end_ns']for w in writes)
    state=dict(unmatched_trace_events=dict(unmatched),
        unpaired_trace_queues=sum(map(len,pending.values())),
        unfinished_trace_executions=sum(map(len,running.values())))
    if boundaries or any(calls.values()):
        state['queue_call_boundaries']=dict(boundaries,unreturned_entries=sum(map(len,calls.values())))
    return completed,state


def wakeup_context(path, comm, *, priority=None):
    """Correlate a task's retained wakeups, timer callbacks and run events.

    Missing start/wakeup events stay absent. Timer callbacks are associated
    only while enclosing a wakeup on that CPU; a deadline delay is reported
    only when this target thread also started that timer. This is diagnostic
    evidence from an instrumented run, not a bound or admission decision.
    """
    timers, active, pending, resumed = {}, {}, {}, {}
    markers, worst, worst_deadline, wakeups, runs, deadlines = [], None, None, 0, 0, 0
    for row in events(path, event_names={'hrtimer_start', 'hrtimer_expire_entry',
                                       'hrtimer_expire_exit', 'sched_wakeup', 'sched_switch'},
                      decode_fields=True):
        fields = row.pop('_fields')
        kind, cpu = row['event'], row['cpu']
        if kind == 'hrtimer_start':
            timers[fields['hrtimer']] = dict(row, fields=fields)
        elif kind == 'hrtimer_expire_entry':
            start = timers.pop(fields['hrtimer'], None)
            if start is not None and start['fields'].get('function') != fields.get('function'):
                start = None
            active.setdefault(cpu, []).append(dict(row, fields=fields, timer_start=start))
        elif kind == 'hrtimer_expire_exit':
            stack = active.get(cpu, [])
            while stack:
                previous = stack.pop()
                if previous['fields'].get('hrtimer') == fields.get('hrtimer'):
                    break
        elif kind == 'sched_wakeup' and fields.get('comm') == comm and (
                priority is None or int(fields['prio']) == priority):
            pid = int(fields['pid'])
            wake = dict(wakeup=row, timer_start=None, timer_expiry=None,
                        timer_deadline_delay_us=None)
            stack = active.get(cpu, [])
            if stack:
                expiry = stack[-1]
                start = expiry['timer_start']
                wake.update(timer_start=start, timer_expiry=expiry)
                if start is not None and start['pid'] == pid:
                    wake['timer_deadline_delay_us'] = (
                        int(expiry['fields']['now'])-int(start['fields']['softexpires']))/1000
            pending[pid] = wake
            wakeups += 1
        elif kind == 'sched_switch':
            if fields.get('prev_comm') == comm:
                previous = int(fields['prev_pid'])
                resumed.pop(previous, None)
                pending.pop(previous, None)
            if fields.get('next_comm') != comm:
                continue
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
    statistics = trace_statistics(path)
    lossless = trace_lossless(statistics)
    candidates = {}
    if not lossless:
        # Missing events can pair a reused timer or a wakeup with a much later
        # switch. Preserve those candidates, but do not publish their durations
        # as established correlations. Raw cyclictest maxima are independent.
        candidates = dict(candidate_worst_wakeup_to_run=worst,
                          candidate_worst_timer_deadline_delay=worst_deadline)
        worst = worst_deadline = None
        for marker in markers:
            marker['candidate_cycle'] = marker['cycle']
            marker['cycle'] = None
    return dict(comm=comm, priority=priority, retained_wakeups=wakeups, matched_reschedules=runs,
                worst_wakeup_to_run=worst, matched_deadlines=deadlines,
                worst_timer_deadline_delay=worst_deadline, overrun_markers=markers,
                buffer_entries=[] if str(path).endswith(('.trace.gz.gz', '.trace-parts.json.gz')) else list(buffer_counts(path)),
                trace_statistics=statistics, retained_events_lossless=lossless, **candidates,
                scope='instrumented retained event correlation; loss or missing statistics leaves candidate durations unestablished; missing events are not zero delay')


def body_entries(path, aliases):
    """Yield the recorded provider for each exact, known body alias."""
    with trace_text(path) as stream:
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
    with trace_text(path) as stream:
        for line in stream:
            for match in pattern.finditer(line):
                yield tuple(map(int, match.groups()))
