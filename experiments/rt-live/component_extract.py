#!/usr/bin/env python3
"""Extract complete-object admission evidence; a checked prefix is not active."""
import argparse, csv, gzip, json, re
from pathlib import Path

def read(path):
    return gzip.decompress(path.read_bytes()).decode()

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--raw',type=Path,required=True)
    p.add_argument('--out',type=Path,required=True)
    p.add_argument('--final',required=True)
    a=p.parse_args();a.out.mkdir(parents=True,exist_ok=True)
    selected=json.loads(read(a.raw/'preparation-08/selection.json.gz'))
    names={r['function']for r in selected}
    audit=json.loads(read(a.raw/'binding-audit-matching.json.gz'))
    calls={r['function']:r for r in audit['functions']}
    def table(name,rows):
        with (a.out/name).open('w')as stream:
            w=csv.DictWriter(stream,fieldnames=list(rows[0]),lineterminator='\n')
            w.writeheader();w.writerows(rows)
    attempts=[];final_safe=set()
    for folder in sorted(a.raw.glob('kvm-*')):
        root=folder/'preflight';summary=root/'component.json.gz'
        if not summary.exists():continue
        result=json.loads(read(summary));logs=list(root.glob('*verifier*'))
        if result['rc']>=0:
            raise ValueError('a successful load needs an execution-aware extract, not a refused-prefix report')
        log=read(logs[0])if logs else ''
        safe=set(re.findall(r"Func#\d+ \('([^']+)'\) is safe",log))
        stops=re.findall(r'Validating ([^(]+)\(\) func#\d+',log)
        diagnostics=[line for line in log.splitlines()if
                     'pointer store:'in line or 'expected='in line or
                     'not a function'in line or 'exclusive'in line]
        processed=re.findall(r'processed (\d+) insns',log)
        clocks=[read(root/(n+'.gz')).strip()if(root/(n+'.gz')).exists()else''
                for n in ['clock-before','clock-after']]
        attempts.append(dict(attempt=folder.name,load_rc=result['rc'],
            source_bodies_checked_in_prefix=len(safe&names),support_bodies_checked_in_prefix=len(safe-names),
            last_body=stops[-1]if stops else'',processed_instructions=processed[-1]if processed else'',
            diagnostic=diagnostics[-1]if diagnostics else'',clock_before=clocks[0],clock_after=clocks[1],
            functions_active_together=0,differentials_run=0))
        if folder.name==a.final:final_safe=safe
    table('attempts.csv',attempts)
    functions=[]
    for row in selected:
        n=row['function'];c=calls[n]
        functions.append(dict(function=n,source_id=row['id'],linked=1,
            body_checked_in_refused_prefix=int(n in final_safe),whole_component_admitted=0,
            active_together=0,differential='not_run',native_tsc_median='',compiled_tsc_median='',
            native_tsc_p99='',compiled_tsc_p99='',cost_established=0,
            **{k:c[k]for k in ['internal_direct_calls','native_direct_calls','machine_calls','helper_calls','unresolved_calls']}))
    table('functions.csv',functions)
    final=next(r for r in attempts if r['attempt']==a.final)
    counts=dict(selected_originals=len(names),linked_originals=len(names),linked_support_bodies=len(calls)-len(names),
        internal_direct_call_sites=sum(c['internal_direct_calls']for c in calls.values()),
        native_direct_call_sites=sum(c['native_direct_calls']for c in calls.values()),
        existing_machine_call_sites=sum(c['machine_calls']for c in calls.values()),
        helper_call_sites=sum(c['helper_calls']for c in calls.values()),
        unresolved_call_sites=sum(c['unresolved_calls']for c in calls.values()),
        descriptor_binding_failures=len(audit['binding_failures']),
        source_bodies_checked_in_final_refused_prefix=final['source_bodies_checked_in_prefix'],
        whole_component_admitted=0,functions_active_together=0,differentials_run=0,
        differential_failures_observed=0,functions_with_comparable_per_call_cost=0)
    table('counts.csv',[dict(metric=k,value=v)for k,v in counts.items()])
    print(json.dumps(counts))

if __name__=='__main__':main()
