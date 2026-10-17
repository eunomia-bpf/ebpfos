#!/usr/bin/env python3
"""Derive overlapping access releases and compare separate native/JIT KVM runs."""
import argparse
import csv
import gzip
import io
import re
from pathlib import Path

HERE=Path(__file__).resolve().parent
POLICIES=('no_migration','clear_shared_count','decrement_own_count','return_before_claim')
PHASES=('initialized','access_held','first_writer_returned','first_claimed','first_copy',
        'access_returned','retry_claimed','copy_finished','following_read','following_write','final_read')
REPORT=('operation','execution_cpu','returned','version_seen','claims','claim_previous','claim_won',
        'copies','publish_previous','access_previous','access_won','access_released','write_offset',
        'access_release_previous','selected_version','writes','write_before','write_return','reads',
        'read_value','read_return','deferred','release_calls')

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
        assert rows(raw/'verdict.csv.gz')==[dict(failures='0',recursion_misses='0',source_entries='496')]
        cases,stages,reports=[rows(raw/(name+'.csv.gz')) for name in ('cases','stages','reports')]
        assert len(cases)==64 and len(stages)==704 and len(reports)==128
        for policy,label in enumerate(POLICIES):
            wrong=policy==1; migration=int(bool(policy));counted=policy in (0,2)
            cohort=[r for r in cases if r['policy']==label];assert len(cohort)==16
            for trial,row in enumerate(cohort):
                initial,marker=100+13*trial,1000+17*trial
                delta=(1,3,7,19)[trial%4];held_delta,following,bias=delta+2,delta+4,delta+13
                c1=initial+delta;c2=c1+held_delta;held_value=marker+held_delta if wrong else c2
                before_value=c1 if wrong else c2;final=before_value+following
                equal(row,dict(mode=mode,policy=label,trial=trial,initial_counter=initial,initial_marker=marker,
                    first_delta=delta,held_delta=held_delta,following_delta=following,bias=bias,
                    held_tag=4,held_caller_done=0,first_write_return=c1,first_access_previous=4,
                    first_access_won=1,first_release_previous=8,after_first_tag=4 if counted else 0,
                    first_claim_return=4 if policy==2 else 0,first_claim_won=int(wrong),early_copy_return=int(wrong),
                    early_word0=marker if wrong else c1,early_word1=c1 if wrong else marker,
                    early_tag=2 if wrong else 4 if counted else 0,early_caller_done=0,
                    held_write_return=held_value,held_write_before=marker if wrong else c1,
                    held_write_offset=0,held_write_tag=0,held_access_previous=0,held_access_won=1,
                    held_release_previous=2 if wrong else 4 if counted else 0,held_selected_version=0,
                    retry_claim_return=0,retry_claim_won=int(policy in (2,3)),following_copy_return=int(policy in (2,3)),
                    before_read_value=before_value,before_read_return=before_value+bias,
                    following_write_before=before_value,following_write_return=final,
                    final_read_value=final,final_read_return=final+bias,final_counter=final,
                    final_marker=marker+held_delta if wrong else marker,final_sum=c1+held_value+final,final_calls=3,
                    final_tag=2*migration,claims=2 if policy==2 else migration,copies=migration,writes=3,reads=2,
                    access_releases=3,releases=1,deferred=0,reached=1,release=1,done=1,timeouts=0,
                    source_entries=9 if policy==2 else 8 if policy else 6,errors=0))
                selected=[r for r in stages if (r['policy'],int(r['trial']))==(label,trial)]
                assert [r['phase'] for r in selected]==list(PHASES)
                for phase,name in enumerate(PHASES):
                    counter=initial if phase<2 else c1 if phase<5 or wrong else c2
                    if phase>=9:counter=final
                    ready=(wrong and phase>=4) or (policy in (2,3) and phase>=7)
                    current_marker=marker+held_delta if wrong and phase>=5 else marker
                    word0,word1=(current_marker,counter) if ready else (counter,current_marker)
                    if phase==0:tag=0
                    elif phase==1:tag=4
                    elif phase==2:tag=4 if counted else 0
                    elif phase==3:tag=1 if wrong else 4 if counted else 0
                    elif phase==4:tag=2 if wrong else 4 if counted else 0
                    elif phase==5:tag=2 if wrong else 0
                    elif phase==6:tag=2 if wrong else 1 if policy in (2,3) else 0
                    else:tag=2*migration
                    equal(selected[phase],dict(mode=mode,policy=label,trial=trial,phase=name,word0=word0,word1=word1,
                        sum=0 if phase<2 else c1 if phase<5 else c1+held_value if phase<9 else c1+held_value+final,
                        calls=0 if phase<2 else 1 if phase<5 else 2 if phase<9 else 3,version=tag,
                        reached=int(phase>=1),release=int(phase>=5),done=int(phase>=5),timeouts=0,
                        caller_done=int(phase>=5)))
                selected_reports=[r for r in reports if (r['policy'],int(r['trial']))==(label,trial)]
                assert [r['actor'] for r in selected_reports]==['0','1']
                owner=dict.fromkeys(REPORT,0)
                owner.update(operation=1,execution_cpu=2,returned=held_value,access_won=1,access_released=1,
                    access_release_previous=2 if wrong else 4 if counted else 0,writes=1,
                    write_before=marker if wrong else c1,write_return=held_value)
                reader=dict.fromkeys(REPORT,0)
                reader.update(operation=3,execution_cpu=1,returned=final+bias,version_seen=2*migration,
                    claims=2 if policy==2 else migration,claim_won=migration,copies=migration,publish_previous=migration,
                    access_previous=2*migration,access_won=1,access_released=2,write_offset=8*migration,
                    access_release_previous=6 if policy else 4,selected_version=2*migration,writes=2,
                    write_before=before_value,write_return=final,reads=2,read_value=final,
                    read_return=final+bias,release_calls=1)
                for actor,report in enumerate((owner,reader)):
                    equal(selected_reports[actor],dict(mode=mode,policy=label,trial=trial,actor=actor,**report))
            output['summary'].append(dict(run=args.run.name,mode=mode,policy=label,trials=16,
                source_entries=144 if policy==2 else 128 if policy else 96,writes=48,reads=32,
                migration_claims=32 if policy==2 else 16 if policy else 0,migrations=16*migration,
                held_writers=16,access_claims=48,access_releases=48,
                releases_erasing_other_accesses=16 if policy in (1,3) else 0,
                migrations_while_writer_held=16 if wrong else 0,claims_blocked_by_remaining_access=16 if policy==2 else 0,
                wrong_held_write_returns=16 if wrong else 0,wrong_following_reads=16 if wrong else 0,
                wrong_final_counters=16 if wrong else 0,wrong_final_markers=16 if wrong else 0,
                wrong_sums=16 if wrong else 0,final_states_matching_baseline=0 if wrong else 16,timeouts=0,errors=0))
        baseline={r['trial']:r for r in cases if r['policy']=='no_migration'}
        for row in cases:
            ref=baseline[row['trial']]
            assert row['first_write_return']==ref['first_write_return']
            for field in ('held_write_return','held_write_before','before_read_value','before_read_return',
                          'following_write_before','following_write_return','final_read_value','final_read_return',
                          'final_counter','final_marker','final_sum'):
                assert (row[field]!=ref[field])==(row['policy']=='clear_shared_count'),(row,field)
            assert row['final_calls']==ref['final_calls']
        compared[mode]=[[{k:v for k,v in r.items() if k!='mode'} for r in data] for data in (cases,stages,reports)]
        for name,data in (('cases',cases),('stages',stages),('reports',reports)):
            output[name].extend(dict(run=args.run.name,**r) for r in data)
        output['attempts'].append(dict(run=args.run.name,mode=mode,status='completed_and_extracted',controller_rc=0,
            trials=64,shared_snapshots=704,actor_reports=128,source_entries=496,successful_loads=64 if mode=='compiled' else 0,
            writes=192,reads=128,migration_claims=64,migrations=48,access_claims=192,access_releases=192,
            held_writers=64,wrong_final_counters=16,timeouts=0,recursion_misses=0,errors=0))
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
    assert len(maps)==192 and len(layouts)==64*32
    records=dict(shared_state=('word0','word1','sum','calls','version'),
                 hold_control=('reached','release','done','timeouts'),observations=REPORT)
    for program in {r['program'] for r in maps}:
        selected=[r for r in maps if r['program']==program]
        assert {r['map']:tuple(int(r[k]) for k in ('type','key_bytes','value_bytes','max_entries')) for r in selected}==dict(state=(2,4,40,1),hold=(2,4,32,1),report=(2,4,184,2))
        assert len(selected)==3 and len({r['id'] for r in selected})==3 and all(int(r['id'])>0 for r in selected)
        for record,fields in records.items():
            members=[r for r in layouts if r['program']==program and r['record']==record]
            assert len(members)==len(fields)
            assert {r['member']:int(r['offset']) for r in members}=={f:8*i for i,f in enumerate(fields)}
            assert all(int(r['record_bytes'])==8*len(fields) and r['member_bytes']=='8' for r in members)
    output['maps']=[dict(run=args.run.name,**r) for r in maps]
    unique={tuple((k,v) for k,v in r.items() if k!='program') for r in layouts};assert len(unique)==32
    output['layouts']=[dict(run=args.run.name,programs=64,**dict(r)) for r in sorted(unique)]
    for name,records in output.items():write(args.out/(name+'.csv'),records)
    print('128 trials / 1408 snapshots / 256 reports match native/JIT; per guest 16 shared-count clears permit early migration and corrupt fields; decrement and return-first controls preserve all 32 histories; 64 stock admissions.')

if __name__=='__main__':main()
