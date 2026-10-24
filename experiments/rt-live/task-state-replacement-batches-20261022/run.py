#!/usr/bin/env python3
"""Refuse an incompatible replacement, retire its unused member, then replace while old process views remain live."""
import argparse,gzip,json,subprocess
from pathlib import Path
p=argparse.ArgumentParser();p.add_argument('--work',type=Path,required=True);p.add_argument('--out',type=Path,required=True);a=p.parse_args();w=a.work.resolve();r=a.out.resolve();w.mkdir(parents=True,exist_ok=True);r.mkdir(parents=True,exist_ok=True);here=Path(__file__).resolve().parent

def run(label,argv):
 argv=list(map(str,argv));q=subprocess.run(argv,capture_output=True,text=True);(r/(label+'-command.json.gz')).write_bytes(gzip.compress(json.dumps(dict(argv=argv,rc=q.returncode,stdout=q.stdout,stderr=q.stderr)).encode()));print(label,q.returncode,q.stdout[-500:],q.stderr[-1800:],flush=True);q.check_returncode()

build=json.loads(gzip.decompress(Path('results/rt-distinct-components-20261018-01/groups-controller-build/controller.log.gz').read_bytes()).split(b'\n',1)[0])['argv'];inputs=json.loads(Path('.build/rt-credential-batches-20261020-01/runtime-inputs.json').read_text());build=[('-I'+inputs['sdk']+v[v.index('/kernel-source/')+len('/kernel-source'):]if v.startswith('-I')and'/kernel-source/'in v else inputs['authority_load']if v.endswith('/field_authority_load.o')else inputs['authority']if v.endswith('/field_authority.o')else v)for v in build];build[build.index('-o')+1]=str(w/'controller');build[build.index('-I/usr/lib/llvm-18/include')+1]=str(here.parent/'ondemand_switch.cpp');run('controller-build',build)
run('probe-build',['clang-18','-O2','-g','-Wall','-Wextra','-Werror','-Wno-misleading-indentation','-static','-pthread','-I','kernel/tools/lib','-I','kernel/tools/include','-I','.build/rt-credential-framework-image-20261020-01/source/tools/include/uapi',here.parent/'shared-directory-views-20261022/probe.c','.build/kernel-x86_64/tools/bpf/resolve_btfids/libbpf/libbpf.a','-lelf','-lz','-lzstd','-lm','-o',w/'probe'])
state=json.loads(gzip.decompress(Path('results/rt-task-id-source-batches-20261022-01/state-pipeline-functions.json.gz').read_bytes()));assert len(state)==2 and all(v['status']=='emitted'for v in state);getters=json.loads(Path('.build/rt-unicode-batches-20261020-01/credential-regression/functions.json').read_text());getters=[v for v in getters if v['function']in ['__x64_sys_getuid','__x64_sys_geteuid']];assert len(getters)==2
catalog=w/'catalog.json';catalog.write_text(json.dumps(state+getters));state_catalog=w/'state.json';state_catalog.write_text(json.dumps(state));names=[v['function']for v in state+getters];sample=w/'sample.json';sample.write_text(json.dumps([dict(function=name,slot=i,result_bits=64,scalar_differential=False)for i,name in enumerate(names)]))
run('later-build',['clang-18','-O2','-g','-Wall','-Wextra','-Werror','-static',here/'later.c','-o',w/'later'])
run('wrong-result-build',['clang-18','-target','bpf','-mcpu=v3','-g','-O2','-Wall','-Wextra','-Werror','-D__x64_sys_getegid=__x64_sys_umask','-c',here.parent/'live-catalog-batches-20261020/wrong_result.bpf.c','-o',w/'wrong-umask.o'])
empty=w/'empty.fields';empty.write_text('function\tbtf_id\toffset\tsize\n')
wrong=dict(id=1000,function='__x64_sys_umask',module='kernel',status='emitted',object=str(w/'wrong-umask.o'),fields=str(empty))
negative=w/'negative.json';negative.write_text(json.dumps([next(v for v in state if v['function']=='__x64_sys_personality'),wrong]))
commands=[
 dict(op='link',functions=names[:2],require_all=True),dict(op='link',functions=names[:2],catalog=str(state_catalog),require_all=True),
 dict(op='spawn',argv=['/probe'],inherit_views=[1,2],ready=True,stdout='/output/first.csv'),
 dict(op='exec',argv=['/probe','--snapshot','before'],stdout='/output/before.csv'),dict(op='job_status'),
 dict(op='link',functions=['__x64_sys_personality','__x64_sys_umask'],catalog=str(negative),require_all=True,expect_errno=-125),
 dict(op='status',lifetimes=True,counts=True),dict(op='exec',argv=['/probe','--snapshot','refused'],stdout='/output/refused.csv'),dict(op='job_status'),
 dict(op='retire',functions=['__x64_sys_personality'],candidates={'__x64_sys_personality':4}),dict(op='status',lifetimes=True,lifetime_wait_ms=5000),
 dict(op='exec',argv=['/probe','--snapshot','retired'],stdout='/output/retired.csv'),dict(op='job_status'),
 dict(op='link',functions=names[:2],catalog=str(state_catalog),require_all=True),dict(op='exec',argv=['/later'],native_stdout='later.csv',stdout='/output/later.csv'),
 dict(op='exec',argv=['/probe','--snapshot','replaced'],stdout='/output/replaced.csv'),dict(op='job_status'),
 dict(op='link',functions=names[2:],require_all=True),dict(op='exec',argv=['/probe','--snapshot','after'],stdout='/output/after.csv'),dict(op='job_status'),
 dict(op='exec',argv=['/probe','--release'],native_stdout='release.csv',stdout='/output/release.csv'),dict(op='join'),
 dict(op='unlink',functions=names,require_all=True),dict(op='rollback'),
 dict(op='exec',argv=['/later'],native_stdout='later.csv',stdout='/output/later-restored.csv'),dict(op='exec',argv=['/probe','--getters'],native_stdout='release.csv',stdout='/output/restored-getters.csv'),
 dict(op='commit'),dict(op='unlink',functions=names,require_all=True),dict(op='commit'),dict(op='retire',functions=names),dict(op='status',lifetimes=True,lifetime_wait_ms=5000)]
