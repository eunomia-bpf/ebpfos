#!/usr/bin/env python3
"""Recheck the identical shared ELF in RT's non-sleepable native context."""
from pathlib import Path
import argparse,gzip,hashlib,importlib.util,json,subprocess,traceback
HERE=Path(__file__).resolve().parent;ROOT=next(p for p in HERE.parents if (p / 'tools/jobs/__init__.py').is_file())
RT=ROOT/'.build/rt-scheduler-switch-20261015-05'
def pack(path,data):path.parent.mkdir(parents=True,exist_ok=True);path.write_bytes(gzip.compress(data))
def main():
 p=argparse.ArgumentParser();p.add_argument('--out',type=Path,required=True);p.add_argument('--object',type=Path,default=RT/'final/component.o');a=p.parse_args();out=a.out.resolve();w=out/'work';r=out/('native-context-%02d'%(len(list(out.glob('native-context-*')))+1));r.mkdir()
 try:
  # RT owns this C++ loader. Freeze it, borrow its actual static archive and
  # change no program/ABI/source/contract to satisfy the new context.
  source=ROOT/'experiments/rt-live/native_load.cpp';snapshot=w/'rt-native-load.cpp';snapshot.write_bytes(source.read_bytes());pack(r/'rt-native-load.cpp.gz',snapshot.read_bytes());pack(r/'context.py.gz',Path(__file__).read_bytes())
  original=json.loads(gzip.decompress((ROOT/'results/rt-scheduler-switch-20261015-05/native-loader-build-1.log.gz').read_bytes()).split(b'\n',1)[0])['argv']
  command=[str(RT/'kernel-source/tools/lib/bpf/libbpf.a') if arg==str(RT/'libbpf/libbpf.a') else str(snapshot) if arg==str(source) else str(w/'native-context-loader') if arg==str(RT/'native-loader') else arg for arg in original]
  command[1:1]=['-iquote',str(source.parent)]
  q=subprocess.run(command,capture_output=True);pack(r/'build.log.gz',json.dumps(dict(argv=command,rc=q.returncode)).encode()+b'\n'+q.stdout+q.stderr);q.check_returncode()
  helper=ROOT/'experiments/rt-live/component_run.py';spec=importlib.util.spec_from_file_location('transport',helper);t=importlib.util.module_from_spec(spec);spec.loader.exec_module(t)
  body=helper.read_text().replace('for attempt in 1 2 3 4 5 6 7 8 9 10; do','for attempt in $(/bin/busybox seq 1 60); do');exec(compile(body,str(helper),'exec'),t.__dict__);pack(r/'transport.py.gz',body.encode())
  files={'native-loader':w/'native-context-loader','component.o':a.object.resolve(),'fields.tsv':RT/'final/fields.tsv','cells.json':RT/'cells.json'}
  image=RT/'native-build/image/arch/x86/boot/bzImage'
  pack(r/'borrowed.json.gz',json.dumps({name:dict(path=str(path),sha256=hashlib.sha256(path.read_bytes()).hexdigest()) for name,path in files.items()}).encode())
  t.guest(w/r.name,r,image,files,'/native-loader /component.o /output/component /fields.tsv /cells.json > /output/loader.log 2>&1\necho $? > /output/loader.rc\n','context')
  print(gzip.decompress((r/'context/component.json.gz').read_bytes()).decode(),flush=True)
 except BaseException:pack(r/'failure.log.gz',traceback.format_exc().encode());raise
if __name__=='__main__':main()
