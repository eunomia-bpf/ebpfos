"""A discovered component replaces its unpatchable internal chain together."""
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
def test_private_callback_holders(request, tmp_path):
    supplied = os.environ.get('RT_MINIMAL_HOLDERS_INPUTS')
    if not supplied:
        pytest.skip('set RT_MINIMAL_HOLDERS_INPUTS to the reader and source/native inputs')
    inputs = Path(supplied)
    image = request.config.getoption('--kernel-image')
    raw = request.config.getoption('--guest-results')
    assert image and raw
    files = {name: inputs/name for name in ('reader', 'source.bc', 'native')}
    guest(tmp_path, raw, image, files,
          '/native\necho "$?" > /output/native.rc\n'
          '/reader /source.bc /native --components > /output/components.json 2> /output/reader.stderr\n'
          'echo "$?" > /output/reader.rc\n', 'holders', memory_mib=2048,
          extra_qemu_args=('-cpu', 'host,pcid=off,la57=off'),
          timeout_seconds=180, retire_staging=True, require_tsc=False)

    def read(name):
        return gzip.decompress((raw/'holders'/(name+'.gz')).read_bytes())

    assert read('native.rc').strip() == b'0'
    assert read('reader.rc').strip() == b'0', read('reader.stderr')
    components = json.loads(read('components.json'))['components']
    by_root = {c['root_function']: c for c in components if c['kind']=='function'}
    assert set(by_root) == {'rt_min_a', 'rt_min_b', 'rt_min_c'}
    for root in ('rt_min_a', 'rt_min_b'):
        assert set(by_root[root]['members']) == {root, 'rt_min_bridge', 'rt_min_noinstr'}
        assert by_root[root]['entry_points'] == [root]
        assert by_root[root]['entry_bindings'] == [dict(function=root,target=root)]
        assert not any(t['symbol']=='rt_min_held' for t in by_root[root]['operations_tables'])
        assert by_root[root]['replaceable']
        assert by_root[root]['open_indirect_calls']
    assert by_root['rt_min_c']['members'] == ['rt_min_c']
    storage=next(c for c in components if c['id']=='operations:rt_min_held')
    assert set(storage['private_members'])=={'rt_min_bridge','rt_min_noinstr'}
    assert storage['entry_points']==['rt_min_bridge','rt_min_noinstr']
    assert storage['entry_bindings']==[]
    assert {t['symbol'] for t in storage['operations_tables']}=={'rt_min_held'}


@pytest.mark.guest
def test_minimal_components(request, tmp_path):
    supplied = os.environ.get('RT_MINIMAL_COMPONENTS_INPUTS')
    if not supplied:
        pytest.skip('set RT_MINIMAL_COMPONENTS_INPUTS')
    inputs = Path(supplied)
    image = request.config.getoption('--kernel-image')
    raw = request.config.getoption('--guest-results')
    assert image and raw
    raw.mkdir(parents=True, exist_ok=True)
    memory = subprocess.check_output(['free','-g'],text=True)
    (raw/'memory.txt').write_text(memory)
    assert int(memory.splitlines()[1].split()[-1]) >= 6
    files = {name: inputs/source for name,source in {
        'controller':'controller','fixture.ko':'fixture.ko',
        'joined.o':'rt_min_a-1.o','changed.o':'rt_min_a-11.o','single.o':'rt_min_c-1.o'}.items()}
    launch = '''/bin/busybox ln -s busybox /bin/sh
/bin/busybox mkdir -p /sys/fs/bpf
/bin/busybox insmod /fixture.ko > /output/insmod.stdout 2> /output/insmod.stderr
rc=$?
echo "$rc" > /output/insmod.rc
if [ "$rc" != 0 ]; then exit "$rc"; fi
/controller > /output/controller.stdout 2> /output/controller.stderr
rc=$?
echo "$rc" > /output/controller.rc
attempt=0
while :; do
 /bin/busybox rmmod minimal_components_fixture >> /output/rmmod.stdout 2>> /output/rmmod.stderr
 module_rc=$?
 if [ "$module_rc" = 0 ] || [ "$attempt" -ge 100 ]; then break; fi
 attempt=$((attempt+1))
 /bin/busybox sleep 0.1
done
echo "$module_rc" > /output/rmmod.rc
if [ "$rc" != 0 ]; then exit "$rc"; fi
exit "$module_rc"
'''
    (raw/'config.json').write_text(json.dumps(dict(image=str(image), files={k:str(v) for k,v in files.items()},launch=launch),indent=2)+'\n')
    guest(tmp_path,raw,image,files,launch,'run',memory_mib=2048,timeout_seconds=180,retire_staging=True)
    def read(name):
        return gzip.decompress((raw/'run'/(name+'.gz')).read_bytes()).decode()
    for name in ['insmod','controller','rmmod']:
        assert read(name+'.rc').strip() == '0',read(name+'.stderr')
    rows = list(csv.DictReader(io.StringIO(read('checks.csv'))))
    assert rows and all(row['passed'] == '1' for row in rows)
