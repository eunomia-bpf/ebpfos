#!/usr/bin/env python3
"""Run native source recipe readback in a KVM guest, outside priced windows."""
import argparse,gzip,importlib.util,json,subprocess,sys,tarfile
from pathlib import Path
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[2]
def recipe(raw,protocol,label="recipe"):
 code=raw/protocol;w=code/'work';out=raw/label;out.mkdir();context=json.loads(gzip.decompress((code/'context.json.gz').read_bytes()));image=Path(context['image']);(out/'recipe.cpp.gz').write_bytes(gzip.compress((HERE/'recipe.cpp').read_bytes()));(out/'recipe.py.gz').write_bytes(gzip.compress(Path(__file__).read_bytes()))
 result=subprocess.run(['clang++-18','-O2','-Wall','-Wextra','-Werror','-static',str(HERE/'recipe.cpp'),str(w/'native-source.o'),'-o',str(w/'recipe-control')],cwd=ROOT,capture_output=True);(out/'build.log.gz').write_bytes(gzip.compress(result.stdout+result.stderr));result.check_returncode()
 path=ROOT/'archive/experiments/proto/archive/native-abi/percpu-gs-origin/run.py';spec=importlib.util.spec_from_file_location('tables_recipe_transport',path);transport=importlib.util.module_from_spec(spec);spec.loader.exec_module(transport);transport.guest(out,w,image,{'control':w/'recipe-control'},'/control > /output/stdout 2> /output/stderr\necho $? > /output/control.rc',label+'-readback',timeout=120)
 if gzip.decompress((out/(label+'-readback/control.rc.gz')).read_bytes()).strip()!=b'0':raise ValueError('native recipe readback failed')
 with tarfile.open(code/'work.tar.gz','w:gz')as archive:
  for p in w.iterdir():
   if not p.name.endswith('-guest'):archive.add(p,arcname='work/'+p.name)
if __name__=='__main__':p=argparse.ArgumentParser();p.add_argument('raw',type=Path);p.add_argument('protocol');p.add_argument('--label',default='recipe');a=p.parse_args();recipe(a.raw.resolve(),a.protocol,a.label)
