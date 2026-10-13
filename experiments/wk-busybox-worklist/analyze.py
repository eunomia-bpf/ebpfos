"""Read a completed WK run; build the complete BusyBox closure repair worklist.

No compilation or verification is performed. Auxiliaries use recovered named
verifier successes and the completed run's full blocker census.
"""
import argparse
from collections import Counter, defaultdict
import csv
from fractions import Fraction
import gzip
import io
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / 'experiments/wk-whole-kernel'))
from reachability import Reachability
from busybox_coverage import trace_names
from report import compiler_cause, owner, cause as own_cause


def packed(path, data):
    path.write_bytes(gzip.compress(json.dumps(data, sort_keys=True).encode(), mtime=0))


def csv_parts(base, rows, limit=950000):
    """Keep each committed CSV below 1 MB without abbreviating causes."""
    parts, stream = [], io.StringIO()
    writer = csv.DictWriter(stream, fieldnames=list(rows[0]), lineterminator='\n')
    writer.writeheader()
    for row in rows:
        cell = io.StringIO()
        csv.DictWriter(cell, fieldnames=list(row), lineterminator='\n').writerow(row)
        if len((stream.getvalue()+cell.getvalue()).encode()) > limit:
            parts.append(stream.getvalue())
            stream = io.StringIO(); writer = csv.DictWriter(stream, fieldnames=list(rows[0]), lineterminator='\n');writer.writeheader()
        stream.write(cell.getvalue())
    parts.append(stream.getvalue())
    paths=[]
    for number, data in enumerate(parts, 1):
        path=base.with_name(base.name+f'-{number:02}.csv');path.write_text(data)
        assert path.stat().st_size<=1000000 and b'\r' not in path.read_bytes()
        paths.append(path)
    return paths


def greedy(needs, names, target):
    """Forced blockers, then whole-path completion packages by cost/new paths.

An individual function often has zero immediate closure gain. Packages add all
remaining blockers of a path. Greedy selection is followed by deletion of
unnecessary nonmandatory repairs; it is a feasible upper bound, not an optimality
claim. Counting > eligible-target blocked paths establishes a lower bound.
"""
    bit={n:1<<i for i,n in enumerate(names)}
    masks={r:sum(bit[n] for n in missing) for r,missing in needs.items()}
    frequency=Counter(n for missing in needs.values() for n in missing)
    mandatory={n for n in names if frequency[n]>len(needs)-target}
    selected=sum(bit[n] for n in mandatory)
    grouped=Counter(masks.values())
    def coverage(value):return sum(count for mask,count in grouped.items() if not mask&~value)
    initial=sum(count for mask,count in grouped.items() if not mask)
    steps=[dict(step=0,action='mandatory',added=selected.bit_count(),new_paths=coverage(selected)-initial,closed_paths=coverage(selected),total_repairs=selected.bit_count())]
    while coverage(selected)<target:
        packages={mask&~selected for mask in grouped}-{0}
        ranked=[]
        for package in packages:
            gain=sum(count for mask,count in grouped.items() if mask&~selected and not mask&~(selected|package))
            ranked.append(((Fraction(package.bit_count(),gain),package.bit_count(),-gain,package),package,gain))
        _,package,gain=min(ranked)
        selected|=package
        steps.append(dict(step=len(steps),action='greedy package',added=package.bit_count(),new_paths=gain,closed_paths=coverage(selected),total_repairs=selected.bit_count()))
    # Delete lower-impact additions first; retain the independently forced set.
    removed=[]
    chosen={n for n in names if selected&bit[n]}
    for name in sorted(chosen-mandatory,key=lambda n:(frequency[n],n)):
        candidate=selected&~bit[name]
        if coverage(candidate)>=target:selected=candidate;removed.append(name)
    chosen={n for n in names if selected&bit[n]}
    closed={r for r,mask in masks.items() if not mask&~selected}
    assert mandatory<=chosen and len(closed)>=target
    assert all(any(not masks[r]&~selected and masks[r]&bit[n] for r in masks) for n in chosen-mandatory)
    return chosen,mandatory,closed,steps,removed


