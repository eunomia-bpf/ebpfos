"""Content-addressed experiment outputs, never a runtime/verifier code cache."""
from collections import Counter, OrderedDict
from contextlib import contextmanager
import ctypes
import fcntl
import gzip
import hashlib
import io
import json
import os
import shutil
from pathlib import Path
import struct
import tarfile
import threading
import time
import uuid
from zipfile import ZipFile, ZIP_STORED, ZIP_DEFLATED

MAX_CACHE_BYTES = 40_000_000_000  # GC target for collect(); writes are never refused
# Cancellation, forced termination and timeout are not compiler decisions.
TRANSIENT_EXITS = frozenset({-2, -9, -15, 124})


def transient_failure(rc, diagnostic=''):
    """Resource exhaustion is not a deterministic compiler outcome."""
    return rc in TRANSIENT_EXITS or bool(rc and 'No space left on device' in diagnostic)


@contextmanager
def gc_guard(root, exclusive=False):
    with (Path(root)/'gc.lock').open('a') as stream:
        fcntl.flock(stream, fcntl.LOCK_EX if exclusive else fcntl.LOCK_SH)
        yield


def cache_files(root, category, suffix):
    directory = Path(root)/category
    if not directory.exists(): return
    for shard in os.scandir(directory):
        if not shard.is_dir(): continue
        for entry in os.scandir(shard.path):
            if entry.name.endswith(suffix) and entry.is_file():
                yield Path(entry.path)


def linked_blobs(root, trees):
    backing = (Path(root)/'blobs').resolve()
    protected = set(); links = 0
    for tree in trees:
        if not Path(tree).exists(): continue
        pending = [Path(tree)]
        while pending:
            folder = pending.pop()
            try:
                with os.scandir(folder) as entries:
                    for entry in entries:
                        if entry.is_symlink():
                            target = Path(entry.path).resolve()
                            if target.parent.parent == backing and target.name.endswith('.gz'):
                                protected.add(target.stem); links += 1
                        elif entry.is_dir(follow_symlinks=False): pending.append(Path(entry.path))
            except FileNotFoundError: continue  # Concurrently retired private build.
    return protected, links


class ActivePins:
    """Read append-only journals whose owners still hold their shared lock."""
    def __init__(self, root, protected=None):
        self.root = Path(root); self.positions = {}
        self.protected = protected if protected is not None else set()

    def refresh(self):
        for path in (self.root/'active').glob('*.pins'):
            try: stream = path.open('rb')
            except FileNotFoundError: continue
            with stream:
                try: fcntl.flock(stream, fcntl.LOCK_EX | fcntl.LOCK_NB)
                except BlockingIOError:
                    stream.seek(self.positions.get(path, 0))
                    data = stream.read()
                    # Each pin is one append; never consume an incomplete line.
                    complete = data.rfind(b'\n')+1
                    self.positions[path] = stream.tell()-len(data)+complete
                    self.protected.update(data[:complete].decode().splitlines())
        return self.protected


class RecordActivity:
    """Protect legacy readers/writers which predate active-use journals."""
    def __init__(self, root, protected):
        self.root = Path(root); self.protected = protected; self.seen = {}
        self.libc = ctypes.CDLL(None, use_errno=True)
        self.fd = self.libc.inotify_init1(os.O_NONBLOCK | os.O_CLOEXEC)
        if self.fd < 0: raise OSError(ctypes.get_errno(), 'cache record activity watch')
        self.watches = {}
        self.watch(self.root/'records')
        for shard in (self.root/'records').iterdir():
            if shard.is_dir(): self.watch(shard)

    def watch(self, path):
        wd = self.libc.inotify_add_watch(self.fd, os.fsencode(path), 0x1 | 0x80 | 0x100)
        if wd < 0: raise OSError(ctypes.get_errno(), 'cache record watch: '+str(path))
        self.watches[wd] = path

    def retain(self, path):
        try:
            stamp = path.stat().st_mtime_ns
            if self.seen.get(path) == stamp: return
            with ZipFile(path) as archive: record = json.loads(archive.read('record.json'))
        except FileNotFoundError: return
        self.seen[path] = stamp
        self.protected.update(record.get('outputs', {}).values())
        self.protected.update(record.get('units', {}).values())

    def refresh(self):
        while True:
            try: data = os.read(self.fd, 1 << 20)
            except BlockingIOError: break
            if not data: break
            offset = 0
            while offset < len(data):
                wd, mask, _, length = struct.unpack_from('iIII', data, offset)
                name = os.fsdecode(data[offset+16:offset+16+length].split(b'\0', 1)[0])
                offset += 16+length
                if mask & 0x4000:
                    raise RuntimeError('cache activity queue overflow; collection stopped before further deletion')
                if wd not in self.watches or not name: continue
                path = self.watches[wd]/name
                if mask & 0x40000000:
                    if mask & (0x80 | 0x100) and path.is_dir():
                        self.watch(path)
                        # Creation can finish before the new shard's watch is
                        # installed. Retain its already-published receipts too.
                        for record in path.glob('*.zip'): self.retain(record)
                elif name.endswith('.zip'): self.retain(path)

    def close(self): os.close(self.fd)


