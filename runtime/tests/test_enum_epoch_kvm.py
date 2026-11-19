"""BTF enum conversions execute in entry-link epochs, with a separate Native oracle."""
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
@pytest.mark.parametrize('mode',['oracle','native','verified'])
def test_enum_epoch(request,tmp_path,mode):
    supplied=case_option(request, '--inputs', type=Path)
    if not supplied:pytest.skip('add enum-epoch inputs to --guest-config for this test')
    inputs=Path(supplied);image=request.config.getoption('--kernel-image');raw=request.config.getoption('--guest-results')
    assert image and raw
    raw=raw/mode;raw.mkdir(parents=True,exist_ok=True)
    memory=subprocess.check_output(['free','-g'],text=True);(raw/'memory.txt').write_text(memory)
    assert int(memory.splitlines()[1].split()[-1])>=6
    files={name:inputs/name for name in ['controller','fixture.ko','forward.o','reverse.o']}
    launch='''/bin/busybox ln -s busybox /bin/sh
/bin/busybox insmod /fixture.ko > /output/insmod.stdout 2> /output/insmod.stderr
rc=$?; echo "$rc" > /output/insmod.rc
if [ "$rc" != 0 ]; then exit "$rc"; fi
/controller @MODE@ > /output/controller.stdout 2> /output/controller.stderr
rc=$?; echo "$rc" > /output/controller.rc
if [ "$rc" != 0 ]; then exit "$rc"; fi
attempt=0
while :; do
 /bin/busybox rmmod enum_epoch_fixture > /output/rmmod.stdout 2> /output/rmmod.stderr
 module_rc=$?
 if [ "$module_rc" = 0 ] || [ "$attempt" -ge 100 ]; then break; fi
 attempt=$((attempt+1)); /bin/busybox sleep 0.1
done
echo "$module_rc" > /output/rmmod.rc
exit "$module_rc"
'''.replace('@MODE@',''if mode=='verified'else'--'+mode)
    (raw/'config.json').write_text(json.dumps(dict(image=str(image),files={k:str(v)for k,v in files.items()},launch=launch,
        scope='six private diagnostic objects; Native ordinary versions and snapshot/commit/restore; generated conversion verified only on verified arm'),indent=2)+'\n')
    guest(tmp_path,raw,image,files,launch,'run',memory_mib=2048,timeout_seconds=180,retire_staging=True)
    def read(name):return gzip.decompress((raw/'run'/(name+'.gz')).read_bytes())
    for name in ['insmod','controller','rmmod']:assert read(name+'.rc').strip()==b'0',read(name+'.stderr').decode()
    checks=list(csv.DictReader(io.StringIO(read('checks.csv').decode())))
    assert checks and all(row['passed']=='1'for row in checks)
    names={row['check']for row in checks}
    if mode!='oracle':assert {'unknown_old_refused','unknown_new_refused','partial_commit_rollback','reverse_current','detach_current'}<=names
    if mode=='verified':assert {'callback_tier','no_native_conversion'}<=names
    old=[-1,7,23];expected=b''.join(struct.pack('<iIQ',old[(i+2)%3],17+i,0)for i in range(6))
    assert read('final.bin')==expected
    if case_option(request, '--meaning', flag=True):
        layout=json.loads((inputs/'layout.json').read_text())
        assert layout['old_type']==layout['new_type']=='v_enum_state'
        assert layout['from']==layout['to']and layout['old_size']==layout['new_size']==16
        receipt=json.loads((inputs/'layout-update.json').read_text())
        assert receipt['strategy']=='epoch'
        assert all(t['layout_strategy']=='unchanged'and t['old_version']==t['new_version']
                   for v in receipt['versions']for t in v['types'])
        if mode!='oracle':
            forward=b''.join(struct.pack('<iIQ',[23,-1,7][i%3],10+i,0)for i in range(6))
            assert read('forward.bin')==forward
            assert read('forward.bin')!=read('repaired-old.bin')
    if case_option(request, '--unchanged', flag=True):
        receipt=json.loads((inputs/'layout-update.json').read_text())
        holder,=[v for v in receipt['versions']if v['component']=='function:v_enum_hold']
        assert holder['types']==[]
        assert not any(a['component']=='function:v_enum_hold'for a in receipt['attempts'])
    if mode!='oracle':
        for before,after in [('invalid-old','after-invalid-old'),('before-partial','after-partial'),('invalid-new','after-invalid-new')]:
            assert read(before+'.bin')==read(after+'.bin')
