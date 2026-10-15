#!/usr/bin/env python3
"""Report a real containing-object refusal and compiled preparation rollback."""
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
 with tempfile.TemporaryDirectory(prefix='rt-owner-prior-') as d:
  subprocess.run([sys.executable,str(HERE/'extract_timestamp.py'),'--run',str(a.run),'--regression',str(a.regression),'--out',d],check=True)
  for name in ['checks','preceding-checks','preceding-preceding-checks']:
   tables['preceding-'+name]=list(csv.DictReader((Path(d)/(name+'.csv')).open()))
 for mode in ['native','compiled']:
  root=a.run/mode;check(mode+' controller completed',raw(root,'control.rc').strip()=='0')
  for name in ['owner-operations','owner-counts','owner-cases','owner-times']:
   tables.setdefault(name,[]).extend(dict(r,implementation=mode) for r in rows(root,name))
  cases=rows(root,'owner-cases');check(mode+' 48 original-native ownership cases',len(cases)==48)
  for i in range(8):
   data=[r for r in cases if r['trial']==str(i)]
   check(mode+' actual native inheritance and override fields '+str(i),len(data)==6 and all(r['retained_identity']=='1' and r['expected_uid']==r['actual_uid'] and r['expected_gid']==r['actual_gid'] for r in data))
  counts=rows(root,'owner-counts');check(mode+' original native execution labeled honestly',len(counts)==9 and all(r['execution']=='original_native' and r['entered']==r['completed']==r['zero'] and r['nonzero']==r['bad']=='0' and int(r['busybox'])>0 for r in counts))
 check('unmodified native ownership preserved across candidate refusal',rows(a.run/'native','owner-cases')==rows(a.run/'compiled','owner-cases'))
 for i in range(8):check('BusyBox output with candidate absent '+str(i),raw(a.run/'native',f'owner-busybox-{i}.stdout')==raw(a.run/'compiled',f'owner-busybox-{i}.stdout') and len(raw(a.run/'compiled',f'owner-busybox-{i}.stdout').splitlines())==16)
 history=rows(a.run/'compiled','owner-candidate-history');tables['candidate-history']=history
 expected=[('empty-refusal',-13,1,0,-13),('prefix-v1',None,2,1,0),('prefix-v2',None,3,2,0),('stale-prefix-release',-116,3,2,0),('prefix-refusal',-13,4,0,-13),('later-prefix',None,5,1,0),('stale-later-release',-116,5,1,0),('later-release',0,6,0,0)]
 check('eight actual preparation transitions',len(history)==len(expected))
 for row,(stage,result,epoch,count,failure) in zip(history,expected):
  check('compiled transition '+stage,row['stage']==stage and (int(row['result'])==result if result is not None else int(row['result'])>=0) and int(row['epoch'])==epoch and int(row['count'])==count and int(row['failure'])==failure and row['recovering']==row['cleanup_error']=='0' and row['other_journals_unchanged']=='1')
 programs=rows(a.run/'compiled','owner-programs');tables['prepared-programs']=programs
 check('three valid preparations and stale-release readbacks',len(programs)==6 and all(r['entry']=='set_normalized_timespec64-unpublished' and r['type']=='26' and r['btf_target']=='57783' and int(r['jit_bytes'])>0 for r in programs))
 check('three distinct program incarnations',len(set(r['id'] for r in programs))==3)
 ops=rows(a.run/'compiled','owner-operations');check('two actual rejected writer loads',len([r for r in ops if r['operation']=='20' and r['result']=='-13'])==2)
 check('three accepted unpublished loads',len([r for r in ops if r['operation']=='20' and int(r['result'])>=0])==3)
 check('two delayed inverses reject',len([r for r in ops if r['operation']=='21' and r['result']=='-116'])==2)
 check('one final successful inverse',len([r for r in ops if r['operation']=='21' and r['result']=='0'])==1)
 check('candidate policy never publishes or invokes a source entry',set(r['operation'] for r in ops)=={'20','21'})
 tables['source-regression']=[]
 for name in ['source.bc','secondary-source.bc','allocator-source.bc','wait-source.bc','fault-source.bc','sigabi-source.bc','tracefs-source.bc','timestamp-source.bc',*['fields'+str(i)+'.tsv' for i in range(1,17)]]:
  equal=gzip.decompress((a.run/(name+'.gz')).read_bytes())==gzip.decompress((a.regression/(name+'.gz')).read_bytes());check(name+' unchanged from eight groups',equal);tables['source-regression'].append(dict(input=name,byte_equal=int(equal),previous=str(a.regression)))
 tables['writer-fields']=[]
 for n in [17,18]:
  fields=list(csv.DictReader(raw(a.run,f'fields{n}.tsv').splitlines(),delimiter='\t'))
  check('exact original write authority '+str(n),len(fields)==2 and all(r['function']=='set_tracefs_inode_owner' and int(r['offset']) in [8,12] and int(r['size'])==4 for r in fields))
  tables['writer-fields'].extend(dict(r,object='component'+str(n)+'.o') for r in fields)
 tables['verifier']=[]
 for mode,names in [('native',['owner-native-verifier']),('compiled',['manager-verifier','owner-native-verifier','owner-entry-v1-refused-verifier','owner-entry-v2-refused-verifier','owner-prefix-v1-verifier','owner-prefix-v2-verifier','owner-later-prefix-verifier'])]:
  for name in names:
   log=raw(a.run/mode,name+'.log');m=re.search(r'processed (\d+) insns \(limit (\d+)\)',log);refused='refused' in name
   check(mode+' '+name+' checked unchanged budget',bool(m) and m[2]=='1000000')
   if refused:check(name+' retains containing-type rejection','access beyond struct inode at off 520 size 8' in log)
   tables['verifier'].append(dict(implementation=mode,program=name,verdict='refused' if refused else 'admitted',processed=m[1],limit=m[2]))
 tables['timings']=[]
 def timing(metric,mode,values):tables['timings'].append(dict(metric=metric,implementation=mode,samples=len(values),minimum_ns=min(values),median_ns=statistics.median(values),maximum_ns=max(values)))
 for op,metric in [('20','candidate_load'),('21','candidate_inverse')]:timing(metric,'compiled',[int(r['elapsed_ns']) for r in ops if r['operation']==op])
 for mode in ['native','compiled']:timing('six_original_native_owner_cases',mode,[int(r['elapsed_ns']) for r in rows(a.run/mode,'owner-times')])
 tables['checks']=checks
 for name,data in tables.items():
  with (a.out/(name+'.csv')).open('w',newline='') as f:
   w=csv.DictWriter(f,fieldnames=list(data[0]),lineterminator='\n');w.writeheader();w.writerows(data)
  assert (a.out/(name+'.csv')).stat().st_size<=1000000
 (a.run/'extract_owner.py.gz').write_bytes(gzip.compress(Path(__file__).read_bytes()))
 print(json.dumps(dict(owner_candidate_checks=len(checks),failures=0)))
if __name__=='__main__':main()
