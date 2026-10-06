"""Shared memory-heavy operations use the coordinator's flock files."""
from contextlib import contextmanager
import fcntl
from pathlib import Path

LOCK_DIRECTORY = Path('/workspaces/.agent-state/locks')


@contextmanager
def shared_lock(name):
    path = LOCK_DIRECTORY / (name + '.lock')
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open('a') as guard:
        fcntl.flock(guard, fcntl.LOCK_EX)
        yield