def below_collection_target(root,maximum):
    """Avoid scanning every historical result when collection can free nothing."""
    from .scratch_space import allocated
    used=allocated(Path(root).resolve())
    target=maximum-min(10_000_000_000,maximum//20)
    if used<=target:
        return dict(max_bytes=maximum,before_allocated_bytes=used,after_allocated_bytes=used,
                    bounded=True,target_bytes=target,collection_skipped_below_target=True)
    return None


def collect(root, *, trees=(), max_bytes=MAX_CACHE_BYTES, legacy_runs=()):
    """Bound rebuildable outputs while preserving linked and active inputs.

    Records remain readable: their existing reference check converts collected
    outputs to ordinary misses. No guest, compiler or verifier is interrupted.
    """
    root = Path(root); root.mkdir(parents=True, exist_ok=True)
    # Never recreate the lost node-scratch backing through a dangling link.
    for category in ('blobs', 'records'):
        path = root/category
        if path.is_symlink() and not path.exists():path.unlink()
    with (root/'collection.lock').open('a') as collector:
        fcntl.flock(collector, fcntl.LOCK_EX)
        started = time.time()
        backing = (root/'blobs').resolve()
        backing.mkdir(parents=True, exist_ok=True)
        disk = os.statvfs(backing)
        free_before = disk.f_bavail*disk.f_frsize
        protected, links = linked_blobs(root, trees)
        # Journal appends update this same protection set. Re-merging the
        # cumulative set for every candidate costs work proportional to all
        # earlier claims while holding the writer lock needed by producers.
        pins = ActivePins(root, protected); pins.refresh()
        # The already-running frozen controller cannot acquire new journal
        # methods. Its joined manifest covers compilation; newer receipts cover
        # preparation, including deduplicated outputs with older blob mtimes.
        legacy_cutoffs = []
        for run in legacy_runs:
            manifest = root/'manifests'/(Path(run).name+'.json.gz')
            if not manifest.exists(): continue
            record = json.loads(gzip.decompress(manifest.read_bytes()))
            if record['complete']: continue
            protected.update(record['blobs'])
            from datetime import datetime, timezone
            stamp = Path(run).name.removeprefix('wk-')
            legacy_cutoffs.append(datetime.strptime(stamp, '%Y%m%dT%H%M%SZ').replace(tzinfo=timezone.utc).timestamp())
        activity = RecordActivity(root, protected) if legacy_cutoffs else None
        candidates = []; blob_bytes = record_bytes = 0; blob_count = record_count = 0
        try:
            for index, path in enumerate(cache_files(root, 'records', '.zip')):
                try: stat = path.stat()
                except FileNotFoundError: continue
                record_bytes += stat.st_blocks*512; record_count += 1
                if activity and stat.st_mtime >= min(legacy_cutoffs): activity.retain(path)
                if activity and index % 128 == 0: activity.refresh()
            for path in cache_files(root, 'blobs', '.gz'):
                try: stat = path.stat()
                except FileNotFoundError: continue
                allocation = stat.st_blocks*512
                blob_bytes += allocation; blob_count += 1
                candidates.append((max(stat.st_atime_ns, stat.st_mtime_ns), path, allocation, stat.st_ino))
            before = blob_bytes+record_bytes
            remaining = before; removed = released = 0
            protected_bytes = sum(size for _, path, size, _ in candidates if path.stem in protected)
            # Access time orders old legacy blobs; new readers touch it on first
            # use and their journal pin is the actual retention obligation.
            candidates.sort(key=lambda item: item[0])
            target_bytes = max_bytes-min(10_000_000_000, max_bytes//20)
            for _, path, size, inode in candidates:
                if remaining <= target_bytes: break
                if path.stem in protected: continue
                with gc_guard(root, exclusive=True):
                    pins.refresh()
                    if activity: activity.refresh()
                    if path.stem in protected: continue
                    try: current = path.stat()
                    except FileNotFoundError: continue
                    # Never select a replacement or a concurrently produced blob.
                    if current.st_ino != inode or current.st_mtime >= started: continue
                    path.unlink(); removed += 1; released += size; remaining -= size
            disk = os.statvfs(backing)
            return dict(max_bytes=max_bytes, before_allocated_bytes=before,
                after_allocated_bytes=remaining, blob_bytes_before=blob_bytes,
                record_bytes=record_bytes, blobs_before=blob_count, records=record_count,
                removed_blobs=removed, released_allocated_bytes=released,
                symlink_count=links, protected_blobs=len(protected),
                protected_bytes_at_inventory=protected_bytes,
                root_free_bytes_before=free_before, root_free_bytes_after=disk.f_bavail*disk.f_frsize,
                bounded=remaining <= max_bytes, target_bytes=target_bytes,
                elapsed_seconds=time.time()-started)
        finally:
            if activity: activity.close()


from tools.eval.whole_image.publication import digest as content


def key(recipe):
    return content(json.dumps(recipe, sort_keys=True, separators=(',', ':')).encode())


def verdict_key(obj, image, btf, loader, protocol):
    # The entire ELF includes every loaded callee's instructions, BTF
    # prototype and storage initializer, not merely the entry's instructions.
    return key(dict(object=content(obj), image=image, btf=btf, loader=loader,
                    protocol=protocol))


def read_verdict(cache, obj, image, btf, loader, protocol, previous_protocol=None):
    """Migrate an old receipt only after reading its actual guest settings."""
    identity = verdict_key(obj, image, btf, loader, protocol)
    saved = cache.read_packed_record(identity)
    if saved is not None:
        return identity, saved
    if previous_protocol is not None and previous_protocol != protocol:
        # The old full-table key proves every authority row was identical.
        _, old = read_verdict(cache, obj, image, btf, loader, previous_protocol)
        if old is not None:
            record, payload, _ = old
            cache.put(identity, record, payload)
            cache.count('verdict_authority_scope_migration', True)
            return identity, cache.read_packed_record(identity)
    if not {'guest_cpus', 'guest_memory_mb'} <= protocol.keys():
        return identity, None
    legacy = {name:value for name, value in protocol.items()
              if name not in {'guest_cpus', 'guest_memory_mb'}}
    old = cache.read_packed_record(verdict_key(obj, image, btf, loader, legacy))
    if old is None:
        return identity, None
    record, payload, _ = old
    try:
        origin = record['origin']
        serial = Path(origin['run'])/'kvm'/(origin['archive'].removesuffix('.tar.gz')+'.serial.gz')
        # The first compressed line is the real QEMU command; do not decode
        # the potentially large archive stream merely to inspect two options.
        with gzip.open(serial, 'rt') as stream:
            argv = json.loads(stream.readline())['argv']
        actual = {name:int(argv[argv.index(option)+1]) for name, option in
                  [('guest_cpus','-smp'), ('guest_memory_mb','-m')]}
        if any(actual[name] != protocol[name] for name in actual):
            return identity, None
    except (OSError, EOFError, ValueError, KeyError, IndexError, TypeError, AttributeError):
        return identity, None
    cache.put(identity, record, payload)
    cache.count('verdict_guest_protocol_migration', True)
    return identity, cache.read_packed_record(identity)


class InvalidBlob(ValueError):
    pass


class Cache:
    def __init__(self, root, run):
        self.root, self.run = Path(root), Path(run)
        self.root.mkdir(parents=True, exist_ok=True)
        self.lock = threading.RLock()
        self.files = {}
        self.deferred = {}
        self.decoded = OrderedDict()
        self.decoded_bytes = 0
        self.decoded_limit = 32 * 1024 * 1024
        self.used, self.blobs = set(), set()
        self.invalid_blobs = set()
        self.counts = Counter()
        self.started = time.monotonic()
        self.lease = (self.root/'lease').open('a')
        fcntl.flock(self.lease, fcntl.LOCK_SH)
        active = self.root/'active'; active.mkdir(exist_ok=True)
        self.pin_path = active/(str(os.getpid())+'-'+uuid.uuid4().hex+'.pins')
        self.pin_stream = self.pin_path.open('ab', buffering=0)
        fcntl.flock(self.pin_stream, fcntl.LOCK_SH)
        self.pinned = set()
        # Generated blobs may use host scratch to spare the shared volume.
        # A container replacement can remove that backing; records remain
        # useful only when their referenced outputs are still available.
        for category in ('blobs', 'records'):
            backing = self.root/category
            if backing.is_symlink() and not backing.exists():
                backing.unlink()
        self.writes_disabled = os.environ.get('EBPFOS_WK_CACHE_POLICY') == 'read-only'
        self.command_outputs = os.environ.get('EBPFOS_WK_CACHE_POLICY', 'full') != 'terminal'
        self.retained_commands = set()

        # A producer may finish an output after the command that wrote it, for
        # example by dropping sections no consumer needs. The transformed bytes
        # are what a hit restores, so one file keeps one identity per run.
        self.output_transforms = {}

    def file(self, path):
        path = Path(path)
        with self.lock:
            deferred = self.deferred.get(str(path))
        if deferred is not None and not path.exists():
            return deferred[0]
        if deferred is not None:
            self.discard_deferred([path])
        stat = path.stat()
        stamp = (str(path), stat.st_mtime_ns, stat.st_size)
        with self.lock:
            identity = self.files.get(stamp)
        if identity is None:
            # Independent unit reads must not serialize every worker behind
            # the cache's metadata lock. A concurrent first read of the same
            # immutable input may hash it twice; publication still shares it.
            identity = self.file_content(path)
            with self.lock:
                identity = self.files.setdefault(stamp, identity)
        return identity

    def file_content(self, path):
        with Path(path).open('rb') as stream:
            return hashlib.file_digest(stream, 'sha256').hexdigest()

    def defer(self, path, identity, data, mode=None):
        """Retain an already validated offline output until a producer needs it."""
        path = Path(path)
        if path.exists():
            self.discard_deferred([path])
            path.write_bytes(data)
            if mode is not None: path.chmod(mode)
            return
        with self.lock:
            self.deferred[str(path)] = (identity, data, mode)

    def materialize(self, path):
        path = Path(path)
        with self.lock:
            deferred = self.deferred.pop(str(path), None)
        if deferred is not None and not path.exists():
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(deferred[1])
            if deferred[2] is not None: path.chmod(deferred[2])

    def discard_deferred(self, paths):
        with self.lock:
            for path in paths:
                self.deferred.pop(str(path), None)

    def path(self, category, identity, suffix):
        return self.root/category/identity[:2]/(identity+suffix)

    def atomic(self, target, write):
        cached = Path(target).absolute().is_relative_to(self.root.absolute())
        if cached and self.writes_disabled:
            return False
        # A partially migrated record backing can have a missing scratch
        # shard. Reads miss; a new measured record must still be writable.
        if target.parent.is_symlink() and not target.parent.exists():
            target.parent.unlink(missing_ok=True)
        target.parent.mkdir(parents=True, exist_ok=True)
        temporary = target.with_name(target.name+'.'+uuid.uuid4().hex+'.tmp')
        try:
            write(temporary)
            os.replace(temporary, target)
            return True
        finally:
            temporary.unlink(missing_ok=True)

    def blob(self, data):
        identity = content(data)
        self.pin([identity])
        path = self.path('blobs', identity, '.gz')
        if not path.exists() or identity in self.invalid_blobs:
            self.atomic(path, lambda p: p.write_bytes(gzip.compress(data, compresslevel=1, mtime=0)))
        with self.lock:
            self.blobs.add(identity)
            self.invalid_blobs.discard(identity)
        return identity

    def store_output(self, path):
        return self.blob(Path(path).read_bytes())

    def blob_file(self, path):
        """Publish an existing output without retaining its bytes in Python."""
        import hashlib
        path = Path(path)
        with path.open('rb') as stream:
            identity = hashlib.file_digest(stream, 'sha256').hexdigest()
        self.pin([identity])
        target = self.path('blobs', identity, '.gz')
        if not target.exists() or identity in self.invalid_blobs:
            def write(temporary):
                with path.open('rb') as source, temporary.open('wb') as raw:
                    with gzip.GzipFile(filename='', mode='wb', fileobj=raw,
                                       compresslevel=1, mtime=0) as stream:
                        shutil.copyfileobj(source, stream)
            self.atomic(target, write)
        with self.lock:
            self.blobs.add(identity)
            self.invalid_blobs.discard(identity)
        return identity

    def pin(self, identities, guarded=False):
        def append():
            with self.lock:
                added = set(identities)-self.pinned
                if added:
                    self.pin_stream.write(('\n'.join(sorted(added))+'\n').encode())
                    self.pinned.update(added)
                    for identity in added:
                        path = self.path('blobs', identity, '.gz')
                        try:
                            stat = path.stat()
                            os.utime(path, ns=(time.time_ns(), stat.st_mtime_ns))
                        except FileNotFoundError: pass
        if guarded: append()
        else:
            with gc_guard(self.root): append()

    def read_blob(self, identity):
        return self._read_blob(identity)[0]

    def read_packed_blob(self, identity):
        # Terminal restores publish gzip payloads too. Validate the original
        # generated blob exactly as before, then retain its compressed bytes
        # instead of spending another compression pass on unchanged bodies.
        return self._read_blob(identity)[1]

    def _read_blob(self, identity):
        self.pin([identity])
        path = self.path('blobs', identity, '.gz')
        stat = path.stat()
        stamp = (stat.st_ino, stat.st_mtime_ns, stat.st_ctime_ns, stat.st_size)
        with self.lock:
            saved = self.decoded.get(identity)
            if saved is not None and saved[0] == stamp:
                self.decoded.move_to_end(identity)
                self.blobs.add(identity)
                self.counts['blob_decode_reused'] += 1
                return saved[1], saved[2]
            if saved is not None:
                self.decoded_bytes -= len(saved[1]) + len(saved[2])
                del self.decoded[identity]
            self.counts['blob_decode_executed'] += 1
        compressed = path.read_bytes()
        try:
            data = gzip.decompress(compressed)
            reason = 'content mismatch' if content(data) != identity else None
        except (gzip.BadGzipFile, EOFError):
            reason = 'invalid gzip'
        if reason is not None:
            # Preserve the observed bad output, then recompute its producer.
            # Never substitute empty input or turn this into a compiler error.
            folder = self.run/'invalid-cache-outputs'/identity
            self.atomic(folder/'bytes.gz',lambda p:p.write_bytes(gzip.compress(compressed,mtime=0)))
            detail=dict(identity=identity,reason=reason,compressed_bytes=len(compressed),
                        compressed_sha256=content(compressed))
            self.atomic(folder/'observation.json.gz',lambda p:p.write_bytes(gzip.compress(json.dumps(detail).encode(),mtime=0)))
            with self.lock: self.invalid_blobs.add(identity)
            raise InvalidBlob('cache blob '+reason+': '+identity)
        # Both forms were checked above. Keep a bounded set of actual offline
        # outputs, including their original compressed bytes. A changed file
        # stamp must be read and checked again; missing files still fall back.
        size = len(data) + len(compressed)
        with self.lock:
            self.blobs.add(identity)
            previous = self.decoded.pop(identity, None)
            if previous is not None:
                self.decoded_bytes -= len(previous[1]) + len(previous[2])
            if size <= self.decoded_limit:
                while self.decoded and self.decoded_bytes + size > self.decoded_limit:
                    _, removed = self.decoded.popitem(last=False)
                    self.decoded_bytes -= len(removed[1]) + len(removed[2])
                self.decoded[identity] = (stamp, data, compressed)
                self.decoded_bytes += size
        return data, compressed

    def read(self, identity):
        saved = self._read_record(identity, False)
        return saved[:2] if saved else None

    def read_packed_record(self, identity):
        return self._read_record(identity, True)

    def _read_record(self, identity, packed):
        with gc_guard(self.root):
            path = self.path('records', identity, '.zip')
            try:
                data = path.read_bytes() if packed else None
                with ZipFile(io.BytesIO(data) if packed else path) as archive:
                    result = json.loads(archive.read('record.json'))
                    payload = {name: archive.read(name) for name in archive.namelist() if name != 'record.json'}
            except FileNotFoundError: return None
            references = [*result.get('outputs', {}).values(), *result.get('units', {}).values()]
            self.pin(references, guarded=True)
            if any(not self.path('blobs', value, '.gz').exists() for value in references):
                return None
        with self.lock: self.used.add(identity)
        return result, payload, data

    def put(self, identity, record, payload=None):
        self.pin([*record.get('outputs', {}).values(), *record.get('units', {}).values()])
        def write(path):
            with ZipFile(path, 'w', compression=ZIP_STORED) as archive:
                archive.writestr('record.json', json.dumps(record, sort_keys=True),compress_type=ZIP_DEFLATED)
                for name, data in (payload or {}).items():
                    archive.writestr(name,data,compress_type=ZIP_STORED if name.endswith('.gz') else ZIP_DEFLATED)
        saved = self.atomic(self.path('records', identity, '.zip'), write)
        if saved:
            with self.lock: self.used.add(identity)
        return saved

    def count(self, name, hit):
        with self.lock: self.counts[name+('_reused' if hit else '_executed')] += 1

    def command(self, recipe, argv, log, outputs, invoke, env=None, timeout=180, input_bytes=None, validate=None, defer_outputs=False):
        identity = key(recipe)
        name = recipe['kind']
        keep_outputs = self.command_outputs or name in self.retained_commands
        saved = self.read(identity) if keep_outputs or not outputs else None
        if saved is not None and transient_failure(saved[0].get('rc'), gzip.decompress(saved[1]['log.gz']).decode(errors='replace')):
            saved = None  # Older producers may have retained an interrupted command.
        if saved:
            record, payload = saved
            try:
                for label, path in outputs.items():
                    if label in record['outputs']:
                        data = self.read_blob(record['outputs'][label])
                        mode = record.get('output_modes',{}).get(label)
                        # Earlier Clang build records retained bytes only.
                        if mode is None and name.startswith('build/'): mode = 0o755
                        if defer_outputs:
                            self.defer(path, record['outputs'][label], data, mode)
                        else:
                            Path(path).parent.mkdir(parents=True, exist_ok=True)
                            Path(path).write_bytes(data)
                            if mode is not None: Path(path).chmod(mode)
            except (InvalidBlob,FileNotFoundError):
                with self.lock: self.counts['invalid_cached_output'] += 1
            else:
                diagnostic = gzip.decompress(payload['log.gz'])
                packed_log = payload['log.gz']
                try:
                    json.loads(diagnostic.split(b'\n', 1)[0])['rc']
                except (ValueError, KeyError, TypeError):
                    # Historical command logs can be unframed. The saved
                    # command result owns its exit code; preserve the original
                    # bytes as the diagnostic, rather than parsing them as JSON.
                    diagnostic = (json.dumps(dict(rc=record['rc'],
                        cached_origin=record.get('origin')))+'\n').encode()+diagnostic
                    packed_log = gzip.compress(diagnostic)
                Path(log).parent.mkdir(parents=True, exist_ok=True)
                Path(log).write_bytes(packed_log)
                self.count(name, True)
                return record['rc'], diagnostic.decode(errors='replace').split('\n', 1)[1]
        self.count(name, False)
        self.discard_deferred(outputs.values())
        rc, text = invoke(argv, log, env, timeout, input_bytes)
        transform = self.output_transforms.get(name)
        if transform is not None and not rc:
            for path in outputs.values(): transform(Path(path))
        if not keep_outputs and outputs and not rc:
            return rc, text
        # Resource failures are not deterministic compiler results.
        if not transient_failure(rc, text) and (validate is None or validate()):
            record = dict(rc=rc, outputs={}, origin=str(self.run), recipe=recipe)
            if not rc:
                record['outputs'] = {label:self.store_output(path) for label,path in outputs.items()}
                record['output_modes'] = {label:Path(path).stat().st_mode & 0o777 for label,path in outputs.items()}
            self.put(identity, record, {'log.gz':Path(log).read_bytes()})
        return rc, text

    def save_verdict(self, identity, contents, origin):
        measured = json.loads(contents['json'])
        # Keep allocation/transport failures transient. The actual loader's
        # reported saturated log is a repeatable measurement limit:
        # preserve its raw observations, including any named successes, with
        # the incomplete-log label. It supplies no missing body verdict.
        if (measured['rc'] and measured.get('errno') in {4, 11, 12}) or b'Killed' in contents['libbpf']: return
        record = dict(kind='verdict', origin=origin)
        if measured['rc'] and measured.get('errno') == 28:
            capacity=measured.get('verifier_log_capacity',8 * 1024 * 1024)
            used=len(contents['verifier'])
            if (measured.get('stage') != 'load' or used != capacity-1
                    or measured.get('verifier_log_bytes',used) != used
                    or not measured.get('verifier_log_full',True)):
                return
            # A changed loader (including log capacity) changes the key.
            record['measurement_limit'] = 'verifier log capacity (ENOSPC)'
        self.put(identity, record, contents)

    def restore_accounting(self, metrics):
        # Historical work is bookkeeping, not a promise to read every old
        # intermediate again. Actual record/blob reads acquire fresh pins;
        # already materialized run/build links are protected by the collector.
        self.counts.update(metrics['operations'])
        self.used.update(metrics['records'])
        self.blobs.update(metrics['blobs'])
        self.started -= metrics['elapsed_seconds'] + max(0, time.time()-metrics['observed_unix'])

    def release_completed_phase(self):
        """Call only after all producers join and their inputs are materialized."""
        with gc_guard(self.root), self.lock:
            old_stream, old_path = self.pin_stream, self.pin_path
            self.pin_path = self.root/'active'/(str(os.getpid())+'-'+uuid.uuid4().hex+'.pins')
            self.pin_stream = self.pin_path.open('ab', buffering=0)
            fcntl.flock(self.pin_stream, fcntl.LOCK_SH)
            self.pinned.clear()
            old_stream.close()
            old_path.unlink(missing_ok=True)

    def snapshot(self, complete=False):
        with self.lock:
            data = dict(elapsed_seconds=time.monotonic()-self.started,
                        observed_unix=time.time(),
                        operations=dict(self.counts), complete=complete,
                        records=sorted(self.used), blobs=sorted(self.blobs), run=str(self.run))
        self.run.mkdir(parents=True, exist_ok=True)
        (self.run/'cache-metrics.json.gz').write_bytes(gzip.compress(json.dumps(data).encode(), mtime=0))
        path = self.root/'manifests'/(self.run.name+'.json.gz')
        self.atomic(path, lambda p:p.write_bytes(gzip.compress(json.dumps(data).encode(), mtime=0)))
        return data

    def close(self, complete=False):
        if self.lease.closed: return
        self.snapshot(complete)
        self.lease.close()
        self.pin_stream.close()
        self.pin_path.unlink(missing_ok=True)
        with self.lock:
            self.decoded.clear()
            self.decoded_bytes = 0

    def prune(self, max_bytes=MAX_CACHE_BYTES):
        below=below_collection_target(self.root,max_bytes)
        if below is not None:return below
        workspace = self.root.parent.parent if self.root.parent.name == 'results' else self.root.parent
        return collect(self.root, trees=[workspace/'results', workspace/'.build'], max_bytes=max_bytes)


def write_records(path, records):
    """Materialize unchanged cached raw logs for the existing named-body audit."""
    path.parent.mkdir(parents=True, exist_ok=True)
    with tarfile.open(path, 'w:gz', compresslevel=1) as archive:
        for index, saved in records.items():
            for kind, raw in saved.items():
                member = tarfile.TarInfo(f'{index}.{kind}'); member.size = len(raw)
                archive.addfile(member, io.BytesIO(raw))


def write_packed_records(path, records):
    """Reuse validated ZIP deflate streams in the ordinary gzip-tar archive."""
    path.parent.mkdir(parents=True, exist_ok=True)
    size = 0
    with path.open('wb') as stream:
        for index, packed in records.items():
            with ZipFile(io.BytesIO(packed)) as archive:
                for info in archive.infolist():
                    if info.filename == 'record.json': continue
                    member = tarfile.TarInfo(f'{index}.{info.filename}')
                    member.size = info.file_size
                    header = member.tobuf()
                    stream.write(gzip.compress(header, compresslevel=1, mtime=0))
                    if info.compress_type == ZIP_DEFLATED:
                        # ZIP and gzip both contain raw deflate. read_packed_record
                        # already decoded every member and checked its ZIP CRC.
                        name, extra = struct.unpack_from('<HH', packed, info.header_offset + 26)
                        start = info.header_offset + 30 + name + extra
                        stream.write(b'\x1f\x8b\x08\x00\x00\x00\x00\x00\x00\xff')
                        stream.write(packed[start:start + info.compress_size])
                        stream.write(struct.pack('<II', info.CRC, info.file_size & 0xffffffff))
                    else:
                        stream.write(gzip.compress(archive.read(info), compresslevel=1, mtime=0))
                    padding = -info.file_size % tarfile.BLOCKSIZE
                    if padding:
                        stream.write(gzip.compress(bytes(padding), compresslevel=1, mtime=0))
                    size += len(header) + info.file_size + padding
        ending = 2 * tarfile.BLOCKSIZE
        ending += -(size + ending) % tarfile.RECORDSIZE
        stream.write(gzip.compress(bytes(ending), compresslevel=1, mtime=0))


def main():
    import argparse
    parser = argparse.ArgumentParser(description='Bound WK offline cache; never stop a live batch.')
    parser.add_argument('--cache-root', type=Path, required=True)
    parser.add_argument('--workspace', type=Path, required=True)
    parser.add_argument('--max-bytes', type=int, default=MAX_CACHE_BYTES)
    parser.add_argument('--legacy-run', type=Path, action='append', default=[])
    parser.add_argument('--report', type=Path, required=True)
    parser.add_argument('--watch', action='store_true')
    args = parser.parse_args()
    if args.max_bytes <= 0: parser.error('positive size bound required')
    # Keep the frozen controller's old unbounded collector from unlinking
    # symlink targets at its final boundary. New bounded collectors use gc.lock.
    with (args.cache_root/'lease').open('a') as lease:
        fcntl.flock(lease, fcntl.LOCK_SH)
        last = 0; completed = None; stamps = {}; finished = {}
        while True:
            manifests = list((args.cache_root/'manifests').glob('*.json.gz'))
            for path in manifests:
                stamp = path.stat().st_mtime_ns
                if stamps.get(path.name) != stamp:
                    record = json.loads(gzip.decompress(path.read_bytes()))
                    stamps[path.name] = stamp
                    if record['complete']: finished[path.name] = stamp
            current = dict(finished)
            if completed != current or time.time()-last >= 900:
                result = collect(args.cache_root,
                    trees=[args.workspace/'results', args.workspace/'.build'],
                    max_bytes=args.max_bytes, legacy_runs=args.legacy_run)
                args.report.parent.mkdir(parents=True, exist_ok=True)
                temporary = args.report.with_suffix('.tmp')
                temporary.write_bytes(gzip.compress(json.dumps(result, sort_keys=True).encode(), mtime=0))
                temporary.replace(args.report)
                print(json.dumps(result, sort_keys=True), flush=True)
                completed = current; last = time.time()
                if not args.watch:
                    if not result['bounded']: raise SystemExit('protected cache inputs exceed size bound')
                    return
            time.sleep(30)


if __name__ == '__main__':
    main()
