"""Shared host I/O and worker lifetimes."""
from concurrent.futures import ThreadPoolExecutor, as_completed
from contextlib import contextmanager
import gzip
import json
import os
from pathlib import Path
import subprocess
import time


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


def memory_workers(requested):
    """Wait for one compilation slot rather than spending the host reserve."""
    while not (workers := memory_jobs(requested)):
        time.sleep(1)
    return workers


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


if __name__ == '__main__':
    import argparse
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--memory-jobs', type=int, required=True)
    options = parser.parse_args()
    print(memory_workers(options.memory_jobs))
