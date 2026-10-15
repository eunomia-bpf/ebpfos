#!/usr/bin/env python3
"""Check two actual compiled components and their independent registration sets."""
import argparse,csv,gzip,json,statistics,subprocess,sys,tempfile
from pathlib import Path
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from extract import raw,rows

def main():
 p=argparse.ArgumentParser();p.add_argument('--run',type=Path,required=True);p.add_argument('--out',type=Path,required=True);p.add_argument('--prepare',action='store_true');p.add_argument('--authority-baseline',type=Path);a=p.parse_args();a.wheel=a.prepare;count=3;a.out.mkdir(parents=True,exist_ok=True)
 with tempfile.TemporaryDirectory(prefix='rt-multi-primary-') as directory:
  subprocess.run([sys.executable,str(HERE/'extract_setup.py'),'--merge','--run',str(a.run),'--regression','results/rt-bootstrap-filesystem-regression-20261014-01','--saved-regression',str(HERE/'multi-data'),'--out',directory,*(['--authority-baseline',str(a.authority_baseline)] if a.authority_baseline else [])],check=True)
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
 observations=rows(directory,'secondary-counts');check(str(18*count)+' conserved component observations',len(observations)==18*count and all(row['entered']==row['completed'] and int(row['entered'])==int(row['zero'])+int(row['nonzero']) and row['bad']=='0' for row in observations))
 final=[row for row in observations if row['trial']=='8'];check('all component originals execute in both versions',len(final)==2*count and all(int(row['entered'])>0 for row in final))
 check('all filesystem originals have real BusyBox callers in both versions',all(int(row['busybox'])>0 for row in final))
 check('eight held file-open calls finish in their original version',sum(int(row['held_entered']) for row in final)==sum(int(row['held_completed']) for row in final)==8)
 programs=rows(directory,'secondary-programs');check(str(2*count)+' real typed component program loads',len(programs)==2*count and all(int(row['id'])>0 and int(row['btf_target'])>0 and int(row['jit_bytes'])>0 for row in programs))
 ops=rows(directory,'secondary-operations');check('secondary initial publication uses compiled group bind',len([row for row in ops if row['operation']=='12' and row['result']=='0'])==1)
 check('eight secondary refused updates reverse their prefix',len([row for row in ops if row['operation']=='6' and row['result']=='-22'])==8)
 check('eight successful independent secondary updates',len([row for row in ops if row['operation']=='6' and row['result']=='0'])==8)
 check(str(count)+' secondary synchronous inverse steps',len([row for row in ops if row['operation']=='11' and row['result']=='0'])==count)
 removal=rows(directory,'secondary-removal')[0];check('secondary removal preserves the published primary journal',removal['state']=='4' and removal['epoch']=='10' and removal['primary_unchanged']=='1')
 check('completed file data survives removal in both guests',all(rows(a.run/mode,'secondary-removal')[0]['live_file_equal']=='1' for mode in ['native','compiled']))
 tables['source-regression']=[]
 for actual,old,name in [('source.bc','results/rt-busybox-vma-20261014-04','source.bc'),('fields1.tsv','results/rt-busybox-vma-20261014-04','fields1.tsv'),('fields2.tsv','results/rt-busybox-vma-20261014-04','fields2.tsv'),('secondary-source.bc','results/rt-native-entry-lifecycle-20261014-02','source.bc'),('fields3.tsv','results/rt-native-entry-lifecycle-20261014-02','fields1.tsv'),('fields4.tsv','results/rt-native-entry-lifecycle-20261014-02','fields2.tsv')]:
  if a.wheel and actual=='secondary-source.bc':continue
  previous=a.authority_baseline/(actual+'.gz') if a.authority_baseline else Path(old)/(name+'.gz');equal=gzip.decompress((a.run/(actual+'.gz')).read_bytes())==gzip.decompress(previous.read_bytes());check(actual+' retains preceding original source/authority',equal);tables['source-regression'].append(dict(input=actual,byte_equal=int(equal),previous=str(previous.parent)))
 if a.wheel:
  terminal={}
  for mode in ['native','compiled']:
   cases=[]
   for trial in range(8):cases.extend(rows(a.run/mode,'terminal-'+str(trial)))
   terminal[mode]=cases;tables.setdefault('terminal-cases',[]).extend(dict(row,implementation=mode) for row in cases)
   check(mode+' 32 actual terminal timeout reads',len(cases)==32 and all(row['vmin']=='0' and row['vtime']=='1' and row['status']==row['bytes']=='0' and int(row['elapsed_ns'])>=50000000 for row in cases))
  keys=['trial','index','vmin','vtime','status','bytes'];check('terminal results match separate native Linux',[[row[key] for key in keys] for row in terminal['native']]==[[row[key] for key in keys] for row in terminal['compiled']])
  native=rows(a.run/'native','wheel-samples');tables['wheel-samples']=native;check('32 actual native wheel input/index/output observations',len(native)==32)
  replay=rows(directory,'wheel-replay');tables['wheel-replay']=replay;check('both compiled versions match all64 native wheel outputs',len(replay)==64 and all(row['equal']=='1' and row['native_result']==row['compiled_result'] and row['native_bucket']==row['compiled_bucket'] for row in replay))
  for version in ['1','2']:
   selected=[row for row in replay if row['version']==version];check('wheel version '+version+' preserves recorded native inputs',len(selected)==32 and all((row['expires'],row['clk'],row['native_bucket'],row['native_result'])==(sample['expires'],sample['clk'],sample['bucket'],sample['result']) for row,sample in zip(selected,native)))
 if a.prepare:
  history=rows(directory,'preparation');tables['preparation']=history;check('one refused-candidate preparation history',len(history)==1);entry=history[0]
  check('actual verifier refusal reverses three owned programs',entry['prefix']==entry['closed']=='3' and entry['load_failure']==entry['failure']=='-13' and entry['count_after_failure']==entry['cleanup_error']=='0' and entry['epoch_after_failure']=='4')
  check('candidate retry retains monotonic epochs',entry['retry_count']=='1' and entry['retry_epoch']=='5' and entry['final_count']=='0' and entry['final_epoch']=='6' and entry['released']=='1')
  check('stale candidate release leaves retry live',entry['stale_release']=='-116' and entry['unchanged']==entry['retry_open']=='1')
  check('candidate failure preserves the live primary journal',entry['primary_unchanged']=='1')
  loads=[row for row in ops if row['operation']=='13'];check('three candidate loads then refusal and retry',len(loads)==5 and all(int(row['result'])>=0 for row in loads[:3]) and loads[3]['result']=='-13' and int(loads[4]['result'])>=0)
  check('stale cleanup exercises a reused descriptor number',loads[0]['result']==loads[4]['result'])
  check('shared candidate map ownership remains enforced',any(row['trial']=='-3' and row['operation']=='1' and row['result']=='-16' for row in ops) and 'map is exclusively owned by another BPF program' in raw(directory,'candidate-shared-map-verifier.log'))
  check('actual timer entry retains scalar-output rejection',"invalid mem access 'scalar'" in raw(directory,'refused-wheel-verifier.log') and 'type tag is not supported' in raw(directory,'refused-wheel-verifier.log'))
 tables['timings']=[]
 if a.prepare:
  for name,selected in [('candidate_refusal_and_three_program_release',[row for row in ops if row['operation']=='13' and row['result']=='-13']),('candidate_retry',[loads[4]]),('candidate_release',[row for row in ops if row['operation']=='14' and row['result']=='0'])]:
   values=[int(row['elapsed_ns']) for row in selected];tables['timings'].append(dict(metric=name,samples=len(values),minimum_ns=min(values),median_ns=statistics.median(values),maximum_ns=max(values)))
 for metric,values in [('three_entry_switch',[int(row['update_ns']) for row in trials]),('three_entry_failed_update_and_reverse',[int(row['elapsed_ns']) for row in ops if row['operation']=='6' and row['result']=='-22']),('three_entry_removal',[int(removal['remove_ns'])])]:tables['timings'].append(dict(metric=metric,samples=len(values),minimum_ns=min(values),median_ns=statistics.median(values),maximum_ns=max(values)))
 tables['checks']=checks
 for name,data in tables.items():
  with (a.out/(name+'.csv')).open('w',newline='') as file:
   writer=csv.DictWriter(file,fieldnames=list(data[0]),lineterminator='\n');writer.writeheader();writer.writerows(data)
  assert (a.out/(name+'.csv')).stat().st_size<=1000000
 print(json.dumps(dict(multiple_component_checks=len(checks),failures=0)))
if __name__=='__main__':main()
