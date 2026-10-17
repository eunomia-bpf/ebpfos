#!/usr/bin/env python3
"""Measure a bounded dispatch loop using the completed native oracle."""
import argparse,gzip,hashlib,importlib.util,json,resource,shlex,shutil,subprocess,tarfile,traceback
from pathlib import Path
HERE=Path(__file__).resolve().parent;ROOT=next(p for p in HERE.parents if (p / 'AGENTS.md').is_file());CANONICAL=Path('/workspaces/canonical/20261006-2d3e88d9f')
def packed(p,data):p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(gzip.compress(data))
def command(out,args,name):
 args=list(map(str,args));r=subprocess.run(args,capture_output=True);packed(out/(name+'.log.gz'),json.dumps(dict(argv=args,rc=r.returncode)).encode()+b'\n'+r.stdout+r.stderr)
 if r.returncode:raise RuntimeError(name+': '+r.stderr.decode(errors='replace')[-2500:])
 return r.stdout
def main():
 resource.setrlimit(resource.RLIMIT_CORE,(0,0));p=argparse.ArgumentParser();p.add_argument('--raw',type=Path,required=True);p.add_argument('--out',type=Path,required=True);a=p.parse_args();out=a.out.resolve();out.mkdir();w=out/'work';w.mkdir();frozen=w/'snapshot';source=frozen / HERE.relative_to(ROOT);source.mkdir(parents=True)
 try:
  for name in ('fused.py','shape.cpp','control.cpp','reader.bpf.c','fixture.h','cut.h','guest.py'):shutil.copyfile(HERE/name,source/name);packed(out/(name+'.gz'),(source/name).read_bytes())
  generic=frozen / 'experiments/proto/archive/loops/integer-parser-verified-steps';generic.mkdir(parents=True);(generic/'shape.cpp').write_bytes(gzip.decompress((a.raw/'generic-cut.cpp.gz').read_bytes()));packed(out/'generic-cut.cpp.gz',(generic/'shape.cpp').read_bytes())
  with tarfile.open(a.raw/'reused-headers.tar.gz') as archive:archive.extractall(frozen,filter='data')
  for name in ('scope.bc','native.o'):(w/name).write_bytes(gzip.decompress((a.raw/(name+'.gz')).read_bytes()))
  (w/'oracle.bin.z').write_bytes(gzip.decompress((a.raw/'native/oracle.bin.z.gz').read_bytes()));assert gzip.decompress((a.raw/'native/control.rc.gz').read_bytes()).strip()==b'0'
  flags=shlex.split(subprocess.check_output(['llvm-config-18','--cxxflags','--ldflags','--system-libs','--libs','core','irreader','bitwriter','transformutils','analysis'],text=True));command(out,['clang++-18','-O2',*flags,'-std=c++17',source/'shape.cpp','-o',w/'shape'],'shape-build')
  command(out,['clang-18','-target','bpf','-fshort-wchar','-O2','-g','-emit-llvm','-c',source/'reader.bpf.c','-o',w/'reader.bc'],'reader-build');command(out,['llvm-link-18',w/'scope.bc',w/'reader.bc','-o',w/'combined.bc'],'reader-link')
  for q in (17,65):
   command(out,[w/'shape',w/'combined.bc','bpf',q,w/f'{q}-full.bc'],f'shape-{q}');command(out,['opt-18','-passes=globaldce',w/f'{q}-full.bc','-o',w/f'{q}.bc'],f'prune-{q}');command(out,['llc-18','-mtriple=bpf','-mcpu=v3','-stack-size-section','-filetype=obj',w/f'{q}.bc','-o',w/f'{q}.o'],f'codegen-{q}')
   for suffix in ('.bc','.o'):packed(out/(str(q)+suffix+'.gz'),(w/(str(q)+suffix)).read_bytes())
   packed(out/f'{q}.ll.gz',command(out,['llvm-dis-18',w/f'{q}.bc','-o','-'],f'ir-{q}'))
  command(out,['clang++-18','-O2','-std=c++17','-Wall','-Wextra','-Werror','-static','-I',ROOT/'kernel/tools/lib','-I',ROOT/'kernel/tools/include',source/'control.cpp',w/'native.o',CANONICAL/'libbpf-current-cc0b.a','-lelf','-lz','-lzstd','-o',w/'control'],'control-build');packed(out/'control.gz',(w/'control').read_bytes())
  context=json.loads(gzip.decompress((a.raw/'context.json.gz').read_bytes()));image=Path(context['image']);assert hashlib.sha256(image.read_bytes()).hexdigest()==context['image_sha256'];packed(out/'context.json.gz',json.dumps(dict(original_raw=str(a.raw),image=str(image),image_sha256=context['image_sha256'],scope='bounded local dispatch budgets16/64;source algorithm and cases unchanged;completed separate native oracle reused;no whole-image batch',reused_native_object_sha256=hashlib.sha256((w/'native.o').read_bytes()).hexdigest())).encode())
  spec=importlib.util.spec_from_file_location('guest',HERE / 'guest.py');guest=importlib.util.module_from_spec(spec);spec.loader.exec_module(guest);files={'control':w/'control','oracle.bin.z':w/'oracle.bin.z',**{f'{q}.o':w/f'{q}.o' for q in (17,65)}}
  guest.guest(out,w,image,files,'/control compiled fused > /output/cases.csv 2> /output/control.log\necho $? > /output/control.rc','compiled');assert gzip.decompress((out/'compiled/control.rc.gz').read_bytes()).strip()==b'0';print('Bounded-loop KVM complete',flush=True)
 except BaseException:packed(out/'failure.log.gz',traceback.format_exc().encode());raise
 finally:shutil.rmtree(w)
if __name__=='__main__':main()
