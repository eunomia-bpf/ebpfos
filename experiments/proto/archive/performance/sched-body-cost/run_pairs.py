#!/usr/bin/env python3
"""Paired compiler changes on two measured scalar scheduler bodies."""
from pathlib import Path
import argparse,gzip,importlib.util,json,resource,shlex,shutil,subprocess,traceback
HERE=Path(__file__).resolve().parent;ROOT=next(p for p in HERE.parents if (p / 'AGENTS.md').is_file());KERNEL=ROOT/'.build/kvm-test-kernel-x86_64';CANON=Path('/workspaces/canonical/20261006-2d3e88d9f')
PAIRS=[('4600','__accumulate_pelt_segments','table'),('4873','calc_load_n','shift'),('4873','calc_load_n','factor')]
def pack(p,b):p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(gzip.compress(b))
def main():
 resource.setrlimit(resource.RLIMIT_CORE,(0,0));p=argparse.ArgumentParser();p.add_argument('--out',type=Path,required=True);p.add_argument('--stage',choices=['build','native','compiled'],required=True);a=p.parse_args();out=a.out.resolve();w=out/'work';attempts=out/'attempts';label=f'{len(list(attempts.iterdir()))+1:02}-paired-{a.stage}';receipt=attempts/label;receipt.mkdir()
 for f in HERE.iterdir():
  if f.is_file():pack(receipt/(f.name+'.gz'),f.read_bytes())
 def command(name,args):
  args=list(map(str,args));r=subprocess.run(args,capture_output=True);pack(receipt/(name+'.log.gz'),json.dumps(dict(argv=args,rc=r.returncode)).encode()+b'\n'+r.stdout+r.stderr)
  if r.returncode:raise RuntimeError(name+': '+r.stderr.decode(errors='replace')[-3000:])
  return r.stdout
 try:
  if a.stage=='build':
   flags=shlex.split(command('llvm-flags',['llvm-config-18','--cxxflags','--ldflags','--system-libs','--libs','core','irreader','bitwriter','transformutils','analysis','linker']).decode());command('changes',['clang++-18','-O2',*flags,'-std=c++17',HERE/'changes.cpp','-o',w/'changes'])
   for uid,name,variant in PAIRS:
    stem=uid+'-'+variant;command(stem,[w/'changes',w/(uid+'-base-final.bc'),variant,w/(stem+'.bc')]);command(stem+'-pair',[w/'changes',w/(uid+'-base-final.bc'),'pair',w/(stem+'.bc'),w/(stem+'-paired.bc')]);command(stem+'-verify',['opt-18','-passes=globaldce,verify',w/(stem+'-paired.bc'),'-o',w/(stem+'-paired-final.bc')]);command(stem+'-emit',['llc-18','-mtriple=bpf','-mcpu=v3','-filetype=obj',w/(stem+'-paired-final.bc'),'-o',w/(stem+'-paired.o')]);pack(out/(stem+'-paired.o.gz'),(w/(stem+'-paired.o')).read_bytes());pack(out/(stem+'-paired.ll.gz'),command(stem+'-ir',['llvm-dis-18',w/(stem+'-paired-final.bc'),'-o','-']))
   module=w/'module'
   for n in ['carrier.c','abi.h']:shutil.copyfile(HERE/n,module/n)
   command('module',['make','-C',ROOT/'kernel','O='+str(KERNEL),'M='+str(module),'-j2','modules']);pack(out/'paired-carrier.ko.gz',(module/'sched_carrier.ko').read_bytes());pack(out/'paired-carrier-disassembly.log.gz',command('disasm',['objdump','-drw',module/'sched_carrier.o']))
   inc=['-I',ROOT/'kernel/tools/lib','-I',ROOT/'kernel/tools/include/uapi','-I','/usr/include/x86_64-linux-gnu'];command('control',['clang++-18','-O2','-static',*inc,HERE/'paired_control.cpp',CANON/'libbpf-current-cc0b.a','-lelf','-lz','-lzstd','-o',w/'paired-control']);pack(out/'paired-control.gz',(w/'paired-control').read_bytes());(w/'pairs.txt').write_text(''.join(' '.join(r)+'\n' for r in PAIRS));print('paired builds complete',flush=True);return
  helper=HERE / '../../native-abi/percpu-gs-origin/run.py';spec=importlib.util.spec_from_file_location('transport',helper);t=importlib.util.module_from_spec(spec);spec.loader.exec_module(t)
  files={'control':w/'paired-control','sched_carrier.ko':w/'module/sched_carrier.ko','pairs.txt':w/'pairs.txt'}|{uid+'-'+variant+'-paired.o':w/(uid+'-'+variant+'-paired.o') for uid,name,variant in PAIRS}
  launch='/bin/busybox insmod /sched_carrier.ko > /output/module.log 2>&1\necho $? > /output/module.rc\n/control '+a.stage+' > /output/control.txt 2> /output/control.log\necho $? > /output/control.rc\nunload=1\nfor i in 1 2 3 4 5 6 7 8 9 10; do /bin/busybox rmmod sched_carrier >> /output/unload.log 2>&1; unload=$?; [ "$unload" = 0 ] && break; /bin/busybox sleep 0.2; done\necho "$unload" > /output/unload.rc\n/bin/busybox cat /sys/devices/system/clocksource/clocksource0/current_clocksource > /output/clocksource'
  t.guest(out,w,KERNEL/'arch/x86/boot/bzImage',files,launch,label)
  for n in ['module','control','unload']:
   if gzip.decompress((out/label/(n+'.rc.gz')).read_bytes()).strip()!=b'0':raise RuntimeError(n+' failed')
  print(label+' KVM complete',flush=True)
 except BaseException:pack(receipt/'failure.log.gz',traceback.format_exc().encode());raise
if __name__=='__main__':main()
