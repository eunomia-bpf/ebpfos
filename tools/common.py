"""Shared host I/O and worker lifetimes."""
from concurrent.futures import ThreadPoolExecutor, as_completed
from contextlib import contextmanager
import gzip
import io
import json
import os
from pathlib import Path
import subprocess
import time
import csv
import resource
import statistics
import threading
from contextvars import ContextVar


def memory_jobs(requested, *, available_mib=None, per_job_mib=4608, reserve_mib=12288):
    """Bound parallel compilation by current memory, reserving host headroom."""
    if available_mib is None:
        from tools.kvm_guest import available_memory_mib
        available_mib = available_memory_mib()
        for directory in (Path('/sys/fs/cgroup'), Path('/sys/fs/cgroup/memory')):
            limit = directory/('memory.max' if directory.name == 'cgroup' else 'memory.limit_in_bytes')
            used = directory/('memory.current' if directory.name == 'cgroup' else 'memory.usage_in_bytes')
            if limit.is_file() and used.is_file() and (value := limit.read_text().strip()) != 'max':
                remaining = max(0, int(value)-int(used.read_text()))//(1024*1024)
                available_mib = min(available_mib, remaining) if available_mib is not None else remaining
    capacity = max(0, (available_mib-reserve_mib)//per_job_mib) if available_mib is not None else 0
    return min(requested or os.cpu_count() or 1, capacity)


def memory_workers(requested, *, root=None, available_mib=None, job_budget_mib=None):
    """Wait for one compilation slot rather than spending the host reserve."""
    if root is not None:
        root = Path(root); root.mkdir(parents=True, exist_ok=True)
        paths = list(root.glob('*/memory.json'))
        def peak(path):
            try:
                return int(json.loads(path.read_text())['peak_rss_kib'])
            except (OSError, ValueError, KeyError):
                return 0
        with ThreadPoolExecutor(max_workers=min(32, os.cpu_count() or 1)) as pool:
            peaks = [value for value in pool.map(peak, paths) if value > 0]
        median = int(statistics.median(peaks)) if peaks else 512*1024
        from tools.kvm_guest import available_memory_mib
        available = available_mib if available_mib is not None else available_memory_mib()
        while available is None or available < 12288:
            time.sleep(1)
            available = available_mib if available_mib is not None else available_memory_mib()
        budget = available-12288
        declared = resource.getrlimit(resource.RLIMIT_AS)[0] if job_budget_mib is None else job_budget_mib*1024*1024
        if declared != resource.RLIM_INFINITY:
            budget = min(budget, max(1, declared//(1024*1024)-2048))
        cpus = os.cpu_count() or 1
        workers = min(requested or cpus, cpus, max(1, budget//((median+1023)//1024+64)))
        _memory_json(root/'memory-plan.json', dict(budget_mib=budget, median_peak_rss_kib=median,
                     recorded_units=len(peaks), workers=workers))
        return workers
    while not (workers := memory_jobs(requested)):
        time.sleep(1)
    return workers


def _memory_json(path, value):
    import tempfile
    with tempfile.NamedTemporaryFile('w', dir=path.parent, delete=False) as stream:
        json.dump(value, stream)
    os.replace(stream.name, path)


_unit_memory = ContextVar('unit_memory', default=None)


def _record_unit_memory(state):
    unit, stage = state['unit'], state['stage']
    path = unit/'memory.json'
    try:
        record = json.loads(path.read_text())
    except (OSError, ValueError):
        record = dict(stages={})
    record.setdefault('stages', {})[stage] = state['peak_rss_kib']
    record['peak_rss_kib'] = max(record['stages'].values())
    _memory_json(path, record)
    index = 0
    ledger = unit/'memory.csv'
    while ledger.is_file() and ledger.stat().st_size > 900_000:
        index += 1
        ledger = unit/f'memory-{index:03d}.csv'
    header = not ledger.is_file()
    with ledger.open('a', newline='') as stream:
        writer = csv.writer(stream)
        if header:
            writer.writerow(['time_ns', 'stage', 'peak_rss_kib', 'seconds'])
        writer.writerow([time.time_ns(), stage, state['peak_rss_kib'], round(time.monotonic()-state['begun'], 6)])


class _MemoryProcess(subprocess.Popen):
    """Keep the kernel's per-command peak, including very short commands."""
    peak_rss_kib = 0
    def _try_wait(self, flags):
        try:
            pid, status, usage = os.wait4(self.pid, flags)
        except ChildProcessError:
            return self.pid, 0
        if pid:
            self.peak_rss_kib = max(self.peak_rss_kib, usage.ru_maxrss)
        return pid, status


def profiled_run(command, *, input=None, timeout=None, check=False, **kwargs):
    state = _unit_memory.get()
    if state is None:
        return subprocess.run(command, input=input, timeout=timeout, check=check, **kwargs)
    if input is not None:
        kwargs['stdin'] = subprocess.PIPE
    with _MemoryProcess(command, **kwargs) as process:
        stopped = threading.Event()
        def sample():
            while not stopped.wait(.5):
                try:
                    status = (Path('/proc')/str(process.pid)/'status').read_text()
                    peak = int(next(line.split()[1] for line in status.splitlines() if line.startswith('VmHWM:')))
                except (OSError, StopIteration, ValueError):
                    continue
                if peak > state['peak_rss_kib']:
                    state['peak_rss_kib'] = peak
                    _record_unit_memory(state)
        sampler = threading.Thread(target=sample)
        sampler.start()
        try:
            stdout, stderr = process.communicate(input, timeout=timeout)
        except BaseException:
            process.kill(); process.communicate()
            raise
        finally:
            stopped.set(); sampler.join()
            state['peak_rss_kib'] = max(state['peak_rss_kib'], process.peak_rss_kib)
        result = subprocess.CompletedProcess(command, process.returncode, stdout, stderr)
    if check:
        result.check_returncode()
    return result


@contextmanager
def unit_memory_slot(unit, stage):
    """Admit this unit by its own previous peak; unknown units use the median."""
    unit = Path(unit); unit.mkdir(parents=True, exist_ok=True)
    root = unit.parent
    plan_path = root/'memory-plan.json'
    if not plan_path.is_file():
        memory_workers(None, root=root)
    plan = json.loads(plan_path.read_text())
    try:
        predicted = int(json.loads((unit/'memory.json').read_text())['peak_rss_kib'])
    except (OSError, ValueError, KeyError):
        predicted = plan['median_peak_rss_kib']
    estimate = (predicted+1023)//1024+64
    key = str(os.getpid())+':'+str(threading.get_native_id())
    # Process start ticks distinguish old reservations after container restarts.
    def start(pid):
        try:
            values = (Path('/proc')/str(pid)/'stat').read_text().rsplit(')', 1)[1].split()
            return None if values[0] == 'Z' else values[19]
        except (OSError, IndexError):
            return None
    active_path = root/'memory-active.json'
    def read_active():
        try:
            active = json.loads(active_path.read_text())
        except (OSError, ValueError):
            active = {}
        return {name: row for name, row in active.items() if start(row['pid']) == row['start']}
    while True:
        with file_lock(root/'memory-admission.lock'):
            active = read_active()
            # A unit larger than the entire estimate runs alone. The queue's
            # hard job limit, not a guessed cost, decides an actual outlier.
            if not active or sum(row['mib'] for row in active.values())+estimate <= plan['budget_mib']:
                active[key] = dict(pid=os.getpid(), start=start(os.getpid()), mib=estimate)
                _memory_json(active_path, active)
                break
        time.sleep(.02)
    state = dict(peak_rss_kib=0, unit=unit, stage=stage, begun=time.monotonic())
    token = _unit_memory.set(state)
    try:
        yield
    finally:
        _unit_memory.reset(token)
        try:
            if state['peak_rss_kib']:
                _record_unit_memory(state)
        finally:
            with file_lock(root/'memory-admission.lock'):
                active = read_active(); active.pop(key, None)
                _memory_json(active_path, active)


def run_logged(argv, log=None, *, commands=None, record=None, label=None,
               record_output=False, rc_key='rc', newline='', indent=2,
               compress=True, record_compressed=False, log_first=False,
               status_key=None, json_log=False, mtime=None, announce=False,
               time_key=None, check=True, expected=0, failure=None,
               stream=False, stdout_log=None, stderr_log=None, echo=False,
               label_key='label', argv_key='argv', record_cwd=False,
               record_at='finish', record_success_only=False, text_record=False,
               **kwargs):
    """Run a command, retaining the caller's output, ledger and failure policy."""
    argv = list(map(str, argv))
    row = {label_key: label} if label is not None and label_key is not None else {}
    row[argv_key] = argv
    if record_cwd:
        row['cwd'] = str(kwargs.get('cwd'))
    if commands is not None and record_at == 'start':
        commands.append(row)
    started = time.monotonic() if time_key is not None else None
    if stream:
        with Path(log).open('wb') as destination:
            result = subprocess.run(argv, stdout=destination,
                stderr=kwargs.pop('stderr', subprocess.STDOUT), **kwargs)
    else:
        result = subprocess.run(argv, capture_output=True, **kwargs)
    elapsed = time.monotonic() - started if time_key is not None else None
    if rc_key is not None:
        row[rc_key] = result.returncode
    if time_key is not None:
        row[time_key] = elapsed
    if record_output or json_log or text_record:
        stdout = result.stdout.decode(errors='replace') if isinstance(result.stdout, bytes) else result.stdout
        stderr = result.stderr.decode(errors='replace') if isinstance(result.stderr, bytes) else result.stderr
    if record_output is True:
        row.update(stdout=stdout, stderr=stderr)
    elif record_output == 'stderr':
        row['stderr'] = stderr
    if text_record:
        row = 'COMMAND ' + ' '.join(argv) + '\n' + stdout + stderr

    def retain_log():
        if stdout_log is not None:
            Path(stdout_log).write_bytes(result.stdout)
        if stderr_log is not None:
            Path(stderr_log).write_bytes(result.stderr)
        if log is None or stream:
            return
        payload = result.stdout + result.stderr
        if json_log:
            payload = json.dumps(dict(argv=argv, **{rc_key: result.returncode}, stdout=stdout, stderr=stderr)).encode()
        if status_key is not None:
            payload = payload.encode() if isinstance(payload, str) else payload
            payload = json.dumps(dict(argv=argv, **{status_key: result.returncode})).encode()+b'\n'+payload
        if compress == 'named':
            with gzip.open(log, 'wb') as destination:
                destination.write(payload.encode() if isinstance(payload, str) else payload)
        elif compress:
            Path(log).write_bytes(gzip.compress(payload.encode() if isinstance(payload, str) else payload, mtime=mtime))
        elif isinstance(payload, str):
            Path(log).write_text(payload)
        else:
            Path(log).write_bytes(payload)

    def check_status():
        if check and result.returncode != expected:
            raise failure(result, label, expected) if failure is not None else subprocess.CalledProcessError(
                result.returncode, result.args, result.stdout, result.stderr)

    if record_success_only:
        check_status()
    if commands is not None and record_at == 'log':
        commands.append(row)
    if log_first:
        retain_log()
    if commands is not None and record_at == 'finish':
        commands.append(row)
    if record is not None:
        payload = '\n'.join(commands) if text_record else json.dumps(commands if commands is not None else row, indent=indent) + newline
        if record_compressed == 'named':
            with gzip.open(record, 'wt') as destination:
                destination.write(payload)
        elif record_compressed:
            Path(record).write_bytes(gzip.compress(payload.encode(), mtime=mtime))
        else:
            Path(record).write_text(payload)
    if not log_first:
        retain_log()
    if announce:
        print(label, result.returncode, flush=True)
    if not record_success_only:
        check_status()
    if echo and result.stdout:
        print(result.stdout.decode(errors='replace') if isinstance(result.stdout, bytes) else result.stdout, end='', flush=True)
    return result




def retained_json(directory, name):
    """Read directory/name as plain JSON or its .gz sibling.

    The retained raw tree keeps some large records gzipped to save space; a
    reader must accept both names rather than assume the plain one.
    """
    directory = Path(directory)
    for candidate in (name, name + '.gz'):
        path = directory / candidate
        if path.is_file():
            return read_packed_json(path) if candidate.endswith('.gz') else json.loads(path.read_text())
    raise FileNotFoundError(directory / name)


def census_diagnostics(census):
    """Read a census diagnostics.json, plain or gzipped."""
    return retained_json(census, 'diagnostics.json')


def read_packed_json(path, *, binary=False):
    """Decode gzip JSON using the caller's existing text or binary contract."""
    if binary:
        return json.loads(gzip.decompress(path.read_bytes()))
    with gzip.open(path, 'rt') as stream:
        return json.load(stream)


def json_lines(path):
    """Stream a gzip path or binary file object, preserving caller selection policy."""
    with gzip.open(path, 'rt') as stream:
        yield from map(json.loads, stream)


def write_csv_stream(stream, rows, fields, *, extrasaction='raise', header=True,
                     delimiter=',', lineterminator='\n'):
    """Serialize a table into the caller's stream with its delimiter and line ending."""
    writer = csv.DictWriter(stream, fields, delimiter=delimiter,
                            lineterminator=lineterminator, extrasaction=extrasaction)
    if header:
        writer.writeheader()
    writer.writerows(rows)


def csv_batches(rows, fields, *, limit, initial_size=0):
    """Partition by serialized row bytes, keeping header accounting with callers."""
    batch, size = [], initial_size
    for row in rows:
        stream = io.StringIO(newline='')
        write_csv_stream(stream, [row], fields, header=False)
        length = len(stream.getvalue().encode())
        if batch and size + length > limit:
            yield batch
            batch, size = [], initial_size
        batch.append(row)
        size += length
    if batch:
        yield batch


def write_csv(path, rows, fields=None, *, extrasaction='raise'):
    """Serialize a host table; callers retain their size and empty-row policies."""
    with path.open('w') as stream:
        fields = list(rows[0]) if fields is None else fields
        write_csv_stream(stream, rows, fields, extrasaction=extrasaction)


def write_packed(path, value, *, mtime=0, parents=True, sort_keys=False, binary=False):
    """Write compressed host data while retaining each caller's format policy."""
    if parents:
        path.parent.mkdir(parents=True, exist_ok=True)
    data = value if binary else json.dumps(value, sort_keys=sort_keys).encode()
    path.write_bytes(gzip.compress(data, mtime=mtime))


@contextmanager
def thread_map(function, items, *, jobs=None, futures=False):
    """Yield ordered values or completion-ordered futures; wait on exit."""
    with ThreadPoolExecutor(max_workers=jobs) as pool:
        results = as_completed([pool.submit(function, item) for item in items]) if futures else pool.map(function, items)
        try:
            yield results
        finally:
            results.close()


@contextmanager
def file_lock(path, operation=None):
    """Hold a flock on the existing append-mode lock file until it closes."""
    import fcntl
    with Path(path).open('a') as stream:
        fcntl.flock(stream, fcntl.LOCK_EX if operation is None else operation)
        yield stream


def quiet_main(main):
    """Own the requested task-coordination marker for one timed invocation."""
    import argparse
    import signal
    import sys
    parser=argparse.ArgumentParser(add_help=False)
    parser.add_argument('--quiet-lock',type=Path)
    options,_=parser.parse_known_args()
    if options.quiet_lock is None or '--dry-run' in sys.argv or '--help' in sys.argv:
        return main()
    path=options.quiet_lock
    path.parent.mkdir(parents=True,exist_ok=True)
    with path.open('x')as stream:
        json.dump(dict(pid=os.getpid(),program=sys.argv[0],started_utc=time.strftime(
            '%Y-%m-%dT%H:%M:%SZ',time.gmtime())),stream)
        stream.write('\n')
    previous=signal.getsignal(signal.SIGTERM)
    def terminate(number,frame):
        raise SystemExit(128+number)
    signal.signal(signal.SIGTERM,terminate)
    try:
        return main()
    finally:
        path.unlink(missing_ok=True)
        signal.signal(signal.SIGTERM,previous)


if __name__ == '__main__':
    import argparse
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--memory-jobs', type=int, required=True)
    parser.add_argument('--memory-root', type=Path)
    options = parser.parse_args()
    print(memory_workers(options.memory_jobs, root=options.memory_root))
