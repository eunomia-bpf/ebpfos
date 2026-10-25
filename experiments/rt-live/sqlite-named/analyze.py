#!/usr/bin/env python3
"""Retain every matched SQLite policy window and its compatibility scope."""
import argparse,csv,gzip,json,random,statistics,sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[3]))
from runtime.link.pipeline import check_plan
from runtime.process.task_cohort import collect
from runtime.link.named_cohort import write,rows

def table(root,arm,name):return list(csv.DictReader(gzip.decompress((root/arm/(name+'.gz')).read_bytes()).decode().splitlines()))
def bootstrap(ratios):
    generator=random.Random(20261019)
    medians=sorted(statistics.median(generator.choices(ratios,k=len(ratios)))for _ in range(10000))
    return medians[249],medians[9749]

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--raw',type=Path,required=True);parser.add_argument('--out',type=Path,required=True)
    parser.add_argument('--observed-only',action='store_true')
    args=parser.parse_args();args.out.mkdir(parents=True,exist_ok=True)
    runs=['observed']if args.observed_only else['observed','priced-1','priced-2']
    applications=[];pairs=[];checks=[];objects=[];differentials=[];clocks=[]
    for run in runs:
        root=args.raw/run;plan=json.loads(gzip.decompress((root/'plan.json.gz').read_bytes()));check_plan(plan,root)
        assert ('observer.o'in plan['files'])==(run=='observed')
        blocks=1 if run=='observed'else 32
        for arm in ['native','compiled']:
            local=table(root,arm,'pairs.csv');assert len(local)==5*blocks
            by_sequence={int(r['sequence']):r for r in local};assert len(by_sequence)==len(local)
            for index,r in enumerate(local):
                assert int(r['sequence'])==index+1 and int(r['block'])==index//5 and r['errors']=='0'
                assert r['cell']==['native','unchanged','eager','per-process','reverse'][(index%5+index//5)%5]
                assert int(r['end_ns'])-int(r['begin_ns'])==int(r['makespan_ns'])>0
                pairs.append(dict(run=run,arm=arm,**r))
            ids=set();pids=set();groups=[]
            for group in range(2):
                data=table(root,arm,f'applications-{group}.csv');assert len(data)==len(local)
                assert len({r['pid']for r in data})==1
                groups.append(data)
                for r in data:
                    assert int(r['group'])==group and r['pid']==r['pgrp']and r['errors']=='0'
                    assert int(r['cpu'])==1+((group+int(r['block']))%2)
                    assert int(r['queries'])==int(r['units'])==(100 if group else 8)
                    pair=by_sequence[int(r['sequence'])];assert pair['cell']==r['cell']and pair['block']==r['block']
                    assert int(pair['begin_ns'])<=int(r['begin_ns'])<int(r['end_ns'])<=int(pair['end_ns'])
                    wanted=0 if r['cell']=='native'else 1 if r['cell']=='unchanged'else 2 if r['cell']=='eager'else(1 if group else 2)if r['cell']=='per-process'else(2 if group else 1)
                    assert int(r['version'])==(wanted if arm=='compiled'else 0)
                    applications.append(dict(run=run,arm=arm,**r));pids.add(r['pid'])
                control=table(root,arm,f'checks-{group}.csv');assert len(control)==16 and all(r['errors']=='0'for r in control)
                checks.extend(dict(run=run,arm=arm,**r)for r in control)
                obj=table(root,arm,f'object-{group}.csv');assert len(obj)==1 and obj[0]['access']=='0'and obj[0]['bytes']=='67268608'
                ids.add((obj[0]['device'],obj[0]['inode']));objects.extend(dict(run=run,arm=arm,**r)for r in obj)
            assert len(ids)==1 and len(pids)==2
            for first,second,pair in zip(groups[0],groups[1],local):
                overlap=min(int(first['end_ns']),int(second['end_ns']))-max(int(first['begin_ns']),int(second['begin_ns']))
                assert overlap==int(pair['overlap_ns'])
            scalar=lambda name:gzip.decompress((root/arm/(name+'.gz')).read_bytes()).decode().strip()
            assert scalar('database-before.sha256')==scalar('database-after.sha256')
            clocks.append(dict(run=run,arm=arm,clock_before=scalar('clock-before'),clock_after=scalar('clock-after'),version=scalar('version'),sqlite=scalar('sqlite-version.txt'),database_sha256=scalar('database-after.sha256').split()[0]))
        differentials.extend(dict(run=run,**r)for r in json.loads(gzip.decompress((root/'differential.json.gz').read_bytes())))
    _,metrics=collect(args.raw/'observed',args.out/'live')
    observed_counts=rows(args.out/'live/task-counts.csv');worker_counts=[]
    workers={r['pid']:int(r['group'])for r in applications if r['run']=='observed'and r['arm']=='compiled'}
    for group in range(2):
        for version in [1,2]:
            selected=[r for r in observed_counts if workers.get(r['pid'])==group and int(r['version'])==version]
            assert len(selected)==1
            expected=205 if group else 21
            assert int(selected[0]['calls'])==expected
            worker_counts.append(dict(group=group,version=version,pid=selected[0]['pid'],calls=expected,sqlite_requests=200 if group else 16,diagnostic_mapping_calls=5))
    setup=[r for r in observed_counts if r['pid']not in workers]
    comparisons=[];summaries=[];distributions=[]
    for run in runs:
        for arm in ['native','compiled']:
            for cell in ['native','unchanged','eager','per-process','reverse']:
                population=[int(r['makespan_ns'])for r in pairs if r['run']==run and r['arm']==arm and r['cell']==cell]
                summaries.append(dict(run=run,arm=arm,cell=cell,pairs=len(population),median_ns=statistics.median(population),min_ns=min(population),max_ns=max(population),price_credit=run!='observed'))
        if run=='observed':continue
        for group in ['0','1']:
            for cell in ['native','unchanged','eager','per-process','reverse']:
                times=sorted(int(r['end_ns'])-int(r['begin_ns'])for r in applications if r['run']==run and r['arm']=='compiled'and r['group']==group and r['cell']==cell)
                distributions.append(dict(run=run,group=group,cell=cell,batches=len(times),median_ns=statistics.median(times),p95_ns=times[30],p99_ns=times[-1],max_ns=max(times)))
        for uniform in ['native','unchanged','eager']:
            mixed=sorted((r for r in pairs if r['run']==run and r['arm']=='compiled'and r['cell']=='per-process'),key=lambda r:int(r['block']))
            baseline=sorted((r for r in pairs if r['run']==run and r['arm']=='compiled'and r['cell']==uniform),key=lambda r:int(r['block']))
            ratios=[int(a['makespan_ns'])/int(b['makespan_ns'])for a,b in zip(mixed,baseline)]
            low,high=bootstrap(ratios);mixed_median=statistics.median(int(r['makespan_ns'])for r in mixed);baseline_median=statistics.median(int(r['makespan_ns'])for r in baseline)
            comparisons.append(dict(run=run,uniform=uniform,matched_blocks=len(ratios),mixed_median_ns=mixed_median,uniform_median_ns=baseline_median,gain_percent=(1-mixed_median/baseline_median)*100,paired_ratio_median=statistics.median(ratios),paired_bootstrap_low=low,paired_bootstrap_high=high,paired_wins=sum(r<1 for r in ratios),worst_paired_ratio=max(ratios),median_win=mixed_median<baseline_median,interval_below_parity=high<1))
    acceptance=dict(probe_free_placements=len(runs)-1,all_declared_uniform_medians_beaten=bool(comparisons)and all(r['median_win']for r in comparisons),all_paired_intervals_below_parity=bool(comparisons)and all(r['interval_below_parity']for r in comparisons),nonoverlapping_pairs=sum(int(r['overlap_ns'])<=0 for r in pairs),compiled_worker_calls=sum(r['calls']for r in worker_counts),compiled_setup_calls=sum(int(r['calls'])for r in setup),new_linked_names=0,independent_compiled_stateful_algorithms=False,per_call_cost='not measured')
    for name,data in [('applications',applications),('pairs',pairs),('checks',checks),('objects',objects),('differentials',differentials),('clocks',clocks),('worker-counts',worker_counts),('summary',summaries),('acceptance',[acceptance])]:write(args.out/(name+'.csv'),data)
    write(args.out/'setup-counts.csv',setup,['session','function','version','tgid','pid','calls'])
    if comparisons:write(args.out/'comparisons.csv',comparisons)
    if distributions:write(args.out/'application-distributions.csv',distributions)
    inputs=[];input_maps=[]
    for run in runs:
        data=json.loads(gzip.decompress((args.raw/(run+'-inputs.json.gz')).read_bytes()))
        inputs.extend(dict(run=run,**r)for r in data);input_maps.append({r['path']:r['sha256']for r in data})
    common=set.intersection(*(set(m)for m in input_maps))
    assert all(len({m[path]for m in input_maps})==1 for path in common)
    write(args.out/'run-inputs.csv',inputs)
    write(args.out/'checks-summary.csv',[dict(kvm_workload_boots=2*len(runs),matched_job_pairs=len(pairs),checked_sqlite_requests=sum(int(r['queries'])for r in applications),compatibility_observations=len(checks),stdout_hash_comparisons=len(differentials),all_job_pairs_overlap=all(int(r['overlap_ns'])>0 for r in pairs),source_versions_admitted=2,existing_in_place_names=1,new_in_place_names=0)])
    exports=[]
    for run in runs:
        for version,index in [(1,2),(2,5)]:
            for row in table(args.raw/run,'compiled',f'session-0/candidate{index}.exports.csv'):
                if row['function']=='__x64_sys_mmap':exports.append(dict(run=run,version=version,**row))
    assert len(exports)==2*len(runs)
    write(args.out/'jit-exports.csv',exports)
    admissions=[]
    for kind,label in [('original-source','prior-image'),('original-current','original'),('eager-current','eager')]:
        row=json.loads(gzip.decompress((args.raw/kind/'independent-verified.json.gz').read_bytes()))[0];verdict=row['verdict']
        admissions.append(dict(version=label,function=row['function'],compiled=row['ready'],admitted=verdict['admitted'],stage=verdict['stage'],rc=verdict['rc'],load_instructions=verdict['load_instructions'],global_functions=verdict['global_functions'],global_root_verified=verdict['global_root_verified'],verifier_attempted=verdict['stock_verifier_attempted'],diagnostic=verdict['libbpf_log'].strip()))
    write(args.out/'source-admission.csv',admissions)
    interfaces=json.loads(gzip.decompress((args.raw/'image-build-final-encoder/native-abi-interfaces.json.gz').read_bytes()))
    write(args.out/'native-interface.csv',[dict(function=row['function'],native_body=row['native_body'],native_symbol=row['native_symbol'],tail_words=row['tail_words'],argument_order=json.dumps(row['argument_order']),status=row['status'])for unit in interfaces for row in unit['result']['scalar_packets']['entries']])
    write(args.out/'inputs.csv',json.loads(gzip.decompress((args.raw/'observed-inputs.json.gz').read_bytes())))
    print(json.dumps(metrics));print(json.dumps(acceptance))

if __name__=='__main__':main()
