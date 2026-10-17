#!/usr/bin/env python3
"""Extract compact counts from retained KVM records, including failed attempts."""
import argparse,csv,gzip,io,json,re,tarfile
from collections import defaultdict
from pathlib import Path
def write(p,rows):
 rows=list(rows)
 with p.open('w',newline='') as f:
  w=csv.DictWriter(f,fieldnames=list(rows[0]),lineterminator='\n');w.writeheader();w.writerows(rows)
def read(p):return gzip.decompress(p.read_bytes()).decode()
def members(p):
 with tarfile.open(p) as t:return {m.name.removeprefix('./'):t.extractfile(m).read().decode() for m in t if m.isfile()}
def main():
 p=argparse.ArgumentParser();p.add_argument('--raw',type=Path,required=True);p.add_argument('--out',type=Path,required=True);a=p.parse_args();a.out.mkdir(exist_ok=True)
 final=a.raw/'final';admission=[];checks=[];attempts=[];guests=[]
 for attempt in ['attempt-1','attempt-2','attempt-3','final']:
  root=a.raw/attempt
  if not root.exists():continue
  labels=['stock','native','execution'] if attempt=='final' else ['original','execution']
  for label in labels:
   data=members(root/(label+'-guest-output.tar.gz'))
   serial=read(root/(label+'-serial.log.gz'));uname=re.search(r'Linux \(none\)[^\r\n]*',serial).group(0)
   args=json.loads(read(root/(label+'-qemu-command.json.gz')))
   guests.append(dict(attempt=attempt,guest=label,uname=uname,kvm=int('-enable-kvm' in args),image=args[args.index('-kernel')+1],raw=str(root/(label+'-serial.log.gz'))))
   for q in ([0,1,4,16] if label=='stock' else [0] if label in ['original','native'] else [1,4,16]):
    rc=int(data.get(f'{q}.rc','0')) if label in ['execution','native'] else json.loads(data[f'{q}.json'])['rc']
    attempts.append(dict(attempt=attempt,guest=label,quantum=q,rc=rc,stage='execution' if label=='execution' else 'native' if label=='native' else 'load',raw=str(root/(label+'-guest-output.tar.gz'))))
    if label=='native':continue
    meta=json.loads(data[f'{q}.meta.json' if label=='execution' else f'{q}.json']);log=data[f'{q}.verifier']
    stats=re.findall(r'processed (\d+) insns .*? total_states (\d+) peak_states (\d+)',log)
    reason='admitted' if meta['rc']==0 else 'infinite loop' if 'infinite loop detected' in log else 'pre-verifier EINVAL'
    admission.append(dict(attempt=attempt,guest=label,quantum=q,load_rc=meta['rc'],verdict=reason,loaded_slots=meta.get('translated_slots',meta.get('load_instructions',0)),jit_bytes=meta.get('jit_bytes',0),processed=int(stats[-1][0]) if stats else '',total_states=int(stats[-1][1]) if stats else '',peak_states=int(stats[-1][2]) if stats else ''))
    for fn in re.findall(r"Func#\d+ \('([^']+)'\) is safe for any args that match its prototype",log):checks.append(dict(attempt=attempt,guest=label,quantum=q,function=fn))
 write(a.out/'admission.csv',admission);write(a.out/'named-checks.csv',checks);write(a.out/'attempts.csv',attempts);write(a.out/'guests.csv',guests)
 groups=[];summaries=[];samples=[];errors=['status_errors','state_errors','result_errors','done_errors','invalid_errors','relocation_errors','test_run_errors']
 for q in [1,4,16]:
  rows=list(csv.DictReader(io.StringIO(read(final/f'execution/{q}.csv.gz'))))
  counts=defaultdict(list)
  for r in rows:counts[(r['kind'],r['key'],r['mutate'])].append(r)
  for (kind,key,mutate),rs in counts.items():
   groups.append(dict(quantum=q,kind=kind,key=key,mutate=mutate,cases=len(rs),calls=sum(int(r['calls']) for r in rs),pending=sum(int(r['pending']) for r in rs),max_calls=max(int(r['calls']) for r in rs),**{e:sum(int(r[e]) for r in rs) for e in errors}))
  summaries.append(dict(quantum=q,cases=len(rows),calls=sum(int(r['calls']) for r in rows),pending=sum(int(r['pending']) for r in rows),sticky_done_calls=len(rows),invalid_phase_calls=len(rows),total_jit_calls=sum(int(r['calls']) for r in rows)+2*len(rows),max_calls=max(int(r['calls']) for r in rows),record_bytes=248,**{e:sum(int(r[e]) for r in rows) for e in errors}))
  for kind in sorted(set(r['kind'] for r in rows)):
   for key in ['0','1']:
    for mutate in ['0','1']:
     rs=[r for r in rows if r['kind']==kind and r['key']==key and r['mutate']==mutate]
     samples.append(max(rs,key=lambda r:int(r['calls'])))
  assert all(int(r[e])==0 for r in rows for e in errors)
 write(a.out/'matrix.csv',groups);write(a.out/'summary.csv',summaries);write(a.out/'samples.csv',samples)
 native=list(csv.DictReader(io.StringIO(read(final/'native/0.csv.gz'))));ng=defaultdict(list)
 for r in native:ng[(r['kind'],r['key'])].append(r)
 write(a.out/'native.csv',[dict(kind=k[0],key=k[1],cases=len(rs),mismatches=sum(r['source']!=r['oracle'] for r in rs)) for k,rs in ng.items()])
 assert all(r['source']==r['oracle'] for r in native)
 assert all(len((a.out/f).read_bytes())<=1000000 for f in ['admission.csv','named-checks.csv','attempts.csv','guests.csv','matrix.csv','summary.csv','samples.csv','native.csv'])
 print(json.dumps(summaries,indent=2))
if __name__=='__main__':main()
