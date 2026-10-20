#!/usr/bin/env python3
"""Two closed Linux exports; build and compare separate native/eBPF KVM runs."""
import argparse, csv, gzip, hashlib, importlib.util, json, os, shlex, sys, tarfile
from pathlib import Path

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[2]
sys.path.insert(0,str(HERE.parent))
from run_minmax import command, packed, CANONICAL

def main():
 p=argparse.ArgumentParser(description=__doc__)
 p.add_argument('--out',type=Path,required=True)
 p.add_argument('--compiler',type=Path,default=ROOT/'.build/wk-whole-kernel/wk-open-image-20261019T194106Z')
 p.add_argument('--kernel-build',type=Path,default=Path('/workspaces/canonical/wk-live-20261017/runtime358/image'))
 a=p.parse_args();out=a.out.resolve();out.mkdir();work=out/'work';work.mkdir()
 for name in ('fixture.c','fixture.h','control.cpp','run.py'):packed(out/(name+'.gz'),(HERE/name).read_bytes())
 # The ordinary project recipe for compiled code without native bindings.
 # No whole-image compiler controller or admission batch is started.
 sys.path.insert(0,str(ROOT/'experiments/wk-whole-kernel'))
 spec=importlib.util.spec_from_file_location('rt_sha_recipe',ROOT/'experiments/wk-whole-kernel/run.py')
 recipe=importlib.util.module_from_spec(spec);spec.loader.exec_module(recipe)
 stages=recipe.stages(a.compiler,None,None)
 flags=shlex.split(command(out,['llvm-config-18','--cxxflags','--ldflags','--system-libs','--libs','core','passes','irreader','bitwriter','transformutils'],'llvm-flags').decode())
 for name in ('export_abi','compiled_imports','context_object'):
  command(out,['clang++-18',*flags,'-std=c++17','-O2',ROOT/f'tools/componentizer/component_link/{name}.cpp','-o',work/name],'build-'+name)
 command(out,[a.compiler/'units','--input',CANONICAL/'linked-ir.bc','--out',work/'selected','--select-function=sha256_init,sha224_init'],'extract-source')
 command(out,['llvm-link-18',*sorted((work/'selected').glob('*.bc')),'-o',work/'selected.bc'],'group-source')
 command(out,[work/'export_abi',work/'selected.bc',work/'source.bc'],'source-abi')
 packed(out/'source.bc.gz',(work/'source.bc').read_bytes())
 common=['clang-18','-target','x86_64-unknown-linux-gnu','-O2','-g','-fshort-wchar','-funsigned-char','-fno-vectorize','-fno-slp-vectorize','-I',HERE]
 command(out,[*common,'-emit-llvm','-c',HERE/'fixture.c','-o',work/'fixture.bc'],'fixture')
 command(out,[work/'compiled_imports',work/'fixture.bc',work/'bound.bc',work/'source.bc'],'check-source-imports')
 command(out,['llvm-link-18',work/'bound.bc',work/'source.bc','-o',work/'linked.bc'],'compose-component')
 command(out,[work/'context_object',work/'linked.bc',work/'private.bc','rt_sha_entry','rt_sha_owned','rt_sha_license'],'entry-context')
 current=work/'private.bc'
 env=dict(os.environ,EBPFOS_TYPE_BTF=str(CANONICAL/'vmlinux.btf'),EBPFOS_STATIC_CALL_BTF=str(CANONICAL/'vmlinux.btf'),EBPFOS_ASM_FILES_FEATURES=str(CANONICAL/'feature-bits.tsv'),P_X86_TABLE=str(CANONICAL/'p-source-table.tsv'))
 for stage,plugins,passes in stages:
  target=work/(stage+'.bc')
  command(out,['opt-18',*['-load-pass-plugin='+str(a.compiler/(n+'.so')) for n in plugins],'-passes='+passes,current,'-o',target],'lower-'+stage,env=env)
  current=target
 command(out,['llc-18','-mtriple=bpf','-mcpu=v3','-filetype=obj',current,'-o',work/'component.o'],'emit')
 packed(out/'component.o.gz',(work/'component.o').read_bytes())
 packed(out/'final.ll.gz',command(out,['llvm-dis-18',current,'-o','-'],'final-ir'))
 command(out,['llvm-objdump-18','-dr',work/'component.o'],'disassembly')
 command(out,['clang-18','-O2','-c',work/'source.bc','-o',work/'native-source.o'],'native-source')
 command(out,[*common,'-Drt_sha_entry=native_sha_entry','-Drt_sha_owned=native_sha_owned','-c',HERE/'fixture.c','-o',work/'native-fixture.o'],'native-fixture')
 library=a.kernel_build/'tools/bpf/resolve_btfids/libbpf/libbpf.a'
 command(out,['clang++-18','-O2','-Wall','-Wextra','-Werror','-static','-I',ROOT/'kernel/tools/lib','-I',ROOT/'kernel/tools/include','-I',HERE,HERE/'control.cpp',work/'native-source.o',work/'native-fixture.o',library,'-lelf','-lz','-lzstd','-o',work/'control'],'control')
 image=a.kernel_build/'arch/x86/boot/bzImage'
 identity=dict(stages=stages,compiler={n:hashlib.sha256((a.compiler/n).read_bytes()).hexdigest() for n in sorted({p+'.so' for _,plugins,_ in stages for p in plugins})},image=str(image),image_sha256=hashlib.sha256(image.read_bytes()).hexdigest(),source=str(CANONICAL/'linked-ir.bc'),scope='Two exported Linux initializers, private owned contexts; no live native replacement or whole-kernel claim')
 packed(out/'context.json.gz',json.dumps(identity,indent=2).encode())
 path=ROOT/'experiments/proto/archive/native-abi/percpu-gs-origin/run.py'
 spec=importlib.util.spec_from_file_location('sha_transport',path);transport=importlib.util.module_from_spec(spec);spec.loader.exec_module(transport)
 for mode in ('native','compiled'):
  transport.guest(out,work,image,{'control':work/'control',**({'component.o':work/'component.o'} if mode=='compiled' else {})},'/control '+mode+' > /output/cases.csv 2> /output/control.log\necho $? > /output/control.rc',mode)
  if gzip.decompress((out/mode/'control.rc.gz').read_bytes()).strip()!=b'0':raise RuntimeError(mode+' failed')
  print(mode+' KVM complete',flush=True)
 rows=[gzip.decompress((out/mode/'cases.csv.gz').read_bytes()) for mode in ('native','compiled')]
 if rows[0]!=rows[1] or len(rows[0].splitlines())!=4097:raise RuntimeError('native/eBPF state differs')
 packed(out/'summary.json.gz',json.dumps(dict(calls=4096,differences=0,contexts=2)).encode())
 with tarfile.open(out/'work.tar.gz','w:gz') as archive:
  for name in ('source.bc','component.o','control','native-source.o','native-fixture.o'):archive.add(work/name,arcname='work/'+name)
 print('4096 native/eBPF return and complete-state comparisons match',flush=True)

if __name__=='__main__':main()
