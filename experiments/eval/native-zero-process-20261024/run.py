#!/usr/bin/env python3
"""Source-checked object refusal, global native selection and matched livepatch."""
import argparse,gzip,json,os,shlex,subprocess,sys,time
from pathlib import Path
ROOT=Path(__file__).resolve().parents[3]
PIN='51d81cf957475dccdac2a5d87a89827ec3ad3446'
def packed(p,x):p.write_bytes(gzip.compress(json.dumps(x).encode()))
def main():
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('--work',type=Path,required=True);p.add_argument('--out',type=Path,required=True);p.add_argument('--image-build',type=Path,default=Path('/var/tmp/wk-native-zero-process-20261024-01'));p.add_argument('--build-raw',type=Path,default=Path('results/wk-native-zero-build-20261024-01'));p.add_argument('--preflight',type=Path,default=Path('results/wk-native-zero-preflight-20261024-01'));p.add_argument('--repeats',type=int,default=16);p.add_argument('--cases',type=int,default=32);p.add_argument('--cycles',type=int,default=8);p.add_argument('--livepatch-first',action='store_true');a=p.parse_args();w=a.work.resolve();r=a.out.resolve();r.mkdir(parents=True,exist_ok=True);fd=os.open(r/'launch.claim',os.O_CREAT|os.O_EXCL|os.O_WRONLY,0o600);os.close(fd);start=time.monotonic_ns();rc=1
 def run(label,args):
  args=list(map(str,args));q=subprocess.run(args,cwd=ROOT,capture_output=True);packed(r/(label+'-command.json.gz'),dict(argv=args,returncode=q.returncode));(r/(label+'.log.gz')).write_bytes(gzip.compress(q.stdout+q.stderr));q.check_returncode()
 try:
  here=Path(__file__).resolve().parent;w.mkdir(parents=True,exist_ok=True);snap=w/'snapshot';image=a.image_build.resolve()/'image';source=a.image_build.resolve()/'source'
  paths=['runtime/link/host/native_link.cpp','runtime/link/host/native_entries.bpf.c','runtime/link/include/native_entries.h','runtime/link/host/workload.h','runtime/link/include/view_channel.h','experiments/rt-live/workload_processes.h','experiments/eval/livepatch-tty-20261024/control.cpp']
  for n in paths:
   data=subprocess.check_output(['git','show',PIN+':'+n],cwd=ROOT);target=snap/n;target.parent.mkdir(parents=True,exist_ok=True);target.write_bytes(data);(r/('source-'+n.replace('/','__')+'.gz')).write_bytes(gzip.compress(data))
  for n in ['runtime/link/host/object_link.cpp','runtime/link/host/object_views.bpf.c','runtime/link/host/source_compatibility.h','runtime/link/include/object_views.h']:
   data=(ROOT/n).read_bytes();target=snap/n;target.parent.mkdir(parents=True,exist_ok=True);target.write_bytes(data);(r/('source-'+n.replace('/','__')+'.gz')).write_bytes(gzip.compress(data))
  for n in ['control.cpp','probe.h','probe.cpp']:
   target=snap/'experiments/eval/native-zero-process-20261024'/n;target.parent.mkdir(parents=True,exist_ok=True);target.write_bytes((here/n).read_bytes());(r/(n+'.gz')).write_bytes(gzip.compress(target.read_bytes()))
  includes=['-I'+str(image/'tools/bpf/resolve_btfids/libbpf/include'),*['-I'+str(source/d)for d in ['include/uapi','tools/include','tools/lib']]];libs=shlex.split(subprocess.check_output(['llvm-config-18','--link-static','--ldflags','--system-libs','--libs','support'],text=True))
  for name,unit,flag in [('native-manager','native_entries','-DRT_NATIVE_CAPACITY=1'),('object-manager','object_views','-DRT_OBJECT_CAPACITY=1')]:run(name+'-build',['clang-18','-target','bpf','-mcpu=v3','-g','-O2',flag,*includes,'-I/usr/include/x86_64-linux-gnu','-c',snap/'runtime/link/host'/(unit+'.bpf.c'),'-o',w/(name+'.o')])
  for name,unit,flag in [('controller',snap/'experiments/eval/native-zero-process-20261024/control.cpp','-DRT_NATIVE_CAPACITY=1'),('object-controller',snap/'runtime/link/host/object_link.cpp','-DRT_OBJECT_CAPACITY=1')]:run(name+'-build',['clang++-18','-static','-O2','-std=c++17',flag,*includes,'-I/usr/lib/llvm-18/include',unit,image/'tools/bpf/resolve_btfids/libbpf/libbpf.a',*libs,'-lelf','-lz','-lzstd','-o',w/name])
  for name,unit in [('job',snap/'experiments/eval/livepatch-tty-20261024/control.cpp'),('probe',snap/'experiments/eval/native-zero-process-20261024/probe.cpp')]:run(name+'-build',['clang++-18','-O2','-Wall','-Wextra','-Werror','-static',unit,'-o',w/name])
  manifest=w/'manifest.tsv';manifest.write_text('read_zero\twk_before_read_zero\twk_fixed_read_zero\n')
  for label in ['before','fixed']:(w/(label+'-effects.json')).write_bytes(gzip.decompress((a.preflight/(label+'-effects.json.gz')).read_bytes()))
  # Preserve the existing source-check refusal; do not publish around it.
  checks=[dict(op='baseline',function='read_zero',effects='/fixed-effects.json')]
  for label in ['before','fixed']:checks.append(dict(op='prepare',name=label,bindings=[dict(function='read_zero',replacement='wk_'+label+'_read_zero',effects='/'+label+'-effects.json')],expect_errno=-95))
  session=w/'session.jsonl';session.write_text(''.join(json.dumps(x)+'\n'for x in checks));(r/'object-session-input.jsonl.gz').write_bytes(gzip.compress(session.read_bytes()))
  files={name:w/name for name in ['controller','object-controller','job','probe']};files.update({'native-manager.o':w/'native-manager.o','object-manager.o':w/'object-manager.o','manifest.tsv':manifest,'session.jsonl':session,'before-effects.json':w/'before-effects.json','fixed-effects.json':w/'fixed-effects.json'})
  launch='/bin/busybox --install -s /bin\nmkdir -p /tmp\n/object-controller /object-manager.o /session.jsonl > /output/object-controller.log 2>&1\nresult=$?\necho "$result" > /output/object-controller.rc\n[ "$result" -eq 0 ] || exit "$result"\n/controller /native-manager.o /manifest.tsv '+str(a.repeats)+' '+str(a.cases)+' '+str(a.cycles)+' > /output/controller.log 2>&1\nresult=$?\necho "$result" > /output/launch.rc\nexit "$result"\n';(r/'native-launch.sh.gz').write_bytes(gzip.compress(launch.encode()))
  packed(r/'protocol.json.gz',dict(function='read_zero',upstream='ab04de8ec235ab03573e7ef33b21c357ba248b5f',repeats=a.repeats,cases=a.cases,cycles=a.cycles,scope='source-checked object refusal then independent global native trial, not per-process success',selection='one bounded choice among two supplied upstream source versions; no patch synthesis; oracle and holdout public read results',oracle_calls=80,choice_calls=160,global_native_runtime_source=PIN,backend_order='livepatch/native'if a.livepatch_first else'native/livepatch',trust='image-resident native code; no BPF body admission claim'))
  sys.path.insert(0,str(ROOT));from runtime.link.pipeline import guest
  def livepatch():
   run('modules',[sys.executable,here/'modules.py','--work',w/'modules','--out',r/'modules','--build-raw',a.build_raw,'--image-build',a.image_build])
   klp=dict(files);klp.update({'before.ko':w/'modules/wk_zero_before.ko','fixed.ko':w/'modules/wk_zero_fixed.ko'});steps=['/bin/busybox --install -s /bin','mkdir -p /tmp']
   def phase(label,repeats):return [f'/job job /output/{label}-old-job.csv /probe old {repeats} {a.cases} > /output/{label}-old.csv & worker=$!',f'/job job /output/{label}-fixed-job.csv /probe fixed {repeats} {a.cases} > /output/{label}-fixed.csv','result=$?','wait "$worker" || exit 1','[ "$result" -eq 0 ] || exit 1']
   steps+=phase('native',a.repeats)+['/job install /before.ko wk_zero_before > /output/install-before.csv || exit 1']+phase('before',a.repeats)+['/job install /fixed.ko wk_zero_fixed > /output/install-fixed.csv || exit 1']+phase('fixed',a.repeats)+['/job disable unused wk_zero_fixed > /output/disable-fixed.csv || exit 1']+phase('restored',a.repeats)+['/job unload unused wk_zero_fixed > /output/unload-fixed.csv || exit 1']
   for cycle in range(a.cycles):
    for arm in(['native','livepatch']if cycle%2==0 else['livepatch','native']):
     label=f'c{cycle:02d}-{arm}'
     if arm=='livepatch':steps+=[f'/job install /fixed.ko wk_zero_fixed > /output/{label}-install.csv || exit 1']
     steps+=phase(label+'-warm',1)+phase(label,a.repeats)
     if arm=='livepatch':steps+=[f'/job disable unused wk_zero_fixed > /output/{label}-disable.csv || exit 1',f'/job unload unused wk_zero_fixed > /output/{label}-unload.csv || exit 1']
   steps+=['echo 0 > /output/launch.rc'];script='\n'.join(steps)+'\n';(r/'livepatch-launch.sh.gz').write_bytes(gzip.compress(script.encode()));guest(w/'klp',r,image/'arch/x86/boot/bzImage',klp,script,'livepatch',memory_mib=4096,timeout_seconds=240,retire_staging=True);assert gzip.decompress((r/'livepatch/launch.rc.gz').read_bytes()).strip()==b'0'
  if a.livepatch_first:livepatch()
  guest(w/'native',r,image/'arch/x86/boot/bzImage',files,launch,'native-link',memory_mib=4096,timeout_seconds=240,retire_staging=True);rc=int(gzip.decompress((r/'native-link/launch.rc.gz').read_bytes()))
  if not rc and not a.livepatch_first:rc=1;livepatch();rc=0
 finally:packed(r/'runner-exit.json.gz',dict(returncode=rc,elapsed_ns=time.monotonic_ns()-start));(r/'run.py.gz').write_bytes(gzip.compress(Path(__file__).read_bytes()))
 return rc
if __name__=='__main__':raise SystemExit(main())
