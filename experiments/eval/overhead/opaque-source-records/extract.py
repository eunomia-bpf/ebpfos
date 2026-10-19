#!/usr/bin/env python3
"""Extract source-composition controls; these are not timing observations."""
import argparse
import csv
import gzip
import io
import json
from pathlib import Path


def extract(raw, controls, out):
    out.mkdir(parents=True, exist_ok=True)
    def read(path):
        return json.loads(gzip.decompress((raw/path).read_bytes()))
    def table(name, rows):
        assert rows
        with (out/name).open('w', newline='') as stream:
            writer = csv.DictWriter(stream, fieldnames=list(rows[0]), lineterminator="\n")
            writer.writeheader()
            writer.writerows(rows)
    data = json.loads(controls.read_text())
    assert len(data['controls']) == 18
    assert data['host_return_producer_and_memory_pairs'] == 8194
    table('host-controls.csv', data['controls'])
    outcomes = []
    for protocol in ['after', 'identity', 'vfsgid', 'atime']:
        summary = read(Path(protocol)/'summary.json.gz')
        compiled = read(Path(protocol)/'compiled.json.gz')
        verified = read(Path(protocol)/'verified.json.gz')
        by_name = {row['function']: row for row in verified}
        for row in compiled:
            verdict = by_name.get(row['function'], {}).get('verdict', {})
            outcomes.append(dict(protocol=protocol, function=row['function'],
                compiled=int(row.get('ready', False)),
                admitted=int(verdict.get('admitted', False)),
                stage=verdict.get('stage', row.get('stage', '')),
                reason=verdict.get('verifier_message', row.get('diagnostic', ''))))
        assert len(compiled) == summary['selected']
        assert sum(row.get('ready', False) for row in compiled) == summary['compiled']
        assert sum(row.get('verdict', {}).get('admitted', False)
                   for row in verified) == summary['admitted']
    table('source-outcomes.csv', outcomes)
    joins = []
    for protocol in ['after', 'identity']:
        for row in read(Path(protocol)/'source-providers/attempts.json.gz'):
            joins.append(dict(protocol=protocol, function=row['function'],
                providers=';'.join(row['providers']), stage=row['stage'], rc=row['rc']))
    for phase in ['before', 'after']:
        row = read(Path('atime-'+phase+'-join.json.gz'))
        joins.append(dict(protocol='atime-'+phase, function='atime_needs_update',
            providers='make_vfsuid;make_vfsgid', stage='source-imports', rc=row['rc']))
    table('source-joins.csv', joins)
    differential = []
    for protocol in ['differential', 'differential-v5', 'differential-v6', 'differential-v7']:
        for arm in ['native', 'compiled']:
            candidates = list((raw/protocol/arm).rglob('client.rc.gz'))
            assert len(candidates) == 1
            directory = candidates[0].parent
            rc = int(gzip.decompress(candidates[0].read_bytes()))
            record = gzip.decompress((directory/'fixture.csv.gz').read_bytes()).decode()
            rows = list(csv.DictReader(io.StringIO(record)))
            passed = rc == 0
            assert passed == bool(rows)
            row = rows[0] if rows else {}
            if passed:
                assert int(row['records']) == int(row['producer_calls']) == 1025
                assert int(row['result']) == 0
                if arm == 'compiled':
                    assert int(row['btf_id']) > 0
            for clock in ['clock-before', 'clock-after']:
                assert gzip.decompress((directory/(clock+'.gz')).read_bytes()).strip() == b'tsc'
            differential.append(dict(protocol=protocol, form=arm, client_rc=rc,
                executed_records=int(row.get('records', 0)),
                result=row.get('result', ''), producer_calls=row.get('producer_calls', ''),
                btf_id=row.get('btf_id', ''), raw_directory=str(directory)))
    assert differential[-1]['client_rc'] == 0
    table('differential.csv', differential)
    print('18 host controls, 32 source outcomes, 18 joins, 8 KVM arms replayed')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(__doc__)
    for name in ['raw', 'controls', 'out']:
        parser.add_argument('--'+name, type=Path, required=True)
    args = parser.parse_args()
    extract(args.raw, args.controls, args.out)
