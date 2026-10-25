#!/usr/bin/env python3
"""Load and bind a separate verified BPF component through the compiled runtime."""
import argparse,csv,gzip,hashlib,importlib.util,io,json,os,shlex,sys,tarfile
from pathlib import Path
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[2]
sys.path.insert(0,str(HERE.parent))
from run_minmax import command,packed,CANONICAL

def main():
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('--out',type=Path,required=True);p.add_argument('--switch',action='store_true');p.add_argument('--effects',action='store_true');p.add_argument('--layout',action='store_true')
 p.add_argument('--source-run',type=Path,default=ROOT/'results/rt-sha-init-20261020-03')
 p.add_argument('--compiler',type=Path,default=ROOT/'.build/wk-whole-kernel/wk-open-image-20261019T194106Z')
 p.add_argument('--kernel-build',type=Path,default=ROOT/'.build/rt-sha-detach-image-20261020/image-c')
 p.add_argument('--libbpf',type=Path,default=Path('/workspaces/canonical/wk-live-20261017/runtime358/image/tools/bpf/resolve_btfids/libbpf/libbpf.a'),help='Bootstrap C++ libbpf archive; actual path/hash recorded separately from the L1 image')
 p.add_argument('--detach-window',action='store_true');p.add_argument('--legacy-close',action='store_true')
 a=p.parse_args();a.effects|=a.layout or a.detach_window;a.switch|=a.effects;out=a.out.resolve();out.mkdir();w=out/'work';w.mkdir()
 if a.legacy_close and not a.detach_window:p.error('--legacy-close is only the controlled inverse-window counterexample')
 for n in ('run_bound.py','bound.c','caller.c','bound.h','bound_control.cpp','fixture.h','manager.c','manager.h'):packed(out/(n+'.gz'),(HERE/n).read_bytes())
 for n in ('load.c','load.h','link.c','link.h'):packed(out/(n+'.gz'),(ROOT/'runtime/link/compiled'/n).read_bytes())
 if a.switch:
  packed(out/'switch_control.h.gz',(HERE/'switch_control.h').read_bytes())
  for n in ('program','extension','execution','execution_writer','drain','effects'):
   for suffix in ('.c','.h'):
    path=ROOT/'runtime/link/compiled'/(n+suffix)
    if path.exists():packed(out/(path.name+'.gz'),path.read_bytes())
 if a.layout:
  for n in ('layout_types.h','layout_schema.c','layout_storage.c','layout_component.c','layout_control.h'):packed(out/(n+'.gz'),(HERE/n).read_bytes())
  for n in ('migration','extension_layout'):
   for suffix in ('.c','.h'):packed(out/(n+suffix+'.gz'),(ROOT/'runtime/link/compiled'/(n+suffix)).read_bytes())
  for n in ('append_layout.cpp','typed_migration.cpp','value_relayout.cpp','layout_metadata.h','value_layout.h'):packed(out/(n+'.gz'),(ROOT/'tools/componentizer/migrate'/n).read_bytes())
 if a.detach_window:packed(out/'detach_control.h.gz',(HERE/'detach_control.h').read_bytes())
 context=json.loads(gzip.decompress((a.source_run/'context.json.gz').read_bytes()));stages=context['stages']
 # Cold runtime loops have source bounds and can be checked directly by the
 # stock verifier. Keep their actual loops instead of outlining callbacks;
 # all typing, source checks and verifier budgets remain the same.
 runtime_stages=[(stage,plugins,passes.replace('ebpfos-bounded-loop-callbacks,','')) for stage,plugins,passes in stages]
 image=a.kernel_build/'arch/x86/boot/bzImage'
 library=a.libbpf or a.kernel_build/'tools/bpf/resolve_btfids/libbpf/libbpf.a'
 context.update(source_run=str(a.source_run),runtime_stages=runtime_stages,
  image=str(image.resolve()),image_sha256=hashlib.sha256(image.read_bytes()).hexdigest(),
  libbpf=str(library.resolve()),libbpf_sha256=hashlib.sha256(library.read_bytes()).hexdigest(),
  compiler={n:hashlib.sha256((a.compiler/n).read_bytes()).hexdigest() for n in sorted({p+'.so' for _,plugins,_ in stages for p in plugins})},
  layout=a.layout,detach_window=a.detach_window,legacy_close=a.legacy_close)
 packed(out/'context.json.gz',json.dumps(context,indent=2).encode())
 (w/'source.bc').write_bytes(gzip.decompress((a.source_run/'source.bc.gz').read_bytes()))
 flags=shlex.split(command(out,['llvm-config-18','--cxxflags','--ldflags','--system-libs','--libs','core','passes','irreader','bitwriter','transformutils'],'llvm-flags').decode())
 includes=['-I',ROOT/'kernel/tools/lib','-I',ROOT/'kernel/tools/include']
 link=ROOT/'tools/componentizer/component_link'
 command(out,['clang++-18',*flags,'-std=c++17','-O2','-fPIC','-shared',*includes,link/'elf_prepare.cpp','-l:libbpf.so.1','-lelf','-lz','-o',w/'prepare.so'],'build-prepare')
 command(out,['clang++-18',*flags,'-std=c++17','-O2','-fexceptions',*includes,link/'runtime_contract.cpp',ROOT/'tools/ownership/btf_model.cpp',library,'-lelf','-lz','-lzstd','-o',w/'contract'],'build-contract')
 command(out,['clang++-18',*flags,'-std=c++17','-O2','-fexceptions',*includes,link/'elf_link.cpp',ROOT/'tools/ownership/btf_model.cpp',library,'-lelf','-lz','-lzstd','-o',w/'elf-link'],'build-linker')
 common=['clang-18','-target','x86_64-unknown-linux-gnu','-O2','-g','-fshort-wchar','-funsigned-char','-fno-vectorize','-fno-slp-vectorize','-I',HERE,'-I',ROOT/'kernel/tools/include/uapi']
 if a.switch:common.append('-DRT_SHA_SWITCH')
 if a.effects:common.append('-DRT_SHA_EFFECTS')
 if a.detach_window:common.append('-DRT_SHA_DETACH_WINDOW')
 if a.legacy_close:
  legacy=ROOT/'results/rt-sha-effects-20261020-03/extension.c.gz'
  (w/'legacy-extension.c').write_bytes(gzip.decompress(legacy.read_bytes()));(out/'extension.c.gz').write_bytes(legacy.read_bytes())
  common+=['-I',ROOT/'runtime/link/compiled']
 if a.layout:
  common.append('-DRT_SHA_LAYOUT')
  for name in ('append_layout','typed_migration'):
   command(out,['clang++-18',*flags,'-std=c++17','-O2','-fexceptions',*includes,ROOT/f'tools/componentizer/migrate/{name}.cpp',ROOT/'tools/ownership/btf_model.cpp',library,'-lelf','-lz','-lzstd','-o',w/name],'build-'+name)
  command(out,['clang-18','-target','bpf','-O2','-g','-I',HERE,'-c',HERE/'layout_schema.c','-o',w/'schema.o'],'layout-schema')
  command(out,[w/'append_layout',w/'source.bc',w/'schema.o','sha224_ctx',w/'schema.o','sha224_ctx_v2',w/'new-source.bc',w/'relayout.json'],'relayout-source')
  command(out,[w/'typed_migration',w/'schema.o','sha224_ctx',w/'schema.o','sha224_ctx_v2','layout_types.h','reserved=0',w/'generated.c',w/'migration.json'],'generate-migration')
  for n in ('schema.o','new-source.bc','generated.c','migration.json','relayout.json'):packed(out/(n+'.gz'),(w/n).read_bytes())
 env=dict(os.environ,EBPFOS_TYPE_BTF=str(CANONICAL/'vmlinux.btf'),EBPFOS_STATIC_CALL_BTF=str(CANONICAL/'vmlinux.btf'),EBPFOS_ASM_FILES_FEATURES=str(CANONICAL/'feature-bits.tsv'),P_X86_TABLE=str(CANONICAL/'p-source-table.tsv'))
 def lower(name,current,exports,recipe=stages):
  command(out,[a.source_run/'work/context_object',current,w/(name+'-context.bc'),*exports],name+'-context');current=w/(name+'-context.bc')
  for stage,plugins,passes in recipe:
   target=w/(name+'-'+stage+'.bc');command(out,['opt-18',*['-load-pass-plugin='+str(a.compiler/(n+'.so')) for n in plugins],'-passes='+passes,current,'-o',target],name+'-'+stage,env=env);current=target
  command(out,['opt-18','-mtriple=bpf','-load-pass-plugin='+str(w/'prepare.so'),'-passes=ebpfos-component-elf,verify',current,'-o',w/(name+'-prepared.bc')],name+'-prepare')
  command(out,['llc-18','-mtriple=bpf','-mcpu=v3','-filetype=obj',w/(name+'-prepared.bc'),'-o',w/(name+'.o')],name+'-emit')
  packed(out/(name+'.o.gz'),(w/(name+'.o')).read_bytes());command(out,['llvm-objdump-18','-dr',w/(name+'.o')],name+'-disassembly')
 for name,extra,exports in [('base',[],['rt_sha_apply','rt_sha_bound_entry','rt_sha_owned','rt_sha_license']),('provider',['-DRT_SHA_VARIANT=2','-DRT_SHA_EXTENSION'],['rt_sha_apply','rt_sha_owned','rt_sha_license'])]:
  if a.layout:exports=['rt_sha_apply','rt_sha_license','rt_sha256_owned','rt_sha224_owned','rt_sha_counters','rt_sha_new_owned']
  selected=w/('new-source.bc' if a.layout and name=='provider' else 'source.bc')
  command(out,[*common,*extra,*(['-DRT_SHA_LAYOUT_NEW'] if a.layout and name=='provider' else []),'-emit-llvm','-c',HERE/('layout_component.c' if a.layout else 'bound.c'),'-o',w/(name+'-caller.bc')],name+'-source')
  if a.layout and name=='provider':
   try:command(out,[a.source_run/'work/compiled_imports',w/'base-caller.bc',w/'stale-layout.bc',selected],'refuse-stale-layout')
   except RuntimeError:
    if b'incompatible logical source prototype: sha224_init' not in gzip.decompress((out/'refuse-stale-layout.log.gz').read_bytes()):raise
   else:raise RuntimeError('old caller accepted against changed source layout')
  command(out,[a.source_run/'work/compiled_imports',w/(name+'-caller.bc'),w/(name+'-bound.bc'),selected],name+'-imports')
  command(out,['llvm-link-18',w/(name+'-bound.bc'),selected,'-o',w/(name+'.bc')],name+'-compose');lower(name,w/(name+'.bc'),exports)
  if name=='base':
   command(out,[*common,'-emit-llvm','-c',HERE/'caller.c','-o',w/'caller-source.bc'],'caller-source')
   command(out,[a.source_run/'work/compiled_imports',w/'caller-source.bc',w/'caller-bound.bc',w/'base.bc'],'caller-source-imports')
   lower('caller',w/'caller-bound.bc',['rt_sha_bound_entry',*(['rt_sha_hold'] if a.switch else [])])
   (w/'base-provider.o').write_bytes((w/'base.o').read_bytes())
   command(out,[w/'elf-link',w/'base-linked.o',w/'base-provider.o',w/'caller.o'],'link-independent-caller')
   (w/'base.o').write_bytes((w/'base-linked.o').read_bytes());packed(out/'base.o.gz',(w/'base.o').read_bytes())
  owned_type=('sha224_ctx' if name=='base' else 'sha224_ctx_v2') if a.layout else 'rt_sha_state'
  command(out,[w/'contract',w/(name+'.o'),'rt_sha_apply',w/('required.bin' if name=='base' else 'candidate.bin'),w/(name+'-contract.json'),'--storage-type',owned_type],name+'-contract')
 for n in ('required.bin','candidate.bin','base-contract.json','provider-contract.json'):packed(out/(n+'.gz'),(w/n).read_bytes())
 if not a.layout and (w/'required.bin').read_bytes()!=(w/'candidate.bin').read_bytes():raise RuntimeError('component contracts differ')
 if a.layout and (w/'required.bin').read_bytes()[32:64]!=(w/'candidate.bin').read_bytes()[32:64]:raise RuntimeError('layout update changes callable prototype')
 native=[];units=[]
 native_layout=['-Drt_sha256_owned=native_sha256_owned','-Drt_sha_new_owned=native_sha_new_owned','-Drt_sha224_owned=native_sha224_owned','-Drt_sha_counters=native_sha_counters'] if a.layout else []
 for name,path in [(n,ROOT/'runtime/link/compiled'/(n+'.c')) for n in ('load','link',*(('program','extension','execution','drain','effects') if a.switch else ()),*(('migration','extension_layout') if a.layout else ()))]+[('manager',HERE/'manager.c')]+([('generated',w/'generated.c'),('layout-storage',HERE/'layout_storage.c')] if a.layout else []):
  if a.legacy_close and name=='extension':path=w/'legacy-extension.c'
  command(out,[*common,'-emit-llvm','-c',path,'-o',w/(name+'.bc')],name+'-source');units.append(w/(name+'.bc'))
  command(out,[*common,*native_layout,'-DEBPFOS_LOAD_NATIVE_ORACLE','-Drt_sha_manager=native_sha_manager','-Drt_sha_manager_state=native_sha_manager_state','-Drt_sha_inverse_hold=native_sha_inverse_hold','-c',path,'-o',w/(name+'-native.o')],name+'-native');native.append(w/(name+'-native.o'))
 command(out,['llvm-link-18',*units,'-o',w/'manager-linked.bc'],'manager-compose');lower('manager',w/'manager-linked.bc',['rt_sha_manager','rt_sha_manager_state','rt_sha_manager_license',*(['rt_sha256_owned','rt_sha_new_owned','rt_sha224_owned','rt_sha_counters'] if a.layout else []),*(['rt_sha_inverse_hold'] if a.detach_window else [])],runtime_stages)
 for v in (1,2):
  command(out,[*common,*native_layout,*(['-DRT_SHA_LAYOUT_NEW'] if a.layout and v==2 else []),'-DEBPFOS_LOAD_NATIVE_ORACLE',f'-DRT_SHA_VARIANT={v}',f'-Drt_sha_apply=native_sha_apply{v}',f'-Drt_sha_bound_entry=native_sha_bound_entry{v}','-Drt_sha_owned=native_sha_owned',f'-Drt_sha_license=native_sha_license{v}','-c',HERE/('layout_component.c' if a.layout else 'bound.c'),'-o',w/f'native{v}.o'],f'native{v}');native.append(w/f'native{v}.o')
  command(out,[*common,'-DEBPFOS_LOAD_NATIVE_ORACLE',f'-DRT_SHA_VARIANT={v}',f'-Drt_sha_apply=native_sha_apply{v}',f'-Drt_sha_bound_entry=native_sha_bound_entry{v}','-Drt_sha_hold=native_sha_hold','-c',HERE/'caller.c','-o',w/f'native-caller{v}.o'],f'native-caller{v}');native.append(w/f'native-caller{v}.o')
 command(out,['clang-18','-O2','-c',w/'source.bc','-o',w/'native-source.o'],'native-linux');native.append(w/'native-source.o')
 command(out,['clang++-18','-O2','-Wall','-Wextra','-Werror','-static','-pthread',*(['-DRT_SHA_SWITCH'] if a.switch else []),*(['-DRT_SHA_EFFECTS'] if a.effects else []),*(['-DRT_SHA_LAYOUT'] if a.layout else []),*(['-DRT_SHA_DETACH_WINDOW'] if a.detach_window else []),*includes,'-I',HERE,HERE/'bound_control.cpp',*native,library,'-lelf','-lz','-lzstd','-o',w/'control'],'control')
 path=ROOT/'experiments/proto/archive/native-abi/percpu-gs-origin/run.py';spec=importlib.util.spec_from_file_location('bound_transport',path);transport=importlib.util.module_from_spec(spec);spec.loader.exec_module(transport)
 for mode in ('native','compiled'):
  files={n:w/n for n in ('control','base.o','provider.o','manager.o','required.bin','candidate.bin')}
  transport.guest(out,w,image,files,'/control '+mode+' > /output/cases.csv 2> /output/control.log\necho $? > /output/control.rc',mode)
  expected=b'27' if a.legacy_close and mode=='compiled' else b'0'
  if gzip.decompress((out/mode/'control.rc.gz').read_bytes()).strip()!=expected:raise RuntimeError(mode+' failed')
  print(mode+' KVM complete',flush=True)
 if a.legacy_close:
  results={mode:next(csv.DictReader(io.StringIO(gzip.decompress((out/mode/'results.csv.gz').read_bytes()).decode()))) for mode in ('native','compiled')}
  if results['native']['wrong_selected_version']!='0' or results['compiled']['wrong_selected_version']!='32':raise RuntimeError('legacy inverse-window failure not reproduced')
  print('legacy compiled inverse exposes32 wrong-version calls before manager return',flush=True)
  return
 for name in ('cases.csv','results.csv',*(('migrations.csv',) if a.layout else (('benchmark-states.csv',) if a.switch and not a.detach_window else ())),*(('effects.csv',) if a.effects and not a.layout and not a.detach_window else ())):
  if gzip.decompress((out/'native'/(name+'.gz')).read_bytes())!=gzip.decompress((out/'compiled'/(name+'.gz')).read_bytes()):raise RuntimeError(name+' differs')
 print('native/eBPF calls and publication outcomes match',flush=True)
 with tarfile.open(out/'work.tar.gz','w:gz') as archive:archive.add(w,arcname='work')

if __name__=='__main__':main()
