"""Read emitted-body scope facts over complete, saved compiled populations."""
import argparse,json,subprocess
from collections import Counter
from pathlib import Path
import sys
sys.path.insert(0, str(Path(__file__).resolve().parents[3]))
from tools.common import thread_map


from tools.common import read_packed_json as read
from tools.common import write_packed
from tools.common import write_csv as write
from tools.common import json_lines


def packed(path,data):
    write_packed(path, data, binary=isinstance(data, bytes))


def table(path,rows,fields=None):
    write(path, rows, fields)


def write_tiers(config, raw, out, tier_raw):
    from tools.componentizer.scope.prepare import context_records
    import tools.componentizer.scope.prepare as formatter
    tier_raw.mkdir(parents=True,exist_ok=True);out.mkdir(parents=True,exist_ok=True)
    frozen=read(config['frozen_file']);summaries=[];frozen_rows=[];changes=[]
    for label,spec in config['inputs'].items():
        rows={int(index):row for index,row in read(spec['rows']).items()}
        before={index:dict(row) for index,row in rows.items()}
        contexts={int(row['id']):row for row in json_lines(spec['context_records']) if row}
        observations={int(row['id']):row for path in sorted((raw/label).glob('*.jsonl.gz'))
                      for row in json_lines(path) if row}
        strict_file=raw/'strict-positive-recheck'/f'{label}.jsonl.gz'
        strict={int(row['id']):row for row in json_lines(strict_file) if row} if strict_file.is_file() else {}
        for index,row in strict.items():observations[index]=row
        records=[]
        for index,observation in sorted(observations.items()):
            if index in contexts and index in rows:
                records.append(dict(contexts[index],preparation_scope_record=observation))
        context_records(records,rows)
        selected=[row for index,row in sorted(rows.items()) if row['compiled']]
        gains=[row for row in selected if row['verifier_tier_complete'] and not before[int(row['id'])]['verifier_tier_complete']]
        losses=[row for row in selected if not row['verifier_tier_complete'] and before[int(row['id'])]['verifier_tier_complete']]
        compact=[]
        for row in selected:
            index=int(row['id']);previous=before[index]
            compact.append(dict(id=index,function=row['function'],observed_function=observations.get(index,{}).get('function'),tier=row['verifier_tier'],
                tier_complete=row['verifier_tier_complete'],derived_basis=row.get('scope_derived_basis'),
                preparation_status=row.get('scope_preparation_status'),
                preparation_options='unrecorded' if row.get('scope_preparation_options') is None else '+'.join(row['scope_preparation_options']),
                context_options='+'.join(row.get('scope_context_options') or []),
                observed_body_stop=row.get('scope_body_stop'),body_admitted=row['admitted']))
            if row['verifier_tier_complete'] and not previous['verifier_tier_complete']:
                changes.append(dict(input=label,id=index,function=row['function'],
                    tier_before=previous['verifier_tier'],tier_after=row['verifier_tier'],
                    body_before=previous['admitted'],body_after=row['admitted']))
        for offset in range(0,len(compact),2000):
            table(out/f'{label}-functions-{offset//2000:02d}.csv',compact[offset:offset+2000])
        complete=[row for row in selected if row['verifier_tier_complete']]
        table(out/f'{label}-unmatched-observations.csv',[dict(id=index,function=row.get('function'),source_record_present=index in rows,context_record_present=index in contexts) for index,row in observations.items() if index not in rows or index not in contexts],['id','function','source_record_present','context_record_present'])
        summary=dict(input=label,compiled=len(selected),observed_records=len(records),unobserved_compiled=sum(int(row['id']) not in {int(record['id']) for record in records} for row in selected),
            complete_tiers_before=sum(row['verifier_tier_complete'] for row in before.values() if row['compiled']),
            complete_tiers_after=len(complete),tier_gains=len(gains),tier_losses=len(losses),
            recorded_body_admissions_with_complete_tier=sum(row['admitted'] for row in complete),
            incomplete_tiers=len(selected)-len(complete),body_before=sum(row['admitted'] for row in selected),
            body_after=sum(row['admitted'] for row in selected),programs_rewritten=0,
            new_KVM_runs=0,new_admissions=0,fully_proven_total='unknown',in_place_bindings_replayed=False)
        summaries.append(summary);print(json.dumps(summary),flush=True)
        by_name={row['function']:row for row in rows.values()}
        for cohort,names in frozen.items():
            part=[by_name[name] for name in names if name in by_name and by_name[name]['compiled']]
            frozen_rows.append(dict(input=label,cohort=cohort,names=len(names),compiled_before=len(part),
                compiled_after=len(part),compile_losses=0,body_before=sum(row['admitted'] for row in part),
                body_after=sum(row['admitted'] for row in part),body_losses=0,
                complete_tiers_before=sum(before[int(row['id'])]['verifier_tier_complete'] for row in part),
                complete_tiers_after=sum(row['verifier_tier_complete'] for row in part),
                recorded_body_admissions_with_complete_tier=sum(row['admitted'] and row['verifier_tier_complete'] for row in part),
                in_place_bindings_replayed=False))
        packed(tier_raw/label/'rows.json.gz',rows)
        packed(tier_raw/label/'context-records.jsonl.gz',b''.join(json.dumps(record).encode()+b'\n' for record in records))
    table(out/'results.csv',summaries);table(out/'frozen.csv',frozen_rows);table(out/'changes.csv',changes,['input','id','function','tier_before','tier_after','body_before','body_after'])
    packed(tier_raw/'summary.json.gz',summaries)


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--config',type=Path,required=True)
    parser.add_argument('--raw',type=Path,required=True)
    parser.add_argument('--out',type=Path,required=True)
    parser.add_argument('--work',type=Path,required=True)
    parser.add_argument('--tool',type=Path,required=True)
    parser.add_argument('--jobs',type=int,default=4)
    parser.add_argument('--report-only',action='store_true')
    parser.add_argument('--write-tiers',type=Path)
    args=parser.parse_args();config=json.loads(args.config.read_text())
    if args.write_tiers:
        write_tiers(config,args.raw,args.out,args.write_tiers)
        return
    memory=subprocess.check_output(['free','-g'])
    args.raw.mkdir(parents=True,exist_ok=True);args.out.mkdir(parents=True,exist_ok=True)
    packed(args.raw/'memory-before.txt.gz',memory)
    tool=args.tool.resolve()
    packed(args.raw/'config.json.gz',args.config.read_bytes())
    functions={};contexts={};units={};observations={};jobs=[]
    for label,spec in config['inputs'].items():
        functions[label]={int(i):r for i,r in read(spec['rows']).items()}
        contexts[label]={int(r['id']):r for r in json_lines(spec['context_records']) if r}
        units[label]=Path(spec['units']);ids=sorted(contexts[label]);observations[label]=[]
        for shard in range(args.jobs*2):jobs.append((label,shard,ids[shard::args.jobs*2]))
    def inspect(job):
        label,shard,ids=job;work=args.work/label;work.mkdir(parents=True,exist_ok=True)
        manifest=work/f'{shard}.tsv';manifest.write_text(''.join(
            f"{i}\t{functions[label].get(i,{}).get('function',contexts[label][i].get('function',''))}\t{units[label]/f'{i}.bc.gz'}\n" for i in ids))
        argv=[str(tool),'--records',str(manifest)]
        result=subprocess.run(argv,capture_output=True)
        dest=args.raw/label;packed(dest/f'{shard}.command.json.gz',dict(argv=argv,returncode=result.returncode))
        packed(dest/f'{shard}.jsonl.gz',result.stdout);packed(dest/f'{shard}.stderr.gz',result.stderr)
        packed(dest/f'{shard}.manifest.tsv.gz',manifest.read_bytes());result.check_returncode()
        rows=[json.loads(line) for line in result.stdout.splitlines()]
        return label,rows
    if args.report_only:
        for label,shard,ids in jobs:
            rows=list(json_lines(args.raw/label/f'{shard}.jsonl.gz'))
            observations[label]+=rows
    else:
        with thread_map(inspect, jobs, jobs=args.jobs, futures=True) as completed:
            for future in completed:
                label,rows=future.result();observations[label]+=rows
                print(label,'read',len(observations[label]),flush=True)
    summaries=[];ranking=[];frozen_rows=[]
    frozen=read(config['frozen_file'])
    for label in config['inputs']:
        known_ids=set(functions[label])&set(contexts[label])
        unmatched=[row for row in observations[label] if int(row['id']) not in known_ids]
        table(args.out/f'{label}-unmatched-observations.csv',[dict(id=row['id'],function=row.get('function'),source_record_present=int(row['id']) in functions[label],context_record_present=int(row['id']) in contexts[label]) for row in unmatched],['id','function','source_record_present','context_record_present'])
        counts=Counter();body_counts=Counter();candidates=[];compact=[]
        for observation in observations[label]:
            index=int(observation['id'])
            if index not in known_ids:continue
            old=functions[label][index];context=contexts[label][index]
            previous=context['preparation_scope_record']
            if not old['verifier_tier_complete']:
                reason=observation['scope_closed_scalar_stop'] or 'closed_scalar_candidate'
                counts[reason]+=1;body_counts[reason]+=bool(old['admitted'])
            if observation['scope_closed_scalar_candidate'] and not context['D_candidate']:
                candidates.append((old,observation))
            compact.append(dict(id=index,function=old['function'],observed_function=observation.get('function'),body_admitted=old['admitted'],
                tier_complete_before=old['verifier_tier_complete'],
                closed_scalar_candidate=observation['scope_closed_scalar_candidate'],
                stop=observation['scope_closed_scalar_stop'],local_stop=observation['scope_closed_scalar_local_stop'],
                private_stack_accesses=observation['scope_private_stack_accesses'],
                defined_calls=observation['scope_defined_calls']))
        before=sum(r['compiled'] and r['verifier_tier_complete'] for r in functions[label].values())
        gains=sum(not old['verifier_tier_complete'] for old,_ in candidates)
        losses=sum(old['verifier_tier_complete'] and not r['scope_closed_scalar_candidate'] for r in observations[label] if int(r['id']) in known_ids and (old:=functions[label][int(r['id'])]))
        summaries.append(dict(input=label,compiled=sum(bool(row['compiled']) for row in functions[label].values()),observed_records=len(compact),unmatched_observations=len(unmatched),unobserved_compiled=sum(bool(row['compiled']) and index not in {int(r['id']) for r in observations[label]} for index,row in functions[label].items()),complete_before=before,
            closed_scalar_candidates=len(candidates),new_complete_candidates=gains,
            previous_complete_outside_new_class=losses,
            new_candidate_body_proofs=sum(old['admitted'] and not old['verifier_tier_complete'] for old,_ in candidates),
            private_stack_candidates=sum(r['scope_private_stack_accesses']>0 for _,r in candidates),
            defined_call_candidates=sum(r['scope_defined_calls']>0 for _,r in candidates),

            programs_rewritten=0,new_KVM_runs=0,new_admissions=0,tiers_enabled=False))
        for rank,(reason,count) in enumerate(counts.most_common(),1):
            ranking.append(dict(input=label,rank=rank,remaining_class=reason,functions=count,body_admitted=body_counts[reason]))
        compact.sort(key=lambda row:row['id'])
        for offset in range(0,len(compact),2000):
            table(args.out/f'{label}-functions-{offset//2000:02d}.csv',compact[offset:offset+2000])
        by_name={row['function']:row for row in functions[label].values()}
        facts={int(row['id']):row for row in observations[label]}
        for cohort,names in frozen.items():
            selected=[by_name[name] for name in names if name in by_name and by_name[name]['compiled']]
            observed=[row for row in selected if int(row['id']) in facts and int(row['id']) in known_ids]
            new=[row for row in observed if not row['verifier_tier_complete'] and facts[int(row['id'])]['scope_closed_scalar_candidate'] and not contexts[label][int(row['id'])]['D_candidate']]
            frozen_rows.append(dict(input=label,cohort=cohort,names=len(names),compiled_before=len(selected),
                compiled_after=len(selected),compile_losses=0,observed_compiled=len(observed),unobserved_compiled=len(selected)-len(observed),body_before=sum(row['admitted'] for row in selected),
                body_after=sum(row['admitted'] for row in selected),body_losses=0,
                complete_tiers_before=sum(row['verifier_tier_complete'] for row in selected),
                new_complete_candidates=len(new),new_candidate_body_proofs=sum(row['admitted'] for row in new),
                in_place_bindings_replayed=False))
        print(json.dumps(summaries[-1]),flush=True)
    table(args.out/'results.csv',summaries);table(args.out/'ranking.csv',ranking,['input','rank','remaining_class','functions','body_admitted']);table(args.out/'frozen.csv',frozen_rows)
    packed(args.raw/'summary.json.gz',summaries)
