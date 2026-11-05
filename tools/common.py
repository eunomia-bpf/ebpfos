"""Shared host I/O and worker lifetimes."""
from concurrent.futures import ThreadPoolExecutor
from contextlib import contextmanager
import gzip
import json
from pathlib import Path
import subprocess
import time


def run_logged(argv, log=None, *, commands=None, record=None, label=None,
               record_output=False, rc_key='rc', newline='', indent=2,
               compress=True, record_compressed=False, log_first=False,
               status_key=None, json_log=False, mtime=None, announce=False,
               time_key=None, check=True, expected=0, failure=None, **kwargs):
    """Run a captured command and retain its existing output and ledger format."""
    argv = list(map(str, argv))
    started = time.monotonic() if time_key is not None else None
    result = subprocess.run(argv, capture_output=True, **kwargs)
    elapsed = time.monotonic() - started if time_key is not None else None
    if record_output or json_log:
        stdout = result.stdout if isinstance(result.stdout, str) else result.stdout.decode(errors='replace')
        stderr = result.stderr if isinstance(result.stderr, str) else result.stderr.decode(errors='replace')

    def retain_log():
        if log is None:
            return
        payload = result.stdout + result.stderr
        if json_log:
            payload = json.dumps(dict(argv=argv, **{rc_key: result.returncode}, stdout=stdout, stderr=stderr)).encode()
        if status_key is not None:
            payload = json.dumps(dict(argv=argv, **{status_key: result.returncode})).encode()+b'\n'+payload
        if compress:
            Path(log).write_bytes(gzip.compress(payload.encode() if isinstance(payload, str) else payload, mtime=mtime))
        elif isinstance(payload, str):
            Path(log).write_text(payload)
        else:
            Path(log).write_bytes(payload)

    if log_first:
        retain_log()
    if commands is not None or record is not None:
        row = dict(label=label) if label is not None else {}
        row.update(argv=argv)
        row[rc_key] = result.returncode
        if time_key is not None:
            row[time_key] = elapsed
        if record_output:
            row.update(stdout=stdout, stderr=stderr)
        if commands is not None:
            commands.append(row)
        if record is not None:
            payload = json.dumps(commands if commands is not None else row, indent=indent) + newline
            if record_compressed:
                Path(record).write_bytes(gzip.compress(payload.encode(), mtime=mtime))
            else:
                Path(record).write_text(payload)
    if not log_first:
        retain_log()
    if announce:
        print(label, result.returncode, flush=True)
    if check and result.returncode != expected:
        raise failure(result, label, expected) if failure is not None else subprocess.CalledProcessError(
            result.returncode, result.args, result.stdout, result.stderr)
    return result


def run_recorded(argv, commands, record, *, newline='', check=True, **kwargs):
    """Retain the existing text command ledger, including a failed command."""
    argv = list(map(str, argv))
    result = subprocess.run(argv, capture_output=True, text=True, **kwargs)
    commands.append(dict(argv=argv, rc=result.returncode,
                         stdout=result.stdout, stderr=result.stderr))
    Path(record).write_text(json.dumps(commands, indent=2) + newline)
    if check:
        result.check_returncode()
    return result


@contextmanager
def thread_map(function, items, *, jobs=None):
    """Map in input order and wait for workers when the consumer leaves."""
    with ThreadPoolExecutor(max_workers=jobs) as pool:
        results = pool.map(function, items)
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


def run_labeled(label, argv, commands, out, *, check=True, **kwargs):
    """Retain the existing labeled ledger and compressed binary command log."""
    argv = list(map(str, argv))
    result = subprocess.run(argv, capture_output=True, **kwargs)
    commands.append(dict(label=label, argv=argv, rc=result.returncode))
    out = Path(out)
    (out/'commands.json').write_text(json.dumps(commands, indent=2)+'\n')
    (out/(label+'.log.gz')).write_bytes(gzip.compress(result.stdout+result.stderr))
    if check:
        result.check_returncode()
    return result
