#!/usr/bin/env python3
"""Profile native alignment retries, compose a scalar proposal, measure task views."""
from pathlib import Path
import argparse,csv,datetime,gzip,io,json,shlex,shutil,subprocess,sys,tarfile,time,zipfile
ROOT=Path(__file__).resolve().parents[4];HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(ROOT/'experiments/rt-live'))
from component_run import guest
SDK=ROOT/'.build/rt-scheduler-frontier-20261015-07'
IMAGE=ROOT/'results/rt-task-views-20261017-01/execution-image/bzImage'
BASE=ROOT/'results/rt-catalog8459-20261016-01/artifacts/__x64_sys_mmap/component-final.bc'
def packed(p,b):p.write_bytes(gzip.compress(b))
def command(raw,label,argv):
 argv=list(map(str,argv));start=time.monotonic_ns();p=subprocess.run(argv,capture_output=True,text=True);end=time.monotonic_ns();packed(raw/(label+'.json.gz'),json.dumps(dict(argv=argv,rc=p.returncode,stdout=p.stdout,stderr=p.stderr,wall_ns=end-start)).encode());p.check_returncode()
def source_archive(w,r):
 with tarfile.open(r/'controller-source.tar.gz','w:gz')as t:
  for p in sorted((w/'source').rglob('*')):
   if p.is_file():t.add(p,arcname=str(p.relative_to(w)))
def prepare():
 name='wk-task-agent-'+datetime.datetime.now(datetime.timezone.utc).strftime('%Y%m%dT%H%M%SZ');w=ROOT/'.build/wk-whole-kernel'/name;r=ROOT/'results'/name;w.mkdir();r.mkdir();state=ROOT/'.build/wk-whole-kernel/task-agent-current.json';state.write_text(json.dumps(dict(build=str(w),raw=str(r))))
 packed(r/'plan.json.gz',json.dumps(dict(question='Can a checked mmap hint proposal remove retries for an unchanged client through per-task native entries, and does a stronger native client still need it?',phase='native profiling precedes proposal compilation',clock='CLOCK_MONOTONIC',boots=3,copies=3,training_windows=5,training_units=2048,evaluation_units=262144,clients=['unaligned-hint-with-retry','prealigned-native'],objectives=['5 percent faster and fewer mmap calls versus unchanged legacy client','same strict objective versus prealigned native client'],cpus=4,memory_mib=2048,new_whole_image_credit=0,base_ir=str(BASE),canonical_copies=0)).encode())
 z=zipfile.ZipFile(ROOT/'results/rt-placement-20261017-01/replay-inputs.zip')
 for name in z.namelist():
  if name.startswith(('experiments/rt-live/','tools/componentizer/idioms/'))and Path(name).suffix in ['.cpp','.h','.c']:
   p=w/'source'/name;p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(z.read(name))
 header=w/'source/experiments/eval/agent-evolution/agent_payback.h';header.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(ROOT/'experiments/eval/agent-evolution/agent_payback.h',header);src=w/'source'/HERE.relative_to(ROOT)/'controller.cpp';src.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(HERE/'controller.cpp',src);shutil.copyfile(ROOT/'experiments/eval/native_mmap_call.h',w/'source/experiments/eval/native_mmap_call.h');(w/'policy.c').write_bytes(z.read('experiments/rt-live/placement/policies.c'));(w/'task-manager.o').write_bytes(z.read('.build/rt-whole-scheduler-20261016-01/compat/validated/task-manager.o'));(w/'fields.tsv').write_bytes(BASE.with_name('fields.tsv').read_bytes())
 command(r,'native-policy-build',['clang-18','-O2','-c',w/'policy.c','-o',w/'policy-native.o'])
 inc=['-I'+str(SDK/'kernel-source'/s)for s in ['include/uapi','tools/include','tools/lib']];libs=shlex.split(subprocess.check_output(['llvm-config-18','--link-static','--ldflags','--system-libs','--libs','support'],text=True))
 command(r,'controller-build',['clang++-18','-static','-O2','-std=c++17','-DRT_ENTRY_CAPACITY=1','-DRT_INDEPENDENT_OBJECTS',*inc,'-I/usr/lib/llvm-18/include',src,w/'policy-native.o',SDK/'tools/field_authority.o',SDK/'tools/field_authority_load.o',SDK/'libbpf/libbpf.a',*libs,'-lelf','-lz','-lzstd','-o',w/'controller'])
 with tarfile.open(r/'prepared-profile.tar.gz','w:gz')as t:
  for name in ['controller','policy.c','policy-native.o','task-manager.o','fields.tsv']:t.add(w/name,arcname=name)
 source_archive(w,r);print(state,flush=True)
