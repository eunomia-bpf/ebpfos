#!/usr/bin/env python3
"""Cache one source-effects CSV per IR/BTF image and shared analyzer build.

The CSV is an inventory with explicit unknown effects, not admission evidence.
Per-export compatibility still uses source_effects.cpp's control-flow report.
"""
import argparse
import collections
import contextlib
import csv
import fcntl
import hashlib
import inspect
import io
import json
import os
from pathlib import Path
import shutil
import subprocess
import tempfile

FORMAT = 1
MAX_CACHE_BYTES = 40_000_000_000
DEFAULT_CACHE_BYTES = 12_000_000_000
COLUMNS = ['kind', 'function', 'instruction', 'btf_id', 'type', 'field', 'offset', 'bytes',
           'minimum', 'maximum', 'value_kind', 'property', 'callee', 'operation',
           'source', 'read_promotion', 'detail']


def digest(path):
    result = hashlib.sha256()
    with Path(path).open('rb') as stream:
        for block in iter(lambda: stream.read(1 << 20), b''):
            result.update(block)
    return result.hexdigest()


def libraries(executables):
    found = set()
    for executable in executables:
        result = subprocess.run(['ldd', str(Path(executable).resolve())], capture_output=True, text=True)
        if result.returncode:
            raise ValueError('Cannot resolve analyzer shared libraries: ' + result.stderr)
        for line in result.stdout.splitlines():
            words = line.split()
            if '=>' in words:
                path = words[words.index('=>') + 1]
                if not path.startswith('/'):
                    raise ValueError('Missing analyzer library: ' + line)
                found.add(path)
            elif words and words[0].startswith('/'):
                found.add(words[0])
    return {path: digest(path) for path in sorted(found)}


def tsv(path):
    with Path(path).open() as stream:
        yield from csv.DictReader(stream, delimiter='\t')


def make_room(directory, limit, replacing=None, extra=0):
    """Called under budget.lock; remove oldest retained CSVs first."""
    if not 0 < limit <= MAX_CACHE_BYTES or extra > limit:
        raise ValueError('source-effects cache capacity exceeded; no compiler or verifier rejection')
    entries = [(path.stat(), path) for path in directory.glob('*.csv') if path != replacing]
    used = sum(stat.st_size for stat, _ in entries) + extra
    for stat, path in sorted(entries, key=lambda item: (item[0].st_mtime_ns, item[1].name)):
        if used <= limit:
            break
        path.unlink()
        used -= stat.st_size


def cached_image(target, limit):
    """Return an open snapshot; later cache eviction cannot invalidate it."""
    with (target.parent / 'budget.lock').open('a') as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        if not target.exists():
            make_room(target.parent, limit)
            return None
        size = target.stat().st_size
        if size > limit:
            make_room(target.parent, limit)
            raise ValueError('source-effects image exceeds cache capacity; no source analysis run')
        make_room(target.parent, limit, replacing=target, extra=size)
        os.utime(target, None)
        return target.open('rb')


def install_cache(source, target, limit):
    # Only publication holds the lock. Open the complete inode before
    # releasing it: another producer may immediately evict or replace its name.
    with (target.parent / 'budget.lock').open('a') as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        make_room(target.parent, limit, replacing=target, extra=source.stat().st_size)
        os.replace(source, target)
        os.utime(target, None)
        return target.open('rb')


def publish_image(snapshot, output):
    """Copy a stable snapshot outside the cache without holding its lock."""
    output.parent.mkdir(parents=True, exist_ok=True)
    temporary = None
    try:
        with tempfile.NamedTemporaryFile(dir=output.parent, prefix=output.name + '.', suffix='.tmp', delete=False) as stream:
            temporary = Path(stream.name)
            try:
                os.fchmod(stream.fileno(), os.fstat(snapshot.fileno()).st_mode & 0o777)
            except io.UnsupportedOperation:
                pass  # In-memory diagnostic readers have no file mode.
            snapshot.seek(0)
            shutil.copyfileobj(snapshot, stream)
        os.replace(temporary, output)
    finally:
        if temporary:
            temporary.unlink(missing_ok=True)


