#!/usr/bin/env python3
"""Extract only completed native comparisons and stock load controls."""
import argparse,csv,gzip,json,re
from pathlib import Path
HERE=Path(__file__).resolve().parent
FIELDS='case,seed_index,force,writer_kind,scheduled_writes,budget,seed,answer,final_word,attempts,failures,barriers,events,actions,calls,pending,context_bad,bad,stale_answer,stale_word,stale_bad,add_answer,add_word,add_bad,stable_bad'.split(',')
def read(p):return gzip.decompress(p.read_bytes()).decode()
def write(out,name,fields,rows):
 with (out/name).open('w',newline='') as f:
  w=csv.DictWriter(f,fieldnames=fields);w.writeheader();w.writerows(rows)
def extract(raw,out):
 log=read(raw/'native/kernel.log.gz')
 rows=[dict(zip(FIELDS,map(int,line.split('IVCASE,',1)[1].split(',')))) for line in log.splitlines() if 'IVCASE,' in line]
 assert len(rows)==1152 and all(len(r)==len(FIELDS) for r in rows)
 assert 'IVDONE,cases=1152,bad=0' in log and all(r['bad']==0 for r in rows)
 assert read(raw/'native/insmod.rc.gz').strip()=='0' and read(raw/'native/rmmod.rc.gz').strip()=='0'
 write(out,'cases.csv',FIELDS,rows)
 meta=re.search(r'IVMETA,cursor_bytes=(\d+),reader_bytes=(\d+)',log)
 assert meta
 shapes=[dict(item='native cursor',bytes=int(meta[1]),scope='expected value, phase, answer; original inode and force retained separately'),
  dict(item='native reader harness',bytes=int(meta[2]),scope='private inode and 1024-event array; not runtime transport cost'),
  dict(item='BPF scalar map record',bytes=32,scope='word, expected value, force, phase, answer and padding; fixed private fixture')]
 write(out,'shapes.csv',list(shapes[0]),shapes)
 summary=[]
 groups=[('all',rows)]+[(f'force-{force}-writer-{kind}',[r for r in rows if r['force']==force and r['writer_kind']==kind]) for force in range(2) for kind in range(6)]
 for name,group in groups:
  summary.append(dict(group=name,cases=len(group),bad=sum(r['bad'] for r in group),true=sum(r['answer']==1 for r in group),
   false=sum(r['answer']==0 for r in group),pending=sum(r['pending'] for r in group),max_calls=max(r['calls'] for r in group),
   max_attempts=max(r['attempts'] for r in group),max_failures=max(r['failures'] for r in group),
   retry_then_false=sum(r['failures']>0 and r['answer']==0 for r in group),
   pending_then_true=sum(r['pending']>0 and r['answer']==1 for r in group),
   stale_bad=sum(r['stale_bad'] for r in group),stale_watchdog=sum(r['stale_answer']==-2 for r in group),
   add_bad=sum(r['add_bad'] for r in group),add_answer_bad=sum(r['add_answer']!=r['answer'] for r in group),
   context_bad=sum(r['context_bad'] for r in group),stable_bad=sum(r['stable_bad'] for r in group)))
 write(out,'summary.csv',list(summary[0]),summary)
 loads=[]
 for i,shape in enumerate(['source-style-unbounded','one-phase']):
  row=json.loads(read(raw/f'loads/{i}.json.gz'));log=read(raw/f'loads/{i}.verifier.gz')
  stats=re.search(r'processed (\d+) insns.*max_states_per_insn (\d+) total_states (\d+) peak_states (\d+)',log)
  error=re.search(r'infinite loop detected at insn \d+',log)
  loads.append(dict(object=i,shape=shape,**row,processed=int(stats[1]),max_states_per_insn=int(stats[2]),total_states=int(stats[3]),peak_states=int(stats[4]),message=error[0] if error else 'admitted'))
 assert loads[0]['rc']==-22 and loads[1]['rc']==0
 write(out,'admission.csv',list(loads[0]),loads)
 wk=json.loads(read(raw/'wk-row.json.gz'))
 fields='function,id,instructions,load_instructions,own_body_verdict,verifier_message,compilation_cache_key,verdict_cache_key'.split(',')
 write(out,'wk.csv',fields,[{f:wk[f] for f in fields}])
 guest=[]
 for name,filename,cpu,memory in [('native','native-serial.log.gz',1,1024),('stock-load','stock-load-serial.log.gz',4,4096)]:
  serial=read(raw/filename)
  uname=re.search(r'Linux \(none\)[^\r\n]+',serial)
  assert uname and 'PROTO_COMPLETE' in serial
  guest.append(dict(guest=name,uname=uname[0],vcpus=cpu,memory_mib=memory,execution='native source/step/negative/exported control' if name=='native' else 'two BPF_PROG_LOAD controls; no BPF entry execution'))
 write(out,'guests.csv',list(guest[0]),guest)
 attempts=[dict(attempt=0,stage='host headers',result='archive lacks fs/libfs.c; selected function recovered by git show b809cfaaf37b',kvm_runs=0),
  dict(attempt=1,stage='host native build',result='CSV printk format lacks one conversion; corrected before execution',kvm_runs=0),
  dict(attempt=2,stage='native guest then host BPF build',result='native 1152 cases pass; BPF symbol license collides with section name',kvm_runs=1),
  dict(attempt=3,stage='stock load correction',result='renamed symbol _license; original rejects and one-phase admits',kvm_runs=1)]
 write(out,'attempts.csv',list(attempts[0]),attempts)
 print(json.dumps(summary[0],indent=2));print(json.dumps(loads,indent=2))
def main():
 p=argparse.ArgumentParser();p.add_argument('--raw',type=Path,required=True);p.add_argument('--out',type=Path,default=HERE);a=p.parse_args();a.out.mkdir(exist_ok=True);extract(a.raw,a.out)
if __name__=='__main__':main()
