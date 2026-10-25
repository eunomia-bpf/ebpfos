#!/usr/bin/env python3
"""Two admitted BusyBox roots and their closed helper, one replaceable object, separate native/eBPF KVM."""
import argparse, csv, gzip, hashlib, importlib.util, io, json, os, shlex, shutil, subprocess, tarfile, traceback
from pathlib import Path
from run_minmax import ROOT, HERE, CANONICAL, command, packed, restore_compiler, retained_work_members
from run_pcpu import guest_launch

MEMBERS = ('init_file','__file_ref_put','__file_ref_put_badval')

def main():
 p=argparse.ArgumentParser(description=__doc__)
 p.add_argument("--layout",action="store_true",help="Migrate the owned reference record from192 to256 bytes; preserve stable file/credential state")
 p.add_argument('--source-group',type=Path,default=ROOT/'results/rt-fileref-selection-20261014-02/source-input.bc.gz')
 p.add_argument('--native-group',type=Path,default=ROOT/'results/rt-fileref-selection-20261014-02/native-input.bc.gz')
 p.add_argument('--out',required=True,type=Path)
 p.add_argument('--prepared-image',type=Path,default=ROOT/'.build/wk-busybox-open-scope-20261014T125904Z/prepared/linked.bc')
 p.add_argument('--unit-tool',type=Path,default=ROOT/'.build/wk-busybox-open-scope-20261014/units')
 p.add_argument('--compiler-run',type=Path,default=ROOT/'results/rt-dentry-selection-20261014-01')
 p.add_argument('--selection-run',type=Path,default=ROOT/'results/rt-dentry-selection-20261014-01')
 p.add_argument('--runtime-compiler-run',type=Path,default=ROOT/'results/rt-vm-registered-direct-20261013-02')
 p.add_argument('--kernel-build',type=Path,default=ROOT/'.build/wk-typed-store-20261014T092314Z/image')
 a=p.parse_args();out=a.out.resolve();out.mkdir();work=out/'work';work.mkdir();link=ROOT/'tools/componentizer/component_link'
 try:
  runtime=('load','program','execution','drain','link','effects','execution_effects','program_effects','registered_entry')+(('migration','program_migration') if a.layout else ())
  paths=[Path(__file__),ROOT/'tools/ownership/btf_c_layouts.h',ROOT/'tools/ownership/test_btf_c_layouts.py',ROOT/'tools/ownership/test_btf_c_enums.py',ROOT/'tools/ownership/btf_versions.cpp',link/'test_elf_unwind.py',ROOT/'tools/componentizer/idioms/scalar_shift_counts.h',HERE/'fileref_component.c',HERE/'fileref_component.h',HERE/'fileref_control.cpp',HERE/'fileref_layout_facts.c',link/'test_discarded_result.py',link/'test_export_abi.py',HERE/'fileref_binding_facts.cpp',ROOT/'tools/ownership/btf_c_enums.h',ROOT/'tools/ownership/btf_model.cpp',ROOT/'tools/ownership/btf_model.h',ROOT/'tools/ownership/test_btf_cpp.py',HERE/'time_transport.h',HERE/'entry_set_runtime.c',HERE/'entry_set_runtime.h',HERE/'run_minmax.py',HERE/'run_pcpu.py',*[ROOT/'runtime/link/compiled'/(n+s) for n in runtime for s in ('.h','.c') if (ROOT/'runtime/link/compiled'/(n+s)).exists()],ROOT/'runtime/link/compiled/execution_writer.h',ROOT/'runtime/link/compiled/registered_entry_writer.h',ROOT/'tools/componentizer/idioms/write_contract.cpp',*[link/n for n in ('export_abi.cpp','version_object.cpp','compiled_imports.cpp','unit_types.h','elf_prepare.cpp','elf_link.cpp','runtime_contract.cpp','context_object.cpp','link.cpp')]]
  if a.layout:paths += [HERE/n for n in ('fileref_layout_types.h','fileref_layout_storage.c','fileref_layout_schema.c','fileref_layout_control.cpp','fileref_layout_control.h')]+[ROOT/'tools/componentizer/migrate'/n for n in ('contained_graph.cpp','test_contained_graph.py','test_empty_union_graph.py','test_mutable_union_graph.py')]
  for path in paths:packed(out/(path.name+'.gz'),path.read_bytes())
  record=restore_compiler(a.compiler_run,work/'compiler');packed(out/'compiler-record.json.gz',json.dumps(record,indent=2).encode())
  runtime_record=restore_compiler(a.runtime_compiler_run,work/'runtime-compiler');packed(out/'runtime-compiler-record.json.gz',json.dumps(runtime_record,indent=2).encode())
  flags=shlex.split(subprocess.check_output(['llvm-config-18','--cxxflags','--ldflags','--system-libs','--libs','core','passes','support','irreader','bitwriter','transformutils','ipo','linker'],text=True))
  library=(a.kernel_build/'tools/bpf/resolve_btfids/libbpf/libbpf.a').resolve();includes=['-I',ROOT/'kernel/tools/lib','-I',ROOT/'kernel/tools/include']
  for name,source in [('version','version_object.cpp'),('export-abi','export_abi.cpp'),('imports','compiled_imports.cpp'),('context','context_object.cpp'),('prepare','elf_prepare.cpp')]:
   command(out,['clang++-18',*flags,'-std=c++17','-O2',*(['-fPIC','-shared'] if name=='prepare' else []),link/source,'-o',work/(name+'.so' if name=='prepare' else name)],'build-'+name)
  for name,source in [('select-group','link.cpp'),('elf-link','elf_link.cpp'),('contract','runtime_contract.cpp')]:command(out,['clang++-18',*flags,'-std=c++17','-O2','-fexceptions',*includes,link/source,ROOT/'tools/ownership/btf_model.cpp',library,'-lelf','-lz','-lzstd','-o',work/name],'build-'+name)
  command(out,['clang++-18',*flags,'-std=c++17','-O2','-fexceptions',*includes,ROOT/'tools/ownership/btf_versions.cpp',ROOT/'tools/ownership/btf_model.cpp',library,'-lelf','-lz','-lzstd','-o',work/'btf-versions'],'build-btf-report')
  (work/'legacy-prepare.so').write_bytes(gzip.decompress((a.selection_run/'legacy-prepare.so.gz').read_bytes()))
  packed(out/'host-unwind-test.json.gz',command(out,['python3',link/'test_elf_unwind.py','--prepare',work/'prepare.so','--previous-prepare',work/'legacy-prepare.so','--linker',work/'elf-link'],'host-unwind-test'))
  selected=[json.loads(line) for line in gzip.decompress((ROOT/'results/wk-busybox-open-scope-20261014T112157Z/per-function.jsonl.gz').read_bytes()).splitlines()]
  packed(out/'open-selection.json.gz',json.dumps([r for r in selected if r['function'] in MEMBERS[:2]],indent=2).encode())
  (work/'members').write_text('\n'.join(MEMBERS)+'\n')
  for label,image,selected in [('source',a.prepared_image,a.source_group),('native',CANONICAL/'linked-ir.bc',a.native_group)]:
   if selected is not None:
    data=selected.read_bytes();(work/(label+'-input.bc')).write_bytes(gzip.decompress(data) if selected.suffix=='.gz' else data)
   else:
    command(out,[work/'select-group','--input',image,'--members',work/'members','--data-symbols',CANONICAL/'native-symbols.tsv',*sum([['--entry',n] for n in MEMBERS],[]),'--out',work/(label+'-selected.bc'),'--graph',work/(label+'-calls.tsv')],label+'-select')
    command(out,['opt-18','-passes=globaldce,strip-dead-prototypes,strip-dead-debug-info,verify',work/(label+'-selected.bc'),'-o',work/(label+'-input.bc')],label+'-extract')
   command(out,[work/'export-abi',work/(label+'-input.bc'),work/(label+'.bc')],label+'-c-abi')
   for name in (label+'-input.bc',label+'.bc'):packed(out/(name+'.gz'),(work/name).read_bytes())
  command(out,['clang++-18',*flags,'-std=c++17','-O2','-fexceptions',*includes,ROOT/'tools/componentizer/idioms/write_contract.cpp',library,'-lelf','-lz','-lzstd','-o',work/'write-contract'],'build-fixture-types')
  packed(out/'host-enum-test.json.gz',command(out,['python3',ROOT/'tools/ownership/test_btf_c_enums.py','--write-contract',work/'write-contract','--imports',work/'imports'],'host-enum-test'))
  (work/'previous-write-contract').write_bytes(retained_work_members(ROOT/'results/rt-dentry-group-20261014-11',('write-contract',))['write-contract']);(work/'previous-write-contract').chmod(0o755)
  packed(out/'host-c-layout.json.gz',command(out,['python3',ROOT/'tools/ownership/test_btf_c_layouts.py','--write-contract',work/'write-contract','--previous-write-contract',work/'previous-write-contract','--imports',work/'imports'],'host-c-layout'))
  command(out,[work/'write-contract','--audit-only','--oracle-abi','--input',work/'source.bc','--out',work/'audit.bc','--report',work/'writes.tsv','--btf',CANONICAL/'vmlinux.btf','--header',work/'fileref_types.h','--type','file','--type','cred'],'fixture-types')
  for name in ('fileref_types.h','writes.tsv'):packed(out/(name+'.gz'),(work/name).read_bytes())
  (work/'previous-imports').write_bytes(retained_work_members(ROOT/'results/rt-protection-group-20261014-03',('imports',))['imports']);(work/'previous-imports').chmod(0o755)
  packed(out/'host-discarded-result.json.gz',command(out,['python3',link/'test_discarded_result.py','--imports',work/'imports','--previous-imports',work/'previous-imports','--provider',work/'source.bc','--include',work],'host-discarded-result'))
  packed(out/'host-export-abi.txt.gz',command(out,['python3',link/'test_export_abi.py','--tool',work/'export-abi','--out',work/'export-abi-host'],'host-export-abi'))
  command(out,['clang++-18','-O2',*includes,HERE/'fileref_binding_facts.cpp',library,'-lelf','-lz','-lzstd','-o',work/'binding-facts'],'build-binding-facts')
  packed(out/'bindings.csv.gz',command(out,[work/'binding-facts',CANONICAL/'vmlinux.btf',a.kernel_build/'vmlinux'],'binding-readback'))
  if a.layout:
   command(out,['clang++-18',*flags,'-std=c++17','-O2','-fexceptions',*includes,ROOT/'tools/componentizer/migrate/contained_graph.cpp',ROOT/'tools/ownership/btf_model.cpp',library,'-lelf','-lz','-lzstd','-o',work/'contained-graph'],'build-contained-graph')
   (work/'previous-contained-graph').write_bytes(retained_work_members(ROOT/'results/rt-signal-layout-20261014-03',('contained-graph',))['contained-graph']);(work/'previous-contained-graph').chmod(0o755)
   packed(out/'host-mutable-union.json.gz',command(out,['python3',ROOT/'tools/componentizer/migrate/test_mutable_union_graph.py','--tool',work/'contained-graph','--previous-tool',work/'previous-contained-graph'],'host-mutable-union'))
   for name,test in [('host-contained-graph','test_contained_graph.py'),('host-empty-union','test_empty_union_graph.py')]:packed(out/(name+'.json.gz'),command(out,['python3',ROOT/'tools/componentizer/migrate'/test,'--tool',work/'contained-graph'],name))
   command(out,['clang-18','-target','bpf','-O2','-g','-fshort-wchar','-funsigned-char','-I',HERE,'-I',work,'-c',HERE/'fileref_layout_schema.c','-o',work/'schema.o'],'layout-schema')
   command(out,[work/'contained-graph',work/'schema.o','rt_fileref_record',work/'schema.o','rt_fileref_record_v2','fileref_layout_types.h','reserved=0',work/'generated.c',work/'migration.json','--empty-unions','--owned-references'],'generate-migration')
   for name in ('schema.o','generated.c','migration.json'):packed(out/(name+'.gz'),(work/name).read_bytes())
  env=dict(os.environ,EBPFOS_TYPE_BTF=str(a.kernel_build/'vmlinux'),EBPFOS_STATIC_CALL_BTF=str(a.kernel_build/'vmlinux'),EBPFOS_ASM_FILES_FEATURES=str(CANONICAL/'feature-bits.tsv'),P_X86_TABLE=str(CANONICAL/'p-source-table.tsv'))
  common=['clang-18','-target','x86_64-unknown-linux-gnu','-O2','-g','-fshort-wchar','-funsigned-char','-fno-vectorize','-fno-slp-vectorize','-fno-eliminate-unused-debug-types','-I',HERE,'-I',work,'-I',ROOT/'kernel/tools/include/uapi','-DRT_OWNER_EFFECTS']
  layout_native=[]
  if a.layout:
   common+=['-DRT_OWNER_MIGRATION','-DRT_FILEREF_LAYOUT']
   layout_native=['-Drt_fileref_layout_old=native_fileref_layout_old','-Drt_fileref_layout_new=native_fileref_layout_new']
  def lower(name,current,runtime=False):
   recipe=runtime_record if runtime else record;directory=work/('runtime-compiler' if runtime else 'compiler')
   for stage,plugins,passes in recipe['lowering_stages']:
    target=work/(name+'-'+stage+'.bc');command(out,['opt-18',*['-load-pass-plugin='+str(directory/(n+'.so')) for n in plugins],'-passes='+passes,current,'-o',target],name+'-'+stage,env=dict(env,**({'EBPFOS_TYPE_BTF':str(work/'schema.o')} if runtime and a.layout else {})));current=target
   return current
  def emit(name,current):
   target=work/(name+'-prepared.bc');command(out,['opt-18','-mtriple=bpf','-load-pass-plugin='+str(work/'prepare.so'),'-passes=ebpfos-component-elf,verify',current,'-o',target],name+'-prepare')
   packed(out/(name+'.ll.gz'),command(out,['llvm-dis-18',target,'-o','-'],name+'-ir'));command(out,['llc-18','-mtriple=bpf','-mcpu=v3','-filetype=obj',target,'-o',work/(name+'.o')],name+'-emit');packed(out/(name+'.o.gz'),(work/(name+'.o')).read_bytes())
  units=[];native=[]
  for name,path in [(n,ROOT/'runtime/link/compiled'/(n+'.c')) for n in runtime]+[('owner',HERE/'entry_set_runtime.c')]+([('generated',work/'generated.c'),('layout-storage',HERE/'fileref_layout_storage.c')] if a.layout else []):
   command(out,[*common,'-emit-llvm','-c',path,'-o',work/(name+'.bc')],name+'-source');units.append(work/(name+'.bc'))
   command(out,[*common,'-DEBPFOS_LOAD_NATIVE_ORACLE','-Drt_runtime_owner=native_fileref_owner','-Drt_runtime_manager=native_fileref_manager','-Drt_fileref_hold=native_fileref_hold',*(['-Drt_fileref_inspect=native_fileref_inspect'] if a.layout else []),*layout_native,'-c',path,'-o',work/(name+'-native.o')],name+'-native');native.append(work/(name+'-native.o'))
  command(out,['llvm-link-18',*units,'-o',work/'manager.bc'],'assemble-manager');emit('manager',lower('manager',work/'manager.bc',runtime=True))
  command(out,['clang-18','-O2','-ffunction-sections','-fdata-sections','-c',work/'native.bc','-o',work/'linux-native.o'],'linux-native');native.append(work/'linux-native.o')
  for v in (1,2):
   source=work/'source.bc'
   if v==2:command(out,['opt-18','-passes=default<O3>,verify',source,'-o',work/'source2.bc'],'v2-optimize');source=work/'source2.bc'
   command(out,[work/'version',source,work/f'v{v}-source.bc',f'v{v}_','--share-data'],f'v{v}-names')
   command(out,[*common,f'-DRT_FILEREF_VARIANT={v}',*[f'-DRT_FILEREF_{role}=v{v}_{name}' for role,name in zip(('INIT','PUT','BAD'),MEMBERS)],'-emit-llvm','-c',HERE/'fileref_component.c','-o',work/f'entry{v}.bc'],f'entry{v}-source')
   # Check logical and physical source contracts before ABI lowering. Packing
   # then sees definitions and every caller in the same component module.
   command(out,[work/'imports',work/f'entry{v}.bc',work/f'entry{v}-source-bound.bc',work/f'v{v}-source.bc'],f'entry{v}-source-imports')
   command(out,['llvm-link-18',work/f'v{v}-source.bc',work/f'entry{v}-source-bound.bc','-o',work/f'closure{v}.bc'],f'assemble-closure{v}')
   current=lower(f'closure{v}',work/f'closure{v}.bc')
   command(out,[work/'context',current,work/f'private{v}.bc','rt_fileref_entry','rt_fileref_owned','rt_fileref_hold','rt_fileref_license',*(['rt_fileref_layout_old','rt_fileref_layout_new'] if a.layout else []),*[f'v{v}_{member}' for member in MEMBERS]],f'context-linkage{v}')
   command(out,['opt-18','-load-pass-plugin='+str(work/'compiler/subprograms.so'),'-passes=globaldce,ebpfos-component-subprograms,verify',work/f'private{v}.bc','-o',work/f'context{v}.bc'],f'context-subprograms{v}')
   emit(f'component{v}',work/f'context{v}.bc')
   if v==1:
    command(out,[work/'btf-versions','--btf',work/f'component{v}.o','--out',work/'btf-report.json'],'btf-report');packed(out/'btf-report.json.gz',(work/'btf-report.json').read_bytes())
   command(out,['llvm-objdump-18','-dr',work/f'component{v}.o'],f'component{v}-disassembly')
   owned_type=('rt_fileref_record_v2' if v==2 else 'rt_fileref_record') if a.layout else 'rt_fileref_storage'
   command(out,[work/'contract',work/f'component{v}.o','rt_fileref_entry',work/f'contract{v}.bin',work/f'contract{v}.json','--storage-type',owned_type,'--storage-type','rt_fileref_hold',*(['--storage-schema',owned_type+'='+str(work/'schema.o')] if a.layout else []),'--storage-section','all'],f'contract{v}')
   for ext in ('bin','json'):packed(out/f'contract{v}.{ext}.gz',(work/f'contract{v}.{ext}').read_bytes())
   command(out,[*common,'-DEBPFOS_LOAD_NATIVE_ORACLE',f'-DRT_FILEREF_VARIANT={v}',*[f'-DRT_FILEREF_{role}={name}' for role,name in zip(('INIT','PUT','BAD'),MEMBERS)],f'-Drt_fileref_entry=native_fileref_entry_{v}','-Drt_fileref_owned=native_fileref_owned','-Drt_fileref_hold=native_fileref_hold',*layout_native,f'-Drt_fileref_license=native_fileref_license_{v}','-c',HERE/'fileref_component.c','-o',work/f'entry{v}-native.o'],f'entry{v}-native');native.append(work/f'entry{v}-native.o')
  command(out,['clang++-18','-O2','-Wall','-Wextra','-Werror','-static','-pthread','-Wl,--gc-sections','-DRT_OWNER_EFFECTS',*(['-DRT_OWNER_MIGRATION','-DRT_FILEREF_LAYOUT'] if a.layout else []),'-I',HERE,'-I',work,'-I',ROOT/'kernel/tools/include/uapi',*includes,HERE/('fileref_layout_control.cpp' if a.layout else 'fileref_control.cpp'),*native,library,'-lelf','-lz','-lzstd','-o',work/'control'],'build-control')
  command(out,[*common,HERE/'fileref_layout_facts.c','-o',work/'c-layout-facts'],'build-c-layout-facts')
  packed(out/'c-layout.csv.gz',command(out,[work/'c-layout-facts'],'c-layout-facts'))
  (work/'workload').write_bytes(retained_work_members(ROOT/'results/rt-vm-registered-direct-20261013-02',('workload',))['workload']);(work/'workload').chmod(0o755)
  image=a.kernel_build.resolve()/'arch/x86/boot/bzImage'
  packed(out/'context.json.gz',json.dumps(dict(layout=a.layout,members=MEMBERS,compiler=record['compiler'],stages=record['lowering_stages'],runtime_compiler=runtime_record['compiler'],runtime_stages=runtime_record['lowering_stages'],binding_btf=str((a.kernel_build/'vmlinux').resolve()),image=str(image),image_sha256=hashlib.sha256(image.read_bytes()).hexdigest(),libbpf=str(library),libbpf_sha256=hashlib.sha256(library.read_bytes()).hexdigest(),scope='Two original BusyBox file lifetime functions and their closed repair helper, retained private file/credential state, compiled C load/registration/switch under BusyBox; no live Linux route or new WK admission metric.'),indent=2).encode())
  path=ROOT/'experiments/proto/archive/native-abi/percpu-gs-origin/run.py';spec=importlib.util.spec_from_file_location('transport',path);transport=importlib.util.module_from_spec(spec);spec.loader.exec_module(transport);packed(out/'transport.py.gz',path.read_bytes())
  for mode in ('native','compiled'):
   files={'control':work/'control','workload':work/'workload',**{f'component{v}.o':work/f'component{v}.o' for v in (1,2)},**{f'contract{v}.bin':work/f'contract{v}.bin' for v in (1,2)}}
   if mode=='compiled' or a.layout:files['manager.o']=work/'manager.o'
   launch=guest_launch(mode).replace('pcpu_block_update','__file_ref_put').replace('pcpu_alloc_noprof','init_file')
   transport.guest(out,work,image,files,launch,mode)
   for name in ('control.rc','workload.rc'):assert gzip.decompress((out/mode/(name+'.gz')).read_bytes()).strip()==b'0',(mode,name)
   print(mode+' KVM complete',flush=True)
  for name in ('cases.csv','ownership.csv','held.csv','verdict.csv','layout.csv')+(('migrations.csv',) if a.layout else ()):assert gzip.decompress((out/'native'/(name+'.gz')).read_bytes())==gzip.decompress((out/'compiled'/(name+'.gz')).read_bytes()),name
  with tarfile.open(out/'work.tar.gz','w:gz',compresslevel=6) as archive:archive.add(work,arcname='work')
  shutil.rmtree(work)
 except Exception:packed(out/'failure.log.gz',traceback.format_exc().encode());raise
if __name__=='__main__':main()
