#!/usr/bin/env python3
"""Extract saved allocation-loop cuts and their failed scalar-reload control."""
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
def summarize(rows,stage,raw):
 answer=[]
 for q in [1,4,16]:
  group=[r for r in rows if int(r['quantum'])==q]
  answer.append(dict(stage=stage,quantum=q,cases=len(group),answer_errors=sum(r['correct']!='1' for r in group),read_trace_errors=sum(r['trace_equal']!='1' for r in group),pending=sum(int(r['pending']) for r in group),outer_pending=sum(int(r['outer_pending']) for r in group),inner_pending=sum(int(r['inner_pending']) for r in group),pending_eventual_true=sum(int(r['pending'])>0 and r['answer']=='1' for r in group),true_results=sum(r['answer']=='1' for r in group),max_calls=max(int(r['calls']) for r in group),max_reads=max(int(r['source_reads']) for r in group),source_reads=sum(int(r['source_reads']) for r in group),done_errors=sum(r['done_stable']!='1' for r in group),invalid_errors=sum(r['invalid_stable']!='1' for r in group),null_errors=sum(r['null_checked']!='1' for r in group),canary_errors=sum(r['canary_ok']!='1' for r in group),relocation_errors=sum(int(r['relocation_errors']) for r in group),raw=raw))
 return answer
