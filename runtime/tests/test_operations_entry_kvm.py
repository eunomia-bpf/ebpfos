"""BTF-generated operation objects and creation-time bindings in real KVM."""
from collections import Counter
import csv
import gzip
import io
import json
from pathlib import Path
import subprocess

import pytest

from tools.kvm_guest import case_option, guest
from verifier.runtime.tests.contract_guest import check_unload, matching_tree, unload_command


def prepare_methods(tree, inputs):
    from runtime.native.native_build import observer_module
    from tests.toolchain import libbpf

    root = Path(__file__).resolve().parents[2]
    observer_module(tree / 'build', tree / 'kernel', inputs / 'module',
                    fixture=root / 'runtime/tests/operations_entry_fixture.c',
                    pahole=root / 'scripts/pahole-globals.sh', prepare=False, cflags=('-fno-lto',))
    library = libbpf()
    subprocess.run(['clang-18', '-O2', '-g', '-static', '-D__EXPORTED_HEADERS__',
                    '-I', library.parent.parent / 'uapi', '-I', tree / 'kernel/tools/lib',
                    '-idirafter', tree / 'kernel/include/uapi', '-I', tree / 'build/include/generated/uapi',
                    root / 'runtime/tests/operations_entry_check.c', root / 'runtime/link/entry_bpf.c',
                    library, '-lelf', '-lz', '-lzstd', '-o', inputs / 'controller'], check=True)


@pytest.mark.guest
def test_operations_entry_transactions(request, tmp_path, *, supplied=None, methods_only=False):
    if supplied is None:
        supplied = case_option(request, '--inputs', type=Path)
        methods_only = methods_only or case_option(request, '--methods-only', flag=True)
    image = request.config.getoption('--kernel-image')
    output = request.config.getoption('--guest-results')
    config = None
    if supplied:
        inputs = Path(supplied)
        if methods_only:
            config = case_option(request, '--kernel-config', type=Path)
    elif methods_only:
        tree = matching_tree(request, 'operations methods')
        inputs = tmp_path
        output = output / 'operations-methods'
        config = tree / 'build/.config'
        prepare_methods(tree, inputs)
    else:
        pytest.skip('source-built inputs required (--inputs in --guest-config)')
    assert image and image.is_file() and output
    output.mkdir(parents=True, exist_ok=True)
    files = {'controller': inputs / 'controller',
             'fixture.ko': inputs / 'module/operations_entry_fixture.ko'}
    unload_disabled = config is not None and '# CONFIG_MODULE_UNLOAD is not set' in config.read_text().splitlines()
    if not methods_only:
        files.update({'bpftool': inputs / 'bpftool', 'versions.o': inputs / 'versions.o'})
    memory = subprocess.check_output(['free', '-g'], text=True)
    (output / 'memory-kvm.txt').write_text(memory)
    assert int(memory.splitlines()[1].split()[-1]) >= 6
    arguments = ' --map-methods' if methods_only else ''
    launch = f'''/bin/busybox ln -s busybox /bin/sh
/bin/busybox insmod /fixture.ko > /output/insmod.stdout 2> /output/insmod.stderr
module_rc=$?
echo "$module_rc" > /output/insmod.rc
if [ "$module_rc" != 0 ]; then exit "$module_rc"; fi
/controller{arguments} > /output/controller.stdout 2> /output/controller.stderr
controller_rc=$?
echo "$controller_rc" > /output/controller.rc
if [ "$controller_rc" != 0 ]; then exit "$controller_rc"; fi
'''
    if unload_disabled:
        launch += unload_command('operations_entry_fixture', unload_disabled)
    else:
        launch += '''echo "attempt,rc" > /output/rmmod-attempts.csv
i=0
while [ "$i" -lt 100 ]; do
 /bin/busybox rmmod operations_entry_fixture > /output/rmmod.stdout 2> /output/rmmod.stderr
 module_rc=$?
 echo "$i,$module_rc" >> /output/rmmod-attempts.csv
 if [ "$module_rc" = 0 ]; then exit 0; fi
 i=$((i+1))
 /bin/busybox sleep 0.1
done
exit "$module_rc"
'''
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
    assert rows and all(row['passed'] == '1' and row['actual'] == row['expected'] for row in rows)
    if methods_only:
        if unload_disabled:
            check_unload(read, unload_disabled)
        counts = Counter(row['check'] for row in rows)
        assert counts['map_create'] == 7 and counts['native_load'] == 9
        assert counts['helper_method_load'] == counts['helper_test_run'] == 4
        assert counts['helper_cleared_method'] == 2 and counts['method_program_id'] == 4
        for name in ('methods_initial_update', 'helper_lookup_present', 'helper_lookup_absent',
                     'helper_update', 'helper_updated_value', 'old_map_program_retained',
                     'methods_replacement', 'helper_delete', 'helper_deleted_value',
                     'methods_reinsert', 'syscall_delete', 'syscall_deleted_value',
                     'deleted_map_retains_old_code'):
            assert counts[name] == 1, name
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
