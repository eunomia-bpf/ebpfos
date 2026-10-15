#!/usr/bin/env python3
"""Report checked byte writes, preparation reversal and retained live groups."""
import argparse,csv,gzip,json,re,statistics,subprocess,sys,tempfile
from pathlib import Path
from extract import raw,rows
HERE=Path(__file__).resolve().parent

def main():
 p=argparse.ArgumentParser();p.add_argument('--run',type=Path,required=True);p.add_argument('--regression',type=Path,required=True);p.add_argument('--out',type=Path,required=True);a=p.parse_args();a.out.mkdir(parents=True,exist_ok=True)
 checks=[];tables={}
 def check(name,value):
  assert value,name
  checks.append(dict(check=name,passed=1))
 with tempfile.TemporaryDirectory(prefix='rt-pending-prior-') as d:
  subprocess.run([sys.executable,HERE/'extract_anon_member.py','--run',a.run,'--regression',a.regression,'--out',d],check=True)
  for n in ['checks','preceding-checks','preceding-preceding-checks','preceding-preceding-preceding-checks','verifier','timings']:tables['preceding-'+n]=list(csv.DictReader((Path(d)/(n+'.csv')).open()))
 for mode in ['native','compiled']:
  root=a.run/mode;check(mode+' controller completes',raw(root,'control.rc').strip()=='0')
  for n in ['pending-programs','pending-operations','pending-candidate-history','pending-counts','pending-cases','pending-times']:
   data=rows(root,n)
   if data:tables.setdefault(n,[]).extend(dict(r,implementation=mode) for r in data)
  cases=rows(root,'pending-cases');check(mode+' 32 original native signal queue cases',len(cases)==32)
  for trial in range(8):
   data=[r for r in cases if r['trial']==str(trial)]
   check(mode+' coalescing, realtime multiplicity, empty queue and masks '+str(trial),len(data)==4 and all(r['consumed']==('3' if r['realtime']=='1' else '1') and r['sent']==('3' if r['realtime']=='1' else '2') and r['empty_errno']=='11' and r['pending_before']==r['pending_cleared']==r['mask_restored']=='1' for r in data))
   delivery=rows(root,'pending-delivery-'+str(trial));check(mode+' two blocked signals delivered exactly once '+str(trial),delivery==[dict(trial=str(trial),first='1',second='1',pending_cleared='1',actions_restored='1')]);tables.setdefault('pending-delivery',[]).extend(dict(r,implementation=mode) for r in delivery)
   output=raw(root,f'pending-busybox-{trial}.stdout');check(mode+' 16 real BusyBox signal handlers '+str(trial),output.splitlines()==['pending '+str(i) for i in range(16)])
  counts=rows(root,'pending-counts');check(mode+' observer remains labeled original native',len(counts)==9 and all(r['execution']=='original_native' and r['entered']==r['completed'] and int(r['entered'])==int(r['zero'])+int(r['nonzero']) and r['bad']=='0' for r in counts))
  final=counts[-1];check(mode+' original pending predicate executes both outcomes and BusyBox',all(int(final[k])>0 for k in ['zero','nonzero','busybox']))
 check('native Linux exact signal queue results agree',rows(a.run/'native','pending-cases')==rows(a.run/'compiled','pending-cases'))
 for trial in range(8):check('BusyBox handler output agrees '+str(trial),raw(a.run/'native',f'pending-busybox-{trial}.stdout')==raw(a.run/'compiled',f'pending-busybox-{trial}.stdout'))
 history=rows(a.run/'compiled','pending-candidate-history');check('eight preparation transitions retain every active journal',len(history)==8 and all(r['other_journals_unchanged']=='1' and r['recovering']==r['cleanup_error']=='0' for r in history))
 expected=[('empty-refusal',1,0,-2),('prefix-v1',2,1,0),('prefix-v2',3,2,0),('stale-prefix-release',3,2,0),('prefix-refusal',4,0,-2),('later-prefix',5,1,0),('stale-later-release',5,1,0),('later-release',6,0,0)]
 for r,(name,epoch,count,failure) in zip(history,expected):check('prepared descriptor ownership '+name,r['stage']==name and int(r['epoch'])==epoch and int(r['count'])==count and int(r['failure'])==failure and (int(r['result'])==-116 if 'stale-' in name else int(r['result'])==-2 if 'refusal' in name else int(r['result'])==0 if name=='later-release' else int(r['result'])>=0))
 programs=rows(a.run/'compiled','pending-programs');check('only unpublished syscall entries admitted',len(programs)==6 and all(r['entry']=='recalc_sigpending_tsk-unpublished' and r['type']=='31' and r['btf_target']=='0' and int(r['jit_bytes'])>0 for r in programs))
 tables['writer-fields']=[]
 for n in [17,18]:
  data=list(csv.DictReader(raw(a.run,f'fields{n}.tsv').splitlines(),delimiter='\t'))
  check('exact source byte authority '+str(n),len(data)==1 and data[0]['function']=='recalc_sigpending_tsk' and data[0]['offset']=='0' and data[0]['size']=='1')
  tables['writer-fields'].extend(dict(r,object='component'+str(n)+'.o') for r in data)
 tables['verifier']=[]
 for mode,names in [('native',['pending-native-verifier']),('compiled',['pending-native-verifier','manager-verifier','pending-entry-v1-refused','pending-entry-v2-refused','pending-prefix-v1','pending-prefix-v2','pending-later-prefix'])]:
  for name in names:
   log=raw(a.run/mode,name+('.log' if name.endswith('verifier') else '-verifier.log'));m=re.search(r'processed (\d+) insns \(limit (\d+)\)',log);refused='refused' in name
   check(mode+' '+name+' actual verdict and unchanged budget',m and m[2]=='1000000' and ((m[1]=='0' and 'is not registered as a KOperation' in log) if refused else int(m[1])>0))
   tables['verifier'].append(dict(implementation=mode,program=name,processed=m[1],limit=m[2],admitted=int(not refused)))
 tables['source-regression']=[]
 for n in ['source.bc','secondary-source.bc','allocator-source.bc','wait-source.bc','fault-source.bc','sigabi-source.bc','tracefs-source.bc','timestamp-source.bc',*['fields'+str(i)+'.tsv' for i in range(1,17)]]:
  equal=gzip.decompress((a.run/(n+'.gz')).read_bytes())==gzip.decompress((a.regression/(n+'.gz')).read_bytes());check(n+' preceding source/authority unchanged',equal);tables['source-regression'].append(dict(input=n,byte_equal=int(equal)))
 tables['timings']=[]
 for mode in ['native','compiled']:
  values=[int(r['elapsed_ns']) for r in rows(a.run/mode,'pending-times')];tables['timings'].append(dict(implementation=mode,metric='four_original_native_signal_cases',samples=len(values),minimum_ns=min(values),median_ns=statistics.median(values),maximum_ns=max(values)))
 tables['checks']=checks
 for n,data in tables.items():
  with (a.out/(n+'.csv')).open('w',newline='') as f:
   writer=csv.DictWriter(f,fieldnames=list(data[0]),lineterminator='\n');writer.writeheader();writer.writerows(data)
  assert (a.out/(n+'.csv')).stat().st_size<=1000000
 (a.run/'extract_pending.py.gz').write_bytes(gzip.compress(Path(__file__).read_bytes()))
 print(json.dumps(dict(pending_checks=len(checks),failures=0)))
if __name__=='__main__':main()
