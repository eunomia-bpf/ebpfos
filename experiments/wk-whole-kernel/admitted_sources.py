"""Keep admitted typed IR as compressed runtime inputs, separate from build units."""
import argparse
import gzip
import hashlib
import json
from pathlib import Path
from zipfile import ZIP_STORED, ZipFile


def capture(raw, rows):
    raw = Path(raw)
    target = raw / 'admitted-sources.zip'
    selected = sorted((r for r in rows if r.get('admitted')
        and r.get('own_body_verdict') == 'admitted' and not r.get('native_entry')),
        key=lambda r: r['function'])
    saved = ZipFile(target) if target.exists() else None
    old = {r['function']: r for r in json.loads(saved.read('manifest.json'))} if saved else {}
    records = []
    temporary = target.with_suffix('.tmp')
    try:
        with ZipFile(temporary, 'w', compression=ZIP_STORED) as archive:
            for row in selected:
                index = int(row['id'])
                member = f'units/{index}.bc.gz'
                unit = raw / member
                prior = old.get(row['function'], {})
                data = unit.read_bytes() if unit.is_file() else (
                    saved.read(member) if saved and prior.get('id') == index
                    and prior.get('status') == 'retained' else None)
                run_name = raw.parent.name+'/'+raw.name if raw.name in {'sched','vfs'} else raw.name
                record = dict(function=row['function'], id=index, compiled_run=run_name,
                    member=member, status='missing', ir_sha256='', compressed_bytes=0)
                if data is not None:
                    # Read the actual source bytes; broken cache links never
                    # become replacement bodies or synthetic source artifacts.
                    source = gzip.decompress(data)
                    record.update(status='retained', ir_sha256=hashlib.sha256(source).hexdigest(),
                                  compressed_bytes=len(data))
                    archive.writestr(member, data)
                records.append(record)
            archive.writestr('manifest.json', json.dumps(records, sort_keys=True))
        temporary.replace(target)
    finally:
        if saved:
            saved.close()
        temporary.unlink(missing_ok=True)
    summary = dict(selected=len(records), retained=sum(r['status']=='retained' for r in records),
        missing=sum(r['status']=='missing' for r in records), archive_bytes=target.stat().st_size,
        compiler_calls=0, kvm_calls=0)
    (raw/'admitted-sources-summary.json.gz').write_bytes(
        gzip.compress(json.dumps(summary, sort_keys=True).encode(), mtime=0))
    return records, summary


def extract(raw, destination):
    """Materialize RT's existing --units/--unit-manifest input format."""
    raw, destination = Path(raw), Path(destination)
    destination.mkdir(parents=True, exist_ok=True)
    with ZipFile(raw/'admitted-sources.zip') as archive:
        records = json.loads(archive.read('manifest.json'))
        available = []
        for row in records:
            if row['status'] != 'retained':
                continue
            data = gzip.decompress(archive.read(row['member']))
            if hashlib.sha256(data).hexdigest() != row['ir_sha256']:
                raise ValueError('archived runtime source differs: '+row['function'])
            (destination/(str(row['id'])+'.bc')).write_bytes(data)
            available.append(row)
    (destination/'artifact-manifest.json.gz').write_bytes(
        gzip.compress(json.dumps(available, sort_keys=True).encode(), mtime=0))
    return available


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('raw', type=Path)
    parser.add_argument('--extract', type=Path)
    args = parser.parse_args()
    if args.extract:
        print('extracted', len(extract(args.raw, args.extract)), 'admitted source units')
    else:
        with gzip.open(args.raw/'per-function.jsonl.gz', 'rt') as stream:
            rows = [json.loads(line) for line in stream]
        print(capture(args.raw, rows)[1])