def extract(raw,out):
 published=(raw/'attempt-2').exists();final=raw/'attempt-2' if published else raw;first=raw/'attempt-1' if published else raw
 rows=list(csv.DictReader(read(final/'native/0.csv.gz').splitlines()));assert len(rows)==45864 and all(r['correct']=='1' for r in rows) and read(final/'native/0.rc.gz').strip()=='0'
 # All cases remain in compressed raw; commit small extracts and complete
 # matrix counts rather than three large, mostly repetitive case tables.
 for q in [1,4,16]:table(out,f'samples-{q}.csv',[r for r in rows if int(r['quantum'])==q and (r['correct']!='1' or r['class']=='0' and r['flags'] in ['0','568'] and r['pair']=='2')])
 matrix=[]
 for pattern in range(14):
  for order in [*range(12),31]:
   for q in [1,4,16]:
    group=[r for r in rows if int(r['pattern'])==pattern and int(r['order'])==order and int(r['quantum'])==q]
    matrix.append(dict(pattern=pattern,order=order,quantum=q,cases=len(group),errors=sum(r['correct']!='1' for r in group),true_results=sum(r['answer']=='1' for r in group),pending=sum(int(r['pending']) for r in group),outer_pending=sum(int(r['outer_pending']) for r in group),inner_pending=sum(int(r['inner_pending']) for r in group),max_calls=max(int(r['calls']) for r in group),max_reads=max(int(r['source_reads']) for r in group),source_reads=sum(int(r['source_reads']) for r in group)))
 table(out,'matrix.csv',matrix)
 summary=summarize(rows,'corrected' if published else 'reproduction',(final/'native/0.csv.gz').as_posix())
 if published:
  old=list(csv.DictReader(read(first/'native/0.csv.gz').splitlines()));assert old==rows
  summary+=summarize(old,'scalar spill',(first/'native/0.csv.gz').as_posix())
 table(out,'summary.csv',summary)
 metrics=dict(re.findall(r'(\w+)=(\d+)',read(final/'native/0.libbpf.gz')));assert metrics['errors']=='0' and int(metrics['pending'])==sum(int(r['pending']) for r in rows)
 assert sum(int(r['outer_pending'])+int(r['inner_pending']) for r in rows)==int(metrics['pending'])
 mutations=list(csv.DictReader(read(final/'native/mutations.csv.gz').splitlines()));assert len(mutations)==3 and all(r['correct']=='1' for r in mutations);table(out,'mutations.csv',mutations)
 if published:assert list(csv.DictReader(read(first/'native/mutations.csv.gz').splitlines()))==mutations
 admissions=[];named=[];bodies=[];btfs=[];diagnostics=[]
 runs=[('scalar spill',first,range(4)),('corrected',final,range(1,4))] if published else [('reproduction',raw,range(4))]
 for stage,p,ids in runs:
  for i in ids:
   record=json.loads(read(p/f'loads/{i}.json.gz'));log=read(p/f'loads/{i}.verifier.gz')
   stats=re.findall(r'processed (\d+) insns.*?max_states_per_insn (\d+) total_states (\d+) peak_states (\d+) mark_read (\d+)',log);assert stats
   processed,maximum,total,peak,mark=map(int,stats[-1]);message=next((l.strip() for l in log.splitlines() if 'too complex' in l or 'invalid mem access' in l),'')
   verdict='admitted' if record['rc']==0 else 'jump_sequence' if 'too complex' in log else 'scalar_reload' if "invalid mem access 'scalar'" in log else 'other'
   admissions.append(dict(variant=stage,object=i,quantum=[0,1,4,16][i],log_level=4 if i==0 else 2,**record,processed=processed,max_states_per_insn=maximum,total_states=total,peak_states=peak,mark_read=mark,verdict=verdict,message=message,raw=(p/f'loads/{i}.verifier.gz').as_posix()))
   starts=re.findall(r'Validating ([^()]+)\(\) func#(\d+)',log);successes={(name,number) for number,name in re.findall(r"Func#(\d+) \('([^']+)'\) is safe for any args",log)}
   for name,number in starts:named.append(dict(stage=stage,object=i,name=name,number=number,independent_safe=int((name,number) in successes),raw=(p/f'loads/{i}.verifier.gz').as_posix()))
   for l in log.splitlines():
    if 'arg#' in l:diagnostics.append(dict(stage=stage,object=i,message=l.strip(),raw=(p/f'loads/{i}.verifier.gz').as_posix()))
   stack=read(p/f'{i}-stack.log.gz');sizes={name:int(size,16) for name,size in re.findall(r'Functions: \[([^\]]+)\]\s+Size: (0x[0-9a-f]+)',stack)}
   for name,code in functions(gzip.decompress((p/f'{i}.o.gz').read_bytes())):
    insns=[code[n:n+8] for n in range(0,len(code),8)]
    bodies.append(dict(stage=stage,object=i,name=name,slots=len(code)//8,stack_bytes=sizes[name],static_memory_loads=sum((b[0]&7)==1 and (b[0]&0xe0)==0x60 for b in insns),static_memory_stores=sum((b[0]&7) in [2,3] and (b[0]&0xe0)==0x60 for b in insns),raw=(p/f'{i}.o.gz').as_posix()))
   btfs.extend(dict(stage=stage,object=i,**r) for r in csv.DictReader(read(p/f'{i}-btf.csv.gz').splitlines()))
 table(out,'admission.csv',admissions);table(out,'named-checks.csv',named);table(out,'functions.csv',bodies);table(out,'btf.csv',btfs);table(out,'diagnostics.csv',diagnostics)
 states=[]
 for stage,p in [('scalar spill',first),('corrected',final)] if published else [('reproduction',raw)]:
  states.extend(dict(stage=stage,**r,raw=(p/'native-1-shape.log.gz').as_posix()) for r in csv.DictReader(read(p/'native-1-shape.log.gz').splitlines()[1:]))
 table(out,'state.csv',states);table(out,'layout.csv',list(csv.DictReader(read(final/'layout.csv.gz').splitlines())))
 if published:
  assert gzip.decompress((first/'0.o.gz').read_bytes())==gzip.decompress((final/'0.o.gz').read_bytes())
  table(out,'unchanged-original.csv',[dict(object=0,identical=1,left=(first/'0.o.gz').as_posix(),right=(final/'0.o.gz').as_posix())])
 guests=[]
 runs=[('attempt-1',first,['native','original','stock']),('attempt-2',final,['native','stock'])] if published else [('reproduction',raw,['native','original','stock'])]
 for stage,p,labels in runs:
  for label in labels:
   serial=read(p/(label+'-serial.log.gz'));args=json.loads(read(p/(label+'-qemu-command.json.gz')));assert 'PROTO_COMPLETE' in serial
   uname=re.search(r'Linux \(none\)[^\r\n]+',serial);assert uname
   guests.append(dict(stage=stage,guest=label,uname=uname[0],vcpus=args[args.index('-smp')+1],memory_mib=args[args.index('-m')+1],kvm=int('-enable-kvm' in args),image=args[args.index('-kernel')+1],loads=1 if label=='original' else 3 if label=='stock' else 0,native_cases=45864 if label=='native' else 0,mutation_cases=3 if label=='native' else 0,bpf_entry_executions=0,raw=(p/(label+'-serial.log.gz')).as_posix()))
 table(out,'guests.csv',guests)
 attempts=[dict(stage='attempt-1',execution='KVM',rc=0,result='45864 native matches plus three mutations; original jump-sequence reject; three scalar-pointer reload rejects',raw=(first/'completion.json.gz').as_posix()),dict(stage='attempt-2',execution='KVM',rc=0,result='derive argument-cell address from current record; native data unchanged; three steps admitted',raw=(final/'completion.json.gz').as_posix())] if published else [dict(stage='reproduction',execution='KVM',rc=0,result='45864 native matches plus three mutations; four stock load verdicts',raw=(raw/'completion.json.gz').as_posix())]
 if published:attempts.append(dict(stage='initial extraction',execution='host_report',rc=1,result='report variant stage collided with loader stage key; use variant field',raw=(raw/'extract-initial.log.gz').as_posix()))
 table(out,'attempts.csv',attempts)
 patterns=[dict(pattern=i,nr_free=0 if i==0 else 1,nonempty_order='' if i<2 else [1,5,10][(i-2)//4],nonempty_migrate_type='' if i<2 else (i-2)%4,heads='self-linked except designated nonempty head',raw=(final/'native.cpp.gz').as_posix()) for i in range(14)]
 table(out,'patterns.csv',patterns)
 table(out,'watermark-inputs.csv',[dict(pair=i,mark=mark,free_pages=pages,highatomic_free=5,lowmem_reserve='0;64;128') for i,(mark,pages) in enumerate([(0,-1),(128,128),(128,4096),(0,0)])])
 table(out,'arguments.csv',[dict(slot=i,offset=i*8,value=name) for i,name in enumerate(['order (i32)','mark (i64)','highest_zoneidx (i32)','alloc_flags (i32)','encoded zone address','free_pages (i64)','phase: 0 fresh;1 outer order;2 inner migration;3 complete','answer valid only with status 1'])])
 print(json.dumps(dict(summary=summary[:3],admission=admissions,functions=[r for r in bodies if r['stage']=='corrected' or r['object']==0],csv_bytes=sum(p.stat().st_size for p in out.glob('*.csv'))),indent=2))
def main():
 p=argparse.ArgumentParser();p.add_argument('--raw',type=Path,required=True);p.add_argument('--out',type=Path,default=HERE);a=p.parse_args();a.out.mkdir(exist_ok=True);extract(a.raw,a.out)
if __name__=='__main__':main()
