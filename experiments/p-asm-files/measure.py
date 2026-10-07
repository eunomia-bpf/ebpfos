#!/usr/bin/env python3
"""Join a C++ emitted call graph with M2 and measured assembly admissions."""
import argparse
import csv
import json
import sys
import tarfile
from collections import Counter
from pathlib import Path

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'m2-busybox-set'))
from closure_analysis import admitted_closures, configured_coverage, configured_barriers


def read_run_json(directory, name):
    if directory.is_dir():
        return json.loads((directory/name).read_text())
    archive=directory if directory.name.endswith('.tar.gz') else Path(str(directory)+'.tar.gz')
    root=archive.name[:-len('.tar.gz')]
    with tarfile.open(archive,'r:gz') as raw:
        return json.load(raw.extractfile(root+'/'+name))


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--census',type=Path,required=True)
    parser.add_argument('--emitted-graph',type=Path,required=True)
    parser.add_argument('--outcomes',type=Path,required=True)
    parser.add_argument('--weights-run',type=Path)
    parser.add_argument('--run',type=Path,action='append',default=[],help='completed assembly run directory or .tar.gz archive (repeatable)')
    parser.add_argument('--output',type=Path,required=True)
    args=parser.parse_args()
    census=json.loads(args.census.read_text())
    original={r['function']:r for r in census['call_graph']}
    graph={n:dict(r) for n,r in original.items()}
    definitions=set()
    for row in csv.DictReader(args.emitted_graph.open(),delimiter='\t'):
        name=row['caller']
        if row['kind']=='definition':
            definitions.add(name)
            graph[name]={'function':name,'declaration':False,'callees':[],
                         'indirect_sites':0,'assembly_sites':0,'intrinsics':[]}
        elif row['kind']=='direct':
            graph[name]['callees'].append(row['callee'])
        elif row['kind']=='indirect':graph[name]['indirect_sites']+=1
        elif row['kind']=='inline_assembly':graph[name]['assembly_sites']+=1
        else:raise ValueError(row)
    for r in graph.values():r['callees']=sorted(set(r['callees']))
    for name,old in original.items():
        if old['declaration']:continue
        assert name in definitions
        assert set(old['callees'])==set(graph[name]['callees']),name
        assert old['indirect_sites']==graph[name]['indirect_sites'],name
        assert old['assembly_sites']==graph[name]['assembly_sites'],name
    new_definitions=sorted(definitions-{n for n,r in original.items() if not r['declaration']})
    supplied=json.loads(args.outcomes.read_text())['results']
    own=[]
    runs=args.run+([args.weights_run] if args.weights_run else [])
    if not runs: parser.error('at least one --run is required')
    for directory in runs:
        run=read_run_json(directory,'summary.json')
        functions=run['functions']
        bodies=set(read_run_json(directory,'admission-bodies.json'))
        assert run['canonical_admission'] and run['differences']==0
        assert set(functions)<=bodies
        own.append({'compiled_source_functions':functions,'admitted_source_functions':functions,
            'external_native_dependencies':[],'unresolved_indirect_calls':0,
            'entry':'write_closure_driver','verified_program_functions':sorted(bodies),
            'context':run.get('context','private fixture; no original kernel caller context credited'),
            'raw':str(directory if directory.exists() else Path(str(directory)+'.tar.gz'))})
    records={r['function']:r for r in census['functions']}
    image=Counter(census['image_functions'])
    old_qualified=admitted_closures(original,supplied)
    qualified=admitted_closures(graph,supplied+own)
    before,_=configured_coverage(original,records,image,old_qualified)
    after,_=configured_coverage(graph,records,image,qualified)
    old_barriers=configured_barriers(original,image,old_qualified)
    new_barriers=configured_barriers(graph,image,qualified)
    transitions=[{'function':name,'before':old_barriers[name],'after':new_barriers[name],
                  'next_requirements':records.get(name,{}).get('idioms',[])}
                 for name in sorted(image) if old_barriers[name]=='closure_reaches_unavailable_body'
                 and new_barriers[name]!=old_barriers[name]]
    report={'before':before,'after':after,'image_functions':sum(image.values()),
            'headline_before':len(old_qualified & set(image)),
            'headline_after':len(qualified & set(image)),
            'new_qualified':sorted(qualified-old_qualified),
            'source_definitions_added':new_definitions,
            'left_closure_reaches_unavailable_body':before['closure_reaches_unavailable_body']-after['closure_reaches_unavailable_body'],
            'existing_caller_transitions':transitions,
            'admissions':own}
    args.output.write_text(json.dumps(report,indent=2)+'\n')
    print(json.dumps({k:v for k,v in report.items() if k!='admissions'},indent=2))


if __name__=='__main__':main()
