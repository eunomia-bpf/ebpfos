#!/usr/bin/env python3
"""Focused direct bindings; native and compiled run in separate KVM guests."""
import argparse,gzip,importlib.util,json,resource,shutil,subprocess,traceback
from pathlib import Path
HERE=Path(__file__).resolve().parent;ROOT=next(p for p in HERE.parents if (p / 'tools/jobs/__init__.py').is_file());KERNEL=ROOT/'.build/kvm-test-kernel-x86_64';CANON=Path('/workspaces/canonical/20261006-2d3e88d9f')
def pack(p,b):p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(gzip.compress(b))
def main():
 resource.setrlimit(resource.RLIMIT_CORE,(0,0));p=argparse.ArgumentParser();p.add_argument('--out',type=Path,required=True);p.add_argument('--stage',choices=['build','native','compiled'],required=True);a=p.parse_args();out=a.out.resolve();out.mkdir(exist_ok=True);w=out/'work';w.mkdir(exist_ok=True);attempts=out/'attempts';attempts.mkdir(exist_ok=True);receipt=attempts/(str(len(list(attempts.iterdir()))+1).zfill(2)+'-'+a.stage);receipt.mkdir()
 for name in ['abi.h','body.bpf.c','carrier.c','control.cpp','layout.cpp','run.py']:pack(receipt/(name+'.gz'),(HERE/name).read_bytes())
 def command(label,args):
  args=list(map(str,args));r=subprocess.run(args,capture_output=True);pack(receipt/(label+'.log.gz'),json.dumps(dict(argv=args,rc=r.returncode)).encode()+b'\n'+r.stdout+r.stderr)
  if r.returncode:raise RuntimeError(label+': '+r.stderr.decode(errors='replace')[-2500:])
  return r.stdout
 try:
  if a.stage=='build':
   for gen in (1,2):
    command('body'+str(gen),['clang-18','-target','bpf','-O2','-g','-DGENERATION='+str(gen),'-c',HERE / 'body.bpf.c','-o',w/f'body-{gen}.o']);pack(out/f'body-{gen}.o.gz',(w/f'body-{gen}.o').read_bytes())
   module=w/'module';module.mkdir(exist_ok=True)
   command('layout-tool',['clang++-18','-O2','-I',ROOT/'kernel/tools/lib','-I',ROOT/'kernel/tools/include/uapi','-I','/usr/include/x86_64-linux-gnu',HERE / 'layout.cpp',CANON/'libbpf-current-cc0b.a','-lelf','-lz','-lzstd','-o',w/'layout']);layout=command('layout',[w/'layout',KERNEL/'vmlinux']);(module/'layout.h').write_bytes(layout);pack(out/'layout.h.gz',layout)
   for name in ['abi.h','carrier.c']:shutil.copyfile(HERE/name,module/name)
   (module/'Makefile').write_text('obj-m += carrier.o\n');command('module',['make','-C',ROOT/'kernel','O='+str(KERNEL),'M='+str(module),'-j2','modules']);pack(out/'carrier.ko.gz',(module/'carrier.ko').read_bytes());pack(out/'module-disassembly.log.gz',command('disasm',['objdump','-drw',module/'carrier.o']))
   command('control',['clang++-18','-O2','-static','-I',ROOT/'kernel/tools/lib','-I',ROOT/'kernel/tools/include/uapi','-I','/usr/include/x86_64-linux-gnu',HERE / 'control.cpp',CANON/'libbpf-current-cc0b.a','-lelf','-lz','-lzstd','-o',w/'control']);pack(out/'control.gz',(w/'control').read_bytes());print('built',flush=True);return
  path=HERE / '../percpu-gs-origin/run.py';spec=importlib.util.spec_from_file_location('transport',path);t=importlib.util.module_from_spec(spec);spec.loader.exec_module(t)
  files={'control':w/'control','carrier.ko':w/'module/carrier.ko'}|{f'body-{g}.o':w/f'body-{g}.o' for g in (1,2)}
  launch='/bin/busybox insmod /carrier.ko > /output/module.log 2>&1\necho $? > /output/module.rc\n/bin/busybox awk \'$3=="link_native_a" || $3=="link_native_b" || $3=="native_import" || $3=="native_leaf"{print}\' /proc/kallsyms > /output/native-addresses.txt\n/control '+a.stage+' > /output/control.txt 2> /output/control.log\necho $? > /output/control.rc\nunload=1\nfor attempt in 1 2 3 4 5 6 7 8 9 10; do /bin/busybox rmmod carrier >> /output/unload.log 2>&1; unload=$?; [ "$unload" = 0 ] && break; /bin/busybox sleep 0.2; done\necho "$unload" > /output/unload.rc\n/bin/busybox cat /sys/devices/system/clocksource/clocksource0/current_clocksource > /output/clocksource'
  t.guest(out,w,KERNEL/'arch/x86/boot/bzImage',files,launch,receipt.name)
  for name in ('module','control','unload'):
   if gzip.decompress((out/receipt.name/(name+'.rc.gz')).read_bytes()).strip()!=b'0':raise RuntimeError(name+' failed')
  shutil.copytree(out/receipt.name,out/a.stage,dirs_exist_ok=True);print(a.stage+' KVM complete',flush=True)
 except BaseException:pack(receipt/'failure.log.gz',traceback.format_exc().encode());raise
if __name__=='__main__':main()
