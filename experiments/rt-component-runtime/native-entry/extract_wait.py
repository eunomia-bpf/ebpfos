#!/usr/bin/env python3
"""Extract four actual BusyBox component histories and native wait results."""
import argparse,csv,gzip,json,statistics,subprocess,sys,tempfile
from pathlib import Path
from extract import raw,rows,target_id
HERE=Path(__file__).resolve().parent

def main():
 p=argparse.ArgumentParser();p.add_argument('--run',required=True,type=Path);p.add_argument('--out',required=True,type=Path);p.add_argument('--authority-baseline',type=Path);a=p.parse_args();a.out.mkdir(parents=True,exist_ok=True)
 with tempfile.TemporaryDirectory(prefix='rt-wait-prior-') as d:
  subprocess.run([sys.executable,str(HERE/'extract_allocator.py'),'--run',str(a.run),'--out',d,*(['--authority-baseline',str(a.authority_baseline)] if a.authority_baseline else [])],check=True)
  for f in Path(d).glob('*.csv'):(a.out/('prior-'+f.name)).write_bytes(f.read_bytes())
 def joined(mode,name):
  return sum([rows(a.run/mode,name+'-'+str(i)) for i in range(8)],[])
 checks=[];tables={}
 def check(name,result):
  assert result,name
  checks.append(dict(check=name,passed=1))
 for mode in ['native','compiled']:
  check(mode+' complete workload',raw(a.run/mode,'control.rc').strip()=='0')
  for name in ['wait-operations','wait-programs','wait-trials','wait-counts','wait-removal']:tables.setdefault(name,[]).extend(dict(r,implementation=mode) for r in rows(a.run/mode,name))
  for name in ['wait-cases','wait-times']:tables.setdefault(name,[]).extend(dict(r,implementation=mode) for r in joined(mode,name))
  check(mode+' eight wait histories',len(rows(a.run/mode,'wait-trials'))==8)
 for trial in range(8):
  text=raw(a.run/'compiled',f'wait-busybox-{trial}.stdout');check('BusyBox wait result '+str(trial),text==raw(a.run/'native',f'wait-busybox-{trial}.stdout') and text.splitlines()==['wait '+str(i) for i in range(16)])
 check('wait absence result',raw(a.run/'compiled','wait-absent-0.stdout')==raw(a.run/'native','wait-absent-0.stdout'))
 trials=rows(a.run/'compiled','wait-trials')
 for i,r in enumerate(trials):check('whole-call wait publication '+str(i),r['held_in_flight']=='1' and r['result']=='0' and r['held_first']==r['held_last']==r['old_version'] and r['epoch']==str(i+2) and r['other_journals_unchanged']=='1')
 gates=joined('compiled','wait-gate');tables['wait-gate']=gates;check('eight explicit independent releases without loop expiry',len(gates)==8 and all(r['seen']=='1' and r['bad']=='0' and r['cpu']=='1' and r['parent_cpu']=='3' and 0<int(r['progress'])<8388608 and int(r['pending'])&int(r['mask'])==int(r['mask']) and int(r['task'])>0 and len({r['task'],r['parent'],r['launcher']})==3 for r in gates))
 publication=joined('compiled','wait-publication');tables['wait-publication']=publication;check('eight independent observer and publisher CPU records',len(publication)==8 and all(r['observer_cpu']=='2' and r['publisher_cpu']=='0' and r['held']=='1' and r['other_journals_unchanged']=='1' for r in publication))
 counts=rows(a.run/'compiled','wait-counts');final=[r for r in counts if r['trial']=='8']
 check('18 wait observations',len(counts)==18)
 check('both versions execute on actual BusyBox calls',len(final)==2 and all(int(r['entered'])>0 and int(r['busybox'])>0 for r in final))
 check('both versions reject unselected child wakeups',all(int(r['zero'])>0 and int(r['nonzero'])>0 for r in final))
 check('wait calls conserved after removal',all(r['entered']==r['completed'] and int(r['entered'])==int(r['zero'])+int(r['nonzero']) and r['bad']=='0' for r in final))
 check('eight old wait calls complete',sum(int(r['held_entered']) for r in final)==sum(int(r['held_completed']) for r in final)==8)
 programs=rows(a.run/'compiled','wait-programs');check('two actual typed wait program loads',len(programs)==2 and all(r['entry']=='pid_child_should_wake' and r['btf_target']==target_id(a.run,'pid_child_should_wake','53902') and int(r['id'])>0 and int(r['jit_bytes'])>0 for r in programs))
 mapcontrol=rows(a.run/'compiled','wait-map-control');tables['wait-map-control']=mapcontrol;check('both owned wait maps refuse external writes',len(mapcontrol)==2 and all(r['result']=='-1' and r['errno']=='1' and r['unchanged']=='1' for r in mapcontrol))
 ops=rows(a.run/'compiled','wait-operations');check('initial wait bind is compiled',len([r for r in ops if r['operation']=='12' and r['result']=='0'])==1)
 check('eight compiled wait updates',len([r for r in ops if r['operation']=='6' and r['result']=='0'])==8)
 check('one compiled wait inverse',len([r for r in ops if r['operation']=='11' and r['result']=='0'])==1)
 removal=rows(a.run/'compiled','wait-removal')[0];check('wait absent at10 preserves three journals',removal['state']=='4' and removal['epoch']=='10' and removal['other_journals_unchanged']=='1')
 cases=joined('compiled','wait-cases');check('256 child wait state differentials',len(cases)==256 and cases==joined('native','wait-cases'))
 check('all three wait selectors are exercised',set(r['id_type'] for r in cases)=={'0','1','2'})
 check('wait observations retain status until consumption',all(r['waitid_result']=='0' and r['code']=='1' and int(r['observed_status'])==int(r['exit_code']) and int(r['wait_status'])==int(r['exit_code'])*256 and r['consumed']=='1' and r['again_result']=='-1' and r['again_errno']=='10' for r in cases))
 tables['source-regression']=[]
 for name in ['source.bc','secondary-source.bc','allocator-original.bc','allocator-source.bc',*['fields'+str(i)+'.tsv' for i in range(1,7)]]:
  old=(a.authority_baseline or Path('results/rt-busybox-allocator-20261014-04'))/(name+'.gz');equal=gzip.decompress((a.run/(name+'.gz')).read_bytes())==gzip.decompress(old.read_bytes());check(name+' unchanged in old three components',equal);tables['source-regression'].append(dict(input=name,byte_equal=int(equal),previous=str(old.parent)))
 times=[int(r['elapsed_ns']) for r in trials];tables['timings']=[dict(metric='wait_switch',implementation='compiled',samples=8,minimum_ns=min(times),median_ns=statistics.median(times),maximum_ns=max(times)),dict(metric='wait_removal',implementation='compiled',samples=1,minimum_ns=removal['elapsed_ns'],median_ns=removal['elapsed_ns'],maximum_ns=removal['elapsed_ns'])]
 for mode in ['native','compiled']:
  times=[int(r['elapsed_ns']) for r in joined(mode,'wait-times')];tables['timings'].append(dict(metric='fork_exec_observe_reap',implementation=mode,samples=len(times),minimum_ns=min(times),median_ns=statistics.median(times),maximum_ns=max(times)))
 tables['checks']=checks
 for name,data in tables.items():
  with (a.out/(name+'.csv')).open('w',newline='') as f:
   w=csv.DictWriter(f,fieldnames=list(data[0]),lineterminator='\n');w.writeheader();w.writerows(data)
  assert (a.out/(name+'.csv')).stat().st_size<=1000000
 print(json.dumps(dict(wait_checks=len(checks),failures=0)))
if __name__=='__main__':main()
