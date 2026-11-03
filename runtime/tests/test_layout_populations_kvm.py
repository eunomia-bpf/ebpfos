"""Source storage geometry agrees with typed native addresses in KVM."""
import csv
import gzip
import io
import itertools
import json
import os
from pathlib import Path
import subprocess

import pytest
from tools.kvm_guest import guest


@pytest.mark.guest
def test_source_population_geometry(request,tmp_path):
    supplied=os.environ.get('RT_LAYOUT_POPULATION_INPUTS')
    if not supplied:pytest.skip('set RT_LAYOUT_POPULATION_INPUTS')
    inputs=Path(supplied);image=request.config.getoption('--kernel-image')
    raw=request.config.getoption('--guest-results');raw.mkdir(parents=True,exist_ok=True)
    memory=subprocess.check_output(['free','-g'],text=True);(raw/'memory.txt').write_text(memory)
    assert int(memory.splitlines()[1].split()[-1])>=6
    facts=json.loads((inputs/'populations.json').read_text())
    roots=[root for root in facts['source_flow']['storage'] if root['definition']and root['duration']=='static']
    assert roots
    files={'fixture.ko':inputs/'fixture.ko'}
    launch='''/bin/busybox ln -s busybox /bin/sh
/bin/busybox insmod /fixture.ko > /output/insmod.stdout 2> /output/insmod.stderr
rc=$?; echo "$rc" > /output/insmod.rc
if [ "$rc" != 0 ]; then exit "$rc"; fi
/bin/busybox cat /proc/layout_callback_populations > /output/populations.csv
rc=$?; echo "$rc" > /output/populations.rc
if [ "$rc" != 0 ]; then exit "$rc"; fi
/bin/busybox rmmod layout_callback_fixture > /output/rmmod.stdout 2> /output/rmmod.stderr
rc=$?; echo "$rc" > /output/rmmod.rc; exit "$rc"
'''
    (raw/'config.json').write_text(json.dumps(dict(image=str(image),source=facts,launch=launch,
        scope='symbolic source storage geometry compared to typed native addresses/values; no live heap enumeration or migration claim'),indent=2)+'\n')
    guest(tmp_path,raw,image,files,launch,'run',memory_mib=2048,timeout_seconds=180,retire_staging=True)
    def read(name):return gzip.decompress((raw/'run'/(name+'.gz')).read_bytes()).decode()
    for name in ['insmod','populations','rmmod']:assert read(name+'.rc').strip()=='0',read(name+'.stderr')
    actual=list(csv.DictReader(io.StringIO(read('populations.csv'))))
    expected=set()
    for root in roots:
        assert not root['thread_local']
        for view in root['record_views']:
            assert not view['union_alternatives']
            dimensions=view['dimensions']
            for indexes in itertools.product(*(range(d['count']) for d in dimensions)):
                bit_offset=view['offset_bits']+sum(index*d['stride_bits']for index,d in zip(indexes,dimensions))
                assert bit_offset%8==0
                expected.add((root['name'],view['type'],bit_offset//8,view['bytes'],root['bytes']))
    by_name={r['name']:r['id']for r in facts['records']}
    observed={(r['root'],by_name[r['type']],int(r['offset']),int(r['bytes']),int(r['root_bytes']))for r in actual}
    assert observed==expected
    leaves=[int(r['value'])for r in actual if r['type']=='geometry_leaf']
    assert leaves==[11,12,13,21,22,23,31,32,33,41,42,43]
