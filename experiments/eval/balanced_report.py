#!/usr/bin/env python3
"""Extract balanced repeated selections without treating batches as independent boots."""
import argparse
from collections import defaultdict
import json
import math
from pathlib import Path
import re
from budget_report import rows,text,write,median
HERE=Path(__file__).resolve().parent


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--raw',type=Path,required=True);a=p.parse_args()
    complete=[];checks=[];events=[];batches=[];orders=[];pairs=[];blocks=[];summaries=[];calls=[];refusals=[];refusal_work=[];admissions=[];requests=[];stream_overlap=[];loads=[];jobs=[];methods=[];states=[];access=[];hits=[];misses=[]
    images=set();checksums=defaultdict(set);outputs=defaultdict(set)
    for command in sorted(a.raw.rglob('*-command.json.gz')):
        arm=command.name.removesuffix('-command.json.gz');base=command.parent/arm;parts=command.parent.relative_to(a.raw).parts;mode=parts[0];group='/'.join(parts[1:]);kind=arm.split('-')[0];native=kind=='native';counted=arm.endswith('-counted');key=dict(configuration=mode,group=group,arm=arm,comparison=kind)
        cmd=json.loads(text(command));images.add(cmd['image_sha256']);assert '-enable-kvm'in cmd['argv']
        s=json.loads(text(base/'summary.json.gz'));assert int(text(base/'controller.rc.gz'))==s['errors']==0 and s['functions']==1 and bool(s['native'])==native
        assert [text(base/('clock-'+part+'.gz')).strip()for part in ['before','after']]==['tsc','tsc']
        patch=rows(base/'entry-bytes.csv.gz');assert all(r['matched']=='1'for r in patch)
        complete.append(dict(**key,errors=0,functions=1,installed=int(not native),entry_checks=len(patch)))
        for r in rows(base/'checks.csv.gz'):
            assert r['passed']=='1',(base,r)
            if not r['check'].startswith('read-native'):checks.append(dict(**key,**r))
        es=rows(base/'live-records.csv.gz');assert len({(r['pid'],r['arena'])for r in es})==1 and all(r['data_ok']=='1'for r in es)
        assert es[-1]['label']=='balanced-cleanup'and es[-1]['remaining']=='0'
        assert int(es[-1]['transactions'])==2113536 and int(es[-1]['snapshots'])==1040
        for r in es:
            events.append(dict(**key,**r));checksums[r['label'],r['sequence']].add((r['transactions'],r['snapshots'],r['checksum']))
            if r['label']in ['balanced-warm','balanced-measured','balanced-native-batch']:
                duration=int(r['end_ns'])-int(r['begin_ns']);assert duration>0
                batches.append(dict(**key,kind=r['label'],sequence=r['sequence'],requested_version=r['requested_version'],active_version=r['active_version'],begin_ns=r['begin_ns'],end_ns=r['end_ns'],duration_ns=duration,ns_per_update=duration/16384,transactions=r['transactions'],snapshots=r['snapshots']))
        order=rows(base/'balanced-order.csv.gz');assert len(order)==32 and sorted(int(r['trial'])for r in order)==list(range(32))
        measured={r['sequence']:r for r in batches if all(r[k]==v for k,v in key.items())and r['kind']=='balanced-measured'}
        for r in order:
            assert int(r['block'])==int(r['trial'])//4 and int(r['position'])==int(r['trial'])%4
            assert r['active_version']==('0'if native else r['requested_version'])
            event=measured[r['measured_sequence']];assert event['requested_version']==r['requested_version']and event['active_version']==r['active_version']
            orders.append(dict(**key,**r))
        local_pairs=[]
        for block in range(8):
            os=[r for r in order if int(r['block'])==block];assert [r['requested_version']for r in os]in [['1','2','2','1'],['2','1','1','2']]
            for pair in range(2):
                rs=os[pair*2:pair*2+2];vs={r['requested_version']:measured[r['measured_sequence']]for r in rs}
                one,two=vs['1']['ns_per_update'],vs['2']['ns_per_update'];item=dict(**key,block=block,pair=pair,order=''.join(r['requested_version']for r in rs),slot1_ns_per_update=one,slot2_ns_per_update=two,slot2_over_slot1=two/one);pairs.append(item);local_pairs.append(item)
            ratios=[r['slot2_over_slot1']for r in local_pairs if r['block']==block]
            blocks.append(dict(**key,block=block,order=''.join(r['requested_version']for r in os),geometric_slot2_over_slot1=math.sqrt(ratios[0]*ratios[1])))
        summaries.append(dict(**key,measured_per_slot=16,adjacent_pairs=16,blocks=8,slot1_median_ns_per_update=median([r['ns_per_update']for r in measured.values()if r['requested_version']=='1']),slot2_median_ns_per_update=median([r['ns_per_update']for r in measured.values()if r['requested_version']=='2']),paired_ratio_median=median([r['slot2_over_slot1']for r in local_pairs]),geometric_paired_ratio=math.exp(sum(math.log(r['slot2_over_slot1'])for r in local_pairs)/16),minimum_pair_ratio=min(r['slot2_over_slot1']for r in local_pairs),maximum_pair_ratio=max(r['slot2_over_slot1']for r in local_pairs)))
        method=rows(base/'live-records-sodium-method.csv.gz');assert len(method)==1;m=method[0]
        assert m['mode']==('default-locked'if mode=='locked'else'explicit-unlock')and m['version']=='1.0.18'and m['final_locked_kb']==m['remaining_user_page_vmas']=='0'
        assert int(m['initial_locked_kb'])==(4 if mode=='locked'else 0);methods.append(dict(**key,**m))
        st=rows(base/'live-records-sodium-states.csv.gz');assert all(r['data_ok']=='1'for r in st)and st[-1]['locked_kb']=='0'
        assert all(int(r['locked_kb'])==(4 if mode=='locked'else 0)for r in st[:-1]);states.extend(dict(**key,**r)for r in st)
        ac=rows(base/'live-records-sodium-access.csv.gz');assert len(ac)==6 and all(r['passed']=='1'and r['signal']in ['7','11']for r in ac);access.extend(dict(**key,**r)for r in ac)
        fs=rows(base/'live-records-refusals.csv.gz');assert len(fs)==(0 if native else 2)
        for r in fs:assert int(r['admission_rc'])<0 and r['entry_matched']=='1'and r['active_version']==r['reported_state']
        refusals.extend(dict(**key,**r)for r in fs)
        if not native:
            assert "invalid mem access 'scalar'"in text(base/'faulty-replacement.verifier.gz')
            for version,suffix in [('1','first'),('2','second')]:
                name='is_mergeable_anon_vma-'+suffix;ex=next(r for r in rows(base/(name+'.exports.csv.gz'))if r['function']=='is_mergeable_anon_vma');match=re.search(r'processed (\d+) insns \(limit (\d+)\)',text(base/(name+'.verifier.gz')));assert match
                assert int(ex['jit_bytes'])==(720 if kind=='policy'and version=='2'else 508)
                admissions.append(dict(**key,version=version,jit_bytes=ex['jit_bytes'],processed_instructions=match[1],instruction_limit=match[2]))
            for v in ['1','2']:assert "invalid mem access 'scalar'"in text(base/('balanced-faulty-'+v+'.verifier.gz'))
        loaded=rows(base/'loads.csv.gz');loads.extend(dict(**key,**r)for r in loaded)
        sw=rows(base/'switch.csv.gz');requests.extend(dict(**key,**r)for r in sw)
        stream=next(r for r in es if r['label']=='stream-done')
        for r in sw:
            if r['step'].startswith('loaded-switch-'):
                stream_overlap.append(dict(**key,step=r['step'],from_version=r['from'],to_version=r['to'],request_begin_ns=r['begin_ns'],request_end_ns=r['end_ns'],stream_begin_ns=stream['begin_ns'],stream_end_ns=stream['end_ns'],overlaps_stream=int(int(r['begin_ns'])<int(stream['end_ns'])and int(r['end_ns'])>int(stream['begin_ns']))))
        for r in fs:
            trial=int(r['sequence']);warm=next(x for x in es if x['label']=='balanced-warm'and int(x['sequence'])==1000+trial);measured=next(x for x in es if x['label']=='balanced-measured'and int(x['sequence'])==2000+trial)
            following=min(int(x['begin_ns'])for x in sw if x['operation']in ['1','4']and int(x['begin_ns'])>int(measured['end_ns']))
            assert not [x for x in sw if x['operation']in ['1','4']and int(x['begin_ns'])<int(measured['end_ns'])and int(x['end_ns'])>int(warm['begin_ns'])]
            refusal_work.append(dict(**key,trial=trial,active_version=r['active_version'],admission_rc=r['admission_rc'],warm_begin_ns=warm['begin_ns'],warm_end_ns=warm['end_ns'],measured_begin_ns=measured['begin_ns'],measured_end_ns=measured['end_ns'],next_publication_begin_ns=following,updates_before_next_publication=32768,cow_snapshots_before_next_publication=32))
        work=rows(base/'workloads.csv.gz');assert len(work)==8
        for r in work:
            assert r['rc']=='0';jobs.append(dict(**key,**r));outputs[r['workload']].add(text(base/('work-'+r['sequence']+'-'+r['workload']+'.log.gz')))
        cs=rows(base/'live-records-calls.csv.gz')
        if counted:
            assert len(cs)==130
            for r in cs:
                assert int(r['after'])-int(r['before'])==int(r['calls'])
                assert int(r['calls'])==(0 if mode=='locked'or r['active_version']=='0'or r['observed_version']!=r['active_version']else 32802)
                calls.append(dict(**key,**r))
            hits.extend(dict(**key,**r)for r in rows(base/'hits.csv.gz')if int(r['entries']))
        else:assert not cs
        ms=rows(base/'observer-misses.csv.gz');misses.append(dict(**key,programs=len(ms),recursion_misses=sum(int(r['recursion_misses'])for r in ms)))
    assert len(complete)==16 and len(images)==1 and all(len(v)==1 for v in checksums.values())and all(len(v)==1 for v in outputs.values())
    repeated=defaultdict(int)
    for r in checks:repeated[tuple(r.items())]+=1
    checks=[dict(identity,observations=n)for identity,n in repeated.items()]
    switch_summary=[]
    for identity in complete:
        key={k:identity[k]for k in ['configuration','group','arm','comparison']}
        rs=[r for r in requests if all(r[k]==v for k,v in key.items())]
        for stage,prefix in [('initial','live-record-start'),('loaded','loaded-switch-'),('balanced','balanced-select-')]:
            selected=[r for r in rs if r['step'].startswith(prefix)]
            for category in ['initial','retarget','unchanged']:
                durations=[int(r['duration_ns'])for r in selected if ('initial'if r['from']=='0'else'unchanged'if r['from']==r['to']else'retarget')==category]
                if durations:switch_summary.append(dict(**key,stage=stage,request_kind=category,requests=len(durations),median_ns=median(durations),maximum_ns=max(durations)))
    job_ratios=[]
    for mode,group,name,kind in sorted({(r['configuration'],r['group'],r['workload'],r['comparison'])for r in jobs if r['group'].startswith('ordinary')and r['comparison']!='native'}):
        rs=[r for r in jobs if r['configuration']==mode and r['group']==group and r['workload']==name];native=[int(r['duration_ns'])for r in rs if r['comparison']=='native']
        for version in ['1','2']:
            ds=[int(r['duration_ns'])for r in rs if r['comparison']==kind and r['version']==version]
            job_ratios.append(dict(configuration=mode,group=group,comparison=kind,workload=name,version=version,native_samples=len(native),compiled_samples=len(ds),native_median_ns=median(native),compiled_ns=median(ds),compiled_over_native=median(ds)/median(native)))
    tables=[('usefulness','events',events),('usefulness','batches',batches),('usefulness','order',orders),('usefulness','pairs',pairs),('usefulness','blocks',blocks),('usefulness','summary',summaries),('usefulness','method',methods),('usefulness','states',states),('coverage','calls',calls),('coverage','hits',hits),('coverage','misses',misses),('overhead','workloads',jobs),('overhead','job-ratios',job_ratios),('switching','requests',requests),('switching','summary',switch_summary),('switching','stream-overlap',stream_overlap),('switching','loads',loads),('switching','refusal-work-order',refusal_work),('safety','completions',complete),('safety','checks',checks),('safety','refusals',refusals),('safety','admissions',admissions),('safety','access',access)]
    for category,suffix,data in tables:write(HERE/category/('balanced-'+suffix+'.csv'),data)
    print(json.dumps(dict(image_sha256=next(iter(images)),guests=len(complete),jobs=len(jobs),transactions=2113536*len(complete),cow_snapshots=1040*len(complete),access_faults=len(access),active_refusals=len(refusals),entry_checks=sum(r['entry_checks']for r in complete),summaries=summaries,observer_misses=misses),indent=2))


if __name__=='__main__':main()
