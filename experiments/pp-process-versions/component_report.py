#!/usr/bin/env python3
"""Extract two-export memory components, real remaps and ordinary call paths."""
import argparse
import csv
import errno
import gzip
import json
from pathlib import Path
import statistics
import subprocess
import sys
import tempfile
from file_report import read,rows


def save(root,name,data):
    with (root/(name+'.csv')).open('w',newline='')as f:
        writer=csv.DictWriter(f,fieldnames=list(data[0]),lineterminator='\n');writer.writeheader();writer.writerows(data)


def main():
    p=argparse.ArgumentParser(description=__doc__)
    for name in ['run','out']:p.add_argument('--'+name,type=Path,required=True)
    a=p.parse_args();a.out.mkdir(parents=True,exist_ok=True)
    subprocess.run([sys.executable,str(Path(__file__).with_name('publication_report.py')),
        '--run',str(a.run),'--host-run','results/pp-publication-regression-20261017-01',
        '--owner-run','results/pp-publication-owner-20261017-01',
        '--publication-run','results/pp-publication-controls-20261017-02','--out',str(a.out)],check=True)
    checks=[];samples=[];costs=[];coherence=[];refusals=[]
    totals=list(csv.DictReader((a.out/'factory-outcomes.csv').open()))
    for arm in ['native','compiled']:
        records=rows(a.run/arm,'aligned.csv');assert ['factory-component','2']in records
        programs={int(r[1]):int(r[2])for r in records if r[0]=='factory-loaded'}
        moves=[r for r in records if r[0]=='factory-remap'];assert len(moves)==32
        for group in range(2):
            tables=[r for r in records if r[0]=='factory-component-table'and r[1]==str(group)]
            assert len(tables)==4
            for obj,r in enumerate(tables):
                phase=[0,1,1,2][obj];version=group+1 if obj!=2 else 2-group
                identifier=programs[version]if arm=='compiled'else 0
                assert list(map(int,r[2:]))==[phase,version,identifier,identifier]
                coherence.append(dict(arm=arm,group=group,family=obj,phase=phase,version=version,
                    split_program=identifier,remap_program=identifier,same_component_version=1,
                    same_verified_graph=1 if arm=='compiled'else ''))
                for shared in range(2):
                    for kind in range(2):
                        key=list(map(str,[group,phase,obj,version,identifier,shared,kind]))
                        row,=[r for r in moves if r[1:8]==key]
                        wanted=-errno.EINVAL if version==2 and not shared else 0
                        assert list(map(int,row[8:]))==[wanted,1]
                        item=dict(arm=arm,group=group,phase=phase,family=obj,version=version,program=identifier,shared=shared,kind=kind)
                        checks.append(dict(**item,result=wanted,data_passed=1,old_or_new_hole_passed=1))
                        selected=[r for r in records if r[0]=='factory-remap-cost'and r[1:8]==key]
                        assert len(selected)==16 and {int(r[8])for r in selected}==set(range(16))
                        values=[]
                        for r in selected:
                            window,calls,cycles,total,khz=map(int,r[8:]);assert calls==1024 and total==1024*wanted and khz>0
                            value=cycles*1e6/calls/khz;values.append(value)
                            samples.append(dict(**item,window=window,calls=calls,cycles=cycles,tsc_khz=khz,ns_per_call=value))
                        costs.append(dict(**item,windows=16,calls_per_window=1024,median_ns_per_call=statistics.median(values),
                            max_window_ns_per_call=max(values),extra_version_selection_instructions=0))
            failed=[r for r in records if r[:2]==['factory-lease-refusal',str(group)]]
            if arm=='compiled':
                failed,=failed;assert list(map(int,failed[2:]))==[-1,errno.ENOENT,1]
                final,=[r for r in records if r[:3]==['factory-lifetime','5',str(programs[1])]]
                assert final[3:]==['0','0','1']
                refusals.append(dict(group=group,result=-1,error=errno.ENOENT,first_export_present=1,
                    second_export_absent=1,first_program=programs[1],final_program_present=0))
            elif ['factory-component-updates','2']in records:
                failed,=failed;assert list(map(int,failed[2:]))==[-1,errno.ENOENT,1]
            else:assert not failed
        outcome,=[r for r in totals if r['arm']==arm]
        outcome.update(component_exports=2,remap_requests=32,remap_successes=24,remap_refusals=8,
                       remap_timed_calls=524288,timed_calls=int(outcome['timed_calls'])+524288)
        if arm=='compiled'or ['factory-component-updates','2']in records:
            outcome['refused_constructors']=int(outcome['refused_constructors'])+2
    for name,data in [('component-remaps',checks),('component-samples',samples),('component-costs',costs),
                      ('component-coherence',coherence),('component-refusals',refusals),('factory-outcomes',totals)]:save(a.out,name,data)
    inputs=json.loads(read(a.run,'factory-inputs.json'));image=Path(inputs['image_run'])
    sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'rt-live'))
    from machine_code import instructions
    blocks=[]
    with tempfile.TemporaryDirectory(prefix='pp-component-callers-')as temporary:
        for label,source in [('before',Path(inputs['baseline_image_run'])),('after',image)]:
            path=Path(temporary)/label;path.write_bytes(gzip.decompress((source/'vmlinux.gz').read_bytes()))
            text=subprocess.check_output(['objdump','-d','--insn-width=16','--disassemble=move_vma',str(path)],text=True)
            sequence=list(instructions(text));matches=[i for i,(_,_,op)in enumerate(sequence)if ''.join(op.split())=='mov0x20(%rax),%rax']
            index,=matches;end=next(i for i in range(index,len(sequence))if sequence[i][2].startswith('call'))
            block=sequence[index-4:end+1];assert block[-1][2].replace(' ','').replace('\t','')=='call*%rax'
            blocks.append(bytes.fromhex(''.join(raw for _,raw,_ in block)))
    assert blocks[0]==blocks[1]and blocks[0]
    calls=list(csv.DictReader((a.out/'call-path.csv').open()))
    calls.append(dict(caller='move_vma mremap block',compared_prefix_bytes=len(blocks[0]),unchanged=True,extra_version_selection_instructions=0))
    save(a.out,'call-path',calls)
    assert all(p.stat().st_size<=1000000 for p in a.out.glob('*.csv'))


if __name__=='__main__':main()
