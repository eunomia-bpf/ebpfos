#!/usr/bin/env python3
"""Outline a finite multi-exit class span, sharing the loop-cut record."""
import argparse,csv,gzip,hashlib,importlib.util,json,resource,shlex,shutil,subprocess,tarfile,traceback
from pathlib import Path
HERE=Path(__file__).resolve().parent;ROOT=next(p for p in HERE.parents if (p / 'AGENTS.md').is_file())
CANONICAL=Path('/workspaces/canonical/20261006-2d3e88d9f')
def packed(p,data):p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(gzip.compress(data))
def command(out,args,name):
 args=list(map(str,args));p=subprocess.run(args,capture_output=True);packed(out/(name+'.log.gz'),json.dumps(dict(argv=args,rc=p.returncode)).encode()+b'\n'+p.stdout+p.stderr)
 if p.returncode:raise RuntimeError(name+': '+p.stderr.decode(errors='replace')[-2500:])
 return p.stdout
def main():
 resource.setrlimit(resource.RLIMIT_CORE,(0,0));p=argparse.ArgumentParser();p.add_argument('--out',type=Path,required=True);p.add_argument('--build-only',action='store_true');a=p.parse_args();out=a.out.resolve();out.mkdir();w=out/'work';w.mkdir()
 frozen=w/'sources';source=frozen / HERE.relative_to(ROOT);source.mkdir(parents=True)
 for name in ('run.py','shape.cpp','control.cpp','reader.bpf.c','fixture.h','kernel_cases.h'):shutil.copyfile(HERE/name,source/name);packed(out/(name+'.gz'),(source/name).read_bytes())
 generic=frozen / 'experiments/proto/archive/loops/integer-parser-verified-steps';generic.mkdir(parents=True);shutil.copyfile(HERE / '../integer-parser-verified-steps/shape.cpp',generic/'shape.cpp');packed(out/'generic-cut.cpp.gz',(generic/'shape.cpp').read_bytes())
 try:
  priority=ROOT/'docs/history/wk-runs/wk-20261013T184705Z-busybox-worklist/functions-01.csv'
  selected=next(r for r in csv.DictReader(priority.open()) if r['function']=='glob_match_str');assert selected['cause'].startswith(('loop_bound:','verifier_limit:'))
  packed(out/'selection.json.gz',json.dumps(dict(priority=str(priority),blocker=selected,question='Outline the finite character-class span after loop cutting, sharing the unchanged record and returning an exit selector; prior generic cuts are controls.',new_operations=0)).encode())
  command(out,['llvm-extract-18','--func=glob_match_str',CANONICAL/'linked-ir.bc','-o',w/'selected.bc'],'source-extract')
  command(out,['opt-18','--strip-debug','-passes=globaldce',w/'selected.bc','-o',w/'source.bc'],'source-clean')
  packed(out/'source.bc.gz',(w/'source.bc').read_bytes());packed(out/'source.ll.gz',command(out,['llvm-dis-18',w/'source.bc','-o','-'],'source-ir'))
  command(out,['clang++-18','--version'],'compiler');command(out,['qemu-system-x86_64','--version'],'qemu')
  flags=shlex.split(subprocess.check_output(['llvm-config-18','--cxxflags','--ldflags','--system-libs','--libs','core','irreader','bitwriter','transformutils','analysis'],text=True))
  command(out,['clang++-18','-O2',*flags,'-std=c++17',source/'shape.cpp','-o',w/'shape'],'shape-build');command(out,['clang-18','-target','bpf','-fshort-wchar','-O2','-g','-emit-llvm','-c',source/'reader.bpf.c','-o',w/'reader.bc'],'reader-build');command(out,['llvm-link-18',w/'source.bc',w/'reader.bc','-o',w/'combined.bc'],'reader-link')
  for q in (0,1,2):
   command(out,[w/'shape',w/'combined.bc','bpf',q,w/f'{q}.bc'],f'shape-{q}');command(out,['llc-18','-mtriple=bpf','-mcpu=v3','-stack-size-section','-filetype=obj',w/f'{q}.bc','-o',w/f'{q}.o'],f'codegen-{q}')
   for suffix in ('.bc','.o'):packed(out/(str(q)+suffix+'.gz'),(w/(str(q)+suffix)).read_bytes())
   packed(out/f'{q}.ll.gz',command(out,['llvm-dis-18',w/f'{q}.bc','-o','-'],f'ir-{q}'));command(out,['llvm-readobj-18','--stack-sizes',w/f'{q}.o'],f'stack-{q}')
  command(out,[w/'shape',w/'source.bc','native',0,w/'native.bc'],'native-shape');command(out,['llc-18','-mtriple=x86_64-linux-gnu','-filetype=obj',w/'native.bc','-o',w/'native.o'],'native-codegen')
  for name in ('native.bc','native.o'):packed(out/(name+'.gz'),(w/name).read_bytes())
  command(out,['llvm-objdump-18','-dr',w/'native.o'],'native-disassembly')
  command(out,['clang++-18','-O2','-std=c++17','-Wall','-Wextra','-Werror','-static','-I',ROOT/'kernel/tools/lib','-I',ROOT/'kernel/tools/include',source/'control.cpp',w/'native.o',CANONICAL/'libbpf-current-cc0b.a','-lelf','-lz','-lzstd','-o',w/'control'],'control-build');packed(out/'control.gz',(w/'control').read_bytes())
  if a.build_only:return
  path=ROOT/'experiments/proto/archive/native-abi/percpu-gs-origin/run.py';packed(out/'transport.py.gz',path.read_bytes());spec=importlib.util.spec_from_file_location('transport',path);transport=importlib.util.module_from_spec(spec);spec.loader.exec_module(transport)
  image=ROOT/'.build/wk-typed-store-20261014T092314Z/image/arch/x86/boot/bzImage';packed(out/'context.json.gz',json.dumps(dict(image=str(image),image_sha256=hashlib.sha256(image.read_bytes()).hexdigest(),source=str(CANONICAL/'linked-ir.bc'),function='glob_match_str',native_set_plan='docs/native-set.md',scope='Outline one finite multi-exit class region after unchanged three loop cuts; same record, reads and stores; no new operation, product rule or full batch')).encode())
  transport.guest(out,w,image,{'control':w/'control'},'/control native > /output/cases.csv 2> /output/control.log\necho $? > /output/control.rc\n/bin/busybox gzip /output/oracle.txt','native');assert gzip.decompress((out/'native/control.rc.gz').read_bytes()).strip()==b'0';print('Separate native KVM complete',flush=True)
  (w/'oracle.txt').write_bytes(gzip.decompress(gzip.decompress((out/'native/oracle.txt.gz.gz').read_bytes())));files={'control':w/'control','oracle.txt':w/'oracle.txt'};files.update({f'{q}.o':w/f'{q}.o' for q in (0,1,2)})
  transport.guest(out,w,image,files,'/control compiled > /output/cases.csv 2> /output/control.log\necho $? > /output/control.rc\n/bin/busybox gzip /output/records.bin','compiled');assert gzip.decompress((out/'compiled/control.rc.gz').read_bytes()).strip()==b'0';print('Stock-JIT KVM complete',flush=True)
 except Exception:packed(out/'failure.log.gz',traceback.format_exc().encode());raise
 finally:shutil.rmtree(w)
if __name__=='__main__':main()
