#!/usr/bin/env python3
"""Relink retained native objects with RT entries, process views and a test owner.

This builds two native objects and links Linux normally. It runs no eBPF
image compilation/admission batch and does not alter the retained base tree.
"""
import argparse,gzip,io,json,shlex,shutil,subprocess,tarfile,traceback
from pathlib import Path
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[1]
def main():
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('--work',type=Path,required=True);p.add_argument('--out',type=Path,required=True);p.add_argument('--pahole',type=Path,required=True,help='encoder matching the retained kernel configuration');a=p.parse_args();w=a.work.resolve();o=a.out.resolve();w.mkdir(parents=True,exist_ok=True);o.mkdir(parents=True,exist_ok=True)
 base=Path('/var/tmp/sc-native-inline-cr4-20261012/image');retained=ROOT/'.build/rt-scheduler-frontier-20261015-07';source=retained/'kernel-source';coherent=retained/'coherent-substrate-image'
 def pack(name,data):(o/(name+'.gz')).write_bytes(gzip.compress(data))
 def run(label,args,**kwargs):
  args=list(map(str,args));r=subprocess.run(args,capture_output=True,**kwargs);pack(label+'.log',json.dumps(dict(argv=args,cwd=str(kwargs.get('cwd',ROOT)),rc=r.returncode)).encode()+b'\n'+r.stdout+r.stderr)
  if r.returncode:raise RuntimeError(label+': '+r.stderr.decode(errors='replace')[-2500:])
  return r.stdout
 try:
  native=w/'native';native.mkdir(exist_ok=True)
  for name in ['function_entries.c','function_contract.h','function_arguments.h','function_views.c','function_views.h','function_binding.h','syscall_kfuncs.h']:
   data=(ROOT/'kernel/kernel/ebpfos'/name).read_bytes();(native/name).write_bytes(data);pack(name,data)
  for name in ['probe.c','abi.h']:
   data=(HERE/name).read_bytes();(native/name).write_bytes(data);pack(name,data)
  saved=json.loads((coherent/'compiler-flags.json').read_text())['c']
  # The command contains only this original C compilation, with no shell tail.
  assert ';'not in saved and '|'not in saved
  for name in ['function_views','probe']:
   args=[arg for arg in saved if not arg.startswith('-Wp,-MMD,')]
   args=[arg.replace('native_set',name)if arg.startswith(('-DKBUILD','-D__KBUILD'))else arg for arg in args]
   args+=['-c','-o',str(native/(name+'.o')),str(native/(name+'.c'))]
   if name=='probe':args[1:1]=['-DPP_BUILTIN','-DPP_PROCESS_VIEWS']
   run(name+'-build',args,cwd=base);pack(name+'.o',(native/(name+'.o')).read_bytes())
  # Freeze the complete committed relinker header tree, keeping concurrent
  # compiler edits outside this focused native build.
  tools=w/'tools';tools.mkdir(exist_ok=True)
  archive=run('tool-snapshot',['git','archive','HEAD','tools/componentizer'])
  with tarfile.open(fileobj=io.BytesIO(archive))as t:t.extractall(tools,filter='data')
  linker=tools/'tools/componentizer/native_set/relink_registered_image.py'
  extra=w/'extra.a';run('extra-archive',['llvm-ar-18','cDPrST',extra,native/'function_views.o',native/'probe.o'])
  order=run('extra-initcalls',['perl',source/'scripts/generate_initcall_order.pl','extra.a'],cwd=w,env={**__import__('os').environ,'NM':'llvm-nm-18','objtree':str(w),'PARALLELISM':'1'}).decode()
  # The retained aggregate already contains ordered, coalesced initcall
  # sections. Preserve them before adding the new records at each level.
  import re
  order=re.sub(r'(\.initcall[0-9a-z]+\.init\s*:\s*\{)',lambda m:m[0]+'\n\t\t*('+m[0].split(':')[0].strip()+') ;',order)
  script=w/'extra-initcalls.lds';script.write_text(order);pack('extra-initcalls.lds',order.encode())
  machine=w/'vmlinux.o'
  run('append-native',['ld.lld-18','--threads=1','-m','elf_x86_64','-mllvm','-import-instr-limit=5','-z','noexecstack','-r','-o',machine,'-T',script,coherent/'vmlinux.o','--whole-archive',extra,'--no-whole-archive'])
  run('objtool',[base/'tools/objtool/objtool','--hacks=jump_label','--hacks=noinstr','--ibt','--mcount','--mnop','--static-call','--uaccess','--link',machine])
  args=['python3',linker,'--base',base,'--source',source,'--native-set',coherent/'native-list/linux/ebpfos_native_set.def','--machine-object',machine,'--output',w/'image','--raw',o/'image','--pahole',a.pahole.resolve()]
  if (w/'image').exists():
   if (w/'image/arch/x86/boot/bzImage').exists():raise RuntimeError('completed image already exists; reuse it')
   shutil.rmtree(w/'image')
  run('native-link',args,cwd=ROOT)
  pack('context.json',json.dumps(dict(base=str(base),source=str(source),kernel=subprocess.check_output(['git','-C',ROOT/'kernel','rev-parse','HEAD'],text=True).strip(),parent=subprocess.check_output(['git','rev-parse','HEAD'],cwd=ROOT,text=True).strip(),scope='two native C objects appended to retained RT aggregate plus Linux native link; no eBPF image batch',configuration_unchanged=True,image=str(w/'image/arch/x86/boot/bzImage'))).encode());pack('rt_image.py',Path(__file__).read_bytes())
  print('focused native image ready',flush=True)
 except BaseException:pack('failure.log',traceback.format_exc().encode());raise
if __name__=='__main__':main()
