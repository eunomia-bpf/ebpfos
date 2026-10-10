#!/usr/bin/env python3
"""Audit serialized status bits, restored full flags and SETO observations."""
import argparse
from collections import Counter
import csv
import gzip
import json
from pathlib import Path
import re
import statistics
import tarfile


def analyze(out):
    here = Path(__file__).resolve().parent
    with (here / 'measurements.csv').open(newline='') as stream:
        rows = [r for r in csv.DictReader(stream) if r['run'] == out.name]
    cases = [r for r in rows if r['record'] == 'case']
    results = [r for r in rows if r['record'] == 'result']
    assert len(cases) == 512 and len(results) == 1
    assert not [r for r in rows if r['record'] in ('error', 'log_loss', 'log_truncation', 'build_notice', 'recovery')]
    assert [r['status'] for r in rows if r['record'] == 'exit'] == ['0']
    setup = [r for r in rows if r['record'] == 'setup']
    assert len(setup) == 1
    assert all(int(setup[0][k]) == v for k, v in dict(
        online_cpus=4, forms=2, modes=4, flag_states=64, sahf_supported=1).items())
    data = [{k: int(v) if v and re.fullmatch(r'\d+', v) else v for k, v in r.items()} for r in cases]
    coverage, indexed = set(), {}
    for r in data:
        context, mode, slot = (r[k] for k in ('context', 'mode', 'flag_slot'))
        key = context, mode, slot
        assert key not in coverage and r['invocation'] == 1
        coverage.add(key)
        indexed[key] = r
        # Enumerate named state bits independently of the native setup loop.
        flags = dict(zip(('cf', 'pf', 'af', 'zf', 'sf', 'of'), [(slot >> bit) & 1 for bit in range(6)]))
        packed = (flags['sf'] << 7) | (flags['zf'] << 6) | (flags['af'] << 4) | (flags['pf'] << 2) | 2 | flags['cf']
        original_arithmetic = (packed & 0xd5) | (flags['of'] << 11)
        original = 0xdecafbad12340000 + [0, 0x5501, 0xaa7f, 0xff80][mode]
        saved_rax = (original & ~0xff00) | (packed << 8)
        assert r['input_rax'] == original and r['initial_arithmetic'] == original_arithmetic
        assert r['canonical_ah'] == packed and packed & 0x2a == 2
        assert r['saved0'] == r['expected_saved'] == saved_rax
        assert r['output0'] == r['expected_output0'] == saved_rax & ~255
        assert r['output1'] == r['expected_output1'] == original & ~255
        assert r['saved1'] == r['armed1']
        assert r['returned0'] == r['armed0'] & ~2048
        assert r['returned1'] == r['armed1']
        assert r['expected_partial'] == original_arithmetic & ~2048
        assert r['overflow0'] == 0 and r['overflow1'] == flags['of']
        assert (r['returned0'] ^ r['returned1']) & 0x8d5 == flags['of'] << 11
        for kind in range(2):
            assert r[f'armed{kind}'] & 0x8d5 == original_arithmetic
            assert bool(r[f'armed{kind}'] & 512) == (not context)
            assert (r[f'armed{kind}'] & ~0x8d5) == (r[f'returned{kind}'] & ~0x8d5)
            assert r[f'output{kind}'] >> 16 == original >> 16
            assert r[f'output{kind}'] & 255 == 0
        assert (r['output0'] >> 8) & 255 != (original >> 8) & 255
        assert r['output1'] & 0xff00 == original & 0xff00
        for before, after in [('cpu', 'cpu_after'), ('pc', 'pc_after'), ('hard', 'hard_after'),
                              ('irq_disabled', 'irq_after'), ('pf_disabled', 'pf_after')]:
            assert r[before] == r[after]
        assert r['task_cpu'] == r['cpu'] == 1 and r['task_pc'] == 1 and r['pf_disabled'] == 0
        assert bool(r['hard']) == bool(context) and r['irq_disabled'] == context
        assert (context and r['pc'] >= 65536) or (not context and r['pc'] == 1)
        for name in ('value_errors', 'flag_errors', 'consumer_errors', 'context_errors', 'timeout'):
            assert r[name] == 0
    assert coverage == {(c, m, s) for c in range(2) for m in range(4) for s in range(64)}
    overflow_pairs = context_pairs = 0
    for context in range(2):
        for mode in range(4):
            for slot in range(32):
                no_of, with_of = indexed[context, mode, slot], indexed[context, mode, slot + 32]
                assert no_of['saved0'] == with_of['saved0']
                assert no_of['returned0'] == with_of['returned0']
                assert no_of['returned1'] ^ with_of['returned1'] == 2048
                overflow_pairs += 1
    for mode in range(4):
        for slot in range(64):
            task, timer = indexed[0, mode, slot], indexed[1, mode, slot]
            assert task['saved0'] == timer['saved0']
            assert task['saved1'] ^ timer['saved1'] == 512
            context_pairs += 1
    totals = dict(cases=512, interrupts=sum(r['context'] for r in data),
                  overflow_losses=sum(bool((r['armed0'] ^ r['returned0']) & 2048) for r in data),
                  consumer_differences=sum(r['overflow0'] != r['overflow1'] for r in data),
                  ah_changes=sum(bool((r['output0'] ^ r['input_rax']) & 0xff00) for r in data), failures=0)
    result = {k: int(v) for k, v in results[0].items() if v and re.fullmatch(r'\d+', v)}
    assert all(result[k] == v for k, v in totals.items())
    with tarfile.open(out / 'guest-logs.tar.gz') as archive:
        raw = archive.extractfile('kernel.log').read().decode()
    semantic_rows = [r for r in rows if r['record'] in ('setup', 'case', 'result')]
    matches = list(re.finditer(r'PX3_LAHF_(SETUP|CASE|STATE|TAIL|RESULT) (.*)', raw))
    assert len(semantic_rows) == 514 and len(matches) == 1538
    cursor, preceding_case, states, tails = 0, None, 0, 0
    for match in matches:
        if match[1] in ('STATE', 'TAIL'):
            assert preceding_case is not None
            row = preceding_case
            states += match[1] == 'STATE'
            tails += match[1] == 'TAIL'
        else:
            row = semantic_rows[cursor]
            cursor += 1
            assert match[1].lower() == row['record']
            if match[1] == 'CASE':
                preceding_case = row
        for key, value in re.findall(r'(\w+)=([\w.-]+)', match[2]):
            assert row[key] == value
    assert cursor == 514 and states == tails == 512
    gzips = list(out.glob('*.gz'))
    for path in gzips:
        gzip.decompress(path.read_bytes())
    summary = dict(run=out.name, totals=totals, rows=len(rows), raw_records=len(matches),
                   serialized_byte_unique_values=len({r['canonical_ah'] for r in data}),
                   same_serialization_opposite_overflow_pairs=overflow_pairs,
                   same_serialization_different_if_pairs=context_pairs,
                   full_control_ah_preserved=sum(r['output1'] & 0xff00 == r['input_rax'] & 0xff00 for r in data),
                   full_control_rax_changes=sum(r['output1'] != r['input_rax'] for r in data),
                   gzip_files_checked=len(gzips), notices=[r['notice'] for r in rows if r['record'] == 'notice'],
                   timer_pc_counts=dict(Counter(r['pc'] for r in data if r['context'])),
                   maximum_message_characters=max(len(m[0]) for m in matches),
                   timing_ns={}, wait_ns={}, guest_warnings=[])
    for context in range(2):
        for kind in range(2):
            timings = [r[f'elapsed{kind}'] for r in data if r['context'] == context]
            summary['timing_ns'][f'context{context}_kind{kind}'] = dict(
                median=statistics.median(timings), minimum=min(timings), maximum=max(timings))
    waits = [r['wait_ns'] for r in data if r['context']]
    summary['wait_ns'] = dict(median=statistics.median(waits), minimum=min(waits), maximum=max(waits))
    summary['guest_warnings'] = [line for line in raw.splitlines() if any(
        token in line for token in ('WARNING:', 'BUG:', 'clocksource: Watchdog'))]
    encoded = (json.dumps(summary, indent=2) + '\n').encode()
    (out / 'audit-summary.json.gz').write_bytes(gzip.compress(encoded))
    print(encoded.decode(), end='')


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--out', type=Path, required=True)
    analyze(parser.parse_args().out.resolve())
