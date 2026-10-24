#!/usr/bin/env python3
"""Extract the Linux-source native journal KVM controls and amortized costs."""
import argparse,csv,gzip,io,json,statistics
from collections import defaultdict
from pathlib import Path

def main():
 p=argparse.ArgumentParser();p.add_argument('--raw',type=Path,required=True);p.add_argument('--csv',type=Path,required=True);p.add_argument('--host-controls',type=int,required=True);p.add_argument('--canonical-functions',type=int,required=True);p.add_argument('--prepared-units',type=int,required=True);p.add_argument('--prior-csv',type=Path);a=p.parse_args()
 def raw(name):return gzip.decompress((a.raw/'run/native-link'/(name+'.gz')).read_bytes()).decode()
 assert raw('controller.rc').strip()=='0'
 assert raw('clock-before').strip()==raw('clock-after').strip()=='tsc'
 ops=list(csv.DictReader(io.StringIO(raw('transactions.csv'))));checks=list(csv.DictReader(io.StringIO(raw('entry-bytes.csv'))))
 assert checks and all(int(r['matched']) for r in checks)
 original=checks[0]['actual']
 for r in checks:
  if int(r['generation']):
   data=bytes.fromhex(r['actual']);assert data[0]==0xe9
   assert int(r['site'],16)+5+int.from_bytes(data[1:],'little',signed=True)==int(r['expected_target'],16)
  else:assert r['actual']==original
 def selected(label):return [r for r in ops if r['step']==label]
 assert [int(r['result']) for r in selected('invalid-last-member')]==[-91]
 assert all(int(r['result'])==-16 for r in selected('retire-active-source')) and selected('retire-active-source')
 assert all(int(r['result'])==-116 for r in selected('stale-from')) and selected('stale-from')
 assert [int(r['result']) for r in selected('pinned-source')]==[-11]
 assert [int(r['result']) for r in selected('retired-source-id')]==[-116,-116]
 assert [int(r['result']) for r in selected('unload-source')]==[0]
 assert [int(r['result']) for r in selected('close')]==[0]
 receipts=[json.loads(line) for line in raw('workloads.jsonl').splitlines()]
 assert len(receipts)==len(checks) and all(not r.get('errno') for r in receipts)
 behavior_cases=0
 for window in range(len(receipts)):
  lines=raw('workload'+str(window)+'.stdout').splitlines();assert lines
  generation=0 if not window else [1,2,1,0][(window-1)%4]
  for line in lines:
   fields=line.split(',');row=dict(zip(fields[::2],fields[1::2]))
   assert int(row['generation'])==generation
   assert row['actual']==row['expected']
   behavior_cases+=1
 costs=defaultdict(list);calls_total=0
 for generation,sample,calls,ns in csv.reader(io.StringIO(raw('source-cost.csv'))):
  assert int(calls)>0;calls_total+=int(calls);costs[int(generation)].append(int(ns)/int(calls))
 assert set(costs)=={0,1,2} and all(costs.values())
 switches=[r for r in ops if r['step'].startswith('switch-')]
 assert len(switches)==len(receipts)-1 and all(not int(r['result']) for r in switches)
 times=[int(r['end_ns'])-int(r['begin_ns']) for r in switches]
 retired=selected('retire-source-attempt');assert sum(not int(r['result']) for r in retired)==2
 result=[]
 def add(metric,value,unit,scope):result.append([metric,value,unit,scope])
 add('canonical_image_functions',a.canonical_functions,'functions','fixed denominator; actual KVM image is a focused configured build')
 add('source_units_prepared',a.prepared_units,'functions','prior source/DWARF preparation; not executed relinkability')
 add('whole_image_relinkable','','functions','unmeasured; private ABI/imports and complete unit construction remain open')
 add('changed_Linux_entries_executed',1,'functions',checks[0]['function']+'; original Linux entry')
 add('changed_source_versions',2,'versions','changed source compiled by native-build; no handwritten replacement body')
 add('source_journal_switches',len(switches),'switches','single ftrace entry; includes existing post-update stop_machine')
 add('source_switch_p50',statistics.median(times),'ns','single ftrace entry; not a large atomic transaction')
 add('source_switch_max',max(times),'ns','single-entry switches; no tail-distribution claim')
 add('entry_readbacks',len(checks),'entries','independent direct JMP decoding or exact original NOP restoration')
 add('behavior_cases',behavior_cases,'cases','workload actual/expected pairs; successful supervised receipts')
 add('workload_receipts',len(receipts),'receipts','RT owned process subtrees; all successful')
 add('benchmark_calls',calls_total,'calls','batch calls counted by workload; clock once at each batch endpoint')
 for g,values in sorted(costs.items()):
  add('source_call_p50_generation_'+str(g),statistics.median(values),'ns/call','amortized syscall+caller-loop mean; not isolated body latency')
  add('source_call_batches_generation_'+str(g),len(values),'batches','one boot; baseline interleaved with both changed versions')
  if g:add('source_call_delta_generation_'+str(g),statistics.median(values)-statistics.median(costs[0]),'ns/call','difference of batch medians; includes changed code generation and system variation')
 add('retirement_attempts',len(retired),'attempts','same native journal ioctl; all raw attempts retained')
 for i,r in enumerate(r for r in retired if not int(r['result'])):
  add('source_retirement_'+str(i+1),int(r['end_ns'])-int(r['begin_ns']),'ns','RCU and RCU tasks grace periods plus reliable stack audit')
 add('source_module_unloads',1,'modules','pinned EWOULDBLOCK before retirement; ordinary delete_module after both generations retire')
 add('host_controls',a.host_controls,'controls','real Clang/LLVM; diagnostic only, not KVM evidence')
 # Preserve the prior large-transaction measurement as an explicitly separate
 # scope. This step neither reruns nor upgrades its fixture coverage.
 prior=a.prior_csv
 wanted={'transaction_functions','journal_generations','switch_p50_without_extra_stop_machine','switch_p50_with_extra_stop_machine'}
 for row in csv.DictReader(prior.open()) if prior else []:
  if row['metric'] in wanted:add('prior_'+row['metric'],row['value'],row['unit'],'separate run08: '+row['scope'])
 with a.csv.open('w') as stream:
  writer=csv.writer(stream,lineterminator='\n');writer.writerow(['metric','value','unit','scope']);writer.writerows(result)
 print(json.dumps(dict(calls=calls_total,cost_p50={g:statistics.median(v) for g,v in costs.items()},switch_p50_ns=statistics.median(times),retirement_attempts=len(retired))))
if __name__=='__main__':main()
