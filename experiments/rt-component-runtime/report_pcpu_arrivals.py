#!/usr/bin/env python3
"""Extract accepted-input/layout differential evidence without committing raw hex dumps."""
import argparse,csv,gzip,io,json,re
from pathlib import Path
from run_minmax import ROOT,HERE
def main():
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('--run-root',type=Path,default=ROOT/'results');p.add_argument('--to',type=Path,default=HERE);a=p.parse_args()
 def raw(run,name):
  file=run/(name+'.gz');return gzip.decompress(file.read_bytes()).decode() if file.exists() else ''
 def rows(run,name):return list(csv.DictReader(io.StringIO(raw(run,name))))
 def write(name,fields,data):
  with (a.to/name).open('w',newline='') as stream:
   output=csv.DictWriter(stream,fieldnames=fields);output.writeheader();output.writerows(data)
  if (a.to/name).stat().st_size>1000000:raise RuntimeError('extract too large')
 summaries=[];admissions=[];traces=[];times=[];ordinary=[];lifetimes=[]
 for number in range(1,5):
  run=a.run_root/f'rt-pcpu-arrivals-20261012-{number:02}'
  for mode in ('native',) if number==3 else ('native','compiled'):
   guest=run/mode;summary=dict(run=run.name,mode=mode,control_rc=raw(guest,'control.rc').strip(),expected_rc=2 if number==3 else 0)
   for name in ('verdict.csv','arrival-verdict.csv'):
    table=rows(guest,name)
    if table:summary.update(table[0])
   summaries.append(summary)
   host=raw(run,mode+'-host-guest.json')
   if host:lifetimes.append(dict(run=run.name,mode=mode,**json.loads(host)))
   table=rows(guest,'admission.csv')
   if table:
    for program in ('rt_layout_worker','rt_layout_manager'):
     log=raw(guest,program+'-verifier.log');count=re.search(r'processed (\d+) insns \(limit (\d+)\)',log)
     admissions.append(dict(run=run.name,program=program,error=table[0]['error'],processed=count[1] if count else '',limit=count[2] if count else ''))
   trace=raw(guest,'workload.trace');target=raw(guest,'trace-target').strip();header=re.search(r'entries-in-buffer/entries-written: (\d+)/(\d+)',trace)
   matched=[line for line in trace.splitlines() if (' '+target+' <-') in line];counts={}
   for line in matched:
    task=re.match(r'\s*(.+)-[0-9]+\s+\[',line)
    if task:counts[task[1]]=counts.get(task[1],0)+1
   for task,count in sorted(counts.items()):traces.append(dict(run=run.name,mode=mode,function=target,task=task,calls=count,retained=header[1] if header else '',written=header[2] if header else ''))
   times.extend(dict(run=run.name,mode=mode,**row) for row in rows(guest,'timings.csv'))
   ordinary.extend(dict(run=run.name,mode=mode,**row) for row in rows(guest,'ordinary-times.csv'))
 final=a.run_root/'rt-pcpu-arrivals-20261012-04'/'compiled'
 for name in ('cases','arrivals','transactions','export'):
  table=rows(final,name+'.csv');write('pcpu-arrivals-'+name+'.csv',list(table[0]),table)
 write('pcpu-arrivals-results.csv',['run','mode','control_rc','expected_rc','trials','publications','observations','source_calls','copy_and_publication_aborts','inverse_refusals','denials','accepted','completed','stale_entries','stale_completions','reserved_refusals','failures'],summaries)
 write('pcpu-arrivals-verifier.csv',['run','program','error','processed','limit'],admissions)
 write('pcpu-arrivals-trace.csv',['run','mode','function','task','calls','retained','written'],traces)
 write('pcpu-arrivals-timings.csv',['run','mode','trial','close_ns','release_join_ns','publication_ns','request_to_publication_ns'],times)
 write('pcpu-arrivals-ordinary.csv',['run','mode','iteration','version','entry_ns'],ordinary)
 write('pcpu-arrivals-guests.csv',['run','mode','returncode','host_reclaimed'],lifetimes)
 print('Extracted accepted input, source, journal, timing, admission and guest-lifetime evidence.')
if __name__=='__main__':main()
