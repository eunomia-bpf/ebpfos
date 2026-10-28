"""Independent global operations links compose in the kernel, in real KVM."""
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
@pytest.mark.parametrize('mode', ['baseline', 'composition', 'reserve', 'mixed', 'migration'])
def test_operations_composition(request, tmp_path, mode):
    supplied = os.environ.get('EBPFOS_COMPOSITION_INPUTS')
    if not supplied:
        pytest.skip('set EBPFOS_COMPOSITION_INPUTS to prepared fixtures and tools')
    inputs = Path(supplied)
    image = request.config.getoption('--kernel-image')
    if mode == 'baseline':
        supplied_image = os.environ.get('EBPFOS_COMPOSITION_BASELINE_IMAGE')
        if not supplied_image:
            pytest.skip('set EBPFOS_COMPOSITION_BASELINE_IMAGE for the original image')
        image = Path(supplied_image)
        inputs = inputs / 'baseline'
    else:
        inputs = inputs / ('reserve' if mode == 'reserve' else 'candidate')
    output = request.config.getoption('--guest-results')
    assert image and image.is_file() and output
    output = output / mode
    output.mkdir(parents=True, exist_ok=True)
    files = {name: inputs / name for name in ['controller', 'bpftool', 'versions.o', 'operations_entry_fixture.ko']}
    if mode == 'mixed':
        files['entry_link_fixture.ko'] = inputs / 'entry_link_fixture.ko'
    if mode == 'migration':
        files.update({name: inputs / name for name in ['owned_epoch_fixture.ko', 'python-runtime.tar.gz', 'libcomponent.so', 'first.o', 'second.o', 'catalog.json.gz']})
    memory = subprocess.check_output(['free', '-g'], text=True)
    (output / 'memory.txt').write_text(memory)
    assert int(memory.splitlines()[1].split()[-1]) >= 6
    setup = ''
    if mode == 'migration':
        setup = '''/bin/busybox tar -xzf /python-runtime.tar.gz -C /
/bin/busybox mkdir -p /inputs
for file in first.o second.o catalog.json.gz; do /bin/busybox cp "/$file" "/inputs/$file"; done
/bin/busybox insmod /owned_epoch_fixture.ko > /output/epoch-insmod.stdout 2> /output/epoch-insmod.stderr
rc=$?
echo "$rc" > /output/epoch-insmod.rc
if [ "$rc" != 0 ]; then exit "$rc"; fi
export RT_COMPONENT_LIBRARY=/libcomponent.so
export PYTHONPATH=/repo
'''
    if mode == 'mixed':
        setup = '''/bin/busybox insmod /entry_link_fixture.ko > /output/entry-insmod.stdout 2> /output/entry-insmod.stderr
rc=$?
echo "$rc" > /output/entry-insmod.rc
if [ "$rc" != 0 ]; then exit "$rc"; fi
'''
    option = '--baseline' if mode == 'baseline' else '--migration' if mode == 'migration' else '--mixed' if mode == 'mixed' else ''
    launch = '''/bin/busybox ln -s busybox /bin/sh
/bin/busybox insmod /operations_entry_fixture.ko > /output/insmod.stdout 2> /output/insmod.stderr
rc=$?
echo "$rc" > /output/insmod.rc
if [ "$rc" != 0 ]; then exit "$rc"; fi
''' + setup + '/controller ' + option + ''' > /output/controller.stdout 2> /output/controller.stderr
rc=$?
echo "$rc" > /output/controller.rc
if [ "$rc" != 0 ]; then exit "$rc"; fi
echo 'module,attempt,rc' > /output/unloads.csv
for module in operations_entry_fixture @EPOCH@; do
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
'''.replace('@EPOCH@', 'owned_epoch_fixture' if mode == 'migration' else 'entry_link_fixture' if mode == 'mixed' else '')
    (output / 'config.json').write_text(json.dumps(dict(image=str(image), files={k: str(v) for k, v in files.items()}, launch=launch, cpus=4, memory_mib=2048, scope='source fixtures; no automatic Linux component or ownership admission'), indent=2) + '\n')
    guest(tmp_path, output, image, files, launch, 'composition', memory_mib=2048, timeout_seconds=180, retire_staging=True)
    check_results(output, mode)


def check_results(output, mode):
    def read(name):
        return gzip.decompress((output / 'composition' / (name + '.gz')).read_bytes()).decode()
    assert read('insmod.rc').strip() == '0', read('insmod.stderr')
    assert read('controller.rc').strip() == '0', read('controller.stderr')
    assert read('launch.rc').strip() == '0', read('rmmod.stderr')
    rows = list(csv.DictReader(io.StringIO(read('composition.csv'))))
    assert rows and all(row['passed'] == '1' for row in rows)
    names = {row['check'] for row in rows}
    if mode == 'baseline':
        assert 'baseline_disjoint_refused' in names
    else:
        assert {'second_component', 'conflict_first', 'conflict_second', 'jit_first', 'joint_update', 'cgroup_component'} <= names
        links = [row for row in json.loads(read('composition-links.json')) if row['type'] == 'entry']
        assert len(links) == 3 and sum(row['cgroup_id'] == 0 for row in links) == 2
        assert all(len(row['operations_ids']) == 1 for row in links)
        assert sorted(row['count'] for row in links) == ([0, 0, 2] if mode == 'mixed' else [0, 0, 0])
    if mode != 'baseline':
        stress = next(csv.DictReader(io.StringIO(read('composition-stress.csv'))))
        assert int(stress['iterations']) > 0 and stress['errors'] == '0'
        assert 'refcount_t:' not in read('kernel.log')
    phases = {row['phase'] for row in csv.DictReader(io.StringIO(read('composition-observations.csv')))}
    if mode != 'baseline':
        assert {'last_close_keeps_b', 'only_b_remains', 'both_pinned', 'outside_cgroup', 'created_in_cgroup', 'retained_mixed_and_b'} <= phases
    snapshots = 0
    if mode == 'migration':
        assert 'migration_commands' in names
        checks = list(csv.DictReader(io.StringIO(read('checks.csv'))))
        assert len(checks) == 60 and all(row['passed'] == '1' for row in checks)
        stats = json.loads(read('stats.json'))
        assert stats['layout'] == 0 and (stats['applies'], stats['undoes']) == (8, 2)
        snapshots = len(list(csv.DictReader(io.StringIO(read('snapshots.csv')))))
        assert snapshots == 9
    unloads = list(csv.DictReader(io.StringIO(read('unloads.csv'))))
    for module in {row['module'] for row in unloads}:
        assert [row for row in unloads if row['module'] == module][-1]['rc'] == '0'
    (output / 'readback.json').write_text(json.dumps(dict(complete=True, checks=len(rows), migration_checks=60 if mode == 'migration' else 0, snapshots=snapshots, module_unloads=sorted({row['module'] for row in unloads}), scope='native/JIT fixture composition; native migration remains unverified'), indent=2) + '\n')
