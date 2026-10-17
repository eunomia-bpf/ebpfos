#!/usr/bin/env python3
"""Incremental guard experiment; reuse only identical earlier program receipts."""
import argparse,csv,gzip,hashlib,json,os,shlex,subprocess,sys
from concurrent.futures import ThreadPoolExecutor,as_completed
from pathlib import Path
HERE=Path(__file__).resolve().parent;ROOT=next(p for p in HERE.parents if (p / 'AGENTS.md').is_file())
BASE=ROOT/'results/proto-sched-explicit-checks-20261016-01';PARENT=ROOT/'results/proto-sched-global-word-checks-20261016-01';PRIOR=HERE / '../sched-explicit-checks'
sys.path.insert(0,str(ROOT/'experiments/wk-whole-kernel'))
import run as wk
from hub_sources import snapshot
p=argparse.ArgumentParser();p.add_argument('--out',type=Path,required=True);p.add_argument('--stage',choices=['build','shape','prepare','load'],required=True);p.add_argument('--jobs',type=int,default=4);a=p.parse_args();out=a.out.resolve();w=out/'work';w.mkdir(parents=True,exist_ok=True)
def read(p):return json.loads(gzip.decompress(p.read_bytes()))
def pack(p,v):p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(gzip.compress(v if isinstance(v,bytes) else json.dumps(v,sort_keys=True).encode()))
identity=read(BASE/'identity.json.gz');image=Path(identity['frozen']['kernel_build']);wk.KERNEL_BUILD=image;wk.BPF_CPU='v4'
env=dict(os.environ,EBPFOS_TYPE_BTF=str(image/'vmlinux'))
def command(label,argv):
 argv=list(map(str,argv));r=subprocess.run(argv,capture_output=True,env=env);pack(out/(label+'.gz'),json.dumps(dict(argv=argv,rc=r.returncode)).encode()+b'\n'+r.stdout+r.stderr);r.check_returncode();return r.stdout
rows=list(csv.DictReader((PRIOR/'functions.csv').open()));compiled=[r for r in rows if r['checked_compiled']=='True'];assert len(rows)==827 and len(compiled)==562
if a.stage=='build':
 frozen_root=PARENT/'work/sources'/identity['frozen']['git'];assert frozen_root.is_dir()
 flags=shlex.split(subprocess.check_output(['llvm-config-18','--cxxflags','--ldflags','--libs','core','passes','analysis','transformutils','object'],text=True))
 command('build',['clang++-18','-O2','-shared','-fPIC',*flags,'-std=c++17','-I'+str(frozen_root),'-I'+str(ROOT/'kernel/tools/lib'),'-I'+str(ROOT/'kernel/tools/include'),HERE/'check.cpp','-l:libbpf.so.1','-lelf','-lz','-lzstd','-o',w/'checks.so'])
 for name in ['loader','driver','linker']:(w/name).symlink_to(BASE/'work'/name) if not (w/name).exists() else None
 pack(out/'identity.json.gz',dict(parent=str(PARENT),parent_commit='00e7df19d0f7ab50ffd2edd965d235f9bf44bcb4',baseline=str(BASE),image=str(image),image_sha256=identity['frozen']['input']['image'],compiler=identity['frozen']['git'],prototype_sha256=hashlib.sha256((HERE/'check.cpp').read_bytes()).hexdigest()))
elif a.stage=='shape':
 def one(row):
  index=row['id'];record=out/'rows'/(index+'.json.gz')
  if record.exists():return
  folder=w/'shape'/index;folder.mkdir(parents=True,exist_ok=True);source=folder/'source.bc';source.write_bytes(gzip.decompress((PARENT/'units'/(index+'.bc.gz')).read_bytes()))
  text=command('shape/'+index,['opt-18','-load-pass-plugin='+str(w/'checks.so'),'-passes=proto-percpu-operand-check,verify',source,'-o',folder/'after.bc']);d=json.loads(text)
  if d['operand_checks']:
   pack(out/'units'/(index+'.bc.gz'),(folder/'after.bc').read_bytes());command('codegen/'+index,['llc-18','-mtriple=bpf','-mcpu=v4','-filetype=obj',folder/'after.bc','-o',folder/'program.o'])
  else:(out/'units').mkdir(exist_ok=True);os.link(PARENT/'units'/(index+'.bc.gz'),out/'units'/(index+'.bc.gz'))
  pack(record,dict(id=index,function=row['function'],**d));__import__('shutil').rmtree(folder)
 with ThreadPoolExecutor(max_workers=a.jobs) as pool:
  for n,f in enumerate(as_completed([pool.submit(one,r) for r in compiled]),1):
   f.result()
   if n%100==0:print('operand source units',n,'/562',flush=True)
