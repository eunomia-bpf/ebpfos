#!/usr/bin/env python3
"""Extract procfs credential outcomes and width-correct permission returns."""
import argparse
from collections import defaultdict
import json
from pathlib import Path
import re
from budget_report import rows,text,write,median,percentile
HERE=Path(__file__).resolve().parent


def expected_return(c,level):
    if int(c['hidepid'])!=4 and (int(c['hidepid'])<level or int(c['group_override'])):return 1
    return int(c['caller_uid']=='0'or(c['caller_uid']==c['target_uid']and c['target_dumpable']=='1'))


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--raw',type=Path,required=True);a=p.parse_args()
    complete=[];checks=[];jobs=[];cases=[];loads=[];requests=[];admissions=[];hits=[];decisions=[];attachments=[];misses=[];counter_attempts=[];request_io=[]
    images=set();outputs=defaultdict(set);policy={}
    for command in sorted(a.raw.rglob('*-command.json.gz')):
        arm=command.name.removesuffix('-command.json.gz');base=command.parent/arm;group=str(command.parent.relative_to(a.raw));scope='initial-counter'if group.startswith('initial-counter-attempt/')else'primary';key=dict(scope=scope,group=group,arm=arm)
        cmd=json.loads(text(command));images.add(cmd['image_sha256']);assert '-enable-kvm'in cmd['argv']
        s=json.loads(text(base/'summary.json.gz'));assert int(text(base/'controller.rc.gz'))==s['errors']==0 and s['functions']==1 and bool(s['native'])==arm.startswith('native')
        assert [text(base/('clock-'+part+'.gz')).strip()for part in ['before','after']]==['tsc','tsc']
        patches=rows(base/'entry-bytes.csv.gz');assert all(r['matched']=='1'and None not in r for r in patches)
        complete.append(dict(**key,functions=1,installed=0 if s['native']else 1,errors=0,entry_checks=len(patches)))
        for r in rows(base/'checks.csv.gz'):
            assert r['passed']=='1',(base,r)
            if not r['check'].startswith('read-native'):checks.append(dict(**key,**r))
        loaded=rows(base/'loads.csv.gz');loads.extend(dict(**key,**r)for r in loaded)
        changes=rows(base/'switch.csv.gz');requests.extend(dict(**key,**r)for r in changes)
        work=rows(base/'workloads.csv.gz');assert len(work)==10
        fixed={}
        for r in work:
            assert r['rc']=='0';r=dict(r);source=r['workload'];r['workload']='proc-permissions'if source=='memory-mappings'else source
            jobs.append(dict(**key,**r));outputs[r['workload']].add(text(base/('work-'+r['sequence']+'-'+source+'.log.gz')))
            if source=='memory-mappings':fixed['extra-'+r['sequence']]=r
        local=[]
        for path in sorted(base.glob('*-proc.csv.gz')):
            stem=path.name.removesuffix('-proc.csv.gz')
            if stem.startswith('concurrent-extra-'):phase='concurrent';sequence='';version=''
            elif stem=='recovery-extra':phase='recovery';sequence='';version='0'
            else:phase='fixed';job=fixed[stem];sequence=job['sequence'];version=job['version']
            data=rows(path);assert len(data)==16 and sorted(int(r['case'])for r in data)==list(range(16))
            assert len({r['target_pid']for r in data})==2
            for r in data:
                assert r['error']=='0'and r['observed_errno']==r['expected_errno']and r['attempts']=='8192'
                assert int(r['successes'])==int(r['data_checks'])==(8192 if r['expected_errno']=='0'else 0)
                assert int(r['end_ns'])-int(r['begin_ns'])==int(r['duration_ns'])>0
                fields={k:r[k]for k in ['case','name','hidepid','caller_uid','target_uid','target_dumpable','group_override','expected_errno']}
                if r['case']in policy:assert policy[r['case']]==fields
                policy[r['case']]=fields
                row=dict(**key,phase=phase,block=stem,sequence=sequence,version=version,**r);cases.append(row);local.append(row)
        assert len([r for r in local if r['phase']=='fixed'])==32
        assert len([r for r in local if r['phase']=='recovery'])==(0 if s['native']else 16)
        for w in changes:
            if not w['step'].startswith('loaded-switch-'):continue
            overlap=[r for r in local if r['phase']=='concurrent'and int(r['begin_ns'])<int(w['end_ns'])and int(r['end_ns'])>int(w['begin_ns'])]
            request_io.append(dict(**key,step=w['step'],from_version=w['from'],to_version=w['to'],begin_ns=w['begin_ns'],end_ns=w['end_ns'],overlapping_case_loops=len(overlap)))
        if not s['native']:
            assert "invalid mem access 'scalar'"in text(base/'invalid.verifier.gz')and "prog 'invalid': BPF program load failed: -EACCES"in text(base/'controller.log.gz')
            stale=next(r for r in changes if r['step']=='stale-update');assert stale['result']=='-116'and stale['state']=='2'
            for version,suffix in [('1','first'),('2','second')]:
                stem='has_pid_permissions-'+suffix;export=next(r for r in rows(base/(stem+'.exports.csv.gz'))if r['function']=='has_pid_permissions')
                match=re.search(r'processed (\d+) insns \(limit (\d+)\)',text(base/(stem+'.verifier.gz')));assert match
                admissions.append(dict(**key,version=version,jit_bytes=export['jit_bytes'],processed_instructions=match[1],instruction_limit=match[2]))
        attached=rows(base/'count-attachments.csv.gz');miss=rows(base/'observer-misses.csv.gz')
        assert all(r['rc']=='0'for r in attached);attachments.extend(dict(**key,**r)for r in attached)
        misses.append(dict(**key,programs=len(miss),recursion_misses=sum(int(r['recursion_misses'])for r in miss)))
        if arm.endswith('-counted'):
            assert len(attached)==(1 if s['native']else 2)
            hs=rows(base/'hits.csv.gz');entry_total=sum(int(r['entries'])for r in hs)
            for r in hs:
                if int(r['entries']):hits.append(dict(**key,**r))
            ds=rows(base/'decisions.csv.gz');return_total=sum(int(r['entries'])for r in ds);upper_total=0
            if scope=='primary':
                assert entry_total==return_total
                for r in ds:
                    count=int(r['entries'])
                    if not count:continue
                    value=int(r['key']);encoding=value%4;value//=4;level=value%8;value//=8;case=value%16;value//=16;slot=value%2;phase=value//2
                    result=encoding%2;upper=encoding//2;upper_total+=upper*count;c=policy[str(case)]
                    want=expected_return(c,level);assert result==want,(base,case,level,result,want)
                    decisions.append(dict(**key,version=0 if s['native']else slot+1,phase=phase,case=case,name=c['name'],level=level,returned_true=result,upper_bits_present=upper,expected_return=want,cpu=r['cpu'],calls=count))
            else:assert return_total<entry_total
            counter_attempts.append(dict(**key,entries=entry_total,decisions=return_total,unrecorded_returns=entry_total-return_total,upper_bits_present=upper_total if scope=='primary'else'',width_correct=int(scope=='primary')))
    assert len(complete)==8 and sum(r['scope']=='primary'for r in complete)==6 and len(images)==1 and len(policy)==16
    for name,values in outputs.items():assert len(values)==1,(name,'native/compiled outputs differ')
    ratios=[]
    for group,case in sorted({(r['group'],r['case'])for r in cases if r['scope']=='primary'and r['group'].startswith('ordinary')and r['phase']=='fixed'}):
        rs=[r for r in cases if r['scope']=='primary'and r['group']==group and r['case']==case and r['phase']=='fixed'];native=[float(r['ns_per_attempt'])for r in rs if r['version']=='0']
        for version in ['1','2']:
            values=[float(r['ns_per_attempt'])for r in rs if r['version']==version]
            ratios.append(dict(group=group,case=case,name=rs[0]['name'],version=version,native_samples=len(native),compiled_samples=len(values),native_ns_per_attempt=median(native),compiled_ns_per_attempt=median(values),compiled_over_native=median(values)/median(native)))
    job_ratios=[]
    for group,name in sorted({(r['group'],r['workload'])for r in jobs if r['scope']=='primary'and r['group'].startswith('ordinary')}):
        rs=[r for r in jobs if r['group']==group and r['workload']==name];native=[int(r['duration_ns'])for r in rs if r['version']=='0']
        for version in ['1','2']:
            ds=[int(r['duration_ns'])for r in rs if r['version']==version];job_ratios.append(dict(group=group,workload=name,version=version,native_samples=len(native),compiled_samples=len(ds),native_median_ns=median(native),compiled_ns=median(ds),compiled_over_native=median(ds)/median(native)))
    coverage=[]
    for case in sorted(policy,key=int):
        values={}
        for version in [0,1,2]:
            rs=[r for r in decisions if r['case']==int(case)and r['version']==version and r['phase']==2]
            values[('native'if version==0 else'first'if version==1 else'second')+'_fixed_calls']=sum(r['calls']for r in rs)
            assert rs,(case,version,'not observed')
        coverage.append(dict(**policy[case],**values))
    repeated=defaultdict(int)
    for r in checks:repeated[tuple(r.items())]+=1
    checks=[dict(identity,observations=count)for identity,count in repeated.items()]
    for cat,suffix,data in [('safety','completions',complete),('safety','checks',checks),('safety','cases',cases),('safety','admissions',admissions),('coverage','policies',coverage),('coverage','decisions',decisions),('coverage','counter-attempts',counter_attempts),('coverage','hits',hits),('coverage','attachments',attachments),('coverage','misses',misses),('overhead','workloads',jobs),('overhead','case-ratios',ratios),('overhead','job-ratios',job_ratios),('switching','requests',requests),('switching','loads',loads),('switching','overlap',request_io)]:write(HERE/cat/('proc-'+suffix+'.csv'),data)
    primary=[r for r in cases if r['scope']=='primary']
    print(json.dumps(dict(image_sha256=next(iter(images)),completions=complete,jobs=len(jobs),primary_jobs=sum(r['scope']=='primary'for r in jobs),cases=len(cases),attempts=sum(int(r['attempts'])for r in cases),primary_attempts=sum(int(r['attempts'])for r in primary),primary_successes=sum(int(r['successes'])for r in primary),entry_checks=sum(r['entry_checks']for r in complete),policies=coverage,counter_attempts=counter_attempts,primary_decisions=sum(r['calls']for r in decisions),upper_bit_returns=sum(r['calls']for r in decisions if r['upper_bits_present']),overlapping_primary_requests=sum(r['overlapping_case_loops']>0 for r in request_io if r['scope']=='primary'),primary_loaded_requests=sum(r['scope']=='primary'for r in request_io),ratios=ratios,job_ratios=job_ratios,observer_misses=misses),indent=2))


if __name__=='__main__':main()
