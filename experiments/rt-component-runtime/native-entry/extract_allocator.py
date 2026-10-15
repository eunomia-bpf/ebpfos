#!/usr/bin/env python3
"""Check actual per-CPU allocator replacement alongside two BusyBox components."""
import argparse,csv,gzip,json,statistics,subprocess,sys,tempfile
from pathlib import Path
from extract import rows,raw,target_id
HERE=Path(__file__).resolve().parent

def main():
 p=argparse.ArgumentParser();p.add_argument('--run',required=True,type=Path);p.add_argument('--out',required=True,type=Path);p.add_argument('--authority-baseline',type=Path);a=p.parse_args();a.out.mkdir(parents=True,exist_ok=True)
 with tempfile.TemporaryDirectory(prefix='rt-allocator-prior-') as temp:
  subprocess.run([sys.executable,str(HERE/'extract_multi.py'),'--run',str(a.run),'--out',temp,*(['--authority-baseline',str(a.authority_baseline)] if a.authority_baseline else [])],check=True)
  for f in Path(temp).glob('*.csv'):(a.out/('prior-'+f.name)).write_bytes(f.read_bytes())
 checks=[];tables={}
 def check(name,result):
  assert result,name
  checks.append(dict(check=name,passed=1))
 for mode in ['native','compiled']:
  directory=a.run/mode
  check(mode+' complete workload',raw(directory,'control.rc').strip()=='0')
  for name in ['allocator-operations','allocator-programs','allocator-trials','allocator-counts','allocator-removal']:tables.setdefault(name,[]).extend(dict(row,implementation=mode) for row in rows(directory,name))
  check(mode+' eight allocator trials',len(rows(directory,'allocator-trials'))==8)
 for i in range(8):check('allocator BusyBox result '+str(i),raw(a.run/'native',f'allocator-busybox-{i}.stdout')==raw(a.run/'compiled',f'allocator-busybox-{i}.stdout') and raw(a.run/'compiled',f'allocator-busybox-{i}.stdout').splitlines()==['allocator '+str(i) for i in range(4)])
 check('allocator absence workload matches native',raw(a.run/'native','allocator-absent-0.stdout')==raw(a.run/'compiled','allocator-absent-0.stdout'))
 trials=rows(a.run/'compiled','allocator-trials')
 for i,row in enumerate(trials):
  check('allocator whole-call switch '+str(i),row['held_in_flight']=='1' and row['result']=='0' and row['held_first']==row['held_last']==row['old_version'] and row['epoch']==str(i+2) and row['other_journals_unchanged']=='1')
 counts=rows(a.run/'compiled','allocator-counts');final=[row for row in counts if row['trial']=='8']
 check('18 allocator observation records',len(counts)==18)
 check('both actual allocator versions run from BusyBox',len(final)==2 and all(int(row['entered'])>0 and int(row['busybox'])>0 for row in final))
 check('final allocator calls conserved',all(row['entered']==row['completed'] and row['bad']=='0' for row in final))
 check('eight old allocator calls complete in their version',sum(int(row['held_entered']) for row in final)>=8 and sum(int(row['held_entered']) for row in final)==sum(int(row['held_completed']) for row in final))
 programs=rows(a.run/'compiled','allocator-programs');check('two actual typed allocator loads',len(programs)==2 and all(row['entry']=='pcpu_block_update' and row['btf_target']==target_id(a.run,'pcpu_block_update','52319') and int(row['id'])>0 and int(row['jit_bytes'])>0 for row in programs))
 operations=rows(a.run/'compiled','allocator-operations')
 check('missing source writer authority rejects',any(row['trial']=='-2' and row['operation']=='1' and row['result']=='-13' for row in operations) and 'field authority' in raw(a.run/'compiled','allocator-missing-authority-control.log'))
 check('allocator compiled initial set publication',len([row for row in operations if row['operation']=='12' and row['result']=='0'])==1)
 check('eight allocator compiled updates',len([row for row in operations if row['operation']=='6' and row['result']=='0'])==8)
 check('one allocator compiled inverse',len([row for row in operations if row['operation']=='11' and row['result']=='0'])==1)
 removal=rows(a.run/'compiled','allocator-removal')[0];check('allocator absent at10 preserves both other journals',removal['state']=='4' and removal['epoch']=='10' and removal['other_journals_unchanged']=='1')
 native=rows(a.run/'native','allocator-samples');tables['allocator-samples']=native;check('32 complete native allocator state transitions',len(native)==32)
 replay=rows(a.run/'compiled','allocator-replay');tables['allocator-replay']=replay
 check('64 original allocator state differentials',len(replay)==64 and all(row['equal']=='1' for row in replay) and all(len([row for row in replay if row['version']==str(v)])==32 for v in [1,2]))
 tables['source-regression']=[]
 for name in ['source.bc','secondary-source.bc','fields1.tsv','fields2.tsv','fields3.tsv','fields4.tsv']:
  old=(a.authority_baseline or Path('results/rt-prepare-multi-regression-20261014-01'))/(name+'.gz');equal=gzip.decompress((a.run/(name+'.gz')).read_bytes())==gzip.decompress(old.read_bytes());check(name+' unchanged for existing components',equal);tables['source-regression'].append(dict(input=name,byte_equal=int(equal),previous=str(old.parent)))
 values=[int(row['elapsed_ns']) for row in trials];tables['timings']=[dict(metric='allocator_switch',samples=len(values),minimum_ns=min(values),median_ns=statistics.median(values),maximum_ns=max(values)),dict(metric='allocator_removal',samples=1,minimum_ns=removal['elapsed_ns'],median_ns=removal['elapsed_ns'],maximum_ns=removal['elapsed_ns'])]
 tables['checks']=checks
 for name,data in tables.items():
  with (a.out/(name+'.csv')).open('w',newline='') as f:
   w=csv.DictWriter(f,fieldnames=list(data[0]),lineterminator='\n');w.writeheader();w.writerows(data)
  assert (a.out/(name+'.csv')).stat().st_size<=1000000
 print(json.dumps(dict(allocator_checks=len(checks),failures=0)))
if __name__=='__main__':main()
