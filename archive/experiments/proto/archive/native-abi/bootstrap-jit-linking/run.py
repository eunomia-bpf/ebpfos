#!/usr/bin/env python3
"""Can exact stock JIT text from a mitigation-enabled image stand alone?"""
import argparse,gzip,importlib.util,json,re,subprocess,tempfile
from pathlib import Path
ROOT=next(p for p in Path(__file__).resolve().parents if (p / 'tools/jobs/__init__.py').is_file());HERE=Path(__file__).resolve().parent
spec=importlib.util.spec_from_file_location('machine_runner',HERE / '../koperation-instructions/run.py');helper=importlib.util.module_from_spec(spec);spec.loader.exec_module(helper)
def main():
 p=argparse.ArgumentParser();p.add_argument('--out',type=Path,required=True);p.add_argument('--image',type=Path,default=ROOT/'.build/kvm-test-kernel-x86_64/arch/x86/boot/bzImage');a=p.parse_args()
 out=a.out.resolve();out.mkdir(parents=True,exist_ok=False);commands=[];bootstrap=HERE / '../bootstrap-precompiled';instructions=HERE / '../koperation-instructions'
 with tempfile.TemporaryDirectory(prefix='build-',dir=out) as tmp:
  w=Path(tmp)
  def run(argv,check=True):
   commands.append(list(map(str,argv)));r=subprocess.run(commands[-1],capture_output=True,timeout=150)
   with gzip.open(out/'build.log.gz','ab') as f:f.write(r.stdout+r.stderr)
   (out/'commands.json').write_text(json.dumps(commands,indent=2)+'\n')
   if check:r.check_returncode()
   return r
  run(['clang-18','-O2','-g','-target','bpf','-mcpu=v3','-c',bootstrap/'component.c','-o',w/'component.o'])
  run(['clang++-18','-O2','-static','-I'+str(ROOT/'kernel/tools/lib'),'-I'+str(ROOT/'kernel/tools/include'),bootstrap/'export.cpp','/workspaces/canonical/20261006-2d3e88d9f/libbpf-current-cc0b.a','-lelf','-lz','-lzstd','-o',w/'export'])
  text=helper.linux_guest(out,a.image.resolve(),{'component.o':w/'component.o','export':w/'export'},'/export')
  m=re.search(r'PX3_BOOT_EXPORT insns=(\d+) jit_bytes=(\d+) bytes=([0-9a-f]+)',text)
  if not m:raise RuntimeError('missing JIT export')
  compiled=bytes.fromhex(m[3]);(w/'jit.bin').write_bytes(compiled)
  run(['clang++-18','-O2','-ffreestanding','-fno-exceptions','-fno-rtti','-fno-stack-protector','-fno-pic','-no-pie','-mno-red-zone','-mno-sse','-mno-mmx','-nostdlib','-Wl,-T,'+str(instructions/'guest.ld'),'-Wl,--build-id=none',bootstrap/'guest.cpp','-o',w/'guest.elf'])
  run(['llvm-objcopy-18','-O','binary',w/'guest.elf',w/'guest.bin'])
  run(['clang++-18','-O2','-Wall','-Wextra','-Werror',instructions/'kvm.cpp','-o',w/'kvm'])
  r=run([w/'kvm',w/'guest.bin',w/'jit.bin'],check=False);raw=r.stdout+r.stderr;(out/'early-boot.log.gz').write_bytes(gzip.compress(raw));print(raw.decode())
  # Examine the known short constant-return function's final jump. No byte
  # rewriting and no admission change: this is an export/linking diagnostic.
  displacement=None;destination=None
  if len(compiled)>=5 and compiled[-5]==0xe9:
   displacement=int.from_bytes(compiled[-4:],'little',signed=True);destination=0x50000+len(compiled)+displacement
  success=b'PX3_BOOT result=74565 ' in raw and b'PX3_DONE' in raw
  symbol=re.search(r'PX3_JIT_RETURN destination=([0-9a-f]+) symbol=(\S+)',text)
  result={'return_symbol':symbol[2] if symbol else None,'bpf_instructions':int(m[1]),'jit_bytes':len(compiled),'early_guest_returncode':r.returncode,'early_init_returned':success,'final_jump_displacement':displacement,'relocated_final_jump_destination':destination,'mapped_guest_bytes':2<<20,'raw_exit':r.stderr.decode().strip(),'scope':'exact JIT text with no relocation or external return-thunk linking'}
  (out/'summary.json').write_text(json.dumps(result,indent=2)+'\n');print(json.dumps(result))
  if not success and not (r.returncode==1 and b'unexpected KVM exit=8' in r.stderr and displacement is not None and not 0<=destination<(2<<20)):raise RuntimeError('unexplained early-guest failure')
if __name__=='__main__':main()
