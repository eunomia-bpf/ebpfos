"""Rebuild the three real leaves after the original producer retired its inputs."""
from pathlib import Path
import csv,gzip,hashlib,io,json,shlex,subprocess,sys,time,zipfile
ROOT=Path(__file__).resolve().parents[3];HERE=Path(__file__).resolve().parent
STATE=ROOT/'.build/wk-whole-kernel/named-file-costs-current.json'
state=json.loads(STATE.read_text());raw=Path(state['raw']);build=Path(state['build'])
assert state['phase']=='initial input retired; preparing own three-function rebuild'
begin=time.clock_gettime_ns(time.CLOCK_MONOTONIC_RAW)
revision=subprocess.check_output(['git','rev-parse','HEAD'],cwd=ROOT,text=True).strip()
def command(label,argv):
 argv=list(map(str,argv));start=time.clock_gettime_ns(time.CLOCK_MONOTONIC_RAW);p=subprocess.run(argv,capture_output=True,cwd=ROOT)
 (raw/(label+'.json.gz')).write_bytes(gzip.compress(json.dumps(dict(argv=argv,rc=p.returncode,elapsed_ns=time.clock_gettime_ns(time.CLOCK_MONOTONIC_RAW)-start)).encode()+b'\n'+p.stdout+p.stderr,mtime=0))
 if p.returncode:raise RuntimeError(label+': '+p.stderr.decode(errors='replace')[-1500:])
 return p.stdout
# Consume a committed relative tree, not concurrent edits or a stale header.
sources=build/'source';captured=[]
for name in subprocess.check_output(['git','ls-files','runtime','experiments/rt-live','tools/componentizer','tools/ownership'],text=True).splitlines():
 if Path(name).suffix not in ['.h','.cpp','.c']:continue
 data=subprocess.check_output(['git','show',revision+':'+name]);p=sources/name;p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(data);captured.append(name)
tools=build/'tools';tools.mkdir();used=[]
borrowed=ROOT/'.build/u-write-once-proof-20261018/runtime-tools'
for name in ['constant-text-variants','field-relocate-allocated','image-link-allocated','component-driver-current','prepare.so','field-tool-published','export-abi','register-entry-tested','entry-abi','entry-points-emitted','publication-current.so','library-audit-dispatch','wk-types.so','wk-storage.so','private-arguments','compiled-imports']:
 data=(borrowed/name).read_bytes();p=tools/name;p.write_bytes(data);p.chmod(0o755);used.append(dict(source=str(borrowed/name),destination=str(p.relative_to(build)),bytes=len(data),sha256=hashlib.sha256(data).hexdigest()))
flags=shlex.split(subprocess.check_output(['llvm-config-18','--cxxflags','--ldflags','--system-libs','--libs','core','passes','irreader','transformutils'],text=True))
command('current-argument-pass',['clang++-18',*flags,'-I'+str(ROOT/'kernel/tools/lib'),'-std=c++17','-O1','-fPIC','-shared',sources/'tools/componentizer/idioms/scalar_arg_packets.cpp','-l:libbpf.so.1','-lelf','-lz','-o',tools/'current-arguments.so'])
units=build/'named-units';units.mkdir();manifest=[];names=['read_null','write_full','write_null']
ledger=list(csv.DictReader(io.StringIO(gzip.decompress((ROOT/'results/wk-open-image-20261018T032107Z/functions.tsv.gz').read_bytes()).decode()),delimiter='\t'))
for name in names:
 row=next(r for r in ledger if r['function']==name);index=row['id']
 data=gzip.decompress((ROOT/'results/wk-open-image-20261018T032107Z/units'/(index+'.bc.gz')).read_bytes())
 source=units/(index+'-frozen.bc');source.write_bytes(data)
 command('arguments-'+name,['opt-18','-load-pass-plugin='+str(tools/'current-arguments.so'),'-passes=ebpfos-scalar-arg-packets,verify',source,'-o',units/(index+'.bc')])
 manifest.append(dict(id=int(index),function=name,module='drivers/char',status='retained',ir_sha256=hashlib.sha256((units/(index+'.bc')).read_bytes()).hexdigest()))
