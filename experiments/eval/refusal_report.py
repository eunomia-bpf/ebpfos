#!/usr/bin/env python3
"""Extract work done after a rejected replacement and before publication."""
import argparse
import json
from pathlib import Path
import subprocess
import sys

from budget_report import rows, text, write

HERE = Path(__file__).resolve().parent


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--raw', type=Path, required=True)
    a = p.parse_args()
    summary = json.loads(subprocess.check_output([sys.executable, str(HERE/'live_records_report.py'), '--raw', str(a.raw), '--prefix', 'refusal', '--after-refusal']))
    assert len({r['image_sha256'] for r in summary['outcomes']}) == 1
    survivors, calls, order, records = [], [], [], []
    for command in sorted(a.raw.rglob('*-command.json.gz')):
        arm = command.name.removesuffix('-command.json.gz'); root = command.parent/arm
        key = dict(group=str(command.parent.relative_to(a.raw)), arm=arm)
        s = json.loads(text(root/'summary.json.gz'))
        work = rows(root/'live-records-survivors.csv.gz')
        assert len(work) == 2
        changes = rows(root/'switch.csv.gz')
        es = rows(root/'live-records.csv.gz')
        for r in work:
            sequence = r['sequence']; version = r['active_version']
            assert r['entry_matched'] == '1' and version == r['reported_state']
            assert int(r['transactions_after'])-int(r['transactions_before']) == 16385
            assert int(r['snapshots_after'])-int(r['snapshots_before']) == 17
            begin, committed, end = (int(r[f]) for f in ['work_begin_ns', 'commit_end_ns', 'batch_end_ns'])
            assert begin < committed < end
            overlaps = [c for c in changes if c['operation'] in ['1', '4'] and int(c['begin_ns']) < end and int(c['end_ns']) >= begin]
            assert not overlaps, overlaps
            next_begin = ''
            if s['native']:
                assert r['attempted'] == version == r['admission_rc'] == r['admission_begin_ns'] == r['admission_end_ns'] == '0'
            else:
                assert r['attempted'] == '1' and int(r['admission_rc']) == -13
                assert int(r['admission_begin_ns']) < int(r['admission_end_ns']) <= begin
                assert "invalid mem access 'scalar'" in text(root/('live-records-faulty-'+sequence+'.verifier.gz'))
                publication = next(c for c in changes if c['step'] == 'live-record-switch-'+sequence)
                next_begin = int(publication['begin_ns']); assert end < next_begin
                assert publication['from'] == version and publication['to'] != version
                assert not [c for c in changes if c['operation'] in ['1', '4'] and int(c['begin_ns']) < end and int(c['end_ns']) >= int(r['admission_begin_ns'])]
            survivors.append(dict(**key, **r))
            order.append(dict(**key, sequence=sequence, active_version=version, admission_attempted=r['attempted'],
                              admission_end_ns=r['admission_end_ns'], work_begin_ns=begin, commit_end_ns=committed,
                              batch_end_ns=end, next_healthy_publication_begin_ns=next_begin, intervening_publications=0))
            for event in es:
                if (event['label'], event['sequence']) in [('after-refusal-committed', sequence), ('after-refusal-batch', str(100+int(sequence)))]:
                    records.append(dict(**key, **event))
        if arm.endswith('-counted'):
            for r in rows(root/'live-records-calls.csv.gz'):
                if r['sequence'] not in ['101', '102']: continue
                assert int(r['after'])-int(r['before']) == int(r['calls']) >= 0
                if r['function'] == 'is_mergeable_anon_vma':
                    assert int(r['calls']) == (32768 if r['observed_version'] == r['active_version'] else 0)
                if int(r['calls']) or r['function'] == 'is_mergeable_anon_vma': calls.append(dict(**key, **r))
    write(HERE/'safety/refusal-survivors.csv', survivors)
    write(HERE/'coverage/refusal-survivor-calls.csv', calls)
    write(HERE/'switching/refusal-work-order.csv', order)
    write(HERE/'usefulness/refusal-survivor-records.csv', records)
    active = [r for r in survivors if r['attempted'] == '1']
    summary.update(dict(survivor_windows=len(survivors), rejected_work_windows=len(active),
                        transactions_after_rejection=sum(int(r['transactions_after'])-int(r['transactions_before']) for r in active),
                        snapshots_after_rejection=sum(int(r['snapshots_after'])-int(r['snapshots_before']) for r in active),
                        old_version_memory_calls_after_rejection=sum(int(r['calls']) for r in calls if r['arm'].startswith('compiled') and r['function']=='is_mergeable_anon_vma')))
    print(json.dumps(summary, indent=2))


if __name__ == '__main__':
    main()
