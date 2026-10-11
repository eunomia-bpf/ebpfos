#!/usr/bin/env python3
"""Extract completed KVM tables; no host result substitutes for a guest."""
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
 complete=json.loads(read(raw/'completion.json.gz'));assert complete['completed_loads']==5
 rows=list(csv.DictReader(read(raw/'native/0.csv.gz').splitlines()));assert len(rows)==complete['native_cases']
 assert read(raw/'native/0.rc.gz').strip()=='0';assert all(r['correct']=='1' for r in rows)
 table(out,'cases.csv',rows)
 metrics=dict(re.findall(r'(\w+)=(\d+)',read(raw/'native/0.libbpf.gz')))
 assert int(metrics['rows'])==len(rows) and metrics['bad']=='0'
 totals=[dict(metric=k,value=v,raw=(raw/'native/0.libbpf.gz').as_posix()) for k,v in metrics.items()]
 for name,field in [('max_calls','calls'),('max_actions','actions'),('max_input_length','s_len'),('max_reject_length','r_len')]:
  totals.append(dict(metric=name,value=max(int(r[field]) for r in rows),raw=(raw/'native/0.csv.gz').as_posix()))
 totals.extend([dict(metric='reset_cycles',value=sum(int(r['reset_cycle']) for r in rows),raw=(raw/'native/0.csv.gz').as_posix()),
  dict(metric='inner_pending_returns',value=sum(int(r['inner_cuts']) for r in rows),raw=(raw/'native/0.csv.gz').as_posix()),
  dict(metric='reset_watchdogs',value=sum(r['reset_answer']=='-4' for r in rows),raw=(raw/'native/0.csv.gz').as_posix())])
 table(out,'summary.csv',totals)
 # Same deterministic input construction as the native test, solely for reporting.
 strings=[b'']
 for length in range(1,4):
  for code in range(3**length):
   x=code;s=bytearray()
   for j in range(length):s.append(97+x%3);x//=3
   strings.append(bytes(s))
 strings.extend([b'd'*17,b'd'*65,b'd'*257,b'd'*256+b'a',b'\x80\xffa',b'a'*64+b'b'])
 assert len(strings)==int(metrics['strings'])
 assert all(len(strings[int(r['s'])])==int(r['s_len']) and len(strings[int(r['r'])])==int(r['r_len']) for r in rows)
 table(out,'inputs.csv',[dict(id=i,length=len(s),bytes_hex=s.hex(),trailing_nul=1) for i,s in enumerate(strings)])
 admissions=[];btfs=[]
 original=body(gzip.decompress((raw/'0.o.gz').read_bytes()),'strcspn')
 for v in json.loads(read(raw/'variants.json.gz')):
  i=v['object'];record=json.loads(read(raw/f'loads/{i}.json.gz'));log=read(raw/f'loads/{i}.verifier.gz')
  stats=re.findall(r'processed (\d+) insns.*?max_states_per_insn (\d+) total_states (\d+) peak_states (\d+) mark_read (\d+)',log)
  assert stats
  processed,maximum,total,peak,mark=map(int,stats[-1])
  verdict='admitted' if record['rc']==0 else 'infinite_loop' if 'infinite loop detected' in log else 'jump_complexity' if 'sequence of 8193 jumps' in log else 'other'
  error=next((line.strip() for line in log.splitlines() if 'too complex' in line or 'infinite loop detected' in line),'')
  btf=list(csv.DictReader(read(raw/f'{i}-btf.csv.gz').splitlines()));btfs.extend(dict(object=i,**r) for r in btf)
  code=body(gzip.decompress((raw/f'{i}.o.gz').read_bytes()),'strcspn' if i<2 else 'entry')
  admissions.append(dict(**v,body_slots=len(code)//8,body_identical_to_original=int(code==original) if i<2 else 'not applicable',**record,processed=processed,max_states_per_insn=maximum,total_states=total,peak_states=peak,mark_read=mark,verdict=verdict,message=error,real_root_independent_check=int('Validating __wk_btf_7374726373706e()' in log),raw=(raw/f'loads/{i}.verifier.gz').as_posix()))
 table(out,'admission.csv',admissions);table(out,'btf.csv',btfs)
 guests=[]
 for label in ['native','stock']:
  serial=read(raw/(label+'-serial.log.gz'));args=json.loads(read(raw/(label+'-qemu-command.json.gz')))
  assert 'PROTO_COMPLETE' in serial
  uname=re.search(r'Linux \(none\)[^\r\n]+',serial);assert uname
  guests.append(dict(guest=label,uname=uname[0],vcpus=args[args.index('-smp')+1],memory_mib=args[args.index('-m')+1],kvm=int('-enable-kvm' in args),image=args[args.index('-kernel')+1],completed_loads=5 if label=='stock' else 0,native_cases=len(rows) if label=='native' else 0,bpf_entry_executions=0,raw=(raw/(label+'-serial.log.gz')).as_posix()))
 table(out,'guests.csv',guests)
 wk=json.loads(read(raw/'wk-row.json.gz'));fields=['function','id','instructions','load_instructions','rc','errno','own_body_verdict','verifier_message','compilation_cache_key']
 table(out,'wk.csv',[{f:wk[f] for f in fields}])
 print(json.dumps(dict(metrics=metrics,admission=admissions,csv_bytes=sum(p.stat().st_size for p in out.glob('*.csv'))),indent=2))
def main():
 p=argparse.ArgumentParser();p.add_argument('--raw',type=Path,required=True);p.add_argument('--out',type=Path,default=HERE);a=p.parse_args();a.out.mkdir(exist_ok=True);extract(a.raw,a.out)
if __name__=='__main__':main()
