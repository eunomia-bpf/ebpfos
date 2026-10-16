"""Join actual emitted call dependencies without dropping source obligations."""
import csv
import gzip
import hashlib
import io
import json
from pathlib import Path
import tempfile

from retention import RawDirectory


def join(inventory, calls, native_calls=None):
    native_calls = native_calls or {}
    return [dict(row, callees=','.join(sorted(
        set(filter(None, row['callees'].split(','))) | calls.get(int(row['id']), set()))),
        native_callees=','.join(sorted(set(filter(None, row.get('native_callees', '').split(','))) |
            (native_calls.get(int(row['id']), set()) & calls.get(int(row['id']), set())))))
        for row in inventory]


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
        # The frozen call reader also records hardware event-entry obligations.
        # Those do not necessarily stop BPF_PROG_LOAD. Keep this conservative:
        # a source exception dependency may block closure after body admission.
        # A .ksyms import may instead bind to a registered native prototype.
        if b'.ebpfos.exceptions\0' in obj or b'.ksyms\0' in obj:
            continue
        row.update(verification='dependency_not_compiled', own_body_verdict='not_checked',
                   dependency_status='dependency not compiled', verifier_class='uncompiled_callee',
                   verifier_message='', stock_verifier_attempted=False,
                   emitted_uncompiled_callees=missing)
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
        joined = join(original, calls, native_calls)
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
