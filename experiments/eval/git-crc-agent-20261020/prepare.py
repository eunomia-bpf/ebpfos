#!/usr/bin/env python3
"""Compile unchanged Linux CRC, a complete source proposal, and a Git adapter."""
import gzip,importlib.util,json,os,random,shlex,sys,time
from pathlib import Path
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[2]
sys.path.insert(0,str(ROOT/'experiments/rt-component-runtime'))
from run_minmax import command,packed,retained_work_members,CANONICAL
sys.path.insert(0,str(HERE.parent));from compiler_inputs import freeze_compiler
IMAGE=Path('/workspaces/canonical/wk-live-20261017/runtime358/image')
def prepare(out,compiler,source_run=None,object_bytes=2048,*,candidate=None,baseline=None,work=None):
 started=time.monotonic();w=Path(work)if work else out/'work';w.mkdir();source=ROOT/'results/wk-openssl-batch-20261020-03'
 tools=retained_work_members(source,{'manager.o','prepare.so','elf-link','contract','context_object','compiled_imports','export_abi'})
 for name,data in tools.items():(w/name).write_bytes(data);(w/name).chmod(0o755)
 headers=w/'snapshot/experiments/rt-component-runtime/sha-init';headers.mkdir(parents=True);runtime=w/'snapshot/runtime/link/compiled';runtime.mkdir(parents=True)
 for folder,names in [(headers,['manager.h','bound.h','fixture.h']),(runtime,['load.h','link.h'])]:
  for name in names:
   data=gzip.decompress((source/(name+'.gz')).read_bytes());(folder/name).write_bytes(data);packed(out/(name+'.gz'),data)
 compiler,identity,census=freeze_compiler(compiler,w);packed(out/'context.json.gz',json.dumps(dict(compiler_identity=identity,census=str(census),image=str(IMAGE/'arch/x86/boot/bzImage'),scope='hook-free BPF-to-BPF CRC component; public userspace zlib adapter; native Linux kernel remains a separate oracle, no native kernel entry binding')).encode())
 flags=shlex.split(command(out,['llvm-config-18','--cxxflags','--ldflags','--system-libs','--libs','core','irreader','bitwriter'],'llvm-flags').decode())
 # The packaged CRC exposed a stale public debug scope on an already-local
 # loop helper. Use the existing scope remapper in the context packager.
 packager=ROOT/'tools/componentizer/component_link/context_object.cpp';dependencies=w/'context-dependencies.d'
 command(out,['clang++-18',*flags,'-std=c++17','-O2','-MMD','-MF',dependencies,packager,'-o',w/'context-probe'],'context-dependencies')
 for name in dependencies.read_text().replace('\\\n',' ').split(':',1)[1].split():
  path=Path(name)
  if path.is_relative_to(ROOT/'tools'):
   target=w/'snapshot'/path.relative_to(ROOT);target.parent.mkdir(parents=True,exist_ok=True);target.write_bytes(path.read_bytes())
 command(out,['clang++-18',*flags,'-std=c++17','-O2',w/'snapshot'/packager.relative_to(ROOT),'-o',w/'context_object'],'build-context-packager')
 command(out,[sys.executable,HERE/'test_linkage.py','--context',w/'context_object','--linker',w/'elf-link'],'linkage-regression')
 command(out,['clang++-18',*flags,'-std=c++17','-O2',HERE.parent/'openssl-batch-20261020/optimize.cpp','-o',w/'native-clean'],'build-native-cleaner')
 if source_run:(w/'source.bc').write_bytes(gzip.decompress((source_run/'source.bc.gz').read_bytes()))
 else:
  command(out,[compiler/'units','--input',CANONICAL/'linked-ir.bc','--out',w/'selected','--select-function=crc32_le'],'extract-source')
  command(out,['llvm-link-18',*sorted((w/'selected').glob('*.bc')),'-o',w/'selected.bc'],'join-source')
  command(out,[w/'export_abi',w/'selected.bc',w/'source.bc'],'source-abi')
 packed(out/'source.bc.gz',(w/'source.bc').read_bytes())
 includes=['-I',HERE,'-I',headers,'-I',ROOT/'kernel/tools/lib','-I',ROOT/'kernel/tools/include','-I',ROOT/'kernel/tools/include/uapi']
 common=['clang++-18','-std=c++17','-fno-exceptions','-fno-rtti','-target','x86_64-unknown-linux-gnu','-O2','-g','-fshort-wchar','-funsigned-char','-fno-vectorize','-fno-slp-vectorize',*includes]
 env=dict(os.environ,EBPFOS_TYPE_BTF=str(CANONICAL/'vmlinux.btf'),EBPFOS_STATIC_CALL_BTF=str(CANONICAL/'vmlinux.btf'),EBPFOS_ASM_FILES_FEATURES=str(CANONICAL/'feature-bits.tsv'),P_X86_TABLE=str(CANONICAL/'p-source-table.tsv'))
 for name in ['EBPFOS_NATIVE_SET','EBPFOS_NATIVE_INLINE_IR','EBPFOS_NATIVE_REGISTRY']:env.pop(name,None)
 def lower(name,current,exports):
  target=w/(name+'-context.bc');command(out,[w/'context_object',current,target,*exports],name+'-context');current=target
  for stage,plugins,passes in identity['lowering_stages']:
   target=w/(name+'-'+stage+'.bc');command(out,['opt-18',*['-load-pass-plugin='+str(compiler/(n+'.so'))for n in plugins],'-passes='+passes,current,'-o',target],name+'-'+stage,env=env);current=target
  normalized=w/(name+'-sections.bc');command(out,[w/'context_object',current,normalized,*exports],name+'-sections')
  target=w/(name+'-prepared.bc');command(out,['opt-18','-mtriple=bpf','-load-pass-plugin='+str(w/'prepare.so'),'-passes=ebpfos-component-elf,verify',normalized,'-o',target],name+'-prepare')
  command(out,['llc-18','-mtriple=bpf','-mcpu=v3','-filetype=obj',target,'-o',w/(name+'.o')],name+'-emit');packed(out/(name+'.o.gz'),(w/(name+'.o')).read_bytes())
 candidate=Path(candidate)if candidate else HERE/'candidate.cpp'
 command(out,[*common,'-emit-llvm','-c',candidate,'-o',w/'candidate-source.bc'],'candidate-source')
 if baseline:command(out,[*common,'-emit-llvm','-c',baseline,'-o',w/'baseline-source.bc'],'baseline-source')
 for name,variant,extension in [('base',1,False),('unchanged',2,True),('proposal',3,True)]:
  command(out,[*common,'-DWK_VARIANT='+str(variant),*(['-DWK_EXTENSION']if extension else []),'-emit-llvm','-c',HERE/'component.cpp','-o',w/(name+'-wrapper.bc')],name+'-source')
  source_ir=w/('candidate-source.bc'if name=='proposal'else'baseline-source.bc'if baseline else'source.bc')
  command(out,[w/'compiled_imports',w/(name+'-wrapper.bc'),w/(name+'-bound.bc'),source_ir],name+'-imports')
  command(out,['llvm-link-18',w/(name+'-bound.bc'),source_ir,'-o',w/(name+'.bc')],name+'-compose')
  lower(name,w/(name+'.bc'),['rt_crc_apply','crc32_le','wk_crc_owned','wk_crc_license'])
 command(out,[*common,'-emit-llvm','-c',HERE/'caller.cpp','-o',w/'caller.bc'],'caller-source')
 command(out,[w/'compiled_imports',w/'caller.bc',w/'caller-bound.bc',w/'base.bc'],'caller-imports');lower('caller',w/'caller-bound.bc',['wk_crc_entry'])
 command(out,[w/'elf-link',w/'linked.o',w/'base.o',w/'caller.o'],'link-independent-caller');(w/'base.o').write_bytes((w/'linked.o').read_bytes());packed(out/'base.o.gz',(w/'base.o').read_bytes())
 for name,contract in [('base','required'),('proposal','candidate')]:
  command(out,[w/'contract',w/(name+'.o'),'rt_crc_apply',w/(contract+'.bin'),w/(name+'-contract.json'),'--storage-type','wk_crc_owner'],name+'-contract');packed(out/(contract+'.bin.gz'),(w/(contract+'.bin')).read_bytes())
 if (w/'required.bin').read_bytes()!=(w/'candidate.bin').read_bytes():raise RuntimeError('proposal changes the typed export or owned storage layout')
 command(out,[w/'native-clean',w/'source.bc',w/'native-clean.bc','native-no-fentry'],'native-no-fentry')
 command(out,['clang-18','-O2','-fPIC','-c',w/'native-clean.bc','-o',w/'native-source.o'],'native-source')
 command(out,['clang++-18','-O2','-c','-Dcrc32_le=wk_crc_candidate','-I',HERE,candidate,'-o',w/'candidate-native.o'],'candidate-native')
 command(out,['clang++-18','-O2','-I',HERE,HERE/'test_native.cpp',w/'native-source.o',w/'candidate-native.o','-lz','-o',w/'test-native'],'build-native-test');command(out,[w/'test-native'],'native-differential')
 relocations=command(out,['llvm-readelf-18','--relocs',w/'native-source.o'],'native-relocations')
 if b'__fentry__'in relocations:raise RuntimeError('native source retains inherited profiling calls')
 command(out,['clang++-18','-std=c++17','-O2','-fPIC','-shared',*includes,HERE/'provider.cpp',w/'native-source.o','-Wl,-Bsymbolic','-l:libbpf.so.1','-o',w/'wkcrc.so'],'provider')
 command(out,['clang++-18','-O2','-Wall','-Wextra','-Werror','-static',*includes,HERE/'control.cpp',IMAGE/'tools/bpf/resolve_btfids/libbpf/libbpf.a','-lelf','-lz','-lzstd','-o',w/'control'],'controller')
 repo=w/'fixture.git';command(out,['git','init','--bare','--initial-branch=main','-q',repo],'fixture-init');rng=random.Random(0x574b435243);objects=[]
 for index in range(32):objects.append(command(out,['git','--git-dir='+str(repo),'hash-object','-w','--stdin'],'fixture-object-'+str(index),input=rng.randbytes(object_bytes)).strip().decode())
 payload=command(out,['git','--git-dir='+str(repo),'pack-objects','--stdout'],'fixture-pack',input=('\n'.join(objects)+'\n').encode());(w/'input.pack').write_bytes(payload);packed(out/'input.pack.gz',payload)
 expected=command(out,['git','index-pack','-o',w/'expected.idx',w/'input.pack'],'fixture-index',cwd='/var/tmp').strip();(w/'expected.hash').write_bytes(expected);packed(out/'expected.idx.gz',(w/'expected.idx').read_bytes());packed(out/'expected.hash.gz',expected)
 adapter_env=dict(os.environ,WK_CRC_MODE='native',WK_CRC_RECEIPT=str(w/'host-adapter.csv'))
 actual=command(out,['/lib64/ld-linux-x86-64.so.2','--preload',w/'wkcrc.so','/usr/bin/git','index-pack','-o',w/'host-adapter.idx',w/'input.pack'],'host-native-adapter',env=adapter_env,cwd='/var/tmp').strip()
 if actual!=expected or (w/'host-adapter.idx').read_bytes()!=(w/'expected.idx').read_bytes():raise RuntimeError('native public-API adapter changes Git index bytes')
 packed(out/'host-adapter.csv.gz',(w/'host-adapter.csv').read_bytes())
 packed(out/'build-cost.json.gz',json.dumps(dict(seconds=time.monotonic()-started,objects=len(objects),pack_bytes=len(payload))).encode());return w
