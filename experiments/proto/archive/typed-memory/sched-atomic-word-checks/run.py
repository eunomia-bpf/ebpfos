#!/usr/bin/env python3
"""Inspect the complete scheduler cut, then recheck only changed linked roots."""
import argparse,csv,gzip,hashlib,json,os,shlex,subprocess,sys,zipfile
from concurrent.futures import ThreadPoolExecutor,as_completed
from pathlib import Path
HERE=Path(__file__).resolve().parent;ROOT=next(p for p in HERE.parents if (p / 'AGENTS.md').is_file())
BASE=ROOT/'results/wk-sched-compiler-refresh-20261016T062409Z/sched'
sys.path.insert(0,str(ROOT/'experiments/wk-whole-kernel'))
import run as wk
from hub_sources import snapshot
from native_dependencies import available_compiled_members
from cache import Cache
p=argparse.ArgumentParser();p.add_argument('--out',type=Path,required=True);p.add_argument('--stage',choices=['build','shape','prepare','load'],required=True);p.add_argument('--jobs',type=int,default=4);p.add_argument('--arm',choices=['atomic','all-checks'],default='atomic');a=p.parse_args();out=a.out.resolve() if a.arm=='atomic' else a.out.resolve()/'all-checks';w=out/'work';w.mkdir(parents=True,exist_ok=True)
def read(p):return json.loads(gzip.decompress(p.read_bytes()))
def pack(p,v):p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(gzip.compress(v if isinstance(v,bytes) else json.dumps(v,sort_keys=True).encode()))
identity=read(BASE/'identity.json.gz');image=Path(identity['kernel_build']);wk.KERNEL_BUILD=image;wk.BPF_CPU='v4';env=dict(os.environ,EBPFOS_TYPE_BTF=str(image/'vmlinux'))
def command(label,argv):
 argv=list(map(str,argv));r=subprocess.run(argv,env=env,capture_output=True);pack(out/(label+'.gz'),json.dumps(dict(argv=argv,rc=r.returncode)).encode()+b'\n'+r.stdout+r.stderr);r.check_returncode();return r.stdout
members={r['function'] for r in csv.DictReader((ROOT/'experiments/wk-module-cut/large-members.csv').open()) if r['module']=='kernel/sched'}
rows=[json.loads(l) for l in gzip.open(BASE/'per-function.jsonl.gz','rt') if l.strip()];rows=[r for r in rows if r['function'] in members];assert len(rows)==827
compiled=[r for r in rows if r['compiled']];assert len(compiled)==778
if a.stage=='build':
 frozen=snapshot(ROOT,identity['git'],store=a.out.resolve()/'work/sources')
 flags=shlex.split(subprocess.check_output(['llvm-config-18','--cxxflags','--ldflags','--libs','core','passes','analysis','transformutils','object'],text=True))
 command('build',['clang++-18','-O2','-shared','-fPIC',*flags,'-std=c++17','-I'+str(frozen.root),'-I'+str(ROOT/'kernel/tools/lib'),'-I'+str(ROOT/'kernel/tools/include'),HERE/'check.cpp','-l:libbpf.so.1','-lelf','-lz','-lzstd','-o',w/'checks.so'])
 cache=Cache(ROOT/'results/wk-cache',out)
 for name in ['loader','driver','linker']:
  blob=cache.read_blob(identity['compiler'][name]);assert hashlib.sha256(blob).hexdigest()==identity['compiler'][name];(w/name).write_bytes(blob);(w/name).chmod(0o755)
 cache.close()
 if a.arm=='all-checks':
  for name,source in [('array',HERE / '../sched-explicit-checks/shape.cpp'),('word',HERE / '../sched-global-word-checks/word.cpp'),('operand',HERE / '../sched-percpu-operand-checks/check.cpp')]:
   command('build-'+name,['clang++-18','-O2','-shared','-fPIC',*flags,'-std=c++17','-I'+str(frozen.root),'-I'+str(ROOT/'kernel/tools/lib'),'-I'+str(ROOT/'kernel/tools/include'),source,'-l:libbpf.so.1','-lelf','-lz','-lzstd','-o',w/(name+'.so')])
 pack(out/'identity.json.gz',dict(baseline=str(BASE),compiler=identity['git'],image=str(image),image_sha256=identity['input']['image'],prototype_sha256=hashlib.sha256((HERE/'check.cpp').read_bytes()).hexdigest(),frozen=identity))
