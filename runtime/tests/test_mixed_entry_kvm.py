"""Global publication of direct entries and operations tables in real KVM."""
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
def test_mixed_entry_transactions(request, tmp_path):
    image = request.config.getoption('--kernel-image')
    output = request.config.getoption('--guest-results')
    supplied = os.environ.get('EBPFOS_MIXED_ENTRY_INPUTS')
    if not supplied:
        pytest.skip('set EBPFOS_MIXED_ENTRY_INPUTS to the source-built inputs')
    inputs = Path(supplied)
    assert image and image.is_file() and output
    output.mkdir(parents=True, exist_ok=True)
    files = {name: inputs / source for name, source in {
        'controller': 'controller', 'bpftool': 'bpftool', 'versions.o': 'versions.o',
        'fixture.ko': 'module/operations_entry_fixture.ko',
        'entry.ko': 'module/entry_link_fixture.ko'}.items()}
    memory = subprocess.check_output(['free', '-g'], text=True)
    (output / 'memory-kvm.txt').write_text(memory)
    assert int(memory.splitlines()[1].split()[-1]) >= 6
    launch = '/bin/busybox ln -s busybox /bin/sh\n/bin/busybox insmod /entry.ko > /output/entry-insmod.stdout 2> /output/entry-insmod.stderr\nentry_rc=$?\necho "$entry_rc" > /output/entry-insmod.rc\nif [ "$entry_rc" != 0 ]; then exit "$entry_rc"; fi\n/bin/busybox insmod /fixture.ko > /output/insmod.stdout 2> /output/insmod.stderr\nmodule_rc=$?\necho "$module_rc" > /output/insmod.rc\nif [ "$module_rc" != 0 ]; then exit "$module_rc"; fi\n/controller > /output/controller.stdout 2> /output/controller.stderr\ncontroller_rc=$?\necho "$controller_rc" > /output/controller.rc\nif [ "$controller_rc" != 0 ]; then exit "$controller_rc"; fi\necho "module,attempt,rc" > /output/rmmod-attempts.csv\nfor module in operations_entry_fixture entry_link_fixture; do\n i=0\n while [ "$i" -lt 100 ]; do\n  /bin/busybox rmmod "$module" > /output/rmmod.stdout 2> /output/rmmod.stderr\n  module_rc=$?\n  echo "$module,$i,$module_rc" >> /output/rmmod-attempts.csv\n  if [ "$module_rc" = 0 ]; then break; fi\n  i=$((i+1))\n  /bin/busybox sleep 0.1\n done\n if [ "$module_rc" != 0 ]; then exit "$module_rc"; fi\ndone\nexit 0\n'
    (output / 'config.json').write_text(json.dumps(dict(
        image=str(image), files={k: str(v) for k, v in files.items()},
        launch=launch.splitlines(), memory_mib=2048, cpus=4,
        scope='global direct entries and generated tables; task-context scalar fixtures; no Linux-source admission'),
        indent=2) + '\n')
    guest(tmp_path, output, image, files, launch, 'mixed', memory_mib=2048,
          timeout_seconds=180, retire_staging=True)

    def read(name):
        return gzip.decompress((output / 'mixed' / (name + '.gz')).read_bytes()).decode()

    assert read('insmod.rc').strip() == '0', read('insmod.stderr')
    assert read('controller.rc').strip() == '0', read('controller.stderr')
    assert read('launch.rc').strip() == '0', read('rmmod.stderr')
    assert read('entry-insmod.rc').strip() == '0', read('entry-insmod.stderr')
    rows = list(csv.DictReader(io.StringIO(read('mixed-entry.csv'))))
    assert rows and all(row['passed'] == '1' for row in rows)
    for name in ('mixed_create', 'unready_create', 'bad_final_program',
                 'bad_final_table', 'partial_program_array', 'partial_table_array',
                 'stale_programs', 'stale_tables', 'old_frame_ready',
                 'update_while_held', 'old_frame_return', 'rollback',
                 'background_return', 'link_reopen', 'map_reopen',
                 'native_entries_bpf_table', 'detach', 'last_close_create'):
        assert any(row['check'] == name for row in rows), name
    entries = [p for p in json.loads(read('mixed-links.json')) if p['type'] == 'entry']
    assert len(entries) == 1 and entries[0]['count'] == 2
    assert len(entries[0]['members']) == 2 and len(entries[0]['operations_ids']) == 1
    native = [p for p in json.loads(read('mixed-programs.json')) if p['type'] == 'native']
    assert len(native) == 9 and all(p['staged'] for p in native)
    frame = next(csv.DictReader(io.StringIO(read('held-frame.csv'))))
    assert frame == dict(entry_a='108', entry_b='2011')
    background = next(csv.DictReader(io.StringIO(read('background.csv'))))
    assert int(background['iterations']) > 0 and background['errors'] == '0'
    unload = list(csv.DictReader(io.StringIO(read('rmmod-attempts.csv'))))
    for module in ('operations_entry_fixture', 'entry_link_fixture'):
        assert [row for row in unload if row['module'] == module][-1]['rc'] == '0'
    (output / 'readback.json').write_text(json.dumps(dict(
        assertions=len(rows), native_programs=len(native), bpf_programs=2,
        entry_targets=2, operations_targets=1, background_iterations=int(background['iterations']),
        module_unload_attempts=len(unload), complete=True,
        scope='native entries with native/verified tables; no Linux-source admission'), indent=2) + '\n')
