#!/usr/bin/env python3
"""Price the retained full-C memory policy in an actual keep/rollback loop."""
from pathlib import Path
import argparse,csv,datetime,gzip,hashlib,json,shlex,subprocess,sys,tarfile,time,zipfile
ROOT=Path(__file__).resolve().parents[3];HERE=Path(__file__).resolve().parent
BUILD=ROOT/'.build/wk-crypto-agent-current';STATE=ROOT/'.build/wk-whole-kernel/crypto-agent-current.json'
IMAGE=ROOT/'results/rt-task-sleeping-20261017-01/execution-image/bzImage'
FOUNDATION=ROOT/'results/ev-eval-20261017-39/executed-tools.tar.gz'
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
   if p.suffix in ['.py','.c','.cpp']:z.write(p,'readers/'+p.name)
def prepare(resume=False):
 if resume:
  state=json.loads(STATE.read_text());raw=Path(state['raw']);assert not(raw/'kvm').exists()
  old=raw/'controller-build.json.gz'
  if old.exists()and not(raw/'initial-controller-build.json.gz').exists():old.rename(raw/'initial-controller-build.json.gz')
 else:
  assert not STATE.exists()and not BUILD.exists(),'preserve existing attempt'
  raw=ROOT/'results'/('wk-crypto-agent-'+datetime.datetime.now(datetime.timezone.utc).strftime('%Y%m%dT%H%M%SZ'));raw.mkdir();BUILD.mkdir()
  state=dict(raw=str(raw),build=str(BUILD),image=str(IMAGE),revision=subprocess.check_output(['git','rev-parse','HEAD'],text=True).strip(),phase='host preparation; no execution claim');STATE.write_text(json.dumps(state))
 (HERE/'analysis.md').write_text(f'''# Protected-state memory policy: agent-loop preparation

Raw:`{raw.relative_to(ROOT)}/`. Target:already-linked hook-free `mm/vma.c:is_mergeable_anon_vma`. Reuse EV39's original and complete-C revised source bodies;image/field relocations are ordinary checked tools. The proposal defers small exclusive anonymous merges under its existing guards;no new policy variant,unchecked hint,verifier change or native permission bypass. Earlier [crypto measurements](../../../../experiments/eval/crypto-continuation/analysis.md) motivate a new decision experiment;their timings are not reused. Canonical images/BTF/IR stay in place. Zero KVM result or gain is claimed at preparation.

Fixed protocol:separate counted preflight first;unlocked-buffer jobs must positively enter both actual compiled bodies before pricing. Default-locked jobs are a negative stratum and need not enter the predicate. Each job uses real unmodified libsodium secretbox/open on a64-byte payload with persistent protected key/nonce/counter,512 warm+4096 measured pairs. It validates exact state,plaintext,authentication refusal,COW,three protection faults and freed mappings. Explicitly unlocked mode is compared only with explicitly unlocked native mode;it makes no security-equivalence claim to locked memory.

For each stratum:native/original/native/proposal/native,12 jobs/phase;separate reversed order and native-only guest.100 future jobs execute the actual decision. Require9/12 paired5%wins against both faster neighboring native jobs and unchanged compiled jobs,median5%gain,and the fixed100-job saving repays measured guest qualification. Counted guests use2+2 jobs and cannot keep. No horizon or profile search after rejection. Capture full child application walls,internal crypto-pair spans,mprotect-pair windows,qualification,round and switch/restore API walls separately,all CLOCK_MONOTONIC_RAW/CPU0/actual TSC. API walls are not isolated patch pauses;the pair/syscall is not binding-only cost. Global native-entry activation is used;arbitrary inner per-process publication remains unavailable. No scheduler policy/hook or sched_ext equivalent applies.\n''')
 with zipfile.ZipFile(ROOT/'results/wk-accounting-agent-20261018T013832Z/replay-inputs.zip')as z:
  for n in z.namelist():
   if n.startswith(('source/','sdk/'))or n in ['image-link','field-relocate','entry-abi','entry-points','manager.o','observer.o']:
    p=BUILD/n;p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(z.read(n))
    if n in ['image-link','field-relocate','entry-abi','entry-points']:p.chmod(0o755)
 with tarfile.open(FOUNDATION)as t:
  for m in t:
   if not m.isfile():continue
   if m.name.startswith('include/')or m.name in ['inputs/libsodium.so.23','inputs/libc.so.6','inputs/ld-linux-x86-64.so.2']or m.name.startswith(('bodies/original/','bodies/revised/')):
    p=BUILD/m.name;p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(t.extractfile(m).read())
 for name in ['controller.cpp','client.c']:(BUILD/name).write_bytes((HERE/name).read_bytes())
 sdk=BUILD/'sdk';source=BUILD/'source/experiments/rt-live';includes=['-I'+str(sdk/'kernel-source'/d)for d in ['include/uapi','tools/include','tools/lib']]
 libs=shlex.split(subprocess.check_output(['llvm-config-18','--link-static','--ldflags','--system-libs','--libs','support'],text=True))
 args=['clang++-18','-static','-O2','-std=c++17','-DRT_ENTRY_CAPACITY=16','-DRT_INDEPENDENT_OBJECTS',*includes,'-I/usr/lib/llvm-18/include','-I'+str(source),BUILD/'controller.cpp',sdk/'tools/field_authority.o',sdk/'tools/field_authority_load.o',sdk/'libbpf/libbpf.a',*libs,'-lelf','-lz','-lzstd']
 command(raw,'controller-build',args+['-o',BUILD/'controller']);command(raw,'counted-controller-build',args+['-DWK_APPLICATION_COUNTS','-o',BUILD/'controller-counted'])
 command(raw,'client-build',['clang-18','-O2','-Wall','-Wextra','-I'+str(BUILD/'include'),BUILD/'client.c',BUILD/'inputs/libsodium.so.23','-Wl,-rpath,/','-o',BUILD/'crypto-client'])
 old_image=ROOT/'results/rt-context8459-20261016-01/execution-image/vmlinux';(BUILD/'members').write_text('is_mergeable_anon_vma\n')
 for v,name in [(0,'original'),(1,'revised')]:
  base=BUILD/'bodies'/name
  command(raw,f'image-link-{v}',[BUILD/'image-link',base/'component-final.bc',old_image,IMAGE.with_name('vmlinux'),BUILD/f'v{v}-linked.bc'])
  command(raw,f'fields-{v}',[BUILD/'field-relocate',old_image,IMAGE.with_name('vmlinux'),base/'fields.tsv',BUILD/f'fields-v{v}.tsv',BUILD/f'field-types-v{v}.csv'])
  command(raw,f'opt-{v}',['opt-18','-passes=default<O2>',BUILD/f'v{v}-linked.bc','-o',BUILD/f'v{v}.bc'])
  command(raw,f'emit-{v}',['llc-18','-mtriple=bpf','-mcpu=v4','-O2','-filetype=obj',BUILD/f'v{v}.bc','-o',BUILD/f'v{v}.o'])
  command(raw,f'entry-abi-{v}',[BUILD/'entry-abi',BUILD/f'v{v}.bc',IMAGE.with_name('vmlinux'),BUILD/'members',BUILD/f'abi-v{v}.json'])

 q,_=command(raw,'entry-site',[BUILD/'entry-points',IMAGE.with_name('vmlinux'),BUILD/'abi-v0.json',BUILD/'v0.o']);site=json.loads(q.stdout);assert len(site['entries'])==1 and site['entries'][0]['status']=='prepared',site;(BUILD/'site.json').write_bytes(q.stdout)
 (BUILD/'sample-plan.json').write_text(json.dumps([dict(function='is_mergeable_anon_vma',slot=0,result_bits=0,scalar_differential=False)]))
 table('inputs',[dict(role=role,path=str(p.relative_to(ROOT)),sha256=hashlib.sha256(p.read_bytes()).hexdigest(),bytes=p.stat().st_size)for role,p in [('kernel',IMAGE),('original',BUILD/'bodies/original/component-final.bc'),('proposal',BUILD/'bodies/revised/component-final.bc'),('controller',BUILD/'controller'),('client',BUILD/'crypto-client')]])
 table('preparation',[dict(function='is_mergeable_anon_vma',already_linked=1,source_bodies_recompiled=0,derived_emissions=2,entry_site='prepared',KVM_runs=0,canonical_copies=0)])
 pack(raw/'compiler-versions.gz',subprocess.check_output(['clang-18','--version'])+subprocess.check_output(['llc-18','--version']));archive(raw)
 state['phase']='prepared; counted preflight required';STATE.write_text(json.dumps(state));print(json.dumps(state),flush=True)
