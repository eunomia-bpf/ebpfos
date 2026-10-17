#!/usr/bin/env python3
"""Extract inferred constructor publications and the scoped KVM comparison."""
import argparse
import csv
import json
from pathlib import Path
import shutil
import subprocess
import sys
from file_report import read


def main():
    p=argparse.ArgumentParser(description=__doc__)
    for name in ['run','host-run','owner-run','publication-run','out']:
        p.add_argument('--'+name,type=Path,required=True)
    a=p.parse_args();a.out.mkdir(parents=True,exist_ok=True)
    subprocess.run([sys.executable,str(Path(__file__).with_name('owner_report.py')),
                    '--run',str(a.run),'--host-run',str(a.host_run),'--owner-run',str(a.owner_run),
                    '--out',str(a.out)],check=True)
    image=Path(json.loads(read(a.run,'factory-inputs.json'))['image_run'])
    facts=json.loads(read(image,'constructor.json'))
    assert facts['inferred_constructor'] and facts['inferred_table']
    assert facts['source']=='generic_file_mmap_prepare' and facts['original_table']=='generic_file_vm_ops'
    assert facts['publication']==[dict(argument=0,record='vm_area_desc',member='vm_ops',byte_offset=64)]
    rows=[]
    for label in ['constructor-projection-build','constructor-lower']:
        command=json.loads(read(image,label+'.log').splitlines()[0])['argv']
        assert '--function' not in command and '--table' not in command
        rows.append(dict(stage=label,constructor=facts['source'],table=facts['original_table'],
                         **facts['publication'][0],explicit_constructor_arguments=0,explicit_table_arguments=0))
    controls=list(csv.DictReader((a.publication_run/'controls.csv').open()))
    repair=[]
    for case in ['scalar','wrong-record','dynamic','interior']:
        previous=next(r for r in controls if r['case']==case+'-previous')
        explicit=next(r for r in controls if r['case']==case+'-explicit')
        inferred=next(r for r in controls if r['case']==case+'-inferred')
        projection=next(r for r in controls if r['case']==case+'-projection')
        assert [r['rc'] for r in [previous,explicit,inferred,projection]]==['0','1','1','1']
        repair.append(dict(case=case,previous_constructor_rc=0,explicit_constructor_rc=1,
                           inferred_constructor_rc=1,inferred_projection_rc=1))
    for name,records in [('constructor-publication',rows),('publication-repair',repair)]:
        with (a.out/(name+'.csv')).open('w',newline='') as f:
            writer=csv.DictWriter(f,fieldnames=list(records[0]),lineterminator='\n');writer.writeheader();writer.writerows(records)
    shutil.copyfile(a.publication_run/'controls.csv',a.out/'publication-controls.csv')
    assert all(path.stat().st_size<=1000000 for path in a.out.glob('*.csv'))


if __name__=='__main__':main()
