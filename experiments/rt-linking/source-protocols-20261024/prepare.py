#!/usr/bin/env python3
"""Build a diagnostic image with matching global/private Linux protocols."""
import argparse
import gzip
import json
import subprocess
from pathlib import Path
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[2]

def main():
 p=argparse.ArgumentParser();p.add_argument('--kernel-work',type=Path,required=True);p.add_argument('--source-work',type=Path,required=True);p.add_argument('--out',type=Path,required=True);a=p.parse_args();w=a.kernel_work.resolve();s=a.source_work.resolve();r=a.out.resolve();r.mkdir(parents=True,exist_ok=True);source=w/'source';build=w/'build'
 def save(name,content):(r/(name+'.gz')).write_bytes(gzip.compress(content))
 def run(label,argv):
  argv=list(map(str,argv));q=subprocess.run(argv,capture_output=True);save(label+'.log',json.dumps(dict(argv=argv,rc=q.returncode)).encode()+b'\n'+q.stdout+q.stderr);print(label,q.returncode,flush=True);q.check_returncode();return q.stdout
 manifest=json.loads((s/'manifest.json').read_text());copies=[(ROOT/'kernel/kernel/ebpfos/file_views.c','kernel/ebpfos/file_views.c'),(HERE/'control.c','kernel/ebpfos/seek_test.c'),(HERE/'control.h','kernel/ebpfos/seek_control.h')]
 names=[name for name in manifest if name not in ['baseline','noop-baseline','unknown-call']]
 copies += [(s/(name+'.c'),'kernel/ebpfos/protocol_'+name.replace('-','_')+'.c') for name in names]
 for original,destination in copies:
  content=original.read_bytes();target=source/destination
  if not target.exists() or target.read_bytes()!=content:target.write_bytes(content)
  save(destination.replace('/','-'),content)
 # This changes only the diagnostic image: global null_lseek and both private
 # versions start with the same field write and Linux synchronization protocol.
 mem=source/'drivers/char/mem.c';text=mem.read_text();start=text.index('static loff_t null_lseek(');end=text.index('\n}',start)+2
 replacement=(s/'baseline.c').read_text().split('loff_t null_lseek(',1)[1];replacement='static loff_t null_lseek('+replacement.strip()
 text=text[:start]+replacement+text[end:]
 if '#include <linux/file.h>' not in text:text='#include <linux/file.h>\n'+text
 mem.write_text(text);save('drivers-char-mem.c',text.encode());save('global-null-lseek.c',(s/'baseline.c').read_bytes())
 make=source/'kernel/ebpfos/Makefile';lines=make.read_text().splitlines(True)
 replaced=['checked_return_seven.o','checked_return_nine.o','checked_noop_good.o','checked_noop_bad.o','memory_test.o']
 lines=[line for line in lines if not any(line.strip()=='obj-y += '+name for name in replaced)]
 for name in names:
  line='obj-y += protocol_'+name.replace('-','_')+'.o\n'
  if line not in lines:lines.append(line)
 make.write_text(''.join(lines));save('kernel-ebpfos-Makefile',make.read_bytes())
 run('native-build',['make','-s','-C',source,'O='+str(build),'-j4','bzImage'])
 for name,path in [('kernel-image',build/'arch/x86/boot/bzImage'),('kernel.config',build/'.config')]:save(name,path.read_bytes())
 save('symbols',run('symbols',['nm','-S','--size-sort',build/'vmlinux']))
 run('workload-build',['gcc','-O2','-static','-Wall','-Wextra','-Werror',HERE/'workload.c','-o',w/'protocol-workload'])
 for name in ['prepare.py','control.c','control.h','workload.c']:save(name,(HERE/name).read_bytes())
 print('Prepared',flush=True)
if __name__=='__main__':main()
