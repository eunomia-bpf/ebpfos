#!/usr/bin/env python3
"""Wrap original before/fixed TTY C in the upstream livepatch module interface."""
import argparse
import gzip
import json
from pathlib import Path
import subprocess
import time

ROOT=Path(__file__).resolve().parents[3]
p=argparse.ArgumentParser(description=__doc__);p.add_argument('--work',type=Path,required=True);p.add_argument('--image',type=Path,required=True);p.add_argument('--out',type=Path,required=True);a=p.parse_args();w=a.work.resolve();r=a.out.resolve();w.mkdir(parents=True,exist_ok=True);r.mkdir(parents=True,exist_ok=True)
fixed=(a.image.resolve().parent/'source/drivers/tty/tty_baudrate.c').read_bytes();clear=b'\ttermios->c_cflag &= ~(CBAUD << IBSHIFT);\n';assert fixed.count(clear)==1
(w/'fixed-source.c').write_bytes(fixed);(w/'before-source.c').write_bytes(fixed.replace(clear,b'',1));(w/'module.h').write_bytes(Path(__file__).with_name('module.h').read_bytes())
for label in ['before','fixed']:(w/('wk_tty_'+label+'.c')).write_text(('#define WK_BEFORE\n'if label=='before'else'')+'#include "module.h"\n')
(w/'Makefile').write_text('obj-m += wk_tty_before.o wk_tty_fixed.o\nccflags-y += -I'+str(a.image.resolve().parent/'source/drivers/tty')+'\n')
argv=['make','-C',str(a.image.resolve()),'LLVM=-18','LLVM_IAS=1','M='+str(w),'-j2','modules'];started=time.monotonic_ns();q=subprocess.run(argv,capture_output=True);(r/'module-build.log.gz').write_bytes(gzip.compress(q.stdout+q.stderr));(r/'module-build.json.gz').write_bytes(gzip.compress(json.dumps(dict(argv=argv,returncode=q.returncode,elapsed_ns=time.monotonic_ns()-started)).encode()))
for name in ['module.h','fixed-source.c','before-source.c','wk_tty_before.c','wk_tty_fixed.c','Makefile']:(r/(name+'.gz')).write_bytes(gzip.compress((w/name).read_bytes()))
print(q.returncode,q.stderr.decode()[-1800:],flush=True);q.check_returncode()
for label in ['before','fixed']:(r/('wk_tty_'+label+'.ko.gz')).write_bytes(gzip.compress((w/('wk_tty_'+label+'.ko')).read_bytes()))
