#!/usr/bin/env python3
"""Extract small allocator differential tables; retain complete raw state compressed."""
import argparse,csv,gzip,io,json,re
from pathlib import Path
from run_minmax import HERE,ROOT
def main():
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('--run-root',type=Path,default=ROOT/'results');p.add_argument('--to',type=Path,default=HERE);a=p.parse_args()
 def raw(run,name):
  file=run/(name+'.gz');return gzip.decompress(file.read_bytes()).decode() if file.exists() else ''
 def rows(run,name):return list(csv.DictReader(io.StringIO(raw(run,name))))
 def write(name,fields,data):
  with (a.to/name).open('w',newline='') as stream:
   output=csv.DictWriter(stream,fieldnames=fields);output.writeheader();output.writerows(data)
  if (a.to/name).stat().st_size>1000000:raise RuntimeError('extract too large: '+name)
 results=[];verifiers=[];latencies=[];comm=[]
 for number in range(1,6):
  run=a.run_root/f'rt-busybox-pcpu-20261012-{number:02}'
  if number==1:
   results.append(dict(run=run.name,mode='host-selection',control_rc='',admission_error='',trace_usable=False));continue
  for mode in ('native','compiled'):
   guest=run/mode;result=dict(run=run.name,mode=mode,control_rc=raw(guest,'control.rc').strip(),admission_error='')
   verdict=rows(guest,'verdict.csv');result.update(verdict[0] if verdict else {})
   admission=rows(guest,'admission.csv');result['admission_error']=admission[0]['error'] if admission else ''
   target=raw(guest,'trace-target').strip();trace=raw(guest,'workload.trace');result['trace_target']=target
   result['trace_usable']=target in ('pcpu_block_update','pcpu_alloc_noprof') and number>=4
   if result['trace_usable']:
    matches=[line for line in trace.splitlines() if (' '+target+' <-') in line];result['trace_calls']=len(matches)
    counts={}
    for line in matches:
     matched=re.match(r'\s*(.+)-[0-9]+\s+\[',line)
     if matched:counts[matched[1]]=counts.get(matched[1],0)+1
    for task,count in sorted(counts.items()):comm.append(dict(run=run.name,mode=mode,function=target,task=task,calls=count))
   results.append(result)
   for program in ('rt_layout_worker','rt_layout_manager'):
    text=raw(guest,program+'-verifier.log')
    if text:
     count=re.search(r'processed (\d+) insns \(limit (\d+)\)',text)
     verifiers.append(dict(run=run.name,program=program,admission_error=result['admission_error'],processed=count[1] if count else '',
      limit=count[2] if count else '',failure="R1 invalid mem access 'mem_or_null'" if "R1 invalid mem access 'mem_or_null'" in text else ''))
   for row in rows(guest,'timings.csv'):latencies.append(dict(run=run.name,mode=mode,**row))
 final=a.run_root/'rt-busybox-pcpu-20261012-05'
 cases=rows(final/'compiled','cases.csv');transactions=rows(final/'compiled','transactions.csv')
 write('pcpu-cases.csv',list(cases[0]),cases);write('pcpu-transactions.csv',list(transactions[0]),transactions)
 write('pcpu-results.csv',['run','mode','control_rc','admission_error','trials','publications','observations','source_calls','copy_and_publication_aborts','inverse_refusals','denials','failures','trace_target','trace_usable','trace_calls'],results)
 write('pcpu-verifier.csv',['run','program','admission_error','processed','limit','failure'],verifiers)
 write('pcpu-timings.csv',['run','mode','trial','close_ns','release_join_ns','publication_ns','request_to_publication_ns'],latencies)
 write('pcpu-trace.csv',['run','mode','function','task','calls'],comm)
 ordinary=[dict(mode=mode,**row) for mode in ('native','compiled') for row in rows(final/mode,'ordinary-times.csv')]
 write('pcpu-ordinary.csv',['mode','iteration','version','entry_ns'],ordinary)
 exports=[dict(run=final.name,**row) for row in rows(final/'compiled','export.csv')]
 write('pcpu-exports.csv',['run',*list(exports[0])[1:]],exports)
 fields=('scan_hint','scan_hint_start','contig_hint','contig_hint_start','left_free','right_free','first_free','nr_bits')
 layouts=[dict(field='reserved',old_offset='',new_offset=0,bytes=8,conversion='default zero; inverse requires current zero')]
 layouts += [dict(field=name,old_offset=i*4,new_offset=8+i*4,bytes=4,conversion='same signed integer') for i,name in enumerate(fields)]
 write('pcpu-layout.csv',['field','old_offset','new_offset','bytes','conversion'],layouts)
 selected=[row for row in csv.DictReader((ROOT/'docs/history/wk-runs/wk-busybox-coverage-20261012.csv').open()) if row.get('function')=='pcpu_block_update']
 # The historical census has a name column rather than a function column.
 if not selected:
  selected=[row for row in csv.DictReader((ROOT/'docs/history/wk-runs/wk-busybox-coverage-20261012.csv').open()) if 'pcpu_block_update' in row.values()]
 write('pcpu-selection.csv',list(selected[0]),selected)
 print('Extracted paired cases, journals, layouts, admission, call/publication timings and scoped Linux trace counts.')
if __name__=='__main__':main()
