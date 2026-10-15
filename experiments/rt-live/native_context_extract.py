#!/usr/bin/env python3
"""Extract the native-call preflight; load failures are not differentials."""
import argparse,csv,gzip,json
from pathlib import Path
p=argparse.ArgumentParser();p.add_argument('--raw',type=Path,required=True);p.add_argument('--out',type=Path,required=True);a=p.parse_args();a.out.mkdir(parents=True,exist_ok=True)
def read(p):return gzip.decompress(p.read_bytes()).decode()
def save(name,rows):
 with (a.out/(name+'.csv')).open('w')as f:
  w=csv.DictWriter(f,fieldnames=list(rows[0]));w.writeheader();w.writerows(rows)
abi=json.loads(read(a.raw/'cold-abi.json.gz'));cells=json.loads(read(a.raw/'cells.json.gz'))
assert abi['members']==135 and abi['compatible']==120 and not abi['written']
assert len(cells['cells'])==20 and not cells['refused'] and cells['selected']==120
save('abi',abi['functions'])
save('cells',cells['cells'])
failures=[]
for directory,expected in [('abi-kvm-01',-13),('context-kvm-01',-2)]:
 folder=next(x.parent for x in (a.raw/directory).glob('*/component.json.gz'))
 verdict=json.loads(read(folder/'component.json.gz'));log=read(folder/'component.verifier.gz')
 assert verdict['rc']==expected
 assert 'limit 1000000' in log
 if directory=='abi-kvm-01':assert "Caller passes invalid args into func#3 ('__init_swait_queue_head')" in log
 else:
  assert 'btf_id 32777 is not registered as a KOperation' in log
  assert read(folder/'clock-before.gz').strip()==read(folder/'clock-after.gz').strip()=='tsc'
 failures.append(dict(attempt=directory,rc=expected,processed=13 if expected==-13 else 0,functions_active_together=0,differential_failures='',per_call_median_ns='',per_call_p99_ns=''))
save('loads',failures)
save('counts',[dict(metric=k,value=v) for k,v in dict(selected_originals=135,abi_compatible=120,abi_refused=15,typed_cell_candidates=20,scheduler_class_cells=18,syscall_table_cells=2,functions_active_together=0,differentials_executed=0,per_call_samples=0).items()])
