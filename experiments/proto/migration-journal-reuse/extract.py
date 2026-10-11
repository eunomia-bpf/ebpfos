#!/usr/bin/env python3
"""Derive journal-reuse results and compare separate native/JIT KVM runs."""
import argparse
import csv
import gzip
import io
import re
from pathlib import Path

HERE = Path(__file__).resolve().parent
POLICIES = ('no_migration', 'reopen_before_clear', 'clear_before_reopen', 'return_before_reuse')
PHASES = ('initialized', 'original_returned', 'first_claimed', 'first_prefix_returned',
          'cleanup_held', 'access_window', 'second_claimed', 'second_prefix_returned',
          'first_undo_returned', 'second_prepared', 'second_undo_returned', 'final_access')
REPORT = ('operation','execution_cpu','returned','version_seen','claim_previous','claim_won','claims',
          'prefix_calls','prefix_stores','prefix_failures','store_claim_previous',
          'abort_calls','abort_deferred','abort_phase_previous','undo_valid_seen','undo_value',
          'undo_applied','release_calls','reads','deferred','read_value','read_return',
          'writes','write_before','write_return')

def text(path):
    return gzip.decompress(path.read_bytes()).decode()

def rows(path):
    return list(csv.DictReader(io.StringIO(text(path))))

def equal(row, expected):
    assert row == {k:str(v) for k,v in expected.items()}, (row, expected)

