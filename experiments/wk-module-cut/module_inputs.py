"""Retain full module coverage and final typed inputs, without admission credit."""
from collections import Counter
import csv
import gzip
import hashlib
import json
from pathlib import Path
from zipfile import ZIP_STORED, ZipFile


def capture(raw, rows, members):
    raw = Path(raw)
    members = set(members)
    by_name = {row['function']: row for row in rows}
    if len(by_name) != len(rows) or not members <= by_name.keys():
        raise ValueError('required module originals absent or duplicated in measured rows')
    target = raw / 'module-sources.zip'
    saved = []
    # Same-run final typed inputs only. Never borrow a different run's body or
    # use an earlier/pre-lowering input for a failed/missing final product.
    for name in ['module-sources.zip', 'admitted-sources.zip', 'regression-typed-inputs.zip']:
        path = raw / name
        if path.is_file():
            archive = ZipFile(path)
            saved.append((archive, {r['function']: r for r in json.loads(archive.read('manifest.json'))}))
    records = []
    temporary = target.with_suffix('.tmp')
    try:
        with ZipFile(temporary, 'w', compression=ZIP_STORED) as archive:
            for name in sorted(members):
                row = by_name[name]
                index = int(row['id'])
                member = f'units/{index}.bc.gz'
                compiled = bool(row['compiled']) and not row.get('native_entry')
                record = dict(function=name, id=index, member=member,
                    compiled=compiled, own_body_admitted=compiled and bool(row.get('admitted')),
                    closure_complete=compiled and bool(row.get('closure_complete')),
                    status='missing' if compiled else 'not_compiled',
                    ir_sha256='', compressed_bytes=0,
                    cause=(row.get('normalized_cause') or row.get('compiler_cause')
                           or row.get('own_body_verdict') or 'unmeasured').rstrip())
                if compiled:
                    source = raw / member
                    data = source.read_bytes() if source.is_file() else None
                    if data is None:
                        for prior_archive, prior_rows in saved:
                            prior = prior_rows.get(name, {})
                            if prior.get('status') == 'retained' and prior.get('member') == member:
                                data = prior_archive.read(member)
                                break
                    if data is not None:
                        body = gzip.decompress(data)
                        record.update(status='retained', ir_sha256=hashlib.sha256(body).hexdigest(),
                                      compressed_bytes=len(data))
                        archive.writestr(member, data)
                records.append(record)
            archive.writestr('manifest.json', json.dumps(records, sort_keys=True))
        temporary.replace(target)
    finally:
        for archive, _ in saved:
            archive.close()
        temporary.unlink(missing_ok=True)
    states = Counter(row['status'] for row in records)
    summary = dict(required=len(members), compiled=sum(r['compiled'] for r in records),
        own_body_admitted=sum(r['own_body_admitted'] for r in records),
        closure_complete=sum(r['closure_complete'] for r in records),
        retained=states['retained'], missing_compiled_inputs=states['missing'],
        not_compiled=states['not_compiled'], complete_input_set=states['retained'] == len(members),
        archive_bytes=target.stat().st_size, whole_module_link_attempted=False,
        whole_module_verification_attempted=False, compiler_calls=0, kvm_calls=0,
        new_real_entries=0)
    (raw / 'module-sources-summary.json.gz').write_bytes(
        gzip.compress(json.dumps(summary, sort_keys=True).encode(), mtime=0))
    (raw / 'module-sources-reader.py.gz').write_bytes(
        gzip.compress(Path(__file__).read_bytes(), mtime=0))
    return records, summary


def publish(raw, output, member_file, module='kernel/sched', measured_rows=None):
    """Publish the complete required set before generated units can retire."""
    from module_readiness import table_parts
    raw, output = Path(raw), Path(output)
    with Path(member_file).open() as stream:
        members = {row['function'] for row in csv.DictReader(stream) if row['module'] == module}
    if measured_rows is None:
        with gzip.open(raw / 'per-function.jsonl.gz', 'rt') as stream:
            rows = [json.loads(line) for line in stream]
    else:
        rows = [dict(row) for row in measured_rows]
    causes = {}
    for part in output.glob('functions-*.csv') if measured_rows is None else []:
        with part.open() as stream:
            causes.update({r['function']: r['cause'] for r in csv.DictReader(stream)})
    for row in rows:
        if row['function'] in causes:
            row['normalized_cause'] = causes[row['function']]
    records, summary = capture(raw, rows, members)
    table_parts(output, 'whole-module-sources', records)
    with (output / 'whole-module-input-counts.csv').open('w') as stream:
        writer = csv.writer(stream, lineterminator='\n')
        writer.writerow(['metric', 'value'])
        writer.writerows(summary.items())
    ranked = Counter(row['cause'] for row in records if row['status'] == 'not_compiled')
    with (output / 'whole-module-uncompiled-classes.csv').open('w') as stream:
        writer = csv.writer(stream, lineterminator='\n')
        writer.writerow(['cause', 'functions'])
        writer.writerows(sorted(ranked.items(), key=lambda item: (-item[1], item[0])))
    (output / 'whole-module-inputs.md').write_text(
        f'# Complete {module} link-input handoff\n\n'
        f'**{summary["required"]} required originals; {summary["compiled"]} compiled; '
        f'{summary["retained"]} actual final typed inputs retained; '
        f'{summary["missing_compiled_inputs"]} compiled inputs missing; '
        f'{summary["not_compiled"]} bodies not compiled.** '
        '[Counts](whole-module-input-counts.csv), [every required original](whole-module-sources-01.csv), '
        '[cause-only uncompiled ranking](whole-module-uncompiled-classes.csv).\n\n'
        'Every original remains in the coverage inventory, including tracing/init wrappers. The archive includes compiled '
        'bodies whose isolated own-body check failed; these are compiler inputs, not new admissions. '
        'Missing/uncompiled bodies receive no placeholder, native substitution, source from another run '
        'or silent subset selection. Every available unit retains its real compiled helper definitions. '
        'The complete inventory records remaining coverage; available verified functions can link independently.\n\n'
        f'Raw `{raw.relative_to(Path(__file__).resolve().parents[2])}/module-sources.zip` '
        'and `module-sources-summary.json.gz` retain the actual compressed inputs and calculation. '
        'Same-run admitted/failed source archives can recover already-retired exact inputs; remaining '
        'absence stays explicit. Capture adds zero compiler/KVM calls or real entries. Source fields '
        'and full authority tables stay with the run. Canonical IR/BTF/images are not copied.\n\n'
        'At each switch point, link all newly verified functions independently and bind native or '
        'compiled callers directly. Entries awaiting verification keep their native versions; never '
        'wait for the whole module. Switched-in code runs as ordinary linked native code with no eBPF '
        'program runtime on the call path. The complete source inventory supports coverage and future '
        'arrivals; it grants no admission, activation or per-call cost credit. RT supplies actual '
        'linked-entry and cost measurements.\n')
    paths = sorted(output.glob('whole-module-*.csv')) + [output / 'whole-module-inputs.md']
    analysis = output / 'analysis.md'
    marker = '[Complete required module link inputs](whole-module-inputs.md)'
    if analysis.is_file():
        text = analysis.read_text()
        if marker not in text:
            analysis.write_text(text + '\n' + marker + ': all originals remain required; '
                'compiled input retention adds no whole-module verification or activation credit.\n')
        paths.append(analysis)
    return paths
