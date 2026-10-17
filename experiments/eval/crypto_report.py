#!/usr/bin/env python3
"""Extract completed crypto controls at the EV-to-WK handoff; no inferred benefit."""
import argparse
from collections import defaultdict
import json
from pathlib import Path
import re
from budget_report import rows,text,write
HERE=Path(__file__).resolve().parent


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--raw',type=Path,required=True);a=p.parse_args()
    data=defaultdict(list);primary=a.raw/'primary';outputs=defaultdict(set)
    for path in [primary/'ordinary/repeat-00'/arm/'summary.json.gz' for arm in ['identical-plain','native-plain']]:
        base=path.parent;arm=base.name;group=str(base.parent.relative_to(primary));key=dict(group=group,arm=arm)
        assert group=='ordinary/repeat-00' and arm in ['native-plain','identical-plain'], 'This reader covers only the EV handoff controls'
        summary=json.loads(text(path));native=arm.startswith('native')
        assert int(text(base/'controller.rc.gz'))==summary['errors']==0 and summary['functions']==339
        command=json.loads(text(base.parent/(arm+'-command.json.gz')));assert '-enable-kvm' in command['argv']
        assert [text(base/('clock-'+part+'.gz')).strip() for part in ['before','after']]==['tsc','tsc']
        entries=rows(base/'entry-bytes.csv.gz');assert all(r['matched']=='1' for r in entries)
        data['completions'].append(dict(**key,native=int(native),functions=339,installed=0 if native else 339,entry_checks=len(entries),errors=0,image_sha256=command['image_sha256']))
        for r in rows(base/'checks.csv.gz'):
            assert r['passed']=='1'
            if not r['check'].startswith('read-native'):data['checks'].append(dict(**key,**r))
        work=rows(base/'workloads.csv.gz');assert len(work)==10 and all(r['rc']=='0' for r in work)
        fixed={}
        for r in work:
            role='native' if native else 'unchanged-copy-'+r['version']
            data['workloads'].append(dict(**key,role=role,**r))
            outputs[r['workload']].add(text(base/('work-'+r['sequence']+'-'+r['workload']+'.log.gz')))
            if r['workload']=='memory-mappings':fixed['extra-'+r['sequence']]=r
        for cases in sorted(base.glob('*-crypto.csv.gz')):
            stem=cases.name.removesuffix('-crypto.csv.gz')
            if stem.startswith('concurrent-extra-'):phase='concurrent';version=''
            elif stem=='recovery-extra':phase='recovery';version='0'
            elif stem.startswith('live-'):phase='before-refusal' if stem.startswith('live-before-') else 'after-refusal';version=stem.split('-')[2]
            else:phase='fixed';version=fixed[stem]['version']
            role='native' if native or version=='0' else 'unchanged-copy-'+version
            cs=rows(cases);assert len(cs)==6 and [int(r['case']) for r in cs]==list(range(6)) and len({r['pid'] for r in cs})==1
            for mode in ['default-locked','explicit-unlock']:
                selected=[r for r in cs if r['mode']==mode]
                assert [int(r['message_bytes']) for r in selected]==[64,1024,16384]
                assert [int(r['counter']) for r in selected]==[4608,9216,13824] and len({r['state_address'] for r in selected})==1
            for r in cs:
                assert r['warm_updates']=='512' and r['updates']=='4096' and r['cow_checks']=='2' and r['authentication_refusals']==r['data_ok']=='1'
                assert int(r['locked_kb'])==(4 if r['mode']=='default-locked' else 0)
                assert int(r['end_ns'])-int(r['begin_ns'])==int(r['duration_ns'])>0
                data['cases'].append(dict(**key,phase=phase,block=stem,version=version,role=role,**r))
            release=rows(base/(stem+'-cleanup.csv.gz'));assert len(release)==2 and {r['pid'] for r in release}=={cs[0]['pid']}
            for r in release:
                assert r['allocations_freed']=='1' and r['remaining_user_page_vmas']==r['final_locked_kb']=='0' and r['counter']=='13824' and r['data_ok']=='1'
                assert r['unlock_zeroed']==('1' if r['mode']=='explicit-unlock' else '-1')
                data['release'].append(dict(**key,phase=phase,block=stem,**r))
            probes=rows(base/(stem+'-access.csv.gz'));assert len(probes)==18 and all(r['passed']=='1' and r['signal'] in ['7','11'] for r in probes)
            assert {(int(r['case']),int(r['probe'])) for r in probes}=={(c,p) for c in range(6) for p in range(3)}
            data['access'].extend(dict(**key,phase=phase,block=stem,**r) for r in probes)
        data['requests'].extend(dict(**key,**r) for r in rows(base/'switch.csv.gz'))
        for loaded in rows(base/'loads.csv.gz'):
            assert loaded['rc']=='0';stem=loaded['function']+('-first' if loaded['version']=='1' else '-second')
            match=re.search(r'processed (\d+) insns \(limit (\d+)\)',text(base/(stem+'.verifier.gz')));assert match
            data['admissions'].append(dict(**key,**loaded,processed_instructions=match[1],instruction_limit=match[2]))
        if not native:
            assert "invalid mem access 'scalar'" in text(base/'faulty-replacement.verifier.gz')
            refused=rows(base/'live-refusal.csv.gz');assert len(refused)==6
            for r in refused:
                assert r['admission_rc']=='-13' and r['before_work_rc']==r['after_work_rc']=='0' and r['reported_state']==r['active_version'] and r['entry_matched']=='1'
                assert "invalid mem access 'scalar'" in text(base/('live-faulty-'+r['active_version']+'-'+r['attempt']+'.verifier.gz'))
                data['refusals'].append(dict(**key,**r))
    assert data['completions'] and all(len(v)==1 for v in outputs.values())
    diagnostic=json.loads(text(a.raw/'diagnostic.json.gz'));data['diagnostic'].append(diagnostic)
    ready=[]
    for c in range(6):
        selected=[r for r in data['cases'] if r['phase']=='fixed' and int(r['case'])==c]
        ready.append(dict(case=c,mode='default-locked' if c<3 else 'explicit-unlock',message_bytes=[64,1024,16384][c%3],native_samples=sum(r['role']=='native' for r in selected),unchanged_copy_samples=sum(r['role'].startswith('unchanged-copy') for r in selected),revised_policy_samples=0,counter_measurement='not executed',benefit='not established'))
    repeated=defaultdict(int)
    for r in data['checks']:repeated[tuple(r.items())]+=1
    data['checks']=[dict(identity,observations=n) for identity,n in repeated.items()]
    for category,name in [('coverage','completions'),('overhead','workloads'),('overhead','cases'),('safety','checks'),('safety','release'),('safety','access'),('safety','admissions'),('safety','refusals'),('safety','diagnostic'),('switching','requests')]:write(HERE/category/('crypto-'+name+'.csv'),data[name])
    write(HERE/'usefulness/crypto-readiness.csv',ready)
    print(json.dumps(dict(state='partial handoff; revised-policy/counter comparison not executed',primary_guests=len(data['completions']),diagnostic_guests=1,fixed_jobs=len(data['workloads']),commands=len(data['cases'])//6,cases=len(data['cases']),warm_pairs=sum(int(r['warm_updates']) for r in data['cases']),measured_pairs=sum(int(r['updates']) for r in data['cases']),cow_checks=sum(int(r['cow_checks']) for r in data['cases']),access_faults=len(data['access']),authentication_refusals=sum(int(r['authentication_refusals']) for r in data['cases']),freed=sum(int(r['allocations_freed']) for r in data['release']),healthy_admissions=len(data['admissions']),entry_checks=sum(r['entry_checks'] for r in data['completions']),active_faulty_refusals=len(data['refusals']),cold_faulty_refusals=sum(not r['native'] for r in data['completions'])),indent=2))


if __name__=='__main__':main()