def write(path, records):
    with path.open('w', newline='') as stream:
        writer = csv.DictWriter(stream, fieldnames=list(records[0]), lineterminator='\n')
        writer.writeheader()
        writer.writerows(records)
    assert path.stat().st_size <= 1_000_000

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--run', type=Path, required=True)
    parser.add_argument('--out', type=Path, default=HERE)
    args = parser.parse_args()
    output = {k:[] for k in ('cases','stages','reports','summary','attempts','admission','maps','layouts')}
    compared = {}
    for mode in ('native','compiled'):
        raw = args.run / mode
        assert text(raw / 'control.rc.gz').strip() == '0'
        assert rows(raw / 'verdict.csv.gz') == [dict(failures='0',recursion_misses='0',source_entries='592')]
        cases, stages, reports = [rows(raw / (name+'.csv.gz')) for name in ('cases','stages','reports')]
        assert len(cases)==64 and len(stages)==768 and len(reports)==128
        for policy,label in enumerate(POLICIES):
            wrong,late=policy==1,policy==3
            migration=int(bool(policy))
            valid_undo=int(policy in (2,3))
            cohort=[r for r in cases if r['policy']==label]
            assert len(cohort)==16
            for trial,row in enumerate(cohort):
                initial,marker=100+13*trial,1000+17*trial
                delta=(1,3,7,19)[trial%4]
                following,bias=delta+2,delta+13
                c1,c2=initial+delta,initial+delta+following
                final=marker if wrong else c2
                equal(row,dict(mode=mode,policy=label,trial=trial,initial_counter=initial,initial_marker=marker,
                    original_delta=delta,following_delta=following,bias=bias,original_return=c1,
                    first_prefix_return=5*migration,first_claim_previous=0,first_claim_won=migration,
                    held_word0=c1,held_tag=0,held_phase=0,held_valid=int(policy in (1,3)),held_caller_done=int(not policy),
                    after_read_value=c1,after_read_return=c1+bias,following_write_before=c1,following_write_return=c2,
                    window_word0=c1 if late else c2,window_valid=int(policy in (1,3)),window_caller_done=int(not policy),
                    reuse_saved_counter=c1 if late else c2 if policy else 0,reuse_saved_valid=migration,
                    reuse_phase=6 if policy in (1,2) else 0,reuse_caller_done=int(not policy),first_undo_return=migration,
                    returned_saved_counter=c1 if late else c2 if policy else 0,returned_saved_valid=int(policy==2),
                    returned_phase=6 if policy in (1,2) else 0,second_claim_previous=0,second_claim_won=migration,
                    second_prefix_return=5*migration,second_undo_return=migration,second_undo_valid=valid_undo,
                    second_undo_value=c2 if policy else 0,second_undo_applied=valid_undo,
                    final_read_value=final,final_read_return=final+bias,final_counter=final,final_marker=marker,
                    final_sum=c1+c2,final_calls=2,final_tag=0,saved_counter=c2 if policy else 0,saved_valid=0,
                    progress_phase=0,claims=2*migration,prefix_calls=2*migration,prefix_stores=2*migration,
                    prefix_failures=2*migration,abort_calls=2*migration,abort_deferred=0,
                    undo_applied=migration+valid_undo,release_calls=migration,reader_calls=2,deferred=0,writer_calls=2,
                    reached=migration,release=migration,done=migration,timeouts=0,source_entries=11 if policy else 4,errors=0))
                selected=[r for r in stages if (r['policy'],int(r['trial']))==(label,trial)]
                assert [r['phase'] for r in selected]==list(PHASES)
                for phase,name in enumerate(PHASES):
                    following_at=9 if late else 5
                    second_claim_at=9 if late else 6
                    second_prepare_at=9 if late else 7
                    second_prepared=bool(policy and phase>=second_prepare_at)
                    counter=initial if phase==0 else c2 if phase>=following_at else c1
                    if policy and phase==3 or second_prepared and phase<10 or wrong and phase>=10:
                        counter=marker
                    if policy and phase>=10 and not wrong:
                        counter=c2
                    valid=0
                    if policy and phase==3:
                        valid=1
                    if policy in (1,3) and 4<=phase<min(8,second_prepare_at):
                        valid=1
                    if second_prepared and phase<10:
                        valid=int(not (wrong and phase>=8))
                    progress=6 if policy and (phase==3 or second_prepared and phase<10) else 0
                    busy=bool(policy and (phase in (2,3) or second_claim_at<=phase<10))
                    started=bool(policy and phase>=3)
                    equal(selected[phase],dict(mode=mode,policy=label,trial=trial,phase=name,word0=counter,
                        word1=marker,sum=0 if phase==0 else c1+c2 if phase>=following_at else c1,
                        calls=0 if phase==0 else 2 if phase>=following_at else 1,version=int(busy),
                        saved_counter=c2 if second_prepared else c1 if started else 0,saved_valid=valid,
                        progress_phase=progress,reached=int(bool(policy and phase>=4)),
                        release=int(bool(policy and phase>=8)),done=int(bool(policy and phase>=8)),timeouts=0,
                        caller_done=int(not policy or phase<4 or phase>=8)))
                selected_reports=[r for r in reports if (r['policy'],int(r['trial']))==(label,trial)]
                assert [r['actor'] for r in selected_reports]==['0','1']
                for actor in (0,1):
                    report=dict.fromkeys(REPORT,0)
                    if actor==0:
                        report.update(operation=5 if policy else 1,execution_cpu=2,returned=migration if policy else c1,
                            version_seen=migration,claim_won=migration,claims=migration,prefix_calls=migration,
                            prefix_stores=migration,prefix_failures=migration,store_claim_previous=3 if policy else 0,
                            abort_calls=migration,abort_phase_previous=6 if policy else 0,
                            undo_valid_seen=migration,undo_value=c1 if policy else 0,undo_applied=migration,
                            writes=1,write_before=initial,write_return=c1)
                    else:
                        report.update(operation=3,execution_cpu=1,returned=final+bias,claim_won=migration,claims=migration,
                            prefix_calls=migration,prefix_stores=migration,prefix_failures=migration,
                            store_claim_previous=3 if policy else 0,abort_calls=migration,
                            abort_phase_previous=6 if policy else 0,undo_valid_seen=valid_undo,
                            undo_value=c2 if policy else 0,undo_applied=valid_undo,release_calls=migration,
                            reads=2,read_value=final,read_return=final+bias,writes=1,write_before=c1,write_return=c2)
                    equal(selected_reports[actor],dict(mode=mode,policy=label,trial=trial,actor=actor,**report))
            output['summary'].append(dict(run=args.run.name,mode=mode,policy=label,trials=16,
                source_entries=176 if policy else 64,writes=32,reads=32,claims=32*migration,prefixes=32*migration,
                prefix_failures=32*migration,abort_calls=32*migration,valid_undos=16*(migration+valid_undo),
                second_undos_without_valid_value=16 if wrong else 0,held_first_undos=16*migration,
                journals_reused_before_first_return=16 if policy in (1,2) else 0,
                new_validity_flags_cleared_by_old_undo=16 if wrong else 0,release_calls=16*migration,
                wrong_final_reads=16 if wrong else 0,final_states_matching_baseline=0 if wrong else 16,
                unchanged_sum_and_call_count=16,timeouts=0,errors=0))
        baseline={r['trial']:r for r in cases if r['policy']=='no_migration'}
        for row in cases:
            ref=baseline[row['trial']]
            for field in ('original_return','after_read_value','after_read_return','following_write_before',
                          'following_write_return','final_marker','final_sum','final_calls','final_tag'):
                assert row[field]==ref[field],(row,field)
            for field in ('final_read_value','final_read_return','final_counter'):
                assert (row[field]!=ref[field])==(row['policy']=='reopen_before_clear'),(row,field)
        compared[mode]=[[{k:v for k,v in r.items() if k!='mode'} for r in data] for data in (cases,stages,reports)]
        for name,data in (('cases',cases),('stages',stages),('reports',reports)):
            output[name].extend(dict(run=args.run.name,**r) for r in data)
        output['attempts'].append(dict(run=args.run.name,mode=mode,status='completed_and_extracted',trials=64,
            shared_snapshots=768,actor_reports=128,source_entries=592,writes=128,reads=128,claims=96,
            prefix_failures=96,abort_calls=96,valid_undos=80,second_undos_without_valid_value=16,
            held_first_undos=48,release_calls=48,wrong_final_reads=16,timeouts=0,controller_rc=0,errors=0))
    assert compared['native']==compared['compiled']
    raw = args.run / 'compiled'
    for path in sorted(raw.glob('*-admission.csv.gz')):
        program = path.name.removesuffix('-admission.csv.gz')
        assert rows(path) == [dict(error='0')]
        match = re.search(r'processed (\d+) insns \(limit (\d+)\).*total_states (\d+) peak_states (\d+)',text(raw / (program+'-verifier.log.gz')))
        assert match and match[2] == '1000000'
        sizes = rows(raw / (program+'-program.csv.gz'))
        assert len(sizes) == 1 and int(sizes[0]['jit_bytes']) > 0
        assert len(gzip.decompress((raw / (program+'-jit.bin.gz')).read_bytes())) == int(sizes[0]['jit_bytes'])
        assert len(gzip.decompress((raw / (program+'-translated.bin.gz')).read_bytes())) == 8*int(sizes[0]['instructions'])
        lengths = rows(raw / (program+'-lengths.csv.gz'))
        assert sum(int(r['bytes']) for r in lengths) == int(sizes[0]['jit_bytes'])
        output['admission'].append(dict(run=args.run.name,program=program,error=0,processed=match[1],
            work_limit=match[2],total_states=match[3],peak_states=match[4],**sizes[0]))
    assert len(output['admission']) == 64
    maps,layouts = rows(raw / 'maps.csv.gz'),rows(raw / 'layouts.csv.gz')
    assert len(maps) == 256 and len(layouts) == 64*37
    records = dict(shared_state=('word0','word1','sum','calls','version'),
                   journal_state=('saved_counter','saved_valid','phase'),
                   hold_control=('reached','release','done','timeouts'),observations=REPORT)
    for program in {r['program'] for r in maps}:
        selected = [r for r in maps if r['program'] == program]
        assert {r['map']:tuple(int(r[k]) for k in ('type','key_bytes','value_bytes','max_entries')) for r in selected} == dict(state=(2,4,40,1),journal=(2,4,24,1),hold=(2,4,32,1),report=(2,4,200,2))
        assert len(selected) == 4 and len({r['id'] for r in selected}) == 4 and all(int(r['id']) > 0 for r in selected)
        for record,fields in records.items():
            members = [r for r in layouts if r['program'] == program and r['record'] == record]
            assert len(members) == len(fields)
            assert {r['member']:int(r['offset']) for r in members} == {f:8*i for i,f in enumerate(fields)}
            assert all(int(r['record_bytes']) == 8*len(fields) and r['member_bytes'] == '8' for r in members)
    output['maps'] = [dict(run=args.run.name,**r) for r in maps]
    unique_layouts = {tuple((k,v) for k,v in r.items() if k != 'program') for r in layouts}
    assert len(unique_layouts) == 37
    output['layouts'] = [dict(run=args.run.name,programs=64,**dict(r)) for r in sorted(unique_layouts)]
    for name,records in output.items():
        write(args.out / (name+'.csv'),records)
    print('128 trials / 1536 shared snapshots / 256 actor reports match native/JIT; per guest all 16 early reopenings let old cleanup clear the next migration validity flag, while 16 cleanup-first and 16 return-before-reuse controls preserve original-access history; 64 stock admissions.')

if __name__ == '__main__':
    main()
