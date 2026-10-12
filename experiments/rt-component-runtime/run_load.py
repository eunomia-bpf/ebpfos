#!/usr/bin/env python3
"""Compile a C program loader and load the selected Linux component from it in KVM."""
import argparse,csv,gzip,hashlib,importlib.util,io,json,os,shlex,shutil,subprocess,tarfile,traceback
from pathlib import Path
from run_minmax import ROOT,HERE,CANONICAL,command,packed,restore_compiler,retained_blob
from run_pcpu import guest_launch
def main():
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('--out',type=Path,required=True);a=p.parse_args()
 out=a.out.resolve();out.mkdir();work=out/'work';work.mkdir();link=ROOT/'tools/componentizer/component_link'
 try:
  for path in [Path(__file__),HERE/'run_minmax.py',HERE/'run_pcpu.py',*[HERE/n for n in ('load_fixture.h','load_fixture.c','load_control.cpp','pcpu_load_entry.c','pcpu_types.h')],
    ROOT/'runtime/compiled/load.c',ROOT/'runtime/compiled/load.h',ROOT/'runtime/compiled/link.h',link/'compiled_imports.cpp',link/'unit_types.h',link/'elf_prepare.cpp',link/'elf_link.cpp',ROOT/'tools/ownership/btf_model.cpp',ROOT/'tools/ownership/btf_model.h']:
   packed(out/(path.name+'.gz'),path.read_bytes())
  record=restore_compiler(ROOT/'results/rt-packed-reorder-20261012-03',work/'compiler');packed(out/'compiler-record.json.gz',json.dumps(record,indent=2).encode())
  flags=shlex.split(subprocess.check_output(['llvm-config-18','--cxxflags','--ldflags','--system-libs','--libs','core','passes','support','irreader','bitwriter','transformutils'],text=True))
  library=ROOT/'.build/u-cpu-image-172/source/tools/lib/bpf/libbpf.a';includes=['-I',ROOT/'kernel/tools/lib','-I',ROOT/'kernel/tools/include']
  for name,path in [('prepare',link/'elf_prepare.cpp'),('imports',link/'compiled_imports.cpp')]:
   command(out,['clang++-18',*flags,'-std=c++17','-O2',*(['-fPIC','-shared'] if name=='prepare' else []),path,'-o',work/(name+'.so' if name=='prepare' else name)],'build-'+name)
  command(out,['clang++-18',*flags,'-std=c++17','-O2','-fexceptions',*includes,link/'elf_link.cpp',ROOT/'tools/ownership/btf_model.cpp',library,'-lelf','-lz','-lzstd','-o',work/'elf-link'],'build-link')
  # Restore only the selected provider and native reference; no canonical copy.
  prepared=ROOT/'results/rt-busybox-pcpu-20261012-03'
  for name in ('v1.o','v1-named.bc'):
   if name.endswith('.o'):(work/name).write_bytes(gzip.decompress(retained_blob(prepared,name+'.gz')))
  with tarfile.open(prepared/'work.tar.gz','r|gz') as archive:
   for member in archive:
    name=Path(member.name).name
    if name in ('v1-named.bc','v1-native.o') and member.isfile():(work/name).write_bytes(archive.extractfile(member).read())
  env=dict(os.environ,EBPFOS_TYPE_BTF=str(ROOT/'.build/u-cpu-image-172/fixture-free-image/vmlinux'),EBPFOS_STATIC_CALL_BTF=str(CANONICAL/'vmlinux.btf'),
   EBPFOS_ASM_FILES_FEATURES=str(CANONICAL/'feature-bits.tsv'),P_X86_TABLE=str(CANONICAL/'p-source-table.tsv'))
  common=['clang-18','-O2','-g','-fshort-wchar','-funsigned-char','-fno-vectorize','-fno-slp-vectorize','-fno-eliminate-unused-debug-types','-I',HERE,'-I',ROOT/'kernel/tools/include/uapi']
  def lower(name,current):
   for stage,plugins,passes in record['lowering_stages']:
    target=work/(name+'-'+stage+'.bc');command(out,['opt-18',*['-load-pass-plugin='+str(work/'compiler'/(n+'.so')) for n in plugins],'-passes='+passes,current,'-o',target],name+'-'+stage,env=env);current=target
   return current
  def emit(name,current):
   target=work/(name+'-prepared.bc');command(out,['opt-18','-load-pass-plugin='+str(work/'prepare.so'),'-passes=ebpfos-component-elf,verify',current,'-o',target],name+'-prepare')
   packed(out/(name+'.ll.gz'),command(out,['llvm-dis-18',target,'-o','-'],name+'-ir'));command(out,['llc-18','-mtriple=bpf','-mcpu=v3','-filetype=obj',target,'-o',work/(name+'.o')],name+'-emit');packed(out/(name+'.o.gz'),(work/(name+'.o')).read_bytes())
  command(out,[*common,'-DRT_PCPU_SOURCE=v1_pcpu_block_update','-emit-llvm','-c',HERE/'pcpu_load_entry.c','-o',work/'entry.bc'],'entry-source')
  current=lower('entry',work/'entry.bc');bound=work/'entry-bound.bc';command(out,[work/'imports',current,bound,work/'v1-named.bc'],'entry-imports');emit('entry',bound)
  command(out,[work/'elf-link',work/'component.o',work/'v1.o',work/'entry.o'],'link-component');packed(out/'component.o.gz',(work/'component.o').read_bytes())
  units=[];native=[]
  for name,path in [('load',ROOT/'runtime/compiled/load.c'),('fixture',HERE/'load_fixture.c')]:
   command(out,[*common,'-emit-llvm','-c',path,'-o',work/(name+'.bc')],name+'-source');units.append(work/(name+'.bc'))
   command(out,[*common,'-DEBPFOS_LOAD_NATIVE_ORACLE','-Drt_load_data=native_load_data','-Drt_load_manager=native_load_manager','-c',path,'-o',work/(name+'-native.o')],name+'-native');native.append(work/(name+'-native.o'))
  current=work/'loader.bc';command(out,['llvm-link-18',*units,'-o',current],'assemble-loader');emit('loader',lower('loader',current))
  command(out,['clang++-18','-O2','-Wall','-Wextra','-Werror','-static','-I',HERE,*includes,HERE/'load_control.cpp',*native,work/'v1-native.o',library,'-lelf','-lz','-lzstd','-o',work/'control'],'build-control')
  (work/'workload').write_bytes(gzip.decompress(retained_blob(ROOT/'results/rt-busybox-pcpu-20261012-03','workload.gz')))
  image=ROOT/'.build/u-cpu-image-172/fixture-free-image/arch/x86/boot/bzImage'
  packed(out/'context.json.gz',json.dumps(dict(image=str(image),image_sha256=hashlib.sha256(image.read_bytes()).hexdigest(),compiler=record['compiler'],stages=record['lowering_stages'],scope='Compiled C program load/close; bootstrap ELF/BTF preparation; independent private allocator program instances; no live route.'),indent=2).encode())
  path=ROOT/'experiments/proto/percpu-gs-origin/run.py';packed(out/'transport.py.gz',path.read_bytes());spec=importlib.util.spec_from_file_location('transport',path);transport=importlib.util.module_from_spec(spec);spec.loader.exec_module(transport)
  for mode in ('native','compiled'):
   files={'control':work/'control','workload':work/'workload','component.o':work/'component.o'}
   if mode=='compiled':files['loader.o']=work/'loader.o'
   transport.guest(out,work,image,files,guest_launch(mode),mode)
   if gzip.decompress((out/mode/'control.rc.gz').read_bytes()).strip()!=b'0':raise RuntimeError(mode+' controller failed')
   print(mode+' KVM complete',flush=True)
  for name in ('cases.csv','verdict.csv'):
   if gzip.decompress((out/'native'/(name+'.gz')).read_bytes())!=gzip.decompress((out/'compiled'/(name+'.gz')).read_bytes()):raise RuntimeError('differential mismatch: '+name)
  print(gzip.decompress((out/'compiled/verdict.csv.gz').read_bytes()).decode(),flush=True)
  with tarfile.open(out/'work.tar.gz','w:gz',compresslevel=6) as archive:archive.add(work,arcname='work')
  shutil.rmtree(work)
 except Exception:packed(out/'failure.log.gz',traceback.format_exc().encode());raise
if __name__=='__main__':main()
