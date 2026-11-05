"""Supplement source write declarations with checked terminal-source footprints."""
import csv
import gzip
import hashlib
import io
import json
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
from tools.common import thread_map


HEADER = ['function', 'btf_id', 'offset', 'size']


def declarations(data):
    return {tuple(row[name] for name in HEADER)
            for row in csv.DictReader(io.StringIO(data.decode()), delimiter='\t')}


def publish_counts(raw, output, filename='terminal-authority-counts.csv'):
    path = Path(raw)/'terminal-field-authority.json.gz'
    if not path.is_file():
        return None
    summary = json.loads(gzip.decompress(path.read_bytes()))['summary']
    destination = Path(output)/filename
    with destination.open('w') as stream:
        writer = csv.writer(stream, lineterminator='\n')
        writer.writerow(['metric', 'value'])
        writer.writerows(sorted(summary.items()))
    return destination


def supplement(runner, build, raw, rows, jobs=1):
    """Use the existing C++ field tool; grant no rows from another unit's names.

    Prepared-source declarations remain necessary for effects lost during
    lowering. Final units also expose operations introduced by that lowering,
    including the observed atomic_long_t write in calc_global_load_tick.
    """
    build, raw = Path(build), Path(raw)
    target = raw/'field-authority.tsv.gz'
    prepared = raw/'prepared-field-authority.tsv.gz'
    if not prepared.is_file():
        prepared.write_bytes(target.read_bytes())
    original_data = gzip.decompress(prepared.read_bytes())
    original = declarations(original_data)
    work = build/'terminal-authority'
    work.mkdir(exist_ok=True)
    logs = raw/'terminal-authority'
    logs.mkdir(exist_ok=True)
    selected = sorted((row for row in rows if row['compiled'] and not row.get('native_entry')),
                      key=lambda row: int(row['id']))
    btf = runner.image_btf()

    def analyze(row):
        index, name = int(row['id']), row['function']
        folder = work/str(index)
        folder.mkdir(exist_ok=True)
        source = folder/'terminal.bc'
        data = gzip.decompress((raw/'units'/f'{index}.bc.gz').read_bytes())
        source.write_bytes(data)
        fields, scalar, sites = (folder/n for n in ['fields.tsv', 'scalar.tsv', 'sites.tsv'])
        try:
            rc, text = runner.cached_command('unit/terminal-field-authority', [
                build/'field-tool', '--input', source, '--btf', btf,
                '--table', scalar, '--report', sites, '--load-table', fields],
                logs/f'{index}.gz', {'unit': source, 'btf': btf},
                {'fields': fields, 'scalar': scalar, 'sites': sites}, timeout=600)
            if rc:
                raise RuntimeError('terminal write authority: '+text[-2000:])
            emitted = declarations(fields.read_bytes())
            # Unit-local generated helpers may have equal spellings across
            # independently compiled roots. Their names are relocated later;
            # do not combine their permissions under that shared spelling.
            own = {item for item in emitted if item[0] == name}
            additions = own-original
            return own, dict(id=index, function=name,
                terminal_ir_sha256=hashlib.sha256(data).hexdigest(),
                own_rows=len(own), added_rows=len(additions),
                other_function_rows_omitted=len(emitted-own))
        finally:
            for path in [source, fields, scalar, sites]:
                path.unlink(missing_ok=True)
            folder.rmdir()

    merged = set(original)
    records = []
    with thread_map(analyze, selected, jobs=max(1, jobs)) as mapped_results:
        for own, record in mapped_results:
            merged.update(own)
            records.append(record)
    # Per-object verdict protocols hash row bytes in order. Preserve every
    # original byte and append only new rows so unrelated objects keep keys.
    stream = io.StringIO()
    writer = csv.writer(stream, delimiter='\t', lineterminator='\n')
    writer.writerows(sorted(merged-original))
    extra = stream.getvalue().encode()
    final = original_data + (b'\n' if extra and not original_data.endswith(b'\n') else b'') + extra
    target.write_bytes(gzip.compress(final, mtime=0))
    summary = dict(units_analyzed=len(records),
        units_adding_rows=sum(row['added_rows'] > 0 for row in records),
        prepared_rows=len(original), final_rows=len(merged),
        added_rows=len(merged-original),
        other_function_rows_omitted=sum(row['other_function_rows_omitted'] for row in records),
        compiler_body_calls=0, kvm_calls=0)
    (raw/'terminal-field-authority.json.gz').write_bytes(gzip.compress(
        json.dumps(dict(summary=summary, units=records), sort_keys=True).encode(), mtime=0))
    work.rmdir()
    return summary
