"""Prepare one retained syscall-body specialization for shared task measurement."""
from pathlib import Path
from datetime import datetime, timezone
import csv, gzip, hashlib, json, shlex, subprocess, sys, time, zipfile
ROOT=Path(__file__).resolve().parents[3]; HERE=Path(__file__).resolve().parent
STATE=ROOT/'.build/wk-whole-kernel/framework-task-file-current.json'
assert not STATE.exists(), 'preserve the actual first attempt'
begin=time.clock_gettime_ns(time.CLOCK_MONOTONIC_RAW)
stamp=datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%SZ')
raw=ROOT/'results'/('wk-framework-task-file-'+stamp); raw.mkdir()
build=ROOT/'.build/wk-whole-kernel'/raw.name; build.mkdir()
revision=subprocess.check_output(['git','rev-parse','HEAD'],cwd=ROOT,text=True).strip()
state=dict(raw=str(raw),build=str(build),revision=revision,preparation_begin_ns=begin,phase='preparation; no KVM verdict')
STATE.write_text(json.dumps(state))
(HERE/'analysis.md').write_text('# Shared task-selected file specialization\n\nRaw: `'+str(raw.relative_to(ROOT))+'/`. Preparation only; no execution or benefit claim. Already-linked `__x64_sys_dup3` is an actual syscall-table export supported by the existing task backend. One ordinary LLVM guard specializes its existing flags load at zero; the complete unequal continuation remains. Native ksys_dup3 still owns descriptor state, locking and lifetime. No scheduler change, placeholder, verifier extension, budget change or all-eBPF closure claim.\n\nBefore execution: four shared measurement arms, separate native-before/after, counted preflight before pricing, four reversed-order rounds, four samples/one warmup per phase, co-running unselected native peer. Workloads: unmodified BusyBox tar through a pipe with sixteen checked 4096-byte files; an 8192-call steady dup3 window is reported separately. Six flags/error controls precede each job. The parent uses two dup3 calls to prepare tar descriptors; children use ordinary dup2, so timing is complete pipe/fork/exec/wait application work, not an inner dup3 price. All original/proposed/native jobs use identical argv and CLOCK_MONOTONIC_RAW. The fixed100-job horizon must repay current preparation plus charged retained runtime construction and guest qualification; otherwise all future jobs run native. No horizon retry follows rejection. sched_ext has no equivalent hook on this file path. Whole-image coverage remains separate.\n')
intake=[]
def restore(archive,member,name):
 with zipfile.ZipFile(archive) as z:data=z.read(member)
 p=build/name;p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(data)
 if name in ['function-link','function-measure','specialize']:p.chmod(0o755)
 intake.append(dict(archive=str(archive.relative_to(ROOT)),member=member,destination=name,bytes=len(data),sha256=hashlib.sha256(data).hexdigest()))
def pack(name,value):
 (raw/(name+'.json.gz')).write_bytes(gzip.compress(json.dumps(value).encode(),mtime=0))
def command(name,args):
 args=list(map(str,args));started=time.clock_gettime_ns(time.CLOCK_MONOTONIC_RAW)
 r=subprocess.run(args,cwd=ROOT,capture_output=True);elapsed=time.clock_gettime_ns(time.CLOCK_MONOTONIC_RAW)-started
 (raw/(name+'.log.gz')).write_bytes(gzip.compress(json.dumps(dict(argv=args,rc=r.returncode,elapsed_ns=elapsed,clock='CLOCK_MONOTONIC_RAW')).encode()+b'\n'+r.stdout+r.stderr,mtime=0))
 r.check_returncode()
