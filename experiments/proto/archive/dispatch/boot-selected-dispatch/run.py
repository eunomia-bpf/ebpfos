#!/usr/bin/env python3
"""Boot-stable target selector, 2..8 closed switch targets, separate KVM."""
import argparse,gzip,importlib.util,json,subprocess,traceback
from pathlib import Path
HERE=Path(__file__).resolve().parent;ROOT=next(p for p in HERE.parents if (p / 'AGENTS.md').is_file())
def packed(p,b):p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(gzip.compress(b))
def command(out,args,name):
 args=list(map(str,args));p=subprocess.run(args,capture_output=True);packed(out/(name+'.log.gz'),json.dumps(dict(argv=args,rc=p.returncode)).encode()+b'\n'+p.stdout+p.stderr)
 if p.returncode:raise RuntimeError(name+': '+p.stderr.decode(errors='replace')[-2000:])
 return p.stdout
def main():
 p=argparse.ArgumentParser();p.add_argument('--out',type=Path,required=True);a=p.parse_args();out=a.out.resolve();out.mkdir();w=out/'work';w.mkdir()
 try:
  for name in ('run.py','component.c','control.cpp','functions.h'):packed(out/(name+'.gz'),(HERE/name).read_bytes())
  command(out,['clang-18','--version'],'compiler');command(out,['clang-18','-O2','-g','-target','bpf','-emit-llvm','-c',HERE/'component.c','-o',w/'component.bc'],'frontend')
  command(out,['llc-18','-mtriple=bpf','-mcpu=v3','-stack-size-section','-filetype=obj',w/'component.bc','-o',w/'component.o'],'bpf-codegen')
  packed(out/'component.o.gz',(w/'component.o').read_bytes());packed(out/'component.bc.gz',(w/'component.bc').read_bytes())
  command(out,['llvm-objdump-18','-dr',w/'component.o'],'bpf-disassembly')
  command(out,['clang++-18','-O2','-fno-jump-tables','-static','-Wall','-Wextra','-Werror','-I',ROOT/'kernel/tools/lib','-I',ROOT/'kernel/tools/include',HERE/'control.cpp','/workspaces/canonical/20261006-2d3e88d9f/libbpf-current-cc0b.a','-lelf','-lz','-lzstd','-o',w/'control'],'controller-build')
  packed(out/'control.gz',(w/'control').read_bytes());command(out,['objdump','-dr',w/'control'],'native-disassembly')
  path=HERE / '../../native-abi/percpu-gs-origin/run.py';packed(out/'transport.py.gz',path.read_bytes());spec=importlib.util.spec_from_file_location('transport',path);t=importlib.util.module_from_spec(spec);spec.loader.exec_module(t)
  image=ROOT/'.build/kvm-test-kernel-x86_64/arch/x86/boot/bzImage'
  for mode in ('native','compiled'):
   t.guest(out,w,image,{'control':w/'control','component.o':w/'component.o'},f'/control {mode} > /output/cases.csv 2> /output/control.log\necho $? > /output/control.rc',mode)
   assert gzip.decompress((out/mode/'control.rc.gz').read_bytes()).strip()==b'0';print(mode+' KVM complete',flush=True)
 except Exception:packed(out/'failure.log.gz',traceback.format_exc().encode());raise
if __name__=='__main__':main()
