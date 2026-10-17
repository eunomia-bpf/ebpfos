#!/usr/bin/env python3
"""Cross checked object interfaces with old and real-object diagnostic callers."""
import argparse,csv,gzip,hashlib,json,os,shlex,shutil,subprocess,sys,zipfile
from concurrent.futures import ThreadPoolExecutor,as_completed
from pathlib import Path
HERE=Path(__file__).resolve().parent;ROOT=next(p for p in HERE.parents if (p / 'AGENTS.md').is_file());BASE=ROOT/'results/wk-sched-compiler-refresh-20261016T062409Z/sched'
sys.path.insert(0,str(ROOT/'experiments/wk-whole-kernel'))
import run as wk
from hub_sources import snapshot
from cache import Cache
from native_dependencies import available_compiled_members
p=argparse.ArgumentParser();p.add_argument('--out',type=Path,required=True);p.add_argument('--stage',choices=['build','shape','proof','prepare','load'],required=True);p.add_argument('--arm',choices=['old','producer','contract','both','proof'],default='both');a=p.parse_args()
raw=a.out.resolve();work=raw/'work';work.mkdir(parents=True,exist_ok=True)
read=lambda p:json.load(gzip.open(p,'rt'))
def pack(p,v):p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(gzip.compress(v if isinstance(v,bytes) else json.dumps(v,sort_keys=True).encode(),mtime=0))
identity=read(BASE/'identity.json.gz');image=Path(identity['kernel_build']);wk.KERNEL_BUILD=image;wk.BPF_CPU='v4'
native=gzip.decompress((BASE/'preparation-native.def.gz').read_bytes());assert hashlib.sha256(native).hexdigest()==identity['input']['preparation_native_set'];(work/'native.def').write_bytes(native)
env=dict(wk.environment(),EBPFOS_NATIVE_SET=str(work/'native.def'),EBPFOS_TYPE_BTF=str(image/'vmlinux'),PX2_PERCPU_CHECK_MODE='payload')
def command(label,args):
 args=list(map(str,args));r=subprocess.run(args,env=env,capture_output=True);pack(raw/(label+'.gz'),json.dumps(dict(argv=args,rc=r.returncode)).encode()+b'\n'+r.stdout+r.stderr);r.check_returncode();return r.stdout
previous=list(csv.DictReader((HERE / '../sched-memory-use-null-checks/functions.csv').open()));assert len(previous)==827
selected=[r for r in previous if r['after']=='not_checked' and ('fixed memory cannot erase typed write authority' in r['after_cause'] or 'type=map_value expected=ptr_' in r['after_cause'])];assert len(selected)==20
inventory=list(csv.DictReader(gzip.open(BASE/'functions.tsv.gz','rt'),delimiter='\t'));graph={r['function']:r for r in inventory};ids={r['function']:r['id'] for r in inventory};graph.update({r['function']:r for r in csv.DictReader(gzip.open(BASE/'source-functions.tsv.gz','rt'),delimiter='\t')});data={int(r['id']):dict(function=r['function'],compiled=r['compiled']=='True') for r in previous}
members={r['function']:available_compiled_members(r['function'],graph,data) for r in selected};needed=set().union(*members.values())
plugins=[('integer-array','sched-explicit-checks/shape.cpp'),('global-word','sched-global-word-checks/word.cpp'),('operand','sched-percpu-operand-checks/check.cpp'),('atomic','sched-atomic-word-checks/check.cpp'),('percpu-array','sched-percpu-array-checks/check.cpp'),('terminal-array','sched-array-terminal-checks/check.cpp'),('loaded-word','sched-loaded-word-checks/check.cpp'),('compose','sched-composed-checks/compose.cpp'),('record-word','sched-record-word-checks/check.cpp'),('memory-null','sched-memory-use-null-checks/check.cpp')]
if a.stage=='build':
 frozen=snapshot(ROOT,identity['git'],store=work/'sources').root
 if (work/'real-driver').exists():
  recorded=json.loads(gzip.decompress((raw/'build-real-driver.gz').read_bytes()).split(b'\n',1)[0]);source=next(Path(v) for v in recorded['argv'] if v.endswith('/whole_kernel/batch_driver.cpp'));current=source.parents[3].name
 else:current=subprocess.check_output(['git','rev-parse','HEAD'],text=True).strip()
 driver=snapshot(ROOT,current,store=work/'sources').root
 flags=shlex.split(subprocess.check_output(['llvm-config-18','--cxxflags','--ldflags','--libs','core','passes','analysis','transformutils','object','irreader','bitwriter'],text=True));includes=['-I'+str(ROOT/'kernel/tools/lib'),'-I'+str(ROOT/'kernel/tools/include'),'-I'+str(ROOT/'kernel/tools/include/uapi')]
 jobs=[(name,['clang++-18','-O2','-shared','-fPIC',*flags,'-std=c++17','-I'+str(frozen),*includes,HERE.parent/source,'-l:libbpf.so.1','-lelf','-lz','-lzstd','-o',work/(name+'.so')]) for name,source in plugins]
 jobs += [('contract-shape',['clang++-18','-O2',*flags,'-std=c++17','-I'+str(frozen),*includes,HERE/'shape.cpp','-l:libbpf.so.1','-lelf','-lz','-lzstd','-o',work/'shape']),('real-driver',['clang++-18','-O2',*flags,'-std=c++17',*includes,driver/'tools/componentizer/whole_kernel/batch_driver.cpp','-l:libbpf.so.1','-lelf','-lz','-lzstd','-o',work/'real-driver'])]
 jobs=[(name,args) for name,args in jobs if not Path(args[-1]).exists() or name=='contract-shape']
 with ThreadPoolExecutor(max_workers=2) as pool:
  for f in as_completed([pool.submit(command,'build-'+name,args) for name,args in jobs]):f.result()
 cache=Cache(ROOT/'results/wk-cache',raw)
 for name in ['loader','driver','linker']:
  blob=cache.read_blob(identity['compiler'][name]);assert hashlib.sha256(blob).hexdigest()==identity['compiler'][name];(work/name).write_bytes(blob);(work/name).chmod(0o755)
 cache.close();pack(raw/'identity.json.gz',dict(frozen=identity,driver_git=current,selected=[r['id'] for r in selected],needed_units=len(needed),prototype_sources={str(path.relative_to(ROOT)):hashlib.sha256(path.read_bytes()).hexdigest() for path in [HERE/'shape.cpp',HERE/'run.py',*[HERE.parent/source for _,source in plugins]]}));print('built; needed units',len(needed),flush=True)
