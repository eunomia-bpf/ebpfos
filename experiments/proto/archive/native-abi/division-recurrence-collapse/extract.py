#!/usr/bin/env python3
"""Small key extracts from the two retained KVM runs."""
import argparse,collections,csv,gzip,json,re,struct
from pathlib import Path
HERE=Path(__file__).resolve().parent
def read(p):return gzip.decompress(p.read_bytes()).decode()
def table(out,name,rows):
 with (out/name).open('w',newline='') as f:
  w=csv.DictWriter(f,list(rows[0]),lineterminator='\n');w.writeheader();w.writerows(rows)
 if (out/name).stat().st_size>1_000_000:raise RuntimeError('CSV too large: '+name)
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
 completion=json.loads(read(raw/'completion.json.gz'));assert completion['completed_loads']==6
 assert read(raw/'native/0.rc.gz').strip()=='0'
 totals={};sample={};bad=[]
 with gzip.open(raw/'native/0.csv.gz','rt') as f:
  for row in csv.DictReader(f):
   assert row['mismatches']=='0' and row['canary_error']=='0',row
   source=int(row['source_ran']);key=row['kind'];s=totals.setdefault(key,dict(kind=key,cases=0,source_and_saved_cases=0,collapsed_cases=0,result_comparisons=0,mismatches=0,canary_errors=0,premature_truncation_bad=0,max_tested_quotient=0,max_source_tested_quotient=0))
   s['cases']+=1;s['source_and_saved_cases']+=source;s['collapsed_cases']+=1;s['result_comparisons']+=1+2*source;s['premature_truncation_bad']+=int(row['bad_mismatch'])
   q=int(row['dividend'])//int(row['divisor']);s['max_tested_quotient']=max(s['max_tested_quotient'],q)
   if source:s['max_source_tested_quotient']=max(s['max_source_tested_quotient'],q)
   i=int(row['id'])
   if i%257==0 or s['cases']<=4:sample[i]=row
   if row['bad_mismatch']=='1' and len(bad)<20:bad.append(row);sample[i]=row
 total=dict(kind='all',**{k:sum(r[k] for r in totals.values()) for k in next(iter(totals.values())) if k!='kind'})
 for k in ['max_tested_quotient','max_source_tested_quotient']:total[k]=max(r[k] for r in totals.values())
 table(out,'native-summary.csv',[*totals.values(),total]);table(out,'selected-cases.csv',[sample[k] for k in sorted(sample)]);table(out,'wrong-remainder.csv',bad)
 zeros=list(csv.DictReader(read(raw/'native/zero.csv.gz').splitlines()));assert len(zeros)==9 and all(r['completed']=='0' and r['output_changed']=='0' for r in zeros);table(out,'zero.csv',zeros)
 admissions=[];named=[];functions=[];btfs=[];shapes=[];code_by_shape={};diagnostics=[]
 for v in json.loads(read(raw/'variants.json.gz')):
  i=v['object'];record=json.loads(read(raw/f'loads/{i}.json.gz'));log=read(raw/f'loads/{i}.verifier.gz');assert 'BTF is optional, ignoring' not in read(raw/f'loads/{i}.libbpf.gz')
  diagnostics.append(dict(object=i,attempt='full trace',kernel_log_level=2,**record,log_bytes=len(log.encode()),saturated=int(len(log.encode())==256*1024*1024-1),raw=(raw/f'loads/{i}.verifier.gz').as_posix()))
  starts=list(re.finditer(r'Validating (\S+)\(\) func#(\d+)\.\.\.',log))
  for j,m in enumerate(starts):
   segment=log[m.end():starts[j+1].start() if j+1<len(starts) else len(log)];named.append(dict(object=i,name=m[1],function_id=int(m[2]),safe=int(bool(re.search(r'Func#'+m[2]+r'.* is safe',segment)))))
  logpath=raw/f'loads/{i}.verifier.gz';level=2
  if i in [3,4]:
   assert diagnostics[-1]['saturated']==1
   record=json.loads(read(raw/f'stats-loads/{i}.json.gz'));logpath=raw/f'stats-loads/{i}.verifier.gz';log=read(logpath);level=4
   diagnostics.append(dict(object=i,attempt='statistics',kernel_log_level=4,**record,log_bytes=len(log.encode()),saturated=0,raw=logpath.as_posix()))
  stats=re.findall(r'processed (\d+) insns.*?max_states_per_insn (\d+) total_states (\d+) peak_states (\d+) mark_read (\d+)',log);assert stats,(i,log[-1000:]);processed,maximum,totalstates,peak,mark=map(int,stats[-1])
  codes=symbols(gzip.decompress((raw/f'{i}.o.gz').read_bytes()));root=codes['iter_div_u64_rem']
  if v['shape'] in code_by_shape:assert code_by_shape[v['shape']]==root
  else:code_by_shape[v['shape']]=root
  functions.extend(dict(object=i,name=n,slots=len(c)//8) for n,c in codes.items())
  btfs.extend(dict(object=i,**r) for r in csv.DictReader(read(raw/f'{i}-btf.csv.gz').splitlines()))
  shape=list(csv.DictReader(read(raw/f'{i}-shape.log.gz').splitlines()[1:]));assert len(shape)==1;shapes.append(dict(object=i,**shape[0]))
  stack=re.search(r'Functions: \[iter_div_u64_rem\]\s+Size: (0x[0-9a-f]+)',read(raw/f'{i}-stack.log.gz'));assert stack
  verdict='admitted' if record['rc']==0 else 'instruction_work' if 'Processed 1000001 insn' in log else 'jump_sequence' if 'jumps is too complex' in log else 'infinite_loop' if 'infinite loop detected' in log else 'other'
  error=re.search(r'^.*(?:too complex|infinite loop detected|Processed 1000001|invalid mem access|too many).*$',log,re.M)
  admissions.append(dict(**v,root_slots=len(root)//8,root_stack=int(stack[1],16),**record,processed=processed,max_states_per_insn=maximum,total_states=totalstates,peak_states=peak,mark_read=mark,verdict=verdict,message=error[0].strip() if error else '',kernel_log_level=level,log_bytes=len(log.encode()),raw=logpath.as_posix()))
 table(out,'admission.csv',admissions);table(out,'named-checks.csv',named);table(out,'functions.csv',functions);table(out,'btf.csv',btfs);table(out,'shape.csv',shapes)
 table(out,'diagnostics.csv',diagnostics)
 guests=[]
 for label in ['native','stock','stock-stats']:
  serial=read(raw/(label+'-serial.log.gz'));command=json.loads(read(raw/(label+'-qemu-command.json.gz')));assert 'PROTO_COMPLETE' in serial;uname=re.search(r'Linux \(none\)[^\r\n]+',serial);assert uname
  guests.append(dict(guest=label,uname=uname[0],kvm=int('-enable-kvm' in command),vcpus=command[command.index('-smp')+1],memory_mib=command[command.index('-m')+1],image=command[command.index('-kernel')+1],native_cases=total['cases'] if label=='native' else 0,loads=6 if label=='stock' else 2 if label=='stock-stats' else 0,bpf_executions=0,raw=(raw/(label+'-serial.log.gz')).as_posix()))
 table(out,'guests.csv',guests)
 wk=[]
 for name in ['wk-row.json.gz','latest-wk-row.json.gz']:
  if not (raw/name).exists():continue
  r=json.loads(read(raw/name));fields=['function','id','instructions','load_instructions','rc','errno','own_body_verdict','verifier_message','compilation_cache_key'];wk.append(dict(report='002309' if name=='wk-row.json.gz' else '020934',**{k:r.get(k,'') for k in fields}))
 table(out,'wk.csv',wk);assert json.loads(read(raw/'stats-completion.json.gz'))['completed_loads']==2
 table(out,'attempts.csv',[dict(stage='host build; native KVM; full-trace stock KVM',rc=0,guests=2,loads=6,bpf_executions=0,raw=(raw/'completion.json.gz').as_posix()),dict(stage='two statistics-only stock loads after diagnostic saturation',rc=0,guests=1,loads=2,bpf_executions=0,raw=(raw/'stats-completion.json.gz').as_posix())])
 print(json.dumps(dict(admission=admissions,native=total,csv_bytes=sum(p.stat().st_size for p in out.glob('*.csv'))),indent=2))
if __name__=='__main__':main()
