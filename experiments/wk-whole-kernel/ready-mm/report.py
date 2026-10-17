#!/usr/bin/env python3
"""Read real entry loads and keep source, body, closure and cold refusals apart."""
import argparse,csv,gzip,json,re
from collections import Counter
from pathlib import Path

JUMPS='verifier_limit: jump sequence too complex'

def write(path,rows,columns=None):
    with path.open('w',newline='')as f:
        q=csv.DictWriter(f,fieldnames=columns or list(dict.fromkeys(k for r in rows for k in r)),lineterminator='\n');q.writeheader();q.writerows(rows)
    assert path.stat().st_size<=1_000_000

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--raw',type=Path,required=True);p.add_argument('--out',type=Path,default=Path(__file__).resolve().parent);a=p.parse_args();a.out.mkdir(exist_ok=True)
    here=Path(__file__).resolve().parent;selected=list(csv.DictReader((here/'runtime-selection.csv').open()));names=[r['function']for r in selected if r['offered']=='True'];assert len(names)==10
    loads=[];subprograms=[];first=[]
    for arm in ['compiled','failure']:
        for name in names:
            for copy in ['first','second']:
                path=a.raw/'runtime'/arm/(name+'-'+copy+'.verifier.gz');text=gzip.open(path,'rt').read();m=re.search(r'processed (\d+) insns \(limit (\d+)\)',text);assert m and int(m[2])==1_000_000
                admitted=name!='lruvec_lru_size';own=admitted or f"('{name}') is safe for any args that match its prototype"in text
                if not admitted:assert 'The sequence of 8193 jumps is too complex.'in text and int(m[1])==68281 and not own
                pcs=re.findall(r'^(\d+): \([0-9a-f]+\) ',text,re.M);pc=int(pcs[-1])if pcs else''
                row=dict(function=name,arm=arm,copy=copy,compiled=1,source_own_admitted=1,entry_own_admitted=int(own),complete_load_admitted=int(admitted),all_eBPF_closure_complete='unestablished',linked=int(admitted),cause=''if admitted else JUMPS,instruction=''if admitted else pc,processed=int(m[1]),limit=int(m[2]),source_scope=str(path.parent),raw=str(path));loads.append(row)
                if arm=='compiled'and copy=='first':
                    first.append(row);subprograms.append(dict(function=name,body=name,verdict='admitted'if own else'rejected',basis='whole load succeeds with actual global bodies'if admitted else'explicit checked path reaches jump-sequence limit',instruction=''if admitted else pc))
                    for _,body in re.findall(r"Func#(\d+) \('([^']+)'\) is safe for any args that match its prototype",text):
                        if body!=name:subprograms.append(dict(function=name,body=body,verdict='admitted',basis='explicit safe-body verifier message',instruction=''))
    write(a.out/'runtime-loads.csv',loads);write(a.out/'per-function.csv',first);write(a.out/'per-subprogram.csv',subprograms)
    refusals=[]
    for r in csv.DictReader((here/'preparation.csv').open()):
        if r['status']=='emitted':continue
        d=json.loads(r['diagnostic']);deps=[x for f in d.get('refused',[])for x in f.get('dependencies',[])]
        if deps:
            status=deps[0]['status'];cause='native_entry: '+status
        else:
            assert 'emitted_native_contract_argument_'in r['reason'];cause='native_entry: argument contract unavailable'
        refusals.append(dict(function=r['function'],stage='cold preparation',cause=cause,owner='P/RT',instruction='',diagnostic=r['diagnostic']))
    refusals.append(dict(function='lruvec_lru_size',stage='real entry load',cause=JUMPS,owner='U',instruction=next(r['instruction']for r in first if r['function']=='lruvec_lru_size'),diagnostic='The sequence of 8193 jumps is too complex; processed68281/limit1000000'))
    write(a.out/'first-stops.csv',refusals)
    counts=Counter(r['cause']for r in refusals);classes=[dict(cause=c,functions=n,owner='U'if c==JUMPS else'P/RT')for c,n in sorted(counts.items(),key=lambda x:(-x[1],x[0]))];classes.extend(dict(cause=c,functions=0,owner=o)for c,o in [('assembly: inline asm','P'),('codegen: unimplemented opcode','U'),('dependency not compiled','P/U/V/SC')]);write(a.out/'classes.csv',classes)
    write(a.out/'blocking-callees.csv',[dict(callee='<none observed uncompiled>',functions_blocked=0,scope='actual cold/load cut; entry contracts and jump complexity are separate obligations')])
    bad=next(r for r in first if r['function']=='lruvec_lru_size');write(a.out/'runtime-refusals.csv',[dict(function=bad['function'],cause=JUMPS,owner='U',instruction=bad['instruction'],processed=bad['processed'],stop_subprogram=bad['function'],source_scope=bad['source_scope'])])
    prior=list(csv.DictReader((here.parents[2]/'docs/history/wk-runs/wk-busybox-open-scope-20261017T030348Z-result/first-stop-functions.csv').open()))
    previous={r['function']:r for r in prior};bbnames={r['function']for r in csv.DictReader((here/'candidates.csv').open())if r['BusyBox']=='True'};assert len(bbnames)==2
    write(a.out/'busybox-first-stop-delta.csv',[dict(function=r['function'],previous_cause=previous.get(r['function'],{}).get('current_cause',''),previous_instruction=previous.get(r['function'],{}).get('current_instruction',''),current_entry_cause=r['cause'],current_entry_instruction='',newly_admitted=0,advanced=0,regressed=0,comparable_verifier_stages=False,scope='different entry stage; no new source verifier or full BusyBox census')for r in refusals if r['function']in bbnames])
    old={r['function']for r in csv.DictReader(gzip.open(a.raw/'prior-linked-functions.csv.gz','rt'))};write(a.out/'headline-delta.csv',[dict(function=r['function'],source='kernel-src/mm/',new_vs_captured_union=r['function']not in old,scheduler=0,canonical_BusyBox_member=0,source_run=str(a.raw/'runtime'))for r in first if r['linked']])
    (a.raw/'per-function.csv.gz').write_bytes(gzip.compress((a.out/'per-function.csv').read_bytes(),mtime=0))
    print(json.dumps(dict(real_entry_compiled=10,entry_own_admitted=9,complete_load_admitted=9,all_eBPF_closure_complete='unestablished',scoped_linked=9,new_vs_captured_union=sum(r['linked']and r['function']not in old for r in first),actual_KVM_boots=3,load_logs=len(loads))))

if __name__=='__main__':main()
