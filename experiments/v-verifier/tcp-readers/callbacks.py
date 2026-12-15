# SPDX-License-Identifier: GPL-2.0-only
"""Check retained TCP entry contracts and execute Reno growth and recovery."""
import csv
import gzip
import json
import struct
import subprocess
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import pytest
from elftools.elf.elffile import ELFFile

from runtime.tests.fixtures.safety_policy import check_publications, ordinary_entries, run_contracts
from tools.kvm_guest import guest

CASES = json.loads(Path(__file__).with_name('config.json').read_text())
SECOND = {'set_state': '__u8', 'pkts_acked': 'const struct ack_sample *'}


@pytest.mark.guest
def test_tcp_callbacks(request, tmp_path):
    tree = request.config.getoption('--runtime-tree')
    if not tree:
        pytest.skip('provide --runtime-tree with prepared TCP inputs')
    prepared = tree / 'inputs/prepared'
    providers = json.loads((prepared / 'source-providers.json').read_text())['units']
    makefile = Path(__file__).with_name('Makefile')

    def build(name, variant='reader'):
        slot, result = CASES[name]['slot'], CASES[name]['result']
        unit = providers[name][0]
        out = tmp_path / name / variant
        args = ['make', '-f', makefile, f'tree={tree}', f'provider={unit}', f'out={out}',
                f'slot={slot}', f'body={name}', f'result={result}']
        if slot in SECOND:
            args.append(f'second={SECOND[slot]}')
        if variant == 'reno':
            bodies = ('tcp_reno_undo_cwnd', 'tcp_reno_cong_avoid', 'tcp_slow_start', 'tcp_cong_avoid_ai')
            args.append('reno=' + ' '.join(providers[fn][0] for fn in bodies))
        subprocess.run(args, check=True)
        obj = out / f'tcp-{variant}.o'
        with obj.open('rb') as stream:
            elf = ELFFile(stream)
            code = elf.get_section_by_name('struct_ops').data()
            payload = elf.get_section_by_name('.bpf.native')
            native_size = payload.data_size if payload else 0
            if variant == 'reno':
                symbols = elf.get_section_by_name('.symtab')
                hold, = symbols.get_symbol_by_name('hold_window')
                assert hold['st_size'] == 8
                start = hold['st_value']
                assert code[start:start + 8] == struct.pack('<BBhi', 0x95, 0, 0, 0)
        insns = list(struct.iter_unpack('<BBhi', code))
        # Both two-argument methods can return before reading the socket.
        op, regs, off, imm = insns[0]
        assert (op, regs >> 4, off, imm) == (0x79, 1, 8 if slot in SECOND else 0, 0), name
        calls = [(regs >> 4, imm) for op, regs, _, imm in insns if op == 0x85]
        if variant == 'reno':
            # Four resumable warnings, each a BPF_PSEUDO_NATIVE_SEQ reference.
            assert len(calls) == len(set(calls)) == 4
            assert all(kind == 5 and 0 <= pos < native_size for kind, pos in calls)
        elif slot == 'pkts_acked':
            # Two pairs of per-CPU accounting operations.
            assert not native_size and len(calls) == 4 and calls[:2] == calls[2:]
            assert all(kind == 4 for kind, _ in calls)
        else:
            assert not calls and not native_size, name
        return obj, code

    with ThreadPoolExecutor(max_workers=len(CASES) + 1) as pool:
        full = pool.submit(build, 'tcp_reno_ssthresh', 'reno')
        singles = dict(zip(CASES, pool.map(build, CASES), strict=True))
        reno, full_code = full.result()
    # Both tables share the original readers within the same object.
    readers = singles['tcp_reno_ssthresh'][1] + singles['tcp_reno_undo_cwnd'][1]
    assert full_code.startswith(readers)
    objects = {f'{name}.o': obj for name, (obj, _) in singles.items()}
    cases = {}
    for name, case in CASES.items():
        reason = None
        if 'write' in case:
            off, size = case['write']
            reason = f'write to non-allowlisted shared field off={off} size={size}'
        cases[name] = ([], reason)
    livepatch = {name: case['livepatch'] for name, case in CASES.items() if 'livepatch' in case}
    entries = {name: obj.with_name('bound.tmp.o') for name, (obj, _) in singles.items()}
    setup = ordinary_entries(tmp_path, objects, entries)
    profiles = run_contracts(request, tmp_path, 'tcp-readers', objects, cases,
                             sleepable=False, livepatch_refusals=livepatch, setup=setup)
    output = request.config.getoption('--guest-results') / 'tcp-readers'
    check_publications(output / 'loads', CASES)
    for policy, records in profiles.items():
        for name, (_, log) in records.items():
            slot = CASES[name]['slot']
            assert f"func '{slot}' arg0 has btf_id " in log, (policy, name, log[-1000:])
            assert '=trusted_ptr_tcp_sock(' in log, (policy, name, log[-1000:])
            if slot == 'pkts_acked':
                assert '=trusted_ptr_ack_sample(' in log
                if policy == 'livepatch':
                    assert '=untrusted_ptr_or_null_net(' in log

    files = {'reno.o': reno, 'run': reno.with_name('tcp-recovery')}
    launch = """set -e
/bin/busybox ip link set lo up
/run recovery > /output/safe.csv 2> /output/safe.log
/run livepatch > /output/livepatch.csv 2> /output/livepatch.log
"""
    guest(tmp_path / 'live', output, request.config.getoption('--kernel-image').resolve(),
          files, launch, 'recovery', memory_mib=2048, retire_staging=True)
    raw = output / 'recovery'
    if gzip.decompress((raw / 'launch.rc.gz').read_bytes()).strip() != b'0':
        pytest.fail('\n'.join(gzip.decompress(log.read_bytes()).decode()[-1000:]
                              for log in raw.glob('*.log.gz')))
    rejection = gzip.decompress((raw / 'safe.log.gz').read_bytes())
    assert b"prog 'grow_window': failed to load" in rejection, rejection
    for policy in ('safe', 'livepatch'):
        with gzip.open(raw / f'{policy}.csv.gz', 'rt') as stream:
            stats = list(csv.DictReader(stream))
        method = 'hold_window' if policy == 'safe' else 'grow_window'
        assert {row['name'] for row in stats} == {'read_socket', 'undo_window', method}
        for name in ('read_socket', 'undo_window', method):
            rows = [row for row in stats if row['name'] == name]
            assert len({row['id'] for row in rows}) == 1, rows
            if policy == 'safe':
                before, after = rows[3:5]
                assert before['phase'] == 'loss' and {**before, 'phase': 'refused'} == after, rows
            if name == method:
                continue
            expected = [('attached', 0), ('native', 0), ('clean', 0)]
            if policy == 'safe':
                runs = 1 if name == 'read_socket' else 0
                expected += [('loss', runs), ('refused', runs)]
            expected += [('recovery', 1), ('recovery', 2), ('recovery', 3), ('detached', 3)]
            assert [(row['phase'], int(row['runs'])) for row in rows] == expected, rows
        growth = {row['phase']: int(row['runs']) for row in stats if row['name'] == method}
        assert growth['native'] == 0 < growth['clean'], policy
