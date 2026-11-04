"""Prepare a new read-only private-mapping policy and an unchanged Git CLI."""
from pathlib import Path
import csv,gzip,hashlib,importlib.util,json,os,random,shlex,subprocess,sys,tarfile,time,zipfile
ROOT=Path(__file__).resolve().parents[3];HERE=Path(__file__).resolve().parent
STATE=ROOT/'.build/wk-whole-kernel/git-mmap-agent-current.json'
sys.path[:0]=[str(ROOT),str(ROOT/'tools/eval/whole_image')]
from runtime.measure.measurement import table
from runtime.measure.measurement_build import build_measurement
from publication import submit

def main():
 s=json.loads(STATE.read_text());work,raw=Path(s['build']),Path(s['raw']);commands=[]
 def command(name,args,**kwargs):
  args=list(map(str,args));start=time.monotonic_ns();p=subprocess.run(args,capture_output=True,**kwargs)
  record=dict(argv=args,rc=p.returncode,elapsed_ns=time.monotonic_ns()-start)
  destination=raw/(name+'.json.gz');attempt=1
  while destination.exists():attempt+=1;destination=raw/(name+'-'+str(attempt)+'.json.gz')
  destination.write_bytes(gzip.compress(json.dumps(record).encode()+b'\n'+p.stdout+p.stderr,mtime=0));commands.append(dict(name=name,**record))
  if p.returncode:raise RuntimeError(name+': '+p.stderr.decode(errors='replace')[-1600:])
  return p
 archive=ROOT/'results/rt-sqlite-named-20261019-01/inputs.zip'
 files={};catalogs=[]
 with zipfile.ZipFile(archive)as z:
  for v,label in enumerate(['original-current','eager-current']):
   member=next(n for n in z.namelist()if '/'+label+'/entry/1/component/component-final.bc'in n)
   (work/f'v{v}.bc').write_bytes(z.read(member))
   manifest=json.loads(z.read(next(n for n in z.namelist()if n.endswith('/'+label+'/entry/functions.json'))));assert len(manifest)==1
   row=manifest[0];fields=work/f'v{v}.tsv';fields.write_bytes(z.read(str(Path(row['fields']).relative_to(ROOT))))
   catalogs.append(row);files[fields.name]=str(fields)
  image_member=next(n for n in z.namelist()if n.endswith('/image-final/arch/x86/boot/bzImage'))
  # This is RT's retired derived image,not a canonical image. Borrow an exact
  # expanded twin when present;otherwise restore only this three-MB derivative.
  data=z.read(image_member);pin=hashlib.sha256(data).hexdigest();original=ROOT/image_member
  if original.is_file()and hashlib.sha256(original.read_bytes()).hexdigest()==pin:image=original
  else:image=work/'derived-bzImage';image.write_bytes(data)
 flags=shlex.split(subprocess.check_output(['llvm-config-18','--cxxflags','--ldflags','--system-libs','--libs','core','irreader','bitwriter'],text=True))
 command('proposal-build',['clang++-18','-O2',HERE/'propose.cpp',*flags,'-o',work/'propose'])
 command('proposal',[work/'propose',work/'v1.bc',work/'proposal.bc'])
 codegen=ROOT/'.build/wk-whole-kernel/wk-open-image-20261019T033119Z/bpf-codegen'
 for v,source in [(0,work/'v0.bc'),(1,work/'proposal.bc')]:
  command('codegen-'+str(v),[codegen,source,'-o',work/f'v{v}.o'])
  catalogs[v].update(object=f'/v{v}.o',fields=f'/v{v}.tsv')
  if v:catalogs[v]['source']=str(HERE/'policy.c')
  path=work/f'catalog-v{v}.json';path.write_text(json.dumps([catalogs[v]]));files[path.name]=str(path);files[f'v{v}.o']=str(work/f'v{v}.o')
 # The real common runtime is rebuilt with its current map-ID exporter,not an
 # alternate linker/interpreter. The retained original managers stay paired.
 spec=importlib.util.spec_from_file_location('matching_controller',ROOT/'experiments/eval/accounting-python-agent-20261019/repair_controller.py');module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module)
 controller=module.rebuild_controller(work,raw)
 measurement=build_measurement(work/'measurement',raw/'measurement-build')
 command('mapping-client',['clang-18','-static','-O2','-Wall','-Wextra',HERE/'application.c','-o',work/'mapping-cost'])
 repository=work/'repository';repository.mkdir();env=dict(os.environ,GIT_CONFIG_NOSYSTEM='1',GIT_CONFIG_GLOBAL='/dev/null')
 command('git-init',['git','init','-q',repository],env=env)
 # Generated data only;no source checkout,canonical IR,image orBTF iscopied.
 rng=random.Random(19700419);alphabet=b'abcdefghijklmnopqrstuvwxyz0123456789'
 for i in range(128):
  lines=[]
  for j in range(4096):
   row=bytearray(alphabet[rng.randrange(len(alphabet))]for _ in range(127))
   if j%64==0:row[:9]=b'WK_NEEDLE'
   lines.append(bytes(row)+b'\n')
  (repository/f'f{i:03d}.txt').write_bytes(b''.join(lines))
 command('git-add',['git','-C',repository,'add','--all'],env=env)
 command('git-commit',['git','-C',repository,'-c','user.name=fixture','-c','user.email=fixture@example.invalid','commit','-qm','generated immutable fixture'],env=dict(env,GIT_AUTHOR_DATE='2000-01-01T00:00:00Z',GIT_COMMITTER_DATE='2000-01-01T00:00:00Z'))
 command('git-pack',['git','-C',repository,'repack','-ad'],env=env)
 expected=command('git-expected',['git','--git-dir='+str(repository/'.git'),'-c','grep.threads=1','grep','-c','--no-color','WK_NEEDLE','HEAD'],env=env).stdout
 assert len(expected.splitlines())==128 and all(line.endswith(b':64')for line in expected.splitlines())
 (raw/'expected-git-output.gz').write_bytes(gzip.compress(expected,mtime=0))
 fixture=work/'fixture.tar.gz'
 with tarfile.open(fixture,'w:gz')as t:
  for path in sorted((repository/'.git').rglob('*')):
   if path.is_file()and path.name not in ['index','COMMIT_EDITMSG']and 'hooks'not in path.parts and 'logs'not in path.parts:t.add(path,arcname=str(Path('fixture.git')/path.relative_to(repository/'.git')))
 # Staging stays flat. Unpack generated data before the common measurement
 # driver;this bootstrap is included inhost study cost,not a job speedup.
 bootstrap=work/'bootstrap.sh';bootstrap.write_text('#!/bin/sh\n/bin/busybox tar -xzf /fixture.tar.gz -C /\nexec /function-measure-real "$@"\n');bootstrap.chmod(0o755)
 files.update({'function-measure':str(bootstrap),'function-measure-real':str(measurement),'mapping-cost':str(work/'mapping-cost'),
  'function-link':str(controller/'controller'),'manager.o':str(controller/'function_entries.bpf.o'),'task-manager.o':str(controller/'task_views.bpf.o'),
  'observer.o':str(ROOT/'.build/rt-distinct-components-image-20261018-01/groups-demo/observer.o'),'git':'/usr/bin/git','strace':'/usr/bin/strace','ld.so':'/lib64/ld-linux-x86-64.so.2','fixture.tar.gz':str(fixture)})
 dependencies=set()
 for binary in ['/usr/bin/git','/usr/bin/strace']:
  for line in command('ldd-'+Path(binary).name,['ldd',binary]).stdout.decode().splitlines():
   for item in line.split():
    if item.startswith('/')and Path(item).is_file():dependencies.add(Path(item))
 for p in dependencies:files[p.name]=str(p)
 mapping=work/'mapping-data';mapping.write_bytes(b'A'*65536);files[mapping.name]=str(mapping)
 sample=work/'sample-plan.json';sample.write_text(json.dumps([dict(function='__x64_sys_mmap',slot=0,result_bits=64,scalar_differential=False)]));files[sample.name]=str(sample)
 prep=time.monotonic_ns()-s['started_monotonic_ns'];known=work/'known-cost.ns';known.write_text(str(prep));files[known.name]=str(known)
 git=['/ld.so','--library-path','/','/git','--git-dir=/fixture.git','-c','grep.threads=1','grep','-c','--no-color','WK_NEEDLE','HEAD']
 plan=dict(scope='task',native_peer=True,resident_versions=True,functions=['__x64_sys_mmap'],clock='CLOCK_MONOTONIC',rounds=4,samples=8,warmups=1,reverse_rounds=True,
  phases=[dict(name='native'),dict(name='original',catalog='/catalog-v0.json'),dict(name='native'),dict(name='proposal',catalog='/catalog-v1.json'),dict(name='native')],
  workloads=[dict(name='git-grep',argv=git),dict(name='mapping-cost',argv=['/mapping-cost'])],
  evolution=dict(proposal='proposal',reference='original',workload='git-grep',future_jobs=256,minimum_gain=.05,minimum_win_fraction=.75,known_cost_file='/known-cost.ns'))
 pp=work/'plan.json';pp.write_text(json.dumps(plan));files[pp.name]=str(pp)
 session=dict(image=str(image),files=files,controller='function-link',manager='manager.o',task_manager='task-manager.o',catalog='catalog-v0.json',measurement='plan.json',count_environment=dict(RT_LINK_COUNT_PLAN='/sample-plan.json',RT_LINK_COUNT_OBJECT='/observer.o'),memory_mib=4096,timeout_seconds=1800)
 (HERE/'plan.json').write_text(json.dumps(plan,indent=2)+'\n');(HERE/'session.json').write_text(json.dumps(session,indent=2)+'\n')
 table(HERE,'preparation',[dict(elapsed_ns=prep,clock='CLOCK_MONOTONIC',scope='whole current source proposal/fixture/runtime preparation fromfirststate;historical construction/prior research excluded unamortized',image_sha256=pin,canonical_inputs_copied=0,new_source_function_targets=0)])
 table(HERE,'inputs',[dict(name=n,path=p,bytes=Path(p).stat().st_size)for n,p in files.items()])
 s.pop('error',None);s.update(phase='prepared;real counted KVM pending',rc=0,preparation_ns=prep,image=str(image),expected_output_sha256=hashlib.sha256(expected).hexdigest());STATE.write_text(json.dumps(s));(raw/'setup.json.gz').write_bytes(gzip.compress(json.dumps(s).encode(),mtime=0))
 submit(ROOT,[p for p in HERE.iterdir()if p.is_file()],note='WK Git private-read mapping proposal compiled throughordinary LLVM/backend;real counted admission/engagement stillpending. Fixed64MiB generatedrepo/GitCLI,threeprices/256future,all current preparation charged. Realhelpers/nativecontracts retained;no newfunctiontarget/name.')
 print(json.dumps(s),flush=True)

if __name__=='__main__':
 try:main()
 except Exception as error:
  s=json.loads(STATE.read_text());s.update(phase='host preparation refused;no new KVM credit',error=repr(error),rc=1);STATE.write_text(json.dumps(s));raw=Path(s['raw']);(raw/'prepare-failure.json.gz').write_bytes(gzip.compress(json.dumps(s).encode(),mtime=0))
  with(HERE/'analysis.md').open('a')as f:f.write('\nActual host preparation stop: `'+repr(error).replace('`','')+'`. No admission/application/keep credit.\n')
  table(HERE,'progress',[dict(stage=s['phase'],actual_KVM_boots=0,error=repr(error),new_linked_names=0)])
  submit(ROOT,[p for p in HERE.iterdir()if p.is_file()]);raise
