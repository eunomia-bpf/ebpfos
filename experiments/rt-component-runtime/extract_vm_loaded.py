#!/usr/bin/env python3
"""Extract independently loaded mapping-accounting results and allocator regression."""
import argparse,csv,gzip,io,re
from pathlib import Path
from run_minmax import ROOT,HERE

def main():
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('--run-root',type=Path,default=ROOT/'results');p.add_argument('--to',type=Path,default=HERE);a=p.parse_args()
 def raw(root,name):
  path=root/(name+'.gz');return gzip.decompress(path.read_bytes()).decode() if path.exists() else ''
 def rows(root,name):return list(csv.DictReader(io.StringIO(raw(root,name))))
 def write(name,data):
  fields=list(dict.fromkeys(key for row in data for key in row))
  with (a.to/name).open('w',newline='') as stream:
   writer=csv.DictWriter(stream,fieldnames=fields,lineterminator='\n');writer.writeheader();writer.writerows(data)
  if (a.to/name).stat().st_size>1000000:raise RuntimeError('extract too large: '+name)
 final=a.run_root/'rt-vm-loaded-20261013-02';results=[dict(run='rt-vm-loaded-20261012-01',mode='host',diagnostic='tools UAPI precedes actual kernel headers; no guest')]
 verifier=[];programs=[];timings=[];ordinary=[];trace=[]
 for mode in ('native','compiled'):
  guest=final/mode;verdict=rows(guest,'verdict.csv')[0];effect=rows(guest,'effect-verdict.csv')[0]
  results.append(dict(run=final.name,mode=mode,control_rc=raw(guest,'control.rc').strip(),workload_rc=raw(guest,'workload.rc').strip(),**verdict,**{'effect_'+k:v for k,v in effect.items()},diagnostic='actual loaded mm_struct programs'))
  if verdict['failures']!='0' or effect['failures']!='0' or raw(guest,'control.rc').strip()!='0' or raw(guest,'workload.rc').strip()!='0':raise RuntimeError('failed KVM result')
  for name,target in (('programs.csv',programs),('timings.csv',timings),('ordinary.csv',ordinary)):target.extend(dict(mode=mode,**r) for r in rows(guest,name))
  admission=rows(guest,'manager-admission.csv')
  for name,error in [('manager-verifier.log',admission[0]['error'] if admission else '')]+[(f'child-{load}-verifier.log',0) for load in range(9)]:
   text=raw(guest,name)
   if not text:continue
   count=re.search(r'processed (\d+) insns \(limit (\d+)\)',text);depth=re.search(r'stack depth ([0-9+]+)',text)
   verifier.append(dict(mode=mode,program=name,error=error,processed=count[1] if count else '',limit=count[2] if count else '',stack=depth[1] if depth else ''))
  text=raw(guest,'workload.trace');target=raw(guest,'trace-target').strip();buffers=re.search(r'entries-in-buffer/entries-written:\s*(\d+)/(\d+)',text);counts={}
  for line in text.splitlines():
   if (' '+target+' <-') not in line:continue
   match=re.match(r'\s*(.+)-[0-9]+\s+\[',line)
   if match:counts[match[1]]=counts.get(match[1],0)+1
  trace.extend(dict(mode=mode,function=target,task=task,calls=count,retained=buffers[1] if buffers else '',written=buffers[2] if buffers else '') for task,count in sorted(counts.items()))
 for name in ('cases.csv','policy.csv','inflight.csv','effects.csv','effect-verdict.csv','held-state.csv'):
  if raw(final/'native',name)!=raw(final/'compiled',name):raise RuntimeError('differential mismatch: '+name)
 for source,suffix in (('cases.csv','cases'),('policy.csv','policy'),('inflight.csv','inflight'),('effects.csv','effects'),('held-state.csv','storage')):write('vm-loaded-'+suffix+'.csv',rows(final/'compiled',source))
 fields={}
 for name in ('total_vm','exec_vm','stack_vm','data_vm'):
  offsets={int(value)//8 for value in re.findall(r'!DIDerivedType\(tag: DW_TAG_member, name: "'+name+r'",[^\n]+size: 64, offset: ([0-9]+)',raw(final,'entry1.ll'))}
  if len(offsets)!=1:raise RuntimeError('ambiguous retained source field: '+name)
  fields[name]=offsets.pop()
 states=[]
 for row in rows(final/'compiled','held-state.csv'):
  data=bytes.fromhex(row['complete_mm_storage']);record={k:v for k,v in row.items() if k!='complete_mm_storage'}
  record.update(extent=len(data),**{name:int.from_bytes(data[offset:offset+8],'little') for name,offset in fields.items()});states.append(record)
 for trial in range(8):
  group=[r for r in states if int(r['trial'])==trial]
  if any(tuple(r[name] for name in fields)!=tuple(group[0][name] for name in fields) for r in group[:3]):raise RuntimeError('in-flight source changed during loading/refusal')
  if tuple(group[-1][name] for name in fields)!=(101,13,17,19):raise RuntimeError('completed accounting not retained')
 write('vm-loaded-held.csv',states);write('vm-loaded-layout.csv',[dict(field=name,offset=offset,bits=64,source='prepared entry LLVM debug layout') for name,offset in fields.items()])
 for suffix,data in (('results',results),('verifier',verifier),('programs',programs),('timings',timings),('ordinary',ordinary),('trace',trace)):write('vm-loaded-'+suffix+'.csv',data)
 regression=a.run_root/'rt-loaded-layout-20261013-05';checks=[]
 for name in ('cases.csv','policy.csv','inflight.csv','effects.csv','migrations.csv','migration-verdict.csv'):
  if raw(regression/'native',name)!=raw(regression/'compiled',name):raise RuntimeError('allocator regression mismatch')
 for mode in ('native','compiled'):
  record=rows(regression/mode,'verdict.csv')[0]
  if raw(regression/mode,'control.rc').strip()!='0' or record['failures']!='0':raise RuntimeError('allocator regression failed')
  checks.append(dict(run=regression.name,mode=mode,**record,**{'migration_'+k:v for k,v in rows(regression/mode,'migration-verdict.csv')[0].items()}))
 write('vm-loaded-regression.csv',checks)
 print('Accounting source, complete mm storage, effects and in-flight versions match separate KVM; allocator layout mode passes.')

if __name__=='__main__':main()
