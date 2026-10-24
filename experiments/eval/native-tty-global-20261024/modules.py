#!/usr/bin/env python3
"""Build livepatch controls without colliding with the builtin native exports."""
import argparse,gzip,json,subprocess,time
from pathlib import Path
ROOT=Path(__file__).resolve().parents[3]
p=argparse.ArgumentParser(description=__doc__);p.add_argument('--work',type=Path,required=True);p.add_argument('--out',type=Path,required=True);p.add_argument('--image-build',type=Path,required=True);a=p.parse_args();w=a.work.resolve();r=a.out.resolve();w.mkdir(parents=True,exist_ok=True);r.mkdir(parents=True,exist_ok=True);source=a.image_build.resolve()/'source';image=a.image_build.resolve()/'image'
fixed=(source/'drivers/tty/tty_baudrate.c').read_bytes();clear=b'\ttermios->c_cflag &= ~(CBAUD << IBSHIFT);\n';assert fixed.count(clear)==1
header=(ROOT/'experiments/eval/livepatch-tty-20261024/module.h').read_bytes().replace(b'wk_before_',b'wk_klp_before_').replace(b'wk_fixed_',b'wk_klp_fixed_');(w/'module.h').write_bytes(header)
for label,body in [('before',fixed.replace(clear,b'',1)),('fixed',fixed)]:
 (w/(label+'-source.c')).write_bytes(body);(w/('wk_tty_'+label+'.c')).write_text(('#define WK_BEFORE\n'if label=='before'else'')+'#include "module.h"\n')
(w/'Makefile').write_text('obj-m += wk_tty_before.o wk_tty_fixed.o\nccflags-y += -I'+str(source/'drivers/tty')+'\n')
args=['make','-C',str(image),'LLVM=-18','LLVM_IAS=1','M='+str(w),'-j2','modules'];start=time.monotonic_ns();q=subprocess.run(args,capture_output=True);(r/'build.json.gz').write_bytes(gzip.compress(json.dumps(dict(argv=args,returncode=q.returncode,elapsed_ns=time.monotonic_ns()-start)).encode()));(r/'build.log.gz').write_bytes(gzip.compress(q.stdout+q.stderr))
for n in ['module.h','fixed-source.c','before-source.c','Makefile','wk_tty_before.c','wk_tty_fixed.c']:(r/(n+'.gz')).write_bytes(gzip.compress((w/n).read_bytes()))
q.check_returncode()
for label in ['before','fixed']:(r/('wk_tty_'+label+'.ko.gz')).write_bytes(gzip.compress((w/('wk_tty_'+label+'.ko')).read_bytes()))
