#!/usr/bin/env python3
"""Report compiler-owned argument profiles over saved complete populations."""
import argparse,csv,gzip,json,sys
from collections import Counter
from pathlib import Path
from scope_body_records import read,packed,table


def known(row):
    return set(row.get('scope_preparation_options') or []) | set(row.get('scope_context_options') or []) | set(row.get('scope_argument_options') or [])


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--config',type=Path,required=True)
    parser.add_argument('--facts',type=Path,required=True)
    parser.add_argument('--out',type=Path,required=True)
    parser.add_argument('--raw',type=Path,required=True)
    parser.add_argument('--apply',action='store_true')
    args=parser.parse_args();config=json.loads(args.config.read_text())
    args.out.mkdir(parents=True,exist_ok=True);args.raw.mkdir(parents=True,exist_ok=True)
    packed(args.raw/'reader.py.gz',Path(__file__).read_bytes())
    packed(args.raw/'config.json.gz',args.config.read_bytes())
    summaries=[];frozen_rows=[];ranking=[];projections=[]
    frozen=read(config['frozen_file'])
    for label,spec in config['inputs'].items():
        rows={int(index):row for index,row in read(spec['rows']).items()}
        before={index:dict(row) for index,row in rows.items()}
        with gzip.open(spec['context_records'],'rt') as stream:
            contexts={int(row['id']):row for line in stream if(row:=json.loads(line))}
        observations={int(row['id']):row for path in sorted((args.facts/label).glob('*.jsonl.gz'))
                      for line in gzip.open(path,'rt') if(row:=json.loads(line))}
        assert set(contexts)==set(observations)=={index for index,row in rows.items() if row['compiled']}
        merged=[];observed={};classes=Counter();class_bodies=Counter()
        for index,observation in sorted(observations.items()):
            old=contexts[index]['preparation_scope_record']
            assert observation['function']==rows[index]['function']
            assert observation['scope_record_status']==old['scope_record_status']
            assert observation['verifier_scope_options']==old['verifier_scope_options']
            contract=observation['scope_argument_contracts'];observed[index]=contract['options']
            kind=('+'.join(contract['options']) or 'no_recognized_owned_profile') if contract['options'] is not None else contract['status']
            classes[kind]+=1;class_bodies[kind]+=bool(rows[index]['admitted'])
            merged.append(dict(contexts[index],preparation_scope_record=observation))
        if args.apply:
            sys.path.insert(0,str(Path(__file__).resolve().parents[3]))
            from tools.componentizer.scope.prepare import context_records
            import tools.componentizer.scope.prepare as formatter
            packed(args.raw/'formatter.py.gz',Path(formatter.__file__).read_bytes())
            context_records(merged,rows)
        selected=[row for index,row in sorted(rows.items()) if row['compiled']]
        assert all(row['compiled']==before[index]['compiled'] and row['admitted']==before[index]['admitted']
                   and row['function']==before[index]['function'] for index,row in rows.items())
        compact=[]
        for row in selected:
            index=int(row['id']);old=before[index];observation=observations[index]['scope_argument_contracts']
            compact.append(dict(id=index,function=row['function'],tier_before=old['verifier_tier'],
                tier_after=row['verifier_tier'],tier_complete_before=old['verifier_tier_complete'],
                tier_complete_after=row['verifier_tier_complete'],contract_status=observation['status'],
                observed_argument_options='unrecorded' if observed[index] is None else '+'.join(observed[index]),
                newly_observed_options='+'.join(sorted(set(observed[index] or [])-known(old))),
                preparation_status=row['scope_preparation_status'],
                preparation_options='unrecorded' if row['scope_preparation_options'] is None else '+'.join(row['scope_preparation_options']),
                context_options='+'.join(row['scope_context_options']),historical_body_admitted=row['admitted']))
        for offset in range(0,len(compact),2000):
            table(args.out/f'{label}-functions-{offset//2000:02d}.csv',compact[offset:offset+2000])
        summary=dict(input=label,compiled=len(selected),
            observed_A_functions=sum('A' in (observed[int(row['id'])] or []) for row in selected),
            observed_B_functions=sum('B' in (observed[int(row['id'])] or []) for row in selected),
            observed_A_or_B_functions=sum(bool(observed[int(row['id'])]) for row in selected),
            newly_observed_option_functions=sum(bool(set(observed[int(row['id'])] or [])-known(before[int(row['id'])])) for row in selected),
            new_nonempty_partial_tiers=sum(row['verifier_tier']!='unrecorded' and before[int(row['id'])]['verifier_tier']=='unrecorded' for row in selected),
            complete_tiers_before=sum(before[int(row['id'])]['verifier_tier_complete'] for row in selected),
            complete_tiers_after=sum(row['verifier_tier_complete'] for row in selected),
            historical_body_before=sum(row['admitted'] for row in selected),
            historical_body_after=sum(row['admitted'] for row in selected),
            programs_rewritten=0,new_KVM_runs=0,new_admissions=0,tier_rule_enabled=args.apply,
            fully_proven_total='unknown',in_place_bindings_replayed=False)
        summaries.append(summary);print(json.dumps(summary),flush=True)
        for rank,(kind,count) in enumerate(classes.most_common(),1):
            ranking.append(dict(input=label,rank=rank,observation_class=kind,functions=count,historical_body_admitted=class_bodies[kind]))
        by_name={row['function']:row for row in rows.values()}
        for cohort,names in frozen.items():
            part=[by_name[name] for name in names if name in by_name and by_name[name]['compiled']]
            frozen_rows.append(dict(input=label,cohort=cohort,names=len(names),compiled_before=len(part),compiled_after=len(part),
                compile_losses=0,historical_body_before=sum(row['admitted'] for row in part),
                historical_body_after=sum(row['admitted'] for row in part),body_losses=0,
                observed_A_or_B_functions=sum(bool(observed[int(row['id'])]) for row in part),
                complete_tiers_before=sum(before[int(row['id'])]['verifier_tier_complete'] for row in part),
                complete_tiers_after=sum(row['verifier_tier_complete'] for row in part),in_place_bindings_replayed=False))
        if args.apply:
            from tiers import project
            group_control=None;frozen_control=None
            for phase,data in [('before',before),('after',rows)]:
                source=args.raw/label/(phase+'-source.jsonl.gz')
                packed(source,b''.join(json.dumps(row).encode()+b'\n' for _,row in sorted(data.items())))
                destination=args.raw/label/('normal-tier-'+phase)
                projection=project(source,None,destination,Path(config['frozen_file']))
                if group_control is None:group_control=projection['groups']
                assert projection['groups']==group_control
                frozen_projection=(destination/'frozen-source.csv').read_bytes()
                if frozen_control is None:frozen_control=frozen_projection
                assert frozen_projection==frozen_control
                projected=[]
                for part in sorted(destination.glob('functions-*.csv')):
                    with part.open() as stream:projected.extend(csv.DictReader(stream))
                projections.append(dict(input=label,phase=phase,functions=len(projected),
                    compiled=sum(row['compiled']=='1' for row in projected),
                    historical_body_admitted=sum(row['own_body_admitted']=='1' for row in projected),
                    known_partial_functions=sum(row['tier']=='unrecorded' and row['recorded_scope_options']!='unrecorded' for row in projected),
                    complete_scope_records=sum(row['scope_record_complete']=='1' for row in projected),
                    complete_tier_groups_unchanged=True,frozen_source_counts_unchanged=True,
                    entry_bindings_replayed=False))
        packed(args.raw/label/'rows.json.gz',rows)
        packed(args.raw/label/'context-records.jsonl.gz',b''.join(json.dumps(record).encode()+b'\n' for record in merged))
    table(args.out/'results.csv',summaries);table(args.out/'frozen.csv',frozen_rows);table(args.out/'ranking.csv',ranking)
    packed(args.raw/'summary.json.gz',summaries)
    if projections:table(args.out/'normal-projection.csv',projections)


if __name__=='__main__':main()