def assemble(stage, destination):
    with destination.open('w') as stream:
        writer = csv.DictWriter(stream, fieldnames=COLUMNS, lineterminator='\n')
        writer.writeheader()
        def emit(kind, row, source, **details):
            result = {k: v for k, v in row.items() if k in COLUMNS}
            result.update(kind=kind, source=source, read_promotion='0')
            result.update(details)
            writer.writerow(result)
        with (stage / 'protocols.csv').open() as source:
            for row in csv.DictReader(source):
                emit(row['kind'], row, row['source'])
        for row in tsv(stage / 'fields.hints.writers.tsv'):
            exact = row['exact_value'] == '1'
            assert not exact or row['maximum']
            emit('initializer' if row['instruction'] == 'initializer' else 'field_write', row, 'source_scalar_writer',
                 minimum=row['maximum'] if exact else ('0' if row['maximum'] else ''),
                 value_kind='exact_unsigned_word' if exact else 'unsigned_upper_bound' if row['maximum'] else 'unknown_new_word',
                 detail=row['evidence'] + '; final value only; intermediate/alias/phase obligations retained')
        for row in tsv(stage / 'fields.hints.writers.tsv.pointers.tsv'):
            emit('initializer' if row['instruction'] == 'initializer' else 'field_write', row, 'source_pointer_writer',
                 value_kind=row['value_obligation'],
                 detail='conditional=' + row['conditional'] + '; pointee/origin/lifetime/publication need proof')
        for row in tsv(stage / 'fields.hints.writers.tsv.reads.tsv'):
            emit('field_read', row, 'source_field_binding',
                 detail='unresolved_instance=' + row['unresolved_storage'] + '; no read capability or failed-PC attribution')
        for row in tsv(stage / 'fields.hints.writers.tsv.effects.tsv'):
            emit('memory_effect', row, 'source_memory_effect', operation=row['effect'],
                 detail='whole_field=' + row['whole_field'] + '; phase_obligation=' + row['phase_obligation'])
        for row in tsv(stage / 'fields.hints.writers.tsv.unknown.tsv'):
            emit('unknown', row, 'source_writer_obligation', operation=row['reason'],
                 detail='count_domain=' + row['count_domain'])
        for row in tsv(stage / 'fields.hints'):
            assert row['read_promotion'] == '0'
            emit('field_hint', row, 'linux_annotation_or_inference',
                 detail='writes=' + row['writes'] + '; unknown=' + row['unknown_writers'] +
                 '; writer_graph_closed=' + row['writer_graph_closed'] + '; ' + row['obligation'])


