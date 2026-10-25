#!/usr/bin/env python3
"""Run the real stable TTY fix with global native and livepatch binding."""
import argparse,gzip,json,os,subprocess,sys,time
from pathlib import Path
ROOT=Path(__file__).resolve().parents[3]
def packed(p,v):p.write_bytes(gzip.compress(json.dumps(v).encode()))
def main():
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('--work',type=Path,required=True);p.add_argument('--out',type=Path,required=True);p.add_argument('--image-build',type=Path,default=Path('/var/tmp/wk-native-tty-global-20261024-01'));p.add_argument('--build-image',action='store_true');p.add_argument('--repeats',type=int,default=128);p.add_argument('--cycles',type=int,default=8);p.add_argument('--livepatch-first',action='store_true',help='reverse the backend guest order for an independent repetition');a=p.parse_args();w=a.work.resolve();r=a.out.resolve();r.mkdir(parents=True,exist_ok=True);fd=os.open(r/'launch.claim',os.O_CREAT|os.O_EXCL|os.O_WRONLY,0o600);os.close(fd);start=time.monotonic_ns();rc=1
 def run(label,args):
  args=list(map(str,args));q=subprocess.run(args,cwd=ROOT,capture_output=True);packed(r/(label+'-command.json.gz'),dict(argv=args,returncode=q.returncode));(r/(label+'.log.gz')).write_bytes(gzip.compress(q.stdout+q.stderr));q.check_returncode();return q.stdout
 try:
  here=Path(__file__).resolve().parent;build=a.image_build.resolve();w.mkdir(parents=True,exist_ok=True)
  if a.build_image:run('image-build',[sys.executable,here/'build.py','--work',build,'--out',r/'image-build'])
  source=build/'source';image=build/'image';snap=w/'snapshot'
  paths=['experiments/eval/native-tty-global-20261024/control.cpp','runtime/link/host/native_link.cpp','runtime/link/host/native_entries.bpf.c','runtime/link/host/workload.h','runtime/link/include/native_entries.h','runtime/link/include/view_channel.h','experiments/rt-live/workload_processes.h','experiments/eval/livepatch-tty-20261024/control.cpp','experiments/eval/livepatch-tty-20261024/probe.cpp','experiments/eval/stable-tty-process-20261024/probe.cpp']
  for n in paths:
   data=(ROOT/n).read_bytes();target=snap/n;target.parent.mkdir(parents=True,exist_ok=True);target.write_bytes(data);(r/('source-'+n.replace('/','__')+'.gz')).write_bytes(gzip.compress(data))
  includes=['-I'+str(image/'tools/bpf/resolve_btfids/libbpf/include'),*['-I'+str(source/d)for d in ['include/uapi','tools/include','tools/lib']]]
  flags=['-DRT_NATIVE_CAPACITY=1'];run('manager-build',['clang-18','-target','bpf','-mcpu=v3','-g','-O2',*flags,*includes,'-I/usr/include/x86_64-linux-gnu','-c',snap/'runtime/link/host/native_entries.bpf.c','-o',w/'manager.o'])
  import shlex
  libs=shlex.split(subprocess.check_output(['llvm-config-18','--link-static','--ldflags','--system-libs','--libs','support'],text=True))
  run('controller-build',['clang++-18','-static','-O2','-std=c++17',*flags,*includes,'-I/usr/lib/llvm-18/include',snap/'experiments/eval/native-tty-global-20261024/control.cpp',image/'tools/bpf/resolve_btfids/libbpf/libbpf.a',*libs,'-lelf','-lz','-lzstd','-o',w/'controller'])
  for name,filename in [('job','control.cpp'),('probe','probe.cpp')]:run(name+'-build',['clang++-18','-O2','-Wall','-Wextra','-Werror','-static',snap/'experiments/eval/livepatch-tty-20261024'/filename,'-o',w/name])
  manifest=w/'manifest.tsv';manifest.write_text('tty_termios_encode_baud_rate\twk_before_tty_termios_encode_baud_rate\twk_fixed_tty_termios_encode_baud_rate\n');(r/'manifest.tsv.gz').write_bytes(gzip.compress(manifest.read_bytes()))
  launch='/bin/busybox --install -s /bin\nmkdir -p /tmp\n/controller /manager.o /manifest.tsv '+str(a.repeats)+' '+str(a.cycles)+' > /output/controller.log 2>&1\nresult=$?\necho "$result" > /output/launch.rc\nexit "$result"\n';(r/'launch.sh.gz').write_bytes(gzip.compress(launch.encode()))
  packed(r/'protocol.json.gz',dict(scope='global native binding; both process groups change together; no per-process trial',trust='image-resident native source versions',historical_replay=True,stable='49c90d012ab47625e0b41a1d8d49b3ce1ca8a5a7',function='tty_termios_encode_baud_rate',repeats=a.repeats,cycles=a.cycles,steady='alternate native/fixed-linked arm order per cycle; four-repeat warm-up; same two-group TTY probe and wait4 job wrapper as livepatch',timing='whole worker child CPU and wall; no individual function price',publication='existing single-export global ftrace binding; not multi-export atomic transaction',private_kernel_text_pages=False,backend_order='livepatch then native'if a.livepatch_first else'native then livepatch'))
  sys.path.insert(0,str(ROOT));from runtime.link.pipeline import guest
  def livepatch():
   run('matched-modules',[sys.executable,here/'modules.py','--work',w/'modules','--out',r/'modules','--image-build',build])
   run('matched-livepatch',[sys.executable,ROOT/'experiments/eval/livepatch-tty-20261024/run.py','--work',w/'livepatch','--out',r/'livepatch','--image-build',build,'--modules',w/'modules','--repeats',str(a.repeats),'--cycles',str(a.cycles)])
  if a.livepatch_first:livepatch()
  guest(w,r,image/'arch/x86/boot/bzImage',{'controller':w/'controller','manager.o':w/'manager.o','manifest.tsv':manifest,'job':w/'job','probe':w/'probe'},launch,'native-link',memory_mib=4096,timeout_seconds=240,retire_staging=True)
  rc=int(gzip.decompress((r/'native-link/launch.rc.gz').read_bytes()))
  if not rc and not a.livepatch_first:
   rc=1;livepatch();rc=0

 finally:
  packed(r/'runner-exit.json.gz',dict(returncode=rc,elapsed_ns=time.monotonic_ns()-start));(r/'run.py.gz').write_bytes(gzip.compress(Path(__file__).read_bytes()))
 return rc
if __name__=='__main__':raise SystemExit(main())
