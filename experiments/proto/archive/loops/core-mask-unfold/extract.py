#!/usr/bin/env python3
"""Small adjacent evidence tables; reports only, no compiler transformations."""
import argparse,csv,gzip,hashlib,io,json,re
from pathlib import Path
from run import HERE,CANONICAL,packed

def main():
 p=argparse.ArgumentParser();p.add_argument('--out',type=Path,required=True);a=p.parse_args();out=a.out.resolve()
 def read(n):return gzip.decompress((out/n).read_bytes()).decode()
 def table(name,rows):
  with (HERE/name).open('w') as f:
   w=csv.DictWriter(f,fieldnames=list(rows[0]),lineterminator='\n');w.writeheader();w.writerows(rows)
 rows=[]
 for i,v in enumerate(['baseline','unfold','unfold-clean']):
  j=json.loads(read(f'loads/{i}.json.gz'));s=read(f'loads/{i}.verifier.gz')
  counts=re.findall(r'processed (\d+) insns \(limit (\d+)\) max_states_per_insn (\d+) total_states (\d+) peak_states (\d+) mark_read (\d+)',s)[-1]
  symbols=read(v+'-symbols.log.gz');body=int(re.search(r'^\s*\d+:\s+\S+\s+(\d+) FUNC\s+GLOBAL[^\n]* hrtimer_bases_first$',symbols,re.M)[1])//8
  stack=read(v+'-stack.log.gz');stack_bytes=int(re.search(r'Functions: \[hrtimer_bases_first\]\s+Size: (0x[0-9a-f]+)',stack)[1],0)
  rows.append(dict(variant=v,body_slots=body,load_slots=j['load_instructions'],rc=j['rc'],loader_errno_observed=j['errno'],admitted=int(j['rc']==0),processed=counts[0],instruction_limit=counts[1],max_states_per_instruction=counts[2],total_states=counts[3],peak_states=counts[4],stack_bytes=stack_bytes,first_failure='infinite loop at insn 68' if j['rc'] else '',verifier_bytes=len(s.encode()),named_body_safe=int("safe for any args" in s and "687274696d65725f62617365735f6669727374') is safe" in s),object_sha256=hashlib.sha256(gzip.decompress((out/(v+'.o.gz')).read_bytes())).hexdigest(),raw_json=f'loads/{i}.json.gz',raw_verifier=f'loads/{i}.verifier.gz'))
 table('admission.csv',rows)
 rows=[]
 for label,stage in [('differential','canonical_with_repeat_option'),('differential-corrected','canonical_unsupported_test_run'),('differential-l1','L1_execution')]:
  for i in [1,2]:
   for r in csv.DictReader(read(f'{label}/{i}.csv.gz').splitlines()):
    rows.append(dict(attempt=stage,variant=['unfold','unfold-clean'][i-1],pattern=r['pattern'],requested_cases=4096 if r['pattern']=='TOTAL' else 256,completed_cases=int(r['cases']) if r['pattern']=='TOTAL' else int(r['cases'])-int(r['test_run_errors']),mismatches=r['mismatches'],test_run_errors=r['test_run_errors'],controller_rc=read(f'{label}/{i}.rc.gz').strip(),raw=f'{label}/{i}.csv.gz'))
 table('differential.csv',rows)
 table('layout.csv',list(csv.DictReader(read('oracle.log.gz').split('\n',1)[1].splitlines())))
 rows=[]
 for label,cmd,serial in [('canonical_admission','qemu-command.json.gz','serial.log.gz'),('canonical_repeat_attempt','differential-qemu-command.json.gz','differential-serial.log.gz'),('canonical_corrected_attempt','differential-corrected-qemu-command.json.gz','differential-corrected-serial.log.gz'),('L1_execution','differential-l1-qemu-command.json.gz','differential-l1-serial.log.gz')]:
  args=json.loads(read(cmd));image=Path(args[args.index('-kernel')+1]);uname=re.search(r'Linux \(none\)[^\r\n]+',read(serial))[0]
  rows.append(dict(subject=label,image_path=str(image),image_sha256=hashlib.sha256(image.read_bytes()).hexdigest(),uname=uname,cpus=args[args.index('-smp')+1],raw_command=cmd,raw_serial=serial))
 table('guests.csv',rows)
 table('transform.csv',list(csv.DictReader(read('unfold.log.gz').split('\n',1)[1].splitlines())))
 packed(out/'extract.py.gz',(HERE / 'extract.py').read_bytes())
 print('CSV bytes:',sum(f.stat().st_size for f in HERE.glob('*.csv')))
if __name__=='__main__':main()
