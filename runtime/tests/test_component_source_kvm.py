"""Real source-built component module installation, binding and retirement."""
import csv
import gzip
import io
import json
from pathlib import Path
import subprocess

import pytest
from tools.kvm_guest import case_option, guest


@pytest.mark.guest
def test_source_component_versions(request, tmp_path):
    supplied = case_option(request, '--inputs', type=Path)
    if not supplied:
        pytest.skip('add prepared source component inputs to --guest-config for this test')
    inputs = Path(supplied)
    image = request.config.getoption('--kernel-image')
    output = request.config.getoption('--guest-results')
    assert image and output
    output.mkdir(parents=True,exist_ok=True)
    files = {name:inputs/name for name in ['python-runtime.tar.gz','bundles.tar.gz','libcomponent.so',
             'libobserver.so','observer.o','component_socket_fixture.ko','first.o','catalog.json.gz','bpftool']}
    for mode in case_option(request, '--modes', default='oracle,objects').split(','):
        assert mode in ['oracle','objects']
        raw = output/mode
        raw.mkdir(exist_ok=True)
        memory = subprocess.check_output(['free','-g'],text=True)
        (raw/'memory.txt').write_text(memory)
        assert int(memory.splitlines()[1].split()[-1]) >= 6
        launch = '''/bin/busybox ln -s busybox /bin/sh
/bin/busybox tar -xzf /python-runtime.tar.gz -C /
/bin/busybox mkdir -p /inputs /sys/fs/bpf
/bin/busybox tar -xzf /bundles.tar.gz -C /inputs
/bin/busybox mount -t bpf bpf /sys/fs/bpf
/bin/busybox mkdir -p /sys/fs/cgroup
/bin/busybox mount -t cgroup2 cgroup2 /sys/fs/cgroup
for file in first.o catalog.json.gz; do /bin/busybox cp "/$file" "/inputs/$file"; done
/bin/busybox insmod /component_socket_fixture.ko > /output/insmod.stdout 2> /output/insmod.stderr
module_rc=$?
echo "$module_rc" > /output/insmod.rc
if [ "$module_rc" != 0 ]; then /bin/busybox dmesg > /output/dmesg; exit "$module_rc"; fi
export RT_COMPONENT_LIBRARY=/libcomponent.so
export PYTHONPATH=/repo
/usr/bin/python3.12 /repo/runtime/tests/component_source_guest.py '''+mode+''' > /output/controller.stdout 2> /output/controller.stderr
controller_rc=$?
echo "$controller_rc" > /output/controller.rc
/bin/busybox cat /proc/modules > /output/modules
echo 'attempt,rc' > /output/rmmod-attempts.csv
attempt=0
while :; do
 /bin/busybox rmmod -w component_socket_fixture >> /output/rmmod.stdout 2>> /output/rmmod.stderr
 module_rc=$?
 echo "$attempt,$module_rc" >> /output/rmmod-attempts.csv
 if [ "$module_rc" = 0 ] || [ "$attempt" -ge 100 ]; then break; fi
 attempt=$((attempt + 1))
 /bin/busybox sleep 0.1
done
echo "$module_rc" > /output/rmmod.rc
/bin/busybox dmesg > /output/dmesg
exit "$controller_rc"
'''
        (raw/'config.json').write_text(json.dumps(dict(image=str(image),mode=mode,
            files={k:str(v)for k,v in files.items()},launch=launch,memory_mib=2048),indent=2)+'\n')
        guest(tmp_path/mode,raw,image,files,launch,'run',memory_mib=2048,timeout_seconds=240,retire_staging=True)
        def read(name):
            return gzip.decompress((raw/'run'/(name+'.gz')).read_bytes()).decode()
        assert read('insmod.rc').strip() == '0', read('insmod.stderr')
        assert read('controller.rc').strip() == '0', read('controller.stderr')
        assert read('rmmod.rc').strip() == '0', read('rmmod.stderr')
        checks = list(csv.DictReader(io.StringIO(read('checks.csv'))))
        assert checks and all(row['passed']=='1'for row in checks)
        (raw/'readback.json').write_text(json.dumps(dict(checks=len(checks),
            observations=len(list(csv.DictReader(io.StringIO(read('observations.csv'))))),
            call_hits=json.loads(read('call-hits.json')),complete=True),indent=2)+'\n')
