#!/usr/bin/env python3
"""Extract compiled cancellation and retained inverse progress in real KVM."""
import argparse,csv,gzip,json,statistics,subprocess,sys,tempfile
from pathlib import Path
from extract import raw,rows
HERE=Path(__file__).resolve().parent

def main():
 p=argparse.ArgumentParser();p.add_argument('--run',required=True,type=Path);p.add_argument('--out',required=True,type=Path);a=p.parse_args();a.out.mkdir(parents=True,exist_ok=True)
 with tempfile.TemporaryDirectory(prefix='rt-recovery-prior-') as d:
  subprocess.run([sys.executable,str(HERE/'extract_stepped.py'),'--run',str(a.run),'--out',d],check=True)
  for f in Path(d).glob('*.csv'):(a.out/('prior-'+f.name)).write_bytes(f.read_bytes())
 checks=[];tables={}
 def check(name,result):
  assert result,name
  checks.append(dict(check=name,passed=1))
 requests=rows(a.run/'compiled','recovery-requests');controls=rows(a.run/'compiled','recovery-controls');trials=rows(a.run/'compiled','recovery-trials')
 tables.update(requests=requests,controls=controls,trials=trials)
 check('128 actual compiled recovery protocol invocations',len(requests)==128 and [int(r['sequence']) for r in requests]==list(range(128)))
 check('eight cancellation prefixes including zero',len(trials)==8 and [r['prefix'] for r in trials]==list(map(str,range(8))))
 check('48 refusal controls preserve every journal byte',len(controls)==48 and all(r['unchanged']=='1' for r in controls))
 check('16 stale transaction commands refuse',len([r for r in controls if r['result']=='-116'])==16)
 check('32 incompatible state commands refuse',len([r for r in controls if r['result']=='-16'])==32)
 cancels=[r for r in requests if r['operation']=='18' and r['result']=='0'];forward=[r for r in requests if r['operation']=='16' and r['result']=='1'];reverse=[r for r in requests if r['operation']=='19' and int(r['result'])>=0];failed=[r for r in requests if r['operation']=='19' and r['result']=='-22']
 check('eight cancellations reserve recovery without rebinding',len(cancels)==8 and all(r['before_state']=='1' and r['after_state']=='2' and r['before_applied']==r['after_applied']==r['prefix'] for r in cancels))
 check('28 forward publications stop before epoch commit',len(forward)==28 and all(int(r['after_applied'])==int(r['before_applied'])+1 and r['after_state']=='1' for r in forward))
 check('seven real typed inverse refusals retain prefix',len(failed)==7 and all(r['before_state']==r['after_state']=='2' and r['before_applied']==r['after_applied']==r['prefix'] for r in failed))
 check('29 inverse invocations include empty-prefix completion',len(reverse)==29)
 check('each inverse advances one entry or finishes empty prefix',all(int(r['after_applied'])==max(0,int(r['before_applied'])-1) and r['after_state']==('2' if int(r['after_applied']) else '0') and r['result']==('1' if int(r['after_applied']) else '0') for r in reverse))
 check('source group epoch remains one across abort and recovery',all(r['before_epoch']==r['after_epoch']=='1' for r in requests))
 for i,r in enumerate(trials):
  check('cancelled prefix '+str(i)+' fully restored independently',r['cancel_result']=='0' and r['inverse_refusal']==('-22' if i else '0') and r['refusal_unchanged']=='1' and r['reverse_steps']==str(max(i,1)) and r['epoch']=='1' and r['state']=='0' and r['restored']==r['other_journals_unchanged']=='1')
 effects=[]
 for mode in ['native','compiled']:
  records=rows(a.run/mode,'recovery-effects');check(mode+' retains every completed append',records==[dict(workloads='64',retained_lines='64')]);effects.extend(dict(r,implementation=mode) for r in records)
 check('completed source effects match separate native Linux',raw(a.run/'native','recovery-effects.csv')==raw(a.run/'compiled','recovery-effects.csv'))
 outputs=[]
 for i in range(64):
  native=raw(a.run/'native',f'recovery-workload-{i}.stdout');compiled=raw(a.run/'compiled',f'recovery-workload-{i}.stdout');check('BusyBox recovery output '+str(i),native==compiled=='completed recovery work\n');outputs.append(dict(index=i,byte_equal=1))
 tables['effects']=effects;tables['workloads']=outputs
 timings=[]
 for op,name in [('15','begin'),('16','forward_entry'),('18','cancel_reservation'),('19','inverse_entry')]:
  times=[int(r['elapsed_ns']) for r in requests if r['operation']==op and int(r['result'])>=0]
  timings.append(dict(operation=name,samples=len(times),minimum_ns=min(times),median_ns=statistics.median(times),maximum_ns=max(times)))
 tables['timings']=timings;tables['checks']=checks
 for name,data in tables.items():
  with (a.out/(name+'.csv')).open('w',newline='') as f:
   w=csv.DictWriter(f,fieldnames=list(data[0]),lineterminator='\n');w.writeheader();w.writerows(data)
  assert (a.out/(name+'.csv')).stat().st_size<=1000000
 print(json.dumps(dict(recovery_checks=len(checks),failures=0)))
if __name__=='__main__':main()
