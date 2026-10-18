#!/usr/bin/env python3
"""Run successive ready snapshots through the same cold linker in scoped KVM."""
import argparse,csv,gzip,hashlib,json,subprocess
from pathlib import Path
import sys
ROOT=Path(__file__).resolve().parents[1]
RT=ROOT/"experiments/rt-live"
sys.path.insert(0,str(RT))
from runtime.pipeline import guest,packed
from runtime.guest_pool import run_guests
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

def named_launch(commands, observed=False, background=False):
 """Drive the public resident interface; publication stays in RT's service."""
 launch='/bin/busybox --install -s /bin\nmkdir -p /tmp\n'
 if background:
  launch+='/bin/busybox taskset -c 1 /bin/busybox sh /background-workload > /output/background.log 2>&1 &\nrt_background_pid=$!\n'
 launch+='run_workload() { RT_CPU_HOTPLUG=1 /bin/busybox taskset -c 0 /workload > /output/workload-$1.log 2>&1; rc=$?; echo "$1,$rc" >> /output/workload-status.csv; return "$rc"; }\n'
 launch+='echo phase,rc > /output/workload-status.csv\nrun_workload 0; initial=$?\n'
 if commands:
  launch+='if [ "$initial" -eq 0 ]; then\nmkfifo /tmp/requests /tmp/replies\nexec 3<> /tmp/requests 4<> /tmp/replies\n'
  environment='RT_LINK_COUNT_PLAN=/sample-plan.json RT_LINK_COUNT_OBJECT=/sample-observer.o 'if observed else''
  launch+=environment+'/bin/busybox taskset -c 0 /controller /snapshot0.json /manager.o commands - /output < /tmp/requests > /tmp/replies 2> /output/controller.log 3>&- 4>&- &\nserver=$!\nphase=0\n'
  launch+='while IFS= read -r command; do\n printf "%s\\n" "$command" >&3\n IFS= read -r reply <&4 || break\n printf "%s\\n" "$reply" >> /output/command-replies.jsonl\n phase=$((phase + 1))\n run_workload "$phase" || break\ndone < /commands.jsonl\n'
  launch+='exec 3>&-\nwait "$server"\necho $? > /output/controller.rc\nexec 4>&-\nelse\necho 0 > /output/controller.rc\nfi\n'
 else:launch+='echo 0 > /output/controller.rc\n'
 if background:
  launch+='/bin/busybox touch /tmp/rt-background-stop\nwait "$rt_background_pid"\necho $? > /output/background.rc\n'
 return launch

def check_named(out, arm, commands, background=False):
 """Check protocol, rollback and workload evidence without granting admission."""
 directory=out/arm
 def read(name):return gzip.decompress((directory/(name+'.gz')).read_bytes())
 if int(read('controller.rc')):raise RuntimeError(arm+' named controller failed')
 if background and int(read('background.rc')):raise RuntimeError(arm+' continuous workload failed')
 statuses=list(csv.DictReader(read('workload-status.csv').decode().splitlines()))
 if len(statuses)!=len(commands)+1 or any(int(row['rc'])for row in statuses):
  raise RuntimeError(arm+' named workload failed or incomplete')
 reference=gzip.decompress((out/'native/workload-0.log.gz').read_bytes())
 for i in range(len(statuses)):
  if read('workload-'+str(i)+'.log')!=reference:raise RuntimeError(arm+' workload differs from native at switch point '+str(i))
 replies=[json.loads(line)for line in read('command-replies.jsonl').splitlines()]if commands else[]
 from runtime.transactions import check_replies
 check_replies(commands,replies)
 if commands:
  patches=list(csv.DictReader(read('entry-bytes.csv').decode().splitlines()))
  applied=any(outcome.get('applied')for reply in replies for outcome in reply.get('functions',[]))
  if (applied and not patches)or any(row['matched']!='1'for row in patches):raise RuntimeError('named entry-byte check failed')
 summary=dict(arm=arm,commands=len(replies),workloads=len(statuses),differential=True,
              active=[reply['active']for reply in replies],new_admissions='not inferred from interface replay')
 if background:summary['background_workload']=True;summary['background_rc']=int(read('background.rc'))
 packed(directory/'named-summary.json.gz',json.dumps(summary).encode())
 print(json.dumps(summary),flush=True)

