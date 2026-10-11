#!/usr/bin/env python3
"""Small extracts from selected caller/callee cuts; no execution or whole image."""
import argparse,csv,gzip,json,re,struct
from pathlib import Path
HERE=Path(__file__).resolve().parent
def read(p):return gzip.decompress(p.read_bytes()).decode()
def table(out,name,rows):
 if not rows:return
 with (out/name).open('w',newline='') as f:
  writer=csv.DictWriter(f,fieldnames=list(rows[0]),lineterminator='\n');writer.writeheader();writer.writerows(rows)
 assert (out/name).stat().st_size<=1_000_000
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
def decoded(name):return bytes.fromhex(name[9:]).decode() if name.startswith('__wk_btf_') else name
def extract(raw,out):
 published=(raw/'attempt-3').exists();final=raw/'attempt-3' if published else raw
 runs=[raw/f'attempt-{i}' for i in [1,2,3]] if published else [raw]
 cases=list(csv.DictReader(read(final/'native/0.csv.gz').splitlines()))
 assert len(cases)==6720 and read(final/'native/0.rc.gz').strip()=='0'
 assert all(r['correct']==r['trace_equal']=='1' for r in cases)
 table(out,'native-cases.csv',cases)
 summary=[]
 for q in [1,4,16]:
  g=[r for r in cases if int(r['quantum'])==q]
  summary.append(dict(quantum=q,cases=len(g),answer_errors=sum(r['correct']!='1' for r in g),trace_errors=sum(r['trace_equal']!='1' for r in g),true_results=sum(r['answer']=='1' for r in g),pending_cases=sum(int(r['pending'])>0 for r in g),pending=sum(int(r['pending']) for r in g),caller_pending=sum(int(r['caller_pending']) for r in g),callee_pending=sum(int(r['callee_pending']) for r in g),max_calls=max(int(r['calls']) for r in g),source_reads=sum(int(r['source_reads']) for r in g),max_reads=max(int(r['source_reads']) for r in g),pending_as_false_wrong=sum(int(r['pending_as_false_wrong']) for r in g),relocation_errors=sum(int(r['relocation_errors']) for r in g),done_errors=sum(r['done_stable']!='1' for r in g),invalid_errors=sum(r['invalid_stable']!='1' for r in g),null_errors=sum(r['null_checked']!='1' for r in g),canary_errors=sum(r['canary_ok']!='1' for r in g),raw=(final/'native/0.csv.gz').as_posix()))
 table(out,'native-summary.csv',summary)
 commands=[];attempts=[];state=[];phases=[]
 for p in runs:
  for path in sorted(p.glob('*.log.gz')):
   text=read(path);first=text.split('\n',1)[0]
   if not first.startswith('{'):continue
   command=json.loads(first)
   if 'rc' not in command:continue
   commands.append(dict(attempt=p.name,command=path.name,rc=command['rc'],argv=json.dumps(command['argv']),raw=path.as_posix()))
  for name in ['native-1-shape','1-shape','2-shape']:
   path=p/(name+'.log.gz')
   if not path.exists():continue
   lines=read(path).splitlines()[1:]
   state.append(dict(attempt=p.name,command=name,**next(csv.DictReader(lines[:2])),raw=path.as_posix()))
   for line in lines[2:]:
    tag,phase,origin=line.split(',');assert tag=='phase'
    phases.append(dict(attempt=p.name,command=name,phase=phase,origin=decoded(origin),raw=path.as_posix()))
  if (p/'completion.json.gz').exists():
   attempts.append(dict(attempt=p.name,execution='KVM',rc=0,result='6720 native matches; two rejected and three admitted stock loads',raw=(p/'completion.json.gz').as_posix()))
  elif (p/'1-codegen.log.gz').exists():
   attempts.append(dict(attempt=p.name,execution='host only',rc=1,result='caller-only static argument array outside first entry: unsupported dynamic stack allocation',raw=(p/'1-codegen.log.gz').as_posix()))
  else:
   attempts.append(dict(attempt=p.name,execution='host only',rc=1,result='phase report parser did not decode debug origin names; no KVM',raw=(raw/'attempt-1-launch.log.gz').as_posix()))
 table(out,'commands.csv',commands);table(out,'attempts.csv',attempts);table(out,'state.csv',state);table(out,'phases.csv',phases)
 admissions=[];bodies=[];named=[];diagnostics=[];btfs=[]
 variants=json.loads(read(final/'variants.json.gz'))
 for variant in variants:
  i=variant['object'];path=final/f'loads/{i}.json.gz'
  if not path.exists():continue
  record=json.loads(read(path));log=read(final/f'loads/{i}.verifier.gz')
  processed,maximum,total,peak,mark=map(int,re.search(r'processed (\d+) insns .*?max_states_per_insn (\d+) total_states (\d+) peak_states (\d+) mark_read (\d+)',log).groups())
  jump=re.search(r'The sequence of (\d+) jumps is too complex\.',log)
  admissions.append(dict(variant=variant['kind'],object=i,quantum=variant['quantum'],log_level=4 if i<2 else 2,**record,processed=processed,max_states_per_insn=maximum,total_states=total,peak_states=peak,mark_read=mark,jumps=int(jump[1]) if jump else '',verdict='admitted' if record['rc']==0 else 'rejected',message=jump[0] if jump else '',raw=(final/f'loads/{i}.verifier.gz').as_posix()))
  starts=re.findall(r'Validating ([^()]+)\(\) func#(\d+)',log);successes={(name,n) for n,name in re.findall(r"Func#(\d+) \('([^']+)'\) is safe for any args",log)}
  for name,n in starts:named.append(dict(object=i,name=decoded(name),number=n,independent_safe=int((name,n) in successes),raw=(final/f'loads/{i}.verifier.gz').as_posix()))
  for line in log.splitlines():
   if 'arg#' in line:diagnostics.append(dict(object=i,message=line.strip(),raw=(final/f'loads/{i}.verifier.gz').as_posix()))
  sizes={name:int(size,16) for name,size in re.findall(r'Functions: \[([^\]]+)\]\s+Size: (0x[0-9a-f]+)',read(final/f'{i}-stack.log.gz'))}
  for name,code in functions(gzip.decompress((final/f'{i}.o.gz').read_bytes())):
   insns=[code[n:n+8] for n in range(0,len(code),8)]
   bodies.append(dict(object=i,name=name,slots=len(code)//8,stack_bytes=sizes[name],static_memory_loads=sum((b[0]&7)==1 and (b[0]&0xe0)==0x60 for b in insns),static_memory_stores=sum((b[0]&7) in [2,3] and (b[0]&0xe0)==0x60 for b in insns),raw=(final/f'{i}.o.gz').as_posix()))
  btfs.extend(dict(object=i,**r) for r in csv.DictReader(read(final/f'{i}-btf.csv.gz').splitlines()))
 table(out,'admission.csv',admissions);table(out,'functions.csv',bodies);table(out,'named-checks.csv',named);table(out,'diagnostics.csv',diagnostics);table(out,'btf.csv',btfs)
 table(out,'layout.csv',list(csv.DictReader(read(final/'layout.csv.gz').splitlines())))
 guests=[]
 for label,loads in [('native',0),('original',2),('stock',3)]:
  path=final/(label+'-serial.log.gz')
  if not path.exists():continue
  serial=read(path);args=json.loads(read(final/(label+'-qemu-command.json.gz')));assert 'PROTO_COMPLETE' in serial
  guests.append(dict(guest=label,uname=re.search(r'Linux \(none\)[^\r\n]+',serial)[0],kvm=int('-enable-kvm' in args),vcpus=args[args.index('-smp')+1],memory_mib=args[args.index('-m')+1],image=args[args.index('-kernel')+1],loads=loads,native_cases=6720 if label=='native' else 0,bpf_entry_executions=0,raw=path.as_posix()))
 table(out,'guests.csv',guests)
 table(out,'arguments.csv',[dict(slot=i,offset=i*8,value=value) for i,value in enumerate(['order (u32)','highest zone (i32)','encoded first zone address','phase: 0 fresh;1 zone;2 CPU;3 order;4 migration;5 complete','answer valid only with status 1'])])
 profiles=[]
 for i in range(10):
  profiles.append(dict(profile=i,populated_mask=[0,1,2,4][i] if i<4 else 7,global_counter_0='0' if i==4 else '4096;0;0' if i==5 else '0;4096;0' if i==6 else '0;0;4096' if i==7 else '150' if i==8 else '-1' if i==9 else '4096',global_counter_1=512 if i==8 else 0,drift=512 if i>=8 else 0,cpu_counter_0=20 if i==8 else -2 if i==9 else 0,cpu_counter_1=-3,nonempty_order=1 if i==5 else 5 if i==6 else 10,nonempty_migration_type=0,mark=128,boost=0,highatomic=5,reserve='0;64;128',raw=(final/'native.cpp.gz').as_posix()))
 table(out,'profiles.csv',profiles)
 size=sum(p.stat().st_size for p in out.glob('*.csv'));assert size<=1_000_000
 print(json.dumps(dict(summary=summary,admission=admissions,functions=[r for r in bodies if r['name'] in ['pgdat_balanced','__zone_watermark_ok','pgdat_step','pgdat_group_4','pgdat_group_16']],csv_bytes=size),indent=2))
def main():
 p=argparse.ArgumentParser();p.add_argument('--raw',type=Path,required=True);p.add_argument('--out',type=Path,default=HERE);a=p.parse_args();a.out.mkdir(exist_ok=True);extract(a.raw,a.out)
if __name__=='__main__':main()