path=w/'commands.jsonl';path.write_text(''.join(json.dumps(v)+'\n'for v in commands));base=json.loads(gzip.decompress(Path('results/rt-pipe-pinned-pages-views-20261021-01/receipt-observed/plan.json.gz').read_bytes()));files={name:base['files'][name]for name in ['manager.o','task-manager.o','observer.o']};files.update({'controller':str(w/'controller'),'probe':str(w/'probe'),'later':str(w/'later'),'sample.json':str(sample)})
plan=dict(image=str(Path('.build/rt-credential-batches-20261020-01/framework-image-final/arch/x86/boot/bzImage').resolve()),controller='controller',manager='manager.o',task_manager='task-manager.o',files=files,sessions=[dict(scope='task',catalog=str(catalog),commands=str(path),environment='RT_LINK_COUNT_PLAN=/sample.json RT_LINK_COUNT_OBJECT=/observer.o')],native='/probe > /output/probe.csv & worker=$!\nwhile [ ! -e /output/ready-state ]; do kill -0 "$worker" || exit 1; /bin/busybox sleep 0.01; done\n/probe --snapshot before > /output/before.csv && /probe --snapshot after > /output/after.csv && /later > /output/later.csv && /probe --release > /output/release.csv || exit 1\nwait "$worker" || exit 1',compare=[dict(native='probe.csv',compiled='first.csv')]+[dict(native='later.csv',compiled=phase+'.csv')for phase in ['later','later-restored']]+[dict(native='release.csv',compiled=phase+'.csv')for phase in ['release','restored-getters']]+[dict(native=f'group-{slot}.csv',compiled=f'group-{slot}.csv')for slot in range(2)])
path=w/'plan.json';path.write_text(json.dumps(plan,indent=2));run('shared',['python3','tools/rt.py','run','--plan',path,'--work',w/'guests','--out',r/'shared','--guest-jobs','1'])