def run(target,arm):
 state=json.loads(STATE.read_text());raw=Path(state['raw']);label=target+'-'+arm;assert not(raw/'kvm'/label).exists(),'retain actual attempts'
 if arm in ['forward','reverse']:
  b=raw/'kvm'/(target+'-counted');assert int(gzip.decompress((b/'controller.rc.gz').read_bytes()))==0
  rows=list(csv.DictReader(gzip.decompress((b/'application-counts.csv.gz').read_bytes()).decode().splitlines()))
  for v in [1,2]:
   active=[r for r in rows if int(r['active_version'])==v];assert len(active)==2
   if target=='unlocked':assert all(int(r['original_calls'if v==1 else'proposed_calls'])>0 for r in active)
 sys.path.insert(0,str(BUILD/'source/experiments/rt-live'));from component_run import guest
 files={n:BUILD/n for n in ['manager.o','observer.o','v0.o','v1.o','fields-v0.tsv','fields-v1.tsv','site.json','sample-plan.json','crypto-client']};files['controller']=BUILD/('controller-counted'if arm=='counted'else'controller')
 files.update({n:BUILD/'inputs'/n for n in ['libsodium.so.23','libc.so.6','ld-linux-x86-64.so.2']})
 launch=f'/bin/busybox --install -s /bin\nmkdir -p /tmp\n/controller {target} '+('native'if arm=='native'else'counted'if arm=='counted'else'active')+' '+('reverse'if arm=='reverse'else'forward')+' > /output/controller.log 2>&1\necho $? > /output/controller.rc\n'
 pack(raw/(label+'-launch.sh.gz'),launch.encode());start=time.monotonic_ns();guest(BUILD/'guests'/label,raw/'kvm',IMAGE,files,launch,label,retire_staging=True,timeout_seconds=600)
 p=raw/'kvm'/label/'controller.rc.gz';rc=int(gzip.decompress(p.read_bytes()))if p.exists()else None;pack(raw/(label+'-attempt.json.gz'),dict(target=target,arm=arm,controller_rc=rc,host_guest_wall_ns=time.monotonic_ns()-start));print(label,'rc',rc,flush=True)
 if rc!=0:raise SystemExit(1)
if __name__=='__main__':
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('--prepare',action='store_true');p.add_argument('--resume-host',action='store_true');p.add_argument('--target',choices=['unlocked','locked']);p.add_argument('--arm',choices=['native','counted','forward','reverse']);a=p.parse_args()
 if a.prepare or a.resume_host:prepare(a.resume_host)
 elif a.target and a.arm:run(a.target,a.arm)
 else:p.error('choose --prepare or target/arm')
