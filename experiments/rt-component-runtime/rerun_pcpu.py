#!/usr/bin/env python3
"""Repeat the paired KVM measurement with the already built small component object."""
import argparse,csv,gzip,hashlib,importlib.util,io,json,shutil,tarfile
from pathlib import Path
from run_minmax import ROOT,HERE,packed,retained_blob,command
from run_pcpu import guest_launch
def main():
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('--from-run',type=Path,required=True);p.add_argument('--out',type=Path,required=True)
 p.add_argument('--arrivals',action='store_true')
 p.add_argument('--image',type=Path,default=ROOT/'.build/u-cpu-image-172/fixture-free-image/arch/x86/boot/bzImage');a=p.parse_args()
 out=a.out.resolve();out.mkdir();work=out/'work';work.mkdir()
 for path in (Path(__file__),HERE/'run_pcpu.py',HERE/'run_minmax.py',HERE/'layout_control.cpp',HERE/'layout_fixture.h',HERE/'pcpu_types.h'):packed(out/(path.name+'.gz'),path.read_bytes())
 for name in ('layout.o','contract-v1-min.bin','contract-v2-min.bin','workload'):
  (work/name).write_bytes(gzip.decompress(retained_blob(a.from_run,name+'.gz')))
 native=[]
 with tarfile.open(a.from_run/'work.tar.gz','r|gz') as archive:
  for member in archive:
   name=Path(member.name).name
   if member.isfile() and (name.endswith('-native.o') or name=='oracle.o'):
    target=work/name;target.write_bytes(archive.extractfile(member).read());native.append(target)
 if not native:raise FileNotFoundError('native oracle objects missing')
 library=ROOT/'.build/u-cpu-image-172/source/tools/lib/bpf/libbpf.a'
 command(out,['clang++-18','-O2','-Wall','-Wextra','-Werror','-static','-pthread','-I',ROOT/'kernel/tools/lib','-I',ROOT/'kernel/tools/include',
  '-DRT_LAYOUT_PCPU','-DRT_LAYOUT_TYPES_HEADER="pcpu_types.h"',*(['-DRT_LAYOUT_ARRIVALS'] if a.arrivals else []),'-I',HERE,HERE/'layout_control.cpp',
  ROOT/'tools/componentizer/component_link/loaded_exports.cpp',*native,library,'-lelf','-lz','-lzstd','-o',work/'control'],'build-control')
 packed(out/'context.json.gz',json.dumps(dict(prepared_run=str(a.from_run),image=str(a.image),arrivals=a.arrivals,
  image_sha256=hashlib.sha256(a.image.read_bytes()).hexdigest(),object_sha256=hashlib.sha256((work/'layout.o').read_bytes()).hexdigest(),
  scope='Same admitted object and native source objects; current observation/timing bootstrap; acknowledged BusyBox workload and exact ftrace symbol selection.'),indent=2).encode())
 path=ROOT/'experiments/proto/archive/native-abi/percpu-gs-origin/run.py';packed(out/'transport.py.gz',path.read_bytes())
 spec=importlib.util.spec_from_file_location('transport',path);transport=importlib.util.module_from_spec(spec);spec.loader.exec_module(transport)
 for mode in ('native','compiled'):
  files={name:work/name for name in ('control','contract-v1-min.bin','contract-v2-min.bin','workload')}
  if mode=='compiled':files['layout.o']=work/'layout.o'
  packed(out/(mode+'-launch.sh.gz'),guest_launch(mode).encode())
  transport.guest(out,work,a.image,files,guest_launch(mode),mode)
  for name in ('control','workload'):
   if gzip.decompress((out/mode/(name+'.rc.gz')).read_bytes()).strip()!=b'0':raise RuntimeError(mode+' '+name+' failed')
  target=gzip.decompress((out/mode/'trace-target.gz').read_bytes()).decode().strip()
  trace=gzip.decompress((out/mode/'workload.trace.gz').read_bytes()).decode()
  count=sum((' '+target+' <-') in line for line in trace.splitlines())
  # An empty or unfiltered trace caught a real measurement error in run 02.
  if target=='missing' or count==0:raise RuntimeError(mode+' scoped allocator trace absent')
  packed(out/(mode+'-trace-count.json.gz'),json.dumps(dict(target=target,calls=count,bytes=len(trace))).encode())
  print(mode+' KVM complete; '+target+' calls='+str(count),flush=True)
 for name in ('cases.csv','storage.csv','transactions.csv','verdict.csv')+(('arrivals.csv','arrival-verdict.csv') if a.arrivals else ()):
  if gzip.decompress((out/'native'/(name+'.gz')).read_bytes())!=gzip.decompress((out/'compiled'/(name+'.gz')).read_bytes()):raise RuntimeError('differential mismatch: '+name)
 verdict=next(csv.DictReader(io.StringIO(gzip.decompress((out/'compiled/verdict.csv.gz').read_bytes()).decode())))
 if verdict['failures']!='0':raise RuntimeError('failed verdict')
 packed(out/'summary.json.gz',json.dumps(dict(**verdict,differences=0)).encode());print(verdict,flush=True)
 with tarfile.open(out/'work.tar.gz','w:gz',compresslevel=6) as archive:archive.add(work,arcname='work')
 shutil.rmtree(work)
if __name__=='__main__':main()