def analyze(run, recovered, out):
    summary=json.loads(gzip.decompress((run/'summary.json.gz').read_bytes()))
    assert not summary['diagnostic']
    originals={r['function']:r for r in map(json.loads,gzip.open(run/'per-function.jsonl.gz','rt'))}
    graph={r['function']:r for r in csv.DictReader(gzip.open(run/'functions.tsv.gz','rt'),delimiter='\t')}
    names=trace_names(ROOT/'experiments/m2-busybox-set/canonical-executed.tsv')
    assert len(names)==1012 and names<=originals.keys()
    body=set(originals);aux=set(graph)-body
    recovery=json.loads(gzip.decompress(recovered.read_bytes()))
    assert len(recovery['admitted'])==summary['auxiliary']['admitted']
    admitted={n for n,r in originals.items() if r['admitted']}|set(recovery['admitted'])
    blockers={r['callee']:dict(r) for r in summary['busybox']['blocking_callees']}
    assert not summary['busybox']['retained_auxiliary_verdicts_unavailable']
    reach=Reachability(graph)
    closures={n:reach(n) for n in sorted(names)}
    union=set().union(*(members for members,_,_ in closures.values()))
    external=set().union(*(unknown for _,unknown,_ in closures.values()))
    provided={n for n in union if graph[n]['native_entry']}
    # The existing blocker census skips admitted/native bodies unless an open
    # source call remains. Verify every non-native missing own body is present.
    missing_own=union-admitted-provided
    assert missing_own<=blockers.keys(),sorted(missing_own-blockers.keys())[:10]
    assert (union&aux)-blockers.keys()-provided<=admitted
    assert set(blockers)<=union|external
    unavailable=set(blockers)-graph.keys()
    assert unavailable==external
    native_roots=names&provided
    eligible=names-native_roots
    needs={n:((members|unknown)&blockers.keys()) for n,(members,unknown,_) in closures.items() if n in eligible}
    baseline={n for n in eligible if not needs[n]}
    assert baseline=={n for n in names if originals[n]['closure_complete']}
    assert len(baseline)==60
    frequencies=Counter(n for path in needs.values() for n in path)
    assert all(frequencies[n]==blockers[n]['functions'] for n in blockers)
    # Normalize an indirect-edge label to a recorded compiler failure where
    # possible; a compiled open edge is still SC work, not a made-up rejection.
    for name, record in blockers.items():
        if record['state']=='indirect source edge':
            row=originals.get(name) or recovery['rows'][name]['row']
            if not row['compiled']:
                cause=row.get('compiler_cause')
                if not cause:cause,_=compiler_cause(row,row.get('compiler_message',''))
                record.update(cause=cause,owner=owner(cause,[]))
            elif name in originals:
                actual=own_cause(row)
                record.update(cause=actual,owner=owner(actual,[]))
            else:record.update(cause='unresolved indirect source edge',owner='SC')
    # The whole-run dependency rank retains MC/ABI evidence absent from the
    # BusyBox census's generic external-target label. Use that recorded cause.
    dependency_details={r['callee']:r for r in summary['blocking_callees']}
    for name in external:
        detail=dependency_details.get(name,{})
        if detail.get('compiler_cause'):
            blockers[name].update(cause=detail['compiler_cause'],owner=detail['owner'])
    target=summary['busybox']['target_minimum']
    chosen,mandatory,closed,steps,removed=greedy(needs,sorted(blockers),target)
    mandatory_closed={n for n,missing in needs.items() if not missing-mandatory}
    remaining=set(needs)-mandatory_closed
    # A distinct required nonmandatory function for each remaining path gives
    # a stronger lower bound than frequency alone. Prefer each path's root.
    witnesses={n:n for n in remaining if n in needs[n]-mandatory}
    used=set(witnesses.values())
    for root in sorted(remaining-witnesses.keys()):
        choices=sorted((needs[root]-mandatory-used)&graph.keys())
        if not choices:break
        witnesses[root]=choices[0];used.add(choices[0])
    witnesses_complete=(set(witnesses)==remaining and len(used)==len(remaining))
    minimum_functions=(len(mandatory&graph.keys())+max(0,target-len(mandatory_closed))) if witnesses_complete else None
    minimum_total=(len(mandatory)+max(0,target-len(mandatory_closed))) if witnesses_complete else None
    minimum_proved=witnesses_complete and len(chosen)==minimum_total and len(chosen&graph.keys())==minimum_functions
    # Keep binding prerequisites visible. Own-body admission alone leaves
    # external and indirect edges open and cannot be promoted to closure.
    own_only_closed={n for n,(members,unknown,indirect) in closures.items() if n in eligible and not unknown and not indirect}
    records=[]
    for name in sorted(union|external,key=lambda n:(-frequencies[n],n)):
        if name in provided:state,kind,cause,lane='native provided','native body','declared native boundary; no eBPF own-body credit','Native set'
        elif name not in graph:state,kind,cause,lane='unavailable','external binding',blockers[name]['cause'],blockers[name]['owner']
        elif name in admitted:
            state='admitted';kind='open call binding' if name in blockers else 'body';cause=blockers[name]['cause'] if name in blockers else '';lane=blockers[name]['owner'] if name in blockers else ''
        else:
            state='not admitted';kind='body';cause=blockers[name]['cause'];lane=blockers[name]['owner']
        indirect=name in graph and bool(int(graph[name]['indirect']))
        records.append(dict(function=name,cause=cause,owner=lane,paths_blocked=frequencies[name],own_body_state=state,kind=kind,greedy_80=int(name in chosen),mandatory_80=int(name in mandatory),closure_cause='unresolved indirect source edge' if indirect else '',closure_owner='SC' if indirect else ''))
    files=csv_parts(out/'functions',records)
    groups=defaultdict(list)
    for row in records:
        if row['function'] in blockers:groups[(row['cause'],row['owner'],row['kind'],row['own_body_state'])].append(row)
    group_rows=[dict(cause=cause,owner=lane,kind=kind,own_body_state=state,functions=len(rows),path_function_pairs=sum(row['paths_blocked'] for row in rows)) for (cause,lane,kind,state),rows in groups.items()]
    group_rows.sort(key=lambda r:(-r['functions'],r['cause'],r['owner']))
    files+=csv_parts(out/'causes',group_rows)
    files+=csv_parts(out/'greedy-steps',steps)
    path_rows=[dict(function=n,current_closed=int(n in baseline),native_trace_entry=int(n in native_roots),blockers=len(needs.get(n,())),greedy_80_closed=int(n in closed)) for n in sorted(names)]
    files+=csv_parts(out/'paths',path_rows)
    if witnesses_complete:
        files+=csv_parts(out/'lower-bound-witnesses',[dict(function=n,required_nonmandatory_function=witnesses[n]) for n in sorted(witnesses)])
    totals=dict(run=run.name,trace_paths=len(names),union_bodies=len(union),external_targets=len(external),own_body_admitted=len(union&admitted),own_body_not_admitted=len(union-admitted),native_provided=len(provided),non_native_own_not_admitted=len(missing_own),original_bodies=len(union&body),auxiliary_bodies=len(union&aux),original_admitted=len(union&body&admitted),auxiliary_admitted=len(union&aux&admitted),body_failures_by_owner=dict(Counter(blockers[n]['owner'] for n in missing_own)),all_obligations_by_owner=dict(Counter(row['owner'] for row in records if row['function'] in blockers)),open_admitted_functions=len(set(blockers)&admitted),baseline_closed=len(baseline),native_trace_entries=sorted(native_roots),target=target,greedy_repairs=len(chosen),greedy_function_repairs=len(chosen&graph.keys()),greedy_body_admissions=len(chosen&missing_own),greedy_external_bindings=len(chosen&external),greedy_open_admitted_functions=len(chosen&admitted),greedy_paths=len(closed),mandatory_lower_bound=len(mandatory),mandatory_functions=len(mandatory&graph.keys()),mandatory_external=len(mandatory&external),own_admission_only_ceiling=len(own_only_closed),removed=len(removed),files=[p.name for p in files])
    raw=run/'busybox-worklist-readback';raw.mkdir(exist_ok=True)
    totals.update(mandatory_closed=len(mandatory_closed),minimum_functions=minimum_functions,
                  minimum_total=minimum_total,minimum_proved=minimum_proved,distinct_path_witnesses=len(witnesses),
                  source_indirect_functions=sum(bool(int(graph[n]['indirect'])) for n in union))
    files+=csv_parts(out/'counts',[dict(metric=k,value=json.dumps(v,sort_keys=True) if isinstance(v,(dict,list)) else v) for k,v in totals.items() if k!='files'])
    totals['files']=[p.name for p in files]
    packed(raw/'calculation.json.gz',dict(totals=totals,closures={n:dict(members=sorted(m),external=sorted(e),indirect=i) for n,(m,e,i) in closures.items()},blockers=blockers,selected=sorted(chosen),mandatory=sorted(mandatory),closed=sorted(closed),witnesses=witnesses))
    return totals,files


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--run',type=Path,required=True)
    parser.add_argument('--recovered-auxiliary',type=Path,required=True)
    parser.add_argument('--output',type=Path,required=True)
    args=parser.parse_args();args.output.mkdir(parents=True,exist_ok=True)
    totals,files=analyze(args.run,args.recovered_auxiliary,args.output)
    print(json.dumps(totals,sort_keys=True))
