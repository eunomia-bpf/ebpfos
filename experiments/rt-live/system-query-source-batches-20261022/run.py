#!/usr/bin/env python3
"""Publish finite system-query offers and GID getters beside inherited task views."""
import argparse,gzip,json,subprocess,sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[3]))
from runtime.link.transactions import check_replies
p=argparse.ArgumentParser();p.add_argument('--work',type=Path,required=True);p.add_argument('--out',type=Path,required=True);p.add_argument('--tag',default='final');a=p.parse_args();w=a.work.resolve();r=a.out.resolve();w.mkdir(parents=True,exist_ok=True);r.mkdir(parents=True,exist_ok=True);here=Path(__file__).resolve().parent

def run(label,argv):
 argv=list(map(str,argv));q=subprocess.run(argv,capture_output=True,text=True);(r/(label+'-command.json.gz')).write_bytes(gzip.compress(json.dumps(dict(argv=argv,rc=q.returncode,stdout=q.stdout,stderr=q.stderr)).encode()));print(label,q.returncode,q.stdout[-500:],q.stderr[-1800:],flush=True);q.check_returncode()

controller=Path('/var/tmp/rt-task-state-replacement-batches-20261022-01/controller');assert controller.is_file()
run('probe-build',['clang-18','-O2','-g','-Wall','-Wextra','-Werror','-Wno-misleading-indentation','-static','-pthread','-I','kernel/tools/lib','-I','kernel/tools/include','-I','.build/rt-credential-framework-image-20261020-01/source/tools/include/uapi',here.parent/'forked-cpu-output-views-20261022/probe.c','.build/kernel-x86_64/tools/bpf/resolve_btfids/libbpf/libbpf.a','-lelf','-lz','-lzstd','-lm','-o',w/'probe'])
fresh=json.loads(gzip.decompress((r/'memory-pipeline-functions.json.gz').read_bytes()));assert len(fresh)==19;by_name={v['function']:v for v in fresh}
bundle=['__x64_sys_umask','__x64_sys_personality','__x64_sys_getresuid','__x64_sys_getresgid','__x64_sys_getgroups','__x64_sys_getcpu'];getters=['__x64_sys_getgid','__x64_sys_getegid'];queries=['__x64_sys_getrlimit','__x64_sys_sysinfo','__x64_sys_newuname','get_avenrun','si_meminfo','ktime_get_with_offset','ns_to_timespec64','si_mem_available','first_online_pgdat','next_zone','next_online_pgdat'];assert all(by_name[n]['status']=='emitted'for n in bundle+getters);active=bundle+getters
prepared=[by_name[n]for n in active];catalog=w/'catalog.json';catalog.write_text(json.dumps(prepared));bundle_catalog=w/'bundle.json';bundle_catalog.write_text(json.dumps([by_name[n]for n in bundle]))
global_files={};global_rows=[]
for i,n in enumerate(queries):
 row=dict(by_name[n])
 if row['status']=='emitted':
  for key,suffix in [('object','.o'),('fields','.fields')]:
   filename='query-'+str(i)+suffix;global_files[filename]=row[key];row[key]='/'+filename
 global_rows.append(row)
