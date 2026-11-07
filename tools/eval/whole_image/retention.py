"""Retain consumed comparison/cache inputs after published raw retirement."""
import fcntl
import gzip
import io
import json
import os
from pathlib import Path
import re
import shutil
import tarfile
import time
from contextlib import nullcontext
import sys
from collections import defaultdict
from zipfile import ZIP_STORED, ZipFile


METADATA = ('summary.json.gz', 'per-function.jsonl.gz', 'auxiliary-functions.jsonl.gz',
            'functions.tsv.gz', 'function-debug-names.tsv.gz', 'identity.json.gz',
            'function-delta.json.gz', 'whole-run-audit.json.gz', 'single-pass-timing.json.gz',
            'progress.json.gz', 'compiler-checkpoint.json.gz', 'evidence-control.json.gz',
            'batch-failure.json.gz', 'single-pass-interrupted.json.gz',
            'kernel-comparison.json.gz', 'kernel-comparison-functions.jsonl.gz',
            'prepared-image.json.gz', 'prepared-snapshot.json.gz', 'completed-clock.json.gz',
            'report-recovery.json.gz', 'abandoned.json.gz', 'admitted-sources-summary.json.gz',
            'admitted-sources.zip', 'terminal-field-authority.json.gz')
RUN_NAME = r'wk-\d{8}T\d{6}Z'


def comparison_table(data, fields=('function', 'compiled', 'admitted', 'closure_complete',
                                   'failure_cause', 'failure_owner', 'own_body_verdict')):
    """Historical delta readers consume names and three verdict flags only."""
    output = io.BytesIO()
    with gzip.GzipFile(fileobj=output, mode='wb', mtime=0) as packed:
        with gzip.open(io.BytesIO(data), 'rt') as source:
            for line in source:
                row = json.loads(line)
                kept = {name:row[name] for name in fields if name in row}
                packed.write((json.dumps(kept, separators=(',', ':'))+'\n').encode())
    return output.getvalue()


def retained_data(name, data):
    if name in {'per-function.jsonl.gz', 'auxiliary-functions.jsonl.gz'}:
        return comparison_table(data)
    return data


def preserve_completed_clock(directory):
    """Retain the final measured clock without the cache's large GC manifests."""
    path = directory/'cache-metrics.json.gz'
    if not path.exists(): return
    data = json.loads(gzip.decompress(path.read_bytes()))
    if not data.get('complete'): return
    clock = dict(elapsed_seconds=data['elapsed_seconds'], complete=True,
        scope='through first report/audit/publication and payload retention; before cache pruning')
    packed = gzip.compress(json.dumps(clock, sort_keys=True).encode(), mtime=0)
    target = directory/'completed-clock.json.gz'
    if not target.exists() or target.read_bytes() != packed:
        target.write_bytes(packed)


def load_records(path):
    """Decode each raw triplet once, including concatenated gzip members."""
    pending = defaultdict(dict)
    # gzip.GzipFile supports the cache writer's concatenated members;
    # tarfile's internal r|gz decoder does not. Stream the decoded tar.
    with gzip.open(path, 'rb') as stream, tarfile.open(fileobj=stream, mode='r|') as archive:
        for member in archive:
            if not member.isfile(): continue
            name = member.name.removeprefix('./')
            base = Path(name).name
            if base.endswith('.records.tar.gz') and base.removesuffix('.records.tar.gz').isdigit():
                index=int(base.removesuffix('.records.tar.gz'));contents={}
                try:
                    payload=archive.extractfile(member).read()
                    # Check the complete gzip member, including its CRC,
                    # before exposing a purported verifier triplet.
                    with gzip.GzipFile(fileobj=io.BytesIO(payload))as checked:
                        while checked.read(1<<20):pass
                    with gzip.GzipFile(fileobj=io.BytesIO(payload))as checked,tarfile.open(fileobj=checked,mode='r|')as packed:
                        for entry in packed:
                            for kind in ('json','verifier','libbpf'):
                                if entry.isfile()and entry.name==f'{index}.{kind}':contents[kind]=packed.extractfile(entry).read()
                                elif entry.isfile()and entry.name==f'{index}.{kind}.gz':contents[kind]=gzip.decompress(packed.extractfile(entry).read())
                except(OSError,EOFError,tarfile.TarError):contents={}
                yield index,contents
                continue
            if '.' not in name: continue
            compressed=name.endswith('.gz')
            if compressed:name=name[:-3]
            index, kind = name.rsplit('.', 1)
            if not index.isdigit() or kind not in {'json', 'verifier', 'libbpf'}: continue
            index = int(index)
            data=archive.extractfile(member).read()
            if compressed:
                try:data=gzip.decompress(data)
                except(OSError,EOFError):continue
            pending[index][kind] = data
            if {'json', 'verifier', 'libbpf'} <= pending[index].keys():
                yield index, pending.pop(index)
        # Tar iteration can stop before gzip's footer. Check the remaining
        # stream without a second decompression pass.
        while stream.read(1 << 20): pass
    yield from pending.items()


