"""Trusted source pointer refinements keep the native value calling convention."""
import gzip
import json
import os
from pathlib import Path
import subprocess

import pytest

from runtime.link.image import prepare
from tools.kvm_guest import guest


@pytest.mark.guest
def test_trusted_source_pointer_abi(request, tmp_path):
    supplied = os.environ.get('EBPFOS_TIER_ABI_INPUTS')
    if not supplied:
        pytest.skip('set EBPFOS_TIER_ABI_INPUTS to the matching module and image-link')
    inputs = Path(supplied)
    files = {'fixture.ko': inputs/'tier_abi_fixture.ko', 'image-link': inputs/'image-link'}
    for name, extra in [('good', ''), ('bad', ', long extra')]:
        source = tmp_path/(name+'.c')
        source.write_text('''
struct tier_record { long prefix, value; };
__attribute__((noinline)) long tier_abi_target(
 struct tier_record *field __attribute__((btf_decl_tag("arg:trusted"),
                                         btf_decl_tag("arg:offset:8")))''' + extra + ''') {
 struct tier_record *record = (void *)((char *)field - 8);
 return record->prefix + record->value''' + (' + extra' if extra else '') + ''';
}
__attribute__((section("component/abi"))) int load(unsigned long *ctx) {
 return tier_abi_target((void *)ctx[0]''' + (', ctx[1]' if extra else '') + ''');
}
char LICENSE[] __attribute__((section("license"))) = "GPL";
''')
        obj = tmp_path/(name+'.o')
        subprocess.run(['clang-18', '-target', 'bpf', '-O2', '-g', '-fstack-size-section',
                        '-c', source, '-o', obj], check=True)
        bundle = tmp_path/name
        prepare([dict(object=str(obj), program='load', target='tier_abi_target',
                      tier='auto', members=['tier_abi_target'])], bundle)
        files.update({name+'/'+p.name: p for p in bundle.iterdir() if p.is_file()})
    launch = '''set -e
/bin/busybox insmod /fixture.ko
/bin/busybox cat /proc/tier_abi_probe > /output/native.txt
set +e
/image-link --result /output/bad.json --module tier_abi_fixture /bad/image.tsv -- /bin/busybox true > /output/bad.stdout 2> /output/bad.stderr
echo $? > /output/bad.rc
set -e
/image-link --result /output/good.json --module tier_abi_fixture /good/image.tsv -- /bin/busybox sh -c '/bin/busybox cat /proc/tier_abi_probe > /output/linked.txt' > /output/good.stdout 2> /output/good.stderr
/bin/busybox cat /proc/tier_abi_probe > /output/restored.txt
'''
    output = request.config.getoption('--guest-results')
    guest(tmp_path/'guest', output, request.config.getoption('--kernel-image'), files,
          launch, 'tier-abi', memory_mib=2048, timeout_seconds=180, retire_staging=True)

    def read(name):
        return gzip.decompress((output/'tier-abi'/(name+'.gz')).read_bytes()).decode()

    assert read('launch.rc').strip() == '0', read('good.stderr')
    bad = json.loads(read('bad.json'))
    assert read('bad.rc').strip() == '1'
    assert bad['returncode'] == -91 and bad['linked_entries'] == bad['restored_entries'] == 0
    good = json.loads(read('good.json'))
    assert good['returncode'] == 0 and good['linked_entries'] == good['restored_entries'] == 1
    assert good['loaded_programs'] == dict(verified=0, trusted=1)
    load = good['functions'][0]['copies'][0]['load']
    assert load['verified_error'] < 0 and load['rejection']
    assert read('native.txt') == read('linked.txt') == read('restored.txt') == '27\n'
