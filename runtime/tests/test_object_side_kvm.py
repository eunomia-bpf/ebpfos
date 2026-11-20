"""Real livepatch side storage, under a supplied Native owner lifetime."""
import csv
import gzip
import io
import json
from pathlib import Path
import subprocess

import pytest
from tools.kvm_guest import case_option, guest


@pytest.mark.guest
def test_object_side_lifetime(request, tmp_path):
    supplied = case_option(request, '--inputs', type=Path)
    if not supplied:
        pytest.skip('add object-side inputs to --guest-config for this test')
    inputs = Path(supplied)
    image = request.config.getoption('--kernel-image')
    raw = request.config.getoption('--guest-results')
    assert image and raw
    raw.mkdir(parents=True, exist_ok=True)
    memory = subprocess.check_output(['free', '-g'], text=True)
    (raw / 'memory.txt').write_text(memory)
    assert int(memory.splitlines()[1].split()[-1]) >= 6
    launch = '''/bin/busybox ln -s busybox /bin/sh
/bin/busybox insmod /fixture.ko > /output/insmod.stdout 2> /output/insmod.stderr
rc=$?; echo "$rc" > /output/insmod.rc
if [ "$rc" != 0 ]; then exit "$rc"; fi
/bin/busybox cat /proc/object_side_checks > /output/checks.csv
/bin/busybox rmmod object_side_fixture > /output/rmmod.stdout 2> /output/rmmod.stderr
rc=$?; echo "$rc" > /output/rmmod.rc
exit "$rc"
'''
    files = {'fixture.ko': inputs / 'fixture.ko'}
    (raw / 'config.json').write_text(json.dumps(dict(
        image=str(image), files={k: str(v) for k, v in files.items()}, launch=launch,
        scope='Native owner/adapters and ordinary source methods; kernel livepatch table; no new eBPF admission, L6 selection or automatic field lowering'
    ), indent=2) + '\n')
    guest(tmp_path, raw, image, files, launch, 'run', memory_mib=2048,
          timeout_seconds=180, retire_staging=True)
    def read(name):
        return gzip.decompress((raw / 'run' / (name + '.gz')).read_bytes()).decode()
    for name in ['insmod', 'rmmod']:
        assert read(name + '.rc').strip() == '0', read(name + '.stderr')
    rows = list(csv.DictReader(io.StringIO(read('checks.csv'))))
    assert rows and all(row['passed'] == '1' for row in rows)
    assert {'only_requested_object', 'ordinary_no_first_access', 'current_added_state',
            'changed_size_reuses_storage', 'changed_layout_reuses_storage', 'constructor_failure',
            'failure_unpublished', 'constructor_retry', 'held_first_refused',
            'held_free_refused', 'held_current_state', 'fresh_lifetime_defaults',
            'one_destructor_per_lifetime', 'batch_later_failure',
            'batch_outputs_unchanged', 'batch_only_new_undone', 'batch_success',
            'batch_shared_group', 'batch_existing_survives',
            'batch_all_lifetimes_freed'} <= {row['check'] for row in rows}
