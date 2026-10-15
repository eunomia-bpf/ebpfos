#!/usr/bin/env python3
"""Compare accepted source signals through publication and inverse failures."""
import argparse,csv,gzip,json,statistics,subprocess,sys,tempfile
from pathlib import Path
from extract import raw,rows
from extract_stepped import executable_sections
HERE=Path(__file__).resolve().parent

def main():
 p=argparse.ArgumentParser();p.add_argument('--run',type=Path,required=True);p.add_argument('--regression',type=Path,required=True);p.add_argument('--out',type=Path,required=True);p.add_argument('--extended-manager',action='store_true',help='compare component code while reporting an added manager dispatch group separately');a=p.parse_args();a.out.mkdir(parents=True,exist_ok=True)
 checks=[];tables={}
 def check(name,value):
  assert value,name
  checks.append(dict(check=name,passed=1))
 with tempfile.TemporaryDirectory(prefix='rt-effects-prior-') as d:
  subprocess.run([sys.executable,HERE/'extract_pending_link.py','--run',a.run,'--regression',a.regression,'--out',d],check=True)
  for f in Path(d).glob('*.csv'):tables['preceding-'+f.stem]=list(csv.DictReader(f.open()))
 for mode in ['native','compiled']:
  root=a.run/mode;receipts=rows(root,'pending-effects-receipts');boundaries=rows(root,'pending-effects-boundaries')
  check(mode+' completes with 27 accepted payload receipts',raw(root,'control.rc').strip()=='0' and len(receipts)==27)
  for phase,trial in [(0,i) for i in range(8)]+[(1,0)]:
   receipt=[r for r in receipts if int(r['phase'])==phase and int(r['trial'])==trial]
   check(mode+f' ordered unique payloads phase{phase} trial{trial}',[int(r['index']) for r in receipt]==[0,1,2] and [int(r['payload']) for r in receipt]==[0x52540000|(phase<<12)|(trial<<4)|i for i in range(3)] and all(r['queue_code']=='-1' and r['sender_checked']=='1' and r['empty_errno']=='11' and r['pending_cleared']==r['mask_restored']=='1' for r in receipt))
   stages=[r['boundary'] for r in boundaries if int(r['phase'])==phase and int(r['trial'])==trial]
   expected=['accepted',*(['publication_refused'] if mode=='compiled' else []),'completed_work_after_abort','switch_committed','before_consume'] if phase==0 else ['accepted',*(['inverse_refused'] if mode=='compiled' else []),'completed_work_after_inverse_refusal','inverse_completed','before_consume']
   check(mode+f' pending at every publication boundary phase{phase} trial{trial}',stages==expected and all(r['pending']=='1' for r in boundaries if int(r['phase'])==phase and int(r['trial'])==trial))
  tables.setdefault('receipts',[]).extend(dict(r,implementation=mode) for r in receipts);tables.setdefault('boundaries',[]).extend(dict(r,implementation=mode) for r in boundaries)
  for i in range(8):check(mode+' completed BusyBox work after refused publication '+str(i),raw(root,'pending-abort-'+str(i)+'.stdout').splitlines()==['pending '+str(j) for j in range(16)])
  check(mode+' completed BusyBox work after refused inverse',raw(root,'pending-inverse-refused-0.stdout').splitlines()==['pending '+str(i) for i in range(16)])
 check('native and compiled retain exact accepted source payloads',rows(a.run/'native','pending-effects-receipts')==rows(a.run/'compiled','pending-effects-receipts'))
 for i in range(8):check('BusyBox abort differential '+str(i),raw(a.run/'native','pending-abort-'+str(i)+'.stdout')==raw(a.run/'compiled','pending-abort-'+str(i)+'.stdout'))
 check('BusyBox inverse failure differential',raw(a.run/'native','pending-inverse-refused-0.stdout')==raw(a.run/'compiled','pending-inverse-refused-0.stdout'))
 failures=rows(a.run/'compiled','pending-effects-failures');tables['failures']=failures
 check('eight refused updates eight stale inverses and two inverse controls',len(failures)==18)
 for i in range(8):
  case=[r for r in failures if r['phase']=='0' and r['trial']==str(i)]
  check('compiled refusal retains live binding and epoch '+str(i),len(case)==2 and [r['operation'] for r in case]==['wrong_target','stale_inverse'] and [r['result'] for r in case]==['-22','-116'] and all(r['state']=='0' and r['applied']=='0' and r['epoch']==str(i+1) and r['token']==str(2*i+1) and r['binding_epoch']==str(i+1) and r['binding_preserved']==r['other_journals_unchanged']=='1' for r in case))
 inverse=[r for r in failures if r['phase']=='1']
 check('real detach refusal retains inverse cursor and excludes publication',len(inverse)==2 and [r['operation'] for r in inverse]==['wrong_link_class','update_during_inverse'] and [r['result'] for r in inverse]==['-22','-16'] and all(r['state']=='3' and r['applied']=='0' and r['epoch']=='9' and r['token']=='16' and r['binding_epoch']=='9' and r['binding_preserved']==r['other_journals_unchanged']=='1' for r in inverse))
 operations=rows(a.run/'compiled','pending-link-operations');tables['operations']=operations
 counts=rows(a.run/'compiled','pending-link-counts');before={r['version']:r for r in counts if r['trial']=='7'};after={r['version']:r for r in counts if r['trial']=='8'}
 check('refused inverse leaves actual BusyBox source calls running',int(after['1']['busybox'])>int(before['1']['busybox']) and int(after['1']['completed'])>int(before['1']['completed']))
 check('already retired version stays stopped through inverse refusal',all(before['2'][k]==after['2'][k] for k in before['2'] if k!='trial'))
 tables['inverse-progress']=[dict(version=v,before_busybox=before[v]['busybox'],after_busybox=after[v]['busybox'],before_completed=before[v]['completed'],after_completed=after[v]['completed']) for v in ['1','2']]
 check('both inverse invocations ran in compiled C',len([r for r in operations if r['operation']=='11' and r['result']=='-22'])==1 and len([r for r in operations if r['operation']=='11' and r['result']=='0'])==1)
 tables['source-regression']=[]
 for name in ['pending-source.bc','fields17.tsv','fields18.tsv']:
  equal=gzip.decompress((a.run/(name+'.gz')).read_bytes())==gzip.decompress((a.regression/(name+'.gz')).read_bytes());check(name+' unchanged',equal);tables['source-regression'].append(dict(input=name,byte_equal=int(equal)))
 tables['executable-regression']=[]
 for name in [*['component'+str(i)+'.o' for i in range(1,19)],*(['manager.o'] if not a.extended_manager else [])]:
  current=executable_sections(gzip.decompress((a.run/(name+'.gz')).read_bytes()));baseline=executable_sections(gzip.decompress((a.regression/(name+'.gz')).read_bytes()));check(name+' executable sections unchanged',current==baseline)
  tables['executable-regression'].append(dict(object=name,sections=len(current),byte_equal=int(current==baseline)))
 tables['timings']=[]
 for label,op,result in [('refused_publication',6,-22),('stale_inverse',10,-116),('refused_detach',11,-22),('excluded_publication',6,-16)]:
  values=[int(r['elapsed_ns']) for r in operations if int(r['operation'])==op and int(r['result'])==result];check(label+' actual timing present',bool(values));tables['timings'].append(dict(metric=label,samples=len(values),minimum_ns=min(values),median_ns=statistics.median(values),maximum_ns=max(values)))
 tables['checks']=checks
 for name,data in tables.items():
  if not data:continue
  with (a.out/(name+'.csv')).open('w',newline='') as f:
   w=csv.DictWriter(f,fieldnames=list(data[0]),lineterminator='\n');w.writeheader();w.writerows(data)
  assert (a.out/(name+'.csv')).stat().st_size<=1000000
 (a.run/'extract_pending_effects.py.gz').write_bytes(gzip.compress(Path(__file__).read_bytes()))
 print(json.dumps(dict(checks=len(checks),failures=0)))
if __name__=='__main__':main()
