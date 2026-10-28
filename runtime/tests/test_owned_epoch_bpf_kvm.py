"""Verified JIT epoch callbacks retain a declared native conversion boundary."""
import csv
import gzip
import io
import json
import os
from pathlib import Path
import subprocess
import struct

import pytest
from tools.kvm_guest import guest


@pytest.mark.guest
@pytest.mark.parametrize("mode",["native","verified"])
def test_owned_epoch_bpf_callbacks(request,tmp_path,mode):
    supplied=os.environ.get('RT_BPF_EPOCH_INPUTS')
    if not supplied:pytest.skip('set RT_BPF_EPOCH_INPUTS')
    inputs=Path(supplied);image=request.config.getoption('--kernel-image');raw=request.config.getoption('--guest-results')
    assert image and raw
    raw=raw/mode;raw.mkdir(parents=True,exist_ok=True)
    memory=subprocess.check_output(['free','-g'],text=True);(raw/'memory.txt').write_text(memory)
    assert int(memory.splitlines()[1].split()[-1])>=6
    conversion=os.environ.get('RT_BPF_EPOCH_CONVERSION')=='1'
    names=['fixture.ko','bpftool',*(['forward.o','reverse.o']if conversion else['callbacks.o'])]
    files={name:inputs/name for name in names}
    files['controller']=inputs/('controller-native'if mode=='native'else 'controller')
    launch='''/bin/busybox ln -s busybox /bin/sh
/bin/busybox insmod /fixture.ko > /output/insmod.stdout 2> /output/insmod.stderr
rc=$?; echo "$rc" > /output/insmod.rc
if [ "$rc" != 0 ]; then exit "$rc"; fi
/controller > /output/controller.stdout 2> /output/controller.stderr
rc=$?; echo "$rc" > /output/controller.rc
if [ "$rc" != 0 ]; then exit "$rc"; fi
attempt=0
while :; do
 /bin/busybox rmmod owned_epoch_fixture > /output/rmmod.stdout 2> /output/rmmod.stderr
 module_rc=$?
 if [ "$module_rc" = 0 ] || [ "$attempt" -ge 100 ]; then break; fi
 attempt=$((attempt+1)); /bin/busybox sleep 0.1
done
echo "$module_rc" > /output/rmmod.rc
exit "$module_rc"
'''
    (raw/'config.json').write_text(json.dumps(dict(image=str(image),files={k:str(v)for k,v in files.items()},launch=launch,
        mode=mode,conversion='verified eBPF'if conversion and mode=='verified'else 'staged native',
        scope='closed scalar population; native snapshot/commit/restore; general user discovery unfinished'),indent=2)+'\n')
    guest(tmp_path,raw,image,files,launch,'run',memory_mib=2048,timeout_seconds=180,retire_staging=True)
    def read(name):return gzip.decompress((raw/'run'/(name+'.gz')).read_bytes()).decode()
    for name in ['insmod','controller','rmmod']:assert read(name+'.rc').strip()=='0',read(name+'.stderr')
    checks=list(csv.DictReader(io.StringIO(read('owned-epoch.csv'))))
    assert checks and all(row['passed']=='1'for row in checks)
    names={row['check']for row in checks}
    assert {'old_frame_refused','partial_data_failure',
            'all_rollback_bytes','reverse_current_values','reverse_range_refused','last_close_layout',
            'migration_program_retired'}<=names
    programs=json.loads(read('epoch-programs.json'))
    assert sum(p['type']=='tracing'for p in programs)==(2 if mode=='verified'else 0)
    assert sum(p['type']=='native'for p in programs)==(7 if mode=='verified'else 9)
    if mode=='verified':assert 'verified_JIT_calls'in names
    if mode=='verified'and conversion:assert 'no_native_conversion'in names
    observations=list(csv.DictReader(io.StringIO(read('observations.csv'))))
    assert [row['sum']for row in observations]==['2560','3840','4352']
    for name,wide,a,b in [('initial',False,3,7),('after-cancellation',False,3,7),
                          ('forward',True,3,7),('new-mutated',True,8,7),
                          ('reverse-current',False,8,7),('detach-current',False,8,7),
                          ('last-close-current',False,10,7)]:
        expected=struct.pack('<QQ'if wide else '<IIQ',a,b,*([]if wide else[0]))*256
        assert gzip.decompress((raw/'run'/(name+'.bin.gz')).read_bytes())==expected,name
    assert gzip.decompress((raw/'run'/'before-range-refusal.bin.gz').read_bytes())==gzip.decompress((raw/'run'/'after-range-refusal.bin.gz').read_bytes())
