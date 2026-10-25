#!/usr/bin/env python3
"""Two admitted BusyBox entries and their complete helper, one replaceable object, separate native/eBPF KVM."""
import struct
import argparse, csv, gzip, hashlib, importlib.util, io, json, os, shlex, shutil, subprocess, tarfile, traceback
from pathlib import Path
from run_minmax import ROOT, HERE, CANONICAL, command, packed, restore_compiler, retained_work_members
from run_pcpu import guest_launch

MEMBERS = ('hrtimer_update_next_event', '__hrtimer_get_next_event', 'hrtimer_bases_first')

def main():
 p=argparse.ArgumentParser(description=__doc__)
 p.add_argument('--out',required=True,type=Path)
 p.add_argument('--layout',action='store_true',help='Move the owned timer graph from 1664 to 1728 bytes')
 p.add_argument('--prepared-image',type=Path,default=ROOT/'.build/wk-whole-kernel/20261013T221458Z/prepared/linked.bc')
 p.add_argument('--unit-tool',type=Path,default=ROOT/'.build/wk-whole-kernel/20261013T221458Z/units')
 p.add_argument('--compiler-run',type=Path,default=ROOT/'results/rt-vm-registered-direct-20261013-02')
 p.add_argument('--kernel-build',type=Path,default=ROOT/'.build/p-busybox-open-20261014/image')
 a=p.parse_args();out=a.out.resolve();out.mkdir();work=out/'work';work.mkdir();link=ROOT/'tools/componentizer/component_link'
 try:
  runtime=('load','program','execution','drain','link','effects','execution_effects','program_effects','registered_entry')+(('migration','program_migration') if a.layout else ())
  paths=[Path(__file__),HERE/'hrtimer_component.c',HERE/'hrtimer_component.h',HERE/'hrtimer_control.cpp',ROOT/'tools/ownership/btf_model.cpp',ROOT/'tools/ownership/btf_model.h',ROOT/'tools/ownership/test_btf_cpp.py',ROOT/'tools/componentizer/idioms/scalar_shift_counts.h',link/'test_context_object.py',ROOT/'tools/componentizer/whole_kernel/lower_cttz.cpp',ROOT/'tools/componentizer/idioms/bitmap_scan_bounds.h',ROOT/'tools/componentizer/idioms/bitmap_word_progress.h',HERE/'time_transport.h',HERE/'entry_set_runtime.c',HERE/'entry_set_runtime.h',HERE/'run_minmax.py',HERE/'run_pcpu.py',*[ROOT/'runtime/link/compiled'/(n+s) for n in runtime for s in ('.h','.c') if (ROOT/'runtime/link/compiled'/(n+s)).exists()],ROOT/'runtime/link/compiled/execution_writer.h',ROOT/'runtime/link/compiled/registered_entry_writer.h',ROOT/'tools/componentizer/idioms/write_contract.cpp',*[link/n for n in ('export_abi.cpp','version_object.cpp','compiled_imports.cpp','unit_types.h','elf_prepare.cpp','elf_link.cpp','runtime_contract.cpp','context_object.cpp')]]
  if a.layout:paths += [HERE/n for n in ('hrtimer_layout_types.h','hrtimer_layout_schema.c','hrtimer_layout_storage.c','hrtimer_layout_control.h')]+[ROOT/'tools/componentizer/migrate/contained_graph.cpp',ROOT/'tools/componentizer/migrate/test_contained_graph.py']
  for path in paths:packed(out/(path.name+'.gz'),path.read_bytes())
  record=restore_compiler(a.compiler_run,work/'compiler');packed(out/'compiler-record.json.gz',json.dumps(record,indent=2).encode())
  flags=shlex.split(subprocess.check_output(['llvm-config-18','--cxxflags','--ldflags','--system-libs','--libs','core','passes','support','irreader','bitwriter','transformutils'],text=True))
  library=(a.kernel_build/'tools/bpf/resolve_btfids/libbpf/libbpf.a').resolve();includes=['-I',ROOT/'kernel/tools/lib','-I',ROOT/'kernel/tools/include']
  command(out,['clang++-18',*flags,'-std=c++17','-O2','-fPIC','-shared',ROOT/'tools/componentizer/whole_kernel/lower_cttz.cpp','-o',work/'cttz-current.so'],'build-current-bitmap-progress')
  record['runtime_plugin_overrides']={'cttz':dict(path=str(work/'cttz-current.so'),sha256=hashlib.sha256((work/'cttz-current.so').read_bytes()).hexdigest(),source='tools/componentizer/whole_kernel/lower_cttz.cpp; bitmap_scan_bounds.h; bitmap_word_progress.h')}
  packed(out/'compiler-record.json.gz',json.dumps(record,indent=2).encode())
  for name,source in [('version','version_object.cpp'),('export-abi','export_abi.cpp'),('imports','compiled_imports.cpp'),('context','context_object.cpp'),('prepare','elf_prepare.cpp')]:
   command(out,['clang++-18',*flags,'-std=c++17','-O2',*(['-fPIC','-shared'] if name=='prepare' else []),link/source,'-o',work/(name+'.so' if name=='prepare' else name)],'build-'+name)
  for name,source in [('elf-link','elf_link.cpp'),('contract','runtime_contract.cpp')]:command(out,['clang++-18',*flags,'-std=c++17','-O2','-fexceptions',*includes,link/source,ROOT/'tools/ownership/btf_model.cpp',library,'-lelf','-lz','-lzstd','-o',work/name],'build-'+name)
  for label,image in [('source',a.prepared_image),('native',CANONICAL/'linked-ir.bc')]:
   with image.open('rb') as stream:command(out,[a.unit_tool,'--input','/proc/self/fd/'+str(stream.fileno()),'--out',work/(label+'-selected'),'--select-function='+','.join(MEMBERS)],label+'-select',pass_fds=(stream.fileno(),))
   units=sorted((work/(label+'-selected')).glob('*.bc'));assert len(units)==3
   command(out,['llvm-link-18',*units,'-o',work/(label+'-input.bc')],label+'-group')
   command(out,[work/'export-abi',work/(label+'-input.bc'),work/(label+'.bc')],label+'-c-abi')
   for name in (label+'-input.bc',label+'.bc'):packed(out/(name+'.gz'),(work/name).read_bytes())
   packed(out/(label+'-functions.tsv.gz'),(work/(label+'-selected/functions-0.tsv')).read_bytes())
  command(out,['clang++-18',*flags,'-std=c++17','-O2','-fexceptions',*includes,ROOT/'tools/componentizer/idioms/write_contract.cpp',library,'-lelf','-lz','-lzstd','-o',work/'write-contract'],'build-fixture-types')
  command(out,[work/'write-contract','--audit-only','--oracle-abi','--input',work/'source.bc','--out',work/'audit.bc','--report',work/'writes.tsv','--btf',CANONICAL/'vmlinux.btf','--header',work/'hrtimer_types.h','--type','hrtimer_cpu_base','--type','hrtimer'],'fixture-types')
  for name in ('hrtimer_types.h','writes.tsv'):packed(out/(name+'.gz'),(work/name).read_bytes())
  if a.layout:
   command(out,['clang++-18',*flags,'-std=c++17','-O2','-fexceptions',*includes,ROOT/'tools/componentizer/migrate/contained_graph.cpp',ROOT/'tools/ownership/btf_model.cpp',library,'-lelf','-lz','-lzstd','-o',work/'contained-graph'],'build-contained-graph')
   command(out,['clang-18','-target','bpf','-O2','-g','-fshort-wchar','-funsigned-char','-I',HERE,'-I',work,'-c',HERE/'hrtimer_layout_schema.c','-o',work/'schema.o'],'layout-schema')
   command(out,[work/'contained-graph',work/'schema.o','rt_hrtimer_record',work/'schema.o','rt_hrtimer_record_v2','hrtimer_layout_types.h','reserved=0',work/'generated.c',work/'migration.json'],'generate-migration')
   plan=json.loads((work/'migration.json').read_text());(work/'pointer-offsets.bin').write_bytes(b''.join(struct.pack('<Q',r['source_offset']) for r in plan['references']))
   for name in ('pointer-offsets.bin','schema.o','generated.c','migration.json'):packed(out/(name+'.gz'),(work/name).read_bytes())
   command(out,['python3',ROOT/'tools/componentizer/migrate/test_contained_graph.py','--tool',work/'contained-graph'],'host-generator-test')
   regressions=[]
   for run,stem in [('rt-fair-layout-20261014-03','fair'),('rt-segcblist-layout-20261014-02','segcblist')]:
    prior=ROOT/'results'/run
    if not (prior/'schema.o.gz').exists() or not (prior/'generated.c.gz').exists():continue
    schema=work/(stem+'-regression-schema.o');schema.write_bytes(gzip.decompress((prior/'schema.o.gz').read_bytes()))
    generated=work/(stem+'-regenerated.c')
    command(out,[work/'contained-graph',schema,'rt_'+stem+'_record',schema,'rt_'+stem+'_record_v2',stem+'_layout_types.h','reserved=0',generated,work/(stem+'-regenerated.json')],stem+'-generator-regression')
    before=gzip.decompress((prior/'generated.c.gz').read_bytes());same=before==generated.read_bytes();assert same,stem
    regressions.append(dict(run=run,bytes=len(before),generated_c_byte_identical=same))
   packed(out/'generator-regressions.json.gz',json.dumps(dict(schemas=regressions),indent=2).encode())
  env=dict(os.environ,EBPFOS_TYPE_BTF=str(CANONICAL/'vmlinux.btf'),EBPFOS_STATIC_CALL_BTF=str(CANONICAL/'vmlinux.btf'),EBPFOS_ASM_FILES_FEATURES=str(CANONICAL/'feature-bits.tsv'),P_X86_TABLE=str(CANONICAL/'p-source-table.tsv'))
  common=['clang-18','-O2','-g','-fshort-wchar','-funsigned-char','-fno-vectorize','-fno-slp-vectorize','-fno-eliminate-unused-debug-types','-I',HERE,'-I',work,'-I',ROOT/'kernel/tools/include/uapi','-DRT_OWNER_EFFECTS']
  layout_native=[]
  if a.layout:
   common+=['-DRT_OWNER_MIGRATION','-DRT_HRTIMER_LAYOUT'];env['EBPFOS_TYPE_BTF']=str(work/'schema.o')
   layout_native=['-Drt_hrtimer_layout_old=native_hrtimer_layout_old','-Drt_hrtimer_layout_new=native_hrtimer_layout_new']
  def lower(name,current,type_btf=None):
   lowering_env=dict(env)
   if type_btf is not None:lowering_env['EBPFOS_TYPE_BTF']=str(type_btf)
   for stage,plugins,passes in record['lowering_stages']:
    target=work/(name+'-'+stage+'.bc');command(out,['opt-18',*['-load-pass-plugin='+str(work/'cttz-current.so' if n=='cttz' else work/'compiler'/(n+'.so')) for n in plugins],'-passes='+passes,current,'-o',target],name+'-'+stage,env=lowering_env);current=target
   return current
  def emit(name,current):
   target=work/(name+'-prepared.bc');command(out,['opt-18','-load-pass-plugin='+str(work/'prepare.so'),'-passes=ebpfos-component-elf,verify',current,'-o',target],name+'-prepare')
   packed(out/(name+'.ll.gz'),command(out,['llvm-dis-18',target,'-o','-'],name+'-ir'));command(out,['llc-18','-mtriple=bpf','-mcpu=v3','-filetype=obj',target,'-o',work/(name+'.o')],name+'-emit');packed(out/(name+'.o.gz'),(work/(name+'.o')).read_bytes())
  units=[];native=[]
  for name,path in [(n,ROOT/'runtime/link/compiled'/(n+'.c')) for n in runtime]+[('owner',HERE/'entry_set_runtime.c')]+([('generated',work/'generated.c'),('layout-storage',HERE/'hrtimer_layout_storage.c')] if a.layout else []):
   command(out,[*common,'-emit-llvm','-c',path,'-o',work/(name+'.bc')],name+'-source');units.append(work/(name+'.bc'))
   command(out,[*common,'-DEBPFOS_LOAD_NATIVE_ORACLE','-Drt_runtime_owner=native_hrtimer_owner','-Drt_runtime_manager=native_hrtimer_manager','-Drt_hrtimer_hold=native_hrtimer_hold',*layout_native,'-c',path,'-o',work/(name+'-native.o')],name+'-native');native.append(work/(name+'-native.o'))
  command(out,['llvm-link-18',*units,'-o',work/'manager.bc'],'assemble-manager');emit('manager',lower('manager',work/'manager.bc'))
  command(out,['clang-18','-O2','-ffunction-sections','-fdata-sections','-c',work/'native.bc','-o',work/'linux-native.o'],'linux-native');native.append(work/'linux-native.o')
  for v in (1,2):
   source=work/'source.bc'
   if v==2:command(out,['opt-18','-passes=default<O3>,verify',source,'-o',work/'source2.bc'],'v2-optimize');source=work/'source2.bc'
   command(out,[work/'version',source,work/f'v{v}-source.bc',f'v{v}_'],f'v{v}-names');provider=lower(f'v{v}',work/f'v{v}-source.bc',CANONICAL/'vmlinux.btf');emit(f'v{v}',provider)
   command(out,[*common,f'-DRT_HRTIMER_VARIANT={v}',f'-DRT_HRTIMER_UPDATE=v{v}_hrtimer_update_next_event',f'-DRT_HRTIMER_QUERY=v{v}___hrtimer_get_next_event','-emit-llvm','-c',HERE/'hrtimer_component.c','-o',work/f'entry{v}.bc'],f'entry{v}-source')
   current=lower(f'entry{v}',work/f'entry{v}.bc');command(out,[work/'imports',current,work/f'entry{v}-bound.bc',provider],f'entry{v}-imports');emit(f'entry{v}',work/f'entry{v}-bound.bc')
   # Check the separately compiled symbol/prototype/type-version contracts
   # first. These members need the entry's checked scalar argument context;
   # retain their full bodies as static subprograms of that one program.
   command(out,[work/'elf-link',work/f'linked{v}.o',work/f'v{v}.o',work/f'entry{v}.o'],f'link-component{v}')
   command(out,['llvm-link-18',provider,work/f'entry{v}-bound.bc','-o',work/f'closure{v}.bc'],f'assemble-closure{v}')
   command(out,[work/'context',work/f'closure{v}.bc',work/f'private{v}.bc','--scalar-computations','rt_hrtimer_entry','rt_hrtimer_owned','rt_hrtimer_hold','rt_hrtimer_license','rt_hrtimer_layout_old','rt_hrtimer_layout_new'],f'context-linkage{v}')
   command(out,['opt-18','-load-pass-plugin='+str(work/'compiler/subprograms.so'),'-passes=globaldce,ebpfos-component-subprograms,verify',work/f'private{v}.bc','-o',work/f'context{v}.bc'],f'context-subprograms{v}')
   emit(f'component{v}',work/f'context{v}.bc');command(out,['llvm-objdump-18','-dr',work/f'component{v}.o'],f'component{v}-disassembly')
   owned_type=('rt_hrtimer_record_v2' if v==2 else 'rt_hrtimer_record') if a.layout else 'rt_hrtimer_storage'
   command(out,[work/'contract',work/f'component{v}.o','rt_hrtimer_entry',work/f'contract{v}.bin',work/f'contract{v}.json','--storage-type',owned_type,'--storage-type','rt_hrtimer_hold',*(['--storage-schema',owned_type+'='+str(work/'schema.o')] if a.layout else [])],f'contract{v}')
   for ext in ('bin','json'):packed(out/f'contract{v}.{ext}.gz',(work/f'contract{v}.{ext}').read_bytes())
   command(out,[*common,'-DEBPFOS_LOAD_NATIVE_ORACLE',f'-DRT_HRTIMER_VARIANT={v}','-DRT_HRTIMER_UPDATE=hrtimer_update_next_event','-DRT_HRTIMER_QUERY=__hrtimer_get_next_event',f'-Drt_hrtimer_entry=native_hrtimer_entry_{v}','-Drt_hrtimer_owned=native_hrtimer_owned','-Drt_hrtimer_hold=native_hrtimer_hold',*layout_native,f'-Drt_hrtimer_license=native_hrtimer_license_{v}','-c',HERE/'hrtimer_component.c','-o',work/f'entry{v}-native.o'],f'entry{v}-native');native.append(work/f'entry{v}-native.o')
  command(out,['clang++-18','-O2','-Wall','-Wextra','-Werror','-static','-pthread','-Wl,--gc-sections','-DRT_OWNER_EFFECTS',*(['-DRT_OWNER_MIGRATION','-DRT_HRTIMER_LAYOUT'] if a.layout else []),'-I',HERE,'-I',work,'-I',ROOT/'kernel/tools/include/uapi',*includes,HERE/'hrtimer_control.cpp',*native,library,'-lelf','-lz','-lzstd','-o',work/'control'],'build-control')
  (work/'workload').write_bytes(retained_work_members(ROOT/'results/rt-vm-registered-direct-20261013-02',('workload',))['workload']);(work/'workload').chmod(0o755)
  image=a.kernel_build.resolve()/'arch/x86/boot/bzImage'
  packed(out/'context.json.gz',json.dumps(dict(members=MEMBERS,compiler=record['compiler'],runtime_plugin_overrides=record['runtime_plugin_overrides'],stages=record['lowering_stages'],image=str(image),image_sha256=hashlib.sha256(image.read_bytes()).hexdigest(),libbpf=str(library),libbpf_sha256=hashlib.sha256(library.read_bytes()).hexdigest(),layout=a.layout,scope='Two original Linux timer entries plus their complete helper, retained private state, compiled C load/registration/switch under BusyBox; no live Linux route or new WK admission metric.'),indent=2).encode())
  path=ROOT/'experiments/proto/archive/native-abi/percpu-gs-origin/run.py';spec=importlib.util.spec_from_file_location('transport',path);transport=importlib.util.module_from_spec(spec);spec.loader.exec_module(transport);packed(out/'transport.py.gz',path.read_bytes())
  for mode in ('native','compiled'):
   files={'control':work/'control','workload':work/'workload',**{f'component{v}.o':work/f'component{v}.o' for v in (1,2)},**{f'contract{v}.bin':work/f'contract{v}.bin' for v in (1,2)}}
   if mode=='compiled' or a.layout:files['manager.o']=work/'manager.o'
   if a.layout:files['pointer-offsets.bin']=work/'pointer-offsets.bin'
   launch=guest_launch(mode).replace('pcpu_block_update','hrtimer_update_next_event').replace('pcpu_alloc_noprof','__hrtimer_get_next_event')
   transport.guest(out,work,image,files,launch,mode)
   for name in ('control.rc','workload.rc'):assert gzip.decompress((out/mode/(name+'.gz')).read_bytes()).strip()==b'0',(mode,name)
   print(mode+' KVM complete',flush=True)
  for name in ('cases.csv','ownership.csv','held.csv','verdict.csv')+(('migrations.csv',) if a.layout else ()):assert gzip.decompress((out/'native'/(name+'.gz')).read_bytes())==gzip.decompress((out/'compiled'/(name+'.gz')).read_bytes()),name
  with tarfile.open(out/'work.tar.gz','w:gz',compresslevel=6) as archive:archive.add(work,arcname='work')
  shutil.rmtree(work)
 except Exception:packed(out/'failure.log.gz',traceback.format_exc().encode());raise
if __name__=='__main__':main()
