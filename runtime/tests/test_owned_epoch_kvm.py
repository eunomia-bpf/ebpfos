"""Owned-layout migration through entry-link update in real KVM."""
import csv
import gzip
import io
import json
import os
from pathlib import Path
import subprocess
import struct

import pytest

from tools.kvm_guest import guest


@pytest.mark.guest
@pytest.mark.parametrize("mode", ["oracle", "epoch"])
def test_owned_epoch_transactions(request, tmp_path, mode):
    image = request.config.getoption('--kernel-image')
    output = request.config.getoption('--guest-results')
    supplied = os.environ.get('EBPFOS_OWNED_EPOCH_INPUTS')
    if not supplied:
        pytest.skip('set EBPFOS_OWNED_EPOCH_INPUTS to the source-built inputs')
    inputs = Path(supplied)
    output = output / mode if output else output
    assert image and image.is_file() and output
    output.mkdir(parents=True, exist_ok=True)
    files = {name: inputs / source for name, source in {
        'controller': 'controller', 'bpftool': 'bpftool',
        'fixture.ko': 'module/owned_epoch_fixture.ko'}.items()}
    memory = subprocess.check_output(['free', '-g'], text=True)
    (output / 'memory-kvm.txt').write_text(memory)
    assert int(memory.splitlines()[1].split()[-1]) >= 6
    launch = '/bin/busybox ln -s busybox /bin/sh\n/bin/busybox insmod /fixture.ko > /output/insmod.stdout 2> /output/insmod.stderr\nmodule_rc=$?\necho "$module_rc" > /output/insmod.rc\nif [ "$module_rc" != 0 ]; then exit "$module_rc"; fi\n/controller > /output/controller.stdout 2> /output/controller.stderr\ncontroller_rc=$?\necho "$controller_rc" > /output/controller.rc\nif [ "$controller_rc" != 0 ]; then exit "$controller_rc"; fi\necho "attempt,rc" > /output/rmmod-attempts.csv\ni=0\nwhile [ "$i" -lt 100 ]; do\n /bin/busybox rmmod owned_epoch_fixture > /output/rmmod.stdout 2> /output/rmmod.stderr\n module_rc=$?\n echo "$i,$module_rc" >> /output/rmmod-attempts.csv\n if [ "$module_rc" = 0 ]; then exit 0; fi\n i=$((i+1))\n /bin/busybox sleep 0.1\ndone\nexit "$module_rc"\n'
    if mode == 'oracle':
        launch = launch.replace('/controller >', '/controller --oracle >')
    (output / 'config.json').write_text(json.dumps(dict(
        image=str(image), files={k: str(v) for k, v in files.items()},
        launch=launch.splitlines(), memory_mib=2048, cpus=4,
        scope='BTF-generated native migration and inverse over a closed scalar population; no Linux-source admission'),
        indent=2) + '\n')
    guest(tmp_path, output, image, files, launch, 'epoch', memory_mib=2048,
          timeout_seconds=180, retire_staging=True)

    def read(name):
        return gzip.decompress((output / 'epoch' / (name + '.gz')).read_bytes()).decode()

    assert read('insmod.rc').strip() == '0', read('insmod.stderr')
    assert read('controller.rc').strip() == '0', read('controller.stderr')
    assert read('launch.rc').strip() == '0', read('rmmod.stderr')
    rows = list(csv.DictReader(io.StringIO(read('owned-epoch.csv'))))
    assert rows and all(row['passed'] == '1' for row in rows)
    observations = list(csv.DictReader(io.StringIO(read('observations.csv'))))
    assert [row['sum'] for row in observations] == ['2560', '3840', '4352']
    def population(name, wide, a, b):
        data = gzip.decompress((output / 'epoch' / (name + '.bin.gz')).read_bytes())
        expected = struct.pack('<QQ' if wide else '<IIQ', a, b, *([] if wide else [0])) * 256
        assert data == expected, name
    population('initial', False, 3, 7)
    if mode == 'oracle':
        population('oracle-first', False, 8, 7)
        population('oracle-second', False, 10, 7)
        (output / 'readback.json').write_text(json.dumps(dict(
            assertions=len(rows), native_programs=0, objects=256, types=1,
            scope='native original population in a separate guest', complete=True), indent=2) + '\n')
        return
    for name in ('old_frame_refused', 'partial_data_failure', 'data_rollback',
                 'forward', 'reverse_update', 'reverse_current_values',
                 'reverse_range_refused', 'detach_inverse', 'last_close_layout',
                 'migration_program_retired'):
        assert any(row['check'] == name for row in rows), name
    for name, wide, a, b in [('after-cancellation', False, 3, 7),
                              ('forward', True, 3, 7), ('new-mutated', True, 8, 7),
                              ('reverse-current', False, 8, 7), ('detach-current', False, 8, 7),
                              ('last-close-current', False, 10, 7)]:
        population(name, wide, a, b)
    before = gzip.decompress((output / 'epoch' / 'before-range-refusal.bin.gz').read_bytes())
    after = gzip.decompress((output / 'epoch' / 'after-range-refusal.bin.gz').read_bytes())
    assert before == after
    programs = json.loads(read('epoch-programs.json'))
    native = [p for p in programs if p['type'] == 'native']
    assert len(native) == 9 and all(p['staged'] for p in native)
    entries = [p for p in json.loads(read('epoch-links.json')) if p['type'] == 'entry']
    assert len(entries) == 1
    assert entries[0]['count'] == 2 and entries[0]['epoch_flags'] == 1
    assert entries[0]['migration_prog_id'] and entries[0]['reverse_prog_id']
    unload = list(csv.DictReader(io.StringIO(read('rmmod-attempts.csv'))))
    assert unload[-1]['rc'] == '0'
    assert not read('rmmod.stderr').strip()
    (output / 'readback.json').write_text(json.dumps(dict(
        assertions=len(rows), native_programs=len(native), objects=256,
        types=1, kvm_runs=1, module_unload_attempts=len(unload),
        scope='closed private native scalar population; no Linux-source admission',
        complete=True), indent=2) + '\n')