(build/'manifest.json.gz').write_bytes(gzip.compress(json.dumps(manifest).encode(),mtime=0))
(build/'authority.tsv').write_text('function\tbtf_id\toffset\tsize\n')
image=ROOT/'results/rt-file-growth-20261018-01/execution-image/bzImage';vmlinux=image.with_name('vmlinux')
command('prepare-three',['python3',ROOT/'tools/rt.py','compile','--manifest',build/'manifest.json.gz','--units',units,'--source-btf',Path('/workspaces/canonical/wk-live-20261017/runtime358/image/vmlinux'),'--image',vmlinux,'--native-set','/workspaces/canonical/wk-live-20261017/runtime358/selected-compiler-v2.def','--source-authority',build/'authority.tsv','--tools',tools,'--native-pass',tools/'wk-types.so','--storage-pass',tools/'wk-storage.so','--register-entry',tools/'register-entry-tested','--work',build/'entry-namebound','--out',raw/'entry-namebound','--module','drivers/char','--jobs','3','--discard-intermediates'])
records=json.loads((build/'entry-namebound/functions.json').read_text());assert len(records)==3 and all(r['status']=='emitted'for r in records),records
catalog=[]
for row in records:
 name=row['function']
 for key,suffix in [('object','.o'),('fields','.tsv')]:
  p=Path(row[key]);data=p.read_bytes();(build/(name+suffix)).write_bytes(data);used.append(dict(source=str(p),destination=name+suffix,bytes=len(data),sha256=hashlib.sha256(data).hexdigest()))
 catalog.append(dict(function=name,module='drivers/char',status='emitted',object='/'+name+'.o',fields='/'+name+'.tsv',site=row['site']))
(build/'catalog.json').write_text(json.dumps(catalog))
sdk=build/'sdk';sdk.mkdir()
with zipfile.ZipFile(ROOT/'results/wk-framework-task-resident-evolution-20261018T133223Z/replay-inputs.zip')as z:
 for name in ['field_authority.o','field_authority_load.o','libbpf.a']:(sdk/name).write_bytes(z.read('build/sdk/'+name))
sys.path.insert(0,str(ROOT));sys.path.insert(0,str(ROOT/'experiments/rt-live'))
from entry_build import build as build_runtime
from runtime.measure.measurement_build import build_measurement,build_count_observer
selection=build/'selection.json';selection.write_text(json.dumps(records))
build_runtime(selection,ROOT/'kernel',sdk/'libbpf.a',sdk/'field_authority.o',sdk/'field_authority_load.o',build/'runtime',raw/'runtime-build',source=sources/'experiments/rt-live',independent=True)
for src,dest in [('controller','function-link'),('function_entries.bpf.o','manager.o')]:
 data=(build/'runtime'/src).read_bytes();(build/dest).write_bytes(data)
(build/'function-link').chmod(0o755)
build_measurement(build,raw/'client-build',source=sources/'runtime/link/host');build_count_observer(build,raw/'observer-build',ROOT/'kernel',source=sources/'experiments/rt-live')
command('workload-build',['clang-18','-static','-O2','-Wall','-Wextra',HERE/'workload.c','-o',build/'workload'])
(build/'sample-plan.json').write_text(json.dumps([dict(function=name,slot=i,result_bits=64,scalar_differential=False)for i,name in enumerate(names)]))
plan=dict(functions=names,clock='CLOCK_MONOTONIC_RAW',rounds=4,samples=4,warmups=1,workloads=[dict(name=n,argv=['/workload',n,'@OUTPUT@'])for n in names+['dd']])
(build/'plan.json').write_text(json.dumps(plan,indent=2)+'\n');(HERE/'plan.json').write_bytes((build/'plan.json').read_bytes())
assert hashlib.sha256(image.read_bytes()).hexdigest()=='3d95e1249585bbca18e57c969cce8fa9687302404af4ab69c64b2ad4f2d15f2b'
files=['function-link','function-measure','manager.o','observer.o','workload','catalog.json','sample-plan.json','plan.json']+[n+s for n in names for s in ['.o','.tsv']]
session=dict(image=str(image),files={n:str(build/n)for n in files},controller='function-link',manager='manager.o',catalog='catalog.json',measurement='plan.json',count_environment=dict(RT_LINK_COUNT_PLAN='/sample-plan.json',RT_LINK_COUNT_OBJECT='/observer.o'),memory_mib=2048,timeout_seconds=300)
(HERE/'session.json').write_text(json.dumps(session,indent=2)+'\n')
with(HERE/'inputs.csv').open('w',newline='')as f:
 w=csv.DictWriter(f,fieldnames=list(used[0]),lineterminator='\n');w.writeheader();w.writerows(used)
elapsed=time.clock_gettime_ns(time.CLOCK_MONOTONIC_RAW)-begin
with(HERE/'preparation.csv').open('w',newline='')as f:
 w=csv.DictWriter(f,fieldnames=['source_units_reused','updated_argument_passes','derived_emissions','canonical_copies','KVM_calls','resume_setup_ns','clock'],lineterminator='\n');w.writeheader();w.writerow(dict(source_units_reused=3,updated_argument_passes=3,derived_emissions=3,canonical_copies=0,KVM_calls=0,resume_setup_ns=elapsed,clock='CLOCK_MONOTONIC_RAW'))
(raw/'resume-setup.json.gz').write_bytes(gzip.compress(json.dumps(dict(revision=revision,elapsed_ns=elapsed,clock='CLOCK_MONOTONIC_RAW',captured_sources=captured)).encode(),mtime=0))
state.update(image=str(image),phase='prepared own three real units; KVM pending',revision=revision);STATE.write_text(json.dumps(state));print(json.dumps(state),flush=True)
