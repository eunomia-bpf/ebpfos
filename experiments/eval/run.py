#!/usr/bin/env python3
"""Build evaluation-only C/C++ transport and run focused, serial KVM guests."""
import argparse,gzip,json,shlex,subprocess,sys,tarfile
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2]
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(ROOT/'archive/experiments/rt-live'))
from component_run import guest,packed

def main():
 p=argparse.ArgumentParser(description=__doc__)
 for key in ['manifest','old-manifest','image','sdk','libbpf','authority','authority-load','scheduler-load','work','out']:
  p.add_argument('--'+key,type=Path,required=True)
 p.add_argument('--next-manifest',type=Path,help='normal emitted manifest rows for different candidate versions')
 p.add_argument('--faulty-manifest',type=Path,help='one normal emitted manifest row whose replacement must refuse admission')
 p.add_argument('--reservoir-observer',action='store_true',help='sample completed call spans across the full run instead of the first window')
 p.add_argument('--memory-workload',action='store_true',help='measure ordinary mmap/mprotect split and merge with fork/COW checks')
 p.add_argument('--threaded-memory-workload',action='store_true',help='measure protection throughput and retained VMAs with concurrent threads')
 p.add_argument('--memory-state-spans',action='store_true',help='group removable memory call spans by entry anon_vma relation, direction and return value')
 p.add_argument('--live-refusal',action='store_true',help='refuse candidate code while the original or revised memory body is active')
 p.add_argument('--guest-memory-mib',type=int,default=2048,help='guest RAM, recorded in the actual QEMU command')
 p.add_argument('--guest-progress',action='store_true',help='write cold-control stage names to the serial console for incomplete-guest diagnosis')
 p.add_argument('--lifecycle-workload',action='store_true',help='retain a process address space across a resource-triggered rollback')
 p.add_argument('--resource-workload',action='store_true',help='measure VMA count, churn and guest mapping-limit costs')
 p.add_argument('--records-workload',action='store_true',help='measure protected record updates, fork snapshots and complete allocation lifetime')
 p.add_argument('--live-records-workload',action='store_true',help='retain one record process across streaming, mid-transaction updates and native rollback')
 p.add_argument('--merge-observer',action='store_true',help='observe shared anon_vma cases separately from ordinary timing')
 p.add_argument('--observe-function',help='select comma-separated original entries for removable span observation')
 p.add_argument('--repeat',type=int,default=1,help='independent serial guest repetitions; reverse arm order on alternate repetitions')
 p.add_argument('--arm',choices=['native-plain','compiled-plain','native-observed','compiled-observed','native-counted','compiled-counted'],action='append')
 a=p.parse_args();w=a.work.resolve();o=a.out.resolve();w.mkdir(parents=True,exist_ok=True);o.mkdir(parents=True,exist_ok=True)
 def read(path):return json.loads(gzip.decompress(path.read_bytes())if path.suffix=='.gz'else path.read_bytes())
 if a.repeat<1:p.error('--repeat must be positive')
 rows=read(a.manifest);old={r['function']:r for r in read(a.old_manifest)};candidates={r['function']:r for r in read(a.next_manifest)}if a.next_manifest else{}
 files={'workload':ROOT/'experiments/rt-live/workload.sh','scheduler-load':a.scheduler_load.resolve()};versions=[]
 for row in rows:
  prior=old.get(row['function'])
  if prior and prior['object']!=prior.get('next_object',prior['object']):
   row['next_object']=row['object'];row['next_fields']=row['fields'];row['object']=prior['object'];row['fields']=prior['fields']
  if row['function']in candidates:
   row['next_object']=candidates[row['function']]['object'];row['next_fields']=candidates[row['function']]['fields']
  if row['object']!=row.get('next_object',row['object']):versions.append({k:row[k]for k in ['function','object','next_object','fields','next_fields']})
 # Retain host artifact names before replacing them with guest paths.
 packed(o/'host-manifest.json.gz',json.dumps(rows).encode());packed(o/'changed-versions.json.gz',json.dumps(versions).encode())
 for row in rows:
  for key in ['object','fields','next_object','next_fields']:
   if key not in row:continue
   path=Path(row[key]).resolve();name='artifact-'+str(len(files))+('.o'if key.endswith('object')else'.tsv');files[name]=path;row[key]='/'+name
 manifest=w/'functions.json';manifest.write_text(json.dumps(rows));files['functions.json']=manifest
 if a.faulty_manifest:
  fault=read(a.faulty_manifest)
  for key,guest_name in [('object','faulty.o'),('fields','faulty.tsv')]:files[guest_name]=Path(fault[key]).resolve();fault[key]='/'+guest_name
  path=w/'faulty.json';path.write_text(json.dumps(fault));files['faulty.json']=path
 sdk=a.sdk.resolve();inc=['-I'+str(sdk/'include/uapi'),'-I'+str(sdk/'tools/include'),'-I'+str(sdk/'tools/lib')]
 defines=['-DRT_ENTRY_CAPACITY='+str(max(256,len(rows))),'-DRT_INDEPENDENT_OBJECTS']
 def build(name,args):
  proc=subprocess.run(list(map(str,args)),capture_output=True);packed(o/(name+'-build.log.gz'),json.dumps({'argv':list(map(str,args)),'rc':proc.returncode}).encode()+b'\n'+proc.stdout+proc.stderr)
  if proc.returncode:raise RuntimeError(proc.stderr.decode(errors='replace')[-2500:])
 libs=shlex.split(subprocess.check_output(['llvm-config-18','--link-static','--ldflags','--system-libs','--libs','support'],text=True))
 with tarfile.open(o/'executed-source.tar.gz','w:gz')as archive:
  sources=[*HERE.rglob('*.cpp'),*HERE.rglob('*.c'),*HERE.rglob('*.h'),*HERE.rglob('*.patch'),HERE/'run.py']+[ROOT/'archive/experiments/rt-live'/name for name in ['ondemand_switch.cpp','function_entries.h','function_entries.bpf.c','function_entries_observe.h','function_entries_observe.bpf.c','component_run.py','workload.sh','scheduler_load.c']]
  for path in sources:archive.add(path,arcname=str(path.relative_to(ROOT)),recursive=False)
 build('controller',['clang++-18','-static','-O2','-std=c++17',*defines,*inc,'-I/usr/lib/llvm-18/include',HERE/'controller.cpp',a.authority.resolve(),a.authority_load.resolve(),a.libbpf.resolve(),*libs,'-lelf','-lz','-lzstd','-o',w/'controller'])
 build('bench',['gcc','-static','-O2','-Wall','-Wextra',HERE/'bench.c','-o',w/'bench'])
 if a.memory_workload:
  build('extra-bench',['gcc','-static','-O2','-Wall','-Wextra',HERE/('overhead/memory_states_workload.c'if a.memory_state_spans else'usefulness/memory_mappings.c'),'-o',w/'extra-bench']);files['extra-bench']=w/'extra-bench'
 if a.threaded_memory_workload:
  build('thread-bench',['gcc','-static','-O2','-pthread','-Wall','-Wextra',HERE/'usefulness/memory_threads.c','-o',w/'thread-bench']);files['thread-bench']=w/'thread-bench'
 if a.resource_workload:
  build('resource-bench',['gcc','-static','-O2','-Wall','-Wextra',HERE/'usefulness/memory_resources.c','-o',w/'resource-bench']);files['resource-bench']=w/'resource-bench'
 if a.records_workload:
  build('records-bench',['gcc','-static','-O2','-Wall','-Wextra',HERE/'usefulness/protected_records.c','-o',w/'records-bench']);files['records-bench']=w/'records-bench'
 if a.live_records_workload:
  build('live-records-bench',['gcc','-static','-O2','-Wall','-Wextra',HERE/'usefulness/live_records.c','-o',w/'live-records-bench']);files['live-records-bench']=w/'live-records-bench'
 if a.lifecycle_workload:
  build('lifecycle-bench',['gcc','-static','-O2','-Wall','-Wextra',HERE/'usefulness/memory_lifecycle.c','-o',w/'lifecycle-bench']);files['lifecycle-bench']=w/'lifecycle-bench'
 observer=HERE/'overhead/memory_states.bpf.c'if a.memory_state_spans else HERE/'overhead/reservoir.bpf.c'if a.reservoir_observer else ROOT/'experiments/rt-live/function_entries_observe.bpf.c'
 for label,source in [('manager',ROOT/'experiments/rt-live/function_entries.bpf.c'),('observer',observer),('invalid',HERE/'invalid.bpf.c'),('hits',HERE/'coverage/hits.bpf.c')]:
  build(label,['clang-18','-target','bpf','-mcpu=v3','-O2','-g',*defines,*inc,'-I/usr/include/x86_64-linux-gnu','-c',source,'-o',w/(label+'.o')])
 files.update({name:w/name for name in ['controller','bench','manager.o','observer.o','invalid.o','hits.o']})
 if a.merge_observer:
  build('merge-observer',['clang-18','-target','bpf','-mcpu=v3','-O2','-g',*inc,'-I/usr/include/x86_64-linux-gnu','-c',HERE/'usefulness/merge_observe.bpf.c','-o',w/'merge-observer.o']);files['merge-observer.o']=w/'merge-observer.o'
 packed(o/'input-files.json.gz',json.dumps({k:str(v)for k,v in files.items()}).encode())
 packed(o/'source-identity.txt.gz',subprocess.check_output(['git','rev-parse','HEAD'],cwd=ROOT)+subprocess.check_output(['clang++-18','--version'])+subprocess.check_output(['git','-C','kernel','rev-parse','HEAD'],cwd=ROOT))
 for repetition in range(a.repeat):
  arms=a.arm or ['native-plain','compiled-plain','native-observed','compiled-observed']
  if repetition%2:arms=list(reversed(arms))
  output=o if a.repeat==1 else o/('repeat-%02d'%repetition);work=w if a.repeat==1 else w/('repeat-%02d'%repetition)
  for arm in arms:
   mode,observation=arm.split('-');environment='RT_CPU_HOTPLUG=1 '+('EV_LIVE_REFUSAL=1 'if a.live_refusal else'')+('EV_PROGRESS=1 'if a.guest_progress else'')+('EV_MERGE_OBSERVE=1 'if a.merge_observer else'')+('EV_OBSERVE_FUNCTION='+shlex.quote(a.observe_function)+' 'if a.observe_function else'');launch='/bin/busybox --install -s /bin\nmkdir -p /tmp\n'+environment+'/bin/busybox taskset -c 0 /controller /functions.json /manager.o /observer.o '+mode+' '+observation+' > /output/controller.log 2>&1\necho $? > /output/controller.rc\n'
   packed(output/(arm+'-launch.sh.gz'),launch.encode());guest(work/arm,output,a.image.resolve(),files,launch,arm,memory_mib=a.guest_memory_mib)
   rc=int(gzip.decompress((output/arm/'controller.rc.gz').read_bytes()))
   if rc:raise RuntimeError(arm+' controller rc='+str(rc)+'; inspect '+str(output/arm/'controller.log.gz'))
   summary=json.loads(gzip.decompress((output/arm/'summary.json.gz').read_bytes()))
   print(json.dumps({'repetition':repetition,'arm':arm,'controller_rc':rc,**summary}),flush=True)
if __name__=='__main__':main()
