#!/usr/bin/env python3
"""Linux mount-parent traversal and sequence wait with ordered path stores."""
import argparse,csv,resource,tarfile,io,hashlib,gzip,importlib.util,json,shlex,subprocess,traceback,shutil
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
 p=argparse.ArgumentParser();p.add_argument('--out',type=Path,required=True);p.add_argument('--reuse-native',type=Path);p.add_argument('--source',type=Path,default=ROOT/'results/proto-mountpoint-rcu-20261013-preflight/source.bc.gz');a=p.parse_args();out=a.out.resolve();out.mkdir(exist_ok=True);w=out/'work';w.mkdir(exist_ok=True)
 frozen=w/'sources';source=frozen / HERE.relative_to(ROOT);source.mkdir(parents=True)
 for name in ('run.py','shape.cpp','control.cpp','reader.bpf.c','fixture.h'):shutil.copyfile(HERE/name,source/name);packed(out/(name+'.gz'),(source/name).read_bytes())
 generic=frozen / 'experiments/proto/archive/loops/integer-parser-verified-steps';generic.mkdir(parents=True);shutil.copyfile(HERE / '../integer-parser-verified-steps/shape.cpp',generic/'shape.cpp');packed(out/'generic-cut.cpp.gz',(generic/'shape.cpp').read_bytes())
 try:
  archive_path=ROOT/'results/wk-history.tar.gz'
  member='wk-history/wk-20261012T212637Z.tar.gz'
  with tarfile.open(archive_path) as outer:
   with tarfile.open(fileobj=io.BytesIO(outer.extractfile(member).read())) as archive:
    summary=json.loads(gzip.decompress(archive.extractfile('summary.json.gz').read()))
    table={row['function']:row for row in csv.DictReader(io.StringIO(gzip.decompress(archive.extractfile('functions.tsv.gz').read()).decode()),delimiter='\t')}
    flags=next(json.loads(line) for line in gzip.decompress(archive.extractfile('per-function.jsonl.gz').read()).splitlines() if json.loads(line)['function']=='choose_mountpoint_rcu')
  selected=next(row for row in summary['busybox']['blocking_callees'] if row['callee']=='choose_mountpoint_rcu')
  traced=next(row for row in csv.DictReader((ROOT/'experiments/m2-busybox-set/canonical-executed.tsv').open(),delimiter='\t') if row['function']=='handle_dots')
  path=['handle_dots','choose_mountpoint_rcu']
  if not selected['cause'].startswith(('loop_bound:','verifier_limit:')) or not int(traced['events']):raise RuntimeError('No selected BusyBox-path failure')
  for caller,callee in zip(path,path[1:]):
   if callee not in table[caller]['callees'].split(','):raise RuntimeError('Missing recorded call edge')
  previous=[str(path) for path in (ROOT / 'experiments/proto').rglob('README.md') if path.parent!=HERE and '`choose_mountpoint_rcu`' in path.read_text()]
  packed(out/'selection.json.gz',json.dumps(dict(wk_run='wk-20261012T212637Z',archive=str(archive_path),member=member,per_function=flags,blocker=selected,trace_root=traced,path=path,previous_measured_readmes=previous,new_operations=0)).encode())
  (w/'source.bc').write_bytes(gzip.decompress(a.source.read_bytes()))
  packed(out/'source-extraction.log.gz',json.dumps(dict(source=str(a.source),scope='selected preflight leaf; no whole-image batch')).encode())
  packed(out/'source.bc.gz',(w/'source.bc').read_bytes());packed(out/'source.ll.gz',command(out,['llvm-dis-18',w/'source.bc','-o','-'],'source-ir'))
  command(out,['clang++-18','--version'],'compiler');command(out,['qemu-system-x86_64','--version'],'qemu')
  flags=shlex.split(subprocess.check_output(['llvm-config-18','--cxxflags','--ldflags','--system-libs','--libs','core','irreader','bitwriter','transformutils','analysis'],text=True))
  command(out,['clang++-18','-O2',*flags,'-std=c++17',source/'shape.cpp','-o',w/'shape'],'shape-build')
  command(out,['clang-18','-target','bpf','-fshort-wchar','-O2','-g','-emit-llvm','-c',source/'reader.bpf.c','-o',w/'reader.bc'],'reader-build')
  plugin=ROOT/'results/proto-deadline-pushable-20261013-01/assembly.so.gz';data=gzip.decompress(plugin.read_bytes());(w/'assembly.so').write_bytes(data);packed(out/'assembly.so.gz',data)
  packed(out/'assembly-input.json.gz',json.dumps(dict(path=str(plugin),sha256=hashlib.sha256(data).hexdigest(),scope='existing PAUSE hint/empty-barrier lowering; no new operation')).encode())
  command(out,['opt-18','-load-pass-plugin='+str(w/'assembly.so'),'-passes=p-x86-lower,verify',w/'source.bc','-o',w/'lowered.bc'],'landed-assembly')
  packed(out/'lowered.bc.gz',(w/'lowered.bc').read_bytes())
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
  packed(out/'context.json.gz',json.dumps(dict(image=str(image),image_sha256=hashlib.sha256(image.read_bytes()).hexdigest(),source=str(a.source),function='choose_mountpoint_rcu',native_plan='docs/native-set.md',native_set_wk_measurement='pending',scope='Mount-parent loop and sequence wait; path writes before wait; private checked data; no registration or full batch')).encode())
  if a.reuse_native:
   previous=a.reuse_native.resolve()
   if gzip.decompress((previous/'native.o.gz').read_bytes())!=(w/'native.o').read_bytes():raise RuntimeError('Native reuse changed the Linux object')
   old_control=gzip.decompress((previous/'control.cpp.gz').read_bytes()).decode()
   new_control=(source/'control.cpp').read_text()
   marker=' std::ifstream oracle'
   if old_control.split(marker)[0]!=new_control.split(marker)[0] or gzip.decompress((previous/'fixture.h.gz').read_bytes())!=(source/'fixture.h').read_bytes():raise RuntimeError('Native reuse changed the input generator or native observation branch')
   prior_context=json.loads(gzip.decompress((previous/'context.json.gz').read_bytes()))
   if prior_context['image_sha256']!=hashlib.sha256(image.read_bytes()).hexdigest():raise RuntimeError('Native reuse changed image')
   shutil.copytree(previous/'native',out/'native')
   packed(out/'native-reuse.json.gz',json.dumps(dict(previous=str(previous),unchanged=['native.o','fixture.h','input generator and native branch source','image'],changed='BPF fixture adapter only',purpose='reuse completed separate-native results while repairing private BPF transport')).encode())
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
