"""Transfer the kept policy to more real library clients; no new proposal."""
from pathlib import Path
from datetime import datetime, timezone
import gzip, hashlib, importlib.util, json, subprocess, sys, time, zipfile
ROOT=Path(__file__).resolve().parents[3];HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(ROOT))
from runtime.measure.measurement import rows,table
sys.path.insert(0,str(ROOT/'tools/eval/whole_image'))
from publication import locked,submit_locked
STATE=ROOT/'.build/wk-whole-kernel/agent-applications-current.json'

def packed(path,value):
 path.parent.mkdir(parents=True,exist_ok=True)
 path.write_bytes(gzip.compress(value if isinstance(value,bytes)else json.dumps(value).encode(),mtime=0))

def main():
 if '--resume'in sys.argv:
  state=json.loads(STATE.read_text());raw,work=Path(state['raw']),Path(state['build'])
 else:
  assert not STATE.exists(),'retain all actual attempts'
  stamp=datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%SZ')
  raw=ROOT/'results'/('wk-agent-applications-'+stamp);work=ROOT/'.build/wk-whole-kernel'/raw.name
  raw.mkdir();work.mkdir()
  state=dict(raw=str(raw),build=str(work),started_UTC=datetime.now(timezone.utc).isoformat(),phase='host preparation;no new execution claim',begin_ns=time.monotonic_ns())
  STATE.write_text(json.dumps(state))
  (HERE/'analysis.md').write_text('# Transfer of the kept memory policy to other library clients\n\nRaw: `'+str(raw.relative_to(ROOT))+'/`. Preparation pending. This reuses the actual kept cap64 memory policy, unchanged compiled control and global service. It does not claim another source proposal, agent decision or linked name. Three new library-based clients use unchanged libsodium for keyed BLAKE2b record authentication, Ed25519 signed records and X25519/XSalsa20 authenticated mailboxes. Each has an explicitly unlocked and a default-locked case. Actual application, counter and native-sham controls are pending. No packaged production application or default-locked benefit is presumed.\n')
 previous=ROOT/'results/wk-global-resident-20261019T030441Z/consumed-inputs.zip'
 if not(work/'function-link').exists():
  with zipfile.ZipFile(previous)as z:
   for n in z.namelist():
    if n.startswith('build/')and n not in {'build/plan.json','build/plan-offer.json','build/plan-resident.json','build/crypto-client'}:
     short=n.removeprefix('build/');p=work/short;p.write_bytes(z.read(n));p.chmod(0o755)
    if n.startswith('source/runtime/')and Path(n).suffix in {'.py','.h','.cpp','.c'}:
     p=work/n;p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(z.read(n))
  # Archive exact consumed transport/readers alongside the original snapshot.
  for n in ['runtime/link/pipeline.py','runtime/measure/measurement.py','runtime/link/kernel_switch.py','runtime/link/transactions.py']:
   p=work/'source'/n
   if not p.exists():p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes((ROOT/n).read_bytes())
 for name in ('__init__.py','__main__.py','memory.py','export.c'):
  relative='tools/kvm_guest/'+name;helper=work/'source'/relative
  if not helper.exists():
   helper.parent.mkdir(parents=True,exist_ok=True)
   helper.write_bytes(subprocess.check_output(['git','show','HEAD:'+relative],cwd=ROOT))
 with zipfile.ZipFile(ROOT/'results/wk-agent-evolution-memory-20261018T212833Z/derived-inputs.zip')as z:
  for n in z.namelist():
   if n.startswith('sodium/usr/include/')and not n.endswith('/'):
    p=work/n;p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(z.read(n))
 if not(work/'application').exists():
  argv=['clang-18','-O2','-Wall','-Wextra','-Werror','-I'+str(work/'sodium/usr/include'),str(HERE/'client.c'),str(work/'libsodium.so.23'),'-Wl,-rpath,/','-o',str(work/'application')]
  begin=time.monotonic_ns();p=subprocess.run(argv,capture_output=True)
  packed(raw/'application-build.json.gz',json.dumps(dict(argv=argv,rc=p.returncode,elapsed_ns=time.monotonic_ns()-begin,clock='CLOCK_MONOTONIC')).encode()+b'\n'+p.stdout+p.stderr)
  p.check_returncode()
 plan=dict(functions=['is_mergeable_anon_vma'],clock='CLOCK_MONOTONIC',rounds=4,samples=4,warmups=1,reverse_rounds=True,resident_versions=True,phases=[dict(name='native'),dict(name='original',catalog='/catalog-v0.json'),dict(name='native'),dict(name='proposal',catalog='/catalog-v1.json'),dict(name='native')],workloads=[dict(name=a+'-'+m,argv=['/ld-linux-x86-64.so.2','--library-path','/','/application','@OUTPUT@',m,a])for a in ['hash','sign','box']for m in ['unlocked','locked']])
 (work/'plan.json').write_text(json.dumps(plan));(HERE/'plan.json').write_text(json.dumps(plan,indent=2)+'\n')
 names=['v0.o','v1.o','fields-v0.tsv','fields-v1.tsv','catalog-v0.json','catalog-v1.json','sample-plan.json','plan.json','application','observer.o','function-link','manager.o','function-measure','libsodium.so.23','libc.so.6','ld-linux-x86-64.so.2']
 files={n:work/n for n in names}
 table(HERE,'inputs',[dict(name=n,bytes=p.stat().st_size,sha256=hashlib.sha256(p.read_bytes()).hexdigest())for n,p in files.items()])
 table(HERE,'preparation',[dict(elapsed_ns=time.monotonic_ns()-state['begin_ns'],clock='CLOCK_MONOTONIC',scope='current incremental host intake/client build;not another source proposal oragent-round charge',new_policy_compiles=0,new_linked_names=0)])
 with zipfile.ZipFile(raw/'consumed-inputs.zip','w',zipfile.ZIP_DEFLATED)as z:
  for n,p in files.items():z.write(p,'build/'+n)
  for p in (work/'source').rglob('*'):
   if p.is_file():z.write(p,str(p.relative_to(work)))
  for p in [Path(__file__),HERE/'client.c']:z.write(p,'source/'+str(p.relative_to(ROOT)))
 with locked(ROOT)as phase:
  submit_locked(ROOT,phase,[str(p.relative_to(ROOT))for p in HERE.iterdir()if p.is_file()],note='WK transfers the kept cap64 memory policy tothree additional real library clients,each unlocked/default-locked,withfixed native/unchanged/count/priced controls. Preparation only;0 new proposal orlinked names. Uses one small second build tree;canonical inputs borrowed.')
 spec=importlib.util.spec_from_file_location('transfer_frozen_transport',work/'source/runtime/link/pipeline.py');transport=importlib.util.module_from_spec(spec);spec.loader.exec_module(transport)
 image=Path('/workspaces/canonical/wk-live-20261017/runtime358/image/arch/x86/boot/bzImage')
 for label,mode,counted in [('counted','resident',True),('native-before','native',False),('priced','resident',False),('native-after','native',False)]:
  target=raw/'kvm'/label
  if target.exists():
   assert gzip.decompress((target/'controller.rc.gz').read_bytes()).strip()==b'0'
   continue
  env='RT_LINK_COUNT_PLAN=/sample-plan.json RT_LINK_COUNT_OBJECT=/observer.o 'if counted else''
  launch='/bin/busybox --install -s /bin\nmkdir -p /tmp\n'+env+'/function-measure /function-link /catalog-v0.json /manager.o /output '+mode+' /plan.json > /output/client.log 2>&1\necho $? > /output/controller.rc\n'
  packed(raw/(label+'-launch.sh.gz'),launch.encode());begin=time.monotonic_ns()
  try:transport.guest(work/'guests',raw/'kvm',image,files,launch,label,memory_mib=4096,timeout_seconds=600,retire_staging=True)
  finally:packed(raw/(label+'-host.json.gz'),dict(elapsed_ns=time.monotonic_ns()-begin,clock='CLOCK_MONOTONIC'))
  assert gzip.decompress((target/'controller.rc.gz').read_bytes()).strip()==b'0'
  assert len(rows(target/'measurement-jobs.csv.gz'))==600
  state['phase']=label+' real KVM complete;analysis pending';STATE.write_text(json.dumps(state))
  table(HERE,'progress',[dict(stage=state['phase'],boots=len(list((raw/'kvm').glob('*-command.json.gz'))),new_linked_names=0)])
  print(state['phase'],flush=True)
 state['phase']='four KVM boots complete;readback pending';STATE.write_text(json.dumps(state));print(str(raw),flush=True)

if __name__=='__main__':main()
