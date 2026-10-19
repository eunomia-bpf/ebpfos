#!/usr/bin/env python3
"""Extract actual load refusals, unchanged entries and completed workload checks."""
import argparse
import csv
import gzip
import io
import json
from pathlib import Path
import re

CASES={
    'out-of-bounds':('read array[4] from a four-element local array','invalid read from stack'),
    'null':('read through flag ? current_task : NULL without a NULL check',"invalid mem access 'scalar'"),
    'endless-loop':('unconditional loop with no exit','infinite loop detected'),
    'unowned-field':('store to current_task->prio outside the original write set','field authority missing'),
    'wrong-return':('return a pointer from the original boolean function','return value not void or scalar'),
}


def main():
    parser=argparse.ArgumentParser(__doc__)
    parser.add_argument('--raw',type=Path,required=True)
    parser.add_argument('--out',type=Path,required=True)
    args=parser.parse_args()
    args.out.mkdir(parents=True,exist_ok=True)

    def read(arm,name):return gzip.decompress((args.raw/arm/(name+'.gz')).read_bytes()).decode()
    def rows(arm,name):return list(csv.DictReader(io.StringIO(read(arm,name))))
    def table(name,data):
        with(args.out/(name+'.csv')).open('w',newline='')as stream:
            writer=csv.DictWriter(stream,fieldnames=list(data[0]),lineterminator='\n')
            writer.writeheader();writer.writerows(data)

    for arm in ['native','replacements']:
        assert read(arm,'controller.rc').strip()=='0'
        assert json.loads(read(arm,'summary.json'))['errors']==0
    checks=rows('replacements','checks.csv')
    assert checks and all(row['passed']=='1'for row in checks)
    faults=rows('replacements','faults.csv')
    assert [row['fault']for row in faults]==list(CASES)
    result=[]
    for row in faults:
        fault=row['fault'];mutation,reason=CASES[fault]
        log=read('replacements',fault+'.verifier')
        message=next(line for line in log.splitlines()if reason in line)
        assert int(row['load_rc'])<0
        assert row['active_before']==row['active_after']=='1'
        assert row['entry_matched']=='1'and row['work_rc']=='0'
        calls=int(row['calls_after'])-int(row['calls_before'])
        assert calls>0
        result.append(dict(mistake=fault,function='is_mergeable_anon_vma',mutation=mutation,
            refused_at='program load',load_rc=row['load_rc'],verifier_reason=message,
            previous_version_kept=1,entry_bytes_unchanged=1,workload_rc=0,
            compiled_calls_after_refusal=calls,mprotect_calls=row['mprotect_calls'],
            permission_checks=row['permission_checks'],byte_checks=row['byte_checks'],
            verifier_log=str(args.raw/'replacements'/(fault+'.verifier.gz'))))
    table('results',result)
    table('checks',checks)
    entries=rows('replacements','entry-bytes.csv')
    assert len(entries)==7 and all(row['matched']=='1'for row in entries)
    assert entries[-1]['version']=='0'
    assert len({(r['word0'],r['word1'],r['target'])for r in entries[:-1]})==1
    table('entries',entries)
    journal=rows('replacements','journal.csv')
    assert all(row['transport_rc']==row['result']=='0'for row in journal)
    table('journal',journal)
    workload=[]
    for arm in ['native','replacements']:
        observed=rows(arm,'workload.csv')
        assert len(observed)==7
        for row in observed:
            assert row['rc']=='0'
            workload.append(dict(guest=arm,**row))
    native=rows('native','workload.csv')
    compiled=rows('replacements','workload.csv')
    for left,right in zip(native,compiled):
        assert {k:v for k,v in left.items()if k!='mode'}=={k:v for k,v in right.items()if k!='mode'}
    table('workload',workload)
    controls=[]
    for case in ['healthy','array-control','null-control']:
        attempts=rows('replacements',case+'.load-attempts.csv')
        assert attempts[-1]['load_rc']=='0'
        log=read('replacements',case+'.verifier')
        processed=int(re.findall(r'processed (\d+) insns',log)[-1])
        controls.append(dict(version=case,load_rc=0,processed=processed))
    table('controls',controls)
    table('summary',[dict(KVM_guests=2,bad_versions=5,refused_bad_versions=5,
        healthy_and_corrected_versions_admitted=3,previous_version_kept=5,
        native_entry_restored=1,compiled_calls_after_refusals=sum(r['compiled_calls_after_refusal']for r in result),
        workload_blocks=len(workload),mprotect_calls=sum(int(r['mprotect_calls'])for r in workload),
        permission_checks=sum(int(r['permission_checks'])for r in workload),
        byte_checks=sum(int(r['byte_checks'])for r in workload),errors=0)])
    print(json.dumps(dict(bad_versions=5,refused=5,previous_kept=5,errors=0)))


if __name__=='__main__':main()
