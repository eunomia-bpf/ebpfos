"""Normal verifier acceptance and privileged retry in one entry transaction."""
import gzip
import json
import os
from pathlib import Path
import subprocess

import pytest

from runtime.link.image import prepare
from runtime.link.pipeline import emit
from tools.kvm_guest import guest


@pytest.mark.guest
@pytest.mark.parametrize('outcome', ['success', 'failed-workload', 'failed-publication'])
def test_verifier_first_transaction(request, tmp_path, outcome):
    supplied = os.environ.get('EBPFOS_IMAGE_LINK_INPUTS')
    if not supplied:
        pytest.skip('set EBPFOS_IMAGE_LINK_INPUTS to prepared image-link fixtures')
    inputs = Path(supplied)
    source = tmp_path/'tiers.c'
    source.write_text('''
__attribute__((noinline)) long entry_target_a(long x) { return x+301; }
__attribute__((noinline)) long entry_target_b(long x) {
    if (x==0x12345678) return *(volatile long *)x;
    return x+402;
}
__attribute__((section("component/a"))) int load_a(unsigned long *ctx) { return entry_target_a(ctx[0]); }
__attribute__((section("component/b"))) int load_b(unsigned long *ctx) { return entry_target_b(ctx[0]); }
char LICENSE[] __attribute__((section("license"))) = "GPL";
''')
    obj = tmp_path/'tiers.o'
    ir = tmp_path/'tiers.bc'
    subprocess.run(['clang-18', '-target', 'bpf', '-O2', '-g', '-emit-llvm',
                    '-c', source, '-o', ir], check=True)
    emit(tmp_path, ir, obj, codegen='llc-18')
    bundle = tmp_path/'image'
    bundle.mkdir()
    (bundle/'native.json').write_text(json.dumps([dict(members=['native_only'], reason='not lowerable')]))
    prepare([dict(object=str(obj), program='load_'+name, target='entry_target_'+name,
                  tier='auto', members=['entry_target_'+name]) for name in ('a', 'b')], bundle)
    if outcome == 'failed-publication':
        # Programs still reach the verifier/JIT. The ordinary kernel entry
        # transaction then diagnoses this actual incompatible target ABI.
        rows = (bundle/'image.tsv').read_text().splitlines()
        fields = rows[1].split('\t')
        fields[2] = 'entry_bad_version'
        rows[1] = '\t'.join(fields)
        (bundle/'image.tsv').write_text('\n'.join(rows)+'\n')
    files = {'image-link': Path(os.environ['EBPFOS_TIER_LOADER']), 'fixture.ko': inputs/'fixture.ko'}
    files.update({'image/'+p.name: p for p in bundle.iterdir()})
    output = request.config.getoption('--guest-results')/outcome
    workload = '/bin/busybox cat /proc/entry_link_probe > /output/linked.txt'
    if outcome == 'failed-workload':
        workload += '; exit 7'
    launch = '''set -e
/bin/busybox insmod /fixture.ko
/bin/busybox cat /proc/entry_link_probe > /output/native.txt
set +e
''' + f"/image-link --result /output/tiers.json --module entry_link_fixture /image/image.tsv -- /bin/busybox sh -c '{workload}' > /output/owner.stdout 2> /output/owner.stderr\n" + '''echo $? > /output/owner.rc
set -e
/bin/busybox cat /proc/entry_link_probe > /output/restored.txt
'''
    guest(tmp_path/'guest', output, request.config.getoption('--kernel-image'), files,
          launch, 'tiers', memory_mib=2048, timeout_seconds=180, retire_staging=True)
    def read(name):
        return gzip.decompress((output/'tiers'/(name+'.gz')).read_bytes()).decode()
    assert read('launch.rc').strip() == '0', read('owner.stderr')
    result = json.loads(read('tiers.json'))
    if outcome == 'failed-publication':
        assert read('owner.rc').strip() != '0', read('owner.stderr')
        assert result['returncode'] != 0
        assert result['linked_entries'] == result['restored_entries'] == 0
        assert not (output/'tiers'/'linked.txt.gz').exists()
        assert read('native.txt') == read('restored.txt') == '8,11,1\n'
        for function in result['functions']:
            for copy in function['copies']:
                if 'load' in copy:
                    assert copy['load']['publication'] == dict(
                        mechanism='entry_link', published=False, restored=False)
        return
    assert result['returncode'] == (7 if outcome == 'failed-workload' else 0)
    assert result['linked_entries'] == result['restored_entries'] == 2
    assert result['loaded_programs'] == dict(verified=1, trusted=1)
    assert result['function_counts'] == dict(verified=1, trusted=1, native=1)
    functions = {row['function']: row for row in result['functions']}
    accepted = functions['entry_target_a']['copies'][0]['load']
    assert accepted['rejection'] is None and accepted['verifier_log']
    rejected = functions['entry_target_b']['copies'][0]['load']
    assert rejected['verified_error'] < 0 and rejected['rejection']
    assert read('linked.txt') == '308,411,1\n'
    assert read('native.txt') == read('restored.txt') == '8,11,1\n'
    for name in ('entry_target_a', 'entry_target_b'):
        load = functions[name]['copies'][0]['load']
        assert load['program_id'] > 0 and load['target_btf_id'] > 0
        assert load['publication'] == dict(mechanism='entry_link', published=True, restored=True)


@pytest.mark.guest
def test_empty_aot_export_is_valid_without_a_live_publication(request, tmp_path):
    supplied = os.environ.get('EBPFOS_AOT_EXPORT')
    if not supplied:
        pytest.skip('set EBPFOS_AOT_EXPORT to the production AOT exporter')
    plan = tmp_path/'image.tsv'
    plan.write_text('')
    output = request.config.getoption('--guest-results')
    guest(tmp_path/'guest', output, request.config.getoption('--kernel-image'),
          {'image_export': Path(supplied), 'image.tsv': plan},
          'set -e\n/image_export /image.tsv /output/objects\n', 'empty-export',
          memory_mib=2048, timeout_seconds=180, retire_staging=True)
    raw = output/'empty-export'
    assert gzip.decompress((raw/'launch.rc.gz').read_bytes()).strip() == b'0'
    table = gzip.decompress((raw/'objects/objects.csv.gz').read_bytes()).decode()
    assert table == 'program,index,function,tier,error,file,bytes\n'
