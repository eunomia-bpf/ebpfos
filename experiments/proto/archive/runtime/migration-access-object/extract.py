#!/usr/bin/env python3
"""Derive reservations on two distinct objects and compare separate native/JIT KVM runs."""
import argparse
import csv
import gzip
import io
import re
from pathlib import Path

HERE=Path(__file__).resolve().parent
POLICIES=('no_migration','borrow_other_object','reserve_target_object','return_before_target_close')
PHASES=('initialized','outer_held','early_closed','early_late_call','early_copy','outer_returned',
        'late_closed','late_call','copy_finished','following_read','following_write','final_read')
REPORT=('operation','execution_cpu','returned','version_seen','claims','claim_previous','claim_won',
        'copies','publish_previous','access_previous','access_won','access_released','write_offset',
        'access_release_previous','selected_version','target_previous','target_reserved','target_release_previous',
        'target_released','target_selected_version','target_offset','outer_first_before','outer_first_return',
        'nested_calls','nested_before','nested_return','writes','write_before','write_return','reads','read_value',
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
    parser.add_argument('--out',type=Path,default=HERE)
    args=parser.parse_args()
    output={k:[] for k in ('cases','stages','reports','summary','attempts','admission','maps','layouts')}
    compared={}
    for mode in ('native','compiled'):
        raw=args.run/mode
        assert text(raw/'control.rc.gz').strip()=='0'
        assert rows(raw/'verdict.csv.gz')==[dict(failures='0',recursion_misses='0',source_entries='480')]
        cases,stages,reports=[rows(raw/(name+'.csv.gz')) for name in ('cases','stages','reports')]
        assert len(cases)==64 and len(stages)==1536 and len(reports)==128
        for policy,label in enumerate(POLICIES):
            wrong=policy==1;migration=int(bool(policy));early=policy in (1,2);reserved=policy in (0,2)
            cohort=[r for r in cases if r['policy']==label];assert len(cohort)==16
            for trial,row in enumerate(cohort):
                a,am,b,bm=20+11*trial,2000+19*trial,100+13*trial,1000+17*trial
                delta=(1,3,7,19)[trial%4];nested_delta,following,bias=delta+2,delta+4,delta+13
                a1=a+delta;b1=b+nested_delta;nested_value=bm+nested_delta if wrong else b1
                final=(b if wrong else b1)+following
                equal(row,dict(mode=mode,policy=label,trial=trial,initial_outer_counter=a,initial_outer_marker=am,
                    initial_target_counter=b,initial_target_marker=bm,outer_delta=delta,nested_delta=nested_delta,
                    following_delta=following,bias=bias,held_outer_tag=4,held_target_tag=4 if reserved else 0,
                    held_caller_done=0,early_close_return=4 if policy==2 else 0,early_close_won=int(early),
                    early_late_return=16 if early else 0,early_copy_return=1 if wrong else 16 if policy==2 else 0,
                    early_target_word0=bm if wrong else b,early_target_word1=b if wrong else bm,
                    early_target_tag=2 if wrong else 5 if policy==2 else 4 if reserved else 0,
                    early_outer_tag=4,early_caller_done=0,outer_return=nested_value,outer_first_before=a,
                    outer_first_return=a1,outer_access_previous=0,outer_access_won=1,outer_release_previous=4,
                    outer_access_released=1,target_previous=0,target_reserved=int(reserved),
                    target_release_previous=5 if policy==2 else 4 if policy==0 else 0,target_released=int(reserved),
                    target_selected_version=0,target_offset=0,nested_calls=1,nested_before=bm if wrong else b,
                    nested_return=nested_value,late_close_return=0,late_close_won=int(policy==3),
                    late_writer_return=16 if policy==3 else 0,following_copy_return=int(policy in (2,3)),
                    before_read_value=b if wrong else b1,before_read_return=(b if wrong else b1)+bias,
                    following_write_before=b if wrong else b1,following_write_return=final,
                    final_read_value=final,final_read_return=final+bias,final_outer_counter=a1,final_outer_marker=am,
                    final_outer_sum=a1,final_outer_calls=1,final_outer_tag=0,final_target_counter=final,
                    final_target_marker=bm+nested_delta if wrong else bm,final_target_sum=nested_value+final,
                    final_target_calls=2,final_target_tag=2*migration,claims=migration,copies=migration,writes=3,reads=2,
                    deferred=2 if policy==2 else migration,access_releases=3 if reserved else 2,releases=1,
                    reached=1,release=1,done=1,timeouts=0,source_entries=9 if policy==2 else 8 if policy else 5,errors=0))
                selected=[r for r in stages if (r['policy'],int(r['trial']))==(label,trial)]
                assert [(r['phase'],int(r['object'])) for r in selected]==[(p,o) for p in PHASES for o in (0,1)]
                for phase,name in enumerate(PHASES):
                    for object in (0,1):
                        if object==0:
                            counter=a1 if phase>=1 else a;marker=am;word0,word1=counter,marker
                            sum_value=a1 if phase>=1 else 0;calls=int(phase>=1);tag=4 if 1<=phase<5 else 0
                        else:
                            counter=b if phase<5 or wrong else b1
                            if phase>=10:counter=final
                            marker=bm+nested_delta if wrong and phase>=5 else bm
                            ready=(wrong and phase>=4) or (policy in (2,3) and phase>=8)
                            word0,word1=(marker,counter) if ready else (counter,marker)
                            sum_value=0 if phase<5 else nested_value+(final if phase>=10 else 0)
                            calls=0 if phase<5 else 2 if phase>=10 else 1
                            if ready:tag=2
                            elif phase==0:tag=0
                            elif phase==1:tag=4 if reserved else 0
                            elif phase in (2,3,4):tag=5 if policy==2 else 1 if wrong else 4 if reserved else 0
                            elif phase==5:tag=1 if policy==2 else 0
                            else:tag=migration
                        equal(selected[2*phase+object],dict(mode=mode,policy=label,trial=trial,phase=name,object=object,
                            word0=word0,word1=word1,sum=sum_value,calls=calls,version=tag,reached=int(phase>=1),
                            release=int(phase>=5),done=int(phase>=5),timeouts=0,caller_done=int(phase>=5)))
                selected_reports=[r for r in reports if (r['policy'],int(r['trial']))==(label,trial)]
                assert [r['actor'] for r in selected_reports]==['0','1']
                owner=dict.fromkeys(REPORT,0)
                owner.update(operation=6,execution_cpu=2,returned=nested_value,access_won=1,access_released=1,
                    access_release_previous=4,target_reserved=int(reserved),
                    target_release_previous=5 if policy==2 else 4 if policy==0 else 0,target_released=int(reserved),
                    outer_first_before=a,outer_first_return=a1,nested_calls=1,nested_before=bm if wrong else b,
                    nested_return=nested_value,writes=2,write_before=a,write_return=a1)
                reader=dict.fromkeys(REPORT,0)
                reader.update(operation=3,execution_cpu=1,returned=final+bias,version_seen=2*migration,
                    claims=migration,claim_previous=4 if policy==2 else 0,claim_won=migration,copies=migration,
                    publish_previous=migration,access_previous=2*migration,access_won=1,access_released=1,
                    write_offset=8*migration,access_release_previous=6 if policy else 4,selected_version=2*migration,
                    writes=1,write_before=b if wrong else b1,write_return=final,reads=2,read_value=final,
                    read_return=final+bias,deferred=2 if policy==2 else migration,release_calls=1)
                for actor,report in enumerate((owner,reader)):
                    equal(selected_reports[actor],dict(mode=mode,policy=label,trial=trial,actor=actor,**report))
            output['summary'].append(dict(run=args.run.name,mode=mode,policy=label,trials=16,
                source_entries=144 if policy==2 else 128 if policy else 80,outer_calls=16,nested_calls=16,
                target_reservations=16 if reserved else 0,outer_reservations=16,fresh_target_writes=16,
                late_write_attempts=16*migration,late_write_rejections=16*migration,reads=32,
                closures=16*migration,copy_attempts=32 if policy==2 else 16*migration,
                copies_rejected_while_target_active=16 if policy==2 else 0,migrations=16*migration,
                migrations_while_other_object_reserved=16 if wrong else 0,held_outer_calls=16,
                access_reservations=16*(3 if reserved else 2),access_releases=16*(3 if reserved else 2),
                wrong_outer_returns=16 if wrong else 0,wrong_target_reads=16 if wrong else 0,
                wrong_final_target_counters=16 if wrong else 0,wrong_final_target_markers=16 if wrong else 0,
                wrong_target_sums=16 if wrong else 0,wrong_outer_states=0,
                target_states_matching_baseline=0 if wrong else 16,timeouts=0,errors=0))
        baseline={r['trial']:r for r in cases if r['policy']=='no_migration'}
        for row in cases:
            ref=baseline[row['trial']]
            for field in ('outer_return','nested_before','nested_return','before_read_value','before_read_return',
                          'following_write_before','following_write_return','final_read_value','final_read_return',
                          'final_target_counter','final_target_marker','final_target_sum'):
                assert (row[field]!=ref[field])==(row['policy']=='borrow_other_object'),(row,field)
            for field in ('outer_first_before','outer_first_return','final_outer_counter','final_outer_marker',
                          'final_outer_sum','final_outer_calls','final_outer_tag','final_target_calls'):
                assert row[field]==ref[field],(row,field)
        compared[mode]=[[{k:v for k,v in r.items() if k!='mode'} for r in data] for data in (cases,stages,reports)]
        for name,data in (('cases',cases),('stages',stages),('reports',reports)):
            output[name].extend(dict(run=args.run.name,**r) for r in data)
        output['attempts'].append(dict(run=args.run.name,mode=mode,status='completed_and_extracted',controller_rc=0,
            trials=64,shared_object_snapshots=1536,actor_reports=128,source_entries=480,
            successful_loads=64 if mode=='compiled' else 0,outer_calls=64,nested_calls=64,target_reservations=32,
            outer_reservations=64,fresh_target_writes=64,late_write_attempts=48,late_write_rejections=48,
            reads=128,closures=48,copy_attempts=64,copies_rejected_while_target_active=16,migrations=48,
            access_reservations=160,access_releases=160,held_outer_calls=64,wrong_final_target_counters=16,
            timeouts=0,recursion_misses=0,errors=0))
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
        assert {r['map']:tuple(int(r[k]) for k in ('type','key_bytes','value_bytes','max_entries')) for r in selected}==dict(state=(2,4,40,2),hold=(2,4,32,1),report=(2,4,8*len(REPORT),2))
        assert len(selected)==3 and len({r['id'] for r in selected})==3 and all(int(r['id'])>0 for r in selected)
        for record,fields in records.items():
            members=[r for r in layouts if r['program']==program and r['record']==record]
            assert len(members)==len(fields)
            assert {r['member']:int(r['offset']) for r in members}=={f:8*i for i,f in enumerate(fields)}
            assert all(int(r['record_bytes'])==8*len(fields) and r['member_bytes']=='8' for r in members)
    output['maps']=[dict(run=args.run.name,**r) for r in maps]
    unique={tuple((k,v) for k,v in r.items() if k!='program') for r in layouts};assert len(unique)==9+len(REPORT)
    output['layouts']=[dict(run=args.run.name,programs=64,**dict(r)) for r in sorted(unique)]
    for name,records in output.items():write(args.out/(name+'.csv'),records)
    print('128 trials / 3072 shared object snapshots / 256 reports match native/JIT; per guest 16 reservations on A fail to protect B and the helper increments B marker; 16 B reservations defer early copying and 16 return-first controls preserve original history; all 48 late writers reject; 64 stock admissions.')

if __name__=='__main__':main()
