#!/usr/bin/env python3
"""Matched actual dup3 syscalls through native,direct and task-view routes."""
from pathlib import Path
import argparse,csv,datetime,gzip,hashlib,json,shlex,subprocess,sys,time,zipfile
ROOT=Path(__file__).resolve().parents[3];HERE=Path(__file__).resolve().parent
BUILD=ROOT/'.build/wk-dup3-cost-current';STATE=ROOT/'.build/wk-whole-kernel/dup3-cost-current.json'
IMAGE=ROOT/'results/rt-task-sleeping-20261017-01/execution-image/bzImage'
FOUNDATION=ROOT/'results/rt-file-effects-20261018-01/inputs.zip'
def pack(p,b):p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(gzip.compress(b if isinstance(b,bytes)else json.dumps(b).encode(),mtime=0))
def command(raw,label,args):
 args=list(map(str,args));start=time.monotonic_ns();q=subprocess.run(args,capture_output=True);elapsed=time.monotonic_ns()-start
 pack(raw/(label+'.json.gz'),json.dumps(dict(argv=args,rc=q.returncode,wall_ns=elapsed)).encode()+b'\n'+q.stdout+q.stderr)
 if q.returncode:raise RuntimeError(label+': '+q.stderr.decode(errors='replace')[-5000:])
 return q,elapsed
def table(name,rows):
 with(HERE/(name+'.csv')).open('w')as f:w=csv.DictWriter(f,fieldnames=list(rows[0]),lineterminator='\n');w.writeheader();w.writerows(rows)
 assert(HERE/(name+'.csv')).stat().st_size<=1000000

def archive(raw):
 with zipfile.ZipFile(raw/'replay-inputs.zip','w',zipfile.ZIP_DEFLATED,compresslevel=9)as z:
  for p in sorted(BUILD.rglob('*')):
   if p.is_file()and 'guests'not in p.parts and '__pycache__'not in p.parts:
    assert p.name not in ['vmlinux','bzImage'];z.write(p,str(p.relative_to(BUILD)))
  for p in HERE.iterdir():
   if p.suffix in ['.py','.cpp']:z.write(p,'readers/'+p.name)
def prepare(resume=False):
 if resume:
  state=json.loads(STATE.read_text());raw=Path(state['raw']);assert not(raw/'kvm').exists()
  for label in ['controller-build','entry-abi','entry-site']:
   old=raw/(label+'.json.gz')
   if old.exists()and not(raw/('initial-'+label+'.json.gz')).exists():old.rename(raw/('initial-'+label+'.json.gz'))
 else:
  assert not STATE.exists()and not BUILD.exists(),'preserve actual attempt'
  raw=ROOT/'results'/('wk-dup3-cost-'+datetime.datetime.now(datetime.timezone.utc).strftime('%Y%m%dT%H%M%SZ'));raw.mkdir();BUILD.mkdir()
  state=dict(raw=str(raw),build=str(BUILD),image=str(IMAGE),revision=subprocess.check_output(['git','rev-parse','HEAD'],text=True).strip(),phase='host preparation; no execution claim');STATE.write_text(json.dumps(state))
 (HERE/'analysis.md').write_text(f'''# File-entry costs: preparation

Raw:`{raw.relative_to(ROOT)}/`. One already-linked file/pipe entry,`__x64_sys_dup3`,is reused unchanged from RT's checked file-effects source/objects. Native Linux,direct global native-entry linking,and per-process task-view selection execute matched actual syscalls:fixed source descriptors200/201,destination203,regular-file/pipe families,flags0/O_CLOEXEC. Both compiled versions load the byte-identical existing object;there is no specialization or policy candidate. This is experiment4 on a file path,not another scheduler trial,new source compiler epoch or PoC8 acceptance. Canonical IR/BTF/images are not copied;only the already rebased derived IR/object and writer table are reused. Zero new KVM result is claimed during preparation.

Fixed recipe:each route has native/copyA/native/copyB/native phases;31 windows of8192 calls for every family/flag combination,1024 untimed warm calls. Reverse the copy order in a second guest for each compiled route;one separate all-native guest. CPU0,CLOCK_MONOTONIC_RAW,actual TSC before/after,four CPUs/2GiB and identical image/configuration/limits. A separate count-only guest per compiled route runs2 windows/64 calls and must show exactly one selected compiled entry per loop iteration,zero inactive/native hits,before timing. Counter snapshots remain outside the loop timers. These full dup3-syscall-plus-loop spans are not isolated body or binding-only costs;no subtraction will manufacture one.

Regular-file checks validate shared offset/bytes;pipe checks validate shared read data;both retain CLOEXEC checks and EINVAL/EBADF refusals. All current sources/flags are fixed across native/direct/task routes. Activate/restore API walls are reported separately,with direct-route journal work explicit;they do not establish an isolated kernel switch-pause bound. Both compiled roots must fully load with real helper bodies and retire after native restoration. The underlying ksys_dup3 implementation remains a checked native boundary;all-eBPF file/pipe closure is not claimed. No application speedup or zero-overhead claim follows from this cost benchmark.\n''')
 with zipfile.ZipFile(ROOT/'results/wk-crypto-agent-20261018T022619Z/replay-inputs.zip')as z:
  for n in z.namelist():
   if n.startswith('sdk/')or n in ['entry-abi','entry-points','manager.o','observer.o']:
    p=BUILD/('global-observer.o'if n=='observer.o'else n);p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(z.read(n))
    if n in ['entry-abi','entry-points']:p.chmod(0o755)
 with zipfile.ZipFile(FOUNDATION)as z:
  for n in z.namelist():
   if n.startswith('users/source/')and '__pycache__'not in n:
    p=BUILD/n.removeprefix('users/');p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(z.read(n))
  for dest,member in [('component.o','users/v4-f0.o'),('fields.tsv','users/f12.fields'),('derived.bc','users/dup3.bc'),('task-manager.o','users/task-manager.o'),('observer.o','users/observer.o')]:
   (BUILD/dest).write_bytes(z.read(member))
 observer_header=BUILD/'source/experiments/rt-live/ondemand_observe.h'
 pack(raw/'initial-observer-header.h.gz',observer_header.read_bytes())
 with zipfile.ZipFile(ROOT/'results/wk-crypto-agent-20261018T022619Z/replay-inputs.zip')as z:
  observer_header.write_bytes(z.read('source/experiments/rt-live/ondemand_observe.h'))
 (BUILD/'controller.cpp').write_bytes((HERE/'controller.cpp').read_bytes());sdk=BUILD/'sdk';source=BUILD/'source/experiments/rt-live'
 includes=['-I'+str(sdk/'kernel-source'/d)for d in ['include/uapi','tools/include','tools/lib']];libs=shlex.split(subprocess.check_output(['llvm-config-18','--link-static','--ldflags','--system-libs','--libs','support'],text=True))
 command(raw,'controller-build',['clang++-18','-static','-O2','-std=c++17','-DRT_ENTRY_CAPACITY=16','-DRT_TASK_EXPORTS=16','-DRT_INDEPENDENT_OBJECTS',*includes,'-I/usr/lib/llvm-18/include','-I'+str(source),BUILD/'controller.cpp',sdk/'tools/field_authority.o',sdk/'tools/field_authority_load.o',sdk/'libbpf/libbpf.a',*libs,'-lelf','-lz','-lzstd','-o',BUILD/'controller'])
 (BUILD/'members').write_text('__x64_sys_dup3\n');command(raw,'entry-abi',[BUILD/'entry-abi',BUILD/'derived.bc',IMAGE.with_name('vmlinux'),BUILD/'members',BUILD/'abi.json'])
 q,_=command(raw,'entry-site',[BUILD/'entry-points',IMAGE.with_name('vmlinux'),BUILD/'abi.json',BUILD/'component.o']);site=json.loads(q.stdout);assert len(site['entries'])==1 and site['entries'][0]['status']=='prepared',site;(BUILD/'site.json').write_bytes(q.stdout)
 (BUILD/'task-components.json').write_text(json.dumps([[dict(function='__x64_sys_dup3',object='/component.o',fields='/fields.tsv')]for v in range(2)]));(BUILD/'sample-plan.json').write_text(json.dumps([dict(function='__x64_sys_dup3',slot=0,result_bits=0,scalar_differential=False)]))
 table('inputs',[dict(role=role,path=str(p.relative_to(ROOT)),bytes=p.stat().st_size,sha256=hashlib.sha256(p.read_bytes()).hexdigest())for role,p in [('kernel',IMAGE),('unchanged_object',BUILD/'component.o'),('derived_IR',BUILD/'derived.bc'),('authority',BUILD/'fields.tsv'),('controller',BUILD/'controller')]])
 table('preparation',[dict(function='__x64_sys_dup3',already_linked=1,original_compilations=0,emissions=0,canonical_copies=0,new_KVM_runs=0,entry_site='prepared',source_FDs='200/201',target_FD=203)])
 pack(raw/'compiler-versions.gz',subprocess.check_output(['clang-18','--version']));archive(raw);state['phase']='prepared; direct/task counted preflights pending';STATE.write_text(json.dumps(state));print(json.dumps(state),flush=True)
