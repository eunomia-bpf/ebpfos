#!/usr/bin/env python3
"""Read real pending-signal publications and the separate Linux oracle."""
import argparse,csv,gzip,json,re,statistics,subprocess,sys,tempfile
from pathlib import Path
from extract import raw,rows,target_id
HERE=Path(__file__).resolve().parent

def main():
 p=argparse.ArgumentParser();p.add_argument('--run',type=Path,required=True);p.add_argument('--regression',type=Path,required=True);p.add_argument('--out',type=Path,required=True);a=p.parse_args();a.out.mkdir(parents=True,exist_ok=True)
 checks=[];tables={}
 def check(name,ok):
  assert ok,name
  checks.append(dict(check=name,passed=1))
 with tempfile.TemporaryDirectory(prefix='rt-pending-link-') as d:
  subprocess.run([sys.executable,HERE/'extract_anon_member.py','--run',a.run,'--regression',a.regression,'--authority-baseline',a.regression,'--out',d],check=True)
  for f in Path(d).glob('*.csv'):tables['preceding-'+f.stem]=list(csv.DictReader(f.open()))
 for mode in ['native','compiled']:
  root=a.run/mode;check(mode+' controller completes',raw(root,'control.rc').strip()=='0')
  for n in ['programs','trials','counts','operations','removal','kinds']:
   data=rows(root,'pending-link-'+n)
   if data:tables.setdefault(n,[]).extend(dict(r,implementation=mode) for r in data)
  cases=rows(root,'pending-cases');check(mode+' 32 queue cases',len(cases)==32)
  for trial in range(8):
   data=[r for r in cases if r['trial']==str(trial)]
   check(mode+' exact queue multiplicity and mask '+str(trial),len(data)==4 and all(r['consumed']==('3' if r['realtime']=='1' else '1') and r['sent']==('3' if r['realtime']=='1' else '2') and r['empty_errno']=='11' and r['pending_before']==r['pending_cleared']==r['mask_restored']=='1' for r in data))
   delivery=rows(root,'pending-delivery-'+str(trial));check(mode+' two accepted deliveries '+str(trial),delivery==[dict(trial=str(trial),first='1',second='1',pending_cleared='1',actions_restored='1')]);tables.setdefault('delivery',[]).extend(dict(r,implementation=mode) for r in delivery)
   check(mode+' BusyBox handler output '+str(trial),raw(root,'pending-busybox-'+str(trial)+'.stdout').splitlines()==['pending '+str(i) for i in range(16)])
  tables.setdefault('cases',[]).extend(dict(r,implementation=mode) for r in cases)
  counts=rows(root,'pending-link-counts');check(mode+' complete call accounting',len(counts)==18 and all(r['entered']==r['completed'] and int(r['entered'])==int(r['zero'])+int(r['nonzero']) and r['bad']=='0' for r in counts))
  finals=counts[-2:] if mode=='compiled' else counts[-2:-1]
  check(mode+' both outcomes and BusyBox execution',all(all(int(r[k])>0 for k in ['zero','nonzero','busybox']) for r in finals))
  kinds=rows(root,'pending-link-kinds');check(mode+' actual true result checks byte flag',len(kinds)==(2 if mode=='compiled' else 1) and all(int(r['true_flag_checked'])>0 for r in kinds))
  check(mode+' true-result checks conserve calls',all(int(k['true_flag_checked'])==int(c['nonzero']) for k,c in zip(kinds,finals)))
  values=[int(r['elapsed_ns']) for r in rows(root,'pending-times')];tables.setdefault('timings',[]).append(dict(implementation=mode,metric='four_signal_queue_cases',samples=len(values),minimum_ns=min(values),median_ns=statistics.median(values),maximum_ns=max(values)))
 check('separate native queue results agree',rows(a.run/'native','pending-cases')==rows(a.run/'compiled','pending-cases'))
 for trial in range(8):check('BusyBox output differential '+str(trial),raw(a.run/'native','pending-busybox-'+str(trial)+'.stdout')==raw(a.run/'compiled','pending-busybox-'+str(trial)+'.stdout'))
 trials=rows(a.run/'compiled','pending-link-trials');check('eight held signal publications',len(trials)==8)
 for trial,r in enumerate(trials):
  check('whole call keeps one version '+str(trial),r['held_in_flight']=='1' and r['result']=='0' and int(r['epoch'])==trial+2 and r['held_first']==r['held_last']==r['old_version'] and r['other_journals_unchanged']=='1' and r['observer_cpu']=='2' and r['publisher_cpu']=='0')
  gate=rows(a.run/'compiled','pending-link-gate-'+str(trial));check('explicit release before loop expiry '+str(trial),len(gate)==1 and gate[0]['seen']=='1' and gate[0]['cpu']=='1' and gate[0]['bad']=='0' and 0<int(gate[0]['progress'])<8388608);tables.setdefault('gates',[]).extend(gate)
 removal=rows(a.run/'compiled','pending-link-removal');check('entry inverse reaches absent epoch ten independently',len(removal)==1 and removal[0]['state']=='4' and removal[0]['epoch']=='10' and removal[0]['other_journals_unchanged']=='1')
 programs=rows(a.run/'compiled','pending-link-programs');check('two real signal entries admitted',len(programs)==2 and all(r['entry']=='recalc_sigpending_tsk' and r['btf_target']==target_id(a.run,'recalc_sigpending_tsk','56423') and int(r['jit_bytes'])>0 for r in programs))
 controls=rows(a.run/'compiled','pending-link-controls');check('missing authority and ordinary observers refuse without execution',len(controls)==2 and {r['case'] for r in controls}=={'no_authority','ordinary_observer'} and all(int(r['result'])<0 and r['executed']=='0' for r in controls));tables['controls']=controls
 check('byte proof checks the active function authority','field authority missing for func#3' in raw(a.run/'compiled','pending-link-no-authority-verifier.log'))
 check('ordinary observers retain the operation context refusal','is not registered as a KOperation' in raw(a.run/'compiled','pending-link-observer-refused-verifier.log'))
 for mode,names in [('native',['pending-link-native-verifier']),('compiled',['manager-verifier','pending-link-v1-verifier','pending-link-v2-verifier','pending-link-no-authority-verifier','pending-link-observer-refused-verifier'])]:
  for name in names:
   log=raw(a.run/mode,name+'.log');m=re.search(r'processed (\d+) insns \(limit (\d+)\)',log)
   if m:check(mode+' unchanged verifier budget '+name,m[2]=='1000000')
   admitted='no-authority' not in name and 'observer-refused' not in name
   if admitted:check(mode+' real processed instructions '+name,m is not None and int(m[1])>0)
   tables.setdefault('verifier',[]).append(dict(implementation=mode,program=name,processed=m[1] if m else '',limit=m[2] if m else '',admitted=int(admitted)))
 for n in [17,18]:
  data=list(csv.DictReader(raw(a.run,'fields'+str(n)+'.tsv').splitlines(),delimiter='\t'));check('exact source byte field '+str(n),len(data)==1 and data[0]['function']=='recalc_sigpending_tsk' and data[0]['offset']=='0' and data[0]['size']=='1');tables.setdefault('fields',[]).extend(dict(r,object=n) for r in data)
 values=[int(r['elapsed_ns']) for r in trials];tables['timings'].append(dict(implementation='compiled',metric='held_signal_publication',samples=len(values),minimum_ns=min(values),median_ns=statistics.median(values),maximum_ns=max(values)))
 tables['checks']=checks
 for name,data in tables.items():
  if not data:continue
  with (a.out/(name+'.csv')).open('w',newline='') as f:
   w=csv.DictWriter(f,fieldnames=list(data[0]),lineterminator='\n');w.writeheader();w.writerows(data)
  assert (a.out/(name+'.csv')).stat().st_size<=1000000
 (a.run/'extract_pending_link.py.gz').write_bytes(gzip.compress(Path(__file__).read_bytes()))
 print(json.dumps(dict(checks=len(checks),failures=0)))
if __name__=='__main__':main()
