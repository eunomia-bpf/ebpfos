#!/usr/bin/env python3
"""Report native-import context refusals and five-component recovery."""
import argparse,csv,gzip,json,re,statistics,subprocess,sys,tempfile
from pathlib import Path
from extract import raw,rows
HERE=Path(__file__).resolve().parent
def main():
 p=argparse.ArgumentParser();p.add_argument('--run',required=True,type=Path);p.add_argument('--out',required=True,type=Path);a=p.parse_args();a.out.mkdir(parents=True,exist_ok=True)
 with tempfile.TemporaryDirectory(prefix='rt-random-prior-') as d:
  subprocess.run([sys.executable,str(HERE/'extract_fault.py'),'--run',str(a.run),'--out',d],check=True)
  for f in Path(d).glob('*.csv'):(a.out/('prior-'+f.name)).write_bytes(f.read_bytes())
 checks=[];tables={}
 def check(name,result):
  assert result,name
  checks.append(dict(check=name,passed=1))
 tables['word-offset-relations']=[]
 for mode in ['native','compiled']:
  root=a.run/mode;check(mode+' controller completed',raw(root,'control.rc').strip()=='0')
  for name in ['random-operations','random-programs','random-candidate-history','random-private','random-samples','random-word-capacity']:tables.setdefault(name,[]).extend(dict(r,implementation=mode) for r in rows(root,name))
  samples=rows(root,'random-samples');words=rows(root,'random-words');check(mode+' actual source-call samples',len(samples)==(128 if mode=='compiled' else 64) and all(r['complete']=='1' and int(r['begin'])<int(r['end']) for r in samples))
  by_task={}
  for r in words:by_task.setdefault(r['task'],[]).append(r)
  for s in samples:
   matches=[w for w in by_task.get(s['task'],[]) if int(s['begin'])<=int(w['time'])<=int(s['end'])]
   check(mode+' source call has exactly one native RNG return v'+s['version']+' sample'+s['index'],len(matches)==1)
   word=int(matches[0]['value']);start=int(s['start']);size=int(s['range']);value=int(s['result']);delta=value-start;page=delta//4096;pages=size//4096
   # These actual exec calls use aligned brk and a nonwrapping page range.
   # Compare the returned page's exact congruence with that call's observed
   # random word, rather than equating two independent guests' random words.
   related=start%4096==0 and pages>0 and start+size<1<<64 and 0<=delta<size and delta%4096==0 and word>=page and (word-page)%pages==0
   check(mode+' exact random-word/page-offset relation v'+s['version']+' sample'+s['index'],related)
   tables['word-offset-relations'].append(dict(implementation=mode,version=s['version'],sample=s['index'],task=s['task'],start=start,range=size,result=value,word=word,word_time=matches[0]['time'],page=page,pages=pages,matching_returns=len(matches),equal=int(related)))
  cap=rows(root,'random-word-capacity')[0];check(mode+' word capture retains its observed capacity count',len(words)==min(int(cap['seen']),int(cap['capacity']))==int(cap['stored']))
 profiles=lambda mode:set((r['start'],r['range']) for r in rows(a.run/mode,'random-samples'))
 check('native and both compiled versions use the same observed exec input profile',profiles('native')==profiles('compiled'))
 native_inputs=[(r['start'],r['range']) for r in rows(a.run/'native','random-samples')]
 private=rows(a.run/'compiled','random-private');check('128 private executions retain the original native argument pairs',len(private)==128 and all((r['start'],r['range'])==native_inputs[int(r['index'])] and r['status']=='0' for r in private))
 source=rows(a.run/'compiled','random-samples');check('private output transport equals recorded source result',all(r['result']==source[i]['result'] and r['version']==source[i]['version'] for i,r in enumerate(private)))
 history=rows(a.run/'compiled','random-candidate-history')
 check('five candidate preparation histories',len(history)==5)
 expected=[('empty-refusal',1,0,-13),('private-v1',2,1,0),('private-v2',3,2,0),('stale-release',3,2,-116),('prefix-refusal',4,0,-13)]
 for r,(stage,epoch,count,result) in zip(history,expected):check(stage+' retains expected candidate state',r['stage']==stage and int(r['epoch'])==epoch and int(r['count'])==count and r['recovering']=='0' and r['cleanup_error']=='0' and r['other_journals_unchanged']=='1' and (int(r['result'])==result if result else int(r['result'])>=0))
 check('both actual-entry preparations refuse EACCES',all('calling kernel function get_random_u64 is not allowed' in raw(a.run/'compiled',n+'.log') for n in ['random-entry-v1-refused-verifier','random-entry-v2-refused-verifier']))
 programs=rows(a.run/'compiled','random-programs');check('two private descriptors remain valid across stale cleanup',len(programs)==4 and programs[:2]==programs[2:] and all(r['btf_target']=='0' and r['type']=='31' and int(r['jit_bytes'])>0 for r in programs))
 operations=rows(a.run/'compiled','random-operations');check('all candidate policy requests execute in compiled C',len(operations)==5 and [r['operation'] for r in operations]==['20','20','20','21','20'] and [int(r['result'])<0 for r in operations]==[True,False,False,True,True])
 tables['verifier']=[]
 for mode,names in [('native',['random-word-verifier','rt_random_before-verifier','rt_random_after-verifier']),('compiled',['random-word-verifier','random-private-v1-verifier','random-private-v2-verifier','manager-verifier'])]:
  for name in names:
   log=raw(a.run/mode,name+'.log');m=re.search(r'processed (\d+) insns \(limit (\d+)\)',log);check(mode+' '+name+' admitted unchanged budget',bool(m) and m[2]=='1000000');tables['verifier'].append(dict(implementation=mode,program=name,processed=m[1],limit=m[2]))
 for i in [11,12]:check('empty kernel write set '+str(i),raw(a.run,'fields'+str(i)+'.tsv').splitlines()==['function\tbtf_id\toffset\tsize'])
 tables['timings']=[]
 for label,result in [('refused_native_import',-13),('private_native_import',0),('stale_candidate_cleanup',-116)]:
  values=[int(r['elapsed_ns']) for r in operations if (int(r['result'])>=0 if result==0 else int(r['result'])==result)];tables['timings'].append(dict(metric=label,samples=len(values),minimum_ns=min(values),median_ns=statistics.median(values),maximum_ns=max(values)))
 tables['checks']=checks
 for name,data in tables.items():
  with (a.out/(name+'.csv')).open('w',newline='') as f:
   w=csv.DictWriter(f,fieldnames=list(data[0]),lineterminator='\n');w.writeheader();w.writerows(data)
  assert (a.out/(name+'.csv')).stat().st_size<=1000000
 print(json.dumps(dict(randomization_checks=len(checks),failures=0)))
if __name__=='__main__':main()
