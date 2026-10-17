#!/usr/bin/env python3
"""Measure the unchanged cut's boundary with a real address-valued prefix local."""
import argparse,gzip,hashlib,importlib.util,json,resource,shlex,shutil,subprocess,traceback
from pathlib import Path
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[2];CANONICAL=Path('/workspaces/canonical/20261006-2d3e88d9f')
def packed(p,data):p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(gzip.compress(data))
def command(out,args,label,required=True):
 args=list(map(str,args));r=subprocess.run(args,capture_output=True);packed(out/(label+'.log.gz'),json.dumps(dict(argv=args,rc=r.returncode)).encode()+b'\n'+r.stdout+r.stderr)
 if required:r.check_returncode()
 return r

def main():
 resource.setrlimit(resource.RLIMIT_CORE,(0,0));p=argparse.ArgumentParser();p.add_argument('--out',required=True,type=Path);a=p.parse_args();out=a.out.resolve();out.mkdir();w=out/'work';w.mkdir();frozen=w/'sources';source=frozen / HERE.relative_to(ROOT);source.mkdir(parents=True)
 try:
  for n in ('shape.cpp','control.cpp','reader.bpf.c','fixture.h','run.py'):shutil.copyfile(HERE/n,source/n);packed(out/(n+'.gz'),(source/n).read_bytes())
  generic=frozen / 'experiments/proto/archive/loops/integer-parser-verified-steps';generic.mkdir(parents=True);shutil.copyfile(HERE / '../archive/loops/integer-parser-verified-steps/shape.cpp',generic/'shape.cpp');packed(out/'generic-cut.cpp.gz',(generic/'shape.cpp').read_bytes())
  selected=ROOT/'results/proto-acpi-argument-20261013-preflight/complete.bc.gz';(w/'broad.bc').write_bytes(gzip.decompress(selected.read_bytes()))
  flags=shlex.split(subprocess.check_output(['llvm-config-18','--cxxflags','--ldflags','--system-libs','--libs','core','irreader','bitwriter','transformutils','analysis'],text=True))
  command(out,['clang++-18','--version'],'compiler');command(out,['clang++-18','-O2',*flags,'-std=c++17',source/'shape.cpp','-o',w/'shape'],'shape-build')
  command(out,[w/'shape',w/'broad.bc','close',0,w/'source.bc'],'close');packed(out/'source.bc.gz',(w/'source.bc').read_bytes());packed(out/'source.ll.gz',command(out,['llvm-dis-18',w/'source.bc','-o','-'],'source-ir').stdout)
  command(out,[w/'shape',w/'source.bc','native',0,w/'native.bc'],'native-shape');command(out,['llc-18','-mtriple=x86_64-linux-gnu','-filetype=obj',w/'native.bc','-o',w/'native.o'],'native-codegen')
  for n in ('native.bc','native.o'):packed(out/(n+'.gz'),(w/n).read_bytes())
  command(out,['clang-18','-target','bpf','-fshort-wchar','-O2','-g','-emit-llvm','-c',source/'reader.bpf.c','-o',w/'reader.bc'],'reader-build');command(out,['llvm-link-18',w/'source.bc',w/'reader.bc','-o',w/'combined.bc'],'reader-link')
  for q in (0,1,16):
   r=command(out,[w/'shape',w/'combined.bc','bpf',q,w/f'{q}.bc'],f'shape-{q}',False)
   if q:
    assert r.returncode and b'Unexpected spill user' in r.stderr and not (w/f'{q}.bc').exists();continue
   r.check_returncode();command(out,['llc-18','-mtriple=bpf','-mcpu=v3','-filetype=obj',w/'0.bc','-o',w/'0.o'],'codegen-0')
   for n in ('0.bc','0.o'):packed(out/(n+'.gz'),(w/n).read_bytes())
   packed(out/'0.ll.gz',command(out,['llvm-dis-18',w/'0.bc','-o','-'],'ir-0').stdout)
  command(out,['clang++-18','-O2','-std=c++17','-Wall','-Wextra','-Werror','-static','-I',ROOT/'kernel/tools/lib','-I',ROOT/'kernel/tools/include',source/'control.cpp',w/'native.o',CANONICAL/'libbpf-current-cc0b.a','-lelf','-lz','-lzstd','-o',w/'control'],'control-build');packed(out/'control.gz',(w/'control').read_bytes())
  path=ROOT/'experiments/proto/archive/native-abi/percpu-gs-origin/run.py';packed(out/'transport.py.gz',path.read_bytes());spec=importlib.util.spec_from_file_location('transport',path);transport=importlib.util.module_from_spec(spec);spec.loader.exec_module(transport)
  image=ROOT/'.build/kvm-test-kernel-x86_64/arch/x86/boot/bzImage';packed(out/'context.json.gz',json.dumps(dict(image=str(image),image_sha256=hashlib.sha256(image.read_bytes()).hexdigest(),function='acpi_ps_get_arg',scope='original stack bookkeeping retained; two unchanged cut construction refusals; original native plus uncut admission only')).encode())
  transport.guest(out,w,image,{'control':w/'control'},'/control native > /output/cases.csv 2> /output/control.log\necho $? > /output/control.rc','native');assert gzip.decompress((out/'native/control.rc.gz').read_bytes()).strip()==b'0';print('Original native KVM complete',flush=True)
  transport.guest(out,w,image,{'control':w/'control','0.o':w/'0.o'},'/control compiled > /output/control.log 2>&1\necho $? > /output/control.rc','compiled');assert gzip.decompress((out/'compiled/control.rc.gz').read_bytes()).strip()==b'0';print('Uncut KVM admission refusal retained; no compiled execution',flush=True)
 except Exception:packed(out/'failure.log.gz',traceback.format_exc().encode());raise
 finally:shutil.rmtree(w)
if __name__=='__main__':main()
