#!/usr/bin/env python3
"""Load-only typed instruction-family controls in one focused KVM guest."""
import argparse
import base64
import gzip
import json
from pathlib import Path
import shutil
import subprocess
import time
import sys
sys.path.insert(0, str(Path(__file__).resolve().parents[2] / 'tools'))
from kvm_guest import GuestProcess

p=argparse.ArgumentParser(description=__doc__)
p.add_argument('--image',type=Path,required=True)
p.add_argument('--source',type=Path,help='instruction-family control source; defaults to AC windows')
p.add_argument('--libbpf',type=Path,required=True)
p.add_argument('--build',type=Path,required=True)
p.add_argument('--out',type=Path,required=True)
a=p.parse_args();a.build.mkdir(parents=True,exist_ok=True);a.out.mkdir(parents=True,exist_ok=True)
commands=[]
def run(label,argv,**kwargs):
    commands.append(dict(label=label,argv=list(map(str,argv))))
    (a.out/'commands.json').write_text(json.dumps(commands,indent=2)+'\n')
    with (a.out/(label+'.log')).open('wb') as log:
        subprocess.run(argv,stdout=log,stderr=subprocess.STDOUT,check=True,**kwargs)
source=(a.source or Path(__file__).with_name('user_window_controls.c')).resolve()
run('build',['clang-18','-O2','-static','-Ikernel/tools/lib','-Ikernel/tools/include','-Ikernel/tools/include/uapi',str(source),str(a.libbpf),'-lelf','-lz','-lzstd','-o',str(a.build/'run')])
fs=a.build/'rootfs'
for d in ('bin','dev','proc','sys'): (fs/d).mkdir(parents=True,exist_ok=True)
shutil.copy2('/bin/busybox',fs/'bin/busybox');shutil.copy2(a.build/'run',fs/'run')
(fs/'init').write_text('''#!/bin/busybox sh
/bin/busybox mount -t devtmpfs devtmpfs /dev
/bin/busybox mount -t proc proc /proc
/bin/busybox mount -t sysfs sysfs /sys
/bin/busybox uname -a
/run > /controls.log 2>&1
rc=$?
echo CONTROLS_BEGIN
/bin/busybox gzip -c /controls.log | /bin/busybox base64
echo CONTROLS_END
echo VERIFIER_BEGIN
/bin/busybox gzip -c /verifier.log | /bin/busybox base64
echo VERIFIER_END
echo CONTROLS_RC=$rc
/bin/busybox sync
/bin/busybox sleep 1
/bin/busybox poweroff -f
''');(fs/'init').chmod(0o755)
listing=subprocess.check_output(['find','.','-print0'],cwd=fs)
archive=subprocess.run(['cpio','--null','-o','-H','newc','--quiet'],input=listing,cwd=fs,capture_output=True,check=True).stdout
ramfs=a.build/'initrd.gz';ramfs.write_bytes(gzip.compress(archive,compresslevel=1))
argv=list(map(str,['qemu-system-x86_64','-enable-kvm','-cpu','host','-smp','4','-m','1024','-kernel',a.image,'-initrd',ramfs,'-append','console=ttyS0 loglevel=3 panic=-1 kunit.enable=0 init=/init','-nographic','-no-reboot']))
commands.append(dict(label='load-controls-kvm',argv=argv));(a.out/'commands.json').write_text(json.dumps(commands,indent=2)+'\n')
path=a.out/'kvm.log'
with path.open('w') as log:
    guest=GuestProcess(argv, timeout=120,stdout=log,stderr=subprocess.STDOUT)
    try:
        deadline=time.monotonic()+120
        while guest.poll() is None and time.monotonic()<deadline:
            if 'CONTROLS_RC=' in path.read_text():guest.shutdown(); break
            time.sleep(.2)
    finally:
        guest.terminate()
        try:guest.wait(timeout=10)
        except subprocess.TimeoutExpired:guest.kill();guest.wait()
text=path.read_text()
for kind in ('CONTROLS','VERIFIER'):
    data=gzip.decompress(base64.b64decode(text.split(kind+'_BEGIN',1)[1].split(kind+'_END',1)[0]))
    with gzip.open(a.out/(kind.lower()+'.log.gz'),'wb') as f:f.write(data)
assert 'CONTROLS_RC=0' in text,text[-2000:]
print(gzip.open(a.out/'controls.log.gz','rt').read())
