#!/usr/bin/env python3
"""Keep credential-output versions isolated across privilege transitions and later batches."""
import argparse,gzip,json,subprocess
from pathlib import Path
p=argparse.ArgumentParser();p.add_argument('--work',type=Path,required=True);p.add_argument('--out',type=Path,required=True);a=p.parse_args();w=a.work.resolve();r=a.out.resolve();w.mkdir(parents=True,exist_ok=True);r.mkdir(parents=True,exist_ok=True);here=Path(__file__).resolve().parent

def run(label,argv):
 argv=list(map(str,argv));q=subprocess.run(argv,capture_output=True,text=True);(r/(label+'-command.json.gz')).write_bytes(gzip.compress(json.dumps(dict(argv=argv,rc=q.returncode,stdout=q.stdout,stderr=q.stderr)).encode()));print(label,q.returncode,q.stdout[-500:],q.stderr[-1800:],flush=True);q.check_returncode()

controller=Path('/var/tmp/rt-task-state-replacement-batches-20261022-01/controller');assert controller.is_file()
run('probe-build',['clang-18','-O2','-g','-Wall','-Wextra','-Werror','-Wno-misleading-indentation','-static','-pthread','-I','kernel/tools/lib','-I','kernel/tools/include','-I','.build/rt-credential-framework-image-20261020-01/source/tools/include/uapi',here/'probe.c','.build/kernel-x86_64/tools/bpf/resolve_btfids/libbpf/libbpf.a','-lelf','-lz','-lzstd','-lm','-o',w/'probe'])
prepared=json.loads(gzip.decompress(Path('results/rt-credential-write-source-batches-20261022-01/repaired-pipeline-functions.json.gz').read_bytes()));assert len(prepared)==7
by_name={v['function']:v for v in prepared};state_names=['__x64_sys_umask','__x64_sys_personality'];getters=['__x64_sys_getuid','__x64_sys_geteuid'];outputs=['__x64_sys_getresuid','__x64_sys_getresgid'];group='__x64_sys_getgroups'
assert all(by_name[n]['status']=='emitted'for n in state_names+getters+outputs)
bundle=state_names+outputs+[group];assert all(by_name[n]['status']=='emitted'for n in bundle+getters)
catalog=w/'catalog.json';catalog.write_text(json.dumps(prepared));bundle_catalog=w/'bundle.json';bundle_catalog.write_text(json.dumps([by_name[n]for n in bundle]));third=w/'third.json';third.write_text(json.dumps([by_name[n]for n in outputs+[group]]));active=bundle+getters
sample=w/'sample.json';sample.write_text(json.dumps([dict(function=n,slot=i,result_bits=64,scalar_differential=False)for i,n in enumerate(active)]))
run('console-build',['clang-18','-O2','-g','-Wall','-Wextra','-Werror','-static',here.parent/'credential-write-source-batches-20261022/console.c','-o',w/'console'])
commands=[dict(op='link',functions=bundle,require_all=True),dict(op='link',functions=bundle,catalog=str(bundle_catalog),require_all=True),
 dict(op='spawn',argv=['/probe'],inherit_views=[1,2],ready=True,stdout='/output/first.csv'),
 dict(op='exec',argv=['/probe','--snapshot','before'],stdout='/output/before.csv'),dict(op='job_status'),
 dict(op='link',functions=outputs+[group],catalog=str(third),require_all=True),dict(op='exec',argv=['/console'],native_stdout='console.csv',stdout='/output/replaced.csv'),
 dict(op='exec',argv=['/probe','--snapshot','replaced'],stdout='/output/replaced-progress.csv'),dict(op='job_status'),
 dict(op='link',functions=getters,require_all=True),dict(op='exec',argv=['/console'],native_stdout='console.csv',stdout='/output/getters.csv'),
 dict(op='exec',argv=['/probe','--snapshot','after'],stdout='/output/after.csv'),dict(op='job_status'),
 dict(op='exec',argv=['/probe','--release'],native_stdout='release.csv',stdout='/output/release.csv'),dict(op='join'),
 dict(op='unlink',functions=active,require_all=True),dict(op='rollback'),
 dict(op='exec',argv=['/console'],native_stdout='console.csv',stdout='/output/restored.csv'),
 dict(op='commit'),dict(op='unlink',functions=active,require_all=True),dict(op='commit'),dict(op='retire',functions=active),dict(op='status',lifetimes=True,lifetime_wait_ms=5000)]
path=w/'commands.jsonl';path.write_text(''.join(json.dumps(v)+'\n'for v in commands));base=json.loads(gzip.decompress(Path('results/rt-pipe-pinned-pages-views-20261021-01/receipt-observed/plan.json.gz').read_bytes()));files={name:base['files'][name]for name in ['manager.o','task-manager.o','observer.o']};files.update({'controller':str(controller),'probe':str(w/'probe'),'console':str(w/'console'),'sample.json':str(sample)})
plan=dict(image=str(Path('/var/tmp/rt-credential-write-source-batches-20261022-01/final-image/arch/x86/boot/bzImage')),controller='controller',manager='manager.o',task_manager='task-manager.o',files=files,sessions=[dict(scope='task',catalog=str(catalog),commands=str(path),environment='RT_LINK_COUNT_PLAN=/sample.json RT_LINK_COUNT_OBJECT=/observer.o')],native='/probe > /output/probe.csv & worker=$!\nwhile [ ! -e /output/ready-state ]; do kill -0 "$worker" || exit 1; /bin/busybox sleep 0.01; done\n/probe --snapshot before > /output/before.csv && /probe --snapshot after > /output/after.csv && /console > /output/console.csv && /probe --release > /output/release.csv || exit 1\nwait "$worker" || exit 1',compare=[dict(native='probe.csv',compiled='first.csv')]+[dict(native='console.csv',compiled=phase+'.csv')for phase in ['replaced','getters','restored']]+[dict(native='release.csv',compiled=phase+'.csv')for phase in ['release']]+[dict(native=f'group-{slot}.csv',compiled=f'group-{slot}.csv')for slot in range(2)])
path=w/'plan.json';path.write_text(json.dumps(plan,indent=2));run('shared',['python3','tools/rt.py','run','--plan',path,'--work',w/'guests','--out',r/'shared','--guest-jobs','1'])
