#!/usr/bin/env python3
"""Load and switch the admitted Linux time-record component in separate KVM guests."""
import argparse,gzip,hashlib,importlib.util,json,os,shlex,shutil,subprocess,tarfile,traceback
from pathlib import Path
from run_minmax import ROOT,HERE,CANONICAL,command,packed,restore_compiler,retained_work_members
from run_pcpu import guest_launch

def main():
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('--out',type=Path,required=True);p.add_argument('--effects',action='store_true');p.add_argument('--layout',action='store_true');p.add_argument('--arrivals',action='store_true');p.add_argument('--load-failure',action='store_true');p.add_argument('--prepared-abort',action='store_true');p.add_argument('--unit',type=Path,default=ROOT/'results/rt-time-arrivals-20261013-02/source.bc.gz');p.add_argument('--compiler-run',type=Path,default=ROOT/'results/rt-vm-registered-direct-20261013-02');p.add_argument('--kernel-build',type=Path,default=ROOT/'.build/p-native-source-prototypes-20261013/image');p.add_argument('--libbpf',type=Path,default=ROOT/'.build/v-container-kernel-check-20261012/tools/bpf/resolve_btfids/libbpf/libbpf.a');a=p.parse_args();a.load_failure=a.load_failure or a.prepared_abort;a.arrivals=a.arrivals or a.load_failure;a.layout=a.layout or a.arrivals;a.effects=a.effects or a.layout;out=a.out.resolve();out.mkdir();work=out/'work';work.mkdir();link=ROOT/'tools/componentizer/component_link'
 try:
  effect_units=('effects','execution_effects','program_effects','registered_entry') if a.effects else ()
  if a.layout:effect_units+=('migration','program_migration')
  if a.arrivals:effect_units+=('arrival','registered_arrival')
  effect_paths=[ROOT/'runtime/compiled'/(n+suffix) for n in effect_units for suffix in ('.h','.c') if (ROOT/'runtime/compiled'/(n+suffix)).exists()]+([ROOT/'runtime/compiled/registered_entry_writer.h'] if a.effects else [])+([ROOT/'runtime/compiled/arrival_writer.h',HERE/'time_arrival_control.h'] if a.arrivals else [])
  layout_paths=[HERE/n for n in ('time_layout_types.h','time_layout_schema.c','time_layout_storage.c')]+[ROOT/'tools/componentizer/migrate'/n for n in ('append_layout.cpp','typed_migration.cpp','value_layout.h')]+[ROOT/'tools/ownership'/n for n in ('btf_model.cpp','btf_model.h')] if a.layout else []
  for path in [*([HERE/'time_prepared_abort_control.h'] if a.prepared_abort else []),*([HERE/'time_load_failure_control.h'] if a.load_failure else []),*layout_paths,*effect_paths,Path(__file__),*[HERE/n for n in ('time_component.h','time_component.c','time_control.cpp','time_transport.h','entry_set_runtime.h','entry_set_runtime.c')],*[ROOT/'runtime/compiled'/n for n in ('load.h','load.c','program.h','program.c','execution.h','execution.c','execution_writer.h','drain.h','drain.c','link.h','link.c')],*[link/n for n in ('elf_prepare.cpp','compiled_imports.cpp','unit_types.h','elf_link.cpp','version_object.cpp','runtime_contract.cpp')]]:packed(out/(path.name+'.gz'),path.read_bytes())
  source=gzip.decompress(a.unit.read_bytes());(work/'source.bc').write_bytes(source);packed(out/'source.bc.gz',source)
  record=restore_compiler(a.compiler_run,work/'compiler');packed(out/'compiler-record.json.gz',json.dumps(record,indent=2).encode())
  flags=shlex.split(subprocess.check_output(['llvm-config-18','--cxxflags','--ldflags','--system-libs','--libs','core','passes','support','irreader','bitwriter','transformutils'],text=True));library=a.libbpf.resolve();includes=['-I',ROOT/'kernel/tools/lib','-I',ROOT/'kernel/tools/include']
  for name,path in [('version',link/'version_object.cpp'),('imports',link/'compiled_imports.cpp'),('prepare',link/'elf_prepare.cpp')]:command(out,['clang++-18',*flags,'-std=c++17','-O2',*(['-fPIC','-shared'] if name=='prepare' else []),path,'-o',work/(name+'.so' if name=='prepare' else name)],'build-'+name)
  for name,path in [('elf-link',link/'elf_link.cpp'),('contract',link/'runtime_contract.cpp')]:command(out,['clang++-18',*flags,'-std=c++17','-O2','-fexceptions',*includes,path,ROOT/'tools/ownership/btf_model.cpp',library,'-lelf','-lz','-lzstd','-o',work/name],'build-'+name)
  if a.layout:
   for name,path in [('append-layout',ROOT/'tools/componentizer/migrate/append_layout.cpp'),('typed-migration',ROOT/'tools/componentizer/migrate/typed_migration.cpp')]:command(out,['clang++-18',*flags,'-std=c++17','-O2','-fexceptions',*includes,path,ROOT/'tools/ownership/btf_model.cpp',library,'-lelf','-lz','-lzstd','-o',work/name],'build-'+name)
   command(out,['clang-18','-target','bpf','-O2','-g','-I',HERE,'-I',ROOT/'kernel/tools/include/uapi','-c',HERE/'time_layout_schema.c','-o',work/'schema.o'],'layout-schema');packed(out/'schema.o.gz',(work/'schema.o').read_bytes())
   command(out,[work/'append-layout',work/'source.bc',work/'schema.o','timespec64',work/'schema.o','timespec64_v2',work/'source2.bc',work/'relayout.json'],'relayout-source');packed(out/'relayout.json.gz',(work/'relayout.json').read_bytes())
   command(out,[work/'typed-migration',work/'schema.o','timespec64',work/'schema.o','timespec64_v2','time_layout_types.h','reserved=0',work/'generated.c',work/'migration.json'],'generate-migration')
   for name in ('generated.c','migration.json'):packed(out/(name+'.gz'),(work/name).read_bytes())
  env=dict(os.environ,EBPFOS_TYPE_BTF=str(CANONICAL/'vmlinux.btf'),EBPFOS_STATIC_CALL_BTF=str(CANONICAL/'vmlinux.btf'),EBPFOS_ASM_FILES_FEATURES=str(CANONICAL/'feature-bits.tsv'),P_X86_TABLE=str(CANONICAL/'p-source-table.tsv'))
  common=['clang-18','-O2','-g','-fshort-wchar','-funsigned-char','-fno-vectorize','-fno-slp-vectorize','-fno-eliminate-unused-debug-types','-I',HERE,'-I',ROOT/'kernel/tools/include/uapi']
  if a.effects:common.append('-DRT_OWNER_EFFECTS')
  layout_native=['-Drt_time_layout_old=native_time_layout_old','-Drt_time_layout_new=native_time_layout_new','-Drt_time_hold=native_time_hold'] if a.layout else []
  if a.layout:common+=['-DRT_OWNER_MIGRATION','-DRT_TIME_LAYOUT'];env['EBPFOS_TYPE_BTF']=str(work/'schema.o')
  if a.arrivals:common.append('-DRT_OWNER_ARRIVALS')
  def lower(name,current):
   for stage,plugins,passes in record['lowering_stages']:
    target=work/(name+'-'+stage+'.bc');command(out,['opt-18',*['-load-pass-plugin='+str(work/'compiler'/(n+'.so')) for n in plugins],'-passes='+passes,current,'-o',target],name+'-'+stage,env=env);current=target
   return current
  def emit(name,current):
   target=work/(name+'-prepared.bc');command(out,['opt-18','-load-pass-plugin='+str(work/'prepare.so'),'-passes=ebpfos-component-elf,verify',current,'-o',target],name+'-prepare');packed(out/(name+'.ll.gz'),command(out,['llvm-dis-18',target,'-o','-'],name+'-ir'));command(out,['llc-18','-mtriple=bpf','-mcpu=v3','-filetype=obj',target,'-o',work/(name+'.o')],name+'-emit');packed(out/(name+'.o.gz'),(work/(name+'.o')).read_bytes())
  units=[];native=[]
  for name,path in [(n,ROOT/'runtime/compiled'/(n+'.c')) for n in ('load','program','execution','drain','link')+effect_units]+[('owner',HERE/'entry_set_runtime.c')]+([('generated',work/'generated.c'),('time-layout-storage',HERE/'time_layout_storage.c')] if a.layout else []):
   command(out,[*common,'-emit-llvm','-c',path,'-o',work/(name+'.bc')],name+'-source');units.append(work/(name+'.bc'))
   command(out,[*common,'-DEBPFOS_LOAD_NATIVE_ORACLE','-Drt_runtime_owner=native_time_owner','-Drt_runtime_manager=native_time_manager',*layout_native,'-c',path,'-o',work/(name+'-native.o')],name+'-native');native.append(work/(name+'-native.o'))
  command(out,['llvm-link-18',*units,'-o',work/'manager.bc'],'assemble-manager');emit('manager',lower('manager',work/'manager.bc'))
  # Select one original function from the canonical native IR, without copying the image.
  command(out,['llvm-extract-18','--recursive','--func=set_normalized_timespec64',CANONICAL/'linked-ir.bc','-o',work/'linux-time-native.bc'],'linux-native-select')
  packed(out/'linux-time-native.bc.gz',(work/'linux-time-native.bc').read_bytes())
  command(out,['clang-18','-O2','-ffunction-sections','-fdata-sections','-c',work/'linux-time-native.bc','-o',work/'linux-time-native.o'],'linux-native');native.append(work/'linux-time-native.o')
  for v in (1,2):
   src=work/'source.bc'
   if v==2 and not a.layout:command(out,['opt-18','-passes=default<O3>,verify',src,'-o',work/'source2.bc'],'source2-optimize');src=work/'source2.bc'
   if v==2 and a.layout:src=work/'source2.bc'
   command(out,[work/'version',src,work/f'v{v}-source.bc',f'v{v}_'],f'v{v}-names');current=lower(f'v{v}',work/f'v{v}-source.bc');emit(f'v{v}',current)
   command(out,[*common,f'-DRT_TIME_VARIANT={v}',f'-DRT_TIME_SOURCE=v{v}_set_normalized_timespec64','-emit-llvm','-c',HERE/'time_component.c','-o',work/f'entry{v}.bc'],f'entry{v}-source')
   current=lower(f'entry{v}',work/f'entry{v}.bc');command(out,[work/'imports',current,work/f'entry{v}-bound.bc',work/f'v{v}-source.bc'],f'entry{v}-imports');emit(f'entry{v}',work/f'entry{v}-bound.bc')
   command(out,[work/'elf-link',work/f'component{v}.o',work/f'v{v}.o',work/f'entry{v}.o'],f'link-component{v}');packed(out/f'component{v}.o.gz',(work/f'component{v}.o').read_bytes())
   command(out,[work/'contract',work/f'component{v}.o','rt_time_entry',work/f'contract{v}.bin',work/f'contract{v}.json','--storage-type',('timespec64_v2' if a.layout and v==2 else 'timespec64'),'--storage-type','rt_time_hold'],f'contract{v}')
   for extension in ('bin','json'):packed(out/f'contract{v}.{extension}.gz',(work/f'contract{v}.{extension}').read_bytes())
   command(out,[*common,'-DEBPFOS_LOAD_NATIVE_ORACLE',f'-DRT_TIME_VARIANT={v}','-DRT_TIME_SOURCE=set_normalized_timespec64',f'-Drt_time_entry=native_time_entry_{v}','-Drt_time_owned=native_time_owned','-Drt_time_hold=native_time_hold',f'-Drt_time_license=native_time_license_{v}',*layout_native,'-c',HERE/'time_component.c','-o',work/f'entry{v}-native.o'],f'entry{v}-native');native.append(work/f'entry{v}-native.o')
  command(out,['clang++-18','-O2','-Wall','-Wextra','-Werror','-static','-pthread','-Wl,--gc-sections','-I',HERE,*(['-DRT_OWNER_EFFECTS'] if a.effects else []),*(['-DRT_OWNER_MIGRATION','-DRT_TIME_LAYOUT'] if a.layout else []),*(['-DRT_OWNER_ARRIVALS'] if a.arrivals else []),*(['-DRT_TIME_LOAD_FAILURE'] if a.load_failure else []),*(['-DRT_TIME_PREPARED_ABORT'] if a.prepared_abort else []),*includes,HERE/'time_control.cpp',*native,library,'-lelf','-lz','-lzstd','-o',work/'control'],'build-control')
  (work/'workload').write_bytes(retained_work_members(ROOT/'results/rt-vm-registered-direct-20261013-02',('workload',))['workload']);(work/'workload').chmod(0o755)
  image=a.kernel_build.resolve()/'arch/x86/boot/bzImage';packed(out/'context.json.gz',json.dumps(dict(image=str(image),image_sha256=hashlib.sha256(image.read_bytes()).hexdigest(),compiler=record['compiler'],stages=record['lowering_stages'],unit=str(a.unit.resolve()),source_sha256=hashlib.sha256(source).hexdigest(),native_source=str(CANONICAL/'linked-ir.bc'),native_selected_sha256=hashlib.sha256((work/'linux-time-native.bc').read_bytes()).hexdigest(),effects=a.effects,layout=a.layout,arrivals=a.arrivals,load_failure=a.load_failure,prepared_abort=a.prepared_abort,scope=('Original exported Linux time-record normalization, private 16/24-byte layouts, BTF-generated source relayout and copies, compiled migration/registration owner under BusyBox work; no live Linux route.' if a.layout else 'Original exported Linux time-record normalization, private retained 16-byte state, independent compiled owner and held whole-call switching under BusyBox work; no live Linux route.')),indent=2).encode())
  path=ROOT/'experiments/proto/percpu-gs-origin/run.py';spec=importlib.util.spec_from_file_location('transport',path);transport=importlib.util.module_from_spec(spec);spec.loader.exec_module(transport);packed(out/'transport.py.gz',path.read_bytes())
  for mode in ('native','compiled'):
   files={'control':work/'control','workload':work/'workload',**{f'component{v}.o':work/f'component{v}.o' for v in (1,2)},**{f'contract{v}.bin':work/f'contract{v}.bin' for v in (1,2)}}
   if mode=='compiled' or a.layout:files['manager.o']=work/'manager.o'
   launch=guest_launch(mode).replace('pcpu_block_update','set_normalized_timespec64').replace('pcpu_alloc_noprof','ktime_get_ts64');transport.guest(out,work,image,files,launch,mode)
   assert gzip.decompress((out/mode/'control.rc.gz').read_bytes()).strip()==b'0',mode
   print(mode+' KVM complete',flush=True)
  for name in ('cases.csv','ownership.csv','held.csv','verdict.csv')+(('effects.csv','entries.csv') if a.effects else ())+(('migrations.csv',) if a.layout else ())+(('arrivals.csv','arrival-verdict.csv') if a.arrivals else ())+(('load-failures.csv','load-failure-verdict.csv') if a.load_failure else ())+(('prepared-aborts.csv','prepared-abort-verdict.csv') if a.prepared_abort else ()):assert (out/'native'/(name+'.gz')).read_bytes() and gzip.decompress((out/'native'/(name+'.gz')).read_bytes())==gzip.decompress((out/'compiled'/(name+'.gz')).read_bytes()),name
  with tarfile.open(out/'work.tar.gz','w:gz',compresslevel=6) as t:t.add(work,arcname='work')
  shutil.rmtree(work)
 except Exception:packed(out/'failure.log.gz',traceback.format_exc().encode());raise
if __name__=='__main__':main()
