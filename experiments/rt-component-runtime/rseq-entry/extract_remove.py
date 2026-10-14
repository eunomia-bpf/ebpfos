#!/usr/bin/env python3
"""Extend the switching differential with real registration inverses and incarnations."""
import argparse,csv,gzip,json,statistics,subprocess,sys,tempfile
from pathlib import Path
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent))
from extract_parking_handover import executable
def raw(root,name):return gzip.decompress((root/(name+'.gz')).read_bytes()).decode()
def rows(root,name):return list(csv.DictReader(raw(root,name).splitlines()))
def main():
 p=argparse.ArgumentParser();p.add_argument('--run',type=Path,required=True);p.add_argument('--out',type=Path,required=True);p.add_argument('--previous',type=Path,default=Path('results/rt-rseq-switch-20261014-06'));a=p.parse_args();tables={};checks=[]
 def check(name,condition):assert condition,name;checks.append(dict(check=name,passed=1))
 with tempfile.TemporaryDirectory(prefix='rt-remove-switch-extract-') as temp:
  subprocess.run([sys.executable,str(HERE/'extract_switch.py'),'--run',str(a.run),'--out',temp],check=True)
  for f in Path(temp).glob('switch-*.csv'):
   name='remove-prior-'+f.name[len('switch-'):];(a.out/name).write_bytes(f.read_bytes())
 for mode in ['native','compiled']:
  r=a.run/mode;v=rows(r,'removal-verdict.csv')[0];check(mode+' removal verdict',v['failures']=='0' and v['held_removals']=='8' and v['rebindings']=='8')
  data=rows(r,'removals.csv');check(mode+' eight inverse trials',len(data)==8)
  for name in ['removals','remove-cases','removal-verdict']:
   tables.setdefault(name,[]).extend(dict(row,implementation=mode) for row in rows(r,name+'.csv'))
  check(mode+' 512 inverse-window cases',len(rows(r,'remove-cases.csv'))==512 and all(x['result']=='-1' and x['error']=='38' for x in rows(r,'remove-cases.csv')))
  if mode=='compiled':
   for i,x in enumerate(data):
    epoch=9+i
    check(f'inverse {i} waits for whole callback',x['held_first']==x['held_last']==str(1+i%2) and x['held_timeout']=='0' and x['remove_returned_held']=='0' and x['remove_result']=='0')
    check(f'inverse {i} journals quiescence before cleanup',x['epoch_before']==x['waiting_epoch']==x['final_epoch']==str(epoch) and x['waiting_state']=='3' and x['final_state']=='0')
    check(f'inverse {i} stops new entries before return',0<int(x['publication_observed_ns'])<int(x['remove_return_ns']) and x['source_after_remove_unchanged']=='1' and x['native_window_calls']=='130')
    check(f'inverse {i} retained descriptor cannot resurrect binding',x['retained_fd_update']=='-2' and x['retained_fd_detach']=='0')
    check(f'inverse {i} stale inverse cannot remove new incarnation',x['rebound_epoch']==str(epoch+1) and x['stale_inverse']=='-116' and x['unchanged_stale_inverse']=='1')
   ops=rows(r,'operations.csv')
   for name,n,value in [('wrong-link-detach-refusal',8,-95),('stale-remove-refusal',8,-116),('initial-incarnation-inverse-refusal',8,-116),('preceding-incarnation-inverse-refusal',8,-116),('final-registration-inverse',1,0)]:
    hits=[x for x in ops if x['name']==name];check(name,len(hits)==n and all(int(x['result'])==value for x in hits))
   check('filesystem return-modification refusal retained','inode_just_drop() is not modifiable' in raw(r,'unmodifiable-verifier.log'))
   final=[x for x in rows(r,'counts.csv') if x['phase']=='remove-trial-7'];check('complete source/native exit conservation',len(final)==2 and sum(int(x['calls']) for x in final)+int(v['native_window_calls'])==int(final[0]['syscall_exits']) and int(v['native_window_calls'])==1040)
   check('all completed originals and entries agree',all(x['entered']==x['calls']==x['completed'] and x['bad']==x['bad_returns']=='0' for x in rows(r,'counts.csv')))
   tables['inverse-timings']=[]
   for col in ['publication_observed_ns','remove_return_ns','release_to_return_ns']:
    ns=[int(x[col]) for x in data];tables['inverse-timings'].append(dict(metric=col,samples=len(ns),minimum_ns=min(ns),median_ns=statistics.median(ns),maximum_ns=max(ns)))
 check('inverse-window case differential',raw(a.run/'native','remove-cases.csv')==raw(a.run/'compiled','remove-cases.csv'))
 for i in range(8):check(f'inverse BusyBox output {i}',raw(a.run/'native',f'remove-busybox-{i}.stdout')==raw(a.run/'compiled',f'remove-busybox-{i}.stdout'))
 tables['inverse-regression']=[]
 for name in ['component1.o','component2.o']:
  old=gzip.decompress((a.previous/(name+'.gz')).read_bytes());new=gzip.decompress((a.run/(name+'.gz')).read_bytes());equal=executable(old)==executable(new)
  check(name+' preceding source executable unchanged',equal);tables['inverse-regression'].append(dict(object=name,executable_equal=int(equal),whole_object_equal=int(old==new),detail='Actual image BTF/program metadata and build paths may differ; all executable sections compare equal'))
 tables['inverse-checks']=checks
 for name,data in tables.items():
  target=a.out/(name+'.csv')
  with target.open('w',newline='') as f:w=csv.DictWriter(f,fieldnames=list(data[0]),lineterminator='\n');w.writeheader();w.writerows(data)
  assert target.stat().st_size<=1_000_000,target
 print(json.dumps(dict(inverse_checks=len(checks),prior_switch_checks=65,failures=0,tables=10+len(tables))))
if __name__=='__main__':main()
