"""Keep two completed raw batches and compact tables for historical deltas."""
import fcntl
import gzip
import json
from pathlib import Path
import re
import shutil
import tarfile
from zipfile import ZIP_STORED, ZipFile


class RawDirectory:
    """Read original gzip members from a live directory or completed bundle."""
    def __init__(self, path):
        self.path = Path(path)
        self.archive = None

    def __enter__(self):
        archive = self.path.with_name(self.path.name + '.zip')
        if archive.exists(): self.archive = ZipFile(archive)
        return self

    def read(self, name):
        path = self.path / name
        if path.exists(): return path.read_bytes()
        if self.archive is not None:
            try: return self.archive.read(name)
            except KeyError: pass
        return None

    def __exit__(self, *args):
        if self.archive is not None: self.archive.close()


def bundle_raw(path):
    """Keep gzip bytes unchanged while removing small-file block overhead."""
    path = Path(path)
    if not path.is_dir(): return
    target = path.with_name(path.name + '.zip')
    temporary = target.with_name(target.name + '.tmp')
    if target.exists():
        # An interrupted directory deletion can leave a subset of the source.
        # Keep the complete published bundle rather than replacing it with
        # that subset. Refuse deletion if any remaining file differs.
        with ZipFile(target) as archive:
            bad = archive.testzip()
            if bad is not None: raise RuntimeError(f'raw bundle CRC failure: {path}/{bad}')
            for member in path.rglob('*'):
                if member.is_file() and archive.read(member.relative_to(path).as_posix()) != member.read_bytes():
                    raise RuntimeError(f'raw bundle member changed: {member}')
        shutil.rmtree(path)
        return
    try:
        with ZipFile(temporary, 'w', compression=ZIP_STORED) as archive:
            for member in sorted(path.rglob('*')):
                if member.is_file(): archive.write(member, member.relative_to(path).as_posix())
        with ZipFile(temporary) as archive:
            bad = archive.testzip()
            if bad is not None: raise RuntimeError(f'raw bundle CRC failure: {path}/{bad}')
        temporary.replace(target)
        shutil.rmtree(path)
    finally:
        temporary.unlink(missing_ok=True)


def prune(results):
    results = Path(results)
    # Full runs publish concurrently in this shared checkout. Serialize their
    # archive writes and deletions so one cannot remove another's input.
    with (results / '.wk-retention.lock').open('a') as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        return _prune_locked(results)


def _prune_locked(results):
    completed = []
    for directory in sorted(results.glob('wk-*')):
        if not directory.is_dir() or not re.fullmatch(r'wk-\d{8}T\d{6}Z', directory.name): continue
        summary = directory / 'summary.json.gz'
        if not summary.exists() or not (directory / 'per-function.jsonl.gz').exists(): continue
        with gzip.open(summary, 'rt') as stream: data = json.load(stream)
        if data['diagnostic']: continue
        completed.append(directory)
    removed = []
    for directory in completed:
        # Only completed WK artifacts. Active compilation and KVM recovery
        # still need their own objects and are never selected here.
        for name in ('load-objects', 'units', 'objects'):
            path = directory / name
            if path.exists(): shutil.rmtree(path); removed.append(str(path))
        for path in directory.glob('interrupted-load-preparation-*/load-objects'):
            shutil.rmtree(path); removed.append(str(path))
    for directory in completed[:-2]:
        history = results / 'wk-history'; history.mkdir(exist_ok=True)
        target = history / (directory.name + '.tar.gz')
        with tarfile.open(target, 'w:gz') as archive:
            for name in ('summary.json.gz', 'per-function.jsonl.gz', 'auxiliary-functions.jsonl.gz',
                         'functions.tsv.gz', 'function-debug-names.tsv.gz', 'identity.json.gz',
                         'function-delta.json.gz', 'whole-run-audit.json.gz'):
                path = directory / name
                if path.exists(): archive.add(path, arcname=name)
        shutil.rmtree(directory); removed.append(str(directory))
    for directory in completed[-2:]:
        for name in ('compile', 'rows', 'link'):
            bundle_raw(directory / name)
    return removed
