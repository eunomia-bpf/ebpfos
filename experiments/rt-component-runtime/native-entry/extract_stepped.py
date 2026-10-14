#!/usr/bin/env python3
"""Report actual compiled update invocations beside the existing KVM differentials."""
import argparse,csv,gzip,json,statistics,struct,subprocess,sys,tempfile
from pathlib import Path
from extract import raw,rows
HERE=Path(__file__).resolve().parent
def executable_sections(data):
 h=struct.unpack_from('<16sHHIQQQIHHHHHH',data)
 assert h[0][:6]==b'\x7fELF\x02\x01'
 table=[struct.unpack_from('<IIQQQQIIQQ',data,h[6]+i*h[11]) for i in range(h[12])]
 s=table[h[13]];names=data[s[4]:s[4]+s[5]]
 return {names[x[0]:].split(b'\0')[0].decode():data[x[4]:x[4]+x[5]] for x in table if x[2]&4}

def main():
 p=argparse.ArgumentParser();p.add_argument('--run',type=Path,required=True);p.add_argument('--out',type=Path,required=True);a=p.parse_args();a.out.mkdir(parents=True,exist_ok=True)
 with tempfile.TemporaryDirectory(prefix='rt-stepped-prior-') as d:
  subprocess.run([sys.executable,str(HERE/'extract_wait.py'),'--run',str(a.run),'--out',d],check=True)
  for f in Path(d).glob('*.csv'):(a.out/('prior-'+f.name)).write_bytes(f.read_bytes())
 checks=[];tables={}
 def check(name,value):
  assert value,name
  checks.append(dict(check=name,passed=1))
 requests=rows(a.run/'compiled','stepped-requests');controls=rows(a.run/'compiled','stepped-controls');prefixes=rows(a.run/'compiled','stepped-prefixes')
 tables.update(requests=requests,controls=controls,prefixes=prefixes)
 check('508 actual compiled begin step recovery invocations',len(requests)==508 and [int(r['sequence']) for r in requests]==list(range(508)))
 check('248 current transaction refusal controls',len(controls)==248 and all(r['unchanged']=='1' for r in controls))
 check('eight distinct failed prefixes restore all targets',len(prefixes)==8 and [r['prefix'] for r in prefixes]==list(map(str,range(8))) and all(r['result']=='-22' and r['epoch']=='1' and r['restored']=='1' for r in prefixes))
 begin=[r for r in requests if r['operation']=='15' and r['result']=='0'];steps=[r for r in requests if r['operation']=='16' and int(r['result'])>=0];failures=[r for r in requests if r['operation']=='16' and r['result']=='-22'];recoveries=[r for r in requests if r['operation']=='17' and r['result']=='0']
 check('56 prepared transactions retain distinct tokens',len(begin)==56 and all(int(r['after_token'])>0 and r['after_state']=='1' and r['after_applied']=='0' and r['before_epoch']==r['after_epoch'] for r in begin) and len({(r['group'],r['after_token']) for r in begin})==56)
 check('148 successful single entry publications',len(steps)==148)
 check('32 complete group commits',len([r for r in steps if r['result']=='0'])==32)
 check('116 retained partial publications',len([r for r in steps if r['result']=='1'])==116)
 check('24 failed steps retain exact recovery cursor',len(failures)==24 and all(r['after_state']=='2' and r['after_applied']==r['before_applied'] and r['after_epoch']==r['before_epoch'] for r in failures))
 check('24 recoveries restore before retry without epoch advance',len(recoveries)==24 and all(r['after_state']=='0' and r['after_applied']=='0' and r['after_epoch']==r['before_epoch'] for r in recoveries))
 check('every step commits one retained entry',all((r['result']=='1' and int(r['after_applied'])==int(r['before_applied'])+1 and r['before_epoch']==r['after_epoch'] and r['after_state']=='1') or (r['result']=='0' and r['after_applied']=='0' and int(r['after_epoch'])==int(r['before_epoch'])+1 and r['after_state']=='0') for r in steps))
 check('stale transaction controls refuse before mutation',len([r for r in controls if r['check'] in ['delayed step','delayed recovery']])==112 and all(r['result']=='-116' for r in controls if r['check'] in ['delayed step','delayed recovery']))
 check('incompatible transaction states refuse before mutation',all(r['result']=='-16' for r in controls if r['check'] not in ['delayed step','delayed recovery']))
 transactions=[]
 for b in begin:
  later=[r for r in requests if r['group']==b['group'] and r['after_token']==b['after_token'] and int(r['sequence'])>=int(b['sequence'])]
  completed=[r for r in later if (r['operation']=='16' and r['result']=='0') or (r['operation']=='17' and r['result']=='0')]
  check('transaction '+b['group']+':'+b['after_token']+' has one disposition',len(completed)==1)
  transactions.append(dict(group=b['group'],token=b['after_token'],epoch=b['before_epoch'],disposition='commit' if completed[0]['operation']=='16' else 'rollback',calls=len(later),elapsed_ns=sum(int(r['elapsed_ns']) for r in later)))
 check('all four components commit eight times',all(len([t for t in transactions if t['group']==str(g) and t['disposition']=='commit'])==8 for g in range(4)))
 same_epoch_retries=0
 for b in begin:
  previous=[t for t in transactions if t['group']==b['group'] and int(t['token'])==int(b['after_token'])-1]
  if previous and previous[0]['disposition']=='rollback' and previous[0]['epoch']==b['before_epoch']:same_epoch_retries+=1
 check('24 retries use a new token in the same group epoch',same_epoch_retries==24)
 oracle=raw(a.run/'native','stepped-workload-0.stdout');outputs=sorted((a.run/'compiled').glob('stepped-workload-*.stdout.gz'))
 check('116 paused-prefix BusyBox outputs equal separate native Linux',len(outputs)==116 and oracle=='retained step\n' and all(gzip.decompress(f.read_bytes()).decode()==oracle for f in outputs))
 tables['workloads']=[dict(path=f.name,byte_equal=1,oracle='native/stepped-workload-0.stdout.gz') for f in outputs]
 tables['transactions']=transactions
 source=[]
 for name in ['source.bc','secondary-source.bc','allocator-original.bc','allocator-source.bc','wait-original.bc','wait-source.bc',*['fields'+str(i)+'.tsv' for i in range(1,9)]]:
  old=Path('results/rt-busybox-wait-20261014-14')/(name+'.gz');equal=gzip.decompress((a.run/(name+'.gz')).read_bytes())==gzip.decompress(old.read_bytes());check(name+' remains identical',equal);source.append(dict(input=name,byte_equal=int(equal),previous=str(old.parent)))
 tables['source-regression']=source
 tables['ordinary-code']=[]
 for i in range(1,9):
  name=f'component{i}.o.gz';current=executable_sections(gzip.decompress((a.run/name).read_bytes()));previous=executable_sections(gzip.decompress((Path('results/rt-busybox-wait-20261014-14')/name).read_bytes()));equal=current==previous
  check(name+' executable sections remain identical',equal)
  tables['ordinary-code'].append(dict(object=name,sections=len(current),code_bytes=sum(map(len,current.values())),byte_equal=int(equal)))
 tables['timings']=[]
 for group in range(4):
  for op,label in [('15','begin'),('16','single_entry'),('17','recovery')]:
   values=[int(r['elapsed_ns']) for r in requests if r['group']==str(group) and r['operation']==op and ((op=='16' and int(r['result'])>=0) or (op!='16' and r['result']=='0'))]
   if values:tables['timings'].append(dict(group=group,operation=label,samples=len(values),minimum_ns=min(values),median_ns=statistics.median(values),maximum_ns=max(values)))
 tables['checks']=checks
 for name,data in tables.items():
  with (a.out/(name+'.csv')).open('w',newline='') as f:
   w=csv.DictWriter(f,fieldnames=list(data[0]),lineterminator='\n');w.writeheader();w.writerows(data)
  assert (a.out/(name+'.csv')).stat().st_size<=1000000
 print(json.dumps(dict(stepped_checks=len(checks),failures=0)))
if __name__=='__main__':main()
