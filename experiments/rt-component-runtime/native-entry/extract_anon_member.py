#!/usr/bin/env python3
"""Report direct original-member calls and entry-level quiescent publication."""
import argparse,csv,gzip,json,re,statistics,subprocess,sys,tempfile
from pathlib import Path
from extract import raw,rows
HERE=Path(__file__).resolve().parent

def main():
 p=argparse.ArgumentParser();p.add_argument('--run',type=Path,required=True);p.add_argument('--regression',type=Path,required=True);p.add_argument('--out',type=Path,required=True);p.add_argument('--authority-baseline',type=Path);a=p.parse_args();a.out.mkdir(parents=True,exist_ok=True)
 checks=[];tables={}
 def check(name,value):
  assert value,name
  checks.append(dict(check=name,passed=1))
 with tempfile.TemporaryDirectory(prefix='rt-anon-prior-') as d:
  subprocess.run([sys.executable,str(HERE/'extract_timestamp.py'),'--run',str(a.run),'--regression',str(a.regression),'--out',d,*(['--authority-baseline',str(a.authority_baseline)] if a.authority_baseline else [])],check=True)
  for n in ['checks','preceding-checks','preceding-preceding-checks']:tables['preceding-'+n]=list(csv.DictReader((Path(d)/(n+'.csv')).open()))
 for mode in ['native','compiled']:
  root=a.run/mode;check(mode+' controller completed',raw(root,'control.rc').strip()=='0')
  for n in ['anon-counts','anon-sides','anon-removal']:tables.setdefault(n,[]).extend(dict(r,implementation=mode) for r in rows(root,n))
  counts=rows(root,'anon-counts');check(mode+' complete member snapshots',len(counts)==(18 if mode=='compiled' else 9) and all(r['entered']==r['completed'] and int(r['entered'])==int(r['zero'])+int(r['nonzero']) and r['bad']=='0' for r in counts))
  final=[r for r in counts if r['trial']=='8'];check(mode+' original member executes BusyBox and both Boolean results',all(int(r['busybox'])>0 and int(r['zero'])>0 and int(r['nonzero'])>0 for r in final))
  sides=rows(root,'anon-sides');check(mode+' observed left closure is isolated from right closure',all((r['direction']=='0' and int(r['entered'])>0 and int(r['entered'])==int(r['completed'])==int(r['zero'])+int(r['nonzero'])) or (r['direction']=='1' and all(r[k]=='0' for k in ['entered','completed','zero','nonzero'])) for r in sides))
  for i in range(8):
   data=rows(root,'anon-fork-'+str(i));check(mode+' real fork-remap topology and preserved bytes '+str(i),len(data)==8 and all(r['trial']==str(i) and r['child_status']==r['unmap']=='0' and r['parent_content']=='1' and r['child_remap_segments']==r['child_restored_segments']==r['parent_split_segments']=='3' and r['parent_restored_segments']=='1' for r in data))
   tables.setdefault('fork-cases',[]).extend(dict(r,implementation=mode) for r in data)
 for i in range(8):check('native Linux exact fork/remap behavior '+str(i),rows(a.run/'native','anon-fork-'+str(i))==rows(a.run/'compiled','anon-fork-'+str(i)))
 check('BusyBox after enclosing entries are removed',raw(a.run/'native','anon-absent.stdout')==raw(a.run/'compiled','anon-absent.stdout') and len(raw(a.run/'compiled','anon-absent.stdout').splitlines())==32)
 gates=rows(a.run/'compiled','anon-gates');tables['anon-gates']=gates
 check('eight old member calls explicitly released',len(gates)==8 and all(r['seen']=='1' and r['bad']=='0' and r['cpu']=='1' and 0<int(r['progress'])<8388608 and int(r['pending'])&int(r['mask'])==int(r['mask']) and r['task']!=r['parent'] for r in gates))
 trials=rows(a.run/'compiled','trials');tables['group-trials']=trials
 for i,r in enumerate(trials):check('old member finishes in old caller graph '+str(i),r['held_in_flight']=='1' and r['update_result']=='0' and r['held_first']==r['held_last']==r['old_version'] and r['epoch']==str(i+2))
 final=[r for r in rows(a.run/'compiled','anon-counts') if r['trial']=='8'];check('four held member calls per compiled version',len(final)==2 and all(r['held_entered']==r['held_completed']=='4' for r in final))
 removed=rows(a.run/'compiled','anon-removal')[0];check('entry inverses stop both original member copies',removed==dict(state='4',epoch='10',member_counters_stopped='1'))
 tables['member-prefixes']=[]
 for i in range(8):
  native=next(r for r in rows(a.run/'native','anon-counts') if r['trial']==str(i));compiled=[r for r in rows(a.run/'compiled','anon-counts') if r['trial']==str(i)]
  zero=sum(int(r['zero']) for r in compiled);busy=sum(int(r['busybox']) for r in compiled)
  # Management work is not identical across boots; compare the forced false
  # cases and genuine BusyBox labels, not unrelated total invocation counts.
  check('actual false results and BusyBox prefix '+str(i),zero==int(native['zero']) and busy==int(native['busybox']))
  tables['member-prefixes'].append(dict(trial=i,native_false=native['zero'],compiled_false=zero,native_busybox=native['busybox'],compiled_busybox=busy,equal=1))
 tables['direct-calls']=[]
 for v in [1,2]:
  text=raw(a.run,'component'+str(v)+'.ll');caller=None;edges=[];definitions={}
  for line in text.splitlines():
   match=re.match(r'define.*?@([^ (]+)\(',line)
   if match:caller=match[1];definitions[caller]=line
   if line=='}':caller=None
   if caller:
    for callee in re.findall(r'\bcall\b.*?@([^ (]+)\(',line):edges.append((caller,callee))
  observed=[(x,y) for x,y in edges if y=='is_mergeable_anon_vma.observed'];ordinary=[(x,y) for x,y in edges if y=='is_mergeable_anon_vma']
  check('version '+str(v)+' direct observed and unobserved source members',len(observed)==len(ordinary)==1 and observed[0][0]!=ordinary[0][0] and all(name in definitions for _,name in observed+ordinary))
  for caller,callee in observed+ordinary:tables['direct-calls'].append(dict(version=v,caller=caller,callee=callee,kind='direct compiled subprogram',observation='left' if '.observed' in callee else 'none'))
 tables['source-regression']=[]
 for name in ['source.bc','secondary-source.bc','allocator-source.bc','wait-source.bc','fault-source.bc','sigabi-source.bc','tracefs-source.bc','timestamp-source.bc',*['fields'+str(i)+'.tsv' for i in range(1,17)]]:
  equal=gzip.decompress((a.run/(name+'.gz')).read_bytes())==gzip.decompress((a.regression/(name+'.gz')).read_bytes());check(name+' original source/authority unchanged',equal);tables['source-regression'].append(dict(input=name,byte_equal=int(equal),previous=str(a.regression)))
 tables['verifier']=[]
 for mode,names in [('native',['rt_anon_native_enter-verifier','rt_anon_native_exit-verifier']),('compiled',['manager-verifier',*['v'+str(v)+'-'+entry+'-verifier' for v in [1,2] for entry in ['can_vma_merge_left','can_vma_merge_right']]])]:
  for name in names:
   text=raw(a.run/mode,name+'.log');match=re.search(r'processed (\d+) insns \(limit (\d+)\)',text);check(mode+' '+name+' admitted unchanged budget',bool(match) and match[2]=='1000000');tables['verifier'].append(dict(implementation=mode,program=name,processed=match[1],limit=match[2]))
 values=[int(r['update_ns']) for r in trials];tables['timings']=[dict(metric='eight_entry_switch_with_nested_old_member',implementation='compiled',samples=len(values),minimum_ns=min(values),median_ns=statistics.median(values),maximum_ns=max(values))]
 tables['checks']=checks
 for n,data in tables.items():
  with (a.out/(n+'.csv')).open('w',newline='') as f:
   writer=csv.DictWriter(f,fieldnames=list(data[0]),lineterminator='\n');writer.writeheader();writer.writerows(data)
  assert (a.out/(n+'.csv')).stat().st_size<=1000000
 (a.run/'extract_anon_member.py.gz').write_bytes(gzip.compress(Path(__file__).read_bytes()))
 (a.run/'extract_setup.py.gz').write_bytes(gzip.compress((HERE/'extract_setup.py').read_bytes()))
 print(json.dumps(dict(anonymous_member_checks=len(checks),failures=0)))
if __name__=='__main__':main()
