#!/usr/bin/env python3
"""Report completed load verdicts; keep interrupted transport separate."""
import argparse,csv,gzip,json,re,struct
from pathlib import Path
HERE=Path(__file__).resolve().parent
def read(p):return gzip.decompress(p.read_bytes()).decode()
def table(out,name,rows):
 with (out/name).open('w',newline='') as f:
  w=csv.DictWriter(f,fieldnames=list(rows[0]),lineterminator='\n');w.writeheader();w.writerows(rows)
 assert (out/name).stat().st_size<=1_000_000
def root_bytes(blob,root):
 offset=struct.unpack_from('<Q',blob,40)[0];stride,count=struct.unpack_from('<HH',blob,58)
 sections=[struct.unpack_from('<IIQQQQIIQQ',blob,offset+i*stride) for i in range(count)]
 for section in sections:
  if section[1]!=2:continue
  strings=sections[section[6]];names=blob[strings[4]:strings[4]+strings[5]]
  for n in range(section[5]//section[9]):
   sym=struct.unpack_from('<IBBHQQ',blob,section[4]+n*section[9])
   if names[sym[0]:].split(b'\0',1)[0].decode()==root:
    code=sections[sym[3]];return blob[code[4]+sym[4]:code[4]+sym[4]+sym[5]]
 raise ValueError(root)
def extract(raw,out):
 completion=json.loads(read(raw/'completion.json.gz'))
 assert completion['completed_loads']==10
 variants=json.loads(read(raw/'variants.json.gz'));admissions=[];btfs=[];shapes=[]
 original=root_bytes(gzip.decompress((raw/'0.o.gz').read_bytes()),'memcmp')
 for v in variants:
  i=v['object'];record=json.loads(read(raw/f'loads/{i}.json.gz'));log=read(raw/f'loads/{i}.verifier.gz')
  btf=list(csv.DictReader(read(raw/f'{i}-btf.csv.gz').splitlines()))
  btfs.extend(dict(object=i,**row) for row in btf)
  root=next(row for row in btf if row['name']=='__wk_btf_6d656d636d70')
  assert int(root['linkage'])==(v['linkage']=='global')
  stats=re.findall(r'processed (\d+) insns.*?max_states_per_insn (\d+) total_states (\d+) peak_states (\d+) mark_read (\d+)',log)
  assert stats
  processed,maximum,total,peak,mark=map(int,stats[-1])
  verdict='admitted' if record['rc']==0 else 'jump_complexity' if 'sequence of 8193 jumps' in log else 'infinite_loop' if 'infinite loop detected' in log else 'instruction_limit' if 'processed 1000001' in log else 'other'
  error=next((line.strip() for line in log.splitlines() if 'too complex' in line or 'infinite loop detected' in line),'')
  body=root_bytes(gzip.decompress((raw/f'{i}.o.gz').read_bytes()),'memcmp')
  stack=re.search(r'Functions: \[memcmp\]\s+Size: (0x[0-9a-f]+)',read(raw/f'{i}-stack.log.gz'))
  assert stack
  admissions.append(dict(**v,body_slots=len(body)//8,stack_bytes=int(stack[1],16),**record,processed=processed,max_states_per_insn=maximum,total_states=total,peak_states=peak,mark_read=mark,verdict=verdict,message=error,root_independent_check=int('Validating '+root['name']+'()' in log),root_independent_safe=int("('"+root['name']+"') is safe for any args" in log),body_identical_to_original=int(body==original),log_bytes=len(log.encode()),raw=(raw/f'loads/{i}.verifier.gz').as_posix()))
  report=read(raw/f'{i}-shape.log.gz').split('\n',1)[1]
  row=next(csv.DictReader(report.splitlines()));shapes.append(dict(object=i,**row))
 table(out,'admission.csv',admissions);table(out,'btf.csv',btfs);table(out,'shape.csv',shapes)
 guests=[];attempts=[]
 for label,serial,command,completed in [('initial','interrupted-stock-serial.log.gz','stock-qemu-command.json.gz',False),('second','interrupted-second-serial.log.gz','stock-retry-qemu-command.json.gz',False),('final',completion['label']+'-serial.log.gz',completion['label']+'-qemu-command.json.gz',True)]:
  if not (raw/serial).exists():continue
  text=read(raw/serial);args=json.loads(read(raw/command));uname=re.search(r'Linux \(none\)[^\r\n]+',text)
  assert uname
  if completed:assert 'PROTO_COMPLETE' in text
  guests.append(dict(attempt=label,uname=uname[0],vcpus=args[args.index('-smp')+1],memory_mib=args[args.index('-m')+1],kvm=int('-enable-kvm' in args),image=args[args.index('-kernel')+1],completed_bundle=int(completed),raw=(raw/serial).as_posix()))
  attempts.append(dict(attempt=label,stage='completed ten-load bundle' if completed else 'interrupted startup' if label=='initial' else 'interrupted result transfer',complete_triplets=10 if completed else 0,recovered_json_results=1 if label=='second' else 10 if completed else 0,load_commands_returned=10 if 'PROTO_RESULTS_BEGIN' in text else 'unknown',result_transport_began=int('PROTO_RESULTS_BEGIN' in text),bpf_entry_executions=0,cause='completed' if completed else 'runner and qemu absent; termination cause unobserved',raw=(raw/serial).as_posix()))
 table(out,'guests.csv',guests);table(out,'attempts.csv',attempts)
 partial=raw/'interrupted-second-members/9.json.gz'
 if partial.exists():
  table(out,'partial.csv',[dict(attempt='second',object=9,**json.loads(read(partial)),verifier_statistics='unavailable',raw=partial.as_posix())])
 wk=json.loads(read(raw/'wk-row.json.gz'));fields=['function','id','instructions','load_instructions','rc','errno','own_body_verdict','verifier_message','load_verifier_message','verdict_cache_measurement_limit','compilation_cache_key','verdict_cache_key']
 table(out,'wk.csv',[{f:wk[f] for f in fields}])
 print(json.dumps(admissions,indent=2));print('CSV bytes:',sum(p.stat().st_size for p in out.glob('*.csv')))
def main():
 p=argparse.ArgumentParser();p.add_argument('--raw',type=Path,required=True);p.add_argument('--out',type=Path,default=HERE);a=p.parse_args();a.out.mkdir(exist_ok=True);extract(a.raw,a.out)
if __name__=='__main__':main()
