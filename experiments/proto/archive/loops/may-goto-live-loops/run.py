#!/usr/bin/env python3
"""Stock may_goto on four original Linux loops during an actual BusyBox workload."""
from pathlib import Path
import argparse,gzip,hashlib,importlib.util,json,resource,shlex,shutil,subprocess,traceback
HERE=Path(__file__).resolve().parent;ROOT=next(p for p in HERE.parents if (p / 'AGENTS.md').is_file());CANON=Path('/workspaces/canonical/20261006-2d3e88d9f')
def packed(p,b):p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(gzip.compress(b))
def main():
 resource.setrlimit(resource.RLIMIT_CORE,(0,0));p=argparse.ArgumentParser();p.add_argument('--out',type=Path,required=True);p.add_argument('--source',type=Path);a=p.parse_args();out=a.out.resolve();out.mkdir();w=out/'work';w.mkdir()
 def command(name,args):
  args=list(map(str,args));r=subprocess.run(args,capture_output=True);packed(out/(name+'.log.gz'),json.dumps(dict(argv=args,rc=r.returncode)).encode()+b'\n'+r.stdout+r.stderr)
  if r.returncode:raise RuntimeError(name+': '+r.stderr.decode(errors='replace')[-3500:])
  return r.stdout
 try:
  for name in ('run.py','shape.cpp','control.cpp','probe.bpf.c','workload.sh','stress.c'):packed(out/(name+'.gz'),(HERE/name).read_bytes())
  if a.source:(w/'source.bc').write_bytes(gzip.decompress(a.source.read_bytes()))
  else:
   command('source-extraction',['llvm-extract-18','--func=strnlen','--func=strcmp','--func=strncmp','--func=strlen',CANON/'linked-ir.bc','-o',w/'selected.bc']);command('source-prune',['opt-18','--strip-debug','-passes=globaldce',w/'selected.bc','-o',w/'source.bc'])
  packed(out/'source.bc.gz',(w/'source.bc').read_bytes());packed(out/'generic-cut.cpp.gz',(HERE / '../integer-parser-verified-steps/shape.cpp').read_bytes())
  command('compiler',['clang++-18','--version']);flags=shlex.split(subprocess.check_output(['llvm-config-18','--cxxflags','--ldflags','--system-libs','--libs','core','irreader','bitwriter','transformutils','analysis'],text=True))
  command('shape-build',['clang++-18','-O2',*flags,'-std=c++17',HERE / 'shape.cpp','-o',w/'shape'])
  command('probe-build',['clang-18','-target','bpf','-fshort-wchar','-O2','-g','-I',ROOT/'kernel/tools/lib','-I',ROOT/'kernel/tools/include/uapi','-I','/usr/include/x86_64-linux-gnu','-emit-llvm','-c',HERE / 'probe.bpf.c','-o',w/'probe.bc'])
  command('link',['llvm-link-18',w/'source.bc',w/'probe.bc','-o',w/'combined.bc']);command('shape',[w/'shape',w/'combined.bc',w/'shaped.bc']);command('opt',['opt-18','-passes=always-inline,globaldce',w/'shaped.bc','-o',w/'final.bc']);command('codegen',['llc-18','-mtriple=bpf','-mcpu=v3','-filetype=obj',w/'final.bc','-o',w/'probe.o'])
  for name in ('final.bc','probe.o'):packed(out/(name+'.gz'),(w/name).read_bytes())
  packed(out/'final.ll.gz',command('ir',['llvm-dis-18',w/'final.bc','-o','-']));command('disassembly',['llvm-objdump-18','-dr',w/'probe.o'])
  command('control-build',['clang++-18','-O2','-static','-I',ROOT/'kernel/tools/lib','-I',ROOT/'kernel/tools/include',HERE / 'control.cpp',CANON/'libbpf-current-cc0b.a','-lelf','-lz','-lzstd','-o',w/'control']);packed(out/'control.gz',(w/'control').read_bytes())
  mod=w/'module';mod.mkdir();shutil.copyfile(HERE / 'stress.c',mod/'stress.c');(mod/'Makefile').write_text('obj-m += stress.o\n');command('stress-build',['make','-C',ROOT/'kernel','O='+str(ROOT/'.build/kvm-test-kernel-x86_64'),'M='+str(mod),'modules','-j2']);packed(out/'stress.ko.gz',(mod/'stress.ko').read_bytes())
  path=ROOT/'experiments/proto/archive/native-abi/percpu-gs-origin/run.py';spec=importlib.util.spec_from_file_location('transport',path);t=importlib.util.module_from_spec(spec);spec.loader.exec_module(t)
  image=ROOT/'.build/kvm-test-kernel-x86_64/arch/x86/boot/bzImage';packed(out/'context.json.gz',json.dumps(dict(image=str(image),image_sha256=hashlib.sha256(image.read_bytes()).hexdigest(),llvm='18.1.3',source=str(CANON/'linked-ir.bc'),scope='Actual fexit calls during BusyBox; source byte reads use checked probe-read; stock may_goto; no budget change')).encode())
  for label in ('native','shadow'):
   t.guest(out,w,image,{'control':w/'control','probe.o':w/'probe.o','workload.sh':HERE / 'workload.sh','stress.ko':mod/'stress.ko'},'/control /probe.o '+label+' > /output/control.txt 2> /output/control.log\necho $? > /output/control.rc',label)
   assert gzip.decompress((out/label/'control.rc.gz').read_bytes()).strip()==b'0',label
   print(label+' KVM complete',flush=True)
 except BaseException:packed(out/'failure.log.gz',traceback.format_exc().encode());raise
 finally:shutil.rmtree(w)
if __name__=='__main__':main()
