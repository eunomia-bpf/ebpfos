#!/usr/bin/env python3
"""Measure the unchanged cut's aggregate boundary on one real retry body."""
import argparse,gzip,hashlib,importlib.util,json,re,resource,shlex,shutil,subprocess,traceback
from pathlib import Path
HERE=Path(__file__).resolve().parent;ROOT=next(p for p in HERE.parents if (p / 'AGENTS.md').is_file());CANONICAL=Path('/workspaces/canonical/20261006-2d3e88d9f')
def packed(path,data):path.parent.mkdir(parents=True,exist_ok=True);path.write_bytes(gzip.compress(data))
def command(out,args,name,allow_failure=False):
 args=list(map(str,args));p=subprocess.run(args,capture_output=True);packed(out/(name+'.log.gz'),json.dumps(dict(argv=args,rc=p.returncode)).encode()+b'\n'+p.stdout+p.stderr)
 if p.returncode and not allow_failure:raise RuntimeError(name+': '+p.stderr.decode(errors='replace')[-1800:])
 return p

def main():
 p=argparse.ArgumentParser();p.add_argument('--out',type=Path,required=True);a=p.parse_args();out=a.out.resolve();out.mkdir();w=out/'work';w.mkdir();resource.setrlimit(resource.RLIMIT_CORE,(0,0))
 frozen=w/'sources';source=frozen / HERE.relative_to(ROOT);source.mkdir(parents=True)
 for name in ('run.py','shape.cpp','control.cpp','reader.bpf.c','fixture.h'):shutil.copyfile(HERE/name,source/name);packed(out/(name+'.gz'),(source/name).read_bytes())
 generic=frozen / 'experiments/proto/archive/loops/integer-parser-verified-steps';generic.mkdir(parents=True);shutil.copyfile(HERE / '../integer-parser-verified-steps/shape.cpp',generic/'shape.cpp');packed(out/'generic-cut.cpp.gz',(generic/'shape.cpp').read_bytes())
 try:
  command(out,['llvm-extract-18','--recursive','--func=set_dumpable',CANONICAL/'linked-ir.bc','-o',w/'source.bc'],'source-extraction');packed(out/'source.bc.gz',(w/'source.bc').read_bytes())
  compiler=ROOT/'results/wk-20261012T163930Z/compiler/assembly.so.gz';data=gzip.decompress(compiler.read_bytes());(w/'assembly.so').write_bytes(data);packed(out/'assembly.so.gz',data)
  command(out,['opt-18','-load-pass-plugin='+str(w/'assembly.so'),'-passes=p-x86-lower,verify',w/'source.bc','-o',w/'lower.bc'],'landed-assembly')
  command(out,['opt-18','-passes=instcombine,verify',w/'lower.bc','-o',w/'combined.bc'],'ordinary-instcombine')
  for name in ('source','lower','combined'):
   packed(out/(name+'.bc.gz'),(w/(name+'.bc')).read_bytes());packed(out/(name+'.ll.gz'),command(out,['llvm-dis-18',w/(name+'.bc'),'-o','-'],name+'-ir').stdout)
  flags=shlex.split(subprocess.check_output(['llvm-config-18','--cxxflags','--ldflags','--system-libs','--libs','core','irreader','bitwriter','transformutils','analysis'],text=True))
  command(out,['clang++-18','-O2',*flags,'-std=c++17',source/'shape.cpp','-o',w/'shape'],'shape-build')
  command(out,['clang-18','-target','bpf','-fshort-wchar','-O2','-g','-emit-llvm','-c',source/'reader.bpf.c','-o',w/'reader.bc'],'reader-build')
  for name in ('lower','combined'):
   command(out,['llvm-link-18',w/(name+'.bc'),w/'reader.bc','-o',w/(name+'-reader.bc')],name+'-link')
   r=command(out,[w/'shape',w/(name+'-reader.bc'),'bpf',1,w/(name+'-cut.bc')],name+'-cut',True)
   assert r.returncode and b'Unsupported carried value' in r.stderr,(name,r.returncode,r.stderr[-1800:])
  command(out,[w/'shape',w/'lower-reader.bc','bpf',0,w/'0.bc'],'shape-0');command(out,['llc-18','-mtriple=bpf','-mcpu=v3','-filetype=obj',w/'0.bc','-o',w/'0.o'],'codegen-0')
  for ext in ('bc','o'):packed(out/('0.'+ext+'.gz'),(w/('0.'+ext)).read_bytes())
  shape=command(out,[w/'shape',w/'source.bc','native',0,w/'native.bc'],'native-shape').stdout;offset=int(re.search(rb'flags_offset,(\d+)',shape)[1]);packed(out/'native.bc.gz',(w/'native.bc').read_bytes())
  command(out,['llc-18','-mtriple=x86_64-linux-gnu','-filetype=obj',w/'native.bc','-o',w/'native.o'],'native-codegen');packed(out/'native.o.gz',(w/'native.o').read_bytes())
  command(out,['clang++-18','-O2','-std=c++17','-Wall','-Wextra','-Werror','-static','-I',ROOT/'kernel/tools/lib','-I',ROOT/'kernel/tools/include',source/'control.cpp',w/'native.o',CANONICAL/'libbpf-current-cc0b.a','-lelf','-lz','-lzstd','-o',w/'control'],'control-build');packed(out/'control.gz',(w/'control').read_bytes())
  command(out,['clang++-18','--version'],'compiler');command(out,['qemu-system-x86_64','--version'],'qemu')
  path=ROOT/'experiments/proto/archive/native-abi/percpu-gs-origin/run.py';packed(out/'transport.py.gz',path.read_bytes());spec=importlib.util.spec_from_file_location('transport',path);transport=importlib.util.module_from_spec(spec);spec.loader.exec_module(transport)
  image=ROOT/'.build/kvm-test-kernel-x86_64/arch/x86/boot/bzImage';packed(out/'context.json.gz',json.dumps(dict(image=str(image),image_sha256=hashlib.sha256(image.read_bytes()).hexdigest(),source=str(CANONICAL/'linked-ir.bc'),function='set_dumpable',flags_offset=offset,scope='cut refuses aggregate; original native stable controls; uncut BPF load only; no compiled source execution')).encode())
  transport.guest(out,w,image,{'control':w/'control'},f'/control native {offset} > /output/cases.csv 2> /output/control.log\necho $? > /output/control.rc','native')
  assert gzip.decompress((out/'native/control.rc.gz').read_bytes()).strip()==b'0';print('Original native KVM flags checks complete',flush=True)
  transport.guest(out,w,image,{'control':w/'control','0.o':w/'0.o'},'/control compiled > /output/control.log 2>&1\necho $? > /output/control.rc','compiled')
  assert gzip.decompress((out/'compiled/control.rc.gz').read_bytes()).strip()==b'0';print('Uncut KVM admission control complete; no BPF entry executes',flush=True)
 except Exception:packed(out/'failure.log.gz',traceback.format_exc().encode());raise
 finally:shutil.rmtree(w)
if __name__=='__main__':main()
