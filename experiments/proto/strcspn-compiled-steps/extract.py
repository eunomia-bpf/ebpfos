#!/usr/bin/env python3
"""Extract the scoped attempts, including failed controls and native read checks."""
import argparse,csv,gzip,json,re,struct
from pathlib import Path
HERE=Path(__file__).resolve().parent
def read(p):return gzip.decompress(p.read_bytes()).decode()
def table(out,name,rows):
 with (out/name).open('w',newline='') as f:
  writer=csv.DictWriter(f,fieldnames=list(rows[0]),lineterminator='\n');writer.writeheader();writer.writerows(rows)
 assert (out/name).stat().st_size<=1_000_000
 return rows
def functions(blob):
 offset=struct.unpack_from('<Q',blob,40)[0];stride,count=struct.unpack_from('<HH',blob,58)
 sections=[struct.unpack_from('<IIQQQQIIQQ',blob,offset+i*stride) for i in range(count)]
 answer=[]
 for section in sections:
  if section[1]!=2:continue
  strings=sections[section[6]];names=blob[strings[4]:strings[4]+strings[5]]
  for n in range(section[5]//section[9]):
   sym=struct.unpack_from('<IBBHQQ',blob,section[4]+n*section[9])
   if sym[1]&15!=2 or not sym[5] or not sym[3]:continue
   code=sections[sym[3]];name=names[sym[0]:].split(b'\0',1)[0].decode()
   answer.append((name,blob[code[4]+sym[4]:code[4]+sym[4]+sym[5]]))
 return answer
def extract(raw,out):
 published=(raw/'attempt-5').exists()
 final=raw/'attempt-5' if published else raw;stock=raw/'attempt-3' if published else raw
 assert json.loads(read(final/'completion.json.gz'))['completed_loads']==(0 if published else 4)
 rows=list(csv.DictReader(read(final/'native/0.csv.gz').splitlines()));assert len(rows)==6348 and all(r['correct']=='1' for r in rows)
 assert read(final/'native/0.rc.gz').strip()=='0';table(out,'cases.csv',rows)
 mutations=list(csv.DictReader(read(final/'native/mutations.csv.gz').splitlines()));assert len(mutations)==6 and all(r['correct']=='1' for r in mutations);table(out,'mutations.csv',mutations)
 summary=[]
 for q in [1,4,16]:
  group=[r for r in rows if int(r['quantum'])==q]
  summary.append(dict(quantum=q,cases=len(group),answer_errors=sum(r['correct']!='1' for r in group),read_trace_errors=sum(r['trace_equal']!='1' for r in group),pending=sum(int(r['pending']) for r in group),outer_pending=sum(int(r['outer_pending']) for r in group),inner_pending=sum(int(r['inner_pending']) for r in group),max_calls=max(int(r['calls']) for r in group),max_reads=max(int(r['reads']) for r in group),source_reads=sum(int(r['reads']) for r in group),wrong_cycles=sum(int(r['wrong_cycle']) for r in group),done_errors=sum(r['done_stable']!='1' for r in group),invalid_errors=sum(r['invalid_stable']!='1' for r in group),canary_errors=sum(r['canary_ok']!='1' for r in group),relocation_errors=sum(int(r['relocation_errors']) for r in group),raw=(final/'native/0.csv.gz').as_posix()))
 table(out,'summary.csv',summary)
 metrics=dict(re.findall(r'(\w+)=(\d+)',read(final/'native/0.libbpf.gz')));assert metrics['errors']=='0' and int(metrics['pending'])==sum(int(r['pending']) for r in rows)
 # These are reporting inputs, matching the deterministic native construction.
 strings=[b'']
 for length in range(1,4):
  for code in range(3**length):
   x=code;s=bytearray()
   for j in range(length):s.append(97+x%3);x//=3
   strings.append(bytes(s))
 strings.extend([b'd'*17,b'd'*65,b'd'*257,b'd'*256+b'a',b'\x80\xffa',b'a'*64+b'b'])
 table(out,'inputs.csv',[dict(id=i,length=len(s),bytes_hex=s.hex(),trailing_nul=1) for i,s in enumerate(strings)])
 admissions=[];named=[];bodies=[];btfs=[];diagnostics=[]
 for attempt,p,ids in [(2,raw/'attempt-2',range(4)),(3,stock,range(1,4))] if published else [(0,raw,range(4))]:
  for i in ids:
   record=json.loads(read(p/f'loads/{i}.json.gz'));log=read(p/f'loads/{i}.verifier.gz')
   stats=re.findall(r'processed (\d+) insns.*?max_states_per_insn (\d+) total_states (\d+) peak_states (\d+) mark_read (\d+)',log);assert stats
   processed,maximum,total,peak,mark=map(int,stats[-1])
   message=next((line.strip() for line in log.splitlines() if 'infinite loop detected' in line or 'invalid mem access' in line),'')
   verdict='admitted' if record['rc']==0 else 'infinite_loop' if 'infinite loop detected' in log else 'nullable_state' if "invalid mem access 'mem_or_null'" in log else 'other'
   admissions.append(dict(attempt=attempt,object=i,quantum=[0,1,4,16][i],**record,processed=processed,max_states_per_insn=maximum,total_states=total,peak_states=peak,mark_read=mark,verdict=verdict,message=message,raw=(p/f'loads/{i}.verifier.gz').as_posix()))
   starts=re.findall(r'Validating ([^()]+)\(\) func#(\d+)',log);successes={(name,number) for number,name in re.findall(r"Func#(\d+) \('([^']+)'\) is safe for any args",log)}
   for name,number in starts:named.append(dict(attempt=attempt,object=i,name=name,number=number,independent_safe=int((name,number) in successes),raw=(p/f'loads/{i}.verifier.gz').as_posix()))
   for line in log.splitlines():
    if 'arg#' in line:diagnostics.append(dict(attempt=attempt,object=i,message=line.strip(),raw=(p/f'loads/{i}.verifier.gz').as_posix()))
   stack=read(p/f'{i}-stack.log.gz');stackSizes={name:int(size,16) for name,size in re.findall(r'Functions: \[([^\]]+)\]\s+Size: (0x[0-9a-f]+)',stack)}
   for name,code in functions(gzip.decompress((p/f'{i}.o.gz').read_bytes())):
    instructions=[code[n:n+8] for n in range(0,len(code),8)]
    bodies.append(dict(attempt=attempt,object=i,name=name,slots=len(code)//8,stack_bytes=stackSizes[name],static_memory_loads=sum((b[0]&7)==1 and (b[0]&0xe0)==0x60 for b in instructions),static_memory_stores=sum((b[0]&7) in [2,3] and (b[0]&0xe0)==0x60 for b in instructions),raw=(p/f'{i}.o.gz').as_posix()))
   btfs.extend(dict(attempt=attempt,object=i,**r) for r in csv.DictReader(read(p/f'{i}-btf.csv.gz').splitlines()))
 table(out,'admission.csv',admissions);table(out,'named-checks.csv',named);table(out,'functions.csv',bodies);table(out,'btf.csv',btfs);table(out,'diagnostics.csv',diagnostics)
 # The last native instrumentation repair does not change any stock object.
 identical=[]
 for i in range(4):
  baseline=raw/'attempt-2' if published and i==0 else stock
  assert gzip.decompress((baseline/f'{i}.o.gz').read_bytes())==gzip.decompress((final/f'{i}.o.gz').read_bytes())
  identical.append(dict(object=i,identical=1,left=(baseline/f'{i}.o.gz').as_posix(),right=(final/f'{i}.o.gz').as_posix()))
 if published:table(out,'unchanged-stock-objects.csv',identical)
 shape=list(csv.DictReader(read(final/'native-1-shape.log.gz').splitlines()[1:]));table(out,'state.csv',shape)
 guests=[]
 for attempt,p,labels in [(2,raw/'attempt-2',['native','stock']),(3,stock,['native','stock']),(4,raw/'attempt-4',['native']),(5,final,['native'])] if published else [(0,raw,['native','stock'])]:
  for label in labels:
   serial=read(p/(label+'-serial.log.gz'));args=json.loads(read(p/(label+'-qemu-command.json.gz')));assert 'PROTO_COMPLETE' in serial
   uname=re.search(r'Linux \(none\)[^\r\n]+',serial);assert uname
   guests.append(dict(attempt=attempt,guest=label,uname=uname[0],vcpus=args[args.index('-smp')+1],memory_mib=args[args.index('-m')+1],kvm=int('-enable-kvm' in args),image=args[args.index('-kernel')+1],completed_loads=(3 if attempt==3 else 4) if label=='stock' else 0,native_cases=6348 if label=='native' else 0,bpf_entry_executions=0,raw=(p/(label+'-serial.log.gz')).as_posix()))
 table(out,'guests.csv',guests)
 attempts=[dict(stage='preflight',execution='host_build',rc=1,result='Twine needs explicit .str() for DI member name',raw=(raw/'preflight-build.log.gz').as_posix()),dict(stage='initial',execution='host_orchestration',rc=1,result='old WK raw removed; use prior committed-prototype saved selected row',raw=(raw/'initial-run.log.gz').as_posix()),dict(stage='attempt-1',execution='host_transform',rc=9,result='outer PHI demotion loads do not dominate inner-header resume',raw=(raw/'attempt-1/native-1-shape.log.gz').as_posix()),dict(stage='attempt-2',execution='KVM',rc=0,result='6348 native matches; original loop reject; three nullable state rejects',raw=(raw/'attempt-2/completion.json.gz').as_posix()),dict(stage='attempt-3',execution='KVM',rc=0,result='6348 native matches, six mutations, three admitted compiled steps',raw=(stock/'completion.json.gz').as_posix()),dict(stage='attempt-4',execution='KVM',rc=0,result='remove native observer purity promises; matches unchanged; BPF objects byte-identical',raw=(raw/'attempt-4/completion.json.gz').as_posix()),dict(stage='attempt-5',execution='KVM',rc=0,result='resume from a different allocation after every pending return; all checks pass',raw=(final/'completion.json.gz').as_posix())]
 if not published:attempts=[dict(stage='reproduction',execution='KVM',rc=0,result='6348 native checks, six mutations, four stock load verdicts',raw=(raw/'completion.json.gz').as_posix())]
 table(out,'attempts.csv',attempts)
 wk=json.loads(read(final/'wk-row.json.gz'));fields=['function','id','instructions','load_instructions','rc','errno','own_body_verdict','verifier_message','compilation_cache_key'];table(out,'wk.csv',[{f:wk[f] for f in fields}])
 print(json.dumps(dict(summary=summary,admission=admissions,functions=[r for r in bodies if r['attempt']==3],csv_bytes=sum(p.stat().st_size for p in out.glob('*.csv'))),indent=2))
def main():
 p=argparse.ArgumentParser();p.add_argument('--raw',type=Path,required=True);p.add_argument('--out',type=Path,default=HERE);a=p.parse_args();a.out.mkdir(exist_ok=True);extract(a.raw,a.out)
if __name__=='__main__':main()
