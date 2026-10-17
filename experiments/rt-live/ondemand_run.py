#!/usr/bin/env python3
"""Run successive ready snapshots through the same cold linker in scoped KVM."""
import argparse,gzip,json
from pathlib import Path
from component_run import guest,packed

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
 p.add_argument('--arm',choices=['native','compiled','failure'],action='append')
 p.add_argument('--workload',type=Path,default=Path(__file__).with_name('workload.sh'))
 a=p.parse_args()
 if bool(a.build_inputs)==bool(a.controller or a.manager) or (not a.build_inputs and not(a.controller and a.manager)):
  p.error('provide --build-inputs or both --controller and --manager')
 w=a.work.resolve();o=a.out.resolve();w.mkdir(parents=True,exist_ok=True);o.mkdir(parents=True,exist_ok=True)
 raw_snapshots=[]
 for path in a.snapshot:
  data=path.read_bytes();raw_snapshots.append(json.loads(gzip.decompress(data)if path.suffix=='.gz'else data))
 if a.build_inputs:
  a.controller,a.manager=build_runtime(raw_snapshots,a.build_inputs.resolve(),w,o)
 files={'controller':a.controller.resolve(),'manager.o':a.manager.resolve(),'scheduler-load':a.scheduler_load.resolve(),'workload':a.workload.resolve()}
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
  launch+='RT_CPU_HOTPLUG=1 /bin/busybox taskset -c 0 /controller /tmp/functions.json /manager.o '+arm+(' --complete=/tmp/functions.complete'if arm!='native'else'')+' > /output/controller.log 2>&1\nrc=$?\n'
  if arm!='native':launch+='kill "$feeder" 2>/dev/null\nwait "$feeder" 2>/dev/null\n'
  launch+='echo $rc > /output/controller.rc\n';packed(o/(arm+'-launch.sh.gz'),launch.encode())
  guest(w,o,(a.native_image if arm=='native'else a.image).resolve(),files,launch,arm)
  rc=int(gzip.decompress((o/arm/'controller.rc.gz').read_bytes()));s=json.loads(gzip.decompress((o/arm/'summary.json.gz').read_bytes()));print(json.dumps(dict(arm=arm,rc=rc,**s)),flush=True)
  if rc:raise RuntimeError(arm+' linker failed; retain raw diagnostics')
if __name__=='__main__':main()
