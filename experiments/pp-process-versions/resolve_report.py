#!/usr/bin/env python3
"""Extract on-request publication, rejected loads, graph lifetimes and costs."""
import argparse
import csv
from pathlib import Path
import shutil
import statistics
import subprocess
import sys
import tempfile
from file_report import rows, read
from field_report import decision


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--run',type=Path,required=True);p.add_argument('--out',type=Path,required=True)
    a=p.parse_args();a.out.mkdir(parents=True,exist_ok=True)
    with tempfile.TemporaryDirectory(prefix='pp-resolve-report-') as temporary:
        subprocess.run([sys.executable,str(Path(__file__).with_name('fork_report.py')),'--run',str(a.run),'--out',temporary],check=True)
        for name in ['shared-runtime','reuse','call-path']:
            shutil.copyfile(Path(temporary)/(name+'.csv'),a.out/(name+'.csv'))
    tables={name:[] for name in ['identities','requests','protocol','checks','samples','costs','programs','lifetimes','outcomes','refusals','couriers']}
    for arm in ['native','compiled']:
        records=rows(a.run/arm,'aligned.csv');assert not [r for r in records if r[0] in ['resolve-worker-error','resolve-control-error']]
        tags={n:[r for r in records if r[0]=='resolve-'+n] for n in ['identity','spawn','protocol','loaded','load-refusal','start',
                'request','response','selection','policy','cost','lifetime','rendezvous','worker','summary','courier']}
        assert {n:len(tags[n]) for n in ['identity','spawn','protocol','request','response','selection','policy','cost','rendezvous','worker']} == dict(
            identity=2,spawn=2,protocol=6,request=8,response=8,selection=8,policy=32,cost=1024,rendezvous=4,worker=2)
        assert tags['start']==[['resolve-start','2','0']] and tags['summary']==[['resolve-summary',arm,'2','8','2','2','0']]
        assert len(tags['courier'])==6
        for r in tags['courier']:
            phase,group,pid,uid,descriptor,retired=map(int,r[1:])
            assert phase in [0,2,3] and group in [0,1] and pid>0 and (uid,descriptor,retired)==(1000,3,1)
            tables['couriers'].append(dict(arm=arm,phase=phase,group=group,pid=pid,uid=uid,view_descriptor=descriptor,successful_exit=retired))
        programs={}
        for r in tags['loaded']:
            role=r[1];phase,group,version,identifier,processed,functions=map(int,r[2:])
            assert processed==(21 if role=='manager' else 14 if role=='shared' else [6,8,18][version])
            assert functions==(1 if role=='manager' else 2)
            programs[(role,phase,group)]=identifier
            tables['programs'].append(dict(arm=arm,role=role,phase=phase,group=group,version=version,program_id=identifier,
                                           verified_instructions=processed,functions=functions))
        assert len(programs)==(9 if arm=='compiled' else 1)
        assert len(tags['load-refusal'])==2
        for group in range(2):
            ident,=[r for r in tags['identity'] if r[1]==str(group)];spawn,=[r for r in tags['spawn'] if r[1]==str(group)]
            worker,=[r for r in tags['worker'] if r[1]==str(group)]
            assert ident[2]==ident[4]==spawn[2]==worker[2] and ident[5:]==['1000','1000','0'] and worker[3:]==['0']
            tables['identities'].append(dict(arm=arm,group=group,pid=ident[2],parent_pid=ident[3],process_group=ident[4],uid=1000,effective_caps=0))
            for test in range(3):
                r,=[r for r in tags['protocol'] if r[1:3]==list(map(str,[group,test]))]
                assert list(map(int,r[3:]))==[-1,[9,1,104][test],1]
                tables['protocol'].append(dict(arm=arm,group=group,test=test,result=-1,error=int(r[4]),descriptor_cleanup_passed=1))
            refusal,=[r for r in tags['load-refusal'] if r[1:3]==['1',str(group)]]
            assert refusal[3]=='3' and int(refusal[4]) in [-13,-22]
            log=read(a.run/arm,f'resolve-candidate-1-{group}.verifier');assert 'invalid mem access' in log
            tables['refusals'].append(dict(arm=arm,phase=1,group=group,version=3,load_error=int(refusal[4]),
                                           raw_verifier=f'resolve-candidate-1-{group}.verifier.gz',scalar_access_rejected=1))
            for phase in range(4):
                desired=3 if phase==1 else 2-group if phase==2 else group+1
                version=group+1 if phase<2 else 2-group;generation=100 if phase<2 else 102
                key=list(map(str,[phase,group]));request,=[r for r in tags['request'] if r[1:3]==key]
                assert int(request[3])>0 and list(map(int,request[4:]))==[desired,100+phase]
                response,=[r for r in tags['response'] if r[1:3]==key]
                service_error,descriptor=map(int,response[3:]);assert service_error==(-int(refusal[4]) if phase==1 else 0) and descriptor==int(phase!=1)
                selected,=[r for r in tags['selection'] if r[1:3]==list(map(str,[group,phase]))]
                requested,effective,gen,program,result,error,applied,shared,flags=map(int,selected[3:])
                assert (requested,effective,gen,applied,flags)==(desired,version,generation,int(phase!=1),phase%2)
                assert result==-1 and error==(service_error if phase==1 else 5) if phase%2 else result>=4 and error==0
                assert program==(programs[('candidate',0 if phase<2 else 2,group)] if arm=='compiled' else 0)
                assert shared==(programs[('shared',-2,-1)] if arm=='compiled' else 0)
                tables['requests'].append(dict(arm=arm,group=group,phase=phase,requested_version=desired,effective_version=effective,
                                               generation=gen,program_id=program,shared_program_id=shared,service_errno=service_error,
                                               reply_descriptor=descriptor,update_result=result,update_errno=error,apply_calls=applied,cloexec=flags))
                for shared in range(2):
                    for aligned in range(2):
                        r,=[r for r in tags['policy'] if r[1:3]==list(map(str,[group,phase])) and r[5:7]==list(map(str,[shared,aligned]))]
                        actual_version,actual_program,actual_shared,actual_aligned,address,actual,passed=map(int,r[3:])
                        assert (actual_version,actual_program,actual_shared,actual_aligned,passed)==(version,program,shared,aligned,1)
                        assert address%65536==(0 if aligned else 4096) and actual==decision(version,shared,address)
                        tables['checks'].append(dict(arm=arm,group=group,phase=phase,version=version,program_id=program,shared=shared,
                                                   aligned=aligned,address=address,result=actual,data_passed=1))
                        selected_samples=[s for s in tags['cost'] if s[1:3]==list(map(str,[group,phase])) and s[5:7]==list(map(str,[shared,aligned]))]
                        assert len(selected_samples)==32 and {int(s[7]) for s in selected_samples}==set(range(32))
                        values=[]
                        for s in selected_samples:
                            assert list(map(int,s[3:7]))==[version,program,shared,aligned]
                            window,sample_address,calls,cycles,total,khz=map(int,s[7:])
                            assert sample_address==address and calls==1024 and total==1024*actual and khz>0
                            value=cycles*1e6/calls/khz;values.append(value)
                            tables['samples'].append(dict(arm=arm,group=group,phase=phase,version=version,program_id=program,
                                                          shared=shared,aligned=aligned,window=window,calls=calls,cycles=cycles,tsc_khz=khz,ns_per_call=value))
                        tables['costs'].append(dict(arm=arm,group=group,phase=phase,version=version,program_id=program,shared=shared,aligned=aligned,
                                                   windows=32,calls_per_window=1024,median_ns_per_call=statistics.median(values),
                                                   max_window_ns_per_call=max(values),extra_version_selection_instructions=0))
        assert len(tags['lifetime'])==(32 if arm=='compiled' else 0)
        for r in tags['lifetime']:
            phase,identifier,present,expected,passed=map(int,r[1:]);assert present==expected and passed==1
            tables['lifetimes'].append(dict(phase=phase,program_id=identifier,present=present,expected=expected,passed=passed))
        for phase in range(4):
            versions=[group+1 if phase<2 else 2-group for group in range(2)];assert versions[0]!=versions[1]
            tables['outcomes'].append(dict(arm=arm,phase=phase,busybox_groups=2,group0_version=versions[0],group1_version=versions[1],
                                           resolve_requests=2,committed_updates=2 if not phase%2 else 0,verifier_refusals=2 if phase==1 else 0,
                                           apply_refusals=2 if phase==3 else 0,actual_split_requests=8,shared_alias_checks=4,
                                           private_cow_checks=4,timed_calls=262144,errors=0))
    for name,data in tables.items():
        with (a.out/('resolve-'+name+'.csv')).open('w',newline='') as stream:
            writer=csv.DictWriter(stream,fieldnames=list(data[0]),lineterminator='\n');writer.writeheader();writer.writerows(data)
        assert (a.out/('resolve-'+name+'.csv')).stat().st_size<=1000000


if __name__=='__main__':main()
