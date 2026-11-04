#!/usr/bin/env python3
"""Replay only changed diagnostic callers around retained compiled globals."""
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
import argparse,csv,datetime,gzip,hashlib,json,os,shlex,subprocess,sys,zipfile
ROOT=Path(__file__).resolve().parents[3];HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent))
import run as runner
from cache import Cache
SOURCE=ROOT/'results/wk-open-image-20261017T055349Z'
TOOLS=ROOT/'.build/wk-whole-kernel/wk-open-image-20261017T055349Z'
IMAGE=Path('/workspaces/canonical/wk-live-20261017/runtime358/image')
BUILD=ROOT/'.build/wk-caller-input-current'
STATE=ROOT/'.build/wk-whole-kernel/caller-input-current.json'

def pack(path,value):
 path.parent.mkdir(parents=True,exist_ok=True)
 data=value if isinstance(value,bytes)else json.dumps(value,sort_keys=True).encode()
 path.write_bytes(gzip.compress(data,mtime=0))

def table(name,rows):
 with(HERE/(name+'.csv')).open('w')as f:
  w=csv.DictWriter(f,fieldnames=list(rows[0]),lineterminator='\n');w.writeheader();w.writerows(rows)
 assert(HERE/(name+'.csv')).stat().st_size<=1000000

def configure(raw):
 runner.KERNEL_BUILD=IMAGE;runner.BPF_CPU='v4'
 runner.CACHE=Cache(ROOT/'results/wk-cache',raw)
 identity=json.loads(gzip.decompress((SOURCE/'identity.json.gz').read_bytes()))
 runner.CACHE.context=dict(identity['input'])
 return identity

def command(raw,label,argv,inputs,outputs,env=None,dependencies=()):
 rc,text=runner.cached_command(label,argv,raw/(label+'.gz'),inputs,outputs,env,timeout=600,dependencies=dependencies)
 if rc:raise RuntimeError(label+': '+text[-2500:])

