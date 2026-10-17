#!/usr/bin/env python3
"""Paired frozen scheduler compilation; never launch a whole-image batch."""
import argparse,csv,gzip,hashlib,importlib,json,os,shlex,shutil,subprocess,sys,zipfile
from concurrent.futures import ThreadPoolExecutor,as_completed
from pathlib import Path
HERE=Path(__file__).resolve().parent;ROOT=next(p for p in HERE.parents if (p / 'AGENTS.md').is_file())
BASE=ROOT/'results/wk-sched-compiler-refresh-20261016T032528Z/sched'
sys.path.insert(0,str(ROOT/'experiments/wk-whole-kernel'))
import run as wk
from cache import Cache
def read(p):return json.loads(gzip.decompress(p.read_bytes()))
def packed(p,v):
 p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(gzip.compress(v if isinstance(v,bytes) else json.dumps(v,sort_keys=True).encode(),mtime=0))
p=argparse.ArgumentParser();p.add_argument('--out',type=Path,required=True);p.add_argument('--stage',choices=['build','compile','prepare','audit','load','array-controls'],required=True);p.add_argument('--jobs',type=int,default=2);p.add_argument('--limit',type=int,default=0);a=p.parse_args()
out=a.out.resolve();w=out/'work';w.mkdir(parents=True,exist_ok=True)
identity=read(BASE/'identity.json.gz');image=Path(identity['kernel_build'])
wk.KERNEL_BUILD=image;wk.NATIVE_SET=None;wk.NATIVE_UNITS=None;wk.BPF_CPU='v4'
wk.CACHE=Cache(ROOT/'results/wk-cache',out);wk.CACHE.context={k:v for k,v in identity['input'].items() if k not in ['image.bzImage','vmlinux.btf','native-inline.bc']}
wk.FROZEN_STAGES=identity['lowering_stages']
original=wk.environment
def env():
 return dict(original(),EBPFOS_NATIVE_SET=str(w/'native.def'))
wk.environment=env
def command(label,args,environment=None):
 args=list(map(str,args));r=subprocess.run(args,capture_output=True,env=environment)
 packed(out/(label+'.log.gz'),json.dumps(dict(argv=args,rc=r.returncode)).encode()+b'\n'+r.stdout+r.stderr)
 r.check_returncode();return r.stdout
members={r['function'] for r in csv.DictReader((ROOT/'experiments/wk-module-cut/large-members.csv').open()) if r['module']=='kernel/sched'}
rows=[json.loads(s) for s in gzip.open(BASE/'per-function.jsonl.gz','rt') if s.strip()];rows=[r for r in rows if r['function'] in members];assert len(rows)==827
wk.CACHE.pin([r['input_ir_hash'] for r in rows if r.get('input_ir_hash')])
if a.limit:rows=rows[:a.limit]
if a.stage=='build':
 for name,digest in identity['compiler'].items():
  path=w/name
  if not path.exists() or hashlib.sha256(path.read_bytes()).hexdigest()!=digest:path.write_bytes(wk.CACHE.read_blob(digest))
  path.chmod(0o755)
 # Global preparation uses a narrower boundary than per-root compilation.
 # Recreate the exact root list from the recorded registered definition.
 sys.path.insert(0,str(ROOT/'experiments/wk-busybox-open'))
 from scoped import definition,read as read_definition
 definition(read_definition(BASE.parent/'candidate-definition.json.gz'),w/'native.def',excluded=members)
 flags=shlex.split(subprocess.check_output(['llvm-config-18','--cxxflags','--ldflags','--libs','core','passes','analysis','transformutils','object'],text=True))
 sdk=ROOT/'.build/rt-scheduler-frontier-20261015-07'
 command('shape-build',['clang++-18','-shared','-fPIC','-O2',*flags,'-std=c++17','-I'+str(ROOT),'-I'+str(sdk/'libbpf-include'),'-I'+str(ROOT/'kernel/tools/lib'),'-I'+str(ROOT/'kernel/tools/include'),'-I'+str(ROOT/'kernel/tools/include/uapi'),HERE/'shape.cpp','-l:libbpf.so.1','-lelf','-lz','-lzstd','-o',w/'checks.so'])
 packed(out/'identity.json.gz',dict(baseline=str(BASE),frozen=identity,prototype_sha256=hashlib.sha256((HERE/'shape.cpp').read_bytes()).hexdigest(),root_native_definition_sha256=hashlib.sha256((w/'native.def').read_bytes()).hexdigest(),scope='827 kernel/sched originals only; matched proof and explicit-check arms',new_kernel_build=False))
