#!/usr/bin/env python3
"""Reuse unchanged CRC bodies; build independently bound measurement callers."""
import gzip,json,os,shlex,sys
from pathlib import Path
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[2]
sys.path.insert(0,str(ROOT/'archive/experiments/rt-component-runtime'))
from run_minmax import command,retained_work_members,CANONICAL
sys.path.insert(0,str(HERE.parent));from compiler_inputs import freeze_compiler
def prepare(out,source,requested):
 w=out/'work';w.mkdir();names={'base-prepared.bc','base.bc','native-source.o','candidate-native.o','unchanged.o','proposal.o','manager.o','required.bin','candidate.bin','prepare.so','elf-link','context_object','compiled_imports'}
 for name,data in retained_work_members(source,names).items():(w/name).write_bytes(data);(w/name).chmod(0o755)
 for name in ['api.h','component.cpp']:(w/name).write_bytes(gzip.decompress((source/(name+'.gz')).read_bytes()))
 headers=w/'snapshot/experiments/rt-component-runtime/sha-init';headers.mkdir(parents=True);runtime=w/'snapshot/runtime/link/compiled';runtime.mkdir(parents=True)
 for folder,names in [(headers,['manager.h','bound.h','fixture.h']),(runtime,['load.h','link.h'])]:
  for name in names:(folder/name).write_bytes(gzip.decompress((source/(name+'.gz')).read_bytes()))
 for name in ['measure.h','driver.cpp','control.cpp']:(w/name).write_bytes((HERE/name).read_bytes())
 compiler,identity,census=freeze_compiler(requested,w)
 context=json.loads(gzip.decompress((source/'context.json.gz').read_bytes()));context.update(caller_compiler_identity=identity,source_run=str(source),body_scope='retained fully lowered base-prepared.bc and unchanged/proposal objects; no source-body pass rerun',maximums=[1024,64],replays=8,blocks=32,lengths=[0,8,64,1024,8192],cost_scope='paired maximum-minus-quarter call windows; clocks surround caller loop and CRC export wrapper; owned input initialization and test API are outside inner timing; source calls, mutable CRC/counter state, loop and return accumulation remain included')
 (out/'context.json.gz').write_bytes(gzip.compress(json.dumps(context,indent=2).encode()))
 env=dict(os.environ,EBPFOS_TYPE_BTF=str(CANONICAL/'vmlinux.btf'),EBPFOS_STATIC_CALL_BTF=str(CANONICAL/'vmlinux.btf'),EBPFOS_ASM_FILES_FEATURES=str(CANONICAL/'feature-bits.tsv'),P_X86_TABLE=str(CANONICAL/'p-source-table.tsv'))
 for name in ['EBPFOS_NATIVE_SET','EBPFOS_NATIVE_INLINE_IR','EBPFOS_NATIVE_REGISTRY']:env.pop(name,None)
 common=['clang++-18','-std=c++17','-fno-exceptions','-fno-rtti','-target','x86_64-unknown-linux-gnu','-O2','-g','-fshort-wchar','-funsigned-char','-fno-vectorize','-fno-slp-vectorize','-I',w]
 command(out,['llc-18','-mtriple=bpf','-mcpu=v3','-filetype=obj',w/'base-prepared.bc','-o',w/'body.o'],'emit-retained-body')
 for maximum in [1024,64]:
  stem='caller-'+str(maximum);command(out,[*common,'-DWK_MAX_COUNT='+str(maximum),'-emit-llvm','-c',w/'driver.cpp','-o',w/(stem+'.bc')],stem+'-source')
  command(out,[w/'compiled_imports',w/(stem+'.bc'),w/(stem+'-bound.bc'),w/'base.bc'],stem+'-imports');current=w/(stem+'-bound.bc')
  command(out,[w/'context_object',current,w/(stem+'-context.bc'),'wk_crc_price_entry'],stem+'-context');current=w/(stem+'-context.bc')
  for stage,plugins,passes in identity['lowering_stages']:
   # Measurement loops remain ordinary bounded loops, as in the existing
   # witnessed-call fixture; retained Linux bodies already had every pass.
   passes=passes.replace(',ebpfos-bounded-loop-callbacks','');target=w/(stem+'-'+stage+'.bc');command(out,['opt-18',*['-load-pass-plugin='+str(compiler/(n+'.so'))for n in plugins],'-passes='+passes,current,'-o',target],stem+'-'+stage,env=env);current=target
  target=w/(stem+'-sections.bc');command(out,[w/'context_object',current,target,'wk_crc_price_entry'],stem+'-sections');current=target
  target=w/(stem+'-prepared.bc');command(out,['opt-18','-mtriple=bpf','-load-pass-plugin='+str(w/'prepare.so'),'-passes=ebpfos-component-elf,verify',current,'-o',target],stem+'-prepare')
  command(out,['llc-18','-mtriple=bpf','-mcpu=v3','-filetype=obj',target,'-o',w/(stem+'.o')],stem+'-emit');command(out,[w/'elf-link',w/('base-'+str(maximum)+'.o'),w/'body.o',w/(stem+'.o')],stem+'-link')
 for variant,number in [('original',1),('proposal',3)]:
  macros=['-Dwk_crc_owned=wk_crc_native_owned_'+variant,'-Drt_crc_apply=wk_crc_native_apply_'+variant,'-Dwk_crc_license=wk_crc_native_license_'+variant]
  command(out,['clang++-18','-std=c++17','-O2','-I',w,*macros,'-DWK_VARIANT='+str(number),*(['-Dcrc32_le=wk_crc_candidate']if variant=='proposal'else[]),'-c',w/'component.cpp','-o',w/('native-component-'+variant+'.o')],'native-component-'+variant)
  for maximum in [1024,64]:command(out,['clang++-18','-std=c++17','-O2','-I',w,*macros,'-DWK_NATIVE','-DWK_MAX_COUNT='+str(maximum),'-Dwk_crc_price_entry=wk_crc_native_'+variant,'-c',w/'driver.cpp','-o',w/(f'native-driver-{variant}-{maximum}.o')],f'native-driver-{variant}-{maximum}')
  command(out,['llvm-readelf-18','--relocs',w/('native-component-'+variant+'.o')],'native-component-'+variant+'-relocations')
  command(out,['llvm-readelf-18','--relocs',w/('native-driver-'+variant+'-1024.o')],'native-driver-'+variant+'-relocations')
 for maximum in [1024,64]:
  includes=['-I',w,'-I',headers,'-I',ROOT/'kernel/tools/lib','-I',ROOT/'kernel/tools/include','-I',ROOT/'kernel/tools/include/uapi']
  objects=[w/(f'native-{part}-{variant}'+('-'+str(maximum)if part=='driver'else'')+'.o')for part in ['component','driver']for variant in ['original','proposal']]
  command(out,['clang++-18','-std=c++17','-O2','-static',*includes,w/'control.cpp',*objects,w/'native-source.o',w/'candidate-native.o',CANONICAL/'libbpf-current-cc0b.a','-lelf','-lz','-lzstd','-o',w/('control-'+str(maximum))],'control-'+str(maximum))
 return w,context
