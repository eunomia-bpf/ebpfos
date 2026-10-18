#!/usr/bin/env python3
"""Run successive ready snapshots through the same cold linker in scoped KVM."""
import argparse,csv,gzip,hashlib,json,subprocess
from pathlib import Path
from component_run import guest,packed
from fault_feedback import record_fault

def sample_functions(by_name, scores, size, arrivals=None):
 """Sample automatically; a new-arrival cut covers modules round-robin."""
 names=by_name if arrivals is None else arrivals
 # Patch space does not grant instrumentation permission. In particular,
 # notrace preemption paths can recurse before a BPF observer's own guard.
 # Keep these functions eligible for direct publication, but unobserved.
 names=[n for n in names if by_name[n].get('site',{}).get('entry_site_kind')!='reserved_instruction']
 ranked=sorted(names,key=lambda n:(-scores.get(n,0),by_name[n]['module'],n))
 if arrivals is None:
  return ranked[:size]if scores else ranked[::max(1,len(ranked)//max(1,size))][:size]
 groups={}
 for name in ranked:groups.setdefault(by_name[name]['module'],[]).append(name)
 chosen=[]
 while groups and len(chosen)<size:
  for module in list(groups):
   chosen.append(groups[module].pop(0))
   if not groups[module]:del groups[module]
   if len(chosen)==size:break
 return chosen

def build_runtime(snapshots, inputs, work, out):
 from entry_build import build
 specification=json.loads(inputs.read_text())
 arguments={name:(inputs.parent/Path(specification[name])).resolve()
            for name in ['sdk','libbpf','authority','authority_load']}
 if 'source' in specification:
  arguments['source']=(inputs.parent/Path(specification['source'])).resolve()
 selection=work/'runtime-selection.json.gz'
 packed(selection,json.dumps([row for rows in snapshots for row in rows
                              if row['status']=='emitted']).encode())
 runtime=work/'runtime-build'
 capacity=build(selection,work=runtime,out=out/'runtime-build',
                independent=True,**arguments)
 packed(out/'runtime-build.json.gz',json.dumps(dict(capacity=capacity,
        inputs={name:str(path)for name,path in arguments.items()})).encode())
 return runtime/'controller',runtime/'function_entries.bpf.o'

def main():
 p=argparse.ArgumentParser(description=__doc__)
 for name in ['work','out','native-image','image','scheduler-load']:
  p.add_argument('--'+name,type=Path,required=True)
 for name in ['controller','manager','build-inputs']:
  p.add_argument('--'+name,type=Path)
 p.add_argument('--snapshot',type=Path,action='append',required=True)
 p.add_argument('--sample-history',type=Path,help='prior observed entry counts; default uses deterministic module sampling')
 p.add_argument('--sample-size',type=int,default=0,choices=range(0,17))
 p.add_argument('--sample-new',action='store_true',help='sample newly offered names across modules instead of repeatedly observing resident names')
 p.add_argument('--sample-linked-from',type=Path,help='choose measurement candidates from a preceding linked-functions CSV; does not filter publication')
 p.add_argument('--count-only',action='store_true',help='use removable entry counters without timing or scalar observations')
 p.add_argument('--batch-size',type=int,default=128)
 p.add_argument('--runtime-failures',type=Path,help='actual failed differential versions; changed objects can be offered again')
 p.add_argument('--retire-staging',action='store_true',help='remove duplicate guest staging after each fully exported and checked arm')
 p.add_argument('--arm',choices=['native','compiled','failure'],action='append')
 p.add_argument('--workload',type=Path,default=Path(__file__).with_name('workload.sh'))
 p.add_argument('--workload-file',type=Path,action='append',default=[],help='additional application file,installed under its basename')
 a=p.parse_args()
 if a.batch_size<=0:p.error('--batch-size must be positive')
 if a.sample_size and not a.build_inputs:p.error('sampled run requires build-inputs')
 if a.count_only and not a.sample_size:p.error('--count-only requires a nonempty automatic sample selection')
 if bool(a.build_inputs)==bool(a.controller or a.manager) or (not a.build_inputs and not(a.controller and a.manager)):
  p.error('provide --build-inputs or both --controller and --manager')
 w=a.work.resolve();o=a.out.resolve();w.mkdir(parents=True,exist_ok=True);o.mkdir(parents=True,exist_ok=True)
 raw_snapshots=[]
 for path in a.snapshot:
  data=path.read_bytes();raw_snapshots.append(json.loads(gzip.decompress(data)if path.suffix=='.gz'else data))
 if a.runtime_failures:
  failed=json.loads(gzip.decompress(a.runtime_failures.read_bytes()));refusals=[]
  for rows in raw_snapshots:
   for row in rows:
    if row.get('status')!='emitted':continue
    matches=[r for r in failed if r['function']==row['function']]
    if matches and any(hashlib.sha256(Path(row['object']).read_bytes()).hexdigest()==r['object_sha256']for r in matches):
     refusals.append(dict(function=row['function'],reason='recorded runtime differential failed',object=row['object']))
     row['status']='failed_differential'
  packed(o/'runtime-refusals.json.gz',json.dumps(refusals).encode())
 if a.build_inputs:
  a.controller,a.manager=build_runtime(raw_snapshots,a.build_inputs.resolve(),w,o)
 files={'controller':a.controller.resolve(),'manager.o':a.manager.resolve(),'scheduler-load':a.scheduler_load.resolve(),'workload':a.workload.resolve()}
 for path in a.workload_file:
  if path.name in files:raise ValueError('workload file would replace runtime input: '+path.name)
  files[path.name]=path.resolve()
 # Observation is removable and explicitly recorded, separate from direct binding.
 by_name={row['function']:row for rows in raw_snapshots for row in rows if row['status']=='emitted'}
 # A requested batch is an upper bound. The generated transport is sized to
 # this cut's actual names, which may contain just one independently ready body.
 batch_size=min(a.batch_size,len(by_name))if a.build_inputs else a.batch_size
 scores={}
 if a.sample_history:
  for row in csv.DictReader(a.sample_history.open()):
   name=row.get('function','');scores[name]=scores.get(name,0)+int(row.get('entries')or row.get('calls')or 0)
 arrivals=None
 if a.sample_new:
  previous={r['function']for r in raw_snapshots[0]if r['status']=='emitted'}if len(raw_snapshots)>1 else set()
  arrivals=set(by_name)-previous
 if a.sample_linked_from:
  with a.sample_linked_from.open() as stream:
   linked={r['function']for r in csv.DictReader(stream)if r.get('linked')in ['1','true','True']}
  arrivals=(set(by_name)if arrivals is None else arrivals)&linked
 chosen=sample_functions(by_name,scores,a.sample_size,arrivals)
 packed(o/'sample-exclusions.json.gz',json.dumps([
  dict(function=n,reason='reservation_is_not_instrumentation_permission')
  for n in sorted(by_name)
  if by_name[n].get('site',{}).get('entry_site_kind')=='reserved_instruction'
 ]).encode())
 plan=[dict(function=n,slot=i,result_bits=by_name[n]['site'].get('result_bits',0),scalar_differential=by_name[n]['site'].get('scalar_differential',False))for i,n in enumerate(chosen)]
 sample_plan=w/'sample-plan.json';sample_plan.write_text(json.dumps(plan));files['sample-plan.json']=sample_plan;packed(o/'sample-plan.json.gz',sample_plan.read_bytes())
 if a.sample_size:
  specification=json.loads(a.build_inputs.read_text());sdk=(a.build_inputs.parent/Path(specification['sdk'])).resolve()
  observer=w/'sample-observer.o';source=Path(__file__).with_name('entry_counts.bpf.c')if a.count_only else Path(__file__).resolve().parents[1]/'eval/overhead/reservoir.bpf.c'
  argv=list(map(str,['clang-18','-target','bpf','-mcpu=v3','-g','-O2','-DRT_ENTRY_CAPACITY=16','-I'+str(sdk/'include/uapi'),'-I'+str(sdk/'tools/include'),'-I'+str(sdk/'tools/lib'),'-I/usr/include/x86_64-linux-gnu','-c',source,'-o',observer]))
  q=subprocess.run(argv,capture_output=True);packed(o/'sample-build.json.gz',json.dumps(dict(argv=argv,rc=q.returncode)).encode()+b'\n'+q.stdout+q.stderr)
  if q.returncode:raise RuntimeError(q.stderr.decode())
  files['sample-observer.o']=observer
 # Keep host objects for fault attribution before transport rewrites paths.
 feedback_snapshots=[[dict(row)for row in rows]for rows in raw_snapshots]
 seen={};snapshots=[];counts=[];attempts=set()
 for rows in raw_snapshots:
  for row in rows:
   if row['status']!='emitted':continue
   for key,suffix in [('object','.o'),('fields','.tsv'),('next_object','.o'),('next_fields','.tsv')]:
    if key not in row:continue
    host=Path(row[key]).resolve();name=seen.setdefault(('object'if key.endswith('object')else'fields',str(host)),str(len(seen))+suffix);files[name]=host;row[key]='/'+name
  attempts.update((r['function'],r['object'],r['fields'],r.get('next_object',r['object']),r.get('next_fields',r['fields']))for r in rows if r['status']=='emitted')
  snapshots.append(rows);counts.append(len(attempts))
 for i,rows in enumerate(snapshots):
  target=w/f'snapshot{i}.json';target.write_text(json.dumps(rows));files[target.name]=target
 # Publish each complete snapshot atomically, after verdicts for its predecessor.
 feed='#!/bin/busybox sh\n'
 for i in range(1,len(snapshots)):
  feed+=f'while [ "$(cat /output/rt-processed 2>/dev/null || echo 0)" -lt {counts[i-1]} ]; do /bin/busybox sleep 0.01; done\ncp /snapshot{i}.json /tmp/functions.new\nmv /tmp/functions.new /tmp/functions.json\n'
 feed+='echo done > /tmp/functions.complete\n';target=w/'feed.sh';target.write_text(feed);files['feed']=target
 packed(o/'snapshots.json.gz',json.dumps(snapshots).encode());packed(o/'input-files.json.gz',json.dumps({k:str(v)for k,v in files.items()}).encode())
 for arm in a.arm or ['native','compiled','failure']:
  launch='/bin/busybox --install -s /bin\nmkdir -p /tmp\ncp /snapshot0.json /tmp/functions.json\n'
  if arm!='native':launch+='/feed > /output/feed.log 2>&1 &\nfeeder=$!\n'
  launch+='RT_CPU_HOTPLUG=1 /bin/busybox taskset -c 0 /controller /tmp/functions.json /manager.o '+arm+(' --complete=/tmp/functions.complete'if arm!='native'else'')+(' --sample-plan=/sample-plan.json --sample-observer=/sample-observer.o'if a.sample_size else'')+(' --count-only'if a.count_only else'')+' --batch-size='+str(batch_size)+' > /output/controller.log 2>&1\nrc=$?\n'
  if arm!='native':launch+='kill "$feeder" 2>/dev/null\nwait "$feeder" 2>/dev/null\n'
  launch+='echo $rc > /output/controller.rc\n';packed(o/(arm+'-launch.sh.gz'),launch.encode())
  try:
   guest(w,o,(a.native_image if arm=='native'else a.image).resolve(),files,launch,arm,retire_staging=a.retire_staging)
  except RuntimeError:
   feedback=record_fault(o/(arm+'-serial.log.gz'),feedback_snapshots,a.runtime_failures)
   packed(o/(arm+'-fault-feedback.json.gz'),json.dumps(feedback).encode())
   # A failed guest is still a failed guest: no rollback or live-link credit.
   raise
  rc=int(gzip.decompress((o/arm/'controller.rc.gz').read_bytes()))
  if rc:raise RuntimeError(arm+' controller failed (rc='+str(rc)+'); retain raw diagnostics')
  s=json.loads(gzip.decompress((o/arm/'summary.json.gz').read_bytes()));print(json.dumps(dict(arm=arm,rc=rc,**s)),flush=True)
if __name__=='__main__':main()
