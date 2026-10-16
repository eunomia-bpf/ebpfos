#!/usr/bin/env python3
"""Report public libsodium API work, lock state and live-switch continuity."""
import argparse
from collections import defaultdict
from contextlib import redirect_stdout
import io
import json
from pathlib import Path
import sys
import live_records_report
from budget_report import rows, text, write, median
HERE=Path(__file__).resolve().parent


def extract(raw, configuration):
    # Reuse the retained protocol reader without writing its historical CSVs.
    target=raw/'report-extracts'/configuration
    for category in ['coverage','overhead','switching','safety','usefulness']:(target/category).mkdir(parents=True,exist_ok=True)
    previous_here, previous_argv=live_records_report.HERE, sys.argv
    live_records_report.HERE=target
    output=io.StringIO()
    try:
        sys.argv=['live_records_report.py','--raw',str(raw/configuration),'--after-refusal']
        with redirect_stdout(output):live_records_report.main()
    finally:
        live_records_report.HERE=previous_here;sys.argv=previous_argv
    return target,json.loads(output.getvalue())


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--raw',type=Path,required=True);a=p.parse_args()
    summaries={};combined=defaultdict(list);methods=[];access=[];states=[];survivors=[];survivor_calls=[];work_order=[];phase_calls=[]
    images=set();initial_locked={};checksums=defaultdict(set)
    for configuration in ['locked','unlocked']:
        extracted,summary=extract(a.raw,configuration);summaries[configuration]=summary
        assert len(summary['outcomes'])==6 and all(r['functions']==1 and r['status']=='complete' for r in summary['outcomes'])
        images.update(r['image_sha256'] for r in summary['outcomes'])
        for path in sorted(extracted.glob('*/*.csv')):
            relative=path.relative_to(extracted)
            destination=str(relative).replace('live-record-','sodium-')
            combined[destination].extend(dict(configuration=configuration,**r) for r in rows_plain(path))
        for command in sorted((a.raw/configuration).rglob('*-command.json.gz')):
            arm=command.name.removesuffix('-command.json.gz');root=command.parent/arm
            key=dict(configuration=configuration,group=str(command.parent.relative_to(a.raw/configuration)),arm=arm)
            method=rows(root/'live-records-sodium-method.csv.gz');assert len(method)==1
            m=method[0];assert m['version']=='1.0.18' and m['secret_bytes']=='256' and m['final_locked_kb']=='0' and m['remaining_user_page_vmas']=='0'
            assert int(m['initial_locked_kb'])==(4 if configuration=='locked' else 0)
            initial_locked[configuration]=int(m['initial_locked_kb']);methods.append(dict(**key,**m))
            tests=rows(root/'live-records-sodium-access.csv.gz');assert len(tests)==33
            assert all(r['passed']=='1' and r['signal'] in ['7','11'] for r in tests)
            access.extend(dict(**key,**r) for r in tests)
            state=rows(root/'live-records-sodium-states.csv.gz')
            assert all(r['data_ok']=='1' for r in state)
            assert state[-1]['locked_kb']=='0' and state[-1]['user_page_vmas']=='0'
            assert all(int(r['locked_kb'])==initial_locked[configuration] for r in state[:-1])
            states.extend(dict(**key,**r) for r in state)
            events=rows(root/'live-records.csv.gz')
            for r in events:checksums[r['label'],r['sequence']].add((r['transactions'],r['snapshots'],r['checksum']))
            changes=rows(root/'switch.csv.gz')
            work=rows(root/'live-records-survivors.csv.gz');assert len(work)==2
            for r in work:
                assert r['entry_matched']=='1' and r['active_version']==r['reported_state']
                assert int(r['transactions_after'])-int(r['transactions_before'])==16385
                assert int(r['snapshots_after'])-int(r['snapshots_before'])==17
                begin,end=int(r['work_begin_ns']),int(r['batch_end_ns'])
                assert not [c for c in changes if c['operation'] in ['1','4'] and int(c['begin_ns'])<end and int(c['end_ns'])>=int(r['admission_begin_ns'])]
                next_begin=min(int(c['begin_ns']) for c in changes if c['operation']=='1' and int(c['begin_ns'])>end) if arm.startswith('compiled') else ''
                survivors.append(dict(**key,**r));work_order.append(dict(**key,sequence=r['sequence'],active_version=r['active_version'],admission_attempted=r['attempted'],admission_end_ns=r['admission_end_ns'],work_begin_ns=begin,batch_end_ns=end,next_healthy_publication_begin_ns=next_begin,intervening_publications=0))
            if arm.endswith('-counted'):
                phase_calls.extend(dict(**key,**r) for r in rows(root/'hits.csv.gz'))
                for r in rows(root/'live-records-calls.csv.gz'):
                    if r['sequence'] not in ['101','102']:continue
                    assert int(r['after'])-int(r['before'])==int(r['calls'])>=0
                    if arm.startswith('compiled') and r['observed_version']!=r['active_version']:assert r['calls']=='0'
                    survivor_calls.append(dict(**key,**r))
    assert len(images)==1 and all(len(values)==1 for values in checksums.values())
    for destination,data in combined.items():write(HERE/destination,data)
    for destination,data in [('usefulness/sodium-method.csv',methods),('usefulness/sodium-states.csv',states),('safety/sodium-access.csv',access),('safety/sodium-survivors.csv',survivors),('coverage/sodium-survivor-calls.csv',survivor_calls),('coverage/sodium-phase-calls.csv',phase_calls),('switching/sodium-work-order.csv',work_order)]:write(HERE/destination,data)
    active=[r for r in survivors if r['attempted']=='1']
    ordinary=[r for r in combined['usefulness/sodium-benefit.csv'] if r['group'].startswith('ordinary')]
    print(json.dumps(dict(image_sha256=next(iter(images)),configurations=summaries,fixed_jobs=sum(s['fixed_jobs'] for s in summaries.values()),transactions=sum(s['record_transactions'] for s in summaries.values()),cow_snapshots=sum(s['snapshots'] for s in summaries.values()),entry_checks=sum(s['entry_checks'] for s in summaries.values()),active_faulty_refusals=sum(s['active_refusals'] for s in summaries.values()),access_fault_tests=len(access),transactions_after_rejection=sum(int(r['transactions_after'])-int(r['transactions_before']) for r in active),cow_snapshots_after_rejection=sum(int(r['snapshots_after'])-int(r['snapshots_before']) for r in active),ordinary_benefit=ordinary,methods=methods,survivor_calls=survivor_calls),indent=2))


def rows_plain(path):
    import csv
    with path.open() as f:return list(csv.DictReader(f))


if __name__=='__main__':main()
