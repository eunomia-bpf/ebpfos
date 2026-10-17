#!/usr/bin/env python3
"""Derive nested access across migration closure and compare separate native/JIT KVM runs."""
import argparse
import csv
import gzip
import io
import re
from pathlib import Path

HERE=Path(__file__).resolve().parent
POLICIES=('no_migration','reacquire_after_close','borrow_outer_access','return_before_close')
PHASES=('initialized','outer_held','early_closed','early_late_call','outer_returned',
        'late_closed','late_call','copy_finished','following_read','following_write','final_read')
REPORT=('operation','execution_cpu','returned','version_seen','claims','claim_previous','claim_won',
        'copies','publish_previous','access_previous','access_won','access_released','write_offset',
        'access_release_previous','selected_version','nested_calls','nested_seen','nested_before','nested_return',
        'nested_reserved','nested_released','nested_release_previous','nested_borrowed','nested_rejected',
        'outer_first_before','outer_first_return','writes','write_before','write_return','reads','read_value',
        'read_return','deferred','release_calls')

def text(path):
    return gzip.decompress(path.read_bytes()).decode()

def rows(path):
    return list(csv.DictReader(io.StringIO(text(path))))

def equal(row, expected):
    assert row=={k:str(v) for k,v in expected.items()},(row,expected)

def write(path, records):
    with path.open('w',newline='') as stream:
        writer=csv.DictWriter(stream,fieldnames=list(records[0]),lineterminator='\n')
        writer.writeheader();writer.writerows(records)
    assert path.stat().st_size<=1_000_000

