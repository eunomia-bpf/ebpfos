#!/usr/bin/env python3
"""Selected BusyBox allocator member, typed relayout and separate-KVM differential."""
import argparse,csv,gzip,hashlib,importlib.util,io,json,os,shlex,shutil,subprocess,tarfile,traceback
from pathlib import Path
from run_minmax import ROOT,HERE,CANONICAL,command,packed,restore_compiler,retained_blob

def guest_launch(mode):
 return '''/bin/busybox mkdir -p /sys/kernel/tracing
/bin/busybox mount -t tracefs tracefs /sys/kernel/tracing
if /bin/busybox grep -E -q '^pcpu_block_update([[:space:]]|$)' /sys/kernel/tracing/available_filter_functions; then
 echo pcpu_block_update > /output/trace-target
elif /bin/busybox grep -E -q '^pcpu_alloc_noprof([[:space:]]|$)' /sys/kernel/tracing/available_filter_functions; then
 echo pcpu_alloc_noprof > /output/trace-target
else
 echo missing > /output/trace-target
fi
if /bin/busybox cat /output/trace-target > /sys/kernel/tracing/set_ftrace_filter; then
 echo function > /sys/kernel/tracing/current_tracer
 echo 1 > /sys/kernel/tracing/tracing_on
fi
/bin/busybox mkfifo /requests
/workload > /requests 2>/output/workload.log &
producer=$!
cd /output
'''+f'/control {mode} < /requests > /output/cases.csv 2>/output/control.log\ncontrol_rc=$?\necho "$control_rc" > /output/control.rc\n'+'''
if [ "$control_rc" -ne 0 ]; then kill "$producer"; fi
wait "$producer"
echo $? > /output/workload.rc
echo 0 > /sys/kernel/tracing/tracing_on
/bin/busybox cat /sys/kernel/tracing/trace > /output/workload.trace
echo nop > /sys/kernel/tracing/current_tracer
'''

