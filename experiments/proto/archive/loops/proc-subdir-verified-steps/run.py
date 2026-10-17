#!/usr/bin/env python3
"""Proc directory tree descent with its real byte comparison."""
import argparse,csv,resource,io,tarfile,hashlib,gzip,importlib.util,json,shlex,subprocess,traceback,shutil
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
 p=argparse.ArgumentParser();p.add_argument('--out',type=Path,required=True);p.add_argument('--reuse-native',type=Path);p.add_argument('--selection',type=Path,default=ROOT/'results/proto-proc-subdir-20261013-02/selection.json.gz');p.add_argument('--source',type=Path,default=ROOT/'results/proto-proc-subdir-20261013-preflight/source.bc.gz');a=p.parse_args();out=a.out.resolve();out.mkdir(exist_ok=True);w=out/'work';w.mkdir(exist_ok=True)
 try:
  frozen=w/'sources';source=frozen / HERE.relative_to(ROOT);source.mkdir(parents=True)
  for name in ('run.py','shape.cpp','control.cpp','reader.bpf.c','fixture.h'):shutil.copyfile(HERE/name,source/name);packed(out/(name+'.gz'),(source/name).read_bytes())
  generic=frozen / 'experiments/proto/archive/loops/integer-parser-verified-steps';generic.mkdir(parents=True);shutil.copyfile(HERE / '../integer-parser-verified-steps/shape.cpp',generic/'shape.cpp');packed(out/'generic-cut.cpp.gz',(generic/'shape.cpp').read_bytes())
  archive_path=ROOT/'results/wk-history/wk-20261012T212637Z.tar.gz'
  if a.selection.exists():
   retained=json.loads(gzip.decompress(a.selection.read_bytes()))
   if retained['blocker']['callee']!='pde_subdir_find' or not retained['blocker']['cause'].startswith(('loop_bound:','verifier_limit:')):raise RuntimeError('Retained selection is not this loop blocker')
   packed(out/'selection.json.gz',json.dumps(retained).encode())
   packed(out/'selection-input.json.gz',json.dumps(dict(path=str(a.selection),scope='same completed WK selection and checked trace-root path; full published raw retired')).encode())
  else:
   with tarfile.open(archive_path) as archive:
    summary=json.loads(gzip.decompress(archive.extractfile('summary.json.gz').read()))
    table={row['function']:row for row in csv.DictReader(io.StringIO(gzip.decompress(archive.extractfile('functions.tsv.gz').read()).decode()),delimiter='\t')}
    flags=next(json.loads(line) for line in gzip.decompress(archive.extractfile('per-function.jsonl.gz').read()).splitlines() if json.loads(line)['function']=='pde_subdir_find')
   selected=next(row for row in summary['busybox']['blocking_callees'] if row['callee']=='pde_subdir_find')
   traced=next(row for row in csv.DictReader((ROOT/'experiments/m2-busybox-set/canonical-executed.tsv').open(),delimiter='\t') if row['function']=='proc_root_lookup')
   path=['proc_root_lookup','proc_lookup_de','pde_subdir_find']
   if not selected['cause'].startswith(('loop_bound:','verifier_limit:')) or not int(traced['events']):raise RuntimeError('No selected BusyBox path loop/limit failure')
   for caller,callee in zip(path,path[1:]):
    if callee not in table[caller]['callees'].split(','):raise RuntimeError('Recorded call path is missing '+callee)
   previous=[str(path) for path in (ROOT / 'experiments/proto').rglob('README.md') if path.parent!=HERE and '`pde_subdir_find`' in path.read_text()]
   packed(out/'selection.json.gz',json.dumps(dict(wk_run='wk-20261012T212637Z',per_function=flags,blocker=selected,trace_root=traced,path=path,previous_measured_readmes=previous,new_operations=0)).encode())
  if a.source.suffix=='.gz':
   (w/'source.bc').write_bytes(gzip.decompress(a.source.read_bytes()))
   packed(out/'source-extraction.log.gz',json.dumps(dict(source=str(a.source),scope='one retained recursive leaf; no canonical copy or full batch')).encode())
  else:
   command(out,['llvm-extract-18','--recursive','--func=pde_subdir_find',a.source,'-o',w/'source.bc'],'source-extraction')
  packed(out/'source.bc.gz',(w/'source.bc').read_bytes());packed(out/'source.ll.gz',command(out,['llvm-dis-18',w/'source.bc','-o','-'],'source-ir'))
  command(out,['clang++-18','--version'],'compiler');command(out,['qemu-system-x86_64','--version'],'qemu')
  flags=shlex.split(subprocess.check_output(['llvm-config-18','--cxxflags','--ldflags','--system-libs','--libs','core','irreader','bitwriter','transformutils','analysis'],text=True))
  command(out,['clang++-18','-O2',*flags,'-std=c++17',source/'shape.cpp','-o',w/'shape'],'shape-build')
  command(out,['clang-18','-target','bpf','-fshort-wchar','-O2','-g','-emit-llvm','-c',source/'reader.bpf.c','-o',w/'reader.bc'],'reader-build')
  compiler=ROOT/'results/wk-20261013T025513Z/compiler'
  for name in ('assembly','cttz'):
   data=gzip.decompress((compiler/(name+'.so.gz')).read_bytes());(w/(name+'.so')).write_bytes(data);packed(out/(name+'.so.gz'),data)
  packed(out/'compiler-inputs.json.gz',json.dumps(dict(snapshot=str(compiler),plugins={name:hashlib.sha256((w/(name+'.so')).read_bytes()).hexdigest() for name in ('assembly','cttz')},scope='existing frozen lowering; no assembly in selected body; frozen passes reused without compiler edit')).encode())
  command(out,['opt-18','-load-pass-plugin='+str(w/'assembly.so'),'-passes=p-x86-lower,verify',w/'source.bc','-o',w/'asm.bc'],'landed-assembly')
  command(out,['opt-18','-load-pass-plugin='+str(w/'cttz.so'),'-passes=ebpfos-lower-cttz,verify',w/'asm.bc','-o',w/'lowered.bc'],'landed-ctlz')
  packed(out/'lowered.bc.gz',(w/'lowered.bc').read_bytes());packed(out/'lowered.ll.gz',command(out,['llvm-dis-18',w/'lowered.bc','-o','-'],'lowered-ir'))
  command(out,['llvm-link-18',w/'lowered.bc',w/'reader.bc','-o',w/'combined.bc'],'reader-link')
  for q in (0,1,16):
   command(out,[w/'shape',w/'combined.bc','bpf',q,w/f'{q}.bc'],f'shape-{q}')
   command(out,['llc-18','-mtriple=bpf','-mcpu=v3','-stack-size-section','-filetype=obj',w/f'{q}.bc','-o',w/f'{q}.o'],f'codegen-{q}')
   for suffix in ('.bc','.o'):packed(out/(str(q)+suffix+'.gz'),(w/(str(q)+suffix)).read_bytes())
   packed(out/f'{q}.ll.gz',command(out,['llvm-dis-18',w/f'{q}.bc','-o','-'],f'ir-{q}'));command(out,['llvm-readobj-18','--stack-sizes',w/f'{q}.o'],f'stack-{q}')
  command(out,[w/'shape',w/'source.bc','native',0,w/'native.bc'],'native-shape');command(out,['llc-18','-mtriple=x86_64-linux-gnu','-filetype=obj',w/'native.bc','-o',w/'native.o'],'native-codegen')
  packed(out/'native.ll.gz',command(out,['llvm-dis-18',w/'native.bc','-o','-'],'native-ir'));packed(out/'native.bc.gz',(w/'native.bc').read_bytes());packed(out/'native.o.gz',(w/'native.o').read_bytes())
  command(out,['clang++-18','-O2','-std=c++17','-Wall','-Wextra','-Werror','-static','-I',ROOT/'kernel/tools/lib','-I',ROOT/'kernel/tools/include',source/'control.cpp',w/'native.o',CANONICAL/'libbpf-current-cc0b.a','-lelf','-lz','-lzstd','-o',w/'control'],'control-build')
  packed(out/'control.gz',(w/'control').read_bytes())
  path=ROOT/'experiments/proto/archive/native-abi/percpu-gs-origin/run.py';packed(out/'transport.py.gz',path.read_bytes());spec=importlib.util.spec_from_file_location('transport',path);transport=importlib.util.module_from_spec(spec);spec.loader.exec_module(transport)
  image=ROOT/'.build/kvm-test-kernel-x86_64/arch/x86/boot/bzImage'
  packed(out/'context.json.gz',json.dumps(dict(image=str(image),image_sha256=hashlib.sha256(image.read_bytes()).hexdigest(),source=str(a.source),function='pde_subdir_find',native_plan='docs/native-set.md',native_set_wk_measurement='pending',scope='Proc directory name/length tree ordering; source comparisons and child selection; no registration or full batch')).encode())
  if a.reuse_native:
   previous=a.reuse_native.resolve()
   for name in ('native.o','control'):
    if gzip.decompress((previous/(name+'.gz')).read_bytes())!=(w/name).read_bytes():raise RuntimeError('Native reuse changed '+name)
   prior_context=json.loads(gzip.decompress((previous/'context.json.gz').read_bytes()))
   if prior_context['image_sha256']!=hashlib.sha256(image.read_bytes()).hexdigest():raise RuntimeError('Native reuse changed image')
   shutil.copytree(previous/'native',out/'native')
   packed(out/'native-reuse.json.gz',json.dumps(dict(previous=str(previous),unchanged=['native.o','control','image'],purpose='reuse completed separate-native schedules while repairing only the private proc lookup adapter')).encode())
  else:
   transport.guest(out,w,image,{'control':w/'control'},'/control native > /output/cases.csv 2> /output/control.log\necho $? > /output/control.rc','native')
  assert gzip.decompress((out/'native/control.rc.gz').read_bytes()).strip()==b'0';print('Separate native KVM complete',flush=True)
  (w/'oracle.txt').write_bytes(gzip.decompress((out/'native/oracle.txt.gz').read_bytes()))
  files={'control':w/'control','oracle.txt':w/'oracle.txt'};files.update({f'{q}.o':w/f'{q}.o' for q in (0,1,16)})
  transport.guest(out,w,image,files,'/control compiled > /output/cases.csv 2> /output/control.log\necho $? > /output/control.rc','compiled')
  assert gzip.decompress((out/'compiled/control.rc.gz').read_bytes()).strip()==b'0';print('Stock-JIT KVM complete',flush=True)
 except Exception:packed(out/'failure.log.gz',traceback.format_exc().encode());raise
 finally:shutil.rmtree(w)
if __name__=='__main__':main()
