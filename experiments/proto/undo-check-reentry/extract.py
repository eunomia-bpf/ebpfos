#!/usr/bin/env python3
"""Extract split undo checks and verify the target after re-entry."""
import argparse
import csv
import gzip
import io
import re
from pathlib import Path

HERE = Path(__file__).resolve().parent
POLICIES = ('no_migration', 'saved_check', 'recheck_on_apply', 'reuse_after_apply')
PHASES = ('created_A', 'original_returned', 'migration_finished', 'insertion_failed', 'checked',
          'population_changed', 'applied', 'replacement_ready', 'following_returned', 'cleaned_up')
DELTAS = (1, 3, 7, 19)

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
    output = {n:[] for n in ('cases','stages','summary','attempts','admission','maps','layouts')}
    compared = {}
    for mode in ('native','compiled'):
        raw = args.run / mode
        assert text(raw / 'control.rc.gz').strip() == '0'
        verdict = rows(raw / 'verdict.csv.gz')
        assert verdict == [dict(failures='0', recursion_misses='0', source_entries='624')]
        cases, stages = rows(raw / 'cases.csv.gz'), rows(raw / 'stages.csv.gz')
        assert len(cases) == 64 and len(stages) == 640
        for policy, label in enumerate(POLICIES):
            cohort = [r for r in cases if r['policy'] == label]
            assert len(cohort) == 16
            for trial, row in enumerate(cohort):
                a, am, ai = 100+13*trial, 1000+17*trial, 100+2*trial
                b, bm, bi = 200+23*trial, 2000+29*trial, ai+1
                delta, following = DELTAS[trial%4], DELTAS[trial%4]+2
                a1 = a+delta
                before = bm if policy == 1 else b
                after = before+following
                applied, skipped = int(policy in (1,3)), int(policy == 2)
                saved, current = (ai, ai if policy == 3 else bi) if policy else (0,0)
                equal(row, dict(mode=mode,policy=label,trial=trial,initial_A=a,marker_A=am,identity_A=ai,
                    initial_B=b,marker_B=bm,identity_B=bi,original_delta=delta,following_delta=following,
                    original_return=a1,failed_insert_error=-7,saved_identity=saved,current_identity=current,
                    undo_applied=applied,undo_skipped=skipped,writer_before=before,writer_return=after,
                    reader_counter=after,reader_return=after+following+11,final_counter=after,
                    final_marker=b if policy == 1 else bm,final_sum=after,final_calls=1,final_identity=bi,
                    source_entries=10 if policy else 9,writer_calls=2,reader_calls=2,migrations=int(policy!=0),
                    creates=2,deletes=2,failed_inserts=1,checked_identity=ai if policy else 0,
                    check_matches=int(policy!=0),checks=int(policy!=0),apply_identity=current,journal_permit=int(policy!=0),errors=0))
                selected = [r for r in stages if (r['policy'],int(r['trial'])) == (label,trial)]
                assert [r['phase'] for r in selected] == list(PHASES)
                for phase, stage in enumerate(selected):
                    # The first step checks A; the second performs a fresh lookup.
                    # This scalar continuation stores no object pointer.
                    is_b = phase >= (7 if policy == 3 else 5)
                    absent = phase == 9
                    if absent:
                        c,m,total,calls,identity = 0,0,0,0,0
                    elif is_b:
                        swapped = policy == 1 and phase >= 6
                        c,m = (bm,b) if swapped else (b,bm)
                        c = after if phase == 8 else c
                        total,calls,identity = (after,1,bi) if phase == 8 else (0,0,bi)
                    else:
                        c,m = (am,a1) if policy and 2 <= phase < 6 else (a if phase == 0 else a1,am)
                        total,calls,identity = (0,0,ai) if phase == 0 else (a1,1,ai)
                    old_call = phase >= 1
                    new_call = phase >= 8
                    own_migration = bool(policy and phase >= 2)
                    check_done = phase >= 4
                    undo_done = phase >= 6
                    mutated = phase >= (7 if policy == 3 else 5)
                    operations = (1,2,3 if policy else 2,5,6,6 if policy == 3 else 1,7,1 if policy == 3 else 7,2,4)
                    cpu = 1 if (phase == 5 and policy != 3) or (phase == 7 and policy == 3) else 2
                    equal(stage, dict(mode=mode,policy=label,trial=trial,phase=PHASES[phase],present=int(not absent),
                        counter=c,marker=m,sum=total,calls=calls,identity=identity,
                        journal_active=int(own_migration and not undo_done),journal_identity=ai if own_migration else 0,journal_key=0,
                        journal_permit=int(own_migration and check_done),operation=operations[phase],execution_cpu=cpu,error=-7 if phase == 3 else 0,
                        writer_before=before if new_call else a if old_call else 0,
                        writer_return=after if new_call else a1 if old_call else 0,
                        reader_counter=after if new_call else a1 if old_call else 0,
                        reader_return=after+following+11 if new_call else a1+delta+11 if old_call else 0,
                        writer_calls=2 if new_call else int(old_call),reader_calls=2 if new_call else int(old_call),
                        migrations=int(own_migration),undo_applied=applied if undo_done else 0,undo_skipped=skipped if undo_done else 0,
                        saved_identity=saved if undo_done else 0,current_identity=current if undo_done else 0,
                        creates=2 if mutated else 1,deletes=2 if absent else int(mutated),failed_inserts=int(phase>=3),
                        checked_identity=ai if own_migration and check_done else 0,check_matches=int(own_migration and check_done),
                        checks=int(own_migration and check_done),apply_identity=current if undo_done else 0))
            output['summary'].append(dict(run=args.run.name,mode=mode,policy=label,trials=16,
                source_entries=160 if policy else 144,counter_calls=32,migrations=16 if policy else 0,
                failed_insertions=16,checks=16 if policy else 0,successful_checks=16 if policy else 0,
                undo_applied=16*applied,undo_skipped=16*skipped,
                migrated_object_retired_before_apply=16 if policy in (1,2) else 0,
                changed_apply_target=16 if policy in (1,2) else 0,incorrect_new_records=16 if policy==1 else 0,matches_new_record_history=0 if policy==1 else 16,errors=0))
        baseline = {r['trial']:r for r in cases if r['policy']=='no_migration'}
        for row in cases:
            reference = baseline[row['trial']]
            wrong = row['policy']=='saved_check'
            for field in ('writer_before','writer_return','reader_counter','reader_return','final_counter','final_marker','final_sum'):
                assert (row[field]!=reference[field])==wrong,(row,field)
            for field in ('final_identity','final_calls','failed_insert_error','creates','deletes'):
                assert row[field]==reference[field]
        compared[mode] = [[{k:v for k,v in r.items() if k!='mode'} for r in data] for data in (cases,stages)]
        output['cases'].extend(dict(run=args.run.name,**r) for r in cases)
        output['stages'].extend(dict(run=args.run.name,**r) for r in stages)
        output['attempts'].append(dict(run=args.run.name,mode=mode,status='completed_and_extracted',trials=64,
            source_entries=624,counter_calls=128,migrations=48,checks=48,undo_applied=32,undo_skipped=16,
            failed_insertions=64,incorrect_new_records=16,controller_rc=0,errors=0))
    assert compared['native']==compared['compiled']
    raw = args.run / 'compiled'
    for path in sorted(raw.glob('*-admission.csv.gz')):
        program = path.name.removesuffix('-admission.csv.gz')
        verdict = rows(path)
        assert verdict==[dict(error='0')]
        match = re.search(r'processed (\d+) insns \(limit (\d+)\).*total_states (\d+) peak_states (\d+)',text(raw / (program+'-verifier.log.gz')))
        assert match and match[2]=='1000000'
        sizes = rows(raw / (program+'-program.csv.gz'))
        assert len(sizes)==1 and int(sizes[0]['jit_bytes'])>0
        output['admission'].append(dict(run=args.run.name,program=program,error=0,processed=match[1],work_limit=match[2],
            total_states=match[3],peak_states=match[4],**sizes[0]))
    assert len(output['admission'])==64
    maps, layouts = rows(raw / 'maps.csv.gz'), rows(raw / 'layouts.csv.gz')
    assert len(maps)==192 and len(layouts)==320
    for program in {r['program'] for r in maps}:
        selected = [r for r in maps if r['program']==program]
        assert {r['map']:tuple(int(r[k]) for k in ('type','key_bytes','value_bytes','max_entries')) for r in selected} == dict(state=(1,4,40,1),report=(2,4,168,1),journal=(2,4,32,1))
        assert len(selected)==3 and len({r['id'] for r in selected})==3 and all(int(r['id'])>0 for r in selected)
        members = [r for r in layouts if r['program']==program]
        assert len(members)==5 and {r['member']:int(r['offset']) for r in members}==dict(counter=0,marker=8,sum=16,calls=24,identity=32)
        assert all(r['record_bytes']=='40' and r['member_bytes']=='8' for r in members)
    output['maps'] = [dict(run=args.run.name,**r) for r in maps]
    output['layouts'] = [dict(run=args.run.name,**r) for r in layouts]
    for name,records in output.items():
        write(args.out / (name+'.csv'),records)
    print('128 trials / 1280 stages match native/JIT; 16 saved successful checks reach a changed target per guest; 64 stock admissions.')

if __name__=='__main__':
    main()
