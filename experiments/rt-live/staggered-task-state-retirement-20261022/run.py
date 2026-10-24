#!/usr/bin/env python3
"""Retire drained task generations independently while shared-state survivors run."""
import argparse,gzip,json,subprocess
from pathlib import Path
p=argparse.ArgumentParser();p.add_argument('--work',type=Path,required=True);p.add_argument('--out',type=Path,required=True);a=p.parse_args();w=a.work.resolve();r=a.out.resolve();w.mkdir(parents=True,exist_ok=True);r.mkdir(parents=True,exist_ok=True);here=Path(__file__).resolve().parent

def run(label,argv):
 argv=list(map(str,argv));q=subprocess.run(argv,capture_output=True,text=True);(r/(label+'-command.json.gz')).write_bytes(gzip.compress(json.dumps(dict(argv=argv,rc=q.returncode,stdout=q.stdout,stderr=q.stderr)).encode()));print(label,q.returncode,q.stdout[-500:],q.stderr[-1800:],flush=True);q.check_returncode()

controller=Path('/var/tmp/rt-task-state-replacement-batches-20261022-01/controller');assert controller.is_file()
run('probe-build',['clang-18','-O2','-g','-Wall','-Wextra','-Werror','-Wno-misleading-indentation','-static','-pthread','-I','kernel/tools/lib','-I','kernel/tools/include','-I','.build/rt-credential-framework-image-20261020-01/source/tools/include/uapi',here/'probe.c','.build/kernel-x86_64/tools/bpf/resolve_btfids/libbpf/libbpf.a','-lelf','-lz','-lzstd','-lm','-o',w/'probe'])
state=json.loads(gzip.decompress(Path('results/rt-task-id-source-batches-20261022-01/state-pipeline-functions.json.gz').read_bytes()));assert len(state)==2 and all(v['status']=='emitted'for v in state);getters=json.loads(Path('.build/rt-unicode-batches-20261020-01/credential-regression/functions.json').read_text());getters=[v for v in getters if v['function']in ['__x64_sys_getuid','__x64_sys_geteuid']];assert len(getters)==2
catalog=w/'catalog.json';catalog.write_text(json.dumps(state+getters));state_catalog=w/'state.json';state_catalog.write_text(json.dumps(state));names=[v['function']for v in state+getters];sample=w/'sample.json';sample.write_text(json.dumps([dict(function=name,slot=i,result_bits=64,scalar_differential=False)for i,name in enumerate(names)]))
run('later-build',['clang-18','-O2','-g','-Wall','-Wextra','-Werror','-static',here.parent/'task-state-replacement-batches-20261022/later.c','-o',w/'later'])
commands=[
 dict(op='link',functions=names[:2],require_all=True),dict(op='link',functions=names[:2],catalog=str(state_catalog),require_all=True),
 dict(op='spawn',argv=['/probe'],inherit_views=[1,2],ready=True,stdout='/output/first.csv'),
 dict(op='exec',argv=['/probe','--snapshot','before'],stdout='/output/before.csv'),dict(op='job_status'),
 dict(op='link',functions=names[:2],catalog=str(state_catalog),require_all=True),dict(op='link',functions=names[2:],require_all=True),
 dict(op='exec',argv=['/later'],native_stdout='later.csv',stdout='/output/later.csv'),
 dict(op='exec',argv=['/probe','--snapshot','both'],stdout='/output/both.csv'),dict(op='job_status'),dict(op='commit'),
 dict(op='exec',argv=['/probe','--stop-first'],native_stdout='stopped.csv',stdout='/output/stopped.csv'),
 dict(op='retire',functions=names[:2],candidates={names[0]:0,names[1]:1}),dict(op='status',lifetimes=True,counts=True,lifetime_wait_ms=5000),
 dict(op='exec',argv=['/probe','--snapshot','survivor'],stdout='/output/survivor.csv'),dict(op='job_status'),
 dict(op='exec',argv=['/later'],native_stdout='later.csv',stdout='/output/later-survivor.csv'),
 dict(op='exec',argv=['/probe','--snapshot','after'],stdout='/output/after.csv'),
 dict(op='retire',functions=names[:2],candidates={names[0]:2,names[1]:3}),dict(op='status',lifetimes=True,counts=True),dict(op='exec',argv=['/probe','--survivor-progress'],native_stdout='pinned.csv',stdout='/output/pinned.csv'),dict(op='job_status'),
 dict(op='exec',argv=['/probe','--release'],native_stdout='release.csv',stdout='/output/release.csv'),dict(op='join'),dict(op='status',lifetimes=True,lifetime_wait_ms=5000),
 dict(op='unlink',functions=names,require_all=True),dict(op='rollback'),
 dict(op='exec',argv=['/later'],native_stdout='later.csv',stdout='/output/later-restored.csv'),
 dict(op='commit'),dict(op='unlink',functions=names,require_all=True),dict(op='commit'),dict(op='retire',functions=names),dict(op='status',lifetimes=True,lifetime_wait_ms=5000)]
path=w/'commands.jsonl';path.write_text(''.join(json.dumps(v)+'\n'for v in commands));base=json.loads(gzip.decompress(Path('results/rt-pipe-pinned-pages-views-20261021-01/receipt-observed/plan.json.gz').read_bytes()));files={name:base['files'][name]for name in ['manager.o','task-manager.o','observer.o']};files.update({'controller':str(controller),'probe':str(w/'probe'),'later':str(w/'later'),'sample.json':str(sample)})
plan=dict(image=str(Path('.build/rt-credential-batches-20261020-01/framework-image-final/arch/x86/boot/bzImage').resolve()),controller='controller',manager='manager.o',task_manager='task-manager.o',files=files,sessions=[dict(scope='task',catalog=str(catalog),commands=str(path),environment='RT_LINK_COUNT_PLAN=/sample.json RT_LINK_COUNT_OBJECT=/observer.o')],native='/probe > /output/probe.csv & worker=$!\nwhile [ ! -e /output/ready-state ]; do kill -0 "$worker" || exit 1; /bin/busybox sleep 0.01; done\n/probe --snapshot before > /output/before.csv && /probe --snapshot both > /output/both.csv && /later > /output/later.csv && /probe --stop-first > /output/stopped.csv && /probe --snapshot survivor > /output/survivor.csv && /probe --survivor-progress > /output/pinned.csv && /probe --release > /output/release.csv || exit 1\nwait "$worker" || exit 1',compare=[dict(native='probe.csv',compiled='first.csv')]+[dict(native='later.csv',compiled=phase+'.csv')for phase in ['later','later-survivor','later-restored']]+[dict(native='release.csv',compiled='release.csv'),dict(native='stopped.csv',compiled='stopped.csv'),dict(native='pinned.csv',compiled='pinned.csv')]+[dict(native=f'group-{slot}.csv',compiled=f'group-{slot}.csv')for slot in range(2)])
path=w/'plan.json';path.write_text(json.dumps(plan,indent=2));run('retained',['python3','tools/rt.py','run','--plan',path,'--work',w/'retained-guests','--out',r/'retained','--guest-jobs','1'])