elif a.stage=='shape':
 args=['-load-pass-plugin='+str(work/(name+'.so')) for name,_ in plugins]
 def one(name):
  index=ids[name];target=raw/'units'/(index+'.bc.gz')
  if target.exists():return
  folder=work/'shape-units'/index;folder.mkdir(parents=True,exist_ok=True)
  with zipfile.ZipFile(BASE/'module-sources.zip') as archive:(folder/'input.bc').write_bytes(gzip.decompress(archive.read('units/'+index+'.bc.gz')))
  command('shape/'+index,['opt-18',*args,'-passes=proto-scheduler-check-composition,proto-record-word-checks,proto-memory-use-null-checks,verify',folder/'input.bc','-o',folder/'output.bc']);pack(target,(folder/'output.bc').read_bytes());shutil.rmtree(folder)
 with ThreadPoolExecutor(max_workers=4) as pool:
  for f in as_completed([pool.submit(one,name) for name in needed]):f.result()
 print('shaped',len(needed),'real source units',flush=True)
elif a.stage=='proof':
 cache=Cache(ROOT/'results/wk-cache',raw);wk.CACHE=cache
 cache.context={k:v for k,v in identity['input'].items() if k not in ['image.bzImage','vmlinux.btf','native-inline.bc']}
 records={json.loads(line)['function']:json.loads(line) for line in gzip.open(BASE/'per-function.jsonl.gz','rt') if line.strip()}
 stages=identity['lowering_stages'];binaries={name for _,names,_ in stages for name in names}
 for name in binaries:
  digest=identity['compiler'][name+'.so'];target=work/(name+'.so')
  if target.exists():continue
  blob=cache.read_blob(digest);assert hashlib.sha256(blob).hexdigest()==digest;target.write_bytes(blob)
 cache.pin([records[name]['input_ir_hash'] for name in needed])
 def one(name):
  index=ids[name];target=raw/'proof-units'/(index+'.bc.gz')
  if target.exists():return
  folder=work/'proof-units'/index;folder.mkdir(parents=True,exist_ok=True);current=folder/'input.bc';current.write_bytes(cache.read_blob(records[name]['input_ir_hash']));outputs=[]
  for stage,names,passes in stages:
   if stage=='loop-checks':continue
   if stage=='types':passes=passes.replace('ebpfos-checked-null-uses,','');names=[name for name in names if name!='null-checks']
   output=folder/(stage+'.bc');outputs.append(output)
   rc,message=wk.cached_command('lower/'+stage,['opt-18',*['-load-pass-plugin='+str(work/(name+'.so')) for name in names],'-passes='+passes,current,'-o',output],raw/'proof-compile'/index/(stage+'.gz'),{'unit':current},{'unit':output},env,defer_outputs=True)
   assert not rc,(name,stage,message);current=output
  cache.materialize(current);pack(target,current.read_bytes());cache.discard_deferred(outputs);shutil.rmtree(folder)
 with ThreadPoolExecutor(max_workers=4) as pool:
  for f in as_completed([pool.submit(one,name) for name in needed]):f.result()
 cache.close();print('proof compiled',len(needed),'matching real source units',flush=True)
