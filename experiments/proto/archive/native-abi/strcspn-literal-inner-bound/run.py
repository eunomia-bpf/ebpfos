#!/usr/bin/env python3
"""Recover actual literal reject bounds before cutting a string scan."""
import argparse,csv,gzip,hashlib,importlib.util,json,resource,shlex,shutil,subprocess,traceback
from pathlib import Path
HERE=Path(__file__).resolve().parent;ROOT=next(p for p in HERE.parents if (p / 'tools/jobs/__init__.py').is_file())
CANONICAL=Path('/workspaces/canonical/20261006-2d3e88d9f')
def packed(p,data):p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(gzip.compress(data))
def command(out,args,name):
 args=list(map(str,args));r=subprocess.run(args,capture_output=True);packed(out/(name+'.log.gz'),json.dumps(dict(argv=args,rc=r.returncode)).encode()+b'\n'+r.stdout+r.stderr)
 if r.returncode:raise RuntimeError(name+': '+r.stderr.decode(errors='replace')[-2500:])
 return r.stdout
def main():
 resource.setrlimit(resource.RLIMIT_CORE,(0,0));p=argparse.ArgumentParser();p.add_argument('--out',type=Path,required=True);p.add_argument('--prepare-only',action='store_true');p.add_argument('--source',type=Path,default=ROOT/'results/proto-strcspn-literal-20261014-discovery/source.bc.gz');a=p.parse_args();out=a.out.resolve();out.mkdir();w=out/'work';w.mkdir();frozen=w/'sources';source=frozen / HERE.relative_to(ROOT);source.mkdir(parents=True)
 try:
  for name in ('run.py','shape.cpp','reader.bpf.c','fixture.h','control.cpp','cases.h','discover.cpp'):
   if (HERE/name).exists():shutil.copyfile(HERE/name,source/name);packed(out/(name+'.gz'),(source/name).read_bytes())
  generic=frozen / 'archive/experiments/proto/archive/loops/integer-parser-verified-steps';generic.mkdir(parents=True);shutil.copyfile(HERE / '../../loops/integer-parser-verified-steps/shape.cpp',generic/'shape.cpp');packed(out/'generic-cut.cpp.gz',(generic/'shape.cpp').read_bytes())
  row=next(r for r in csv.DictReader((ROOT/'archive/history/wk-runs/wk-20261013T184705Z-busybox-worklist/functions-01.csv').open()) if r['function']=='strcspn');assert row['cause'].startswith(('loop_bound:','verifier_limit:'));packed(out/'selection.json.gz',json.dumps(dict(row=row,wk_run='wk-20261013T184705Z',question='peel the actual constant reject scan;cut only the remaining input scan',previous='strcspn-compiled-steps;two cuts already measured',original_admission_gain=0,new_operations=0)).encode())
  command(out,['clang++-18','--version'],'compiler');command(out,['qemu-system-x86_64','--version'],'qemu')
  flags=shlex.split(subprocess.check_output(['llvm-config-18','--cxxflags','--ldflags','--system-libs','--libs','core','irreader','bitwriter','transformutils','analysis'],text=True));command(out,['clang++-18','-O2',*flags,'-std=c++17',source/'shape.cpp','-o',w/'shape'],'shape-build')
  if a.source:(w/'source.bc').write_bytes(gzip.decompress(a.source.read_bytes()))
  else:
   command(out,['llvm-extract-18','--func=strcspn','--glob=.str.3.24830','--glob=.str.25243',CANONICAL/'linked-ir.bc','-o',w/'extracted.bc'],'source-extraction');command(out,['opt-18','--strip-debug','-passes=globaldce',w/'extracted.bc','-o',w/'source.bc'],'source-prune');(w/'extracted.bc').unlink()
  packed(out/'source.bc.gz',(w/'source.bc').read_bytes());packed(out/'source.ll.gz',command(out,['llvm-dis-18',w/'source.bc','-o','-'],'source-ir'))
  command(out,['clang-18','-target','bpf','-fshort-wchar','-O2','-g','-emit-llvm','-c',source/'reader.bpf.c','-o',w/'reader.bc'],'reader-build');command(out,['llvm-link-18',w/'source.bc',w/'reader.bc','-o',w/'combined.bc'],'reader-link')
  command(out,[w/'shape',w/'source.bc','layout',0,w/'literals.bin'],'literal-layout');packed(out/'literals.bin.gz',(w/'literals.bin').read_bytes())
  variants=list(range(4))
  for q in variants:
   label=str(q);shape_output=command(out,[w/'shape',w/'combined.bc','bpf',q,w/(label+'-full.bc')],'shape-'+label).decode();
   command(out,['opt-18','-passes=globaldce',w/(label+'-full.bc'),'-o',w/(label+'.bc')],'prune-'+label);packed(out/(label+'.bc.gz'),(w/(label+'.bc')).read_bytes());packed(out/(label+'.ll.gz'),command(out,['llvm-dis-18',w/(label+'.bc'),'-o','-'],'ir-'+label));command(out,['llc-18','-mtriple=bpf','-mcpu=v3','-stack-size-section','-filetype=obj',w/(label+'.bc'),'-o',w/(label+'.o')],'codegen-'+label);packed(out/(label+'.o.gz'),(w/(label+'.o')).read_bytes());command(out,['llvm-readobj-18','--stack-sizes',w/(label+'.o')],'stack-'+label)
  command(out,[w/'shape',w/'source.bc','native',0,w/'native-full.bc'],'native-shape');command(out,['opt-18','-passes=globaldce',w/'native-full.bc','-o',w/'native.bc'],'native-prune');command(out,['llc-18','-mtriple=x86_64-linux-gnu','-filetype=obj',w/'native.bc','-o',w/'native.o'],'native-codegen')
  for name in ('native.bc','native.o'):packed(out/(name+'.gz'),(w/name).read_bytes())
  packed(out/'native.ll.gz',command(out,['llvm-dis-18',w/'native.bc','-o','-'],'native-ir'))
  if a.prepare_only:return
  command(out,['clang++-18','-O2','-std=c++17','-Wall','-Wextra','-Werror','-static','-I',ROOT/'kernel/tools/lib','-I',ROOT/'kernel/tools/include',source/'control.cpp',w/'native.o',CANONICAL/'libbpf-current-cc0b.a','-lelf','-lz','-lzstd','-o',w/'control'],'control-build');packed(out/'control.gz',(w/'control').read_bytes())
  path=ROOT/'archive/experiments/proto/archive/native-abi/percpu-gs-origin/run.py';packed(out/'transport.py.gz',path.read_bytes());spec=importlib.util.spec_from_file_location('transport',path);transport=importlib.util.module_from_spec(spec);spec.loader.exec_module(transport)
  image=ROOT/'.build/wk-typed-store-20261014T092314Z/image/arch/x86/boot/bzImage';packed(out/'context.json.gz',json.dumps(dict(image=str(image),image_sha256=hashlib.sha256(image.read_bytes()).hexdigest(),scope='Actual strcspn;immutable literal reject arguments in canonical calls;inner peeling and ordinary folding before outer cut;private strings;original and BPF in separate KVM guests;no new operations')).encode())
  transport.guest(out,w,image,{'control':w/'control','literals.bin':w/'literals.bin'},'/control native > /output/cases.csv 2> /output/control.log\necho $? > /output/control.rc\n/bin/busybox gzip /output/oracle.bin /output/inputs.bin','native');assert gzip.decompress((out/'native/control.rc.gz').read_bytes()).strip()==b'0';print('Separate native KVM complete',flush=True)
  (w/'oracle.bin').write_bytes(gzip.decompress(gzip.decompress((out/'native/oracle.bin.gz.gz').read_bytes())));files={'control':w/'control','oracle.bin':w/'oracle.bin','literals.bin':w/'literals.bin'};files.update({str(q)+'.o':w/(str(q)+'.o') for q in variants})
  transport.guest(out,w,image,files,'/control compiled > /output/cases.csv 2> /output/control.log\necho $? > /output/control.rc\n/bin/busybox gzip /output/events.bin /output/pending.bin','compiled');assert gzip.decompress((out/'compiled/control.rc.gz').read_bytes()).strip()==b'0';print('Compiled KVM complete',flush=True)
 except BaseException:packed(out/'failure.log.gz',traceback.format_exc().encode());raise
 finally:shutil.rmtree(w)
if __name__=='__main__':main()
