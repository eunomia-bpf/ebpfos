"""F8: typed mixed calls on real task, timer softirq and hard hrtimer paths."""
import csv
import gzip
import io
import json
import os
from pathlib import Path
import subprocess
import time

import pytest
from tools.kvm_guest import guest

ROOT = Path(__file__).resolve().parents[2]


@pytest.mark.guest
def test_execution_context_contracts(request, tmp_path):
    supplied = os.environ.get('EBPFOS_CONTEXT_INPUTS')
    if not supplied:
        pytest.skip('set EBPFOS_CONTEXT_INPUTS to the prepared F8 inputs')
    inputs = Path(supplied)
    image = request.config.getoption('--kernel-image')
    output = request.config.getoption('--guest-results')
    assert image and output
    output.mkdir(parents=True, exist_ok=True)
    memory = subprocess.check_output(['free', '-g'], text=True)
    (output / 'memory.txt').write_text(memory)
    assert int(memory.splitlines()[1].split()[-1]) >= 6
    files = {name: inputs / name for name in ('controller', 'fixture.ko', 'good.o', 'badref.o', 'badrcu.o', 'badcycle.o')}
    launch = '''/bin/busybox ln -s busybox /bin/sh
/bin/busybox insmod /fixture.ko > /output/insmod.stdout 2> /output/insmod.stderr
rc=$?; echo "$rc" > /output/insmod.rc
if [ "$rc" != 0 ]; then exit "$rc"; fi
/controller > /output/controller.stdout 2> /output/controller.stderr
rc=$?; echo "$rc" > /output/controller.rc
/bin/busybox dmesg > /output/dmesg
if [ "$rc" != 0 ]; then exit "$rc"; fi
attempt=0
while :; do
 /bin/busybox rmmod f8_fixture > /output/rmmod.stdout 2> /output/rmmod.stderr
 rc=$?
 if [ "$rc" = 0 ] || [ "$attempt" -ge 100 ]; then break; fi
 attempt=$((attempt + 1)); /bin/busybox sleep 0.1
done
echo "$rc" > /output/rmmod.rc
exit "$rc"
'''
    (output / 'config.json').write_text(json.dumps(dict(kernel=str(image), inputs=str(inputs),
        contexts='task; timer softirq; hard hrtimer', launch=launch.splitlines()), indent=2) + '\n')
    started, verdict = time.monotonic(), 'failed'
    try:
        guest(tmp_path, output, image, files, launch, 'run', memory_mib=2048,
              extra_qemu_args=('-cpu', 'host,pcid=off,la57=off'),
              timeout_seconds=180, retire_staging=True)

        def read(name):
            return gzip.decompress((output / 'run' / (name + '.gz')).read_bytes()).decode()

        for phase in ('insmod', 'controller', 'rmmod'):
            assert read(phase + '.rc').strip() == '0', read(phase + '.stderr')
        rows = list(csv.DictReader(io.StringIO(read('checks.csv'))))
        assert rows and all(row['passed'] == '1' for row in rows)
        assert {'real_task', 'real_softirq', 'real_hardirq', 'context_link_admitted',
                'reference_consumption_refused', 'rcu_consumption_refused', 'rcu_recreation_refused',
                'failed_admission_keeps_revision', 'original_context_restored',
                'verified_body_executed', 'native_leaf_executed',
                'reference_balance', 'irq_balance', 'rollback_original_body'} <= {row['check'] for row in rows}
        programs = list(csv.DictReader(io.StringIO(read('programs.csv'))))
        assert programs and all(row['scope_options'] == 'D' and
                                row['native_effects'] == 'source contracts' for row in programs)
        verdict = 'passed'
    finally:
        path = ROOT / 'experiments/formal-f8/results.csv'
        path.parent.mkdir(parents=True, exist_ok=True)
        exists = path.exists()
        with path.open('a') as stream:
            writer = csv.writer(stream, lineterminator='\n')
            if not exists:
                writer.writerow(['run', 'verdict', 'contexts', 'seconds', 'scope'])
            writer.writerow([str(output.relative_to(ROOT)), verdict, 'task;softirq;hardirq',
                             f'{time.monotonic() - started:.3f}',
                             'loaded eBPF versions; original Native owner and declared Native effects'])
