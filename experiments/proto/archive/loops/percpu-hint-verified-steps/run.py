#!/usr/bin/env python3
"""One allocator metadata scan; never a batch."""
import argparse,gzip,importlib.util,json,shlex,subprocess,traceback,shutil
from pathlib import Path
HERE=Path(__file__).resolve().parent;ROOT=next(p for p in HERE.parents if (p / 'AGENTS.md').is_file())
CANONICAL=Path('/workspaces/canonical/20261006-2d3e88d9f')
def packed(p,data):p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(gzip.compress(data))
def command(out,args,name):
 args=list(map(str,args));p=subprocess.run(args,capture_output=True);packed(out/(name+'.log.gz'),json.dumps(dict(argv=args,rc=p.returncode)).encode()+b'\n'+p.stdout+p.stderr)
 if p.returncode:raise RuntimeError(name+': '+p.stderr.decode(errors='replace')[-2500:])
 return p.stdout
def main():
 p=argparse.ArgumentParser();p.add_argument('--out',type=Path,required=True);p.add_argument('--reuse',type=Path);a=p.parse_args();out=a.out.resolve();out.mkdir(exist_ok=True);w=out/'work';w.mkdir(exist_ok=True)
 frozen=w/'sources';source=frozen / HERE.relative_to(ROOT);source.mkdir(parents=True)
 for name in ('run.py','shape.cpp','control.cpp','reader.bpf.c','fixture.h','cases.h'):shutil.copyfile(HERE/name,source/name);packed(out/(name+'.gz'),(source/name).read_bytes())
 generic=frozen / 'experiments/proto/archive/loops/integer-parser-verified-steps';generic.mkdir(parents=True);shutil.copyfile(HERE / '../integer-parser-verified-steps/shape.cpp',generic/'shape.cpp');packed(out/'generic-cut.cpp.gz',(generic/'shape.cpp').read_bytes())
 try:
  if a.reuse:
   reuse=a.reuse.resolve()
   for name in ('shape.cpp','control.cpp','cases.h','fixture.h'):assert (source/name).read_bytes()==gzip.decompress((reuse/(name+'.gz')).read_bytes()),'Native source changed; run native again'
   (w/'source.bc').write_bytes(gzip.decompress((reuse/'source.bc.gz').read_bytes()))
   packed(out/'reuse.json.gz',json.dumps(dict(native_run=str(reuse),source='selected leaf and real helpers from that run',reason='diagnostic BPF writer repair only')).encode())
  else:command(out,['llvm-extract-18','--recursive','--func=pcpu_chunk_refresh_hint',ROOT/'.build/wk-whole-kernel/20261011T235356Z/prepared/linked.bc','-o',w/'source.bc'],'source-extraction')
  packed(out/'source.bc.gz',(w/'source.bc').read_bytes());packed(out/'source.ll.gz',command(out,['llvm-dis-18',w/'source.bc','-o','-'],'source-ir'))
  compiler=ROOT/'results/wk-20261011T235356Z/compiler';plugin=compiler/'assembly.so.gz'
  for name in ('assembly','cttz'):
   packed_plugin=compiler/(name+'.so.gz');shutil.copyfile(packed_plugin,out/(name+'.so.gz'));(w/(name+'.so')).write_bytes(gzip.decompress(packed_plugin.read_bytes()))
  command(out,['opt-18','-load-pass-plugin='+str(w/'assembly.so'),'-passes=p-x86-lower,verify',w/'source.bc','-o',w/'asm.bc'],'assembly')
  command(out,['opt-18','-load-pass-plugin='+str(w/'cttz.so'),'-passes=ebpfos-lower-cttz,verify',w/'asm.bc','-o',w/'lowered.bc'],'cttz')
  packed(out/'lowered.bc.gz',(w/'lowered.bc').read_bytes())
  packed(out/'input.json.gz',json.dumps(dict(source=str(ROOT/'.build/wk-whole-kernel/20261011T235356Z/prepared/linked.bc'),function='pcpu_chunk_refresh_hint',wk_rank=14,recorded_compiled_callers=12264,wk_ranking='wk-20261011T175901Z',lowering_plugin=str(plugin))).encode())
  command(out,['clang++-18','--version'],'compiler');command(out,['qemu-system-x86_64','--version'],'qemu')
  flags=shlex.split(subprocess.check_output(['llvm-config-18','--cxxflags','--ldflags','--system-libs','--libs','core','irreader','bitwriter','transformutils','analysis'],text=True))
  command(out,['clang++-18','-O2',*flags,'-std=c++17',source/'shape.cpp','-o',w/'shape'],'shape-build')
  command(out,['clang-18','-target','bpf','-fshort-wchar','-O2','-g','-emit-llvm','-c',source/'reader.bpf.c','-o',w/'reader.bc'],'reader-build')
  command(out,['llvm-link-18',w/'lowered.bc',w/'reader.bc','-o',w/'combined.bc'],'reader-link')
  record_slots=[]
  for q in (0,1,16):
   shape=command(out,[w/'shape',w/'combined.bc','bpf',q,w/f'{q}.bc'],f'shape-{q}');record_slots.append(f'{q} '+next(line.split(',')[1] for line in shape.decode().splitlines() if line.startswith('record_slots,')))
   command(out,['llc-18','-mtriple=bpf','-mcpu=v3','-stack-size-section','-filetype=obj',w/f'{q}.bc','-o',w/f'{q}.o'],f'codegen-{q}')
   for suffix in ('.bc','.o'):packed(out/(str(q)+suffix+'.gz'),(w/(str(q)+suffix)).read_bytes())
   packed(out/f'{q}.ll.gz',command(out,['llvm-dis-18',w/f'{q}.bc','-o','-'],f'ir-{q}'));command(out,['llvm-readobj-18','--stack-sizes',w/f'{q}.o'],f'stack-{q}');command(out,['llvm-objdump-18','-dr',w/f'{q}.o'],f'disassembly-{q}')
  command(out,[w/'shape',w/'source.bc','native',0,w/'native.bc'],'native-shape');command(out,['llc-18','-mtriple=x86_64-linux-gnu','-filetype=obj',w/'native.bc','-o',w/'native.o'],'native-codegen')
  command(out,['objdump','-dr',w/'native.o'],'native-disassembly')
  packed(out/'native.bc.gz',(w/'native.bc').read_bytes());packed(out/'native.o.gz',(w/'native.o').read_bytes())
  command(out,['clang++-18','-O2','-std=c++17','-Wall','-Wextra','-Werror','-static','-I',ROOT/'kernel/tools/lib','-I',ROOT/'kernel/tools/include',source/'control.cpp',w/'native.o',CANONICAL/'libbpf-current-cc0b.a','-lelf','-lz','-lzstd','-o',w/'control'],'control-build')
  packed(out/'control.gz',(w/'control').read_bytes())
  path=ROOT/'experiments/proto/archive/native-abi/percpu-gs-origin/run.py';packed(out/'transport.py.gz',path.read_bytes());spec=importlib.util.spec_from_file_location('transport',path);transport=importlib.util.module_from_spec(spec);spec.loader.exec_module(transport)
  image=ROOT/'.build/kvm-test-kernel-x86_64/arch/x86/boot/bzImage'
  if a.reuse:
   assert (w/'native.o').read_bytes()==gzip.decompress((reuse/'native.o.gz').read_bytes()),'Native executable changed'
   (out/'native').mkdir()
   for name in ('control.rc','cases.csv','oracle.bin'):shutil.copyfile(reuse/'native'/(name+'.gz'),out/'native'/(name+'.gz'))
   print('Reusing completed separate native KVM observations',flush=True)
  else:transport.guest(out,w,image,{'control':w/'control'},'/control native > /output/cases.csv 2> /output/control.log\necho $? > /output/control.rc','native')
  assert gzip.decompress((out/'native/control.rc.gz').read_bytes()).strip()==b'0';print('Separate native KVM complete',flush=True)
  (w/'oracle.bin').write_bytes(gzip.decompress((out/'native/oracle.bin.gz').read_bytes()))
  (w/'slots.txt').write_text('\n'.join(record_slots)+'\n');packed(out/'slots.txt.gz',(w/'slots.txt').read_bytes())
  files={'control':w/'control','oracle.bin':w/'oracle.bin','slots.txt':w/'slots.txt'};files.update({f'{q}.o':w/f'{q}.o' for q in (0,1,16)})
  transport.guest(out,w,image,files,'/control compiled > /output/cases.csv 2> /output/control.log\necho $? > /output/control.rc','compiled')
  assert gzip.decompress((out/'compiled/control.rc.gz').read_bytes()).strip()==b'0';print('Stock-JIT KVM complete',flush=True)
 except Exception:packed(out/'failure.log.gz',traceback.format_exc().encode());raise
if __name__=='__main__':main()
