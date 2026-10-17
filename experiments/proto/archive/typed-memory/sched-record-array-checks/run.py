#!/usr/bin/env python3
"""Check fixed record arrays at actual scalar and lowered memory uses."""
import argparse,csv,gzip,hashlib,json,os,shlex,shutil,subprocess,sys,zipfile
from concurrent.futures import ThreadPoolExecutor,as_completed
from pathlib import Path
HERE=Path(__file__).resolve().parent;ROOT=next(p for p in HERE.parents if (p / 'AGENTS.md').is_file())
BASE=ROOT/'results/wk-sched-compiler-refresh-20261016T062409Z/sched'
sys.path.insert(0,str(ROOT/'experiments/wk-whole-kernel'))
import run as wk
from hub_sources import snapshot
from cache import Cache
from native_dependencies import available_compiled_members
p=argparse.ArgumentParser();p.add_argument('--out',type=Path,required=True)
p.add_argument('--stage',choices=['build','shape','prepare','authority','load'],required=True)
p.add_argument('--arm',choices=['before','after'],default='after');p.add_argument('--jobs',type=int,default=4);a=p.parse_args()
raw=a.out.resolve();work=raw/'work';work.mkdir(parents=True,exist_ok=True);out=raw/a.arm
read=lambda p:json.load(gzip.open(p,'rt'))
def pack(p,value):
 p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(gzip.compress(value if isinstance(value,bytes) else json.dumps(value,sort_keys=True).encode(),mtime=0))
identity=read(BASE/'identity.json.gz');image=Path(identity['kernel_build']);wk.KERNEL_BUILD=image;wk.BPF_CPU='v4'
native=gzip.decompress((BASE/'preparation-native.def.gz').read_bytes())
assert hashlib.sha256(native).hexdigest()==identity['input']['preparation_native_set']
if not (work/'native.def').exists():(work/'native.def').write_bytes(native)
assert (work/'native.def').read_bytes()==native
env=dict(wk.environment(),EBPFOS_NATIVE_SET=str(work/'native.def'),PX2_PERCPU_CHECK_MODE='payload')
def command(label,argv):
 argv=list(map(str,argv));r=subprocess.run(argv,env=env,capture_output=True)
 pack(raw/(label+'.gz'),json.dumps(dict(argv=argv,rc=r.returncode)).encode()+b'\n'+r.stdout+r.stderr)
 r.check_returncode();return r.stdout
old={r['function']:r for r in csv.DictReader((HERE / '../sched-cpu-offset-checks/functions.csv').open())}
typed_entries={r['function'] for r in csv.DictReader((HERE / '../sched-typed-entry-checks/selected.csv').open())}
rows=[]
for line in gzip.open(BASE/'per-function.jsonl.gz','rt'):
 r=json.loads(line)
 if r['function'] in old:rows.append({k:r[k] for k in ['id','function','compiled']})
assert len(rows)==827;compiled=[r for r in rows if r['compiled']];assert len(compiled)==778
# The C++ composition specifies order. Python only builds and runs it.
plugins=[('integer-array','sched-explicit-checks/shape.cpp'),('global-word','sched-global-word-checks/word.cpp'),('operand','sched-percpu-operand-checks/check.cpp'),('atomic','sched-atomic-word-checks/check.cpp'),('percpu-array','sched-percpu-array-checks/check.cpp'),('terminal-array','sched-array-terminal-checks/check.cpp'),('loaded-word','sched-loaded-word-checks/check.cpp'),('compose','sched-composed-checks/compose.cpp'),('record-word','sched-record-word-checks/check.cpp'),('memory-null','sched-memory-use-null-checks/check.cpp'),('structure-word','sched-structure-word-checks/check.cpp'),('cpu-offset','sched-cpu-offset-checks/check.cpp'),('record-array','sched-record-array-checks/check.cpp')]
plugin_args=['-load-pass-plugin='+str(work/(n+'.so')) for n,_ in plugins]
if a.stage=='build':
 frozen=snapshot(ROOT,identity['git'],store=work/'sources')
 flags=shlex.split(subprocess.check_output(['llvm-config-18','--cxxflags','--ldflags','--libs','core','passes','analysis','transformutils','object'],text=True))
 def build(pair):
  name,source=pair
  if (work/(name+'.so')).exists() and (work/(name+'.so')).stat().st_mtime_ns>(HERE.parent/source).stat().st_mtime_ns:return
  command('build-'+name,['clang++-18','-O2','-shared','-fPIC',*flags,'-std=c++17','-I'+str(frozen.root),'-I'+str(ROOT/'kernel/tools/lib'),'-I'+str(ROOT/'kernel/tools/include'),HERE.parent/source,'-l:libbpf.so.1','-lelf','-lz','-lzstd','-o',work/(name+'.so')])
 with ThreadPoolExecutor(max_workers=2) as pool:
  for f in as_completed([pool.submit(build,pair) for pair in plugins]):f.result()
 cache=Cache(ROOT/'results/wk-cache',raw)
 flags=shlex.split(subprocess.check_output(['llvm-config-18','--cxxflags','--ldflags','--libs','core','irreader','bitwriter'],text=True))
 command('typed-entry-build',['clang++-18','-O2',*flags,'-std=c++17','-I'+str(frozen.root),'-I'+str(ROOT/'kernel/tools/lib'),'-I'+str(ROOT/'kernel/tools/include'),HERE / '../sched-typed-entry-checks/shape.cpp','-l:libbpf.so.1','-lelf','-lz','-lzstd','-o',work/'typed-entry'])
 for name in ['loader','driver','linker','field-tool']:
  blob=cache.read_blob(identity['compiler'][name]);assert hashlib.sha256(blob).hexdigest()==identity['compiler'][name]
  (work/name).write_bytes(blob);(work/name).chmod(0o755)
 cache.close();pack(raw/'identity.json.gz',dict(baseline=str(BASE),frozen=identity,prototype_sources={source:hashlib.sha256((HERE.parent/source).read_bytes()).hexdigest() for _,source in plugins}))
