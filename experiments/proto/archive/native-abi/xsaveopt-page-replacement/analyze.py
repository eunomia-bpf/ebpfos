#!/usr/bin/env python3
"""Audit the executed control against retained raw images and CSV."""
import argparse
import csv
import gzip
import itertools
import json
from pathlib import Path
import re
import statistics
import tarfile

HERE = Path(__file__).resolve().parent
ROOT = next(p for p in HERE.parents if (p / 'tools/jobs/__init__.py').is_file())


def audit(out):
    rows = [r for r in csv.DictReader((HERE / 'measurements.csv').open()) if r['run'] == out.name]
    cases = [r for r in rows if r['record'] == 'case']
    assert not [r for r in rows if r['record'] in ('error', 'build_notice')]
    setups = [r for r in rows if r['record'] == 'setup']
    results = [r for r in rows if r['record'] == 'result']
    assert len(setups) == len(results) == 1
    assert len(cases) == 384 and int(results[0]['cases']) == 384
    assert int(results[0]['save_instructions']) == 768 and int(results[0]['failures']) == 0
    assert [r['status'] for r in rows if r['record'] == 'exit'] == ['0']
    assert {tuple(int(r[k]) for k in ('mode', 'slot', 'filler', 'trial')) for r in cases} == set(itertools.product(range(8), range(3), (90, 165), range(8)))
    s = setups[0]
    assert [int(s[k]) for k in ('xcr0', 'enabled_size', 'avx_offset', 'avx_size', 'optimized_supported', 'compacted_supported')] == [7, 832, 576, 256, 1, 1]
    layout = next(r for r in rows if r['record']=='layout')
    assert int(layout['pfn_a']) != int(layout['pfn_b'])
    assert int(layout['level']) == 1
    for f in out.glob('*.gz'): gzip.decompress(f.read_bytes())
    archive = out / 'guest-logs-recovered.tar.gz'
    if not archive.exists(): archive = out / 'guest-logs.tar.gz'
    with tarfile.open(archive) as logs:
        raw = logs.extractfile('kernel.log').read().decode()
        cpu = logs.extractfile('cpu.log').read().decode().split('\n\n')[0]
    raw_records = {}
    for line in raw.splitlines():
        match = re.search(r'PX3_SAVE_REMAP_(\w+) (.*)', line)
        if match:
            fields = dict(re.findall(r'(\w+)=([\w.-]+)', match[2]))
            if 'mode' in fields:
                key = tuple(int(fields[k]) for k in ('mode', 'slot', 'filler', 'trial'))
                raw_records.setdefault(key, []).append((match[1], fields))
    assert len(raw_records) == 384
    baselines = {}
    for r in cases:
        n = lambda k: int(r[k])
        key = tuple(n(k) for k in ('mode', 'slot', 'filler', 'trial'))
        parts = raw_records[key]
        assert len(parts) == 52  # case, mapping, four words, registers, two 16-part images plus thirteen baseline chunks
        # Independently match each scalar field to its raw record.
        for kind, fields in parts:
            if kind == 'BYTES': continue
            fields = dict(fields)
            for k in ('mode', 'slot', 'filler', 'trial'): fields.pop(k)
            prefix = ''
            if kind == 'WORD': prefix = 'word' + fields.pop('word') + '_'
            if kind in ('IMAGE', 'BITS'):
                prefix = {'0':'ref_', '1':'opt_', '2':'baseline_'}[fields.pop('opcode')]
                if kind == 'BITS': prefix += 'bits' + fields.pop('chunk') + '_'
            for k, v in fields.items(): assert r[prefix + k] == v, (key, prefix + k)
        assert all(n(k) == 0 for k in ('errors', 'context_errors', 'flag_errors', 'hard', 'usable', 'entry_irq', 'entry_pf', 'other_errors'))
        assert n('cpu') == 1 and n('window_irq') == 1 and n('pc')==513
        assert n('before_mxcsr') == n('after_mxcsr') == 0x3f80
        assert n('original_mxcsr') == n('restored_mxcsr') == n('caller_mxcsr')
        for i in range(4):
            p = f'word{i}_'
            expected = n(p + 'pattern')
            assert n(p + 'before') == n(p + 'after') == expected
            assert n(p + 'original') == n(p + 'restored') == n(p + 'caller')
        baseline_chunks = [f for kind, f in parts if kind == 'BYTES' and f['opcode']=='2']
        assert sorted(int(f['chunk']) for f in baseline_chunks) == list(range(13))
        baseline = b''.join(bytes.fromhex(f['bytes']) for f in sorted(baseline_chunks,key=lambda f:int(f['chunk'])))
        current_format = (1<<63)|7 if n('mode')%2 else 0
        assert n('restore_address') == n('optimized_address') == int(s['twin_base'])
        assert n('original_pte') == n('restored_pte') == int(layout['original_pte'])
        assert n('selected_pte') == int(layout['replacement_pte' if n('mode') & 2 else 'original_pte'])
        # Accessed/dirty bits may be set by hardware; compare the selected frame.
        pfn = lambda pte: (pte >> 12) & ((1<<40)-1)
        assert pfn(n('active_pte')) == int(layout['pfn_b' if n('mode') & 2 else 'pfn_a'])
        assert n('marker') == (0x2222222222222222 if n('mode') & 2 else 0x1111111111111111)
        baselines[key] = baseline
        assert int.from_bytes(baseline[512:520], 'little')==6
        assert int.from_bytes(baseline[520:528], 'little')==current_format
        fill64 = int.from_bytes(bytes([n('filler')])*8, 'little')
        assert all(int.from_bytes(baseline[i:i+8], 'little')==fill64 for i in (160,168,576,584))
        for p, opcode in (('ref_', '0'), ('opt_', '1')):
            chunks = [fields for kind, fields in parts if kind == 'BYTES' and fields['opcode'] == opcode]
            assert sorted(int(f['chunk']) for f in chunks) == list(range(13))
            data = b''.join(bytes.fromhex(f['bytes']) for f in sorted(chunks, key=lambda f:int(f['chunk'])))
            assert len(data) == 832
            changed = [i for i, b in enumerate(data) if b != (n('filler') if opcode == '0' else baseline[i])]
            bitmap = bytearray(104)
            for i in changed: bitmap[i // 8] |= 1 << (i % 8)
            assert bitmap.hex() == r[p + 'bits0_bits'] + r[p + 'bits1_bits']
            assert len(changed) == n(p + 'changed')
            for lo, hi, field in ((0, 512, 'legacy'), (512, 576, 'header'), (576, 832, 'avx'), (528, 576, 'reserved')):
                assert sum(lo <= i < hi for i in changed) == n(p + field)
            assert n(p + 'outside') == n(p + 'reserved') == 0
            for offset, length, field in ((512, 8, 'bv'), (520, 8, 'comp'), (24, 4, 'mxcsr'), (160, 8, 'low0'), (168, 8, 'low1'), (576, 8, 'high0'), (584, 8, 'high1')):
                assert int.from_bytes(data[offset:offset+length], 'little') == n(p + field)
            fill64 = int.from_bytes(bytes([n('filler')]) * 8, 'little')
            if opcode == '0':
                assert n(p + 'comp') == fill64
                assert n(p + 'bv') & ~n('mask') == fill64 & ~n('mask')
            else:
                assert n(p + 'comp') == current_format
                assert n(p + 'bv') == 6
            assert n(p + 'mxcsr') == n('before_mxcsr')
            if opcode == '1':
                assert n(p + 'header') == 0
                # Standard no-reload reuse may conservatively save. Reloaded
                # values or compacted history must save these active components.
                for bit, keys in ((2, ('low0','low1')), (4, ('high0','high1'))):
                    observed = [n(p+k) for k in keys]
                    expected = [n(f'word{j if bit==2 else j+2}_before') for j in range(2)]
                    if not n('mask') & bit: assert observed == [fill64, fill64]
                    elif n('mode')%2 or n('mode') & 4: assert observed == expected
                    else: assert observed in ([fill64, fill64], expected)
            else:
                for bit, keys in ((2, ('low0','low1')), (4, ('high0','high1'))):
                    if n('mask') & bit:
                        for j,k in enumerate(keys): assert n(p+k)==n(f'word{j if bit==2 else j+2}_before')
        for p in ('standard_', 'optimized_'):
            assert n(p + 'ax') == n('mask') and n(p + 'dx') == 0
            assert n(p + 'armed') == n(p + 'returned') and not n(p + 'armed') & 512
            assert n(p + 'address') == int(s[('standard' if p == 'standard_' else 'twin') + '_base'])
    for key, baseline in baselines.items():
        mode, slot, filler, trial = key
        assert baseline == baselines[(mode ^ 4, slot, filler, trial)]
    assert 'WARNING:' not in raw and 'BUG:' not in raw
    timings = [int(r['elapsed_ns']) for r in cases]
    groups = []
    for mode, slot in itertools.product(range(8), range(3)):
        cohort = [r for r in cases if int(r['mode']) == mode and int(r['slot']) == slot]
        groups.append(dict(mode=mode, restore_address=int(cohort[0]['restore_address']), save_address=int(cohort[0]['optimized_address']), mask=int(cohort[0]['mask']), cases=len(cohort),
            optimized_bv=sorted({int(r['opt_bv']) for r in cohort}),
            reference_changed=sorted({int(r['ref_changed']) for r in cohort}),
            optimized_changed=sorted({int(r['opt_changed']) for r in cohort}),
            optimized_legacy=sorted({int(r['opt_legacy']) for r in cohort}),
            optimized_avx=sorted({int(r['opt_avx']) for r in cohort})))
    result = dict(cases=len(cases), saves=2*len(cases), failures=0,
                  raw_records=sum(len(v) for v in raw_records.values()), csv_bytes=(HERE / 'measurements.csv').stat().st_size,
                  timings_ns=dict(min=min(timings), median=statistics.median(timings), max=max(timings)),
                  groups=groups, notices=[r.get('notice') for r in rows if r['record']=='notice'], cpu=cpu,
                  compressed_files=len(list(out.glob('*.gz'))))
    assert result['csv_bytes'] <= 1000000
    (out/'audit.json.gz').write_bytes(gzip.compress((json.dumps(result,indent=2)+'\n').encode()))
    return result


if __name__ == '__main__':
    parser = argparse.ArgumentParser(); parser.add_argument('--out', type=Path, required=True)
    args = parser.parse_args(); print(json.dumps(audit(args.out.resolve()), indent=2))
