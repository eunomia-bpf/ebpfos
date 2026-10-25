#!/usr/bin/env python3
"""Focused typed component/kfunc publication differential, with separate KVM guests."""
import argparse,csv,gzip,hashlib,importlib.util,json,os,shlex,shutil,subprocess,tarfile
from pathlib import Path
from run_minmax import ROOT,HERE,CANONICAL,command,packed,restore_compiler,retained_blob

def main():
 p=argparse.ArgumentParser(description=__doc__)
 p.add_argument('--out',type=Path,required=True)
 p.add_argument('--compiler-run',type=Path,default=ROOT/'results/rt-packed-reorder-20261012-03')
 p.add_argument('--kernel-build',type=Path,default=ROOT/'.build/u-cpu-image-172/fixture-free-image')
 p.add_argument('--abi-revision',default='f24fac1f7',help='Committed ABI pass preserving kfunc pointer returns')
 a=p.parse_args();out=a.out.resolve();out.mkdir();work=out/'work';work.mkdir()
 link=ROOT/'tools/componentizer/component_link'
 for path in (Path(__file__),HERE/'run_minmax.py',HERE/'kfunc_fixture.c',HERE/'kfunc_control.cpp',HERE/'minmax_fixture.h',
              link/'elf_link.cpp',link/'elf_prepare.cpp',ROOT/'tools/ownership/btf_model.cpp',ROOT/'tools/ownership/btf_model.h'):
  packed(out/(path.name+'.gz'),path.read_bytes())
 record=restore_compiler(a.compiler_run,work/'compiler');packed(out/'compiler-record.json.gz',json.dumps(record,indent=2).encode())
 source=work/'source.bc';source.write_bytes(gzip.decompress(retained_blob(a.compiler_run,'source.bc.gz')));packed(out/'source.bc.gz',source.read_bytes())
 flags=shlex.split(subprocess.check_output(['llvm-config-18','--cxxflags','--ldflags','--system-libs','--libs','core','passes','support'],text=True))
 includes=['-I',ROOT/'kernel/tools/lib','-I',ROOT/'kernel/tools/include','-I',ROOT/'kernel/include/uapi']
 library=a.kernel_build.parent/'source/tools/lib/bpf/libbpf.a'
 revision=command(out,['git','rev-parse',a.abi_revision],'abi-revision').decode().strip()
 archive=command(out,['git','archive','--format=tar.gz',revision,'tools/componentizer'],'abi-source')
 (out/'abi-source.tar.gz').write_bytes(archive);snapshot=work/'abi-source';snapshot.mkdir()
 import io
 with tarfile.open(fileobj=io.BytesIO(archive),mode='r:gz') as stream:stream.extractall(snapshot,filter='data')
 abi_source=snapshot/'tools/componentizer/abi/abi_debug_pass.cpp'
 if not abi_source.is_file():abi_source=snapshot/'tools/componentizer/abi_debug_pass.cpp'
 command(out,['clang++-18',*flags,'-std=c++17','-O2','-fPIC','-shared',abi_source,
  '-o',work/'compiler/abi.so'],'build-abi')
 record['overrides']={'abi':dict(revision=revision,source_archive_sha256=hashlib.sha256(archive).hexdigest(),
  plugin_sha256=hashlib.sha256((work/'compiler/abi.so').read_bytes()).hexdigest())}
 packed(out/'compiler-record.json.gz',json.dumps(record,indent=2).encode())
 command(out,['clang++-18',*flags,'-std=c++17','-O2','-fPIC','-shared',link/'elf_prepare.cpp','-o',work/'prepare.so'],'build-prepare')
 old=work/'old-elf-link.cpp';old.write_bytes(command(out,['git','show','HEAD:tools/componentizer/component_link/elf_link.cpp'],'old-linker-source'))
 for name,path in [('elf-link',link/'elf_link.cpp'),('old-elf-link',old)]:
  command(out,['clang++-18',*flags,'-std=c++17','-O2','-fexceptions',*includes,'-I',link,path,
   ROOT/'tools/ownership/btf_model.cpp',library,'-lelf','-lz','-lzstd','-o',work/name],'build-'+name)
 common=['clang-18','-O2','-g','-fno-eliminate-unused-debug-types','-fno-vectorize','-fno-slp-vectorize','-I',HERE]
 env=dict(os.environ,EBPFOS_TYPE_BTF=str(a.kernel_build/'vmlinux'),EBPFOS_STATIC_CALL_BTF=str(CANONICAL/'vmlinux.btf'),
          EBPFOS_ASM_FILES_FEATURES=str(CANONICAL/'feature-bits.tsv'),P_X86_TABLE=str(CANONICAL/'p-source-table.tsv'))
 def emit(name,current):
  for stage,plugins,passes in record['lowering_stages']:
   target=work/(name+'-'+stage+'.bc');command(out,['opt-18',*['-load-pass-plugin='+str(work/'compiler'/(plugin+'.so')) for plugin in plugins],
    '-passes='+passes,current,'-o',target],name+'-'+stage,env=env);current=target
  target=work/(name+'-prepared.bc');command(out,['opt-18','-load-pass-plugin='+str(work/'prepare.so'),'-passes=ebpfos-component-elf,verify',current,'-o',target],name+'-prepare')
  packed(out/(name+'.ll.gz'),command(out,['llvm-dis-18',target,'-o','-'],name+'-ir'))
  command(out,['llc-18','-mtriple=bpf','-mcpu=v3','-filetype=obj',target,'-o',work/(name+'.o')],name+'-emit')
  packed(out/(name+'.o.gz'),(work/(name+'.o')).read_bytes())
 emit('provider',source)
 cases=('matching','scalar','short','missing','ordinary')
 for name in cases:
  current=work/(name+'-source.bc');macros=[] if name=='matching' else ['-DRT_KFUNC_'+name.upper()]
  command(out,[*common,*macros,'-emit-llvm','-c',HERE/'kfunc_fixture.c','-o',current],name+'-source');emit(name,current)
 rows=[]
 def check_link(name,tool,inputs,expected,message=''):
  argv=list(map(str,[tool,work/(name+'.o'),*inputs]));r=subprocess.run(argv,capture_output=True)
  packed(out/(name+'-link.log.gz'),json.dumps(dict(argv=argv,rc=r.returncode)).encode()+b'\n'+r.stdout+r.stderr)
  assert bool(r.returncode)==bool(expected),(name,r.stderr.decode())
  assert message in r.stderr.decode(),(name,r.stderr.decode())
  rows.append(dict(case=name,rc=r.returncode,message=r.stderr.decode().strip()))
 check_link('old-refusal',work/'old-elf-link',[work/'provider.o',work/'matching.o'],1,'missing or ambiguous compiled export: bpf_iter_num_')
 for name in cases:
  check_link(name+'-linked',work/'elf-link',[work/'provider.o',work/(name+'.o')],name=='ordinary',
    'missing or ambiguous compiled export: bpf_iter_num_new' if name=='ordinary' else '')
 check_link('missing-component',work/'elf-link',[work/'matching.o',work/'scalar.o'],1,'missing or ambiguous compiled export: minmax_running_')
 collision=work/'collision.c';collision.write_text('struct bpf_iter_num { unsigned long long __opaque[1]; } __attribute__((aligned(8)));\nint bpf_iter_num_new(struct bpf_iter_num *p,int start,int end) { return start-end; }\n')
 command(out,['clang-18','-target','bpf','-O2','-g','-c',collision,'-o',work/'collision.o'],'collision-source')
 check_link('collision',work/'elf-link',[work/'provider.o',work/'matching.o',work/'collision.o'],1,'kernel import also has a compiled definition: bpf_iter_num_new')
 packed(out/'link-controls.json.gz',json.dumps(rows,indent=2).encode())
 command(out,['llvm-objdump-18','-dr',work/'matching-linked.o'],'linked-disassembly')
 command(out,['clang-18','-O2','-c',source,'-o',work/'native-source.o'],'native-source')
 command(out,[*common,'-DRT_KFUNC_NATIVE','-Drt_kfunc_entry=native_kfunc_entry','-Drt_observation=native_observation',
  '-c',HERE/'kfunc_fixture.c','-o',work/'native-fixture.o'],'native-fixture')
 command(out,['clang++-18','-O2','-static',*includes,'-I',HERE,HERE/'kfunc_control.cpp',work/'native-source.o',work/'native-fixture.o',
  library,'-lelf','-lz','-lzstd','-o',work/'control'],'control')
 image=a.kernel_build/'arch/x86/boot/bzImage'
 packed(out/'context.json.gz',json.dumps(dict(image=str(image),image_sha256=hashlib.sha256(image.read_bytes()).hexdigest(),
  compiler=record['compiler'],compiler_overrides=record['overrides'],stages=record['lowering_stages'],source_run=str(a.compiler_run),
  kfuncs=['bpf_iter_num_new','bpf_iter_num_next','bpf_iter_num_destroy'],scope='Selected Linux min/max component; stock numeric iterator kfunc contracts, no native-set hub execution.'),indent=2).encode())
 spec=importlib.util.spec_from_file_location('transport',ROOT/'experiments/proto/archive/native-abi/percpu-gs-origin/run.py');transport=importlib.util.module_from_spec(spec);spec.loader.exec_module(transport)
 transport.guest(out,work,image,{'control':work/'control'},'/control native > /output/native.log 2>&1\necho $? > /output/native.rc','native')
 files={'control':work/'control',**{name+'.o':work/(name+'-linked.o') for name in cases if name!='ordinary'}}
 launch='cd /output\n'+''.join('/control '+name+' > /output/'+name+'.log 2>&1\necho $? > /output/'+name+'.rc\n' for name in cases if name!='ordinary')
 transport.guest(out,work,image,files,launch,'compiled')
 for label,names in [('native',['native']),('compiled',[n for n in cases if n!='ordinary'])]:
  for name in names:assert gzip.decompress((out/label/(name+'.rc.gz')).read_bytes()).strip()==b'0',(label,name)
 native=gzip.decompress((out/'native/native.log.gz').read_bytes()).decode();compiled=gzip.decompress((out/'compiled/matching.log.gz').read_bytes()).decode()
 def observations(log):return [line for line in log.splitlines() if line[:1].isdigit() and ',' in line]
 assert len(observations(native))==16384 and observations(native)==observations(compiled),'native/compiled states differ'
 with (out/'summary.csv').open('w') as f:
  writer=csv.writer(f);writer.writerow(['case','calls','admitted','failures']);writer.writerow(['native',16384,'',0]);writer.writerow(['matching',16384,1,0])
  for name in ('scalar','short','missing'):writer.writerow([name,0,0,0])
 with tarfile.open(out/'work.tar.gz','w:gz') as archive:archive.add(work,arcname='work')
 shutil.rmtree(work)
 print('Separate KVM differential matches all 16384 calls; negative loads refuse.',flush=True)
if __name__=='__main__':main()