elif a.stage=='shape':
 def one(row):
  index=str(row['id']);receipt=raw/'rows'/(index+'.json.gz')
  if receipt.exists():return
  folder=work/'shape'/index;folder.mkdir(parents=True,exist_ok=True)
  with zipfile.ZipFile(BASE/'module-sources.zip') as z:source=gzip.decompress(z.read('units/'+index+'.bc.gz'))
  (folder/'original.bc').write_bytes(source)
  control=command('control-shape/'+index,['opt-18',*plugin_args,'-passes=proto-cpu-offset-checks,proto-scheduler-check-composition,proto-record-word-checks,proto-memory-use-null-checks,proto-structure-word-checks,verify',folder/'original.bc','-o',folder/'before.bc'])
  pack(raw/'before-units'/(index+'.bc.gz'),(folder/'before.bc').read_bytes())
  log=command('shape/'+index,['opt-18',*plugin_args,'-passes=proto-record-array-checks,verify',folder/'original.bc','-o',folder/'selected.bc'])
  ds=[json.loads(l) for l in log.splitlines() if l.startswith(b'{')];assert len(ds)==1
  before=[json.loads(l) for l in control.splitlines() if l.startswith(b'{')];assert len(before)==11
  d=ds[0];d['changed']=bool(d['checks']);d['before_rules']=before
  if d['changed']:
   composed=command('after-shape/'+index,['opt-18',*plugin_args,'-passes=proto-cpu-offset-checks,proto-scheduler-check-composition,proto-record-word-checks,proto-memory-use-null-checks,proto-structure-word-checks,verify',folder/'selected.bc','-o',folder/'after.bc'])
   d['after_rules']=[json.loads(l) for l in composed.splitlines() if l.startswith(b'{')];assert len(d['after_rules'])==11
   pack(raw/'selected-units'/(index+'.bc.gz'),(folder/'selected.bc').read_bytes())
   pack(raw/'units'/(index+'.bc.gz'),(folder/'after.bc').read_bytes())
  pack(receipt,dict(id=row['id'],function=row['function'],**d));shutil.rmtree(folder)
 with ThreadPoolExecutor(max_workers=a.jobs) as pool:
  for n,f in enumerate(as_completed([pool.submit(one,r) for r in compiled]),1):
   f.result()
   if n%100==0:print('scanned',n,'/778',flush=True)
