#!/usr/bin/env python3
"""Use exact SHA inner source bounds before selecting continuation cuts."""
import argparse,resource,tarfile,hashlib,gzip,importlib.util,json,shlex,subprocess,traceback,shutil,io
from pathlib import Path
HERE=Path(__file__).resolve().parent;ROOT=next(p for p in HERE.parents if (p / 'AGENTS.md').is_file())
CANONICAL=Path('/workspaces/canonical/20261006-2d3e88d9f')
def packed(p,data):p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(gzip.compress(data))
def command(out,args,name):
 args=list(map(str,args));p=subprocess.run(args,capture_output=True);packed(out/(name+'.log.gz'),json.dumps(dict(argv=args,rc=p.returncode)).encode()+b'\n'+p.stdout+p.stderr)
 if p.returncode:raise RuntimeError(name+': '+p.stderr.decode(errors='replace')[-2500:])
 return p.stdout
def main():
 resource.setrlimit(resource.RLIMIT_CORE,(0,0))
 p=argparse.ArgumentParser();p.add_argument('--out',type=Path,required=True);p.add_argument('--source',type=Path,default=ROOT/'results/proto-sha256-blocks-20261014-preflight/source.bc.gz');p.add_argument('--assembly',type=Path,default=ROOT/'.build/wk-whole-kernel/20261013T221458Z/assembly.so');p.add_argument('--cttz',type=Path,default=ROOT/'.build/wk-whole-kernel/20261013T221458Z/cttz.so');p.add_argument('--linker',type=Path,default=ROOT/'.build/wk-whole-kernel/20261013T221458Z/linker');a=p.parse_args();out=a.out.resolve();out.mkdir(exist_ok=True);w=out/'work';w.mkdir(exist_ok=True)
 frozen=w/'sources';source=frozen / HERE.relative_to(ROOT);source.mkdir(parents=True)
 for name in ('run.py','shape.cpp','control.cpp','reader.bpf.c','fixture.h'):shutil.copyfile(HERE/name,source/name);packed(out/(name+'.gz'),(source/name).read_bytes())
 generic=frozen / 'experiments/proto/archive/loops/integer-parser-verified-steps';generic.mkdir(parents=True);shutil.copyfile(HERE / '../integer-parser-verified-steps/shape.cpp',generic/'shape.cpp');packed(out/'generic-cut.cpp.gz',(generic/'shape.cpp').read_bytes())
 try:
  wk=ROOT/'results/wk-history/wk-20261013T221458Z.tar.gz'
  with tarfile.open(wk) as archive:
   summary=json.loads(gzip.decompress(archive.extractfile('summary.json.gz').read()))
   with gzip.GzipFile(fileobj=archive.extractfile('per-function.jsonl.gz')) as stream:
    flags=next(row for line in stream if (row:=json.loads(line))['function']=='sha256_blocks_generic')
  selected=next(row for row in summary['busybox']['blocking_callees'] if row['callee']=='sha256_blocks_generic')
  previous=[str(path) for path in (ROOT / 'experiments/proto').rglob('README.md') if path.parent!=HERE and '`sha256_blocks_generic`' in path.read_text()]
  if not selected['cause'].startswith(('loop_bound:','verifier_limit:')):raise RuntimeError('No selected loop failure')
  packed(out/'selection.json.gz',json.dumps(dict(wk_run='wk-20261013T221458Z',per_function=flags,blocker=selected,previous_measured_readmes=previous,new_operations=0)).encode())
  command(out,['clang++-18','--version'],'compiler');command(out,['qemu-system-x86_64','--version'],'qemu')
  flags=shlex.split(subprocess.check_output(['llvm-config-18','--cxxflags','--ldflags','--system-libs','--libs','core','irreader','bitwriter','transformutils','analysis'],text=True))
  command(out,['clang++-18','-O2',*flags,'-std=c++17',source/'shape.cpp','-o',w/'shape'],'shape-build')
  if a.source:
   (w/'original.bc').write_bytes(gzip.decompress(a.source.read_bytes()))
   command(out,[w/'shape',w/'original.bc','source',0,w/'reduced.bc'],'source-layout-reduction')
   command(out,['opt-18','--strip-debug','-passes=globaldce',w/'reduced.bc','-o',w/'source.bc'],'source-unused-declarations')
   (w/'original.bc').unlink();(w/'reduced.bc').unlink()
   packed(out/'source-extraction.log.gz',json.dumps(dict(source=str(a.source) if a.source else str(CANONICAL/'linked-ir.bc'),scope='retained selected caller closure; no whole-image batch')).encode())
  else:
   (w/'members').write_text('sha256_blocks_generic\n')
   command(out,[a.linker,'--input',CANONICAL/'linked-ir.bc','--members',w/'members','--entry','sha256_blocks_generic','--out',w/'original.bc','--graph',w/'source-graph.tsv'],'source-extraction')
   command(out,[w/'shape',w/'original.bc','source',0,w/'reduced.bc'],'source-layout-reduction')
   command(out,['opt-18','--strip-debug','-passes=globaldce',w/'reduced.bc','-o',w/'source.bc'],'source-unused-declarations')
   (w/'original.bc').unlink();(w/'reduced.bc').unlink()
  command(out,['opt-18','--strip-debug','-passes=globaldce',w/'source.bc','-o',w/'clean.bc'],'source-unused-declarations')
  (w/'clean.bc').replace(w/'source.bc')
  packed(out/'source.bc.gz',(w/'source.bc').read_bytes());packed(out/'source.ll.gz',command(out,['llvm-dis-18',w/'source.bc','-o','-'],'source-ir'))
  command(out,['clang-18','-target','bpf','-fshort-wchar','-O2','-g','-emit-llvm','-c',source/'reader.bpf.c','-o',w/'reader.bc'],'reader-build')
  command(out,['llvm-link-18',w/'source.bc',w/'reader.bc','-o',w/'combined.bc'],'reader-link')
  for q in (0,1,2,3):
   command(out,[w/'shape',w/'combined.bc','bpf',q,w/f'{q}.bc'],f'shape-{q}')
   packed(out/f'{q}.bc.gz',(w/f'{q}.bc').read_bytes())
   packed(out/f'{q}.ll.gz',command(out,['llvm-dis-18',w/f'{q}.bc','-o','-'],f'ir-{q}'))
   try:command(out,['llc-18','-mtriple=bpf','-mcpu=v3','-stack-size-section','-filetype=obj',w/f'{q}.bc','-o',w/f'{q}.o'],f'codegen-{q}')
   except RuntimeError:
    if q!=2 or b'BPF stack limit is exceeded' not in gzip.decompress((out/f'codegen-{q}.log.gz').read_bytes()):raise
    if (w/f'{q}.o').exists():(w/f'{q}.o').unlink()
    continue
   for suffix in ('.bc','.o'):packed(out/(str(q)+suffix+'.gz'),(w/(str(q)+suffix)).read_bytes())
   packed(out/f'{q}.ll.gz',command(out,['llvm-dis-18',w/f'{q}.bc','-o','-'],f'ir-{q}'));command(out,['llvm-readobj-18','--stack-sizes',w/f'{q}.o'],f'stack-{q}')
  command(out,[w/'shape',w/'source.bc','native',0,w/'native.bc'],'native-shape');command(out,['llc-18','-mtriple=x86_64-linux-gnu','-filetype=obj',w/'native.bc','-o',w/'native.o'],'native-codegen')
  packed(out/'native.ll.gz',command(out,['llvm-dis-18',w/'native.bc','-o','-'],'native-ir'));packed(out/'native.bc.gz',(w/'native.bc').read_bytes());packed(out/'native.o.gz',(w/'native.o').read_bytes())
  command(out,['clang++-18','-O2','-std=c++17','-Wall','-Wextra','-Werror','-static','-I',ROOT/'kernel/tools/lib','-I',ROOT/'kernel/tools/include',source/'control.cpp',w/'native.o',CANONICAL/'libbpf-current-cc0b.a','-lelf','-lz','-lzstd','-o',w/'control'],'control-build')
  packed(out/'control.gz',(w/'control').read_bytes())
  path=ROOT/'experiments/proto/archive/native-abi/percpu-gs-origin/run.py';packed(out/'transport.py.gz',path.read_bytes());spec=importlib.util.spec_from_file_location('transport',path);transport=importlib.util.module_from_spec(spec);spec.loader.exec_module(transport)
  image=ROOT/'.build/wk-typed-store-20261014T092314Z/image/arch/x86/boot/bzImage'
  packed(out/'context.json.gz',json.dumps(dict(image=str(image),image_sha256=hashlib.sha256(image.read_bytes()).hexdigest(),source=str(a.source) if a.source else str(CANONICAL/'linked-ir.bc'),function='sha256_blocks_generic',native_plan='docs/native-set.md',wk_image_scope='latest WK completed on its recorded L1 image; this uses existing diagnostic image',scope='Exact source trip counts 2/6/8 fully unrolled before generic cut; original and transformed SHA-256 on private objects in separate KVM guests; no new operations or whole-image batch')).encode())
  transport.guest(out,w,image,{'control':w/'control'},'/control native > /output/cases.csv 2> /output/control.log\necho $? > /output/control.rc','native')
  assert gzip.decompress((out/'native/control.rc.gz').read_bytes()).strip()==b'0';print('Separate native KVM complete',flush=True)
  (w/'oracle.txt').write_bytes(gzip.decompress((out/'native/oracle.txt.gz').read_bytes()))
  command(out,[w/'shape',w/'source.bc','native',2,w/'expanded.bc'],'expanded-native-shape');command(out,['llc-18','-mtriple=x86_64-linux-gnu','-filetype=obj',w/'expanded.bc','-o',w/'expanded.o'],'expanded-native-codegen')
  for name in ('expanded.bc','expanded.o'):packed(out/(name+'.gz'),(w/name).read_bytes())
  packed(out/'expanded.ll.gz',command(out,['llvm-dis-18',w/'expanded.bc','-o','-'],'expanded-ir'))
  command(out,['clang++-18','-O2','-std=c++17','-Wall','-Wextra','-Werror','-static','-I',ROOT/'kernel/tools/lib','-I',ROOT/'kernel/tools/include',source/'control.cpp',w/'expanded.o',CANONICAL/'libbpf-current-cc0b.a','-lelf','-lz','-lzstd','-o',w/'control-expanded'],'expanded-control-build');packed(out/'control-expanded.gz',(w/'control-expanded').read_bytes())
  transport.guest(out,w,image,{'control':w/'control-expanded'},'/control native > /output/cases.csv 2> /output/control.log\necho $? > /output/control.rc','native-expanded');assert gzip.decompress((out/'native-expanded/control.rc.gz').read_bytes()).strip()==b'0';print('Expanded native KVM complete',flush=True)
  files={'control':w/'control','oracle.txt':w/'oracle.txt'};files.update({f'{q}.o':w/f'{q}.o' for q in (0,1,2,3) if (w/f'{q}.o').exists()})
  transport.guest(out,w,image,files,'/control compiled > /output/cases.csv 2> /output/control.log\necho $? > /output/control.rc','compiled')
  assert gzip.decompress((out/'compiled/control.rc.gz').read_bytes()).strip()==b'0';print('Stock-JIT KVM complete',flush=True)
 except BaseException:packed(out/'failure.log.gz',traceback.format_exc().encode());raise
 finally:shutil.rmtree(w)
if __name__=='__main__':main()
