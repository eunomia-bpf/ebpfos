#!/usr/bin/env python3
"""Extract actual address faults and five independently published components."""
import argparse,csv,gzip,json,re,statistics,subprocess,sys,tempfile
from pathlib import Path
from extract import raw,rows,target_id
HERE=Path(__file__).resolve().parent
def main():
 p=argparse.ArgumentParser();p.add_argument('--run',required=True,type=Path);p.add_argument('--out',required=True,type=Path);p.add_argument('--authority-baseline',type=Path);a=p.parse_args();a.out.mkdir(parents=True,exist_ok=True)
 with tempfile.TemporaryDirectory(prefix='rt-fault-prior-') as d:
  subprocess.run([sys.executable,str(HERE/'extract_wait.py'),'--run',str(a.run),'--out',d,*(['--authority-baseline',str(a.authority_baseline)] if a.authority_baseline else [])],check=True)
  for f in Path(d).glob('*.csv'):(a.out/('prior-'+f.name)).write_bytes(f.read_bytes())
 checks=[];tables={}
 def check(name,result):
  assert result,name
  checks.append(dict(check=name,passed=1))
 for mode in ['native','compiled']:
  root=a.run/mode;check(mode+' full controller completed',raw(root,'control.rc').strip()=='0')
  for name in ['fault-operations','fault-programs','fault-trials','fault-counts','fault-removal','fault-cases','fault-times','fault-return-words']:tables.setdefault(name,[]).extend(dict(r,implementation=mode) for r in rows(root,name))
  check(mode+' eight publication workload histories',len(rows(root,'fault-trials'))==8)
  cases=rows(root,'fault-cases');check(mode+' 96 actual user faults',len(cases)==96 and all(r['signal']=='11' and int(r['zero_delta'])+int(r['nonzero_delta'])==1 for r in cases))
  times=rows(root,'fault-times');check(mode+' 256 ordinary mapped page values retained',len(times)==8 and all(r['pages']=='32' and r['content_equal']=='1' for r in times))
 check('96 original Linux classifier and SIGSEGV results match',rows(a.run/'native','fault-cases')==rows(a.run/'compiled','fault-cases'))
 cases=rows(a.run/'native','fault-cases');expected=[0,0,0,0,1,1,1,1,0,0,1,1]
 check('native results cover selected task limit and vsyscall exception',all(int(r['nonzero_delta'])==expected[int(r['index'])] for r in cases))
 for mode in ['native','compiled']:
  words=rows(a.run/mode,'fault-return-words');check(mode+' observes the declared Boolean return byte',len(words)==96 and all(int(r['low_byte'])==expected[int(r['index'])] and int(r['word'])&255==int(r['low_byte']) for r in words))
 check('native full-word observer error is exposed on 32 false returns',len([r for r in rows(a.run/'native','fault-return-words') if int(r['word'])!=0 and r['low_byte']=='0'])==32)
 for i in range(8):check('BusyBox output through fault version '+str(i),raw(a.run/'native',f'fault-busybox-{i}.stdout')==raw(a.run/'compiled',f'fault-busybox-{i}.stdout') and len(raw(a.run/'compiled',f'fault-busybox-{i}.stdout').splitlines())==32)
 check('BusyBox output after fault removal',raw(a.run/'native','fault-absent-0.stdout')==raw(a.run/'compiled','fault-absent-0.stdout'))
 trials=rows(a.run/'compiled','fault-trials')
 for i,r in enumerate(trials):check('old whole fault call and publication '+str(i),r['held_in_flight']=='1' and r['result']=='0' and r['held_first']==r['held_last']==r['old_version'] and r['epoch']==str(i+2) and r['other_journals_unchanged']=='1' and r['observer_cpu']=='2' and r['publisher_cpu']=='0')
 gates=sum([rows(a.run/'compiled','fault-gate-'+str(i)) for i in range(8)],[]);tables['fault-gates']=gates
 check('all eight held calls explicitly released without expiry',len(gates)==8 and all(r['seen']=='1' and r['bad']=='0' and r['cpu']=='1' and 0<int(r['progress'])<8388608 and int(r['pending'])&int(r['mask'])==int(r['mask']) and r['task']!=r['parent'] for r in gates))
 counts=rows(a.run/'compiled','fault-counts');final=[r for r in counts if r['trial']=='8']
 check('18 classifier observations',len(counts)==18)
 check('both classifier versions execute actual BusyBox faults',len(final)==2 and all(int(r['entered'])>0 and int(r['busybox'])>0 for r in final))
 check('both classifier branches execute in both versions',all(int(r['zero'])>0 and int(r['nonzero'])>0 for r in final))
 check('classifier calls conserved after removal',all(r['entered']==r['completed'] and int(r['entered'])==int(r['zero'])+int(r['nonzero']) and r['bad']=='0' for r in final))
 check('eight old classifier calls complete',sum(int(r['held_entered']) for r in final)==sum(int(r['held_completed']) for r in final)==8)
 programs=rows(a.run/'compiled','fault-programs');check('two actual typed classifier loads',len(programs)==2 and all(r['entry']=='fault_in_kernel_space' and r['btf_target']==target_id(a.run,'fault_in_kernel_space','44921') and int(r['id'])>0 and int(r['jit_bytes'])>0 for r in programs))
 ops=rows(a.run/'compiled','fault-operations');check('initial classifier publication is compiled',len([r for r in ops if r['operation']=='12' and r['result']=='0'])==1)
 check('eight compiled classifier updates',len([r for r in ops if r['operation']=='6' and r['result']=='0'])==8)
 check('one compiled classifier inverse',len([r for r in ops if r['operation']=='11' and r['result']=='0'])==1)
 removal=rows(a.run/'compiled','fault-removal')[0];check('classifier absent at ten preserves four journals',removal['state']=='4' and removal['epoch']=='10' and removal['other_journals_unchanged']=='1')
 tables['source-regression']=[]
 for name in ['source.bc','secondary-source.bc','allocator-original.bc','allocator-source.bc','wait-original.bc','wait-source.bc',*['fields'+str(i)+'.tsv' for i in range(1,9)]]:
  old=(a.authority_baseline or Path('results/rt-recovery-steps-20261014-02'))/(name+'.gz');equal=gzip.decompress((a.run/(name+'.gz')).read_bytes())==gzip.decompress(old.read_bytes());check(name+' unchanged in original four components',equal);tables['source-regression'].append(dict(input=name,byte_equal=int(equal),previous=str(old.parent)))
 for i in [9,10]:check('classifier empty kernel write set '+str(i),raw(a.run,'fields'+str(i)+'.tsv').splitlines()==['function\tbtf_id\toffset\tsize'])
 tables['verifier']=[]
 for mode,names in [('native',['fault-native-verifier']),('compiled',['manager-verifier','fault-v1-verifier','fault-v2-verifier'])]:
  for name in names:
   log=raw(a.run/mode,name+'.log');m=re.search(r'processed (\d+) insns \(limit (\d+)\)',log);check(mode+' '+name+' admitted unchanged budget',bool(m) and m[2]=='1000000');tables['verifier'].append(dict(implementation=mode,program=name,processed=m[1],limit=m[2]))
 tables['timings']=[]
 def timing(metric,mode,values):tables['timings'].append(dict(metric=metric,implementation=mode,samples=len(values),minimum_ns=min(values),median_ns=statistics.median(values),maximum_ns=max(values)))
 timing('fault_entry_switch','compiled',[int(r['elapsed_ns']) for r in trials]);timing('fault_entry_removal','compiled',[int(removal['elapsed_ns'])])
 for mode in ['native','compiled']:timing('map_fault_read_unmap_32_pages',mode,[int(r['elapsed_ns']) for r in rows(a.run/mode,'fault-times')])
 tables['checks']=checks
 for name,data in tables.items():
  with (a.out/(name+'.csv')).open('w',newline='') as f:
   w=csv.DictWriter(f,fieldnames=list(data[0]),lineterminator='\n');w.writeheader();w.writerows(data)
  assert (a.out/(name+'.csv')).stat().st_size<=1000000
 print(json.dumps(dict(fault_checks=len(checks),failures=0)))
if __name__=='__main__':main()