elif a.stage=='prepare':
 changed={read(p)['function'] for p in (raw/'rows').glob('*') if read(p)['changed']};assert changed
 inventory=list(csv.DictReader(gzip.open(BASE/'functions.tsv.gz','rt'),delimiter='\t'))
 graph={r['function']:r for r in inventory};ids={r['function']:r['id'] for r in inventory}
 graph.update({r['function']:r for r in csv.DictReader(gzip.open(BASE/'source-functions.tsv.gz','rt'),delimiter='\t')})
 by_id={r['id']:r for r in rows};affected=[]
 for row in compiled:
  available=available_compiled_members(row['function'],graph,by_id)
  if changed&available:affected.append((row,available))
 selection=dict(changed=sorted(changed),affected=[r['id'] for r,m in affected])
 if (raw/'affected.json.gz').exists():assert read(raw/'affected.json.gz')==selection
 else:pack(raw/'affected.json.gz',selection)
 def one(pair):
  row,available=pair;index=str(row['id']);receipt=out/'preparation'/(index+'.json.gz')
  if receipt.exists():return
  folder=work/a.arm/index;folder.mkdir(parents=True,exist_ok=True)
  for name in available:
   transformed=raw/'units'/(str(ids[name])+'.bc.gz')
   blob=transformed.read_bytes() if a.arm=='after' and transformed.exists() else (raw/'before-units'/(str(ids[name])+'.bc.gz')).read_bytes()
   (folder/(str(ids[name])+'.bc')).write_bytes(gzip.decompress(blob))
  (folder/'members').write_text('\n'.join(sorted(available))+'\n');(folder/'units.tsv').write_text('function\tunit\n'+''.join(n+'\t'+str(folder/(str(ids[n])+'.bc'))+'\n' for n in sorted(available)))
  result=dict(id=row['id'],function=row['function'],members=sorted(available))
  try:
   command(a.arm+'/link/'+index,[work/'linker','--compiled-units','--units',folder/'units.tsv','--members',folder/'members','--entry',row['function'],'--out',folder/'source.bc','--graph',folder/'graph.tsv'])
   source=folder/'source.bc'
   if row['function'] in typed_entries:
    description=command(a.arm+'/typed-entry/'+index,[work/'typed-entry',source,row['function'],image/'vmlinux',folder/'typed.bc']);pack(out/'contracts'/(index+'.json.gz'),json.loads(description));source=folder/'typed.bc'
   driver_btf=image/'vmlinux' if row['function'] in typed_entries else wk.CANONICAL/'vmlinux.btf'
   command(a.arm+'/driver/'+index,[work/'driver','--input',source,'--entry',row['function'],'--btf',driver_btf,'--out',folder/'driver.bc'])
   pack(out/'driver-ir'/(index+'.bc.gz'),(folder/'driver.bc').read_bytes())
   command(a.arm+'/emit/'+index,['llc-18','-mtriple=bpf','-mcpu=v4','-filetype=obj',folder/'driver.bc','-o',folder/'program.o'])
   blob=(folder/'program.o').read_bytes();digest=hashlib.sha256(blob).hexdigest()
   # Record raw identity; LLVM may reorder BTF IDs for identical driver IR.
   # The paired before arm still gets a fresh ordinary load.
   if a.arm=='before':result['previous_comparison']='fresh control retains all prior checks and typed-entry formals'
   symbols=subprocess.check_output(['llvm-readelf-18','--symbols','--wide',folder/'program.o'],text=True)
   count=sum(len(s.split())>=8 and s.split()[3]=='FUNC' and s.split()[6]!='UND' for s in symbols.splitlines());assert count<=256
   result.update(rc=0,elf_functions=count,sha256=digest,frozen_inputs=a.arm=='before');pack(out/'load-objects'/(index+'.o.gz'),blob)
   shutil.rmtree(folder)
  except subprocess.CalledProcessError as e:result.update(rc=e.returncode,cause=(e.stderr or e.stdout or b'preparation refused').decode(errors='replace').strip().split('\n')[-1])
  pack(receipt,result)
 with ThreadPoolExecutor(max_workers=a.jobs) as pool:
  for n,f in enumerate(as_completed([pool.submit(one,pair) for pair in affected]),1):
   f.result()
   if n%25==0:print(a.arm,'prepared',n,'/',len(affected),flush=True)
 print('changed',len(changed),'affected',len(affected),flush=True)
elif a.stage=='authority':
 folder=work/'authority';folder.mkdir(exist_ok=True)
 unit=folder/'after.bc';unit.write_bytes(gzip.decompress((raw/'before-units/4110.bc.gz').read_bytes()))
 command('authority-compiler',[work/'field-tool','--input',unit,'--btf',image/'vmlinux','--table',folder/'scalar.tsv','--report',folder/'sites.tsv','--load-table',folder/'fields.tsv'])
 base=gzip.decompress((BASE/'field-authority.tsv.gz').read_bytes()).decode().splitlines()
 derived=(folder/'fields.tsv').read_text().splitlines();assert base[0]==derived[0]
 for name in ['scalar','sites','fields']:pack(raw/'authority'/(name+'.tsv.gz'),(folder/(name+'.tsv')).read_bytes())
 extra=sorted(set(derived[1:])-set(base[1:]));assert len(extra)==10
 pack(raw/'authority/delta.json.gz',dict(added=extra,removed=[]))
 pack(raw/'common-field-authority.tsv.gz',('\n'.join([*base,*extra])+'\n').encode())
elif a.stage=='load':
 assert (raw/'common-field-authority.tsv.gz').exists(), 'derive actual prior per-CPU instruction writes before loading'
 (out/'field-authority.tsv.gz').write_bytes((raw/'common-field-authority.tsv.gz').read_bytes())
 ready=sorted(int(p.name.split('.')[0]) for p in (out/'load-objects').glob('*.o.gz'))
 for first in range(0,len(ready),64):
  group=first//64
  if (out/'kvm'/(str(group)+'.tar.gz')).exists():continue
  done=wk.guest(work,out,ready[first:first+64],group,4);assert set(done)==set(ready[first:first+64]);print(a.arm,'KVM',group+1,'/',(len(ready)+63)//64,flush=True)
print(a.stage,a.arm,'complete',flush=True)
