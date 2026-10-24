"""Join actual emitted call dependencies without dropping source obligations."""
import csv
import gzip
import hashlib
import io
import json
import struct
from pathlib import Path
import tempfile

from retention import RawDirectory


def unresolved_direct_calls(obj):
    """Read executable BPF call relocations, excluding event-entry metadata."""
    if obj[:6] != b'\x7fELF\x02\x01':
        raise ValueError('expected little-endian ELF64 BPF object')
    header = struct.unpack_from('<16sHHIQQQIHHHHHH', obj)
    if header[1:3] != (1, 247) or header[11] != 64:
        raise ValueError('expected relocatable BPF section table')
    sections = [struct.unpack_from('<IIQQQQIIQQ', obj, header[6]+i*64)
                for i in range(header[12])]
    targets = set()
    for rel in sections:
        if rel[1] not in (4, 9):  # SHT_RELA / SHT_REL
            continue
        code, symbols = sections[rel[7]], sections[rel[6]]
        if not code[2] & 4:  # SHF_EXECINSTR
            continue
        strings = sections[symbols[6]]
        if rel[9] not in (16, 24) or symbols[9] != 24:
            raise ValueError('invalid BPF relocation/symbol entry size')
        for at in range(rel[4], rel[4]+rel[5], rel[9]):
            offset, info = struct.unpack_from('<QQ', obj, at)
            if info & 0xffffffff != 10:  # R_BPF_64_32
                continue
            if offset+8 > code[5] or obj[code[4]+offset] != 0x85:
                raise ValueError('call relocation does not name a BPF call')
            name, _, _, defined, _, _ = struct.unpack_from(
                '<IBBHQQ', obj, symbols[4]+(info >> 32)*24)
            if defined:
                continue
            start = strings[4]+name
            targets.add(obj[start:obj.index(b'\0', start)].decode())
    return targets


def join(inventory, calls, native_calls=None, *, allow_native=True):
    native_calls = native_calls or {}
    return [dict(row, callees=','.join(sorted(
        set(filter(None, row['callees'].split(','))) | calls.get(int(row['id']), set()))),
        native_callees=','.join(sorted(set(filter(None, row.get('native_callees', '').split(','))) |
            (native_calls.get(int(row['id']), set()) & calls.get(int(row['id']), set())))) if allow_native else '')
        for row in inventory]


def apply_missing_call_refusal(row, missing):
    row.update(verification='dependency_not_compiled', own_body_verdict='not_checked',
               dependency_status='dependency not compiled', verifier_class='uncompiled_callee',
               verifier_message='', stock_verifier_attempted=False,
               emitted_uncompiled_callees=missing)


def refuse_missing_calls(inventory, rows, calls, object_bytes):
    """An unresolved emitted eBPF call needs a real body before a load can work."""
    by_name = {row['function']: row for row in rows.values()}
    graph = {row['function']: row for row in inventory}
    refused = []
    for index, row in rows.items():
        if not row['compiled'] or row['verification'] != 'pending':
            continue
        native = set(filter(None, graph[row['function']].get('native_callees', '').split(',')))
        missing = sorted(name for name in calls.get(index, ())
                         if name not in native and name in by_name
                         and not by_name[name]['compiled'] and not by_name[name].get('native_entry'))
        if not missing:
            continue
        obj = object_bytes(index)
        # Event-entry metadata alone does not stop BPF_PROG_LOAD, but the same
        # object may also contain a genuine unresolved source call. Native
        # edges were already excluded by the per-caller native contract above.
        if b'.ebpfos.exceptions\0' in obj or b'.ksyms\0' in obj:
            direct = unresolved_direct_calls(obj)
            missing = [name for name in missing if name in direct]
            if not missing:
                continue
        apply_missing_call_refusal(row, missing)
        refused.append(dict(id=index, function=row['function'], callees=missing,
                            object_sha256=hashlib.sha256(obj).hexdigest()))
    return refused


def retain(runner, build, run, inventory, rows):
    tool = build/'compiled-calls'
    # A frozen compiler must keep its captured interface and recipe.
    if not tool.is_file():
        return inventory
    expected = {int(index) for index, row in rows.items() if row['compiled']}
    with tempfile.TemporaryDirectory(prefix='compiled-calls-', dir=build) as scratch, \
         RawDirectory(run/'objects') as objects:
        scratch = Path(scratch)
        manifest = scratch/'objects.tsv'
        table = scratch/'calls.tsv'
        inputs = {'manifest': manifest}
        with manifest.open('w') as stream:
            for index in sorted(expected):
                obj = run/'objects'/f'{index}.o.gz'
                staged = scratch/f'{index}.o.gz'
                if not obj.is_file():
                    data = objects.read(obj.name)
                    if data is None:
                        raise RuntimeError(f'missing compiled object {index}')
                    staged.write_bytes(data)
                else:
                    staged.symlink_to(obj.resolve())
                inputs[f'object/{index}'] = staged
                stream.write(f'{index}\t{staged.name}\n')
        rc, diagnostic = runner.cached_command('image/compiled-calls',
            [tool, manifest, table], run/'compiled-calls.gz', inputs,
            {'calls': table}, timeout=600)
        if rc:
            raise RuntimeError('compiled call dependencies: '+diagnostic[-2000:])
        calls, native_calls = {}, {}
        with table.open() as stream:
            for row in csv.DictReader(stream, delimiter='\t'):
                index = int(row['id'])
                if index in calls or index not in expected:
                    raise RuntimeError(f'unexpected compiled call row {index}')
                calls[index] = set(filter(None, row['callees'].split(',')))
                native_calls[index] = set(filter(None, row.get('native_callees', '').split(',')))
        if set(calls) != expected:
            raise RuntimeError('incomplete compiled call dependencies')
        # Publish only a complete successful table; resume reads the same graph.
        source = run/'source-functions.tsv.gz'
        if not source.is_file():
            source.write_bytes((run/'functions.tsv.gz').read_bytes())
        with gzip.open(source, 'rt') as stream:
            original = list(csv.DictReader(stream, delimiter='\t'))
        # ELF extern FUNC spelling is not an authorization to substitute a
        # native body. The compiled-callee census must retain these edges as
        # eBPF obligations, even when a declaration appears in .ksyms.
        joined = join(original, calls, native_calls, allow_native=bool(
            getattr(runner, 'NATIVE_SET', None) or getattr(runner, 'NATIVE_UNITS', None)))
        refusals = refuse_missing_calls(joined, rows, calls,
            lambda index: gzip.decompress((run/'objects'/f'{index}.o.gz').read_bytes())
            if (run/'objects'/f'{index}.o.gz').is_file()
            else gzip.decompress(objects.read(f'{index}.o.gz')))
        runner.packed(run/'load-dependency-refusals.json.gz', json.dumps(dict(
            scope='host emitted-call dependency check; no verifier rejection',
            functions=len(refusals), rows=refusals), sort_keys=True).encode())
        runner.packed(run/'load-dependency-screen.py.gz', Path(__file__).read_bytes())
        output = io.StringIO()
        writer = csv.DictWriter(output, fieldnames=list(original[0]), delimiter='\t',
                                lineterminator='\n')
        writer.writeheader()
        writer.writerows(joined)
        runner.packed(run/'compiled-calls.tsv.gz', table.read_bytes())
        runner.packed(run/'functions.tsv.gz', output.getvalue().encode())
        by_id = {int(row['id']): row for row in joined}
        return [by_id[int(row['id'])] for row in inventory]
