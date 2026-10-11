#!/usr/bin/env python3
"""Derive reservation retries and compare separate native/JIT KVM runs."""
import argparse
import csv
import gzip
import io
import re
from pathlib import Path

HERE=Path(__file__).resolve().parent
POLICIES=('no_migration','retry_saved_layout','retry_current_layout')
PHASES=('initialized','access_held','migration_claimed','migration_published',
        'access_returned','following_read','following_write','final_read')
REPORT=('operation','execution_cpu','returned','version_seen','claims','claim_previous','claim_won',
        'copies','publish_previous','access_previous','access_won','access_released','write_offset',
        'retry_attempts','retry_expected','retry_previous','retry_won','reserved_version','selected_version',
        'writes','write_before','write_return','reads','read_value','read_return','deferred','release_calls')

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
        assert rows(raw/'verdict.csv.gz')==[dict(failures='0',recursion_misses='0',source_entries='304')]
        cases,stages,reports=[rows(raw/(name+'.csv.gz')) for name in ('cases','stages','reports')]
        assert len(cases)==48 and len(stages)==384 and len(reports)==96
        for policy,label in enumerate(POLICIES):
            wrong,current=policy==1,policy==2
            migration=int(bool(policy))
            cohort=[r for r in cases if r['policy']==label]
            assert len(cohort)==16
            for trial,row in enumerate(cohort):
                initial,marker=100+13*trial,1000+17*trial
                delta=(1,3,7,19)[trial%4];following,bias=delta+2,delta+13
                c1=initial+delta;first_value=marker+delta if wrong else c1
                before_value=initial if wrong else c1;final=before_value+following
                equal(row,dict(mode=mode,policy=label,trial=trial,initial_counter=initial,initial_marker=marker,
                    original_delta=delta,following_delta=following,bias=bias,held_tag=0,held_caller_done=0,
                    migration_claim_return=0,migration_claim_won=migration,migration_copy_return=migration,
                    published_word0=marker if policy else initial,published_word1=initial if policy else marker,
                    published_tag=2*migration,published_caller_done=0,writer_return=first_value,
                    writer_before=marker if wrong else initial,writer_offset=8 if current else 0,writer_tag=0,
                    writer_access_previous=2*migration,writer_access_won=int(not policy),writer_access_released=1,
                    writer_retry_attempts=migration,writer_retry_expected=2*migration,
                    writer_retry_previous=2*migration,writer_retry_won=migration,
                    writer_reserved_version=2*migration,writer_selected_version=2 if current else 0,
                    before_read_value=before_value,before_read_return=before_value+bias,
                    following_write_before=before_value,following_write_return=final,
                    final_read_value=final,final_read_return=final+bias,final_counter=final,
                    final_marker=marker+delta if wrong else marker,final_sum=first_value+final,final_calls=2,
                    final_tag=2*migration,claims=migration,copies=migration,writes=2,reads=2,releases=1,deferred=0,
                    reached=1,release=1,done=1,timeouts=0,source_entries=7 if policy else 5,errors=0))
                selected=[r for r in stages if (r['policy'],int(r['trial']))==(label,trial)]
                assert [r['phase'] for r in selected]==list(PHASES)
                for phase,name in enumerate(PHASES):
                    counter=initial if phase<4 or wrong else c1
                    if phase>=6:counter=final
                    ready=bool(policy and phase>=3)
                    current_marker=marker+delta if wrong and phase>=4 else marker
                    word0,word1=(current_marker,counter) if ready else (counter,current_marker)
                    tag=2 if ready else 1 if policy and phase==2 else 0
                    equal(selected[phase],dict(mode=mode,policy=label,trial=trial,phase=name,
                        word0=word0,word1=word1,sum=0 if phase<4 else first_value+final if phase>=6 else first_value,
                        calls=0 if phase<4 else 2 if phase>=6 else 1,version=tag,
                        reached=int(phase>=1),release=int(phase>=4),done=int(phase>=4),timeouts=0,
                        caller_done=int(phase>=4)))
                selected_reports=[r for r in reports if (r['policy'],int(r['trial']))==(label,trial)]
                assert [r['actor'] for r in selected_reports]==['0','1']
                owner=dict.fromkeys(REPORT,0)
                owner.update(operation=1,execution_cpu=2,returned=first_value,access_previous=2*migration,
                    access_won=int(not policy),access_released=1,write_offset=8 if current else 0,
                    retry_attempts=migration,retry_expected=2*migration,retry_previous=2*migration,
                    retry_won=migration,reserved_version=2*migration,selected_version=2 if current else 0,
                    writes=1,write_before=marker if wrong else initial,write_return=first_value)
                reader=dict.fromkeys(REPORT,0)
                reader.update(operation=3,execution_cpu=1,returned=final+bias,version_seen=2*migration,
                    claims=migration,claim_won=migration,copies=migration,publish_previous=migration,
                    access_previous=2*migration,access_won=1,access_released=1,write_offset=8*migration,
                    reserved_version=2*migration,selected_version=2*migration,writes=1,
                    write_before=before_value,write_return=final,reads=2,read_value=final,
                    read_return=final+bias,release_calls=1)
                for actor,report in enumerate((owner,reader)):
                    equal(selected_reports[actor],dict(mode=mode,policy=label,trial=trial,actor=actor,**report))
            output['summary'].append(dict(run=args.run.name,mode=mode,policy=label,trials=16,
                source_entries=112 if policy else 80,writes=32,reads=32,migrations=16*migration,
                held_writers=16,first_access_claims=32,failed_first_access_claims=16*migration,
                access_retries=16*migration,successful_access_claims=32,access_releases=32,
                retry_claims_with_stale_offsets=16 if wrong else 0,
                retry_claims_with_current_offsets=16 if current else 0,
                wrong_first_write_returns=16 if wrong else 0,wrong_following_reads=16 if wrong else 0,
                wrong_final_counters=16 if wrong else 0,wrong_final_markers=16 if wrong else 0,
                wrong_sums=16 if wrong else 0,final_states_matching_baseline=0 if wrong else 16,
                timeouts=0,errors=0))
        baseline={r['trial']:r for r in cases if r['policy']=='no_migration'}
        for row in cases:
            ref=baseline[row['trial']]
            for field in ('writer_return','writer_before','before_read_value','before_read_return',
                          'following_write_before','following_write_return','final_read_value','final_read_return',
                          'final_counter','final_marker','final_sum'):
                assert (row[field]!=ref[field])==(row['policy']=='retry_saved_layout'),(row,field)
            assert row['final_calls']==ref['final_calls']
        compared[mode]=[[{k:v for k,v in r.items() if k!='mode'} for r in data] for data in (cases,stages,reports)]
        for name,data in (('cases',cases),('stages',stages),('reports',reports)):
            output[name].extend(dict(run=args.run.name,**r) for r in data)
        output['attempts'].append(dict(run=args.run.name,mode=mode,status='completed_and_extracted',
            controller_rc=0,trials=48,shared_snapshots=384,actor_reports=96,source_entries=304,
            successful_loads=48 if mode=='compiled' else 0,writes=96,reads=96,migrations=32,
            first_access_claims=96,failed_first_access_claims=32,access_retries=32,
            successful_access_claims=96,access_releases=96,held_writers=48,wrong_final_counters=16,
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
    assert len(output['admission'])==48
    maps,layouts=rows(raw/'maps.csv.gz'),rows(raw/'layouts.csv.gz')
    assert len(maps)==144 and len(layouts)==48*36
    records=dict(shared_state=('word0','word1','sum','calls','version'),
                 hold_control=('reached','release','done','timeouts'),observations=REPORT)
    for program in {r['program'] for r in maps}:
        selected=[r for r in maps if r['program']==program]
        assert {r['map']:tuple(int(r[k]) for k in ('type','key_bytes','value_bytes','max_entries')) for r in selected}==dict(state=(2,4,40,1),hold=(2,4,32,1),report=(2,4,216,2))
        assert len(selected)==3 and len({r['id'] for r in selected})==3 and all(int(r['id'])>0 for r in selected)
        for record,fields in records.items():
            members=[r for r in layouts if r['program']==program and r['record']==record]
            assert len(members)==len(fields)
            assert {r['member']:int(r['offset']) for r in members}=={f:8*i for i,f in enumerate(fields)}
            assert all(int(r['record_bytes'])==8*len(fields) and r['member_bytes']=='8' for r in members)
    output['maps']=[dict(run=args.run.name,**r) for r in maps]
    unique={tuple((k,v) for k,v in r.items() if k!='program') for r in layouts};assert len(unique)==36
    output['layouts']=[dict(run=args.run.name,programs=48,**dict(r)) for r in sorted(unique)]
    for name,records in output.items():write(args.out/(name+'.csv'),records)
    print('96 trials / 768 shared snapshots / 192 actor reports match native/JIT; per guest 16 successful retry claims use old offsets and increment the marker, 16 retry claims refresh offsets and preserve original-access history; 48 stock admissions.')

if __name__=='__main__':main()
