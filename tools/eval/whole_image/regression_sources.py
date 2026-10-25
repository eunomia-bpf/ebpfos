"""Retain actual typed inputs for regressions before generated-unit retirement."""
import csv
import gzip
import hashlib
import json
from pathlib import Path
from zipfile import ZIP_STORED, ZipFile


def capture(raw, previous, rows, prior_roots, regressed=()):
    raw, previous = Path(raw), Path(previous)
    current = {r['function']: r for r in rows}
    prior = {r['function']: r for r in prior_roots}
    lost = {n for n, r in prior.items() if r['admitted'] and not current[n]['admitted']}
    selected = sorted(lost | set(regressed))
    prior_archive = previous/'admitted-sources.zip'
    previous_sources = {}
    if prior_archive.is_file():
        with ZipFile(prior_archive) as archive:
            previous_sources = {r['function']: r for r in json.loads(archive.read('manifest.json'))}
    target = raw/'regression-typed-inputs.zip'
    saved = ZipFile(target) if target.is_file() else None
    old = {r['function']: r for r in json.loads(saved.read('manifest.json'))} if saved else {}
    temporary = target.with_suffix('.tmp')
    records = []
    try:
        with ZipFile(temporary, 'w', compression=ZIP_STORED) as archive:
            for name in selected:
                row = current[name]
                member = f"units/{int(row['id'])}.bc.gz"
                unit = raw/member
                prior_saved = old.get(name, {})
                data = unit.read_bytes() if unit.is_file() else (
                    saved.read(member) if saved and prior_saved.get('member') == member
                    and prior_saved.get('status') == 'retained' else None)
                source = previous_sources.get(name, {})
                record = dict(function=name,
                    triggers=';'.join(reason for reason, present in [
                        ('lost own-body admission', name in lost),
                        ('earlier first stop', name in regressed)] if present),
                    previous_own_admitted=bool(prior[name]['admitted']),
                    current_compiled=bool(row['compiled']),
                    current_own_admitted=bool(row['admitted']),
                    member=member, status='missing', ir_sha256='',
                    previous_retained_status=source.get('status', 'unavailable'),
                    previous_retained_admitted_ir_sha256=source.get('ir_sha256', ''))
                if data is not None:
                    record.update(status='retained', ir_sha256=hashlib.sha256(gzip.decompress(data)).hexdigest())
                    archive.writestr(member, data)
                records.append(record)
            archive.writestr('manifest.json', json.dumps(records, sort_keys=True))
        temporary.replace(target)
    finally:
        if saved:
            saved.close()
        temporary.unlink(missing_ok=True)
    summary = dict(selected=len(records), lost_own_admissions=len(lost),
        earlier_first_stops=len(set(regressed)), retained=sum(r['status']=='retained' for r in records),
        missing=sum(r['status']=='missing' for r in records), archive_bytes=target.stat().st_size,
        compiler_calls=0, kvm_calls=0, admission_credit=0)
    (raw/'regression-typed-inputs-summary.json.gz').write_bytes(
        gzip.compress(json.dumps(summary, sort_keys=True).encode(), mtime=0))
    return records, summary


FIELDS = ['function', 'triggers', 'previous_own_admitted', 'current_compiled',
          'current_own_admitted', 'member', 'status', 'ir_sha256',
          'previous_retained_status', 'previous_retained_admitted_ir_sha256']


def publish(raw, previous, output):
    """Add retention evidence before a scoped successor can retire its inputs."""
    raw, previous, output = Path(raw), Path(previous), Path(output)
    with gzip.open(raw/'per-function.jsonl.gz', 'rt') as stream:
        rows = [json.loads(line) for line in stream]
    prior = json.loads(gzip.decompress((previous/'result.json.gz').read_bytes()))['root_rows']
    stops = output/'first-stop-functions.csv'
    with stops.open() as stream:
        regressed = {r['function'] for r in csv.DictReader(stream) if r['movement']=='regressed'}
    records, summary = capture(raw, previous, rows, prior, regressed)
    manifest = output/'regression-typed-inputs.csv'
    counts = output/'regression-typed-input-counts.csv'
    for path, fields, values in [
        (manifest, FIELDS, records),
        (counts, ['metric', 'value'], [dict(metric=k, value=v) for k, v in summary.items()])]:
        with path.open('w') as stream:
            writer = csv.DictWriter(stream, fieldnames=fields, lineterminator='\n')
            writer.writeheader()
            writer.writerows(values)
        if path.stat().st_size > 1_000_000:
            raise ValueError('regression input extract exceeds 1 MB')
    analysis = output/'regression-typed-inputs.md'
    analysis.write_text(f'''# Scoped regression inputs before retirement

Retained **{summary['retained']}/{summary['selected']}** actual current typed inputs for {summary['lost_own_admissions']} lost own-body admissions and {summary['earlier_first_stops']} earlier first stops; {summary['missing']} inputs remain explicitly missing. [Manifest](regression-typed-inputs.csv), [counts](regression-typed-input-counts.csv). These diagnostic/non-admitted inputs add no admission, closure or execution credit.

The compressed ZIP and summary remain at `{raw}/regression-typed-inputs.zip` and `regression-typed-inputs-summary.json.gz`. Current bytes are SHA-read; their exact stage follows the frozen producer. Previous retained admitted-input hashes come from `{previous}/admitted-sources.zip`; no previous or pre-lowering bytes substitute for a missing current input. This host capture launches zero compiler or KVM calls and copies no canonical input. All new analysis/CSV bytes must be pushed before the queued successor retires generated units.
''')
    return [analysis, manifest, counts]
