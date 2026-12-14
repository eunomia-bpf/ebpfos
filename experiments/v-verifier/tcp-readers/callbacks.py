# SPDX-License-Identifier: GPL-2.0-only
"""Load retained single-socket callbacks through the TCP subsystem in KVM."""
import json
import struct
import subprocess
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import pytest
from elftools.elf.elffile import ELFFile

from runtime.tests.fixtures.safety_policy import run_contracts

# Kernel slot, return type, expected safe refusal (offset, width) if any.
CASES = {
    'tcp_reno_ssthresh': ('ssthresh', '__u32', None),
    'tcp_reno_undo_cwnd': ('undo_cwnd', '__u32', None),
    'cubictcp_recalc_ssthresh': ('ssthresh', '__u32', (1252, 4)),
    'cubictcp_cwnd_event_tx_start': ('cwnd_event_tx_start', 'void', (1252, 4)),
    'cubictcp_init': ('init', 'void', (1256, 8)),
}


@pytest.mark.guest
def test_tcp_callbacks(request, tmp_path):
    tree = request.config.getoption('--runtime-tree')
    prepared = tree / 'inputs/prepared'
    providers = json.loads((prepared / 'source-providers.json').read_text())['units']
    makefile = Path(__file__).with_name('Makefile')

    def build(name):
        slot, result, _ = CASES[name]
        unit = providers[name][0]
        subprocess.run(['make', '-f', makefile, f'tree={tree}', f'provider={unit}',
                        f'slot={slot}', f'body={name}', f'result={result}'], check=True)
        obj = prepared / unit / 'tcp-reader.o'
        with obj.open('rb') as stream:
            code = ELFFile(stream).get_section_by_name('struct_ops').data()
        insns = list(struct.iter_unpack('<BBhi', code))
        # The first load selects argument zero. No helper or native calls.
        op, regs, off, imm = insns[0]
        assert (op, regs >> 4, off, imm) == (0x79, 1, 0, 0), name
        assert all(op != 0x85 for op, *_ in insns), name
        return f'{name}.o', obj

    with ThreadPoolExecutor(max_workers=len(CASES)) as pool:
        objects = dict(pool.map(build, CASES))
    cases = {}
    for name, (_, _, refusal) in CASES.items():
        reason = None
        if refusal:
            off, size = refusal
            reason = f'write to non-allowlisted shared field off={off} size={size}'
        cases[name] = ([], reason)
    profiles = run_contracts(request, tmp_path, 'tcp-readers', objects, cases, sleepable=False)
    for policy, records in profiles.items():
        for name, (_, log) in records.items():
            slot = CASES[name][0]
            assert f"func '{slot}' arg0 has btf_id " in log, (policy, name, log[-1000:])
            assert '=trusted_ptr_tcp_sock(' in log, (policy, name, log[-1000:])
