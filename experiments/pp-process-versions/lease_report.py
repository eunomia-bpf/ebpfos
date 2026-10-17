#!/usr/bin/env python3
"""Extract generated owner references and paired per-process policy execution."""
import argparse
import csv
import errno
import json
from pathlib import Path
import shutil
import subprocess
import sys
from file_report import read,rows


def main():
    p=argparse.ArgumentParser(description=__doc__)
    for name in ['run','lease-run','regression-run','out']:
        p.add_argument('--'+name,type=Path,required=True)
    a=p.parse_args();a.out.mkdir(parents=True,exist_ok=True)
    subprocess.run([sys.executable,str(Path(__file__).with_name('publication_report.py')),
        '--run',str(a.run),'--host-run','results/pp-publication-regression-20261017-01',
        '--owner-run','results/pp-publication-owner-20261017-01',
        '--publication-run','results/pp-publication-controls-20261017-02','--out',str(a.out)],check=True)
    for name,source in [('lease-controls',a.lease_run/'controls.csv'),('lease-references',a.lease_run/'references.csv'),
                        ('binding-regressions',a.regression_run/'controls.csv')]:
        shutil.copyfile(source,a.out/(name+'.csv'))
    image=Path(json.loads(read(a.run,'factory-inputs.json'))['image_run'])
    command=json.loads(read(image,'ops-compile.log').splitlines()[0])['argv']
    assert {flag:command[command.index(flag)+1]for flag in ['--owner-type','--owner-table','--owner-view']}==dict(
        zip(['--owner-type','--owner-table','--owner-view'],['policy_file','mapping_operations','view']))
    for symbol in ['ebpfos_prepare_owned_operations','ebpfos_release_owned_operations']:
        assert symbol in read(image,'operations_bindings.h') and symbol in read(image,'probe.c')
    checks=[]
    for arm in ['native','compiled']:
        records=rows(a.run/arm,'aligned.csv')
        refused=[r for r in records if r[0]=='factory-lease-refusal']
        assert len(refused)==(2 if arm=='compiled'else 0)
        programs={int(r[1]):int(r[2])for r in records if r[0]=='factory-loaded'}
        for group in range(2)if arm=='compiled'else []:
            result,=[r for r in refused if r[1]==str(group)]
            assert list(map(int,result[2:]))==[-1,errno.ENOENT,1]
            final,=[r for r in records if r[:3]==['factory-lifetime','5',str(programs[3])]]
            assert final[3:]==['0','0','1']
            checks.append(dict(arm=arm,group=group,result=-1,error=errno.ENOENT,passed=1,
                               shared_program=programs[3],final_shared_program_present=0))
    with (a.out/'lease-kvm-refusals.csv').open('w',newline='')as f:
        writer=csv.DictWriter(f,fieldnames=list(checks[0]),lineterminator='\n');writer.writeheader();writer.writerows(checks)
    path=a.out/'factory-outcomes.csv';outcomes=list(csv.DictReader(path.open()))
    for r in outcomes:
        if r['arm']=='compiled':r['refused_constructors']=int(r['refused_constructors'])+len(checks)
    with path.open('w',newline='')as f:
        writer=csv.DictWriter(f,fieldnames=list(outcomes[0]),lineterminator='\n');writer.writeheader();writer.writerows(outcomes)
    assert all(path.stat().st_size<=1000000 for path in a.out.glob('*.csv'))


if __name__=='__main__':main()
