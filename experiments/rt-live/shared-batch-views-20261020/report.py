#!/usr/bin/env python3
"""Extract all query timings and writable shared-state checks."""
import argparse
import csv
import gzip
import importlib.util
from pathlib import Path

spec=importlib.util.spec_from_file_location('nonroot_report',
    Path(__file__).resolve().parents[1]/'nonroot-views-20261020/report.py')
previous=importlib.util.module_from_spec(spec)
spec.loader.exec_module(previous)


def report(raw,destination):
    previous.report(raw,destination,earlier=(),units=(32,400))
    with destination.open()as stream:
        rows=list(csv.DictReader(stream))
    columns=list(rows[0]);total=0
    def add(**values):
        rows.append({key:values.get(key,'')for key in columns})
    for run in ('receipt-observed','priced-1','priced-2'):
        expected=6 if run=='receipt-observed'else 161
        for arm in ('native','compiled'):
            table=lambda name:previous.base.table(raw/run,arm,name)
            credentials={r['pid']:r for r in table('cli-credentials.csv')}
            writes=table('shared-writes.csv')
            assert len(writes)==expected*2 and {r['pid']for r in writes}==set(credentials)
            owners={};seen=set();by_window={}
            for row in writes:
                credential=credentials[row['pid']]
                assert (row['uid'],row['pgrp'])==(credential['uid'],credential['pgrp'])
                assert row['errors']=='0'and row['observed']=='512'
                key=(row['sequence'],row['slot']);assert key not in seen;seen.add(key)
                owners.setdefault(row['slot'],set()).add(row['uid'])
                by_window.setdefault(int(row['sequence']),[]).append(row)
            assert seen=={(str(i),str(s))for i in range(expected)for s in range(2)}
            assert len(owners['0'])==len(owners['1'])==1 and owners['0']!=owners['1']
            assert table('shared-audit.csv')==[dict(windows=str(expected),participants='2',
                                                  increments=str(expected*512),errors='0')]
            total+=expected*512
            add(kind='writable shared state',run=run,arm=arm,metric='shared_increments',
                value=expected*512,detail='two distinct UIDs; both read 512 through a second shared writable alias; future windows stay zero')
            if arm=='compiled':
                policies={(r['pid'],int(r['sequence'])):int(r['version'])
                          for group in range(2)for r in table(f'applications-{group}.csv')}
                mixed=0
                for sequence,pair in by_window.items():
                    if sequence==0:continue
                    versions={policies[(r['pgrp'],sequence)]for r in pair}
                    mixed+=versions=={1,2}
                assert mixed==(2 if run=='receipt-observed'else 64)
                add(kind='shared window policies',run=run,arm=arm,
                    metric='distinct_versions_in_one_shared_window',value=mixed,
                    detail='both per-process and reverse assignments retained; selected view slots 3/4')
    add(kind='summary',metric='checked_shared_increments',value=total)
    with destination.open('w')as stream:
        writer=csv.DictWriter(stream,columns,lineterminator='\n')
        writer.writeheader();writer.writerows(rows)


if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('--raw',type=Path,default=Path('results/rt-shared-batch-views-20261020-01'))
    parser.add_argument('--out',type=Path,default=Path(__file__).with_name('results.csv'))
    args=parser.parse_args();report(args.raw,args.out)
