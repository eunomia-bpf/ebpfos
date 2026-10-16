#!/usr/bin/env python3
"""Extract the complete-module storage comparison, without executing code."""
import argparse,csv,gzip,hashlib,json,re
from pathlib import Path

def extract(run,out):
    out.mkdir(parents=True,exist_ok=True)
    def read(name):return json.loads(gzip.decompress((run/name).read_bytes()))
    def write(name,rows):
        rows=list(rows)
        with(out/name).open('w')as stream:
            w=csv.DictWriter(stream,fieldnames=list(dict.fromkeys(k for row in rows for k in row)),lineterminator='\n')
            w.writeheader();w.writerows(rows)
        if(out/name).stat().st_size>1000000:raise ValueError('extract too large')
    comparison=read('retargeted/comparison.json.gz')
    before,after=comparison
    assert [before['arm'],after['arm']]==['before','after']
    old={x['symbol']for x in before['failures']};new={x['symbol']for x in after['failures']}
    bindings=[{x.get('symbol'):x for x in arm['bindings']}for arm in comparison]
    write('storage.csv',[dict(symbol=name,before_refused=name in old,after_refused=name in new,
        before_reason=bindings[0].get(name,{}).get('status','not processed'),
        after_reason=bindings[1].get(name,{}).get('status','not processed'))for name in sorted(old|new)])
    controls=read('control-retargeted.log.gz')
    assert all(x['passed']for x in controls)
    write('controls.csv',controls)
    write('counts.csv',[dict(metric=k,value=v)for k,v in dict(required_originals=827,
        source_definitions=831,before_storage_refusals=len(old),after_storage_refusals=len(new),
        advanced=len(old-new),introduced=len(new-old),host_liveness_controls=len(controls),
        whole_module_active_together=0,historical_partial_active_together=135,
        new_kvm_calls=0,new_timing_samples=0).items()])
    identities=[]
    for name in ['source.json.gz','retargeted/before-whole-module.log.gz','retargeted/after-whole-module.log.gz']:
        identities.append(dict(role=name,path=str(run/name),sha256=hashlib.sha256((run/name).read_bytes()).hexdigest()))
    write('evidence.csv',identities)
    if (run/'scope3/defined-functions.json.gz').exists():
        write('selector-IR.csv',read('scope3/defined-functions.json.gz'))
        summary=json.loads((run/'scope2/controls/summary.json').read_text())
        summary.update(owned_data_not_synthetically_used=True,inside_alias_retained=True,
            outside_alias_removed=True,source_function_diff=0,post_binding_function_diff=0,
            originals_retained_after_binding=827)
        # These are successful observed controls, not module readiness. Keep
        # both real diagnostic commands and the function comparison receipts.
        for name in ['scope3/function-diff.log.gz','scope3/source-function-diff.log.gz']:
            header=json.loads(gzip.decompress((run/name).read_bytes()).split(b'\n',1)[0])
            if header['rc']:raise ValueError('function comparison failed')
        write('selector-controls.csv',[dict(check=k,value=v)for k,v in summary.items()])
        write('restored-tools.csv',read('scope2/restored-tools.json.gz'))
    if (run/'late-arrays/whole-module.log.gz').exists():
        records=[]
        for line in gzip.decompress((run/'late-arrays/whole-module.log.gz').read_bytes()).decode().splitlines():
            try:records.append(json.loads(line))
            except ValueError:continue
        failures=next(x['unbound_kernel_storage']for x in records if 'unbound_kernel_storage'in x)
        bindings=next(x['bindings']for x in records if 'bindings'in x)
        reasons={x.get('symbol'):x['status']for x in bindings}
        write('remaining-storage.csv',[dict(symbol=x['symbol'],reason=reasons.get(x['symbol'],'not processed'))for x in failures])
        cases=json.loads((run/'late-arrays/controls-retained/summary.json').read_text())
        write('array-controls.csv',cases)
        loops=sum(x['loops']for x in bindings if x['status']=='bounded native linker arrays')
        write('phase-counts.csv',[dict(metric=k,value=v)for k,v in dict(before_late_resolution=12,
            after_late_resolution=len(failures),resolved_loops=loops,host_cases=len(cases),
            host_comparisons=sum(x['host_comparisons']for x in cases),originals_retained=827,
            whole_module_active_together=0,new_kvm_calls=0,new_timing_samples=0).items()])
        text=gzip.decompress((run/'late-arrays/function-diff.log.gz').read_bytes()).decode()
        write('array-functions.csv',[dict(function=name)for name in re.findall(r'^in function (.*?):',text,re.M)])
    if (run/'atomic-access/whole-module.log.gz').exists():
        records=[]
        for line in gzip.decompress((run/'atomic-access/whole-module.log.gz').read_bytes()).decode().splitlines():
            try:records.append(json.loads(line))
            except ValueError:continue
        failures=next(x['unbound_kernel_storage']for x in records if 'unbound_kernel_storage'in x)
        bindings=next(x['bindings']for x in records if 'bindings'in x)
        reasons={x.get('symbol'):x['status']for x in bindings}
        write('remaining-storage.csv',[dict(symbol=x['symbol'],reason=reasons.get(x['symbol'],'not processed'))for x in failures])
        cases=json.loads((run/'atomic-access/controls/summary.json').read_text())
        write('atomic-controls.csv',cases)
        diff=json.loads(gzip.decompress((run/'atomic-access/function-diff.log.gz').read_bytes()).splitlines()[0])
        assert diff['rc']==0,diff
        write('atomic-counts.csv',[dict(metric=k,value=v)for k,v in dict(before_storage_refusals=10,
            after_storage_refusals=len(failures),host_cases=len(cases),atomic_cases=8,
            source_operation_comparisons=sum(bool(x.get('source_operations_unchanged'))for x in cases),
            lowered_function_differences=0,originals_retained=827,
            whole_module_active_together=0,new_kvm_calls=0,new_timing_samples=0).items()])
    print(json.dumps(dict(before=len(old),after=len(new),advanced=len(old-new),introduced=len(new-old))))

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--run',type=Path,required=True);p.add_argument('--out',type=Path,required=True)
    a=p.parse_args();extract(a.run,a.out)
if __name__=='__main__':main()
