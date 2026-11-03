"""Real BPF entry-link transactions; consumes source-built inputs in place."""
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
def test_entry_link_transactions(request, tmp_path):
    image = request.config.getoption('--kernel-image')
    output = request.config.getoption('--guest-results')
    supplied = os.environ.get('EBPFOS_ENTRY_LINK_INPUTS')
    if not supplied:
        pytest.skip('set EBPFOS_ENTRY_LINK_INPUTS to the prepared entry-link module and tools')
    inputs = Path(supplied)
    assert image and image.is_file() and output
    output.mkdir(parents=True, exist_ok=True)
    files = {name: inputs / source for name, source in {
        'controller': 'controller', 'bpftool': 'bpftool', 'versions.o': 'versions.o',
        'fixture.ko': 'module/entry_link_fixture.ko'}.items()}
    # Record the actual memory check immediately before the shared launcher.
    memory = subprocess.check_output(['free', '-g'], text=True)
    (output / 'memory-kvm.txt').write_text(memory)
    assert int(memory.splitlines()[1].split()[-1]) >= 6
    trusted = os.environ.get('EBPFOS_ENTRY_LINK_TRUSTED') == '1'
    if trusted:
        files['pointer.o'] = inputs / 'pointer.o'
    launch = '''/bin/busybox ln -s busybox /bin/sh
/bin/busybox insmod /fixture.ko > /output/insmod.stdout 2> /output/insmod.stderr
module_rc=$?
echo "$module_rc" > /output/insmod.rc
if [ "$module_rc" != 0 ]; then exit "$module_rc"; fi
/controller @OPTION@ > /output/controller.stdout 2> /output/controller.stderr
controller_rc=$?
echo "$controller_rc" > /output/controller.rc
if [ "$controller_rc" != 0 ]; then exit "$controller_rc"; fi
/bin/busybox rmmod entry_link_fixture > /output/rmmod.stdout 2> /output/rmmod.stderr
'''.replace('@OPTION@', '--trusted' if trusted else '')
    config = dict(image=str(image), files={k: str(v) for k, v in files.items()},
                  launch=launch.splitlines(), memory_mib=2048, cpus=4,
                  scope='native staged module fixtures; no Linux-source BPF admission')
    (output / 'config.json').write_text(json.dumps(config, indent=2) + '\n')
    guest(tmp_path, output, image, files, launch, 'entry', memory_mib=2048,
          timeout_seconds=180, retire_staging=True)

    def read(name):
        return gzip.decompress((output / 'entry' / (name + '.gz')).read_bytes()).decode()

    assert read('insmod.rc').strip() == '0', read('insmod.stderr')
    assert read('controller.rc').strip() == '0', read('controller.stderr')
    assert read('launch.rc').strip() == '0', read('rmmod.stderr')
    rows = list(csv.DictReader(io.StringIO(read('entry-link.csv'))))
    assert rows and all(row['passed'] == '1' for row in rows)
    if trusted:
        assert {'trusted_load_and_jit', 'trusted_has_no_proof', 'pointer_link', 'pointer_identity'} <= {row['check'] for row in rows}
    for name in ('bad_final_create', 'bad_final_update', 'partial_update',
                 'stale_update', 'owner_conflict', 'old_frame_ready',
                 'old_program_retained', 'old_program_retired', 'mixed_update', 'bpf_update',
                 'native_info', 'empty_name_info'):
        assert any(row['check'] == name for row in rows), name
    frame = next(csv.DictReader(io.StringIO(read('old-frame.csv'))))
    assert frame['old_a'] == frame['expected_old_a'] == '108'
    assert frame['original_b'] == frame['expected_original_b'] == '11'
    programs = json.loads(read('bpftool-prog.json'))
    native = [p for p in programs if p['type'] == 'native']
    assert len(native) == 5 and all(p['staged'] for p in native)
    assert all(p['native_btf_id'] and p['native_btf_obj_id'] for p in native)
    links = json.loads(read('bpftool-link.json'))
    entries = [link for link in links if link['type'] == 'entry']
    assert len(entries) == 1
    assert entries[0]['count'] == len(entries[0]['members']) == 2
    assert all(m['prog_id'] and m['target_btf_id'] for m in entries[0]['members'])
    assert len({m['prog_id'] for m in entries[0]['members']}) == 2
    assert 'target_btf_id' in read('bpftool-link.txt')
    assert not read('rmmod.stderr').strip()
    (output / 'readback.json').write_text(json.dumps(dict(
        assertions=len(rows), staged_native_programs=len(native), links=len(entries),
        targets=2, kvm_runs=1, trusted=trusted, complete=True), indent=2) + '\n')
