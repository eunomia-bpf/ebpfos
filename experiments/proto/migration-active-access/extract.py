#!/usr/bin/env python3
"""Derive field updates across migration, then compare separate KVM guests."""
import argparse
import csv
import gzip
import io
import re
from pathlib import Path

HERE=Path(__file__).resolve().parent
POLICIES=('no_migration','busy_without_access','reserved_access','return_before_claim')
PHASES=('initialized','access_held','first_claimed','first_copy','access_returned',
        'retry_claimed','copy_finished','following_read','following_write','final_read')
REPORT=('operation','execution_cpu','returned','version_seen','claims','claim_previous','claim_won',
        'copies','publish_previous','access_previous','access_won','access_released','write_offset',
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
    parser.add_argument('--failed-run',type=Path,required=True)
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
            wrong,reserved,late=policy==1,policy==2,policy==3
            migration=int(bool(policy))
            cohort=[r for r in cases if r['policy']==label]
            assert len(cohort)==16
            for trial,row in enumerate(cohort):
                initial,marker=100+13*trial,1000+17*trial
                delta=(1,3,7,19)[trial%4];following,bias=delta+2,delta+13
                c1=initial+delta;first_value=marker+delta if wrong else c1
                before_value=initial if wrong else c1;final=before_value+following
                claims=2 if reserved else migration
                entries=8 if reserved else 7 if policy else 5
                equal(row,dict(mode=mode,policy=label,trial=trial,initial_counter=initial,initial_marker=marker,
                    original_delta=delta,following_delta=following,bias=bias,held_tag=4 if reserved else 0,
                    held_caller_done=0,first_claim_return=4 if reserved else 0,first_claim_won=int(wrong),
                    early_copy_return=int(wrong),early_word0=marker if wrong else initial,
                    early_word1=initial if wrong else marker,early_tag=2 if wrong else 4 if reserved else 0,
                    writer_return=first_value,writer_before=marker if wrong else initial,writer_offset=0,
                    writer_tag=0,writer_access_won=int(reserved),writer_access_released=int(reserved),
                    retry_claim_return=0,retry_claim_won=int(reserved or late),following_copy_return=int(reserved or late),
                    before_read_value=before_value,before_read_return=before_value+bias,
                    following_write_before=before_value,following_write_return=final,
                    final_read_value=final,final_read_return=final+bias,final_counter=final,
                    final_marker=marker+delta if wrong else marker,final_sum=first_value+final,final_calls=2,
                    final_tag=2*migration,claims=claims,copies=migration,writes=2,reads=2,releases=1,deferred=0,
                    reached=1,release=1,done=1,timeouts=0,source_entries=entries,errors=0))
                selected=[r for r in stages if (r['policy'],int(r['trial']))==(label,trial)]
                assert [r['phase'] for r in selected]==list(PHASES)
                for phase,name in enumerate(PHASES):
                    counter=initial if phase<4 or wrong else c1
                    if phase>=8:counter=final
                    ready=bool(wrong and phase>=3 or policy in (2,3) and phase>=6)
                    current_marker=marker+delta if wrong and phase>=4 else marker
                    word0,word1=(current_marker,counter) if ready else (counter,current_marker)
                    tag=2 if ready else 4 if reserved and 1<=phase<4 else 1 if wrong and phase==2 or policy in (2,3) and phase==5 else 0
                    equal(selected[phase],dict(mode=mode,policy=label,trial=trial,phase=name,
                        word0=word0,word1=word1,sum=0 if phase<4 else first_value+final if phase>=8 else first_value,
                        calls=0 if phase<4 else 2 if phase>=8 else 1,version=tag,
                        reached=int(phase>=1),release=int(phase>=4),done=int(phase>=4),timeouts=0,
                        caller_done=int(phase>=4)))
                selected_reports=[r for r in reports if (r['policy'],int(r['trial']))==(label,trial)]
                assert [r['actor'] for r in selected_reports]==['0','1']
                owner=dict.fromkeys(REPORT,0)
                owner.update(operation=1,execution_cpu=2,returned=first_value,
                    access_won=int(reserved),access_released=int(reserved),writes=1,
                    write_before=marker if wrong else initial,write_return=first_value)
                reader=dict.fromkeys(REPORT,0)
                reader.update(operation=3,execution_cpu=1,returned=final+bias,version_seen=2*migration,
                    claims=claims,claim_won=migration,copies=migration,publish_previous=migration,
                    write_offset=8*migration,writes=1,write_before=before_value,write_return=final,
                    reads=2,read_value=final,read_return=final+bias,release_calls=1)
                for actor,report in enumerate((owner,reader)):
                    equal(selected_reports[actor],dict(mode=mode,policy=label,trial=trial,actor=actor,**report))
            output['summary'].append(dict(run=args.run.name,mode=mode,policy=label,trials=16,
                source_entries=16*(8 if reserved else 7 if policy else 5),writes=32,reads=32,
                migration_claims=16*(2 if reserved else migration),failed_claims_while_access_active=16 if reserved else 0,
                migrations=16*migration,held_writers=16,access_reservations=16 if reserved else 0,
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
                assert (row[field]!=ref[field])==(row['policy']=='busy_without_access'),(row,field)
            assert row['final_calls']==ref['final_calls']
        compared[mode]=[[{k:v for k,v in r.items() if k!='mode'} for r in data] for data in (cases,stages,reports)]
        for name,data in (('cases',cases),('stages',stages),('reports',reports)):
            output[name].extend(dict(run=args.run.name,**r) for r in data)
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
    assert len(maps)==192 and len(layouts)==64*30
    records=dict(shared_state=('word0','word1','sum','calls','version'),
                 hold_control=('reached','release','done','timeouts'),observations=REPORT)
    for program in {r['program'] for r in maps}:
        selected=[r for r in maps if r['program']==program]
        assert {r['map']:tuple(int(r[k]) for k in ('type','key_bytes','value_bytes','max_entries')) for r in selected}==dict(state=(2,4,40,1),hold=(2,4,32,1),report=(2,4,168,2))
        assert len(selected)==3 and len({r['id'] for r in selected})==3 and all(int(r['id'])>0 for r in selected)
        for record,fields in records.items():
            members=[r for r in layouts if r['program']==program and r['record']==record]
            assert len(members)==len(fields)
            assert {r['member']:int(r['offset']) for r in members}=={f:8*i for i,f in enumerate(fields)}
            assert all(int(r['record_bytes'])==8*len(fields) and r['member_bytes']=='8' for r in members)
    output['maps']=[dict(run=args.run.name,**r) for r in maps]
    unique={tuple((k,v) for k,v in r.items() if k!='program') for r in layouts};assert len(unique)==30
    output['layouts']=[dict(run=args.run.name,programs=64,**dict(r)) for r in sorted(unique)]
    # Retain the first complete native run and saturated first BPF load as separate attempts.
    failed=args.failed_run
    assert text(failed/'native/control.rc.gz').strip()=='0'
    assert rows(failed/'native/verdict.csv.gz')==[dict(failures='0',recursion_misses='0',source_entries='432')]
    for name in ('cases','stages','reports'):
        assert rows(failed/'native'/(name+'.csv.gz'))==rows(args.run/'native'/(name+'.csv.gz'))
    assert text(failed/'compiled/control.rc.gz').strip()=='3'
    assert rows(failed/'compiled/base-0-0-admission.csv.gz')==[dict(error='-28')]
    failed_log=text(failed/'compiled/base-0-0-verifier.log.gz')
    assert len(failed_log.encode())==2*1024*1024-1
    assert 'processed 6305 insns (limit 1000000)' in failed_log
    for name in ('cases','stages','reports'):assert rows(failed/'compiled'/(name+'.csv.gz'))==[]
    assert gzip.decompress((failed/'component.o.gz').read_bytes())==gzip.decompress((args.run/'component.o.gz').read_bytes())
    for run,mode,status,rc,trials,snapshots,actor_reports,entries,loads,failed_loads,errno,log_bytes in (
        (failed,'native','completed_before_failed_bpf_load',0,64,640,128,432,0,0,0,0),
        (failed,'compiled','load_failed_saturated_log',3,0,0,0,0,0,1,-28,len(failed_log.encode())),
        (args.run,'native','completed_and_extracted',0,64,640,128,432,0,0,0,0),
        (args.run,'compiled','completed_and_extracted',0,64,640,128,432,64,0,0,sum(int(r['log_bytes']) for r in output['admission']))):
        output['attempts'].append(dict(run=run.name,mode=mode,status=status,controller_rc=rc,trials=trials,
            shared_snapshots=snapshots,actor_reports=actor_reports,source_entries=entries,
            successful_loads=loads,failed_loads=failed_loads,load_errno=errno,verifier_log_bytes=log_bytes))
    for name,records in output.items():write(args.out/(name+'.csv'),records)
    print('128 final trials / 1280 shared snapshots / 256 actor reports match native/JIT; per guest 16 unreserved writers update the migrated marker, 16 reservations defer the claim and 16 return-first controls preserve original history; 64 admissions. First complete native run and saturated BPF load retained separately.')

if __name__=='__main__':main()
