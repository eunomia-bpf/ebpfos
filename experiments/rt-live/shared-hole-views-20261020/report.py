#!/usr/bin/env python3
"""Extract selected-view receipts, shared hole checks and paired prices."""
import argparse
import csv
import importlib.util
from pathlib import Path

spec=importlib.util.spec_from_file_location('page_report',
    Path(__file__).resolve().parents[1]/'page-reader-views-20261020/report.py')
previous=importlib.util.module_from_spec(spec);spec.loader.exec_module(previous)


def report(raw,destination):
    previous.report(raw,destination)
    with destination.open()as stream:rows=list(csv.DictReader(stream))
    columns=list(rows[0]);events=checks=0
    def add(**values):rows.append({key:values.get(key,'')for key in columns})
    for run in ('receipt-observed','priced-1','priced-2'):
        expected=6 if run=='receipt-observed'else 161
        for arm in ('native','compiled'):
            table=lambda name:previous.previous.previous.base.table(raw/run,arm,name)
            credentials={v['pid']:v for v in table('cli-credentials.csv')}
            holes=table('hole-writes.csv');assert len(holes)==expected*2
            assert {v['pid']for v in holes}==set(credentials)
            seen=set();by_window={}
            for v in holes:
                credential=credentials[v['pid']]
                assert v['errors']=='0' and (v['uid'],v['pgrp'])==(credential['uid'],credential['pgrp'])
                key=(int(v['sequence']),int(v['slot']));assert key not in seen;seen.add(key)
                by_window.setdefault(int(v['sequence']),[]).append(v)
            assert seen=={(sequence,slot)for sequence in range(expected)for slot in range(2)}
            assert table('hole-audit.csv')==[dict(windows=str(expected),participants='2',values=str(expected*2),errors='0')]
            events+=len(holes);checks+=len(holes)*4
            add(kind='shared mapping holes',run=run,arm=arm,metric='hole_remap_checks',value=len(holes),
                detail='mapping offset4096; middle page unmapped and remapped at file offset8192; retained alias and pread see both writers; future cells remain zero')
            if arm=='compiled':
                policies={(v['pid'],int(v['sequence'])):int(v['version'])
                    for group in range(2)for v in table(f'applications-{group}.csv')}
                mixed=sum({policies[(v['pgrp'],sequence)]for v in pair}=={1,2}
                          for sequence,pair in by_window.items()if sequence)
                assert mixed==(2 if run=='receipt-observed'else 64)
                add(kind='shared mapping holes',run=run,arm=arm,metric='mixed_view_windows',value=mixed,
                    detail='two UIDs concurrently use different already-linked component views3/4')
    add(kind='summary',metric='hole_remap_checks',value=events)
    add(kind='summary',metric='alias_and_pread_value_checks',value=checks)
    with destination.open('w')as stream:
        writer=csv.DictWriter(stream,columns,lineterminator='\n');writer.writeheader();writer.writerows(rows)
    assert destination.stat().st_size<1_000_000


if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('--raw',type=Path,default=Path('results/rt-shared-hole-views-20261020-01'))
    p.add_argument('--out',type=Path,default=Path(__file__).with_name('results.csv'))
    a=p.parse_args();report(a.raw,a.out)
