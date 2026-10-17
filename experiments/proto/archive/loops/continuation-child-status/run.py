#!/usr/bin/env python3
"""Exercise child-status propagation through the real option matcher."""
import re,argparse,gzip,importlib.util,json,shlex,subprocess,traceback,shutil
from pathlib import Path
HERE=Path(__file__).resolve().parent;ROOT=next(p for p in HERE.parents if (p / 'AGENTS.md').is_file())
CANONICAL=Path('/workspaces/canonical/20261006-2d3e88d9f')
def packed(p,data):p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(gzip.compress(data))
def command(out,args,name):
 args=list(map(str,args));p=subprocess.run(args,capture_output=True);packed(out/(name+'.log.gz'),json.dumps(dict(argv=args,rc=p.returncode)).encode()+b'\n'+p.stdout+p.stderr)
 if p.returncode:raise RuntimeError(name+': '+p.stderr.decode(errors='replace')[-2500:])
 return p.stdout
def main():
 p=argparse.ArgumentParser();p.add_argument('--out',type=Path,required=True);a=p.parse_args();out=a.out.resolve();out.mkdir(exist_ok=True);w=out/'work';w.mkdir(exist_ok=True)
 frozen=w/'sources';source=frozen / HERE.relative_to(ROOT);source.mkdir(parents=True)
 for name in ('run.py','shape.cpp','control.cpp','reader.bpf.c','fixture.h','cases.h','call_steps.h'):shutil.copyfile(HERE/name,source/name);packed(out/(name+'.gz'),(source/name).read_bytes())
 generic=frozen / 'experiments/proto/archive/loops/integer-parser-verified-steps';generic.mkdir(parents=True);shutil.copyfile(HERE / '../integer-parser-verified-steps/shape.cpp',generic/'shape.cpp');packed(out/'generic-cut.cpp.gz',(generic/'shape.cpp').read_bytes())
 try:
  command(out,['llvm-extract-18','--recursive','--func=parse_option_str',CANONICAL/'linked-ir.bc','-o',w/'source.bc'],'source-extraction')
  packed(out/'source.bc.gz',(w/'source.bc').read_bytes());packed(out/'source.ll.gz',command(out,['llvm-dis-18',w/'source.bc','-o','-'],'source-ir'))
  packed(out/'input.json.gz',json.dumps(dict(source=str(CANONICAL/'linked-ir.bc'),function='parse_option_str',input_scope='durable canonical original; prepared WK module already pruned',wk_rank=19,recorded_compiled_callers=12263,wk_ranking='wk-20261011T175901Z')).encode())
  command(out,['clang++-18','--version'],'compiler');command(out,['qemu-system-x86_64','--version'],'qemu')
  flags=shlex.split(subprocess.check_output(['llvm-config-18','--cxxflags','--ldflags','--system-libs','--libs','core','irreader','bitwriter','transformutils','analysis'],text=True))
  command(out,['clang++-18','-O2',*flags,'-std=c++17',source/'shape.cpp','-o',w/'shape'],'shape-build')
  command(out,['clang-18','-target','bpf','-fshort-wchar','-O2','-g','-emit-llvm','-c',source/'reader.bpf.c','-o',w/'reader.bc'],'reader-build')
  command(out,['llvm-link-18',w/'source.bc',w/'reader.bc','-o',w/'combined.bc'],'reader-link')
  layouts=[]
  for q in (101,116,201,216):
   text=command(out,[w/'shape',w/'combined.bc','bpf',q,w/f'{q}.bc'],f'shape-{q}').decode()
   own,total,_=map(int,re.search(r'parent_layout,(\d+),(\d+),(\d+)',text).groups());done=int(re.search(r'parent_done_phase,(\d+)',text)[1]);row=[q,own,total,done]
   for child in ('strlen','strncmp'):
    row+=list(map(int,re.search(r'call_frame,'+child+r',(\d+),(\d+)',text).groups()));row.append(int(re.search(r'call_parent_phase,'+child+r',(\d+)',text)[1]))
   layouts.append(' '.join(map(str,row)))
   command(out,['llc-18','-mtriple=bpf','-mcpu=v3','-stack-size-section','-filetype=obj',w/f'{q}.bc','-o',w/f'{q}.o'],f'codegen-{q}')
   for suffix in ('.bc','.o'):packed(out/(str(q)+suffix+'.gz'),(w/(str(q)+suffix)).read_bytes())
   packed(out/f'{q}.ll.gz',command(out,['llvm-dis-18',w/f'{q}.bc','-o','-'],f'ir-{q}'));command(out,['llvm-readobj-18','--stack-sizes',w/f'{q}.o'],f'stack-{q}')
  (w/'layouts.txt').write_text('\n'.join(layouts)+'\n');packed(out/'layouts.txt.gz',(w/'layouts.txt').read_bytes())
  command(out,[w/'shape',w/'source.bc','native',0,w/'native.bc'],'native-shape');command(out,['llc-18','-mtriple=x86_64-linux-gnu','-filetype=obj',w/'native.bc','-o',w/'native.o'],'native-codegen')
  command(out,['objdump','-dr',w/'native.o'],'native-disassembly')
  packed(out/'native.bc.gz',(w/'native.bc').read_bytes());packed(out/'native.o.gz',(w/'native.o').read_bytes())
  command(out,['clang++-18','-O2','-std=c++17','-Wall','-Wextra','-Werror','-static','-I',ROOT/'kernel/tools/lib','-I',ROOT/'kernel/tools/include',source/'control.cpp',w/'native.o',CANONICAL/'libbpf-current-cc0b.a','-lelf','-lz','-lzstd','-o',w/'control'],'control-build')
  packed(out/'control.gz',(w/'control').read_bytes())
  path=ROOT/'experiments/proto/archive/native-abi/percpu-gs-origin/run.py';packed(out/'transport.py.gz',path.read_bytes());spec=importlib.util.spec_from_file_location('transport',path);transport=importlib.util.module_from_spec(spec);spec.loader.exec_module(transport)
  image=ROOT/'.build/kvm-test-kernel-x86_64/arch/x86/boot/bzImage'
  transport.guest(out,w,image,{'control':w/'control'},'/control native > /output/cases.csv 2> /output/control.log\necho $? > /output/control.rc','native')
  assert gzip.decompress((out/'native/control.rc.gz').read_bytes()).strip()==b'0';print('Separate native KVM complete',flush=True)
  (w/'oracle-calls.bin').write_bytes(gzip.decompress((out/'native/oracle-calls.bin.gz').read_bytes()))
  (w/'oracle.bin').write_bytes(gzip.decompress((out/'native/oracle.bin.gz').read_bytes()))
  files={'layouts.txt':w/'layouts.txt','control':w/'control','oracle.bin':w/'oracle.bin','oracle-calls.bin':w/'oracle-calls.bin'};files.update({f'{q}.o':w/f'{q}.o' for q in (101,116,201,216)})
  transport.guest(out,w,image,files,'/control compiled > /output/cases.csv 2> /output/control.log\necho $? > /output/control.rc','compiled')
  assert gzip.decompress((out/'compiled/control.rc.gz').read_bytes()).strip()==b'0';print('Stock-JIT KVM complete',flush=True)
 except Exception:packed(out/'failure.log.gz',traceback.format_exc().encode());raise
if __name__=='__main__':main()