def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('--run',type=Path,required=True)
    parser.add_argument('--failed-run',type=Path,required=True)
    parser.add_argument('--out',type=Path,default=HERE)
    args=parser.parse_args()
    output={k:[] for k in ('cases','stages','reports','summary','attempts','admission','maps','layouts')}
    compared={}
    for mode in ('native','compiled'):
        raw=args.run/mode
        assert text(raw/'control.rc.gz').strip()=='0'
        assert rows(raw/'verdict.csv.gz')==[dict(failures='0',recursion_misses='0',source_entries='464')]
        cases,stages,reports=[rows(raw/(name+'.csv.gz')) for name in ('cases','stages','reports')]
        assert len(cases)==64 and len(stages)==704 and len(reports)==128
        for policy,label in enumerate(POLICIES):
            wrong=policy==1;borrow=policy==2;migration=int(bool(policy));early=policy in (1,2)
            own_nested=int(policy in (0,3))
            cohort=[r for r in cases if r['policy']==label];assert len(cohort)==16
            for trial,row in enumerate(cohort):
                initial,marker=100+13*trial,1000+17*trial
                delta=(1,3,7,19)[trial%4];nested_delta,following,bias=delta+2,delta+4,delta+13
                c1=initial+delta;c2=c1 if wrong else c1+nested_delta;final=c2+following
                equal(row,dict(mode=mode,policy=label,trial=trial,initial_counter=initial,initial_marker=marker,
                    outer_delta=delta,nested_delta=nested_delta,following_delta=following,bias=bias,
                    held_tag=4,held_caller_done=0,early_close_return=4 if early else 0,early_close_won=int(early),
                    early_late_return=16 if early else 0,early_word0=c1,early_word1=marker,early_tag=5 if early else 4,
                    outer_return=16 if wrong else c2,outer_first_before=initial,outer_first_return=c1,
                    outer_access_previous=0,outer_access_won=1,outer_release_previous=5 if early else 4,
                    outer_access_released=1,nested_calls=1,nested_seen=5 if early else 4,nested_before=0 if wrong else c1,
                    nested_return=16 if wrong else c2,nested_reserved=own_nested,nested_released=own_nested,
                    nested_release_previous=8*own_nested,nested_borrowed=int(borrow),nested_rejected=int(wrong),
                    late_close_return=0,late_close_won=int(policy==3),late_writer_return=16 if policy==3 else 0,
                    copy_return=migration,before_read_value=c2,before_read_return=c2+bias,
                    following_write_before=c2,following_write_return=final,final_read_value=final,final_read_return=final+bias,
                    final_counter=final,final_marker=marker,final_sum=c1+(0 if wrong else c2)+final,
                    final_calls=2 if wrong else 3,final_tag=2*migration,claims=migration,copies=migration,
                    writes=2 if wrong else 3,reads=2,deferred=int(wrong)+migration,
                    access_releases=2+own_nested,releases=1,reached=1,release=1,done=1,timeouts=0,
                    source_entries=8 if policy else 5,errors=0))
                selected=[r for r in stages if (r['policy'],int(r['trial']))==(label,trial)]
                assert [r['phase'] for r in selected]==list(PHASES)
                for phase,name in enumerate(PHASES):
                    counter=initial if phase==0 else c1 if phase<4 else c2 if phase<9 else final
                    ready=bool(policy and phase>=7)
                    word0,word1=(marker,counter) if ready else (counter,marker)
                    tag=2 if ready else 0 if phase==0 else 4 if phase==1 else (5 if early else 4) if phase in (2,3) else (1 if early else 0) if phase==4 else migration
                    sum_value=0 if phase==0 else c1 if phase<4 else c1+(0 if wrong else c2)+(final if phase>=9 else 0)
                    calls=0 if phase==0 else 1 if phase<4 else (2 if wrong else 3) if phase>=9 else (1 if wrong else 2)
                    equal(selected[phase],dict(mode=mode,policy=label,trial=trial,phase=name,word0=word0,word1=word1,
                        sum=sum_value,calls=calls,version=tag,reached=int(phase>=1),release=int(phase>=4),
                        done=int(phase>=4),timeouts=0,caller_done=int(phase>=4)))
                selected_reports=[r for r in reports if (r['policy'],int(r['trial']))==(label,trial)]
                assert [r['actor'] for r in selected_reports]==['0','1']
                owner=dict.fromkeys(REPORT,0)
                owner.update(operation=6,execution_cpu=2,returned=16 if wrong else c2,access_won=1,access_released=1,
                    access_release_previous=5 if early else 4,nested_calls=1,nested_seen=5 if early else 4,
                    nested_before=0 if wrong else c1,nested_return=16 if wrong else c2,nested_reserved=own_nested,
                    nested_released=own_nested,nested_release_previous=8*own_nested,nested_borrowed=int(borrow),
                    nested_rejected=int(wrong),outer_first_before=initial,outer_first_return=c1,
                    writes=1 if wrong else 2,write_before=initial,write_return=c1,deferred=int(wrong))
                reader=dict.fromkeys(REPORT,0)
                reader.update(operation=3,execution_cpu=1,returned=final+bias,version_seen=2*migration,
                    claims=migration,claim_previous=4 if early else 0,claim_won=migration,copies=migration,
                    publish_previous=migration,access_previous=2*migration,access_won=1,access_released=1,
                    write_offset=8*migration,access_release_previous=6 if policy else 4,selected_version=2*migration,
                    writes=1,write_before=c2,write_return=final,reads=2,read_value=final,read_return=final+bias,
                    deferred=migration,release_calls=1)
                for actor,report in enumerate((owner,reader)):
                    equal(selected_reports[actor],dict(mode=mode,policy=label,trial=trial,actor=actor,**report))
            output['summary'].append(dict(run=args.run.name,mode=mode,policy=label,trials=16,
                source_entries=128 if policy else 80,outer_calls=16,nested_calls=16,nested_updates=0 if wrong else 16,
                nested_reservations=16*own_nested,nested_borrows=16 if borrow else 0,nested_rejections=16 if wrong else 0,
                fresh_writes=16,late_write_attempts=16*migration,late_write_rejections=16*migration,
                single_field_reads=32,closures=16*migration,migrations=16*migration,held_outer_calls=16,
                access_reservations=16*(2+own_nested),access_releases=16*(2+own_nested),
                wrong_outer_returns=16 if wrong else 0,wrong_following_reads=16 if wrong else 0,
                wrong_final_counters=16 if wrong else 0,wrong_final_markers=0,wrong_sums=16 if wrong else 0,
                final_states_matching_baseline=0 if wrong else 16,timeouts=0,errors=0))
        baseline={r['trial']:r for r in cases if r['policy']=='no_migration'}
        for row in cases:
            ref=baseline[row['trial']]
            for field in ('outer_return','nested_before','nested_return','before_read_value','before_read_return',
                          'following_write_before','following_write_return','final_read_value','final_read_return',
                          'final_counter','final_sum','final_calls'):
                assert (row[field]!=ref[field])==(row['policy']=='reacquire_after_close'),(row,field)
            for field in ('outer_first_before','outer_first_return','final_marker'):
                assert row[field]==ref[field],(row,field)
        compared[mode]=[[{k:v for k,v in r.items() if k!='mode'} for r in data] for data in (cases,stages,reports)]
        for name,data in (('cases',cases),('stages',stages),('reports',reports)):
            output[name].extend(dict(run=args.run.name,**r) for r in data)
        output['attempts'].append(dict(run=args.run.name,mode=mode,status='completed_and_extracted',controller_rc=0,
            trials=64,shared_snapshots=704,actor_reports=128,source_entries=464,successful_loads=64 if mode=='compiled' else 0,failed_loads=0,load_errno=0,
            outer_calls=64,nested_calls=64,nested_updates=48,nested_reservations=32,nested_borrows=16,
            nested_rejections=16,fresh_writes=64,late_write_attempts=48,late_write_rejections=48,
            single_field_reads=128,closures=48,migrations=48,access_reservations=160,access_releases=160,
            held_outer_calls=64,wrong_final_counters=16,timeouts=0,recursion_misses=0,errors=0))
    assert compared['native']==compared['compiled']
    raw=args.run/'compiled'
    for path in sorted(raw.glob('*-admission.csv.gz')):
        program=path.name.removesuffix('-admission.csv.gz')
        assert rows(path)==[dict(error='0')]
        log=text(raw/(program+'-verifier.log.gz'))
        match=re.search(r'processed (\d+) insns \(limit (\d+)\).*total_states (\d+) peak_states (\d+)',log)
        assert match and match[2]=='1000000' and len(log.encode())<16*1024*1024-1
        sizes=rows(raw/(program+'-program.csv.gz'));assert len(sizes)==1 and int(sizes[0]['jit_bytes'])>0
        assert len(gzip.decompress((raw/(program+'-jit.bin.gz')).read_bytes()))==int(sizes[0]['jit_bytes'])
        assert len(gzip.decompress((raw/(program+'-translated.bin.gz')).read_bytes()))==8*int(sizes[0]['instructions'])
        lengths=rows(raw/(program+'-lengths.csv.gz'))
        assert sum(int(r['bytes']) for r in lengths)==int(sizes[0]['jit_bytes'])
        output['admission'].append(dict(run=args.run.name,program=program,error=0,processed=match[1],
            work_limit=match[2],total_states=match[3],peak_states=match[4],log_bytes=len(log.encode()),**sizes[0]))
    assert len(output['admission'])==64
    maps,layouts=rows(raw/'maps.csv.gz'),rows(raw/'layouts.csv.gz')
    assert len(maps)==192 and len(layouts)==64*(9+len(REPORT))
    records=dict(shared_state=('word0','word1','sum','calls','version'),
                 hold_control=('reached','release','done','timeouts'),observations=REPORT)
    for program in {r['program'] for r in maps}:
        selected=[r for r in maps if r['program']==program]
        assert {r['map']:tuple(int(r[k]) for k in ('type','key_bytes','value_bytes','max_entries')) for r in selected}==dict(state=(2,4,40,1),hold=(2,4,32,1),report=(2,4,8*len(REPORT),2))
        assert len(selected)==3 and len({r['id'] for r in selected})==3 and all(int(r['id'])>0 for r in selected)
        for record,fields in records.items():
            members=[r for r in layouts if r['program']==program and r['record']==record]
            assert len(members)==len(fields)
            assert {r['member']:int(r['offset']) for r in members}=={f:8*i for i,f in enumerate(fields)}
            assert all(int(r['record_bytes'])==8*len(fields) and r['member_bytes']=='8' for r in members)
    output['maps']=[dict(run=args.run.name,**r) for r in maps]
    unique={tuple((k,v) for k,v in r.items() if k!='program') for r in layouts};assert len(unique)==9+len(REPORT)
    output['layouts']=[dict(run=args.run.name,programs=64,**dict(r)) for r in sorted(unique)]
    failed=args.failed_run
    assert text(failed/'native/control.rc.gz').strip()=='0'
    assert rows(failed/'native/verdict.csv.gz')==[dict(failures='0',recursion_misses='0',source_entries='464')]
    for name in ('cases','stages','reports'):
        assert rows(failed/'native'/(name+'.csv.gz'))==rows(args.run/'native'/(name+'.csv.gz'))
    assert text(failed/'compiled/control.rc.gz').strip()=='3'
    assert rows(failed/'compiled/base-0-0-admission.csv.gz')==[dict(error='-13')]
    failed_log=text(failed/'compiled/base-0-0-verifier.log.gz')
    assert 'R5 bitwise operator &= on pointer prohibited' in failed_log
    assert 'processed 314 insns (limit 1000000)' in failed_log
    assert len(failed_log.encode())<16*1024*1024-1
    for name in ('cases','stages','reports'):
        assert rows(failed/'compiled'/(name+'.csv.gz'))==[]
    earlier_native=dict(output['attempts'][0],run=failed.name,status='completed_before_bpf_refusal')
    earlier_compiled={k:0 if isinstance(v,int) else v for k,v in output['attempts'][1].items()}
    earlier_compiled.update(run=failed.name,status='load_rejected_pointer_mask',controller_rc=3,failed_loads=1,load_errno=-13)
    output['attempts']=[earlier_native,earlier_compiled,*output['attempts']]
    for name,records in output.items():write(args.out/(name+'.csv'),records)
    print('128 trials / 1408 snapshots / 256 reports match native/JIT; per guest 16 nested reacquisitions reject after closure and leave a partial update; 16 borrowed outer reservations and 16 return-first controls preserve original history; 48 independent late callers reject; 64 stock admissions.')

if __name__=='__main__':main()