def prepare(resume=False):
 if STATE.exists()and not resume:raise RuntimeError('Preserve the previous caller replay')
 if resume:
  s=json.loads(STATE.read_text());raw=Path(s['raw']);assert not(raw/'kvm').exists()
 else:
  name='wk-caller-inputs-'+datetime.datetime.now(datetime.timezone.utc).strftime('%Y%m%dT%H%M%SZ')
  raw=ROOT/'results'/name;raw.mkdir();BUILD.mkdir()
 rows=[r for r in csv.DictReader((ROOT/'archive/history/wk-runs/wk-entry-contract-triage-20261018/caller-details.csv').open())if r['cause']=='caller_contract: incompatible user-address representation']
 assert len(rows)==106
 s=dict(raw=str(raw),build=str(BUILD),phase='preparing; no new KVM result',source_run=str(SOURCE),image=str(IMAGE),candidates=len(rows),new_original_body_compiles=0)
 STATE.write_text(json.dumps(s));pack(raw/'setup.json.gz',s);table('candidates',rows)
 (HERE/'analysis.md').write_text(f'''# Respect existing user-address contracts in load-only callers

Raw:`{raw.relative_to(ROOT)}/`. Preparation only;no new KVM verdict or link claim.
All106 originals compiled in the existing census but their load-test callers
passed map pointers to user-address-value arguments. The complete real global
bodies and their existing contracts are retained. Only the diagnostic caller
changes;it is never executed. No new field fact,native body,placeholder,verifier
rule,budget or KOperation is introduced. The same runtime358 image/configuration,
4 CPUs/4096MiB and inherited limits remain. Canonical inputs stay in place.
Content-addressed host/verdict caches are used;all original-body compilation is
reused. Analysis/CSV are pushed before raw or owned rebuildable inputs retire.
''')
 identity=configure(raw)
 # Existing actual SDK/link library; never copy a canonical image or BTF.
 sdk=ROOT/'.build/rt-scheduler-frontier-20261015-07'
 flags=shlex.split(subprocess.check_output(['llvm-config-18','--cxxflags','--ldflags','--system-libs','--libs','core','irreader','bitwriter'],text=True))
 src=ROOT/'tools/componentizer/whole_kernel/batch_driver.cpp'
 argv=['clang++-18','-O2',*flags,'-std=c++17','-I'+str(sdk/'kernel-source/tools/lib'),'-I'+str(sdk/'kernel-source/tools/include'),src,sdk/'libbpf/libbpf.a','-lelf','-lz','-lzstd','-o',BUILD/'driver']
 deps=shlex.split(subprocess.check_output(list(map(str,[*argv[:-2],'-MM','-MT','output'])),text=True).replace('\\\n',' ').split(':',1)[1])
 command(raw,'build/driver',argv,{str(p):Path(p)for p in deps},{'driver':BUILD/'driver'},dependencies=[sdk/'libbpf/libbpf.a'])
 with zipfile.ZipFile(raw/'source-inputs.zip','w',zipfile.ZIP_DEFLATED)as z:
  for p in sorted({Path(p).resolve()for p in deps}):
   if p.is_relative_to(ROOT):z.write(p,str(p.relative_to(ROOT)))
  z.write(Path(__file__),'run.py')
  z.write(sdk/'libbpf/libbpf.a','link/libbpf.a')
  for name in ['driver','bpf-codegen','loader','result-codec']:z.write(TOOLS/name,'frozen-tools/'+name)
 env=dict(os.environ,EBPFOS_TYPE_BTF=str(IMAGE/'vmlinux'))
 def one(r):
  index=int(r['id']);w=BUILD/str(index);w.mkdir(exist_ok=True);unit=w/'source.bc';unit.write_bytes(gzip.decompress((SOURCE/'units'/f'{index}.bc.gz').read_bytes()))
  pack(raw/'derived'/f'{index}-source.bc.gz',unit.read_bytes())
  # Emit both callers from the identical retained unit. Compare every actual
  # source definition, including real generated callees, with llvm-diff.
  text=subprocess.check_output(['llvm-dis-18',unit,'-o','-'],text=True)
  import re
  names=re.findall(r'^define .*?@([^ (]+)\(',text,re.M)
  for arm,driver in [('before',TOOLS/'driver'),('after',BUILD/'driver')]:
   output=w/(arm+'.bc')
   command(raw,f'host/{index}-{arm}',[driver,'--input',unit,'--entry',r['function'],'--btf',runner.CANONICAL/'vmlinux.btf','--out',output,*(['--published-contracts']if arm=='after'else[])],{'source':unit},{'driver':output},env)
   command(raw,f'host/{index}-{arm}-body-diff',['llvm-diff-18',unit,output,*names],{'source':unit,'driver':output},{})
   obj=w/(arm+'.o')
   command(raw,f'host/{index}-{arm}-codegen',[TOOLS/'bpf-codegen',*runner.codegen_flags(),output,'-o',obj],{'driver':output},{'object':obj})
   pack(raw/'load-objects'/f'{index*2+(arm=="after")}.o.gz',obj.read_bytes())
   pack(raw/'derived'/f'{index}-{arm}.bc.gz',output.read_bytes())
  fields=SOURCE/'batches'/f'{int(r["batch"]):04d}'/'link'/str(index)/'field-authority.tsv.gz'
  for n in (index*2,index*2+1):pack(raw/'link'/str(n)/'field-authority.tsv.gz',gzip.decompress(fields.read_bytes()))
  same=(w/'before.o').read_bytes()==(w/'after.o').read_bytes()
  return dict(id=index,function=r['function'],batch=r['batch'],unchanged_source_definitions=len(names),caller_object_changed=not same,source_sha256=hashlib.sha256(unit.read_bytes()).hexdigest())
 with ThreadPoolExecutor(max_workers=4)as pool:measured=list(pool.map(one,rows))
 table('host-controls',measured);s.update(phase='callers prepared; original globals unchanged; KVM pending',changed_callers=sum(r['caller_object_changed']for r in measured));STATE.write_text(json.dumps(s));runner.CACHE.snapshot();print(json.dumps(s),flush=True)

def verify():
 s=json.loads(STATE.read_text());raw=Path(s['raw']);configure(raw)
 # Reuse the exact loader and bounded guest transport; code and data checks
 # remain those of the original census. Only derived objects are staged.
 for name in ['loader','result-codec']:
  (BUILD/name).symlink_to(TOOLS/name)
 rows={}
 for r in csv.DictReader((HERE/'host-controls.csv').open()):
  for arm in (0,1):
   index=int(r['id'])*2+arm
   rows[index]=dict(id=index,function=r['function'],compiled=True,compiler_stage='compiled',own_body_verdict='not_checked',verification='ready',admitted=False,arm='after'if arm else'before',source_id=int(r['id']))
 runner.verify_all(BUILD,raw,list(rows),rows,1,128)
 pack(raw/'per-function.jsonl.gz',b''.join(json.dumps(r,sort_keys=True).encode()+b'\n'for r in rows.values()))
 s.update(phase='paired KVM loads complete; publication pending');STATE.write_text(json.dumps(s));print(json.dumps(s),flush=True)

if __name__=='__main__':
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('--prepare',action='store_true');p.add_argument('--resume-prepare',action='store_true');p.add_argument('--verify',action='store_true');a=p.parse_args()
 if a.prepare or a.resume_prepare:prepare(a.resume_prepare)
 elif a.verify:verify()
 else:p.error('choose a step')
