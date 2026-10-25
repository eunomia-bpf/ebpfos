#!/usr/bin/env python3
"""Load and switch the admitted Linux time-record component in separate KVM guests."""
import argparse,gzip,hashlib,importlib.util,json,os,shlex,shutil,subprocess,tarfile,traceback
from pathlib import Path
from run_minmax import ROOT,HERE,CANONICAL,command,packed,restore_compiler,retained_work_members
from run_pcpu import guest_launch

def main():
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('--out',type=Path,required=True);p.add_argument('--wheel',action='store_true');p.add_argument('--binprm',action='store_true');p.add_argument('--wheel-unit',type=Path);p.add_argument('--prepared-image',type=Path,default=ROOT/'.build/wk-whole-kernel/20261013T221458Z/prepared/linked.bc');p.add_argument('--unit-tool',type=Path,default=ROOT/'.build/wk-whole-kernel/20261013T221458Z/units');p.add_argument('--effects',action='store_true');p.add_argument('--layout',action='store_true');p.add_argument('--arrivals',action='store_true');p.add_argument('--load-failure',action='store_true');p.add_argument('--prepared-abort',action='store_true');p.add_argument('--binprm-objects',action='store_true');p.add_argument('--unit',type=Path,default=ROOT/'results/rt-time-arrivals-20261013-02/source.bc.gz');p.add_argument('--compiler-run',type=Path,default=ROOT/'results/rt-vm-registered-direct-20261013-02');p.add_argument('--kernel-build',type=Path,default=ROOT/'.build/p-native-source-prototypes-20261013/image');p.add_argument('--libbpf',type=Path,default=ROOT/'.build/p-native-source-prototypes-20261013/image/tools/bpf/resolve_btfids/libbpf/libbpf.a');a=p.parse_args();a.prepared_abort=a.prepared_abort or a.binprm_objects;a.load_failure=a.load_failure or a.prepared_abort;a.arrivals=a.arrivals or a.load_failure;a.layout=a.layout or a.arrivals;a.effects=a.effects or a.layout or a.wheel or a.binprm;selected=a.wheel or a.binprm;out=a.out.resolve();out.mkdir();work=out/'work';work.mkdir();link=ROOT/'tools/componentizer/component_link'
 try:
  if a.binprm and a.wheel:raise ValueError('choose one source component')
  if a.binprm_objects and not a.binprm:raise ValueError('exec object inventory requires --binprm')
  component='binprm' if a.binprm else 'wheel' if a.wheel else 'time';symbol='bprm_stack_limits' if a.binprm else 'calc_wheel_index' if a.wheel else 'set_normalized_timespec64';entry='rt_'+component+'_entry';owned_type=('rt_binprm_record' if a.layout else 'linux_binprm') if a.binprm else 'rt_wheel_record' if a.wheel else 'timespec64';hold_type='rt_'+component+'_hold'
  effect_units=('effects','execution_effects','program_effects','registered_entry') if a.effects else ()
  if a.layout:effect_units+=('migration','program_migration')
  if a.arrivals:effect_units+=('arrival','registered_arrival')
  if a.binprm and a.arrivals:effect_units+=('arrival_triplet',)
  effect_paths=[ROOT/'runtime/link/compiled'/(n+suffix) for n in effect_units for suffix in ('.h','.c') if (ROOT/'runtime/link/compiled'/(n+suffix)).exists()]+([ROOT/'runtime/link/compiled/registered_entry_writer.h'] if a.effects else [])+([ROOT/'runtime/link/compiled/arrival_writer.h',HERE/(component+'_arrival_control.h')] if a.arrivals else [])
  layout_paths=[HERE/n for n in (component+'_layout_types.h',component+'_layout_schema.c',component+'_layout_storage.c')]+[ROOT/'tools/componentizer/migrate'/n for n in ('append_layout.cpp','typed_migration.cpp','value_layout.h')]+[ROOT/'tools/ownership'/n for n in ('btf_model.cpp','btf_model.h')] if a.layout else []
  for path in [*([HERE/(component+suffix) for suffix in ('_component.h','_component.c','_control.cpp')] if selected else []),*([HERE/'binprm_objects_control.h'] if a.binprm_objects else []),*([HERE/'time_prepared_abort_control.h'] if a.prepared_abort else []),*([HERE/'time_load_failure_control.h'] if a.load_failure else []),*([HERE/'wheel_layout_control.h'] if a.wheel and a.layout else []),*([HERE/'binprm_layout_control.h'] if a.binprm and a.layout else []),*layout_paths,*effect_paths,Path(__file__),*[HERE/n for n in ('time_component.h','time_component.c','time_control.cpp','time_transport.h','entry_set_runtime.h','entry_set_runtime.c')],*[ROOT/'runtime/link/compiled'/n for n in ('load.h','load.c','program.h','program.c','execution.h','execution.c','execution_writer.h','drain.h','drain.c','link.h','link.c')],*[link/n for n in ('export_abi.cpp','elf_prepare.cpp','compiled_imports.cpp','unit_types.h','elf_link.cpp','version_object.cpp','runtime_contract.cpp')]]:packed(out/(path.name+'.gz'),path.read_bytes())
  if selected:
   if a.wheel_unit:source=gzip.decompress(a.wheel_unit.read_bytes())
   else:
    # Read one selected body through an open descriptor; never copy the image.
    with a.prepared_image.open('rb') as image_input:
     command(out,[a.unit_tool,'--input','/proc/self/fd/'+str(image_input.fileno()),'--out',work/'selected','--select-function='+symbol],'wheel-source-select',pass_fds=(image_input.fileno(),))
    selected_units=list((work/'selected').glob('*.bc'));assert len(selected_units)==1;source=selected_units[0].read_bytes()
  else:source=gzip.decompress(a.unit.read_bytes())
  (work/'source.bc').write_bytes(source);packed(out/'source.bc.gz',source)
  record=restore_compiler(a.compiler_run,work/'compiler');packed(out/'compiler-record.json.gz',json.dumps(record,indent=2).encode())
  flags=shlex.split(subprocess.check_output(['llvm-config-18','--cxxflags','--ldflags','--system-libs','--libs','core','passes','support','irreader','bitwriter','transformutils'],text=True));library=a.libbpf.resolve();includes=['-I',ROOT/'kernel/tools/lib','-I',ROOT/'kernel/tools/include']
  for name,path in [('version',link/'version_object.cpp'),('imports',link/'compiled_imports.cpp'),('prepare',link/'elf_prepare.cpp')]:command(out,['clang++-18',*flags,'-std=c++17','-O2',*(['-fPIC','-shared'] if name=='prepare' else []),path,'-o',work/(name+'.so' if name=='prepare' else name)],'build-'+name)
  if selected:
   command(out,['clang++-18',*flags,'-std=c++17','-O2',link/'export_abi.cpp','-o',work/'export-abi'],'build-export-abi')
   packed(out/'source-input.bc.gz',source)
   command(out,[work/'export-abi',work/'source.bc',work/'source-export.bc'],'wheel-source-c-abi')
   source=(work/'source-export.bc').read_bytes();(work/'source.bc').write_bytes(source);packed(out/'source.bc.gz',source)
  for name,path in [('elf-link',link/'elf_link.cpp'),('contract',link/'runtime_contract.cpp')]:command(out,['clang++-18',*flags,'-std=c++17','-O2','-fexceptions',*includes,path,ROOT/'tools/ownership/btf_model.cpp',library,'-lelf','-lz','-lzstd','-o',work/name],'build-'+name)
  if a.binprm:
   path=ROOT/'tools/componentizer/idioms/write_contract.cpp';packed(out/'write_contract.cpp.gz',path.read_bytes())
   command(out,['clang++-18',*flags,'-std=c++17','-O2','-fexceptions',*includes,path,library,'-lelf','-lz','-lzstd','-o',work/'write-contract'],'build-fixture-types')
   command(out,[work/'write-contract','--audit-only','--input',work/'source.bc','--out',work/'audit.bc','--report',work/'writes.tsv','--btf',CANONICAL/'vmlinux.btf','--header',work/'binprm_types.h','--type','linux_binprm'],'fixture-types')
   for name in ('binprm_types.h','writes.tsv'):packed(out/(name+'.gz'),(work/name).read_bytes())
  if a.layout:
   for name,path in [('typed-migration',ROOT/'tools/componentizer/migrate/typed_migration.cpp')]+([] if selected else [('append-layout',ROOT/'tools/componentizer/migrate/append_layout.cpp')]):command(out,['clang++-18',*flags,'-std=c++17','-O2','-fexceptions',*includes,path,ROOT/'tools/ownership/btf_model.cpp',library,'-lelf','-lz','-lzstd','-o',work/name],'build-'+name)
   command(out,['clang-18','-target','bpf','-O2','-g','-fshort-wchar','-funsigned-char','-I',HERE,*(['-I',work] if a.binprm else []),'-I',ROOT/'kernel/tools/include/uapi','-c',HERE/(component+'_layout_schema.c'),'-o',work/'schema.o'],'layout-schema');packed(out/'schema.o.gz',(work/'schema.o').read_bytes())
   if not selected:command(out,[work/'append-layout',work/'source.bc',work/'schema.o','timespec64',work/'schema.o','timespec64_v2',work/'source2.bc',work/'relayout.json'],'relayout-source')
   if not selected:packed(out/'relayout.json.gz',(work/'relayout.json').read_bytes())
   command(out,[work/'typed-migration',work/'schema.o',owned_type,work/'schema.o',owned_type+'_v2',component+'_layout_types.h','reserved=0',work/'generated.c',work/'migration.json',*(['--require-null-pointers'] if a.binprm else [])],'generate-migration')
   for name in ('generated.c','migration.json'):packed(out/(name+'.gz'),(work/name).read_bytes())
  env=dict(os.environ,EBPFOS_TYPE_BTF=str(CANONICAL/'vmlinux.btf'),EBPFOS_STATIC_CALL_BTF=str(CANONICAL/'vmlinux.btf'),EBPFOS_ASM_FILES_FEATURES=str(CANONICAL/'feature-bits.tsv'),P_X86_TABLE=str(CANONICAL/'p-source-table.tsv'))
  common=['clang-18','-O2','-g','-fshort-wchar','-funsigned-char','-fno-vectorize','-fno-slp-vectorize','-fno-eliminate-unused-debug-types','-I',HERE,'-I',ROOT/'kernel/tools/include/uapi']
  if a.binprm:common+=['-I',work]
  if a.effects:common.append('-DRT_OWNER_EFFECTS')
  layout_native=[f'-Drt_{component}_layout_old=native_{component}_layout_old',f'-Drt_{component}_layout_new=native_{component}_layout_new',f'-Drt_{component}_hold=native_{component}_hold'] if a.layout else []
  if a.layout:common+=['-DRT_OWNER_MIGRATION','-DRT_'+component.upper()+'_LAYOUT'];env['EBPFOS_TYPE_BTF']=str(work/'schema.o')
  if a.arrivals:common.append('-DRT_OWNER_ARRIVALS')
  if a.binprm and a.arrivals:common.append('-DRT_OWNER_ARRIVAL_TRIPLET')
  if a.binprm_objects:
   common.append('-DRT_BINPRM_OBJECTS')
   layout_native += [f'-Drt_binprm_layout_{side}{i}=native_binprm_layout_{side}{i}' for side in ('old','new') for i in (1,2)]
  def lower(name,current):
   for stage,plugins,passes in record['lowering_stages']:
    target=work/(name+'-'+stage+'.bc');command(out,['opt-18',*['-load-pass-plugin='+str(work/'compiler'/(n+'.so')) for n in plugins],'-passes='+passes,current,'-o',target],name+'-'+stage,env=env);current=target
   return current
  def emit(name,current):
   target=work/(name+'-prepared.bc');command(out,['opt-18','-load-pass-plugin='+str(work/'prepare.so'),'-passes=ebpfos-component-elf,verify',current,'-o',target],name+'-prepare');packed(out/(name+'.ll.gz'),command(out,['llvm-dis-18',target,'-o','-'],name+'-ir'));command(out,['llc-18','-mtriple=bpf','-mcpu=v3','-filetype=obj',target,'-o',work/(name+'.o')],name+'-emit');packed(out/(name+'.o.gz'),(work/(name+'.o')).read_bytes())
  units=[];native=[]
  for name,path in [(n,ROOT/'runtime/link/compiled'/(n+'.c')) for n in ('load','program','execution','drain','link')+effect_units]+[('owner',HERE/'entry_set_runtime.c')]+([('generated',work/'generated.c'),(component+'-layout-storage',HERE/(component+'_layout_storage.c'))] if a.layout else []):
   command(out,[*common,'-emit-llvm','-c',path,'-o',work/(name+'.bc')],name+'-source');units.append(work/(name+'.bc'))
   command(out,[*common,'-DEBPFOS_LOAD_NATIVE_ORACLE','-Drt_runtime_owner=native_'+component+'_owner','-Drt_runtime_manager=native_'+component+'_manager',*layout_native,'-c',path,'-o',work/(name+'-native.o')],name+'-native');native.append(work/(name+'-native.o'))
  command(out,['llvm-link-18',*units,'-o',work/'manager.bc'],'assemble-manager');emit('manager',lower('manager',work/'manager.bc'))
  # Select one original function from the canonical native IR, without copying the image.
  if selected:
   command(out,[a.unit_tool,'--input',CANONICAL/'linked-ir.bc','--out',work/'native-selected','--select-function='+symbol],'linux-native-select')
   selected_units=list((work/'native-selected').glob('*.bc'));assert len(selected_units)==1
   packed(out/'linux-time-native-input.bc.gz',selected_units[0].read_bytes())
   command(out,[work/'export-abi',selected_units[0],work/'linux-time-native.bc'],'wheel-native-c-abi')
  else:command(out,['llvm-extract-18','--recursive','--func='+symbol,CANONICAL/'linked-ir.bc','-o',work/'linux-time-native.bc'],'linux-native-select')
  packed(out/'linux-time-native.bc.gz',(work/'linux-time-native.bc').read_bytes())
  command(out,['clang-18','-O2','-ffunction-sections','-fdata-sections','-c',work/'linux-time-native.bc','-o',work/'linux-time-native.o'],'linux-native');native.append(work/'linux-time-native.o')
  for v in (1,2):
   src=work/'source.bc'
   if v==2 and (not a.layout or selected):command(out,['opt-18','-passes=default<O3>,verify',src,'-o',work/'source2.bc'],'source2-optimize');src=work/'source2.bc'
   if v==2 and a.layout:src=work/'source2.bc'
   command(out,[work/'version',src,work/f'v{v}-source.bc',f'v{v}_'],f'v{v}-names');current=lower(f'v{v}',work/f'v{v}-source.bc');provider=current if selected else work/f'v{v}-source.bc';emit(f'v{v}',current)
   command(out,[*common,f'-DRT_TIME_VARIANT={v}',f'-DRT_'+component.upper()+f'_SOURCE=v{v}_'+symbol,'-emit-llvm','-c',HERE/(component+'_component.c'),'-o',work/f'entry{v}.bc'],f'entry{v}-source')
   current=lower(f'entry{v}',work/f'entry{v}.bc');command(out,[work/'imports',current,work/f'entry{v}-bound.bc',provider],f'entry{v}-imports');emit(f'entry{v}',work/f'entry{v}-bound.bc')
   command(out,[work/'elf-link',work/f'component{v}.o',work/f'v{v}.o',work/f'entry{v}.o'],f'link-component{v}');packed(out/f'component{v}.o.gz',(work/f'component{v}.o').read_bytes())
   command(out,[work/'contract',work/f'component{v}.o',entry,work/f'contract{v}.bin',work/f'contract{v}.json','--storage-type',(owned_type+'_v2' if a.layout and v==2 else owned_type),'--storage-type',hold_type,*(['--storage-schema',(owned_type+'_v2' if v==2 else owned_type)+'='+str(work/'schema.o')] if a.binprm and a.layout else [])],f'contract{v}')
   for extension in ('bin','json'):packed(out/f'contract{v}.{extension}.gz',(work/f'contract{v}.{extension}').read_bytes())
   command(out,[*common,'-DEBPFOS_LOAD_NATIVE_ORACLE',f'-DRT_TIME_VARIANT={v}','-DRT_'+component.upper()+'_SOURCE='+symbol,f'-Drt_{component}_entry=native_{component}_entry_{v}',f'-Drt_{component}_owned=native_{component}_owned',f'-Drt_{component}_hold=native_{component}_hold',f'-Drt_{component}_license=native_{component}_license_{v}',*layout_native,'-c',HERE/(component+'_component.c'),'-o',work/f'entry{v}-native.o'],f'entry{v}-native');native.append(work/f'entry{v}-native.o')
  command(out,['clang++-18','-O2','-Wall','-Wextra','-Werror','-static','-pthread','-Wl,--gc-sections','-I',HERE,*(['-I',work] if a.binprm else []),*(['-DRT_OWNER_EFFECTS'] if a.effects else []),*(['-DRT_OWNER_MIGRATION','-DRT_'+component.upper()+'_LAYOUT'] if a.layout else []),*(['-DRT_OWNER_ARRIVALS'] if a.arrivals else []),*(['-DRT_OWNER_ARRIVAL_TRIPLET'] if a.binprm and a.arrivals else []),*(['-DRT_BINPRM_OBJECTS'] if a.binprm_objects else []),*(['-DRT_'+component.upper()+'_LOAD_FAILURE'] if a.load_failure else []),*(['-DRT_'+component.upper()+'_PREPARED_ABORT'] if a.prepared_abort else []),*includes,HERE/(component+'_control.cpp'),*native,library,'-lelf','-lz','-lzstd','-o',work/'control'],'build-control')
  (work/'workload').write_bytes(retained_work_members(ROOT/'results/rt-vm-registered-direct-20261013-02',('workload',))['workload']);(work/'workload').chmod(0o755)
  image=a.kernel_build.resolve()/'arch/x86/boot/bzImage';packed(out/'context.json.gz',json.dumps(dict(libbpf=str(library),libbpf_sha256=hashlib.sha256(library.read_bytes()).hexdigest(),image=str(image),image_sha256=hashlib.sha256(image.read_bytes()).hexdigest(),compiler=record['compiler'],stages=record['lowering_stages'],unit=str((a.wheel_unit or a.prepared_image).resolve() if selected else a.unit.resolve()),source_sha256=hashlib.sha256(source).hexdigest(),native_source=str(CANONICAL/'linked-ir.bc'),native_selected_sha256=hashlib.sha256((work/'linux-time-native.bc').read_bytes()).hexdigest(),wheel=a.wheel,binprm=a.binprm,source_symbol=symbol,prepared_image=str(a.prepared_image) if selected else None,effects=a.effects,layout=a.layout,arrivals=a.arrivals,load_failure=a.load_failure,prepared_abort=a.prepared_abort,objects=3 if a.binprm_objects else 1,scope=('Original Linux exec argument-stack limit, exact BTF linux_binprm state and optional 408/416-byte owned containers, compiled registered-entry/migration owner under BusyBox work; no live Linux route.' if a.binprm else 'Original Linux timer-wheel scalar interface, private 16/24-byte owned layouts, BTF-generated copies and compiled migration/registration owner under BusyBox work; no live Linux route.' if a.wheel and a.layout else 'Original Linux timer-wheel index and bucket expiry, private retained state and compiled entry-registration owner under BusyBox work; no live Linux route.' if a.wheel else 'Original exported Linux time-record normalization, private 16/24-byte layouts, BTF-generated source relayout and copies, compiled migration/registration owner under BusyBox work; no live Linux route.' if a.layout else 'Original exported Linux time-record normalization, private retained 16-byte state, independent compiled owner and held whole-call switching under BusyBox work; no live Linux route.')),indent=2).encode())
  path=ROOT/'experiments/proto/archive/native-abi/percpu-gs-origin/run.py';spec=importlib.util.spec_from_file_location('transport',path);transport=importlib.util.module_from_spec(spec);spec.loader.exec_module(transport);packed(out/'transport.py.gz',path.read_bytes())
  for mode in ('native','compiled'):
   files={'control':work/'control','workload':work/'workload',**{f'component{v}.o':work/f'component{v}.o' for v in (1,2)},**{f'contract{v}.bin':work/f'contract{v}.bin' for v in (1,2)}}
   if mode=='compiled' or a.layout:files['manager.o']=work/'manager.o'
   launch=guest_launch(mode).replace('pcpu_block_update',symbol).replace('pcpu_alloc_noprof','ktime_get_ts64');transport.guest(out,work,image,files,launch,mode)
   assert gzip.decompress((out/mode/'control.rc.gz').read_bytes()).strip()==b'0',mode
   print(mode+' KVM complete',flush=True)
  for name in ('cases.csv','ownership.csv','held.csv','verdict.csv')+(('effects.csv','entries.csv') if a.effects else ())+(('migrations.csv',) if a.layout else ())+(('arrivals.csv','arrival-verdict.csv') if a.arrivals else ())+(('load-failures.csv','load-failure-verdict.csv') if a.load_failure else ())+(('prepared-aborts.csv','prepared-abort-verdict.csv') if a.prepared_abort else ())+(('objects.csv',) if a.binprm_objects else ()):assert (out/'native'/(name+'.gz')).read_bytes() and gzip.decompress((out/'native'/(name+'.gz')).read_bytes())==gzip.decompress((out/'compiled'/(name+'.gz')).read_bytes()),name
  with tarfile.open(out/'work.tar.gz','w:gz',compresslevel=6) as t:t.add(work,arcname='work')
  shutil.rmtree(work)
 except Exception:packed(out/'failure.log.gz',traceback.format_exc().encode());raise
if __name__=='__main__':main()
