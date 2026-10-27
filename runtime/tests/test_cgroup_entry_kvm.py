"""Cgroup entry-link transitions in a real KVM guest."""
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
def test_cgroup_entry_transactions(request, tmp_path):
    image = request.config.getoption('--kernel-image')
    output = request.config.getoption('--guest-results')
    supplied = os.environ.get('EBPFOS_CGROUP_ENTRY_INPUTS')
    if not supplied:
        pytest.skip('set EBPFOS_CGROUP_ENTRY_INPUTS to the prepared cgroup entry inputs')
    inputs = Path(supplied)
    assert image and image.is_file() and output
    output.mkdir(parents=True, exist_ok=True)
    files = {name: inputs / source for name, source in {
        'controller': 'controller', 'bpftool': 'bpftool', 'versions.o': 'versions.o',
        'fixture.ko': 'module/cgroup_entry_fixture.ko'}.items()}
    memory = subprocess.check_output(['free', '-g'], text=True)
    (output / 'memory-kvm.txt').write_text(memory)
    assert int(memory.splitlines()[1].split()[-1]) >= 6
    launch = '/bin/busybox ln -s busybox /bin/sh\n/bin/busybox insmod /fixture.ko > /output/insmod.stdout 2> /output/insmod.stderr\nmodule_rc=$?\necho "$module_rc" > /output/insmod.rc\nif [ "$module_rc" != 0 ]; then exit "$module_rc"; fi\n/controller > /output/controller.stdout 2> /output/controller.stderr\ncontroller_rc=$?\necho "$controller_rc" > /output/controller.rc\nif [ "$controller_rc" != 0 ]; then exit "$controller_rc"; fi\necho "attempt,rc" > /output/rmmod-attempts.csv\ni=0\nwhile [ "$i" -lt 100 ]; do\n /bin/busybox rmmod cgroup_entry_fixture > /output/rmmod.stdout 2> /output/rmmod.stderr\n module_rc=$?\n echo "$i,$module_rc" >> /output/rmmod-attempts.csv\n if [ "$module_rc" = 0 ]; then exit 0; fi\n i=$((i+1))\n /bin/busybox sleep 0.1\ndone\nexit "$module_rc"\n'
    (output / 'config.json').write_text(json.dumps(dict(
        image=str(image), files={k: str(v) for k, v in files.items()},
        launch=launch.splitlines(), memory_mib=2048, cpus=4,
        scope='source-built native syscall fixtures; no Linux-source verification'),
        indent=2) + '\n')
    guest(tmp_path, output, image, files, launch, 'cgroup', memory_mib=2048,
          timeout_seconds=180, retire_staging=True)

    def read(name):
        return gzip.decompress((output / 'cgroup' / (name + '.gz')).read_bytes()).decode()

    assert read('insmod.rc').strip() == '0', read('insmod.stderr')
    assert read('controller.rc').strip() == '0', read('controller.stderr')
    assert read('launch.rc').strip() == '0', read('rmmod.stderr')
    rows = list(csv.DictReader(io.StringIO(read('cgroup-entry.csv'))))
    assert rows and all(row['passed'] == '1' for row in rows)
    for name in ('bad_final_create', 'bad_final_update', 'partial_update',
                 'stale_update', 'owner_conflict', 'fork_pgid_binding',
                 'exec_pgid_binding', 'child_override', 'old_frame_ready',
                 'old_pgid_return', 'next_sid_return', 'last_close_old_return',
                 'last_close_next_original', 'offline_detached', 'mixed_update', 'bpf_update'):
        assert any(row['check'] == name for row in rows), name
    links = json.loads(read('cgroup-links.json'))
    entries = [link for link in links if link['type'] == 'entry']
    assert len(entries) == 1
    assert entries[0]['cgroup_id'] > 0
    assert entries[0]['count'] == len(entries[0]['members']) == 2
    assert all(m['prog_id'] and m['target_btf_id'] for m in entries[0]['members'])
    unload = list(csv.DictReader(io.StringIO(read('rmmod-attempts.csv'))))
    assert unload[-1]['rc'] == '0'
    assert not read('rmmod.stderr').strip()
    (output / 'readback.json').write_text(json.dumps(dict(
        assertions=len(rows), cgroup_links=len(entries), targets=2,
        native_programs=5, bpf_programs=2, kvm_runs=1,
        module_unload_attempts=len(unload), complete=True), indent=2) + '\n')
