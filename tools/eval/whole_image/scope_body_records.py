#!/usr/bin/env python3
"""Read emitted-body scope facts over complete, saved compiled populations."""
import argparse,csv,gzip,hashlib,json,subprocess
from collections import Counter
from concurrent.futures import ThreadPoolExecutor,as_completed
from pathlib import Path


def read(path):
    with gzip.open(path,'rt') as stream:return json.load(stream)


def packed(path,data):
    path.parent.mkdir(parents=True,exist_ok=True)
    path.write_bytes(gzip.compress(data if isinstance(data,bytes) else json.dumps(data).encode(),mtime=0))


def table(path,rows):
    with path.open('w') as stream:
        writer=csv.DictWriter(stream,fieldnames=list(rows[0]),lineterminator='\n')
        writer.writeheader();writer.writerows(rows)
    assert path.stat().st_size<=1000000,path


def write_tiers(config, raw, out, tier_raw):
    from tools.componentizer.scope.prepare import context_records
    import tools.componentizer.scope.prepare as formatter
    tier_raw.mkdir(parents=True,exist_ok=True);out.mkdir(parents=True,exist_ok=True)
    frozen=read(config['frozen_file']);summaries=[];frozen_rows=[];changes=[]
    packed(tier_raw/'formatter.py.gz',Path(formatter.__file__).read_bytes())
    packed(tier_raw/'reader.py.gz',Path(__file__).read_bytes())
    for label,spec in config['inputs'].items():
        rows={int(index):row for index,row in read(spec['rows']).items()}
        before={index:dict(row) for index,row in rows.items()}
        with gzip.open(spec['context_records'],'rt') as stream:
            contexts={int(row['id']):row for line in stream if (row:=json.loads(line))}
        observations={int(row['id']):row for path in sorted((raw/label).glob('*.jsonl.gz'))
                      for line in gzip.open(path,'rt') if (row:=json.loads(line))}
        with gzip.open(raw/'strict-positive-recheck'/f'{label}.jsonl.gz','rt') as stream:
            strict={int(row['id']):row for line in stream if (row:=json.loads(line))}
        assert set(strict)=={index for index,row in observations.items() if row['scope_closed_scalar_candidate']}
        for index,row in strict.items():
            assert row['function']==observations[index]['function']
            assert row['scope_closed_scalar_candidate']
            observations[index]=row
        assert set(observations)==set(contexts)=={index for index,row in rows.items() if row['compiled']}
        records=[]
        for index,observation in sorted(observations.items()):
            previous=contexts[index]['preparation_scope_record']
            assert observation['function']==rows[index]['function']
            assert observation['scope_record_status']==previous['scope_record_status']
            assert observation['verifier_scope_options']==previous['verifier_scope_options']
            records.append(dict(contexts[index],preparation_scope_record=observation))
        context_records(records,rows)
        selected=[row for index,row in sorted(rows.items()) if row['compiled']]
        gains=[row for row in selected if row['verifier_tier_complete'] and not before[int(row['id'])]['verifier_tier_complete']]
        losses=[row for row in selected if not row['verifier_tier_complete'] and before[int(row['id'])]['verifier_tier_complete']]
        assert not losses
        assert all(row['function']==before[index]['function'] and row['compiled']==before[index]['compiled']
                   and row['admitted']==before[index]['admitted'] for index,row in rows.items())
        compact=[]
        for row in selected:
            index=int(row['id']);previous=before[index]
            compact.append(dict(id=index,function=row['function'],tier=row['verifier_tier'],
                tier_complete=row['verifier_tier_complete'],derived_basis=row['scope_derived_basis'],
                preparation_status=row['scope_preparation_status'],
                preparation_options='unrecorded' if row['scope_preparation_options'] is None else '+'.join(row['scope_preparation_options']),
                context_options='+'.join(row['scope_context_options']),
                observed_body_stop=row['scope_body_stop'],body_admitted=row['admitted']))
            if row['verifier_tier_complete'] and not previous['verifier_tier_complete']:
                changes.append(dict(input=label,id=index,function=row['function'],
                    tier_before=previous['verifier_tier'],tier_after=row['verifier_tier'],
                    body_before=previous['admitted'],body_after=row['admitted']))
        for offset in range(0,len(compact),2000):
            table(out/f'{label}-functions-{offset//2000:02d}.csv',compact[offset:offset+2000])
        complete=[row for row in selected if row['verifier_tier_complete']]
        summary=dict(input=label,compiled=len(selected),
            complete_tiers_before=sum(row['verifier_tier_complete'] for row in before.values() if row['compiled']),
            complete_tiers_after=len(complete),tier_gains=len(gains),tier_losses=len(losses),
            known_no_narrowing_body_proofs=sum(row['admitted'] for row in complete),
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
                known_no_narrowing_body_proofs=sum(row['admitted'] and row['verifier_tier_complete'] for row in part),
                in_place_bindings_replayed=False))
        packed(tier_raw/label/'rows.json.gz',rows)
        packed(tier_raw/label/'context-records.jsonl.gz',b''.join(json.dumps(record).encode()+b'\n' for record in records))
    table(out/'results.csv',summaries);table(out/'frozen.csv',frozen_rows);table(out/'changes.csv',changes)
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
    memory=subprocess.check_output(['free','-g']);assert int(memory.splitlines()[1].split()[-1])>=6
    args.raw.mkdir(parents=True,exist_ok=True);args.out.mkdir(parents=True,exist_ok=True)
    packed(args.raw/'memory-before.txt.gz',memory)
    tool=args.tool.resolve();tool_bytes=tool.read_bytes();packed(args.raw/'scope-arguments.gz',tool_bytes)
    packed(args.raw/('report-reader.py.gz' if args.report_only else 'reader.py.gz'),Path(__file__).read_bytes())
    packed(args.raw/'config.json.gz',args.config.read_bytes())
    functions={};contexts={};units={};aggregates={};observations={};jobs=[]
    def digest(label):
        digest=hashlib.sha256()
        for index in sorted(contexts[label]):
            digest.update(str(index).encode())
            digest.update(hashlib.sha256((units[label]/f'{index}.bc.gz').read_bytes()).digest())
        return digest.hexdigest()
    for label,spec in config['inputs'].items():
        functions[label]={int(i):r for i,r in read(spec['rows']).items()}
        with gzip.open(spec['context_records'],'rt') as stream:
            contexts[label]={int(r['id']):r for line in stream if (r:=json.loads(line))}
        units[label]=Path(spec['units']);ids=sorted(contexts[label]);observations[label]=[]
        assert set(ids)=={i for i,r in functions[label].items() if r['compiled']}
        aggregates[label]=digest(label);assert aggregates[label]==spec['input_aggregate_sha256']
        for shard in range(args.jobs*2):jobs.append((label,shard,ids[shard::args.jobs*2]))
    def inspect(job):
        label,shard,ids=job;work=args.work/label;work.mkdir(parents=True,exist_ok=True)
        manifest=work/f'{shard}.tsv';manifest.write_text(''.join(
            f"{i}\t{functions[label][i]['function']}\t{units[label]/f'{i}.bc.gz'}\n" for i in ids))
        argv=[str(tool),'--records',str(manifest)]
        result=subprocess.run(argv,capture_output=True)
        dest=args.raw/label;packed(dest/f'{shard}.command.json.gz',dict(argv=argv,returncode=result.returncode))
        packed(dest/f'{shard}.jsonl.gz',result.stdout);packed(dest/f'{shard}.stderr.gz',result.stderr)
        packed(dest/f'{shard}.manifest.tsv.gz',manifest.read_bytes());result.check_returncode()
        rows=[json.loads(line) for line in result.stdout.splitlines()]
        assert [(int(r['id']),r['function']) for r in rows]==[(i,functions[label][i]['function']) for i in ids]
        return label,rows
    if args.report_only:
        for label,shard,ids in jobs:
            with gzip.open(args.raw/label/f'{shard}.jsonl.gz','rt') as stream:
                rows=[json.loads(line) for line in stream]
            assert [(int(r['id']),r['function']) for r in rows]==[(i,functions[label][i]['function']) for i in ids]
            observations[label]+=rows
    else:
        with ThreadPoolExecutor(max_workers=args.jobs) as pool:
            for future in as_completed([pool.submit(inspect,job) for job in jobs]):
                label,rows=future.result();observations[label]+=rows
                print(label,'read',len(observations[label]),flush=True)
    summaries=[];ranking=[];frozen_rows=[]
    frozen=read(config['frozen_file'])
    for label in config['inputs']:
        assert len(observations[label])==len(contexts[label]);assert digest(label)==aggregates[label]
        counts=Counter();body_counts=Counter();candidates=[];compact=[]
        for observation in observations[label]:
            index=int(observation['id']);old=functions[label][index];context=contexts[label][index]
            previous=context['preparation_scope_record']
            assert observation['scope_record_status']==previous['scope_record_status']
            assert observation['verifier_scope_options']==previous['verifier_scope_options']
            if not old['verifier_tier_complete']:
                reason=observation['scope_closed_scalar_stop'] or 'closed_scalar_candidate'
                counts[reason]+=1;body_counts[reason]+=bool(old['admitted'])
            if observation['scope_closed_scalar_candidate'] and not context['D_candidate']:
                candidates.append((old,observation))
            compact.append(dict(id=index,function=old['function'],body_admitted=old['admitted'],
                tier_complete_before=old['verifier_tier_complete'],
                closed_scalar_candidate=observation['scope_closed_scalar_candidate'],
                stop=observation['scope_closed_scalar_stop'],local_stop=observation['scope_closed_scalar_local_stop'],
                private_stack_accesses=observation['scope_private_stack_accesses'],
                defined_calls=observation['scope_defined_calls']))
        before=sum(r['compiled'] and r['verifier_tier_complete'] for r in functions[label].values())
        gains=sum(not old['verifier_tier_complete'] for old,_ in candidates)
        losses=sum(old['verifier_tier_complete'] and not r['scope_closed_scalar_candidate'] for r in observations[label] if (old:=functions[label][int(r['id'])]))
        summaries.append(dict(input=label,compiled=len(contexts[label]),complete_before=before,
            closed_scalar_candidates=len(candidates),new_complete_candidates=gains,
            previous_complete_outside_new_class=losses,
            new_candidate_body_proofs=sum(old['admitted'] and not old['verifier_tier_complete'] for old,_ in candidates),
            private_stack_candidates=sum(r['scope_private_stack_accesses']>0 for _,r in candidates),
            defined_call_candidates=sum(r['scope_defined_calls']>0 for _,r in candidates),
            input_sha256_before=aggregates[label],input_sha256_after=digest(label),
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
            new=[row for row in selected if not row['verifier_tier_complete'] and facts[row['id']]['scope_closed_scalar_candidate'] and not contexts[label][row['id']]['D_candidate']]
            frozen_rows.append(dict(input=label,cohort=cohort,names=len(names),compiled_before=len(selected),
                compiled_after=len(selected),compile_losses=0,body_before=sum(row['admitted'] for row in selected),
                body_after=sum(row['admitted'] for row in selected),body_losses=0,
                complete_tiers_before=sum(row['verifier_tier_complete'] for row in selected),
                new_complete_candidates=len(new),new_candidate_body_proofs=sum(row['admitted'] for row in new),
                in_place_bindings_replayed=False))
        print(json.dumps(summaries[-1]),flush=True)
    assert tool.read_bytes()==tool_bytes
    table(args.out/'results.csv',summaries);table(args.out/'ranking.csv',ranking);table(args.out/'frozen.csv',frozen_rows)
    packed(args.raw/'summary.json.gz',summaries)


if __name__=='__main__':main()
