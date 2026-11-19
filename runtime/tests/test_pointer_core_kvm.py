"""Relocated record arguments use the original native pointer interface."""
import csv
import gzip
import io
import json
from pathlib import Path
import subprocess
import pytest
from tools.kvm_guest import case_option, guest


@pytest.mark.guest
@pytest.mark.parametrize('mode',['native','verified'])
def test_pointer_core(request,tmp_path,mode):
    supplied=case_option(request, '--inputs', type=Path)
    if not supplied:pytest.skip('add pointer-core inputs to --guest-config for this test')
    inputs=Path(supplied);raw=request.config.getoption('--guest-results');image=request.config.getoption('--kernel-image')
    assert raw and image
    raw=raw/mode
    raw.mkdir(parents=True,exist_ok=True)
    memory=subprocess.check_output(['free','-g'],text=True);(raw/'memory.txt').write_text(memory)
    assert int(memory.splitlines()[1].split()[-1])>=6
    files={name:inputs/name for name in ['controller','core.o']}
    files['fixture.ko']=inputs/('fixture-oracle.ko'if mode=='native'else'fixture.ko')
    launch='''/bin/busybox ln -s busybox /bin/sh
/bin/busybox mkdir -p /sys/fs/bpf
/bin/busybox insmod /fixture.ko > /output/insmod.stdout 2> /output/insmod.stderr
rc=$?; echo "$rc" > /output/insmod.rc
if [ "$rc" != 0 ]; then exit "$rc"; fi
/controller @ARGS@ > /output/controller.stdout 2> /output/controller.stderr
rc=$?; echo "$rc" > /output/controller.rc
if [ "$rc" != 0 ]; then exit "$rc"; fi
attempt=0
while :; do
 /bin/busybox rmmod pointer_core_fixture >> /output/rmmod.stdout 2>> /output/rmmod.stderr
 module_rc=$?
 if [ "$module_rc" = 0 ] || [ "$attempt" -ge 100 ]; then break; fi
 attempt=$((attempt+1)); /bin/busybox sleep 0.1
done
echo "$module_rc" > /output/rmmod.rc
exit "$module_rc"
'''
    launch=launch.replace('@ARGS@','--native'if mode=='native'else'')
    (raw/'config.json').write_text(json.dumps(dict(image=str(image),files={k:str(v)for k,v in files.items()},launch=launch),indent=2)+'\n')
    guest(tmp_path,raw,image,files,launch,'run',memory_mib=2048,timeout_seconds=180,retire_staging=True)
    def read(name):return gzip.decompress((raw/'run'/(name+'.gz')).read_bytes()).decode()
    for name in ['insmod','controller','rmmod']:assert read(name+'.rc').strip()=='0',read(name+'.stderr')
    rows=list(csv.DictReader(io.StringIO(read('checks.csv'))))
    assert rows and all(row['passed']=='1'for row in rows)
    expected={'native_oracle'}if mode=='native'else{'native','relocated','pinned','restored'}
    assert expected<={row['check']for row in rows}
    if mode=='verified'and case_option(request, '--pointer-read', flag=True):
        assert {'verified_type','verified_tier'}<={row['check']for row in rows}