def run(route,arm):
 state=json.loads(STATE.read_text());raw=Path(state['raw']);label=route+'-'+arm;assert not(raw/'kvm'/label).exists(),'retain actual attempts'
 if route!='native'and arm!='counted':
  b=raw/'kvm'/(route+'-counted');assert int(gzip.decompress((b/'controller.rc.gz').read_bytes()))==0
  rr=list(csv.DictReader(gzip.decompress((b/'window-counts.csv.gz').read_bytes()).decode().splitlines()))
  for r in rr:
   v=int(r['version']);assert int(r['original_calls'])==(int(r['units'])if v==1 else 0)and int(r['copy_calls'])==(int(r['units'])if v==2 else 0)
 sys.path.insert(0,str(BUILD/'source/experiments/rt-live'));from component_run import guest
 files={n:BUILD/n for n in ['controller','manager.o','task-manager.o','observer.o','global-observer.o','component.o','fields.tsv','site.json','task-components.json','sample-plan.json']}
 launch=f'/bin/busybox --install -s /bin\nmkdir -p /tmp\n/controller {route} {arm} > /output/controller.log 2>&1\necho $? > /output/controller.rc\n';pack(raw/(label+'-launch.sh.gz'),launch.encode());start=time.monotonic_ns();guest(BUILD/'guests'/label,raw/'kvm',IMAGE,files,launch,label,retire_staging=True,timeout_seconds=600)
 p=raw/'kvm'/label/'controller.rc.gz';rc=int(gzip.decompress(p.read_bytes()))if p.exists()else None;pack(raw/(label+'-attempt.json.gz'),dict(route=route,arm=arm,controller_rc=rc,host_guest_wall_ns=time.monotonic_ns()-start));print(label,'rc',rc,flush=True)
 if rc!=0:raise SystemExit(1)
if __name__=='__main__':
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('--prepare',action='store_true');p.add_argument('--resume-host',action='store_true');p.add_argument('--route',choices=['native','direct','task']);p.add_argument('--arm',choices=['native','counted','forward','reverse']);a=p.parse_args()
 if a.prepare or a.resume_host:prepare(a.resume_host)
 elif a.route and a.arm:run(a.route,a.arm)
 else:p.error('choose preparation or route/arm')
