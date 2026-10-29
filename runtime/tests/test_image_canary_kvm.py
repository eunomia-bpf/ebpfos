"""A canary child uses the cgroup link; its peer keeps native syscalls."""
import gzip
import os
from pathlib import Path

import pytest

from tools.kvm_guest import guest


@pytest.mark.guest
def test_image_canary(request, tmp_path):
    supplied = os.environ.get('EBPFOS_IMAGE_LINK_INPUTS')
    if not supplied:
        pytest.skip('set EBPFOS_IMAGE_LINK_INPUTS to prepared image-link inputs')
    inputs = Path(supplied)
    files = {'image-link': inputs/'image-link', 'probe': inputs/'canary-probe'}
    for path in (inputs/'canary').iterdir():
        files['image/'+path.name] = path
    source_probe = (inputs/'source-probe').is_file()
    if source_probe:
        files['source-probe'] = inputs/'source-probe'
    source_before = '/source-probe page-fault > /output/source-before.txt' if source_probe else ''
    source_canary = '/source-probe page-fault > /output/source-canary.txt || exit 2; ' if source_probe else ''
    source_restored = "(/bin/busybox sh -c 'echo 0 > /sys/fs/cgroup/canary/cgroup.procs; exec /source-probe page-fault') > /output/source-restored.txt" if source_probe else ''
    launch = f'''set -e
/bin/busybox ln -s busybox /bin/sh
/bin/busybox mkdir -p /sys/fs/cgroup
/bin/busybox mount -t cgroup2 none /sys/fs/cgroup
/bin/busybox mkdir /sys/fs/cgroup/canary
/probe native > /output/native-before.txt
{source_before}
/image-link --cgroup /sys/fs/cgroup/canary /image/image.tsv -- /bin/busybox sh -c '/probe canary > /output/canary.txt || exit 2; {source_canary}/bin/busybox touch /output/ready; while [ ! -f /output/release ]; do /bin/busybox usleep 10000; done; exit 7' > /output/owner.stdout 2> /output/owner.stderr &
owner=$!
attempt=0
while [ ! -f /output/ready ]; do
 attempt=$((attempt+1))
 if [ "$attempt" -ge 200 ]; then exit 1; fi
 /bin/busybox usleep 50000
done
/probe native > /output/native-during.txt
/bin/busybox touch /output/release
set +e
wait "$owner"
echo $? > /output/owner.rc
set -e
/probe native > /output/native-after.txt
(/bin/busybox sh -c 'echo 0 > /sys/fs/cgroup/canary/cgroup.procs; exec /probe native') > /output/canary-restored.txt
{source_restored}
'''
    global_bundle = os.environ.get('EBPFOS_IMAGE_GLOBAL_BUNDLE')
    if global_bundle:
        global_bundle = Path(global_bundle)
        for path in global_bundle.iterdir():
            if path.is_file():
                files['global-image/'+path.name] = path
        script = tmp_path/'canary-workload.sh'
        script.write_text(launch)
        files['canary-workload.sh'] = script
        after = '/source-probe page-fault > /output/source-native-after.txt || status=$?' if source_probe else ''
        launch = f'''set +e
/image-link /global-image/image.tsv -- /bin/busybox sh /canary-workload.sh > /output/global-owner.stdout 2> /output/global-owner.stderr
status=$?
echo "$status" > /output/global-owner.rc
if [ "$status" -eq 0 ]; then {after or ':'}; fi
exit "$status"
'''
    output = request.config.getoption('--guest-results')
    output.mkdir(parents=True, exist_ok=True)
    guest(tmp_path, output, request.config.getoption('--kernel-image'), files, launch,
          'canary', memory_mib=12288 if global_bundle else 2048,
          timeout_seconds=600 if global_bundle else 180, retire_staging=True)

    def read(name):
        return gzip.decompress((output/'canary'/(name+'.gz')).read_bytes()).decode()

    if global_bundle:
        assert read('global-owner.rc').strip() == '0', read('global-owner.stderr')
    assert read('launch.rc').strip() == '0', read('owner.stderr')
    assert read('owner.rc').strip() == '7'
    assert read('canary.txt') == '63001,63002\n'
    assert read('native-before.txt') == read('native-during.txt') == read('native-after.txt') == read('canary-restored.txt')
    canary_count = len((inputs/'canary/image.tsv').read_text().splitlines())
    assert f'linked\t{canary_count}\n' in read('owner.stdout')
    assert f'restored\t{canary_count}\n' in read('owner.stdout')
    if source_probe:
        names = ['source-before.txt', 'source-canary.txt', 'source-restored.txt']
        if global_bundle:
            names.append('source-native-after.txt')
        results = [read(name).strip().split(',')[:3] for name in names]
        assert all(result == results[0] for result in results)
    if global_bundle:
        count = len((global_bundle/'image.tsv').read_text().splitlines())
        assert f'linked\t{count}\n' in read('global-owner.stdout')
        assert f'restored\t{count}\n' in read('global-owner.stdout')