def summarize(image, output, frontier=None):
    counts, functions, protocols, hints, reads = collections.Counter(), set(), collections.Counter(), set(), []
    with image.open() if isinstance(image, Path) else contextlib.nullcontext(image) as stream:
        for row in csv.DictReader(stream):
            counts[row['kind']] += 1
            if row['kind'] == 'function':
                functions.add(row['function'])
            if row['kind'] in ('lock', 'rcu', 'refcount', 'lock_annotation'):
                protocols[(row['kind'], row['source'])] += 1
            if row['kind'] == 'field_hint':
                hints.add((row['btf_id'], row['offset']))
            if frontier and row['kind'] == 'field_read':
                reads.append((row['function'], (row['btf_id'], row['offset'])))
            assert row['read_promotion'] == '0'
    summary = [dict(kind='scope', item='source_functions', count=len(functions))]
    summary += [dict(kind='inventory', item=k, count=v) for k, v in sorted(counts.items())]
    summary += [dict(kind='protocol_observations', item=k + ':' + s, count=v) for (k, s), v in sorted(protocols.items())]
    if frontier:
        with Path(frontier).open() as stream:
            stops = {r['function']: r['stop_class'] for r in csv.DictReader(stream)}
        related = {name for name, key in reads if key in hints and name in stops}
        for category, count in sorted(collections.Counter(stops.values()).items()):
            summary.append(dict(kind='retained_stop_class', item=category, count=count,
                                associated_functions=sum(stops[n] == category for n in related),
                                verified_gain=0, linked_gain=0,
                                detail='source association only; no accepted hints or admission rerun'))
    summary.append(dict(kind='delivered', item='accepted_field_read_facts', count=0))
    output.parent.mkdir(parents=True, exist_ok=True)
    with output.open('w') as stream:
        writer = csv.DictWriter(stream, fieldnames=['kind', 'item', 'count', 'associated_functions',
                                                  'verified_gain', 'linked_gain', 'detail'], lineterminator='\n')
        writer.writeheader()
        writer.writerows(summary)
    return dict(functions=len(functions), rows=sum(counts.values()), unknown=counts['unknown'])


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ('input', 'btf', 'field-reader', 'protocol-reader', 'output'):
        parser.add_argument('--' + name, type=Path, required=True)
    parser.add_argument('--cache', type=Path,
                        default=Path(os.environ.get('EBPFOS_EFFECTS_CACHE', '/var/tmp/ebpfos-effects-cache')) / 'images')
    parser.add_argument('--summary', type=Path)
    parser.add_argument('--frontier', type=Path, help='retained verifier-stop CSV, for source associations only')
    parser.add_argument('--retain-work', type=Path, help='retain analyzer tables on a cache miss for migration checks')
    parser.add_argument('--cache-bytes', type=int, default=DEFAULT_CACHE_BYTES,
                        help='maximum retained CSV bytes, at most 40 GB; default 12 GB leaves work space')
    args = parser.parse_args()
    if not 0 < args.cache_bytes <= MAX_CACHE_BYTES:
        parser.error('--cache-bytes must be positive and at most 40000000000')
    for name in ('output', 'summary'):
        destination = getattr(args, name)
        if destination and destination.resolve().is_relative_to(args.cache.resolve()):
            parser.error('--' + name + ' must be outside the regenerable cache')
    # A content key catches the observed stale-header/tool problems without
    # trusting path names or file mtimes. The executable includes its headers.
    assembler = hashlib.sha256(inspect.getsource(assemble).encode()).hexdigest()
    key = hashlib.sha256(json.dumps(dict(format=FORMAT, assembler=assembler,
        input=digest(args.input), btf=digest(args.btf), field_reader=digest(args.field_reader),
        protocol_reader=digest(args.protocol_reader),
        libraries=libraries([args.field_reader, args.protocol_reader])), sort_keys=True).encode()).hexdigest()
    args.cache.mkdir(parents=True, exist_ok=True)
    cached = args.cache / (key + '.csv')
    snapshot = cached_image(cached, args.cache_bytes)
    hit = snapshot is not None
    if not hit:
        with tempfile.TemporaryDirectory(prefix=key + '-', dir=args.cache) as temporary:
            stage = Path(temporary)
            commands = [
                [str(args.protocol_reader.resolve()), '--input', str(args.input.resolve()),
                 '--inventory', '--output', str(stage / 'protocols.csv')],
                [str(args.field_reader.resolve()), '--input', str(args.input.resolve()), '--btf', str(args.btf.resolve()),
                 '--table', str(stage / 'fields.scalar'), '--report', str(stage / 'fields.sites'),
                 '--pointer-table', str(stage / 'fields.pointers'), '--nullability', str(stage / 'fields.nulls'),
                 '--field-hints', str(stage / 'fields.hints'), '--complete-image']]
            for command in commands:
                subprocess.run(command, check=True)
            assembled = stage / 'effects.csv'
            assemble(stage, assembled)
            if args.retain_work:
                args.retain_work.mkdir(parents=True, exist_ok=True)
                for path in stage.iterdir():
                    if path != assembled:
                        shutil.copyfile(path, args.retain_work / path.name)
            # Readers see a complete CSV; concurrent identical producers do
            # not expose a truncated cache file or need to wait on one another.
            snapshot = install_cache(assembled, cached, args.cache_bytes)
    with snapshot:
        publish_image(snapshot, args.output)
        snapshot.seek(0)
        counts = summarize(io.TextIOWrapper(snapshot, encoding='utf-8', newline=''), args.summary, args.frontier) if args.summary else {}
    print(json.dumps(dict(cache_hit=hit, image_csv=str(cached.resolve()), **counts)))


if __name__ == '__main__':
    main()
