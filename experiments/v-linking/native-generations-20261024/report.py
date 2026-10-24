#!/usr/bin/env python3
"""Extract the native generation controls and costs from retained KVM output."""
import argparse,csv,gzip,io,json,math,statistics
from collections import defaultdict
from pathlib import Path
HERE=Path(__file__).resolve().parent

def main():
 p=argparse.ArgumentParser();p.add_argument('--raw',type=Path,required=True);p.add_argument('--csv',type=Path,default=HERE/'results.csv');a=p.parse_args()
 def raw(name):return gzip.decompress((a.raw/'native-link'/(name+'.gz')).read_bytes()).decode()
 assert raw('controller.rc').strip()=='0'
 assert raw('clock-before').strip()==raw('clock-after').strip()=='tsc'
 operations=list(csv.DictReader(io.StringIO(raw('transactions.csv'))))
 assert all(int(r['result'])==0 for r in operations if r['step'].startswith(('switch-','scale-','generation-','leave-','restore-','unload-','retire-rt_')))
 appended=[r for r in operations if r['step'].startswith('append-')]
 ids=[int(r['result']) for r in appended];assert ids==list(range(3,3+len(ids))) and len(ids)>=3
 assert [int(r['result']) for r in operations if r['step']=='retire-active']==[-16]
 assert [int(r['result']) for r in operations if r['step']=='retire-sleeping'] in ([-16],[-98])
 assert [int(r['result']) for r in operations if r['step']=='invalid-module-final-member']==[-91]
 assert all(int(r['result'])==-116 and int(r['state'])==0 for r in operations if r['step']=='retired-id')
 bytes=list(csv.DictReader(io.StringIO(raw('entry-bytes.csv'))))
 baseline={r['site']:r['actual'] for r in bytes if r['round']=='-1'}
 assert len(baseline)==int(operations[0]['count'])
 for r in bytes:
  data=bytearray.fromhex(r['actual'])
  assert int(r['matched'])==1
  if not int(r['generation']):assert r['actual']==baseline[r['site']]
  else:
   assert data[0]==0xe9
   target=int(r['site'],16)+5+int.from_bytes(data[1:],'little',signed=True)
   assert target==int(r['expected_target'],16)
 receipts=[json.loads(line) for line in raw('workloads.jsonl').splitlines()]
 assert receipts and all(not r.get('errno') for r in receipts)
 hold=raw('module-held.stdout');assert 'result,11255812,expected,11255812' in hold
 costs=defaultdict(list)
 for r in csv.reader(io.StringIO(raw('native-cost.csv'))):
  generation,count,sample,calls,ns=map(int,r);assert calls==count*256;costs[generation].append(ns/calls)
 assert set(costs)=={0,1,2,*ids}
 def percentile(values,p):
  values=sorted(values);return values[min(len(values)-1,math.ceil(p*len(values))-1)]
 rows=[]
 def add(metric,value,unit,scope):rows.append([metric,value,unit,scope])
 add('canonical_image_functions',20965,'functions','fixed canonical image; previous source-unit report')
 add('source_units_prepared',14918,'functions','preparation only; not runtime relinkability')
 add('whole_image_relinkable','','functions','unmeasured; fixture functions excluded')
 add('transaction_functions',len(baseline),'functions','native fixture; one entry journal')
 add('module_generations',len(ids),'generations','ordinary finit_module; trusted native code')
 add('journal_generations',2+len(ids),'generations','immutable logical IDs; initial two plus modules')
 add('module_unloads',sum(r['step'].startswith('unload-') for r in operations),'modules','delete_module succeeds only after retirement')
 add('pinned_unload_refusals',sum(r['step'].startswith('pinned-') and int(r['result'])==-11 for r in operations),'refusals','prepared journal owns module references')
 add('active_retirement_refusal',1,'refusals','EBUSY; no code or journal change')
 add('sleeping_retirement_refusal',1,'refusals','stack refusal after RCU grace periods; held module frame')
 sleeping_errno=next(int(r['result']) for r in operations if r['step']=='retire-sleeping')
 add('sleeping_retirement_errno',sleeping_errno,'errno','specific retiring frame' if sleeping_errno==-98 else 'refusal while frame held; generic EBUSY cause unresolved')
 add('retired_generation_refusals',sum(r['step']=='retired-id' for r in operations),'refusals','ESTALE after unload')
 add('invalid_module_final_member',1,'refusals','EPROTOTYPE; no ID consumed; no partial append')
 for step,label,expected in [('module-base-function-id','module_base_btf_refusal',-91),('partial-module-unit','partial_module_unit_refusal',-22)]:
  found=[r for r in operations if r['step']==step]
  if found:
   assert len(found)==1 and int(found[0]['result'])==expected and int(found[0]['state'])==0
   add(label,1,'refusals','no ID consumed; no text or journal change')
 attempts=[r for r in operations if r['step'].startswith('retire-attempt-')]
 add('retirement_attempts',len(attempts),'attempts','includes refused attempts; never hides retries')
 successful=[int(r['end_ns'])-int(r['begin_ns']) for r in attempts if not int(r['result'])]
 if successful:add('retirement_p50',statistics.median(successful),'ns','native ioctl elapsed when used; RCU and stack checks included')
 add('entry_bytes_checked',len(bytes),'entries','independently decoded JMP or exact original bytes')
 add('workload_receipts',len(receipts),'receipts','RT supervised processes; all errno zero')
 for mode in [0,1]:
  times=[int(r['end_ns'])-int(r['begin_ns']) for r in operations if r['step']=='scale-module' and int(r['extra_stop_machine'])==mode]
  assert len(times)==48
  label='with_extra_stop_machine' if mode else 'without_extra_stop_machine'
  add('switch_samples_'+label,len(times),'transactions','same 1024 entries; alternating control order')
  for name,value in [('p50',statistics.median(times)),('p99',percentile(times,.99))]:add('switch_'+name+'_'+label,value,'ns','kernel elapsed; includes text patch CPU synchronization')
 for generation,values in sorted(costs.items()):
  add('call_batches_generation_'+str(generation),len(values),'batches','262144 calls per batch; no per-call observer')
  add('call_p50_generation_'+str(generation),statistics.median(values),'ns/call','amortized batch mean; indirect caller loop included')
 with a.csv.open('w') as out:
  writer=csv.writer(out,lineterminator='\n');writer.writerow(['metric','value','unit','scope']);writer.writerows(rows)
 print(json.dumps(dict(byte_checks=len(bytes),module_generations=ids,workload_receipts=len(receipts),cost_p50={k:statistics.median(v) for k,v in costs.items()})))
if __name__=='__main__':main()
