"""Distinct source-user component objects publish through one layout epoch."""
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
def test_layout_user_epoch(request,tmp_path,mode):
    supplied=case_option(request, '--inputs', type=Path)
    if not supplied:pytest.skip('add layout-user inputs to --guest-config for this test')
    inputs=Path(supplied);image=request.config.getoption('--kernel-image');raw=request.config.getoption('--guest-results')
    assert image and raw
    raw=raw/mode;raw.mkdir(parents=True,exist_ok=True)
    memory=subprocess.check_output(['free','-g'],text=True);(raw/'memory.txt').write_text(memory)
    assert int(memory.splitlines()[1].split()[-1])>=6
    files={p.name:p for p in inputs.glob('*.o')if p.name.startswith(('rt_users_','forward-','reverse-','wrong'))}
    files.update(controller=inputs/'controller',**{'fixture.ko':inputs/'fixture.ko'})
    command='/controller'+(' --native'if mode=='native'else'')
    launch='''/bin/busybox ln -s busybox /bin/sh
/bin/busybox insmod /fixture.ko > /output/insmod.stdout 2> /output/insmod.stderr
rc=$?; echo "$rc" > /output/insmod.rc
if [ "$rc" != 0 ]; then exit "$rc"; fi
@COMMAND@ > /output/controller.stdout 2> /output/controller.stderr
rc=$?; echo "$rc" > /output/controller.rc
if [ "$rc" != 0 ]; then exit "$rc"; fi
attempt=0
while :; do
 /bin/busybox rmmod type_user_fixture > /output/rmmod.stdout 2> /output/rmmod.stderr
 module_rc=$?
 if [ "$module_rc" = 0 ] || [ "$attempt" -ge 100 ]; then break; fi
 attempt=$((attempt+1)); /bin/busybox sleep 0.1
done
echo "$module_rc" > /output/rmmod.rc
exit "$module_rc"
'''.replace('@COMMAND@',command)
    (raw/'config.json').write_text(json.dumps(dict(image=str(image),files={k:str(v)for k,v in files.items()},
        launch=launch,mode=mode,publication=json.loads((inputs/'epoch-plan.json').read_text())),indent=2)+'\n')
    guest(tmp_path,raw,image,files,launch,'run',memory_mib=2048,timeout_seconds=180,retire_staging=True)
    def read(name):return gzip.decompress((raw/'run'/(name+'.gz')).read_bytes())
    for name in ['insmod','controller','rmmod']:assert read(name+'.rc').strip()==b'0',read(name+'.stderr').decode()
    checks=list(csv.DictReader(io.StringIO(read('checks.csv').decode())))
    assert checks and all(r['passed']=='1'for r in checks)
    names={r['check']for r in checks}
    assert {'duplicate_target','missing_component','same_count_wrong_target','no_wrong_migration',
        'old_frame_refused','partial_failure','reverse','detach'}<=names
    assert ('no_native_conversion'if mode=='verified'else'native_conversion_executed')in names
    catalog=inputs/'catalog.json'
    if catalog.exists()and any(c.get('private_members')for c in json.loads(catalog.read_text())['components']):
        assert {'private_member_count','private_member_native','private_member_internal'}<=names
    states=list(csv.DictReader(io.StringIO(read('states.csv').decode())))
    assert [r['phase']for r in states]==['initial','after-refusal','after-partial','forward','new-current',
        'reverse-current','before-detach','after-detach','after-last-close']
    for state in states:assert len(read(state['phase']+'.bin'))==64
    assert read('initial.bin')==read('after-refusal.bin')==read('after-partial.bin')
