#!/usr/bin/env python3
"""Reuse the retained diagnostic build; source inputs and new image stay raw."""
import argparse
import gzip
import json
import subprocess
from pathlib import Path
HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[2]

def main():
 p=argparse.ArgumentParser();p.add_argument('--kernel-work',type=Path,required=True);p.add_argument('--out',type=Path,required=True);a=p.parse_args()
 w=a.kernel_work.resolve();r=a.out.resolve();r.mkdir(parents=True,exist_ok=True);source=w/'source';build=w/'build'
 records=[]
 def run(label,command):
  command=list(map(str,command));q=subprocess.run(command,capture_output=True)
  records.append(dict(label=label,argv=command,rc=q.returncode));(r/(label+'.log.gz')).write_bytes(gzip.compress(json.dumps(records[-1]).encode()+b'\n'+q.stdout+q.stderr));print(label,q.returncode,flush=True);q.check_returncode();return q.stdout
 copies=[(ROOT/'kernel/kernel/ebpfos/file_views.c','kernel/ebpfos/file_views.c'),(HERE/'control.c','kernel/ebpfos/seek_test.c'),(HERE/'control.h','kernel/ebpfos/seek_control.h')]
 names=['return-seven','return-nine','different-value','different-field','linux-refcount-added','linux-lock-added','linux-rcu-added','noop-good','noop-bad']
 copies += [(HERE/(name+'.c'),'kernel/ebpfos/checked_'+name.replace('-','_')+'.c') for name in names]
 for original,destination in copies:
  content=original.read_bytes();target=source/destination
  if not target.exists() or target.read_bytes()!=content:target.write_bytes(content)
  (r/(destination.replace('/','-')+'.gz')).write_bytes(gzip.compress(content))
 additions=['seek_test.o',*['checked_'+name.replace('-','_')+'.o' for name in names]]
 make=source/'kernel/ebpfos/Makefile';text=make.read_text()
 for obj in additions:
  line='obj-y += '+obj+'\n'
  if line not in text:text+='\n'+line
 make.write_text(text)
 (r/'kernel-ebpfos-Makefile.gz').write_bytes(gzip.compress(text.encode()))
 run('native-build',['make','-s','-C',source,'O='+str(build),'-j4','bzImage'])
 for name,path in [('kernel-image',build/'arch/x86/boot/bzImage'),('kernel.config',build/'.config')]:
  (r/(name+'.gz')).write_bytes(gzip.compress(path.read_bytes()))
 (r/'symbols.gz').write_bytes(gzip.compress(run('symbols',['nm','-S','--size-sort',build/'vmlinux'])))
 run('workload-build',['gcc','-O2','-static','-Wall','-Wextra','-Werror',HERE/'workload.c','-o',w/'checked-seek-workload'])
 for name in ['prepare.py','control.c','control.h','workload.c']:(r/(name+'.gz')).write_bytes(gzip.compress((HERE/name).read_bytes()))
 print('Prepared',build/'arch/x86/boot/bzImage',flush=True)
if __name__=='__main__':main()
