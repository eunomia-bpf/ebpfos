#!/usr/bin/env python3
"""Audit separate native/JIT NMI lock tables and decode exported JIT functions."""
import argparse,csv,gzip,io,json,re,subprocess,tempfile
from pathlib import Path
HERE=Path(__file__).resolve().parent
def text(p):return gzip.decompress(p.read_bytes()).decode()
def table(p):return list(csv.DictReader(io.StringIO(text(p))))
def write(name,rows):
 fields=list(dict.fromkeys(k for row in rows for k in row))
 with (HERE/name).open('w',newline='') as f:
  w=csv.DictWriter(f,fields,lineterminator='\n');w.writeheader();w.writerows(rows)
 assert (HERE/name).stat().st_size<=1_000_000
def audit(raw):
 cases=[];summary=[];answers=[];images=[]
 for mode in ('native','compiled'):
  g=raw/mode;assert text(g/'insmod.rc.gz').strip()==text(g/'control.rc.gz').strip()=='0'
  assert table(g/'verdict.csv.gz')==[dict(failures='0')]
  rows=table(g/'cases.csv.gz');assert len(rows)==12
  assert {(int(r['cpu']),int(r['budget'])) for r in rows}=={(c,q) for c in range(4) for q in (1,8,64)}
  for row in rows:
   assert row['mode']==mode
   assert all(int(row[k])==64 for k in ('outer_calls','held_calls','held_denied','free_calls','free_acquired','free_attempts'))
   assert int(row['held_attempts'])==64*int(row['budget'])
   assert all(int(row[k])==128 for k in ('fires','delivered','outer_live'))
   assert int(row['final_payload'],16)==((0x12340000+63)^0x55aa55aa55aa55aa)
   zero=('outer_errors','held_payload_errors','release_errors','held_acquired','held_local_errors','held_value_errors','free_denied','free_local_errors','free_value_errors','final_gate','timeouts','not_nmi','irq_enabled','missing_regs','changed_state','errors')
   assert not any(int(row[k]) for k in zero)
   cases.append(dict(run=raw.name,**row))
  answers.append([{k:v for k,v in r.items() if k!='mode'} for r in rows])
  log=text(g/'kernel.log.gz');assert not re.search(r'BUG:|WARNING:|Oops:|Kernel panic|watchdog: BUG',log)
  images.append(json.loads(text(raw/(mode+'-command.json.gz')))['image_sha256'])
  summary.append(dict(run=raw.name,mode=mode,outer_calls=sum(int(r['outer_calls']) for r in rows),nmi_calls=sum(int(r['delivered']) for r in rows),held_denials=sum(int(r['held_denied']) for r in rows),held_attempts=sum(int(r['held_attempts']) for r in rows),free_acquisitions=sum(int(r['free_acquired']) for r in rows),free_attempts=sum(int(r['free_attempts']) for r in rows),errors=0,recursion_misses=0))
 assert answers[0]==answers[1] and images[0]==images[1]
 assert table(raw/'compiled/completion.csv.gz')==[dict(name='task_entry',recursion_misses='0'),dict(name='nmi_entry',recursion_misses='0')]
 assert table(raw/'compiled/admission.csv.gz')==[dict(error='0')]
 programs=table(raw/'compiled/programs.csv.gz');assert len(programs)==2
 for row in programs:
  row.update(run=raw.name);own=raw/'compiled'/(row['name']+'-verifier.log.gz')
  log=text(own if own.exists() else raw/'compiled/verifier.log.gz')
  # The initial object-level buffer retains only nmi_entry's named trace.
  if 'subprog#0 '+row['name']+':' in log:
   stats=re.findall(r'processed (\d+) insns \(limit (\d+)\).*total_states (\d+) peak_states (\d+)',log)
   assert len(stats)==1;stat=stats[0];assert stat[1]=='1000000'
   row.update(processed=stat[0],limit=stat[1],total_states=stat[2],peak_states=stat[3])
  name=row['name'];data=gzip.decompress((raw/'compiled'/(name+'-jit.bin.gz')).read_bytes());lengths=table(raw/'compiled'/(name+'-lengths.csv.gz'))
  assert sum(int(r['bytes']) for r in lengths)==len(data)==int(row['jit_bytes'])
  offset=0;atomic_sites=0
  for function in lengths:
   size=int(function['bytes'])
   with tempfile.NamedTemporaryFile(dir=raw) as binary:
    binary.write(data[offset:offset+size]);binary.flush()
    disassembly=subprocess.check_output(['objdump','-D','-b','binary','-m','i386:x86-64',binary.name])
   (raw/(name+'-jit-function-'+function['function']+'.log.gz')).write_bytes(gzip.compress(disassembly));offset+=size
   atomic_sites+=disassembly.count(b'lock cmpxchg')
  assert atomic_sites==2;row['lock_cmpxchg_sites']=atomic_sites
 (raw/'extract.py.gz').write_bytes(gzip.compress(Path(__file__).read_bytes()))
 return cases,summary,programs
def main():
 p=argparse.ArgumentParser();p.add_argument('--raw',type=Path,action='append',required=True);a=p.parse_args()
 all_cases=[];all_summary=[];all_programs=[];attempts=[]
 for raw in a.raw:
  cases,summary,programs=audit(raw);all_cases+=cases;all_summary+=summary;all_programs+=programs
  attempts.append(dict(run=raw.name,native_rc=0,compiled_rc=0,native_cases=12,compiled_cases=12,parser_failure=int((raw/'extract-failure.log.gz').exists()),separate_verifier_logs=int((raw/'compiled/task_entry-verifier.log.gz').exists())))
 write('cases.csv',all_cases);write('summary.csv',all_summary);write('programs.csv',all_programs);write('attempts.csv',attempts)
 print(json.dumps(all_summary,indent=2))
if __name__=='__main__':main()
