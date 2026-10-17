#!/usr/bin/env python3
"""Rebuild the newer scheduler cut with one precisely defined check toggle."""
import argparse,csv,gzip,hashlib,json,os,shlex,shutil,subprocess,sys,zipfile
from concurrent.futures import ThreadPoolExecutor,as_completed
from pathlib import Path
HERE=Path(__file__).resolve().parent;ROOT=next(p for p in HERE.parents if (p / 'AGENTS.md').is_file())
BASE=ROOT/'results/wk-sched-compiler-refresh-20261016T062409Z/sched'
sys.path.insert(0,str(ROOT/'experiments/wk-whole-kernel'))
import run as wk
from cache import Cache
from native_dependencies import available_compiled_members
p=argparse.ArgumentParser();p.add_argument('--out',type=Path,required=True)
p.add_argument('--stage',choices=['build','compile','prepare','load'],required=True)
p.add_argument('--arm',choices=['proof','control'],default='proof');p.add_argument('--jobs',type=int,default=4);p.add_argument('--limit',type=int,default=0);a=p.parse_args()
out=a.out.resolve();work=out/'work';work.mkdir(parents=True,exist_ok=True)
def read(path):return json.load(gzip.open(path,'rt'))
def pack(path,value):
 path.parent.mkdir(parents=True,exist_ok=True)
 path.write_bytes(gzip.compress(value if isinstance(value,bytes) else json.dumps(value,sort_keys=True).encode(),mtime=0))
identity=read(BASE/'identity.json.gz');wk.KERNEL_BUILD=Path(identity['kernel_build']);wk.BPF_CPU='v4';wk.NATIVE_SET=None;wk.NATIVE_UNITS=None
wk.CACHE=Cache(ROOT/'results/wk-cache',out)
wk.CACHE.context={k:v for k,v in identity['input'].items() if k not in ['image.bzImage','vmlinux.btf','native-inline.bc']}
wk.FROZEN_STAGES=identity['lowering_stages'];original_environment=wk.environment
def environment():return dict(original_environment(),EBPFOS_NATIVE_SET=str(work/'native.def'))
wk.environment=environment
members={r['function'] for r in csv.DictReader((ROOT/'experiments/wk-module-cut/large-members.csv').open()) if r['module']=='kernel/sched'}
rows=[]
for line in gzip.open(BASE/'per-function.jsonl.gz','rt'):
 if not line.strip():continue
 row=json.loads(line)
 if row['function'] in members:rows.append({k:row.get(k) for k in ['id','function','input_ir_hash','compiled','admitted','compiler_message','own_body_verdict','verifier_message']})
assert len(rows)==827;wk.CACHE.pin([r['input_ir_hash'] for r in rows if r['input_ir_hash']])
outside=set()
with (wk.CANONICAL/'inventory/functions.tsv').open() as f:outside={r['function'] for r in csv.DictReader(f,delimiter='\t')}-members
outside.update(read(BASE/'module-source-ownership.json.gz')['outside_or_unattributed'])
forbidden=work/'outside-source-functions';forbidden.write_text('\n'.join(sorted(outside))+'\n')
def command(label,argv):
 argv=list(map(str,argv));r=subprocess.run(argv,capture_output=True,env=environment())
 pack(out/(label+'.gz'),json.dumps(dict(argv=argv,rc=r.returncode)).encode()+b'\n'+r.stdout+r.stderr);r.check_returncode();return r.stdout
if a.stage=='build':
 for name,digest in identity['compiler'].items():
  target=work/name;blob=wk.CACHE.read_blob(digest);assert hashlib.sha256(blob).hexdigest()==digest
  target.write_bytes(blob);target.chmod(0o755)
 native=gzip.decompress((BASE/'preparation-native.def.gz').read_bytes())
 assert hashlib.sha256(native).hexdigest()==identity['input']['preparation_native_set'];(work/'native.def').write_bytes(native)
 flags=shlex.split(subprocess.check_output(['llvm-config-18','--cxxflags','--ldflags','--libs','core','irreader'],text=True))
 command('audit-build',['clang++-18','-O2',*flags,'-std=c++17',HERE / '../sched-explicit-checks/audit.cpp','-o',work/'audit'])
 pack(out/'identity.json.gz',dict(baseline=str(BASE),frozen=identity,scope='827 scheduler originals; same compiler, input units and native boundary',omitted=['ebpfos-checked-null-uses','ebpfos-checked-loop-backedges'],native_definition_sha256=hashlib.sha256(native).hexdigest(),new_kernel_build=False))
