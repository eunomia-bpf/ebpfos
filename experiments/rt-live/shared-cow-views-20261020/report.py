#!/usr/bin/env python3
"""Extract private-copy isolation, the shared-state checks and all prices."""
import argparse
import csv
import gzip
import importlib.util
import json
import statistics
from pathlib import Path

spec=importlib.util.spec_from_file_location('holes_report',
    Path(__file__).resolve().parents[1]/'shared-hole-views-20261020/report.py')
previous=importlib.util.module_from_spec(spec);spec.loader.exec_module(previous)
base=previous.previous.previous.previous.base


def report(raw,destination):
    previous.report(raw/'final',destination)
    with destination.open()as stream:rows=list(csv.DictReader(stream))
    columns=list(rows[0]);events=checks=0
    def add(**values):rows.append({key:values.get(key,'')for key in columns})
    for run in ('receipt-observed','priced-1','priced-2'):
        expected=6 if run=='receipt-observed'else 161
        for arm in ('native','compiled'):
            table=lambda name:base.table(raw/'final'/run,arm,name)
            credentials={v['pid']:v for v in table('cli-credentials.csv')}
            copies=table('cow-writes.csv');assert len(copies)==expected*2
            assert {v['pid']for v in copies}==set(credentials)
            seen=set();by_window={}
            for v in copies:
                credential=credentials[v['pid']]
                assert v['errors']=='0'and v['checks']=='10'
                assert (v['uid'],v['pgrp'])==(credential['uid'],credential['pgrp'])
                key=(int(v['sequence']),int(v['slot']));assert key not in seen;seen.add(key)
                by_window.setdefault(int(v['sequence']),[]).append(v)
            assert seen=={(sequence,slot)for sequence in range(expected)for slot in range(2)}
            assert table('cow-audit.csv')==[dict(windows=str(expected),participants='2',
                private_writes=str(expected*2),shared_nonzero='0',errors='0')]
            events+=len(copies);checks+=len(copies)*10
            add(kind='private mapping isolation',run=run,arm=arm,metric='private_copy_cases',value=len(copies),
                detail='own private write retained; other private and shared aliases/file reads stay zero; unmap and refill private page yields original bytes')
            if arm=='compiled':
                policies={(v['pid'],int(v['sequence'])):int(v['version'])
                    for group in range(2)for v in table(f'applications-{group}.csv')}
                mixed=sum({policies[(v['pgrp'],sequence)]for v in pair}=={1,2}
                          for sequence,pair in by_window.items()if sequence)
                assert mixed==(2 if run=='receipt-observed'else 64)
                add(kind='private mapping isolation',run=run,arm=arm,metric='mixed_view_windows',value=mixed,
                    detail='two UIDs concurrently use versions3/4 while private writes stay out of shared state')
    add(kind='summary',metric='private_copy_cases',value=events)
    add(kind='summary',metric='private_copy_value_checks',value=checks)
    build=json.loads(gzip.decompress((raw/'first-reader-build-command.json.gz').read_bytes()))
    assert build['rc']==1 and 'macro redefined'in build['stderr']
    add(kind='initial fixture build',metric='rc',value=1,detail='nested test wrapper names collided; explicit export names repaired compilation')
    legacy=json.loads(gzip.decompress((raw/'legacy-reader-build-command.json.gz').read_bytes()))
    assert legacy['rc']==0
    add(kind='fixture composition',metric='legacy_wrapper_build_rc',value=0,detail='original exported names still compile; final KVM tests exercise the same hole checks through explicit test names')
    for arm in ('native','compiled'):
        text=gzip.decompress((raw/'receipt-observed'/arm/'sqlite-errors.log.gz').read_bytes()).decode()
        assert 'status=39936'in text
        add(kind='initial fixture execution',arm=arm,metric='child_exit_status',value=156,
            detail='original advice call failed before page work; final test discards/refills via selected mmap/munmap entries')
    advice=base.table(raw/'advice/guest','native','advice.csv')
    assert advice==base.table(raw/'advice/guest','compiled','advice.csv')
    assert advice==[dict(result='-1',errno='38',after='42')]
    add(kind='advice diagnostic',metric='native_syscall_errno',value=38,
        detail='ENOSYS on the exact retained image; both diagnostic boots agree; outside all accepted pricing boots')
    add(kind='advice diagnostic',metric='kvm_boots',value=2)
    for arm in ('native','compiled'):
        pairs=base.table(raw/'priced-2-refill',arm,'pairs.csv')
        assert len(pairs)==160 and all(v['errors']=='0'for v in pairs)
        for cell in ('native','unchanged','eager','per-process','reverse'):
            median=statistics.median(int(v['makespan_ns'])for v in pairs if v['cell']==cell)
            add(kind='excluded pricing',run='priced-2-refill',arm=arm,cell=cell,
                metric='median_ns',value=median,detail='manual diagnostic overlapped this pair; retained and excluded; final/priced-2 selects the later isolated repeat')
    with destination.open('w')as stream:
        writer=csv.DictWriter(stream,columns,lineterminator='\n');writer.writeheader();writer.writerows(rows)
    assert destination.stat().st_size<1_000_000


if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('--raw',type=Path,default=Path('results/rt-shared-cow-views-20261020-01'))
    p.add_argument('--out',type=Path,default=Path(__file__).with_name('results.csv'))
    a=p.parse_args();report(a.raw,a.out)
