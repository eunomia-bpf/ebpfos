"""Shared host I/O and worker lifetimes."""
from concurrent.futures import ThreadPoolExecutor
from contextlib import contextmanager
import gzip
import json
from pathlib import Path
import subprocess


def run_logged(argv, log, *, check=True, status_key=None, **kwargs):
    """Capture a command and retain its combined output before checking status."""
    argv = list(map(str, argv))
    result = subprocess.run(argv, capture_output=True, **kwargs)
    payload = result.stdout + result.stderr
    if status_key is not None:
        payload = json.dumps(dict(argv=argv, **{status_key: result.returncode})).encode()+b'\n'+payload
    Path(log).write_bytes(gzip.compress(payload))
    if check:
        result.check_returncode()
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
