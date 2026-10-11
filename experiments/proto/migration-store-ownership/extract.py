#!/usr/bin/env python3
"""Derive store-ownership results and compare separate native/JIT KVM runs."""
import argparse
import csv
import gzip
import io
import re
from pathlib import Path

HERE = Path(__file__).resolve().parent
POLICIES = ('no_migration', 'abort_after_stores', 'abort_after_return')
PHASES = ('initialized', 'original_returned', 'owner_claimed', 'store_held',
          'abort_deferred', 'busy_access', 'tail_held', 'recovery_window',
          'owner_returned', 'recovery_finished', 'following_finished', 'final_access')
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
        assert rows(raw / 'verdict.csv.gz') == [dict(failures='0',recursion_misses='0',source_entries='448')]
        cases, stages, reports = [rows(raw / (name+'.csv.gz')) for name in ('cases','stages','reports')]
        assert len(cases) == 48 and len(stages) == 576 and len(reports) == 96
        for policy,label in enumerate(POLICIES):
            early = policy == 1
            migration = int(bool(policy))
            cohort = [r for r in cases if r['policy'] == label]
            assert len(cohort) == 16
            for trial,row in enumerate(cohort):
                initial,marker = 100+13*trial,1000+17*trial
                delta = (1,3,7,19)[trial%4]
                following,bias = delta+2,delta+13
                c1,c2 = initial+delta,initial+delta+following
                equal(row, dict(mode=mode,policy=label,trial=trial,initial_counter=initial,initial_marker=marker,
                    original_delta=delta,following_delta=following,bias=bias,original_return=c1,
                    claim_previous=0,claim_won=migration,held_word0=c1,held_phase=4 if policy else 0,
                    held_caller_done=int(not policy),first_abort_return=16 if policy else 0,
                    first_abort_phase=4 if policy else 0,busy_read_return=0,busy_write_return=0,
                    tail_word0=marker if policy else c1,tail_phase=6 if policy else 0,
                    tail_caller_done=int(not policy),abort_return=migration,abort_caller_done=int(policy==2),
                    after_read_value=c1,after_read_return=c1+bias,following_write_before=c1,following_write_return=c2,
                    window_word0=c2 if early else marker if policy else c1,window_tag=int(policy==2),
                    window_phase=6 if policy==2 else 0,window_caller_done=int(not policy),
                    owner_prefix_return=5 if policy else 0,final_read_value=c2,final_read_return=c2+bias,
                    final_counter=c2,final_marker=marker,final_sum=c1+c2,final_calls=2,final_tag=0,
                    saved_counter=c1 if policy else 0,saved_valid=0,progress_phase=0,claims=migration,
                    prefix_calls=migration,prefix_stores=migration,prefix_failures=migration,
                    store_claim_previous=3 if policy else 0,abort_calls=2*migration,abort_deferred=migration,
                    abort_phase_previous=6 if policy else 0,undo_valid_seen=migration,undo_value=c1 if policy else 0,
                    undo_applied=migration,release_calls=2*migration,reader_calls=3 if policy else 2,
                    deferred=2*migration,writer_calls=2,reached=2*migration,release=2*migration,
                    done=migration,timeouts=0,source_entries=12 if policy else 4,errors=0))
                selected = [r for r in stages if (r['policy'],int(r['trial'])) == (label,trial)]
                assert [r['phase'] for r in selected] == list(PHASES)
                for phase,name in enumerate(PHASES):
                    counter = initial if phase == 0 else c1
                    if policy and phase >= 6:
                        counter = marker
                    if early and phase >= 7:
                        counter = c2
                    if policy == 2 and phase >= 9:
                        counter = c1
                    if phase >= 10:
                        counter = c2
                    recovered = phase >= (7 if early else 9)
                    started = bool(policy and phase >= 3)
                    valid = bool(started and not recovered)
                    busy = bool(policy and phase >= 2 and not recovered)
                    following_done = phase >= (7 if early else 10)
                    progress = 4 if valid and phase < 6 else 6 if valid else 0
                    equal(selected[phase],dict(mode=mode,policy=label,trial=trial,phase=name,word0=counter,
                        word1=marker,sum=0 if phase==0 else c1+c2 if following_done else c1,
                        calls=0 if phase==0 else 2 if following_done else 1,version=int(busy),
                        saved_counter=c1 if started else 0,saved_valid=int(valid),progress_phase=progress,
                        reached=0 if not started else 1 if phase<6 else 2,
                        release=0 if not policy or phase<6 else 1 if phase<8 else 2,
                        done=int(bool(policy and phase>=8)),timeouts=0,
                        caller_done=int(not policy or phase<3 or phase>=8)))
                selected_reports = [r for r in reports if (r['policy'],int(r['trial'])) == (label,trial)]
                assert [r['actor'] for r in selected_reports] == ['0','1']
                for actor in (0,1):
                    report = dict.fromkeys(REPORT,0)
                    if actor == 0:
                        report.update(operation=4 if policy else 1,execution_cpu=2,returned=5 if policy else c1,
                            version_seen=migration,claim_won=migration,claims=migration,prefix_calls=migration,
                            prefix_stores=migration,prefix_failures=migration,store_claim_previous=3 if policy else 0,
                            writes=1,write_before=initial,write_return=c1)
                    else:
                        report.update(operation=3,execution_cpu=1,returned=c2+bias,abort_calls=2*migration,
                            abort_deferred=migration,abort_phase_previous=6 if policy else 0,
                            undo_valid_seen=migration,undo_value=c1 if policy else 0,undo_applied=migration,
                            release_calls=2*migration,reads=3 if policy else 2,deferred=2*migration,
                            read_value=c2,read_return=c2+bias,writes=1,write_before=c1,write_return=c2)
                    equal(selected_reports[actor],dict(mode=mode,policy=label,trial=trial,actor=actor,**report))
            output['summary'].append(dict(run=args.run.name,mode=mode,policy=label,trials=16,
                source_entries=192 if policy else 64,write_attempts=48 if policy else 32,applied_writes=32,
                reads=48 if policy else 32,deferred_reads=16*migration,deferred_writes=16*migration,
                claims=16*migration,prefixes=16*migration,prefix_failures=16*migration,
                abort_calls=32*migration,aborts_deferred_while_store_owned=16*migration,valid_undos=16*migration,
                undos_before_invocation_return=16 if early else 0,following_writes_before_invocation_return=16 if early else 0,
                release_calls=32*migration,held_prefixes=16*migration,hold_stages=32*migration,
                final_states_matching_baseline=16,wrong_final_reads=0,timeouts=0,errors=0))
        baseline = {r['trial']:r for r in cases if r['policy']=='no_migration'}
        for row in cases:
            ref = baseline[row['trial']]
            for field in ('original_return','after_read_value','after_read_return','following_write_before',
                          'following_write_return','final_read_value','final_read_return','final_counter',
                          'final_marker','final_sum','final_calls','final_tag'):
                assert row[field] == ref[field], (row,field)
        compared[mode] = [[{k:v for k,v in r.items() if k!='mode'} for r in data] for data in (cases,stages,reports)]
        for name,data in (('cases',cases),('stages',stages),('reports',reports)):
            output[name].extend(dict(run=args.run.name,**r) for r in data)
        output['attempts'].append(dict(run=args.run.name,mode=mode,status='completed_and_extracted',trials=48,
            shared_snapshots=576,actor_reports=96,source_entries=448,write_attempts=128,applied_writes=96,
            reads=128,claims=32,prefix_failures=32,abort_calls=64,aborts_deferred=32,valid_undos=32,
            undos_before_invocation_return=16,release_calls=64,held_prefixes=32,hold_stages=64,
            wrong_final_reads=0,timeouts=0,controller_rc=0,errors=0))
    assert compared['native'] == compared['compiled']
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
    assert len(output['admission']) == 48
    maps,layouts = rows(raw / 'maps.csv.gz'),rows(raw / 'layouts.csv.gz')
    assert len(maps) == 192 and len(layouts) == 48*37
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
    output['layouts'] = [dict(run=args.run.name,programs=48,**dict(r)) for r in sorted(unique_layouts)]
    if (args.run / 'extract-first.log.gz').exists():
        output['attempts'].append(dict(run=args.run.name,mode='host_extract_first',status='failed_stale_map_layout_counts_then_corrected',trials=0,
            shared_snapshots=0,actor_reports=0,source_entries=0,write_attempts=0,applied_writes=0,reads=0,claims=0,
            prefix_failures=0,abort_calls=0,aborts_deferred=0,valid_undos=0,undos_before_invocation_return=0,
            release_calls=0,held_prefixes=0,hold_stages=0,wrong_final_reads=0,timeouts=0,controller_rc=1,errors=1))
    for name,records in output.items():
        write(args.out / (name+'.csv'),records)
    print('96 trials / 1152 shared snapshots / 192 actor reports match native/JIT; per guest 32 aborts defer while the store is owned, 16 undos recover before return and 16 after return; all final states match the original-access cohort; 48 stock admissions.')

if __name__ == '__main__':
    main()