elif a.stage=='shape':
 def one(row):
  index=str(row['id']);record=out/'rows'/(index+'.json.gz')
  if record.exists():return
  folder=w/'shape'/index;folder.mkdir(parents=True,exist_ok=True)
  with zipfile.ZipFile(BASE/'module-sources.zip') as z:source=gzip.decompress(z.read('units/'+index+'.bc.gz'))
  (folder/'before.bc').write_bytes(source)
  plugins=['-load-pass-plugin='+str(w/'checks.so')];passes='proto-atomic-word-check,verify'
  if a.arm=='all-checks':
   plugins+=['-load-pass-plugin='+str(w/(n+'.so')) for n in ['array','word','operand']]
   passes='proto-array-checks,proto-global-word-checks,proto-percpu-operand-check,proto-atomic-word-check,verify'
  argv=['opt-18',*plugins,'-passes='+passes,folder/'before.bc','-o',folder/'after.bc'];receipt=out/'shape'/(index+'.gz')
  if receipt.exists() and (folder/'after.bc').exists():
   header,logs=gzip.decompress(receipt.read_bytes()).split(b'\n',1);entry=json.loads(header);assert entry['rc']==0 and entry['argv']==list(map(str,argv))
  else:logs=command('shape/'+index,argv)
  diagnostics=[json.loads(line) for line in logs.splitlines() if line.startswith(b'{')]
  if a.arm=='all-checks':
   assert len(diagnostics)==4
   d=dict(checks=diagnostics[0]['checked_arrays']+diagnostics[1]['word_checks']+diagnostics[2]['operand_checks']+diagnostics[3]['checks'],sites=[dict(rule=rule,**site) for rule,diag in zip(['array','word','operand','atomic'],diagnostics) for site in diag.get('sites',diag.get('accesses',[]))],rules=diagnostics)
  else:assert len(diagnostics)==1;d=diagnostics[0]
  if d['checks']:pack(out/'units'/(index+'.bc.gz'),(folder/'after.bc').read_bytes())
  pack(record,dict(id=row['id'],function=row['function'],**d));__import__('shutil').rmtree(folder)
 with ThreadPoolExecutor(max_workers=a.jobs) as pool:
  for n,f in enumerate(as_completed([pool.submit(one,r) for r in compiled]),1):
   f.result()
   if n%100==0:print('source units',n,'/778',flush=True)
elif a.stage=='prepare':
 changed={read(p)['function'] for p in (out/'rows').glob('*') if read(p)['checks']}
 inventory=list(csv.DictReader(gzip.open(BASE/'functions.tsv.gz','rt'),delimiter='\t'));graph={r['function']:r for r in inventory};ids={r['function']:r['id'] for r in inventory}
 graph.update({r['function']:r for r in csv.DictReader(gzip.open(BASE/'source-functions.tsv.gz','rt'),delimiter='\t')})
 by_id={r['id']:r for r in rows};affected=[]
 for row in compiled:
  available=available_compiled_members(row['function'],graph,by_id)
  if changed&available:affected.append((row,available))
 pack(out/'affected.json.gz',dict(changed=sorted(changed),affected=[r['id'] for r,m in affected]))
 def one(pair):
  row,available=pair
  index=str(row['id'])
  if (out/'preparation'/(index+'.json.gz')).exists():return
  folder=w/'prepare'/index;folder.mkdir(parents=True,exist_ok=True)
  with zipfile.ZipFile(BASE/'module-sources.zip') as z:
   for name in available:
    transformed=out/'units'/(str(ids[name])+'.bc.gz');blob=transformed.read_bytes() if transformed.exists() else z.read('units/'+str(ids[name])+'.bc.gz');(folder/(str(ids[name])+'.bc')).write_bytes(gzip.decompress(blob))
  (folder/'members').write_text('\n'.join(sorted(available))+'\n');(folder/'units.tsv').write_text('function\tunit\n'+''.join(n+'\t'+str(folder/(str(ids[n])+'.bc'))+'\n' for n in sorted(available)))
  try:
   command('link/'+index,[w/'linker','--compiled-units','--units',folder/'units.tsv','--members',folder/'members','--entry',row['function'],'--out',folder/'source.bc','--graph',folder/'graph.tsv'])
   command('driver/'+index,[w/'driver','--input',folder/'source.bc','--entry',row['function'],'--btf',wk.CANONICAL/'vmlinux.btf','--out',folder/'driver.bc'])
   command('emit/'+index,['llc-18','-mtriple=bpf','-mcpu=v4','-filetype=obj',folder/'driver.bc','-o',folder/'program.o']);pack(out/'load-objects'/(index+'.o.gz'),(folder/'program.o').read_bytes())
   symbols=subprocess.check_output(['llvm-readelf-18','--symbols','--wide',folder/'program.o'],text=True);count=sum(len(x.split())>=8 and x.split()[3]=='FUNC' and x.split()[6]!='UND' for x in symbols.splitlines());assert count<=256
   pack(out/'preparation'/(index+'.json.gz'),dict(id=row['id'],function=row['function'],members=sorted(available),elf_functions=count,rc=0));__import__('shutil').rmtree(folder)
  except subprocess.CalledProcessError as error:
   pack(out/'preparation'/(index+'.json.gz'),dict(id=row['id'],function=row['function'],members=sorted(available),rc=error.returncode,cause=(error.stderr or error.stdout or b'preparation refused').decode(errors='replace').strip().split('\n')[-1]))
 with ThreadPoolExecutor(max_workers=a.jobs) as pool:
  for n,f in enumerate(as_completed([pool.submit(one,pair) for pair in affected]),1):
   f.result()
   if n%50==0:print('prepared',n,'/',len(affected),flush=True)
 print('changed',len(changed),'affected',len(affected),flush=True)
elif a.stage=='load':
 (out/'field-authority.tsv.gz').write_bytes((BASE/'field-authority.tsv.gz').read_bytes());ready=[int(p.name.split('.')[0]) for p in (out/'load-objects').glob('*.o.gz')]
 for n in range(0,len(ready),64):result=wk.guest(w,out,ready[n:n+64],n//64,4);assert set(result)==set(ready[n:n+64])
print(a.stage,'complete',flush=True)
