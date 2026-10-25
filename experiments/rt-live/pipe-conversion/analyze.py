#!/usr/bin/env python3
"""Extract checked named receipts and all three scoped source-composition arms."""
import argparse
import csv
import gzip
import hashlib
import json
import tempfile
from pathlib import Path
import sys
sys.path.insert(0, str(Path(__file__).resolve().parents[3]))
from runtime.link.named_cohort import collect, write


def read(path):
    return json.loads(gzip.decompress(path.read_bytes()))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--raw', type=Path, required=True)
    parser.add_argument('--out', type=Path, required=True)
    args = parser.parse_args()
    raw, out = args.raw, args.out
    out.mkdir(parents=True, exist_ok=True)
    versions = {}
    summary = []
    for arm in ['before', 'after', 'retained']:
        rows = read(raw/arm/'verified.json.gz')
        versions[arm] = {row['function']: row for row in rows}
        result = read(raw/arm/'summary.json.gz')
        summary.append(dict(arm=arm, **{k: result[k] for k in ['selected', 'compiled', 'admitted']},
                            linked=result['runtime']['linked_here']))
        attempts = read(raw/arm/'source-providers/attempts.json.gz')
        write(out/(arm+'-joins.csv'), [dict(function=r['function'], stage=r['stage'],
            rc=r['rc'], providers=';'.join(r.get('providers', []))) for r in attempts])
    assert (raw/'before/compiled.json.gz').read_bytes() == (raw/'after/compiled.json.gz').read_bytes()
    assert [(r['compiled'], r['admitted'], r['linked']) for r in summary] == [(3, 3, 1), (3, 3, 1), (4, 4, 2)]
    write(out/'summary.csv', summary)
    comparison = []
    for name in sorted(versions['before']):
        row = dict(function=name)
        for arm, items in versions.items():
            item = items[name]
            row[arm+'_stage'] = item['stage']
            row[arm+'_admitted'] = item.get('verdict', {}).get('load_verification') == 'admitted'
            row[arm+'_source_imports'] = ';'.join(item.get('source_component_imports', []))
        comparison.append(row)
    assert all(r['retained_admitted'] for r in comparison if r['before_admitted'])
    assert [r['function'] for r in comparison if r['retained_admitted'] and not r['before_admitted']] == ['do_proc_uint_conv_pipe_maxsz']
    write(out/'comparison.csv', comparison)
    background = []
    for run, source in [('before-run', 'before'), ('after-run', 'after'),
                        ('retained-run', 'retained'), ('callback-checked-run', 'retained')]:
        with tempfile.TemporaryDirectory() as temporary:
            catalog = Path(temporary)/'catalog.json'
            catalog.write_text(json.dumps(read(raw/source/'prepared.json.gz')))
            collect(raw/run, catalog, out/run/'live')
        for arm in ['native', 'compiled']:
            rows = list(csv.DictReader(gzip.decompress((raw/run/arm/'background-checks.csv.gz').read_bytes()).decode().splitlines()))
            assert rows and all(r['correct'] == '1' for r in rows)
            background.append(dict(run=run, arm=arm, checks=len(rows), errors=0))
    write(out/'background.csv', background)
    run = raw/'callback-checked-run'
    expected = gzip.decompress((run/'native/workload-0.log.gz').read_bytes())
    assert len(expected.splitlines()) == 45 and expected.endswith(b'restored\n')
    checks = []
    for arm in ['native', 'compiled']:
        statuses = list(csv.DictReader(gzip.decompress((run/arm/'workload-status.csv.gz').read_bytes()).decode().splitlines()))
        for status in statuses:
            assert status['rc'] == '0'
            body = gzip.decompress((run/arm/('workload-'+status['phase']+'.log.gz')).read_bytes())
            assert body == expected
            checks.append(dict(arm=arm, phase=status['phase'], cases=44, failures=0,
                               bytes=len(body), sha256=hashlib.sha256(body).hexdigest()))
    assert len(checks) == 6
    write(out/'callback-checks.csv', checks)
    fields = Path(versions['retained']['do_proc_uint_conv_pipe_maxsz']['fields'])
    if fields.exists():
        rows = list(csv.DictReader(fields.open(), delimiter='\t'))
        write(out/'compiled-fields.csv', rows, ['function', 'btf_id', 'offset', 'size'])
    # Preserve the initial false assumption rather than classifying this as a
    # failing replacement. Both guests were still native in phase zero.
    failed = []
    for arm in ['native', 'compiled']:
        status = gzip.decompress((raw/'callback-run'/arm/'workload-status.csv.gz').read_bytes()).decode()
        assert status == 'phase,rc\n0,1\n'
        failed.append(dict(arm=arm, phase=0, rc=1, cause='fixture wrongly expected 4294967296 to refuse; original Linux truncates then rounds'))
    write(out/'retained-failures.csv', failed)
    print(json.dumps(dict(graph_admission_gain=1, scoped_link_gain=1,
                         callback_windows=len(checks), callback_cases=44*len(checks))))


if __name__ == '__main__':
    main()
