"""Content-addressed experiment outputs, never a runtime/verifier code cache."""
from collections import Counter, OrderedDict
import fcntl
import gzip
import hashlib
import io
import json
import os
from pathlib import Path
import struct
import tarfile
import threading
import time
import uuid
from zipfile import ZipFile, ZIP_STORED, ZIP_DEFLATED


def content(data):
    return hashlib.sha256(data).hexdigest()


def key(recipe):
    return content(json.dumps(recipe, sort_keys=True, separators=(',', ':')).encode())


def verdict_key(obj, image, btf, loader, protocol):
    # The entire ELF includes every loaded callee's instructions, BTF
    # prototype and storage initializer, not merely the entry's instructions.
    return key(dict(object=content(obj), image=image, btf=btf, loader=loader,
                    protocol=protocol))


def read_verdict(cache, obj, image, btf, loader, protocol):
    """Migrate an old receipt only after reading its actual guest settings."""
    identity = verdict_key(obj, image, btf, loader, protocol)
    saved = cache.read_packed_record(identity)
    if saved is not None:
        return identity, saved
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
        # Generated blobs may use host scratch to spare the shared volume.
        # A container replacement can remove that backing; records remain
        # useful only when their referenced outputs are still available.
        for category in ('blobs', 'records'):
            backing = self.root/category
            if backing.is_symlink() and not backing.exists():
                backing.unlink()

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
            identity = content(path.read_bytes())
            with self.lock:
                identity = self.files.setdefault(stamp, identity)
        return identity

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
        # A partially migrated record backing can have a missing scratch
        # shard. Reads miss; a new measured record must still be writable.
        if target.parent.is_symlink() and not target.parent.exists():
            target.parent.unlink(missing_ok=True)
        target.parent.mkdir(parents=True, exist_ok=True)
        temporary = target.with_name(target.name+'.'+uuid.uuid4().hex+'.tmp')
        try:
            write(temporary)
            os.replace(temporary, target)
        finally:
            temporary.unlink(missing_ok=True)

    def blob(self, data):
        identity = content(data)
        path = self.path('blobs', identity, '.gz')
        if not path.exists() or identity in self.invalid_blobs:
            self.atomic(path, lambda p: p.write_bytes(gzip.compress(data, compresslevel=1, mtime=0)))
        with self.lock:
            self.blobs.add(identity)
            self.invalid_blobs.discard(identity)
        return identity

    def read_blob(self, identity):
        return self._read_blob(identity)[0]

    def read_packed_blob(self, identity):
        # Terminal restores publish gzip payloads too. Validate the original
        # generated blob exactly as before, then retain its compressed bytes
        # instead of spending another compression pass on unchanged bodies.
        return self._read_blob(identity)[1]

    def _read_blob(self, identity):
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
        path = self.path('records', identity, '.zip')
        if not path.exists(): return None
        data = path.read_bytes() if packed else None
        with ZipFile(io.BytesIO(data) if packed else path) as archive:
            result = json.loads(archive.read('record.json'))
            payload = {name: archive.read(name) for name in archive.namelist() if name != 'record.json'}
        references = [*result.get('outputs', {}).values(), *result.get('units', {}).values()]
        if any(not self.path('blobs', value, '.gz').exists() for value in references):
            return None
        with self.lock: self.used.add(identity)
        return result, payload, data

    def put(self, identity, record, payload=None):
        def write(path):
            with ZipFile(path, 'w', compression=ZIP_STORED) as archive:
                archive.writestr('record.json', json.dumps(record, sort_keys=True),compress_type=ZIP_DEFLATED)
                for name, data in (payload or {}).items():
                    archive.writestr(name,data,compress_type=ZIP_STORED if name.endswith('.gz') else ZIP_DEFLATED)
        self.atomic(self.path('records', identity, '.zip'), write)
        with self.lock: self.used.add(identity)

    def count(self, name, hit):
        with self.lock: self.counts[name+('_reused' if hit else '_executed')] += 1

    def command(self, recipe, argv, log, outputs, invoke, env=None, timeout=180, input_bytes=None, validate=None, defer_outputs=False):
        identity = key(recipe)
        saved = self.read(identity)
        name = recipe['kind']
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
                Path(log).parent.mkdir(parents=True, exist_ok=True)
                Path(log).write_bytes(payload['log.gz'])
                self.count(name, True)
                return record['rc'], gzip.decompress(payload['log.gz']).decode(errors='replace').split('\n', 1)[1]
        self.count(name, False)
        self.discard_deferred(outputs.values())
        rc, text = invoke(argv, log, env, timeout, input_bytes)
        # Resource failures are not deterministic compiler results.
        if rc not in {-9, 124} and (validate is None or validate()):
            record = dict(rc=rc, outputs={}, origin=str(self.run), recipe=recipe)
            if not rc:
                record['outputs'] = {label:self.blob(Path(path).read_bytes()) for label,path in outputs.items()}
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
        with self.lock:
            self.decoded.clear()
            self.decoded_bytes = 0

    def prune(self):
        # A live compiler or benchmark holds a shared lease. Never collect
        # outputs while another run is still constructing its manifest.
        with (self.root/'lease').open('a') as lease:
            try: fcntl.flock(lease, fcntl.LOCK_EX | fcntl.LOCK_NB)
            except BlockingIOError: return
            manifests = sorted((self.root/'manifests').glob('*.json.gz'))
            entries = [(p,json.loads(gzip.decompress(p.read_bytes()))) for p in manifests]
            entries.sort(key=lambda item:item[1].get('observed_unix',item[0].stat().st_mtime))
            completed = [p for p,data in entries if data['complete']][-2:]
            keep = [data for p,data in entries if p in completed or not data['complete']]
            for category, field, suffix in [('records','records','.zip'),('blobs','blobs','.gz')]:
                live = {identity for data in keep for identity in data[field]}
                for p in (self.root/category).glob('*/*'+suffix):
                    if p.name.removesuffix(suffix) not in live: p.unlink()
            for p,data in entries:
                if data['complete'] and p not in completed: p.unlink()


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
