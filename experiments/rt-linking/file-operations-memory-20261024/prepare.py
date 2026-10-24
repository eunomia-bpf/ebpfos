#!/usr/bin/env python3
"""Instrument allocation/free in the frozen kernel only, not product code."""
import argparse
import gzip
import json
import subprocess
from pathlib import Path
HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[2]

def main():
 p=argparse.ArgumentParser();p.add_argument('--kernel-work',type=Path,required=True);p.add_argument('--out',type=Path,required=True);p.add_argument('--baseline',action='store_true');a=p.parse_args();w=a.kernel_work.resolve();r=a.out.resolve();r.mkdir(parents=True,exist_ok=True);source=w/'source';build=w/'build'
 def run(label,argv):
  argv=list(map(str,argv));q=subprocess.run(argv,capture_output=True);(r/(label+'.log.gz')).write_bytes(gzip.compress(json.dumps(dict(argv=argv,rc=q.returncode)).encode()+b'\n'+q.stdout+q.stderr));print(label,q.returncode,flush=True);q.check_returncode();return q.stdout
 base=(subprocess.check_output(['git','-C',str(ROOT/'kernel'),'show','cd4d4a69158cb91af8a6798c4afcc2f912360457:kernel/ebpfos/file_views.c']) if a.baseline else (ROOT/'kernel/kernel/ebpfos/file_views.c').read_bytes()).decode()
 (r/'product-file_views.c.gz').write_bytes(gzip.compress(base.encode()))
 assert base.count('bound = kzalloc(sizeof(*bound), GFP_KERNEL);')==1
 observed=base.replace('bound = kzalloc(sizeof(*bound), GFP_KERNEL);','bound = kzalloc(sizeof(*bound), GFP_KERNEL);\n if (bound) ebpfos_test_table_alloc(bound);').replace('kfree(bound);','ebpfos_test_table_free(bound);kfree(bound);')
 observed='#include "memory_probe.h"\n'+observed+'\n'+(HERE/'probe.inc').read_text()
 for content,destination in [(observed,'kernel/ebpfos/file_views.c'),((HERE/'control.h').read_text(),'kernel/ebpfos/memory_probe.h'),((HERE/'control.c').read_text(),'kernel/ebpfos/memory_test.c')]:
  target=source/destination
  if not target.exists() or target.read_text()!=content:target.write_text(content)
  (r/(destination.replace('/','-')+'.gz')).write_bytes(gzip.compress(content.encode()))
 make=source/'kernel/ebpfos/Makefile';text=make.read_text();line='obj-y += memory_test.o\n'
 if line not in text:make.write_text(text+'\n'+line)
 run('native-build',['make','-s','-C',source,'O='+str(build),'-j4','bzImage'])
 for name,path in [('kernel-image',build/'arch/x86/boot/bzImage'),('kernel.config',build/'.config')]: (r/(name+'.gz')).write_bytes(gzip.compress(path.read_bytes()))
 (r/'symbols.gz').write_bytes(gzip.compress(run('symbols',['nm','-S','--size-sort',build/'vmlinux'])))
 (r/'sections.gz').write_bytes(gzip.compress(run('sections',['size','-A',build/'vmlinux'])))
 run('workload-build',['gcc','-O2','-static','-Wall','-Wextra','-Werror',HERE/'workload.c','-o',w/'memory-workload'])
 for name in ['prepare.py','control.c','control.h','workload.c','probe.inc']:(r/(name+'.gz')).write_bytes(gzip.compress((HERE/name).read_bytes()))
 print('Prepared',flush=True)
if __name__=='__main__':main()
