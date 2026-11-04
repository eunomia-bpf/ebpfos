#!/usr/bin/env python3
"""Compare standard LLVM BPF backend policies on one retained component IR."""
import argparse,concurrent.futures,gzip,hashlib,importlib.util,json,subprocess,sys,tarfile,time
from pathlib import Path
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[2]
sys.path.insert(0,str(ROOT/'archive/experiments/rt-component-runtime'))
from run_minmax import command,packed,retained_work_members
POLICIES={'reference':['-O2'],'O3':['-O3'],'basic':['-O2','-regalloc=basic'],'pbqp':['-O2','-regalloc=pbqp'],'schedule':['-O2','-enable-misched=true'],'O1':['-O1']}
ACTIVE=None

def direct_diagnostic(out,w,image):
 raw=out/'direct';raw.mkdir();started=time.monotonic();packed(raw/'direct.cpp.gz',(HERE/'direct.cpp').read_bytes())
 groups=json.loads(gzip.decompress((out/'groups.json.gz').read_bytes()));names=[group[0]for group in groups.values()];(w/'direct-manifest.txt').write_text(''.join(name+'\n'for name in names))
 command(raw,['clang++-18','-O2','-Wall','-Wextra','-Werror','-static','-I',ROOT/'kernel/tools/lib','-I',ROOT/'kernel/tools/include',HERE/'direct.cpp',image.parents[3]/'tools/bpf/resolve_btfids/libbpf/libbpf.a','-lelf','-lz','-lzstd','-o',w/'direct-control'],'controller')
 path=ROOT/'archive/experiments/proto/archive/native-abi/percpu-gs-origin/run.py';spec=importlib.util.spec_from_file_location('wk_backend_direct_transport',path);transport=importlib.util.module_from_spec(spec);spec.loader.exec_module(transport)
 files={'control':w/'direct-control','base.o':w/'base.o','manifest.txt':w/'direct-manifest.txt',**{name+'.o':w/(name+'.o')for name in names}}
 transport.guest(raw,w,image,files,'/control > /output/stdout 2> /output/stderr\necho $? > /output/control.rc','direct-admission',timeout=120)
 packed(raw/'cost.json.gz',json.dumps(dict(seconds=time.monotonic()-started,scope='admission-only libbpf diagnostic; no timing or application execution')).encode())
 if gzip.decompress((raw/'direct-admission/control.rc.gz').read_bytes()).strip()!=b'0':raise RuntimeError('direct loader diagnostic failed')

