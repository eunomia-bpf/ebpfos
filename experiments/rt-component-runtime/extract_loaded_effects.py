#!/usr/bin/env python3
"""Extract loaded-reference/effect results, failed admissions and KVM regressions."""
import argparse,csv,gzip,io,re
from pathlib import Path
from run_minmax import ROOT,HERE

def main():
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('--run-root',type=Path,default=ROOT/'results');p.add_argument('--to',type=Path,default=HERE);a=p.parse_args()
 def raw(root,name):
  path=root/(name+'.gz');return gzip.decompress(path.read_bytes()).decode() if path.exists() else ''
 def rows(root,name):return list(csv.DictReader(io.StringIO(raw(root,name))))
 def write(name,data,fields=None):
  if fields is None:fields=list(dict.fromkeys(key for row in data for key in row))
  with (a.to/name).open('w',newline='') as stream:
   writer=csv.DictWriter(stream,fieldnames=fields,lineterminator='\n');writer.writeheader();writer.writerows(data)
  if (a.to/name).stat().st_size>1000000:raise RuntimeError('extract too large: '+name)
 results=[];verifier=[];programs=[];timings=[];ordinary=[];trace=[]
 diagnostics={1:'void instruction argument lacks concrete pointee',2:'independent global nullable registration',3:'same nullable failure with verbose log',4:'typed inputs and source NULL guards',5:'removal inverse failure and retry'}
 for number in range(1,6):
  run=a.run_root/f'rt-loaded-effects-20261012-{number:02}'
  for mode in ('native','compiled'):
   guest=run/mode;verdict=rows(guest,'verdict.csv');effects=rows(guest,'effect-verdict.csv')
   effect_result={('effect_failures' if key=='failures' else key):value for key,value in (effects[0] if effects else {}).items()}
   results.append(dict(run=run.name,mode=mode,control_rc=raw(guest,'control.rc').strip(),**(verdict[0] if verdict else {}),**effect_result,diagnostic=diagnostics[number]))
   for name,target in (('programs.csv',programs),('timings.csv',timings),('ordinary.csv',ordinary)):
    target.extend(dict(run=run.name,mode=mode,**row) for row in rows(guest,name))
   admission=rows(guest,'manager-admission.csv')
   logs=[('manager-verifier.log',admission[0]['error'] if admission else '')]
   logs += [(f'child-{load}-verifier.log',0) for load in range(9)]
   for name,error in logs:
    text=raw(guest,name)
    if not text:continue
    count=re.search(r'processed (\d+) insns \(limit (\d+)\)',text);depth=re.search(r'stack depth ([0-9+]+)',text)
    message=''
    if error not in ('',0,'0'):
     message=next((line.strip() for line in text.splitlines() if 'size cannot be determined' in line or 'invalid mem access' in line),'')
    verifier.append(dict(run=run.name,mode=mode,program=name,error=error,processed=count[1] if count else '',limit=count[2] if count else '',stack=depth[1] if depth else '',message=message))
   text=raw(guest,'workload.trace');target=raw(guest,'trace-target').strip();buffers=re.search(r'entries-in-buffer/entries-written:\s*(\d+)/(\d+)',text);counts={}
   for line in text.splitlines():
    if not target or (' '+target+' <-') not in line:continue
    match=re.match(r'\s*(.+)-[0-9]+\s+\[',line)
    if match:counts[match[1]]=counts.get(match[1],0)+1
   for task,count in sorted(counts.items()):trace.append(dict(run=run.name,mode=mode,function=target,task=task,calls=count,retained=buffers[1] if buffers else '',written=buffers[2] if buffers else ''))
  if number>=4:
   for name in ('cases.csv','policy.csv','inflight.csv','effects.csv','effect-verdict.csv'):
    if raw(run/'native',name)!=raw(run/'compiled',name):raise RuntimeError('differential mismatch: '+str(run/name))
   for mode in ('native','compiled'):
    if raw(run/mode,'control.rc').strip()!='0' or rows(run/mode,'verdict.csv')[0]['failures']!='0':raise RuntimeError('completed run failed')
 final=a.run_root/'rt-loaded-effects-20261012-05'
 for source,target in (('cases.csv','loaded-effects-cases.csv'),('policy.csv','loaded-effects-policy.csv'),('inflight.csv','loaded-effects-inflight.csv'),('effects.csv','loaded-effects-state.csv')):
  data=rows(final/'compiled',source);write(target,data)
 write('loaded-effects-results.csv',results)
 write('loaded-effects-programs.csv',programs)
 write('loaded-effects-verifier.csv',verifier)
 write('loaded-effects-timings.csv',timings)
 write('loaded-effects-ordinary.csv',ordinary)
 write('loaded-effects-trace.csv',trace)
 checks=[]
 for prefix,number,names in (('rt-program-references-20261012',7,('cases.csv','policy.csv','inflight.csv')),('rt-compiled-load-20261012',10,('cases.csv','verdict.csv'))):
  run=a.run_root/f'{prefix}-{number:02}'
  for name in names:
   if raw(run/'native',name)!=raw(run/'compiled',name):raise RuntimeError('regression mismatch: '+str(run/name))
  for mode in ('native','compiled'):
   verdict=rows(run/mode,'verdict.csv')[0]
   if raw(run/mode,'control.rc').strip()!='0' or verdict['failures']!='0':raise RuntimeError('regression failed')
   checks.append(dict(run=run.name,mode=mode,**verdict))
 write('loaded-effects-regression.csv',checks)
 print('Separate native/compiled source, policy, in-flight and complete effect storage agree; load/reference regressions pass.')

if __name__=='__main__':main()
