#!/usr/bin/env python3
"""Check shared seal transitions, retained controls and matched prices."""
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


def report(raw,destination,*,initial_build_failure=True):
    previous.report(raw,destination)
    with destination.open()as stream:rows=list(csv.DictReader(stream))
    columns=list(rows[0]);participants=checks=windows=0
    def add(**values):rows.append({key:values.get(key,'')for key in columns})
    for run in ('receipt-observed','priced-1','priced-2'):
        count=6 if run=='receipt-observed'else 161
        for arm in ('native','compiled'):
            table=lambda name:base.table(raw/run,arm,name)
            identity=gzip.decompress((raw/run/arm/'version.gz').read_bytes()).decode().strip()
            add(kind='kernel and compiler',run=run,arm=arm,metric='version',value=identity)
            credentials={v['pid']:v for v in table('cli-credentials.csv')}
            keys={(sequence,slot)for sequence in range(count)for slot in range(2)}
            copies=table('cow-writes.csv')
            assert len(copies)==2*count and {(int(v['sequence']),int(v['slot']))for v in copies}==keys
            assert {v['pid']for v in copies}==set(credentials)
            for v in copies:
                assert v['errors']=='0'and v['checks']=='10'
                assert (v['uid'],v['pgrp'])==(credentials[v['pid']]['uid'],credentials[v['pid']]['pgrp'])
            assert table('cow-audit.csv')==[dict(windows=str(count),participants='2',
                private_writes=str(count*2),shared_nonzero='0',errors='0')]
            add(kind='retained private copies',run=run,arm=arm,metric='private_copy_checks',value=20*count)
            files=table('seal-files.csv');assert len(files)==count
            assert {int(v['sequence'])for v in files}==set(range(count))
            assert len({(v['device'],v['inode'])for v in files})==count
            by_file={int(v['sequence']):v for v in files}
            for v in files:
                sequence=int(v['sequence'])
                assert (v['seals'],v['bytes'],v['errors'])==('31','4096','0')
                assert [int(v['value0']),int(v['value1'])]==[100000*(sequence+1)+1000+i for i in range(2)]
            seals=table('seal-writes.csv');assert len(seals)==count*2
            assert {v['pid']for v in seals}==set(credentials)
            assert {(int(v['sequence']),int(v['slot']))for v in seals}==keys
            by_window={}
            for v in seals:
                sequence,slot=int(v['sequence']),int(v['slot'])
                assert (v['errors'],int(v['checks']),int(v['busy']))==('0',25 if slot==0 else 22,1-slot)
                assert (v['uid'],v['pgrp'])==(credentials[v['pid']]['uid'],credentials[v['pid']]['pgrp'])
                assert (v['device'],v['inode'])==(by_file[sequence]['device'],by_file[sequence]['inode'])
                by_window.setdefault(sequence,[]).append(v)
            assert table('seal-audit.csv')==[dict(windows=str(count),participants='2',stages='5',errors='0')]
            assert table('seal-file-audit.csv')==[dict(windows=str(count),seals='31',bytes='4096',errors='0')]
            participants+=2*count;checks+=47*count;windows+=count
            add(kind='shared file seals',run=run,arm=arm,metric='participant_cases',value=2*count,
                detail='same inherited memfd; initial writable aliases survive FUTURE_WRITE; new writes/protection upgrades fail; final WRITE seal succeeds after both users unmap; final values and size retained')
            add(kind='shared file seals',run=run,arm=arm,metric='seal_checks',value=47*count)
            add(kind='shared file seals',run=run,arm=arm,metric='live_write_seal_EBUSY',value=count)
            if arm=='compiled':
                policies={(v['pid'],int(v['sequence'])):int(v['version'])
                    for group in range(2)for v in table(f'applications-{group}.csv')}
                mixed=sum({policies[(v['pgrp'],sequence)]for v in pair}=={1,2}
                          for sequence,pair in by_window.items()if sequence)
                assert mixed==(2 if run=='receipt-observed'else 64)
                add(kind='shared file seals',run=run,arm=arm,metric='mixed_view_windows',value=mixed,
                    detail='two unprivileged UIDs use different already-linked mmap/munmap views3/4 with fixed shared layouts')
        for name in ('seal-audit.csv','seal-file-audit.csv'):
            assert base.table(raw/run,'native',name)==base.table(raw/run,'compiled',name)
        if run!='receipt-observed':
            pairs=base.table(raw/run,'compiled','pairs.csv')
            cells={cell:sorted((v for v in pairs if v['cell']==cell),key=lambda v:int(v['block']))
                for cell in ('unchanged','eager','per-process')}
            medians={cell:statistics.median(int(v['makespan_ns'])for v in values)for cell,values in cells.items()}
            best=min(('unchanged','eager'),key=medians.get)
            ratios=[int(a['makespan_ns'])/int(b['makespan_ns'])for a,b in zip(cells['per-process'],cells[best])]
            low,high=base.interval(ratios)
            add(kind='best uniform comparison',run=run,arm='compiled',cell='per-process',baseline=best,
                metric='paired_ratio_median',value=statistics.median(ratios),low=low,high=high,
                detail='32 matched blocks; observer absent; 95% paired bootstrap interval')
            add(kind='best uniform comparison',run=run,arm='compiled',cell='per-process',baseline=best,
                metric='median_completion_gain_percent',value=100*(1-medians['per-process']/medians[best]),
                detail='full concurrent page-reader pair including shared-state controls; no SQLite or individual-call cost claim')
    for metric,value in [('seal_participants',participants),('seal_windows',windows),('seal_checks',checks),
                         ('retained_private_copy_checks',participants*10),
                         ('native_comparisons',sum(len(json.loads(gzip.decompress((raw/run/'plan.json.gz').read_bytes()))['compare'])for run in ('receipt-observed','priced-1','priced-2')))]:
        add(kind='summary',metric=metric,value=value)
    if initial_build_failure:
        initial=json.loads(gzip.decompress((raw/'initial-reader-build-command.json.gz').read_bytes()))
        assert initial['rc']==1 and "undeclared identifier 'INT_MAX'"in initial['stderr']
        add(kind='initial host fixture build',metric='rc',value=1,detail='missing limits.h; corrected before any KVM execution')
    for name in ('application-build','reader-build','retained-reader-build'):
        result=json.loads(gzip.decompress((raw/(name+'-command.json.gz')).read_bytes()))
        assert result['rc']==0
        add(kind='fixture build',metric=name+'_rc',value=0)
    with destination.open('w')as stream:
        writer=csv.DictWriter(stream,columns,lineterminator='\n');writer.writeheader();writer.writerows(rows)
    assert destination.stat().st_size<1_000_000


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--raw',type=Path,default=Path('results/rt-sealed-file-views-20261020-01'))
    p.add_argument('--out',type=Path,default=Path(__file__).with_name('results.csv'))
    a=p.parse_args();report(a.raw,a.out)
