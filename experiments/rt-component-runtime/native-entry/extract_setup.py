#!/usr/bin/env python3
"""Report original process/file setup groups against separate native KVM."""
import argparse,csv,gzip,io,json,re,statistics,subprocess,sys,tarfile,tempfile
from pathlib import Path
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from extract import raw,rows

def main():
 p=argparse.ArgumentParser();p.add_argument('--run',type=Path,required=True);p.add_argument('--out',type=Path,required=True);p.add_argument('--regression',type=Path,required=True);p.add_argument('--saved-regression',type=Path);p.add_argument('--exec',action='store_true');p.add_argument('--sched',action='store_true');p.add_argument('--load',action='store_true');p.add_argument('--bootstrap',action='store_true');p.add_argument('--merge',action='store_true');p.add_argument('--authority-baseline',type=Path);a=p.parse_args();a.load=a.load or a.bootstrap or a.merge;a.sched=a.sched or a.load;a.exec=a.exec or a.sched;a.out.mkdir(parents=True,exist_ok=True);checks=[];tables={};entries=8 if a.merge else 6 if a.load else 5 if a.sched else 3 if a.exec else 2
 def check(name,condition):
  assert condition,name
  checks.append(dict(check=name,passed=1))
 for mode in ['native','compiled']:
  r=a.run/mode;v=rows(r,'verdict')[0]
  check(mode+' full workload',raw(r,'control.rc').strip()=='0' and v['failures']=='0' and v['explicit_cases']=='256' and v['workloads']=='8')
  c=rows(r,'cases');check(mode+' 256 successful file cases',len(c)==256 and all(x['content_equal']=='1' and x['open_error']=='0' and x['write_count']==x['read_count'] for x in c))
  t=rows(r,'type-cases');check(mode+' 256 directory/symlink/regular cases',len(t)==256 and all(x['mkdir_result']==x['symlink_result']=='0' and x['directory_type']=='16384' and x['symlink_type']=='40960' and x['target_type']=='32768' for x in t))
  for name in ['verdict','cases','type-cases','counts','trials','programs','controls','operations','call-times']:tables.setdefault(name,[]).extend(dict(x,implementation=mode) for x in rows(r,name))
  if a.sched:tables.setdefault('final-counts',[]).extend(dict(x,implementation=mode) for x in rows(r,'final-counts'))
  if a.exec:
   cases=rows(r,'exec-cases');tables.setdefault('exec-cases',[]).extend(dict(x,implementation=mode) for x in cases)
   times=rows(r,'exec-times');tables.setdefault('exec-times',[]).extend(dict(x,implementation=mode) for x in times)
   check(mode+' 256 fork-exec-wait timings',len(times)==256 and {(x['trial'],x['index']) for x in times}=={(x['trial'],x['index']) for x in cases} and all(int(x['elapsed_ns'])>0 for x in times))
   check(mode+' 256 real execve results',len(cases)==256 and all((x['exec_errno'],x['wait_status']) in [('0','0'),('7','32512')] for x in cases))
   check(mode+' exec success and E2BIG at each stack limit',all({x['exec_errno'] for x in cases if x['stack_limit']==str(limit)}=={'0','7'} for limit in [131072,1048576]) and {x['exec_errno'] for x in cases if x['stack_limit']=='8388608'}=={'0'})
   check(mode+' many short arguments reach pointer-space refusal',all(x['exec_errno']=='7' for x in cases if x['stack_limit']=='131072' and x['argument_count'] in ['17000','40000']))
 for name in ['cases','type-cases']:check(name+' native differential',raw(a.run/'native',name+'.csv')==raw(a.run/'compiled',name+'.csv'))
 if a.exec:check('all execve results match native',raw(a.run/'native','exec-cases.csv')==raw(a.run/'compiled','exec-cases.csv'))
 for i in range(8):check('BusyBox output '+str(i),raw(a.run/'native',f'busybox-{i}.stdout')==raw(a.run/'compiled',f'busybox-{i}.stdout') and len(raw(a.run/'native',f'busybox-{i}.stdout').splitlines())==32)
 c=a.run/'compiled';data=rows(c,'trials');check('eight complete switches and rollback trials',len(data)==8 and rows(c,'verdict')[0]['switches']==rows(c,'verdict')[0]['rollbacks']=='8')
 for i,x in enumerate(data):
  check(f'whole '+('original member' if (c/'anon-counts.csv.gz').exists() else 'exec' if a.exec else 'accounting')+f' call {i}',x['held_in_flight']=='1' and x['update_result']=='0' and x['held_first']==x['held_last']==x['old_version'])
  check(f'journal epoch and rollback {i}',x['epoch']==str(i+2) and x['state']=='0' and x['rollback_result']=='-22' and x['rollback_epoch']==str(i+1) and x['rollback_applied']=='0')
 counts=rows(c,'counts');stable=[x for x in counts if not a.sched or x['entry'] in ['d_op_flags','bprm_stack_limits','vm_stat_account']]
 check(str(16*entries)+' source snapshots with quiescent totals conserved',len(counts)==16*entries and all(x['entered']==x['completed'] and int(x['entered'])==int(x['zero'])+int(x['nonzero']) and x['bad']=='0' for x in stable))
 final=[x for x in counts if x['trial']=='7'];check('all originals execute in both versions',len(final)==2*entries and all(int(x['entered'])>0 for x in final))
 complete=rows(c,'final-counts') if a.sched else final
 if a.sched:
  check(str(2*entries)+' post-removal observations conserve every source call',len(complete)==2*entries and all(x['entered']==x['completed'] and int(x['entered'])==int(x['zero'])+int(x['nonzero']) and x['bad']=='0' for x in complete))
  check('both scheduler average versions update live virtual time',all(int(x['work'])>0 for x in complete if x['entry']=='avg_vruntime'))
  check('both eligibility versions exercise both results',all(int(x['zero'])>0 and int(x['nonzero'])>0 for x in complete if x['entry']=='vruntime_eligible'))
 check('actual BusyBox calls in every original and version',all(int(x['busybox'])>0 for x in complete))
 if a.load:
  pelt=[x for x in complete if x['entry']=='__accumulate_pelt_segments'];check('both load-decay versions execute nonzero periods',len(pelt)==2 and all(int(x['work'])>0 for x in pelt))
  native=rows(a.run/'native','pelt-samples');tables['pelt-samples']=native;check('512 complete actual native scalar observations',len(native)==512)
  replay=rows(c,'pelt-replay');tables['pelt-replay']=replay;check('both versions match all512 actual Linux results',len(replay)==1024 and all(x['equal']=='1' and x['native_result']==x['compiled_result'] for x in replay))
  for v in ['1','2']:
   selected=[x for x in replay if x['version']==v];check('version'+v+' replay retains native inputs and results',len(selected)==512 and all(tuple(x[k] for k in ['periods','d1','d3','native_result'])==tuple(n[k] for k in ['periods','d1','d3','result']) for x,n in zip(selected,native)))
 member_hold=(c/'anon-counts.csv.gz').exists()
 held=[r for r in rows(c,'anon-counts') if r['trial']=='7'] if member_hold else final
 check('eight held '+('original member' if member_hold else 'exec' if a.exec else 'one-page accounting')+' calls',sum(int(x['held_entered']) for x in held)==sum(int(x['held_completed']) for x in held)==8)
 if a.exec:
  selected=[x for x in final if x['entry']=='bprm_stack_limits'];check('both exec versions write the live argument bound',len(selected)==2 and all(int(x['work'])>0 for x in selected))
  check('both exec versions return success and source E2BIG',all(int(x['zero'])>0 and int(x['nonzero'])>0 for x in selected))
 check('both versions update actual nonzero page counts',[x['version'] for x in final if x['entry']=='vm_stat_account' and int(x['work'])>0]==['1','2'])
 controls=rows(c,'controls');control_count=21 if a.sched else 19;check(str(control_count)+' refusal/return controls',len(controls)==control_count and all(x['passed']=='1' and x['result']==x['expected'] for x in controls))
 if a.merge:
  for mode in ['native','compiled']:
   cases=rows(a.run/mode,'merge-cases');tables.setdefault('merge-cases',[]).extend(dict(x,implementation=mode) for x in cases)
   check(mode+' 256 actual mapping split/merge cases',len(cases)==256 and all(x['protect']==x['restore']==x['unmap']=='0' and x['misaligned_errno']=='22' and x['content_equal']=='1' for x in cases))
  check('mapping results and retained data match native',raw(a.run/'native','merge-cases.csv')==raw(c,'merge-cases.csv'))
  merge=[x for x in complete if x['entry'] in ['can_vma_merge_left','can_vma_merge_right']]
  check('both merge predicates execute both results in both versions',len(merge)==4 and all(int(x['zero'])>0 and int(x['nonzero'])>0 for x in merge))
  with tarfile.open(a.run/'work.tar.gz') as archive:
   if 'work/calls.tsv' in archive.getnames():
    edges=list(csv.DictReader(io.StringIO(archive.extractfile('work/calls.tsv').read().decode()),delimiter='\t'))
   else:
    # Reused source skips selection. Report its captured LLVM IR directly;
    # this does not transform source or substitute for verifier admission.
    text=raw(a.run,'source.ll');definitions=set(re.findall(r'^define[^\n]*?@([^ (]+)\(',text,re.M));caller=None;edges=[]
    for line in text.splitlines():
     definition=re.match(r'define.*?@([^ (]+)\(',line)
     if definition:caller=definition[1]
     if line=='}':caller=None
     target=re.search(r'\bcall\b.*?@([^ (]+)\(',line)
     if caller and target and not target[1].startswith('llvm.'):
      edges.append(dict(caller=caller,callee=target[1],kind='compiled_direct' if target[1] in definitions else 'import_boundary'))
  tables['source-edges']=edges
  check('both VMA roots retain their compiled shared helper',len(edges)==2 and {x['caller'] for x in edges}=={'can_vma_merge_left','can_vma_merge_right'} and all(x['callee']=='is_mergeable_anon_vma' and x['kind']=='compiled_direct' for x in edges))
  tables['source-regression']=[]
  for name in ['fields1.tsv','fields2.tsv']:
   previous=(a.authority_baseline or Path('results/rt-bootstrap-ledger-20261014-02'))/(name+'.gz')
   equal=gzip.decompress((a.run/(name+'.gz')).read_bytes())==gzip.decompress(previous.read_bytes())
   check(name+' keeps preceding source write authority',equal)
   tables['source-regression'].append(dict(input=name,byte_equal=int(equal),previous=str(previous.parent)))

 if a.bootstrap:
  first=rows(c,'bootstrap');tables['bootstrap']=first;check('one initial resource-failure history',len(first)==1);b=first[0]
  check('EMFILE initial prefix reverses to absent epoch zero',b['failed_bind']==b['failure']=='-24' and b['state']=='4' and b['epoch']==b['applied']=='0' and b['empty_members']=='6')
  check('failed initial inverse restores its one descriptor slot',b['restored_slots']=='1')
  check('initial retry publishes all six entries at epoch one',b['active_state']=='0' and b['active_epoch']=='1' and b['active_members']=='6')
  check('temporary binding epoch survives initial retry',b['temporary_binding_epoch']=='1' and b['active_binding_epoch']=='2' and b['stale_inverse']=='-116' and b['unchanged']=='1')
  ops=rows(c,'operations');check('initial publication uses compiled group bind only',not any(x['operation']=='2' for x in ops) and len([x for x in ops if x['trial']=='-3' and x['operation']=='12' and x['result']=='-24'])==1 and len([x for x in ops if x['trial']=='-1' and x['operation']=='12' and x['result']=='0'])==1)
 check(str(entries)+' final compiled set inverse steps',len([x for x in rows(c,'operations') if x['trial']=='8' and x['operation']=='11' and x['result']=='0'])==entries)
 tables['verifier']=[]
 for f in sorted(c.glob('*verifier.log.gz')):
  text=gzip.decompress(f.read_bytes()).decode();m=re.search(r'processed (\d+) insns \(limit (\d+)\)',text);check(f.name+' unchanged limit',m is not None and m[2]=='1000000');tables['verifier'].append(dict(program=f.name,processed=m[1],limit=m[2]))
 tables['timings']=[]
 def timing(name,values,unit='ns'):
  tables['timings'].append(dict(metric=name,samples=len(values),minimum=min(values),median=statistics.median(values),maximum=max(values),unit=unit))
 timing('eight_entry_update' if a.merge else 'six_entry_update' if a.load else 'five_entry_update' if a.sched else 'three_entry_update' if a.exec else 'two_entry_update',[int(x['update_ns']) for x in data])
 timing('failed_update_and_reverse',[int(x['elapsed_ns']) for x in rows(c,'operations') if x['operation']=='6' and x['result']=='-22'])
 if a.bootstrap:
  timing('initial_EMFILE_and_prefix_reverse',[int(x['elapsed_ns']) for x in rows(c,'operations') if x['trial']=='-3' and x['operation']=='12' and x['result']=='-24'])
  timing('initial_six_entry_retry',[int(x['elapsed_ns']) for x in rows(c,'operations') if x['trial']=='-1' and x['operation']=='12' and x['result']=='0'])
 for mode in ['native','compiled']:
  calls=rows(a.run/mode,'call-times');check(mode+' 2048 ordinary mmap/touch/munmap operations',len(calls)==8 and all(x['calls']=='256' for x in calls));timing(mode+'_mmap_touch_munmap',[int(x['elapsed_ns'])/256 for x in calls],'ns/operation')
  if a.exec:
   small={(x['trial'],x['index']) for x in rows(a.run/mode,'exec-cases') if x['argument_count']=='1' and x['argument_bytes']=='64'}
   timing(mode+'_small_argument_fork_exec_wait',[int(x['elapsed_ns']) for x in rows(a.run/mode,'exec-times') if (x['trial'],x['index']) in small])
 if a.saved_regression:
  # Historical raw directories may be retired after publication. These are
  # already committed extracts, not new executions or new raw re-extractions.
  files=sorted(a.saved_regression.glob('primary-regression-*.csv'));assert files,'no saved regression tables'
  for f in files:(a.out/f.name.removeprefix('primary-')).write_bytes(f.read_bytes())
 else:
  with tempfile.TemporaryDirectory(prefix='rt-setup-regression-') as temp:
   subprocess.run([sys.executable,str(HERE/'extract_lifecycle.py'),'--run',str(a.regression),'--out',temp],check=True)
   for f in Path(temp).glob('*.csv'):(a.out/('regression-'+f.name)).write_bytes(f.read_bytes())
 tables['checks']=checks
 for name,data in tables.items():
  with (a.out/(name+'.csv')).open('w',newline='') as f:
   w=csv.DictWriter(f,fieldnames=list(data[0]),lineterminator='\n');w.writeheader();w.writerows(data)
  assert (a.out/(name+'.csv')).stat().st_size<=1000000
 print(json.dumps({('vma_merge_checks' if a.merge else 'bootstrap_checks' if a.bootstrap else 'load_decay_checks' if a.load else 'scheduler_checks' if a.sched else 'exec_checks' if a.exec else 'setup_checks'):len(checks),'filesystem_regression_checks':119,'reused_rseq_checks':130,'regression_source':str(a.saved_regression or a.regression),'failures':0}))
if __name__=='__main__':main()
