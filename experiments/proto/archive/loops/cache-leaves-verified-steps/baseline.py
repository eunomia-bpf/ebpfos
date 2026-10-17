#!/usr/bin/env python3
"""Repair only the uncut fixture guard; retain the successful execution pair."""
import argparse,gzip,hashlib,importlib.util,json,shlex,shutil,struct,subprocess,traceback
from pathlib import Path
HERE=Path(__file__).resolve().parent;ROOT=next(p for p in HERE.parents if (p / 'AGENTS.md').is_file())
CANONICAL=Path('/workspaces/canonical/20261006-2d3e88d9f')
def packed(p,data):p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(gzip.compress(data))
def command(out,args,name):
 args=list(map(str,args));r=subprocess.run(args,capture_output=True);packed(out/(name+'.log.gz'),json.dumps(dict(argv=args,rc=r.returncode)).encode()+b'\n'+r.stdout+r.stderr)
 if r.returncode:raise RuntimeError(name+': '+r.stderr.decode(errors='replace')[-2500:])
 return r.stdout
def executable(data):
 off=struct.unpack_from('<Q',data,40)[0];size,n=struct.unpack_from('<HH',data,58);sections=[struct.unpack_from('<IIQQQQIIQQ',data,off+i*size) for i in range(n)];return [data[r[4]:r[4]+r[5]] for r in sections if r[2]&4]
def main():
 p=argparse.ArgumentParser();p.add_argument('--raw',type=Path,required=True);p.add_argument('--out',type=Path,required=True);a=p.parse_args();out=a.out.resolve();out.mkdir();w=out/'work';w.mkdir();frozen=w/'sources';source=frozen / HERE.relative_to(ROOT);source.mkdir(parents=True)
 for name in ('baseline.py','shape.cpp','load.cpp','fixture.h','reader.bpf.c'):shutil.copyfile(HERE/name,source/name);packed(out/(name+'.gz'),(source/name).read_bytes())
 generic=frozen / 'experiments/proto/archive/loops/integer-parser-verified-steps';generic.mkdir(parents=True);shutil.copyfile(HERE / '../integer-parser-verified-steps/shape.cpp',generic/'shape.cpp');packed(out/'generic-cut.cpp.gz',(generic/'shape.cpp').read_bytes())
 try:
  flags=shlex.split(subprocess.check_output(['llvm-config-18','--cxxflags','--ldflags','--system-libs','--libs','core','irreader','bitwriter','transformutils','analysis'],text=True));command(out,['clang++-18','-O2',*flags,'-std=c++17',source/'shape.cpp','-o',w/'shape'],'shape-build');(w/'scope.bc').write_bytes(gzip.decompress((a.raw/'scope.bc.gz').read_bytes()));command(out,['clang-18','-target','bpf','-fshort-wchar','-O2','-g','-emit-llvm','-c',source/'reader.bpf.c','-o',w/'reader.bc'],'reader-build');command(out,['llvm-link-18',w/'scope.bc',w/'reader.bc','-o',w/'combined.bc'],'reader-link')
  comparisons={}
  for q in (0,1,16):
   command(out,[w/'shape',w/'combined.bc','bpf',q,w/f'{q}-full.bc'],f'shape-{q}');command(out,['opt-18','-passes=globaldce',w/f'{q}-full.bc','-o',w/f'{q}.bc'],f'prune-{q}');command(out,['llc-18','-mtriple=bpf','-mcpu=v3','-stack-size-section','-filetype=obj',w/f'{q}.bc','-o',w/f'{q}.o'],f'codegen-{q}');packed(out/f'{q}.o.gz',(w/f'{q}.o').read_bytes());packed(out/f'{q}.ll.gz',command(out,['llvm-dis-18',w/f'{q}.bc','-o','-'],f'ir-{q}'));comparisons[str(q)]=executable((w/f'{q}.o').read_bytes())==executable(gzip.decompress((a.raw/f'{q}.o.gz').read_bytes()));assert comparisons[str(q)]==(q!=0)
  command(out,[w/'shape',w/'scope.bc','native',0,w/'native-full.bc'],'native-shape');command(out,['opt-18','-passes=globaldce',w/'native-full.bc','-o',w/'native.bc'],'native-prune');command(out,['llc-18','-mtriple=x86_64-linux-gnu','-filetype=obj',w/'native.bc','-o',w/'native.o'],'native-codegen');comparisons['native']=executable((w/'native.o').read_bytes())==executable(gzip.decompress((a.raw/'native.o.gz').read_bytes()));assert comparisons['native'];packed(out/'native.o.gz',(w/'native.o').read_bytes());packed(out/'executable-comparison.json.gz',json.dumps(dict(prior=str(a.raw),equal=comparisons,scope='Only uncut NULL guard changes; independently regenerated source objects, no functional rerun')).encode())
  command(out,['clang++-18','-O2','-std=c++17','-Wall','-Wextra','-Werror','-static','-I',ROOT/'kernel/tools/lib','-I',ROOT/'kernel/tools/include',source/'load.cpp',CANONICAL/'libbpf-current-cc0b.a','-lelf','-lz','-lzstd','-o',w/'load'],'loader-build');packed(out/'load.gz',(w/'load').read_bytes())
  path=ROOT/'experiments/proto/archive/native-abi/percpu-gs-origin/run.py';packed(out/'transport.py.gz',path.read_bytes());spec=importlib.util.spec_from_file_location('transport',path);transport=importlib.util.module_from_spec(spec);spec.loader.exec_module(transport);image=ROOT/'.build/kvm-test-kernel-x86_64/arch/x86/boot/bzImage';assert hashlib.sha256(image.read_bytes()).hexdigest()==json.loads(gzip.decompress((a.raw/'context.json.gz').read_bytes()))['image_sha256'];transport.guest(out,w,image,{'load':w/'load','0.o':w/'0.o'},'/load > /output/control.out 2> /output/control.log\necho $? > /output/control.rc','baseline');assert gzip.decompress((out/'baseline/control.rc.gz').read_bytes()).strip()==b'0';print('Guarded uncut admission diagnostic complete',flush=True)
 except BaseException:packed(out/'failure.log.gz',traceback.format_exc().encode());raise
 finally:shutil.rmtree(w)
if __name__=='__main__':main()
