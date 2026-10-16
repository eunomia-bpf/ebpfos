#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0-only
"""One TZCNT family differential and JIT readback, no timing or module batch."""
import argparse,json,subprocess,sys,tarfile
from pathlib import Path
p=argparse.ArgumentParser(description=__doc__)
for flag in ('work','raw','kernel-build','libbpf','before-plugin','after-plugin'):
 p.add_argument('--'+flag,type=Path,required=True)
a=p.parse_args();root=Path(__file__).resolve().parents[3];src=Path(__file__).resolve().parent
w=a.work.resolve();w.mkdir(parents=True,exist_ok=True);raw=a.raw.resolve();raw.mkdir(parents=True,exist_ok=True);commands=[]
def run(name,args):
 args=list(map(str,args));r=subprocess.run(args,cwd=root,capture_output=True,text=True);commands.append(dict(label=name,argv=args,rc=r.returncode));(w/(name+'.log')).write_text(r.stdout+r.stderr);(w/'commands.json').write_text(json.dumps(commands,indent=2));r.check_returncode();return r.stdout
flags=subprocess.check_output(['llvm-config-18','--cxxflags','--ldflags','--libs','all','--system-libs'],text=True).split()
run('prepare-build',['clang++-18','-O1','-I.','-Ikernel/tools/lib','-Ikernel/tools/include/uapi',src/'prepare.cpp',*flags,'-l:libbpf.so.1','-lelf','-lz','-o',w/'prepare'])
run('native-build',['clang-18','-O2','-DNATIVE','-c',src/'family.c','-o',w/'native.o'])
run('family-ir',['clang-18','-target','bpf','-mcpu=v4','-O2','-g','-emit-llvm','-c',src/'family.c','-o',w/'family.bc'])
run('family-prepare',[w/'prepare',w/'family.bc',w/'input.bc',a.kernel_build/'vmlinux','family'])
for arm,plugin in [('before',a.before_plugin),('after',a.after_plugin)]:
 run(arm+'-lower',['opt-18','-load-pass-plugin='+str(plugin.resolve()),'-passes=ebpfos-lower-cttz,verify',w/'input.bc','-o',w/(arm+'.bc')])
 run(arm+'-elf',['llc-18','-mtriple=bpf','-mcpu=v4','-filetype=obj',w/(arm+'.bc'),'-o',w/(arm+'.o')])
 run(arm+'-code',['llvm-objdump-18','-d',w/(arm+'.o')])
run('loader-build',['clang++-18','-O2','-static','-I.','-Ikernel/tools/lib','-Ikernel/tools/include/uapi',src/'check.cpp',w/'native.o',a.libbpf.resolve(),'-lelf','-lz','-lzstd','-o',w/'check'])
sys.path.insert(0,str(root/'tools'))
from componentizer.native_set.user_window_run import guest
result=guest(raw,w,a.kernel_build.resolve()/'arch/x86/boot/bzImage',{'check':w/'check','before.o':w/'before.o','after.o':w/'after.o'},
 ['/check /before.o /after.o /output/tzcnt > /output/execution.log 2>&1','echo $? > /output/execution.rc'],'tzcnt-input')
with tarfile.open(raw/'host.tar.gz','w:gz') as archive:
 for f in w.iterdir():
  if f.is_file():archive.add(f,arcname=f.name)
 for f in (src/'family.c',src/'check.cpp',src/'prepare.cpp',root/'tools/componentizer/plan/koperation_emitter.h',root/'tools/componentizer/whole_kernel/lower_cttz.cpp'):
  archive.add(f,arcname='source/'+f.name)
print(result['execution.log'].decode())
