"""Real KVM entry-only object load, update, metadata reopen and retirement."""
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
def test_component_entry_programs(request,tmp_path):
    supplied=os.environ.get('RT_COMPONENT_ENTRIES_INPUTS')
    if not supplied:pytest.skip('set RT_COMPONENT_ENTRIES_INPUTS')
    inputs=Path(supplied);image=request.config.getoption('--kernel-image');raw=request.config.getoption('--guest-results')
    assert image and raw
    raw.mkdir(parents=True,exist_ok=True)
    memory=subprocess.check_output(['free','-g'],text=True);(raw/'memory.txt').write_text(memory)
    assert int(memory.splitlines()[1].split()[-1])>=6
    files={n:inputs/n for n in ['python-runtime.tar.gz','component_fixture.ko','catalog.json.gz',
        'global.o','changed.o','static.o','legacy.o','compat.o','native.o','libcomponent.so','libobserver.so','observer.o']}
    launch='''/bin/busybox ln -s busybox /bin/sh
/bin/busybox tar -xzf /python-runtime.tar.gz -C /
/bin/busybox mkdir -p /inputs /sys/fs/bpf
/bin/busybox mount -t bpf bpf /sys/fs/bpf
for name in catalog.json.gz global.o changed.o static.o legacy.o compat.o native.o; do /bin/busybox cp "/$name" "/inputs/$name"; done
/bin/busybox insmod /component_fixture.ko > /output/insmod.stdout 2> /output/insmod.stderr
echo "$?" > /output/insmod.rc
export PYTHONPATH=/repo RT_COMPONENT_LIBRARY=/libcomponent.so
/usr/bin/python3.12 /repo/runtime/tests/component_entries_guest.py > /output/controller.stdout 2> /output/controller.stderr
rc=$?
echo "$rc" > /output/controller.rc
echo 'attempt,rc' > /output/rmmod-attempts.csv
attempt=0
while :; do
 /bin/busybox rmmod component_fixture >> /output/rmmod.stdout 2>> /output/rmmod.stderr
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
    (raw/'config.json').write_text(json.dumps(dict(image=str(image),files={n:str(p)for n,p in files.items()},launch=launch),indent=2)+'\n')
    guest(tmp_path,raw,image,files,launch,'run',memory_mib=2048,timeout_seconds=240,retire_staging=True)
    def read(n):return gzip.decompress((raw/'run'/(n+'.gz')).read_bytes()).decode()
    for n in ['insmod','controller','rmmod']:assert read(n+'.rc').strip()=='0',read(n+'.stderr')
    rows=list(csv.DictReader(io.StringIO(read('checks.csv'))));assert rows and all(r['passed']=='1'for r in rows)
    (raw/'readback.json').write_text(json.dumps(dict(checks=len(rows),observations=len(list(csv.DictReader(io.StringIO(read('observations.csv'))))),verification=json.loads(read('verification.json')),jit=json.loads(read('jit-hits.json'))),indent=2)+'\n')
