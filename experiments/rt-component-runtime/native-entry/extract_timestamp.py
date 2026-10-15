#!/usr/bin/env python3
"""Report actual timestamp state writes and compatible entry switching."""
import argparse,csv,gzip,json,re,statistics,subprocess,sys,tempfile
from pathlib import Path
from extract import raw,rows,target_id
HERE=Path(__file__).resolve().parent
def main():
 p=argparse.ArgumentParser();p.add_argument('--run',type=Path,required=True);p.add_argument('--regression',type=Path,required=True);p.add_argument('--out',type=Path,required=True);p.add_argument('--authority-baseline',type=Path);a=p.parse_args();a.out.mkdir(parents=True,exist_ok=True)
 checks=[];tables={}
 def check(name,result):
  assert result,name
  checks.append(dict(check=name,passed=1))
 with tempfile.TemporaryDirectory(prefix='rt-timestamp-prior-') as d:
  subprocess.run([sys.executable,str(HERE/'extract_tracefs_lifecycle.py'),'--run',str(a.run),'--regression',str(a.regression),'--out',d,*(['--authority-baseline',str(a.authority_baseline)] if a.authority_baseline else [])],check=True)
  for n in ['checks','preceding-checks','eventfs-lifecycle','false-results','callback-prefixes']:
   tables['preceding-'+n]=list(csv.DictReader((Path(d)/(n+'.csv')).open()))
 for mode in ['native','compiled']:
  root=a.run/mode;check(mode+' controller completed',raw(root,'control.rc').strip()=='0')
  for name in ['timestamp-operations','timestamp-programs','timestamp-trials','timestamp-counts','timestamp-removal','timestamp-cases','timestamp-times','timestamp-kinds']:tables.setdefault(name,[]).extend(dict(r,implementation=mode) for r in rows(root,name))
  cases=rows(root,'timestamp-cases');check(mode+' 48 actual timestamp cases',len(cases)==48)
  for i in range(8):
   data=[r for r in cases if r['trial']==str(i)]
   check(mode+' exact retained inode timestamps and invalid updates '+str(i),len(data)==6 and all(r['retained_identity']==r['unchanged_on_error']=='1' and ((int(r['index'])<4 and r['result']==r['error']=='0' and r['atime_sec']==r['mtime_sec']==r['sec'] and r['atime_nsec']==r['mtime_nsec']==r['nsec']) or (int(r['index'])>=4 and r['result']=='-1' and r['error']=='22')) for r in data))
   clock=rows(root,'timestamp-clock-'+str(i));check(mode+' actual monotonic and refused coarse clock results '+str(i),len(clock)==1 and clock[0]==dict(trial=str(i),calls='16',ordered='1',normalized='1',coarse_errno='22',coarse_unchanged='1',libc_adjtimex_errno='38',raw_adjtimex_succeeded='1'))
   tables.setdefault('timestamp-clocks',[]).extend(dict(r,implementation=mode) for r in clock)
  kinds=rows(root,'timestamp-kinds');check(mode+' actual source normalizations checked',len(kinds)==(2 if mode=='compiled' else 1) and all(int(r['checked'])>0 and int(r['checked'])==sum(int(r[k]) for k in ['negative','normal','carry']) for r in kinds))
  check(mode+' normal, signed borrow and positive carry actually executed',all(int(r[k])>0 for r in kinds for k in ['negative','normal','carry']))
  # Native timestamps depend on each boot's clock. Compare its output against
  # its own actual input, and compare deterministic filesystem results across boots.
  counts=rows(root,'timestamp-counts');last=[r for r in counts if r['trial']=='8' and (mode=='compiled' or r['version']=='1')]
  check(mode+' actual output fields preserve normalization',last and all(r['entered']==r['completed']==r['zero'] and r['nonzero']==r['bad']=='0' for r in last))
 check('native Linux exact timestamp fields and errors agree',rows(a.run/'native','timestamp-cases')==rows(a.run/'compiled','timestamp-cases'))
 for i in range(8):check('BusyBox timestamp output '+str(i),raw(a.run/'native',f'timestamp-busybox-{i}.stdout')==raw(a.run/'compiled',f'timestamp-busybox-{i}.stdout') and len(raw(a.run/'compiled',f'timestamp-busybox-{i}.stdout').splitlines())==16)
 check('BusyBox timestamp output after entry inverse',raw(a.run/'native','timestamp-absent-0.stdout')==raw(a.run/'compiled','timestamp-absent-0.stdout'))
 trials=rows(a.run/'compiled','timestamp-trials');check('eight timestamp publication histories',len(trials)==8)
 for i,r in enumerate(trials):
  check('whole old timestamp call '+str(i),r['held_in_flight']=='1' and r['result']=='0' and r['held_first']==r['held_last']==r['old_version'] and r['epoch']==str(i+2) and r['other_journals_unchanged']=='1' and r['observer_cpu']=='2' and r['publisher_cpu']=='0')
 gates=sum([rows(a.run/'compiled','timestamp-gate-'+str(i)) for i in range(8)],[]);tables['timestamp-gates']=gates
 check('eight old timestamp calls explicitly released',len(gates)==8 and all(r['seen']=='1' and r['bad']=='0' and r['cpu']=='1' and 0<int(r['progress'])<8388608 and int(r['pending'])&int(r['mask'])==int(r['mask']) for r in gates))
 final=[r for r in rows(a.run/'compiled','timestamp-counts') if r['trial']=='8'];check('both versions execute BusyBox and held calls',len(final)==2 and all(int(r['busybox'])>0 and r['held_entered']==r['held_completed']=='4' for r in final))
 tables['native-observer-counts']=[dict(r,version=0) for r in rows(a.run/'native','timestamp-counts') if r['version']=='1']
 programs=rows(a.run/'compiled','timestamp-programs');check('two actual typed timestamp entries',len(programs)==2 and all(r['entry']=='set_normalized_timespec64' and r['btf_target']==target_id(a.run,'set_normalized_timespec64','57783') and int(r['jit_bytes'])>0 for r in programs))
 operations=rows(a.run/'compiled','timestamp-operations')
 for op,count in [(12,1),(6,8),(11,1)]:check('compiled timestamp policy operation '+str(op),len([r for r in operations if r['operation']==str(op) and r['result']=='0'])==count)
 removal=rows(a.run/'compiled','timestamp-removal')[0];check('timestamp inverse preserves seven journals',removal['state']=='4' and removal['epoch']=='10' and removal['other_journals_unchanged']==removal['retained_timestamps']=='1')
 tables['source-regression']=[]
 for name in ['source.bc','secondary-source.bc','allocator-source.bc','wait-source.bc','fault-source.bc','sigabi-source.bc','tracefs-source.bc',*['fields'+str(i)+'.tsv' for i in range(1,15)]]:
  equal=gzip.decompress((a.run/(name+'.gz')).read_bytes())==gzip.decompress((a.regression/(name+'.gz')).read_bytes());check(name+' unchanged from seven groups',equal);tables['source-regression'].append(dict(input=name,byte_equal=int(equal),previous=str(a.regression)))
 tables['writer-fields']=[]
 for n in [15,16]:
  fields=list(csv.DictReader(raw(a.run,f'fields{n}.tsv').splitlines(),delimiter='\t'))
  check('timestamp exact original field authority '+str(n),bool(fields) and all(r['function']=='set_normalized_timespec64' and int(r['offset']) in [0,8] and int(r['size']) in [8,16] for r in fields))
  tables['writer-fields'].extend(dict(r,object='component'+str(n)+'.o') for r in fields)
 tables['verifier']=[]
 for mode,names in [('native',['timestamp-native-verifier']),('compiled',['manager-verifier','timestamp-v1-verifier','timestamp-v2-verifier'])]:
  for name in names:
   log=raw(a.run/mode,name+'.log');m=re.search(r'processed (\d+) insns \(limit (\d+)\)',log);check(mode+' '+name+' admitted unchanged budget',bool(m) and m[2]=='1000000');tables['verifier'].append(dict(implementation=mode,program=name,processed=m[1],limit=m[2]))
 tables['timings']=[]
 def timing(metric,mode,values):tables['timings'].append(dict(metric=metric,implementation=mode,samples=len(values),minimum_ns=min(values),median_ns=statistics.median(values),maximum_ns=max(values)))
 timing('timestamp_switch','compiled',[int(r['elapsed_ns']) for r in rows(a.run/'compiled','timestamp-trials')]);timing('timestamp_removal','compiled',[int(removal['elapsed_ns'])])
 for mode in ['native','compiled']:timing('six_file_cases_and_clock_syscalls',''+mode,[int(r['elapsed_ns']) for r in rows(a.run/mode,'timestamp-times')])
 tables['checks']=checks
 for name,data in tables.items():
  with (a.out/(name+'.csv')).open('w',newline='') as f:
   w=csv.DictWriter(f,fieldnames=list(data[0]),lineterminator='\n');w.writeheader();w.writerows(data)
  assert (a.out/(name+'.csv')).stat().st_size<=1000000
 (a.run/'extract_timestamp.py.gz').write_bytes(gzip.compress(Path(__file__).read_bytes()))
 print(json.dumps(dict(timestamp_checks=len(checks),failures=0)))
if __name__=='__main__':main()
