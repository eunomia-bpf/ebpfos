"""Static side fields preserve native aliases and state across a real update."""
import csv
import gzip
import io
import json
from pathlib import Path
import subprocess

import pytest
from tools.kvm_guest import case_option, guest


@pytest.mark.guest
def test_side_fields(request,tmp_path):
    supplied=case_option(request, '--inputs', type=Path)
    if not supplied:pytest.skip('add side-field inputs to --guest-config for this test')
    inputs=Path(supplied);image=request.config.getoption('--kernel-image');raw=request.config.getoption('--guest-results')
    assert image and raw
    raw.mkdir(parents=True,exist_ok=True)
    memory=subprocess.check_output(['free','-g'],text=True);(raw/'memory.txt').write_text(memory)
    assert int(memory.splitlines()[1].split()[-1])>=6
    files={name:inputs/name for name in ['controller','fixture.ko','first.o','next.o','third.o','refused.o','bad.o','operations.o']}
    launch='''/bin/busybox ln -s busybox /bin/sh
/bin/busybox insmod /fixture.ko > /output/insmod.stdout 2> /output/insmod.stderr
rc=$?; echo "$rc" > /output/insmod.rc
if [ "$rc" != 0 ]; then exit "$rc"; fi
/controller > /output/controller.stdout 2> /output/controller.stderr
rc=$?; echo "$rc" > /output/controller.rc
attempt=0
while :; do
 /bin/busybox rmmod side_fields_fixture >> /output/rmmod.stdout 2>> /output/rmmod.stderr
 module_rc=$?
 if [ "$module_rc" = 0 ] || [ "$attempt" -ge 100 ]; then break; fi
 attempt=$((attempt+1)); /bin/busybox sleep 0.1
done
echo "$module_rc" > /output/rmmod.rc
if [ "$rc" != 0 ]; then exit "$rc"; fi
exit "$module_rc"
'''
    if case_option(request, '--retained', flag=True):
        launch=launch.replace('attempt=0',
            '/bin/busybox cat /sys/module/side_fields_fixture/parameters/retained_checks > /output/retained-checks.txt\nattempt=0')
    (raw/'config.json').write_text(json.dumps(dict(image=str(image),files={k:str(v)for k,v in files.items()},launch=launch),indent=2)+'\n')
    guest(tmp_path,raw,image,files,launch,'run',memory_mib=2048,timeout_seconds=180,retire_staging=True)
    def read(name):return gzip.decompress((raw/'run'/(name+'.gz')).read_bytes()).decode()
    for name in ['insmod','controller','rmmod']:assert read(name+'.rc').strip()=='0',read(name+'.stderr')
    checks=list(csv.DictReader(io.StringIO(read('checks.csv'))))
    assert checks and all(row['passed']=='1'for row in checks)
    if case_option(request, '--pointer-read', flag=True):
        assert {'verified_type','verified_tier','shared_null_pointer','shared_nonnull_pointer'}<={row['check']for row in checks}
    if case_option(request, '--retained', flag=True):
        probes=[line for line in read('controller.stdout').splitlines() if len(line.split(','))==4]
        assert probes and int(read('retained-checks.txt'))>=len(probes)
