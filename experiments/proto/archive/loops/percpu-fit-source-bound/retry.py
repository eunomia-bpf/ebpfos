#!/usr/bin/env python3
"""Collect named verification of the seven exact previously executed objects."""
import argparse,gzip,importlib.util,json,shutil,subprocess
from pathlib import Path
HERE=Path(__file__).resolve().parent;ROOT=next(p for p in HERE.parents if (p / 'AGENTS.md').is_file())
def packed(path,data):path.parent.mkdir(parents=True,exist_ok=True);path.write_bytes(gzip.compress(data))
def main():
 p=argparse.ArgumentParser();p.add_argument('--raw',type=Path,required=True);p.add_argument('--out',type=Path,required=True);a=p.parse_args()
 out=a.out.resolve();out.mkdir();w=out/'work';w.mkdir()
 try:
  for name in ('retry.py','retry.cpp'):packed(out/(name+'.gz'),(HERE/name).read_bytes())
  source=w/'retry.cpp';source.write_bytes((HERE / 'retry.cpp').read_bytes())
  args=['clang++-18','-O2','-Wall','-Wextra','-Werror','-static','-I',str(ROOT/'kernel/tools/lib'),'-I',str(ROOT/'kernel/tools/include'),str(source),'/workspaces/canonical/20261006-2d3e88d9f/libbpf-current-cc0b.a','-lelf','-lz','-lzstd','-o',str(w/'retry')]
  build=subprocess.run(args,capture_output=True);packed(out/'control-build.log.gz',json.dumps(dict(argv=args,rc=build.returncode)).encode()+b'\n'+build.stdout+build.stderr);build.check_returncode()
  files={'control':w/'retry'}
  for q in (512,2512,1512,1032,1008,1,16):
   data=(a.raw/(str(q)+'.o.gz')).read_bytes();packed(out/(str(q)+'.o.gz'),gzip.decompress(data));(w/(str(q)+'.o')).write_bytes(gzip.decompress(data));files[str(q)+'.o']=w/(str(q)+'.o')
  packed(out/'context.json.gz',json.dumps(dict(original_run=str(a.raw),scope='same exact seven admitted objects; named global loads only; no BPF execution',log_level=6,log_capacity=128<<20)).encode())
  path=ROOT/'experiments/proto/archive/native-abi/percpu-gs-origin/run.py';packed(out/'transport.py.gz',path.read_bytes());spec=importlib.util.spec_from_file_location('transport',path);transport=importlib.util.module_from_spec(spec);spec.loader.exec_module(transport)
  image=ROOT/'.build/kvm-test-kernel-x86_64/arch/x86/boot/bzImage'
  transport.guest(out,w,image,files,'/control > /output/control.log 2>&1\necho $? > /output/control.rc','compiled')
  assert gzip.decompress((out/'compiled/control.rc.gz').read_bytes()).strip()==b'0'
  print('Exact-object named global KVM loads complete')
 finally:shutil.rmtree(w)
if __name__=='__main__':main()
