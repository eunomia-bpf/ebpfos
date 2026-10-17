#!/usr/bin/env python3
"""Compare a range predicate with finite addresses at real per-CPU consumers."""
import argparse,csv,gzip,hashlib,json,os,shlex,shutil,subprocess,sys,zipfile
from concurrent.futures import ThreadPoolExecutor,as_completed
from pathlib import Path
HERE=Path(__file__).resolve().parent;ROOT=next(p for p in HERE.parents if (p / 'AGENTS.md').is_file())
BASE=ROOT/'results/wk-sched-compiler-refresh-20261016T062409Z/sched'
sys.path.insert(0,str(ROOT/'experiments/wk-whole-kernel'))
import run as wk
from hub_sources import snapshot
from native_dependencies import available_compiled_members
from cache import Cache
p=argparse.ArgumentParser();p.add_argument('--out',type=Path,required=True)
p.add_argument('--stage',choices=['build','shape','prepare','authority','load'],required=True)
p.add_argument('--mode',choices=['control','range','select','payload','authority'],default='select')
p.add_argument('--jobs',type=int,default=4);a=p.parse_args()
raw=a.out.resolve();out=raw/a.mode;work=raw/'work';work.mkdir(parents=True,exist_ok=True)
def read(p):return json.loads(gzip.decompress(p.read_bytes()))
def pack(p,v):
 p.parent.mkdir(parents=True,exist_ok=True)
 p.write_bytes(gzip.compress(v if isinstance(v,bytes) else json.dumps(v,sort_keys=True).encode()))
identity=read(BASE/'identity.json.gz');image=Path(identity['kernel_build'])
wk.KERNEL_BUILD=image;wk.BPF_CPU='v4'
env=dict(os.environ,EBPFOS_TYPE_BTF=str(image/'vmlinux'),PX2_PERCPU_CHECK_MODE=a.mode)
def command(label,argv):
 argv=list(map(str,argv));r=subprocess.run(argv,env=env,capture_output=True)
 pack(out/(label+'.gz'),json.dumps(dict(argv=argv,rc=r.returncode)).encode()+b'\n'+r.stdout+r.stderr)
 if r.returncode:raise subprocess.CalledProcessError(r.returncode,argv,r.stdout,r.stderr)
 return r.stdout
members={r['function'] for r in csv.DictReader((ROOT/'experiments/wk-module-cut/large-members.csv').open()) if r['module']=='kernel/sched'}
rows=[json.loads(l) for l in gzip.open(BASE/'per-function.jsonl.gz','rt') if l.strip()]
rows=[r for r in rows if r['function'] in members];assert len(rows)==827
compiled=[r for r in rows if r['compiled']];assert len(compiled)==778
if a.stage=='build':
 frozen=snapshot(ROOT,identity['git'],store=work/'sources')
 flags=shlex.split(subprocess.check_output(['llvm-config-18','--cxxflags','--ldflags','--libs','core','passes','analysis','transformutils','object'],text=True))
 command('build',['clang++-18','-O2','-shared','-fPIC',*flags,'-std=c++17','-I'+str(frozen.root),'-I'+str(ROOT/'kernel/tools/lib'),'-I'+str(ROOT/'kernel/tools/include'),HERE/'check.cpp','-l:libbpf.so.1','-lelf','-lz','-lzstd','-o',work/'checks.so'])
 cache=Cache(ROOT/'results/wk-cache',raw)
 for name in ['loader','driver','linker','field-tool']:
  blob=cache.read_blob(identity['compiler'][name]);assert hashlib.sha256(blob).hexdigest()==identity['compiler'][name]
  (work/name).write_bytes(blob);(work/name).chmod(0o755)
 cache.close()
 pack(raw/('build-latest.json.gz' if (raw/'identity.json.gz').exists() else 'identity.json.gz'),dict(baseline=str(BASE),frozen=identity,prototype_sha256=hashlib.sha256((HERE/'check.cpp').read_bytes()).hexdigest()))
elif a.stage=='shape':
 assert a.mode!='control'
 def one(row):
  index=str(row['id']);receipt=out/'rows'/(index+'.json.gz')
  if receipt.exists():return
  folder=work/a.mode/'shape'/index;folder.mkdir(parents=True,exist_ok=True)
  with zipfile.ZipFile(BASE/'module-sources.zip') as z:source=gzip.decompress(z.read('units/'+index+'.bc.gz'))
  (folder/'before.bc').write_bytes(source)
  log=command('shape/'+index,['opt-18','-load-pass-plugin='+str(work/'checks.so'),'-passes=proto-percpu-array-check,verify',folder/'before.bc','-o',folder/'after.bc'])
  d=[json.loads(l) for l in log.splitlines() if l.startswith(b'{')];assert len(d)==1
  if d[0]['checks']:pack(out/'units'/(index+'.bc.gz'),(folder/'after.bc').read_bytes())
  pack(receipt,dict(id=row['id'],function=row['function'],**d[0]));shutil.rmtree(folder)
 with ThreadPoolExecutor(max_workers=a.jobs) as pool:
  for n,f in enumerate(as_completed([pool.submit(one,r) for r in compiled]),1):
   f.result()
   if n%100==0:print(a.mode,'units',n,'/778',flush=True)
