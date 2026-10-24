#!/usr/bin/env python3
"""Prepare unchanged real priority syscalls for a matched link-cost control."""
import argparse
import gzip
import json
import os
from pathlib import Path
import subprocess
import sys
import time

ROOT=Path(__file__).resolve().parents[3]
p=argparse.ArgumentParser(description=__doc__);p.add_argument('--work',type=Path,required=True);p.add_argument('--out',type=Path,required=True);a=p.parse_args();w=a.work.resolve();r=a.out.resolve();r.mkdir(parents=True,exist_ok=True)
fd=os.open(r/'launch.claim',os.O_CREAT|os.O_EXCL|os.O_WRONLY,0o600);os.close(fd);start=time.monotonic_ns();rc=1
try:
 w.mkdir(parents=True,exist_ok=True);base=Path('/var/tmp/wk-livepatch-tty-20261024-01');image=base/'image';source=base/'source'
 rows=[dict(id=i,function=name,version='unchanged',module='kernel/sched',source=str(source/'kernel/sched/build_policy.c'),source_build=str(image),source_command='kernel/sched/.build_policy.o.cmd')for i,name in enumerate(['__x64_sys_sched_get_priority_min','__x64_sys_sched_get_priority_max'],1)]
 manifest=w/'manifest.json';manifest.write_text(json.dumps(rows));selected=w/'native.def';selected.write_text('/* Selected roots remain compiled original source. */\n')
 tools=Path('/var/tmp/rt-group-query-changing-credentials-20261022-01/repair')
 argv=[sys.executable,str(ROOT/'tools/rt.py'),'source','--manifest',str(manifest),'--native-build',str(image),'--source-tree',str(source),'--source-plugin','/var/tmp/wk-stable-tty-intake-20261024-02/frontend-tools/source-boundaries.so','--compiler-tools',str(tools/'compiler-tools'),'--runtime-tools','/var/tmp/wk-stable-tty-intake-20261024-04/runtime-tools','--btf',str(image/'vmlinux'),'--image',str(image/'arch/x86/boot/bzImage'),'--native-set',str(selected),'--native-registry',str(source/'include/linux/ebpfos_native_set.def'),'--work',str(w/'pipeline'),'--out',str(r/'pipeline'),'--through','prepare','--jobs','2','--component-closure']
 (r/'protocol.json.gz').write_bytes(gzip.compress(json.dumps(dict(kind='unchanged-source overhead control; not a stable-fix or agent-benefit trial',functions=[x['function']for x in rows],same_image_as='wk-livepatch-tty-20261024-03')).encode()))
 q=subprocess.run(argv,cwd=ROOT,capture_output=True);(r/'command.json.gz').write_bytes(gzip.compress(json.dumps(dict(argv=argv,returncode=q.returncode)).encode()));(r/'pipeline.log.gz').write_bytes(gzip.compress(q.stdout+q.stderr));rc=q.returncode
finally:
 (r/'runner-exit.json.gz').write_bytes(gzip.compress(json.dumps(dict(returncode=rc,elapsed_ns=time.monotonic_ns()-start)).encode()));(r/'prepare.py.gz').write_bytes(gzip.compress(Path(__file__).read_bytes()))
raise SystemExit(rc)
