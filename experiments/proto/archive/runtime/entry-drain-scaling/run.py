#!/usr/bin/env python3
"""Compile a small cold runtime protocol and measure it in separate KVM guests."""
import argparse,gzip,hashlib,importlib.util,json,shlex,shutil,subprocess,traceback
from pathlib import Path
HERE=Path(__file__).resolve().parent
ROOT=next(p for p in HERE.parents if (p / 'AGENTS.md').is_file())
IMAGE=ROOT/'.build/u-cpu-image-172/fixture-free-image/arch/x86/boot/bzImage'
LIBRARY=ROOT/'.build/u-cpu-image-172/source/tools/lib/bpf/libbpf.a'
def packed(path,data):
 path.parent.mkdir(parents=True,exist_ok=True);path.write_bytes(gzip.compress(data))
def command(out,args,name):
 args=list(map(str,args));p=subprocess.run(args,capture_output=True)
 packed(out/(name+'.log.gz'),json.dumps(dict(argv=args,rc=p.returncode)).encode()+b'\n'+p.stdout+p.stderr)
 if p.returncode:raise RuntimeError(name+': '+p.stderr.decode(errors='replace')[-3000:])
 return p.stdout
def main():
 p=argparse.ArgumentParser();p.add_argument('--out',type=Path,required=True);a=p.parse_args()
 out=a.out.resolve();out.mkdir();w=out/'work';w.mkdir()
 try:
  source=w/'source';source.mkdir()
  for name in ('fixture.h','fixture.c','control.cpp','contracts.cpp','run.py'):
   content=(HERE/name).read_bytes();packed(out/(name+'.gz'),content);(source/name).write_bytes(content)
  snapshots={}
  for name in ('execution.c','execution.h','execution_writer.h','drain.c','drain.h','link.h'):
   content=(ROOT/'runtime/link/compiled'/name).read_bytes();snapshots[name]=hashlib.sha256(content).hexdigest()
   packed(out/(name+'.gz'),content);(source/name).write_bytes(content)
  command(out,['clang-18','--version'],'compiler-version')
  common=['clang-18','-O2','-g','-fno-inline-functions','-I',source,'-I/usr/include/x86_64-linux-gnu']
  command(out,[*common,'-target','bpf','-mcpu=v3','-emit-llvm','-c',source/'fixture.c','-o',w/'source.bc'],'bpf-source')
  command(out,['opt-18','-passes=internalize,globaldce,default<O2>,verify','-internalize-public-api-list=scaling_entry,scaling_data,scaling_license,ebpfos_execution_begin_bound,ebpfos_execution_close,ebpfos_execution_reopen,ebpfos_execution_change,ebpfos_execution_snapshot,ebpfos_drain_begin,ebpfos_drain_consider,ebpfos_drain_finish',w/'source.bc','-o',w/'scaling.bc'],'bpf-inline')
  flags=shlex.split(subprocess.check_output(['llvm-config-18','--cxxflags','--ldflags','--system-libs','--libs','core','irreader','bitwriter'],text=True))
  command(out,['clang++-18',*flags,'-std=c++17','-O2',source/'contracts.cpp','-o',w/'contracts'],'contract-build')
  command(out,[w/'contracts',w/'scaling.bc',w/'contracted.bc'],'checked-contracts')
  (w/'scaling.bc').unlink();(w/'contracted.bc').rename(w/'scaling.bc')
  command(out,['llc-18','-mtriple=bpf','-mcpu=v3','-filetype=obj',w/'scaling.bc','-o',w/'scaling.o'],'bpf-object')
  command(out,[*common,'-DNULL_CONTROL','-target','bpf','-mcpu=v3','-emit-llvm','-c',source/'fixture.c','-o',w/'null-source.bc'],'null-source')
  command(out,['opt-18','-passes=internalize,globaldce,default<O2>,verify','-internalize-public-api-list=scaling_entry,scaling_data,scaling_license,ebpfos_execution_begin_bound,ebpfos_execution_close,ebpfos_execution_reopen,ebpfos_execution_change,ebpfos_execution_snapshot,ebpfos_drain_begin,ebpfos_drain_consider,ebpfos_drain_finish',w/'null-source.bc','-o',w/'null-inline.bc'],'null-inline')
  command(out,[w/'contracts',w/'null-inline.bc',w/'null.bc'],'null-contracts')
  command(out,['llc-18','-mtriple=bpf','-mcpu=v3','-filetype=obj',w/'null.bc','-o',w/'null.o'],'null-object')
  for name in ('null.bc','null.o'):packed(out/(name+'.gz'),(w/name).read_bytes())
  for name in ('scaling.o','scaling.bc'):packed(out/(name+'.gz'),(w/name).read_bytes())
  packed(out/'scaling.ll.gz',command(out,['llvm-dis-18',w/'scaling.bc','-o','-'],'bpf-ir'))
  command(out,['llvm-objdump-18','-dr',w/'scaling.o'],'bpf-disassembly')
  command(out,[*common,'-DPROTO_NATIVE','-Dscaling_data=native_scaling_data','-Dscaling_entry=native_scaling_entry','-c',source/'fixture.c','-o',w/'native.o'],'native-object')
  command(out,['clang++-18','-O2','-std=c++17','-Wall','-Wextra','-Werror','-static','-I',source,'-I',ROOT/'kernel/tools/lib','-I',ROOT/'kernel/tools/include',source/'control.cpp',w/'native.o',LIBRARY,'-lelf','-lz','-lzstd','-o',w/'control'],'control-build')
  for name in ('native.o','control'):packed(out/(name+'.gz'),(w/name).read_bytes())
  packed(out/'context.json.gz',json.dumps(dict(image=str(IMAGE),image_sha256=hashlib.sha256(IMAGE.read_bytes()).hexdigest(),library=str(LIBRARY),runtime=snapshots,entries=[8,32,128],loads=3,trials=101,warmups=10,cpus=4,guest_memory_mb=1024,limit_changes=False),indent=2).encode())
  path=ROOT/'experiments/proto/archive/native-abi/percpu-gs-origin/run.py';packed(out/'transport.py.gz',path.read_bytes())
  spec=importlib.util.spec_from_file_location('transport',path);transport=importlib.util.module_from_spec(spec);spec.loader.exec_module(transport)
  for mode in ('native','compiled','null'):
   files={'control':w/'control'}
   if mode=='compiled':files['scaling.o']=w/'scaling.o'
   if mode=='null':files['null.o']=w/'null.o'
   transport.guest(out,w,IMAGE,files,'/control '+mode+' > /output/cases.csv 2> /output/control.log\necho $? > /output/control.rc',mode)
   if gzip.decompress((out/mode/'control.rc.gz').read_bytes()).strip()!=b'0':raise RuntimeError(mode+' guest failed')
   print(mode+' KVM complete',flush=True)
  if gzip.decompress((out/'native/cases.csv.gz').read_bytes())!=gzip.decompress((out/'compiled/cases.csv.gz').read_bytes()):raise RuntimeError('native and compiled state differ')
  print('All complete protocol observations match',flush=True)
 except Exception:
  packed(out/'failure.log.gz',traceback.format_exc().encode());raise
 finally:
  # Every built object and source is already retained compressed, even on a load failure.
  shutil.rmtree(w)
if __name__=='__main__':main()
