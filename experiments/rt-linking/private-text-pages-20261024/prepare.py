#!/usr/bin/env python3
"""Build a small native-only kernel with the isolated text-page experiment."""
import argparse
import gzip
import hashlib
import json
import os
import shutil
import subprocess
from pathlib import Path

ROOT=Path(__file__).resolve().parents[3]
HERE=Path(__file__).resolve().parent
BASE_KERNEL='860570bd71357535d86b3bd0e942d964f898baca'


def main():
 p=argparse.ArgumentParser(description=__doc__)
 p.add_argument('--work',type=Path,required=True);p.add_argument('--out',type=Path,required=True)
 p.add_argument('--resume',action='store_true');p.add_argument('--jobs',type=int,default=4)
 a=p.parse_args();w=a.work.resolve();r=a.out.resolve()
 w.mkdir(parents=True,exist_ok=True);r.mkdir(parents=True,exist_ok=True)
 records=[]
 def run(label,argv,**options):
  argv=list(map(str,argv));q=subprocess.run(argv,capture_output=True,**options)
  record=dict(argv=argv,rc=q.returncode)
  (r/(label+'.log.gz')).write_bytes(gzip.compress(json.dumps(record).encode()+b'\n'+q.stdout+q.stderr))
  print(label,q.returncode,flush=True);q.check_returncode();return q.stdout
 source=w/'source';build=w/'build';build.mkdir(exist_ok=True)
 # This experiment's hooks are a patch against this retained source revision,
 # including the last-PGD repair subsequently published in the submodule.
 pin=BASE_KERNEL
 if not a.resume:
  source.mkdir(exist_ok=False)
  with subprocess.Popen(['git','-C',ROOT/'kernel','archive',pin],stdout=subprocess.PIPE)as archive:
   subprocess.run(['tar','-x','-C',source],stdin=archive.stdout,check=True)
   archive.stdout.close();assert archive.wait()==0
  run('hooks',['patch','-p1','-i',HERE/'hooks.patch'],cwd=source)
 for name,destination in [('kernel.c','arch/x86/mm/text_page_test.c'),
                           ('kernel.h','arch/x86/include/asm/text_page_test.h'),
                           ('control.h','arch/x86/mm/text_page_control.h')]:
  shutil.copyfile(HERE/name,source/destination)
 for version,addition in [('base',7),('second',9)]:
  obj=w/(version+'.o');binary=w/(version+'.bin')
  run(version+'-compile',['gcc','-O2','-m64','-mcmodel=kernel','-mno-red-zone','-fno-pic','-fno-pie',
      '-fno-stack-protector','-fcf-protection=none','-fno-asynchronous-unwind-tables',
      '-DVERSION_ADD='+str(addition),'-c',HERE/'native.c','-o',obj])
  relocations=run(version+'-relocations',['objdump','-r',obj])
  if b'RELOCATION RECORDS'in relocations:raise RuntimeError('copied native function needs relocation')
  run(version+'-disassembly',['objdump','-dr',obj])
  run(version+'-bytes',['objcopy','-O','binary','--only-section=.text',obj,binary])
  (r/(version+'.bin.gz')).write_bytes(gzip.compress(binary.read_bytes()))
 assembler=f'''.section .text.text_page_test,"ax",@progbits
.balign 2097152,0xcc
.global native_text_probe
.type native_text_probe,@function
native_text_probe:
.incbin "{w/'base.bin'}"
.size native_text_probe,.-native_text_probe
.balign 4096,0xcc
.global native_text_aux
native_text_aux:
.fill 4096,1,0x90
.section .rodata.text_page_test,"a",@progbits
.global native_text_second,native_text_second_end
native_text_second:
.incbin "{w/'second.bin'}"
native_text_second_end:
.section .note.GNU-stack,"",@progbits
'''
 (source/'arch/x86/mm/text_page_native.S').write_text(assembler)
 run('compiler-identity',['gcc','--version'])
 env=dict(os.environ,KCONFIG_ALLCONFIG=str(HERE/'min.config'))
 run('configure',['make','-s','-C',source,'O='+str(build),'allnoconfig'],env=env)
 run('build',['make','-s','-C',source,'O='+str(build),'-j'+str(a.jobs),'bzImage'])
 config=(build/'.config').read_text()
 for flag in ['CONFIG_X86_TEXT_PAGE_TEST=y','CONFIG_SMP=y','CONFIG_64BIT=y']:
  if flag not in config.splitlines():raise RuntimeError('required test configuration missing: '+flag)
 image=build/'arch/x86/boot/bzImage'
 (r/'kernel.config.gz').write_bytes(gzip.compress(config.encode()))
 (r/'kernel-image.gz').write_bytes(gzip.compress(image.read_bytes()))
 (r/'kernel-symbols.gz').write_bytes(gzip.compress(run('symbols',['nm','-n',build/'vmlinux'])))
 for function in ['control','trampoline','native_text_probe']:
  (r/('disassembly-'+function+'.gz')).write_bytes(gzip.compress(run('kernel-calls-'+function,
      ['objdump','-d','--disassemble='+function,build/'vmlinux'])))
 identity=dict(kernel=pin,scope='native-only test kernel; no verification or general linking API',
   image_sha256=hashlib.sha256(image.read_bytes()).hexdigest(),
   compiler=subprocess.check_output(['gcc','-dumpfullversion'],text=True).strip())
 (r/'identity.json.gz').write_bytes(gzip.compress(json.dumps(identity).encode()))
 for file in ['kernel.c','kernel.h','native.c','control.h','min.config','hooks.patch','prepare.py']:
  (r/(file+'.gz')).write_bytes(gzip.compress((HERE/file).read_bytes()))
 print(image,flush=True)


if __name__=='__main__':main()
