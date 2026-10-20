#!/usr/bin/env python3
"""Compile O3 without unrolling and probe linked-component admission/correctness."""
import argparse,gzip,importlib.util,json,os,sys,tarfile,time
from pathlib import Path
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[2]
sys.path.insert(0,str(ROOT/'experiments/rt-component-runtime'))
from run_minmax import command,packed,retained_work_members,CANONICAL
sys.path.insert(0,str(HERE.parent))
from compiler_inputs import freeze_compiler
ACTIVE=None
def main():
 global ACTIVE
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('--out',type=Path,required=True)
 p.add_argument('--source-run',type=Path,default=ROOT/'results/wk-openssl-batch-20261020-03')
 p.add_argument('--compiler',type=Path,default=ROOT/'.build/wk-whole-kernel/20261020T070321Z')
 p.add_argument('--kernel-build',type=Path,default=Path('/workspaces/canonical/wk-live-20261017/runtime358/image'))
 a=p.parse_args();out=a.out.resolve();out.mkdir();ACTIVE=out;w=out/'work';w.mkdir()
 for name in ['run.py','control.cpp','report.py']:packed(out/(name+'.gz'),(HERE/name).read_bytes())
 names={'proposal.bc','optimize','context_object','prepare.so','contract','base.o','unchanged.o','manager.o','required.bin','candidate.bin','wksha.so'}
 for name,data in retained_work_members(a.source_run,names).items():(w/name).write_bytes(data);(w/name).chmod(0o755)
 for name in ['api.h','manager.h','load.h','link.h']:(w/name).write_bytes(gzip.decompress((a.source_run/(name+'.gz')).read_bytes()))
 headers=w/'experiments/rt-component-runtime/sha-init';headers.mkdir(parents=True);runtime=w/'runtime/compiled';runtime.mkdir(parents=True)
 (headers/'manager.h').write_bytes((w/'manager.h').read_bytes())
 for name in ['load.h','link.h']:(runtime/name).write_bytes((w/name).read_bytes())
 a.compiler,context,census=freeze_compiler(a.compiler,w);packed(out/'context.json.gz',json.dumps(context).encode())
 started=time.monotonic();command(out,[w/'optimize',w/'proposal.bc',w/'policy.bc','rt_sha_apply'],'source-policy')
 current=w/'optimized.bc';command(out,['opt-18','-passes=default<O3>','-unroll-threshold=0','-unroll-full-max-count=0','-unroll-allow-partial=false','-unroll-runtime=false',w/'policy.bc','-o',current],'O3-no-unroll')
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
 includes=['-I',w,'-I',headers,'-I',ROOT/'kernel/tools/lib','-I',ROOT/'kernel/tools/include','-I',ROOT/'kernel/tools/include/uapi']
 command(out,['clang++-18','-O2','-Wall','-Wextra','-Werror','-static',*includes,HERE/'control.cpp',a.kernel_build/'tools/bpf/resolve_btfids/libbpf/libbpf.a','-lelf','-lz','-lzstd','-o',w/'control'],'controller')
 files={name:w/name for name in ['base.o','unchanged.o','proposal.o','manager.o','required.bin','candidate.bin','wksha.so','control']}
 for name,path in [('openssl','/usr/bin/openssl'),('ld.so','/lib64/ld-linux-x86-64.so.2')]+[(name,'/lib/x86_64-linux-gnu/'+name)for name in ['libcrypto.so.3','libssl.so.3','libc.so.6','libm.so.6','libstdc++.so.6','libgcc_s.so.1','libbpf.so.1','libelf.so.1','libz.so.1','libzstd.so.1']]:files[name]=Path(path).resolve()
 pattern=bytes((i*29+7)&255 for i in range(256))
 for size in [0,1,55,56,63,64,65,1024,4096,65536,1048576]:
  path=w/('input-'+str(size));path.write_bytes((pattern*((size+255)//256))[:size]);files[path.name]=path
 path=ROOT/'experiments/proto/archive/native-abi/percpu-gs-origin/run.py';spec=importlib.util.spec_from_file_location('transport',path);transport=importlib.util.module_from_spec(spec);spec.loader.exec_module(transport)
 transport.guest(out,w,a.kernel_build/'arch/x86/boot/bzImage',files,'/control compiled 1 0 > /output/stdout 2> /output/stderr\necho $? > /output/control.rc','probe',timeout=240)
 spec=importlib.util.spec_from_file_location('report',HERE/'report.py');reader=importlib.util.module_from_spec(spec);spec.loader.exec_module(reader);reader.report(out)
if __name__=='__main__':
 start=time.monotonic()
 try:main()
 finally:
  if ACTIVE:
   packed(ACTIVE/'attempt-clock.json.gz',json.dumps(dict(seconds=time.monotonic()-start,failure=sys.exc_info()[0].__name__ if sys.exc_info()[0] else None)).encode())
   with tarfile.open(ACTIVE/'work.tar.gz','w:gz')as archive:
    for path in(ACTIVE/'work').iterdir():
     if not path.name.endswith('-guest'):archive.add(path,arcname='work/'+path.name)
