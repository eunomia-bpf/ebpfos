#!/usr/bin/env python3
"""Load and publish a BusyBox-path accounting component under BusyBox-generated work."""
import argparse,csv,gzip,hashlib,importlib.util,json,os,shlex,shutil,subprocess,tarfile
from pathlib import Path
from run_minmax import ROOT,HERE,CANONICAL,command,packed,restore_compiler,retained_blob
def main():
 p=argparse.ArgumentParser(description=__doc__)
 p.add_argument('--out',type=Path,required=True)
 p.add_argument('--source-run',type=Path,default=ROOT/'results/rt-busybox-vm-20261012-01')
 p.add_argument('--compiler-run',type=Path,default=ROOT/'results/rt-packed-reorder-20261012-03')
 p.add_argument('--kernel-build',type=Path,default=ROOT/'.build/u-cpu-image-172/fixture-free-image')
 p.add_argument('--effects',action='store_true',help='Exercise compiled export registration publication, rollback and removal')
 p.add_argument('--arrivals',action='store_true',help='Retain accepted scalar operations across publication and rollback')
 p.add_argument('--dispatch',choices=('counterexample','fixed'),help='Bind queued entries to their original accepted operation')
 a=p.parse_args();a.arrivals |= bool(a.dispatch);a.effects |= a.arrivals;out=a.out.resolve();out.mkdir();work=out/'work';work.mkdir();link=ROOT/'tools/componentizer/component_link'
 for path in [Path(__file__),HERE/'run_minmax.py',*[HERE/n for n in ('vm_fixture.h','vm_fixture.c','vm_storage.c','vm_segment.c','vm_control.cpp','test_vm_imports.py')],
              *[ROOT/f'runtime/link/compiled/{n}.{s}' for n in ('execution','drain','link','effects','arrival') for s in ('c','h')],ROOT/'runtime/link/compiled/execution_effects.c',ROOT/'runtime/link/compiled/execution_writer.h',
              *[link/n for n in ('elf_prepare.cpp','elf_link.cpp','version_object.cpp','runtime_contract.cpp','compiled_imports.cpp','unit_types.h')],ROOT/'tools/ownership/btf_model.cpp',ROOT/'tools/ownership/btf_model.h']:
  packed(out/(path.name+'.gz'),path.read_bytes())
 record=restore_compiler(a.compiler_run,work/'compiler');packed(out/'compiler-record.json.gz',json.dumps(record,indent=2).encode())
 source=work/'source.bc';source.write_bytes(gzip.decompress(retained_blob(a.source_run,'source.bc.gz')));packed(out/'source.bc.gz',source.read_bytes())
 flags=shlex.split(subprocess.check_output(['llvm-config-18','--cxxflags','--ldflags','--system-libs','--libs','core','passes','support','irreader','bitwriter'],text=True))
 includes=['-I',ROOT/'kernel/tools/lib','-I',ROOT/'kernel/tools/include'];library=a.kernel_build.parent/'source/tools/lib/bpf/libbpf.a'
 command(out,['clang++-18',*flags,'-std=c++17','-O2',link/'version_object.cpp','-o',work/'version-object'],'build-version')
 command(out,['clang++-18',*flags,'-std=c++17','-O2','-fPIC','-shared',link/'elf_prepare.cpp','-o',work/'prepare.so'],'build-prepare')
 command(out,['clang++-18',*flags,'-std=c++17','-O2',link/'compiled_imports.cpp','-o',work/'compiled-imports'],'build-imports')
 command(out,['python3',HERE/'test_vm_imports.py','--out',out,'--tool',work/'compiled-imports','--types',work/'compiler/types.so'],'import-controls')
 for name in ('elf_link','runtime_contract'):
  command(out,['clang++-18',*flags,'-std=c++17','-O2','-fexceptions',*includes,link/(name+'.cpp'),ROOT/'tools/ownership/btf_model.cpp',library,
    '-lelf','-lz','-lzstd','-o',work/name],'build-'+name)
 env=dict(os.environ,EBPFOS_TYPE_BTF=str(a.kernel_build/'vmlinux'),EBPFOS_STATIC_CALL_BTF=str(CANONICAL/'vmlinux.btf'),
          EBPFOS_ASM_FILES_FEATURES=str(CANONICAL/'feature-bits.tsv'),P_X86_TABLE=str(CANONICAL/'p-source-table.tsv'))
 common=['clang-18','-O2','-g','-fshort-wchar','-funsigned-char','-fno-vectorize','-fno-slp-vectorize','-fno-eliminate-unused-debug-types','-I',HERE]
 if a.effects:common+=['-DRT_VM_EFFECTS']
 if a.arrivals:common+=['-DRT_VM_ARRIVALS']
 if a.arrivals and a.dispatch!='counterexample':common+=['-DRT_VM_BOUND_DISPATCH']
 headers=a.kernel_build.parent/'source';kernel_flags=['-D__KERNEL__','-DMODULE','-DKBUILD_MODNAME="rt_vm"',
  '-include',headers/'include/linux/kconfig.h','-include',headers/'include/linux/compiler_types.h']
 for path in (headers/'arch/x86/include',a.kernel_build/'arch/x86/include/generated',headers/'include',a.kernel_build/'include',
  headers/'arch/x86/include/uapi',a.kernel_build/'arch/x86/include/generated/uapi',headers/'include/uapi',a.kernel_build/'include/generated/uapi'):
  kernel_flags+=['-I',path]
 def lower(name,current):
  for stage,plugins,passes in record['lowering_stages']:
   target=work/(name+'-'+stage+'.bc');command(out,['opt-18',*['-load-pass-plugin='+str(work/'compiler'/(plugin+'.so')) for plugin in plugins],
    '-passes='+passes,current,'-o',target],name+'-'+stage,env=env);current=target
  return current
 def emit(name,current):
  target=work/(name+'-prepared.bc');command(out,['opt-18','-load-pass-plugin='+str(work/'prepare.so'),'-passes=ebpfos-component-elf,verify',current,'-o',target],name+'-prepare')
  packed(out/(name+'.ll.gz'),command(out,['llvm-dis-18',target,'-o','-'],name+'-ir'))
  command(out,['llc-18','-mtriple=bpf','-mcpu=v3','-filetype=obj',target,'-o',work/(name+'.o')],name+'-emit');packed(out/(name+'.o.gz'),(work/(name+'.o')).read_bytes())
 native=[]
 for version in (1,2):
  name='v'+str(version);current=source
  if version==2:
   current=work/'v2-source.bc';command(out,['opt-18','-passes=default<O3>,verify',source,'-o',current],'v2-optimize')
  named=work/(name+'-native.bc');command(out,[work/'version-object',current,named,name+'_'],name+'-native-names')
  command(out,['clang-18','-O2','-c',named,'-o',work/(name+'-native.o')],name+'-native');native.append(work/(name+'-native.o'))
  current=lower(name,current);named=work/(name+'-named.bc');command(out,[work/'version-object',current,named,name+'_'],name+'-names');emit(name,named)
 units=[]
 rename=['-DRT_VM_NATIVE','-Drt_vm_data=native_vm_data','-Drt_vm_worker=native_vm_worker','-Drt_vm_manager=native_vm_manager','-Drt_vm_hold=native_vm_hold']
 runtime=['execution','drain','link']+(['effects','execution_effects'] if a.effects else [])
 if a.arrivals:runtime+=['arrival']
 for name,path in [(n,ROOT/f'runtime/link/compiled/{n}.c') for n in runtime]+[('fixture',HERE/'vm_fixture.c')]:
  target=work/(name+'.bc');command(out,[*common,'-emit-llvm','-c',path,'-o',target],name+'-source');units.append(target)
  command(out,[*common,*rename,'-c',path,'-o',work/(name+'-native.o')],name+'-native');native.append(work/(name+'-native.o'))
 for name,path,macros in [('storage',HERE/'vm_storage.c',[])]+[(f'segment-v{i}',HERE/'vm_segment.c',[f'-DRT_VM_SOURCE=v{i}_vm_stat_account',f'-DRT_VM_SEGMENT=rt_vm_segment_v{i}',f'-DRT_VM_VERSION={i}']) for i in (1,2)]:
  # Retain the complete actual kernel declarations for the test objects.
  preprocessed=work/(name+'.i');preprocessed.write_bytes(command(out,[*common,*kernel_flags,*macros,'-E',path],name+'-preprocess'));packed(out/(name+'.i.gz'),preprocessed.read_bytes())
  target=work/(name+'.bc');command(out,[*common,'-x','c','-emit-llvm','-c',preprocessed,'-o',target],name+'-source');units.append(target)
  native_i=work/(name+'-native.i');native_i.write_bytes(command(out,[*common,*kernel_flags,*macros,*rename,'-E',path],name+'-native-preprocess'));packed(out/(name+'-native.i.gz'),native_i.read_bytes())
  command(out,[*common,'-x','c','-c',native_i,'-o',work/(name+'-native.o')],name+'-native');native.append(work/(name+'-native.o'))
 caller=work/'caller-source.bc';command(out,['llvm-link-18',*units,'-o',caller],'assemble-caller');caller=lower('caller',caller)
 bound=work/'caller-bound.bc';command(out,[work/'compiled-imports',caller,bound,work/'v1-named.bc',work/'v2-named.bc'],'prepare-compiled-imports')
 command(out,['llvm-diff-18',caller,bound],'import-instructions-unchanged');emit('caller',bound)
 command(out,[work/'elf_link',work/'vm.o',work/'v1.o',work/'v2.o',work/'caller.o'],'typed-elf-link');packed(out/'vm.o.gz',(work/'vm.o').read_bytes())
 command(out,['llvm-objdump-18','-dr',work/'vm.o'],'disassembly')
 for i in (1,2):
  command(out,[work/'runtime_contract',work/'vm.o','vm_stat_account',work/f'contract-v{i}.bin',work/f'contract-v{i}.json','--btf-name',f'v{i}_vm_stat_account'],f'contract-v{i}')
  for suffix in ('bin','json'):packed(out/f'contract-v{i}.{suffix}.gz',(work/f'contract-v{i}.{suffix}').read_bytes())
 command(out,['clang++-18','-O2','-static','-pthread',*(['-DRT_VM_EFFECTS'] if a.effects else []),*(['-DRT_VM_ARRIVALS'] if a.arrivals else []),*(['-DRT_VM_DISPATCH_TEST'] if a.dispatch else []),*includes,'-I',HERE,HERE/'vm_control.cpp',*native,library,'-lelf','-lz','-lzstd','-o',work/'control'],'build-control')
 image=a.kernel_build/'arch/x86/boot/bzImage'
 packed(out/'context.json.gz',json.dumps(dict(image=str(image),image_sha256=hashlib.sha256(image.read_bytes()).hexdigest(),compiler=record['compiler'],
  stages=record['lowering_stages'],effects=a.effects,arrivals=a.arrivals,dispatch=a.dispatch,source='vm_stat_account: canonical unmodified selected IR',scope='Private mm_struct objects; BusyBox-generated requests, resident graph publication, no live syscall routing.'),indent=2).encode())
 workload='''#!/bin/busybox sh
set -e
mkdir /tmp
i=1
while [ "$i" -le 128 ]; do
 pages=$((i % 7 + 1))
 /bin/busybox dd if=/dev/zero of=/tmp/input bs=4096 count="$pages" 2>/dev/null
 /bin/busybox cp /tmp/input /tmp/copy
 /bin/busybox cmp /tmp/input /tmp/copy
 size=$(/bin/busybox wc -c < /tmp/copy)
 pages=$((size / 4096))
 case $((i % 4)) in 0) flags=0;; 1) flags=4;; 2) flags=256;; 3) flags=2;; esac
 echo "$flags $pages"
 /bin/busybox rm /tmp/input /tmp/copy
 i=$((i + 1))
done
'''
 (work/'workload').write_text(workload);packed(out/'workload.gz',workload.encode())
 spec=importlib.util.spec_from_file_location('transport',ROOT/'experiments/proto/archive/native-abi/percpu-gs-origin/run.py');transport=importlib.util.module_from_spec(spec);spec.loader.exec_module(transport)
 files={'control':work/'control','workload':work/'workload',**{f'contract-v{i}.bin':work/f'contract-v{i}.bin' for i in (1,2)}}
 for mode in ('native','compiled'):
  launch='''/bin/busybox mkdir -p /sys/kernel/tracing
/bin/busybox mount -t tracefs tracefs /sys/kernel/tracing
echo vm_stat_account > /sys/kernel/tracing/set_ftrace_filter
echo function > /sys/kernel/tracing/current_tracer
echo 1 > /sys/kernel/tracing/tracing_on
/workload > /output/requests.txt 2>/output/workload.log
echo $? > /output/workload.rc
echo 0 > /sys/kernel/tracing/tracing_on
/bin/busybox cat /sys/kernel/tracing/trace > /output/workload.trace
echo nop > /sys/kernel/tracing/current_tracer
cd /output
'''+ '/control '+mode+' < /output/requests.txt > /output/control.log 2>&1\necho $? > /output/control.rc\n'
  transport.guest(out,work,image,files if mode=='native' else dict(files,**{'vm.o':work/'vm.o'}),launch,mode)
  assert gzip.decompress((out/mode/'workload.rc.gz').read_bytes()).strip()==b'0'
  assert gzip.decompress((out/mode/'control.rc.gz').read_bytes()).strip()==(b'13' if a.dispatch=='counterexample' else b'0'),mode
 def lines(mode):
  text=gzip.decompress((out/mode/'control.log.gz').read_bytes()).decode();return [line for line in text.splitlines() if line[:1].isdigit() and ',' in line]
 assert lines('native')==lines('compiled') and len(lines('native'))==(201 if a.dispatch=='counterexample' else (208 if a.arrivals else 176))
 if a.effects:
  assert gzip.decompress((out/'native/effects.csv.gz').read_bytes())==gzip.decompress((out/'compiled/effects.csv.gz').read_bytes())
 if a.arrivals:
  assert gzip.decompress((out/'native/arrivals.csv.gz').read_bytes())==gzip.decompress((out/'compiled/arrivals.csv.gz').read_bytes())
 if a.dispatch:
  assert gzip.decompress((out/'native/dispatch.csv.gz').read_bytes())==gzip.decompress((out/'compiled/dispatch.csv.gz').read_bytes())
 with tarfile.open(out/'work.tar.gz','w:gz') as t:t.add(work,arcname='work')
 shutil.rmtree(work)
 print('Counterexample: seven delayed entries consume new operations in both guests.' if a.dispatch=='counterexample' else
  'BusyBox requests: 128; publications: 8; '+str(336 if a.arrivals else 288)+' original source calls; complete observations match.',flush=True)
if __name__=='__main__':main()
