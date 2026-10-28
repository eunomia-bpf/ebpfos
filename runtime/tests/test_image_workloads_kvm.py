"""The W3 runner on a partial entry-link fixture, not a whole eBPF kernel."""
import os
from pathlib import Path

import pytest

from tools.eval.whole_image.image_workloads import run


@pytest.mark.guest
def test_image_workloads(request, tmp_path):
    supplied = os.environ.get('EBPFOS_IMAGE_LINK_INPUTS')
    if not supplied:
        pytest.skip('set EBPFOS_IMAGE_LINK_INPUTS to prepared image-link inputs')
    inputs = Path(supplied)
    config = dict(kernel_image=str(request.config.getoption('--kernel-image')),
                  loader=str(inputs/'image-link'), bundle=str(inputs/'trusted'),
                  module='entry_link_fixture', coverage='module_fixture_only',
                  files={'fixture.ko': str(inputs/'fixture.ko'), 'low-level': str(inputs/'low-level')},
                  setup=['/bin/busybox insmod /fixture.ko'], workloads=[
                      dict(name='busybox', argv=['/bin/busybox', 'sh', '-c',
                           "echo EBPFOS | /bin/busybox cat; /bin/busybox printf '3\\n1\\n2\\n' | /bin/busybox sort -n"]),
                      dict(name='syscalls', argv=['/low-level', 'syscall'], stable_csv_columns=[0, 1, 2],
                           elapsed_column=3, operations=32769, unit='ns/syscall-workload-operation'),
                      dict(name='page-faults', argv=['/low-level', 'page-fault'], stable_csv_columns=[0, 1, 2]),
                      dict(name='context-switches', argv=['/low-level', 'context-switch'], stable_csv_columns=[0, 1, 2]),
                  ])
    rows, comparisons = run(config, request.config.getoption('--guest-results'), tmp_path)
    assert all(row['matched'] for row in comparisons)
    timed = [row for row in rows if row['workload'] == 'syscalls']
    assert {row['arm'] for row in timed} == {'native', 'linked'}
    assert all(row['nanoseconds'] > 0 and row['ns_per_operation'] > 0 for row in timed)