def compose(w,r):
 data=list(csv.DictReader(io.StringIO(gzip.decompress((r/'native-profile-fixed/samples.csv.gz').read_bytes()).decode())));legacy=[x for x in data if x['client']=='L'and x['actor']=='0'];strong=[x for x in data if x['client']=='N'and x['actor']=='0'];assert len(legacy)==len(strong)==5
 assert all(int(x['retries'])==int(x['units'])and int(x['mmap_calls'])==2*int(x['units'])and x['errors']=='0'for x in legacy)
 assert all(x['retries']=='0'and x['mmap_calls']==x['units']and x['errors']=='0'for x in strong)
 packed(r/'proposal.json.gz',json.dumps(dict(basis='actual native-profile counters: every legacy allocation retries; prealigned native client never retries',proposal='compose the existing pure size-aligned hint policy at the original mmap native boundary',base_ir=str(BASE),source_modified=False,policy_source='policy.c:segregated',automated_policy_search=False,general_shared_state_proof=False)).encode())
 flags=shlex.split(subprocess.check_output(['llvm-config-18','--cxxflags','--ldflags','--system-libs','--libs','core','irreader','bitwriter','transformutils'],text=True));source=ROOT/'tools/componentizer/component_link/call_argument_policy.cpp';frozen=w/'source/tools/componentizer/component_link/call_argument_policy.cpp';frozen.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(source,frozen)
 command(r,'composer-build',['clang++-18','-O1',*flags,'-std=c++17',frozen,'-o',w/'composer'])
 command(r,'policy-bpf-build',['clang-18','-target','bpf','-O0','-Xclang','-disable-O0-optnone','-emit-llvm','-c',w/'policy.c','-o',w/'policy-stack.bc'])
 command(r,'policy-ssa',['opt-18','-passes=mem2reg',w/'policy-stack.bc','-o',w/'policy.bc'])
 command(r,'proposal-compose',[w/'composer',BASE,w/'policy.bc','__x64_sys_mmap','__ebpfos_native_packet_ksys_mmap_pgoff','0',w/'proposal.bc',w/'obligations.json','segregated'])
 for version,source in [(0,BASE),(1,w/'proposal.bc')]:command(r,f'emit-{version}',['llc-18','-mtriple=bpf','-mcpu=v4','-O2','-filetype=obj',source,'-o',w/f'v{version}.o'])
 packed(r/'obligations.json.gz',(w/'obligations.json').read_bytes())
 with tarfile.open(r/'prepared-inputs.tar.gz','w:gz')as t:
  for name in ['controller','policy.c','policy-native.o','task-manager.o','fields.tsv','v0.o','v1.o','policy.bc','proposal.bc','obligations.json','composer']:t.add(w/name,arcname=name)
 source_archive(w,r)
def main():
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('--prepare',action='store_true');p.add_argument('--compose',action='store_true');p.add_argument('--state',type=Path);p.add_argument('--label');p.add_argument('--native',action='store_true');p.add_argument('--reverse',action='store_true');a=p.parse_args()
 if a.prepare:prepare();return
 if not a.state:p.error('--state required')
 s=json.loads(a.state.read_text());w=Path(s['build']);r=Path(s['raw'])
 if a.compose:compose(w,r);return
 if not a.label:p.error('--label required')
 names=['controller']if a.native else['controller','task-manager.o','fields.tsv','v0.o','v1.o'];files={n:w/n for n in names};mode='native'if a.native else'reverse'if a.reverse else'forward'
 guest(w/'guest',r,IMAGE,files,f'/controller {mode} > /output/controller.log 2>&1\necho $? > /output/controller.rc\n',a.label,memory_mib=2048,timeout_seconds=300)
 rc=int(gzip.decompress((r/a.label/'controller.rc.gz').read_bytes()));print('controller rc',rc,flush=True)
 if(r/a.label/'summary.json.gz').exists():print(gzip.decompress((r/a.label/'summary.json.gz').read_bytes()).decode(),flush=True)
 if rc:raise SystemExit(rc)
if __name__=='__main__':main()
