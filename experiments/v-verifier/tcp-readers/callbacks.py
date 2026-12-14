# SPDX-License-Identifier: GPL-2.0-only
"""Check retained TCP entry contracts and execute the two recovery readers."""
import csv
import gzip
import json
import struct
import subprocess
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import pytest
from elftools.elf.elffile import ELFFile

from runtime.tests.fixtures.safety_policy import run_contracts
from tools.kvm_guest import guest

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

    def build(name, recovery=False):
        slot, result, _ = CASES[name]
        unit = providers[name][0]
        args = ['make', '-f', makefile, f'tree={tree}', f'provider={unit}',
                f'slot={slot}', f'body={name}', f'result={result}']
        if recovery:
            args.append(f"undo={providers['tcp_reno_undo_cwnd'][0]}")
        subprocess.run(args, check=True)
        obj = prepared / unit / ('tcp-recovery.o' if recovery else 'tcp-reader.o')
        with obj.open('rb') as stream:
            code = ELFFile(stream).get_section_by_name('struct_ops').data()
        insns = list(struct.iter_unpack('<BBhi', code))
        # The first load selects argument zero. No helper or native calls.
        op, regs, off, imm = insns[0]
        assert (op, regs >> 4, off, imm) == (0x79, 1, 0, 0), name
        assert all(op != 0x85 for op, *_ in insns), name
        return obj, code

    with ThreadPoolExecutor(max_workers=len(CASES) + 1) as pool:
        live = pool.submit(build, 'tcp_reno_ssthresh', True)
        singles = dict(zip(CASES, pool.map(build, CASES), strict=True))
        recovery, code = live.result()
    # The live table contains both standalone readers followed by one exit.
    readers = singles['tcp_reno_ssthresh'][1] + singles['tcp_reno_undo_cwnd'][1]
    assert code == readers + struct.pack('<BBhi', 0x95, 0, 0, 0)
    objects = {f'{name}.o': obj for name, (obj, _) in singles.items()}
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

    output = request.config.getoption('--guest-results') / 'tcp-readers'
    files = {'recovery.o': recovery, 'run': Path('.build/toolchain/llvm-bpf/bin/tcp-recovery').resolve()}
    launch = ('set -e\n/bin/busybox ip link set lo up\n'
              '/run > /output/stats.csv 2> /output/driver.log\n')
    guest(tmp_path / 'live', output, request.config.getoption('--kernel-image').resolve(),
          files, launch, 'recovery', memory_mib=2048, retire_staging=True)
    raw = output / 'recovery'
    assert gzip.decompress((raw / 'launch.rc.gz').read_bytes()).strip() == b'0', (
        gzip.decompress((raw / 'driver.log.gz').read_bytes()).decode()[-1500:])
    with gzip.open(raw / 'stats.csv.gz', 'rt') as stream:
        stats = list(csv.DictReader(stream))
    for name in ('read_socket', 'undo_window'):
        counts = [(row['phase'], int(row['runs'])) for row in stats if row['name'] == name]
        assert counts == [('attached', 0), ('native', 0), ('clean', 0),
                          ('recovery', 1), ('recovery', 2), ('recovery', 3),
                          ('detached', 3)], (name, counts)
