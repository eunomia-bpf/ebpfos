#!/usr/bin/env python3
import argparse,gzip,json,re,statistics,subprocess,tempfile
from pathlib import Path
ROOT=next(p for p in Path(__file__).resolve().parents if (p / 'tools/jobs/__init__.py').is_file());HERE=Path(__file__).resolve().parent

def main():
 p=argparse.ArgumentParser();p.add_argument('--out',type=Path,required=True);a=p.parse_args()
 out=a.out.resolve();out.mkdir(parents=True,exist_ok=False);commands=[];instructions=HERE / '../koperation-instructions'
 with tempfile.TemporaryDirectory(prefix='build-',dir=out) as tmp:
  w=Path(tmp)
  def run(argv):
   commands.append(list(map(str,argv)));r=subprocess.run(commands[-1],capture_output=True,timeout=150)
   with gzip.open(out/'build.log.gz','ab') as f:f.write(r.stdout+r.stderr)
   (out/'commands.json').write_text(json.dumps(commands,indent=2)+'\n');r.check_returncode();return r.stdout
  run(['clang++-18','-O2','-ffreestanding','-fno-exceptions','-fno-rtti','-fno-stack-protector','-fno-pic','-no-pie','-mno-red-zone','-mno-sse','-mno-mmx','-nostdlib','-Wl,-T,'+str(instructions/'guest.ld'),'-Wl,--build-id=none',HERE / 'guest.cpp','-o',w/'guest.elf'])
  run(['llvm-objcopy-18','-O','binary',w/'guest.elf',w/'guest.bin'])
  run(['clang++-18','-O2','-Wall','-Wextra','-Werror',instructions/'kvm.cpp','-o',w/'kvm'])
  run(['llvm-objdump-18','-d',w/'guest.elf'])
  raw=run([w/'kvm',w/'guest.bin']);(out/'instruction.log.gz').write_bytes(gzip.compress(raw));text=raw.decode();print(text)
  if 'PX3_GS_DONE swaps=64 mismatches=0 before=196608 after=196608 ' not in text or 'PX3_DONE' not in text:raise RuntimeError('GS state comparison failed')
  values=[int(ticks)/20000 for ticks in re.findall(r'PX3_GS_COST round=\d+ pairs=20000 tsc_ticks=(\d+)',text)]
  result={'swaps':64,'mismatches':0,'cpl':0,'pairs_per_batch':20000,'batches':len(values),'minimum_tsc_ticks_per_pair':min(values),'median_tsc_ticks_per_pair':statistics.median(values),'maximum_tsc_ticks_per_pair':max(values),'scope':'two mapped bases, no NMI or actual nested interrupt injection'}
  (out/'summary.json').write_text(json.dumps(result,indent=2)+'\n');print(json.dumps(result))
if __name__=='__main__':main()