elif a.stage=='prepare':
 def one(row):
  index=row['id'];arm=raw/a.arm;receipt=arm/'preparation'/(index+'.json.gz')
  if receipt.exists():return
  folder=work/'prepare'/a.arm/index;folder.mkdir(parents=True,exist_ok=True);available=members[row['function']]
  for name in available:(folder/(ids[name]+'.bc')).write_bytes(gzip.decompress((raw/('proof-units' if a.arm=='proof' else 'units')/(ids[name]+'.bc.gz')).read_bytes()))
  (folder/'members').write_text('\n'.join(sorted(available))+'\n');(folder/'units.tsv').write_text('function\tunit\n'+''.join(name+'\t'+str(folder/(ids[name]+'.bc'))+'\n' for name in sorted(available)))
  result=dict(id=int(index),function=row['function'],members=sorted(available),arm=a.arm)
  try:
   command(a.arm+'/link/'+index,[work/'linker','--compiled-units','--units',folder/'units.tsv','--members',folder/'members','--entry',row['function'],'--out',folder/'source.bc','--graph',folder/'graph.tsv'])
   source=folder/'source.bc'
   if a.arm in ['contract','both','proof']:
    info=command(a.arm+'/contract/'+index,[work/'shape',source,row['function'],image/'vmlinux',folder/'typed.bc']);pack(arm/'contracts'/(index+'.json.gz'),json.loads(info));source=folder/'typed.bc'
   driver=work/('real-driver' if a.arm in ['producer','both','proof'] else 'driver')
   extra=['--published-contracts'] if a.arm in ['producer','both','proof'] else []
   command(a.arm+'/driver/'+index,[driver,'--input',source,'--entry',row['function'],'--btf',image/'vmlinux','--out',folder/'driver.bc',*extra])
   pack(arm/'driver-ir'/(index+'.bc.gz'),(folder/'driver.bc').read_bytes())
   command(a.arm+'/emit/'+index,['llc-18','-mtriple=bpf','-mcpu=v4','-filetype=obj',folder/'driver.bc','-o',folder/'program.o'])
   symbols=subprocess.check_output(['llvm-readelf-18','--symbols','--wide',folder/'program.o'],text=True);count=sum(len(s.split())>=8 and s.split()[3]=='FUNC' and s.split()[6]!='UND' for s in symbols.splitlines());assert count<=256
   result.update(rc=0,elf_functions=count);pack(arm/'load-objects'/(index+'.o.gz'),(folder/'program.o').read_bytes());shutil.rmtree(folder)
  except subprocess.CalledProcessError as error:result.update(rc=error.returncode,cause=(error.stderr or error.stdout or b'preparation refused').decode(errors='replace').strip().split('\n')[-1])
  pack(receipt,result)
 with ThreadPoolExecutor(max_workers=4) as pool:
  for f in as_completed([pool.submit(one,r) for r in selected]):f.result()
 print(a.arm,'prepared',len(selected),flush=True)
else:
 arm=raw/a.arm
 lines=gzip.decompress((BASE/'field-authority.tsv.gz').read_bytes()).decode().splitlines()
 prior=list(csv.DictReader((HERE / '../sched-memory-use-null-checks/authority.csv').open()))
 extras=['\t'.join(r[k] for k in ['function','btf_id','offset','size']) for r in prior]
 pack(arm/'field-authority.tsv.gz',('\n'.join([*lines,*sorted(set(extras)-set(lines))])+'\n').encode())
 ready=sorted(int(p.name.split('.')[0]) for p in (arm/'load-objects').glob('*.o.gz'))
 for first in range(0,len(ready),64):
  group=first//64
  if (arm/'kvm'/(str(group)+'.tar.gz')).exists():continue
  done=wk.guest(work,arm,ready[first:first+64],group,4);assert set(done)==set(ready[first:first+64])
 print(a.arm,'KVM loads',len(ready),flush=True)