def preserve_metadata(directory, history):
    """Save current tables before an external cleanup can archive the raw run."""
    preserve_completed_clock(directory)
    target = history / (directory.name + '.tar.gz')
    # Runtime source bundles stay with the two newest raw runs, not every
    # compact historical comparison. METADATA also protects the active
    # completion boundary in an already-running older prune() frame.
    paths = [directory / name for name in METADATA
             if name != 'admitted-sources.zip' and (directory / name).exists()]
    payload = {path.name:retained_data(path.name, path.read_bytes()) for path in paths}
    if target.exists():
        with tarfile.open(target, 'r:gz') as archive:
            if set(archive.getnames()) == {path.name for path in paths} and all(
                    archive.extractfile(path.name).read() == payload[path.name] for path in paths):
                return
    temporary = target.with_name(target.name + '.tmp')
    try:
        with tarfile.open(temporary, 'w:gz', compresslevel=1) as archive:
            for name, data in payload.items():
                member = tarfile.TarInfo(name); member.size = len(data)
                archive.addfile(member, io.BytesIO(data))
        temporary.replace(target)
    finally:
        temporary.unlink(missing_ok=True)


def preserve_archived_metadata(raw, history):
    """Recover tables from a run compressed externally, without unpacking raw logs."""
    target = history / raw.name
    if not target.exists():
        prefix = raw.name.removesuffix('.tar.gz') + '/'
        temporary = target.with_name(target.name + '.tmp')
        try:
            with tarfile.open(raw, 'r:gz') as source, \
                 tarfile.open(temporary, 'w:gz', compresslevel=1) as output:
                for member in source:
                    name = member.name.removeprefix(prefix)
                    if member.isfile() and name in METADATA:
                        member.name = name
                        data = retained_data(name, source.extractfile(member).read())
                        member.size = len(data)
                        output.addfile(member, io.BytesIO(data))
            # An incomplete or diagnostic archive is not a completed full run.
            with tarfile.open(temporary, 'r:gz') as archive:
                if not {'summary.json.gz', 'per-function.jsonl.gz'} <= set(archive.getnames()): return False
                with gzip.open(archive.extractfile('summary.json.gz'), 'rt') as stream:
                    if json.load(stream)['diagnostic']: return False
            temporary.replace(target)
        finally:
            temporary.unlink(missing_ok=True)
    with tarfile.open(target, 'r:gz') as archive:
        if 'per-function.jsonl.gz' not in archive.getnames(): return False
        with gzip.open(archive.extractfile('summary.json.gz'), 'rt') as stream:
            return not json.load(stream)['diagnostic']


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
    """Merge resumed logs, keeping preceding bytes in an older archive."""
    path = Path(path)
    if not path.is_dir(): return
    target = path.with_name(path.name + '.zip')
    temporary = target.with_name(target.name + '.tmp')
    members = {member.relative_to(path).as_posix(): member
               for member in sorted(path.rglob('*')) if member.is_file()}
    try:
        with ZipFile(target) if target.exists() else nullcontext(None) as previous:
            if previous is not None:
                bad = previous.testzip()
                if bad is not None: raise RuntimeError(f'raw bundle CRC failure: {path}/{bad}')
                names = set(previous.namelist())
                if all(name in names and previous.read(name) == member.read_bytes()
                       for name, member in members.items()):
                    # Interrupted directory removal left an unchanged subset.
                    shutil.rmtree(path)
                    return
            with ZipFile(temporary, 'w', compression=ZIP_STORED) as archive:
                if previous is not None:
                    for member in previous.infolist():
                        if member.filename not in members:
                            archive.writestr(member, previous.read(member))
                for name, member in members.items():
                    archive.write(member, name)
        with ZipFile(temporary) as archive:
            bad = archive.testzip()
            if bad is not None: raise RuntimeError(f'raw bundle CRC failure: {path}/{bad}')
        if target.exists():
            # The old attempts remain available after publishing the merged
            # archive. A hard link retains them without copying their bytes.
            os.link(target, path.with_name(path.name+f'-previous-{time.time_ns()}.zip'))
        temporary.replace(target)
        shutil.rmtree(path)
    finally:
        temporary.unlink(missing_ok=True)


def prune(results, publisher=None):
    results = Path(results)
    if publisher is None:
        import importlib
        import evidence
        publisher = importlib.reload(evidence).publish
    # Full runs publish concurrently in this shared checkout. Serialize their
    # archive writes and deletions so one cannot remove another's input.
    with (results / '.wk-retention.lock').open('a') as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        return _prune_locked(results, publisher)


