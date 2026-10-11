#!/usr/bin/env python3
"""Extract small counts, verdicts and selected cases from retained KVM raw."""
import argparse,csv,gzip,json,re,struct,collections
from pathlib import Path
HERE=Path(__file__).resolve().parent
def read(p):return gzip.decompress(p.read_bytes()).decode()
def table(out,name,rows):
 with (out/name).open('w',newline='') as f:
  w=csv.DictWriter(f,list(rows[0]),lineterminator='\n');w.writeheader();w.writerows(rows)
 assert (out/name).stat().st_size<=1_000_000

def symbols(blob):
 offset=struct.unpack_from('<Q',blob,40)[0];stride,count=struct.unpack_from('<HH',blob,58)
 sections=[struct.unpack_from('<IIQQQQIIQQ',blob,offset+i*stride) for i in range(count)];result={}
 for s in sections:
  if s[1]!=2:continue
  strings=sections[s[6]];names=blob[strings[4]:strings[4]+strings[5]]
  for n in range(s[5]//s[9]):
   sym=struct.unpack_from('<IBBHQQ',blob,s[4]+n*s[9]);name=names[sym[0]:].split(b'\0',1)[0].decode()
   if sym[1]&15==2 and sym[5]:
    code=sections[sym[3]];result[name]=blob[code[4]+sym[4]:code[4]+sym[4]+sym[5]]
 return result

def main():
 p=argparse.ArgumentParser();p.add_argument('--raw',type=Path,required=True);p.add_argument('--out',type=Path,default=HERE);a=p.parse_args();raw=a.raw.resolve();out=a.out
 completion=json.loads(read(raw/'completion.json.gz'));assert completion['completed_loads']==5
 summary={};hist=collections.Counter();sample={};maxrows=[]
 assert read(raw/'native/0.rc.gz').strip()=='0'
 with gzip.open(raw/'native/0.csv.gz','rt') as f:
  for row in csv.DictReader(f):
   assert row['bad']=='0' and row['potential_violations']=='0',row
   assert all(row[k]==row['oracle'] for k in ['full_fast','full_slow','fast','unfold','outline','outlined_unfold']),row
   k=row['kind'];s=summary.setdefault(k,dict(kind=k,cases=0,native_comparisons=0,mismatches=0,short_unfold_bad=0,maximum_reference_visits=0,potential_violations=0))
   s['cases']+=1;s['native_comparisons']+=6;s['short_unfold_bad']+=int(row['short_unfold_bad']);s['maximum_reference_visits']=max(s['maximum_reference_visits'],int(row['reference_visits']))
   hist[k,int(row['reference_visits'])]+=1
   i=int(row['id'])
   if i%257==0 or s['cases']<=4:sample[i]=row
   if len(maxrows)<8 or int(row['reference_visits'])>int(maxrows[-1]['reference_visits']):
    maxrows.append(row);maxrows.sort(key=lambda r:int(r['reference_visits']),reverse=True);maxrows=maxrows[:8]
 for row in maxrows:sample[int(row['id'])]=row
 totals=dict(kind='all',cases=sum(s['cases'] for s in summary.values()),native_comparisons=sum(s['native_comparisons'] for s in summary.values()),mismatches=0,short_unfold_bad=sum(s['short_unfold_bad'] for s in summary.values()),maximum_reference_visits=max(s['maximum_reference_visits'] for s in summary.values()),potential_violations=0)
 assert totals['maximum_reference_visits']<=65
 table(out,'native-summary.csv',[*summary.values(),totals]);table(out,'visit-histogram.csv',[dict(kind=k,reference_visits=v,cases=n) for (k,v),n in sorted(hist.items())]);table(out,'selected-cases.csv',[sample[i] for i in sorted(sample)])
 admissions=[];shapes=[];btfs=[];named=[];functions=[];helper_bytes={}
 for v in json.loads(read(raw/'variants.json.gz')):
  i=v['object'];record=json.loads(read(raw/f'loads/{i}.json.gz'));log=read(raw/f'loads/{i}.verifier.gz');assert 'BTF is optional, ignoring' not in read(raw/f'loads/{i}.libbpf.gz')
  stats=re.findall(r'processed (\d+) insns.*?max_states_per_insn (\d+) total_states (\d+) peak_states (\d+) mark_read (\d+)',log);assert stats,(i,log[-1000:]);processed,maximum,total,peak,mark=map(int,stats[-1]);codes=symbols(gzip.decompress((raw/f'{i}.o.gz').read_bytes()))
  for name,code in codes.items():
   functions.append(dict(object=i,name=name,slots=len(code)//8))
   if name.startswith('shift_count_'):
    if name in helper_bytes:assert helper_bytes[name]==code,name
    else:helper_bytes[name]=code
  starts=list(re.finditer(r'Validating (\S+)\(\) func#(\d+)\.\.\.',log))
  for j,m in enumerate(starts):
   segment=log[m.end():starts[j+1].start() if j+1<len(starts) else len(log)];named.append(dict(object=i,name=m[1],function_id=int(m[2]),safe=int(bool(re.search(r'Func#'+m[2]+r'.* is safe',segment)))))
  for r in csv.DictReader(read(raw/f'{i}-btf.csv.gz').splitlines()):btfs.append(dict(object=i,**r))
  shape=list(csv.DictReader(read(raw/f'{i}-shape.log.gz').splitlines()[1:]));assert len(shape)==1;shapes.append(dict(object=i,**shape[0],raw=(raw/f'{i}.ll.gz').as_posix()))
  error=re.search(r'^.*(?:too complex|infinite loop detected|Processed 1000001|invalid mem access|too many).*$',log,re.M)
  stack=re.search(r'Functions: \[gcd\]\s+Size: (0x[0-9a-f]+)',read(raw/f'{i}-stack.log.gz'));assert stack
  verdict='admitted' if record['rc']==0 else 'instruction_work' if 'Processed 1000001 insn' in log else 'jump_sequence' if 'jumps is too complex' in log else 'infinite_loop' if 'infinite loop detected' in log else 'other'
  admissions.append(dict(**v,root_slots=len(codes['gcd'])//8,helper_slots=sum(len(c)//8 for n,c in codes.items() if n.startswith('shift_count_')),root_stack=int(stack[1],16),**record,processed=processed,max_states_per_insn=maximum,total_states=total,peak_states=peak,mark_read=mark,verdict=verdict,message=error[0].strip() if error else '',log_bytes=len(log.encode()),raw=(raw/f'loads/{i}.verifier.gz').as_posix()))
 table(out,'admission.csv',admissions);table(out,'shape.csv',shapes);table(out,'btf.csv',btfs);table(out,'named-checks.csv',named);table(out,'functions.csv',functions)
 guests=[]
 for label in ['native','stock']:
  actual_label=completion.get('stock_label','stock') if label=='stock' else label
  serial=read(raw/(actual_label+'-serial.log.gz'));command=json.loads(read(raw/(actual_label+'-qemu-command.json.gz')));assert 'PROTO_COMPLETE' in serial;uname=re.search(r'Linux \(none\)[^\r\n]+',serial);assert uname
  guests.append(dict(guest=label,uname=uname[0],kvm=int('-enable-kvm' in command),vcpus=command[command.index('-smp')+1],memory_mib=command[command.index('-m')+1],image=command[command.index('-kernel')+1],native_cases=totals['cases'] if label=='native' else 0,loads=5 if label=='stock' else 0,bpf_executions=0,raw=(raw/(actual_label+'-serial.log.gz')).as_posix()))
 table(out,'guests.csv',guests);wk=json.loads(read(raw/'wk-row.json.gz'));fields=['function','id','instructions','load_instructions','rc','errno','own_body_verdict','verifier_message','compilation_cache_key'];table(out,'wk.csv',[{k:wk[k] for k in fields}])
 failed=[];failed_examples=[]
 for prior in sorted(raw.glob('attempt-*')):
  if not (prior/'native/0.csv.gz').exists():continue
  counts=collections.Counter();rows=0
  with gzip.open(prior/'native/0.csv.gz','rt') as f:
   for r in csv.DictReader(f):
    rows+=1
    for name in ['full_fast','full_slow','fast','unfold','outline','outlined_unfold']:
     if r[name]!=r['oracle']:counts[name]+=1
    if r['bad']=='1' and len(failed_examples)<12:failed_examples.append(dict(attempt=prior.name,**r))
  failed.extend(dict(attempt=prior.name,variant=n,cases=rows,mismatches=counts[n],raw=(prior/'native/0.csv.gz').as_posix()) for n in ['full_fast','full_slow','fast','unfold','outline','outlined_unfold'])
 if failed:table(out,'failed-native.csv',failed);table(out,'failed-examples.csv',failed_examples)
 attempts=[]
 for p in sorted(raw.glob('attempt-*')):
  r=json.loads(read(p/'shape-build.log.gz').splitlines()[0])
  native_failure=(p/'native/0.rc.gz').exists()
  attempts.append(dict(attempt=p.name,stage='native KVM differential' if native_failure else 'host shape build',rc=int(read(p/'native/0.rc.gz').strip()) if native_failure else r['rc'],guests=int(native_failure),loads=0,detail='Loop exit used first-visit definition; missing LCSSA' if native_failure else 'Private BasicBlock instruction list and omitted Local.h declarations',raw=(p/'native/0.csv.gz' if native_failure else p/'shape-build.log.gz').as_posix()))
 if (raw/'stock-interruption.json.gz').exists():
  attempts.append(dict(attempt='stock transport interruption',stage='stock KVM output transfer',rc='unrecorded',guests=1,loads=5,detail='Five loader invocations reached transfer; runner/guest disappeared before marker; cause unconfirmed',raw=(raw/'stock-interrupted-serial.log.gz').as_posix()))
  recovered=[]
  for p in sorted((raw/'interrupted-loads').glob('*.json.gz')):
   i=int(p.name.split('.')[0]);record=json.loads(read(p));logpath=p.with_name(str(i)+'.verifier.gz');stats=[]
   if logpath.exists():stats=re.findall(r'processed (\d+) insns.*?max_states_per_insn (\d+) total_states (\d+) peak_states (\d+)',read(logpath))
   recovered.append(dict(object=i,**record,complete_verifier_log=int(logpath.exists()),processed=stats[-1][0] if stats else '',total_states=stats[-1][2] if stats else '',raw=p.as_posix()))
  table(out,'partial-stock.csv',recovered)
 attempts.append(dict(attempt='final',stage='native and stock KVM',rc=0,guests=2,loads=5,detail='completed',raw=(raw/'completion.json.gz').as_posix()));table(out,'attempts.csv',attempts)
 print(json.dumps(dict(admission=admissions,native=totals,csv_bytes=sum(p.stat().st_size for p in out.glob('*.csv'))),indent=2))
if __name__=='__main__':main()
