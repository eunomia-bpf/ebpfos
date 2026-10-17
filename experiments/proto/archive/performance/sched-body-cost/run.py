#!/usr/bin/env python3
"""Focused scheduler body comparison; no whole-image or admission batch."""
from pathlib import Path
import argparse,csv,gzip,importlib.util,json,resource,shlex,shutil,subprocess,traceback
HERE=Path(__file__).resolve().parent;ROOT=next(p for p in HERE.parents if (p / 'AGENTS.md').is_file());CANON=Path('/workspaces/canonical/20261006-2d3e88d9f');KERNEL=ROOT/'.build/kvm-test-kernel-x86_64'
def pack(p,b):p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(gzip.compress(b))
def main():
 resource.setrlimit(resource.RLIMIT_CORE,(0,0));p=argparse.ArgumentParser();p.add_argument('--out',type=Path,required=True);p.add_argument('--stage',required=True,choices=['build','native','compiled']);p.add_argument('--resume',action='store_true',help='reuse already emitted bodies after a carrier-only build failure');a=p.parse_args();out=a.out.resolve();out.mkdir(exist_ok=True);w=out/'work';w.mkdir(exist_ok=True);attempts=out/'attempts';attempts.mkdir(exist_ok=True);label=f'{len(list(attempts.iterdir()))+1:02}-{a.stage}';receipt=attempts/label;receipt.mkdir()
 for f in HERE.iterdir():
  if f.is_file():pack(receipt/(f.name+'.gz'),f.read_bytes())
 def command(name,args):
  args=list(map(str,args));r=subprocess.run(args,capture_output=True);pack(receipt/(name+'.log.gz'),json.dumps(dict(argv=args,rc=r.returncode)).encode()+b'\n'+r.stdout+r.stderr)
  if r.returncode:raise RuntimeError(name+': '+r.stderr.decode(errors='replace')[-3000:])
  return r.stdout
 try:
  if a.stage=='build':
   rows=list(csv.DictReader((HERE/'inventory.csv').open()));selected=[r for r in rows if all(r[k]=='0' for k in ['used_pointer_args','loads','stores','nonintrinsic_calls'])];(w/'scalar-selection.txt').write_text(''.join(r['id']+' '+r['function']+'\n' for r in selected));pack(out/'selection.json.gz',json.dumps(selected).encode())
   flags=shlex.split(command('llvm-flags',['llvm-config-18','--cxxflags','--ldflags','--system-libs','--libs','core','irreader','bitwriter','transformutils']).decode());command('shape-tool',['clang++-18','-O2',*flags,'-std=c++17',HERE/'shape.cpp','-o',w/'shape'])
   if not (w/'native-source.bc').exists():command('native-source',['llvm-extract-18','--rfunc=^('+'|'.join(r['function'] for r in selected)+')$','--keep-const-init',CANON/'linked-ir.bc','-o',w/'native-source.bc'])
   pack(out/'native-source.bc.gz',(w/'native-source.bc').read_bytes())
   module=w/'module';module.mkdir(exist_ok=True);native=[]
   for r in selected:
    if a.resume and (module/('native-'+r['id']+'.o')).exists() and (w/(r['id']+'-base.o')).exists():native.append('native-'+r['id']+'.o');continue
    uid=r['id'];name=r['function'];stem='native-'+uid;path=w/(stem+'.bc');command(stem,[w/'shape',w/'native-source.bc',name,'native','base',path,'native_'+uid]);command(stem+'-opt',['opt-18','--strip-debug','-passes=globaldce,verify',path,'-o',w/(stem+'-final.bc')]);command(stem+'-code',['llc-18','-mtriple=x86_64-linux-gnu','-code-model=kernel','-relocation-model=static','-mattr=-sse,-sse2,-mmx','-filetype=obj',w/(stem+'-final.bc'),'-o',module/(stem+'.o')]);native.append(stem+'.o')
    for variant in ['base']:
     stem=uid+'-'+variant;command(stem,[w/'shape',w/'units'/f'{uid}.bc',name,'bpf',variant,w/(stem+'.bc'),'body']);command(stem+'-opt',['opt-18','-passes=globaldce,verify',w/(stem+'.bc'),'-o',w/(stem+'-final.bc')]);command(stem+'-code',['llc-18','-mtriple=bpf','-mcpu=v3','-filetype=obj',w/(stem+'-final.bc'),'-o',w/(stem+'.o')]);pack(out/(stem+'.o.gz'),(w/(stem+'.o')).read_bytes());pack(out/(stem+'.ll.gz'),command(stem+'-ir',['llvm-dis-18',w/(stem+'-final.bc'),'-o','-']))
   command('registry-tool',['clang++-18','-O2','-std=c++17',HERE/'registry.cpp','-o',w/'registry']);(module/'registry.h').write_bytes(command('registry',[w/'registry',w/'scalar-selection.txt']))
   inc=['-I',ROOT/'kernel/tools/lib','-I',ROOT/'kernel/tools/include/uapi','-I','/usr/include/x86_64-linux-gnu'];command('layout-tool',['clang++-18','-O2',*inc,HERE / '../../native-abi/link-call-directions/layout.cpp',CANON/'libbpf-current-cc0b.a','-lelf','-lz','-lzstd','-o',w/'layout']);layout=command('layout',[w/'layout',KERNEL/'vmlinux']);(module/'layout.h').write_bytes(layout);pack(out/'layout.h.gz',layout)
   for n in ['carrier.c','abi.h']:shutil.copyfile(HERE/n,module/n)
   (module/'Makefile').write_text('obj-m += sched_carrier.o\nsched_carrier-y := carrier.o '+' '.join(native)+'\n');command('module',['make','-C',ROOT/'kernel','O='+str(KERNEL),'M='+str(module),'-j2','modules']);pack(out/'sched_carrier.ko.gz',(module/'sched_carrier.ko').read_bytes());pack(out/'native-disassembly.log.gz',command('disasm',['objdump','-drw',module/'sched_carrier.o']))
   command('control',['clang++-18','-O2','-static',*inc,HERE/'control.cpp',CANON/'libbpf-current-cc0b.a','-lelf','-lz','-lzstd','-o',w/'control']);pack(out/'control.gz',(w/'control').read_bytes());print('built',len(selected),'bodies',flush=True);return
  helper=HERE / '../../native-abi/percpu-gs-origin/run.py';spec=importlib.util.spec_from_file_location('transport',helper);transport=importlib.util.module_from_spec(spec);spec.loader.exec_module(transport)
  selected=json.loads(gzip.decompress((out/'selection.json.gz').read_bytes()));files={'control':w/'control','sched_carrier.ko':w/'module/sched_carrier.ko','selection.txt':w/'scalar-selection.txt'}|{r['id']+'-base.o':w/(r['id']+'-base.o') for r in selected}
  launch='/bin/busybox insmod /sched_carrier.ko > /output/module.log 2>&1\necho $? > /output/module.rc\n/control '+a.stage+' > /output/control.txt 2> /output/control.log\necho $? > /output/control.rc\nunload=1\nfor i in 1 2 3 4 5 6 7 8 9 10; do /bin/busybox rmmod sched_carrier >> /output/unload.log 2>&1; unload=$?; [ "$unload" = 0 ] && break; /bin/busybox sleep 0.2; done\necho "$unload" > /output/unload.rc\n/bin/busybox cat /sys/devices/system/clocksource/clocksource0/current_clocksource > /output/clocksource'
  transport.guest(out,w,KERNEL/'arch/x86/boot/bzImage',files,launch,label)
  for n in ['module','control','unload']:
   if gzip.decompress((out/label/(n+'.rc.gz')).read_bytes()).strip()!=b'0':raise RuntimeError(n+' failed')
  print(label+' KVM complete',flush=True)
 except BaseException:pack(receipt/'failure.log.gz',traceback.format_exc().encode());raise
if __name__=='__main__':main()
