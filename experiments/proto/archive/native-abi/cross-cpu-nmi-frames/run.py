#!/usr/bin/env python3
"""One compiled instance, simultaneously live caller/callee frames on four CPUs."""
import argparse,gzip,importlib.util,io,json,re,shutil,subprocess,tarfile
from pathlib import Path
HERE=Path(__file__).resolve().parent;ROOT=next(p for p in HERE.parents if (p / 'tools/jobs/__init__.py').is_file())
KERNEL=ROOT/'.build/kvm-test-kernel-x86_64'
HEADERS=ROOT/'results/px3-percpu-context-exclusion-20261010-01/headers-and-build-source.tar.gz'
def packed(p,b):p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(gzip.compress(b))
def command(out,args,name):
 args=list(map(str,args));p=subprocess.run(args,capture_output=True)
 packed(out/(name+'.log.gz'),json.dumps(dict(argv=args,rc=p.returncode)).encode()+b'\n'+p.stdout+p.stderr)
 if p.returncode:raise RuntimeError(name+': '+p.stderr.decode(errors='replace')[-3000:])
 return p.stdout
def main():
 p=argparse.ArgumentParser();p.add_argument('--out',type=Path,required=True);a=p.parse_args()
 out=a.out.resolve();out.mkdir();w=out/'work';w.mkdir()
 for name in ('abi.h','body.h','frames_trace.h','Makefile','probe.c','component.cpp','control.cpp','run.py'):packed(out/(name+'.gz'),(HERE/name).read_bytes())
 spec=importlib.util.spec_from_file_location('transport',ROOT/'archive/experiments/proto/archive/native-abi/percpu-gs-origin/run.py');transport=importlib.util.module_from_spec(spec);spec.loader.exec_module(transport)
 try:
  source=w/'source';source.mkdir()
  with tarfile.open(HEADERS,'r:gz') as t:t.extractall(source,filter='data')
  packed(out/'header-input.json.gz',json.dumps(dict(path=str(HEADERS),revision='b809cfaaf37b')).encode())
  prepared=w/'prepared';prepared.mkdir()
  for entry in KERNEL.iterdir():
   if entry.name not in ('Makefile','source','include','.config'):(prepared/entry.name).symlink_to(entry)
  shutil.copytree(KERNEL/'include',prepared/'include',symlinks=True);shutil.copyfile(KERNEL/'.config',prepared/'.config');(prepared/'source').symlink_to(source)
  module=w/'module';module.mkdir()
  for name in ('abi.h','body.h','frames_trace.h','Makefile','probe.c'):shutil.copyfile(HERE/name,module/name)
  layouts={name:command(out,['pahole','-C',name,KERNEL/'vmlinux'],'image-'+name).decode() for name in ('bpf_prog','bpf_prog_aux')}
  header=[]
  for typ,member,macro in [('bpf_prog','aux','IMAGE_PROG_AUX'),('bpf_prog_aux','func_cnt','IMAGE_AUX_FUNC_CNT'),('bpf_prog_aux','func','IMAGE_AUX_FUNC'),('bpf_prog_aux','stack_depth','IMAGE_AUX_STACK_DEPTH'),('bpf_prog_aux','priv_stack_ptr','IMAGE_AUX_PRIV_STACK_PTR')]:
   header.append('#define '+macro+' '+re.search(r'\b'+member+r';\s*/\*\s*(\d+)',layouts[typ])[1])
  (module/'frame_layout.h').write_text('\n'.join(header)+'\n');packed(out/'frame_layout.h.gz',(module/'frame_layout.h').read_bytes())
  command(out,['gcc','--version'],'native-compiler')
  command(out,['make','-s','-C',source,'O='+str(prepared),'M='+str(module),'-j2','modules'],'module-build')
  command(out,['objdump','-dr',module/'probe.o'],'native-disassembly')
  common=['clang++-18','-O2','-g','-target','bpf','-mcpu=v3','-fno-exceptions','-fno-rtti','-I/usr/include/x86_64-linux-gnu']
  command(out,[*common,'-c',HERE / 'component.cpp','-o',w/'component.o'],'component-build')
  command(out,[*common,'-S','-emit-llvm',HERE / 'component.cpp','-o',w/'component.ll'],'component-ir')
  command(out,['llvm-objdump-18','-dr',w/'component.o'],'component-disassembly')
  command(out,['clang++-18','-O2','-Wall','-Wextra','-Werror','-static','-I',ROOT/'kernel/tools/lib','-I',ROOT/'kernel/tools/include',HERE / 'control.cpp','/workspaces/canonical/20261006-2d3e88d9f/libbpf-current-cc0b.a','-lelf','-lz','-lzstd','-o',w/'control'],'control-build')
  command(out,['clang++-18','--version'],'bpf-compiler');command(out,['qemu-system-x86_64','--version'],'qemu')
  for name,path in [('probe.ko',module/'probe.ko'),('component.o',w/'component.o'),('component.ll',w/'component.ll'),('control',w/'control'),('image-config',KERNEL/'.config'),('image-compile.h',KERNEL/'include/generated/compile.h')]:packed(out/(name+'.gz'),path.read_bytes())
  for mode in ('native','compiled'):
   files={'probe.ko':module/'probe.ko','control':w/'control'}
   if mode=='compiled':files['component.o']=w/'component.o'
   launch='/bin/busybox insmod /probe.ko > /output/insmod.log 2>&1\necho $? > /output/insmod.rc\n/control '+('bpf' if mode=='compiled' else 'native')+' > /output/cases.csv 2> /output/control.log\necho $? > /output/control.rc'
   transport.guest(out,w,KERNEL/'arch/x86/boot/bzImage',files,launch,mode)
   if gzip.decompress((out/mode/'insmod.rc.gz').read_bytes()).strip()!=b'0' or gzip.decompress((out/mode/'control.rc.gz').read_bytes()).strip()!=b'0':raise RuntimeError(mode+' guest failed')
 finally:
  # Prepared/source trees are build scratch. Retain compressed small outputs,
  # rather than archive symlinked canonical images or full copied headers.
  with tarfile.open(out/'artifacts.tar.gz','w:gz') as t:
   for path in (w/'component.o',w/'component.ll',w/'control',w/'module/probe.ko',w/'module/frame_layout.h'):
    if path.exists():t.add(path,arcname=path.name)
 print(out,flush=True)
if __name__=='__main__':main()
