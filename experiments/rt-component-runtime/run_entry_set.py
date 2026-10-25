#!/usr/bin/env python3
"""Build and differentially run a compiled multi-entry component owner in KVM."""
import argparse,csv,gzip,hashlib,importlib.util,io,json,os,shlex,shutil,subprocess,tarfile,traceback
from pathlib import Path
from run_minmax import ROOT,HERE,CANONICAL,command,packed,restore_compiler,retained_blob,retained_work_members
from run_pcpu import guest_launch

def main():
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('--out',type=Path,required=True);p.add_argument('--effects',action='store_true');p.add_argument('--unsafe-remove',action='store_true');p.add_argument('--layout',action='store_true');p.add_argument('--arrivals',action='store_true');p.add_argument('--runtime-handover',action='store_true');p.add_argument('--percpu',action='store_true');p.add_argument('--concurrent',action='store_true');p.add_argument('--racing-arrivals',action='store_true');p.add_argument('--unsafe-response',action='store_true');p.add_argument('--racing-claims',action='store_true');p.add_argument('--retention-ownership',action='store_true');p.add_argument('--unsafe-retention',action='store_true');p.add_argument('--copy-ownership',action='store_true');p.add_argument('--unsafe-copy',action='store_true');p.add_argument('--abort-ownership',action='store_true');p.add_argument('--unsafe-abort',action='store_true');p.add_argument('--pending-handoff',action='store_true');p.add_argument('--defer-checks',action='store_true');p.add_argument('--defer-closed',action='store_true');p.add_argument('--racing-deferrals',action='store_true');p.add_argument('--unsafe-defer',action='store_true');p.add_argument('--unsafe-completion',action='store_true');p.add_argument('--completion-checks',action='store_true');p.add_argument('--racing-completions',action='store_true');p.add_argument('--slot-tokens',action='store_true');p.add_argument('--unsafe-slot-tokens',action='store_true');p.add_argument('--compiler-run',type=Path,default=ROOT/'results/rt-vm-registered-direct-20261013-02');p.add_argument('--component-run',type=Path);p.add_argument('--kernel-build',type=Path,default=ROOT/'.build/u-cpu-image-172/fixture-free-image');p.add_argument('--libbpf',type=Path,default=ROOT/'.build/u-cpu-image-172/source/tools/lib/bpf/libbpf.a');a=p.parse_args()
 if a.unsafe_retention:a.retention_ownership=True
 if a.retention_ownership:a.copy_ownership=True
 if a.unsafe_copy:a.copy_ownership=True
 if a.copy_ownership:a.abort_ownership=True
 if a.unsafe_abort:a.abort_ownership=True
 if a.abort_ownership:a.concurrent=True
 if a.pending_handoff:a.concurrent=True
 if a.defer_closed:a.defer_checks=True
 if a.racing_deferrals:a.defer_checks=True;a.racing_completions=True
 if a.defer_checks or a.unsafe_defer:a.concurrent=True
 if a.racing_completions:a.racing_claims=True;a.slot_tokens=True;a.completion_checks=True
 if a.completion_checks:a.concurrent=True
 if a.unsafe_completion:a.concurrent=True
 if a.unsafe_slot_tokens:a.slot_tokens=True;a.racing_arrivals=True
 if a.slot_tokens:a.concurrent=True
 if a.racing_claims:a.racing_arrivals=True
 if a.unsafe_response:a.racing_arrivals=True
 if a.racing_arrivals:
  if a.runtime_handover:p.error('concurrent offers use the unchanged manager; handover was measured separately')
  a.concurrent=True
 if a.concurrent:a.percpu=True
 if a.percpu:
  a.arrivals=True
 if a.runtime_handover:a.arrivals=True
 if a.arrivals:a.layout=True
 if a.layout:
  if a.unsafe_remove:p.error('--layout requires protected journal removal')
  a.effects=True
 if a.unsafe_remove:a.effects=True
 a.bound_completion=a.arrivals and not (a.unsafe_completion or a.unsafe_slot_tokens)
 out=a.out.resolve();out.mkdir();work=out/'work';work.mkdir();link=ROOT/'tools/componentizer/component_link'
 units=('entry_set','program','load','execution','drain','link')+(('entry_set_effects','effects','execution_effects') if a.effects else ())+(('entry_set_migration','migration') if a.layout else ())+(('arrival',) if a.arrivals else ())
 try:
  inputs=[Path(__file__),HERE/'run_minmax.py',HERE/'run_pcpu.py',*([HERE/'racing_compare.py'] if a.racing_arrivals else []),*[HERE/n for n in ('entry_set_fixture.h','entry_set_fixture.c','entry_set_control.cpp','entry_set_source.c','vm_reference_entry.c','reference_call.h')],
   *[ROOT/'runtime/link/compiled'/(n+'.'+s) for n in units for s in ('c','h') if n!='execution_effects'],*[ROOT/'runtime/link/compiled'/n for n in ('execution_writer.h','program_effects.h')],*([ROOT/'runtime/link/compiled/arrival_writer.h'] if a.arrivals else []),*([HERE/n for n in ('pcpu_percpu_storage.h','pcpu_percpu_entry.c')] if a.percpu else []),*([HERE/n for n in ('entry_set_runtime.h','entry_set_runtime.c','entry_set_runtime_control.h')] if a.runtime_handover else []),*([link/'runtime_contract.cpp'] if a.runtime_handover else []),*([ROOT/'runtime/link/compiled/execution_effects.c'] if a.effects else []),*([HERE/n for n in ('pcpu_reference_entry.c','pcpu_types.h','pcpu_native.c','layout_schema.c')] if a.layout else []),*([ROOT/'tools/componentizer/migrate'/n for n in ('typed_migration.cpp','value_layout.h')] if a.layout else []),*[link/n for n in ('compiled_imports.cpp','unit_types.h','elf_prepare.cpp','elf_link.cpp')],ROOT/'tools/ownership/btf_model.cpp',ROOT/'tools/ownership/btf_model.h']
  if a.unsafe_abort:inputs.append(HERE/'migration_abort_legacy.c')
  if a.unsafe_retention or a.unsafe_abort:inputs.append(HERE/'entry_set_migration_legacy.c')
  for path in inputs:packed(out/(path.name+'.gz'),path.read_bytes())
  record=restore_compiler(a.compiler_run.resolve(),work/'compiler');packed(out/'compiler-record.json.gz',json.dumps(record,indent=2).encode())
  flags=shlex.split(subprocess.check_output(['llvm-config-18','--cxxflags','--ldflags','--system-libs','--libs','core','passes','support','irreader','bitwriter','transformutils'],text=True))
  library=a.libbpf.resolve();includes=['-I',ROOT/'kernel/tools/lib','-I',ROOT/'kernel/tools/include']
  for name,path in [('prepare',link/'elf_prepare.cpp'),('imports',link/'compiled_imports.cpp')]:
   command(out,['clang++-18',*flags,'-std=c++17','-O2',*(['-fPIC','-shared'] if name=='prepare' else []),path,'-o',work/(name+'.so' if name=='prepare' else name)],'build-'+name)
  command(out,['clang++-18',*flags,'-std=c++17','-O2','-fexceptions',*includes,link/'elf_link.cpp',ROOT/'tools/ownership/btf_model.cpp',library,'-lelf','-lz','-lzstd','-o',work/'elf-link'],'build-link')
  # Restore only selected members from recent retained runtime inputs.
  retained=a.component_run.resolve() if a.component_run else ROOT/('results/rt-pcpu-registered-direct-20261013-01' if a.layout else 'results/rt-vm-registered-direct-20261013-02')
  names=['v1.o','v2.o','v1-named.bc','v2-named.bc','v1-native.o','v2-native.o','workload']+(['contract1.bin','contract2.bin'] if a.layout else ['contract.bin'])
  selected=retained_work_members(retained,names)
  for name,blob in selected.items():(work/name).write_bytes(blob)
  common=['clang-18','-O2','-g','-fshort-wchar','-funsigned-char','-fno-vectorize','-fno-slp-vectorize','-fno-eliminate-unused-debug-types','-I',HERE,*(['-DRT_REFERENCE_LAYOUT'] if a.layout else ['-DRT_REFERENCE_VM','-DRT_REFERENCE_STORAGE'])]
  if a.effects:common.append('-DRT_SET_EFFECTS')
  if a.arrivals:common.append('-DRT_REFERENCE_ARRIVALS')
  if a.runtime_handover:common.append('-DRT_REFERENCE_HANDOVER')
  if a.percpu:common.append('-DRT_REFERENCE_PERCPU')
  if a.concurrent:common.append('-DRT_REFERENCE_CONCURRENT')
  if a.racing_arrivals:common.append('-DRT_REFERENCE_RACING')
  if a.unsafe_response:common.append('-DRT_UNSAFE_SHARED_RESPONSE')
  if a.bound_completion:common.append('-DRT_BOUND_COMPLETION')
  if a.unsafe_defer:common.append('-DRT_UNSAFE_DEFER')
  if a.abort_ownership:common.append('-DEBPFOS_TEST_MIGRATION_ABORT_HOLD')
  if a.copy_ownership:common.append('-DRT_REFERENCE_COPY_COMMAND')
  if a.retention_ownership:common.append('-DEBPFOS_TEST_MIGRATION_RETENTION_HOLD')
  if a.unsafe_copy or a.unsafe_abort:common.append('-DRT_UNSAFE_COPY')
  build=a.kernel_build.resolve();headers=build.parent/'source'
  kernel=['-D__KERNEL__','-DMODULE','-DKBUILD_MODNAME="rt_entry_set"','-include',headers/'include/linux/kconfig.h','-include',headers/'include/linux/compiler_types.h']
  for path in (headers/'arch/x86/include',build/'arch/x86/include/generated',headers/'include',build/'include',headers/'arch/x86/include/uapi',build/'arch/x86/include/generated/uapi',headers/'include/uapi',build/'include/generated/uapi'):kernel+=['-I',path]
  env=dict(os.environ,EBPFOS_TYPE_BTF=str(build/'vmlinux'),EBPFOS_STATIC_CALL_BTF=str(CANONICAL/'vmlinux.btf'),EBPFOS_ASM_FILES_FEATURES=str(CANONICAL/'feature-bits.tsv'),P_X86_TABLE=str(CANONICAL/'p-source-table.tsv'))
  if a.layout:
   command(out,['clang-18','-target','bpf','-O2','-g','-I',HERE,'-DRT_LAYOUT_PCPU','-DRT_LAYOUT_TYPES_HEADER="pcpu_types.h"','-c',HERE/'layout_schema.c','-o',work/'schema.o'],'schema')
   command(out,['clang++-18',*flags,'-std=c++17','-O2','-fexceptions',*includes,ROOT/'tools/componentizer/migrate/typed_migration.cpp',ROOT/'tools/ownership/btf_model.cpp',library,'-lelf','-lz','-lzstd','-o',work/'typed-migration'],'build-migration')
   command(out,[work/'typed-migration',work/'schema.o','pcpu_block_md',work/'schema.o','pcpu_block_md_v2','pcpu_types.h','reserved=0',work/'generated.c',work/'migration.json'],'generate-migration')
   for n in ('schema.o','generated.c','migration.json'):packed(out/(n+'.gz'),(work/n).read_bytes())
   env['EBPFOS_TYPE_BTF']=str(work/'schema.o')
  def lower(name,current):
   for stage,plugins,passes in record['lowering_stages']:
    target=work/(name+'-'+stage+'.bc');command(out,['opt-18',*['-load-pass-plugin='+str(work/'compiler'/(n+'.so')) for n in plugins],'-passes='+passes,current,'-o',target],name+'-'+stage,env=env);current=target
   return current
  def emit(name,current):
   target=work/(name+'-prepared.bc');command(out,['opt-18','-load-pass-plugin='+str(work/'prepare.so'),'-passes=ebpfos-component-elf,verify',current,'-o',target],name+'-prepare')
   packed(out/(name+'.ll.gz'),command(out,['llvm-dis-18',target,'-o','-'],name+'-ir'));command(out,['llc-18','-mtriple=bpf','-mcpu=v3','-filetype=obj',target,'-o',work/(name+'.o')],name+'-emit');packed(out/(name+'.o.gz'),(work/(name+'.o')).read_bytes())
  native=[]
  for v in (1,2):
   name=f'entry{v}';macros=[f'-DRT_VM_SOURCE=v{v}_vm_stat_account',f'-DRT_REFERENCE_VARIANT={v}']
   blob=command(out,[*common,*([] if a.layout else kernel),*macros,'-E',HERE/'entry_set_source.c'],name+'-preprocess');packed(out/(name+'.i.gz'),blob);(work/(name+'.i')).write_bytes(blob)
   command(out,[*common,'-x','c','-emit-llvm','-c',work/(name+'.i'),'-o',work/(name+'.bc')],name+'-source')
   current=lower(name,work/(name+'.bc'));bound=work/(name+'-bound.bc');command(out,[work/'imports',current,bound,work/f'v{v}-named.bc'],name+'-imports');emit(name,bound)
   command(out,[work/'elf-link',work/f'component{v}.o',work/f'v{v}.o',work/(name+'.o')],f'link-component{v}');packed(out/f'component{v}.o.gz',(work/f'component{v}.o').read_bytes())
   target=work/f'worker{v}-native.o';command(out,[*common,*([] if a.layout else kernel),*macros,'-DEBPFOS_LOAD_NATIVE_ORACLE',f'-Drt_entry_a=native_entry_a_{v}',f'-Drt_entry_b=native_entry_b_{v}',
    '-Drt_vm_reference_owned=native_vm_reference_owned','-Drt_reference_owned=native_reference_owned','-Drt_reference_owned_v2=native_reference_owned_v2','-Drt_reference_hold=native_reference_hold',f'-Drt_reference_entry_license=native_license_{v}','-c',HERE/'entry_set_source.c','-o',target],f'native-worker{v}');native.append(target)
  runtime_sources=ROOT/'runtime/link/compiled'
  if a.unsafe_slot_tokens:
   legacy=work/'legacy-runtime';legacy.mkdir()
   for name in ('execution.c','arrival.c','execution_writer.h'):
    blob=gzip.decompress(retained_blob(ROOT/'results/rt-racing-claims-20261013-02',name+'.gz'));(legacy/name).write_bytes(blob);packed(out/('legacy-'+name+'.gz'),blob)
   common += ['-I',runtime_sources]
  sources=[(n,(legacy if a.unsafe_slot_tokens and n in ('execution','arrival') else runtime_sources)/(n+'.c')) for n in units]+[('fixture',HERE/'entry_set_fixture.c')];bitcode=[]
  if a.unsafe_abort:sources=[(n,HERE/'migration_abort_legacy.c' if n=='migration' else path) for n,path in sources]
  if a.unsafe_retention or a.unsafe_abort:sources=[(n,HERE/'entry_set_migration_legacy.c' if n=='entry_set_migration' else path) for n,path in sources]
  if a.layout:sources.append(('generated',work/'generated.c'))
  for name,path in sources:
   command(out,[*common,'-I',ROOT/'kernel/tools/include/uapi','-emit-llvm','-c',path,'-o',work/(name+'.bc')],name+'-source');bitcode.append(work/(name+'.bc'))
   target=work/(name+'-native.o');command(out,[*common,'-I',ROOT/'kernel/tools/include/uapi','-DEBPFOS_LOAD_NATIVE_ORACLE','-Drt_entry_set_data=native_set_data','-Drt_entry_set_manager=native_set_manager','-Drt_reference_owned=native_reference_owned','-Drt_reference_owned_v2=native_reference_owned_v2',*(['-Drt_abort_hold=native_abort_hold'] if a.abort_ownership else []),*(['-Drt_retention_hold=native_retention_hold'] if a.retention_ownership else []),*(['-Drt_runtime_hold=native_runtime_hold'] if a.runtime_handover else []),'-c',path,'-o',target],name+'-native');native.append(target)
  if a.layout:
   command(out,[*common,'-c',HERE/'pcpu_native.c','-o',work/'oracle.o'],'native-layout-oracle');native.append(work/'oracle.o')
  current=work/'manager.bc';command(out,['llvm-link-18',*bitcode,'-o',current],'assemble-manager');emit('manager1' if a.runtime_handover else 'manager',lower('manager',current))
  if a.runtime_handover:
   command(out,[*common,'-I',ROOT/'kernel/tools/include/uapi','-DRT_RUNTIME_VARIANT=2','-emit-llvm','-c',HERE/'entry_set_fixture.c','-o',work/'fixture2.bc'],'fixture2-source')
   command(out,[*common,'-I',ROOT/'kernel/tools/include/uapi','-DRT_RUNTIME_VARIANT=2','-DEBPFOS_LOAD_NATIVE_ORACLE','-Drt_entry_set_data=native_set_data','-Drt_entry_set_manager=native_set_manager_2','-Drt_reference_owned=native_reference_owned','-Drt_reference_owned_v2=native_reference_owned_v2','-Drt_runtime_hold=native_runtime_hold',*(['-Drt_abort_hold=native_abort_hold'] if a.abort_ownership else []),*(['-Drt_retention_hold=native_retention_hold'] if a.retention_ownership else []),'-Drt_entry_set_license=native_set_license_2','-c',HERE/'entry_set_fixture.c','-o',work/'fixture2-native.o'],'fixture2-native');native.append(work/'fixture2-native.o')
   command(out,['llvm-link-18',*[b for b in bitcode if b.name!='fixture.bc'],work/'fixture2.bc','-o',work/'manager2.bc'],'assemble-manager2');emit('manager2',lower('manager2',work/'manager2.bc'))
   owner_bc=[]
   for name in ('load','program','execution','drain','link'):
    owner_bc.append(work/(name+'.bc'))
   command(out,[*common,'-I',ROOT/'kernel/tools/include/uapi','-emit-llvm','-c',HERE/'entry_set_runtime.c','-o',work/'runtime-owner-fixture.bc'],'runtime-owner-source');owner_bc.append(work/'runtime-owner-fixture.bc')
   command(out,[*common,'-I',ROOT/'kernel/tools/include/uapi','-DEBPFOS_LOAD_NATIVE_ORACLE','-Drt_runtime_owner=native_runtime_owner','-Drt_runtime_manager=native_runtime_manager','-c',HERE/'entry_set_runtime.c','-o',work/'runtime-owner-native.o'],'runtime-owner-native');native.append(work/'runtime-owner-native.o')
   command(out,['llvm-link-18',*owner_bc,'-o',work/'runtime-owner.bc'],'assemble-runtime-owner');emit('runtime-owner',lower('runtime-owner',work/'runtime-owner.bc'))
   command(out,['clang++-18',*flags,'-std=c++17','-O2','-fexceptions',*includes,link/'runtime_contract.cpp',ROOT/'tools/ownership/btf_model.cpp',library,'-lelf','-lz','-lzstd','-o',work/'runtime-contract'],'build-runtime-contract')
   for v in (1,2):
    command(out,[work/'runtime-contract',work/f'manager{v}.o','rt_entry_set_manager',work/f'runtime-contract{v}.bin',work/f'runtime-contract{v}.json',*sum((['--storage-type',n] for n in ('rt_entry_set_data','pcpu_block_md','pcpu_block_md_v2','rt_runtime_hold')),[])],f'runtime-contract{v}')
    for extension in ('bin','json'):packed(out/f'runtime-contract{v}.{extension}.gz',(work/f'runtime-contract{v}.{extension}').read_bytes())
  command(out,['clang++-18','-O2','-Wall','-Wextra','-Werror','-static','-pthread',*(['-DRT_REFERENCE_LAYOUT'] if a.layout else ['-DRT_REFERENCE_VM','-DRT_REFERENCE_STORAGE']),*(['-DRT_SET_EFFECTS'] if a.effects else []),*(['-DRT_REFERENCE_ARRIVALS'] if a.arrivals else []),*(['-DRT_REFERENCE_HANDOVER'] if a.runtime_handover else []),*(['-DRT_REFERENCE_PERCPU'] if a.percpu else []),*(['-DRT_REFERENCE_CONCURRENT'] if a.concurrent else []),*(['-DRT_REFERENCE_RACING'] if a.racing_arrivals else []),*(['-DRT_UNSAFE_SHARED_RESPONSE'] if a.unsafe_response else []),*(['-DRT_REFERENCE_CLAIMS'] if a.racing_claims else []),*(['-DRT_REFERENCE_ABORT_COMMAND'] if a.abort_ownership else []),*(['-DRT_REFERENCE_COPY_COMMAND'] if a.copy_ownership else []),*(['-DRT_REFERENCE_RETENTION'] if a.retention_ownership else []),*(['-DRT_UNSAFE_RETENTION'] if a.unsafe_retention else []),*(['-DRT_UNSAFE_COPY'] if a.unsafe_copy else []),*(['-DRT_UNSAFE_ABORT_COMMAND'] if a.unsafe_abort else []),*(['-DRT_REFERENCE_PENDING_HANDOFF'] if a.pending_handoff else []),*(['-DRT_DEFER_CLOSED'] if a.defer_closed else []),*(['-DRT_REFERENCE_DEFER'] if a.defer_checks or a.unsafe_defer else []),*(['-DRT_UNSAFE_DEFER'] if a.unsafe_defer else []),*(['-DRT_RACING_DEFER'] if a.racing_deferrals else []),*(['-DRT_REFERENCE_COMPLETION'] if a.unsafe_completion or a.completion_checks else []),*(['-DRT_UNSAFE_COMPLETION'] if a.unsafe_completion else []),*(['-DRT_BOUND_COMPLETION'] if a.bound_completion else []),*(['-DRT_RACING_COMPLETION'] if a.racing_completions else []),*(['-DRT_REFERENCE_TICKETS'] if a.slot_tokens else []),*(['-DRT_UNSAFE_SLOT_TICKETS'] if a.unsafe_slot_tokens else []),*(['-DRT_SET_UNSAFE_REMOVE'] if a.unsafe_remove else []),'-I',HERE,*includes,HERE/'entry_set_control.cpp',*native,work/'v1-native.o',work/'v2-native.o',library,'-lelf','-lz','-lzstd','-o',work/'control'],'build-control')
  (work/'workload').write_bytes(selected['workload'].replace(b'"$i" -le 130',b'"$i" -le 128'))
  image=build/'arch/x86/boot/bzImage';packed(out/'context.json.gz',json.dumps(dict(image=str(image),image_sha256=hashlib.sha256(image.read_bytes()).hexdigest(),libbpf=str(library),libbpf_sha256=hashlib.sha256(library.read_bytes()).hexdigest(),compiler_run=str(a.compiler_run.resolve()),component_run=str(retained),compiler=record['compiler'],stages=record['lowering_stages'],effects=a.effects,unsafe_remove=a.unsafe_remove,layout=a.layout,arrivals=a.arrivals,runtime_handover=a.runtime_handover,percpu=a.percpu,concurrent=a.concurrent,racing_arrivals=a.racing_arrivals,unsafe_response=a.unsafe_response,racing_claims=a.racing_claims,slot_tokens=a.slot_tokens,legacy_slot_tokens=a.unsafe_slot_tokens,inventory_tickets=not a.unsafe_slot_tokens,retention_ownership=a.retention_ownership,unsafe_retention=a.unsafe_retention,copy_ownership=a.copy_ownership,unsafe_copy=a.unsafe_copy,abort_ownership=a.abort_ownership,unsafe_abort=a.unsafe_abort,pending_handoff=a.pending_handoff,defer_closed=a.defer_closed,defer_checks=a.defer_checks,racing_deferrals=a.racing_deferrals,unsafe_defer=a.unsafe_defer,unsafe_completion=a.unsafe_completion,bound_completion=a.bound_completion,completion_checks=a.completion_checks,racing_completions=a.racing_completions,scope=('Original allocator source, two entries per separately loaded 32/40-byte component object; compiled complete-entry migration with actual journal and data, cancellation/rollback/checked inverse; real held old syscalls; private object without aliases; separate unmodified native oracle; live BusyBox replacement zero.' if a.layout else 'One original accounting export, two entries per separately loaded component object; compiled complete-entry load/rollback/publication/retirement; real held old syscall; full private mm state; separate native oracle; live BusyBox replacement zero.')+(' Actual member-target entry journals; publication rollback and inverse-before-descriptor-close.' if a.effects else '')+(' Conserved accepted scalar inputs across complete-set loading, generated migration, cancellation, rollback and descriptor retirement.' if a.arrivals else '')),indent=2).encode())
  path=ROOT/'experiments/proto/archive/native-abi/percpu-gs-origin/run.py';packed(out/'transport.py.gz',path.read_bytes());spec=importlib.util.spec_from_file_location('transport',path);transport=importlib.util.module_from_spec(spec);spec.loader.exec_module(transport)
  for mode in ('native','compiled'):
   files={'control':work/'control','workload':work/'workload','component1.o':work/'component1.o','component2.o':work/'component2.o'}
   if a.layout:files.update({f'contract{v}.bin':work/f'contract{v}.bin' for v in (1,2)})
   else:files['contract.bin']=work/'contract.bin'
   if a.runtime_handover:
    files.update({f'manager{v}.o':work/f'manager{v}.o' for v in (1,2)});files.update({f'runtime-contract{v}.bin':work/f'runtime-contract{v}.bin' for v in (1,2)})
    if mode=='compiled':files['runtime-owner.o']=work/'runtime-owner.o'
   elif mode=='compiled':files['manager.o']=work/'manager.o'
   launch=guest_launch(mode)
   if not a.layout:launch=launch.replace('pcpu_block_update','vm_stat_account').replace('pcpu_alloc_noprof','do_mmap')
   if a.unsafe_remove:launch=launch.replace('if [ "$control_rc" -ne 0 ]; then kill "$producer"; fi','if [ "$control_rc" -ne 0 ] && [ "$control_rc" -ne 12 ]; then kill "$producer"; fi')
   transport.guest(out,work,image,files,launch,mode)
   for name in ('control','workload'):
    expected=(b'12' if name=='control' else b'143') if (a.unsafe_response or a.unsafe_slot_tokens or a.unsafe_completion or a.unsafe_defer or a.unsafe_abort or a.unsafe_copy or a.unsafe_retention) else (b'12' if a.unsafe_remove and name=='control' else b'0')
    if gzip.decompress((out/mode/(name+'.rc.gz')).read_bytes()).strip()!=expected:raise RuntimeError(mode+' '+name+' failed')
   print(mode+' KVM complete',flush=True)
  if a.unsafe_retention:
   for mode in ('native','compiled'):
    verdict=next(csv.DictReader(io.StringIO(gzip.decompress((out/mode/'retention-counterexample.csv.gz').read_bytes()).decode())))
    if verdict['old_result']!='-5' or verdict['phase']!='1' or verdict['candidate_state']!='2' or verdict['new_copy']!='-116' or verdict['writer_odd']!='1' or verdict['failures']!='0':raise RuntimeError('missing delayed registration retention counterexample')
   print('Both guests mark a newer in-progress migration ready',flush=True)
   with tarfile.open(out/'work.tar.gz','w:gz',compresslevel=6) as archive:archive.add(work,arcname='work')
   shutil.rmtree(work);return
  if a.unsafe_copy:
   for mode in ('native','compiled'):
    verdict=next(csv.DictReader(io.StringIO(gzip.decompress((out/mode/'copy-counterexample.csv.gz').read_bytes()).decode())))
    if verdict['abort_result']!='-5' or verdict['copy_result']!='-116' or verdict['post_abort_store']!='1' or verdict['failures']!='0':raise RuntimeError('missing in-flight copy after abort counterexample')
   print('Both guests execute generated stores after abort returned',flush=True)
   with tarfile.open(out/'work.tar.gz','w:gz',compresslevel=6) as archive:archive.add(work,arcname='work')
   shutil.rmtree(work);return
  if a.unsafe_abort:
   for mode in ('native','compiled'):
    verdict=next(csv.DictReader(io.StringIO(gzip.decompress((out/mode/'abort-counterexample.csv.gz').read_bytes()).decode())))
    if verdict['second_abort']!='-5' or verdict['old_return']!='-5' or verdict['new_phase']!='2' or verdict['new_generation_odd']!='0' or verdict['failures']!='0':raise RuntimeError('missing reused transaction abort counterexample')
   print('Both guests let a held old abort terminate a newer transaction',flush=True)
   with tarfile.open(out/'work.tar.gz','w:gz',compresslevel=6) as archive:archive.add(work,arcname='work')
   shutil.rmtree(work);return
  if a.unsafe_defer:
   for mode in ('native','compiled'):
    verdict=next(csv.DictReader(io.StringIO(gzip.decompress((out/mode/'defer-counterexample.csv.gz').read_bytes()).decode())))
    if verdict['release']!='0' or verdict['retry']!='-16' or verdict['claimed']!='1' or verdict['holders']!='0' or verdict['source_calls_before']!=verdict['source_calls_after'] or verdict['failures']!='0':raise RuntimeError('missing stranded pending input counterexample')
   print('Both guests release the pending execution slot but leave the input claimed',flush=True)
   with tarfile.open(out/'work.tar.gz','w:gz',compresslevel=6) as archive:archive.add(work,arcname='work')
   shutil.rmtree(work);return
  if a.unsafe_completion:
   for mode in ('native','compiled'):
    verdict=next(csv.DictReader(io.StringIO(gzip.decompress((out/mode/'completion-counterexample.csv.gz').read_bytes()).decode())))
    if verdict['result']!='-116' or verdict['input_done']!='1' or verdict['source_returned']!='1' or verdict['peer_running']!='1' or verdict['failures']!='0':raise RuntimeError('missing partial completion counterexample')
   print('Both guests finish the input before the mismatched execution release fails',flush=True)
   with tarfile.open(out/'work.tar.gz','w:gz',compresslevel=6) as archive:archive.add(work,arcname='work')
   shutil.rmtree(work);return
  if a.unsafe_slot_tokens:
   for mode in ('native','compiled'):
    verdict=next(csv.DictReader(io.StringIO(gzip.decompress((out/mode/'slot-counterexample.csv.gz').read_bytes()).decode())))
    if verdict['accepted_cross_completions']!='2' or verdict['scan_result']!='0' or verdict['live_source_calls']!='2' or verdict['failures']!='0':raise RuntimeError('missing cross-slot completion counterexample')
   print('Both guests report a zero inventory with two source calls still running',flush=True)
   with tarfile.open(out/'work.tar.gz','w:gz',compresslevel=6) as archive:archive.add(work,arcname='work')
   shutil.rmtree(work);return
  if a.unsafe_response:
   for mode in ('native','compiled'):
    verdict=next(csv.DictReader(io.StringIO(gzip.decompress((out/mode/'response-verdict.csv.gz').read_bytes()).decode())))
    if verdict['accepted']!='2' or verdict['distinct_acceptances']!='2' or int(verdict['lost_shared_replies'])<1 or verdict['failures']!='0':raise RuntimeError('missing shared-response counterexample')
   print('Both guests retain accepted input with an ambiguous shared reply',flush=True)
   with tarfile.open(out/'work.tar.gz','w:gz',compresslevel=6) as archive:archive.add(work,arcname='work')
   shutil.rmtree(work);return
  for name in ('cases.csv','sets.csv','state.csv','verdict.csv')+(('effects.csv','effect-verdict.csv') if a.effects else ())+(('migrations.csv','migration-verdict.csv') if a.layout else ())+(('arrivals.csv','arrival-verdict.csv','operations.csv') if a.arrivals else ())+(('runtime.csv','runtime-verdict.csv') if a.runtime_handover else ())+(('cpu-calls.csv','percpu-verdict.csv') if a.percpu else ())+(('concurrent.csv','concurrent-verdict.csv') if a.concurrent else ())+(('handover.csv',) if a.percpu and a.runtime_handover else ())+(('offer-verdict.csv',) if a.racing_arrivals else ())+(('claim-states.csv','claim-verdict.csv') if a.racing_claims else ()) +(('slot-tokens.csv','slot-verdict.csv') if a.slot_tokens else ())+(('completion-verdict.csv',) if a.bound_completion else ())+(('defer-verdict.csv',) if a.defer_checks else ())+(('defer-closed.csv',) if a.defer_closed else ())+(('pending-handoff.csv','pending-handoff-verdict.csv') if a.pending_handoff else ())+(('abort-commands.csv','abort-verdict.csv') if a.abort_ownership else ())+(('copy-commands.csv','copy-verdict.csv') if a.copy_ownership else ())+(('retention-commands.csv','retention-verdict.csv') if a.retention_ownership else ()):
   native_text=gzip.decompress((out/'native'/(name+'.gz')).read_bytes());compiled_text=gzip.decompress((out/'compiled'/(name+'.gz')).read_bytes())
   if a.racing_arrivals and name in ('arrivals.csv','operations.csv','retention-commands.csv'):
    from racing_compare import projected_rows
    if projected_rows(name,native_text.decode())!=projected_rows(name,compiled_text.decode()):raise RuntimeError('differential mismatch beyond opaque producer tickets: '+name)
   elif native_text!=compiled_text:raise RuntimeError('differential mismatch: '+name)
  verdict=next(csv.DictReader(io.StringIO(gzip.decompress((out/'compiled/verdict.csv.gz').read_bytes()).decode())))
  if verdict['failures']!=('2' if a.unsafe_remove else '0'):raise RuntimeError('failed verdict')
  print(verdict,flush=True)
  with tarfile.open(out/'work.tar.gz','w:gz',compresslevel=6) as archive:archive.add(work,arcname='work')
  shutil.rmtree(work)
 except Exception:packed(out/'failure.log.gz',traceback.format_exc().encode());raise
if __name__=='__main__':main()
