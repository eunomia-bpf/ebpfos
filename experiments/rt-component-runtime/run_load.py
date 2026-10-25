#!/usr/bin/env python3
"""Compile a C program loader and load the selected Linux component from it in KVM."""
import argparse,csv,gzip,hashlib,importlib.util,io,json,os,shlex,shutil,subprocess,tarfile,traceback
from pathlib import Path
from run_minmax import ROOT,HERE,CANONICAL,command,packed,restore_compiler,retained_blob,retained_work_members
from run_pcpu import guest_launch
def main():
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('--out',type=Path,required=True);p.add_argument('--references',action='store_true');p.add_argument('--effects',action='store_true');p.add_argument('--layout',action='store_true');p.add_argument('--vm',action='store_true');p.add_argument('--arrivals',action='store_true');p.add_argument('--storage',action='store_true');p.add_argument('--storage-unpinned',action='store_true');p.add_argument('--data-arrivals',action='store_true');p.add_argument('--unsafe-data-end',action='store_true');p.add_argument('--program-retention',action='store_true');p.add_argument('--unsafe-retention',action='store_true');p.add_argument('--registered-entry',action='store_true');p.add_argument('--unsafe-registered-entry',action='store_true');p.add_argument('--registered-arrivals',action='store_true');p.add_argument('--registered-direct',action='store_true');p.add_argument('--registered-storage',action='store_true');p.add_argument('--storage-rotation',action='store_true');p.add_argument('--runtime-handover',action='store_true');p.add_argument('--runtime-parking',action='store_true');p.add_argument('--parking-removal',action='store_true');p.add_argument('--parking-handover',action='store_true');p.add_argument('--owner-replies',action='store_true');p.add_argument('--owner-handover',action='store_true');p.add_argument('--owner-abort',action='store_true');p.add_argument('--owner-load-failure',action='store_true');p.add_argument('--owner-effects',action='store_true');p.add_argument('--owner-effect-removal',action='store_true');p.add_argument('--legacy-owner-replies',action='store_true');p.add_argument('--registered-handoff',action='store_true');p.add_argument('--unsafe-registered-arrivals',action='store_true');p.add_argument('--compiler-run',type=Path,default=ROOT/'results/rt-vm-registered-direct-20261013-02');p.add_argument('--component-run',type=Path);p.add_argument('--kernel-headers-build',type=Path,default=ROOT/'.build/v-container-kernel-check-20261012');p.add_argument('--kernel-build',type=Path,default=ROOT/'.build/p-native-source-prototypes-20261013/image');p.add_argument('--libbpf',type=Path,default=ROOT/'.build/sc-fixed-memory/source/tools/lib/bpf/libbpf.a');a=p.parse_args()
 if a.owner_effect_removal:a.owner_effects=True
 if a.owner_effects:a.owner_handover=True
 if a.owner_load_failure:a.owner_abort=True
 if a.owner_abort:a.owner_handover=True
 if a.owner_handover:a.owner_replies=True
 if a.legacy_owner_replies:a.owner_replies=True
 if a.owner_replies:a.parking_handover=True
 a.storage_writer_hold=a.parking_removal or a.parking_handover
 if a.storage_writer_hold:a.runtime_parking=True
 if a.runtime_parking:a.runtime_handover=True
 if a.runtime_handover:a.storage_rotation=True
 if a.storage_rotation:a.registered_storage=True
 if a.registered_storage:
  if a.data_arrivals or a.storage_unpinned:p.error("registered storage owns its input slots and retains data")
  a.vm=True;a.storage=True;a.registered_direct=True
 if a.registered_direct:
  if a.unsafe_registered_arrivals or a.unsafe_registered_entry:p.error("direct admission requires the compound production boundary")
  a.registered_arrivals=True
 if a.registered_handoff:
  if a.unsafe_registered_arrivals or a.unsafe_registered_entry or a.unsafe_retention:p.error("handoff runs complete positive lifecycle controls")
  a.registered_arrivals=True
 if a.unsafe_registered_arrivals:a.registered_arrivals=True
 if a.registered_arrivals:a.registered_entry=True
 if a.unsafe_registered_entry:a.registered_entry=True
 if a.registered_entry and not (a.vm and a.registered_direct):a.layout=True
 if a.registered_entry and a.arrivals:p.error("registered-entry trials own the spare execution slot")
 if a.unsafe_retention:a.program_retention=True
 if a.program_retention:a.layout=True
 if a.unsafe_data_end:a.data_arrivals=True
 if a.data_arrivals:
  if a.storage_unpinned:p.error('--data-arrivals retains storage until removal')
  a.vm=True;a.storage=True;a.arrivals=True
 if a.storage_unpinned:a.storage=True
 if a.storage and not a.vm:p.error('--storage currently requires --vm')
 if a.arrivals and not (a.layout or a.data_arrivals):p.error('--arrivals requires --layout or --data-arrivals')
 if a.vm:
  if a.layout:p.error('--vm uses the unchanged mm_struct layout')
  a.effects=True
 if a.layout:a.effects=True
 if a.effects:a.references=True
 out=a.out.resolve();out.mkdir();work=out/'work';work.mkdir();link=ROOT/'tools/componentizer/component_link'
 try:
  extra=[HERE/n for n in ('reference_fixture.h','reference_fixture.c','reference_control.cpp','reference_call.h','pcpu_reference_entry.c')] if a.references else []
  if a.registered_storage:extra.append(HERE/"registered_storage.h")
  if a.storage_rotation:extra.append(HERE/"storage_rotation.h")
  if a.storage_writer_hold:extra += [HERE/n for n in ("reference_storage_hold.h","reference_storage_hold.c")]
  if a.parking_removal:extra.append(HERE/"reference_removal_control.h")
  if a.parking_handover:extra.append(HERE/"parking_owner_control.h")
  if a.owner_replies:extra.append(HERE/"owner_reply_control.h")
  if a.owner_handover:extra.append(HERE/"owner_owner_control.h")
  if a.runtime_parking:extra += [HERE/n for n in ("reference_parking.h","reference_parking.c","reference_parking_control.h")]
  if a.runtime_handover:extra += [HERE/n for n in ("entry_set_runtime.h","entry_set_runtime.c","entry_set_runtime_control.h","reference_handover.h")]+[link/"runtime_contract.cpp"]
  if a.data_arrivals or a.registered_storage:extra += [ROOT/'runtime/link/compiled'/n for n in ('storage_arrivals.h','storage_arrivals.c')]
  if a.storage:extra += [ROOT/'runtime/link/compiled'/n for n in ('storage.h','storage.c')]
  if a.arrivals:extra += [ROOT/'runtime/link/compiled'/n for n in ('arrival.h','arrival.c','arrival_writer.h')]
  if a.vm:extra.append(HERE/'vm_reference_entry.c')
  if a.references:extra += [ROOT/'runtime/link/compiled'/n for n in ('program.h','program.c','execution.h','execution.c','execution_writer.h','drain.h','drain.c','link.c')]
  if a.effects:extra += [ROOT/'runtime/link/compiled'/n for n in ('program_effects.h','program_effects.c','effects.h','effects.c','execution_effects.c')]
  if a.layout:extra += [ROOT/'runtime/link/compiled'/n for n in ('program_migration.h','program_migration.c','migration.h','migration.c')]+[HERE/'layout_schema.c',HERE/'pcpu_native.c']+[ROOT/'tools/componentizer/migrate'/n for n in ('typed_migration.cpp','value_layout.h')]
  if a.registered_entry:extra += [ROOT/'runtime/link/compiled'/n for n in ('registered_entry.c','registered_entry.h','registered_entry_writer.h')]
  if a.registered_handoff:extra.append(HERE/'registered_handoff.h')
  if a.registered_arrivals:extra += [ROOT/'runtime/link/compiled'/n for n in ('registered_arrival.c','registered_arrival.h','arrival.c','arrival.h','arrival_writer.h')]
  if a.unsafe_registered_arrivals:extra.append(HERE/'registered_arrival_legacy.c')
  if a.unsafe_registered_entry:extra.append(HERE/'registered_entry_legacy.c')
  if a.unsafe_retention:extra.append(HERE/'program_migration_legacy.c')
  for path in [Path(__file__),HERE/'run_minmax.py',HERE/'run_pcpu.py',*[HERE/n for n in ('load_fixture.h','load_fixture.c','load_control.cpp','pcpu_load_entry.c','pcpu_types.h')],
    ROOT/'runtime/link/compiled/load.c',ROOT/'runtime/link/compiled/load.h',ROOT/'runtime/link/compiled/link.h',link/'compiled_imports.cpp',link/'unit_types.h',link/'elf_prepare.cpp',link/'elf_link.cpp',ROOT/'tools/ownership/btf_model.cpp',ROOT/'tools/ownership/btf_model.h',*extra]:
   packed(out/(path.name+'.gz'),path.read_bytes())
  record=restore_compiler(a.compiler_run.resolve(),work/'compiler');packed(out/'compiler-record.json.gz',json.dumps(record,indent=2).encode())
  flags=shlex.split(subprocess.check_output(['llvm-config-18','--cxxflags','--ldflags','--system-libs','--libs','core','passes','support','irreader','bitwriter','transformutils'],text=True))
  library=a.libbpf.resolve();includes=['-I',ROOT/'kernel/tools/lib','-I',ROOT/'kernel/tools/include']
  for name,path in [('prepare',link/'elf_prepare.cpp'),('imports',link/'compiled_imports.cpp')]:
   command(out,['clang++-18',*flags,'-std=c++17','-O2',*(['-fPIC','-shared'] if name=='prepare' else []),path,'-o',work/(name+'.so' if name=='prepare' else name)],'build-'+name)
  command(out,['clang++-18',*flags,'-std=c++17','-O2','-fexceptions',*includes,link/'elf_link.cpp',ROOT/'tools/ownership/btf_model.cpp',library,'-lelf','-lz','-lzstd','-o',work/'elf-link'],'build-link')
  # Read only the selected provider, oracle, contracts and workload from a
  # recent retained run. Shared cleanup may have removed their original root.
  prepared=a.component_run.resolve() if a.component_run else ROOT/('results/rt-vm-registered-direct-20261013-02' if a.vm else 'results/rt-pcpu-registered-direct-20261013-01')
  wanted=['v1.o','v1-named.bc','v1-native.o','contract.bin','workload']
  if a.layout or a.vm:wanted += ['v2.o','v2-named.bc','v2-native.o']
  if a.layout:wanted += ['contract1.bin','contract2.bin']
  retained=retained_work_members(prepared,wanted)
  for name,blob in retained.items():(work/name).write_bytes(blob)
  env=dict(os.environ,EBPFOS_TYPE_BTF=str(a.kernel_build.resolve()/'vmlinux'),EBPFOS_STATIC_CALL_BTF=str(CANONICAL/'vmlinux.btf'),
   EBPFOS_ASM_FILES_FEATURES=str(CANONICAL/'feature-bits.tsv'),P_X86_TABLE=str(CANONICAL/'p-source-table.tsv'))
  common=['clang-18','-O2','-g','-fshort-wchar','-funsigned-char','-fno-vectorize','-fno-slp-vectorize','-fno-eliminate-unused-debug-types','-I',HERE,'-I',ROOT/'kernel/tools/include/uapi']
  if a.registered_storage:common.append("-DRT_REGISTERED_STORAGE")
  if a.storage_rotation:common.append("-DRT_STORAGE_ROTATION")
  if a.runtime_handover:common.append("-DRT_VM_MANAGER_HANDOVER")
  if a.runtime_parking:common.append("-DRT_RUNTIME_PARKING")
  if a.storage_writer_hold:common += ["-DRT_STORAGE_WRITER_HOLD","-DEBPFOS_TEST_STORAGE_WRITER_HOLD"]
  if a.parking_removal:common.append("-DRT_PARKING_REMOVAL")
  if a.parking_handover:common.append("-DRT_PARKING_HANDOVER")
  if a.owner_replies:common.append("-DRT_OWNER_REPLY_TEST")
  if a.owner_handover:common.append("-DRT_OWNER_HANDOVER")
  if a.owner_abort:common.append("-DRT_OWNER_ABORT")
  if a.owner_load_failure:common.append("-DRT_OWNER_LOAD_FAILURE")
  if a.owner_effects:common.append("-DRT_OWNER_EFFECTS")
  if a.owner_effect_removal:common.append("-DRT_OWNER_EFFECT_REMOVAL")
  if a.legacy_owner_replies:common.append("-DRT_LEGACY_OWNER_REPLY")
  if a.registered_handoff:common.append('-DRT_REGISTERED_HANDOFF')
  if a.registered_arrivals:common.append('-DRT_REGISTERED_ARRIVALS')
  if a.unsafe_registered_arrivals:common.append('-DRT_UNSAFE_REGISTERED_ARRIVALS')
  if a.registered_entry:
   common += ['-DRT_REGISTERED_ENTRY','-DRT_REFERENCE_HOLD_DELAY']
   common += ['-DRT_REGISTERED_DIRECT'] if a.registered_direct else ['-DEBPFOS_TEST_REGISTERED_ENTRY_HOLD']
  if a.unsafe_registered_entry:common.append('-DRT_UNSAFE_REGISTERED_ENTRY')
  if a.program_retention:common += ['-DRT_PROGRAM_RETENTION','-DEBPFOS_TEST_MIGRATION_RETENTION_HOLD']
  if a.unsafe_retention:common.append('-DRT_PROGRAM_UNSAFE_RETENTION')
  if a.effects:common.append('-DRT_REFERENCE_EFFECTS')
  if a.arrivals:common.append('-DRT_REFERENCE_ARRIVALS')
  if a.data_arrivals:common.append('-DRT_REFERENCE_DATA_ARRIVALS')
  if a.unsafe_data_end:common.append('-DRT_REFERENCE_UNSAFE_DATA_END')
  if a.storage:common.append('-DRT_REFERENCE_STORAGE')
  if a.storage_unpinned:common.append('-DRT_REFERENCE_UNPINNED')
  if a.vm:common.append('-DRT_REFERENCE_VM')
  kernel_common=common.copy()
  uapi_index=kernel_common.index(ROOT/'kernel/tools/include/uapi');del kernel_common[uapi_index-1:uapi_index+1]
  kernel_flags=[]
  if a.vm:
   build=a.kernel_headers_build.resolve();headers=ROOT/'kernel'
   kernel_flags=['-D__KERNEL__','-DMODULE','-DKBUILD_MODNAME="rt_vm_reference"','-include',headers/'include/linux/kconfig.h','-include',headers/'include/linux/compiler_types.h']
   for path in (headers/'arch/x86/include',build/'arch/x86/include/generated',headers/'include',build/'include',headers/'arch/x86/include/uapi',build/'arch/x86/include/generated/uapi',headers/'include/uapi',build/'include/generated/uapi'):kernel_flags+=['-I',path]
  if a.layout:
   common.append('-DRT_REFERENCE_LAYOUT')
   command(out,['clang-18','-target','bpf','-O2','-g','-I',HERE,'-DRT_LAYOUT_PCPU','-DRT_LAYOUT_TYPES_HEADER="pcpu_types.h"','-c',HERE/'layout_schema.c','-o',work/'schema.o'],'schema')
   command(out,['clang++-18',*flags,'-std=c++17','-O2','-fexceptions',*includes,ROOT/'tools/componentizer/migrate/typed_migration.cpp',ROOT/'tools/ownership/btf_model.cpp',library,'-lelf','-lz','-lzstd','-o',work/'typed-migration'],'build-migration')
   command(out,[work/'typed-migration',work/'schema.o','pcpu_block_md',work/'schema.o','pcpu_block_md_v2','pcpu_types.h','reserved=0',work/'generated.c',work/'migration.json'],'generate-migration')
   for name in ('schema.o','generated.c','migration.json'):packed(out/(name+'.gz'),(work/name).read_bytes())
   env['EBPFOS_TYPE_BTF']=str(work/'schema.o')
  def lower(name,current):
   for stage,plugins,passes in record['lowering_stages']:
    target=work/(name+'-'+stage+'.bc');command(out,['opt-18',*['-load-pass-plugin='+str(work/'compiler'/(n+'.so')) for n in plugins],'-passes='+passes,current,'-o',target],name+'-'+stage,env=env);current=target
   return current
  def emit(name,current):
   target=work/(name+'-prepared.bc');command(out,['opt-18','-load-pass-plugin='+str(work/'prepare.so'),'-passes=ebpfos-component-elf,verify',current,'-o',target],name+'-prepare')
   packed(out/(name+'.ll.gz'),command(out,['llvm-dis-18',target,'-o','-'],name+'-ir'));command(out,['llc-18','-mtriple=bpf','-mcpu=v3','-filetype=obj',target,'-o',work/(name+'.o')],name+'-emit');packed(out/(name+'.o.gz'),(work/(name+'.o')).read_bytes())
  variants=(1,2) if a.references else (0,)
  for variant in variants:
   name='entry'+(str(variant) if variant else '');component='component'+(str(variant) if variant else '')
   source=HERE/('vm_reference_entry.c' if a.vm else ('pcpu_reference_entry.c' if a.references else 'pcpu_load_entry.c'))
   if a.vm:
    preprocessed=command(out,[*kernel_common,*kernel_flags,f'-DRT_VM_SOURCE=v{variant}_vm_stat_account',f'-DRT_REFERENCE_VARIANT={variant}','-E',source],name+'-preprocess');packed(out/(name+'.i.gz'),preprocessed);(work/(name+'.i')).write_bytes(preprocessed)
    command(out,[*common,'-x','c','-emit-llvm','-c',work/(name+'.i'),'-o',work/(name+'.bc')],name+'-source')
   else:command(out,[*common,'-DRT_PCPU_SOURCE=v1_pcpu_block_update',f'-DRT_REFERENCE_VARIANT={variant}','-emit-llvm','-c',source,'-o',work/(name+'.bc')],name+'-source')
   provider='v'+str(variant) if a.layout or a.vm else 'v1'
   current=lower(name,work/(name+'.bc'));bound=work/(name+'-bound.bc');command(out,[work/'imports',current,bound,work/(provider+'-named.bc')],name+'-imports');emit(name,bound)
   command(out,[work/'elf-link',work/(component+'.o'),work/(provider+'.o'),work/(name+'.o')],'link-'+component);packed(out/(component+'.o.gz'),(work/(component+'.o')).read_bytes())
  units=[];native=[]
  sources=[('load',ROOT/'runtime/link/compiled/load.c'),('fixture',HERE/('reference_fixture.c' if a.references else 'load_fixture.c'))]
  if a.data_arrivals or a.registered_storage:sources += [('storage_arrivals',ROOT/'runtime/link/compiled/storage_arrivals.c')]
  if a.storage:sources += [('storage',ROOT/'runtime/link/compiled/storage.c')]
  if a.arrivals:sources += [('arrival',ROOT/'runtime/link/compiled/arrival.c')]
  if a.references:sources += [(name,ROOT/'runtime/link/compiled'/(name+'.c')) for name in ('program','link','drain','execution')]
  if a.effects:sources += [(name,ROOT/'runtime/link/compiled'/(name+'.c')) for name in ('program_effects','effects','execution_effects')]
  if a.registered_arrivals:sources += [('registered_arrival',HERE/'registered_arrival_legacy.c' if a.unsafe_registered_arrivals else ROOT/'runtime/link/compiled/registered_arrival.c'),('arrival',ROOT/'runtime/link/compiled/arrival.c')]
  if a.registered_entry:sources += [('registered_entry',HERE/'registered_entry_legacy.c' if a.unsafe_registered_entry else ROOT/'runtime/link/compiled/registered_entry.c')]
  if a.layout:sources += [(name,HERE/'program_migration_legacy.c' if name=='program_migration' and a.unsafe_retention else ROOT/'runtime/link/compiled'/(name+'.c')) for name in ('program_migration','migration')]+[('generated',work/'generated.c')]
  rename=['-Drt_reference_data=native_reference_data','-Drt_reference_manager=native_reference_manager'] if a.references else ['-Drt_load_data=native_load_data','-Drt_load_manager=native_load_manager']
  if a.storage_writer_hold:sources.append(("storage_hold",HERE/"reference_storage_hold.c"));rename += ["-Drt_storage_hold=native_storage_hold"]
  if a.runtime_handover:rename+=['-Drt_runtime_hold=native_runtime_hold']
  if a.registered_entry:rename+=['-Drt_registered_hold=native_registered_hold']
  if a.program_retention:rename+=['-Drt_program_hold=native_program_hold']
  if a.layout:rename+=['-Drt_reference_owned=native_reference_owned','-Drt_reference_owned_v2=native_reference_owned_v2']
  for name,path in sources:
   command(out,[*common,'-emit-llvm','-c',path,'-o',work/(name+'.bc')],name+'-source');units.append(work/(name+'.bc'))
   command(out,[*common,'-DEBPFOS_LOAD_NATIVE_ORACLE',*rename,'-c',path,'-o',work/(name+'-native.o')],name+'-native');native.append(work/(name+'-native.o'))
  manager='manager' if a.references else 'loader'
  current=work/(manager+'.bc');command(out,['llvm-link-18',*units,'-o',current],'assemble-'+manager);emit(manager,lower(manager,current))
  if a.runtime_handover:
   (work/'manager1.o').write_bytes((work/'manager.o').read_bytes())
   command(out,[*common,'-DRT_RUNTIME_VARIANT=2','-emit-llvm','-c',HERE/'reference_fixture.c','-o',work/'fixture2.bc'],'fixture2-source')
   second_rename=[n for n in rename if not n.startswith('-Drt_reference_manager=')]+['-Drt_reference_manager=native_reference_manager_2','-Drt_reference_license=native_reference_license_2']
   command(out,[*common,'-DRT_RUNTIME_VARIANT=2','-DEBPFOS_LOAD_NATIVE_ORACLE',*second_rename,'-c',HERE/'reference_fixture.c','-o',work/'fixture2-native.o'],'fixture2-native');native.append(work/'fixture2-native.o')
   command(out,['llvm-link-18',*[p for p in units if p.name!='fixture.bc'],work/'fixture2.bc','-o',work/'manager2.bc'],'assemble-manager2');emit('manager2',lower('manager2',work/'manager2.bc'))
   owner_bc=[work/(name+'.bc') for name in (('load','program','execution','drain','link','program_effects','effects','execution_effects','registered_entry') if a.owner_effects else ('load','program','execution','drain','link'))]
   command(out,[*common,'-emit-llvm','-c',HERE/'entry_set_runtime.c','-o',work/'runtime-owner-fixture.bc'],'runtime-owner-source');owner_bc.append(work/'runtime-owner-fixture.bc')
   command(out,[*common,'-DEBPFOS_LOAD_NATIVE_ORACLE','-Drt_runtime_owner=native_runtime_owner','-Drt_runtime_manager=native_runtime_manager','-Drt_owner_reply_hold=native_runtime_reply_hold','-c',HERE/'entry_set_runtime.c','-o',work/'runtime-owner-native.o'],'runtime-owner-native');native.append(work/'runtime-owner-native.o')
   command(out,['llvm-link-18',*owner_bc,'-o',work/'runtime-owner.bc'],'assemble-runtime-owner');emit('runtime-owner',lower('runtime-owner',work/'runtime-owner.bc'))
   command(out,['clang++-18',*flags,'-std=c++17','-O2','-fexceptions',*includes,link/'runtime_contract.cpp',ROOT/'tools/ownership/btf_model.cpp',library,'-lelf','-lz','-lzstd','-o',work/'runtime-contract'],'build-runtime-contract')
   for version in (1,2):
    command(out,[work/'runtime-contract',work/f'manager{version}.o','rt_reference_manager',work/f'runtime-contract{version}.bin',work/f'runtime-contract{version}.json','--storage-type','rt_reference_data','--storage-type','rt_runtime_hold',*(['--storage-type','rt_storage_hold'] if a.storage_writer_hold else [])],f'runtime-contract{version}')
    for extension in ('bin','json'):packed(out/f'runtime-contract{version}.{extension}.gz',(work/f'runtime-contract{version}.{extension}').read_bytes())
  if a.runtime_parking:
   command(out,[*common,'-emit-llvm','-c',HERE/'reference_parking.c','-o',work/'parking-fixture.bc'],'parking-source')
   command(out,[*common,'-DEBPFOS_LOAD_NATIVE_ORACLE','-Drt_reference_data=native_reference_data','-Drt_reference_park=native_reference_park','-c',HERE/'reference_parking.c','-o',work/'parking-native.o'],'parking-native');native.append(work/'parking-native.o')
   command(out,['llvm-link-18',work/'parking-fixture.bc',*[work/(n+'.bc') for n in ('storage_arrivals','storage','drain','load')],*([work/'storage_hold.bc'] if a.storage_writer_hold else []),'-o',work/'parking.bc'],'assemble-parking');emit('parking',lower('parking',work/'parking.bc'))
   command(out,[work/'runtime-contract',work/'parking.o','rt_reference_park',work/'parking-contract.bin',work/'parking-contract.json','--storage-type','rt_reference_data',*(['--storage-type','rt_storage_hold'] if a.storage_writer_hold else [])],'parking-contract')
   for extension in ('bin','json'):packed(out/f'parking-contract.{extension}.gz',(work/f'parking-contract.{extension}').read_bytes())
   shared=json.loads(json.loads((work/'parking-contract.json').read_text())['type_versions'])['rt_reference_data']
   for version in (1,2):
    actual=json.loads(json.loads((work/f'runtime-contract{version}.json').read_text())['type_versions'])['rt_reference_data']
    if shared!=actual:raise RuntimeError('parking entry and runtime have incompatible shared storage')
  if a.parking_handover:
   command(out,[*common,'-DEBPFOS_LOAD_NATIVE_ORACLE','-Drt_runtime_owner=native_parking_owner','-Drt_runtime_manager=native_parking_manager','-Drt_runtime_license=native_parking_owner_license','-Drt_owner_reply_hold=native_parking_reply_hold','-c',HERE/'entry_set_runtime.c','-o',work/'parking-owner-native.o'],'parking-owner-native');native.append(work/'parking-owner-native.o')
   (work/'parking1.o').write_bytes((work/'parking.o').read_bytes())
   for extension in ('bin','json'):(work/f'parking-contract1.{extension}').write_bytes((work/f'parking-contract.{extension}').read_bytes())
   command(out,[*common,'-DRT_PARKING_VARIANT=2','-emit-llvm','-c',HERE/'reference_parking.c','-o',work/'parking-fixture2.bc'],'parking2-source')
   command(out,[*common,'-DRT_PARKING_VARIANT=2','-DEBPFOS_LOAD_NATIVE_ORACLE','-Drt_reference_data=native_reference_data','-Drt_reference_park=native_reference_park_2','-Drt_parking_license=native_parking_license_2','-c',HERE/'reference_parking.c','-o',work/'parking2-native.o'],'parking2-native');native.append(work/'parking2-native.o')
   command(out,['llvm-link-18',work/'parking-fixture2.bc',*[work/(n+'.bc') for n in ('storage_arrivals','storage','drain','load','storage_hold')],'-o',work/'parking2.bc'],'assemble-parking2');emit('parking2',lower('parking2',work/'parking2.bc'))
   command(out,[work/'runtime-contract',work/'parking2.o','rt_reference_park',work/'parking-contract2.bin',work/'parking-contract2.json','--storage-type','rt_reference_data','--storage-type','rt_storage_hold'],'parking-contract2')
   for version in (1,2):
    for extension in ('bin','json'):packed(out/f'parking-contract{version}.{extension}.gz',(work/f'parking-contract{version}.{extension}').read_bytes())
  if a.owner_handover:
   (work/'owner1.o').write_bytes((work/'runtime-owner.o').read_bytes())
   command(out,[*common,'-DRT_OWNER_VARIANT=2','-emit-llvm','-c',HERE/'entry_set_runtime.c','-o',work/'owner2-fixture.bc'],'owner2-source')
   command(out,['llvm-link-18',*[work/(n+'.bc') for n in (('load','program','execution','drain','link','program_effects','effects','execution_effects','registered_entry') if a.owner_effects else ('load','program','execution','drain','link'))],work/'owner2-fixture.bc','-o',work/'owner2.bc'],'assemble-owner2');emit('owner2',lower('owner2',work/'owner2.bc'))
   command(out,[*common,'-DEBPFOS_LOAD_NATIVE_ORACLE','-DRT_OWNER_VARIANT=2','-Drt_runtime_owner=native_parking_owner','-Drt_runtime_manager=native_parking_manager_2','-Drt_runtime_license=native_parking_owner_license_2','-Drt_owner_reply_hold=native_parking_reply_hold','-c',HERE/'entry_set_runtime.c','-o',work/'owner2-native.o'],'owner2-native');native.append(work/'owner2-native.o')
   command(out,[*common,'-DEBPFOS_LOAD_NATIVE_ORACLE','-Drt_runtime_owner=native_outer_owner','-Drt_runtime_manager=native_outer_manager','-Drt_runtime_license=native_outer_owner_license','-Drt_owner_reply_hold=native_outer_reply_hold','-c',HERE/'entry_set_runtime.c','-o',work/'outer-native.o'],'outer-native');native.append(work/'outer-native.o')
   for version in (1,2):
    command(out,[work/'runtime-contract',work/f'owner{version}.o','rt_runtime_manager',work/f'owner-contract{version}.bin',work/f'owner-contract{version}.json','--storage-type','rt_runtime_owner','--storage-type','rt_owner_reply_hold'],f'owner-contract{version}')
    for extension in ('bin','json'):packed(out/f'owner-contract{version}.{extension}.gz',(work/f'owner-contract{version}.{extension}').read_bytes())
  if a.references:
   for variant in (1,2):
    target=work/f'native-worker-{variant}.o'
    command(out,[*(kernel_common if a.vm else common),*kernel_flags,'-DEBPFOS_LOAD_NATIVE_ORACLE',f'-DRT_REFERENCE_VARIANT={variant}',*([f'-DRT_VM_SOURCE=v{variant}_vm_stat_account','-Drt_vm_reference_owned=native_vm_reference_owned'] if a.vm else []),f'-D{"rt_vm_reference" if a.vm else "rt_pcpu_reference"}=native_reference_worker_{variant}',
     '-Drt_reference_hold=native_reference_hold','-Drt_reference_owned=native_reference_owned',*(['-Drt_reference_owned_v2=native_reference_owned_v2'] if a.layout else []),f'-Drt_reference_entry_license=native_entry_license_{variant}',
     '-c',HERE/('vm_reference_entry.c' if a.vm else 'pcpu_reference_entry.c'),'-o',target],f'native-worker-{variant}');native.append(target)
  if a.vm:native.append(work/'v2-native.o')
  if a.layout:
   command(out,[*common,'-c',HERE/'pcpu_native.c','-o',work/'oracle.o'],'native-layout-oracle');native += [work/'oracle.o',work/'v2-native.o']
  command(out,['clang++-18','-O2','-Wall','-Wextra','-Werror','-static','-pthread',*(['-DRT_REFERENCE_DATA_ARRIVALS'] if a.data_arrivals else []),*(['-DRT_REFERENCE_UNSAFE_DATA_END'] if a.unsafe_data_end else []),*(['-DRT_REFERENCE_STORAGE'] if a.storage else []),*(['-DRT_REFERENCE_UNPINNED'] if a.storage_unpinned else []),*(['-DRT_REFERENCE_ARRIVALS'] if a.arrivals else []),*(['-DRT_REFERENCE_EFFECTS'] if a.effects else []),*(['-DRT_REFERENCE_LAYOUT'] if a.layout else []),*(['-DRT_REGISTERED_ARRIVALS'] if a.registered_arrivals else []),*(['-DRT_REGISTERED_DIRECT'] if a.registered_direct else []),*(['-DRT_REGISTERED_STORAGE'] if a.registered_storage else []),*(['-DRT_STORAGE_ROTATION'] if a.storage_rotation else []),*(['-DRT_VM_MANAGER_HANDOVER'] if a.runtime_handover else []),*(['-DRT_RUNTIME_PARKING'] if a.runtime_parking else []),*(['-DRT_STORAGE_WRITER_HOLD'] if a.storage_writer_hold else []),*(['-DRT_PARKING_REMOVAL'] if a.parking_removal else []),*(['-DRT_PARKING_HANDOVER'] if a.parking_handover else []),*(['-DRT_OWNER_REPLY_TEST'] if a.owner_replies else []),*(['-DRT_OWNER_HANDOVER'] if a.owner_handover else []),*(['-DRT_OWNER_ABORT'] if a.owner_abort else []),*(['-DRT_OWNER_LOAD_FAILURE'] if a.owner_load_failure else []),*(['-DRT_OWNER_EFFECTS'] if a.owner_effects else []),*(['-DRT_OWNER_EFFECT_REMOVAL'] if a.owner_effect_removal else []),*(['-DRT_LEGACY_OWNER_REPLY'] if a.legacy_owner_replies else []),*(['-DRT_REGISTERED_HANDOFF'] if a.registered_handoff else []),*(['-DRT_UNSAFE_REGISTERED_ARRIVALS'] if a.unsafe_registered_arrivals else []),*(['-DRT_REGISTERED_ENTRY'] if a.registered_entry else []),*(['-DRT_UNSAFE_REGISTERED_ENTRY'] if a.unsafe_registered_entry else []),*(['-DRT_PROGRAM_RETENTION'] if a.program_retention else []),*(['-DRT_PROGRAM_UNSAFE_RETENTION'] if a.unsafe_retention else []),*(['-DRT_REFERENCE_VM'] if a.vm else []),'-I',HERE,*includes,HERE/('reference_control.cpp' if a.references else 'load_control.cpp'),*native,work/'v1-native.o',library,'-lelf','-lz','-lzstd','-o',work/'control'],'build-control')
  workload=retained['workload']
  if not a.registered_handoff:workload=workload.replace(b'"$i" -le 130',b'"$i" -le 128')
  if a.registered_handoff:
   workload=workload.replace(b'"$i" -le 128',b'"$i" -le 130')
   packed(out/'handoff-workload.gz',workload)
  (work/'workload').write_bytes(workload)
  image=a.kernel_build.resolve()/'arch/x86/boot/bzImage'
  scope='Compiled C reference publication/removal; real held allocator entry; shared private owned state; bootstrap ELF/BTF preparation; no live Linux route.' if a.references else 'Compiled C program load/close; bootstrap ELF/BTF preparation; independent private allocator program instances; no live route.'
  if a.effects:scope='Compiled C loaded-reference/effect publication, rollback and removal; real held allocator entry; private owned state and two typed runtime exports; bootstrap ELF/BTF preparation; no live Linux route.'
  if a.layout:scope='Independently loaded C allocator versions; compiled reference/migration/effect policy; generated 32-to-40-byte BTF migration and inverse; actual held old syscall and owned map state; bootstrap ELF/BTF/map preparation; no live Linux route.'
  if a.vm:scope='Independently loaded original Linux mapping-accounting versions; compiled reference/effect/quiescence policy; shared private full mm_struct; actual held old syscalls under BusyBox workload; bootstrap ELF/BTF/maps; no live Linux route.'
  if a.arrivals:scope+=' Accepted layout-independent scalar operations remain in stable records until bound dispatch; no source continuation transfer.'
  if a.storage:scope+=' Runtime-owned map reference preserves completed accounting after all component programs and bootstrap map descriptors close; compatible absent-domain activation.'
  if a.data_arrivals:scope+=' Object-bound acceptance and complete execution/arrival inspection protect data removal through absent-code intervals.'
  packed(out/'context.json.gz',json.dumps(dict(image=str(image),image_sha256=hashlib.sha256(image.read_bytes()).hexdigest(),compiler=record['compiler'],compiler_run=str(a.compiler_run.resolve()),component_run=str(prepared),stages=record['lowering_stages'],libbpf=str(library),libbpf_sha256=hashlib.sha256(library.read_bytes()).hexdigest(),owner_effect_removal=a.owner_effect_removal,owner_effects=a.owner_effects,owner_load_failure=a.owner_load_failure,owner_abort=a.owner_abort,owner_handover=a.owner_handover,owner_replies=a.owner_replies,legacy_owner_replies=a.legacy_owner_replies,parking_handover=a.parking_handover,parking_removal=a.parking_removal,runtime_parking=a.runtime_parking,runtime_handover=a.runtime_handover,storage_rotation=a.storage_rotation,registered_storage=a.registered_storage,registered_direct=a.registered_direct,kernel_headers_build=str(a.kernel_headers_build.resolve()) if a.vm else None,registered_handoff=a.registered_handoff,registered_arrivals=a.registered_arrivals,unsafe_registered_arrivals=a.unsafe_registered_arrivals,registered_entry=a.registered_entry,unsafe_registered_entry=a.unsafe_registered_entry,program_retention=a.program_retention,unsafe_retention=a.unsafe_retention,references=a.references,effects=a.effects,layout=a.layout,vm=a.vm,arrivals=a.arrivals,storage=a.storage,storage_unpinned=a.storage_unpinned,data_arrivals=a.data_arrivals,unsafe_data_end=a.unsafe_data_end,scope=scope),indent=2).encode())
  path=ROOT/'experiments/proto/archive/native-abi/percpu-gs-origin/run.py';packed(out/'transport.py.gz',path.read_bytes());spec=importlib.util.spec_from_file_location('transport',path);transport=importlib.util.module_from_spec(spec);spec.loader.exec_module(transport)
  for mode in ('native','compiled'):
   files={'control':work/'control','workload':work/'workload',**{f'component{v if v else ""}.o':work/f'component{v if v else ""}.o' for v in variants}}
   if a.runtime_handover:
    files.update({f'manager{version}.o':work/f'manager{version}.o' for version in (1,2)});files.update({f'runtime-contract{version}.bin':work/f'runtime-contract{version}.bin' for version in (1,2)})
    if mode=='compiled':files['runtime-owner.o']=work/'runtime-owner.o'
   if a.runtime_parking and mode=='compiled':files['parking.o']=work/'parking.o'
   if a.parking_handover:
    files.update({f'parking{version}.o':work/f'parking{version}.o' for version in (1,2)});files.update({f'parking-contract{version}.bin':work/f'parking-contract{version}.bin' for version in (1,2)})
   if a.owner_handover:
    files.update({f'owner{version}.o':work/f'owner{version}.o' for version in (1,2)});files.update({f'owner-contract{version}.bin':work/f'owner-contract{version}.bin' for version in (1,2)})
   if a.references:files['contract.bin']=work/'contract.bin'
   if a.layout:files.update({f'contract{variant}.bin':work/f'contract{variant}.bin' for variant in (1,2)})
   if mode=='compiled':files[manager+'.o']=work/(manager+'.o')
   launch=guest_launch(mode)
   if a.vm:launch=launch.replace('pcpu_block_update','vm_stat_account').replace('pcpu_alloc_noprof','do_mmap')
   transport.guest(out,work,image,files,launch,mode)
   expected=b'12' if a.unsafe_retention or a.unsafe_registered_entry or a.unsafe_registered_arrivals else b'0'
   if gzip.decompress((out/mode/'control.rc.gz').read_bytes()).strip()!=expected:raise RuntimeError(mode+' controller failed')
   print(mode+' KVM complete',flush=True)
  comparisons=('cases.csv','policy.csv','inflight.csv') if a.references else ('cases.csv','verdict.csv')
  if a.effects:comparisons+=('effects.csv','effect-verdict.csv')
  if a.layout:comparisons+=('migrations.csv','migration-verdict.csv')
  if a.vm:comparisons+=('held-state.csv',)
  if a.arrivals:comparisons+=('arrivals.csv','arrival-verdict.csv')
  if a.storage:comparisons+=('storage.csv','storage-verdict.csv')
  if a.data_arrivals:comparisons+=('data-scan.csv','data-verdict.csv')
  if a.registered_entry:comparisons+=('registered.csv','registered-verdict.csv')
  if a.registered_arrivals:comparisons+=("registered-inputs.csv","registered-input-verdict.csv")
  if a.registered_storage:comparisons+=("registered-storage.csv","registered-storage-verdict.csv")
  if a.storage_rotation:comparisons+=("storage-rotation.csv","storage-rotation-verdict.csv")
  if a.runtime_handover:comparisons+=("runtime.csv","runtime-verdict.csv","reference-handover.csv","reference-handover-verdict.csv")
  if a.owner_handover:comparisons+=("owner-handover.csv","owner-handover-verdict.csv","owner-handover-frames.csv","owner-handover-child.csv")
  if a.owner_abort:comparisons+=("owner-abort.csv","owner-abort-verdict.csv","owner-abort-child.csv")
  if a.owner_effect_removal:comparisons+=('owner-effect-removal.csv','owner-effect-removal-verdict.csv','owner-effect-removal-child.csv')
  if a.owner_effects:comparisons+=('owner-effects.csv','owner-effect-verdict.csv')
  if a.owner_load_failure:comparisons+=("owner-load-failure.csv","owner-load-failure-verdict.csv","owner-load-failure-child.csv")
  if a.owner_replies:comparisons+=("owner-replies.csv","owner-reply-verdict.csv")
  if a.parking_handover:comparisons+=("parking-owner.csv","parking-owner-verdict.csv","parking-owner-frames.csv")
  if a.parking_removal:comparisons+=("removal-race.csv","removal-race-verdict.csv")
  if a.runtime_parking:comparisons+=("runtime-parking.csv","runtime-parking-verdict.csv")
  if a.registered_direct and a.vm:comparisons+=("ordinary-registered.csv","ordinary-registered-verdict.csv")
  if a.registered_handoff:comparisons+=("registered-handoff.csv","registered-handoff-verdict.csv")
  if a.unsafe_registered_arrivals:comparisons=("registered.csv","registered-inputs.csv","registered-input-verdict.csv")
  if a.unsafe_registered_entry:comparisons=('registered.csv','registered-verdict.csv')
  if a.program_retention:comparisons+=('retention.csv','retention-verdict.csv')
  if a.unsafe_retention:comparisons=('retention.csv','retention-verdict.csv')
  for name in comparisons:
   if gzip.decompress((out/'native'/(name+'.gz')).read_bytes())!=gzip.decompress((out/'compiled'/(name+'.gz')).read_bytes()):raise RuntimeError('differential mismatch: '+name)
  print(gzip.decompress((out/'compiled'/('registered-input-verdict.csv.gz' if a.unsafe_registered_arrivals else 'registered-verdict.csv.gz' if a.unsafe_registered_entry else 'retention-verdict.csv.gz' if a.unsafe_retention else 'verdict.csv.gz')).read_bytes()).decode(),flush=True)
  for mode in ('native','compiled'):
   verdict=next(csv.DictReader(io.StringIO(gzip.decompress((out/mode/('registered-input-verdict.csv.gz' if a.unsafe_registered_arrivals else 'registered-verdict.csv.gz' if a.unsafe_registered_entry else 'retention-verdict.csv.gz' if a.unsafe_retention else 'verdict.csv.gz')).read_bytes()).decode())))
   if verdict['failures']!='0':raise RuntimeError(mode+' failed verdict')
  with tarfile.open(out/'work.tar.gz','w:gz',compresslevel=6) as archive:archive.add(work,arcname='work')
  shutil.rmtree(work)
 except Exception:packed(out/'failure.log.gz',traceback.format_exc().encode());raise
if __name__=='__main__':main()
