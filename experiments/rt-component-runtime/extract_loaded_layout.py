#!/usr/bin/env python3
"""Extract independent component loading with BTF migration and rollback in KVM."""
import argparse,csv,gzip,io,json,re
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
 results=[];verifier=[];programs=[];timings=[];ordinary=[];trace=[]
 diagnostics={1:'host: missing errno include; no guest',2:'host: selected provider work archived; no guest',3:'complete state comparison; inverse abort reason still EIO',4:'actual inverse error and wrong-reference commands'}
 for number in range(1,5):
  run=a.run_root/f'rt-loaded-layout-20261012-{number:02}'
  if number<3:
   results.append(dict(run=run.name,mode='host',diagnostic=diagnostics[number]));continue
  for mode in ('native','compiled'):
   guest=run/mode;result=dict(run=run.name,mode=mode,control_rc=raw(guest,'control.rc').strip(),workload_rc=raw(guest,'workload.rc').strip(),diagnostic=diagnostics[number])
   for name in ('verdict.csv','effect-verdict.csv','migration-verdict.csv'):
    record=rows(guest,name)[0]
    prefix='' if name=='verdict.csv' else name.split('-')[0]+'_'
    result.update({prefix+key:value for key,value in record.items()})
   results.append(result)
   for name,target in (('programs.csv',programs),('timings.csv',timings),('ordinary.csv',ordinary)):
    target.extend(dict(run=run.name,mode=mode,**row) for row in rows(guest,name))
   admission=rows(guest,'manager-admission.csv')
   for name,error in [('manager-verifier.log',admission[0]['error'] if admission else '')]+[(f'child-{load}-verifier.log',0) for load in range(9)]:
    text=raw(guest,name)
    if not text:continue
    count=re.search(r'processed (\d+) insns \(limit (\d+)\)',text);depth=re.search(r'stack depth ([0-9+]+)',text)
    verifier.append(dict(run=run.name,mode=mode,program=name,error=error,processed=count[1] if count else '',limit=count[2] if count else '',stack=depth[1] if depth else ''))
   text=raw(guest,'workload.trace');target=raw(guest,'trace-target').strip();buffers=re.search(r'entries-in-buffer/entries-written:\s*(\d+)/(\d+)',text);counts={}
   for line in text.splitlines():
    if (' '+target+' <-') not in line:continue
    match=re.match(r'\s*(.+)-[0-9]+\s+\[',line)
    if match:counts[match[1]]=counts.get(match[1],0)+1
   for task,count in sorted(counts.items()):trace.append(dict(run=run.name,mode=mode,function=target,task=task,calls=count,retained=buffers[1] if buffers else '',written=buffers[2] if buffers else ''))
   if result['control_rc']!='0' or result['workload_rc']!='0' or any(result[key]!='0' for key in ('failures','effect_failures','migration_failures')):raise RuntimeError('failed KVM pair')
  for name in ('cases.csv','policy.csv','inflight.csv','effects.csv','effect-verdict.csv','migrations.csv','migration-verdict.csv'):
   if raw(run/'native',name)!=raw(run/'compiled',name):raise RuntimeError('differential mismatch: '+str(run/name))
 final=a.run_root/'rt-loaded-layout-20261012-04'
 for mode in ('native','compiled'):
  cancelled={}
  for row in rows(final/mode,'migrations.csv'):
   if row['event']=='cancel_preserved_completed_old_state':cancelled[row['trial']]=row
   if row['event']=='unsupported_inverse_preserved_current_state':
    if row['error']!='-34' or row['old_storage']!=cancelled[row['trial']]['old_storage']:raise RuntimeError('inverse error or inactive bytes changed')
 for source,suffix in (('cases.csv','cases'),('policy.csv','policy'),('inflight.csv','inflight'),('effects.csv','effects'),('migrations.csv','migrations')):write('loaded-layout-'+suffix+'.csv',rows(final/'compiled',source))
 for suffix,data in (('results',results),('verifier',verifier),('programs',programs),('timings',timings),('ordinary',ordinary),('trace',trace)):write('loaded-layout-'+suffix+'.csv',data)
 write('loaded-layout-schema.csv',[json.loads(raw(final,'migration.json'))])
 regression=a.run_root/'rt-loaded-effects-20261012-06';checks=[]
 for name in ('cases.csv','policy.csv','inflight.csv','effects.csv','effect-verdict.csv'):
  if raw(regression/'native',name)!=raw(regression/'compiled',name):raise RuntimeError('effect regression mismatch')
 for mode in ('native','compiled'):
  record=rows(regression/mode,'verdict.csv')[0]
  if raw(regression/mode,'control.rc').strip()!='0' or record['failures']!='0':raise RuntimeError('effect regression failed')
  checks.append(dict(run=regression.name,mode=mode,**record,**{('effect_'+key):value for key,value in rows(regression/mode,'effect-verdict.csv')[0].items()}))
 write('loaded-layout-regression.csv',checks)
 print('Loaded layouts, complete migration/effect storage and source states match separate KVM; previous effect mode passes.')

if __name__=='__main__':main()