old=ROOT/'results/wk-dup3-direct-cost-20261018T033645Z/replay-inputs.zip'
for name,member in [('v0.o','component.o'),('original.bc','derived.bc'),('fields.tsv','fields.tsv')]:restore(old,member,name)
task=ROOT/'results/wk-framework-task-evolution-20261018T105901Z/consumed-inputs.zip'
for name in ['function-link','function-measure','manager.o','observer.o']:restore(task,'build/'+name,name)
source=build/'specialize.cpp';source.write_bytes(subprocess.check_output(['git','show',revision+':tools/componentizer/component_link/guarded_specialize.cpp'],cwd=ROOT))
flags=shlex.split(subprocess.check_output(['llvm-config-18','--cxxflags','--ldflags','--system-libs','--libs','core','irreader','bitwriter','transformutils'],text=True))
command('specializer-build',['clang++-18','-O1',*flags,'-std=c++17',source,'-o',build/'specialize'])
command('proposal',[''+str(build/'specialize'),build/'original.bc','__x64_sys_dup3','load:2','0',build/'proposal.bc',build/'composition.json'])
command('proposal-opt',['opt-18','-passes=default<O2>',build/'proposal.bc','-o',build/'proposal-opt.bc'])
command('proposal-emit',['llc-18','-mtriple=bpf','-mcpu=v4','-O2','-filetype=obj',build/'proposal-opt.bc','-o',build/'v1.o'])
command('workload-build',['clang-18','-static','-O2','-Wall','-Wextra',HERE/'workload.c','-o',build/'workload'])
for v in [0,1]:
 (build/f'catalog-v{v}.json').write_text(json.dumps([dict(function='__x64_sys_dup3',module='fs',status='emitted',object=f'/v{v}.o',fields='/fields.tsv')]))
(build/'sample-plan.json').write_text(json.dumps([dict(function='__x64_sys_dup3',slot=0,result_bits=64,scalar_differential=False)]))
with zipfile.ZipFile(ROOT/'results/wk-framework-evolution-20261018T102848Z/replay-inputs.zip') as z:
 historical=json.loads(gzip.decompress(z.read('raw/setup.json.gz')))['elapsed_ns']
elapsed=time.clock_gettime_ns(time.CLOCK_MONOTONIC_RAW)-begin
(build/'known-cost.ns').write_text(str(elapsed+historical)+'\n')
pack('setup',dict(current_preparation_ns=elapsed,charged_prior_preparation_ns=historical,elapsed_ns=elapsed+historical,clock='CLOCK_MONOTONIC_RAW',scope='current preparation plus charged prior shared runtime/client construction; historical source/image preparation and current boot/counted transport excluded'))
plan=dict(scope='task',native_peer=True,functions=['__x64_sys_dup3'],clock='CLOCK_MONOTONIC_RAW',rounds=4,samples=4,warmups=1,reverse_rounds=True,phases=[dict(name='native'),dict(name='original',catalog='/catalog-v0.json'),dict(name='native'),dict(name='proposal',catalog='/catalog-v1.json'),dict(name='native')],workloads=[dict(name=n,argv=['/workload',n,'@OUTPUT@']) for n in ['tar','pairs']],evolution=dict(proposal='proposal',reference='original',workload='tar',future_jobs=100,minimum_gain=.05,minimum_win_fraction=.75,known_cost_file='/known-cost.ns'))
(build/'plan.json').write_text(json.dumps(plan,indent=2)+'\n');(HERE/'plan.json').write_bytes((build/'plan.json').read_bytes())
image=ROOT/'results/rt-task-sleeping-20261017-01/execution-image/bzImage'
assert hashlib.sha256(image.read_bytes()).hexdigest()=='e927876bb64a685f7b684c922f89fd8d961f6200a964e8a1b18d7b36836f996f'
names=['v0.o','v1.o','fields.tsv','catalog-v0.json','catalog-v1.json','sample-plan.json','plan.json','known-cost.ns','function-link','function-measure','manager.o','observer.o','workload']
session=dict(image=str(image),files={n:str(build/n) for n in names},controller='function-link',manager='manager.o',catalog='catalog-v0.json',measurement='plan.json',count_environment=dict(RT_LINK_COUNT_PLAN='/sample-plan.json',RT_LINK_COUNT_OBJECT='/observer.o'),memory_mib=2048,timeout_seconds=600)
(HERE/'session.json').write_text(json.dumps(session,indent=2)+'\n');pack('archive-intake',intake)
with (HERE/'preparation.csv').open('w',newline='') as f:
 w=csv.DictWriter(f,lineterminator='\n',fieldnames=['function','selector','constant','original_body_compiles','derived_emissions','canonical_copies','KVM_calls']);w.writeheader();w.writerow(dict(function='__x64_sys_dup3',selector='load:2',constant=0,original_body_compiles=0,derived_emissions=1,canonical_copies=0,KVM_calls=0))
state.update(image=str(image),phase='prepared; counted preflight required before pricing');STATE.write_text(json.dumps(state));print(json.dumps(state),flush=True)
