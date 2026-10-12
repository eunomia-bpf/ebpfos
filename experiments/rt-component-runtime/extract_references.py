#!/usr/bin/env python3
"""Extract compiled reference ownership, held entries and separate KVM comparisons."""
import argparse,csv,gzip,io,re
from pathlib import Path
from run_minmax import ROOT,HERE

def main():
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('--run-root',type=Path,default=ROOT/'results');p.add_argument('--to',type=Path,default=HERE);a=p.parse_args()
 def raw(root,name):
  path=root/(name+'.gz');return gzip.decompress(path.read_bytes()).decode() if path.exists() else ''
 def rows(root,name):return list(csv.DictReader(io.StringIO(raw(root,name))))
 def write(name,fields,data):
  with (a.to/name).open('w',newline='') as stream:
   writer=csv.DictWriter(stream,fieldnames=fields,lineterminator='\n');writer.writeheader();writer.writerows(data)
  if (a.to/name).stat().st_size>1000000:raise RuntimeError('extract too large: '+name)
 results=[];verifier=[];programs=[];timings=[];ordinary=[];trace=[]
 for number in range(1,7):
  run=a.run_root/f'rt-program-references-20261012-{number:02}'
  for mode in ('native','compiled'):
   guest=run/mode;result=dict(run=run.name,mode=mode,control_rc=raw(guest,'control.rc').strip(),diagnostic='shared-map name lookup' if number<3 else ('held reference protocol' if number==3 else 'failed-load and in-flight regression'))
   if not guest.exists():result['diagnostic']='not run'
   verdict=rows(guest,'verdict.csv');result.update(verdict[0] if verdict else {});results.append(result)
   for name,target in (('programs.csv',programs),('timings.csv',timings),('ordinary.csv',ordinary)):
    target.extend(dict(run=run.name,mode=mode,**row) for row in rows(guest,name))
   admission=rows(guest,'manager-admission.csv')
   logs=[('manager-verifier.log',admission[0]['error'] if admission else '')]
   logs += [(f'child-{load}-verifier.log',0) for load in range(9)]
   for name,error in logs:
    text=raw(guest,name)
    if not text:continue
    count=re.search(r'processed (\d+) insns \(limit (\d+)\)',text);depth=re.search(r'stack depth ([0-9+]+)',text)
    verifier.append(dict(run=run.name,mode=mode,program=name,error=error,processed=count[1] if count else '',limit=count[2] if count else '',stack=depth[1] if depth else ''))
   if number>=3:
    text=raw(guest,'workload.trace');target=raw(guest,'trace-target').strip();buffers=re.search(r'entries-in-buffer/entries-written:\s*(\d+)/(\d+)',text);counts={}
    for line in text.splitlines():
     if (' '+target+' <-') not in line:continue
     match=re.match(r'\s*(.+)-[0-9]+\s+\[',line)
     if match:counts[match[1]]=counts.get(match[1],0)+1
    for task,count in sorted(counts.items()):trace.append(dict(run=run.name,mode=mode,function=target,task=task,calls=count,retained=buffers[1] if buffers else '',written=buffers[2] if buffers else ''))
  if number>=3:
   names=('cases.csv','policy.csv')+(('inflight.csv',) if number>=4 else ())
   for name in names:
    if raw(run/'native',name)!=raw(run/'compiled',name):raise RuntimeError('differential mismatch: '+str(run/name))
   for mode in ('native','compiled'):
    if raw(run/mode,'control.rc').strip()!='0' or rows(run/mode,'verdict.csv')[0]['failures']!='0':raise RuntimeError('completed run failed')
 final=a.run_root/'rt-program-references-20261012-06'
 for source,target in (('cases.csv','reference-cases.csv'),('policy.csv','reference-policy.csv'),('inflight.csv','reference-inflight.csv')):
  data=rows(final/'compiled',source);write(target,list(data[0]),data)
 write('reference-results.csv',['run','mode','control_rc','loads','publications','source_calls','closed_references','stale_release_refusals','numeric_fd_reuse','live_refusals','failed_loads','failures','diagnostic'],results)
 write('reference-programs.csv',['run','mode','load','index','variant','fd','program_id','btf_id','slots','jit_bytes','functions'],programs)
 write('reference-verifier.csv',['run','mode','program','error','processed','limit','stack'],verifier)
 write('reference-timings.csv',['run','mode','trial','load_ns','publication_ns','retirement_ns','close_to_publication_ns','release_to_join_ns'],timings)
 write('reference-ordinary.csv',['run','mode','iteration','entry_and_call_ns'],ordinary)
 write('reference-trace.csv',['run','mode','function','task','calls','retained','written'],trace)
 regression=a.run_root/'rt-compiled-load-20261012-09';checks=[]
 for mode in ('native','compiled'):
  verdict=rows(regression/mode,'verdict.csv')[0]
  if raw(regression/mode,'control.rc').strip()!='0' or verdict['failures']!='0':raise RuntimeError('original loader regression failed')
  checks.append(dict(run=regression.name,mode=mode,**verdict))
 for name in ('cases.csv','verdict.csv'):
  if raw(regression/'native',name)!=raw(regression/'compiled',name):raise RuntimeError('original loader differential mismatch')
 write('reference-regression.csv',['run','mode',*list(verdict)],checks)
 print('Separate native/compiled state, ownership and in-flight tables agree; extracted actual admissions and timings.')

if __name__=='__main__':main()
