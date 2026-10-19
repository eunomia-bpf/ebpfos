"""Prepare a second bounded agent-loop component with the shared compiler."""
from pathlib import Path
from datetime import datetime,timezone
import gzip,hashlib,io,json,os,shlex,subprocess,sys,tarfile,time,zipfile,csv
ROOT=Path(__file__).resolve().parents[3];HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(ROOT));from runtime.measurement import table
sys.path.insert(0,str(ROOT/'experiments/wk-whole-kernel'));from publication import locked,submit_locked

def main():
 stamp=datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%SZ');raw=ROOT/'results'/('wk-agent-atime-'+stamp)
 sdk=ROOT/'.build/wk-whole-kernel/wk-open-image-20261018T152115Z';work=sdk/('agent-atime-'+stamp)
 state_path=ROOT/'.build/wk-whole-kernel/agent-atime-current.json'
 if '--resume'in sys.argv:
  state=json.loads(state_path.read_text());raw,work=Path(state['raw']),Path(state['build']);revision=state['revision']
  if 'host_begin_ns'not in state:
   state['host_begin_ns']=time.monotonic_ns();state['initial_diagnostic_wall_unmeasured']=True
   state['prior_command_ns']=sum(json.loads(gzip.decompress(p.read_bytes()).split(b'\n',1)[0]).get('elapsed_ns',0)for p in raw.glob('*.json.gz')if p.name!='proposal.json.gz')
  begin=state['host_begin_ns']
 else:
  raw.mkdir();work.mkdir();begin=time.monotonic_ns();revision=subprocess.check_output(['git','rev-parse','HEAD'],cwd=ROOT,text=True).strip()
  state=dict(raw=str(raw),build=str(work),owner_build=str(sdk),out=str(HERE),phase='preparation;no new KVM/application claim',revision=revision,started_UTC=datetime.now(timezone.utc).isoformat(),host_begin_ns=begin,prior_command_ns=0)
 state_path.write_text(json.dumps(state))
 proposal=dict(component='atime_needs_update',already_linked_and_witnessed=True,policy='defer access-time updates in isolated global guest;like noatime,not a content-equivalent metadata policy',applications=['GNU tar archive+verify','GNU grep recursive search'],primary='tar checked workflow',minimum_gain=.05,minimum_win_fraction=.75,future_jobs=5000,native_controls=['native relatime','native noatime'],scope='global function entry;per-process private helper selection unestablished',clock='CLOCK_MONOTONIC',proposed_UTC=state['started_UTC'])
 (HERE/'proposal.json').write_text(json.dumps(proposal,indent=2)+'\n');(raw/'proposal.json.gz').write_bytes(gzip.compress(json.dumps(proposal).encode(),mtime=0))
 (HERE/'analysis.md').write_text('# Bounded file-policy agent loop\n\nRaw: `'+str(raw.relative_to(ROOT))+'/`. Preparation ispending;no application benefit,admission,live selection orkeep decision isclaimed. Agent proposes deferring atime onthe already linked andwitnessed atime_needs_update. File contents,mtime andpermissions remain checked;atime isintentionally different. Native Linux relatime andnative noatime are separate controls. GNU tar andGNU grep are unchanged binaries. Their complete fork/exec application wall uses CLOCK_MONOTONIC;metadata reset andvalidation are outside that inner interval butcharged inthe complete common-client workflow/round. The fixed5,000-job horizon,5% gain and75% win fraction precede measurements. Global guest scope only.\n')
 table(HERE,'progress',[dict(stage='preparation',KVM_boots=0,status='pending',new_linked_names=0)])
 def command(label,args):
  args=list(map(str,args));start=time.monotonic_ns();p=subprocess.run(args,cwd=ROOT,capture_output=True,env=dict(os.environ,EBPFOS_TYPE_BTF='/workspaces/canonical/wk-live-20261017/runtime358/image/vmlinux'));elapsed=time.monotonic_ns()-start
  dest=raw/(label+'.json.gz');number=1
  while dest.exists():number+=1;dest=raw/(label+'-'+str(number)+'.json.gz')
  dest.write_bytes(gzip.compress(json.dumps(dict(argv=args,rc=p.returncode,elapsed_ns=elapsed,clock='CLOCK_MONOTONIC')).encode()+b'\n'+p.stdout+p.stderr,mtime=0))
  if p.returncode:raise RuntimeError(label+': '+p.stderr.decode(errors='replace')[-2500:])
  return p
 source=work/'source';source.mkdir(exist_ok=True)
 selected=[]
 for row in subprocess.check_output(['git','ls-tree','-rz',revision],cwd=ROOT).split(b'\0'):
  if not row:continue
  meta,name=row.split(b'\t',1);name=name.decode()
  if meta.split()[0]in {b'100644',b'100755'}and(Path(name).suffix in {'.py','.cpp','.cc','.c','.h','.hpp','.sh','.def','.inc'}or Path(name).name in {'Makefile','CMakeLists.txt'}):selected.append(name)
 archive=subprocess.check_output(['git','archive',revision,'--',*selected],cwd=ROOT)
 with tarfile.open(fileobj=io.BytesIO(archive))as t:t.extractall(source,filter='data')
 # The only source override is this lane's paired matching-image binding fix.
 override='experiments/rt-live/component.py'
 (source/override).write_bytes((ROOT/override).read_bytes())
 state['source_override']=dict(path=override,sha256=hashlib.sha256((source/override).read_bytes()).hexdigest())
 state_path.write_text(json.dumps(state))
 if not(source/'kernel').exists():(source/'kernel').symlink_to(ROOT/'kernel',target_is_directory=True)
 with zipfile.ZipFile(ROOT/'results/wk-agent-evolution-memory-20261018T212833Z/derived-inputs.zip')as z:
  for n in z.namelist():
   if n.startswith('runtime-tools/')and not n.endswith('/'):
    p=work/n;p.parent.mkdir(exist_ok=True,parents=True);p.write_bytes(z.read(n));p.chmod(0o755)
 infrastructure=['function-link','manager.o','function-measure','observer.o']
 with zipfile.ZipFile(ROOT/'results/wk-global-resident-20261019T030441Z/consumed-inputs.zip')as z:
  for n in infrastructure:p=work/n;p.write_bytes(z.read('build/'+n));p.chmod(0o755)
 for old in (work/'units').glob('*.bc'):
  keep=raw/('prior-native-unit-'+old.name+'.gz')
  if not keep.exists():keep.write_bytes(gzip.compress(old.read_bytes(),mtime=0))
 command('original-unit',[sdk/'inventory-reader/units','--input='+str(sdk/'prepared/linked.bc'),'--out='+str(work/'units'),'--select-function=atime_needs_update'])
 manifests=list(csv.DictReader(next((work/'units').glob('functions-*.tsv')).open(),delimiter='\t'));entry=next(x for x in manifests if x['function']=='atime_needs_update');number=int(entry['id']);unit=work/'units'/f'{number}.bc'
 # Reuse the full census's real retargeting prefix. Extraction alone leaves
 # native entry instrumentation and is not a compiler-prepared source unit.
 lowered=work/'retargeted.bc'
 command('retarget',['opt-18','-load-pass-plugin='+str(sdk/'kop-bindings.so'),'-load-pass-plugin='+str(sdk/'assembly.so'),'-passes=ebpfos-koperation-bindings,p-x86-lower,verify',unit,'-o',lowered])
 unit.write_bytes(lowered.read_bytes())
 command('policy',['clang-18','-target','bpf','-mcpu=v4','-O2','-g','-fshort-wchar','-emit-llvm','-c',HERE/'policy.c','-o',work/'policy.bc'])
 llvm=shlex.split(subprocess.check_output(['llvm-config-18','--cxxflags','--ldflags','--system-libs','--libs','core','irreader','linker','bitwriter'],text=True))
 command('proposal-tool',['clang++-18',HERE/'propose.cpp',*llvm,'-O2','-o',work/'propose'])
 proposal_units=work/'proposal';proposal_units.mkdir(exist_ok=True);command('propose',[work/'propose',unit,work/'policy.bc','atime_needs_update','agent_atime_policy',proposal_units/f'{number}.bc'])
 prior=json.loads(gzip.decompress((ROOT/'results/wk-agent-evolution-memory-20261018T212833Z/prepare-v0.json.gz').read_bytes()).split(b'\n',1)[0])['argv'];image=Path('/workspaces/canonical/wk-live-20261017/runtime358/image')
 for v,units in [('v0',work/'units'),('v1',proposal_units)]:
  manifest=work/('manifest-'+v+'.json.gz');row=dict(id=number,function='atime_needs_update',module='fs',status='retained',ir_sha256=hashlib.sha256((units/f'{number}.bc').read_bytes()).hexdigest(),source_btf=str(image/'vmlinux'),source_authority=str(ROOT/'results/wk-open-image-20261018T152115Z/field-authority.tsv.gz'))
  manifest.write_bytes(gzip.compress(json.dumps([row]).encode(),mtime=0));args=list(prior);args[1]=str(source/'tools/rt.py')
  attempt=1+len(list(raw.glob('prepare-'+v+'*.json.gz')));tag='prepared-'+v+'-'+str(attempt)
  for flag,value in [('--manifest',manifest),('--units',units),('--tools',work/'runtime-tools'),('--compiled-imports',work/'runtime-tools/compiled-imports'),('--register-entry',work/'runtime-tools/register-entry-tested'),('--work',work/tag),('--out',raw/tag)]:args[args.index(flag)+1]=str(value)
  command('prepare-'+v,args);ready=json.loads((work/tag/'functions.json').read_text());assert len(ready)==1 and ready[0]['status']=='emitted',ready
  (work/(v+'.o')).write_bytes(Path(ready[0]['object']).read_bytes());(work/('fields-'+v+'.tsv')).write_bytes(Path(ready[0]['fields']).read_bytes());(work/('catalog-'+v+'.json')).write_text(json.dumps([dict(ready[0],object='/'+v+'.o',fields='/fields-'+v+'.tsv')]))
 command('application',['clang-18','-static','-O2','-Wall','-Wextra',HERE/'application.c','-o',work/'file-app'])
 dependencies={Path('/lib64/ld-linux-x86-64.so.2')}
 for name,target in [('tar','gnu-tar'),('grep','gnu-grep')]:
  p=Path('/usr/bin')/name;(work/target).write_bytes(p.read_bytes());(work/target).chmod(0o755)
  data=command(name+'-dependencies',['ldd',p]).stdout.decode()
  for line in data.splitlines():
   for part in line.split():
    if part.startswith('/')and Path(part).is_file():dependencies.add(Path(part))
  command(name+'-version',[p,'--version'])
 for p in dependencies:q=work/p.name;q.write_bytes(p.read_bytes());q.chmod(0o755)
 plan=dict(functions=['atime_needs_update'],clock='CLOCK_MONOTONIC',rounds=4,samples=4,warmups=1,reverse_rounds=True,resident_versions=True,phases=[dict(name='native'),dict(name='original',catalog='/catalog-v0.json'),dict(name='native'),dict(name='proposal',catalog='/catalog-v1.json'),dict(name='native')],workloads=[dict(name=n,argv=['/file-app','@OUTPUT@',n])for n in ['tar','grep']],evolution=dict(proposal='proposal',reference='original',workload='tar',minimum_gain=.05,minimum_win_fraction=.75,future_jobs=5000,known_cost_file='/known-cost.ns'))
 (work/'plan.json').write_text(json.dumps(plan));(HERE/'plan.json').write_text(json.dumps(plan,indent=2)+'\n');elapsed=time.monotonic_ns()-begin+state['prior_command_ns'];(work/'known-cost.ns').write_text(str(elapsed)+'\n')
 names=[*infrastructure,'v0.o','v1.o','fields-v0.tsv','fields-v1.tsv','catalog-v0.json','catalog-v1.json','file-app','gnu-tar','gnu-grep','plan.json','known-cost.ns',*[p.name for p in dependencies]]
 files={n:str(work/n)for n in names};state.update(phase='host preparation complete;KVM pending',files=files,known_cost_ns=elapsed);state_path.write_text(json.dumps(state))
 with zipfile.ZipFile(raw/'consumed-inputs.zip','w',zipfile.ZIP_DEFLATED)as z:
  for n,p in files.items():z.write(p,'build/'+n)
  for p in HERE.glob('*'):
   if p.suffix in {'.py','.cpp','.c','.json'}:z.write(p,'source/'+str(p.relative_to(ROOT)))
 table(HERE,'preparation',[dict(stage='complete current host preparation',elapsed_ns=elapsed,clock='CLOCK_MONOTONIC',new_KVM_calls=0,canonical_inputs_copied=0,root_function='atime_needs_update')])
 table(HERE,'inputs',[dict(name=n,bytes=Path(p).stat().st_size,sha256=hashlib.sha256(Path(p).read_bytes()).hexdigest())for n,p in files.items()])
 with locked(ROOT)as phase:submit_locked(ROOT,phase,[str(p.relative_to(ROOT))for p in HERE.iterdir()if p.is_file()],note='WK broadens the bounded agent loop toalready linked/witnessed atime_needs_update andreal GNU tar/grep;fixed proposal/decision,relatime andnoatime native controls. Host preparation only;KVM benefit/keep decision pending. Reuses one existing owned SDK tree,no canonical copy.')
 print(json.dumps(state),flush=True)

if __name__=='__main__':main()
