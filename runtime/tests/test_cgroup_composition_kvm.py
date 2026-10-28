"""Independent components share one cgroup selection in a real KVM guest."""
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
@pytest.mark.parametrize('mode', ['composition', 'reserve'])
def test_cgroup_composition(request, tmp_path, mode):
    supplied = os.environ.get('EBPFOS_CGROUP_COMPOSITION_INPUTS')
    if not supplied:
        pytest.skip('set EBPFOS_CGROUP_COMPOSITION_INPUTS to the prepared tools and modules')
    inputs = Path(supplied) / ('reserve' if mode == 'reserve' else 'candidate')
    image = request.config.getoption('--kernel-image')
    output = request.config.getoption('--guest-results')
    assert image and image.is_file() and output
    output = output / mode
    output.mkdir(parents=True, exist_ok=True)
    files = {name: inputs / name for name in ['controller', 'bpftool', 'versions.o', 'syscalls.o', 'operations_entry_fixture.ko', 'cgroup_entry_fixture.ko']}
    option = '--cgroup'
    launch = '''/bin/busybox ln -s busybox /bin/sh
for module in operations_entry_fixture cgroup_entry_fixture; do
 /bin/busybox insmod "/$module.ko" > "/output/$module-insmod.stdout" 2> "/output/$module-insmod.stderr"
 rc=$?
 echo "$rc" > "/output/$module-insmod.rc"
 if [ "$rc" != 0 ]; then exit "$rc"; fi
done
''' + '/controller ' + option + ''' > /output/controller.stdout 2> /output/controller.stderr
rc=$?
echo "$rc" > /output/controller.rc
if [ "$rc" != 0 ]; then exit "$rc"; fi
echo 'module,attempt,rc' > /output/unloads.csv
for module in operations_entry_fixture cgroup_entry_fixture; do
 i=0
 while [ "$i" -lt 100 ]; do
  /bin/busybox rmmod "$module" > /output/rmmod.stdout 2> /output/rmmod.stderr
  rc=$?
  echo "$module,$i,$rc" >> /output/unloads.csv
  if [ "$rc" = 0 ]; then break; fi
  i=$((i+1))
  /bin/busybox sleep 0.1
 done
 if [ "$rc" != 0 ]; then exit "$rc"; fi
done
exit 0
'''
    memory = subprocess.check_output(['free', '-g'], text=True)
    (output / 'memory.txt').write_text(memory)
    assert int(memory.splitlines()[1].split()[-1]) >= 6
    (output / 'config.json').write_text(json.dumps(dict(image=str(image), files={k: str(v) for k, v in files.items()}, launch=launch, cpus=4, memory_mib=2048, scope='source-built Native/JIT fixtures; no Linux component admission'), indent=2) + '\n')
    guest(tmp_path, output, image, files, launch, 'cgroup-composition', memory_mib=2048, timeout_seconds=240, retire_staging=True)
    check_results(output, mode)


def check_results(output, mode):
    def read(name):
        return gzip.decompress((output / 'cgroup-composition' / (name + '.gz')).read_bytes()).decode()
    for module in ['operations_entry_fixture', 'cgroup_entry_fixture']:
        assert read(module + '-insmod.rc').strip() == '0', read(module + '-insmod.stderr')
    assert read('controller.rc').strip() == '0', read('controller.stderr')
    assert read('launch.rc').strip() == '0', read('rmmod.stderr')
    rows = list(csv.DictReader(io.StringIO(read('composition.csv'))))
    assert rows and all(row['passed'] == '1' for row in rows)
    names = {row['check'] for row in rows}
    assert {'cgroup_second', 'syscall_conflict', 'table_conflict', 'entry_conflict', 'cgroup_stale', 'reopen_cgroup_b', 'mixed_jit_update', 'all_jit_table_update', 'jit_second_entry', 'detach_non_head', 'detach_head', 'offline_update'} <= names
    phases = {row['phase'] for row in csv.DictReader(io.StringIO(read('composition-observations.csv')))}
    assert {'combined', 'fork_combined', 'exec_combined', 'child_complete_view', 'child_parent_restored', 'retained_old_object', 'jit_entries_and_table', 'retained_mixed_jit', 'last_close_head_keeps_a', 'global_restored'} <= phases
    links = [row for row in json.loads(read('cgroup-composition-links.json')) if row['type'] == 'entry']
    assert len(links) == 4
    selected = [row for row in links if row['cgroup_id']]
    assert len(selected) == 2 and selected[0]['cgroup_id'] == selected[1]['cgroup_id']
    assert all(row['count'] == 1 and len(row['operations_ids']) == 1 for row in selected)
    stress = next(csv.DictReader(io.StringIO(read('cgroup-composition-stress.csv'))))
    iterations = int(stress['iterations'])
    assert iterations > 0 and stress['errors'] == '0'
    unloads = list(csv.DictReader(io.StringIO(read('unloads.csv'))))
    for module in {row['module'] for row in unloads}:
        assert [row for row in unloads if row['module'] == module][-1]['rc'] == '0'
    assert 'refcount_t:' not in read('kernel.log')
