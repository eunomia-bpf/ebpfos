#!/usr/bin/env python3
"""Compile the complete ACPI argument selector with its original prefix and opcode metadata."""
import argparse,gzip,hashlib,importlib.util,json,resource,shlex,shutil,subprocess,tarfile,traceback
from pathlib import Path
HERE=Path(__file__).resolve().parent;ROOT=next(p for p in HERE.parents if (p / 'AGENTS.md').is_file())
CANONICAL=Path('/workspaces/canonical/20261006-2d3e88d9f')
def packed(p,data):p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(gzip.compress(data))
def command(out,args,name):
 args=list(map(str,args));r=subprocess.run(args,capture_output=True);packed(out/(name+'.log.gz'),json.dumps(dict(argv=args,rc=r.returncode)).encode()+b'\n'+r.stdout+r.stderr)
 if r.returncode:raise RuntimeError(name+': '+r.stderr.decode(errors='replace')[-2500:])
 return r.stdout
def main():
 resource.setrlimit(resource.RLIMIT_CORE,(0,0));p=argparse.ArgumentParser();p.add_argument('--out',type=Path,required=True);p.add_argument('--source',type=Path,default=ROOT/'results/proto-acpi-argument-steps-20261014-extraction/complete.bc.gz');a=p.parse_args();out=a.out.resolve();out.mkdir();w=out/'work';w.mkdir();frozen=w/'snapshot';source=frozen / HERE.relative_to(ROOT);source.mkdir(parents=True)
 for name in ('run.py','shape.cpp','control.cpp','reader.bpf.c','fixture.h','cut.h'):shutil.copyfile(HERE/name,source/name);packed(out/(name+'.gz'),(source/name).read_bytes())
 generic=frozen / 'experiments/proto/archive/loops/integer-parser-verified-steps';generic.mkdir(parents=True);shutil.copyfile(HERE / '../integer-parser-verified-steps/shape.cpp',generic/'shape.cpp');packed(out/'generic-cut.cpp.gz',(generic/'shape.cpp').read_bytes())
 # Preserve relative header paths for the reused landed source-object predicate.
 queue=[ROOT/'tools/componentizer/idioms/prefix_local_storage.h'];seen=set()
 for path in queue:
  if path in seen:continue
  seen.add(path);relative=path.relative_to(ROOT);target=frozen/relative;target.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(path,target)
  for include in __import__('re').findall(r'^#include \"([^\"]+)\"',path.read_text(),__import__('re').M):
   if (path.parent/include).is_file():queue.append(path.parent/include)
 with tarfile.open(out/'reused-headers.tar.gz','w:gz') as archive:
  for path in sorted(seen):archive.add(frozen/path.relative_to(ROOT),arcname=str(path.relative_to(ROOT)))
 try:
  with tarfile.open(ROOT/'results/wk-history/wk-20261013T221458Z.tar.gz') as archive:s=json.loads(gzip.decompress(archive.extractfile('summary.json.gz').read()))
  selected=next(r for r in s['busybox']['blocking_callees'] if r['callee']=='acpi_ps_get_arg');assert selected['cause'].startswith(('loop_bound:','verifier_limit:'))
  packed(out/'selection.json.gz',json.dumps(dict(function='acpi_ps_get_arg',wk_run='wk-20261013T221458Z',blocker=selected,scope='complete argument selector with source opcode tables, private linked objects and original stack bookkeeping; prior unchanged cut refused before execution',original_admission_gain=0,new_operations=0)).encode())
  command(out,['clang++-18','--version'],'compiler');command(out,['qemu-system-x86_64','--version'],'qemu')
  flags=shlex.split(subprocess.check_output(['llvm-config-18','--cxxflags','--ldflags','--system-libs','--libs','core','irreader','bitwriter','transformutils','analysis'],text=True))
  command(out,['clang++-18','-O2',*flags,'-std=c++17',source/'shape.cpp','-o',w/'shape'],'shape-build')
  selected=a.source or CANONICAL/'linked-ir.bc'
  if a.source:(w/'original.bc').write_bytes(gzip.decompress(a.source.read_bytes()));selected=w/'original.bc'
  command(out,[w/'shape',selected,'scope',0,w/'scope-full.bc'],'outline-region');command(out,['opt-18','--strip-debug','-passes=globaldce',w/'scope-full.bc','-o',w/'scope.bc'],'scope-prune')
  packed(out/'scope.bc.gz',(w/'scope.bc').read_bytes());packed(out/'scope.ll.gz',command(out,['llvm-dis-18',w/'scope.bc','-o','-'],'region-ir'));(w/'scope-full.bc').unlink()
  if a.source:(w/'original.bc').unlink()
  command(out,['clang-18','-target','bpf','-fshort-wchar','-O2','-g','-emit-llvm','-c',source/'reader.bpf.c','-o',w/'reader.bc'],'reader-build');command(out,['llvm-link-18',w/'scope.bc',w/'reader.bc','-o',w/'combined.bc'],'reader-link')
  for q in (0,1,16,17,65):
   command(out,[w/'shape',w/'combined.bc','bpf',q,w/f'{q}-full.bc'],f'shape-{q}');command(out,['opt-18','-passes=globaldce',w/f'{q}-full.bc','-o',w/f'{q}.bc'],f'prune-{q}');command(out,['llc-18','-mtriple=bpf','-mcpu=v3','-stack-size-section','-filetype=obj',w/f'{q}.bc','-o',w/f'{q}.o'],f'codegen-{q}')
   for suffix in ('.bc','.o'):packed(out/(str(q)+suffix+'.gz'),(w/(str(q)+suffix)).read_bytes())
   packed(out/f'{q}.ll.gz',command(out,['llvm-dis-18',w/f'{q}.bc','-o','-'],f'ir-{q}'))
  command(out,[w/'shape',w/'scope.bc','native',0,w/'native-full.bc'],'native-shape');command(out,['opt-18','-passes=globaldce',w/'native-full.bc','-o',w/'native.bc'],'native-prune');command(out,['llc-18','-mtriple=x86_64-linux-gnu','-filetype=obj',w/'native.bc','-o',w/'native.o'],'native-codegen');packed(out/'native.ll.gz',command(out,['llvm-dis-18',w/'native.bc','-o','-'],'native-ir'))
  for leaf in ('native.bc','native.o'):packed(out/(leaf+'.gz'),(w/leaf).read_bytes())
  packed(out/'native-disassembly.log.gz',command(out,['objdump','-dr',w/'native.o'],'native-disassembly'))
  command(out,['clang++-18','-O2','-std=c++17','-Wall','-Wextra','-Werror','-static','-I',ROOT/'kernel/tools/lib','-I',ROOT/'kernel/tools/include',source/'control.cpp',w/'native.o',CANONICAL/'libbpf-current-cc0b.a','-lelf','-lz','-lzstd','-o',w/'control'],'control-build');packed(out/'control.gz',(w/'control').read_bytes())
  path=HERE / 'guest.py';packed(out/'transport.py.gz',path.read_bytes());spec=importlib.util.spec_from_file_location('transport',path);transport=importlib.util.module_from_spec(spec);spec.loader.exec_module(transport)
  image=ROOT/'.build/wk-typed-store-20261014T092314Z/image/arch/x86/boot/bzImage';packed(out/'context.json.gz',json.dumps(dict(image=str(image),image_sha256=hashlib.sha256(image.read_bytes()).hexdigest(),function='acpi_ps_get_arg',source=str(a.source or CANONICAL/"linked-ir.bc"),scope='Complete original argument selector in separate native and compiled KVM guests; original opcode metadata, private objects and opaque stack bookkeeping; no new operations or whole-image run')).encode())
  transport.guest(out,w,image,{'control':w/'control'},'/control native > /output/cases.csv 2> /output/control.log\necho $? > /output/control.rc','native');assert gzip.decompress((out/'native/control.rc.gz').read_bytes()).strip()==b'0';print('Separate native KVM complete',flush=True)
  (w/'oracle.bin.z').write_bytes(gzip.decompress((out/'native/oracle.bin.z.gz').read_bytes()));files={'control':w/'control','oracle.bin.z':w/'oracle.bin.z'};files.update({f'{q}.o':w/f'{q}.o' for q in (0,1,16,17,65)})
  transport.guest(out,w,image,files,'/control compiled > /output/cases.csv 2> /output/control.log\necho $? > /output/control.rc','compiled');assert gzip.decompress((out/'compiled/control.rc.gz').read_bytes()).strip()==b'0';print('Stock-JIT KVM complete',flush=True)
 except BaseException:packed(out/'failure.log.gz',traceback.format_exc().encode());raise
 finally:shutil.rmtree(w)
if __name__=='__main__':main()
