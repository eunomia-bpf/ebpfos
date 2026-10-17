#!/usr/bin/env python3
"""One bitmap search with output stores; never a whole-image batch; never a batch."""
import argparse,hashlib,gzip,importlib.util,json,shlex,subprocess,traceback,shutil
from pathlib import Path
HERE=Path(__file__).resolve().parent;ROOT=next(p for p in HERE.parents if (p / 'AGENTS.md').is_file())
CANONICAL=Path('/workspaces/canonical/20261006-2d3e88d9f')
def packed(p,data):p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(gzip.compress(data))
def command(out,args,name):
 args=list(map(str,args));p=subprocess.run(args,capture_output=True);packed(out/(name+'.log.gz'),json.dumps(dict(argv=args,rc=p.returncode)).encode()+b'\n'+p.stdout+p.stderr)
 if p.returncode:raise RuntimeError(name+': '+p.stderr.decode(errors='replace')[-2500:])
 return p.stdout
def main():
 p=argparse.ArgumentParser();p.add_argument('--out',type=Path,required=True);p.add_argument('--source',type=Path,default=ROOT/'.build/wk-whole-kernel/20261012T163930Z/prepared/linked.bc');p.add_argument('--selected',type=Path);a=p.parse_args();out=a.out.resolve();out.mkdir(exist_ok=True);w=out/'work';w.mkdir(exist_ok=True)
 frozen=w/'sources';source=frozen / HERE.relative_to(ROOT);source.mkdir(parents=True)
 for name in ('run.py','shape.cpp','control.cpp','reader.bpf.c','fixture.h','source.c'):shutil.copyfile(HERE/name,source/name);packed(out/(name+'.gz'),(source/name).read_bytes())
 generic=frozen / 'experiments/proto/archive/loops/integer-parser-verified-steps';generic.mkdir(parents=True);shutil.copyfile(HERE / '../integer-parser-verified-steps/shape.cpp',generic/'shape.cpp');packed(out/'generic-cut.cpp.gz',(generic/'shape.cpp').read_bytes())
 try:
  # The static root was inlined out of WK's linked IR. Retain its address
  # in unmodified Linux source; the two real helper bodies come from WK IR.
  missing=subprocess.run(['llvm-extract-18','--func=pcpu_find_zero_area',str(a.source),'-o',str(w/'absent.bc')],capture_output=True)
  packed(out/'linked-root-selection.log.gz',json.dumps(dict(rc=missing.returncode)).encode()+b'\n'+missing.stdout+missing.stderr)
  includes=['kernel','kernel/arch/x86/include','.build/kvm-test-kernel-x86_64/arch/x86/include/generated','kernel/include','.build/kvm-test-kernel-x86_64/include','kernel/arch/x86/include/uapi','.build/kvm-test-kernel-x86_64/arch/x86/include/generated/uapi','kernel/include/uapi','.build/kvm-test-kernel-x86_64/include/generated/uapi']
  args=['clang-18','-nostdinc']
  for path in includes:args+=['-I',ROOT/path]
  for name in ('compiler-version.h','kconfig.h','compiler_types.h'):args+=['-include',ROOT/'kernel/include/linux'/name]
  args+=['-D__KERNEL__','-DKBUILD_MODNAME="percpu"','-DKBUILD_BASENAME="percpu"','-DKBUILD_MODFILE="mm/percpu"','-O2','-g','-fshort-wchar','-funsigned-char','-fno-strict-aliasing','-fno-delete-null-pointer-checks','-fno-stack-protector','-fno-pic','-mno-red-zone','-mcmodel=kernel','-std=gnu11','-fms-extensions','-fcf-protection=branch']
  # Freeze the configured include expansion, rather than copying a kernel tree.
  expanded=command(out,[*args,'-E',source/'source.c'],'configured-source')
  packed(out/'source.i.gz',expanded);(w/'source.i').write_bytes(expanded)
  command(out,[*args,'-emit-llvm','-c',w/'source.i','-o',w/'tu.bc'],'source-compile')
  command(out,['llvm-extract-18','--recursive','--func=pcpu_find_zero_area',w/'tu.bc','-o',w/'root.bc'],'root-extraction')
  command(out,['llvm-extract-18','--recursive','--func=_find_next_bit','--func=_find_next_zero_bit',a.source,'-o',w/'helpers.bc'],'helper-extraction')
  packed(out/'helpers.bc.gz',(w/'helpers.bc').read_bytes());packed(out/'root.bc.gz',(w/'root.bc').read_bytes())
  command(out,['llvm-link-18',w/'root.bc',w/'helpers.bc','-o',w/'source.bc'],'source-link')
  packed(out/'kernel-config.gz',(ROOT/'.build/kvm-test-kernel-x86_64/.config').read_bytes())
  packed(out/'source.bc.gz',(w/'source.bc').read_bytes());packed(out/'source.ll.gz',command(out,['llvm-dis-18',w/'source.bc','-o','-'],'source-ir'))
  command(out,['clang++-18','--version'],'compiler');command(out,['qemu-system-x86_64','--version'],'qemu')
  flags=shlex.split(subprocess.check_output(['llvm-config-18','--cxxflags','--ldflags','--system-libs','--libs','core','irreader','bitwriter','transformutils','analysis'],text=True))
  command(out,['clang++-18','-O2',*flags,'-std=c++17',source/'shape.cpp','-o',w/'shape'],'shape-build')
  command(out,['clang-18','-target','bpf','-fshort-wchar','-O2','-g','-emit-llvm','-c',source/'reader.bpf.c','-o',w/'reader.bc'],'reader-build')
  compiler=ROOT/'results/wk-20261012T163930Z/compiler'
  for name in ('assembly','cttz'):
   plugin=compiler/(name+'.so.gz');packed(out/(name+'.so.gz'),gzip.decompress(plugin.read_bytes()))
   (w/(name+'.so')).write_bytes(gzip.decompress(plugin.read_bytes()))
  command(out,['opt-18','-load-pass-plugin='+str(w/'assembly.so'),'-passes=p-x86-lower,verify',w/'source.bc','-o',w/'asm.bc'],'existing-assembly')
  command(out,['opt-18','-load-pass-plugin='+str(w/'cttz.so'),'-passes=ebpfos-lower-cttz,verify',w/'asm.bc','-o',w/'lowered.bc'],'existing-cttz')
  packed(out/'lowered.bc.gz',(w/'lowered.bc').read_bytes())
  packed(out/'lowering.json.gz',json.dumps(dict(compiler=str(compiler),passes=['p-x86-lower','ebpfos-lower-cttz'],scope='reuse landed TZCNT lowering; no new KOperation')).encode())
  command(out,['llvm-link-18',w/'lowered.bc',w/'reader.bc','-o',w/'combined.bc'],'reader-link')
  for q in (0,1,16):
   command(out,[w/'shape',w/'combined.bc','bpf',q,w/f'{q}.bc'],f'shape-{q}')
   command(out,['llc-18','-mtriple=bpf','-mcpu=v3','-stack-size-section','-filetype=obj',w/f'{q}.bc','-o',w/f'{q}.o'],f'codegen-{q}')
   for suffix in ('.bc','.o'):packed(out/(str(q)+suffix+'.gz'),(w/(str(q)+suffix)).read_bytes())
   packed(out/f'{q}.ll.gz',command(out,['llvm-dis-18',w/f'{q}.bc','-o','-'],f'ir-{q}'));command(out,['llvm-readobj-18','--stack-sizes',w/f'{q}.o'],f'stack-{q}')
  command(out,[w/'shape',w/'source.bc','native',0,w/'native.bc'],'native-shape');command(out,['llc-18','-mtriple=x86_64-linux-gnu','-filetype=obj',w/'native.bc','-o',w/'native.o'],'native-codegen')
  packed(out/'native.bc.gz',(w/'native.bc').read_bytes());packed(out/'native.o.gz',(w/'native.o').read_bytes())
  command(out,['clang++-18','-O2','-std=c++17','-Wall','-Wextra','-Werror','-static','-I',ROOT/'kernel/tools/lib','-I',ROOT/'kernel/tools/include',source/'control.cpp',w/'native.o',CANONICAL/'libbpf-current-cc0b.a','-lelf','-lz','-lzstd','-o',w/'control'],'control-build')
  packed(out/'control.gz',(w/'control').read_bytes())
  path=ROOT/'experiments/proto/archive/native-abi/percpu-gs-origin/run.py';packed(out/'transport.py.gz',path.read_bytes());spec=importlib.util.spec_from_file_location('transport',path);transport=importlib.util.module_from_spec(spec);spec.loader.exec_module(transport)
  image=ROOT/'.build/kvm-test-kernel-x86_64/arch/x86/boot/bzImage'
  packed(out/'context.json.gz',json.dumps(dict(image=str(image),image_sha256=hashlib.sha256(image.read_bytes()).hexdigest(),source=str(a.source),function='pcpu_find_zero_area',native_plan='docs/native-set.md',native_set_wk_measurement='pending',scope='Largest skipped interval, alignment tie and output writes; unmodified source and real bitmap helpers; no native-set registration or full batch')).encode())
  transport.guest(out,w,image,{'control':w/'control'},'/control native > /output/cases.csv 2> /output/control.log\necho $? > /output/control.rc','native')
  assert gzip.decompress((out/'native/control.rc.gz').read_bytes()).strip()==b'0';print('Separate native KVM complete',flush=True)
  (w/'oracle.txt').write_bytes(gzip.decompress((out/'native/oracle.txt.gz').read_bytes()))
  files={'control':w/'control','oracle.txt':w/'oracle.txt'};files.update({f'{q}.o':w/f'{q}.o' for q in (0,1,16)})
  transport.guest(out,w,image,files,'/control compiled > /output/cases.csv 2> /output/control.log\necho $? > /output/control.rc','compiled')
  assert gzip.decompress((out/'compiled/control.rc.gz').read_bytes()).strip()==b'0';print('Stock-JIT KVM complete',flush=True)
 except Exception:packed(out/'failure.log.gz',traceback.format_exc().encode());raise
 finally:shutil.rmtree(w)
if __name__=='__main__':main()
