#!/usr/bin/env python3
"""Focused source-body preparation and separate KVM native/compiled arms."""
from pathlib import Path
import argparse,csv,gzip,hashlib,importlib.util,json,resource,shlex,subprocess,traceback,zipfile
HERE=Path(__file__).resolve().parent;ROOT=next(p for p in HERE.parents if (p / 'AGENTS.md').is_file())
ARCHIVE=ROOT/'results/wk-sched-compiler-refresh-20261015T123955Z/sched/admitted-sources.zip'
LIB=ROOT/'.build/u-scheduler-image-storage-20261015/image/tools/bpf/resolve_btfids/libbpf/libbpf.a'
MODES=['base','divfast','productfast','outline_control','outlined']
def pack(p,b):p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(gzip.compress(b))
def main():
 resource.setrlimit(resource.RLIMIT_CORE,(0,0));p=argparse.ArgumentParser();p.add_argument('--out',type=Path,required=True);p.add_argument('--stage',choices=['prepare','controls','native','compiled'],required=True);a=p.parse_args();out=a.out.resolve();out.mkdir(exist_ok=True);w=out/'work';w.mkdir(exist_ok=True);attempts=out/'attempts';attempts.mkdir(exist_ok=True);r=attempts/('%02d-%s'%(len(list(attempts.iterdir()))+1,a.stage));r.mkdir()
 for f in HERE.iterdir():
  if f.is_file():pack(r/(f.name+'.gz'),f.read_bytes())
 def command(label,args):
  args=list(map(str,args));q=subprocess.run(args,capture_output=True);pack(r/(label+'.log.gz'),json.dumps(dict(argv=args,rc=q.returncode)).encode()+b'\n'+q.stdout+q.stderr);q.check_returncode();return q.stdout
 try:
  if a.stage=='controls':
   flags=shlex.split(command('llvm-flags',['llvm-config-18','--cxxflags','--ldflags','--system-libs','--libs','all']).decode());command('check-build',['clang++-18',*flags,'-O2','-std=c++17','-I',ROOT/'kernel/tools/lib','-I',ROOT/'kernel/tools/include/uapi',HERE/'check.cpp',LIB,'-lelf','-lz','-lzstd','-o',w/'check']);records=[]
   for mode in ['valid','bad-high','bad-low']:
    q=subprocess.run([w/'check',w/'cputime_adjust.bc',mode],capture_output=True);pack(r/(mode+'.log.gz'),q.stdout+q.stderr);assert (q.returncode==0)==(mode=='valid');records.append(dict(input=mode,rc=q.returncode,accepted=int(q.returncode==0)))
   with (HERE/'proof-controls.csv').open('w') as f:writer=csv.DictWriter(f,fieldnames=list(records[0]),lineterminator='\n');writer.writeheader();writer.writerows(records)
   return
  if a.stage=='prepare':
   with zipfile.ZipFile(ARCHIVE) as z:
    manifest=json.loads(z.read('manifest.json'));assert len(manifest)==198;row=next(x for x in manifest if x['function']=='cputime_adjust');(w/'cputime_adjust.bc').write_bytes(gzip.decompress(z.read(row['member'])));pack(out/'selection.json.gz',json.dumps(row).encode())
   flags=shlex.split(command('llvm-flags',['llvm-config-18','--cxxflags','--ldflags','--system-libs','--libs','all']).decode());inc=['-I',ROOT/'kernel/tools/lib','-I',ROOT/'kernel/tools/include/uapi'];command('shape-build',['clang++-18',*flags,'-O2','-std=c++17',*inc,HERE/'shape.cpp',LIB,'-lelf','-lz','-lzstd','-o',w/'shape'])
   reproduction=[]
   for mode in MODES:
    command(mode+'-shape',[w/'shape',w/'cputime_adjust.bc',ROOT/'.build/u-scheduler-image-storage-20261015/image/vmlinux',mode,w/(mode+'.bc')]);command(mode+'-emit',['llc-18','-mtriple=bpf','-mcpu=v3','-filetype=obj',w/(mode+'.bc'),'-o',w/(mode+'.o')]);pack(out/(mode+'.bc.gz'),(w/(mode+'.bc')).read_bytes());pack(r/(mode+'.o.gz'),(w/(mode+'.o')).read_bytes());body=(w/(mode+'.o')).read_bytes();identical=not (out/(mode+'.o.gz')).exists() or body==gzip.decompress((out/(mode+'.o.gz')).read_bytes());assert identical;reproduction.append(dict(mode=mode,whole_elf_identical=int(identical),sha256=hashlib.sha256(body).hexdigest()));pack(out/(mode+'.o.gz'),body);pack(out/(mode+'.mir.gz'),command(mode+'-frame',['llc-18','-mtriple=bpf','-mcpu=v3','-stop-after=prologepilog',w/(mode+'.bc'),'-o','-']))
   with (HERE/'reproduction.csv').open('w') as f:writer=csv.DictWriter(f,fieldnames=list(reproduction[0]),lineterminator='\n');writer.writeheader();writer.writerows(reproduction)
   command('fields-build',['clang++-18',*flags,'-O2','-std=c++17',*inc,ROOT/'tools/componentizer/idioms/field_write_table.cpp',LIB,'-lelf','-lz','-lzstd','-o',w/'fields'])
   command('fields',[w/'fields','--input',w/'base.bc','--btf',ROOT/'.build/u-scheduler-image-storage-20261015/image/vmlinux','--table',w/'scalar.tsv','--report',w/'writes.tsv','--load-table',w/'fields.tsv']);pack(out/'fields.tsv.gz',(w/'fields.tsv').read_bytes())
   for name in ['field_authority','field_authority_load']:command(name+'-build',['clang-18','-O2',*inc,'-I',ROOT/'kernel/tools/include','-c',ROOT/('tools/componentizer/idioms/'+name+'.c'),'-o',w/(name+'.o')])
   command('control-build',['clang++-18','-O2','-std=c++17','-static',*inc,'-I',ROOT,HERE/'direct.cpp',w/'field_authority.o',w/'field_authority_load.o',LIB,'-lelf','-lz','-lzstd','-o',w/'direct']);pack(out/'direct.gz',(w/'direct').read_bytes());return
  helper=HERE / '../../native-abi/percpu-gs-origin/run.py';pack(r/'transport.py.gz',helper.read_bytes());spec=importlib.util.spec_from_file_location('transport',helper);t=importlib.util.module_from_spec(spec);spec.loader.exec_module(t);exec(compile(helper.read_text().replace('panic=-1 kunit.enable=0 init=/init','panic=-1 kunit.enable=0 clocksource=tsc tsc=reliable init=/init'),str(helper),'exec'),t.__dict__)
  files={'control':w/'direct','fields.tsv':w/'fields.tsv'}|{mode+'.o':w/(mode+'.o') for mode in MODES};launch='for i in 1 2 3 4 5 6 7 8 9 10; do clock=$(/bin/busybox cat /sys/devices/system/clocksource/clocksource0/current_clocksource); [ "$clock" = tsc ] && break; /bin/busybox sleep 1; done\n/bin/busybox cat /sys/devices/system/clocksource/clocksource0/current_clocksource > /output/clock-before\necho 0 > /proc/sys/kernel/bpf_stats_enabled\n/control '+a.stage+' > /output/control.txt 2> /output/control.log\necho $? > /output/control.rc\n/bin/busybox cat /sys/devices/system/clocksource/clocksource0/current_clocksource > /output/clock-after\n';image=Path(json.loads(gzip.decompress((out/'measurement-image.json.gz').read_bytes()))['image']);t.guest(out,w,image/'arch/x86/boot/bzImage',files,launch,r.name);assert gzip.decompress((out/r.name/'control.rc.gz').read_bytes()).strip()==b'0'
  for n in ['clock-before','clock-after']:assert gzip.decompress((out/r.name/(n+'.gz')).read_bytes()).strip()==b'tsc'
 except BaseException:pack(r/'failure.log.gz',traceback.format_exc().encode());raise
if __name__=='__main__':main()
