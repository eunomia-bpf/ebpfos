"""Generated BPF table objects bind one method and retain existing objects."""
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
@pytest.mark.parametrize('mode', ['objects', 'table', 'mapping'])
def test_generated_operations(request,tmp_path,mode):
    variable='RT_GENERATED_OPERATIONS_INPUTS' if mode=='objects' else 'RT_TABLE_ONLY_OPERATIONS_INPUTS'
    supplied=os.environ.get(variable)
    if not supplied:pytest.skip('set '+variable)
    inputs=Path(supplied);image=request.config.getoption('--kernel-image');raw=request.config.getoption('--guest-results')
    assert image and raw
    if mode!='objects':raw=raw/mode
    raw.mkdir(parents=True,exist_ok=True)
    memory=subprocess.check_output(['free','-g'],text=True);(raw/'memory.txt').write_text(memory)
    assert int(memory.splitlines()[1].split()[-1])>=6
    files={name:inputs/source for name,source in dict(controller='controller',
        **{'fixture.ko':'fixture.ko','first.o':'v_ops_step-330.o','next.o':'v_ops_step-3330.o','other.o':'v_ops_other-330.o'}).items()}
    if mode=='objects':files['bpftool']=inputs/'bpftool'
    launch='''/bin/busybox ln -s busybox /bin/sh
/bin/busybox mkdir -p /sys/fs/bpf /sys/fs/cgroup
/bin/busybox insmod /fixture.ko > /output/insmod.stdout 2> /output/insmod.stderr
rc=$?
echo "$rc" > /output/insmod.rc
if [ "$rc" != 0 ]; then exit "$rc"; fi
 /controller @MODE@ > /output/controller.stdout 2> /output/controller.stderr
rc=$?
echo "$rc" > /output/controller.rc
attempt=0
while :; do
 /bin/busybox rmmod operations_entry_fixture >> /output/rmmod.stdout 2>> /output/rmmod.stderr
 module_rc=$?
 if [ "$module_rc" = 0 ] || [ "$attempt" -ge 100 ]; then break; fi
 attempt=$((attempt+1))
 /bin/busybox sleep 0.1
done
echo "$module_rc" > /output/rmmod.rc
if [ "$rc" != 0 ]; then exit "$rc"; fi
exit "$module_rc"
'''.replace('@MODE@', {'objects':'','table':'--table-entry','mapping':'--mapping-entry'}[mode])
    (raw/'config.json').write_text(json.dumps(dict(image=str(image),files={k:str(v)for k,v in files.items()},launch=launch),indent=2)+'\n')
    guest(tmp_path,raw,image,files,launch,'run',memory_mib=2048,timeout_seconds=180,retire_staging=True)
    def read(name):return gzip.decompress((raw/'run'/(name+'.gz')).read_bytes()).decode()
    for name in ['insmod','controller','rmmod']:assert read(name+'.rc').strip()=='0',read(name+'.stderr')
    checks=list(csv.DictReader(io.StringIO(read('checks.csv'))));assert checks and all(c['passed']=='1'for c in checks)
    if mode!='objects':
        names={c['check'] for c in checks}
        assert {'original_has_no_entry','selected_table_only','restored_table_only'}<=names
        assert ('no_text_targets' if mode=='table' else 'original_table_address') in names
        return
    maps=[m for m in json.loads(read('map.json'))if m['type']=='operations']
    assert len(maps)==3 and all(m['operations_type_id']and m['original_variable_btf_id']for m in maps)
    links=[l for l in json.loads(read('link.json'))if l['type']=='entry']
    assert len(links)==1 and len(links[0]['operations_ids'])==1
