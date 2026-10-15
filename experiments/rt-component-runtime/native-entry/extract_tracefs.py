#!/usr/bin/env python3
"""Report real tracefs callback switching with separate native Linux."""
import argparse,csv,gzip,json,re,statistics,subprocess,sys,tempfile
from pathlib import Path
from extract import raw,rows,target_id
HERE=Path(__file__).resolve().parent
def main():
 p=argparse.ArgumentParser();p.add_argument('--run',required=True,type=Path);p.add_argument('--out',required=True,type=Path);p.add_argument('--authority-baseline',type=Path);a=p.parse_args();a.out.mkdir(parents=True,exist_ok=True)
 with tempfile.TemporaryDirectory(prefix='rt-tracefs-prior-') as d:
  subprocess.run([sys.executable,str(HERE/'extract_sigabi.py'),'--run',str(a.run),'--out',d,*(['--authority-baseline',str(a.authority_baseline)] if a.authority_baseline else [])],check=True)
  for f in Path(d).glob('*.csv'):(a.out/('prior-'+f.name)).write_bytes(f.read_bytes())
 checks=[];tables={}
 def check(name,result):
  assert result,name
  checks.append(dict(check=name,passed=1))
 for mode in ['native','compiled']:
  root=a.run/mode;check(mode+' controller completed',raw(root,'control.rc').strip()=='0')
  for name in ['tracefs-operations','tracefs-programs','tracefs-trials','tracefs-counts','tracefs-removal','tracefs-cases','tracefs-times','tracefs-kinds']:tables.setdefault(name,[]).extend(dict(r,implementation=mode) for r in rows(root,name))
  check(mode+' eight publication histories',len(rows(root,'tracefs-trials'))==8)
  cases=rows(root,'tracefs-cases');check(mode+' 32 real tracefs path and retained-file cases',len(cases)==32 and all(r['stat_result']=='0' and r['retained_identity']=='1' and r['retained_value'] in ['0','1'] and (r['directory'],r['regular'],r['missing_errno'])==(('1','0','2') if int(r['index']) in [1,2] else ('0','1','20')) for r in cases))
  kinds=rows(root,'tracefs-kinds');check(mode+' actual ordinary and eventfs contexts',len(kinds)==(2 if mode=='compiled' else 1) and all(int(r['ordinary'])>0 and int(r['event'])>0 for r in kinds))
 check('32 native Linux path, file identity, value and error results agree',rows(a.run/'native','tracefs-cases')==rows(a.run/'compiled','tracefs-cases'))
 for i in range(8):check('BusyBox output through tracefs version '+str(i),raw(a.run/'native',f'tracefs-busybox-{i}.stdout')==raw(a.run/'compiled',f'tracefs-busybox-{i}.stdout') and len(raw(a.run/'compiled',f'tracefs-busybox-{i}.stdout').splitlines())==32)
 check('BusyBox output after tracefs removal',raw(a.run/'native','tracefs-absent-0.stdout')==raw(a.run/'compiled','tracefs-absent-0.stdout'))
 trials=rows(a.run/'compiled','tracefs-trials')
 for i,r in enumerate(trials):check('whole old tracefs call '+str(i),r['held_in_flight']=='1' and r['result']=='0' and r['held_first']==r['held_last']==r['old_version'] and r['epoch']==str(i+2) and r['other_journals_unchanged']=='1' and r['observer_cpu']=='2' and r['publisher_cpu']=='0')
 gates=sum([rows(a.run/'compiled','tracefs-gate-'+str(i)) for i in range(8)],[]);tables['tracefs-gates']=gates
 check('all eight old calls explicitly released without expiry',len(gates)==8 and all(r['seen']=='1' and r['bad']=='0' and r['cpu']=='1' and 0<int(r['progress'])<8388608 and int(r['pending'])&int(r['mask'])==int(r['mask']) and r['task']!=r['parent'] for r in gates))
 counts=rows(a.run/'compiled','tracefs-counts');final=[r for r in counts if r['trial']=='8'];check('18 callback observations',len(counts)==18)
 check('both versions execute real BusyBox tracefs calls',len(final)==2 and all(int(r['entered'])>0 and int(r['busybox'])>0 for r in final))
 check('callback calls conserved after removal',all(r['entered']==r['completed'] and int(r['entered'])==int(r['zero'])+int(r['nonzero']) and r['bad']=='0' for r in final))
 check('eight old callback calls complete',sum(int(r['held_entered']) for r in final)==sum(int(r['held_completed']) for r in final)==8)
 tables['callback-prefixes']=[]
 for i in range(8):
  # Native raw version columns are duplicate views of one observer.
  native=next(r for r in rows(a.run/'native','tracefs-counts') if r['trial']==str(i) and r['version']=='1')
  active=[r for r in counts if r['trial']==str(i)];totals={name:sum(int(r[name]) for r in active) for name in ['entered','completed','zero','nonzero','busybox']}
  equal=all(totals[name]==int(native[name]) for name in totals)
  check('native/compiled callback result and multiplicity prefix '+str(i),equal)
  tables['callback-prefixes'].append(dict(trial=i,native_entered=native['entered'],compiled_entered=totals['entered'],native_nonzero=native['nonzero'],compiled_nonzero=totals['nonzero'],native_busybox=native['busybox'],compiled_busybox=totals['busybox'],equal=int(equal)))

 programs=rows(a.run/'compiled','tracefs-programs');check('two actual typed directory callback loads',len(programs)==2 and all(r['entry']=='tracefs_d_revalidate' and r['btf_target']==target_id(a.run,'tracefs_d_revalidate','61817') and int(r['id'])>0 and int(r['jit_bytes'])>0 for r in programs))
 ops=rows(a.run/'compiled','tracefs-operations')
 for op,count in [(12,1),(6,8),(11,1)]:check('compiled policy operation '+str(op),len([r for r in ops if r['operation']==str(op) and r['result']=='0'])==count)
 removal=rows(a.run/'compiled','tracefs-removal')[0];check('hook absent at epoch ten preserves six other journals',removal['state']=='4' and removal['epoch']=='10' and removal['other_journals_unchanged']=='1')
 tables['source-regression']=[]
 for name in ['source.bc','secondary-source.bc','allocator-source.bc','wait-source.bc','fault-source.bc','sigabi-source.bc',*['fields'+str(i)+'.tsv' for i in range(1,13)]]:
  previous=a.authority_baseline or Path('results/rt-busybox-sigabi-20261014-02');equal=gzip.decompress((a.run/(name+'.gz')).read_bytes())==gzip.decompress((previous/(name+'.gz')).read_bytes());check(name+' unchanged in original six groups',equal);tables['source-regression'].append(dict(input=name,byte_equal=int(equal),previous=str(previous)))
 for i in [13,14]:check('callback has empty kernel write set '+str(i),raw(a.run,'fields'+str(i)+'.tsv').splitlines()==['function\tbtf_id\toffset\tsize'])
 tables['verifier']=[]
 for mode,names in [('native',['tracefs-native-verifier']),('compiled',['manager-verifier','tracefs-v1-verifier','tracefs-v2-verifier'])]:
  for name in names:
   log=raw(a.run/mode,name+'.log');m=re.search(r'processed (\d+) insns \(limit (\d+)\)',log);check(mode+' '+name+' admitted unchanged budget',bool(m) and m[2]=='1000000');tables['verifier'].append(dict(implementation=mode,program=name,processed=m[1],limit=m[2]))
 tables['timings']=[]
 def timing(metric,mode,values):tables['timings'].append(dict(metric=metric,implementation=mode,samples=len(values),minimum_ns=min(values),median_ns=statistics.median(values),maximum_ns=max(values)))
 timing('tracefs_callback_switch','compiled',[int(r['elapsed_ns']) for r in trials]);timing('tracefs_callback_removal','compiled',[int(removal['elapsed_ns'])])
 for mode in ['native','compiled']:timing('four_tracefs_lookup_cases',mode,[int(r['elapsed_ns']) for r in rows(a.run/mode,'tracefs-times')])
 tables['checks']=checks
 for name,data in tables.items():
  with (a.out/(name+'.csv')).open('w',newline='') as f:
   w=csv.DictWriter(f,fieldnames=list(data[0]),lineterminator='\n');w.writeheader();w.writerows(data)
  assert (a.out/(name+'.csv')).stat().st_size<=1000000
 print(json.dumps(dict(tracefs_callback_checks=len(checks),failures=0)))
if __name__=='__main__':main()
