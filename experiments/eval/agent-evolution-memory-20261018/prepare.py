"""Fresh source-derived proposal; ordinary tools only, no private verifier/linker."""
from pathlib import Path
from datetime import datetime,timezone
import csv,gzip,hashlib,json,shlex,subprocess,sys,time,zipfile
ROOT=Path(__file__).resolve().parents[3];HERE=Path(__file__).resolve().parent
STATE=ROOT/'.build/wk-whole-kernel/agent-evolution-memory-current.json'
def now():return time.clock_gettime_ns(time.CLOCK_MONOTONIC_RAW)
def packed(path,data):
 path.parent.mkdir(parents=True,exist_ok=True);path.write_bytes(gzip.compress(data if isinstance(data,bytes)else json.dumps(data).encode(),mtime=0))
def main():
 resume='--resume'in sys.argv
 if resume:
  state=json.loads(STATE.read_text());raw=Path(state['raw']);build=Path(state['build']);start=state['begin_raw_ns']
 else:
  assert not STATE.exists(),'retain actual attempts'
  stamp=datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%SZ');raw=ROOT/'results'/('wk-agent-evolution-memory-'+stamp);build=ROOT/'.build/wk-whole-kernel'/raw.name
  raw.mkdir();build.mkdir();start=now()
  state=dict(raw=str(raw),build=str(build),begin_raw_ns=start,phase='preparation; no KVM claim',revision=subprocess.check_output(['git','rev-parse','HEAD'],text=True).strip());STATE.write_text(json.dumps(state))
 costs=[]
 for p in raw.glob('*.json.gz'):
  try:r=json.loads(gzip.decompress(p.read_bytes()).split(b'\n',1)[0])
  except (ValueError,UnicodeError):continue
  if 'argv'in r and 'elapsed_ns'in r:costs.append(dict(stage=p.name,elapsed_ns=r['elapsed_ns'],clock=r['clock']))
 attempt=1+len(list(raw.glob('prepare-attempt-*.py.gz')));packed(raw/f'prepare-attempt-{attempt}.py.gz',Path(__file__).read_bytes())
 def command(label,args,cwd=ROOT):
  args=list(map(str,args));begin=now();p=subprocess.run(args,cwd=cwd,capture_output=True);elapsed=now()-begin
  tag=label;n=1
  while(raw/(tag+'.json.gz')).exists():n+=1;tag=label+'-'+str(n)
  packed(raw/(tag+'.json.gz'),json.dumps(dict(argv=args,rc=p.returncode,elapsed_ns=elapsed,clock='CLOCK_MONOTONIC_RAW')).encode()+b'\n'+p.stdout+p.stderr);costs.append(dict(stage=tag,elapsed_ns=elapsed,clock='CLOCK_MONOTONIC_RAW'))
  if p.returncode:raise RuntimeError(label+': '+p.stderr.decode(errors='replace')[-3000:])
  return p
 proposal=dict(component='mm/vma.c:is_mergeable_anon_vma',already_linked=True,policy='defer only shared nonnull anon-vma merges for exclusive mm, map_count<128 and >16 map-limit headroom; other source paths retained',source='experiments/eval/usefulness/single_user_policy.c',application='unchanged real libsodium secretbox/open client, explicitly unlocked buffers only',future_jobs=5000,horizon_source='fixed before the earlier task trial; selection-domain refusal, not adjusted after current timings',minimum_gain=.05,minimum_win_fraction=.75,scope='global native entry; per-process inner helper selection remains unavailable',clock='CLOCK_MONOTONIC_RAW',proposed_at_utc=datetime.now(timezone.utc).isoformat())
 if not resume:
  (HERE/'proposal.json').write_text(json.dumps(proposal,indent=2)+'\n');packed(raw/'proposal.json.gz',proposal)
  (HERE/'analysis.md').write_text('# Hook-free agent evolution on the current memory path\n\nRaw: `'+str(raw.relative_to(ROOT))+'/`. Six-hour window Oct18 21:26–Oct19 03:26 UTC. Fresh preparation in progress;no new execution or benefit is claimed. [Proposal and fixed decision](proposal.json). Original/proposal go through the shared compile,verify,named activation and measurement pipeline. The 5,000-job horizon is retained from the earlier refused task trial,not selected after current timing. Global activation only;per-process inner-helper publication remains open. Explicitly unlocked buffers are not default-locked secret storage.\n')
 with(HERE/'progress.csv').open('w')as f:
  w=csv.DictWriter(f,['stage','status','KVM_boots','native_application_benefit'],lineterminator='\n');w.writeheader();w.writerow(dict(stage='prepare',status='started',KVM_boots=0,native_application_benefit='unmeasured'))
 old=ROOT/'results/wk-open-image-20261018T152115Z/object-closure/wk-current-closures-20261018T2032Z/entry-offers/derived-inputs.zip'
 with zipfile.ZipFile(old)as z:
  for n in z.namelist():
   if n.startswith(('runtime-tools/','runtime/'))or n=='observer.o':
    p=build/n;p.parent.mkdir(exist_ok=True,parents=True);p.write_bytes(z.read(n));p.chmod(0o755)
 # One derived per-function unit, never the canonical whole-image IR.
 source=ROOT/'results/wk-open-image-20261018T152115Z';image=Path('/workspaces/canonical/wk-live-20261017/runtime358/image')
 unit=gzip.decompress((source/'units/12399.bc.gz').read_bytes());(build/'12399.bc').write_bytes(unit)
 manifest=[dict(id=12399,function='is_mergeable_anon_vma',module='mm',status='retained',ir_sha256=hashlib.sha256(unit).hexdigest(),source_btf=str(image/'vmlinux'),source_authority=str(source/'field-authority.tsv.gz'))]
 (build/'manifest.json.gz').write_bytes(gzip.compress(json.dumps(manifest).encode(),mtime=0))
 if not list(build.glob('*.deb')):command('dependency-download',['apt-get','download','libsodium-dev','libsodium23'],build)
 if not(build/'sodium/usr/include/sodium.h').exists():
  for p in build.glob('*.deb'):command('unpack-'+p.stem,['dpkg-deb','-x',p,build/'sodium'])
 includes=['-I'+str(ROOT/'kernel'/d)for d in ['tools/lib','tools/include','include/uapi']]
 lib=ROOT/'.build/kernel-x86_64/tools/bpf/resolve_btfids/libbpf/libbpf.a'
 if not(build/'proposal/12399.bc').exists():
  if not(build/'native-types').exists():command('types-tool',['clang++-18','-O2',*includes,ROOT/'experiments/eval/usefulness/native_types.cpp',lib,'-lelf','-lz','-lzstd','-o',build/'native-types'])
  if(build/'native-types.h').exists():packed(raw/f'prior-native-types-{attempt}.h.gz',(build/'native-types.h').read_bytes())
  command('types',[build/'native-types',image/'vmlinux',build/'native-types.h','vma_merge_struct','mm_struct'])
  command('policy',['clang-18','-target','bpf','-mcpu=v4','-O2','-g','-fshort-wchar','-I'+str(build),'-emit-llvm','-c',ROOT/'experiments/eval/usefulness/single_user_policy.c','-o',build/'policy.bc'])
  llvm=shlex.split(subprocess.check_output(['llvm-config-18','--cxxflags','--ldflags','--system-libs','--libs','core','irreader','linker','bitwriter'],text=True))
  command('proposal-tool',['clang++-18',ROOT/'experiments/eval/usefulness/budget_merge.cpp',*llvm,'-O2','-o',build/'propose'])
  (build/'proposal').mkdir(exist_ok=True);command('propose',[build/'propose',build/'12399.bc',build/'policy.bc',build/'proposal/12399.bc'])
 # Exact retained shared entry recipe with current frozen plugins and image.
 previous=ROOT/'.build/wk-whole-kernel/wk-printk-entry-check-20261018T1705Z'
 original=json.loads(gzip.decompress((source/'printk-entry-check/prepare-command.log.gz').read_bytes()).split(b'\n',1)[0])['argv']
 prepared=[]
 for v,units in [(0,build),(1,build/'proposal')]:
  target=build/f'prepared-v{v}';result=target/'functions.json'
  old_rows=json.loads(result.read_text())if result.exists()else[]
  if len(old_rows)==1 and old_rows[0]['status']=='emitted':rows=old_rows
  else:
   tag=f'prepared-v{v}';n=1
   while(build/tag).exists():n+=1;tag=f'prepared-v{v}-{n}'
   target=build/tag
   variant=[dict(manifest[0],ir_sha256=hashlib.sha256((units/'12399.bc').read_bytes()).hexdigest())]
   (build/f'manifest-v{v}.json.gz').write_bytes(gzip.compress(json.dumps(variant).encode(),mtime=0))
   args=[s.replace(str(previous),str(build)).replace(str(source/'printk-entry-check/prepared'),str(raw/tag))for s in original]
   args[args.index('--manifest')+1]=str(build/f'manifest-v{v}.json.gz')
   args[args.index('--units')+1]=str(units);args[args.index('--work')+1]=str(target)
   command(f'prepare-v{v}',args)
   rows=json.loads((target/'functions.json').read_text());packed(raw/(tag+'.json.gz'),rows)
  if len(rows)!=1 or rows[0]['status']!='emitted':raise RuntimeError('shared entry refuses v'+str(v)+': '+json.dumps(rows))
  prepared.append(rows[0]);catalog=[dict(rows[0],object='/v'+str(v)+'.o',fields='/fields-v'+str(v)+'.tsv')]
  (build/f'v{v}.o').write_bytes(Path(rows[0]['object']).read_bytes());(build/f'fields-v{v}.tsv').write_bytes(Path(rows[0]['fields']).read_bytes());(build/f'catalog-v{v}.json').write_text(json.dumps(catalog))
 command('client',['clang-18','-O2','-Wall','-Wextra','-I'+str(build/'sodium/usr/include'),ROOT/'experiments/eval/crypto-agent-loop/client.c',build/'sodium/usr/lib/x86_64-linux-gnu/libsodium.so.23','-Wl,-rpath,/','-o',build/'crypto-client'])
 sys.path.insert(0,str(ROOT));from runtime.measure.measurement_build import build_measurement
 mark=now();measure=build_measurement(build/'measure',raw/'build');costs.append(dict(stage='shared-measurement-client',elapsed_ns=now()-mark,clock='CLOCK_MONOTONIC_RAW'))
 (build/'sample-plan.json').write_text(json.dumps([dict(function='is_mergeable_anon_vma',slot=0,result_bits=0,scalar_differential=False)]))
 plan=dict(functions=['is_mergeable_anon_vma'],clock='CLOCK_MONOTONIC_RAW',rounds=4,samples=12,warmups=1,reverse_rounds=True,phases=[dict(name='native'),dict(name='original',catalog='/catalog-v0.json'),dict(name='native'),dict(name='proposal',catalog='/catalog-v1.json'),dict(name='native')],workloads=[dict(name='crypto',argv=['/ld-linux-x86-64.so.2','--library-path','/','/crypto-client','@OUTPUT@','unlocked'])],evolution=dict(proposal='proposal',reference='original',workload='crypto',future_jobs=5000,minimum_gain=.05,minimum_win_fraction=.75,known_cost_file='/known-cost.ns'))
 (build/'plan.json').write_text(json.dumps(plan,indent=2)+'\n');(HERE/'plan.json').write_bytes((build/'plan.json').read_bytes())
 elapsed=sum(r['elapsed_ns']for r in costs);(build/'known-cost.ns').write_text(str(elapsed)+'\n');packed(raw/'setup.json.gz',dict(elapsed_ns=elapsed,total_preparation_wall_ns=now()-start,clock='CLOCK_MONOTONIC_RAW',scope='sum of all actual preparation command walls including failed attempts,dependency download,policy/source compilation and application/measurement builds; manual inspection pauses,archive intake,historical shared runtime/image/compiler construction and guest transport excluded; full preparation wall reported separately'))
 names=['v0.o','v1.o','fields-v0.tsv','fields-v1.tsv','catalog-v0.json','catalog-v1.json','sample-plan.json','plan.json','known-cost.ns','crypto-client','observer.o'];files={n:str(build/n)for n in names}
 files.update({'function-link':str(build/'runtime/controller'),'manager.o':str(build/'runtime/function_entries.bpf.o'),'function-measure':str(measure),'libsodium.so.23':str(build/'sodium/usr/lib/x86_64-linux-gnu/libsodium.so.23'),'libc.so.6':'/lib/x86_64-linux-gnu/libc.so.6','ld-linux-x86-64.so.2':'/lib64/ld-linux-x86-64.so.2'})
 session=dict(image=str(image/'arch/x86/boot/bzImage'),files=files,controller='function-link',manager='manager.o',catalog='catalog-v0.json',measurement='plan.json',count_environment=dict(RT_LINK_COUNT_PLAN='/sample-plan.json',RT_LINK_COUNT_OBJECT='/observer.o'),memory_mib=2048,timeout_seconds=1200)
 (HERE/'session.json').write_text(json.dumps(session,indent=2)+'\n');packed(raw/'prepare.py.gz',Path(__file__).read_bytes())
 with(HERE/'host-preparation.csv').open('w')as f:w=csv.DictWriter(f,costs[0],lineterminator='\n');w.writeheader();w.writerows(costs)
 state.update(phase='prepared; actual counted preflight required',setup_ns=elapsed);STATE.write_text(json.dumps(state));print(json.dumps(state),flush=True)
if __name__=='__main__':main()
