#!/usr/bin/env python3
"""Extract completed native comparisons and stock proof work."""
import argparse,csv,gzip,json,re,struct
from pathlib import Path
HERE=Path(__file__).resolve().parent
def read(p):return gzip.decompress(p.read_bytes()).decode()
def table(out,name,rows):
 with (out/name).open('w',newline='') as f:
  w=csv.DictWriter(f,fieldnames=list(rows[0]),lineterminator='\n');w.writeheader();w.writerows(rows)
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
def extract(raw,out):
 complete=json.loads(read(raw/'completion.json.gz'));assert complete['completed_loads']==4
 rows=list(csv.DictReader(read(raw/'native/0.csv.gz').splitlines()));assert len(rows)==complete['native_cases']
 assert read(raw/'native/0.rc.gz').strip()=='0'
 assert all(r['trace_match']==r['output_match']==r['stable_match']=='1' and r['publish_bad']=='0' for r in rows)
 table(out,'cases.csv',rows)
 metrics=dict(re.findall(r'(\w+)=(\d+)',read(raw/'native/0.libbpf.gz')));assert metrics['bad']==metrics['stable_bad']=='0'
 totals=[dict(metric=k,value=v,raw=(raw/'native/0.libbpf.gz').as_posix()) for k,v in metrics.items()]
 for name,field in [('max_calls','calls'),('max_descents','descents'),('max_events','events')]:
  totals.append(dict(metric=name,value=max(int(r[field]) for r in rows),raw=(raw/'native/0.csv.gz').as_posix()))
 for name,predicate in [('null_with_both_outputs_unchanged',lambda r:r['answer']=='0' and r['output_mask']=='3' and r['parent']==r['slot']=='-1'),
  ('null_with_both_outputs_updated',lambda r:r['answer']=='0' and r['output_mask']=='3' and r['parent']!='-1' and r['slot']!='-1'),
  ('descents_exceed_height',lambda r:int(r['descents'])>int(r['depth']))]:
  totals.append(dict(metric=name,value=sum(predicate(r) for r in rows),raw=(raw/'native/0.csv.gz').as_posix()))
 table(out,'summary.csv',totals)
 admissions=[];btfs=[];shapes=[];name='__radix_tree_lookup'
 original=body(gzip.decompress((raw/'0.o.gz').read_bytes()),name)
 for v in json.loads(read(raw/'variants.json.gz')):
  i=v['object'];record=json.loads(read(raw/f'loads/{i}.json.gz'));log=read(raw/f'loads/{i}.verifier.gz')
  stats=re.findall(r'processed (\d+) insns.*?max_states_per_insn (\d+) total_states (\d+) peak_states (\d+) mark_read (\d+)',log);assert stats
  processed,maximum,total,peak,mark=map(int,stats[-1])
  verdict='admitted' if record['rc']==0 else 'infinite_loop' if 'infinite loop detected' in log else 'jump_complexity' if 'sequence of 8193 jumps' in log else 'scalar_memory_access' if "invalid mem access 'scalar'" in log else 'other'
  error=next((line.strip() for line in log.splitlines() if 'too complex' in line or 'infinite loop detected' in line or "invalid mem access 'scalar'" in line),'')
  btf=list(csv.DictReader(read(raw/f'{i}-btf.csv.gz').splitlines()));btfs.extend(dict(object=i,**r) for r in btf)
  code=body(gzip.decompress((raw/f'{i}.o.gz').read_bytes()),name)
  stack=re.search(r'Functions: \[__radix_tree_lookup\]\s+Size: (0x[0-9a-f]+)',read(raw/f'{i}-stack.log.gz'));assert stack
  admissions.append(dict(**v,body_slots=len(code)//8,stack_bytes=int(stack[1],16),body_identical_to_original=int(code==original),**record,processed=processed,max_states_per_insn=maximum,total_states=total,peak_states=peak,mark_read=mark,verdict=verdict,message=error,static_type_tag_unsupported=int('type tag is not supported in static functions' in log),root_independent_check=int('Validating __wk_btf_5f5f72616469785f747265655f6c6f6f6b7570()' in log),raw=(raw/f'loads/{i}.verifier.gz').as_posix()))
  loops=re.findall(r'Loop at depth (\d+)',read(raw/f'{i}-loops.log.gz'))
  shapes.append(dict(object=i,shape=v['shape'],natural_loops=len(loops),maximum_nesting=max(map(int,loops)),partial_unroll_result='1' if i>=2 else 'not applied',raw=(raw/f'{i}-loops.log.gz').as_posix()))
 table(out,'admission.csv',admissions);table(out,'btf.csv',btfs);table(out,'shape.csv',shapes)
 guests=[]
 for label in ['native','stock']:
  serial=read(raw/(label+'-serial.log.gz'));args=json.loads(read(raw/(label+'-qemu-command.json.gz')));assert 'PROTO_COMPLETE' in serial
  uname=re.search(r'Linux \(none\)[^\r\n]+',serial);assert uname
  guests.append(dict(guest=label,uname=uname[0],vcpus=args[args.index('-smp')+1],memory_mib=args[args.index('-m')+1],kvm=int('-enable-kvm' in args),image=args[args.index('-kernel')+1],completed_loads=4 if label=='stock' else 0,native_comparisons=len(rows) if label=='native' else 0,bpf_entry_executions=0,raw=(raw/(label+'-serial.log.gz')).as_posix()))
 table(out,'guests.csv',guests)
 wk=json.loads(read(raw/'wk-row.json.gz'));fields=['function','id','instructions','load_instructions','rc','errno','own_body_verdict','verifier_message','load_verifier_message','compilation_cache_key']
 table(out,'wk.csv',[{f:wk[f] for f in fields}])
 layout=list(csv.DictReader(read(raw/'native-shape.log.gz').split('\n',1)[1].splitlines()))[0]
 assert layout==dict(root_bytes='16',head_offset='8',node_bytes='576',slots_offset='40',shift_offset='0')
 table(out,'layout.csv',[dict(**layout,raw=(raw/'native-shape.log.gz').as_posix())])
 print(json.dumps(dict(metrics=metrics,summary=totals,admission=admissions,csv_bytes=sum(p.stat().st_size for p in out.glob('*.csv'))),indent=2))
def main():
 p=argparse.ArgumentParser();p.add_argument('--raw',type=Path,required=True);p.add_argument('--out',type=Path,default=HERE);a=p.parse_args();a.out.mkdir(exist_ok=True);extract(a.raw,a.out)
if __name__=='__main__':main()
