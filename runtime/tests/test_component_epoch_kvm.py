"""Owned-layout epochs through the shared component library and command."""
import csv
import gzip
import io
import json
from pathlib import Path
import subprocess

import pytest
from tools.kvm_guest import case_option, guest


@pytest.mark.guest
@pytest.mark.parametrize('mode',['oracle','api','cli'])
def test_component_epoch_commands(request,tmp_path,mode):
    supplied=case_option(request, '--inputs', type=Path)
    if not supplied:pytest.skip('add prepared epoch inputs to --guest-config for this test')
    inputs=Path(supplied);image=request.config.getoption('--kernel-image');output=request.config.getoption('--guest-results')
    assert image and image.is_file() and output
    output=output/mode;output.mkdir(parents=True,exist_ok=True)
    files={name:inputs/name for name in ['python-runtime.tar.gz','libcomponent.so','first.o','second.o','callbacks-first.o','callbacks-second.o','catalog.json.gz','owned_epoch_fixture.ko','bpftool']}
    memory=subprocess.check_output(['free','-g'],text=True);(output/'memory.txt').write_text(memory)
    assert int(memory.splitlines()[1].split()[-1])>=6
    launch='''/bin/busybox ln -s busybox /bin/sh
/bin/busybox tar -xzf /python-runtime.tar.gz -C /
/bin/busybox mkdir -p /inputs /sys/fs/bpf
/bin/busybox mount -t bpf bpf /sys/fs/bpf
for file in first.o second.o callbacks-first.o callbacks-second.o catalog.json.gz; do /bin/busybox cp "/$file" "/inputs/$file"; done
/bin/busybox insmod /owned_epoch_fixture.ko > /output/insmod.stdout 2> /output/insmod.stderr
module_rc=$?
echo "$module_rc" > /output/insmod.rc
if [ "$module_rc" != 0 ]; then exit "$module_rc"; fi
export RT_COMPONENT_LIBRARY=/libcomponent.so
export PYTHONPATH=/repo
/usr/bin/python3.12 /repo/runtime/tests/component_epoch_guest.py @MODE@ > /output/controller.stdout 2> /output/controller.stderr
controller_rc=$?
echo "$controller_rc" > /output/controller.rc
if [ "$controller_rc" != 0 ]; then exit "$controller_rc"; fi
echo 'attempt,rc' > /output/rmmod-attempts.csv
i=0
while [ "$i" -lt 100 ]; do
 /bin/busybox rmmod owned_epoch_fixture > /output/rmmod.stdout 2> /output/rmmod.stderr
 module_rc=$?
 echo "$i,$module_rc" >> /output/rmmod-attempts.csv
 if [ "$module_rc" = 0 ]; then exit 0; fi
 i=$((i+1))
 /bin/busybox sleep 0.1
done
exit "$module_rc"
'''.replace('@MODE@',mode)
    (output/'config.json').write_text(json.dumps(dict(image=str(image),files={k:str(v)for k,v in files.items()},launch=launch,cpus=4,memory_mib=2048,scope='supplied native scalar fixture; not Linux component or ownership admission'),indent=2)+'\n')
    guest(tmp_path,output,image,files,launch,'component-epoch',memory_mib=2048,timeout_seconds=180,retire_staging=True)
    def read(name):return gzip.decompress((output/'component-epoch'/(name+'.gz')).read_bytes()).decode()
    assert read('insmod.rc').strip()=='0',read('insmod.stderr')
    assert read('controller.rc').strip()=='0',read('controller.stderr')
    assert read('launch.rc').strip()=='0',read('rmmod.stderr')
    checks=list(csv.DictReader(io.StringIO(read('checks.csv'))));assert checks and all(r['passed']=='1'for r in checks)
    snapshots=list(csv.DictReader(io.StringIO(read('snapshots.csv'))));assert all(r['passed']=='1'for r in snapshots)
    stats=json.loads(read('stats.json'));assert stats['layout']==0
    if mode!='oracle':
        assert (stats['applies'],stats['undoes'])==(8,2)
        names={r['check']for r in checks}
        assert {'old_frame_refused','partial_write_undone','different_callback_objects','ordinary_update_keeps_inverse','last_close_inverse'}<=names
    unload=list(csv.DictReader(io.StringIO(read('rmmod-attempts.csv'))));assert unload[-1]['rc']=='0'
    (output/'readback.json').write_text(json.dumps(dict(checks=len(checks),snapshots=len(snapshots),objects=256,mode=mode,module_unload_attempts=len(unload),complete=True,scope='native staged scalar component fixture; no source/owned-type admission'),indent=2)+'\n')
