"""Replace original Linux-source bodies through L1 and unpadded view mappings."""
import gzip
import json
import os
from pathlib import Path
import shlex
import struct
import subprocess

import pytest

from runtime.link.image import prepare
from tools.kvm_guest import guest


@pytest.mark.function_check
@pytest.mark.guest
@pytest.mark.parametrize('mode', ['native', 'runtime-view', 'aot-entry', 'aot-view'])
def test_source_live_replace(request, tmp_path, mode):
    supplied = os.environ.get('EBPFOS_LIVEAOT_INPUTS')
    if not supplied:
        pytest.skip('set EBPFOS_LIVEAOT_INPUTS to the matched native/AOT inputs')
    inputs = Path(supplied)
    rung = json.loads((Path(__file__).resolve().parents[2]/
                      'experiments/aot/a3d/rung1/config.json').read_text())
    virtio = next(w['argv'][-1] for w in rung['workloads'] if w['name'] == 'virtio')
    output = request.config.getoption('--guest-results')/mode
    image = inputs/('aot.bzImage' if mode.startswith('aot') else 'native.bzImage')
    files = {'fixture.ko': inputs/'fixture.ko', 'image-link': inputs/'build/image-link'}
    sources = json.loads((inputs/'startup-prepared/entries.json').read_text())
    sources.append(dict(object=str(inputs/'source/hex.o'), program='__wk_load_test',
                        target='hex_to_bin', tier='auto'))
    emitted = {row['function']: row for row in json.loads((inputs/'manifest.json').read_text())}
    # Admit boot bodies too. Their source sections keep freed native text out
    # of live publication; resident entries still join the same transaction.
    entries = [{**entry, 'source_sections': [emitted[entry['target']].get('source_section', '')]}
               if entry['target'] in emitted else entry for entry in sources]
    plan = prepare(entries, tmp_path/'image')
    files.update({'image/'+p.name: p for p in plan.parent.iterdir()})
    view = mode.endswith('view')
    launch = '''set -e
address=
while read candidate kind name rest; do
 if [ "$name" = hex_to_bin ]; then address=$candidate; break; fi
done < /proc/kallsyms
test -n "$address"
/bin/busybox insmod /fixture.ko source_address=0x$address
/bin/busybox cat /proc/entry_link_source > /output/before.bin
/bin/busybox sh -c 'echo EBPFOS; /bin/busybox printf "3\\n1\\n2\\n" | /bin/busybox sort -n' > /output/before.txt
'''
    if view:
        launch += '''/bin/busybox mkdir -p /sys/fs/cgroup
/bin/busybox mount -t cgroup2 cgroup2 /sys/fs/cgroup
/bin/busybox mkdir /sys/fs/cgroup/canary
'''
    launch += '''
echo before > /output/phase
(
'''
    if view:
        launch += ' echo 0 > /sys/fs/cgroup/canary/cgroup.procs\n'
    launch += '''
 while [ ! -f /output/stop ]; do
  phase=$(/bin/busybox cat /output/phase)
  /bin/busybox cat /proc/entry_link_source >> /output/worker-$phase.bin || exit 1
  /bin/busybox touch /output/seen-$phase
 done
) &
worker=$!
while [ ! -f /output/seen-before ]; do /bin/busybox usleep 1000; done
'''
    launch += '/bin/busybox sh -ec '+shlex.quote(virtio)+' > /output/before-virtio.txt\n'
    workload = ('echo during > /output/phase; '
                'while [ ! -f /output/seen-during ]; do /bin/busybox usleep 1000; done; '
                '/bin/busybox cat /proc/entry_link_source > /output/during.bin; '
                'echo EBPFOS > /output/during.txt; '
                '/bin/busybox printf "3\\n1\\n2\\n" | /bin/busybox sort -n >> /output/during.txt')
    workload += '; /bin/busybox sh -ec '+shlex.quote(virtio)+' > /output/during-virtio.txt'
    if mode == 'native':
        launch += workload+'\n'
    else:
        selection = '--cgroup /sys/fs/cgroup/canary ' if view else ''
        launch += (f"/image-link --result /output/transaction.json {selection}/image/image.tsv -- "
                   f"/bin/busybox sh -ec {shlex.quote(workload)} > /output/owner.log 2> /output/owner.err\n")
    launch += '''/bin/busybox cat /proc/entry_link_source > /output/after.bin
/bin/busybox sh -c 'echo EBPFOS; /bin/busybox printf "3\\n1\\n2\\n" | /bin/busybox sort -n' > /output/after.txt
echo after > /output/phase
while [ ! -f /output/seen-after ]; do /bin/busybox usleep 1000; done
/bin/busybox touch /output/stop
wait "$worker"
'''
    launch += '/bin/busybox sh -ec '+shlex.quote(virtio)+' > /output/after-virtio.txt\n'
    output.mkdir(parents=True, exist_ok=True)
    (output/'launch.sh').write_text(launch)
    memory = subprocess.check_output(['free', '-g'], text=True)
    (output/'memory.txt').write_text(memory)
    assert int(memory.splitlines()[1].split()[-1]) >= 6
    guest(tmp_path/'guest', output, image, files, launch, 'run', memory_mib=2048,
          extra_qemu_args=('-cpu', 'host,pcid=off,la57=off', *rung['extra_qemu_args']), timeout_seconds=180,
          retire_staging=True)

    def read(name):
        return gzip.decompress((output/'run'/(name+'.gz')).read_bytes())

    assert read('launch.rc').strip() == b'0', read('owner.err') if mode != 'native' else b''
    expected = [int(chr(i), 16) if chr(i) in '0123456789abcdefABCDEF' else -1 for i in range(256)]
    size = 16 + 256 * 4
    before, during = read('before.bin')[:16], read('during.bin')[:16]
    worker_entries = {}
    for path in (output/'run').glob('worker-*.bin.gz'):
        worker = gzip.decompress(path.read_bytes())
        assert worker and len(worker) % size == 0
        for offset in range(0, len(worker), size):
            assert list(struct.unpack('<256i', worker[offset+16:offset+size])) == expected
        worker_entries[path.name] = {worker[offset:offset+16] for offset in range(0, len(worker), size)}
    for phase in ('before', 'during', 'after'):
        assert (during if phase == 'during' else before) in worker_entries['worker-'+phase+'.bin.gz'], (
            mode, phase, 'continuing worker did not observe this version')
        assert list(struct.unpack('<256i', read(phase+'.bin')[16:])) == expected
        assert read(phase+'.txt') == b'EBPFOS\n1\n2\n3\n'
    assert read('before.bin') == read('after.bin')
    assert read('before-virtio.txt') == read('during-virtio.txt') == read('after-virtio.txt')
    if mode == 'native':
        assert before == during
    else:
        offset = 4 if before.startswith(b'\xf3\x0f\x1e\xfa') else 0
        assert during[offset] == 0xe9 and during != before
        if mode == 'runtime-view':
            assert before[offset:offset+5] != b'\x0f\x1f\x44\x00\x00'
        receipt = json.loads(read('transaction.json'))
        for function in receipt['functions']:
            for copy in function['copies']:
                if emitted.get(function['function'], {}).get('source_section', '').startswith('.init.text'):
                    assert copy['load']['program_id'] > 0
                    assert copy['load']['publication'] is None
                    continue
                assert copy['load']['publication'] == dict(
                    mechanism='kernel_rule' if view else 'entry_link', published=True, restored=True)
