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

    def build(name, variant='reader'):
        slot, result, _ = CASES[name]
        unit = providers[name][0]
        args = ['make', '-f', makefile, f'tree={tree}', f'provider={unit}',
                f'slot={slot}', f'body={name}', f'result={result}']
        if variant != 'reader':
            args.append(f"undo={providers['tcp_reno_undo_cwnd'][0]}")
        if variant == 'reno':
            growth = ('tcp_reno_cong_avoid', 'tcp_slow_start', 'tcp_cong_avoid_ai')
            args.append('growth=' + ' '.join(providers[fn][0] for fn in growth))
        subprocess.run(args, check=True)
        obj = prepared / unit / f'tcp-{variant}.o'
        with obj.open('rb') as stream:
            elf = ELFFile(stream)
            code = elf.get_section_by_name('struct_ops').data()
            payload = elf.get_section_by_name('.bpf.native')
            native_size = payload.data_size if payload else 0
        insns = list(struct.iter_unpack('<BBhi', code))
        # The first load selects argument zero.
        op, regs, off, imm = insns[0]
        assert (op, regs >> 4, off, imm) == (0x79, 1, 0, 0), name
        calls = [(regs >> 4, imm) for op, regs, _, imm in insns if op == 0x85]
        if variant == 'reno':
            # Four resumable warnings, each a BPF_PSEUDO_NATIVE_SEQ reference.
            assert len(calls) == len(set(calls)) == 4
            assert all(kind == 5 and 0 <= pos < native_size for kind, pos in calls)
        else:
            assert not calls and not native_size, name
        return obj, code

    with ThreadPoolExecutor(max_workers=len(CASES) + 2) as pool:
        live = pool.submit(build, 'tcp_reno_ssthresh', 'recovery')
        full = pool.submit(build, 'tcp_reno_ssthresh', 'reno')
        singles = dict(zip(CASES, pool.map(build, CASES), strict=True))
        recovery, code = live.result()
        reno, full_code = full.result()
    # Only the growth slot differs between the two tables.
    readers = singles['tcp_reno_ssthresh'][1] + singles['tcp_reno_undo_cwnd'][1]
    assert full_code.startswith(readers)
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
    files = {'recovery.o': recovery, 'reno.o': reno,
             'run': Path('.build/toolchain/llvm-bpf/bin/tcp-recovery').resolve()}
    launch = """set -e
/bin/busybox ip link set lo up
/run reject 2> /output/reject.log
/run recovery > /output/safe.csv 2> /output/safe.log
/run livepatch > /output/livepatch.csv 2> /output/livepatch.log
"""
    guest(tmp_path / 'live', output, request.config.getoption('--kernel-image').resolve(),
          files, launch, 'recovery', memory_mib=2048, retire_staging=True)
    raw = output / 'recovery'
    if gzip.decompress((raw / 'launch.rc.gz').read_bytes()).strip() != b'0':
        pytest.fail('\n'.join(gzip.decompress(log.read_bytes()).decode()[-1000:]
                              for log in raw.glob('*.log.gz')))
    for policy in ('safe', 'livepatch'):
        with gzip.open(raw / f'{policy}.csv.gz', 'rt') as stream:
            stats = list(csv.DictReader(stream))
        for name in ('read_socket', 'undo_window'):
            counts = [(row['phase'], int(row['runs'])) for row in stats if row['name'] == name]
            assert counts == [('attached', 0), ('native', 0), ('clean', 0),
                              ('recovery', 1), ('recovery', 2), ('recovery', 3),
                              ('detached', 3)], (policy, name, counts)
        growth = {row['phase']: int(row['runs']) for row in stats if row['name'] == 'grow_window'}
        assert growth['native'] == 0 < growth['clean'], policy
