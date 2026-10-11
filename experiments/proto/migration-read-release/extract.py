#!/usr/bin/env python3
"""Derive two-field reads across early access release and compare separate native/JIT KVM runs."""
import argparse
import csv
import gzip
import io
import re
from pathlib import Path

HERE=Path(__file__).resolve().parent
POLICIES=('no_migration','release_before_second','reserve_through_second','return_before_claim')
PHASES=('initialized','access_held','first_claimed','first_copy','access_returned',
        'retry_claimed','copy_finished','following_read','following_write','final_read')
REPORT=('operation','execution_cpu','returned','version_seen','claims','claim_previous','claim_won',
        'copies','publish_previous','access_previous','access_won','access_released','write_offset',
        'access_release_previous','selected_version','pairs','pair_counter','pair_marker','pair_return','pair_offset',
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
        assert rows(raw/'verdict.csv.gz')==[dict(failures='0',recursion_misses='0',source_entries='432')]
        cases,stages,reports=[rows(raw/(name+'.csv.gz')) for name in ('cases','stages','reports')]
        assert len(cases)==64 and len(stages)==640 and len(reports)==128
        for policy,label in enumerate(POLICIES):
            wrong=policy==1; migration=int(bool(policy));early=policy in (1,3)
            cohort=[r for r in cases if r['policy']==label];assert len(cohort)==16
            for trial,row in enumerate(cohort):
                initial,marker=100+13*trial,1000+17*trial
                delta=(1,3,7,19)[trial%4];bias=delta+13;final=initial+delta
                pair_marker=initial if wrong else marker;pair_return=initial+3*pair_marker+bias
                equal(row,dict(mode=mode,policy=label,trial=trial,initial_counter=initial,initial_marker=marker,
                    following_delta=delta,bias=bias,held_tag=0 if early else 4,held_caller_done=0,
                    first_claim_return=4 if policy==2 else 0,first_claim_won=int(wrong),early_copy_return=int(wrong),
                    early_word0=marker if wrong else initial,early_word1=initial if wrong else marker,
                    early_tag=2 if wrong else 0 if early else 4,pair_return=pair_return,pair_counter=initial,
                    pair_marker=pair_marker,pair_offset=0,pair_tag=0,pair_access_previous=0,pair_access_won=1,
                    pair_release_previous=4,pair_access_released=1,retry_claim_return=0,
                    retry_claim_won=int(policy in (2,3)),following_copy_return=int(policy in (2,3)),
                    before_read_value=initial,before_read_return=initial+bias,following_write_before=initial,
                    following_write_return=final,final_pair_counter=final,final_pair_marker=marker,
                    final_pair_return=final+3*marker+bias,final_counter=final,final_marker=marker,final_sum=final,
                    final_calls=1,final_tag=2*migration,claims=2 if policy==2 else migration,copies=migration,
                    writes=1,reads=1,pairs=2,access_releases=3,releases=1,deferred=0,reached=1,release=1,
                    done=1,timeouts=0,source_entries=8 if policy==2 else 7 if policy else 5,errors=0))
                selected=[r for r in stages if (r['policy'],int(r['trial']))==(label,trial)]
                assert [r['phase'] for r in selected]==list(PHASES)
                for phase,name in enumerate(PHASES):
                    counter=final if phase>=8 else initial
                    ready=(wrong and phase>=3) or (policy in (2,3) and phase>=6)
                    word0,word1=(marker,counter) if ready else (counter,marker)
                    tag=2 if ready else 4 if not early and 1<=phase<4 else 1 if (wrong and phase==2) or (policy in (2,3) and phase==5) else 0
                    equal(selected[phase],dict(mode=mode,policy=label,trial=trial,phase=name,word0=word0,word1=word1,
                        sum=final if phase>=8 else 0,calls=int(phase>=8),version=tag,
                        reached=int(phase>=1),release=int(phase>=4),done=int(phase>=4),timeouts=0,
                        caller_done=int(phase>=4)))
                selected_reports=[r for r in reports if (r['policy'],int(r['trial']))==(label,trial)]
                assert [r['actor'] for r in selected_reports]==['0','1']
                owner=dict.fromkeys(REPORT,0)
                owner.update(operation=6,execution_cpu=2,returned=pair_return,access_won=1,access_released=1,
                    access_release_previous=4,pairs=1,pair_counter=initial,pair_marker=pair_marker,pair_return=pair_return)
                reader=dict.fromkeys(REPORT,0)
                reader.update(operation=6,execution_cpu=1,returned=final+3*marker+bias,version_seen=2*migration,
                    claims=2 if policy==2 else migration,claim_won=migration,copies=migration,publish_previous=migration,
                    access_previous=2*migration,access_won=1,access_released=2,write_offset=8*migration,
                    access_release_previous=6 if policy else 4,selected_version=2*migration,pairs=1,
                    pair_counter=final,pair_marker=marker,pair_return=final+3*marker+bias,pair_offset=8*migration,
                    writes=1,write_before=initial,write_return=final,reads=1,read_value=initial,
                    read_return=initial+bias,release_calls=1)
                for actor,report in enumerate((owner,reader)):
                    equal(selected_reports[actor],dict(mode=mode,policy=label,trial=trial,actor=actor,**report))
            output['summary'].append(dict(run=args.run.name,mode=mode,policy=label,trials=16,
                source_entries=128 if policy==2 else 112 if policy else 80,writes=16,single_field_reads=16,
                pair_reads=32,migration_claims=32 if policy==2 else 16 if policy else 0,migrations=16*migration,
                held_pair_reads=16,access_claims=48,access_releases=48,
                releases_before_second_load=16 if early else 0,migrations_between_pair_loads=16 if wrong else 0,
                claims_blocked_by_read_reservation=16 if policy==2 else 0,wrong_held_pairs=16 if wrong else 0,
                wrong_held_returns=16 if wrong else 0,wrong_following_reads=0,wrong_following_writes=0,
                wrong_final_pairs=0,wrong_final_counters=0,wrong_final_markers=0,
                final_states_matching_baseline=16,timeouts=0,errors=0))
        baseline={r['trial']:r for r in cases if r['policy']=='no_migration'}
        for row in cases:
            ref=baseline[row['trial']]
            for field in ('pair_marker','pair_return'):
                assert (row[field]!=ref[field])==(row['policy']=='release_before_second'),(row,field)
            for field in ('pair_counter','before_read_value','before_read_return','following_write_before',
                          'following_write_return','final_pair_counter','final_pair_marker','final_pair_return',
                          'final_counter','final_marker','final_sum','final_calls'):
                assert row[field]==ref[field],(row,field)
        compared[mode]=[[{k:v for k,v in r.items() if k!='mode'} for r in data] for data in (cases,stages,reports)]
        for name,data in (('cases',cases),('stages',stages),('reports',reports)):
            output[name].extend(dict(run=args.run.name,**r) for r in data)
        output['attempts'].append(dict(run=args.run.name,mode=mode,status='completed_and_extracted',controller_rc=0,
            trials=64,shared_snapshots=640,actor_reports=128,source_entries=432,successful_loads=64 if mode=='compiled' else 0,
            writes=64,single_field_reads=64,pair_reads=128,migration_claims=64,migrations=48,
            access_claims=192,access_releases=192,held_pair_reads=64,wrong_held_pairs=16,
            wrong_final_counters=0,timeouts=0,recursion_misses=0,errors=0))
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
    for name,records in output.items():write(args.out/(name+'.csv'),records)
    print('128 trials / 1280 snapshots / 256 reports match native/JIT; per guest 16 early releases read the counter as the marker, while 16 full-read reservations and 16 return-first controls preserve every return; final state correct in all 64 trials; 64 stock admissions.')

if __name__=='__main__':main()