elif a.stage=='compile':
 stages=identity['lowering_stages'];cut=next(n for n,s in enumerate(stages) if s[0]=='types')
 def one(row):
  index=str(row['id']);record=out/'rows'/(index+'.json.gz')
  if record.exists():return
  folder=work/'compile'/index;folder.mkdir(parents=True,exist_ok=True);logs=out/'compile'/index
  result=dict(id=row['id'],function=row['function'],baseline_compiled=row['compiled'])
  if not row['input_ir_hash']:
   result.update(status='earlier input refusal',cause=row['compiler_message']);pack(record,result);shutil.rmtree(folder);return
  source=folder/'input.bc';source.write_bytes(wk.CACHE.read_blob(row['input_ir_hash']));current=source;rc=0;text=''
  for stage,plugins,passes in stages[:cut]:
   target=folder/(stage+'.bc')
   rc,text=wk.cached_command('lower/'+stage,['opt-18',*['-load-pass-plugin='+str(work/(n+'.so')) for n in plugins],'-passes='+passes,current,'-o',target],logs/(stage+'.gz'),{'unit':current},{'unit':target},environment(),defer_outputs=True)
   if rc:break
   current=target
  if rc:result.update(status='common prefix refusal',stage=stage,cause=wk.message(text))
  else:
   common=current;wk.CACHE.materialize(common)
   for arm in ['control','proof']:
    target=folder/arm;target.mkdir(exist_ok=True);planned=[]
    for stage,plugins,passes in stages[cut:]:
     if arm=='proof':
      if stage=='loop-checks':continue
      passes=passes.replace('ebpfos-checked-null-uses,','');plugins=[n for n in plugins if n!='null-checks']
     planned.append((stage,plugins,passes))
    stage,text,obj=wk.lower_stages(work,common,target,logs/arm,planned)
    info=dict(emitted=obj is not None,compiled=False,stage=stage,cause=wk.message(text))
    if obj:
     unit=wk.final_lowered_unit(target,planned);wk.CACHE.materialize(unit);wk.CACHE.materialize(obj)
     audit=json.loads(command('audit/'+arm+'/'+index,[work/'audit',unit,forbidden]));info.update(compiled=not audit['outside_bodies'],outside_bodies=audit['outside_bodies'])
     blob=unit.read_bytes();info['unit_sha256']=hashlib.sha256(blob).hexdigest()
     if arm=='control' and row['compiled']:
      with zipfile.ZipFile(BASE/'module-sources.zip') as z:expected=gzip.decompress(z.read('units/'+index+'.bc.gz'))
      info['matches_recorded_unit']=blob==expected
      assert info['matches_recorded_unit'],(row['function'],'control source differs')
     if info['compiled'] and arm=='proof':pack(out/'proof/units'/(index+'.bc.gz'),blob)
    result[arm]=info
   assert result['control']['compiled']==row['compiled'],(row['function'],'control compilation differs',result)
  pack(record,result)
  wk.CACHE.discard_deferred([folder/(s[0]+'.bc') for s in stages]+[folder/arm/(s[0]+'.bc') for arm in ['control','proof'] for s in stages]+[folder/arm/'program.o' for arm in ['control','proof']])
  shutil.rmtree(folder)
 selected=rows[:a.limit] if a.limit else rows
 with ThreadPoolExecutor(max_workers=a.jobs) as pool:
  for n,f in enumerate(as_completed([pool.submit(one,r) for r in selected if not (out/'rows'/(str(r['id'])+'.json.gz')).exists()]),1):
   f.result()
   if n%25==0:print('matched source compilation',n,'/',len(selected),flush=True)
