#!/usr/bin/env python3
"""One real parser family: generic loop cut, stock loads and separate native/JIT KVM."""
import argparse,gzip,importlib.util,json,shlex,subprocess,traceback
from pathlib import Path
HERE=Path(__file__).resolve().parent;ROOT=next(p for p in HERE.parents if (p / 'AGENTS.md').is_file())
CANONICAL=Path('/workspaces/canonical/20261006-2d3e88d9f')
def packed(p,data):p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(gzip.compress(data))
def command(out,args,name):
 args=list(map(str,args));p=subprocess.run(args,capture_output=True)
 packed(out/(name+'.log.gz'),json.dumps(dict(argv=args,rc=p.returncode)).encode()+b'\n'+p.stdout+p.stderr)
 if p.returncode:raise RuntimeError(name+': '+p.stderr.decode(errors='replace')[-2500:])
 return p.stdout

def main():
 p=argparse.ArgumentParser();p.add_argument('--out',type=Path,required=True);p.add_argument('--prepared',type=Path,default=ROOT/'.build/wk-whole-kernel/20261011T210138Z/prepared/linked.bc');a=p.parse_args()
 out=a.out.resolve();out.mkdir(exist_ok=True);w=out/'work';w.mkdir(exist_ok=True)
 for name in ('run.py','shape.cpp','control.cpp','cases.h'):packed(out/(name+'.gz'),(HERE/name).read_bytes())
 try:
  command(out,['llvm-extract-18','--func=_parse_integer_limit',a.prepared,'-o',w/'source.bc'],'selected-source-extraction')
  packed(out/'source.bc.gz',(w/'source.bc').read_bytes());packed(out/'source.ll.gz',command(out,['llvm-dis-18',w/'source.bc','-o','-'],'selected-source-ir'))
  command(out,['clang++-18','--version'],'compiler');command(out,['qemu-system-x86_64','--version'],'qemu')
  flags=shlex.split(subprocess.check_output(['llvm-config-18','--cxxflags','--ldflags','--system-libs','--libs','core','irreader','bitwriter','transformutils','analysis'],text=True))
  command(out,['clang++-18','-O2',*flags,'-std=c++17',HERE / 'shape.cpp','-o',w/'shape'],'final-shape-build')
  shapes=[]
  for q in (0,1,4,16):
   output=command(out,[w/'shape',w/'source.bc','bpf',q,w/f'{q}.bc'],f'final-shape-{q}');shapes.append(dict(quantum=q,output=output.decode()))
   command(out,['llc-18','-mtriple=bpf','-mcpu=v3','-filetype=obj',w/f'{q}.bc','-o',w/f'{q}.o'],f'final-codegen-{q}')
   for suffix in ('.bc','.o'):packed(out/(str(q)+suffix+'.gz'),(w/(str(q)+suffix)).read_bytes())
   packed(out/(str(q)+'.ll.gz'),command(out,['llvm-dis-18',w/f'{q}.bc','-o','-'],f'final-ir-{q}'))
  packed(out/'shapes.json.gz',json.dumps(shapes).encode())
  command(out,[w/'shape',w/'source.bc','native',0,w/'native.bc'],'final-native-shape');command(out,['llc-18','-mtriple=x86_64-linux-gnu','-filetype=obj',w/'native.bc','-o',w/'native.o'],'final-native-codegen')
  for suffix in ('.bc','.o'):packed(out/('native'+suffix+'.gz'),(w/('native'+suffix)).read_bytes())
  command(out,['clang++-18','-O2','-std=c++17','-Wall','-Wextra','-Werror','-static','-I',ROOT/'kernel/tools/lib','-I',ROOT/'kernel/tools/include',HERE / 'control.cpp',w/'native.o',CANONICAL/'libbpf-current-cc0b.a','-lelf','-lz','-lzstd','-o',w/'control'],'control-build')
  packed(out/'control.gz',(w/'control').read_bytes())
  path=ROOT/'experiments/proto/archive/native-abi/percpu-gs-origin/run.py';packed(out/'transport.py.gz',path.read_bytes());spec=importlib.util.spec_from_file_location('transport',path);transport=importlib.util.module_from_spec(spec);spec.loader.exec_module(transport)
  image=ROOT/'.build/kvm-test-kernel-x86_64/arch/x86/boot/bzImage'
  transport.guest(out,w,image,{'control':w/'control'},'/control native > /output/cases.csv 2> /output/control.log\necho $? > /output/control.rc','native')
  assert gzip.decompress((out/'native/control.rc.gz').read_bytes()).strip()==b'0';print('Separate native KVM complete',flush=True)
  (w/'oracle.csv').write_bytes(gzip.decompress((out/'native/cases.csv.gz').read_bytes()))
  files={'control':w/'control','oracle.csv':w/'oracle.csv'};files.update({f'{q}.o':w/f'{q}.o' for q in (0,1,4,16)})
  transport.guest(out,w,image,files,'/control compiled > /output/cases.csv 2> /output/control.log\necho $? > /output/control.rc','compiled')
  assert gzip.decompress((out/'compiled/control.rc.gz').read_bytes()).strip()==b'0';print('Stock-JIT KVM complete',flush=True)
 except Exception:
  packed(out/'failure.log.gz',traceback.format_exc().encode());raise
if __name__=='__main__':main()
