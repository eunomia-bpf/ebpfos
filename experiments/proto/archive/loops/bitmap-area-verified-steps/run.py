#!/usr/bin/env python3
"""Aligned bitmap area search: restart and both real word scans."""
import argparse,resource,hashlib,gzip,importlib.util,json,shlex,subprocess,traceback,shutil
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
 p=argparse.ArgumentParser();p.add_argument('--out',type=Path,required=True);p.add_argument('--source',type=Path,default=ROOT/'results/proto-bitmap-area-20261013-preflight/source.bc.gz');a=p.parse_args();out=a.out.resolve();out.mkdir(exist_ok=True);w=out/'work';w.mkdir(exist_ok=True)
 frozen=w/'sources';source=frozen / HERE.relative_to(ROOT);source.mkdir(parents=True)
 for name in ('run.py','shape.cpp','control.cpp','reader.bpf.c','fixture.h'):shutil.copyfile(HERE/name,source/name);packed(out/(name+'.gz'),(source/name).read_bytes())
 generic=frozen / 'experiments/proto/archive/loops/integer-parser-verified-steps';generic.mkdir(parents=True);shutil.copyfile(HERE / '../integer-parser-verified-steps/shape.cpp',generic/'shape.cpp');packed(out/'generic-cut.cpp.gz',(generic/'shape.cpp').read_bytes())
 try:
  (w/'source.bc').write_bytes(gzip.decompress(a.source.read_bytes()))
  packed(out/'source-extraction.log.gz',json.dumps(dict(source=str(a.source),scope='selected preflight leaf; no whole-image batch')).encode())
  packed(out/'source.bc.gz',(w/'source.bc').read_bytes());packed(out/'source.ll.gz',command(out,['llvm-dis-18',w/'source.bc','-o','-'],'source-ir'))
  command(out,['clang++-18','--version'],'compiler');command(out,['qemu-system-x86_64','--version'],'qemu')
  flags=shlex.split(subprocess.check_output(['llvm-config-18','--cxxflags','--ldflags','--system-libs','--libs','core','irreader','bitwriter','transformutils','analysis'],text=True))
  command(out,['clang++-18','-O2',*flags,'-std=c++17',source/'shape.cpp','-o',w/'shape'],'shape-build')
  command(out,['clang-18','-target','bpf','-fshort-wchar','-O2','-g','-emit-llvm','-c',source/'reader.bpf.c','-o',w/'reader.bc'],'reader-build')
  plugin=ROOT/'results/proto-deadline-pushable-20261013-01/assembly.so.gz';data=gzip.decompress(plugin.read_bytes());(w/'assembly.so').write_bytes(data);packed(out/'assembly.so.gz',data)
  packed(out/'assembly-input.json.gz',json.dumps(dict(path=str(plugin),sha256=hashlib.sha256(data).hexdigest(),scope='existing frozen WK assembly decoder; two register TZCNT sites; no new lowering')).encode())
  command(out,['opt-18','-load-pass-plugin='+str(w/'assembly.so'),'-passes=p-x86-lower,verify',w/'source.bc','-o',w/'lowered.bc'],'landed-assembly');packed(out/'lowered.bc.gz',(w/'lowered.bc').read_bytes())
  packed(out/'lowered.ll.gz',command(out,['llvm-dis-18',w/'lowered.bc','-o','-'],'lowered-ir'))
  cttz_root=w/'cttz-source';frozen_paths=['tools/componentizer/whole_kernel/lower_cttz.cpp','tools/componentizer/idioms/bitmap_scan_bounds.h','tools/componentizer/idioms/bitmap_word_progress.h'];pin=subprocess.check_output(['git','rev-parse','HEAD'],cwd=ROOT,text=True).strip()
  for path in frozen_paths:
   data=subprocess.check_output(['git','show',pin+':'+path],cwd=ROOT);target=cttz_root/path;target.parent.mkdir(parents=True,exist_ok=True);target.write_bytes(data);packed(out/(path+'.gz'),data)
  packed(out/'cttz-source.json.gz',json.dumps(dict(pin=pin,paths=frozen_paths,scope='existing committed integer zero-count lowering and headers; no product edit')).encode())
  command(out,['clang++-18','-O2',*flags,'-std=c++17','-shared','-fPIC',cttz_root/frozen_paths[0],'-o',w/'cttz.so'],'cttz-build');packed(out/'cttz.so.gz',(w/'cttz.so').read_bytes())
  command(out,['opt-18','-load-pass-plugin='+str(w/'cttz.so'),'-passes=ebpfos-lower-cttz,verify',w/'lowered.bc','-o',w/'integer.bc'],'integer-lowering');packed(out/'integer.bc.gz',(w/'integer.bc').read_bytes())
  command(out,['llvm-link-18',w/'integer.bc',w/'reader.bc','-o',w/'combined.bc'],'reader-link')
  for q in (0,1,16):
   command(out,[w/'shape',w/'combined.bc','bpf',q,w/f'{q}.bc'],f'shape-{q}')
   command(out,['llc-18','-mtriple=bpf','-mcpu=v3','-stack-size-section','-filetype=obj',w/f'{q}.bc','-o',w/f'{q}.o'],f'codegen-{q}')
   for suffix in ('.bc','.o'):packed(out/(str(q)+suffix+'.gz'),(w/(str(q)+suffix)).read_bytes())
   packed(out/f'{q}.ll.gz',command(out,['llvm-dis-18',w/f'{q}.bc','-o','-'],f'ir-{q}'));command(out,['llvm-readobj-18','--stack-sizes',w/f'{q}.o'],f'stack-{q}')
  command(out,[w/'shape',w/'source.bc','native',0,w/'native.bc'],'native-shape');command(out,['llc-18','-mtriple=x86_64-linux-gnu','-filetype=obj',w/'native.bc','-o',w/'native.o'],'native-codegen')
  packed(out/'native.bc.gz',(w/'native.bc').read_bytes());packed(out/'native.o.gz',(w/'native.o').read_bytes());command(out,['llvm-objdump-18','-dr',w/'native.o'],'native-disassembly')
  command(out,[w/'shape',w/'source.bc','traced',0,w/'traced.bc'],'traced-shape');command(out,['llc-18','-mtriple=x86_64-linux-gnu','-filetype=obj',w/'traced.bc','-o',w/'traced.o'],'traced-codegen')
  packed(out/'traced.bc.gz',(w/'traced.bc').read_bytes());packed(out/'traced.o.gz',(w/'traced.o').read_bytes())
  command(out,['clang++-18','-O2','-std=c++17','-Wall','-Wextra','-Werror','-static','-I',ROOT/'kernel/tools/lib','-I',ROOT/'kernel/tools/include',source/'control.cpp',w/'native.o',w/'traced.o',CANONICAL/'libbpf-current-cc0b.a','-lelf','-lz','-lzstd','-o',w/'control'],'control-build')
  packed(out/'control.gz',(w/'control').read_bytes())
  path=ROOT/'experiments/proto/archive/native-abi/percpu-gs-origin/run.py';packed(out/'transport.py.gz',path.read_bytes());spec=importlib.util.spec_from_file_location('transport',path);transport=importlib.util.module_from_spec(spec);spec.loader.exec_module(transport)
  image=ROOT/'.build/kvm-test-kernel-x86_64/arch/x86/boot/bzImage'
  packed(out/'context.json.gz',json.dumps(dict(image=str(image),image_sha256=hashlib.sha256(image.read_bytes()).hexdigest(),source=str(a.source),function='bitmap_find_next_zero_area_off',native_plan='docs/native-set.md',native_set_wk_measurement='completed wk-20261012T212637Z; selection 843 overlapping BusyBox paths',scope='Six original arguments, modular alignment arithmetic and three loops after real helper inlining; original native TZCNT retained; no new operation, registration or full batch')).encode())
  transport.guest(out,w,image,{'control':w/'control'},'/control native > /output/cases.csv 2> /output/control.log\necho $? > /output/control.rc','native')
  assert gzip.decompress((out/'native/control.rc.gz').read_bytes()).strip()==b'0';print('Separate native KVM complete',flush=True)
  (w/'oracle.txt').write_bytes(gzip.decompress((out/'native/oracle.txt.gz').read_bytes()))
  files={'control':w/'control','oracle.txt':w/'oracle.txt'};files.update({f'{q}.o':w/f'{q}.o' for q in (0,1,16)})
  transport.guest(out,w,image,files,'/control compiled > /output/cases.csv 2> /output/control.log\necho $? > /output/control.rc','compiled')
  assert gzip.decompress((out/'compiled/control.rc.gz').read_bytes()).strip()==b'0';print('Stock-JIT KVM complete',flush=True)
 except Exception:packed(out/'failure.log.gz',traceback.format_exc().encode());raise
 finally:shutil.rmtree(w)
if __name__=='__main__':main()
