"""Real Linux file table plus direct and delegated creation callbacks."""
import csv
import gzip
import io
import json
import os
from pathlib import Path
import subprocess
import pytest
from tools.kvm_guest import guest


@pytest.mark.guest
def test_component_open(request,tmp_path):
    supplied=os.environ.get('RT_COMPONENT_OPEN_INPUTS')
    if not supplied:pytest.skip('set RT_COMPONENT_OPEN_INPUTS to prepared open inputs')
    inputs=Path(supplied);image=request.config.getoption('--kernel-image');raw=request.config.getoption('--guest-results')
    assert image and raw
    raw.mkdir(parents=True,exist_ok=True)
    mode=os.environ.get('RT_COMPONENT_OPEN_MODE','candidate');assert mode in ['baseline','candidate']
    memory=subprocess.check_output(['free','-g'],text=True);(raw/'memory.txt').write_text(memory);assert int(memory.splitlines()[1].split()[-1])>=6
    files={n:inputs/n for n in ['python-runtime.tar.gz','fixture.ko','catalog.json','linux.o','linux-second.o','linux-success.o','leaf.o','proxy.o','libcomponent.so','libobserver.so','observer.o']}
    launch='''/bin/busybox ln -s busybox /bin/sh
/bin/busybox tar -xzf /python-runtime.tar.gz -C /
/bin/busybox mkdir -p /inputs /mnt/open /sys/fs/bpf /sys/fs/cgroup
for file in catalog.json linux.o linux-second.o linux-success.o leaf.o proxy.o; do /bin/busybox cp "/$file" "/inputs/$file"; done
/bin/busybox mount -t bpf bpf /sys/fs/bpf
/bin/busybox mount -t cgroup2 cgroup2 /sys/fs/cgroup
/bin/busybox insmod /fixture.ko > /output/insmod.stdout 2> /output/insmod.stderr
echo "$?" > /output/insmod.rc
/bin/busybox mount -t rt-component-open none /mnt/open > /output/mount.stdout 2> /output/mount.stderr
echo "$?" > /output/mount.rc
export PYTHONPATH=/repo RT_COMPONENT_LIBRARY=/libcomponent.so
/usr/bin/python3.12 /repo/runtime/tests/component_open_guest.py '''+mode+''' > /output/controller.stdout 2> /output/controller.stderr
rc=$?
echo "$rc" > /output/controller.rc
/bin/busybox umount /mnt/open > /output/umount.stdout 2> /output/umount.stderr
echo "$?" > /output/umount.rc
echo 'attempt,rc' > /output/rmmod-attempts.csv
attempt=0
while :; do
 /bin/busybox rmmod component_open_fixture >> /output/rmmod.stdout 2>> /output/rmmod.stderr
 module_rc=$?
 echo "$attempt,$module_rc" >> /output/rmmod-attempts.csv
 if [ "$module_rc" = 0 ] || [ "$attempt" -ge 100 ]; then break; fi
 attempt=$((attempt+1))
 /bin/busybox sleep 0.1
done
echo "$module_rc" > /output/rmmod.rc
/bin/busybox dmesg > /output/dmesg
exit "$rc"
'''
    (raw/'config.json').write_text(json.dumps(dict(image=str(image),mode=mode,files={k:str(v)for k,v in files.items()},launch=launch),indent=2)+'\n')
    guest(tmp_path,raw,image,files,launch,'run',memory_mib=2048,timeout_seconds=240,retire_staging=True)
    def read(name):return gzip.decompress((raw/'run'/(name+'.gz')).read_bytes()).decode()
    for name in ['insmod','mount','controller','umount','rmmod']:assert read(name+'.rc').strip()=='0',read(name+'.stderr')
    checks=list(csv.DictReader(io.StringIO(read('checks.csv'))));assert checks and all(r['passed']=='1'for r in checks)
    (raw/'readback.json').write_text(json.dumps(dict(checks=len(checks),observations=len(list(csv.DictReader(io.StringIO(read('observations.csv'))))),jit=json.loads(read('jit-hits.json')),complete=True),indent=2)+'\n')
