#!/usr/bin/env python3
"""Extract this selected-function prototype, retaining failed build evidence."""
import argparse,csv,gzip,json,re,struct
from pathlib import Path
HERE=Path(__file__).resolve().parent
def read(p):return gzip.decompress(p.read_bytes()).decode()
def table(out,name,rows):
 with (out/name).open('w',newline='') as f:
  w=csv.DictWriter(f,fieldnames=list(rows[0]),lineterminator='\n');w.writeheader();w.writerows(rows)
 assert (out/name).stat().st_size<=1_000_000
 return rows
def functions(blob):
 offset=struct.unpack_from('<Q',blob,40)[0];stride,count=struct.unpack_from('<HH',blob,58)
 sections=[struct.unpack_from('<IIQQQQIIQQ',blob,offset+i*stride) for i in range(count)];answer=[]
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
 published=(raw/'attempt-3').exists();final=raw/'attempt-3' if published else raw;stock=raw/'attempt-2' if published else raw
 rows=list(csv.DictReader(read(final/'native/0.csv.gz').splitlines()))
 assert len(rows)==120 and all(r['correct']=='1' for r in rows) and read(final/'native/0.rc.gz').strip()=='0'
 table(out,'cases.csv',rows)
 odd=list(csv.DictReader(read(final/'native/permanent-odd.csv.gz').splitlines()));assert len(odd)==3 and all(r['correct']=='1' for r in odd);table(out,'permanent-odd.csv',odd)
 summary=[]
 for q in [1,4,16]:
  group=[r for r in rows if int(r['quantum'])==q]
  summary.append(dict(quantum=q,cases=len(group),answer_errors=sum(r['correct']!='1' for r in group),read_trace_errors=sum(r['trace_equal']!='1' for r in group),pending=sum(int(r['pending']) for r in group),outer_pending=sum(int(r['outer_pending']) for r in group),inner_pending=sum(int(r['inner_pending']) for r in group),pending_eventual_true=sum(int(r['pending'])>0 and r['answer']=='1' for r in group),max_calls=max(int(r['calls']) for r in group),source_reads=sum(int(r['source_reads']) for r in group),wrong_completed=sum(r['wrong_status']=='1' for r in group),wrong_answers=sum(r['wrong_status']=='1' and r['wrong_answer']!=r['source'] for r in group),wrong_traces=sum(r['wrong_trace_equal']!='1' for r in group),done_errors=sum(r['done_stable']!='1' for r in group),invalid_errors=sum(r['invalid_stable']!='1' for r in group),null_errors=sum(r['null_checked']!='1' for r in group),canary_errors=sum(r['canary_ok']!='1' for r in group),relocation_errors=sum(int(r['relocation_errors']) for r in group),raw=(final/'native/0.csv.gz').as_posix()))
 table(out,'summary.csv',summary)
 metrics=dict(re.findall(r'(\w+)=(\d+)',read(final/'native/0.libbpf.gz')))
 assert metrics['errors']=='0' and int(metrics['pending'])==sum(r['pending'] for r in summary) and int(metrics['wrong_answers'])==sum(r['wrong_answers'] for r in summary)
 admissions=[];named=[];bodies=[];btfs=[];diagnostics=[]
 for i,q in enumerate([0,1,4,16]):
  record=json.loads(read(stock/f'loads/{i}.json.gz'));log=read(stock/f'loads/{i}.verifier.gz')
  stats=re.findall(r'processed (\d+) insns.*?max_states_per_insn (\d+) total_states (\d+) peak_states (\d+) mark_read (\d+)',log);assert stats
  processed,maximum,total,peak,mark=map(int,stats[-1]);message=next((l.strip() for l in log.splitlines() if 'infinite loop detected' in l or 'invalid mem access' in l),'')
  admissions.append(dict(object=i,quantum=q,**record,processed=processed,max_states_per_insn=maximum,total_states=total,peak_states=peak,mark_read=mark,verdict='admitted' if record['rc']==0 else 'infinite_loop' if 'infinite loop detected' in log else 'other',message=message,raw=(stock/f'loads/{i}.verifier.gz').as_posix()))
  starts=re.findall(r'Validating ([^()]+)\(\) func#(\d+)',log);successes={(name,number) for number,name in re.findall(r"Func#(\d+) \('([^']+)'\) is safe for any args",log)}
  for name,number in starts:named.append(dict(object=i,name=name,number=number,independent_safe=int((name,number) in successes),raw=(stock/f'loads/{i}.verifier.gz').as_posix()))
  for l in log.splitlines():
   if 'arg#' in l:diagnostics.append(dict(object=i,message=l.strip(),raw=(stock/f'loads/{i}.verifier.gz').as_posix()))
  stack=read(stock/f'{i}-stack.log.gz');sizes={name:int(size,16) for name,size in re.findall(r'Functions: \[([^\]]+)\]\s+Size: (0x[0-9a-f]+)',stack)}
  for name,code in functions(gzip.decompress((stock/f'{i}.o.gz').read_bytes())):
   insns=[code[n:n+8] for n in range(0,len(code),8)]
   bodies.append(dict(object=i,name=name,slots=len(code)//8,stack_bytes=sizes[name],static_memory_loads=sum((b[0]&7)==1 and (b[0]&0xe0)==0x60 for b in insns),static_memory_stores=sum((b[0]&7) in [2,3] and (b[0]&0xe0)==0x60 for b in insns),raw=(stock/f'{i}.o.gz').as_posix()))
  btfs.extend(dict(object=i,**r) for r in csv.DictReader(read(stock/f'{i}-btf.csv.gz').splitlines()))
 table(out,'admission.csv',admissions);table(out,'named-checks.csv',named);table(out,'functions.csv',bodies);table(out,'btf.csv',btfs);table(out,'diagnostics.csv',diagnostics)
 table(out,'state.csv',list(csv.DictReader(read(final/'native-1-shape.log.gz').splitlines()[1:])))
 table(out,'layout.csv',list(csv.DictReader(read(final/'layout.csv.gz').splitlines())))
 scenarios=[('inactive','none',0),('queued','none',1),('running','none',1),('odd inactive','old sequence becomes 2 on sequence read hold+1',0),('odd queued','old sequence becomes 2 on sequence read hold+1',1),('odd running','old sequence becomes 2 on sequence read hold+1',1),('base changes during odd wait','first old-sequence read changes timer.base; old base remains running; old sequence becomes 2 on read hold+1',1),('sequence validation retries','second old-sequence read makes sequence 2 and old base running',1),('base validation retries','second timer.base read selects new running base',1),('queued exit skips validation','first queued-byte read sets queued and changes sequence',1)]
 table(out,'scenarios.csv',[dict(kind=i,initial=name,writer_schedule=event,expected=expected,holds='1;17;65;257',quanta='1;4;16',raw=(final/'native.cpp.gz').as_posix()) for i,(name,event,expected) in enumerate(scenarios)])
 fields=['input timer address','unused reserved cell','phase: 0 fresh;1 outer retry;2 odd wait;3 complete','answer valid only with status 1','captured input timer address','timer pointer','timer queued-byte address','timer base-field address','selected base pointer','selected sequence-field address','outer sequence sample (i32)','inner sequence sample (i32)','sequence PHI (i32)','answer PHI (i1)','sequence PHI reload carried across blocks (i32)']
 table(out,'state-fields.csv',[dict(slot=i,offset=i*8,bytes=8,value=name,raw=(stock/'1.ll.gz').as_posix()) for i,name in enumerate(fields)])
 guests=[]
 runs=[('attempt-2',stock,['native','stock']),('attempt-3',final,['native'])] if published else [('reproduction',raw,['native','stock'])]
 for stage,p,labels in runs:
  completion=json.loads(read(p/'completion.json.gz'));assert completion['bpf_entry_executions']==0
  for label in labels:
   serial=read(p/(label+'-serial.log.gz'));args=json.loads(read(p/(label+'-qemu-command.json.gz')));assert 'PROTO_COMPLETE' in serial
   uname=re.search(r'Linux \(none\)[^\r\n]+',serial);assert uname
   guests.append(dict(stage=stage,guest=label,uname=uname[0],vcpus=args[args.index('-smp')+1],memory_mib=args[args.index('-m')+1],kvm=int('-enable-kvm' in args),image=args[args.index('-kernel')+1],loads=completion['completed_loads'] if label=='stock' else 0,native_cases=120 if label=='native' else 0,permanent_odd_cases=3 if label=='native' else 0,bpf_entry_executions=0,raw=(p/(label+'-serial.log.gz')).as_posix()))
 table(out,'guests.csv',guests)
 if published:
  old=list(csv.DictReader(read(stock/'native/0.csv.gz').splitlines()))
  assert len(old)==len(rows) and all(all(r[k]==s[k] for k in r) for r,s in zip(old,rows))
  table(out,'earlier-cases.csv',old)
  identical=[]
  for i in range(4):
   assert gzip.decompress((stock/f'{i}.o.gz').read_bytes())==gzip.decompress((final/f'{i}.o.gz').read_bytes())
   identical.append(dict(object=i,identical=1,left=(stock/f'{i}.o.gz').as_posix(),right=(final/f'{i}.o.gz').as_posix()))
  table(out,'unchanged-stock-objects.csv',identical)
 attempts=[dict(stage='attempt-1',execution='host_build',rc=1,result='LLVM 18 enum NoModuleLevelChanges does not exist; use LocalChangesOnly for local argument mapping',raw=(raw/'attempt-1/shape-build.log.gz').as_posix()),dict(stage='attempt-2',execution='KVM',rc=0,result='120 native matches; three permanent-odd controls; original rejects; three step loads admitted',raw=(stock/'completion.json.gz').as_posix()),dict(stage='attempt-3',execution='KVM',rc=0,result='report negative-control status and calls; native result unchanged; BPF objects identical',raw=(final/'completion.json.gz').as_posix())] if published else [dict(stage='reproduction',execution='KVM',rc=0,result='120 native matches; three permanent-odd controls; four stock loads',raw=(raw/'completion.json.gz').as_posix())]
 table(out,'attempts.csv',attempts)
 print(json.dumps(dict(summary=summary,admission=admissions,functions=bodies,csv_bytes=sum(p.stat().st_size for p in out.glob('*.csv'))),indent=2))
def main():
 p=argparse.ArgumentParser();p.add_argument('--raw',type=Path,required=True);p.add_argument('--out',type=Path,default=HERE);a=p.parse_args();a.out.mkdir(exist_ok=True);extract(a.raw,a.out)
if __name__=='__main__':main()
