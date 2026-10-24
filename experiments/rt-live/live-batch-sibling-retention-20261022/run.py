#!/usr/bin/env python3
"""Check two executed children retain one compiled version across staggered reaping."""
import argparse,gzip,json,subprocess
from pathlib import Path
p=argparse.ArgumentParser();p.add_argument('--work',type=Path,required=True);p.add_argument('--out',type=Path,required=True);p.add_argument('--tag',default='checked');a=p.parse_args();w=a.work.resolve();r=a.out.resolve();w.mkdir(parents=True,exist_ok=True);r.mkdir(parents=True,exist_ok=True);here=Path(__file__).resolve().parent

def run(label,argv):
 argv=list(map(str,argv));q=subprocess.run(argv,capture_output=True,text=True);(r/(label+'-command.json.gz')).write_bytes(gzip.compress(json.dumps(dict(argv=argv,rc=q.returncode,stdout=q.stdout,stderr=q.stderr)).encode()));print(label,q.returncode,q.stdout[-500:],q.stderr[-1800:],flush=True);q.check_returncode()

controller=Path('/var/tmp/rt-task-state-replacement-batches-20261022-01/controller');assert controller.is_file()
run('probe-build',['clang-18','-O2','-g','-Wall','-Wextra','-Werror','-Wno-misleading-indentation','-static','-pthread','-I','kernel/tools/lib','-I','kernel/tools/include','-I','.build/rt-credential-framework-image-20261020-01/source/tools/include/uapi',here/'probe.c','.build/kernel-x86_64/tools/bpf/resolve_btfids/libbpf/libbpf.a','-lelf','-lz','-lzstd','-lm','-o',w/'probe'])
fresh=json.loads(gzip.decompress((r/'functions.json.gz').read_bytes()));assert len(fresh)==9 and all(v['status']=='emitted'for v in fresh)
old=json.loads(gzip.decompress(Path('results/rt-credential-write-source-batches-20261022-01/repaired-pipeline-functions.json.gz').read_bytes()))+json.loads(gzip.decompress(Path('results/rt-cpu-output-source-batches-20261022-01/functions.json.gz').read_bytes()));by_name={v['function']:v for v in old+fresh}
bundle=['__x64_sys_umask','__x64_sys_personality','__x64_sys_getresuid','__x64_sys_getresgid','__x64_sys_getgroups','__x64_sys_getcpu'];getters=['__x64_sys_getuid','__x64_sys_geteuid','__x64_sys_getgid','__x64_sys_getegid'];cpu=['__x64_sys_getcpu'];priority=['__x64_sys_sched_get_priority_max','__x64_sys_sched_get_priority_min'];bundle+=priority;active=bundle+getters;late=getters+['__x64_sys_getgroups','__x64_sys_getresuid','__x64_sys_getresgid']+priority
prepared=[by_name[n]for n in active];catalog=w/'catalog.json';catalog.write_text(json.dumps(prepared));bundle_catalog=w/'bundle.json';bundle_catalog.write_text(json.dumps([by_name[n]for n in bundle]))
late_catalog=w/'late.json';late_catalog.write_text(json.dumps(fresh));cpu_catalog=w/'cpu.json';cpu_catalog.write_text(json.dumps([by_name[n]for n in cpu]));
sample=w/'sample.json';sample.write_text(json.dumps([dict(function=n,slot=i,result_bits=64,scalar_differential=False)for i,n in enumerate(active)]))
run('console-build',['clang-18','-O2','-g','-Wall','-Wextra','-Werror','-static',here/'console.c','-o',w/'console'])
run('priority-build',['clang-18','-O2','-g','-Wall','-Wextra','-Werror','-static','-pthread',here/'priority.c','-o',w/'priority'])
commands=[dict(op='link',functions=bundle,require_all=True),dict(op='link',functions=bundle,catalog=str(bundle_catalog),require_all=True),
 dict(op='spawn',argv=['/probe'],inherit_views=[1,2],view_channel=True,ready=True,stdout='/output/first.csv'),
 dict(op='exec',argv=['/probe','--snapshot','before'],stdout='/output/before.csv'),dict(op='job_status'),
 dict(op='link',functions=cpu,catalog=str(cpu_catalog),require_all=True),dict(op='exec',argv=['/console'],native_stdout='console.csv',stdout='/output/replaced.csv'),
 dict(op='exec',argv=['/probe','--move-sessions'],native_stdout='sessions.csv',stdout='/output/sessions.csv'),
 dict(op='exec',argv=['/probe','--exit-leaders'],native_stdout='leader-exits.csv',stdout='/output/leader-exits.csv'),
 dict(op='exec',argv=['/probe','--snapshot','replaced'],stdout='/output/replaced-progress.csv'),dict(op='job_status'),
 dict(op='link',functions=late,catalog=str(late_catalog),require_all=True),
 dict(op='exec',argv=['/probe','--snapshot','before-replacement'],stdout='/output/before-replacement.csv'),
 dict(op='link',functions=late,catalog=str(late_catalog),require_all=True),dict(op='offer_view',history=5),
 dict(op='exec',argv=['/probe','--replacement-live'],native_stdout='replacement-control.csv',stdout='/output/replacement-control.csv'),
 dict(op='exec',argv=['/console'],native_stdout='console.csv',stdout='/output/replacement-console.csv'),
 dict(op='exec',argv=['/priority'],native_stdout='priority.csv',stdout='/output/replacement-priority.csv'),
 dict(op='exec',argv=['/probe','--snapshot','during-replacement'],stdout='/output/during-replacement.csv'),dict(op='job_status'),
 dict(op='rollback'),dict(op='status',counts=True),
 dict(op='exec',argv=['/probe','--replacement-after-restore'],native_stdout='replacement-after-restore.csv',stdout='/output/replacement-after-restore.csv'),dict(op='status',lifetimes=True,counts=True),
 dict(op='exec',argv=['/probe','--replacement-fork'],native_stdout='replacement-fork.csv',stdout='/output/replacement-fork.csv'),dict(op='status',counts=True),
 dict(op='retire',functions=late,candidates={n:2*len(bundle)+len(cpu)+len(late)+i for i,n in enumerate(late)}),
 dict(op='status',lifetimes=True,counts=True,lifetime_wait_ms=5000),
 dict(op='exec',argv=['/probe','--replacement-post-rollback'],native_stdout='replacement-post-rollback.csv',stdout='/output/replacement-post-rollback.csv'),
 dict(op='exec',argv=['/probe','--replacement-stop'],native_stdout='replacement-stop.csv',stdout='/output/replacement-stop.csv'),
 dict(op='status',lifetimes=True,counts=True,lifetime_wait_ms=5000),
 dict(op='exec',argv=['/probe','--replacement-child-progress'],native_stdout='replacement-child-progress.csv',stdout='/output/replacement-child-progress.csv'),
 dict(op='exec',argv=['/probe','--replacement-child-kill'],native_stdout='replacement-child-kill.csv',stdout='/output/replacement-child-kill.csv'),
 dict(op='status',lifetimes=True,counts=True,lifetime_wait_ms=5000),
 dict(op='exec',argv=['/probe','--replacement-child-zombie-progress'],native_stdout='replacement-child-zombie.csv',stdout='/output/replacement-child-zombie.csv'),
 dict(op='exec',argv=['/probe','--replacement-child-reap'],native_stdout='replacement-child-reap.csv',stdout='/output/replacement-child-reap.csv'),
 dict(op='status',lifetimes=True,counts=True,lifetime_wait_ms=5000),
 dict(op='exec',argv=['/probe','--replacement-peer-progress'],native_stdout='replacement-peer-progress.csv',stdout='/output/replacement-peer-progress.csv'),
 dict(op='exec',argv=['/probe','--replacement-peer-kill'],native_stdout='replacement-peer-kill.csv',stdout='/output/replacement-peer-kill.csv'),
 dict(op='status',lifetimes=True,counts=True,lifetime_wait_ms=5000),
 dict(op='exec',argv=['/probe','--replacement-peer-zombie-progress'],native_stdout='replacement-peer-zombie.csv',stdout='/output/replacement-peer-zombie.csv'),
 dict(op='exec',argv=['/probe','--replacement-peer-reap'],native_stdout='replacement-peer-reap.csv',stdout='/output/replacement-peer-reap.csv'),
 dict(op='status',lifetimes=True,counts=True,lifetime_wait_ms=5000),
 dict(op='exec',argv=['/probe','--snapshot','after-rollback'],stdout='/output/after-rollback.csv'),dict(op='job_status'),
 dict(op='exec',argv=['/priority'],native_stdout='priority.csv',stdout='/output/priority.csv'),dict(op='exec',argv=['/console'],native_stdout='console.csv',stdout='/output/getters.csv'),
 dict(op='exec',argv=['/probe','--snapshot','after'],stdout='/output/after.csv'),dict(op='job_status'),
 dict(op='link',functions=bundle[:2],catalog=str(bundle_catalog),require_all=True),
 dict(op='exec',argv=['/probe','--state-getters'],native_stdout='state.csv',stdout='/output/state.csv'),
 dict(op='commit'),
 dict(op='retire',functions=bundle,candidates={n:i for i,n in enumerate(bundle)}),
 dict(op='retire',functions=bundle,candidates={n:i+len(bundle) for i,n in enumerate(bundle)},keep_observer=True),
 dict(op='status',lifetimes=True,counts=True),
 dict(op='exec',argv=['/probe','--pinned-threads'],native_stdout='pinned.csv',stdout='/output/pinned.csv'),
 dict(op='exec',argv=['/probe','--snapshot','pinned'],stdout='/output/pinned-progress.csv'),dict(op='job_status'),
 dict(op='exec',argv=['/probe','--stop-first-thread'],native_stdout='stopped.csv',stdout='/output/stopped.csv'),
 dict(op='status',lifetimes=True,counts=True,lifetime_wait_ms=5000),
 dict(op='exec',argv=['/probe','--survivor-thread'],native_stdout='survivor.csv',stdout='/output/survivor.csv'),
 dict(op='exec',argv=['/probe','--snapshot','survivor'],stdout='/output/survivor-progress.csv'),dict(op='job_status'),
 dict(op='exec',argv=['/probe','--exec-survivor'],native_stdout='thread-exec.csv',stdout='/output/thread-exec.csv'),
 dict(op='status',lifetimes=True,counts=True),
 dict(op='retire',functions=bundle,candidates={n:i+len(bundle) for i,n in enumerate(bundle)}),
 dict(op='status',lifetimes=True,counts=True),
 dict(op='exec',argv=['/probe','--executed-survivor-progress'],native_stdout='executed-progress.csv',stdout='/output/executed-progress.csv'),
 dict(op='exec',argv=['/probe','--snapshot','executed'],stdout='/output/executed-snapshot.csv'),dict(op='job_status'),
 dict(op='exec',argv=['/probe','--release'],native_stdout='release.csv',stdout='/output/release.csv'),dict(op='join'),
 dict(op='status',lifetimes=True,lifetime_wait_ms=5000),
 dict(op='unlink',functions=active,require_all=True),dict(op='rollback'),
 dict(op='exec',argv=['/console'],native_stdout='console.csv',stdout='/output/restored.csv'),
 dict(op='exec',argv=['/priority'],native_stdout='priority.csv',stdout='/output/priority-restored.csv'),
 dict(op='commit'),dict(op='unlink',functions=active,require_all=True),dict(op='commit'),dict(op='retire',functions=active),dict(op='status',lifetimes=True,lifetime_wait_ms=5000)]
