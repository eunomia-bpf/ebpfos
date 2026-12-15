# SPDX-License-Identifier: GPL-2.0-only
"""Publish direct and inlined x86 timestamp reads from the prepared kernel."""
import pytest

from runtime.tests.fixtures.safety_policy import check_prepared_entries
from tools.aot.elf import btf_dump


@pytest.mark.guest
def test_clock_publication(request, tmp_path):
    tree = request.config.getoption('--runtime-tree')
    if not tree:
        pytest.skip('provide --runtime-tree with prepared x86 clock bodies')
    native = tree / 'inputs/native.vmlinux'
    descriptor, = (t['id'] for t in btf_dump(native)
                   if t['kind'] == 'FUNC' and t['name'] == 'bpf_ebpfos_kop_rdtsc')
    check_prepared_entries(request, tmp_path, tree, 'clock',
                           {'rdtsc': {}, 'native_sched_clock': {}}, required_operation=descriptor)
