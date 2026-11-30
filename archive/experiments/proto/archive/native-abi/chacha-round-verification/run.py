#!/usr/bin/env python3
"""ChaCha arithmetic verification boundaries and deferred state writes."""
import argparse,resource,hashlib,gzip,importlib.util,json,shlex,subprocess,traceback,shutil
from pathlib import Path
HERE=Path(__file__).resolve().parent;ROOT=next(p for p in HERE.parents if (p / 'tools/jobs/__init__.py').is_file())
CANONICAL=Path('/workspaces/canonical/20261006-2d3e88d9f')
def packed(p,data):p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(gzip.compress(data))
def command(out,args,name):
 args=list(map(str,args));p=subprocess.run(args,capture_output=True);packed(out/(name+'.log.gz'),json.dumps(dict(argv=args,rc=p.returncode)).encode()+b'\n'+p.stdout+p.stderr)
 if p.returncode:raise RuntimeError(name+': '+p.stderr.decode(errors='replace')[-2500:])
 return p.stdout
def main():
 resource.setrlimit(resource.RLIMIT_CORE,(0,0))
 p=argparse.ArgumentParser();p.add_argument('--out',type=Path,required=True);p.add_argument('--source',type=Path,default=ROOT/'results/proto-chacha-rounds-20261013/source.bc.gz');a=p.parse_args();out=a.out.resolve();out.mkdir(exist_ok=True);w=out/'work';w.mkdir(exist_ok=True)
 frozen=w/'sources';source=frozen / HERE.relative_to(ROOT);source.mkdir(parents=True)
 for name in ('run.py','shape.cpp','control.cpp','reader.bpf.c','fixture.h'):shutil.copyfile(HERE/name,source/name);packed(out/(name+'.gz'),(source/name).read_bytes())
 generic=frozen / 'archive/experiments/proto/archive/loops/integer-parser-verified-steps';generic.mkdir(parents=True);shutil.copyfile(HERE / '../../loops/integer-parser-verified-steps/shape.cpp',generic/'shape.cpp');packed(out/'generic-cut.cpp.gz',(generic/'shape.cpp').read_bytes())
 try:
  (w/'source.bc').write_bytes(gzip.decompress(a.source.read_bytes()))
  packed(out/'source-extraction.log.gz',json.dumps(dict(source=str(a.source),scope='selected preflight leaf; no whole-image batch')).encode())
  packed(out/'source.bc.gz',(w/'source.bc').read_bytes());packed(out/'source.ll.gz',command(out,['llvm-dis-18',w/'source.bc','-o','-'],'source-ir'))
  command(out,['clang++-18','--version'],'compiler');command(out,['qemu-system-x86_64','--version'],'qemu')
  flags=shlex.split(subprocess.check_output(['llvm-config-18','--cxxflags','--ldflags','--system-libs','--libs','core','irreader','bitwriter','transformutils','analysis'],text=True))
  command(out,['clang++-18','-O2',*flags,'-std=c++17',source/'shape.cpp','-o',w/'shape'],'shape-build')
  command(out,['clang-18','-target','bpf','-fshort-wchar','-O2','-g','-emit-llvm','-c',source/'reader.bpf.c','-o',w/'reader.bc'],'reader-build')
  command(out,['llvm-link-18',w/'source.bc',w/'reader.bc','-o',w/'combined.bc'],'reader-link')
  forms=[('uncut',0,0),('outlined',0,1),('step',1,0),('group',16,0),('outlined-group',16,1)]
  for name,q,outlined in forms:
   command(out,[w/'shape',w/'combined.bc','bpf',q,outlined,w/f'{name}.bc'],f'shape-{name}')
   command(out,['llc-18','-mtriple=bpf','-mcpu=v3','-stack-size-section','-filetype=obj',w/f'{name}.bc','-o',w/f'{name}.o'],f'codegen-{name}')
   for suffix in ('.bc','.o'):packed(out/(name+suffix+'.gz'),(w/(name+suffix)).read_bytes())
   packed(out/f'{name}.ll.gz',command(out,['llvm-dis-18',w/f'{name}.bc','-o','-'],f'ir-{name}'));command(out,['llvm-readobj-18','--stack-sizes',w/f'{name}.o'],f'stack-{name}');command(out,['llvm-readelf-18','-s',w/f'{name}.o'],f'symbols-{name}')
  command(out,[w/'shape',w/'source.bc','native',0,0,w/'native.bc'],'native-shape');command(out,['llc-18','-mtriple=x86_64-linux-gnu','-filetype=obj',w/'native.bc','-o',w/'native.o'],'native-codegen')
  packed(out/'native.bc.gz',(w/'native.bc').read_bytes());packed(out/'native.o.gz',(w/'native.o').read_bytes())
  command(out,[w/'shape',w/'source.bc','traced',0,0,w/'traced.bc'],'traced-shape');command(out,['llc-18','-mtriple=x86_64-linux-gnu','-filetype=obj',w/'traced.bc','-o',w/'traced.o'],'traced-codegen')
  packed(out/'traced.bc.gz',(w/'traced.bc').read_bytes());packed(out/'traced.o.gz',(w/'traced.o').read_bytes())
  command(out,[w/'shape',w/'source.bc','native-outlined',0,1,w/'native-outlined.bc'],'native-outlined-shape');command(out,['llc-18','-mtriple=x86_64-linux-gnu','-filetype=obj',w/'native-outlined.bc','-o',w/'native-outlined.o'],'native-outlined-codegen')
  packed(out/'native-outlined.bc.gz',(w/'native-outlined.bc').read_bytes());packed(out/'native-outlined.o.gz',(w/'native-outlined.o').read_bytes())
  command(out,['llvm-objdump-18','-dr',w/'native.o'],'native-disassembly')
  command(out,['clang++-18','-O2','-std=c++17','-Wall','-Wextra','-Werror','-static','-I',ROOT/'kernel/tools/lib','-I',ROOT/'kernel/tools/include',source/'control.cpp',w/'native.o',w/'traced.o',w/'native-outlined.o',CANONICAL/'libbpf-current-cc0b.a','-lelf','-lz','-lzstd','-o',w/'control'],'control-build')
  packed(out/'control.gz',(w/'control').read_bytes())
  path=ROOT/'archive/experiments/proto/archive/native-abi/percpu-gs-origin/run.py';packed(out/'transport.py.gz',path.read_bytes());spec=importlib.util.spec_from_file_location('transport',path);transport=importlib.util.module_from_spec(spec);spec.loader.exec_module(transport)
  image=ROOT/'.build/kvm-test-kernel-x86_64/arch/x86/boot/bzImage'
  packed(out/'context.json.gz',json.dumps(dict(image=str(image),image_sha256=hashlib.sha256(image.read_bytes()).hexdigest(),source=str(a.source),function='chacha_permute',native_plan='docs/native-set.md',native_set_wk_measurement='completed wk-20261012T212637Z; processing-limit blocker on 845 overlapping BusyBox paths',scope='One original scalar loop; constant rotate outlining versus unchanged cut; deferred source writes; no new operation or full batch')).encode())
  transport.guest(out,w,image,{'control':w/'control'},'/control native > /output/cases.csv 2> /output/control.log\necho $? > /output/control.rc','native')
  assert gzip.decompress((out/'native/control.rc.gz').read_bytes()).strip()==b'0';print('Separate native KVM complete',flush=True)
  (w/'oracle.txt').write_bytes(gzip.decompress((out/'native/oracle.txt.gz').read_bytes()))
  files={'control':w/'control','oracle.txt':w/'oracle.txt'};files.update({f'{name}.o':w/f'{name}.o' for name,q,outlined in forms})
  transport.guest(out,w,image,files,'/control compiled > /output/cases.csv 2> /output/control.log\necho $? > /output/control.rc','compiled')
  assert gzip.decompress((out/'compiled/control.rc.gz').read_bytes()).strip()==b'0';print('Stock-JIT KVM complete',flush=True)
 except Exception:packed(out/'failure.log.gz',traceback.format_exc().encode());raise
 finally:shutil.rmtree(w)
if __name__=='__main__':main()