def main():
 p=argparse.ArgumentParser(description=__doc__)
 p.add_argument('--out',type=Path,required=True)
 p.add_argument('--arrivals',action='store_true',help='Retain accepted scalar operations through layout migration')
 p.add_argument('--source-run',type=Path,default=ROOT/'results/rt-busybox-pcpu-20261012-01')
 p.add_argument('--compiler-run',type=Path,default=ROOT/'results/rt-packed-reorder-20261012-03')
 p.add_argument('--kernel-build',type=Path,default=ROOT/'.build/u-cpu-image-172/fixture-free-image')
 a=p.parse_args();out=a.out.resolve();out.mkdir();work=out/'work';work.mkdir()
 link=ROOT/'tools/componentizer/component_link';migrate=ROOT/'tools/componentizer/migrate'
 units=('execution','drain','link','effects','execution_effects','migration')+(('arrival',) if a.arrivals else ())
 try:
  inputs=[Path(__file__),HERE/'run_minmax.py',*[HERE/n for n in ('pcpu_types.h','pcpu_segment.c','pcpu_native.c',
   'layout_fixture.h','layout_fixture.c','layout_control.cpp','layout_storage.c','layout_schema.c')],
   *[ROOT/f'runtime/link/compiled/{n}.{s}' for n in units if n!='execution_effects' for s in ('c','h')],
   ROOT/'runtime/link/compiled/execution_effects.c',ROOT/'runtime/link/compiled/execution_writer.h',
   *[link/n for n in ('export_abi.cpp','test_export_abi.py','version_object.cpp','compiled_imports.cpp','unit_types.h','elf_prepare.cpp','elf_link.cpp',
     'runtime_contract.cpp','loaded_exports.cpp','loaded_exports.h')],migrate/'append_layout.cpp',migrate/'typed_migration.cpp',
   ROOT/'tools/ownership/btf_model.cpp',ROOT/'tools/ownership/btf_model.h',ROOT/'tools/componentizer/debug_linkage.h']
  for path in inputs:packed(out/(path.name+'.gz'),path.read_bytes())
  record=restore_compiler(a.compiler_run,work/'compiler');packed(out/'compiler-record.json.gz',json.dumps(record,indent=2).encode())
  source=work/'original.bc';source.write_bytes(gzip.decompress(retained_blob(a.source_run,'source.bc.gz')))
  packed(out/'source.bc.gz',source.read_bytes())
  flags=shlex.split(subprocess.check_output(['llvm-config-18','--cxxflags','--ldflags','--system-libs','--libs','core','passes','support','irreader','bitwriter','transformutils'],text=True))
  includes=['-I',ROOT/'kernel/tools/lib','-I',ROOT/'kernel/tools/include'];library=a.kernel_build.parent/'source/tools/lib/bpf/libbpf.a'
  for name in ('export_abi','version_object','compiled_imports'):
   command(out,['clang++-18',*flags,'-std=c++17','-O2',link/(name+'.cpp'),'-o',work/name],'build-'+name)
  command(out,['python3',link/'test_export_abi.py','--tool',work/'export_abi','--out',out/'export-controls'],'export-abi-controls')
  command(out,['clang++-18',*flags,'-std=c++17','-O2','-fPIC','-shared',link/'elf_prepare.cpp','-o',work/'prepare.so'],'build-prepare')
  for name,path in [('elf-link',link/'elf_link.cpp'),('contract',link/'runtime_contract.cpp'),
                    ('append-layout',migrate/'append_layout.cpp'),('typed-migration',migrate/'typed_migration.cpp')]:
   command(out,['clang++-18',*flags,'-std=c++17','-O2','-fexceptions',*includes,path,ROOT/'tools/ownership/btf_model.cpp',library,
    '-lelf','-lz','-lzstd','-o',work/name],'build-'+name)
  source=work/'source.bc';command(out,[work/'export_abi',work/'original.bc',source],'export-source-c-abi')
  macros=['-DRT_LAYOUT_PCPU','-DRT_LAYOUT_TYPES_HEADER="pcpu_types.h"']
  if a.arrivals:macros.append('-DRT_LAYOUT_ARRIVALS')
  common=['clang-18','-O2','-g','-fshort-wchar','-funsigned-char','-fno-vectorize','-fno-slp-vectorize','-fno-eliminate-unused-debug-types','-I',HERE,*macros]
  command(out,['clang-18','-target','bpf','-O2','-g','-I',HERE,*macros,'-c',HERE/'layout_schema.c','-o',work/'schema.o'],'schema')
  command(out,[work/'append-layout',source,work/'schema.o','pcpu_block_md',work/'schema.o','pcpu_block_md_v2',work/'changed.bc',work/'append.json'],'evolve-layout')
  command(out,[work/'typed-migration',work/'schema.o','pcpu_block_md',work/'schema.o','pcpu_block_md_v2','pcpu_types.h','reserved=0',work/'generated.c',work/'migration.json'],'generate-migration')
  for name in ('schema.o','append.json','generated.c','migration.json'):packed(out/(name+'.gz'),(work/name).read_bytes())
  env=dict(os.environ,EBPFOS_TYPE_BTF=str(work/'schema.o'),EBPFOS_STATIC_CALL_BTF=str(CANONICAL/'vmlinux.btf'),
   EBPFOS_ASM_FILES_FEATURES=str(CANONICAL/'feature-bits.tsv'),P_X86_TABLE=str(CANONICAL/'p-source-table.tsv'))
  def lower(name,current):
   for stage,plugins,passes in record['lowering_stages']:
    target=work/(name+'-'+stage+'.bc');command(out,['opt-18',*['-load-pass-plugin='+str(work/'compiler'/(n+'.so')) for n in plugins],
     '-passes='+passes,current,'-o',target],name+'-'+stage,env=env);current=target
   return current
  def emit(name,current):
   prepared=work/(name+'-prepared.bc');command(out,['opt-18','-load-pass-plugin='+str(work/'prepare.so'),'-passes=ebpfos-component-elf,verify',current,'-o',prepared],name+'-prepare')
   packed(out/(name+'.ll.gz'),command(out,['llvm-dis-18',prepared,'-o','-'],name+'-ir'))
   command(out,['llc-18','-mtriple=bpf','-mcpu=v3','-filetype=obj',prepared,'-o',work/(name+'.o')],name+'-emit')
   packed(out/(name+'.o.gz'),(work/(name+'.o')).read_bytes())
  native=[]
  for version,current in ((1,source),(2,work/'changed.bc')):
   name='v'+str(version);native_source=source
   native_prefix='oracle_' if version==2 else 'v1_'
   command(out,[work/'version_object',native_source,work/(name+'-native.bc'),native_prefix],name+'-native-names')
   command(out,['clang-18','-O2','-c',work/(name+'-native.bc'),'-o',work/(name+'-native.o')],name+'-native');native.append(work/(name+'-native.o'))
   current=lower(name,current);command(out,[work/'version_object',current,work/(name+'-named.bc'),name+'_'],name+'-names');emit(name,work/(name+'-named.bc'))
  bitcode=[]
  rename=['-DRT_LAYOUT_NATIVE','-Drt_layout_control_data=native_layout_control_data','-Drt_layout_old=native_layout_old',
   '-Drt_layout_new=native_layout_new','-Drt_layout_worker=native_layout_worker','-Drt_layout_manager=native_layout_manager','-Drt_layout_hold=native_layout_hold']
  sources=[(n,ROOT/f'runtime/link/compiled/{n}.c',[]) for n in units]+[(n,HERE/f'layout_{n}.c',[]) for n in ('fixture','storage')]+[('generated',work/'generated.c',[])]
  sources += [(f'v{v}-{m}',HERE/'pcpu_segment.c',[f'-DRT_LAYOUT_VERSION={v}',f'-DRT_LAYOUT_SEGMENT=rt_layout_segment_v{v}_{m}',f'-DRT_LAYOUT_SOURCE=v{v}_pcpu_block_update']) for v in (1,2) for m in ('min','max')]
  for name,path,extra in sources:
   command(out,[*common,*extra,'-emit-llvm','-c',path,'-o',work/(name+'.bc')],name+'-source');bitcode.append(work/(name+'.bc'))
   command(out,[*common,*extra,*rename,'-c',path,'-o',work/(name+'-native.o')],name+'-native');native.append(work/(name+'-native.o'))
  command(out,[*common,'-c',HERE/'pcpu_native.c','-o',work/'oracle.o'],'native-layout-oracle');native.append(work/'oracle.o')
  current=work/'caller-source.bc';command(out,['llvm-link-18',*bitcode,'-o',current],'assemble-caller');current=lower('caller',current)
  bound=work/'caller-bound.bc';command(out,[work/'compiled_imports',current,bound,work/'v1-named.bc',work/'v2-named.bc'],'bind-import-types')
  command(out,['llvm-diff-18',current,bound],'import-instructions-unchanged');emit('caller',bound)
  command(out,[work/'elf-link',work/'layout.o',work/'v1.o',work/'v2.o',work/'caller.o'],'typed-elf-link');packed(out/'layout.o.gz',(work/'layout.o').read_bytes())
  # A stale real caller still has the old record, but asks for the new symbol.
  command(out,[*common,'-DRT_LAYOUT_VERSION=1','-DRT_LAYOUT_SEGMENT=rt_layout_stale','-DRT_LAYOUT_SOURCE=v2_pcpu_block_update',
    '-emit-llvm','-c',HERE/'pcpu_segment.c','-o',work/'stale-source.bc'],'stale-source')
  stale=lower('stale',work/'stale-source.bc')
  try:command(out,[work/'compiled_imports',stale,work/'stale-bound.bc',work/'v2-named.bc'],'stale-layout-refusal')
  except RuntimeError:
   if 'incompatible logical source prototype: v2_pcpu_block_update' not in gzip.decompress((out/'stale-layout-refusal.log.gz').read_bytes()).decode():raise
  else:raise RuntimeError('stale caller accepted')
  for version in (1,2):
   base=f'contract-v{version}-min';command(out,[work/'contract',work/'layout.o','pcpu_block_update',work/(base+'.bin'),work/(base+'.json'),'--btf-name',f'v{version}_pcpu_block_update'],base)
   for suffix in ('.bin','.json'):packed(out/(base+suffix+'.gz'),(work/(base+suffix)).read_bytes())
  command(out,[work/'contract',CANONICAL/'vmlinux.btf','pcpu_block_update',work/'original-contract.bin',work/'original-contract.json'],'original-contract')
  if (work/'original-contract.bin').read_bytes()!=(work/'contract-v1-min.bin').read_bytes():raise RuntimeError('original BTF contract differs')
  if (work/'contract-v1-min.bin').read_bytes()==(work/'contract-v2-min.bin').read_bytes():raise RuntimeError('changed contract is unchanged')
  for suffix in ('.bin','.json'):packed(out/('original-contract'+suffix+'.gz'),(work/('original-contract'+suffix)).read_bytes())
  command(out,['clang++-18','-O2','-Wall','-Wextra','-Werror','-static','-pthread',*includes,*macros,'-I',HERE,HERE/'layout_control.cpp',
   link/'loaded_exports.cpp',*native,library,'-lelf','-lz','-lzstd','-o',work/'control'],'build-control')
  workload='''#!/bin/busybox sh
set -e
mkdir -p /tmp /mnt
i=1
while [ "$i" -le 128 ]; do
 /bin/busybox mount -t tmpfs -o size=1m tmpfs /mnt
 pages=$((i % 7 + 1))
 /bin/busybox dd if=/dev/zero of=/mnt/input bs=4096 count="$pages" 2>/dev/null
 /bin/busybox cp /mnt/input /mnt/copy
 /bin/busybox cmp /mnt/input /mnt/copy
 size=$(/bin/busybox wc -c < /mnt/copy)
 echo "$i $((size / 4096))"
 while [ "$(/bin/busybox cat /ack 2>/dev/null)" != "$i" ]; do /bin/busybox sleep .001; done
 /bin/busybox umount /mnt
 i=$((i + 1))
done
'''
  (work/'workload').write_text(workload);packed(out/'workload.gz',workload.encode())
  image=a.kernel_build/'arch/x86/boot/bzImage'
  packed(out/'context.json.gz',json.dumps(dict(image=str(image),image_sha256=hashlib.sha256(image.read_bytes()).hexdigest(),compiler=record['compiler'],
   stages=record['lowering_stages'],source=str(a.source_run),arrivals=a.arrivals,scope='Three private allocator metadata objects; original source C export; generated BTF prefix migration; concurrent BusyBox FIFO; live kernel routing remains native.'),indent=2).encode())
  path=ROOT/'experiments/proto/archive/native-abi/percpu-gs-origin/run.py';packed(out/'transport.py.gz',path.read_bytes())
  spec=importlib.util.spec_from_file_location('transport',path);transport=importlib.util.module_from_spec(spec);spec.loader.exec_module(transport)
  for mode in ('native','compiled'):
   files={'control':work/'control','workload':work/'workload',**{f'contract-v{v}-min.bin':work/f'contract-v{v}-min.bin' for v in (1,2)}}
   if mode=='compiled':files['layout.o']=work/'layout.o'
   transport.guest(out,work,image,files,guest_launch(mode),mode)
   for name in ('control','workload'):
    if gzip.decompress((out/mode/(name+'.rc.gz')).read_bytes()).strip()!=b'0':raise RuntimeError(mode+' '+name+' failed')
   print(mode+' KVM complete',flush=True)
  for name in ('cases.csv','storage.csv','transactions.csv','verdict.csv')+(('arrivals.csv','arrival-verdict.csv') if a.arrivals else ()):
   if gzip.decompress((out/'native'/(name+'.gz')).read_bytes())!=gzip.decompress((out/'compiled'/(name+'.gz')).read_bytes()):raise RuntimeError('differential mismatch: '+name)
  verdict=next(csv.DictReader(io.StringIO(gzip.decompress((out/'compiled/verdict.csv.gz').read_bytes()).decode())))
  if verdict['failures']!='0':raise RuntimeError('failed verdict')
  packed(out/'summary.json.gz',json.dumps(dict(**verdict,differences=0)).encode());print(verdict,flush=True)
  with tarfile.open(out/'work.tar.gz','w:gz',compresslevel=6) as archive:archive.add(work,arcname='work')
  shutil.rmtree(work)
 except Exception:packed(out/'failure.log.gz',traceback.format_exc().encode());raise

if __name__=='__main__':main()
