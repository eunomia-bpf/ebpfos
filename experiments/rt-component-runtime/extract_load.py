#!/usr/bin/env python3
"""Extract loading attempts, actual program metadata and separate KVM results."""
import argparse,csv,gzip,io,re
from pathlib import Path
from run_minmax import HERE,ROOT

def main():
 p=argparse.ArgumentParser(description=__doc__)
 p.add_argument('--run-root',type=Path,default=ROOT/'results')
 p.add_argument('--to',type=Path,default=HERE);a=p.parse_args()
 def raw(root,name):
  path=root/(name+'.gz');return gzip.decompress(path.read_bytes()).decode() if path.exists() else ''
 def rows(root,name):return list(csv.DictReader(io.StringIO(raw(root,name))))
 def write(name,fields,data):
  with (a.to/name).open('w',newline='') as stream:
   output=csv.DictWriter(stream,fieldnames=fields,lineterminator='\n');output.writeheader();output.writerows(data)
  if (a.to/name).stat().st_size>1000000:raise RuntimeError('extract too large: '+name)
 attempts=[];programs=[];verifiers=[];timings=[];trace=[]
 diagnoses={1:'host C++ record name hidden by global',2:'missing sleepable flag',
  3:'public flags accessor omits section load callback',4:'closed-FD observation uses wrong errno',
  5:'closed-FD observation still expects EBADF',6:'closed-FD EBADFD; compiled child EFAULT before log',
  7:'user-address log and F_GETFD correction',8:'invalid-user-log refusal and final close regression'}
 for number in range(1,9):
  run=a.run_root/f'rt-compiled-load-20261012-{number:02}'
  if number==1:
   attempts.append(dict(run=run.name,mode='host',diagnostic=diagnoses[number]));continue
  for mode in ('native','compiled'):
   guest=run/mode
   result=dict(run=run.name,mode=mode,control_rc=raw(guest,'control.rc').strip(),diagnostic=diagnoses[number] if guest.exists() else 'not run')
   verdict=rows(guest,'verdict.csv')
   if verdict:
    result.update(verdict[0]);result['refused_btf']=result.pop('refused_loads',result.get('refused_btf',''))
   attempts.append(result)
   loaded=rows(guest,'loaded.csv')
   for row in loaded:programs.append(dict(run=run.name,mode=mode,**row))
   for row in rows(guest,'timings.csv'):timings.append(dict(run=run.name,mode=mode,**row))
   if raw(guest,'loader-verifier.log'):
    admission=rows(guest,'loader-admission.csv')
    entries=[('loader-verifier.log',admission[0]['error'] if admission else '')]
   else:entries=[]
   for trial in range(8):
    path=guest/f'loaded-{trial}-verifier.log.gz'
    if path.exists():entries.append((f'loaded-{trial}-verifier.log',0 if any(int(row['trial'])==trial for row in loaded) else (-14 if number==6 else -22)))
   for name,error in entries:
    text=raw(guest,name);processed=re.search(r'processed (\d+) insns \(limit (\d+)\)',text)
    depth=re.search(r'stack depth ([0-9+]+)',text)
    verifiers.append(dict(run=run.name,mode=mode,program=name,error=error,log_bytes=len(text.encode()),
     processed=processed[1] if processed else '',limit=processed[2] if processed else '',stack=depth[1] if depth else ''))
   if number>=7:
    target=raw(guest,'trace-target').strip();text=raw(guest,'workload.trace')
    buffers=re.search(r'entries-in-buffer/entries-written:\s*(\d+)/(\d+)',text)
    counts={}
    for line in text.splitlines():
     if (' '+target+' <-') not in line:continue
     match=re.match(r'\s*(.+)-[0-9]+\s+\[',line)
     if match:counts[match[1]]=counts.get(match[1],0)+1
    for task,count in sorted(counts.items()):trace.append(dict(run=run.name,mode=mode,function=target,task=task,calls=count,
     retained=buffers[1] if buffers else '',written=buffers[2] if buffers else ''))
 for number in (7,8):
  run=a.run_root/f'rt-compiled-load-20261012-{number:02}'
  for name in ('cases.csv','verdict.csv'):
   if raw(run/'native',name)!=raw(run/'compiled',name):raise RuntimeError('differential mismatch: '+str(run/name))
  if any(raw(run/mode,'control.rc').strip()!='0' for mode in ('native','compiled')):raise RuntimeError('failed completed run')
 final=a.run_root/'rt-compiled-load-20261012-08'
 cases=rows(final/'compiled','cases.csv')
 write('load-cases.csv',list(cases[0]),cases)
 write('load-attempts.csv',['run','mode','control_rc','loads','refused_btf','refused_logs','source_calls','retained_old_references','closed_references','failures','diagnostic'],attempts)
 write('load-programs.csv',['run','mode','trial','program_id','btf_id','instructions','jit_bytes','functions'],programs)
 write('load-verifier.csv',['run','mode','program','error','log_bytes','processed','limit','stack'],verifiers)
 write('load-timings.csv',['run','mode','trial','load_ns'],timings)
 write('load-trace.csv',['run','mode','function','task','calls','retained','written'],trace)
 print('Paired KVM tables match; extracted actual loads, failures, references, timings and native caller traces.')

if __name__=='__main__':main()
