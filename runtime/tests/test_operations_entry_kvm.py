"""BTF-generated operation objects and creation-time bindings in real KVM."""
import argparse
import csv
import gzip
import io
import json
from pathlib import Path
import subprocess

import pytest

from tools.kvm_guest import case_arguments, guest


@pytest.mark.guest
def test_operations_entry_transactions(request, tmp_path, *, supplied=None, methods_only=False):
    if supplied is None:
        parser = argparse.ArgumentParser(description=__doc__)
        parser.add_argument('--inputs', type=Path)
        parser.add_argument('--methods-only', action='store_true')
        args = parser.parse_args(case_arguments(
            request.config.getoption('--guest-config'), request.node.nodeid) or [])
        supplied = args.inputs
        methods_only = methods_only or args.methods_only
    image = request.config.getoption('--kernel-image')
    output = request.config.getoption('--guest-results')
    if not supplied:
        pytest.skip('source-built inputs required (--inputs in --guest-config)')
    inputs = Path(supplied)
    assert image and image.is_file() and output
    output.mkdir(parents=True, exist_ok=True)
    files = {name: inputs / source for name, source in {
        'controller': 'controller', 'bpftool': 'bpftool', 'versions.o': 'versions.o',
        'fixture.ko': 'module/operations_entry_fixture.ko'}.items()}
    memory = subprocess.check_output(['free', '-g'], text=True)
    (output / 'memory-kvm.txt').write_text(memory)
    assert int(memory.splitlines()[1].split()[-1]) >= 6
    launch = '/bin/busybox ln -s busybox /bin/sh\n/bin/busybox insmod /fixture.ko > /output/insmod.stdout 2> /output/insmod.stderr\nmodule_rc=$?\necho "$module_rc" > /output/insmod.rc\nif [ "$module_rc" != 0 ]; then exit "$module_rc"; fi\n/controller > /output/controller.stdout 2> /output/controller.stderr\ncontroller_rc=$?\necho "$controller_rc" > /output/controller.rc\nif [ "$controller_rc" != 0 ]; then exit "$controller_rc"; fi\necho "attempt,rc" > /output/rmmod-attempts.csv\ni=0\nwhile [ "$i" -lt 100 ]; do\n /bin/busybox rmmod operations_entry_fixture > /output/rmmod.stdout 2> /output/rmmod.stderr\n module_rc=$?\n echo "$i,$module_rc" >> /output/rmmod-attempts.csv\n if [ "$module_rc" = 0 ]; then exit 0; fi\n i=$((i+1))\n /bin/busybox sleep 0.1\ndone\nexit "$module_rc"\n'
    if methods_only:
        launch = launch.replace('/controller >', '/controller --map-methods >')
    (output / 'config.json').write_text(json.dumps(dict(
        image=str(image), files={k: str(v) for k, v in files.items()},
        launch=launch.splitlines(), memory_mib=2048, cpus=4, methods_only=methods_only,
        scope='generated BTF tables and native/BPF diagnostic source fixtures; no Linux-source admissions'),
        indent=2) + '\n')
    guest(tmp_path, output, image, files, launch, 'operations', memory_mib=2048,
          timeout_seconds=180, retire_staging=True)

    def read(name):
        return gzip.decompress((output / 'operations' / (name + '.gz')).read_bytes()).decode()

    assert read('insmod.rc').strip() == '0', read('insmod.stderr')
    assert read('controller.rc').strip() == '0', read('controller.stderr')
    assert read('launch.rc').strip() == '0', read('rmmod.stderr')
    rows = list(csv.DictReader(io.StringIO(read('operations-entry.csv'))))
    assert rows and all(row['passed'] == '1' for row in rows)
    if methods_only:
        for name in ('helper_lookup_present', 'helper_lookup_absent',
                     'helper_update', 'helper_cleared_method', 'old_map_program_retained',
                     'helper_delete', 'helper_deleted_value', 'syscall_delete',
                     'syscall_deleted_value', 'deleted_map_retains_old_code'):
            assert any(row['check'] == name for row in rows), name
        return
    for name in ('bad_final_member', 'failed_map_unpublished', 'non_method_data_refused',
                 'immutable_map', 'partial_update', 'stale_update', 'retarget_refused',
                 'global_update', 'global_rollback', 'map_reopen', 'link_reopen',
                 'mixed_update', 'bpf_update', 'old_frame_ready',
                 'update_while_held', 'old_program_retained', 'old_program_retired'):
        assert any(row['check'] == name for row in rows), name
    programs = json.loads(read('operations-programs.json'))
    native = [p for p in programs if p['type'] == 'native']
    assert len(native) == 9 and all(p['staged'] for p in native)
    maps = [m for m in json.loads(read('operations-maps.json')) if m['type'] == 'operations']
    assert len(maps) == 7
    assert len({m['operations_type_id'] for m in maps}) == 2
    assert all(m['operations_btf_obj_id'] > 1 and m['original_variable_btf_id'] > 0 for m in maps)
    entries = [x for x in json.loads(read('operations-links.json')) if x['type'] == 'entry']
    assert len(entries) == 1 and entries[0]['count'] == 0
    assert len(entries[0]['operations_ids']) == 2
    assert set(entries[0]['operations_ids']) <= {m['id'] for m in maps}
    assert json.loads(read('operations-dump.json'))
    frame = next(csv.DictReader(io.StringIO(read('held-frame.csv'))))
    assert frame['old_return'] == frame['expected'] == '117'
    unload = list(csv.DictReader(io.StringIO(read('rmmod-attempts.csv'))))
    assert unload[-1]['rc'] == '0'
    assert not read('rmmod.stderr').strip()
    (output / 'readback.json').write_text(json.dumps(dict(
        assertions=len(rows), operations_maps=len(maps), native_programs=len(native),
        bpf_programs=2, table_types=2, links=len(entries), kvm_runs=1,
        module_unload_attempts=len(unload), complete=True), indent=2) + '\n')
