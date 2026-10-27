#!/usr/bin/env python3
"""Measure positive CPU/context scope observations over all compiled functions."""
import argparse,gzip,hashlib,json,subprocess,sys
from collections import Counter
from concurrent.futures import ThreadPoolExecutor,as_completed
from pathlib import Path
from scope_body_records import read,packed,table


def load_rows(path):
    if str(path).endswith('.jsonl.gz'):
        with gzip.open(path,'rt') as stream:return {int(row['id']):row for line in stream if(row:=json.loads(line))}
    return {int(index):row for index,row in read(path).items()}


def known(row):
    return set(row.get('scope_preparation_options') or []) | set(row.get('scope_argument_options') or []) | set(row.get('scope_context_options') or [])


def candidate(record,observation):
    options=observation['scope_closed_body_options']
    sources=set(record['D_context_sources']) | set(observation['scope_context_sources_observed'])
    needed=known(record.get('formatted_row',{})) | ({'D'} if sources else set())
    if options not in ([],['D']) or observation['scope_record_status'] not in ('absent','recorded'):return None
    if not needed<=set(options):return None
    return options


def run(config,tool,raw,out,work,jobs=2,report_only=False):
    sys.path.insert(0,str(Path(__file__).resolve().parents[3]))
    from tools.componentizer.scope.prepare import context_records
    import tools.componentizer.scope.prepare as formatter
    raw.mkdir(parents=True,exist_ok=True);out.mkdir(parents=True,exist_ok=True)
    packed(raw/'reader.py.gz',Path(__file__).read_bytes());packed(raw/'formatter-before.py.gz',Path(formatter.__file__).read_bytes())
    packed(raw/'config.json.gz',config);tool_bytes=tool.read_bytes();packed(raw/'scope-arguments.gz',tool_bytes)
    frozen=read(config['frozen_file']);summaries=[];frozen_rows=[];rankings=[]
    for label,spec in config['inputs'].items():
        rows=load_rows(spec['rows'])
        with gzip.open(spec['context_records'],'rt') as stream:
            contexts={int(row['id']):row for line in stream if(row:=json.loads(line))}
        context_records(list(contexts.values()),rows)
        ids=sorted(index for index,row in rows.items() if row['compiled'])
        assert set(ids)==set(contexts)
        units=Path(spec['units'])
        def digest():
            result=hashlib.sha256()
            for index in ids:
                result.update(str(index).encode());result.update(hashlib.sha256((units/f'{index}.bc.gz').read_bytes()).digest())
            return result.hexdigest()
        before=digest()
        if 'input_aggregate_sha256' in spec:assert before==spec['input_aggregate_sha256']
        def scan(shard):
            selected=ids[shard::jobs*2];folder=work/label;folder.mkdir(parents=True,exist_ok=True)
            manifest=folder/f'{shard}.tsv';manifest.write_text(''.join(f"{index}\t{rows[index]['function']}\t{units/f'{index}.bc.gz'}\n" for index in selected))
            path=raw/label/f'{shard}.jsonl.gz'
            if not report_only:
                argv=[str(tool),'--records',str(manifest)];result=subprocess.run(argv,capture_output=True)
                packed(path,result.stdout);packed(raw/label/f'{shard}.stderr.gz',result.stderr)
                packed(raw/label/f'{shard}.command.json.gz',dict(argv=argv,returncode=result.returncode))
                packed(raw/label/f'{shard}.manifest.tsv.gz',manifest.read_bytes());result.check_returncode()
            with gzip.open(path,'rt') as stream:facts=[json.loads(line) for line in stream]
            assert [(int(row['id']),row['function']) for row in facts]==[(index,rows[index]['function']) for index in selected]
            print(label,'completed shard',shard,'functions',len(facts),flush=True)
            return facts
        observations={}
        with ThreadPoolExecutor(max_workers=jobs) as pool:
            for future in as_completed([pool.submit(scan,shard) for shard in range(jobs*2)]):
                for row in future.result():observations[int(row['id'])]=row
        assert set(observations)==set(contexts)
        assert digest()==before and tool.read_bytes()==tool_bytes
        compact=[];counts=Counter();new_D=0;gains=0;losses=0;complete_D=0;observed_D=0
        proposals={}
        for index in ids:
            row=rows[index];observation=observations[index];previous=contexts[index]['preparation_scope_record']
            assert observation['scope_record_status']==previous['scope_record_status']
            assert observation['verifier_scope_options']==previous['verifier_scope_options']
            assert observation['scope_argument_contracts']==previous['scope_argument_contracts']
            sources=set(contexts[index]['D_context_sources']) | set(observation['scope_context_sources_observed'])
            partial=known(row) | ({'D'} if sources else set())
            proposed=candidate(dict(contexts[index],formatted_row=row),observation);proposals[index]=proposed
            new_D+=bool(sources) and 'D' not in known(row);observed_D+=bool(sources)
            gains+=proposed is not None and not row['verifier_tier_complete']
            losses+=proposed is None and row['verifier_tier_complete'];complete_D+=proposed==['D']
            reason=('complete_D_candidate' if proposed==['D'] else 'complete_empty_candidate' if proposed==[] else observation['scope_closed_scalar_stop'] or 'known_option_outside_closed_body')
            if not row['verifier_tier_complete']:counts[reason]+=1
            compact.append(dict(id=index,function=row['function'],tier_before=row['verifier_tier'],
                complete_before=row['verifier_tier_complete'],tier_after=row['verifier_tier'],
                complete_after=row['verifier_tier_complete'],
                recorded_options_before='+'.join(sorted(known(row))) or ('none' if row['verifier_tier_complete'] else 'unrecorded'),
                observed_context_sources=';'.join(sorted(sources)),new_D='D' in partial and 'D' not in known(row),
                closed_body_options='unrecorded' if observation['scope_closed_body_options'] is None else '+'.join(observation['scope_closed_body_options']) or 'none',
                candidate_complete_tier='unrecorded' if proposed is None else '+'.join(proposed) or 'no_scope_options',
                partial_options_after='+'.join(sorted(partial)) or ('none' if row['verifier_tier_complete'] else 'unrecorded'),remaining_class=reason,
                admission_measured=False,binding_measured=False))
        assert not losses,'positive context observation invalidated an existing complete tier'
        for offset in range(0,len(compact),2000):table(out/f'{label}-functions-{offset//2000:02d}.csv',compact[offset:offset+2000])
        summary=dict(input=label,compiled=len(ids),context_functions_before=sum('D' in known(rows[index]) for index in ids),
            context_functions_after=observed_D,new_D_functions=new_D,
            complete_tiers_before=sum(rows[index]['verifier_tier_complete'] for index in ids),
            candidate_complete_D=complete_D,new_complete_tier_candidates=gains,complete_tier_losses=losses,
            input_sha256_before=before,input_sha256_after=digest(),programs_rewritten=0,
            new_KVM_runs=0,admissions_measured=False,bindings_measured=False,tier_rule_enabled=False,fully_proven_total='unknown')
        summaries.append(summary);print(json.dumps(summary),flush=True)
        by_name={row['function']:index for index,row in rows.items()}
        for cohort,names in frozen.items():
            selected=[by_name[name] for name in names if name in by_name and rows[by_name[name]]['compiled']]
            frozen_rows.append(dict(input=label,cohort=cohort,names=len(names),compiled_before=len(selected),compiled_after=len(selected),compile_losses=0,
                new_D_functions=sum(bool(set(contexts[index]['D_context_sources']) | set(observations[index]['scope_context_sources_observed'])) and 'D' not in known(rows[index]) for index in selected),
                complete_tiers_before=sum(rows[index]['verifier_tier_complete'] for index in selected),
                new_complete_D_candidates=sum(proposals[index]==['D'] and not rows[index]['verifier_tier_complete'] for index in selected),
                complete_tier_losses=sum(proposals[index] is None and rows[index]['verifier_tier_complete'] for index in selected),
                admissions_measured=False,entry_bindings_replayed=False))
        for rank,(reason,count) in enumerate(counts.most_common(),1):rankings.append(dict(input=label,rank=rank,remaining_class=reason,functions=count))
        packed(raw/label/'rows-before.json.gz',rows)
    table(out/'results.csv',summaries);table(out/'frozen.csv',frozen_rows);table(out/'ranking.csv',rankings)
    packed(raw/'summary.json.gz',summaries)
    return summaries


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    for name in ['config','tool','raw','out','work']:parser.add_argument('--'+name,type=Path,required=True)
    parser.add_argument('--jobs',type=int,default=2);parser.add_argument('--report-only',action='store_true')
    args=parser.parse_args();config=json.loads(args.config.read_text())
    memory=subprocess.check_output(['free','-g']);assert int(memory.splitlines()[1].split()[-1])>=6
    args.raw.mkdir(parents=True,exist_ok=True);packed(args.raw/'memory-before.txt.gz',memory)
    run(config,args.tool.resolve(),args.raw,args.out,args.work,args.jobs,args.report_only)


if __name__=='__main__':main()
