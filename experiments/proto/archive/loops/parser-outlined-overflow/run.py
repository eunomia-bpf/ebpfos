#!/usr/bin/env python3
"""Outline the actual integer parser overflow arithmetic as a scalar function."""
import argparse,csv,resource,hashlib,gzip,importlib.util,json,shlex,subprocess,traceback,shutil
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
 p=argparse.ArgumentParser();p.add_argument('--out',type=Path,required=True);p.add_argument('--source',type=Path);p.add_argument('--prepare-only',action='store_true');a=p.parse_args();out=a.out.resolve();out.mkdir(exist_ok=True);w=out/'work';w.mkdir(exist_ok=True)
 frozen=w/'sources';source=frozen / HERE.relative_to(ROOT);source.mkdir(parents=True)
 for name in ('run.py','shape.cpp','control.cpp','reader.bpf.c','fixture.h'):shutil.copyfile(HERE/name,source/name);packed(out/(name+'.gz'),(source/name).read_bytes())
 generic=frozen / 'experiments/proto/archive/loops/integer-parser-verified-steps';generic.mkdir(parents=True);shutil.copyfile(HERE / '../integer-parser-verified-steps/shape.cpp',generic/'shape.cpp');packed(out/'generic-cut.cpp.gz',(generic/'shape.cpp').read_bytes());shutil.copyfile(HERE / '../integer-parser-verified-steps/cases.h',generic/'cases.h');packed(out/'cases.h.gz',(generic/'cases.h').read_bytes())
 try:
  history=ROOT/'docs/history/wk-runs/wk-20261013T184705Z-busybox-worklist/functions-01.csv';current=next(r for r in csv.DictReader(history.open()) if r['function']=='_parse_integer_limit');history=ROOT/'experiments/proto/archive/loops/integer-parser-verified-steps/priority.csv';row=next(r for r in csv.DictReader(history.open()) if r['function']=='_parse_integer_limit');assert row['verifier_class']=='verifier_limit'
  scoped=ROOT/'docs/history/wk-runs/wk-busybox-open-scope-20261014T200028Z-result/blocking-callees.csv';latest=next(r for r in csv.DictReader(scoped.open()) if r['callee']=='_parse_integer_limit')
  coverage=ROOT/'docs/history/wk-runs/wk-busybox-coverage-20261012.csv';busybox=next(r for r in csv.DictReader(coverage.open()) if r['function']=='_parse_integer_limit' and r['kind']=='blocker');assert busybox['cause'].startswith('verifier_limit:')
  packed(out/'selection.json.gz',json.dumps(dict(wk_run=row['wk_run'],row=row,historical_busybox=busybox,later_worklist=current,latest_scoped=latest,previous='Generic parser back-edge cut already measured',question='Outline the finite five-operation overflow arithmetic block with four scalar arguments and an i32 result; keep original guard and loop cut',original_admission_gain=0,new_operations=0)).encode())
  command(out,['clang++-18','--version'],'compiler');command(out,['qemu-system-x86_64','--version'],'qemu')
  flags=shlex.split(subprocess.check_output(['llvm-config-18','--cxxflags','--ldflags','--system-libs','--libs','core','irreader','bitwriter','transformutils','analysis'],text=True))
  command(out,['clang++-18','-O2',*flags,'-std=c++17',source/'shape.cpp','-o',w/'shape'],'shape-build')
  if a.source:(w/'original.bc').write_bytes(gzip.decompress(a.source.read_bytes()))
  else:command(out,['llvm-extract-18','--func=_parse_integer_limit',CANONICAL/'linked-ir.bc','-o',w/'original.bc'],'source-extraction')
  command(out,[w/'shape',w/'original.bc','source',0,w/'reduced.bc'],'source-reduction')
  command(out,['opt-18','--strip-debug','-passes=globaldce',w/'reduced.bc','-o',w/'source.bc'],'source-unused-declarations')
  packed(out/'source.bc.gz',(w/'source.bc').read_bytes());packed(out/'source.ll.gz',command(out,['llvm-dis-18',w/'source.bc','-o','-'],'source-ir'))
  command(out,['clang-18','-target','bpf','-fshort-wchar','-O2','-g','-emit-llvm','-c',source/'reader.bpf.c','-o',w/'reader.bc'],'reader-build')
  command(out,['llvm-link-18',w/'source.bc',w/'reader.bc','-o',w/'combined.bc'],'reader-link')
  for q in (0,1,2):
   command(out,[w/'shape',w/'combined.bc','bpf',q,w/f'{q}.bc'],f'shape-{q}')
   command(out,['llc-18','-mtriple=bpf','-mcpu=v3','-stack-size-section','-filetype=obj',w/f'{q}.bc','-o',w/f'{q}.o'],f'codegen-{q}')
   for suffix in ('.bc','.o'):packed(out/(str(q)+suffix+'.gz'),(w/(str(q)+suffix)).read_bytes())
   packed(out/f'{q}.ll.gz',command(out,['llvm-dis-18',w/f'{q}.bc','-o','-'],f'ir-{q}'));command(out,['llvm-readobj-18','--stack-sizes',w/f'{q}.o'],f'stack-{q}')
  command(out,[w/'shape',w/'source.bc','native',0,w/'native.bc'],'native-shape');command(out,['llc-18','-mtriple=x86_64-linux-gnu','-filetype=obj',w/'native.bc','-o',w/'native.o'],'native-codegen')
  packed(out/'native.bc.gz',(w/'native.bc').read_bytes());packed(out/'native.o.gz',(w/'native.o').read_bytes())
  if a.prepare_only:return
  command(out,['clang++-18','-O2','-std=c++17','-Wall','-Wextra','-Werror','-static','-I',ROOT/'kernel/tools/lib','-I',ROOT/'kernel/tools/include',source/'control.cpp',w/'native.o',CANONICAL/'libbpf-current-cc0b.a','-lelf','-lz','-lzstd','-o',w/'control'],'control-build')
  packed(out/'control.gz',(w/'control').read_bytes())
  path=ROOT/'experiments/proto/archive/native-abi/percpu-gs-origin/run.py';packed(out/'transport.py.gz',path.read_bytes());spec=importlib.util.spec_from_file_location('transport',path);transport=importlib.util.module_from_spec(spec);spec.loader.exec_module(transport)
  image=ROOT/'.build/wk-typed-store-20261014T092314Z/image/arch/x86/boot/bzImage'
  packed(out/'context.json.gz',json.dumps(dict(image=str(image),image_sha256=hashlib.sha256(image.read_bytes()).hexdigest(),source=str(a.source) if a.source else str(CANONICAL/'linked-ir.bc'),function='_parse_integer_limit',native_plan='docs/native-set.md',scope='Same parser source and loop cut; outline only the overflow arithmetic with scalar inputs/result; no new operation or full batch')).encode())
  transport.guest(out,w,image,{'control':w/'control'},'/control native > /output/cases.csv 2> /output/control.log\necho $? > /output/control.rc\n/bin/busybox gzip /output/oracle.txt','native')
  assert gzip.decompress((out/'native/control.rc.gz').read_bytes()).strip()==b'0';print('Separate native KVM complete',flush=True)
  (w/'oracle.txt').write_bytes(gzip.decompress(gzip.decompress((out/'native/oracle.txt.gz.gz').read_bytes())))
  files={'control':w/'control','oracle.txt':w/'oracle.txt'};files.update({f'{q}.o':w/f'{q}.o' for q in (0,1,2)})
  transport.guest(out,w,image,files,'/control compiled > /output/cases.csv 2> /output/control.log\necho $? > /output/control.rc\n/bin/busybox gzip /output/records.bin','compiled')
  assert gzip.decompress((out/'compiled/control.rc.gz').read_bytes()).strip()==b'0';print('Stock-JIT KVM complete',flush=True)
 except Exception:packed(out/'failure.log.gz',traceback.format_exc().encode());raise
 finally:shutil.rmtree(w)
if __name__=='__main__':main()
