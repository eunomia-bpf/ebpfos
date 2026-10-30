"""Source-derived callback users publish together, preserving an unrelated type."""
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
@pytest.mark.parametrize('oracle', [True, False])
def test_layout_callback_publication(request, tmp_path, oracle):
    supplied=os.environ.get('RT_LAYOUT_CALLBACK_INPUTS')
    if not supplied:
        pytest.skip('set RT_LAYOUT_CALLBACK_INPUTS')
    inputs=Path(supplied);image=request.config.getoption('--kernel-image')
    raw=request.config.getoption('--guest-results')/('oracle' if oracle else 'link')
    raw.mkdir(parents=True,exist_ok=True)
    memory=subprocess.check_output(['free','-g'],text=True);(raw/'memory.txt').write_text(memory)
    assert int(memory.splitlines()[1].split()[-1])>=6
    plan=json.loads((inputs/'plan.json').read_text())
    files={name:inputs/name for name in ['controller','fixture.ko','targets.txt']}
    files.update({name+'.o':inputs/(name+'.o') for name in plan['targets']})
    launch='''/bin/busybox ln -s busybox /bin/sh
/bin/busybox insmod /fixture.ko > /output/insmod.stdout 2> /output/insmod.stderr
rc=$?; echo "$rc" > /output/insmod.rc
if [ "$rc" != 0 ]; then exit "$rc"; fi
/controller @MODE@ > /output/controller.stdout 2> /output/controller.stderr
rc=$?; echo "$rc" > /output/controller.rc
if [ "$rc" != 0 ]; then exit "$rc"; fi
attempt=0
while :; do
 /bin/busybox rmmod layout_callback_fixture > /output/rmmod.stdout 2> /output/rmmod.stderr
 rc=$?
 if [ "$rc" = 0 ] || [ "$attempt" = 100 ]; then break; fi
 attempt=$((attempt+1)); /bin/busybox sleep 0.1
done
echo "$rc" > /output/rmmod.rc; exit "$rc"
'''.replace('@MODE@','--oracle' if oracle else '')
    (raw/'config.json').write_text(json.dumps(dict(image=str(image),publication=plan,
        launch=launch,scope='Native callback source users through L1; fixture allocation/free; no layout migration or verified eBPF admission claim'),indent=2)+'\n')
    guest(tmp_path,raw,image,files,launch,'run',memory_mib=2048,timeout_seconds=180,retire_staging=True)
    def read(name):
        return gzip.decompress((raw/'run'/(name+'.gz')).read_bytes()).decode()
    for name in ['insmod','controller','rmmod']:
        assert read(name+'.rc').strip()=='0',read(name+'.stderr')
    rows=list(csv.DictReader(io.StringIO(read('checks.csv'))))
    assert rows and all(row['passed']=='1' for row in rows)
    assert any(row['check']=='unrelated_callback_b' for row in rows)
    if not oracle:
        assert {'source_publication','detach'} <= {row['check'] for row in rows}