elif a.stage=='prepare':
 changed={read(p)['function'] for p in (out/'rows').glob('*') if read(p)['operand_checks']}
 affected=[]
 for row in compiled:
  prep=read(BASE/'checked/preparation'/(row['id']+'.json.gz'))
  if changed&set(prep['members']):affected.append(row)
 pack(out/'affected.json.gz',dict(changed=sorted(changed),affected=[r['id'] for r in affected]))
 units=w/'units';units.mkdir(exist_ok=True)
 for row in compiled:(units/(row['id']+'.bc')).write_bytes(gzip.decompress((out/'units'/(row['id']+'.bc.gz')).read_bytes()))
 ids={r['function']:r['id'] for r in compiled}
 def one(row):
  index=row['id'];folder=w/'prepare'/index;folder.mkdir(parents=True,exist_ok=True)
  members=read(BASE/'checked/preparation'/(index+'.json.gz'))['members']
  # The five refused source units are not native fallback candidates. An
  # affected caller with one of them retains its existing open failure.
  if not set(members)<=ids.keys():pack(out/'preparation'/(index+'.json.gz'),dict(rc=-2,cause='uncompiled real provider',function=row['function']));return
  (folder/'members').write_text('\n'.join(members)+'\n');(folder/'units.tsv').write_text('function\tunit\n'+''.join(n+'\t'+str(units/(ids[n]+'.bc'))+'\n' for n in members))
  try:
   command('link/'+index,[w/'linker','--compiled-units','--units',folder/'units.tsv','--members',folder/'members','--entry',row['function'],'--out',folder/'source.bc','--graph',folder/'graph.tsv'])
   command('driver/'+index,[w/'driver','--input',folder/'source.bc','--entry',row['function'],'--btf',wk.CANONICAL/'vmlinux.btf','--out',folder/'driver.bc'])
   command('emit/'+index,['llc-18','-mtriple=bpf','-mcpu=v4','-filetype=obj',folder/'driver.bc','-o',folder/'program.o'])
   object=(folder/'program.o').read_bytes();prior=PARENT/'load-objects'/(index+'.o.gz');prior=prior if prior.exists() else BASE/'checked/load-objects'/(index+'.o.gz');before=gzip.decompress(prior.read_bytes());pack(out/'load-objects'/(index+'.o.gz'),object)
   symbols=subprocess.check_output(['llvm-readelf-18','--symbols','--wide',folder/'program.o'],text=True);functions=sum(len(l.split())>=8 and l.split()[3]=='FUNC' and l.split()[6]!='UND' for l in symbols.splitlines())
   pack(out/'preparation'/(index+'.json.gz'),dict(rc=0,function=row['function'],identical_program=object==before,elf_functions=functions,sha256=hashlib.sha256(object).hexdigest()))
  except subprocess.CalledProcessError as e:pack(out/'preparation'/(index+'.json.gz'),dict(rc=e.returncode,function=row['function'],cause=str(e)))
  __import__('shutil').rmtree(folder)
 with ThreadPoolExecutor(max_workers=a.jobs) as pool:
  for f in as_completed([pool.submit(one,r) for r in affected]):f.result()
 print('changed units',len(changed),'affected roots',len(affected),flush=True)
elif a.stage=='load':
 (out/'field-authority.tsv.gz').write_bytes((BASE/'checked/field-authority.tsv.gz').read_bytes())
 ready=[int(p.name.split('.')[0]) for p in (out/'load-objects').glob('*.o.gz') if not read(out/'preparation'/(p.name.split('.')[0]+'.json.gz'))['identical_program']]
 for id in ready:assert read(out/'preparation'/(str(id)+'.json.gz'))['elf_functions']<=256
 for n in range(0,len(ready),64):
  result=wk.guest(w,out,ready[n:n+64],n//64,4);assert set(result)==set(ready[n:n+64])
print(a.stage,'complete',flush=True)
