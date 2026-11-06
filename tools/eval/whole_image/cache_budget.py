"""Bound offline cache writes after the observed node-scratch eviction."""
from contextlib import contextmanager
import fcntl
import json
import os
from pathlib import Path

from tools.eval.whole_image.scratch_space import CAP_BYTES

MAX_BYTES = CAP_BYTES
DEFAULT_BYTES = MAX_BYTES


def below_collection_target(root,maximum):
    """Avoid scanning every historical result when collection can free nothing."""
    from .scratch_space import allocated
    used=allocated(Path(root).resolve())
    target=maximum-min(10_000_000_000,maximum//20)
    if used<=target:
        return dict(max_bytes=maximum,before_allocated_bytes=used,after_allocated_bytes=used,
                    bounded=True,target_bytes=target,collection_skipped_below_target=True)
    return None


class CacheCapacityError(RuntimeError):
    pass


class Budget:
    def __init__(self, root, limit=DEFAULT_BYTES):
        self.root = Path(root).absolute()
        self.limit = min(limit, MAX_BYTES)
        self.state = self.root / 'budget.json'

    def measure(self):
        size = 0
        for directory, _, files in os.walk(self.root):
            for name in files:
                path = Path(directory) / name
                if name in ('budget.json', 'budget.lock') or name.endswith('.tmp'):
                    continue
                try:
                    if not path.is_symlink():
                        size += path.stat().st_size
                except FileNotFoundError:
                    pass
        return size

    def install(self, temporary, target):
        # Output symlinks in a results run are not cache allocations.
        if not Path(target).absolute().is_relative_to(self.root):
            os.replace(temporary, target)
            return
        with (self.root / 'budget.lock').open('a') as lock:
            fcntl.flock(lock, fcntl.LOCK_EX)
            try:
                used = json.loads(self.state.read_text())['bytes']
            except (FileNotFoundError, json.JSONDecodeError):
                used = self.measure()
            old = target.stat().st_size if target.exists() else 0
            size = temporary.stat().st_size
            if used + size - old > self.limit:
                used = self.measure()  # Collection may have released old data.
            if used + size - old > self.limit:
                raise CacheCapacityError('offline cache capacity reached; no compiler or verifier rejection inferred')
            os.replace(temporary, target)
            # The budget lock serializes all cache publishers.
            state = self.state.with_suffix('.json.tmp')
            state.write_text(json.dumps(dict(bytes=used + size - old, limit=self.limit)))
            os.replace(state, self.state)
