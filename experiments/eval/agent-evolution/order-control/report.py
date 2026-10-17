#!/usr/bin/env python3
"""Extract the declared four-arm order control from actual KVM output."""
from pathlib import Path
import argparse,csv,gzip,io,json,statistics

ROOT=Path(__file__).resolve().parents[4]

def read(path):
    return list(csv.DictReader(io.StringIO(gzip.decompress(path.read_bytes()).decode())))

def write(path,rows):
    with path.open('w',newline='') as stream:
        writer=csv.DictWriter(stream,fieldnames=list(dict.fromkeys(k for row in rows for k in row)),lineterminator='\n')
        writer.writeheader();writer.writerows(rows)
    assert path.stat().st_size<=1000000

def extract(raw,out):
    plan=json.loads(gzip.decompress((raw/'plan.json.gz').read_bytes()))
    samples=[];checks=[];decisions=[];entries=[];loads=[];attempts=[];costs=[];pairs=[]
    for spec in plan['arms']:
        arm=spec['label'];source=raw/arm
        rc=int(gzip.decompress((source/'controller.rc.gz').read_bytes()))
        assert rc==0,(arm,rc)
        summary=json.loads(gzip.decompress((source/'summary.json.gz').read_bytes()))
        assert summary['errors']==0 and summary['held_processes']==2
        for name,destination in [('samples',samples),('checks',checks),('decision',decisions),('entry-bytes',entries),('loads',loads)]:
            destination.extend(dict(arm=arm,**row) for row in read(source/(name+'.csv.gz')))
        expected_windows=2*(2+2*spec['rounds'])
        rows=[r for r in samples if r['arm']==arm]
        assert len(rows)==expected_windows
        pids={r['pid'] for r in rows};assert '1' in pids and len(pids)==2
        check_rows=[r for r in checks if r['arm']==arm];assert check_rows and all(r['passed']=='1' for r in check_rows)
        decision=next(r for r in decisions if r['arm']==arm)
        assert decision['order']==spec['order'] and int(decision['rounds'])==spec['rounds']
        sequence='N'+spec['order']*spec['rounds']+('K' if decision['keep']=='1' else 'R')
        for pid in sorted(pids):
            process='selected' if pid=='1' else 'control'
            windows=[r for r in rows if r['pid']==pid]
            assert ''.join(r['phase'] for r in windows)==sequence
            for index,row in enumerate(windows):
                row['process']=process;row['window']=index
                assert int(row['rounds'])==plan['pairs_per_window'] and row['rc']=='0'
                expected=3 if not spec['native'] and pid=='1' and row['phase'] in ['P','K'] else 1
                assert int(row['vmas_after'])==expected,(arm,pid,index,row)
            for phase in ['N','B','P','K','R']:
                values=[int(r['duration_ns'])/int(r['rounds']) for r in windows if r['phase']==phase]
                if values:costs.append(dict(arm=arm,order=spec['order'],process=process,phase=phase,windows=len(values),minimum_ns_per_pair=min(values),median_ns_per_pair=statistics.median(values),maximum_ns_per_pair=max(values)))
            for index in range(spec['rounds']):
                matched={r['phase']:r for r in windows[1+2*index:3+2*index]}
                b=int(matched['B']['duration_ns'])/plan['pairs_per_window'];p=int(matched['P']['duration_ns'])/plan['pairs_per_window']
                pairs.append(dict(arm=arm,order=spec['order'],process=process,round=index,original_ns_per_pair=b,candidate_ns_per_pair=p,candidate_minus_original_ns_per_pair=p-b,candidate_over_original=p/b))
        for phase,key in [('B','baseline_median_ns'),('P','candidate_median_ns')]:
            values=[int(r['duration_ns']) for r in rows if r['pid']=='1' and r['phase']==phase]
            assert int(decision[key])==statistics.median(values)
        keep=(not spec['native'] and int(decision['observed_vmas'])<=int(decision['vma_budget']) and int(decision['candidate_median_ns'])*100<int(decision['baseline_median_ns'])*95)
        assert int(decision['keep'])==int(keep)
        e=[r for r in entries if r['arm']==arm];assert all(r['matched']=='1' for r in e)
        l=[r for r in loads if r['arm']==arm]
        if spec['native']:assert not e and not l
        else:
            assert all(int(r['rc'])==(-13 if r['body']=='faulty' else 0) for r in l)
            assert e[-1]['phase']=='restore' and int(e[-1]['version'])==0
            final=next(r for r in reversed(e[:-1]) if int(r['version'])>0)
            assert int(final['version'])==(2 if keep else 1)
        attempts.append(dict(arm=arm,native=spec['native'],order=spec['order'],rounds=spec['rounds'],controller_rc=rc,clock_before=gzip.decompress((source/'clock-before.gz').read_bytes()).decode().strip(),clock_after=gzip.decompress((source/'clock-after.gz').read_bytes()).decode().strip()))
    counts=dict(kvm_boots=len(attempts),concurrent_processes=2,selected_processes=1,source_components=1,new_whole_image_linked_credit=0,windows=len(samples),mprotect_pairs=sum(int(r['rounds']) for r in samples),content_byte_comparisons=3*sum(int(r['rounds']) for r in samples),COW_checks=len(samples),check_rows=len(checks),failed_checks=0,matching_entry_checks=len(entries),actual_faulty_body_refusals=sum(r['body']=='faulty' and int(r['rc'])==-13 for r in loads),compiled_keeps=sum(r['keep']=='1' for r in decisions),per_call_cost_isolated=False)
    assert all(r['clock_before']==r['clock_after']=='tsc' for r in attempts)
    out.mkdir(parents=True,exist_ok=True)
    for name,rows in [('samples',samples),('checks',checks),('decisions',decisions),('entries',entries),('loads',loads),('attempts',attempts),('costs',costs),('paired-windows',pairs),('counts',[dict(metric=k,value=v) for k,v in counts.items()])]:write(out/(name+'.csv'),rows)
    table=[]
    for spec in plan['arms']:
        arm=spec['label'];d=next(r for r in decisions if r['arm']==arm)
        row=[arm]
        for process in ['selected','control']:
            for phase in ['B','P']:
                row.append(f"{next(r for r in costs if r['arm']==arm and r['process']==process and r['phase']==phase)['median_ns_per_pair']:.2f}")
        row.append('keep' if d['keep']=='1' else 'native reference' if spec['native'] else 'rollback')
        table.append('| '+' | '.join(row)+' |')
    text='''# Reversing the agent's comparison order

Four predeclared KVM boots measure the same prepared real bodies and ordinary native entry as the [initial agent loop](../analysis.md). Each holds two processes on one running kernel: PID1 is selected and the concurrent control retains the original behavior. The sequence is native BP, compiled PB, native PB, compiled BP. Each boot warms once, runs seven original/candidate pairs in its declared order, then observes its keep/rollback decision once. `B` means original and `P` the proposal; in native boots both labels execute native code. No new compiler rule, image, budget or whole-image coverage run is introduced.

Whole mprotect-pair medians (ns; seven windows/version):

| Arm | Selected B | Selected P | Control B | Control P | Decision |
|---|---:|---:|---:|---:|---|
'''+ '\n'.join(table)+f'''

All {counts['check_rows']} checks pass across {counts['windows']} windows, {counts['mprotect_pairs']:,} protection pairs, {counts['content_byte_comparisons']:,} timed sentinel comparisons and {counts['COW_checks']} fork/COW checks. Each selected proposed/kept window has three VMAs; the control always has one. Actual malformed-body loads refuse at -13 in both compiled boots; both healthy bodies admit. All {len(entries)} entry-byte checks match, including final native restoration. The PB keep path explicitly republishes the candidate after its last original window; a decision label alone is not evidence of active code. [Every window](samples.csv), [paired differences](paired-windows.csv), [decisions](decisions.csv), [loads](loads.csv), [checks](checks.csv), [entries](entries.csv).

This tests whether the bounded timing decision survives one reversed schedule. It supplies neither an isolated per-call selector/binding cost nor a causal application-speed claim. Versions perform different VMA work; control timings, chronology, host scheduling and memory history remain visible. Seven windows in each of two compiled boots do not establish a general policy improvement, confidence interval or arbitrary shared-state safety. The previously observed extra VMA/resource/ENOMEM costs remain relevant. This is a repetition of one bounded demonstration, not four new component capabilities.

Raw: `{raw.relative_to(ROOT)}/`; compressed plan, exact source/tools/derived inputs, build/CLI controls and all actual QEMU commands, serial logs, guest exports, verifier logs and JIT/journal data. Reproduce extracts with `python3 experiments/eval/agent-evolution/order-control/report.py --raw {raw.relative_to(ROOT)} --out OUT`. Restore the retained prepared-input archive and use the regular `../run.py` with the recorded state/image and `--order BP|PB --rounds 7`; use a fresh label for every boot. Borrowed 9fee8d4a292c image, four CPUs/2GiB, before/after TSC, unchanged million-instruction budget and inherited 2048-versus-upstream-256 subprogram cap. No canonical IR/BTF/image copy is made. The whole-image linked headline remains RT's separate cohort; coverage refreshes remain twice daily.
'''
    retired=raw/'retirement.json.gz'
    if retired.exists():
        row=json.loads(gzip.decompress(retired.read_bytes()))['retirement']
        write(out/'retirement.csv',[row])
        text+=f"\nAfter the result and its analysis/CSVs were pushed, {row['archived_members_byte_compared']} archived file members were byte-compared before retiring `{row['path']}`: {row['regular_files']} regular files /{row['allocated_file_bytes']} allocated file bytes. [Retirement](retirement.csv). All generated CSVs reproduce byte-for-byte after deletion. Only the active whole-image census build remains;compressed evidence and borrowed images remain. Allocated file bytes do not establish exclusive disk reclamation.\n"
    (out/'analysis.md').write_text(text)
    return counts

def main():
    parser=argparse.ArgumentParser();parser.add_argument('--raw',type=Path,required=True);parser.add_argument('--out',type=Path,required=True);a=parser.parse_args()
    print(json.dumps(extract(a.raw.resolve(),a.out.resolve())))

if __name__=='__main__':main()
