#!/usr/bin/env python3
"""Measure the complete scheduler cut on the committed bulk-binding image."""
from pathlib import Path
import argparse,csv,datetime,gzip,hashlib,json,subprocess,sys
ROOT=Path(__file__).resolve().parents[3];HERE=Path(__file__).resolve().parent
P=ROOT/'.build/p-native-binding-bulk-20261014/string-contracts/entry-intake/slot-coalesce/binding-frontier'
IMAGE=P/'c-abi/image';STATE=ROOT/'.build/wk-whole-kernel/scheduler-bulk-bindings-current.json'
def packed(path,value):path.write_bytes(gzip.compress(json.dumps(value).encode(),mtime=0))
def prepare():
 pin=subprocess.check_output(['git','rev-parse','HEAD'],cwd=ROOT,text=True).strip()
 names=[r['function']for r in csv.DictReader((ROOT/'experiments/wk-module-cut/large-members.csv').open())if r['module']=='kernel/sched'];assert len(set(names))==827
 sys.path.insert(0,str(ROOT/'experiments/wk-whole-kernel'));from kernel_comparison import configuration_delta
 assert not configuration_delta(Path('/workspaces/canonical/20261006-2d3e88d9f/kernel.config'),IMAGE/'.config')
 name='wk-scheduler-bulk-bindings-'+datetime.datetime.now(datetime.timezone.utc).strftime('%Y%m%dT%H%M%SZ');raw=ROOT/'results'/name;w=ROOT/'.build'/name;raw.mkdir();w.mkdir()
 # Existing C++ definition reader captures this exact final compiler table.
 data=subprocess.check_output([P/'definition-after']);definition=json.loads(data);assert {'contracts','entries','sources'}<=definition.keys();(w/'definition.json.gz').write_bytes(gzip.compress(data,mtime=0))
 argv=[sys.executable,str(ROOT/'experiments/wk-module-cut/run.py'),'--build',str(w),'--raw',str(raw),'--output',str(HERE/'cut'),'--kernel-build',str(IMAGE),'--native-set',str(P/'c-abi/compiler-after.def'),'--definition-json',str(w/'definition.json.gz'),'--revision',pin,'--jobs','8','--load-jobs','4','--inventory-reader',str(ROOT/'.build/wk-whole-kernel/pinned-inputs/ignored-pointer-eb3ba4d6c/units'),'--scheduler-only','--keep-target-status']
 state=dict(build=str(w),raw=str(raw),revision=pin,argv=argv,phase='prepared; no new compile or KVM verdicts',canonical_inputs_copied=0,whole_image_epochs_started=0);STATE.write_text(json.dumps(state));packed(raw/'setup.json.gz',state)
 identities=[]
 for role,p in [('execution-image',IMAGE/'arch/x86/boot/bzImage'),('native-BTF',IMAGE/'vmlinux'),('native-set',P/'c-abi/compiler-after.def'),('definition',w/'definition.json.gz')]:
  identities.append(dict(role=role,path=str(p.relative_to(ROOT)),bytes=p.stat().st_size,sha256=hashlib.sha256(p.read_bytes()).hexdigest()))
 with(HERE/'identities.csv').open('w')as f:
  q=csv.DictWriter(f,fieldnames=list(identities[0]),lineterminator='\n');q.writeheader();q.writerows(identities)
 (HERE/'analysis.md').write_text(f'''# Complete scheduler cut after bulk native bindings\n\nRaw:`{raw.relative_to(ROOT)}/`. Preparation only:all827 kernel/sched originals are pending. Compiler pin`{pin}`;the final P bulk-binding C-ABI image and selected native table are read in place. [Identities](identities.csv). The actual kernel configuration matches the canonical configuration;4 CPUs/4096MiB,1,000,000-instruction limit and inherited2048-subprogram ceiling versus upstream256 remain unchanged.\n\nThe existing WK module-cut runner uses content-addressed compile/preparation/verdict caches and real compiled internal callee bodies. Missing internal bodies become dependency-not-compiled;outside native calls require actual registrations and contracts. No placeholders or relaxed verifier/context checks. This is one827-function scoped rerun after committed`7ecf3f32a`,not a new whole-image epoch. The active full census continues independently. Different image/boundary/recipe scopes cannot establish an isolated compiler-rule delta against the earlier open-boundary scheduler table.\n\nThe P matched113-original result advances83/admitted21/lost0,but its whole-set cold request refuses before publication. This complete cut will retain own-body versus full-load versus closure verdicts,cause-only ranks and blocked-callee counts. Neither existing P admission nor this preparation adds linked names,execution witnesses,cost or PoC8 acceptance. Successful new admissions must still pass the ordinary entry linker. Canonical IR/BTF/images are never copied;raw outputs are compressed and this owned build retires after pushed extraction.\n''')
 print(json.dumps(state))
