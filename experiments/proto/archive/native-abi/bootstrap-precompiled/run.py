#!/usr/bin/env python3
import argparse,gzip,importlib.util,json,re,subprocess,tempfile
from pathlib import Path
ROOT=next(p for p in Path(__file__).resolve().parents if (p / 'tools/jobs/__init__.py').is_file());HERE=Path(__file__).resolve().parent
spec=importlib.util.spec_from_file_location('machine_runner',HERE / '../koperation-instructions/run.py');helper=importlib.util.module_from_spec(spec);spec.loader.exec_module(helper)
def main():
 p=argparse.ArgumentParser();p.add_argument('--out',type=Path,required=True);p.add_argument('--image',type=Path,default=ROOT/'.build/p-rdmsr-admission-20261009/arch/x86/boot/bzImage');a=p.parse_args()
 out=a.out.resolve();out.mkdir(parents=True,exist_ok=False);commands=[]
 with tempfile.TemporaryDirectory(prefix='build-',dir=out) as tmp:
  w=Path(tmp)
  def run(argv):
   commands.append(list(map(str,argv)));r=subprocess.run(commands[-1],capture_output=True,timeout=150)
   with gzip.open(out/'build.log.gz','ab') as f:f.write(r.stdout+r.stderr)
   (out/'commands.json').write_text(json.dumps(commands,indent=2)+'\n');r.check_returncode();return r.stdout
  run(['clang-18','-O2','-g','-target','bpf','-mcpu=v3','-c',HERE / 'component.c','-o',w/'component.o'])
  run(['clang++-18','-O2','-static','-I'+str(ROOT/'kernel/tools/lib'),'-I'+str(ROOT/'kernel/tools/include'),HERE / 'export.cpp','/workspaces/canonical/20261006-2d3e88d9f/libbpf-current-cc0b.a','-lelf','-lz','-lzstd','-o',w/'export'])
  text=helper.linux_guest(out,a.image.resolve(),{'component.o':w/'component.o','export':w/'export'},'/export',append='mitigations=off')
  m=re.search(r'PX3_BOOT_EXPORT insns=(\d+) jit_bytes=(\d+) bytes=([0-9a-f]+)',text)
  if not m:raise RuntimeError('missing exact JIT bytes')
  compiled=bytes.fromhex(m[3]);(w/'jit.bin').write_bytes(compiled)
  run(['clang++-18','-O2','-ffreestanding','-fno-exceptions','-fno-rtti','-fno-stack-protector','-fno-pic','-no-pie','-mno-red-zone','-mno-sse','-mno-mmx','-nostdlib','-Wl,-T,'+str(HERE / '../koperation-instructions/guest.ld'),'-Wl,--build-id=none',HERE / 'guest.cpp','-o',w/'guest.elf'])
  run(['llvm-objcopy-18','-O','binary',w/'guest.elf',w/'guest.bin'])
  run(['clang++-18','-O2','-Wall','-Wextra','-Werror',HERE / '../koperation-instructions/kvm.cpp','-o',w/'kvm'])
  native_init_bytes=(w/'guest.bin').stat().st_size
  run(['llvm-objdump-18','-d',w/'guest.elf'])
  raw=run([w/'kvm',w/'guest.bin',w/'jit.bin']);(out/'early-boot.log.gz').write_bytes(gzip.compress(raw));print(raw.decode())
  if b'PX3_BOOT result=74565 ' not in raw or b'PX3_DONE' not in raw:raise RuntimeError('early execution failed')
  result={'native_init_bytes':native_init_bytes,'bpf_instructions':int(m[1]),'jit_bytes':len(compiled),'result':74565,'verifier_and_jit_in_early_guest':False,'setup':'host-supplied long mode, page tables, executable code and stack','scope':'self-contained pre-admitted constant-return function; not the compiled Linux verifier/JIT'}
  (out/'summary.json').write_text(json.dumps(result,indent=2)+'\n')
if __name__=='__main__':main()
