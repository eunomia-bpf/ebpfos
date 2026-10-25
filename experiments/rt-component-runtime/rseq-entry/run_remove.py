#!/usr/bin/env python3
"""Two compiled original rseq versions, synchronous publication, separate native KVM."""
import argparse,gzip,hashlib,importlib.util,json,os,shutil,sys,tarfile,traceback
from pathlib import Path
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[2]
sys.path.insert(0,str(HERE.parent))
from run_minmax import command,packed,restore_compiler,retained_work_members,CANONICAL

def main():
 p=argparse.ArgumentParser();p.add_argument('--out',type=Path,required=True)
 p.add_argument('--kernel-build',type=Path,default=ROOT/'.build/rt-rseq-remove-20261014-02/image')
 p.add_argument('--source-run',type=Path,default=ROOT/'results/rt-busybox-rseq-entry-20261014-06')
 a=p.parse_args();out=a.out.resolve();out.mkdir();work=out/'work';work.mkdir()
 try:
  paths=[Path(__file__),HERE/'switch_entry.c',HERE/'remove_control.cpp',HERE/'remove_manager.c',HERE/'switch_manager.h',HERE/'switch_observer.c',HERE/'manager.h',HERE.parent/'time_transport.h',ROOT/'runtime/link/compiled/load.c',ROOT/'runtime/link/compiled/load.h',ROOT/'runtime/link/compiled/tracing.c',ROOT/'runtime/link/compiled/tracing.h']
  for path in paths:packed(out/(path.name+'.gz'),path.read_bytes())
  record=restore_compiler(a.source_run,work/'compiler');packed(out/'compiler-record.json.gz',json.dumps(record,indent=2).encode())
  rr=json.loads(gzip.decompress((a.source_run/'runtime-compiler-record.json.gz').read_bytes()))
  names={'runtime-compiler/'+n+'.so' for _,plugins,_ in rr['lowering_stages'] for n in plugins}
  (work/'runtime-compiler').mkdir()
  for name,data in retained_work_members(a.source_run,names).items():(work/name).write_bytes(data)
  packed(out/'runtime-compiler-record.json.gz',json.dumps(rr,indent=2).encode())
  for name,b in retained_work_members(a.source_run,('imports','context','prepare.so','write-contract','nonzero-returns','source.bc')).items():(work/name).write_bytes(b);(work/name).chmod(0o755)
  for name,b in retained_work_members(ROOT/'results/rt-fileref-layout-20261014-03',('version',)).items():(work/name).write_bytes(b);(work/name).chmod(0o755)
  packed(out/'source.bc.gz',(work/'source.bc').read_bytes())
  command(out,[work/'write-contract','--audit-only','--oracle-abi','--input',work/'source.bc','--out',work/'audit.bc','--report',work/'writes.tsv','--btf',a.kernel_build/'vmlinux','--header',work/'rseq_types.h','--type','pt_regs'],'actual-image-source-types');packed(out/'rseq_types.h.gz',(work/'rseq_types.h').read_bytes())
  env=dict(os.environ,EBPFOS_TYPE_BTF=str(a.kernel_build/'vmlinux'),EBPFOS_STATIC_CALL_BTF=str(a.kernel_build/'vmlinux'),EBPFOS_ASM_FILES_FEATURES=str(CANONICAL/'feature-bits.tsv'),P_X86_TABLE=str(CANONICAL/'p-source-table.tsv'))
  common=['clang-18','-target','x86_64-unknown-linux-gnu','-O2','-g','-fshort-wchar','-funsigned-char','-fno-vectorize','-fno-slp-vectorize','-fno-eliminate-unused-debug-types','-I',HERE,'-I',work,'-I',ROOT/'kernel/tools/include/uapi']
  def lower(name,current,runtime=False):
   for stage,plugins,passes in (rr if runtime else record)['lowering_stages']:
    target=work/(name+'-'+stage+'.bc');command(out,['opt-18',*['-load-pass-plugin='+str(work/('runtime-compiler' if runtime else 'compiler')/(n+'.so')) for n in plugins],'-passes='+passes,current,'-o',target],name+'-'+stage,env=env);current=target
   return current
  def emit(name,current):
   prepared=work/(name+'-prepared.bc');command(out,['opt-18','-mtriple=bpf','-load-pass-plugin='+str(work/'prepare.so'),'-passes=ebpfos-component-elf,verify',current,'-o',prepared],name+'-prepare')
   packed(out/(name+'.ll.gz'),command(out,['llvm-dis-18',prepared,'-o','-'],name+'-ir'));command(out,['llc-18','-mtriple=bpf','-mcpu=v3','-filetype=obj',prepared,'-o',work/(name+'.o')],name+'-emit');packed(out/(name+'.o.gz'),(work/(name+'.o')).read_bytes());command(out,['llvm-objdump-18','-dr',work/(name+'.o')],name+'-disassembly')
  for v in (1,2):
   source=work/'source.bc';symbol='__x64_sys_rseq'
   if v==2:
    command(out,['opt-18','-passes=default<O3>,verify',source,'-o',work/'optimized2.bc'],'v2-source-optimize');command(out,[work/'version',work/'optimized2.bc',work/'source2.bc','v2_','--share-data'],'v2-names');source=work/'source2.bc';symbol='v2_'+symbol
   packed(out/f'v{v}-returns.csv.gz',b'kind,value\n'+command(out,[work/'nonzero-returns',source,symbol],f'v{v}-nonzero'))
   command(out,[*common,f'-DRT_RSEQ_VARIANT={v}',f'-DRT_RSEQ_SOURCE={symbol}','-emit-llvm','-c',HERE/'switch_entry.c','-o',work/f'entry{v}.bc'],f'entry{v}-source');command(out,[work/'imports',work/f'entry{v}.bc',work/f'bound{v}.bc',source],f'entry{v}-source-imports')
   provider=lower(f'provider{v}',source);entry=lower(f'entry{v}',work/f'bound{v}.bc');command(out,[work/'imports',entry,work/f'lowered-bound{v}.bc',provider],f'entry{v}-physical-imports');command(out,['llvm-link-18',provider,work/f'lowered-bound{v}.bc','-o',work/f'closure{v}.bc'],f'closure{v}-link');command(out,[work/'context',work/f'closure{v}.bc',work/f'private{v}.bc','--scalar-computations','rt_rseq_entry',symbol],f'context{v}');command(out,['opt-18','-load-pass-plugin='+str(work/'compiler/subprograms.so'),'-passes=globaldce,ebpfos-component-subprograms,verify',work/f'private{v}.bc','-o',work/f'context{v}.bc'],f'context-subprograms{v}');emit(f'component{v}',work/f'context{v}.bc')
  native=[];units=[]
  for name,path in [('load',ROOT/'runtime/link/compiled/load.c'),('tracing',ROOT/'runtime/link/compiled/tracing.c'),('manager',HERE/'remove_manager.c')]:
   command(out,[*common,'-emit-llvm','-c',path,'-o',work/(name+'.bc')],name+'-source');units.append(work/(name+'.bc'));target=work/(name+'-native.o');command(out,[*common,'-DEBPFOS_LOAD_NATIVE_ORACLE','-Drt_rseq_switch_manager=native_rseq_switch_manager','-Drt_rseq_manager_state=native_rseq_manager_state','-Drt_rseq_binding=native_rseq_binding','-c',path,'-o',target],name+'-native');native.append(target)
  command(out,['llvm-link-18',*units,'-o',work/'manager-input.bc'],'manager-link');emit('manager',lower('manager',work/'manager-input.bc',runtime=True))
  command(out,['clang-18','-target','bpf','-mcpu=v3','-O2','-g','-I',work,'-c',HERE/'switch_observer.c','-o',work/'observer.o'],'observer-build');packed(out/'observer.o.gz',(work/'observer.o').read_bytes())
  library=(a.kernel_build/'tools/bpf/resolve_btfids/libbpf/libbpf.a').resolve();includes=['-I',ROOT/'kernel/tools/lib','-I',ROOT/'kernel/tools/include']
  command(out,['clang++-18','-O2','-Wall','-Wextra','-Werror','-static','-pthread','-I',HERE,'-I',ROOT/'kernel/tools/include/uapi',*includes,HERE/'remove_control.cpp',*native,library,'-lelf','-lz','-lzstd','-o',work/'control'],'control-build');packed(out/'control.gz',(work/'control').read_bytes())
  (work/'workload').write_bytes(gzip.decompress((a.source_run/'workload.gz').read_bytes()));packed(out/'workload.gz',(work/'workload').read_bytes())
  image=a.kernel_build/'arch/x86/boot/bzImage';packed(out/'context.json.gz',json.dumps(dict(image=str(image.resolve()),image_sha256=hashlib.sha256(image.read_bytes()).hexdigest(),binding_btf=str((a.kernel_build/'vmlinux').resolve()),source_run=str(a.source_run),compiler=record['compiler'],runtime_compiler=rr['compiler'],libbpf_sha256=hashlib.sha256(library.read_bytes()).hexdigest(),scope='One real stateless rseq entry; two compiled versions, held old callbacks, synchronous L1 tracing-link update; no stateful or layout switch.'),indent=2).encode())
  path=ROOT/'experiments/proto/archive/native-abi/percpu-gs-origin/run.py';spec=importlib.util.spec_from_file_location('transport',path);transport=importlib.util.module_from_spec(spec);spec.loader.exec_module(transport);packed(out/'transport.py.gz',path.read_bytes())
  for mode in ('native','compiled'):
   transport.guest(out,work,image,{n:work/n for n in ('control','manager.o','component1.o','component2.o','observer.o','workload')},'/control '+mode+' > /output/control.stdout 2> /output/control.log\necho $? > /output/control.rc\n',mode)
   rc=gzip.decompress((out/mode/'control.rc.gz').read_bytes()).strip();assert rc==b'0',(mode,rc)
   print(mode+' KVM complete',flush=True)
  for name in ['cases.csv','remove-cases.csv']+[f'busybox-{i}.stdout' for i in range(8)]+[f'remove-busybox-{i}.stdout' for i in range(8)]:assert gzip.decompress((out/'native'/(name+'.gz')).read_bytes())==gzip.decompress((out/'compiled'/(name+'.gz')).read_bytes()),name
  with tarfile.open(out/'work.tar.gz','w:gz',compresslevel=6) as archive:archive.add(work,arcname='work')
  shutil.rmtree(work)
 except Exception:packed(out/'failure.log.gz',traceback.format_exc().encode());raise
if __name__=='__main__':main()
