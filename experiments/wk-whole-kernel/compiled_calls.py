"""Join actual emitted call dependencies without dropping source obligations."""
import csv
import gzip
import io
from pathlib import Path
import tempfile

from retention import RawDirectory


def join(inventory, calls):
    return [dict(row, callees=','.join(sorted(
        set(filter(None, row['callees'].split(','))) | calls.get(int(row['id']), set()))))
        for row in inventory]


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
        calls = {}
        with table.open() as stream:
            for row in csv.DictReader(stream, delimiter='\t'):
                index = int(row['id'])
                if index in calls or index not in expected:
                    raise RuntimeError(f'unexpected compiled call row {index}')
                calls[index] = set(filter(None, row['callees'].split(',')))
        if set(calls) != expected:
            raise RuntimeError('incomplete compiled call dependencies')
        # Publish only a complete successful table; resume reads the same graph.
        source = run/'source-functions.tsv.gz'
        if not source.is_file():
            source.write_bytes((run/'functions.tsv.gz').read_bytes())
        with gzip.open(source, 'rt') as stream:
            original = list(csv.DictReader(stream, delimiter='\t'))
        joined = join(original, calls)
        output = io.StringIO()
        writer = csv.DictWriter(output, fieldnames=list(original[0]), delimiter='\t',
                                lineterminator='\n')
        writer.writeheader()
        writer.writerows(joined)
        runner.packed(run/'compiled-calls.tsv.gz', table.read_bytes())
        runner.packed(run/'functions.tsv.gz', output.getvalue().encode())
        by_id = {int(row['id']): row for row in joined}
        return [by_id[int(row['id'])] for row in inventory]
