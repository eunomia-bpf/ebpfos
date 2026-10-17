#!/usr/bin/env python3
"""Scan the scheduler cut; check loaded one-word object addresses."""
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
p.add_argument('--stage',choices=['build','shape','prepare','load'],required=True)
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
env=dict(wk.environment(),EBPFOS_NATIVE_SET=str(work/'native.def'))
def command(label,argv):
 argv=list(map(str,argv));r=subprocess.run(argv,env=env,capture_output=True)
 pack(raw/(label+'.gz'),json.dumps(dict(argv=argv,rc=r.returncode)).encode()+b'\n'+r.stdout+r.stderr)
 r.check_returncode();return r.stdout
old={r['function']:r for r in csv.DictReader((HERE / '../sched-matched-proof-checks/functions.csv').open())}
rows=[]
for line in gzip.open(BASE/'per-function.jsonl.gz','rt'):
 r=json.loads(line)
 if r['function'] in old:rows.append({k:r[k] for k in ['id','function','compiled']})
assert len(rows)==827;compiled=[r for r in rows if r['compiled']];assert len(compiled)==778
if a.stage=='build':
 frozen=snapshot(ROOT,identity['git'],store=work/'sources')
 flags=shlex.split(subprocess.check_output(['llvm-config-18','--cxxflags','--ldflags','--libs','core','passes','analysis','transformutils','object'],text=True))
 command('build',['clang++-18','-O2','-shared','-fPIC',*flags,'-std=c++17','-I'+str(frozen.root),'-I'+str(ROOT/'kernel/tools/lib'),'-I'+str(ROOT/'kernel/tools/include'),HERE/'check.cpp','-l:libbpf.so.1','-lelf','-lz','-lzstd','-o',work/'checks.so'])
 command('array-build',['clang++-18','-O2','-shared','-fPIC',*flags,'-std=c++17','-I'+str(frozen.root),'-I'+str(ROOT/'kernel/tools/lib'),'-I'+str(ROOT/'kernel/tools/include'),HERE / '../sched-array-terminal-checks/check.cpp','-l:libbpf.so.1','-lelf','-lz','-lzstd','-o',work/'arrays.so'])
 cache=Cache(ROOT/'results/wk-cache',raw)
 for name in ['loader','driver','linker','field-tool']:
  blob=cache.read_blob(identity['compiler'][name]);assert hashlib.sha256(blob).hexdigest()==identity['compiler'][name]
  (work/name).write_bytes(blob);(work/name).chmod(0o755)
 cache.close();pack(raw/'identity.json.gz',dict(baseline=str(BASE),frozen=identity,prototype_sha256=hashlib.sha256((HERE/'check.cpp').read_bytes()).hexdigest()))
elif a.stage=='shape':
 def one(row):
  index=str(row['id']);receipt=raw/'rows'/(index+'.json.gz')
  if receipt.exists():return
  folder=work/'shape'/index;folder.mkdir(parents=True,exist_ok=True)
  with zipfile.ZipFile(BASE/'module-sources.zip') as z:source=gzip.decompress(z.read('units/'+index+'.bc.gz'))
  (folder/'original.bc').write_bytes(source)
  command('array-shape/'+index,['opt-18','-load-pass-plugin='+str(work/'arrays.so'),'-passes=proto-terminal-array-checks,verify',folder/'original.bc','-o',folder/'before.bc'])
  # Retain extracted scheduler controls only, never the canonical module.
  pack(raw/'before-units'/(index+'.bc.gz'),(folder/'before.bc').read_bytes())
  log=command('shape/'+index,['opt-18','-load-pass-plugin='+str(work/'checks.so'),'-passes=proto-loaded-word-checks,verify',folder/'before.bc','-o',folder/'after.bc'])
  ds=[json.loads(l) for l in log.splitlines() if l.startswith(b'{')];assert len(ds)==1;d=ds[0]
  if d['word_checks']:pack(raw/'units'/(index+'.bc.gz'),(folder/'after.bc').read_bytes())
  pack(receipt,dict(id=row['id'],function=row['function'],**d));shutil.rmtree(folder)
 with ThreadPoolExecutor(max_workers=a.jobs) as pool:
  for n,f in enumerate(as_completed([pool.submit(one,r) for r in compiled]),1):
   f.result()
   if n%100==0:print('scanned',n,'/778',flush=True)
elif a.stage=='prepare':
 changed={read(p)['function'] for p in (raw/'rows').glob('*') if read(p)['word_checks']};assert changed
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
   command(a.arm+'/driver/'+index,[work/'driver','--input',folder/'source.bc','--entry',row['function'],'--btf',wk.CANONICAL/'vmlinux.btf','--out',folder/'driver.bc'])
   command(a.arm+'/emit/'+index,['llc-18','-mtriple=bpf','-mcpu=v4','-filetype=obj',folder/'driver.bc','-o',folder/'program.o'])
   blob=(folder/'program.o').read_bytes();digest=hashlib.sha256(blob).hexdigest()
   # Record raw identity; LLVM may reorder BTF IDs for identical driver IR.
   # The paired before arm still gets a fresh ordinary load.
   if a.arm=='before':result['previous_comparison']='fresh control includes prior terminal array checks'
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
elif a.stage=='load':
 (out/'field-authority.tsv.gz').write_bytes((BASE/'field-authority.tsv.gz').read_bytes())
 ready=sorted(int(p.name.split('.')[0]) for p in (out/'load-objects').glob('*.o.gz'))
 for first in range(0,len(ready),64):
  group=first//64
  if (out/'kvm'/(str(group)+'.tar.gz')).exists():continue
  done=wk.guest(work,out,ready[first:first+64],group,4);assert set(done)==set(ready[first:first+64]);print(a.arm,'KVM',group+1,'/',(len(ready)+63)//64,flush=True)
print(a.stage,a.arm,'complete',flush=True)
