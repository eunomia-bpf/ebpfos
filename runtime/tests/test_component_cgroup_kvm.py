"""Exercise scoped component rules and their lifetime in a cgroup v2 guest."""
import csv
import gzip
import io
import json
from pathlib import Path
import subprocess

import pytest
from tools.kvm_guest import case_option, guest


@pytest.mark.guest
def test_component_cgroup_commands(request, tmp_path, *, component_cgroup_modes='oracle,objects,safe,livepatch'):
    supplied = case_option(request, '--inputs', type=Path)
    if not supplied:
        pytest.skip('add prepared component objects to --guest-config for this test')
    inputs = Path(supplied)
    image, output = request.config.getoption('--kernel-image'), request.config.getoption('--guest-results')
    assert image and output
    output.mkdir(parents=True, exist_ok=True)
    files = {name: inputs/name for name in ['python-runtime.tar.gz', 'libcomponent.so',
        'libobserver.so', 'observer.o', 'first.o', 'second.o', 'catalog.json.gz']}
    # Prepared runtime archives can contain an older copy of the controller.
    files['component_cgroup_guest.py'] = Path(__file__).with_name('component_cgroup_guest.py')
    for mode in component_cgroup_modes.split(','):
        assert mode in ['oracle', 'objects', 'safe', 'livepatch']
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
export RT_COMPONENT_LIBRARY=/libcomponent.so
export PYTHONPATH=/repo
/usr/bin/python3.12 /component_cgroup_guest.py '''+mode+''' > /output/controller.stdout 2> /output/controller.stderr
controller_rc=$?
echo "$controller_rc" > /output/controller.rc
exit "$controller_rc"
'''
        (raw/'config.json').write_text(json.dumps(dict(image=str(image), mode=mode,
            files={k: str(v) for k, v in files.items()}, launch=launch, memory_mib=2048,
            cpus=4, scope='two scalar diagnostic syscall versions; no Linux-source admission'), indent=2)+'\n')
        guest(tmp_path/mode, raw, image, files, launch, 'run', memory_mib=2048,
              timeout_seconds=180, retire_staging=True)

        def read(name):
            return gzip.decompress((raw/'run'/(name+'.gz')).read_bytes()).decode()

        assert read('controller.rc').strip() == '0', read('controller.stderr')
        checks = list(csv.DictReader(io.StringIO(read('checks.csv'))))
        assert checks and all(r['passed'] == '1' for r in checks)
        observations = list(csv.DictReader(io.StringIO(read('observations.csv'))))
        (raw/'readback.json').write_text(json.dumps(dict(checks=len(checks), observations=len(observations),
            jit_hits=json.loads(read('jit-hits.json')), complete=True), indent=2)+'\n')
