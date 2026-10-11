#!/usr/bin/env python3
"""Small extracts from KVM loads/completions and retained native guest records."""
import argparse,csv,gzip,hashlib,io,json,re,struct
from pathlib import Path
def read(p):return gzip.decompress(p.read_bytes()).decode()
def write(p,rows):
 rows=list(rows)
 with p.open('w',newline='') as f:
  w=csv.DictWriter(f,fieldnames=list(rows[0]),lineterminator='\n');w.writeheader();w.writerows(rows)
def text_section(data):
 # ELF64 little-endian section table, reporting only: no object mutation.
 offset=struct.unpack_from('<Q',data,40)[0];stride,count,names=struct.unpack_from('<HHH',data,58)
 headers=[struct.unpack_from('<IIQQQQIIQQ',data,offset+i*stride) for i in range(count)]
 strings=data[headers[names][4]:headers[names][4]+headers[names][5]]
 for h in headers:
  name=strings[h[0]:].split(b'\0',1)[0]
  if name==b'.text':return data[h[4]:h[4]+h[5]]
 raise ValueError('missing .text')
def main():
 p=argparse.ArgumentParser();p.add_argument('--raw',type=Path,required=True);p.add_argument('--out',type=Path,required=True);a=p.parse_args();a.out.mkdir(exist_ok=True)
 admissions=[];checks=[];summaries=[];samples=[];guests=[];bodies=[];native=[];attempts=[]
 evidence=json.loads(read(a.raw/'native-evidence.json.gz'))
 for kind,ids in [('zone',[0,1,2]),('xarray',[3,4,5])]:
  reference=list(csv.DictReader(io.StringIO(read(a.raw/(kind+'-native-reference.csv.gz')))))
  for q in [1,4,16]:
   rs=[r for r in reference if int(r['quantum'])==q]
   native.append(dict(kind=kind,quantum=q,cases=len(rs),source_errors=sum(int(r['correct'])!=1 for r in rs),raw=evidence[kind]+'/native/0.csv.gz'))
  for i,q in zip(ids,[1,4,16]):
   oldIndex=[1,2,3][ids.index(i)] if kind=='zone' else [2,3,4][ids.index(i)]
   before=text_section(gzip.decompress((Path(evidence[kind])/f'{oldIndex}.o.gz').read_bytes()));after=text_section(gzip.decompress((a.raw/f'{i}.o.gz').read_bytes()))
   bodies.append(dict(kind=kind,quantum=q,before_bytes=len(before),after_bytes=len(after),identical=int(before==after),before_sha256=hashlib.sha256(before).hexdigest(),after_sha256=hashlib.sha256(after).hexdigest()))
   for label in ['stock',kind]:
    log=read(a.raw/label/f'{i if label=="stock" else q}.verifier.gz');meta=json.loads(read(a.raw/label/f'{i if label=="stock" else q}.{"json" if label=="stock" else "meta.json"}.gz'))
    stats=re.findall(r'processed (\d+) insns .*? total_states (\d+) peak_states (\d+)',log)
    admissions.append(dict(kind=kind,quantum=q,guest=label,rc=meta['rc'],loaded_slots=meta.get('loaded_slots',meta.get('load_instructions',0)),jit_bytes=meta.get('jit_bytes',0),processed=int(stats[-1][0]) if stats else '',states=int(stats[-1][1]) if stats else '',raw=str(a.raw/label/f'{i if label=="stock" else q}.verifier.gz')))
    for fn in re.findall(r"Func#\d+ \('([^']+)'\) is safe for any args that match its prototype",log):checks.append(dict(kind=kind,quantum=q,guest=label,function=fn))
   rs=list(csv.DictReader(io.StringIO(read(a.raw/kind/f'{i}.csv.gz'))));errors=[k for k in rs[0] if k.endswith('_errors')]
   summaries.append(dict(kind=kind,quantum=q,cases=len(rs),calls=sum(int(r['calls']) for r in rs),pending=sum(int(r['pending']) for r in rs),max_calls=max(int(r['calls']) for r in rs),total_jit_calls=sum(int(r['calls']) for r in rs)+2*sum(not int(r['result_errors']) and not int(r['test_run_errors']) for r in rs),**{e:sum(int(r[e]) for r in rs) for e in errors},guest_rc=int(read(a.raw/kind/f'{i}.rc.gz'))))
   samples.append(dict(kind=kind,**max(rs,key=lambda r:int(r['calls']))))
 for label in ['stock','zone','xarray']:
  serial=read(a.raw/(label+'-serial.log.gz'));uname=re.search(r'Linux \(none\)[^\r\n]*',serial).group(0);args=json.loads(read(a.raw/(label+'-qemu-command.json.gz')))
  guests.append(dict(guest=label,uname=uname,kvm=int('-enable-kvm' in args),image=args[args.index('-kernel')+1],raw=str(a.raw/(label+'-serial.log.gz'))))
 for attempt in ['attempt-1','final']:
  root=a.raw.parent/attempt
  if not root.exists():continue
  for kind,ids in [('zone',[0,1,2]),('xarray',[3,4,5])]:
   for i,q in zip(ids,[1,4,16]):
    meta=json.loads(read(root/kind/f'{q}.meta.json.gz'));data=read(root/kind/f'{i}.csv.gz')
    attempts.append(dict(attempt=attempt,kind=kind,quantum=q,load_rc=meta['rc'],executor_rc=int(read(root/kind/f'{i}.rc.gz')),map_bytes=meta.get('map_bytes',0),expected_map_bytes=2480 if kind=='zone' else 3288,completion_rows=max(0,len(data.splitlines())-1),raw=str(root/(kind+'-guest-output.tar.gz'))))
 write(a.out/'attempts.csv',attempts)
 for name,rows in [('admission',admissions),('named-checks',checks),('summary',summaries),('samples',samples),('guests',guests),('bodies',bodies),('native',native)]:write(a.out/(name+'.csv'),rows)
 print(json.dumps(summaries,indent=2))
 assert all(r['rc']==0 for r in admissions)
 assert all(r['identical'] for r in bodies)
 assert all(not r[e] for r in summaries for e in r if e.endswith('_errors') or e=='guest_rc')
if __name__=='__main__':main()
