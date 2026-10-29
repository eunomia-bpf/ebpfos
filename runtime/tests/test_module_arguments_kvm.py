"""Module type contracts retain namespaces and hold the type provider alive."""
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
def test_module_arguments(request,tmp_path):
    supplied=os.environ.get('RT_MODULE_ARGUMENT_INPUTS')
    if not supplied:pytest.skip('set RT_MODULE_ARGUMENT_INPUTS')
    inputs=Path(supplied);raw=request.config.getoption('--guest-results');image=request.config.getoption('--kernel-image')
    assert raw and image
    raw.mkdir(parents=True,exist_ok=True)
    memory=subprocess.check_output(['free','-g'],text=True);(raw/'memory.txt').write_text(memory)
    assert int(memory.splitlines()[1].split()[-1])>=6
    files={name:inputs/name for name in ['fixture.ko','module-arguments.o','module-wrong.o']}
    files['controller']=inputs/'module-controller'
    launch='''/bin/busybox ln -s busybox /bin/sh
/bin/busybox insmod /fixture.ko > /output/insmod.stdout 2> /output/insmod.stderr
rc=$?; echo "$rc" > /output/insmod.rc
if [ "$rc" != 0 ]; then exit "$rc"; fi
/controller > /output/controller.stdout 2> /output/controller.stderr
rc=$?; echo "$rc" > /output/controller.rc
exit "$rc"
'''
    (raw/'config.json').write_text(json.dumps(dict(image=str(image),files={k:str(v)for k,v in files.items()},launch=launch,
        scope='global trusted module pointer contracts and wrong-pointee refusal; executed nullable NULL branch and A fault-handled reads; syscall program has no attachment to the type provider'),indent=2)+'\n')
    guest(tmp_path,raw,image,files,launch,'run',memory_mib=2048,timeout_seconds=180,retire_staging=True)
    def read(name):return gzip.decompress((raw/'run'/(name+'.gz')).read_bytes()).decode()
    for name in ['insmod','controller']:assert read(name+'.rc').strip()=='0',read(name+'.stderr')
    rows=list(csv.DictReader(io.StringIO(read('module-checks.csv'))));assert rows and all(row['passed']=='1'for row in rows)
    assert {'different_module_type_refused','failed_load_releases_module','module_arguments_load',
            'program_holds_type_module','syscall_run','program_close_releases_module'}<={r['check']for r in rows}