def main():
 global ACTIVE
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('--out',type=Path,required=True)
 p.add_argument('--source-run',type=Path,default=ROOT/'results/wk-sha-owned-inline-20261020-01')
 p.add_argument('--image',type=Path,default=Path('/workspaces/canonical/wk-live-20261017/runtime358/image/arch/x86/boot/bzImage'))
 p.add_argument('--jobs',type=int,default=6);a=p.parse_args();out=a.out.resolve();out.mkdir();ACTIVE=out;w=out/'work';w.mkdir();source=a.source_run.resolve()
 for name in ['run.py','report.py']:packed(out/(name+'.gz'),(HERE/name).read_bytes())
 packed(out/'plan.json.gz',json.dumps(dict(source_run=str(source),policies=POLICIES,image=str(a.image),repeats=2,direct_in_main=True,scope='same already lowered private-inline SHA IR and retained original/unchanged controls; ordinary LLVM backend policies; compiled-only exploratory probes; no native or retention/future comparison'),indent=2).encode())
 names={'prepared.bc','contract','base.o','unchanged.o','manager.o','required.bin','candidate.bin','wksha.so','control'}
 for name,data in retained_work_members(source,names).items():(w/name).write_bytes(data);(w/name).chmod(0o755)
 packed(out/'prepared.bc.gz',(w/'prepared.bc').read_bytes());packed(out/'control.cpp.gz',gzip.decompress((source/'control.cpp.gz').read_bytes()))
 def emit(item):
  name,flags=item;raw=out/name;raw.mkdir();target=w/(name+'.o');started=time.monotonic()
  try:
   command(raw,['llc-18','-mtriple=bpf','-mcpu=v3',*flags,'-filetype=obj',w/'prepared.bc','-o',target],'emit')
  except RuntimeError:
   log=gzip.decompress((raw/'emit.log.gz').read_bytes()).decode(errors='replace');message=next((line for line in log.splitlines()if 'error:'in line.lower()),log.splitlines()[-1]);return dict(policy=name,flags=flags,status='compiler_failure',message=message,seconds=time.monotonic()-started)
  packed(raw/'proposal.o.gz',target.read_bytes())
  command(raw,[w/'contract',target,'rt_sha_apply',w/(name+'-contract.bin'),w/(name+'-contract.json'),'--storage-type','wk_sha_owner'],'candidate-contract')
  if(w/(name+'-contract.bin')).read_bytes()!=(w/'required.bin').read_bytes():return dict(policy=name,flags=flags,status='contract_failure',seconds=time.monotonic()-started)
  command(raw,['llvm-nm-18','-S','--defined-only',target],'source-instructions')
  packed(raw/'context.json.gz',json.dumps(dict(agent_optimization='inline private helpers',backend_policy=name,backend_flags=flags,source_run=str(source))).encode())
  packed(raw/'compile-clock.json.gz',json.dumps(dict(seconds=time.monotonic()-started)).encode())
  return dict(policy=name,flags=flags,status='compiled',object_sha256=hashlib.sha256(target.read_bytes()).hexdigest(),seconds=time.monotonic()-started)
 with concurrent.futures.ThreadPoolExecutor(max_workers=a.jobs)as pool:emitted=list(pool.map(emit,POLICIES.items()))
 reference=gzip.decompress((source/'proposal.o.gz').read_bytes());assert(w/'reference.o').read_bytes()==reference,'reference backend does not reproduce the retained source object'
 groups={};old_hash=hashlib.sha256(reference).hexdigest()
 for row in emitted:
  if row['status']=='compiled':groups.setdefault(row['object_sha256'],[]).append(row['policy'])
 packed(out/'emission.json.gz',json.dumps(emitted,indent=2).encode());packed(out/'groups.json.gz',json.dumps(groups,indent=2).encode())
 files={name:w/name for name in ['base.o','unchanged.o','manager.o','required.bin','candidate.bin','wksha.so','control']}
 for name,path in [('openssl','/usr/bin/openssl'),('ld.so','/lib64/ld-linux-x86-64.so.2')]+[(name,'/lib/x86_64-linux-gnu/'+name)for name in ['libcrypto.so.3','libssl.so.3','libc.so.6','libm.so.6','libstdc++.so.6','libgcc_s.so.1','libbpf.so.1','libelf.so.1','libz.so.1','libzstd.so.1']]:files[name]=Path(path).resolve()
 pattern=bytes((i*29+7)&255 for i in range(256))
 for size in [0,1,55,56,63,64,65,1024,4096,65536,1048576]:
  path=w/('input-'+str(size));path.write_bytes((pattern*((size+255)//256))[:size]);files[path.name]=path
 path=ROOT/'archive/experiments/proto/archive/native-abi/percpu-gs-origin/run.py';spec=importlib.util.spec_from_file_location('wk_backend_transport',path);transport=importlib.util.module_from_spec(spec);spec.loader.exec_module(transport)
 for identity,names in groups.items():
  if identity==old_hash:continue
  name=names[0];raw=out/name;selected=dict(files,**{'proposal.o':w/(name+'.o')})
  for repeat in [1,2]:
   label='probe'if repeat==1 else 'probe-2'
   transport.guest(raw,w,a.image,selected,f'/control compiled {repeat} 0 > /output/stdout 2> /output/stderr\necho $? > /output/control.rc',name+'-'+label,timeout=240)
   # Keep the report protocol's conventional directories; transport labels
   # are unique in the shared work root to avoid reusing a prior guest tree.
   (raw/(name+'-'+label)).rename(raw/label)
   if gzip.decompress((raw/label/'control.rc.gz').read_bytes()).strip()!=b'0':break
   print(name+'/'+label+' complete',flush=True)
 direct_diagnostic(out,w,a.image)


if __name__=='__main__':
 started=time.monotonic()
 try:main()
 finally:
  if ACTIVE:
   packed(ACTIVE/'attempt-clock.json.gz',json.dumps(dict(seconds=time.monotonic()-started,failure=sys.exc_info()[0].__name__ if sys.exc_info()[0]else None)).encode())
   with tarfile.open(ACTIVE/'work.tar.gz','w:gz')as archive:
    for path in(ACTIVE/'work').iterdir():
     if not path.name.endswith('-guest'):archive.add(path,arcname='work/'+path.name)

 if ACTIVE:
  spec=importlib.util.spec_from_file_location("wk_backend_final_report",HERE/"report.py");reader=importlib.util.module_from_spec(spec);spec.loader.exec_module(reader);reader.report(ACTIVE)
