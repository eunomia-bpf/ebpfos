"""First-access migration has bounded one-object workspaces and Native owner lifetime."""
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
def test_object_epoch(request,tmp_path,mode):
    supplied=case_option(request, '--inputs', type=Path)
    if not supplied:pytest.skip('add object-epoch inputs to --guest-config for this test')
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
 /bin/busybox rmmod object_epoch_fixture > /output/rmmod.stdout 2> /output/rmmod.stderr
 module_rc=$?
 if [ "$module_rc" = 0 ] || [ "$attempt" -ge 100 ]; then break; fi
 attempt=$((attempt+1)); /bin/busybox sleep 0.1
done
echo "$module_rc" > /output/rmmod.rc
exit "$module_rc"
'''.replace('@MODE@',''if mode=='verified'else'--'+mode)
    (raw/'config.json').write_text(json.dumps(dict(image=str(image),files={k:str(v)for k,v in files.items()},launch=launch,
        scope='64 private pool objects, one-record callback workspace; Native owner exclusion/lifetime and ordinary bodies; no L6 binding change or automatic Linux owner admission'),indent=2)+'\n')
    guest(tmp_path,raw,image,files,launch,'run',memory_mib=2048,timeout_seconds=180,retire_staging=True)
    def read(name):return gzip.decompress((raw/'run'/(name+'.gz')).read_bytes())
    for name in ['insmod','controller','rmmod']:assert read(name+'.rc').strip()==b'0',read(name+'.stderr').decode()
    checks=list(csv.DictReader(io.StringIO(read('checks.csv').decode())))
    assert checks and all(row['passed']=='1'for row in checks)
    def records(phase):
        data=read(phase+'.bin');assert len(data)%40==0
        return {slot:dict(version=version,address=address,data=data[i+24:i+40])
            for i in range(0,len(data),40)for slot,version,address in [struct.unpack_from('<QQQ',data,i)]}
    initial=records('initial');final=records('final');assert set(initial)==set(final)==set(range(64))
    for i in range(64):
        assert initial[i]['version']==final[i]['version']==1
        assert initial[i]['address']==final[i]['address']
        assert initial[i]['data']==struct.pack('<iIQ',[-1,7,23][i%3],10+i,0)
        assert final[i]['data']==struct.pack('<iIQ',[-1,7,23][(i+1)%3],15+i,0)
    assert not read('empty.bin')
    if mode!='oracle':
        names={r['check']for r in checks}
        assert {'early_prepare_refused','early_no_prepare','repeat_no_conversion','active_refused','active_free_refused','unknown_refused',
                'partial_commit_refused','current_inverse_refused','return_all_current','new_lifetime_no_conversion'}<=names
        for before,after in [('before-early','after-early'),('before-held','after-held-refusal'),('unknown-old','after-unknown'),
                             ('before-partial','after-partial'),('wide-current','after-wide-refusal')]:
            assert read(before+'.bin')==read(after+'.bin')
        first=records('one-new');assert first[0]['version']==2
        assert first[0]['data']==struct.pack('<Qq',10,-9)
        assert all(first[i]==initial[i]for i in range(1,64))
        released=records('released');assert released[1]['version']==1
        assert released[1]['data']==struct.pack('<iIQ',23,16,0)
        current=records('returned-current');assert current[0]['data']==struct.pack('<iIQ',7,15,0)
        reused=records('new-life');assert reused[3]['address']==initial[3]['address']and reused[3]['version']==2
        assert reused[3]['data']==struct.pack('<Qq',13,-9)
        mixed=records('mixed-before-return');assert {r['version']for r in mixed.values()}=={1,2}
        for phase in ['one-new','cached-new','released','returned-current','new-life','mixed-before-return']:
            assert all(v['address']==initial[i]['address']for i,v in records(phase).items())
    if mode=='verified':assert {'callback_tier','no_native_conversion'}<={r['check']for r in checks}
