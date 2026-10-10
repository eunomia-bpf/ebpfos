#!/usr/bin/env python3
"""Recompute failed selector load and recovery effects and compare every exported field with raw logs."""
import argparse
from collections import Counter
import csv
import gzip
import itertools
import json
from pathlib import Path
import re
import statistics
import struct
import tarfile


def analyze(out):
    here = Path(__file__).resolve().parent
    rows = [r for r in csv.DictReader((here / 'measurements.csv').open()) if r['run'] == out.name]
    assert not [r for r in rows if r['record'] in ('error', 'log_loss', 'log_truncation', 'build_notice', 'recovery')]
    assert [r['status'] for r in rows if r['record'] == 'exit'] == ['0']
    setups = [r for r in rows if r['record'] == 'setup']; assert len(setups) == 1
    assert all(int(setups[0][k]) == v for k, v in dict(online_cpus=4, modes=2, bases=4, selectors=4,
        trials=8, supported=1, cr4_enabled=1, mapped=1, default_type=1, clear_fs_type=5, setup_errors=0).items())
    mapped = int(setups[0]['mapped_base']); kernel_ds = int(setups[0]['kernel_ds'])
    assert mapped >> 48 == 65535 and kernel_ds != 0
    inputs = [0, 0x89abcdef, 0x0000000189abcdef, mapped]
    data = [{k: int(v) if v and re.fullmatch(r'\d+', v) else v for k, v in r.items()}
            for r in rows if r['record'] == 'case']
    assert len(data) == 512
    coverage = set()
    for r in data:
        context, mode, base_slot, sel_slot, trial = (r[k] for k in ('context', 'mode', 'base_slot', 'sel_slot', 'trial'))
        key = context, mode, base_slot, sel_slot, trial
        assert key not in coverage and r['invocation'] == 1; coverage.add(key)
        assert r['input'] == inputs[base_slot] and r['before_base'] == inputs[base_slot]
        attempted = [0, kernel_ds, kernel_ds | 3, 0xfff8][sel_slot]
        assert r['attempted_selector'] == attempted and 0xfff8 & ~7 > r['gdt_limit']
        assert r['fault'] == (sel_slot >= 2)
        if sel_slot >= 2: assert r['after_base'] == (0 if mode else inputs[base_slot])
        elif sel_slot == 1: assert r['after_base'] == 0
        assert r['changed'] == (r['after_base'] != inputs[base_slot])
        assert r['saved'] == r['msr_before'] == r['restored'] == r['msr_after']
        assert r['original_selector'] == r['before_selector'] == r['restored_selector'] == 0
        assert r['after_selector'] == (kernel_ds if sel_slot == 1 else 0)
        assert r['armed'] == r['returned'] and r['armed'] & 512 == 0
        assert r['task_cpu'] == r['cpu'] == r['cpu_after'] == 1 and r['task_pc'] == 1
        assert r['pc_after'] == r['pc'] and r['hard_after'] == r['hard']
        assert r['irq_after'] == r['irq_disabled'] and r['pf_disabled'] == r['pf_after'] == 0
        assert bool(r['hard']) == bool(r['irq_disabled']) == bool(context) and r['window_irq'] == 1
        if not context: assert r['pc'] == 1
        for k in ('value_errors', 'flag_errors', 'context_errors', 'timeout'): assert r[k] == 0
    assert coverage == set(itertools.product(range(2), range(2), range(4), range(4), range(8)))
    totals = dict(cases=512, interrupts=256, fault_cases=sum(r['fault'] for r in data), changed_cases=sum(r['changed'] for r in data), failures=0)
    results = [r for r in rows if r['record'] == 'result']; assert len(results) == 1
    assert all(int(results[0][k]) == v for k, v in totals.items())
    with tarfile.open(out / 'guest-logs.tar.gz') as archive:
        raw = archive.extractfile('kernel.log').read().decode()
    semantic = [r for r in rows if r['record'] in ('setup', 'case', 'result')]
    matches = list(re.finditer(r'PX3_FSFAULT_(SETUP|CASE|STATE|TAIL|RESULT) (.*)', raw))
    assert len(matches) == 1538
    cursor, preceding, states, tails = 0, None, 0, 0
    for match in matches:
        if match[1] in ('STATE', 'TAIL'):
            assert preceding is not None; row = preceding
            states += match[1] == 'STATE'; tails += match[1] == 'TAIL'
        else:
            row = semantic[cursor]; cursor += 1
            assert match[1].lower() == row['record']
            if match[1] == 'CASE': preceding = row
        for k, v in re.findall(r'(\w+)=([\w.-]+)', match[2]): assert row[k] == v
    assert cursor == 514 and states == tails == 512
    # Read actual emitted recovery types, rather than only the C constants.
    module = gzip.decompress((out / 'probe.ko.gz').read_bytes())
    assert module[:6] == b'\x7fELF\x02\x01'
    shoff = struct.unpack_from('<Q', module, 40)[0]
    size, count, strings_index = struct.unpack_from('<HHH', module, 58)
    sections = [struct.unpack_from('<IIQQQQIIQQ', module, shoff + i * size) for i in range(count)]
    strings_section = sections[strings_index]
    strings = module[strings_section[4]:strings_section[4] + strings_section[5]]
    table = next(s for s in sections if strings[s[0]:].split(b'\0', 1)[0] == b'__ex_table')
    recovery = module[table[4]:table[4] + table[5]]
    assert len(recovery) % 12 == 0
    emitted_types = [struct.unpack_from('<I', recovery, i + 8)[0] for i in range(0, len(recovery), 12)]
    assert emitted_types.count(1) == emitted_types.count(5) == 1
    diagnostic = [r for r in rows if r['record'] == 'audit_notice']
    if diagnostic:
        assert len(diagnostic) == 1
        assert int(diagnostic[0]['exception_records']) == len(emitted_types)
        assert int(diagnostic[0]['msr_records']) == emitted_types.count(9)
        assert b'assert len(recovery) == 24' in gzip.decompress((out / 'audit-first-failure.log.gz').read_bytes())
    (out / 'module-recovery-types.json.gz').write_bytes(gzip.compress(
        (json.dumps(dict(entries=len(emitted_types), emitted_types=emitted_types)) + '\n').encode()))
    files = list(out.glob('*.gz'))
    for path in files: gzip.decompress(path.read_bytes())
    summary = dict(run=out.name, totals=totals, csv_rows=len(rows), csv_bytes=(here / 'measurements.csv').stat().st_size,
        raw_records=len(matches), maximum_message_characters=max(len(m[0]) for m in matches),
        gzip_files_checked=len(files), task_pc_counts=dict(Counter(r['pc'] for r in data if not r['context'])),
        hard_pc_counts=dict(Counter(r['pc'] for r in data if r['context'])),
        notices=[r['notice'] for r in rows if r['record'] == 'notice'],
        guest_warnings=[line for line in raw.splitlines() if any(t in line for t in ('WARNING:', 'BUG:', 'clocksource: Watchdog'))],
        null_seg_bug=int(setups[0]['null_seg_bug']), emitted_recovery_types=emitted_types, groups={})
    by_key = {(r['context'], r['mode'], r['base_slot'], r['sel_slot'], r['trial']): r for r in data}
    differing_fault_pairs = 0
    for context, base_slot, sel_slot, trial in itertools.product(range(2), range(4), range(2, 4), range(8)):
        default = by_key[context, 0, base_slot, sel_slot, trial]
        clear = by_key[context, 1, base_slot, sel_slot, trial]
        assert default['fault'] == clear['fault'] == 1 and default['after_selector'] == clear['after_selector'] == 0
        differing_fault_pairs += default['after_base'] != clear['after_base']
    summary['fault_pairs'] = 128; summary['differing_fault_pairs'] = differing_fault_pairs
    for context, mode, sel_slot in itertools.product(range(2), range(2), range(4)):
        selected = [r for r in data if (r['context'], r['mode'], r['sel_slot']) == (context, mode, sel_slot)]
        times = [r['elapsed_ns'] for r in selected]; waits = [r['wait_ns'] for r in selected]
        summary['groups'][f'context{context}_mode{mode}_selector{sel_slot}'] = dict(cases=len(selected),
            changed=sum(r['changed'] for r in selected), faults=sum(r['fault'] for r in selected),
            after_values=sorted({r['after_base'] for r in selected}),
            operation_ns=dict(median=statistics.median(times), minimum=min(times), maximum=max(times)),
            wait_ns=dict(median=statistics.median(waits), minimum=min(waits), maximum=max(waits)))
    encoded = (json.dumps(summary, indent=2) + '\n').encode()
    (out / 'audit-summary.json.gz').write_bytes(gzip.compress(encoded)); print(encoded.decode(), end='')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(); parser.add_argument('--out', type=Path, required=True)
    analyze(parser.parse_args().out.resolve())
