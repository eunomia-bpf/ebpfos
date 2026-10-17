#!/usr/bin/env python3
"""Five real read-only task bodies, ordinary admission and direct-call timing."""
from pathlib import Path
import argparse,csv,gzip,hashlib,importlib.util,json,resource,shlex,subprocess,traceback,zipfile
HERE=Path(__file__).resolve().parent;ROOT=next(p for p in HERE.parents if (p / 'AGENTS.md').is_file())
IMAGE=ROOT/'.build/u-scheduler-image-storage-20261015/image'
LIB=Path('/workspaces/canonical/20261006-2d3e88d9f/libbpf-current-cc0b.a')
ARCHIVE=ROOT/'results/wk-sched-compiler-refresh-20261015T113914Z/sched/admitted-sources.zip'
SELECTED={'4709':'task_prio','4421':'task_can_attach','4358':'sched_task_on_rq','4740':'select_task_rq_idle','4927':'select_task_rq_stop'}
MODES=['base','trusted-guard','trusted','trusted-null']
def pack(p,b):p.parent.mkdir(exist_ok=True,parents=True);p.write_bytes(gzip.compress(b))
def main():
 resource.setrlimit(resource.RLIMIT_CORE,(0,0));p=argparse.ArgumentParser();p.add_argument('--out',type=Path,required=True);p.add_argument('--stage',choices=['prepare','native','compiled'],required=True);a=p.parse_args();out=a.out.resolve();out.mkdir(exist_ok=True);w=out/'work';w.mkdir(exist_ok=True);attempts=out/'attempts';attempts.mkdir(exist_ok=True);receipt=attempts/f'{len(list(attempts.iterdir()))+1:02}-{a.stage}';receipt.mkdir()
 for f in HERE.iterdir():
  if f.is_file():pack(receipt/(f.name+'.gz'),f.read_bytes())
 def command(label,args):
  args=list(map(str,args));r=subprocess.run(args,capture_output=True);pack(receipt/(label+'.log.gz'),json.dumps(dict(argv=args,rc=r.returncode)).encode()+b'\n'+r.stdout+r.stderr)
  if r.returncode:raise RuntimeError(label+': '+r.stderr.decode(errors='replace')[-2000:])
  return r.stdout
 try:
  if a.stage=='prepare':
   units=w/'units';units.mkdir(exist_ok=True)
   with zipfile.ZipFile(ARCHIVE) as archive:
    manifest=json.loads(archive.read('manifest.json'))
    for row in manifest:(units/(str(row['id'])+'.bc')).write_bytes(gzip.decompress(archive.read(row['member'])))
   assert len(manifest)==190;pack(out/'manifest.json.gz',json.dumps(manifest).encode());(w/'selection.txt').write_text(''.join(str(r['id'])+' '+r['function']+'\n' for r in manifest))
   flags=shlex.split(command('flags',['llvm-config-18','--cxxflags','--ldflags','--system-libs','--libs','all']).decode());inc=['-I',ROOT/'kernel/tools/lib','-I',ROOT/'kernel/tools/include/uapi'];common=['clang++-18',*flags,'-O2','-std=c++17',*inc]
   command('inspect-build',[*common,HERE / '../sched-body-cost/inspect.cpp','-o',w/'inspect']);pack(out/'inventory.csv.gz',command('inventory',[w/'inspect',units,w/'selection.txt']))
   command('shape-build',[*common,HERE/'shape.cpp',LIB,'-lelf','-lz','-lzstd','-o',w/'shape']);reproduction=[]
   for uid,name in SELECTED.items():
    for mode in MODES:
     stem=uid+'-short-'+mode;command(stem+'-shape',[w/'shape',units/(uid+'.bc'),name,mode,IMAGE/'vmlinux',w/(stem+'.bc')]);command(stem+'-emit',['llc-18','-mtriple=bpf','-mcpu=v3','-filetype=obj',w/(stem+'.bc'),'-o',w/(stem+'.o')])
     for suffix in ['.bc','.o']:
      target=out/(stem+suffix+'.gz');body=(w/(stem+suffix)).read_bytes()
      if target.exists():
       original=gzip.decompress(target.read_bytes());reproduction.append(dict(file=stem+suffix,identical=body==original,old_sha256=hashlib.sha256(original).hexdigest(),new_sha256=hashlib.sha256(body).hexdigest()));pack(receipt/(stem+suffix+'.gz'),body)
       # ELF equality includes bytecode, caller contracts and emitted BTF.
       if suffix=='.o':assert body==original,'final source differs from the measured object'
      else:pack(target,body)
   pack(receipt/'reproduction.json.gz',json.dumps(reproduction).encode())
   command('direct-control-build',['clang++-18','-O2','-static',*inc,HERE/'direct.cpp',LIB,'-lelf','-lz','-lzstd','-o',w/'direct']);pack(out/'direct.gz',(w/'direct').read_bytes());print('190 inventory; five bodies/three forms plus invalid-NULL controls prepared',flush=True);return
  helper=HERE / '../../native-abi/percpu-gs-origin/run.py';pack(receipt/'transport.py.gz',helper.read_bytes());spec=importlib.util.spec_from_file_location('transport',helper);t=importlib.util.module_from_spec(spec);spec.loader.exec_module(t);source=helper.read_text().replace('panic=-1 kunit.enable=0 init=/init','panic=-1 kunit.enable=0 clocksource=tsc tsc=reliable init=/init');exec(compile(source,str(helper),'exec'),t.__dict__)
  files={'control':w/'direct'}|{uid+'-short-'+mode+'.o':w/(uid+'-short-'+mode+'.o') for uid in SELECTED for mode in MODES}
  launch='for i in 1 2 3 4 5 6 7 8 9 10; do clock=$(/bin/busybox cat /sys/devices/system/clocksource/clocksource0/current_clocksource); [ "$clock" = tsc ] && break; /bin/busybox sleep 1; done\n/bin/busybox cat /sys/devices/system/clocksource/clocksource0/current_clocksource > /output/clock-before\necho 0 > /proc/sys/kernel/bpf_stats_enabled\n/control '+a.stage+' > /output/control.txt 2> /output/control.log\necho $? > /output/control.rc\n/bin/busybox cat /sys/devices/system/clocksource/clocksource0/current_clocksource > /output/clock-after\n'
  image=Path(json.loads(gzip.decompress((out/'measurement-image.json.gz').read_bytes()))['image']);t.guest(out,w,image/'arch/x86/boot/bzImage',files,launch,receipt.name)
  assert gzip.decompress((out/receipt.name/'control.rc.gz').read_bytes()).strip()==b'0'
  for clock in ['clock-before','clock-after']:assert gzip.decompress((out/receipt.name/(clock+'.gz')).read_bytes()).strip()==b'tsc'
  print('KVM direct body timing captured; use actual admission rows',flush=True)
 except BaseException:pack(receipt/'failure.log.gz',traceback.format_exc().encode());raise
if __name__=='__main__':main()