elif a.stage=='compile':
 stages=identity['lowering_stages'];cut=next(i for i,s in enumerate(stages) if s[0]=='types')
 def one(row):
  index=row['id'];folder=w/'compile'/str(index);logs=out/'compile'/str(index);folder.mkdir(parents=True,exist_ok=True)
  result=dict(id=index,function=row['function'],baseline_compiled=row['compiled'],baseline_admitted=row.get('admitted',False))
  if 'input_ir_hash' not in row:
   result.update(status='earlier native-boundary refusal',cause=row.get('compiler_message'));packed(out/'rows'/f'{index}.json.gz',result);return result
  source=folder/'input.bc';source.write_bytes(wk.CACHE.read_blob(row['input_ir_hash']))
  # Read-only original native-marked unit, no canonical image/IR/BTF copy.
  # The cached prefix ends before any newly compared admission checks.
  current=source;rc=0;text=''
  for stage,plugins,passes in stages[:cut]:
   output=folder/(stage+'.bc')
   rc,text=wk.cached_command('lower/'+stage,['opt-18',*['-load-pass-plugin='+str(w/(v+'.so')) for v in plugins],'-passes='+passes,current,'-o',output],logs/(stage+'.gz'),{'unit':current},{'unit':output},env(),defer_outputs=True)
   if rc:break
   current=output
  if rc:
   result.update(status='common prefix refusal',stage=stage,cause=text[-1800:]);packed(out/'rows'/f'{index}.json.gz',result);wk.CACHE.discard_deferred(list(folder.glob('*.bc'))+[folder/(s[0]+'.bc') for s in stages]);shutil.rmtree(folder);return result
  common=folder/(stages[cut-1][0]+'.bc');wk.CACHE.materialize(common)
  for arm in ['proof','checked']:
   work=folder/arm;work.mkdir(exist_ok=True);planned=[]
   for stage,plugins,passes in stages[cut:]:
    if arm=='proof':
     if stage=='loop-checks':continue
     passes=passes.replace('ebpfos-checked-null-uses,','');plugins=[v for v in plugins if v!='null-checks']
    planned.append((stage,plugins,passes))
    if arm=='checked' and stage=='assembly-requirements':planned.append(('array-checks',['checks'],'proto-array-checks,verify'))
   stage,text,obj=wk.lower_stages(w,common,work,logs/arm,planned)
   info=dict(compiled=obj is not None,stage=stage,cause=wk.message(text))
   if obj:
    wk.CACHE.materialize(obj);unit=wk.final_lowered_unit(work,planned);wk.CACHE.materialize(unit)
    packed(out/arm/'units'/f'{index}.bc.gz',unit.read_bytes());packed(out/arm/'objects'/f'{index}.o.gz',obj.read_bytes())
   result[arm]=info
  packed(out/'rows'/f'{index}.json.gz',result);wk.CACHE.discard_deferred([folder/(s[0]+'.bc') for s in stages]+[folder/arm/(s[0]+'.bc') for arm in ['proof','checked'] for s in stages]+[folder/'checked/array-checks.bc',folder/'proof/program.o',folder/'checked/program.o']);shutil.rmtree(folder);return result
 with ThreadPoolExecutor(max_workers=a.jobs) as pool:
  futures=[pool.submit(one,r) for r in rows if not (out/'rows'/f'{r["id"]}.json.gz').exists()]
  for n,f in enumerate(as_completed(futures),1):
   f.result()
   if n%25==0:print('paired scheduler compilation',n,'/',len(futures),flush=True)
 packed(out/'compile-summary.json.gz',[read(out/'rows'/f'{r["id"]}.json.gz') for r in rows])