query_catalog=w/'queries.json';query_catalog.write_text(json.dumps(global_rows));global_files['queries.json']=str(query_catalog)
query_sample=w/'query-samples.json';query_sample.write_text(json.dumps([dict(function=n,slot=i,result_bits=64,scalar_differential=False)for i,n in enumerate(queries)]));global_files['query-samples.json']=str(query_sample)
helpers=[n for n in ['si_meminfo','si_mem_available']if by_name[n]['status']=='emitted'];assert helpers
query_commands=[dict(op='link',functions=queries,require_all=False),dict(op='exec',argv=['/console'],stdout='/output/global-first.csv'),dict(op='unlink',functions=helpers,require_all=True),dict(op='rollback'),dict(op='exec',argv=['/console'],stdout='/output/global-restored.csv'),dict(op='unlink',functions=helpers,require_all=True),dict(op='status')]
query_path=w/'query-commands.jsonl';query_path.write_text(''.join(json.dumps(v)+'\n'for v in query_commands));(r/(a.tag+'-query-commands.jsonl.gz')).write_bytes(gzip.compress(query_path.read_bytes()));global_files['query-commands.jsonl']=str(query_path)
sample=w/'sample.json';sample.write_text(json.dumps([dict(function=n,slot=i,result_bits=64,scalar_differential=False)for i,n in enumerate(active)]))
run('console-build',['clang-18','-O2','-g','-Wall','-Wextra','-Werror','-static',here/'console.c','-o',w/'console'])
commands=[dict(op='link',functions=bundle,require_all=True),dict(op='link',functions=bundle,catalog=str(bundle_catalog),require_all=True),
 dict(op='spawn',argv=['/probe'],inherit_views=[1,2],ready=True,stdout='/output/first.csv'),
 dict(op='exec',argv=['/probe','--snapshot','before'],stdout='/output/before.csv'),dict(op='job_status'),
 dict(op='exec',argv=['/bin/busybox','sh','-c','/bin/busybox mkdir -p /output/query-publication && RT_LINK_COUNT_PLAN=/query-samples.json RT_LINK_COUNT_OBJECT=/observer.o /controller /queries.json /manager.o commands /query-commands.jsonl /output/query-publication'],stdout='/output/query-replies.jsonl'),dict(op='exec',argv=['/console'],native_stdout='console.csv',stdout='/output/replaced.csv'),
 dict(op='exec',argv=['/probe','--snapshot','replaced'],stdout='/output/replaced-progress.csv'),dict(op='job_status'),
 dict(op='link',functions=getters,require_all=True),dict(op='exec',argv=['/console'],native_stdout='console.csv',stdout='/output/getters.csv'),
 dict(op='exec',argv=['/probe','--snapshot','after'],stdout='/output/after.csv'),dict(op='job_status'),
 dict(op='exec',argv=['/probe','--release'],native_stdout='release.csv',stdout='/output/release.csv'),dict(op='join'),
 dict(op='unlink',functions=active,require_all=True),dict(op='rollback'),
 dict(op='exec',argv=['/console'],native_stdout='console.csv',stdout='/output/restored.csv'),
 dict(op='commit'),dict(op='unlink',functions=active,require_all=True),dict(op='commit'),dict(op='retire',functions=active),dict(op='status',lifetimes=True,lifetime_wait_ms=5000)]
path=w/'commands.jsonl';path.write_text(''.join(json.dumps(v)+'\n'for v in commands));base=json.loads(gzip.decompress(Path('results/rt-pipe-pinned-pages-views-20261021-01/receipt-observed/plan.json.gz').read_bytes()));files={name:base['files'][name]for name in ['manager.o','task-manager.o','observer.o']};files.update(global_files);files.update({'controller':str(controller),'probe':str(w/'probe'),'console':str(w/'console'),'sample.json':str(sample)})
plan=dict(image=str(w/'final-image/arch/x86/boot/bzImage'),controller='controller',manager='manager.o',task_manager='task-manager.o',files=files,sessions=[dict(scope='task',catalog=str(catalog),commands=str(path),environment='RT_LINK_COUNT_PLAN=/sample.json RT_LINK_COUNT_OBJECT=/observer.o')],native='/probe > /output/probe.csv & worker=$!\nwhile [ ! -e /output/ready-state ]; do kill -0 "$worker" || exit 1; /bin/busybox sleep 0.01; done\n/probe --snapshot before > /output/before.csv && /probe --snapshot after > /output/after.csv && /console > /output/console.csv && /probe --release > /output/release.csv || exit 1\nwait "$worker" || exit 1',compare=[dict(native='probe.csv',compiled='first.csv')]+[dict(native='console.csv',compiled='global-'+phase+'.csv')for phase in ['first','restored']]+[dict(native='console.csv',compiled=phase+'.csv')for phase in ['replaced','getters','restored']]+[dict(native='release.csv',compiled=phase+'.csv')for phase in ['release']]+[dict(native=f'group-{slot}.csv',compiled=f'group-{slot}.csv')for slot in range(2)])
path=w/'plan.json';path.write_text(json.dumps(plan,indent=2));run(a.tag,['python3','tools/rt.py','run','--plan',path,'--work',w/(a.tag+'-guests'),'--out',r/a.tag,'--guest-jobs','1'])

replies=[json.loads(v)for v in gzip.decompress((r/a.tag/'compiled/query-replies.jsonl.gz').read_bytes()).decode().splitlines()]
try:
 check_replies(query_commands,replies,require_bindings=True)
 assert all(v['errno']==0 for v in replies)
 verdict=dict(passed=True,commands=len(replies))
except Exception as error:
 verdict=dict(passed=False,error=repr(error),commands=len(replies));(r/(a.tag+'-nested-check.json.gz')).write_bytes(gzip.compress(json.dumps(verdict).encode()));raise
(r/(a.tag+'-nested-check.json.gz')).write_bytes(gzip.compress(json.dumps(verdict).encode()))