def durable_payload(path):
    """Retained compressed experiment evidence must survive cache loss."""
    path = Path(path)
    if path.is_symlink():
        temporary = path.with_name(path.name+'.durable.tmp')
        try:
            if path.is_dir(): shutil.copytree(path, temporary)
            else: temporary.write_bytes(path.read_bytes())
            path.unlink()
            os.replace(temporary, path)
        finally:
            if temporary.is_dir(): shutil.rmtree(temporary)
            else: temporary.unlink(missing_ok=True)
    elif path.is_dir():
        for child in path.iterdir(): durable_payload(child)


def retire_published_payload(directory, keep=()):
    """Caller has pushed the analysis/extract; retain only consumed inputs."""
    directory = Path(directory); removed = []
    for path in list(directory.iterdir()):
        if path.name in keep:
            # A cache link is a temporary build input, not durable evidence.
            # Keep compressed retained tables/snapshots on the PVC itself;
            # loss of host scratch must not invalidate published analysis.
            durable_payload(path)
            continue
        if path.name == 'kvm' and path.is_dir():
            for member in list(path.iterdir()):
                if member.name.endswith('.serial.gz'):
                    with gzip.open(member, 'rb') as stream: command = stream.readline()
                    temporary = member.with_suffix('.tmp')
                    temporary.write_bytes(gzip.compress(command, mtime=0))
                    temporary.replace(member)
                    continue
                if member.is_dir(): shutil.rmtree(member)
                else: member.unlink()
                removed.append(str(member))
            continue
        if path.is_dir(): shutil.rmtree(path)
        else: path.unlink()
        removed.append(str(path))
    if not any(directory.iterdir()): directory.rmdir()
    return removed


def _prune_locked(results, publisher):
    completed = []
    for directory in sorted(results.glob('wk-*')):
        if not directory.is_dir() or not re.fullmatch(RUN_NAME, directory.name): continue
        summary = directory / 'summary.json.gz'
        if not summary.exists() or not (directory / 'per-function.jsonl.gz').exists(): continue
        with gzip.open(summary, 'rt') as stream: data = json.load(stream)
        if data['diagnostic']: continue
        completed.append(directory)
    history = results / 'wk-history'; history.mkdir(exist_ok=True)
    # Keep comparison tables for the latest runs too: another lane may move
    # their raw directories into a root-level archive before the next report.
    for directory in completed: preserve_metadata(directory, history)
    archived = [path for path in sorted(results.glob('wk-*.tar.gz'))
                if re.fullmatch(RUN_NAME + r'\.tar\.gz', path.name)
                and preserve_archived_metadata(path, history)]
    # A completed compressed table alone is not the required committed data
    # record. Publish the analysis and extract before any payload deletion.
    if publisher(results, [*completed, *archived]) is False:
        return []  # Deferred publication never permits raw retirement.
    removed = []
    for directory in completed:
        # Only completed WK artifacts. Active compilation and KVM recovery
        # still need their own objects and are never selected here.
        for name in ('load-objects', 'units', 'objects'):
            path = directory / name
            if path.exists(): shutil.rmtree(path); removed.append(str(path))
        for path in directory.glob('interrupted-load-preparation-*/load-objects'):
            shutil.rmtree(path); removed.append(str(path))
    for path in archived:
        path.unlink(); removed.append(str(path))
    # The current controller still consumes its compressed compiler snapshot
    # and audit at the queued single-pass/kernel transition boundary.
    controller = sys.modules.get('__main__')
    current = getattr(getattr(controller, 'CACHE', None), 'run', None)
    for directory in completed:
        boundary = current is not None and directory.resolve() == Path(current).resolve()
        boundary_inputs = set(METADATA) | {'compiler', 'STATUS.md.gz', 'cache-metrics.json.gz',
            'assembly-inputs.json.gz', 'assembly-report.json.gz',
            'static-bindings.json.gz', 'field-bindings.json.gz'}
        if boundary:
            # Queued stock/L1 comparisons additionally consume own-body and
            # stopping diagnostics, but never the large dependency arrays.
            from kernel_comparison import VERDICT_FIELDS
            table = directory/'per-function.jsonl.gz'
            table.write_bytes(comparison_table(table.read_bytes(), ('function', *VERDICT_FIELDS)))
        # Only legacy verdict-key migration reads an origin raw file: the
        # compressed QEMU serial command containing the actual CPU/RAM limits.
        if boundary and (directory/'auxiliary-functions.jsonl.gz').is_file():
            table = directory/'auxiliary-functions.jsonl.gz'
            table.write_bytes(comparison_table(table.read_bytes()))
        keep = set(boundary_inputs) if boundary else set()
        if directory in completed[-2:]:
            keep.update({'admitted-sources.zip', 'admitted-sources-summary.json.gz'})
        removed.extend(retire_published_payload(directory, keep))
    return removed

def retained_loads(source, indices):
    """Read selected real guest records beside their named load objects."""
    wanted = set(indices)
    result = {}
    for path in sorted([*Path(source).glob('kvm/*.tar.gz'),
                        *Path(source).glob('batches/*/kvm/*.tar.gz')]):
        for index, payload in load_records(path):
            if index in wanted:
                result[index] = (path, payload)
    return result
