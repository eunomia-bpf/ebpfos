#!/usr/bin/env python3
"""Replay the exact BPF objects and separately compile expanded native IR."""
import argparse,gzip,hashlib,importlib.util,json,resource,shlex,shutil,subprocess,traceback
from pathlib import Path
HERE=Path(__file__).resolve().parent;ROOT=next(p for p in HERE.parents if (p / 'AGENTS.md').is_file())
def packed(p,data):p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(gzip.compress(data))
def command(out,args,name):
 args=list(map(str,args));r=subprocess.run(args,capture_output=True);packed(out/(name+'.log.gz'),json.dumps(dict(argv=args,rc=r.returncode)).encode()+b'\n'+r.stdout+r.stderr)
 if r.returncode:raise RuntimeError(name+': '+r.stderr.decode(errors='replace')[-2500:])
 return r.stdout
def main():
 resource.setrlimit(resource.RLIMIT_CORE,(0,0));p=argparse.ArgumentParser();p.add_argument('--raw',type=Path,required=True);p.add_argument('--out',type=Path,required=True);p.add_argument('--shape-snapshot',type=Path);a=p.parse_args();raw=a.raw.resolve();out=a.out.resolve();out.mkdir();w=out/'work';w.mkdir();frozen=w/'sources';source=frozen / HERE.relative_to(ROOT);source.mkdir(parents=True)
 try:
  for name in ('diagnose.py','shape.cpp','control.cpp','fixture.h'):shutil.copyfile(HERE/name,source/name);packed(out/(name+'.gz'),(source/name).read_bytes())
  if a.shape_snapshot:
   (source/'shape.cpp').write_bytes(gzip.decompress((a.shape_snapshot/'shape.cpp.gz').read_bytes()));packed(out/'shape.cpp.gz',(source/'shape.cpp').read_bytes())
  generic=frozen / 'experiments/proto/archive/loops/integer-parser-verified-steps';generic.mkdir(parents=True);(generic/'shape.cpp').write_bytes(gzip.decompress((raw/'generic-cut.cpp.gz').read_bytes()));packed(out/'generic-cut.cpp.gz',(generic/'shape.cpp').read_bytes())
  flags=shlex.split(subprocess.check_output(['llvm-config-18','--cxxflags','--ldflags','--system-libs','--libs','core','irreader','bitwriter','transformutils','analysis'],text=True));command(out,['clang++-18','-O2',*flags,'-std=c++17',source/'shape.cpp','-o',w/'shape'],'shape-build')
  for name in ('native.o','source.bc'):(w/name).write_bytes(gzip.decompress((raw/(name+'.gz')).read_bytes()))
  command(out,[w/'shape',w/'source.bc','native',2,w/'expanded.bc'],'expanded-native-shape');command(out,['llc-18','-mtriple=x86_64-linux-gnu','-filetype=obj',w/'expanded.bc','-o',w/'expanded.o'],'expanded-native-codegen')
  for name in ('expanded.bc','expanded.o'):packed(out/(name+'.gz'),(w/name).read_bytes())
  packed(out/'expanded.ll.gz',command(out,['llvm-dis-18',w/'expanded.bc','-o','-'],'expanded-ir'))
  for object_name,output in [('native.o','control'),('expanded.o','control-expanded')]:
   command(out,['clang++-18','-O2','-std=c++17','-Wall','-Wextra','-Werror','-static','-I',ROOT/'kernel/tools/lib','-I',ROOT/'kernel/tools/include',source/'control.cpp',w/object_name,'/workspaces/canonical/20261006-2d3e88d9f/libbpf-current-cc0b.a','-lelf','-lz','-lzstd','-o',w/output],'build-'+output);packed(out/(output+'.gz'),(w/output).read_bytes())
  path=ROOT/'experiments/proto/archive/native-abi/percpu-gs-origin/run.py';packed(out/'transport.py.gz',path.read_bytes());spec=importlib.util.spec_from_file_location('transport',path);transport=importlib.util.module_from_spec(spec);spec.loader.exec_module(transport)
  context=json.loads(gzip.decompress((raw/'context.json.gz').read_bytes()));image=Path(context['image']);assert hashlib.sha256(image.read_bytes()).hexdigest()==context['image_sha256'];packed(out/'context.json.gz',json.dumps(dict(prior=str(raw),image=str(image),image_sha256=context['image_sha256'],scope='Exact old BPF objects, native oracle reused; independent native original versus fully unrolled observed clone; extra histories only')).encode())
  transport.guest(out,w,image,{'control':w/'control-expanded'},'/control native > /output/cases.csv 2> /output/control.log\necho $? > /output/control.rc','native-expanded');print('Expanded native diagnostic KVM complete',flush=True)
  (w/'oracle.txt').write_bytes(gzip.decompress((raw/'native/oracle.txt.gz').read_bytes()));files={'control':w/'control','oracle.txt':w/'oracle.txt'}
  for q in (0,1,2,3):
   (w/f'{q}.o').write_bytes(gzip.decompress((raw/f'{q}.o.gz').read_bytes()));files[f'{q}.o']=w/f'{q}.o'
  transport.guest(out,w,image,files,'/control compiled > /output/cases.csv 2> /output/control.log\necho $? > /output/control.rc','compiled');print('Exact BPF replay KVM complete',flush=True)
 except BaseException:packed(out/'failure.log.gz',traceback.format_exc().encode());raise
 finally:shutil.rmtree(w)
if __name__=='__main__':main()