elif a.stage=='prepare':
 changed={read(p)['function'] for p in (raw/'select/rows').glob('*') if read(p)['checks']};assert changed
 inventory=list(csv.DictReader(gzip.open(BASE/'functions.tsv.gz','rt'),delimiter='\t'))
 graph={r['function']:r for r in inventory};ids={r['function']:r['id'] for r in inventory}
 graph.update({r['function']:r for r in csv.DictReader(gzip.open(BASE/'source-functions.tsv.gz','rt'),delimiter='\t')})
 by_id={r['id']:r for r in rows};affected=[]
 for row in compiled:
  available=available_compiled_members(row['function'],graph,by_id)
  if changed&available:affected.append((row,available))
 pack(out/'affected.json.gz',dict(changed=sorted(changed),affected=[r['id'] for r,m in affected]))
 def one(pair):
  row,available=pair;index=str(row['id'])
  if (out/'preparation'/(index+'.json.gz')).exists():return
  folder=work/a.mode/'prepare'/index;folder.mkdir(parents=True,exist_ok=True)
  with zipfile.ZipFile(BASE/'module-sources.zip') as z:
   for name in available:
    transformed=out/'units'/(str(ids[name])+'.bc.gz')
    blob=transformed.read_bytes() if transformed.exists() else z.read('units/'+str(ids[name])+'.bc.gz')
    (folder/(str(ids[name])+'.bc')).write_bytes(gzip.decompress(blob))
  (folder/'members').write_text('\n'.join(sorted(available))+'\n')
  (folder/'units.tsv').write_text('function\tunit\n'+''.join(n+'\t'+str(folder/(str(ids[n])+'.bc'))+'\n' for n in sorted(available)))
  try:
   command('link/'+index,[work/'linker','--compiled-units','--units',folder/'units.tsv','--members',folder/'members','--entry',row['function'],'--out',folder/'source.bc','--graph',folder/'graph.tsv'])
   command('driver/'+index,[work/'driver','--input',folder/'source.bc','--entry',row['function'],'--btf',wk.CANONICAL/'vmlinux.btf','--out',folder/'driver.bc'])
   command('emit/'+index,['llc-18','-mtriple=bpf','-mcpu=v4','-filetype=obj',folder/'driver.bc','-o',folder/'program.o'])
   pack(out/'load-objects'/(index+'.o.gz'),(folder/'program.o').read_bytes())
   symbols=subprocess.check_output(['llvm-readelf-18','--symbols','--wide',folder/'program.o'],text=True)
   count=sum(len(x.split())>=8 and x.split()[3]=='FUNC' and x.split()[6]!='UND' for x in symbols.splitlines());assert count<=256
   pack(out/'preparation'/(index+'.json.gz'),dict(id=row['id'],function=row['function'],members=sorted(available),elf_functions=count,rc=0));shutil.rmtree(folder)
  except subprocess.CalledProcessError as error:
   pack(out/'preparation'/(index+'.json.gz'),dict(id=row['id'],function=row['function'],members=sorted(available),rc=error.returncode,cause=(error.stderr or error.stdout or b'preparation refused').decode(errors='replace').strip().split('\n')[-1]))
 with ThreadPoolExecutor(max_workers=a.jobs) as pool:
  for f in as_completed([pool.submit(one,pair) for pair in affected]):f.result()
 print(a.mode,'changed',len(changed),'affected',len(affected),flush=True)
elif a.stage=='authority':
 assert a.mode=='authority'
 folder=work/'authority';folder.mkdir(exist_ok=True)
 unit=folder/'payload.bc';unit.write_bytes(gzip.decompress((raw/'payload/units/4110.bc.gz').read_bytes()))
 command('field-tool',[work/'field-tool','--input',unit,'--btf',image/'vmlinux','--table',folder/'scalar.tsv','--report',folder/'sites.tsv','--load-table',folder/'fields.tsv'])
 for name in ['scalar','sites','fields']:pack(out/(name+'.tsv.gz'),(folder/(name+'.tsv')).read_bytes())
 baseline=gzip.decompress((BASE/'field-authority.tsv.gz').read_bytes()).decode().splitlines()
 derived=(folder/'fields.tsv').read_text().splitlines();assert derived[0]==baseline[0]
 # This union keeps every original source permission. The only added rows
 # come from the frozen compiler reading the retained original instruction
 # at the selected constant source addresses, before any load takes place.
 extra=sorted(set(derived[1:])-set(baseline[1:]));assert len(extra)==10
 pack(out/'field-authority.tsv.gz',('\n'.join([baseline[0],*sorted(set(baseline[1:])|set(derived[1:]))])+'\n').encode())
 pack(out/'authority-delta.json.gz',dict(added=extra,removed=[],producer_sha256=identity['compiler']['field-tool']))
elif a.stage=='load':
 modes=['payload'] if a.mode in ['payload','authority'] else ['control','range','select']
 out=raw/(a.mode+'-comparison' if a.mode in ['payload','authority'] else 'comparison');out.mkdir(exist_ok=True)
 table=raw/'authority/field-authority.tsv.gz' if a.mode=='authority' else BASE/'field-authority.tsv.gz'
 (out/'field-authority.tsv.gz').write_bytes(table.read_bytes())
 programs=[]
 for ordinal,mode in enumerate(modes):
  for source in sorted((raw/mode/'load-objects').glob('*.o.gz')):
   index=int(source.name.split('.')[0]);key=index*10+ordinal
   pack(out/'load-objects'/(str(key)+'.o.gz'),gzip.decompress(source.read_bytes()))
   programs.append(dict(id=key,source_id=index,mode=mode))
 pack(out/'programs.json.gz',programs)
 ready=[r['id'] for r in programs];assert len(ready)==len(modes)
 for n in range(0,len(ready),64):
  result=wk.guest(work,out,ready[n:n+64],n//64,4);assert set(result)==set(ready[n:n+64])
print(a.stage,a.mode,'complete',flush=True)
