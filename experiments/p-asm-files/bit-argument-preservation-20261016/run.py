#!/usr/bin/env python3
import subprocess,json
from pathlib import Path
import argparse,sys,tarfile
parser=argparse.ArgumentParser(description="One existing bit-instruction family; KVM conformance and JIT readback, no timing")
parser.add_argument('--work',type=Path,required=True)
parser.add_argument('--raw',type=Path,required=True)
parser.add_argument('--kernel-build',type=Path,required=True)
parser.add_argument('--libbpf',type=Path,required=True)
a=parser.parse_args();root=Path(__file__).resolve().parents[3];src=Path(__file__).resolve().parent
w=a.work.resolve();w.mkdir(parents=True,exist_ok=True);raw=a.raw.resolve();raw.mkdir(parents=True,exist_ok=True);commands=[]
image=a.kernel_build.resolve()/'vmlinux'
def run(name,args):
 args=list(map(str,args));r=subprocess.run(args,cwd=root,capture_output=True,text=True);commands.append(dict(label=name,argv=args,rc=r.returncode));(w/(name+'.log')).write_text(r.stdout+r.stderr);(w/'bits-commands.json').write_text(json.dumps(commands,indent=2));r.check_returncode();return r
flags=subprocess.check_output(['llvm-config-18','--cxxflags','--ldflags','--libs','all','--system-libs'],text=True).split()
run('bit-lower-build',['clang++-18','-O1','-I.','-Ikernel/tools/lib','-Ikernel/tools/include/uapi',src/'lower.cpp',*flags,'-l:libbpf.so.1','-lelf','-lz','-o',w/'bit-lower'])
run('bit-native',['clang-18','-O2','-DNATIVE','-c',src/'family.c','-o',w/'bit-native.o'])
for mode,extra in [('safe',[]),('unsafe',['-DUNBOUNDED'])]:
 run('bit-'+mode+'-ir',['clang-18','-target','bpf','-mcpu=v4','-O2','-g',*extra,'-emit-llvm','-c',src/'family.c','-o',w/('bit-'+mode+'.bc')])
 for arm in ('before','after'):
  prefix='bit-'+mode+'-'+arm
  run(prefix+'-lower',[w/'bit-lower',w/('bit-'+mode+'.bc'),w/(prefix+'.bc'),image,arm])
  run(prefix+'-opt',['opt-18','-passes=globaldce,verify',w/(prefix+'.bc'),'-o',w/(prefix+'-final.bc')])
  run(prefix+'-elf',['llc-18','-mtriple=bpf','-mcpu=v4','-filetype=obj',w/(prefix+'-final.bc'),'-o',w/(prefix+'.o')])
  run(prefix+'-code',['llvm-objdump-18','-d',w/(prefix+'.o')])
run('bit-loader',['clang++-18','-O2','-static','-I.','-Ikernel/tools/lib','-Ikernel/tools/include/uapi',src/'check.cpp',w/'bit-native.o',a.libbpf.resolve(),'-lelf','-lz','-lzstd','-o',w/'bit-check'])
run('bit-footprint-build',['clang++-18','-O1','-I.','tools/componentizer/idioms/test_bit_write_footprints.cpp',*flags,'-o',w/'bit-footprint'])
run('bit-footprint',[w/'bit-footprint'])
print('built bit family and footprint checks')

sys.path.insert(0,str(root/'tools'))
from componentizer.native_set.user_window_run import guest
files={'check':w/'bit-check'}
for mode in ('safe','unsafe'):
 for arm in ('before','after'):files[mode+'-'+arm+'.o']=w/('bit-'+mode+'-'+arm+'.o')
result=guest(raw,w,a.kernel_build.resolve()/'arch/x86/boot/bzImage',files,
 ['/check /safe-before.o /safe-after.o /output/bits > /output/positive.log 2>&1','positive=$?',
  '/check --reject /unsafe-before.o /output/unsafe-before.verifier > /output/negative-before.log 2>&1','negative_before=$?',
  '/check --reject /unsafe-after.o /output/unsafe-after.verifier > /output/negative-after.log 2>&1','negative_after=$?',
  'cat /output/positive.log /output/negative-before.log /output/negative-after.log > /output/execution.log',
  'echo $((positive + negative_before + negative_after)) > /output/execution.rc'], 'bit-arguments')
for arm in ('before','after'):
 assert b'math between map_value pointer and register with unbounded min value is not allowed' in result['unsafe-'+arm+'.verifier']
with tarfile.open(raw/'host.tar.gz','w:gz') as archive:
 for p in w.iterdir():
  if p.is_file():archive.add(p,arcname=p.name)
 for p in (src/'family.c',src/'check.cpp',src/'lower.cpp',root/'tools/componentizer/plan/koperation_emitter.h'):
  archive.add(p,arcname='source/'+p.name)
print(result['execution.log'].decode())
