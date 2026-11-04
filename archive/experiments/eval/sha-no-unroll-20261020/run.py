#!/usr/bin/env python3
"""Compile a selected LLVM policy without unrolling and probe linked-component admission/correctness."""
import argparse,gzip,importlib.util,json,os,shlex,sys,tarfile,time
from pathlib import Path
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[2]
sys.path.insert(0,str(ROOT/'archive/experiments/rt-component-runtime'))
from run_minmax import command,packed,retained_work_members,CANONICAL
sys.path.insert(0,str(HERE.parent))
from compiler_inputs import freeze_compiler
ACTIVE=None
def main():
 global ACTIVE
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('--out',type=Path,required=True)
 p.add_argument('--source-run',type=Path,default=ROOT/'results/wk-openssl-batch-20261020-03')
 p.add_argument('--compiler',type=Path,default=ROOT/'.build/wk-whole-kernel/20261020T070321Z')
 p.add_argument('--owned-specialize',action='store_true',help='make source helpers private to the existing owned-state component, then use LLVM Attributor/IPSCCP')
 p.add_argument('--owned-inline',action='store_true',help='inline component-private source helpers, preserving the typed public command and owned layout')
 p.add_argument('--round-unroll',type=int,choices=[2,4],help='partially unroll innermost eight-iteration source loops after private-helper optimization')
 p.add_argument('--round-only-selected',action='store_true',help='ask LLVM to unroll only explicitly selected loops')
 p.add_argument('--compile-only',action='store_true',help='retain the compiled, contract-checked candidate before any guest probes')
 p.add_argument('--optimization',choices=['O1','O2','O3','Os','Oz'],default='O3');p.add_argument('--repeats',type=int,choices=[1,2],default=1);p.add_argument('--report-dir',type=Path)
 p.add_argument('--kernel-build',type=Path,default=Path('/workspaces/canonical/wk-live-20261017/runtime358/image'))
 a=p.parse_args()
 if a.round_unroll and not(a.owned_inline or a.owned_specialize):p.error('--round-unroll requires --owned-inline or --owned-specialize')
 if a.round_only_selected and not a.round_unroll:p.error('--round-only-selected requires --round-unroll')
 out=a.out.resolve();out.mkdir();ACTIVE=out;w=out/'work';w.mkdir()
 for name in ['run.py','control.cpp','report.py']:packed(out/(name+'.gz'),(HERE/name).read_bytes())
 names={'proposal.bc','optimize','context_object','prepare.so','contract','base.o','unchanged.o','manager.o','required.bin','candidate.bin','wksha.so'}
 for name,data in retained_work_members(a.source_run,names).items():(w/name).write_bytes(data);(w/name).chmod(0o755)
 for name in ['api.h','manager.h','load.h','link.h']:(w/name).write_bytes(gzip.decompress((a.source_run/(name+'.gz')).read_bytes()))
 headers=w/'archive/experiments/rt-component-runtime/sha-init';headers.mkdir(parents=True);runtime=w/'runtime/link/compiled';runtime.mkdir(parents=True)
 (headers/'manager.h').write_bytes((w/'manager.h').read_bytes())
 for name in ['load.h','link.h']:(runtime/name).write_bytes((w/name).read_bytes())
 a.compiler,context,census=freeze_compiler(a.compiler,w);context['agent_optimization']='inline private helpers'if a.owned_inline else ('owned specialization'if a.owned_specialize else a.optimization);context['probe_repeats']=a.repeats;packed(out/'context.json.gz',json.dumps(context).encode())
 started=time.monotonic()
 if a.owned_specialize or a.owned_inline:
  policy=HERE.parent/'sha-owned-specialization-20261020/policy.cpp';packed(out/'policy.cpp.gz',policy.read_bytes())
  flags=shlex.split(command(out,['llvm-config-18','--cxxflags','--ldflags','--system-libs','--libs','core','irreader','bitwriter','ipo'],'llvm-flags').decode())
  command(out,['clang++-18',*flags,'-std=c++17','-O2',policy,'-o',w/'owned-policy'],'build-owned-policy')
  command(out,[w/'owned-policy',w/'proposal.bc',w/'policy.bc',*(['inline-private']if a.owned_inline else [])],'source-policy')
  current=w/'optimized.bc';command(out,['opt-18','-passes='+('always-inline,'if a.owned_inline else '')+'attributor,ipsccp,function(instcombine,simplifycfg),globaldce',w/'policy.bc','-o',current],'owned-specialization')
 else:
  command(out,[w/'optimize',w/'proposal.bc',w/'policy.bc','rt_sha_apply'],'source-policy')
  current=w/'optimized.bc';command(out,['opt-18','-passes=default<'+a.optimization+'>','-unroll-threshold=0','-unroll-full-max-count=0','-unroll-allow-partial=false','-unroll-runtime=false',w/'policy.bc','-o',current],a.optimization+'-no-unroll')
 if a.round_unroll:
  policy=HERE.parent/'sha-round-unroll-20261020/policy.cpp';packed(out/'round-policy.cpp.gz',policy.read_bytes())
  flags=shlex.split(command(out,['llvm-config-18','--cxxflags','--ldflags','--system-libs','--libs','core','irreader','bitwriter','passes','analysis'],'round-llvm-flags').decode())
  command(out,['clang++-18',*flags,'-std=c++17','-O2',policy,'-o',w/'round-policy'],'build-round-policy')
  target=w/'round-policy.bc';command(out,[w/'round-policy',current,target,str(a.round_unroll),*(['only-selected']if a.round_only_selected else [])],'round-policy')
  if a.round_only_selected:current=target
  else:
   current=w/'round-unrolled.bc';command(out,['opt-18','-passes=function(loop-simplify,lcssa,loop-unroll)',target,'-o',current],'round-unroll')
  context.update(agent_round_unroll=a.round_unroll,agent_round_only_selected=a.round_only_selected);packed(out/'context.json.gz',json.dumps(context).encode())
 exports=['rt_sha_apply','wk_sha_owned','wk_sha_license'];target=w/'context.bc';command(out,[w/'context_object',current,target,*exports],'context');current=target
 env=dict(os.environ,EBPFOS_TYPE_BTF=str(CANONICAL/'vmlinux.btf'),EBPFOS_STATIC_CALL_BTF=str(CANONICAL/'vmlinux.btf'),EBPFOS_ASM_FILES_FEATURES=str(CANONICAL/'feature-bits.tsv'),P_X86_TABLE=str(CANONICAL/'p-source-table.tsv'))
 for name in ['EBPFOS_NATIVE_SET','EBPFOS_NATIVE_INLINE_IR','EBPFOS_NATIVE_REGISTRY']:env.pop(name,None)
 for stage,plugins,passes in context['lowering_stages']:
  target=w/(stage+'.bc');command(out,['opt-18',*['-load-pass-plugin='+str(a.compiler/(name+'.so'))for name in plugins],'-passes='+passes,current,'-o',target],stage,env=env);current=target
 target=w/'sections.bc';command(out,[w/'context_object',current,target,*exports],'sections');current=target
 target=w/'prepared.bc';command(out,['opt-18','-mtriple=bpf','-load-pass-plugin='+str(w/'prepare.so'),'-passes=ebpfos-component-elf,verify',current,'-o',target],'prepare')
 command(out,['llc-18','-mtriple=bpf','-mcpu=v3','-filetype=obj',target,'-o',w/'proposal.o'],'emit');packed(out/'proposal.o.gz',(w/'proposal.o').read_bytes())
 command(out,[w/'contract',w/'proposal.o','rt_sha_apply',w/'actual-contract.bin',w/'actual-contract.json','--storage-type','wk_sha_owner'],'candidate-contract')
 if(w/'actual-contract.bin').read_bytes()!=(w/'required.bin').read_bytes():raise RuntimeError('optimization changes export or owned layout')
 packed(out/'compile-clock.json.gz',json.dumps(dict(seconds=time.monotonic()-started)).encode())
 command(out,['llvm-nm-18','-S','--defined-only',w/'proposal.o'],'source-instructions')
 if a.compile_only:return
 includes=['-I',w,'-I',headers,'-I',ROOT/'kernel/tools/lib','-I',ROOT/'kernel/tools/include','-I',ROOT/'kernel/tools/include/uapi']
 command(out,['clang++-18','-O2','-Wall','-Wextra','-Werror','-static',*includes,HERE/'control.cpp',a.kernel_build/'tools/bpf/resolve_btfids/libbpf/libbpf.a','-lelf','-lz','-lzstd','-o',w/'control'],'controller')
 files={name:w/name for name in ['base.o','unchanged.o','proposal.o','manager.o','required.bin','candidate.bin','wksha.so','control']}
 for name,path in [('openssl','/usr/bin/openssl'),('ld.so','/lib64/ld-linux-x86-64.so.2')]+[(name,'/lib/x86_64-linux-gnu/'+name)for name in ['libcrypto.so.3','libssl.so.3','libc.so.6','libm.so.6','libstdc++.so.6','libgcc_s.so.1','libbpf.so.1','libelf.so.1','libz.so.1','libzstd.so.1']]:files[name]=Path(path).resolve()
 pattern=bytes((i*29+7)&255 for i in range(256))
 for size in [0,1,55,56,63,64,65,1024,4096,65536,1048576]:
  path=w/('input-'+str(size));path.write_bytes((pattern*((size+255)//256))[:size]);files[path.name]=path
 path=ROOT/'archive/experiments/proto/archive/native-abi/percpu-gs-origin/run.py';spec=importlib.util.spec_from_file_location('transport',path);transport=importlib.util.module_from_spec(spec);spec.loader.exec_module(transport)
 for repeat in range(1,a.repeats+1):
  transport.guest(out,w,a.kernel_build/'arch/x86/boot/bzImage',files,f'/control compiled {repeat} 0 > /output/stdout 2> /output/stderr\necho $? > /output/control.rc','probe'if repeat==1 else 'probe-'+str(repeat),timeout=240)
  label='probe'if repeat==1 else 'probe-'+str(repeat)
  if gzip.decompress((out/label/'control.rc.gz').read_bytes()).strip()!=b'0':raise RuntimeError(label+' failed; retain actual guest failure instead of repeating the same candidate')
 spec=importlib.util.spec_from_file_location('report',HERE/'report.py');reader=importlib.util.module_from_spec(spec);spec.loader.exec_module(reader);reader.report(out,report_dir=a.report_dir)
if __name__=='__main__':
 start=time.monotonic()
 try:main()
 finally:
  if ACTIVE:
   packed(ACTIVE/'attempt-clock.json.gz',json.dumps(dict(seconds=time.monotonic()-start,failure=sys.exc_info()[0].__name__ if sys.exc_info()[0] else None)).encode())
   with tarfile.open(ACTIVE/'work.tar.gz','w:gz')as archive:
    for path in(ACTIVE/'work').iterdir():
     if not path.name.endswith('-guest'):archive.add(path,arcname='work/'+path.name)
