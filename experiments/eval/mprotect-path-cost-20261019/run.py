"""Price the ordinary source-containing syscall path on the kept-policy image."""
from pathlib import Path
from datetime import datetime,timezone
import gzip,hashlib,importlib.util,json,subprocess,sys,time,zipfile
ROOT=Path(__file__).resolve().parents[3];HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(ROOT));from runtime.measure.measurement import rows,table
sys.path.insert(0,str(ROOT/'tools/eval/whole_image'));from publication import locked,submit_locked
STATE=ROOT/'.build/wk-whole-kernel/mprotect-cost-current.json'

def packed(path,value):
 path.parent.mkdir(parents=True,exist_ok=True);path.write_bytes(gzip.compress(value if isinstance(value,bytes)else json.dumps(value).encode(),mtime=0))

def main():
 if '--resume'in sys.argv:
  state=json.loads(STATE.read_text());raw,work=Path(state['raw']),Path(state['build'])
 else:
  assert not STATE.exists(),'retain earlier actual attempts'
  stamp=datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%SZ');raw=ROOT/'results'/('wk-mprotect-cost-'+stamp);work=ROOT/'.build/wk-whole-kernel'/raw.name
  raw.mkdir();work.mkdir();state=dict(raw=str(raw),build=str(work),begin_ns=time.monotonic_ns(),phase='host preparation;no KVM claim');STATE.write_text(json.dumps(state))
  (HERE/'analysis.md').write_text('# Ordinary mprotect path cost\n\nRaw: `'+str(raw.relative_to(ROOT))+'/`. Actual KVM measurements pending. The already linked is_mergeable_anon_vma original/cap64 bodies and common service are unchanged. mprotect changes a populated middle page in a real five-page anonymous mapping after a COW history;separate locked/unlocked modes retain actual12/0KB VmLck. A same-protection noop path is a negative control. One MONOTONIC bracket prices8192 ordinary syscalls per job,including user-loop/syscall andwhole Linux path;it isnot an isolated helper/binding cost. Setup,COW/fault checks andcleanup are outside that call-loop timer. No new source proposal,agent decision orlinked name. Native andunchanged bodies arematched;three separate probe-free placements pluscounted/native shams areplanned.\n')
 source=ROOT/'results/wk-agent-applications-20261019T051054Z/consumed-inputs.zip'
 if not(work/'function-link').exists():
  with zipfile.ZipFile(source)as z:
   for name in z.namelist():
    if name.startswith('build/')and name not in {'build/application','build/plan.json'}:
     p=work/name.removeprefix('build/');p.write_bytes(z.read(name));p.chmod(0o755)
    elif name.startswith('source/runtime/')or name=='source/tools/kvm_guest.py':
     p=work/name;p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(z.read(name))
 if not(work/'mprotect-cost').exists():
  args=['clang-18','-static','-O2','-Wall','-Wextra','-Werror',str(HERE/'calls.c'),'-o',str(work/'mprotect-cost')];begin=time.monotonic_ns();p=subprocess.run(args,capture_output=True)
  packed(raw/'client-build.json.gz',json.dumps(dict(argv=args,rc=p.returncode,elapsed_ns=time.monotonic_ns()-begin)).encode()+b'\n'+p.stdout+p.stderr);p.check_returncode()
 plan=dict(functions=['is_mergeable_anon_vma'],clock='CLOCK_MONOTONIC',rounds=4,samples=4,warmups=1,reverse_rounds=True,resident_versions=True,phases=[dict(name='native'),dict(name='original',catalog='/catalog-v0.json'),dict(name='native'),dict(name='proposal',catalog='/catalog-v1.json'),dict(name='native')],workloads=[dict(name=mode,argv=['/mprotect-cost','@OUTPUT@',mode])for mode in ['unlocked','locked','noop']])
 (work/'plan.json').write_text(json.dumps(plan));(HERE/'plan.json').write_text(json.dumps(plan,indent=2)+'\n')
 names=['v0.o','v1.o','fields-v0.tsv','fields-v1.tsv','catalog-v0.json','catalog-v1.json','sample-plan.json','plan.json','mprotect-cost','observer.o','function-link','manager.o','function-measure']
 files={n:work/n for n in names}
 table(HERE,'inputs',[dict(name=n,bytes=p.stat().st_size,sha256=hashlib.sha256(p.read_bytes()).hexdigest())for n,p in files.items()])
 table(HERE,'preparation',[dict(elapsed_ns=time.monotonic_ns()-state['begin_ns'],clock='CLOCK_MONOTONIC',scope='incremental host intake/client build;no policy compile oragent-round charge')])
 with zipfile.ZipFile(raw/'consumed-inputs.zip','w',zipfile.ZIP_DEFLATED)as z:
  for name,p in files.items():z.write(p,'build/'+name)
  for p in (work/'source').rglob('*'):
   if p.is_file():z.write(p,str(p.relative_to(work)))
  for p in [Path(__file__),HERE/'calls.c']:z.write(p,'source/'+str(p.relative_to(ROOT)))
 with locked(ROOT)as phase:submit_locked(ROOT,phase,[str(p.relative_to(ROOT))for p in HERE.iterdir()if p.is_file()],note='WK measures ordinary mprotect syscall-path cost withthe actual linked memory predicate,locked/unlocked andnoop controls. Reuses exact verified source bodies/service;no new proposal/linked name,verifier/image/budget change. Preparation only;real KVM readback pending.')
 spec=importlib.util.spec_from_file_location('mprotect_frozen_transport',work/'source/runtime/link/pipeline.py');transport=importlib.util.module_from_spec(spec);spec.loader.exec_module(transport)
 image=Path('/workspaces/canonical/wk-live-20261017/runtime358/image/arch/x86/boot/bzImage')
 for label,mode,counted in [('counted','resident',True),('native-before','native',False),('priced','resident',False),('native-after','native',False),('priced-2','resident',False),('priced-3','resident',False)]:
  target=raw/'kvm'/label
  if target.exists():assert gzip.decompress((target/'controller.rc.gz').read_bytes()).strip()==b'0';continue
  env='RT_LINK_COUNT_PLAN=/sample-plan.json RT_LINK_COUNT_OBJECT=/observer.o 'if counted else''
  launch='/bin/busybox --install -s /bin\nmkdir -p /tmp\n'+env+'/function-measure /function-link /catalog-v0.json /manager.o /output '+mode+' /plan.json > /output/client.log 2>&1\necho $? > /output/controller.rc\n'
  packed(raw/(label+'-launch.sh.gz'),launch.encode());begin=time.monotonic_ns()
  try:transport.guest(work/'guests',raw/'kvm',image,files,launch,label,memory_mib=4096,timeout_seconds=600,retire_staging=True)
  finally:packed(raw/(label+'-host.json.gz'),dict(elapsed_ns=time.monotonic_ns()-begin,clock='CLOCK_MONOTONIC'))
  rc=int(gzip.decompress((target/'controller.rc.gz').read_bytes()));assert rc==0,(label,rc)
  assert len(rows(target/'measurement-jobs.csv.gz'))==300
  state['phase']=label+' real KVM complete;readback pending';STATE.write_text(json.dumps(state));table(HERE,'progress',[dict(stage=state['phase'],boots=len(list((raw/'kvm').glob('*-command.json.gz'))),new_linked_names=0)]);print(state['phase'],flush=True)
 print(str(raw),flush=True)

if __name__=='__main__':main()
