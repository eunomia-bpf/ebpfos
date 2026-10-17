#!/usr/bin/env python3
"""Rerun only the exact compiled artifacts after a serial-export timeout."""
import argparse,gzip,hashlib,importlib.util,json,shutil,traceback
from pathlib import Path
HERE=Path(__file__).resolve().parent;ROOT=next(p for p in HERE.parents if (p / 'AGENTS.md').is_file())
def packed(p,data):p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(gzip.compress(data))
def main():
 p=argparse.ArgumentParser();p.add_argument('--raw',type=Path,required=True);p.add_argument('--out',type=Path,required=True);a=p.parse_args();out=a.out.resolve();out.mkdir();w=out/'work';w.mkdir()
 try:
  assert gzip.decompress((a.raw/'native/control.rc.gz').read_bytes()).strip()==b'0'
  files={}
  for name,source in [('control','control.gz'),('oracle.bin.z','native/oracle.bin.z.gz'),*[(f'{q}.o',f'{q}.o.gz') for q in (0,1,16)]]:
   target=w/name;target.write_bytes(gzip.decompress((a.raw/source).read_bytes()));files[name]=target
  for name in ('retry.py','guest.py','run.py'):packed(out/(name+'.gz'),(HERE/name).read_bytes())
  context=json.loads(gzip.decompress((a.raw/'context.json.gz').read_bytes()));image=Path(context['image']);assert hashlib.sha256(image.read_bytes()).hexdigest()==context['image_sha256']
  packed(out/'context.json.gz',json.dumps(dict(original_raw=str(a.raw),image=str(image),image_sha256=context['image_sha256'],scope='exact existing controller/objects and native oracle;serial-export timeout600 seconds;no rebuild or native rerun',artifacts={name:hashlib.sha256(path.read_bytes()).hexdigest() for name,path in files.items()})).encode())
  spec=importlib.util.spec_from_file_location('guest',HERE / 'guest.py');guest=importlib.util.module_from_spec(spec);spec.loader.exec_module(guest)
  guest.guest(out,w,image,files,'/control compiled > /output/cases.csv 2> /output/control.log\necho $? > /output/control.rc','compiled');assert gzip.decompress((out/'compiled/control.rc.gz').read_bytes()).strip()==b'0';print('Compiled KVM complete, exact saved objects',flush=True)
 except BaseException:packed(out/'failure.log.gz',traceback.format_exc().encode());raise
 finally:shutil.rmtree(w)
if __name__=='__main__':main()
