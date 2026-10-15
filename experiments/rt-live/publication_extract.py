#!/usr/bin/env python3
"""Extract the scoped scheduler publication-contract and transport results."""
import argparse,csv,gzip,json,re
from pathlib import Path

def read(p):return gzip.decompress(p.read_bytes()).decode()
def main():
    p=argparse.ArgumentParser(description=__doc__)
    for n in ['raw','baseline','out']:p.add_argument('--'+n,type=Path,required=True)
    a=p.parse_args();a.out.mkdir(parents=True,exist_ok=True)
    selected=json.loads(read(a.raw/'preparation/selection.json.gz'));names={r['function']for r in selected}
    def table(n,rows):
        with(a.out/n).open('w')as s:
            w=csv.DictWriter(s,fieldnames=list(rows[0]),lineterminator='\n');w.writeheader();w.writerows(rows)
    def attempt(label,folder):
        result=json.loads(read(folder/'component.json.gz'));logs=list(folder.glob('*verifier*'))
        log=read(logs[0])if logs else''
        safe=set(re.findall(r"Func#\d+ \('([^']+)'\) is safe",log))
        stops=re.findall(r'Validating ([^(]+)\(\) func#\d+',log)
        processed=re.findall(r'processed (\d+) insns',log)
        failures=[l for l in log.splitlines()if 'pointer store:'in l or 'Caller passes invalid args'in l]
        return dict(attempt=label,stage=result['stage'],load_rc=result['rc'],
            original_bodies_checked=len(safe&names),nonselected_bodies_checked=len(safe-names),
            last_body=stops[-1]if stops else'',processed_instructions=int(processed[-1])if processed else 0,
            diagnostic=failures[-1]if failures else'',
            clock_before=read(folder/'clock-before.gz').strip(),clock_after=read(folder/'clock-after.gz').strip(),
            log_full=result['verifier_log_full'],functions_active_together=0),safe
    baseline,before=attempt('baseline',a.baseline/'kvm-10/preflight')
    publication,after=attempt('publication',a.raw/'kvm-01/preflight')
    transport,_=attempt('full_authority_table',a.raw/'kvm-02/preflight')
    assert baseline['load_rc']==-13 and publication['load_rc']==-13 and transport['load_rc']==-7
    table('attempts.csv',[baseline,publication,transport])
    controls=[]
    for label,folder in [('trusted','trusted-02'),('untrusted','untrusted-03')]:
        row,_=attempt(label,a.raw/'caller-controls'/folder/'preflight');controls.append(row)
    assert controls[0]['load_rc']==0 and controls[1]['load_rc']==-13
    assert "func#2 ('set_sched_topology')"in controls[1]['diagnostic']
    table('caller-controls.csv',controls)
    table('functions.csv',[dict(function=r['function'],source_id=r['id'],
        baseline_body_checked=int(r['function']in before),publication_body_checked=int(r['function']in after),
        whole_set_loaded=0,functions_active_together=0,differential='not_run',cost_established=0,
        native_tsc_median='',compiled_tsc_median='',native_tsc_p99='',compiled_tsc_p99='')for r in selected])
    fields=list(csv.DictReader(read(a.raw/'joined-fields-array.tsv.gz').splitlines(),delimiter='\t'))
    table('write-authority.csv',fields)
    native=a.raw/'native-control/native';assert read(native/'workload.rc.gz').strip()=='0'
    clocks=[read(native/(n+'.gz')).strip()for n in ['clock-before','clock-after']];assert clocks==['tsc','tsc']
    counts=dict(selected_originals=len(names),body_checked_before=len(before&names),
        body_checked_after=len(after&names),support_checked_after=len(after-names),
        field_records=len(fields),wait_bit_init_records=sum(r['function']=='wait_bit_init'for r in fields),
        existing_transport_record_limit=256,whole_set_loaded=0,functions_active_together=0,
        differentials_run=0,differential_failures_observed=0,functions_with_per_call_cost=0,
        native_busybox_rc=0,trusted_caller_load_rc=0,untrusted_caller_load_rc=-13)
    table('counts.csv',[dict(metric=k,value=v)for k,v in counts.items()])
    table('executable-sections.csv',json.loads(read(a.raw/'executable-sections.json.gz')))
    print(json.dumps(counts))

if __name__=='__main__':main()
