"""Prepare a census-selected publication request; never a loader or safety gate.

Uses the existing retained service-path table and paginated publication
reader. Definition selection, actual loader entry mapping and execution
policy are separate records.
"""
import argparse
from collections import Counter,defaultdict
from concurrent.futures import ThreadPoolExecutor
import csv
import json
from pathlib import Path
import sys

ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT))
from tools.aot.link import read_tiers

HERE=Path(__file__).resolve().parent
STAGES=ROOT/'experiments/measure/rungs/04-isolation/2026-11-20/stages'


def selection(rows):
    counts=Counter(row['function'] for row in rows)
    selected=[];excluded=[]
    for row in rows:
        accepted=(counts[row['function']]==1 and row['match']=='exact' and
                  row['published_verified']=='1' and row['published_tier']=='verified')
        (selected if accepted else excluded).append(dict(row,
            selection='requested' if accepted else 'excluded',
            reason='unique exact census-accepted definition' if accepted else
                'duplicate retained name' if counts[row['function']]!=1 else
                'unmatched/ambiguous name' if row['match']!='exact' else
                'census definition is '+(row.get('published_tier') or 'unknown')))
    return selected,excluded


def prepare(args):
    with args.paths.open() as stream:rows=list(csv.DictReader(stream))
    selected,excluded=selection(rows)
    with ThreadPoolExecutor(max_workers=2) as pool:
        verification,compilation=list(pool.map(read_tiers,(args.verification,args.compilation)))
    verified=defaultdict(list);compiled=defaultdict(list)
    for row in verification:
        if row['record']=='function':verified[row['function']].append(row)
    for row in compilation:
        if row['record']=='function':compiled[row['function']].append(row)
    names=sorted(row['function'] for row in selected)
    args.out.mkdir(parents=True,exist_ok=True)
    for name,records in (('publication-definitions',selected),('excluded-definitions',excluded)):
        keys=list(records[0]) if records else ['function']
        with (args.out/(name+'.csv')).open('w',newline='') as stream:
            writer=csv.DictWriter(stream,fieldnames=keys);writer.writeheader();writer.writerows(records)
    (args.out/'functions.json').write_text(json.dumps(names,indent=2)+'\n')
    requests=[dict(id='case5-census1802-view',family='case5',files=str(args.files),functions=names)]
    (args.out/'requests.json').write_text(json.dumps(requests,indent=2)+'\n')
    candidates=json.loads(args.reproducers.read_text())
    records=[]
    for candidate in candidates:
        functions=[]
        for name in candidate['functions']:
            source=compiled[name][0] if len(compiled[name])==1 else {}
            verdict=verified[name][0] if len(verified[name])==1 else {}
            functions.append(dict(function=name,exact_compiled=len(compiled[name])==1 and source.get('compiled')=='1',
                source=source.get('source'),verified=verdict.get('verified'),tier=verdict.get('tier'),
                requested_in_view=name in names))
        records.append(dict(candidate,functions_in_image=functions,
            image_functions_present=all(f['exact_compiled'] for f in functions),
            actual_guest_reproducer='unmeasured; use only retained executable inputs'))
    (args.out/'reproducers.json').write_text(json.dumps(records,indent=2)+'\n')
    flat=[dict(id=r['id'],function=f['function'],image_functions_present=r['image_functions_present'],
        source_url=r['url'],kind=r['kind'],expected=r['expected'],**{k:v for k,v in f.items() if k!='function'})
          for r in records for f in r['functions_in_image']]
    with (args.out/'reproducer-functions.csv').open('w',newline='') as stream:
        writer=csv.DictWriter(stream,fieldnames=list(flat[0]));writer.writeheader();writer.writerows(flat)
    counts=Counter(r.get('published_tier') or 'unmatched' for r in rows if r['match']=='exact')
    summary=dict(report_only=True,retained=len(rows),exact_matches=sum(r['match']=='exact' for r in rows),
        requested_verified_definitions=len(names),matched_tiers=dict(counts),
        unmatched=sum(r['match']!='exact' for r in rows),reproducer_candidates=len(records),
        candidates_with_image_functions=sum(r['image_functions_present'] for r in records),
        actual_published_entries=None,actual_verified_execution=None,
        kernel='c6426300d83284b1a41d6fc039ca20944912e017',census_job=1802,
        source_paths=str(args.paths),publication=str(args.verification),
        limits=['static retained paths have indirect-transfer gaps','requested definitions are not necessarily independently bindable entries',
            'unreplaced callees retain the image baseline','image-link --verified-only is compatibility spelling, not a tier gate',
            'publication uses trusted loading; historical accepted labels and actual runtime flags stay separate'],
        build=False,producer=False,guest=False)
    (args.out/'summary.json').write_text(json.dumps(summary,indent=2)+'\n')
    return summary


def main():
    parser=argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument('--paths',type=Path,default=HERE/'census1802-all-paths-definitions.csv')
    parser.add_argument('--verification',type=Path,default=STAGES/'verification.csv')
    parser.add_argument('--compilation',type=Path,default=STAGES/'compilation.csv')
    parser.add_argument('--files',type=Path,default=Path('/workspaces/store/trees/edit-loop-native/inputs/prepared/export/files.json'))
    parser.add_argument('--reproducers',type=Path,default=HERE/'view-20261123/reproducers.json')
    parser.add_argument('--out',type=Path,required=True)
    parser.add_argument('--dry-run',action='store_true')
    args=parser.parse_args()
    if args.dry_run:
        print(json.dumps(dict(paths=str(args.paths),verification=str(args.verification),files=str(args.files),
            output=str(args.out),build=False,producer=False,guest=False)))
    else:print(json.dumps(prepare(args)))


if __name__=='__main__':main()
