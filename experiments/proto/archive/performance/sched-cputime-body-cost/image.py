#!/usr/bin/env python3
"""Link only the native measurement carrier into an existing registered image."""
from pathlib import Path
import argparse,gzip,json,os,shlex,subprocess,traceback
HERE=Path(__file__).resolve().parent;ROOT=next(p for p in HERE.parents if (p / 'AGENTS.md').is_file())
BASE=Path('/var/tmp/sc-native-inline-cr4-20261012/image');SOURCE=Path('/var/tmp/sc-native-inline-cr4-20261012/source');U=ROOT/'.build/u-scheduler-image-storage-20261015/image';LIB=Path('/workspaces/canonical/20261006-2d3e88d9f/libbpf-current-cc0b.a')
def pack(p,b):p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(gzip.compress(b))
def main():
 p=argparse.ArgumentParser();p.add_argument('--out',type=Path,required=True);a=p.parse_args();out=a.out.resolve();w=out/'work';number=len(list(out.glob('carrier-build*')))+1;r=out/('carrier-build-%02d'%number);r.mkdir();image=w/('image-%02d'%number)
 def command(label,args,**kw):
  args=list(map(str,args));result=subprocess.run(args,capture_output=True,**kw);pack(r/(label+'.log.gz'),json.dumps(dict(argv=args,rc=result.returncode)).encode()+b'\n'+result.stdout+result.stderr)
  if result.returncode:raise RuntimeError(label+': '+result.stderr.decode(errors='replace')[-2200:])
  return result.stdout
 try:
  for f in HERE.iterdir():
   if f.is_file():pack(r/(f.name+'.gz'),f.read_bytes())
  inc=['-I',ROOT/'kernel/tools/lib','-I',ROOT/'kernel/tools/include/uapi'];command('layout-build',['clang++-18','-O2','-std=c++17',*inc,HERE/'layout.cpp',LIB,'-lelf','-lz','-lzstd','-o',w/'layout']);(w/'layout.h').write_bytes(command('layout',[w/'layout',U/'vmlinux']));pack(out/'layout.h.gz',(w/'layout.h').read_bytes())
  flags=shlex.split((BASE/'kernel/ebpfos/.native_set.o.cmd').read_text().splitlines()[0].split(':=',1)[1]);flags=[x for x in flags if not x.startswith(('-Wp,-MMD,','-Wp,-MD,','-Wp,-MT,','-flto','-fsplit-lto-unit'))];flags[flags.index('-o')+1]=str(w/'carrier.o');flags[-1]=str(HERE/'carrier.c');flags.extend(['-g0','-fno-lto','-fno-asynchronous-unwind-tables','-fno-unwind-tables','-I'+str(w),'-I'+str(HERE)]);command('carrier-compile',flags,cwd=BASE);pack(r/'carrier.o.gz',(w/'carrier.o').read_bytes())
  sections=command('carrier-sections',['readelf','-SW',w/'carrier.o']).decode();import re
  section=re.findall(r'\] (\.initcall6\.init\.\.[^ ]+) ',sections);assert len(section)==1
  command('initcall-placement',['llvm-objcopy-18','--rename-section',section[0]+'=.initcall6.init',w/'carrier.o'])
  command('aggregate',['ld.lld-18','--threads=1','-m','elf_x86_64','-r',U/'vmlinux.o',w/'carrier.o','-o',w/'with-carrier.o'])
  command('objtool',[BASE/'tools/objtool/objtool','--hacks=jump_label','--hacks=noinstr','--ibt','--mcount','--mnop','--static-call','--uaccess','--link',w/'with-carrier.o'])
  command('image',['python3', ROOT/'tools/compiler.py', 'native-set', 'relink-registered-image','--base',BASE,'--source',ROOT/'kernel','--native-set',U/'native-registration.def','--machine-object',w/'with-carrier.o','--btf-source',U/'vmlinux','--output',image,'--raw',r/'image','--pahole',ROOT/'.build/p-native-record-abi-20261014/toolchain/pahole-build/pahole'])
  pack(out/'measurement-image.json.gz',json.dumps(dict(image=str(image),raw=str(r))).encode())
  pack(out/'carrier-disassembly.log.gz',command('disassembly',['objdump','-drw',w/'carrier.o']));print('Direct-call measurement image built; original native machine bodies borrowed unchanged',flush=True)
 except BaseException:pack(r/'failure.log.gz',traceback.format_exc().encode());raise
if __name__=='__main__':main()