def run():
 s=json.loads(STATE.read_text());w=Path(s['build']);raw=Path(s['raw']);s.pop('rc',None);s['phase']='scoped compiler/verifier running; verdicts pending';STATE.write_text(json.dumps(s))
 with(w/'module-controller.log').open('ab')as log:q=subprocess.run(s['argv'],cwd=ROOT,stdout=log,stderr=subprocess.STDOUT)
 packed(raw/'exit.json.gz',dict(rc=q.returncode));s.update(phase='scoped runner complete'if q.returncode==0 else'scoped runner failed; no pending verdict credit',rc=q.returncode);STATE.write_text(json.dumps(s));raise SystemExit(q.returncode)
def recover_inline(source):
 s=json.loads(STATE.read_text());w=Path(s['build']);raw=Path(s['raw'])
 assert s['phase']=='scoped runner failed; no pending verdict credit'
 old=raw/'sched';message=gzip.decompress((old/'native-set.gz').read_bytes()).decode()
 assert 'native inline frames require EBPFOS_NATIVE_INLINE_IR'in message
 assert not list((old/'rows').glob('*')) and not(old/'kvm').exists()
 saved=raw/'host-attempt-0';old.rename(saved)
 packed(saved/'controller.log.gz',(w/'sched/controller.log').read_text());packed(saved/'module-controller.log.gz',(w/'module-controller.log').read_text())
 (raw/'exit.json.gz').rename(saved/'exit.json.gz')
 # This small derived native-inline input is not a canonical kernel IR/image.
 # Read it through a symlink; existing NativeSet checks still validate targets.
 dest=w/'sched/inputs/native-inline.bc';dest.parent.mkdir(parents=True,exist_ok=True);dest.symlink_to(source.resolve(strict=True))
 row=dict(stage='host global native preparation',diagnostic='native inline frames require EBPFOS_NATIVE_INLINE_IR',unit_compiles=0,KVM_loads=0,source=str(source.relative_to(ROOT)),bytes=source.stat().st_size,sha256=hashlib.sha256(source.read_bytes()).hexdigest())
 with(HERE/'host-setup-failure.csv').open('w')as f:
  q=csv.DictWriter(f,fieldnames=list(row),lineterminator='\n');q.writeheader();q.writerow(row)
 packed(raw/'inline-input-recovery.json.gz',row)
 with(HERE/'analysis.md').open('a')as f:f.write('\nThe first host preparation stops before any unit compile or KVM load because this derived image omits `kernel/ebpfos/native_inline.o`. [Failure and actual derived input](host-setup-failure.csv) retain the0-verdict attempt under `host-attempt-0/`. Recovery reads the existing232,828-byte P native-inline input in place through a symlink,without copying canonical IR/BTF/images. Existing source-target/ABI checks remain;no native body or verifier check is substituted. The same built compiler tools and stage caches are reused.\n')
 s.update(phase='inline input recovered; retry pending');STATE.write_text(json.dumps(s))
if __name__=='__main__':
 p=argparse.ArgumentParser(description=__doc__);g=p.add_mutually_exclusive_group(required=True);g.add_argument('--prepare',action='store_true');g.add_argument('--run',action='store_true');g.add_argument('--recover-inline',type=Path);a=p.parse_args()
 if a.prepare:prepare()
 elif a.recover_inline:recover_inline(a.recover_inline.resolve())
 else:run()
