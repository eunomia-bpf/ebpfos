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
