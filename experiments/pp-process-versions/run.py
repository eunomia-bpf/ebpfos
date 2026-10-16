#!/usr/bin/env python3
"""Focused per-view VMA policy run; Python only builds, transports and reports."""
import argparse,gzip,hashlib,io,json,shutil,subprocess,sys,tarfile,traceback
from pathlib import Path
HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]
def packed(path,data):
 path.parent.mkdir(parents=True,exist_ok=True);path.write_bytes(gzip.compress(data))
def main():
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('--out',type=Path,required=True);p.add_argument('--work',type=Path,required=True);p.add_argument('--arm',choices=['all','native','compiled'],default='all');a=p.parse_args()
 out=a.out.resolve();out.mkdir(parents=True,exist_ok=True);work=a.work.resolve();work.mkdir(parents=True,exist_ok=True)
 def command(label,args):
  args=list(map(str,args));r=subprocess.run(args,capture_output=True);packed(out/(label+'.log.gz'),json.dumps(dict(argv=args,rc=r.returncode)).encode()+b'\n'+r.stdout+r.stderr)
  if r.returncode:raise RuntimeError(label+': '+r.stderr.decode(errors='replace')[-3000:])
  return r.stdout
 try:
  for name in ['probe.c','abi.h','policy.bpf.c','control.cpp','worker.c','run.py']:
   packed(out/(name+'.gz'),(HERE/name).read_bytes())
  contract=ROOT/'kernel/kernel/ebpfos/function_contract.h';packed(out/'function_contract.h.gz',contract.read_bytes());shutil.copyfile(contract,work/'function_contract.h')
  for name in ['probe.c','abi.h']:shutil.copyfile(HERE/name,work/name)
  (work/'Makefile').write_text('obj-m += probe.o\n')
  base=ROOT/'.build/kvm-test-kernel-x86_64';image=base/'arch/x86/boot/bzImage'
  # Match the actual #63 oracle ABI. Current bpf_prog_aux has grown; using
  # current headers against this image reads the wrong cold metadata offsets.
  source=work/'native-source';prepared=work/'native-build'
  if not source.exists():
   source.mkdir();snapshot=command('native-source',['git','-C',ROOT/'kernel','archive','b809cfaaf37b','include','arch/x86','scripts','tools/include','tools/objtool','Makefile','Kbuild'])
   with tarfile.open(fileobj=io.BytesIO(snapshot))as archive:archive.extractall(source,filter='data')
   prepared.mkdir()
   for entry in base.iterdir():
    if entry.name in ['Makefile','source','include','.config']:continue
    (prepared/entry.name).symlink_to(entry)
   shutil.copytree(base/'include',prepared/'include',symlinks=True);shutil.copyfile(base/'.config',prepared/'.config');(prepared/'source').symlink_to(source)
  command('module-build',['make','-s','-C',source,'O='+str(prepared),'M='+str(work),'modules','-j2'])
  command('module-disassembly',['objdump','-dr',work/'probe.o'])
  for label,result,extra in [('deny',-22,[]),('allow',0,[]),('helper',-22,['-DUSE_HELPER']),('wrong-return',-22,['-DRETURN_TYPE=long'])]:
   command(label+'-build',['clang-18','-target','bpf','-g','-O2','-I',ROOT/'kernel/tools/lib','-I','/usr/include/x86_64-linux-gnu','-DSPLIT_RESULT='+str(result),*extra,'-c',HERE/'policy.bpf.c','-o',work/(label+'.o')])
   command(label+'-bytecode',['llvm-objdump-18','-dr',work/(label+'.o')])
  command('worker-build',['gcc','-O2','-static',HERE/'worker.c','-o',work/'worker'])
  command('control-build',['clang++-18','-O2','-static','-I',ROOT/'kernel/tools/lib','-I',ROOT/'kernel/tools/include',HERE/'control.cpp','/workspaces/canonical/20261006-2d3e88d9f/libbpf-current-cc0b.a','-lelf','-lz','-lzstd','-o',work/'control'])
  for name in ['probe.ko','deny.o','allow.o','helper.o','wrong-return.o','worker','control']:packed(out/(name+'.gz'),(work/name).read_bytes())
  command('clang-version',['clang-18','--version']);command('gcc-version',['gcc','--version'])
  packed(out/'context.json.gz',json.dumps(dict(kernel_commit=subprocess.check_output(['git','-C',ROOT/'kernel','rev-parse','HEAD'],text=True).strip(),image=str(image),image_sha256=hashlib.sha256(image.read_bytes()).hexdigest(),contract_sha256=hashlib.sha256(contract.read_bytes()).hexdigest(),kernel_compile=(base/'include/generated/compile.h').read_text(),native_headers='b809cfaaf37b',scope='private VMA split policies; original may_split caller; RT cold function contract; no whole-image batch')).encode())
  sys.path.insert(0,str(ROOT/'experiments/rt-live'));from component_run import guest
  for arm in (['native','compiled']if a.arm=='all'else[a.arm]):
   launch='''btf_address=$(/bin/busybox awk '$3=="bpf_get_btf_vmlinux"{print "0x"$1}' /proc/kallsyms)
name_address=$(/bin/busybox awk '$3=="btf_name_by_offset"{print "0x"$1}' /proc/kallsyms)
/bin/busybox insmod /probe.ko btf_address="$btf_address" name_address="$name_address" > /output/module.log 2>&1
echo $? > /output/module.rc
/control '''+arm+''' > /output/cases.csv 2> /output/control.log
echo $? > /output/control.rc
/bin/busybox rmmod probe > /output/remove.log 2>&1
echo $? > /output/remove.rc
'''
   packed(out/(arm+'-launch.sh.gz'),launch.encode())
   guest(work/"guests"/out.name,out,image,{name:work/name for name in ['probe.ko','control','worker','deny.o','allow.o','helper.o','wrong-return.o']},launch,arm)
   for step in ['module','control','remove']:
    rc=gzip.decompress((out/arm/(step+'.rc.gz')).read_bytes()).strip()
    if rc!=b'0':raise RuntimeError(arm+' '+step+' rc='+str(rc))
   print(arm+' KVM passed',flush=True)
 except BaseException:packed(out/'failure.log.gz',traceback.format_exc().encode());raise
if __name__=='__main__':main()