path=w/'commands.jsonl';path.write_text(''.join(json.dumps(v)+'\n'for v in commands));base=json.loads(gzip.decompress(Path('results/rt-pipe-pinned-pages-views-20261021-01/receipt-observed/plan.json.gz').read_bytes()));files={name:base['files'][name]for name in ['manager.o','task-manager.o','observer.o']};files.update({'controller':str(controller),'probe':str(w/'probe'),'console':str(w/'console'),'sample.json':str(sample),'priority':str(w/'priority')})
plan=dict(image=str(Path('/var/tmp/rt-credential-write-source-batches-20261022-01/final-image/arch/x86/boot/bzImage')),controller='controller',manager='manager.o',task_manager='task-manager.o',files=files,sessions=[dict(scope='task',catalog=str(catalog),commands=str(path),environment='RT_LINK_COUNT_PLAN=/sample.json RT_LINK_COUNT_OBJECT=/observer.o')],native='/probe > /output/probe.csv & worker=$!\nwhile [ ! -e /output/ready-state ]; do kill -0 "$worker" || exit 1; /bin/busybox sleep 0.01; done\n/probe --snapshot before > /output/before.csv && /probe --move-sessions > /output/sessions.csv && /probe --exit-leaders > /output/leader-exits.csv && /probe --replacement-live > /output/replacement-control.csv && /probe --snapshot after > /output/after.csv && /console > /output/console.csv && /probe --replacement-after-restore > /output/replacement-after-restore.csv && /probe --replacement-fork > /output/replacement-fork.csv && /probe --replacement-post-rollback > /output/replacement-post-rollback.csv && /probe --replacement-stop > /output/replacement-stop.csv && /probe --replacement-child-progress > /output/replacement-child-progress.csv && /probe --replacement-child-kill > /output/replacement-child-kill.csv && /probe --replacement-child-zombie-progress > /output/replacement-child-zombie.csv && /probe --replacement-child-reap > /output/replacement-child-reap.csv && /probe --replacement-peer-progress > /output/replacement-peer-progress.csv && /probe --replacement-peer-kill > /output/replacement-peer-kill.csv && /probe --replacement-peer-zombie-progress > /output/replacement-peer-zombie.csv && /probe --replacement-peer-reap > /output/replacement-peer-reap.csv && /probe --state-getters > /output/state.csv && /probe --pinned-threads > /output/pinned.csv && /probe --stop-first-thread > /output/stopped.csv && /probe --survivor-thread > /output/survivor.csv && /probe --snapshot survivor > /output/survivor-progress.csv && /probe --exec-survivor > /output/thread-exec.csv && /probe --executed-survivor-progress > /output/executed-progress.csv && /probe --snapshot executed > /output/executed-snapshot.csv && /priority > /output/priority.csv && /probe --release > /output/release.csv || exit 1\nwait "$worker" || exit 1',compare=[dict(native=phase+'.csv',compiled=phase+'.csv')for phase in ['replacement-control','replacement-after-restore','replacement-post-rollback','replacement-stop','replacement-fork','replacement-child-progress','replacement-child-kill','replacement-child-zombie','replacement-child-reap','replacement-peer-progress','replacement-peer-kill','replacement-peer-zombie','replacement-peer-reap']]+[dict(native='console.csv',compiled='replacement-console.csv'),dict(native='priority.csv',compiled='replacement-priority.csv'),dict(native='priority.csv',compiled='priority.csv'),dict(native='priority.csv',compiled='priority-restored.csv'),dict(native='probe.csv',compiled='first.csv'),dict(native='sessions.csv',compiled='sessions.csv'),dict(native='leader-exits.csv',compiled='leader-exits.csv'),dict(native='pinned.csv',compiled='pinned.csv'),dict(native='state.csv',compiled='state.csv'),dict(native='stopped.csv',compiled='stopped.csv'),dict(native='survivor.csv',compiled='survivor.csv'),dict(native='thread-exec.csv',compiled='thread-exec.csv'),dict(native='executed-progress.csv',compiled='executed-progress.csv')]+[dict(native='console.csv',compiled=phase+'.csv')for phase in ['replaced','getters','restored']]+[dict(native='release.csv',compiled=phase+'.csv')for phase in ['release']]+[dict(native=f'group-{slot}.csv',compiled=f'group-{slot}.csv')for slot in range(2)])
path=w/'plan.json';path.write_text(json.dumps(plan,indent=2));run(a.tag,['python3','tools/rt.py','run','--plan',path,'--work',w/(a.tag+'-guests'),'--out',r/a.tag,'--guest-jobs','1'])