elif a.stage=='prepare':
 # Actual compiled source providers, joined with the existing typed linker.
 # No missing body receives a placeholder or native substitution.
 from native_dependencies import available_compiled_members
 inventory=list(csv.DictReader(gzip.open(BASE/'functions.tsv.gz','rt'),delimiter='\t'))
 graph={r['function']:r for r in inventory};ids={n:int(r['id']) for n,r in graph.items()}
 sourcegraph=list(csv.DictReader(gzip.open(BASE/'source-functions.tsv.gz','rt'),delimiter='\t'))
 graph.update({r['function']:r for r in sourcegraph})
 with (wk.CANONICAL/'inventory/functions.tsv').open() as stream:
  outside={r['function'] for r in csv.DictReader(stream,delimiter='\t')}-members
 outside.update(read(BASE/'module-source-ownership.json.gz')['outside_or_unattributed'])
 for arm in ['proof','checked']:
  data={r['id']:read(out/'rows'/f'{r["id"]}.json.gz') for r in rows}
  for r in data.values():r['compiled']=r.get(arm,{}).get('compiled',False)
  units=w/(arm+'-units');units.mkdir(exist_ok=True)
  for r in data.values():
   if r['compiled']:
    unit=units/f'{r["id"]}.bc';unit.write_bytes(gzip.decompress((out/arm/'units'/f'{r["id"]}.bc.gz').read_bytes()))
    result=subprocess.run(['llvm-nm-18','--defined-only',unit],capture_output=True,check=True,text=True)
    bad=sorted({line.split()[-1] for line in result.stdout.splitlines() if line.split()}&outside)
    packed(out/arm/'boundary'/f'{r["id"]}.json.gz',dict(function=r['function'],outside_bodies=bad))
    if bad:r['compiled']=False;r['boundary_refused']=bad
  def one(row):
   index=row['id'];record=out/arm/'preparation'/f'{index}.json.gz'
   if record.exists():return
   if not data[index]['compiled']:return
   folder=w/'prepare'/arm/str(index);folder.mkdir(parents=True,exist_ok=True);logs=out/arm/'link'/str(index)
   # Keep exactly the retained module providers; unresolved external names
   # remain external and libbpf must refuse them. Root-first global checks
   # still expose the real root verdict before later checked providers.
   available=available_compiled_members(row['function'],graph,data)
   (folder/'members').write_text('\n'.join(sorted(available))+'\n')
   (folder/'units.tsv').write_text('function\tunit\n'+'\n'.join(n+'\t'+str(units/f'{ids[n]}.bc') for n in sorted(available))+'\n')
   rc,text=wk.invoke([w/'linker','--compiled-units','--units',folder/'units.tsv','--members',folder/'members','--entry',row['function'],'--out',folder/'source.bc','--graph',folder/'graph.tsv'],logs/'source.gz',env(),600)
   if not rc:rc,text=wk.invoke([w/'driver','--input',folder/'source.bc','--entry',row['function'],'--btf',wk.CANONICAL/'vmlinux.btf','--out',folder/'driver.bc'],logs/'driver.gz',env(),600)
   if not rc:rc,text=wk.invoke(['llc-18','-mtriple=bpf','-mcpu=v4','-filetype=obj',folder/'driver.bc','-o',folder/'program.o'],logs/'codegen.gz',env(),600)
   if not rc:packed(out/arm/'load-objects'/f'{index}.o.gz',(folder/'program.o').read_bytes())
   packed(record,dict(id=index,function=row['function'],rc=rc,message=wk.message(text),members=sorted(available)));shutil.rmtree(folder)
  with ThreadPoolExecutor(max_workers=a.jobs) as pool:
   for n,f in enumerate(as_completed([pool.submit(one,r) for r in rows]),1):
    f.result()
    if n%50==0:print(arm,'preparations',n,'/',len(rows),flush=True)
  shutil.rmtree(units)
