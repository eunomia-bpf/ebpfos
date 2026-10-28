"""Real component object/skeleton load and one-transaction global links."""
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
def test_component_table_commands(request, tmp_path):
    supplied = os.environ.get('RT_COMPONENT_TABLE_INPUTS')
    if not supplied:
        pytest.skip('set RT_COMPONENT_TABLE_INPUTS to the prepared component object inputs')
    inputs = Path(supplied)
    image = request.config.getoption('--kernel-image')
    output = request.config.getoption('--guest-results')
    assert image and output
    output.mkdir(parents=True, exist_ok=True)
    files = {name: inputs/name for name in ['python-runtime.tar.gz', 'libcomponent.so',
        'libobserver.so', 'observer.o', 'component_object_fixture.ko', 'first.o', 'second.o', 'catalog.json.gz']}
    for mode in os.environ.get('RT_COMPONENT_TABLE_MODES', 'oracle,objects').split(','):
        assert mode in ['oracle', 'objects']
        raw = output/mode
        raw.mkdir(exist_ok=True)
        memory = subprocess.check_output(['free', '-g'], text=True)
        (raw/'memory.txt').write_text(memory)
        assert int(memory.splitlines()[1].split()[-1]) >= 6
        launch = '''/bin/busybox ln -s busybox /bin/sh
/bin/busybox tar -xzf /python-runtime.tar.gz -C /
/bin/busybox mkdir -p /inputs /sys/fs/bpf /sys/fs/cgroup
/bin/busybox mount -t bpf bpf /sys/fs/bpf
/bin/busybox mount -t cgroup2 none /sys/fs/cgroup
for file in first.o second.o catalog.json.gz; do /bin/busybox cp "/$file" "/inputs/$file"; done
/bin/busybox insmod /component_object_fixture.ko > /output/insmod.stdout 2> /output/insmod.stderr
module_rc=$?
/bin/busybox dmesg > /output/dmesg
echo "$module_rc" > /output/insmod.rc
if [ "$module_rc" != 0 ]; then exit "$module_rc"; fi
export RT_COMPONENT_LIBRARY=/libcomponent.so
export PYTHONPATH=/repo
/usr/bin/python3.12 /repo/runtime/tests/component_object_guest.py '''+mode+''' > /output/controller.stdout 2> /output/controller.stderr
controller_rc=$?
echo "$controller_rc" > /output/controller.rc
/bin/busybox rm -rf /sys/fs/bpf/api_* /sys/fs/bpf/cli_*
echo 'attempt,rc' > /output/rmmod-attempts.csv
attempt=0
while :; do
 /bin/busybox rmmod -w component_object_fixture >> /output/rmmod.stdout 2>> /output/rmmod.stderr
 module_rc=$?
 echo "$attempt,$module_rc" >> /output/rmmod-attempts.csv
 if [ "$module_rc" = 0 ] || [ "$attempt" -ge 100 ]; then break; fi
 attempt=$((attempt + 1))
 /bin/busybox sleep 0.1
done
echo "$module_rc" > /output/rmmod.rc
exit "$controller_rc"
'''
        (raw/'config.json').write_text(json.dumps(dict(image=str(image), mode=mode,
            files={k: str(v) for k, v in files.items()}, launch=launch,
            memory_mib=2048, scope='two-method file operations fixture; no Linux-source admission'), indent=2)+'\n')
        guest(tmp_path/mode, raw, image, files, launch, 'run', memory_mib=2048,
              timeout_seconds=240, retire_staging=True)

        def read(name):
            return gzip.decompress((raw/'run'/(name+'.gz')).read_bytes()).decode()

        assert read('insmod.rc').strip() == '0', read('insmod.stderr')
        assert read('controller.rc').strip() == '0', read('controller.stderr')
        assert read('rmmod.rc').strip() == '0', read('rmmod.stderr')
        checks = list(csv.DictReader(io.StringIO(read('checks.csv'))))
        assert checks and all(row['passed'] == '1' for row in checks)
        observations = list(csv.DictReader(io.StringIO(read('observations.csv'))))
        (raw/'readback.json').write_text(json.dumps(dict(checks=len(checks), observations=len(observations),
            jit_hits=json.loads(read('jit-hits.json')), complete=True), indent=2)+'\n')
