#!/usr/bin/env python3
"""Focused linked-object admission; no whole-image batch or source execution."""
from pathlib import Path
import argparse,gzip,json,shlex,subprocess,importlib.util,traceback,tarfile,resource
HERE=Path(__file__).resolve().parent;ROOT=next(p for p in HERE.parents if (p / 'AGENTS.md').is_file());RT=ROOT/'.build/rt-scheduler-component-20261015-01';LIB=Path('/workspaces/canonical/20261006-2d3e88d9f/libbpf-current-cc0b.a')
def pack(p,b):p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(gzip.compress(b))
def main():
 resource.setrlimit(resource.RLIMIT_CORE,(0,0))
 p=argparse.ArgumentParser();p.add_argument('--out',type=Path,required=True);p.add_argument('--stage',choices=['build','load','scalars-build','native','compiled'],required=True);a=p.parse_args();out=a.out.resolve();out.mkdir(exist_ok=True);w=out/'work';w.mkdir(exist_ok=True);attempts=out/'attempts';attempts.mkdir(exist_ok=True);label=f'{len(list(attempts.iterdir()))+1:02}-{a.stage}';receipt=attempts/label;receipt.mkdir()
 for f in HERE.iterdir():
  if f.is_file():pack(receipt/(f.name+'.gz'),f.read_bytes())
 def command(name,args):
  args=list(map(str,args));r=subprocess.run(args,capture_output=True);pack(receipt/(name+'.log.gz'),json.dumps(dict(argv=args,rc=r.returncode)).encode()+b'\n'+r.stdout+r.stderr)
  if r.returncode:raise RuntimeError(name+': '+r.stderr.decode(errors='replace')[-2000:])
  return r.stdout
 try:
  if a.stage=='build':
   flags=shlex.split(command('flags',['llvm-config-18','--cxxflags','--ldflags','--system-libs','--libs','core','irreader','transformutils','bitwriter','ipo','passes']).decode());command('link-build',['clang++-18','-O2',*flags,'-std=c++17','-I',ROOT/'kernel/tools/lib','-I',ROOT/'kernel/tools/include/uapi',HERE / 'link.cpp',LIB,'-lelf','-lz','-lzstd','-o',w/'link'])
   if not (w/'input.bc').exists():(w/'input.bc').write_bytes((RT/'load-component.bc').read_bytes())
   pack(out/'rt-load-component.bc.gz',(w/'input.bc').read_bytes())
   for mode,btf in [('collapsed','-'),('relocated',RT/'image/vmlinux')]:
    command(mode,[w/'link',w/'input.bc',btf,w/(mode+'.bc')]);command(mode+'-verify',['opt-18','-passes=verify',w/(mode+'.bc'),'-disable-output']);command(mode+'-emit',['llc-18','-mtriple=bpf','-mcpu=v3','-filetype=obj',w/(mode+'.bc'),'-o',w/(mode+'.o')]);pack(out/(mode+'.o.gz'),(w/(mode+'.o')).read_bytes());pack(out/(mode+'.bc.gz'),(w/(mode+'.bc')).read_bytes())
   print('Both complete135-member load objects built',flush=True);return
  if a.stage=='scalars-build':
   old=ROOT/'results/proto-sched-body-cost-20261015-01';selected=json.loads(gzip.decompress((old/'selection.json.gz').read_bytes()));ids={x['id'] for x in selected};u=w/'scalars';u.mkdir(exist_ok=True);module=w/'module';module.mkdir(exist_ok=True);native=[]
   with tarfile.open(old/'owned-work.tar.gz','r:gz') as archive:
    for member in archive:
     n=Path(member.name).name
     if n.endswith('-base-final.bc') and n.split('-')[0] in ids:(u/(n.split('-')[0]+'.bc')).write_bytes(archive.extractfile(member).read())
     if member.name.startswith('work/module/native-') and n.endswith('.o') and n.split('-')[1].split('.')[0] in ids:(module/n).write_bytes(archive.extractfile(member).read());native.append(n)
   assert len(native)==63
   (w/'scalar-selection.txt').write_text(''.join(x['id']+' '+x['function']+'\n' for x in selected));pack(out/'scalar-selection.json.gz',json.dumps(selected).encode())
   flags=shlex.split(command('flags',['llvm-config-18','--cxxflags','--ldflags','--system-libs','--libs','core','irreader','bitwriter','linker','transformutils']).decode());command('scalars-build',['clang++-18','-O2',*flags,'-std=c++17',HERE / 'scalars.cpp','-o',w/'scalars-link'])
   for gen in [1,2]:
    stem='set'+str(gen);command(stem+'-link',[w/'scalars-link',u,w/'scalar-selection.txt',gen,w/(stem+'.bc'),module/'members.h']);command(stem+'-verify',['opt-18','-passes=globaldce,verify',w/(stem+'.bc'),'-o',w/(stem+'-final.bc')]);command(stem+'-emit',['llc-18','-mtriple=bpf','-mcpu=v3','-filetype=obj',w/(stem+'-final.bc'),'-o',w/(stem+'.o')]);pack(out/(stem+'.o.gz'),(w/(stem+'.o')).read_bytes())
   for n in ['carrier.c','abi.h']:(module/n).write_bytes((HERE/n).read_bytes())
   (module/'layout.h').write_bytes(gzip.decompress((old/'layout.h.gz').read_bytes()));(module/'Makefile').write_text('obj-m += set_carrier.o\nset_carrier-y := carrier.o '+' '.join(sorted(native))+'\n')
   command('module',['make','-C',ROOT/'kernel','O='+str(ROOT/'.build/kvm-test-kernel-x86_64'),'M='+str(module),'-j2','modules']);pack(out/'set_carrier.ko.gz',(module/'set_carrier.ko').read_bytes());pack(out/'set-carrier-disassembly.log.gz',command('disassembly',['objdump','-drw',module/'set_carrier.o']))
   inc=['-I',ROOT/'kernel/tools/lib','-I',ROOT/'kernel/tools/include/uapi','-I','/usr/include/x86_64-linux-gnu'];command('control',['clang++-18','-O2','-static','-pthread',*inc,HERE / 'control.cpp',LIB,'-lelf','-lz','-lzstd','-o',w/'control']);pack(out/'control.gz',(w/'control').read_bytes());print('Linked63-body binding prototype built',flush=True);return
  path=HERE / '../percpu-gs-origin/run.py';spec=importlib.util.spec_from_file_location('transport',path);t=importlib.util.module_from_spec(spec);spec.loader.exec_module(t)
  # One explicit observation clock, and one vCPU for this load-only control.
  source=path.read_text().replace("'-smp','4'","'-smp','1'").replace('panic=-1 kunit.enable=0 init=/init','panic=-1 kunit.enable=0 clocksource=tsc tsc=reliable init=/init');exec(compile(source,str(path),'exec'),t.__dict__)
  wait_tsc='for i in 1 2 3 4 5 6 7 8 9 10 11 12 13 14 15 16 17 18 19 20; do clock=$(/bin/busybox cat /sys/devices/system/clocksource/clocksource0/current_clocksource); [ "$clock" = tsc ] && break; /bin/busybox sleep 0.1; done\n'
  if a.stage in ['native','compiled']:
   files={'control':w/'control','set_carrier.ko':w/'module/set_carrier.ko','selection.txt':w/'scalar-selection.txt','set1.o':w/'set1.o','set2.o':w/'set2.o'}
   launch=wait_tsc+'/bin/busybox cat /sys/devices/system/clocksource/clocksource0/current_clocksource > /output/clock-before\n/bin/busybox insmod /set_carrier.ko > /output/module.log 2>&1\necho $? > /output/module.rc\n/control '+a.stage+' > /output/control.txt 2> /output/control.log\necho $? > /output/control.rc\n/bin/busybox rmmod set_carrier > /output/unload.log 2>&1\necho $? > /output/unload.rc\n/bin/busybox cat /sys/devices/system/clocksource/clocksource0/current_clocksource > /output/clock-after\n'
   # Four caller CPUs; all timing brackets remain on the pinned CPU0.
   source=path.read_text().replace('panic=-1 kunit.enable=0 init=/init','panic=-1 kunit.enable=0 clocksource=tsc tsc=reliable init=/init');exec(compile(source,str(path),'exec'),t.__dict__)
   t.guest(out,w,ROOT/'.build/kvm-test-kernel-x86_64/arch/x86/boot/bzImage',files,launch,label)
   for n in ['module','control','unload']:assert gzip.decompress((out/label/(n+'.rc.gz')).read_bytes()).strip()==b'0',n
   for n in ['clock-before','clock-after']:assert gzip.decompress((out/label/(n+'.gz')).read_bytes()).strip()==b'tsc'
   print(label+' linked-group KVM complete',flush=True);return
  files={'loader':RT/'loader','fields.tsv':RT/'scalar.tsv','collapsed.o':w/'collapsed.o','relocated.o':w/'relocated.o'}
  launch=wait_tsc+'/bin/busybox cat /sys/devices/system/clocksource/clocksource0/current_clocksource > /output/clock-before\n'
  for mode in ['collapsed','relocated']:launch+='/loader /'+mode+'.o /output/'+mode+' /fields.tsv > /output/'+mode+'-loader.log 2>&1\necho $? > /output/'+mode+'-loader.rc\n'
  launch+='/bin/busybox cat /sys/devices/system/clocksource/clocksource0/current_clocksource > /output/clock-after\n'
  t.guest(out,w,RT/'image/arch/x86/boot/bzImage',files,launch,label)
  for n in ['clock-before','clock-after']:assert gzip.decompress((out/label/(n+'.gz')).read_bytes()).strip()==b'tsc'
  print(label+' complete; recorded normal admissions/refusals, never executed load-only callers',flush=True)
 except BaseException:pack(receipt/'failure.log.gz',traceback.format_exc().encode());raise
if __name__=='__main__':main()