elif a.stage=='audit':
 flags=shlex.split(subprocess.check_output(['llvm-config-18','--cxxflags','--ldflags','--libs','core','irreader'],text=True))
 command('audit-build',['clang++-18','-O2',*flags,'-std=c++17',HERE/'audit.cpp','-o',w/'audit'])
 with (wk.CANONICAL/'inventory/functions.tsv').open() as stream:
  outside={r['function'] for r in csv.DictReader(stream,delimiter='\t')}-members
 outside.update(read(BASE/'module-source-ownership.json.gz')['outside_or_unattributed'])
 forbidden=w/'outside-source-functions';forbidden.write_text('\n'.join(sorted(outside))+'\n')
 for arm in ['proof','checked']:
  def one(row):
   path=out/arm/'units'/f'{row["id"]}.bc.gz'
   if not path.exists():return
   unit=w/(f'audit-{arm}-{row["id"]}.bc');unit.write_bytes(gzip.decompress(path.read_bytes()))
   result=subprocess.run([w/'audit',unit,forbidden],capture_output=True,check=True,text=True)
   record=json.loads(result.stdout);record['function']=row['function'];unit.unlink()
   object=out/arm/'load-objects'/f'{row["id"]}.o.gz'
   if object.exists():
    obj=w/(f'audit-{arm}-{row["id"]}.o');obj.write_bytes(gzip.decompress(object.read_bytes()))
    text=subprocess.check_output(['llvm-readelf-18','--symbols','--wide',obj],text=True);obj.unlink()
    record['elf_defined_functions']=sum(len(line.split())>=8 and line.split()[3]=='FUNC' and line.split()[6]!='UND' for line in text.splitlines())
   packed(out/arm/'boundary'/f'{row["id"]}.json.gz',record)
  with ThreadPoolExecutor(max_workers=a.jobs) as pool:
   for f in as_completed([pool.submit(one,row) for row in rows]):f.result()
elif a.stage=='array-controls':
 selected=[r for r in rows if not r['admitted'] and r['id'] in
  {int(x['id']) for x in csv.DictReader((HERE/'functions.csv').open()) if x['checked_own']=='admitted'}]
 target=out/'array-control';work=w/'array-control-linked';work.mkdir(exist_ok=True);archive=zipfile.ZipFile(BASE/'module-sources.zip')
 by_name={r['function']:r['id'] for r in rows};ids=[]
 for row in selected:
  index=row['id'];ids.append(index);folder=work/str(index);folder.mkdir(exist_ok=True)
  available=read(out/'checked/preparation'/f'{index}.json.gz')['members']
  for name in available:
   (folder/f'{by_name[name]}.bc').write_bytes(gzip.decompress(archive.read(f'units/{by_name[name]}.bc.gz')))
  (folder/'members').write_text('\n'.join(available)+'\n');(folder/'units.tsv').write_text('function\tunit\n'+''.join(n+'\t'+str(folder/f'{by_name[n]}.bc')+'\n' for n in available))
  command(f'array-control/{index}-linked',[w/'linker','--compiled-units','--units',folder/'units.tsv','--members',folder/'members','--entry',row['function'],'--out',folder/'linked.bc','--graph',folder/'graph.tsv'],env())
  command(f'array-control/{index}-linked-driver',[w/'driver','--input',folder/'linked.bc','--entry',row['function'],'--btf',wk.CANONICAL/'vmlinux.btf','--out',folder/'driver.bc'],env())
  command(f'array-control/{index}-linked-codegen',['llc-18','-mtriple=bpf','-mcpu=v4','-filetype=obj',folder/'driver.bc','-o',folder/'program.o'])
  packed(target/'load-objects'/f'{index}.o.gz',(folder/'program.o').read_bytes())
 (target/'field-authority.tsv.gz').write_bytes((BASE/'field-authority.tsv.gz').read_bytes())
 records=wk.guest(w,target,ids,'array-linked',4);assert set(records)==set(ids)
elif a.stage=='load':
 for arm in ['proof','checked']:
  target=out/arm
  (target/'field-authority.tsv.gz').write_bytes((BASE/'field-authority.tsv.gz').read_bytes())
  ready=[int(p.stem.split('.')[0]) for p in sorted((target/'load-objects').glob('*.o.gz'))
         if not read(target/'boundary'/(p.name.split('.')[0]+'.json.gz'))['outside_bodies']
         and read(target/'boundary'/(p.name.split('.')[0]+'.json.gz'))['elf_defined_functions']<=256]
  for n in range(0,len(ready),64):
   if (target/'kvm'/f'{n//64}.serial.gz').exists():continue
   wk.guest(w,target,ready[n:n+64],n//64,4)
wk.CACHE.snapshot();wk.CACHE.close()
print(a.stage,'complete',flush=True)
