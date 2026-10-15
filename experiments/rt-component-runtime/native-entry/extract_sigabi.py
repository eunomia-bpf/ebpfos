#!/usr/bin/env python3
"""Report real signal-hook switching with separate native Linux signal actions."""
import argparse,csv,gzip,json,re,statistics,subprocess,sys,tempfile
from pathlib import Path
from extract import raw,rows,target_id
HERE=Path(__file__).resolve().parent
def main():
 p=argparse.ArgumentParser();p.add_argument('--run',required=True,type=Path);p.add_argument('--out',required=True,type=Path);p.add_argument('--authority-baseline',type=Path);a=p.parse_args();a.out.mkdir(parents=True,exist_ok=True)
 with tempfile.TemporaryDirectory(prefix='rt-sigabi-prior-') as d:
  subprocess.run([sys.executable,str(HERE/'extract_fault.py'),'--run',str(a.run),'--out',d,*(['--authority-baseline',str(a.authority_baseline)] if a.authority_baseline else [])],check=True)
  for f in Path(d).glob('*.csv'):(a.out/('prior-'+f.name)).write_bytes(f.read_bytes())
 checks=[];tables={}
 def check(name,result):
  assert result,name
  checks.append(dict(check=name,passed=1))
 for mode in ['native','compiled']:
  root=a.run/mode;check(mode+' controller completed',raw(root,'control.rc').strip()=='0')
  for name in ['sigabi-operations','sigabi-programs','sigabi-trials','sigabi-counts','sigabi-removal','sigabi-cases','sigabi-times','sigabi-libc-observer']:tables.setdefault(name,[]).extend(dict(r,implementation=mode) for r in rows(root,name))
  check(mode+' eight publication histories',len(rows(root,'sigabi-trials'))==8)
  cases=rows(root,'sigabi-cases');check(mode+' 32 actual signal action/mask/restoration cases',len(cases)==32 and all(r['handler_ignored']==r['blocked']==r['restored']=='1' and r['status']=='0' for r in cases))
  observer=rows(root,'sigabi-libc-observer')[0];check(mode+' libc whole-record restoration counterexample retained',observer['handler_equal']==observer['mask_equal']=='1' and observer['old_full_equal']=='0' and int(observer['before_flags'])^int(observer['after_flags'])==0x4000000)
 check('all 32 exact native Linux signal results agree',rows(a.run/'native','sigabi-cases')==rows(a.run/'compiled','sigabi-cases'))
 for i in range(8):check('BusyBox output through signal version '+str(i),raw(a.run/'native',f'sigabi-busybox-{i}.stdout')==raw(a.run/'compiled',f'sigabi-busybox-{i}.stdout') and len(raw(a.run/'compiled',f'sigabi-busybox-{i}.stdout').splitlines())==32)
 check('BusyBox output after signal-hook removal',raw(a.run/'native','sigabi-absent-0.stdout')==raw(a.run/'compiled','sigabi-absent-0.stdout'))
 trials=rows(a.run/'compiled','sigabi-trials')
 for i,r in enumerate(trials):check('whole old signal-hook call '+str(i),r['held_in_flight']=='1' and r['result']=='0' and r['held_first']==r['held_last']==r['old_version'] and r['epoch']==str(i+2) and r['other_journals_unchanged']=='1' and r['observer_cpu']=='2' and r['publisher_cpu']=='0')
 gates=sum([rows(a.run/'compiled','sigabi-gate-'+str(i)) for i in range(8)],[]);tables['sigabi-gates']=gates
 check('all eight old calls explicitly released without expiry',len(gates)==8 and all(r['seen']=='1' and r['bad']=='0' and r['cpu']=='1' and 0<int(r['progress'])<8388608 and int(r['pending'])&int(r['mask'])==int(r['mask']) and r['task']!=r['parent'] for r in gates))
 counts=rows(a.run/'compiled','sigabi-counts');final=[r for r in counts if r['trial']=='8'];check('18 hook observations',len(counts)==18)
 check('both versions execute real BusyBox signal calls',len(final)==2 and all(int(r['entered'])>0 and int(r['busybox'])>0 for r in final))
 check('configured void hook conserves calls after removal',all(r['entered']==r['completed']==r['zero'] and r['nonzero']==r['bad']=='0' for r in final))
 check('eight old hook calls complete',sum(int(r['held_entered']) for r in final)==sum(int(r['held_completed']) for r in final)==8)
 programs=rows(a.run/'compiled','sigabi-programs');check('two actual typed void entry loads',len(programs)==2 and all(r['entry']=='sigaction_compat_abi' and r['btf_target']==target_id(a.run,'sigaction_compat_abi','58284') and int(r['id'])>0 and int(r['jit_bytes'])>0 for r in programs))
 ops=rows(a.run/'compiled','sigabi-operations')
 for op,count in [(12,1),(6,8),(11,1)]:check('compiled policy operation '+str(op),len([r for r in ops if r['operation']==str(op) and r['result']=='0'])==count)
 removal=rows(a.run/'compiled','sigabi-removal')[0];check('hook absent at epoch ten preserves five other journals',removal['state']=='4' and removal['epoch']=='10' and removal['other_journals_unchanged']=='1')
 tables['source-regression']=[]
 for name in ['source.bc','secondary-source.bc','allocator-source.bc','wait-source.bc','fault-source.bc',*['fields'+str(i)+'.tsv' for i in range(1,11)]]:
  previous=a.authority_baseline or Path('results/rt-busybox-random-20261014-07');equal=gzip.decompress((a.run/(name+'.gz')).read_bytes())==gzip.decompress((previous/(name+'.gz')).read_bytes());check(name+' unchanged in original five groups',equal);tables['source-regression'].append(dict(input=name,byte_equal=int(equal),previous=str(previous)))
 for i in [11,12]:check('configured hook has empty kernel write set '+str(i),raw(a.run,'fields'+str(i)+'.tsv').splitlines()==['function\tbtf_id\toffset\tsize'])
 tables['verifier']=[]
 for mode,names in [('native',['sigabi-native-verifier']),('compiled',['manager-verifier','sigabi-v1-verifier','sigabi-v2-verifier'])]:
  for name in names:
   log=raw(a.run/mode,name+'.log');m=re.search(r'processed (\d+) insns \(limit (\d+)\)',log);check(mode+' '+name+' admitted unchanged budget',bool(m) and m[2]=='1000000');tables['verifier'].append(dict(implementation=mode,program=name,processed=m[1],limit=m[2]))
 tables['timings']=[]
 def timing(metric,mode,values):tables['timings'].append(dict(metric=metric,implementation=mode,samples=len(values),minimum_ns=min(values),median_ns=statistics.median(values),maximum_ns=max(values)))
 timing('signal_hook_switch','compiled',[int(r['elapsed_ns']) for r in trials]);timing('signal_hook_removal','compiled',[int(removal['elapsed_ns'])])
 for mode in ['native','compiled']:timing('four_signal_action_cases',mode,[int(r['elapsed_ns']) for r in rows(a.run/mode,'sigabi-times')])
 tables['checks']=checks
 for name,data in tables.items():
  with (a.out/(name+'.csv')).open('w',newline='') as f:
   w=csv.DictWriter(f,fieldnames=list(data[0]),lineterminator='\n');w.writeheader();w.writerows(data)
  assert (a.out/(name+'.csv')).stat().st_size<=1000000
 print(json.dumps(dict(signal_hook_checks=len(checks),failures=0)))
if __name__=='__main__':main()
