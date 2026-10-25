#!/usr/bin/env python3
"""Original unsupported-rseq entry, reached by actual BusyBox syscalls in KVM."""
import argparse,gzip,hashlib,importlib.util,json,os,shlex,shutil,subprocess,sys,tarfile,traceback
from pathlib import Path
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[2]
sys.path.insert(0,str(HERE.parent))
from run_minmax import command,packed,restore_compiler,retained_work_members,CANONICAL

def main():
 p=argparse.ArgumentParser();p.add_argument('--out',type=Path,required=True)
 p.add_argument('--source-group',type=Path)
 p.add_argument('--kernel-build',type=Path,default=ROOT/'.build/wk-typed-store-20261014T092314Z/image')
 a=p.parse_args();out=a.out.resolve();out.mkdir();work=out/'work';work.mkdir()
 try:
  for path in [*HERE.glob('*.c'),*HERE.glob('*.h'),*HERE.glob('*.cpp'),Path(__file__),HERE.parent/'time_transport.h',ROOT/'runtime/link/compiled/load.c',ROOT/'runtime/link/compiled/load.h',ROOT/'tools/componentizer/component_link/compiled_imports.cpp',ROOT/'tools/componentizer/component_link/test_unused_pointer_imports.py']:
   packed(out/(path.name+'.gz'),path.read_bytes())
  record=restore_compiler(ROOT/'results/rt-busybox-rseq-entry-20261014-06',work/'compiler');packed(out/'compiler-record.json.gz',json.dumps(record,indent=2).encode())
  rr=restore_compiler(ROOT/'results/rt-busybox-rseq-entry-20261014-06',work/'runtime-compiler',namespace='runtime-compiler');packed(out/'runtime-compiler-record.json.gz',json.dumps(rr,indent=2).encode())
  for name,b in retained_work_members(ROOT/'results/rt-fileref-layout-20261014-03',('select-group','export-abi','imports','context','prepare.so','write-contract')).items():
   (work/name).write_bytes(b);(work/name).chmod(0o755)
  if a.source_group:
   data=a.source_group.read_bytes();(work/'input.bc').write_bytes(gzip.decompress(data) if a.source_group.suffix=='.gz' else data)
  else:
   (work/'members').write_text('__x64_sys_rseq\n')
   prepared=ROOT/'.build/wk-busybox-open-scope-20261014T125904Z/prepared/linked.bc'
   command(out,[work/'select-group','--input',prepared,'--members',work/'members','--entry','__x64_sys_rseq','--data-symbols',CANONICAL/'native-symbols.tsv','--out',work/'selected.bc','--graph',work/'calls.tsv'],'select')
   command(out,['opt-18','-passes=globaldce,strip-dead-prototypes,strip-dead-debug-info,verify',work/'selected.bc','-o',work/'input.bc'],'extract')
  packed(out/'input.bc.gz',(work/'input.bc').read_bytes())
  command(out,[work/'export-abi',work/'input.bc',work/'source.bc'],'source-c-abi')
  flags=shlex.split(subprocess.check_output(['llvm-config-18','--cxxflags','--ldflags','--system-libs','--libs','core','irreader','support','bitwriter'],text=True))
  (work/'previous-imports').write_bytes((work/'imports').read_bytes());(work/'previous-imports').chmod(0o755)
  command(out,['clang++-18',*flags,'-std=c++17','-O2',ROOT/'tools/componentizer/component_link/compiled_imports.cpp','-o',work/'imports'],'build-imports')
  command(out,['clang++-18',*flags,'-std=c++17','-O2',HERE/'nonzero_returns.cpp','-o',work/'nonzero-returns'],'build-nonzero')
  packed(out/'source-returns.csv.gz',b'kind,value\n'+command(out,[work/'nonzero-returns',work/'source.bc','__x64_sys_rseq'],'source-nonzero'))
  # Host controls check the actual fall-through property, without changing Linux IR.
  checks=[]
  for name,ret,accepted in [('zero','0',False),('negative','-38',True),('positive','1',True),('wide','4294967296',False),('variable','%x',False)]:
   f=work/(name+'.ll');f.write_text('define i64 @f(i64 %x) { ret i64 '+ret+' }\n')
   process=subprocess.run([str(work/'nonzero-returns'),str(f),'f'],capture_output=True);packed(out/('return-'+name+'.log.gz'),process.stdout+process.stderr)
   checks.append(dict(name=name,rc=process.returncode,expected_accept=accepted));assert (process.returncode==0)==accepted
  packed(out/'return-controls.json.gz',json.dumps(checks,indent=2).encode())
  command(out,[work/'write-contract','--audit-only','--oracle-abi','--input',work/'source.bc','--out',work/'audit.bc','--report',work/'writes.tsv','--btf',CANONICAL/'vmlinux.btf','--header',work/'rseq_types.h','--type','pt_regs'],'source-types')
  packed(out/'rseq_types.h.gz',(work/'rseq_types.h').read_bytes())
  env=dict(os.environ,EBPFOS_TYPE_BTF=str(a.kernel_build/'vmlinux'),EBPFOS_STATIC_CALL_BTF=str(a.kernel_build/'vmlinux'),EBPFOS_ASM_FILES_FEATURES=str(CANONICAL/'feature-bits.tsv'),P_X86_TABLE=str(CANONICAL/'p-source-table.tsv'))
  common=['clang-18','-target','x86_64-unknown-linux-gnu','-O2','-g','-fshort-wchar','-funsigned-char','-fno-vectorize','-fno-slp-vectorize','-fno-eliminate-unused-debug-types','-I',HERE,'-I',work,'-I',ROOT/'kernel/tools/include/uapi']
  def lower(name,current,runtime=False):
   for stage,plugins,passes in (rr if runtime else record)['lowering_stages']:
    target=work/(name+'-'+stage+'.bc');command(out,['opt-18',*['-load-pass-plugin='+str(work/('runtime-compiler' if runtime else 'compiler')/(n+'.so')) for n in plugins],'-passes='+passes,current,'-o',target],name+'-'+stage,env=env);current=target
   return current
  def emit(name,current):
   prepared=work/(name+'-prepared.bc');command(out,['opt-18','-mtriple=bpf','-load-pass-plugin='+str(work/'prepare.so'),'-passes=ebpfos-component-elf,verify',current,'-o',prepared],name+'-prepare')
   packed(out/(name+'.ll.gz'),command(out,['llvm-dis-18',prepared,'-o','-'],name+'-ir'))
   command(out,['llc-18','-mtriple=bpf','-mcpu=v3','-filetype=obj',prepared,'-o',work/(name+'.o')],name+'-emit');packed(out/(name+'.o.gz'),(work/(name+'.o')).read_bytes());packed(out/(name+'-disassembly.log.gz'),command(out,['llvm-objdump-18','-dr',work/(name+'.o')],name+'-disassembly'))
  command(out,[*common,'-emit-llvm','-c',HERE/'entry.c','-o',work/'entry.bc'],'entry-source')
  command(out,[work/'imports',work/'entry.bc',work/'bound.bc',work/'source.bc'],'source-imports')
  # Separate compilation retains the publication-time direct source call;
  # whole-module constant propagation would erase this constant-return call.
  provider=lower('provider',work/'source.bc');entry=lower('entry',work/'bound.bc')
  packed(out/'host-unused-imports.json.gz',command(out,['python3',ROOT/'tools/componentizer/component_link/test_unused_pointer_imports.py','--imports',work/'imports','--previous-imports',work/'previous-imports','--caller',entry,'--provider',provider],'host-unused-imports'))
  command(out,[work/'imports',entry,work/'lowered-bound.bc',provider],'lowered-source-imports')
  command(out,['llvm-link-18',provider,work/'lowered-bound.bc','-o',work/'closure.bc'],'source-closure')
  emit('component',work/'closure.bc')
  native=[];units=[]
  for name,path in [('load',ROOT/'runtime/link/compiled/load.c'),('manager',HERE/'manager.c')]:
   command(out,[*common,'-emit-llvm','-c',path,'-o',work/(name+'.bc')],name+'-source');units.append(work/(name+'.bc'))
   target=work/(name+'-native.o');command(out,[*common,'-DEBPFOS_LOAD_NATIVE_ORACLE','-Drt_rseq_manager=native_rseq_manager','-Drt_rseq_manager_state=native_rseq_manager_state','-c',path,'-o',target],name+'-native');native.append(target)
  command(out,['llvm-link-18',*units,'-o',work/'manager-input.bc'],'manager-link');emit('manager',lower('manager',work/'manager-input.bc',runtime=True))
  command(out,['clang-18','-target','bpf','-mcpu=v3','-O2','-g','-c',HERE/'observer.c','-o',work/'observer.o'],'observer-build');packed(out/'observer.o.gz',(work/'observer.o').read_bytes())
  library=(a.kernel_build/'tools/bpf/resolve_btfids/libbpf/libbpf.a').resolve();includes=['-I',ROOT/'kernel/tools/lib','-I',ROOT/'kernel/tools/include']
  command(out,['clang++-18','-O2','-Wall','-Wextra','-Werror','-static','-I',HERE,'-I',ROOT/'kernel/tools/include/uapi',*includes,HERE/'control.cpp',*native,library,'-lelf','-lz','-lzstd','-o',work/'control'],'control-build');packed(out/'control.gz',(work/'control').read_bytes())
  workload='''#!/bin/busybox sh
set -e
mkdir -p /tmp/rt-rseq
i=1
while [ "$i" -le 16 ]; do
 /bin/busybox printf 'entry %s\\n' "$i" > /tmp/rt-rseq/input
 /bin/busybox cp /tmp/rt-rseq/input /tmp/rt-rseq/copy
 /bin/busybox cmp /tmp/rt-rseq/input /tmp/rt-rseq/copy
 /bin/busybox cat /tmp/rt-rseq/copy
 i=$((i+1))
done
'''
  (work/'workload').write_text(workload);packed(out/'workload.gz',workload.encode())
  image=a.kernel_build/'arch/x86/boot/bzImage';packed(out/'context.json.gz',json.dumps(dict(image=str(image.resolve()),image_sha256=hashlib.sha256(image.read_bytes()).hexdigest(),binding_btf=str((a.kernel_build/'vmlinux').resolve()),compiler=record['compiler'],runtime_compiler=rr['compiler'],libbpf_sha256=hashlib.sha256(library.read_bytes()).hexdigest(),native_body_counter="unavailable: KPROBES disabled; x86 kernel execution breakpoints also require it",scope='One real unsupported-rseq entry via stock fmod_ret; no stateful component switch or arbitrary native-entry replacement.'),indent=2).encode())
  packed(out/'native-disassembly.log.gz',command(out,['llvm-objdump-18','--disassemble-symbols=__x64_sys_rseq',a.kernel_build/'vmlinux'],'native-disassembly'))
  path=ROOT/'experiments/proto/archive/native-abi/percpu-gs-origin/run.py';spec=importlib.util.spec_from_file_location('transport',path);transport=importlib.util.module_from_spec(spec);spec.loader.exec_module(transport)
  packed(out/'transport.py.gz',path.read_bytes())
  for mode in ('native','compiled'):
   transport.guest(out,work,image,{n:work/n for n in ('control','manager.o','component.o','observer.o','workload')},'/bin/busybox mkdir -p /sys/kernel/tracing\n/bin/busybox mount -t tracefs tracefs /sys/kernel/tracing\n/control '+mode+' > /output/control.stdout 2> /output/control.log\necho $? > /output/control.rc\n',mode)
   rc=gzip.decompress((out/mode/'control.rc.gz').read_bytes()).strip();assert rc==b'0',(mode,rc)
   print(mode+' KVM complete',flush=True)
  for name in ('cases.csv','busybox.stdout'):assert gzip.decompress((out/'native'/(name+'.gz')).read_bytes())==gzip.decompress((out/'compiled'/(name+'.gz')).read_bytes()),name
  with tarfile.open(out/'work.tar.gz','w:gz',compresslevel=6) as archive:archive.add(work,arcname='work')
  shutil.rmtree(work)
 except Exception:packed(out/'failure.log.gz',traceback.format_exc().encode());raise
if __name__=='__main__':main()
