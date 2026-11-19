"""Generated cached-side accesses execute as Native L1 program versions."""
import csv
import gzip
import io
import json
from pathlib import Path
import struct
import subprocess

import pytest
from tools.kvm_guest import case_option, guest


@pytest.mark.guest
@pytest.mark.parametrize('mode', ['oracle', 'native'])
def test_object_fields(request, tmp_path, mode):
    supplied = case_option(request, '--inputs', type=Path)
    if not supplied:
        pytest.skip('add object-field inputs to --guest-config for this test')
    inputs = Path(supplied)
    image = request.config.getoption('--kernel-image')
    raw = request.config.getoption('--guest-results')
    assert image and raw
    raw = raw / mode
    raw.mkdir(parents=True, exist_ok=True)
    memory = subprocess.check_output(['free', '-g'], text=True)
    (raw / 'memory.txt').write_text(memory)
    assert int(memory.splitlines()[1].split()[-1]) >= 6
    files = dict(controller=inputs / 'controller', **{'fixture.ko': inputs / ('oracle.ko' if mode == 'oracle' else 'fixture.ko')})
    launch = '''/bin/busybox ln -s busybox /bin/sh
/bin/busybox insmod /fixture.ko > /output/insmod.stdout 2> /output/insmod.stderr
rc=$?; echo "$rc" > /output/insmod.rc
if [ "$rc" != 0 ]; then exit "$rc"; fi
/controller @ARGS@ > /output/controller.stdout 2> /output/controller.stderr
rc=$?; echo "$rc" > /output/controller.rc
if [ "$rc" != 0 ]; then exit "$rc"; fi
attempt=0
while :; do
 /bin/busybox rmmod object_fields_fixture > /output/rmmod.stdout 2> /output/rmmod.stderr
 module_rc=$?
 if [ "$module_rc" = 0 ] || [ "$attempt" -ge 100 ]; then break; fi
 attempt=$((attempt+1)); /bin/busybox sleep 0.1
done
echo "$module_rc" > /output/rmmod.rc
exit "$module_rc"
'''.replace('@ARGS@', '--oracle' if mode == 'oracle' else '')
    (raw / 'config.json').write_text(json.dumps(dict(image=str(image), files={k: str(v) for k, v in files.items()}, launch=launch,
        scope='Native owner and ordinary generated methods; real Native program type and L1 create/update/detach; separate unlowered Native source oracle; no new verified eBPF admission'), indent=2) + '\n')
    guest(tmp_path, raw, image, files, launch, 'run', memory_mib=2048,
          timeout_seconds=180, retire_staging=True)
    def read(name):
        return gzip.decompress((raw / 'run' / (name + '.gz')).read_bytes())
    for name in ['insmod', 'controller', 'rmmod']:
        assert read(name + '.rc').strip() == b'0', read(name + '.stderr').decode()
    checks = list(csv.DictReader(io.StringIO(read('checks.csv').decode())))
    assert checks and all(row['passed'] == '1' for row in checks)
    def records(name):
        data = read(name + '.bin')
        assert len(data) == 16 * 80
        return {row[0]: row for row in struct.iter_unpack('<10Q', data)}
    initial, first, following, returned = [records(name) for name in ['initial', 'first', 'next', 'returned']]
    plain = (inputs/'opaque-offsets.json').exists()
    for i in range(16):
        if plain:
            assert first[i][2:] == (14+i, 0, i%2, 19+i, 23, 29, 31, 14+i+i%2)
            assert following[i][2:] == (21+i, 0, i%2, 19+i, 23, 29, 31, 21+i+i%2)
            assert returned[i][2:] == (22+i, 0, i%2, 19+i, 23, 29, 31, (22 if mode == 'native' else 21)+i+i%2)
            assert {initial[i][1], first[i][1], following[i][1], returned[i][1]} == {initial[i][1]}
            continue
        assert first[i][2:] == (14+i, 17, i%2, 19+i, 23, 29, 31, 31+i+i%2)
        assert following[i][2:] == (21+i, 23, i%2, 19+i, 23, 29, 31, 44+i+i%2)
        assert returned[i][2] == 22+i
        assert {initial[i][1], first[i][1], following[i][1], returned[i][1]} == {initial[i][1]}
        if mode == 'native':
            assert returned[i][3] == 0 and returned[i][-1] == 22+i+i%2
    assert not read('empty.bin')
    if mode == 'native':
        assert read('initial.bin') == read('refused.bin')
        assert {'native_type', 'native_tier', 'entry_link', 'entry_update',
                'entry_detach', 'no_reinitialization', 'destroyed_population'} <= {r['check'] for r in checks}
    if (inputs/'offsets.json').exists():
        for stage, expected in [('initial', (23, 17, 51, 55)), ('first', (71, 161, 147, 151)),
                                ('next', (103, 257, 211, 215)), ('returned', (119, 257, 243, 247))]:
            assert struct.unpack('<4Q', read('shared-'+stage+'.bin')) == expected
    elif (inputs/'mixed.json').exists():
        for stage, expected in [('initial', (23, 17)), ('first', (71, 161)),
                                ('next', (103, 257)), ('returned', (119, 257))]:
            assert struct.unpack('<2Q', read('shared-'+stage+'.bin')) == expected
