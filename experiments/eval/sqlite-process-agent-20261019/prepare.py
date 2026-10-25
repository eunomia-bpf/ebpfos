"""Freeze a packaged per-process deployment decision before any new KVM price."""
from pathlib import Path
import argparse,csv,gzip,hashlib,json,os,subprocess,sys,time,zipfile
ROOT=Path(__file__).resolve().parents[3];HERE=Path(__file__).resolve().parent
SOURCE=HERE
sys.path.insert(0,str(ROOT));from runtime.measure.measurement import table
sys.path.insert(0,str(ROOT/'tools/eval/whole_image'));from publication import submit
STATE=ROOT/'.build/wk-whole-kernel/sqlite-process-agent-current.json'
def packed(p,v):p.write_bytes(gzip.compress(json.dumps(v).encode(),mtime=0))
def main():
 if STATE.exists():
  previous=json.loads(STATE.read_text());assert previous['phase']in{'host build failed before any KVM','input preparation;no KVM or application claim'}
  start=previous['started_monotonic_ns'];work=Path(previous['build']);raw=Path(previous['raw']);inputs=work/'inputs';source=work/'source'
  inputs.mkdir(exist_ok=True);source.mkdir(exist_ok=True)
  prior=raw/'build.json.gz'
  if prior.exists():prior.rename(raw/('build-attempt-'+str(len(list(raw.glob('build-attempt-*.json.gz'))))+'.json.gz'))
 else:
  start=time.monotonic_ns();name='wk-sqlite-process-agent-'+time.strftime('%Y%m%dT%H%M%SZ',time.gmtime());work=ROOT/'.build/wk-whole-kernel'/name;raw=ROOT/'results'/name;work.mkdir();raw.mkdir();inputs=work/'inputs';inputs.mkdir();source=work/'source';source.mkdir()
 scan_units=getattr(ARGS,'scan_units',8);lookup_units=getattr(ARGS,'lookup_units',100)
 state=dict(build=str(work),raw=str(raw),phase='input preparation;no KVM or application claim',started_monotonic_ns=start,scan_units=scan_units,lookup_units=lookup_units);STATE.write_text(json.dumps(state))
 archive=ROOT/'results/rt-sqlite-cli-20261019-01/inputs.zip';consumed=[]
 with zipfile.ZipFile(archive)as z:
  plan=json.loads(z.read(next(n for n in z.namelist()if n.endswith('/priced-1-plan/plan.json'))));files={}
  def restore(member,target):
   data=z.read(member);target.parent.mkdir(parents=True,exist_ok=True);target.write_bytes(data);mode=(z.getinfo(member).external_attr>>16)&0o777;target.chmod(mode or 0o644);consumed.append(dict(role='archived input',archive=str(archive),member=member,path=str(target),bytes=len(data),sha256=hashlib.sha256(data).hexdigest()));return target
  for guest,host in plan['files'].items():
   if guest=='sqlite-app':continue
   member=str(Path(host).relative_to(ROOT))if host.startswith(str(ROOT)+'/')else'external-inputs/'+guest
   if member not in z.namelist():
    matches=[n for n in z.namelist()if n.endswith('/'+guest)and'external-inputs/'in n];assert len(matches)==1,(guest,matches);member=matches[0]
   files[guest]=str(restore(member,inputs/guest))
  image_member=next(n for n in z.namelist()if n.endswith('/image-final/arch/x86/boot/bzImage'));image_data=z.read(image_member);image_hash=hashlib.sha256(image_data).hexdigest()
  # Borrow an identical expanded image if one survives. This retired derived
  # image has no canonical twin;restore it once,never copy a canonical image.
  choices=[Path(plan['image']),work/'restored-derived-image/bzImage'];same=[p for p in choices if p.is_file()and p.stat().st_size==len(image_data)and hashlib.sha256(p.read_bytes()).hexdigest()==image_hash]
  image=same[0]if same else restore(image_member,work/'restored-derived-image/bzImage')
  table(HERE,'image-reuse',[dict(image=str(image),sha256=image_hash,matching_existing_images=len(same),restored_retired_derived_image=int(not same),canonical_images_copied=0)])
  original=next(n for n in z.namelist()if n.endswith('source-snapshot/experiments/rt-live/sqlite-named/application.c'));restore(original,source/'experiments/rt-live/sqlite-named/rt_application.c')
  header=next(n for n in z.namelist()if n.endswith('/sqlite-named/sqlite3.h'));restore(header,inputs/'sqlite3.h')
  for version in ['original','eager']:
   catalog=json.loads(gzip.decompress((ROOT/f'results/rt-sqlite-named-20261019-01/{version}-current/prepared.json.gz').read_bytes()))
   for row in catalog:
    for key in ['object','fields']:
     member=str(Path(row[key]).relative_to(ROOT));row[key]=str(restore(member,inputs/version/Path(row[key]).name))
   packed(inputs/(version+'.json.gz'),catalog)
  observer=next(n for n in z.namelist()if n.endswith('/sqlite-named/observer-final.o'));restore(observer,inputs/'observer.o')
 # Current committed common API headers are a harness dependency,not an old
 # controller source identity. The ordinary manager shape check stays active.
 revision=subprocess.check_output(['git','rev-parse','HEAD'],cwd=ROOT,text=True).strip()
 for name in ['runtime/link/include/cooperative_views.h','runtime/link/include/view_channel.h','experiments/rt-live/task_view_trial.h','experiments/rt-live/task_views_client.h','experiments/rt-live/task_views.h','experiments/rt-live/function_views.h']:
  p=source/name;p.parent.mkdir(parents=True,exist_ok=True);data=subprocess.check_output(['git','show',revision+':'+name],cwd=ROOT);p.write_bytes(data);consumed.append(dict(role='committed common API header',archive=revision,member=name,path=str(p),bytes=len(data),sha256=hashlib.sha256(data).hexdigest()))
 # ELF linkage is ordinary host tooling;every candidate is still loaded and
 # checked by the public runtime in each compiled KVM arm.
 files['libelf.so.1']=str(Path('/lib/x86_64-linux-gnu/libelf.so.1').resolve());files['libzstd.so.1']=str(Path('/lib/x86_64-linux-gnu/libzstd.so.1').resolve());binary=work/'agent'
 argv=['clang-18','-O2','-std=gnu11',f'-DWK_SQLITE_SCAN_UNITS={scan_units}',f'-DWK_SQLITE_LOOKUP_UNITS={lookup_units}',str(SOURCE/'agent.c'),'-I'+str(source/'experiments/rt-live/sqlite-named'),'-I'+str(inputs),'-I'+str(ROOT/'kernel/tools/lib'),'-I'+str(ROOT/'kernel/tools/include'),'-L'+str(inputs),'-l:libsqlite3.so.0',str(ROOT/'kernel/tools/lib/bpf/libbpf.a'),'-lelf','-lz','-lm','-lpthread','-ldl','-Wl,--dynamic-linker=/ld.so','-Wl,-rpath,/','-o',str(binary)]
 result=subprocess.run(argv,cwd=ROOT,capture_output=True);packed(raw/'build.json.gz',dict(argv=argv,rc=result.returncode,stdout=result.stdout.decode(errors='replace'),stderr=result.stderr.decode(errors='replace')))
 if result.returncode:
  state.update(phase='host build failed before any KVM',rc=result.returncode);STATE.write_text(json.dumps(state));raise RuntimeError(result.stderr.decode(errors='replace')[-4000:])
 files['sqlite-app']=str(binary);prep=time.monotonic_ns()-start
 frozen=dict(qualification_blocks=32,future_pairs_per_arm=10000,minimum_gain_percent=5,minimum_wins=24,reference='faster paired native/unchanged/uniform-eager;reverse placement retained',charge='measured current input restoration+host build plus guest qualification;historical source/compiler/kernel anduntimed reasoning excluded',prep_ns=prep,clock='CLOCK_MONOTONIC_RAW',replications=3,counted_pilot_blocks=1,counted_pilot_future_pairs=8,cpus=4,memory_mib=4096,instruction_limit=1000000,inherited_subprogram_limit=2048,upstream_subprogram_limit=256,image_sha256=image_hash,proposal='reuse source-derived eager mmap version for scan group,unchanged version for lookup group;deployment choice,not a new source proposal')
 frozen.update(scan_units=scan_units,lookup_units=lookup_units)
 (HERE/'plan.json').write_text(json.dumps(frozen,indent=2)+'\n');packed(raw/'frozen-plan.json.gz',frozen);table(HERE,'inputs',consumed);table(HERE,'progress',[dict(stage='plan frozen;new KVM pricing pending',new_KVM_calls=0,new_linked_names=0)])
 state.update(phase='prepared;plan frozen before new KVM',files=files,image=str(image),prep_ns=prep,original=str(inputs/'original.json.gz'),eager=str(inputs/'eager.json.gz'),observer=str(inputs/'observer.o'),header_revision=revision);STATE.write_text(json.dumps(state));packed(raw/'setup.json.gz',state)
 (HERE/'analysis.md').write_text('# Packaged per-process SQLite: deployment decision pending\n\nRaw:`'+str(raw.relative_to(ROOT))+'/`. The fixed [plan](plan.json) reuses RT\'s real source-derived mmap versions through the public runtime. An agent offers eager mapping to the scan group andunchanged mapping to the lookup group;native Linux andall uniform policies are priced before a keep/rollback decision and10,000 actual future job pairs. Three probe-free native/compiled pairs andone separate counted pilot are predeclared. No new source target orlinked name isclaimed.\n\nThe unmodified packaged SQLite CLI andshared immutable RAM database retain RT\'s eight fresh scan connections and100 fresh indexed connections. This differs fromWK\'s serial global trial andits one-connection indexed control. Every stdout/query result,ordinary-loop byte anddatabase hash ischecked. Complete application pairs,128-cycle ordinary mmap/read/munmap windows,andcooperative selection API walls use CLOCK_MONOTONIC_RAW in separate scopes. Selection isat worker idle boundaries;no isolated binding price,whole-machine pause,arbitrary-stack switch orindependent mutable allocator isclaimed.\n\n[Image reuse](image-reuse.csv) borrows any surviving exact image;otherwise it restores the uniquely retired derived3MB image fromRT\'s archive,withno canonical image/BTF/IR copy. Existing real callee/native boundary contracts andverifier checks remain;4CPUs/4GiB,unchanged1M budget,inherited2048subprogram cap versusupstream256. Current common API headers are pinned separately fromretained runtime bytes ([inputs](inputs.csv)). Source equivalence/all-eBPF closure remain unproved.\n\nKnown preparation charges measured current restoration andhost compilation. Historical source/compiler/kernel construction,untimed reasoning andarchive intake before this script remain unamortized;guest qualification isadded before decision. Full runtime/KVM/transport walls are reported separately after execution,not promoted toisolated switching cost ornet profit. All three future populations run regardless ofkeep. The ongoing whole-image controller isuntouched. No application result isclaimed before real KVM readback.\n')
 p=HERE/'analysis.md';p.write_text(p.read_text().replace("RT's eight fresh scan connections and100 fresh indexed connections",f'the fixed {scan_units} fresh scan connections and{lookup_units} fresh indexed connections').replace("RT’s eight fresh scan connections and100 fresh indexed connections",f'the fixed {scan_units} fresh scan connections and{lookup_units} fresh indexed connections'))
 submit(ROOT,[str(p.relative_to(ROOT))for p in HERE.iterdir()if p.is_file()],note='WK freezes packaged per-process agent deployment onexisting checked mmap bodies;32pairs,5%/24wins,10000actual future pairs,three replicas andseparate counted pilot. Application/ordinary/API scopes distinct;no newtarget/name orcanonical copy. Pricing pending.')
 print(json.dumps(state),flush=True)
if __name__=='__main__':
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('--directory',type=Path,default=HERE);p.add_argument('--state',type=Path,default=STATE);p.add_argument('--scan-units',type=int,default=8);p.add_argument('--lookup-units',type=int,default=100);ARGS=p.parse_args();HERE=ARGS.directory.resolve();STATE=ARGS.state.resolve()
 if ARGS.scan_units<=0 or ARGS.lookup_units<=0:p.error('both populations must be nonempty')
 main()
