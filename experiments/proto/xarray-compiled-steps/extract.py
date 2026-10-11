#!/usr/bin/env python3
"""Extract the actual saved XArray cuts, including failed controls."""
import argparse,csv,gzip,importlib.util,json,re
from pathlib import Path
HERE=Path(__file__).resolve().parent
spec=importlib.util.spec_from_file_location('counts',HERE.parent/'zone-compiled-steps/extract.py');counts=importlib.util.module_from_spec(spec);spec.loader.exec_module(counts)
def read(p):return gzip.decompress(p.read_bytes()).decode()
def table(out,name,rows):
 with (out/name).open('w',newline='') as f:
  w=csv.DictWriter(f,fieldnames=list(rows[0]),lineterminator='\n');w.writeheader();w.writerows(rows)
 assert (out/name).stat().st_size<=1_000_000
 return rows
def extract(raw,out):
 published=(raw/'attempt-3').exists();final=raw/'attempt-3' if published else raw;loaded=raw/'attempt-2' if published else raw
 runs=[(str(i),raw/f'attempt-{i}') for i in [1,2,3]] if published else [('reproduction',raw)]
 summary=[];guests=[]
 for stage,p in runs:
  rows=list(csv.DictReader(read(p/'native/0.csv.gz').splitlines()));assert len(rows)==4320
  for q in [1,4,16]:
   group=[r for r in rows if int(r['quantum'])==q]
   summary.append(dict(attempt=stage,quantum=q,cases=len(group),answer_cursor_errors=sum(r['correct']!='1' for r in group),reference_errors=sum(r['reference_equal']!='1' for r in group),trace_errors=sum(r['trace_equal']!='1' for r in group),pending=sum(int(r['pending']) for r in group),max_calls=max(int(r['calls']) for r in group),max_events=max(int(r['source_reads']) for r in group),source_events=sum(int(r['source_reads']) for r in group),pending_eventual_value=sum(int(r['pending'])>0 and r['answer']!='0' for r in group),completed_null_valid_node=sum(r['answer']=='0' and r['node_kind']=='4' for r in group),wrong_answers_cursors=sum(r['wrong_diff']=='1' for r in group),wrong_unfinished=sum(r['wrong_complete']!='1' for r in group),control_errors=sum(r[k]!='1' for r in group for k in ['done_stable','invalid_stable','canary_ok']),relocation_errors=sum(int(r['relocation_errors']) for r in group),guest_rc=int(read(p/'native/0.rc.gz')),raw=(p/'native/0.csv.gz').as_posix()))
  for label in ['native','original','stock','stock-final']:
   serial=p/(label+'-serial.log.gz')
   if not serial.exists():continue
   s=read(serial);assert 'PROTO_COMPLETE' in s;args=json.loads(read(p/(label+'-qemu-command.json.gz')))
   guests.append(dict(attempt=stage,guest=label,uname=re.search(r'Linux \(none\)[^\r\n]+',s)[0],vcpus=args[args.index('-smp')+1],memory_mib=args[args.index('-m')+1],kvm=int('-enable-kvm' in args),image=args[args.index('-kernel')+1],native_cases=4320 if label=='native' else 0,loads=1 if label in ['original','stock-final'] else 4 if label=='stock' else 0,bpf_entry_executions=0,raw=serial.as_posix()))
 table(out,'summary.csv',summary);table(out,'guests.csv',guests)
 rows=list(csv.DictReader(read(final/'native/0.csv.gz').splitlines()));assert all(r[k]=='1' for r in rows for k in ['correct','reference_equal','trace_equal','null_checked']);assert read(final/'native/0.rc.gz').strip()=='0'
 table(out,'cases.csv',rows)
 matrix=[]
 for shape in range(8):
  for q in [1,4,16]:
   group=[r for r in rows if int(r['shape'])==shape and int(r['quantum'])==q]
   matrix.append(dict(shape=shape,quantum=q,cases=len(group),errors=sum(r['correct']!='1' or r['trace_equal']!='1' or r['reference_equal']!='1' for r in group),pending=sum(int(r['pending']) for r in group),max_calls=max(int(r['calls']) for r in group),source_events=sum(int(r['source_reads']) for r in group),wrong_answers_cursors=sum(r['wrong_diff']=='1' for r in group),completed_null_valid_node=sum(r['answer']=='0' and r['node_kind']=='4' for r in group)))
 table(out,'matrix.csv',matrix)
 admissions=[];named=[];bodies=[];btfs=[];diagnostics=[]
 variants=json.loads(read(loaded/'variants.json.gz'))
 loadruns=[('2',loaded,'loads',range(5)),('3',final,'final-loads',[2])] if published else [('reproduction',loaded,'loads',range(5))]
 for stage,p,folder,ids in loadruns:
  for i in ids:
   record=json.loads(read(p/f'{folder}/{i}.json.gz'));log=read(p/f'{folder}/{i}.verifier.gz')
   stat=re.findall(r'processed (\d+) insns.*?max_states_per_insn (\d+) total_states (\d+) peak_states (\d+) mark_read (\d+)',log)[-1]
   processed,maximum,total,peak,mark=map(int,stat)
   message=next((l.strip() for l in log.splitlines() if 'infinite loop' in l or 'invalid mem access' in l),'')
   admissions.append(dict(attempt=stage,object=i,kind=variants[i]['kind'],quantum=variants[i]['quantum'],log_level=4 if i==0 else 2,**record,processed=processed,max_states_per_insn=maximum,total_states=total,peak_states=peak,mark_read=mark,verdict='admitted' if record['rc']==0 else 'infinite_loop' if 'infinite loop' in log else 'scalar_cursor_address' if "invalid mem access 'scalar'" in log else 'other',message=message,raw=(p/f'{folder}/{i}.verifier.gz').as_posix()))
   starts=re.findall(r'Validating ([^()]+)\(\) func#(\d+)',log);safe={(name,n) for n,name in re.findall(r"Func#(\d+) \('([^']+)'\) is safe for any args",log)}
   for name,n in starts:named.append(dict(attempt=stage,object=i,name=name,number=n,independent_safe=int((name,n) in safe),raw=(p/f'{folder}/{i}.verifier.gz').as_posix()))
   for line in log.splitlines():
    if 'arg#' in line:diagnostics.append(dict(attempt=stage,object=i,message=line.strip(),raw=(p/f'{folder}/{i}.verifier.gz').as_posix()))
   stack=read(p/f'{i}-stack.log.gz');sizes={name:int(size,16) for name,size in re.findall(r'Functions: \[([^\]]+)\]\s+Size: (0x[0-9a-f]+)',stack)}
   for name,code in counts.functions(gzip.decompress((p/f'{i}.o.gz').read_bytes())):
    insns=[code[n:n+8] for n in range(0,len(code),8)]
    bodies.append(dict(attempt=stage,object=i,name=name,slots=len(code)//8,stack_bytes=sizes[name],static_memory_loads=sum((b[0]&7)==1 and (b[0]&0xe0)==0x60 for b in insns),static_memory_stores=sum((b[0]&7) in [2,3] and (b[0]&0xe0)==0x60 for b in insns),raw=(p/f'{i}.o.gz').as_posix()))
   btfs.extend(dict(attempt=stage,object=i,**r) for r in csv.DictReader(read(p/f'{i}-btf.csv.gz').splitlines()))
 table(out,'admission.csv',admissions);table(out,'named-checks.csv',named);table(out,'functions.csv',bodies);table(out,'btf.csv',btfs);table(out,'diagnostics.csv',diagnostics)
 states=[]
 for i in range(1,5):states.extend(dict(object=i,**r,raw=(loaded/f'{i}-shape.log.gz').as_posix()) for r in csv.DictReader(read(loaded/f'{i}-shape.log.gz').splitlines()[1:]))
 table(out,'state.csv',states);table(out,'layout.csv',list(csv.DictReader(read(final/'layout.csv.gz').splitlines())))
 if published:
  equality=[]
  for i in range(5):
   left=gzip.decompress((loaded/f'{i}.o.gz').read_bytes());right=gzip.decompress((final/f'{i}.o.gz').read_bytes())
   equality.append(dict(object=i,whole_object_equal=int(left==right),function_bytes_equal=int(counts.functions(left)==counts.functions(right)),left=(loaded/f'{i}.o.gz').as_posix(),right=(final/f'{i}.o.gz').as_posix()))
  table(out,'code-comparison.csv',equality)
  attempts=[dict(attempt=1,result='4320 answers and cursors match; cursor-copy addresses cause 4320 trace errors; no loads',raw=(raw/'attempt-1/native/0.csv.gz').as_posix()),dict(attempt=2,result='4320 matches after field-relative observation and stores; five stock verdicts; positioned out-of-range fixture corrected next',raw=(raw/'attempt-2/completion.json.gz').as_posix()),dict(attempt=3,result='4320 corrected-position native matches; function bytes unchanged; single-step BTF differs; final object loaded separately',raw=(raw/'attempt-3/completion.json.gz').as_posix())]
  attempts.append(dict(attempt='initial extraction',result='whole-object equality assertion failed: single-step BTF differed; retain and load final single-step object',raw=(raw/'extract-initial.log.gz').as_posix()))
  table(out,'attempts.csv',attempts)
 table(out,'shapes.csv',[dict(shape=i,name=name,levels=0 if i<3 else 1 if i<5 else 2,contents=content) for i,(name,content) in enumerate([('empty','no head'),('marked head','value at zero; marks 0 and 1'),('unmarked head','value at zero; no marks'),('single leaf','value at slot zero'),('dense leaf','all 64 slots contain values'),('sparse two-level','leaves at root slots 0 1 63; values at leaf slots 1 7 31 63'),('boundary two-level','leaves at root slots 0 1 63; values at leaf slots 0 63'),('track free','sparse two-level; free mark 0 for every empty slot')])])
 print(json.dumps(dict(summary=summary[-3:],admission=admissions,functions=[r for r in bodies if r['name'] in ['xas_find_marked','xarray_step','xarray_group_4','xarray_group_16']],csv_bytes=sum(p.stat().st_size for p in out.glob('*.csv'))),indent=2))
def main():
 p=argparse.ArgumentParser();p.add_argument('--raw',type=Path,required=True);p.add_argument('--out',type=Path,default=HERE);a=p.parse_args();a.out.mkdir(exist_ok=True);extract(a.raw,a.out)
if __name__=='__main__':main()
