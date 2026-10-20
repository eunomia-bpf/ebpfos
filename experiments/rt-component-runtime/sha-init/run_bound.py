#!/usr/bin/env python3
"""Load and bind a separate verified BPF component through the compiled runtime."""
import argparse,gzip,hashlib,importlib.util,json,os,shlex,sys,tarfile
from pathlib import Path
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[2]
sys.path.insert(0,str(HERE.parent))
from run_minmax import command,packed,CANONICAL

def main():
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('--out',type=Path,required=True);p.add_argument('--switch',action='store_true');p.add_argument('--effects',action='store_true')
 p.add_argument('--source-run',type=Path,default=ROOT/'results/rt-sha-init-20261020-03')
 p.add_argument('--compiler',type=Path,default=ROOT/'.build/wk-whole-kernel/wk-open-image-20261019T194106Z')
 p.add_argument('--kernel-build',type=Path,default=Path('/workspaces/canonical/wk-live-20261017/runtime358/image'))
 a=p.parse_args();a.switch|=a.effects;out=a.out.resolve();out.mkdir();w=out/'work';w.mkdir()
 for n in ('run_bound.py','bound.c','caller.c','bound.h','bound_control.cpp','fixture.h','manager.c','manager.h'):packed(out/(n+'.gz'),(HERE/n).read_bytes())
 for n in ('load.c','load.h','link.c','link.h'):packed(out/(n+'.gz'),(ROOT/'runtime/compiled'/n).read_bytes())
 if a.switch:
  packed(out/'switch_control.h.gz',(HERE/'switch_control.h').read_bytes())
  for n in ('program','extension','execution','execution_writer','drain','effects'):
   for suffix in ('.c','.h'):
    path=ROOT/'runtime/compiled'/(n+suffix)
    if path.exists():packed(out/(path.name+'.gz'),path.read_bytes())
 context=json.loads(gzip.decompress((a.source_run/'context.json.gz').read_bytes()));stages=context['stages']
 # Cold runtime loops have source bounds and can be checked directly by the
 # stock verifier. Keep their actual loops instead of outlining callbacks;
 # all typing, source checks and verifier budgets remain the same.
 runtime_stages=[(stage,plugins,passes.replace('ebpfos-bounded-loop-callbacks,','')) for stage,plugins,passes in stages]
 packed(out/'context.json.gz',json.dumps(dict(source_run=str(a.source_run),runtime_stages=runtime_stages,**context),indent=2).encode())
 (w/'source.bc').write_bytes(gzip.decompress((a.source_run/'source.bc.gz').read_bytes()))
 flags=shlex.split(command(out,['llvm-config-18','--cxxflags','--ldflags','--system-libs','--libs','core','passes','irreader','bitwriter','transformutils'],'llvm-flags').decode())
 includes=['-I',ROOT/'kernel/tools/lib','-I',ROOT/'kernel/tools/include']
 library=a.kernel_build/'tools/bpf/resolve_btfids/libbpf/libbpf.a'
 link=ROOT/'tools/componentizer/component_link'
 command(out,['clang++-18',*flags,'-std=c++17','-O2','-fPIC','-shared',*includes,link/'elf_prepare.cpp','-l:libbpf.so.1','-lelf','-lz','-o',w/'prepare.so'],'build-prepare')
 command(out,['clang++-18',*flags,'-std=c++17','-O2','-fexceptions',*includes,link/'runtime_contract.cpp',ROOT/'tools/ownership/btf_model.cpp',library,'-lelf','-lz','-lzstd','-o',w/'contract'],'build-contract')
 command(out,['clang++-18',*flags,'-std=c++17','-O2','-fexceptions',*includes,link/'elf_link.cpp',ROOT/'tools/ownership/btf_model.cpp',library,'-lelf','-lz','-lzstd','-o',w/'elf-link'],'build-linker')
 common=['clang-18','-target','x86_64-unknown-linux-gnu','-O2','-g','-fshort-wchar','-funsigned-char','-fno-vectorize','-fno-slp-vectorize','-I',HERE,'-I',ROOT/'kernel/tools/include/uapi']
 if a.switch:common.append('-DRT_SHA_SWITCH')
 if a.effects:common.append('-DRT_SHA_EFFECTS')
 env=dict(os.environ,EBPFOS_TYPE_BTF=str(CANONICAL/'vmlinux.btf'),EBPFOS_STATIC_CALL_BTF=str(CANONICAL/'vmlinux.btf'),EBPFOS_ASM_FILES_FEATURES=str(CANONICAL/'feature-bits.tsv'),P_X86_TABLE=str(CANONICAL/'p-source-table.tsv'))
 def lower(name,current,exports,recipe=stages):
  command(out,[a.source_run/'work/context_object',current,w/(name+'-context.bc'),*exports],name+'-context');current=w/(name+'-context.bc')
  for stage,plugins,passes in recipe:
   target=w/(name+'-'+stage+'.bc');command(out,['opt-18',*['-load-pass-plugin='+str(a.compiler/(n+'.so')) for n in plugins],'-passes='+passes,current,'-o',target],name+'-'+stage,env=env);current=target
  command(out,['opt-18','-mtriple=bpf','-load-pass-plugin='+str(w/'prepare.so'),'-passes=ebpfos-component-elf,verify',current,'-o',w/(name+'-prepared.bc')],name+'-prepare')
  command(out,['llc-18','-mtriple=bpf','-mcpu=v3','-filetype=obj',w/(name+'-prepared.bc'),'-o',w/(name+'.o')],name+'-emit')
  packed(out/(name+'.o.gz'),(w/(name+'.o')).read_bytes());command(out,['llvm-objdump-18','-dr',w/(name+'.o')],name+'-disassembly')
 for name,extra,exports in [('base',[],['rt_sha_apply','rt_sha_bound_entry','rt_sha_owned','rt_sha_license']),('provider',['-DRT_SHA_VARIANT=2','-DRT_SHA_EXTENSION'],['rt_sha_apply','rt_sha_owned','rt_sha_license'])]:
  command(out,[*common,*extra,'-emit-llvm','-c',HERE/'bound.c','-o',w/(name+'-caller.bc')],name+'-source')
  command(out,[a.source_run/'work/compiled_imports',w/(name+'-caller.bc'),w/(name+'-bound.bc'),w/'source.bc'],name+'-imports')
  command(out,['llvm-link-18',w/(name+'-bound.bc'),w/'source.bc','-o',w/(name+'.bc')],name+'-compose');lower(name,w/(name+'.bc'),exports)
  if name=='base':
   command(out,[*common,'-emit-llvm','-c',HERE/'caller.c','-o',w/'caller-source.bc'],'caller-source')
   command(out,[a.source_run/'work/compiled_imports',w/'caller-source.bc',w/'caller-bound.bc',w/'base.bc'],'caller-source-imports')
   lower('caller',w/'caller-bound.bc',['rt_sha_bound_entry',*(['rt_sha_hold'] if a.switch else [])])
   (w/'base-provider.o').write_bytes((w/'base.o').read_bytes())
   command(out,[w/'elf-link',w/'base-linked.o',w/'base-provider.o',w/'caller.o'],'link-independent-caller')
   (w/'base.o').write_bytes((w/'base-linked.o').read_bytes());packed(out/'base.o.gz',(w/'base.o').read_bytes())
  command(out,[w/'contract',w/(name+'.o'),'rt_sha_apply',w/('required.bin' if name=='base' else 'candidate.bin'),w/(name+'-contract.json'),'--storage-type','rt_sha_state'],name+'-contract')
 for n in ('required.bin','candidate.bin','base-contract.json','provider-contract.json'):packed(out/(n+'.gz'),(w/n).read_bytes())
 if (w/'required.bin').read_bytes()!=(w/'candidate.bin').read_bytes():raise RuntimeError('component contracts differ')
 native=[];units=[]
 for name,path in [(n,ROOT/'runtime/compiled'/(n+'.c')) for n in ('load','link',*(('program','extension','execution','drain','effects') if a.switch else ()))]+[('manager',HERE/'manager.c')]:
  command(out,[*common,'-emit-llvm','-c',path,'-o',w/(name+'.bc')],name+'-source');units.append(w/(name+'.bc'))
  command(out,[*common,'-DEBPFOS_LOAD_NATIVE_ORACLE','-Drt_sha_manager=native_sha_manager','-Drt_sha_manager_state=native_sha_manager_state','-c',path,'-o',w/(name+'-native.o')],name+'-native');native.append(w/(name+'-native.o'))
 command(out,['llvm-link-18',*units,'-o',w/'manager-linked.bc'],'manager-compose');lower('manager',w/'manager-linked.bc',['rt_sha_manager','rt_sha_manager_state','rt_sha_manager_license'],runtime_stages)
 for v in (1,2):
  command(out,[*common,'-DEBPFOS_LOAD_NATIVE_ORACLE',f'-DRT_SHA_VARIANT={v}',f'-Drt_sha_apply=native_sha_apply{v}',f'-Drt_sha_bound_entry=native_sha_bound_entry{v}','-Drt_sha_owned=native_sha_owned',f'-Drt_sha_license=native_sha_license{v}','-c',HERE/'bound.c','-o',w/f'native{v}.o'],f'native{v}');native.append(w/f'native{v}.o')
  command(out,[*common,'-DEBPFOS_LOAD_NATIVE_ORACLE',f'-DRT_SHA_VARIANT={v}',f'-Drt_sha_apply=native_sha_apply{v}',f'-Drt_sha_bound_entry=native_sha_bound_entry{v}','-Drt_sha_hold=native_sha_hold','-c',HERE/'caller.c','-o',w/f'native-caller{v}.o'],f'native-caller{v}');native.append(w/f'native-caller{v}.o')
 command(out,['clang-18','-O2','-c',w/'source.bc','-o',w/'native-source.o'],'native-linux');native.append(w/'native-source.o')
 command(out,['clang++-18','-O2','-Wall','-Wextra','-Werror','-static','-pthread',*(['-DRT_SHA_SWITCH'] if a.switch else []),*(['-DRT_SHA_EFFECTS'] if a.effects else []),*includes,'-I',HERE,HERE/'bound_control.cpp',*native,library,'-lelf','-lz','-lzstd','-o',w/'control'],'control')
 path=ROOT/'experiments/proto/archive/native-abi/percpu-gs-origin/run.py';spec=importlib.util.spec_from_file_location('bound_transport',path);transport=importlib.util.module_from_spec(spec);spec.loader.exec_module(transport)
 for mode in ('native','compiled'):
  files={n:w/n for n in ('control','base.o','provider.o','manager.o','required.bin','candidate.bin')}
  transport.guest(out,w,a.kernel_build/'arch/x86/boot/bzImage',files,'/control '+mode+' > /output/cases.csv 2> /output/control.log\necho $? > /output/control.rc',mode)
  if gzip.decompress((out/mode/'control.rc.gz').read_bytes()).strip()!=b'0':raise RuntimeError(mode+' failed')
  print(mode+' KVM complete',flush=True)
 for name in ('cases.csv','results.csv',*(('benchmark-states.csv',) if a.switch else ()),*(('effects.csv',) if a.effects else ())):
  if gzip.decompress((out/'native'/(name+'.gz')).read_bytes())!=gzip.decompress((out/'compiled'/(name+'.gz')).read_bytes()):raise RuntimeError(name+' differs')
 print('native/eBPF calls and publication outcomes match',flush=True)
 with tarfile.open(out/'work.tar.gz','w:gz') as archive:archive.add(w,arcname='work')

if __name__=='__main__':main()
