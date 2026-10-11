#!/usr/bin/env python3
"""Report native completion, frozen arguments and stock step admission."""
import argparse,csv,gzip,json,re,struct
from pathlib import Path
HERE=Path(__file__).resolve().parent
def read(path):return gzip.decompress(path.read_bytes()).decode()
def table(out,name,rows):
 with (out/name).open('w',newline='') as f:
  w=csv.DictWriter(f,list(rows[0]),lineterminator='\n');w.writeheader();w.writerows(rows)
 assert (out/name).stat().st_size<=1_000_000

def body(blob,name):
 offset=struct.unpack_from('<Q',blob,40)[0];stride,count=struct.unpack_from('<HH',blob,58)
 sections=[struct.unpack_from('<IIQQQQIIQQ',blob,offset+i*stride) for i in range(count)]
 for section in sections:
  if section[1]!=2:continue
  strings=sections[section[6]];names=blob[strings[4]:strings[4]+strings[5]]
  for n in range(section[5]//section[9]):
   sym=struct.unpack_from('<IBBHQQ',blob,section[4]+n*section[9])
   if names[sym[0]:].split(b'\0',1)[0].decode()==name:
    code=sections[sym[3]];return blob[code[4]+sym[4]:code[4]+sym[4]+sym[5]]
 raise ValueError(name)
def main():
 p=argparse.ArgumentParser();p.add_argument('--raw',type=Path,required=True);p.add_argument('--out',type=Path,default=HERE);a=p.parse_args()
 raw=a.raw.resolve();out=a.out;out.mkdir(exist_ok=True)
 completed=json.loads(read(raw/'completion.json.gz'));assert completed['native_cases']==8197 and completed['completed_loads']==4
 cases=list(csv.DictReader(read(raw/'native/0.csv.gz').splitlines()));assert len(cases)==8197
 assert read(raw/'native/0.rc.gz').strip()=='0'
 assert all(int(r['bad'])==0 and r['source']==r['oracle']==r['step1']==r['step4']==r['step16'] for r in cases)
 # Native call counts test complete work above the quantum, not a truncated prefix.
 for r in cases:
  iterations=1 if int(r['null_tail']) else max(int(r['bits'])//64,1)
  for q in [1,4,16]:
   assert int(r[f'calls{q}'])==(iterations+q-1)//q
   assert int(r[f'pending{q}'])==int(r[f'calls{q}'])-1
 table(out,'cases.csv',cases)
 summaries=[]
 for q in [1,4,16]:
  summaries.append(dict(quantum=q,cases=len(cases),regular_cases=8192,null_tail_cases=5,
   comparisons=len(cases),mismatches=sum(int(r['bad']) for r in cases),
   pending=sum(int(r[f'pending{q}']) for r in cases),maximum_calls=max(int(r[f'calls{q}']) for r in cases),
   maximum_pending=max(int(r[f'pending{q}']) for r in cases),
   reset_sum_bad=sum(int(r['reset_sum_bad']) for r in cases) if q==1 else 'not tested',
   reset_index_limited=sum(int(r['reset_index_limited']) for r in cases) if q==1 else 'not tested',
   scalar_cursor_bytes=8,raw=(raw/'native/0.csv.gz').as_posix()))
 table(out,'native-summary.csv',summaries)
 args=list(csv.DictReader(read(raw/'native/argument-record.csv.gz').splitlines()));assert len(args)==12
 assert all(r['bad']=='0' and r['reread_bad']=='1' and r['frozen_bad']=='0' for r in args)
 table(out,'argument-record.csv',args)
 admissions=[];btfs=[];named=[];shapes=[];step_reference=None
 for v in json.loads(read(raw/'variants.json.gz')):
  i=v['object'];q=v['quantum'];record=json.loads(read(raw/f'loads/{i}.json.gz'));log=read(raw/f'loads/{i}.verifier.gz')
  assert 'BTF is optional, ignoring' not in read(raw/f'loads/{i}.libbpf.gz')
  stats=re.findall(r'processed (\d+) insns.*?max_states_per_insn (\d+) total_states (\d+) peak_states (\d+) mark_read (\d+)',log);assert stats
  processed,maximum,total,peak,mark=map(int,stats[-1]);blob=gzip.decompress((raw/f'{i}.o.gz').read_bytes())
  root='__bitmap_weight' if not q else 'bitmap_step' if q==1 else f'bitmap_group_{q}'
  code=body(blob,root);step=body(blob,'bitmap_step') if q else b''
  if step:
   if step_reference is None:step_reference=step
   assert step_reference==step,('Step instructions differ',i)
  starts=list(re.finditer(r'Validating (\S+)\(\) func#(\d+)\.\.\.',log))
  for j,m in enumerate(starts):
   segment=log[m.end():starts[j+1].start() if j+1<len(starts) else len(log)]
   named.append(dict(object=i,name=m[1],function_id=int(m[2]),safe=int(bool(re.search(r'Func#'+m[2]+r'.* is safe',segment)))))
  btf=list(csv.DictReader(read(raw/f'{i}-btf.csv.gz').splitlines()));btfs.extend(dict(object=i,**r) for r in btf)
  stack=re.search(r'Functions: \['+root+r'\]\s+Size: (0x[0-9a-f]+)',read(raw/f'{i}-stack.log.gz'));assert stack
  error=re.search(r'^.*(?:too complex|infinite loop detected|Processed 1000001|invalid mem access).*$' ,log,re.M)
  verdict='admitted' if record['rc']==0 else 'instruction_work' if 'Processed 1000001 insn' in log else 'other'
  admissions.append(dict(**v,root=root,root_slots=len(code)//8,step_slots=len(step)//8,
   root_stack=int(stack[1],16),**record,processed=processed,max_states_per_insn=maximum,total_states=total,peak_states=peak,mark_read=mark,
   verdict=verdict,message=error[0].strip() if error else '',log_bytes=len(log.encode()),raw=(raw/f'loads/{i}.verifier.gz').as_posix()))
  ir=read(raw/f'{i}.ll.gz');loops=len(re.findall(r'Loop at depth',read(raw/f'{i}-loops.log.gz')))
  shapes.append(dict(object=i,quantum=q,loops_in_module=loops,
   step_call_sites=len(re.findall(r'call i64 @bitmap_step\(',ir)),
   original_root_present=int(bool(re.search(r'^define .*@__bitmap_weight\(',ir,re.M))),
   repeated_step_bytes_equal=1 if q else 'not present',scalar_cursor_bytes=8 if q else 0,
   raw=(raw/f'{i}.ll.gz').as_posix()))
 table(out,'admission.csv',admissions);table(out,'btf.csv',btfs);table(out,'named-checks.csv',named);table(out,'shape.csv',shapes)
 guests=[]
 for label in ['native','stock']:
  serial=read(raw/(label+'-serial.log.gz'));command=json.loads(read(raw/(label+'-qemu-command.json.gz')))
  assert 'PROTO_COMPLETE' in serial;uname=re.search(r'Linux \(none\)[^\r\n]+',serial);assert uname
  guests.append(dict(guest=label,uname=uname[0],kvm=int('-enable-kvm' in command),vcpus=command[command.index('-smp')+1],
   memory_mib=command[command.index('-m')+1],image=command[command.index('-kernel')+1],
   native_cases=8197 if label=='native' else 0,argument_record_cases=12 if label=='native' else 0,
   loads=4 if label=='stock' else 0,bpf_executions=0,raw=(raw/(label+'-serial.log.gz')).as_posix()))
 table(out,'guests.csv',guests)
 wk=json.loads(read(raw/'wk-row.json.gz'));fields=['function','id','instructions','load_instructions','rc','errno','own_body_verdict','verifier_message','compilation_cache_key']
 table(out,'wk.csv',[{f:wk[f] for f in fields}])
 attempts=[]
 for prior in sorted(raw.glob('attempt-*')):
  for name in ['cut-build','native-1-cut','native-4-cut','native-16-cut','1-cut','2-cut','3-cut']:
   path=prior/(name+'.log.gz')
   if not path.exists():continue
   record=json.loads(read(path).splitlines()[0])
   if not record['rc']:continue
   detail=('Missing IntrinsicInst header and incorrect LLVM18 clone enum spelling' if name=='cut-build' else 'Missing debug locations on new group calls' if name=='native-4-cut' else 'Foreign loop debug locations and absent debug location on copied calls')
   attempts.append(dict(attempt=prior.name,stage='host '+name,rc=record['rc'],native_cases=0,stock_loads=0,detail=detail,raw=path.as_posix()))
   break
 attempts.append(dict(attempt='final',stage='native and stock KVM',rc=0,native_cases=8197,stock_loads=4,detail='completed; argument-record diagnostics 12',raw=(raw/'completion.json.gz').as_posix()))
 table(out,'attempts.csv',attempts)
 print(json.dumps(dict(admission=admissions,native=summaries,argument_cases=len(args),csv_bytes=sum(p.stat().st_size for p in out.glob('*.csv'))),indent=2))
if __name__=='__main__':main()
