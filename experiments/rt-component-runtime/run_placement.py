#!/usr/bin/env python3
"""Three admitted BusyBox functions with retained owned and original global state."""
import argparse, csv, gzip, hashlib, importlib.util, io, json, os, shlex, shutil, subprocess, tarfile, traceback
from pathlib import Path
from run_minmax import ROOT, HERE, CANONICAL, command, packed, restore_compiler, retained_work_members
from run_pcpu import guest_launch

MEMBERS = ('avg_vruntime', 'vruntime_eligible', 'place_entity')

def main():
 p=argparse.ArgumentParser(description=__doc__)
 p.add_argument('--out',required=True,type=Path)
 p.add_argument('--layout',action='store_true',help='Migrate contained placement state between 1216/1280-byte records')
 p.add_argument('--prepared-image',type=Path,default=ROOT/'.build/wk-whole-kernel/20261013T221458Z/prepared/linked.bc')
 p.add_argument('--unit-tool',type=Path,default=ROOT/'.build/wk-whole-kernel/20261013T221458Z/units')
 p.add_argument('--compiler-run',type=Path,default=ROOT/'results/rt-vm-registered-direct-20261013-02')
 p.add_argument('--kernel-build',type=Path,default=ROOT/'.build/p-busybox-open-20261014/image')
 a=p.parse_args();out=a.out.resolve();out.mkdir();work=out/'work';work.mkdir();link=ROOT/'tools/componentizer/component_link'
 try:
  runtime=('load','program','execution','drain','link','effects','execution_effects','program_effects','registered_entry')+(('migration','program_migration') if a.layout else ())
  paths=[Path(__file__),link/'test_shared_data.py',HERE/'placement_component.c',HERE/'placement_component.h',HERE/'placement_control.cpp',ROOT/'tools/ownership/btf_model.cpp',ROOT/'tools/ownership/btf_model.h',ROOT/'tools/ownership/test_btf_cpp.py',HERE/'time_transport.h',HERE/'entry_set_runtime.c',HERE/'entry_set_runtime.h',HERE/'run_minmax.py',HERE/'run_pcpu.py',*[ROOT/'runtime/link/compiled'/(n+s) for n in runtime for s in ('.h','.c') if (ROOT/'runtime/link/compiled'/(n+s)).exists()],ROOT/'runtime/link/compiled/execution_writer.h',ROOT/'runtime/link/compiled/registered_entry_writer.h',ROOT/'tools/componentizer/idioms/write_contract.cpp',*[link/n for n in ('export_abi.cpp','version_object.cpp','compiled_imports.cpp','unit_types.h','elf_prepare.cpp','elf_link.cpp','runtime_contract.cpp','context_object.cpp')]]
  if a.layout:paths += [HERE/n for n in ('placement_layout_types.h','placement_layout_schema.c','placement_layout_storage.c','placement_layout_control.h')]+[ROOT/'tools/componentizer/migrate/contained_graph.cpp']
  for path in paths:packed(out/(path.name+'.gz'),path.read_bytes())
  record=restore_compiler(a.compiler_run,work/'compiler');packed(out/'compiler-record.json.gz',json.dumps(record,indent=2).encode())
  flags=shlex.split(subprocess.check_output(['llvm-config-18','--cxxflags','--ldflags','--system-libs','--libs','core','passes','support','irreader','bitwriter','transformutils'],text=True))
  library=(a.kernel_build/'tools/bpf/resolve_btfids/libbpf/libbpf.a').resolve();includes=['-I',ROOT/'kernel/tools/lib','-I',ROOT/'kernel/tools/include']
  for name,source in [('version','version_object.cpp'),('export-abi','export_abi.cpp'),('imports','compiled_imports.cpp'),('context','context_object.cpp'),('prepare','elf_prepare.cpp')]:
   command(out,['clang++-18',*flags,'-std=c++17','-O2',*(['-fPIC','-shared'] if name=='prepare' else []),link/source,'-o',work/(name+'.so' if name=='prepare' else name)],'build-'+name)
  for name,source in [('elf-link','elf_link.cpp'),('contract','runtime_contract.cpp')]:command(out,['clang++-18',*flags,'-std=c++17','-O2','-fexceptions',*includes,link/source,ROOT/'tools/ownership/btf_model.cpp',library,'-lelf','-lz','-lzstd','-o',work/name],'build-'+name)
  command(out,['python3',link/'test_shared_data.py','--version',work/'version','--contract',work/'contract','--prepare',work/'prepare.so'],'host-shared-data')
  for label,image in [('source',a.prepared_image),('native',CANONICAL/'linked-ir.bc')]:
   with image.open('rb') as stream:command(out,[a.unit_tool,'--input','/proc/self/fd/'+str(stream.fileno()),'--out',work/(label+'-selected'),'--select-function='+','.join(MEMBERS)],label+'-select',pass_fds=(stream.fileno(),))
   units=sorted((work/(label+'-selected')).glob('*.bc'));assert len(units)==3
   command(out,['llvm-link-18',*units,'-o',work/(label+'-input.bc')],label+'-group')
   command(out,[work/'export-abi',work/(label+'-input.bc'),work/(label+'.bc')],label+'-c-abi')
   for name in (label+'-input.bc',label+'.bc'):packed(out/(name+'.gz'),(work/name).read_bytes())
   packed(out/(label+'-functions.tsv.gz'),(work/(label+'-selected/functions-0.tsv')).read_bytes())
  command(out,['clang++-18',*flags,'-std=c++17','-O2','-fexceptions',*includes,ROOT/'tools/componentizer/idioms/write_contract.cpp',library,'-lelf','-lz','-lzstd','-o',work/'write-contract'],'build-fixture-types')
  command(out,[work/'write-contract','--audit-only','--input',work/'source.bc','--out',work/'audit.bc','--report',work/'writes.tsv','--btf',CANONICAL/'vmlinux.btf','--header',work/'placement_types.h','--type','cfs_rq','--type','sched_entity'],'fixture-types')
  for name in ('placement_types.h','writes.tsv'):packed(out/(name+'.gz'),(work/name).read_bytes())
  if a.layout:
   command(out,['clang++-18',*flags,'-std=c++17','-O2','-fexceptions',*includes,ROOT/'tools/componentizer/migrate/contained_graph.cpp',ROOT/'tools/ownership/btf_model.cpp',library,'-lelf','-lz','-lzstd','-o',work/'contained-graph'],'build-contained-graph')
   command(out,['clang-18','-target','bpf','-O2','-g','-fshort-wchar','-funsigned-char','-I',HERE,'-I',work,'-c',HERE/'placement_layout_schema.c','-o',work/'schema.o'],'layout-schema')
   command(out,[work/'contained-graph',work/'schema.o','rt_placement_record',work/'schema.o','rt_placement_record_v2','placement_layout_types.h','reserved=0',work/'generated.c',work/'migration.json'],'generate-migration')
   for name in ('schema.o','generated.c','migration.json'):packed(out/(name+'.gz'),(work/name).read_bytes())
  env=dict(os.environ,EBPFOS_TYPE_BTF=str(CANONICAL/'vmlinux.btf'),EBPFOS_STATIC_CALL_BTF=str(CANONICAL/'vmlinux.btf'),EBPFOS_ASM_FILES_FEATURES=str(CANONICAL/'feature-bits.tsv'),P_X86_TABLE=str(CANONICAL/'p-source-table.tsv'))
  common=['clang-18','-O2','-g','-fshort-wchar','-funsigned-char','-fno-vectorize','-fno-slp-vectorize','-fno-eliminate-unused-debug-types','-I',HERE,'-I',work,'-I',ROOT/'kernel/tools/include/uapi','-DRT_OWNER_EFFECTS']
  layout_native=[]
  if a.layout:
   common+=['-DRT_OWNER_MIGRATION','-DRT_PLACEMENT_LAYOUT'];env['EBPFOS_TYPE_BTF']=str(work/'schema.o')
   layout_native=['-Drt_placement_layout_old=native_placement_layout_old','-Drt_placement_layout_new=native_placement_layout_new']
  def lower(name,current,type_btf=None):
   lowering_env=dict(env)
   if type_btf is not None:lowering_env["EBPFOS_TYPE_BTF"]=str(type_btf)
   for stage,plugins,passes in record['lowering_stages']:
    target=work/(name+'-'+stage+'.bc');command(out,['opt-18',*['-load-pass-plugin='+str(work/'compiler'/(n+'.so')) for n in plugins],'-passes='+passes,current,'-o',target],name+'-'+stage,env=lowering_env);current=target
   return current
  def emit(name,current):
   target=work/(name+'-prepared.bc');command(out,['opt-18','-load-pass-plugin='+str(work/'prepare.so'),'-passes=ebpfos-component-elf,verify',current,'-o',target],name+'-prepare')
   packed(out/(name+'.ll.gz'),command(out,['llvm-dis-18',target,'-o','-'],name+'-ir'));command(out,['llc-18','-mtriple=bpf','-mcpu=v3','-filetype=obj',target,'-o',work/(name+'.o')],name+'-emit');packed(out/(name+'.o.gz'),(work/(name+'.o')).read_bytes())
  units=[];native=[]
  for name,path in [(n,ROOT/'runtime/link/compiled'/(n+'.c')) for n in runtime]+[('owner',HERE/'entry_set_runtime.c')]+([('generated',work/'generated.c'),('layout-storage',HERE/'placement_layout_storage.c')] if a.layout else []):
   command(out,[*common,'-emit-llvm','-c',path,'-o',work/(name+'.bc')],name+'-source');units.append(work/(name+'.bc'))
   command(out,[*common,'-DEBPFOS_LOAD_NATIVE_ORACLE','-Drt_runtime_owner=native_placement_owner','-Drt_runtime_manager=native_placement_manager','-Drt_placement_hold=native_placement_hold',*layout_native,'-c',path,'-o',work/(name+'-native.o')],name+'-native');native.append(work/(name+'-native.o'))
  command(out,['llvm-link-18',*units,'-o',work/'manager.bc'],'assemble-manager');emit('manager',lower('manager',work/'manager.bc'))
  command(out,['clang-18','-O2','-ffunction-sections','-fdata-sections','-c',work/'native.bc','-o',work/'linux-native.o'],'linux-native');native.append(work/'linux-native.o')
  for v in (1,2):
   source=work/'source.bc'
   if v==2:command(out,['opt-18','-passes=default<O3>,verify',source,'-o',work/'source2.bc'],'v2-optimize');source=work/'source2.bc'
   command(out,[work/'version',source,work/f'v{v}-source.bc',f'v{v}_','--share-data'],f'v{v}-names');provider=lower(f'v{v}',work/f'v{v}-source.bc',CANONICAL/'vmlinux.btf');emit(f'v{v}',provider)
   command(out,[*common,f'-DRT_PLACEMENT_VARIANT={v}',f'-DRT_PLACEMENT_AVERAGE=v{v}_avg_vruntime',f'-DRT_PLACEMENT_ELIGIBLE=v{v}_vruntime_eligible',f'-DRT_PLACEMENT_PLACE=v{v}_place_entity','-DRT_PLACEMENT_SLICE=sysctl_sched_base_slice','-DRT_PLACEMENT_FEATURES=sysctl_sched_features','-emit-llvm','-c',HERE/'placement_component.c','-o',work/f'entry{v}.bc'],f'entry{v}-source')
   current=lower(f'entry{v}',work/f'entry{v}.bc');command(out,[work/'imports',current,work/f'entry{v}-bound.bc',provider],f'entry{v}-imports');emit(f'entry{v}',work/f'entry{v}-bound.bc')
   # Check the separately compiled symbol/prototype/type-version contracts
   # first. These members need the entry's checked scalar argument context;
   # retain their full bodies as static subprograms of that one program.
   command(out,[work/'elf-link',work/f'linked{v}.o',work/f'v{v}.o',work/f'entry{v}.o'],f'link-component{v}')
   command(out,['llvm-link-18',provider,work/f'entry{v}-bound.bc','-o',work/f'closure{v}.bc'],f'assemble-closure{v}')
   command(out,[work/'context',work/f'closure{v}.bc',work/f'private{v}.bc','rt_placement_entry','rt_placement_owned','rt_placement_hold','rt_placement_license','sysctl_sched_base_slice','sysctl_sched_features','rt_placement_layout_old','rt_placement_layout_new'],f'context-linkage{v}')
   command(out,['opt-18','-load-pass-plugin='+str(work/'compiler/subprograms.so'),'-passes=globaldce,ebpfos-component-subprograms,verify',work/f'private{v}.bc','-o',work/f'context{v}.bc'],f'context-subprograms{v}')
   emit(f'component{v}',work/f'context{v}.bc');command(out,['llvm-objdump-18','-dr',work/f'component{v}.o'],f'component{v}-disassembly')
   owned_type=('rt_placement_record_v2' if v==2 else 'rt_placement_record') if a.layout else 'rt_placement_storage'
   command(out,[work/'contract',work/f'component{v}.o','rt_placement_entry',work/f'contract{v}.bin',work/f'contract{v}.json','--storage-type',owned_type,'--storage-type','rt_placement_hold','--storage-section','all',*(['--storage-schema',owned_type+'='+str(work/'schema.o')] if a.layout else [])],f'contract{v}')
   for ext in ('bin','json'):packed(out/f'contract{v}.{ext}.gz',(work/f'contract{v}.{ext}').read_bytes())
   command(out,[*common,'-DEBPFOS_LOAD_NATIVE_ORACLE',f'-DRT_PLACEMENT_VARIANT={v}','-DRT_PLACEMENT_AVERAGE=avg_vruntime','-DRT_PLACEMENT_ELIGIBLE=vruntime_eligible','-DRT_PLACEMENT_PLACE=place_entity','-DRT_PLACEMENT_SLICE=sysctl_sched_base_slice','-DRT_PLACEMENT_FEATURES=sysctl_sched_features',f'-Drt_placement_entry=native_placement_entry_{v}','-Drt_placement_owned=native_placement_owned','-Drt_placement_hold=native_placement_hold',*layout_native,f'-Drt_placement_license=native_placement_license_{v}','-c',HERE/'placement_component.c','-o',work/f'entry{v}-native.o'],f'entry{v}-native');native.append(work/f'entry{v}-native.o')
  command(out,['clang++-18','-O2','-Wall','-Wextra','-Werror','-static','-pthread','-Wl,--gc-sections','-DRT_OWNER_EFFECTS',*(['-DRT_OWNER_MIGRATION','-DRT_PLACEMENT_LAYOUT'] if a.layout else []),'-I',HERE,'-I',work,'-I',ROOT/'kernel/tools/include/uapi',*includes,HERE/'placement_control.cpp',*native,library,'-lelf','-lz','-lzstd','-o',work/'control'],'build-control')
  (work/'workload').write_bytes(retained_work_members(ROOT/'results/rt-vm-registered-direct-20261013-02',('workload',))['workload']);(work/'workload').chmod(0o755)
  image=a.kernel_build.resolve()/'arch/x86/boot/bzImage'
  packed(out/'context.json.gz',json.dumps(dict(members=MEMBERS,compiler=record['compiler'],stages=record['lowering_stages'],image=str(image),image_sha256=hashlib.sha256(image.read_bytes()).hexdigest(),libbpf=str(library),libbpf_sha256=hashlib.sha256(library.read_bytes()).hexdigest(),layout=a.layout,scope='Three original Linux placement functions, retained private state, compiled C load/registration/switch under BusyBox; no live Linux route or new WK admission metric.'),indent=2).encode())
  path=ROOT/'experiments/proto/archive/native-abi/percpu-gs-origin/run.py';spec=importlib.util.spec_from_file_location('transport',path);transport=importlib.util.module_from_spec(spec);spec.loader.exec_module(transport);packed(out/'transport.py.gz',path.read_bytes())
  for mode in ('native','compiled'):
   files={'control':work/'control','workload':work/'workload',**{f'component{v}.o':work/f'component{v}.o' for v in (1,2)},**{f'contract{v}.bin':work/f'contract{v}.bin' for v in (1,2)}}
   if mode=='compiled' or a.layout:files['manager.o']=work/'manager.o'
   launch=guest_launch(mode).replace('pcpu_block_update','place_entity').replace('pcpu_alloc_noprof','vruntime_eligible')
   transport.guest(out,work,image,files,launch,mode)
   for name in ('control.rc','workload.rc'):assert gzip.decompress((out/mode/(name+'.gz')).read_bytes()).strip()==b'0',(mode,name)
   print(mode+' KVM complete',flush=True)
  for name in ('cases.csv','ownership.csv','held.csv','verdict.csv')+(('migrations.csv',) if a.layout else ()):assert gzip.decompress((out/'native'/(name+'.gz')).read_bytes())==gzip.decompress((out/'compiled'/(name+'.gz')).read_bytes()),name
  with tarfile.open(out/'work.tar.gz','w:gz',compresslevel=6) as archive:archive.add(work,arcname='work')
  shutil.rmtree(work)
 except Exception:packed(out/'failure.log.gz',traceback.format_exc().encode());raise
if __name__=='__main__':main()
