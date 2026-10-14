#!/usr/bin/env python3
"""Check two actual compiled components and their independent registration sets."""
import argparse,csv,gzip,json,statistics,subprocess,sys,tempfile
from pathlib import Path
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from extract import raw,rows

def main():
 p=argparse.ArgumentParser();p.add_argument('--run',type=Path,required=True);p.add_argument('--out',type=Path,required=True);a=p.parse_args();a.out.mkdir(parents=True,exist_ok=True)
 with tempfile.TemporaryDirectory(prefix='rt-multi-primary-') as directory:
  subprocess.run([sys.executable,str(HERE/'extract_setup.py'),'--merge','--run',str(a.run),'--regression','results/rt-bootstrap-filesystem-regression-20261014-01','--out',directory],check=True)
  for file in Path(directory).glob('*.csv'):(a.out/('primary-'+file.name)).write_bytes(file.read_bytes())
 checks=[];tables={}
 def check(name,condition):
  assert condition,name
  checks.append(dict(check=name,passed=1))
 for mode in ['native','compiled']:
  directory=a.run/mode
  for name in ['secondary-operations','secondary-programs','secondary-trials','secondary-counts','secondary-removal']:tables.setdefault(name,[]).extend(dict(row,implementation=mode) for row in rows(directory,name))
  check(mode+' eight secondary workload histories',len(rows(directory,'secondary-trials'))==8 and raw(directory,'control.rc').strip()=='0')
 for i in range(8):check('secondary BusyBox output '+str(i),raw(a.run/'native',f'secondary-busybox-{i}.stdout')==raw(a.run/'compiled',f'secondary-busybox-{i}.stdout') and len(raw(a.run/'compiled',f'secondary-busybox-{i}.stdout').splitlines())==32)
 check('secondary absent BusyBox output',raw(a.run/'native','secondary-absent-0.stdout')==raw(a.run/'compiled','secondary-absent-0.stdout') and len(raw(a.run/'compiled','secondary-absent-0.stdout').splitlines())==32)
 directory=a.run/'compiled';trials=rows(directory,'secondary-trials')
 for i,row in enumerate(trials):
  check('secondary whole file-open call '+str(i),row['held_in_flight']=='1' and row['update_result']=='0' and row['held_first']==row['held_last']==row['old_version'])
  check('secondary independent epoch and rollback '+str(i),row['epoch']==str(i+2) and row['rollback_result']=='-22' and row['rollback_epoch']==str(i+1) and row['rollback_applied']=='0' and row['primary_unchanged']=='1')
 observations=rows(directory,'secondary-counts');check('54 conserved filesystem observations',len(observations)==54 and all(row['entered']==row['completed'] and int(row['entered'])==int(row['zero'])+int(row['nonzero']) and row['bad']=='0' for row in observations))
 final=[row for row in observations if row['trial']=='8'];check('all three filesystem originals execute in both versions',len(final)==6 and all(int(row['entered'])>0 for row in final))
 check('all filesystem originals have real BusyBox callers in both versions',all(int(row['busybox'])>0 for row in final))
 check('eight held file-open calls finish in their original version',sum(int(row['held_entered']) for row in final)==sum(int(row['held_completed']) for row in final)==8)
 programs=rows(directory,'secondary-programs');check('six real typed filesystem program loads',len(programs)==6 and all(int(row['id'])>0 and int(row['btf_target'])>0 and int(row['jit_bytes'])>0 for row in programs))
 ops=rows(directory,'secondary-operations');check('secondary initial publication uses compiled group bind',len([row for row in ops if row['operation']=='12' and row['result']=='0'])==1)
 check('eight secondary refused updates reverse their prefix',len([row for row in ops if row['operation']=='6' and row['result']=='-22'])==8)
 check('eight successful independent secondary updates',len([row for row in ops if row['operation']=='6' and row['result']=='0'])==8)
 check('three secondary synchronous inverse steps',len([row for row in ops if row['operation']=='11' and row['result']=='0'])==3)
 removal=rows(directory,'secondary-removal')[0];check('secondary removal preserves the published primary journal',removal['state']=='4' and removal['epoch']=='10' and removal['primary_unchanged']=='1')
 check('completed file data survives removal in both guests',all(rows(a.run/mode,'secondary-removal')[0]['live_file_equal']=='1' for mode in ['native','compiled']))
 tables['source-regression']=[]
 for actual,old,name in [('source.bc','results/rt-busybox-vma-20261014-04','source.bc'),('fields1.tsv','results/rt-busybox-vma-20261014-04','fields1.tsv'),('fields2.tsv','results/rt-busybox-vma-20261014-04','fields2.tsv'),('secondary-source.bc','results/rt-native-entry-lifecycle-20261014-02','source.bc'),('fields3.tsv','results/rt-native-entry-lifecycle-20261014-02','fields1.tsv'),('fields4.tsv','results/rt-native-entry-lifecycle-20261014-02','fields2.tsv')]:
  equal=gzip.decompress((a.run/(actual+'.gz')).read_bytes())==gzip.decompress((Path(old)/(name+'.gz')).read_bytes());check(actual+' retains preceding original source/authority',equal);tables['source-regression'].append(dict(input=actual,byte_equal=int(equal),previous=old))
 tables['timings']=[]
 for metric,values in [('three_entry_switch',[int(row['update_ns']) for row in trials]),('three_entry_failed_update_and_reverse',[int(row['elapsed_ns']) for row in ops if row['operation']=='6' and row['result']=='-22']),('three_entry_removal',[int(removal['remove_ns'])])]:tables['timings'].append(dict(metric=metric,samples=len(values),minimum_ns=min(values),median_ns=statistics.median(values),maximum_ns=max(values)))
 tables['checks']=checks
 for name,data in tables.items():
  with (a.out/(name+'.csv')).open('w',newline='') as file:
   writer=csv.DictWriter(file,fieldnames=list(data[0]),lineterminator='\n');writer.writeheader();writer.writerows(data)
  assert (a.out/(name+'.csv')).stat().st_size<=1000000
 print(json.dumps(dict(multiple_component_checks=len(checks),failures=0)))
if __name__=='__main__':main()