def main():
 p=argparse.ArgumentParser(description=__doc__)
 for name in ['work','out','native-image','image','scheduler-load']:
  p.add_argument('--'+name,type=Path,required=True)
 for name in ['controller','manager','build-inputs']:
  p.add_argument('--'+name,type=Path)
 p.add_argument('--snapshot',type=Path,action='append',required=True)
 p.add_argument('--interface',choices=['batch','named'],default='named',help='named uses the resident link/unlink command service at workload switch points')
 p.add_argument('--commands',type=Path,help='JSON-lines link/unlink/status/rollback commands for the named interface; default offers all, unlinks all, then rolls back both transitions')
 p.add_argument('--sample-history',type=Path,help='prior observed entry counts; default uses deterministic module sampling')
 p.add_argument('--sample-size',type=int,default=0,choices=range(0,17))
 p.add_argument('--sample-new',action='store_true',help='sample newly offered names across modules instead of repeatedly observing resident names')
 p.add_argument('--sample-linked-from',type=Path,help='choose measurement candidates from a preceding linked-functions CSV; does not filter publication')
 p.add_argument('--count-only',action='store_true',help='use removable entry counters without timing or scalar observations')
 p.add_argument('--batch-size',type=int,default=128)
 p.add_argument('--guest-jobs',type=int,choices=[1,2],default=2,help='independent native/compiled boots in parallel; all differential and rollback checks remain')
 p.add_argument('--guest-memory-mib',type=int,default=2048,help='memory for each matched guest; use the verification cohort setting when replaying its objects')
 p.add_argument('--runtime-failures',type=Path,help='actual failed differential versions; changed objects can be offered again')
 p.add_argument('--retire-staging',action='store_true',help='remove duplicate guest staging after each fully exported and checked arm')
 p.add_argument('--arm',choices=['native','compiled','failure'],action='append')
 p.add_argument('--workload',type=Path,default=RT/'workload.sh')
 p.add_argument('--background-workload',type=Path,help='Named mode: continuous shell workload on CPU1; finish when /tmp/rt-background-stop appears')
 p.add_argument('--workload-file',type=Path,action='append',default=[],help='additional application file,installed under its basename')
 a=p.parse_args()
 if a.batch_size<=0:p.error('--batch-size must be positive')
 if a.commands and a.interface!='named':p.error('--commands requires --interface named')
 if a.background_workload and a.interface!='named':p.error('--background-workload requires --interface named')
 if a.interface=='named':
  if a.arm and a.arm!=['native','compiled']:p.error('named differential replay requires native then compiled arms')
  if a.sample_size and not a.count_only:p.error('named observations currently support --count-only')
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
 if a.background_workload:files['background-workload']=a.background_workload.resolve()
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
  observer=w/'sample-observer.o';source=RT/'entry_counts.bpf.c'if a.count_only else ROOT/'experiments/eval/overhead/reservoir.bpf.c'
  from entry_build import sdk_includes
  def sdk_command(label,argv):
   argv=list(map(str,argv));q=subprocess.run(argv,capture_output=True)
   packed(o/('sample-'+label+'.json.gz'),json.dumps(dict(argv=argv,rc=q.returncode)).encode()+b'\n'+q.stdout+q.stderr)
   if q.returncode:raise RuntimeError(q.stderr.decode())
   return q.stdout
  includes=sdk_includes(sdk,w/'runtime-build',sdk_command)
  argv=list(map(str,['clang-18','-target','bpf','-mcpu=v3','-g','-O2','-DRT_ENTRY_CAPACITY=16',*includes,'-I/usr/include/x86_64-linux-gnu','-c',source,'-o',observer]))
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
 if a.interface=='named':
  names=sorted(by_name)
  if a.commands:commands=[json.loads(line)for line in a.commands.read_text().splitlines()if line.strip()]
  else:
   commands=[dict(op='link_all')];previous={row['function']:(row.get('object'),row.get('fields'))for row in snapshots[0]if row.get('status')=='emitted'}
   # Each snapshot is a switch point on the same resident interface. Offer new
   # names and changed artifacts; global same-name refresh reports its refusal
   # rather than silently reusing a cached version. Unchanged names stay bound.
   for index,rows in enumerate(snapshots[1:],1):
    current={row['function']:(row.get('object'),row.get('fields'))for row in rows if row.get('status')=='emitted'}
    arrivals=sorted(name for name,artifact in current.items()if previous.get(name)!=artifact)
    commands.append(dict(op='link',functions=arrivals,catalog=f'/snapshot{index}.json')if arrivals else dict(op='status'))
    previous.update(current)
   commands += [dict(op='unlink',functions=names),dict(op='rollback',allow_empty_history=True),dict(op='rollback',allow_empty_history=True)if len(snapshots)==1 else dict(op='unlink',functions=names)]
  if any(command.get('op')not in ['link','link_all','unlink','status','rollback']for command in commands):
   p.error('unsupported named command')
  command_file=w/'commands.jsonl';command_file.write_text(''.join(json.dumps(command)+'\n'for command in commands));files[command_file.name]=command_file
  packed(o/'named-commands.jsonl.gz',command_file.read_bytes())
  def run_arm(arm):
   selected=commands if arm=='compiled'else[]
   launch=named_launch(bool(selected),a.sample_size>0,bool(a.background_workload))
   packed(o/(arm+'-launch.sh.gz'),launch.encode())
   try:
    guest(w,o,(a.native_image if arm=='native'else a.image).resolve(),files,launch,arm,memory_mib=a.guest_memory_mib,retire_staging=a.retire_staging)
   except RuntimeError:
    feedback=record_fault(o/(arm+'-serial.log.gz'),feedback_snapshots,a.runtime_failures)
    packed(o/(arm+'-fault-feedback.json.gz'),json.dumps(feedback).encode())
    raise
  run_guests(['native','compiled'],run_arm,jobs=a.guest_jobs,receipt=o/'guest-throughput.json.gz')
  for arm in ['native','compiled']:check_named(o,arm,commands if arm=='compiled'else[],bool(a.background_workload))
  return
 for arm in a.arm or ['native','compiled','failure']:
  launch='/bin/busybox --install -s /bin\nmkdir -p /tmp\ncp /snapshot0.json /tmp/functions.json\n'
  if arm!='native':launch+='/feed > /output/feed.log 2>&1 &\nfeeder=$!\n'
  launch+='RT_CPU_HOTPLUG=1 /bin/busybox taskset -c 0 /controller /tmp/functions.json /manager.o '+arm+(' --complete=/tmp/functions.complete'if arm!='native'else'')+(' --sample-plan=/sample-plan.json --sample-observer=/sample-observer.o'if a.sample_size else'')+(' --count-only'if a.count_only else'')+' --batch-size='+str(batch_size)+' > /output/controller.log 2>&1\nrc=$?\n'
  if arm!='native':launch+='kill "$feeder" 2>/dev/null\nwait "$feeder" 2>/dev/null\n'
  launch+='echo $rc > /output/controller.rc\n';packed(o/(arm+'-launch.sh.gz'),launch.encode())
  try:
   guest(w,o,(a.native_image if arm=='native'else a.image).resolve(),files,launch,arm,memory_mib=a.guest_memory_mib,retire_staging=a.retire_staging)
  except RuntimeError:
   feedback=record_fault(o/(arm+'-serial.log.gz'),feedback_snapshots,a.runtime_failures)
   packed(o/(arm+'-fault-feedback.json.gz'),json.dumps(feedback).encode())
   # A failed guest is still a failed guest: no rollback or live-link credit.
   raise
  rc=int(gzip.decompress((o/arm/'controller.rc.gz').read_bytes()))
  if rc:raise RuntimeError(arm+' controller failed (rc='+str(rc)+'); retain raw diagnostics')
  s=json.loads(gzip.decompress((o/arm/'summary.json.gz').read_bytes()));print(json.dumps(dict(arm=arm,rc=rc,**s)),flush=True)
if __name__=='__main__':main()