elif a.stage=='prepare':
 records={r['id']:read(out/'rows'/(str(r['id'])+'.json.gz')) for r in rows}
 inventory=list(csv.DictReader(gzip.open(BASE/'functions.tsv.gz','rt'),delimiter='\t'));graph={r['function']:r for r in inventory};ids={r['function']:r['id'] for r in inventory}
 graph.update({r['function']:r for r in csv.DictReader(gzip.open(BASE/'source-functions.tsv.gz','rt'),delimiter='\t')})
 data={i:dict(compiled=r.get(a.arm,{}).get('compiled',False),function=r['function']) for i,r in records.items()}
 def one(row):
  index=str(row['id']);receipt=out/a.arm/'preparation'/(index+'.json.gz')
  if receipt.exists() or not data[row['id']]['compiled']:return
  folder=work/('prepare-'+a.arm)/index;folder.mkdir(parents=True,exist_ok=True);available=available_compiled_members(row['function'],graph,data)
  for name in available:
   if a.arm=='proof':blob=gzip.decompress((out/'proof/units'/(str(ids[name])+'.bc.gz')).read_bytes())
   else:
    with zipfile.ZipFile(BASE/'module-sources.zip') as archive:blob=gzip.decompress(archive.read('units/'+str(ids[name])+'.bc.gz'))
   (folder/(str(ids[name])+'.bc')).write_bytes(blob)
  (folder/'members').write_text('\n'.join(sorted(available))+'\n');(folder/'units.tsv').write_text('function\tunit\n'+''.join(n+'\t'+str(folder/(str(ids[n])+'.bc'))+'\n' for n in sorted(available)))
  result=dict(id=row['id'],function=row['function'],members=sorted(available))
  try:
   command(a.arm+'-link/'+index,[work/'linker','--compiled-units','--units',folder/'units.tsv','--members',folder/'members','--entry',row['function'],'--out',folder/'source.bc','--graph',folder/'graph.tsv'])
   command(a.arm+'-driver/'+index,[work/'driver','--input',folder/'source.bc','--entry',row['function'],'--btf',wk.CANONICAL/'vmlinux.btf','--out',folder/'driver.bc'])
   command(a.arm+'-emit/'+index,['llc-18','-mtriple=bpf','-mcpu=v4','-filetype=obj',folder/'driver.bc','-o',folder/'program.o'])
   symbols=subprocess.check_output(['llvm-readelf-18','--symbols','--wide',folder/'program.o'],text=True)
   count=sum(len(s.split())>=8 and s.split()[3]=='FUNC' and s.split()[6]!='UND' for s in symbols.splitlines());assert count<=256
   result.update(rc=0,elf_functions=count);pack(out/a.arm/'load-objects'/(index+'.o.gz'),(folder/'program.o').read_bytes());shutil.rmtree(folder)
  except subprocess.CalledProcessError as error:result.update(rc=error.returncode,cause=(error.stderr or error.stdout or b'preparation refused').decode(errors='replace').strip().split('\n')[-1])
  pack(receipt,result)
 with ThreadPoolExecutor(max_workers=a.jobs) as pool:
  for n,f in enumerate(as_completed([pool.submit(one,r) for r in rows]),1):
   f.result()
   if n%100==0:print(a.arm,'preparation',n,'/827',flush=True)
elif a.stage=='load':
 target=out/a.arm;(target/'field-authority.tsv.gz').write_bytes((BASE/'field-authority.tsv.gz').read_bytes())
 ready=sorted(int(p.name.split('.')[0]) for p in (target/'load-objects').glob('*.o.gz'))
 for first in range(0,len(ready),64):
  group=first//64
  if (target/'kvm'/(str(group)+'.tar.gz')).exists():continue
  done=wk.guest(work,target,ready[first:first+64],group,4);assert set(done)==set(ready[first:first+64])
  print(a.arm,'KVM group',group+1,'/',(len(ready)+63)//64,flush=True)
wk.CACHE.snapshot();wk.CACHE.close();print(a.stage,'complete',flush=True)
