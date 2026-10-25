"""Protect a shared output directory from concurrent writers and snapshots."""
from contextlib import contextmanager
import fcntl
from pathlib import Path


@contextmanager
def output_lock(directory):
    path = Path(directory) / '.output.lock'
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open('a') as guard:
        fcntl.flock(guard, fcntl.LOCK_EX)
        yield
