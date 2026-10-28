"""Direct caller switching of unpadded module entries, in real KVM."""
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
@pytest.mark.parametrize("mode", ["baseline", "sites"])
def test_call_site_transactions(request, tmp_path, mode):
    image = request.config.getoption('--kernel-image')
    if mode == 'baseline':
        old_image = os.environ.get('EBPFOS_CALL_SITE_BASELINE_IMAGE')
        if not old_image:
            pytest.skip('set EBPFOS_CALL_SITE_BASELINE_IMAGE for the original image')
        image = Path(old_image)
    output = request.config.getoption('--guest-results')
    supplied = os.environ.get('EBPFOS_CALL_SITE_INPUTS')
    if not supplied:
        pytest.skip('set EBPFOS_CALL_SITE_INPUTS to source-built module and tools')
    inputs = Path(supplied)
    assert image and image.is_file() and output
    output = output / mode
    output.mkdir(parents=True, exist_ok=True)
    files = {name: inputs / source for name, source in {
        'controller': 'controller', 'bpftool': 'bpftool',
        'fixture.ko': 'module/call_site_fixture.ko'}.items()}
    if (inputs / 'versions.o').is_file():
        files['versions.o'] = inputs / 'versions.o'
    memory = subprocess.check_output(['free', '-g'], text=True)
    (output / 'memory-kvm.txt').write_text(memory)
    assert int(memory.splitlines()[1].split()[-1]) >= 6
    launch = '''/bin/busybox ln -s busybox /bin/sh
/bin/busybox insmod /fixture.ko > /output/insmod.stdout 2> /output/insmod.stderr
module_rc=$?
echo "$module_rc" > /output/insmod.rc
if [ "$module_rc" != 0 ]; then exit "$module_rc"; fi
/controller > /output/controller.stdout 2> /output/controller.stderr
controller_rc=$?
echo "$controller_rc" > /output/controller.rc
if [ "$controller_rc" != 0 ]; then exit "$controller_rc"; fi
echo "attempt,rc" > /output/rmmod-attempts.csv
i=0
while [ "$i" -lt 100 ]; do
 /bin/busybox rmmod call_site_fixture > /output/rmmod.stdout 2> /output/rmmod.stderr
 module_rc=$?
 echo "$i,$module_rc" >> /output/rmmod-attempts.csv
 if [ "$module_rc" = 0 ]; then exit 0; fi
 i=$((i+1))
 /bin/busybox sleep 0.1
done
exit "$module_rc"
'''
    if mode == 'baseline':
        launch = launch.replace('/controller >', '/controller --baseline >')
    (output / 'config.json').write_text(json.dumps(dict(
        image=str(image), files={k: str(v) for k, v in files.items()},
        launch=launch.splitlines(), memory_mib=2048, cpus=4,
        scope='closed module-local direct callers; native staged versions; excludes indirect, NMI and transaction users'),
        indent=2) + '\n')
    guest(tmp_path, output, image, files, launch, 'sites', memory_mib=2048,
          timeout_seconds=180, retire_staging=True)

    def read(name):
        return gzip.decompress((output / 'sites' / (name + '.gz')).read_bytes()).decode()

    assert read('insmod.rc').strip() == '0', read('insmod.stderr')
    assert read('controller.rc').strip() == '0', read('controller.stderr')
    assert read('launch.rc').strip() == '0', read('rmmod.stderr')
    rows = list(csv.DictReader(io.StringIO(read('call-sites.csv'))))
    assert rows and all(row['passed'] == '1' for row in rows)
    if mode == 'baseline':
        assert any(row['check'] == 'baseline_no_site' for row in rows)
        (output / 'readback.json').write_text(json.dumps(dict(
            assertions=len(rows), complete=True, scope='original kernel refuses missing entry NOP'), indent=2) + '\n')
        return
    frames = list(csv.DictReader(io.StringIO(read('held-frames.csv'))))
    assert len(frames) == 4 and all(row['passed'] == '1' for row in frames)
    byte_rows = list(csv.DictReader(io.StringIO(read('entry-bytes.csv'))))
    assert len(byte_rows) == 5 and len({row['bytes'] for row in byte_rows}) == 1
    assert all(len(row['bytes']) == 32 for row in byte_rows)
    notrace = os.environ.get('EBPFOS_CALL_SITE_NOTRACE') == '1'
    context_check = 'ordinary_native_create' if notrace else 'instrumented_noinstr_refused'
    for name in ('exported_target_refused', 'short_branch_refused', 'prefixed_branch_refused',
                 context_check, 'mixed_create', 'held_create_refused',
                 'held_update_refused', 'held_detach_refused', 'entry_bytes_create',
                 'entry_bytes_update', 'entry_bytes_detach', 'entry_bytes_last_close',
                 'rollback', 'reopen', 'retained_while_held', 'tail_caller'):
        assert any(row['check'] == name for row in rows), name
    if 'versions.o' in files:
        names = {row['check'] for row in rows}
        assert {'bpf_verify_and_jit', 'bpf_verified', 'bpf_jited'} <= names
        if notrace:
            assert {'bpf_caller_create', 'bpf_to_native', 'native_to_bpf', 'bpf_caller_detach'} <= names
        else:
            assert 'bpf_noinstr_refused' in names
    native = [p for p in json.loads(read('programs.json')) if p['type'] == 'native']
    assert len(native) == 6 and all(p['staged'] for p in native)
    links = [p for p in json.loads(read('links.json')) if p['type'] == 'entry']
    assert len(links) == 1 and links[0]['count'] == 2
    unload = list(csv.DictReader(io.StringIO(read('rmmod-attempts.csv'))))
    assert unload[-1]['rc'] == '0'
    (output / 'readback.json').write_text(json.dumps(dict(
        assertions=len(rows), native_programs=len(native), targets=2,
        noinstr_targets=0 if notrace else 1, notrace_targets=1 if notrace else 0,
        module_unload_attempts=len(unload), complete=True,
        scope='direct module-local fixture callers; no Linux-source admission'), indent=2) + '\n')
