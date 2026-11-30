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
    assert len(cases) == 320 and int(results[0]['cases']) == 320
    assert int(results[0]['save_instructions']) == 640 and int(results[0]['failures']) == 0
    assert [r['status'] for r in rows if r['record'] == 'exit'] == ['0']
    assert {tuple(int(r[k]) for k in ('mode', 'slot', 'filler', 'trial')) for r in cases} == set(itertools.product(range(4), range(5), (90, 165), range(8)))
    s = setups[0]
    assert [int(s[k]) for k in ('xcr0', 'enabled_size', 'avx_offset', 'avx_size', 'compact_supported')] == [7, 832, 576, 256, 1]
    for f in out.glob('*.gz'): gzip.decompress(f.read_bytes())
    archive = out / 'guest-logs-recovered.tar.gz'
    if not archive.exists(): archive = out / 'guest-logs.tar.gz'
    with tarfile.open(archive) as logs:
        raw = logs.extractfile('kernel.log').read().decode()
        cpu = logs.extractfile('cpu.log').read().decode().split('\n\n')[0]
    raw_records = {}
    for line in raw.splitlines():
        match = re.search(r'PX3_SAVE_INIT_(\w+) (.*)', line)
        if match:
            fields = dict(re.findall(r'(\w+)=([\w.-]+)', match[2]))
            if 'mode' in fields:
                key = tuple(int(fields[k]) for k in ('mode', 'slot', 'filler', 'trial'))
                raw_records.setdefault(key, []).append((match[1], fields))
    assert len(raw_records) == 320
    for r in cases:
        n = lambda k: int(r[k])
        key = tuple(n(k) for k in ('mode', 'slot', 'filler', 'trial'))
        parts = raw_records[key]
        assert len(parts) == 38  # case, four words, registers, two 16-part images
        # Independently match each scalar field to its raw record.
        for kind, fields in parts:
            if kind == 'BYTES': continue
            fields = dict(fields)
            for k in ('mode', 'slot', 'filler', 'trial'): fields.pop(k)
            prefix = ''
            if kind == 'WORD': prefix = 'word' + fields.pop('word') + '_'
            if kind in ('IMAGE', 'BITS'):
                prefix = 'std_' if fields.pop('opcode') == '0' else 'cmp_'
                if kind == 'BITS': prefix += 'bits' + fields.pop('chunk') + '_'
            for k, v in fields.items(): assert r[prefix + k] == v, (key, prefix + k)
        assert all(n(k) == 0 for k in ('errors', 'context_errors', 'flag_errors', 'hard', 'usable', 'entry_irq', 'entry_pf'))
        assert n('cpu') == 1 and n('window_irq') == 1
        assert n('before_mxcsr') == n('after_mxcsr') == (0x3f80 if n('mode') == 1 else 0x1f80)
        assert n('original_mxcsr') == n('restored_mxcsr') == n('caller_mxcsr')
        for i in range(4):
            p = f'word{i}_'
            expected = n(p + 'pattern') if n('mode') == 3 or (n('mode') == 2 and i < 2) else 0
            assert n(p + 'before') == n(p + 'after') == expected
            assert n(p + 'original') == n(p + 'restored') == n(p + 'caller')
        for p, opcode in (('std_', '0'), ('cmp_', '1')):
            chunks = [fields for kind, fields in parts if kind == 'BYTES' and fields['opcode'] == opcode]
            assert sorted(int(f['chunk']) for f in chunks) == list(range(13))
            data = b''.join(bytes.fromhex(f['bytes']) for f in sorted(chunks, key=lambda f:int(f['chunk'])))
            assert len(data) == 832
            changed = [i for i, b in enumerate(data) if b != n('filler')]
            bitmap = bytearray(104)
            for i in changed: bitmap[i // 8] |= 1 << (i % 8)
            assert bitmap.hex() == r[p + 'bits0_bits'] + r[p + 'bits1_bits']
            assert len(changed) == n(p + 'changed')
            for lo, hi, field in ((0, 512, 'legacy'), (512, 576, 'header'), (576, 832, 'avx'), (528, 576, 'reserved')):
                assert sum(lo <= i < hi for i in changed) == n(p + field)
            assert n(p + 'outside') == n(p + 'reserved') == 0
            for offset, length, field in ((512, 8, 'bv'), (520, 8, 'comp'), (24, 4, 'mxcsr'), (160, 8, 'low0'), (168, 8, 'low1'), (576, 8, 'high0'), (584, 8, 'high1')):
                assert int.from_bytes(data[offset:offset+length], 'little') == n(p + field)
            if opcode == '1':
                assert n(p + 'comp') == (1 << 63) | n('mask')
                assert n(p + 'bv') & ~n('mask') == 0
                if n('mode') == 1 and n('mask') & 2: assert n(p + 'bv') & 2
            else:
                fill64 = int.from_bytes(bytes([n('filler')]) * 8, 'little')
                assert n(p + 'comp') == fill64
                assert n(p + 'bv') & ~n('mask') == fill64 & ~n('mask')
            if (opcode == '0' and n('mask') & 2) or (opcode == '1' and n(p + 'bv') & 2):
                assert n(p + 'low0') == n('word0_before') and n(p + 'low1') == n('word1_before')
            if (opcode == '0' and n('mask') & 4) or (opcode == '1' and n(p + 'bv') & 4):
                assert n(p + 'high0') == n('word2_before') and n(p + 'high1') == n('word3_before')
        for p in ('standard_', 'compact_'):
            assert n(p + 'ax') == n('mask') and n(p + 'dx') == 0
            assert n(p + 'armed') == n(p + 'returned') and not n(p + 'armed') & 512
            assert n(p + 'address') == int(s[('standard' if p == 'standard_' else 'compact') + '_base'])
    assert 'WARNING:' not in raw and 'BUG:' not in raw
    timings = [int(r['elapsed_ns']) for r in cases]
    groups = []
    for mode, slot in itertools.product(range(4), range(5)):
        cohort = [r for r in cases if int(r['mode']) == mode and int(r['slot']) == slot]
        groups.append(dict(mode=mode, mask=int(cohort[0]['mask']), cases=len(cohort),
            compact_bv=sorted({int(r['cmp_bv']) for r in cohort}),
            std_changed=sorted({int(r['std_changed']) for r in cohort}),
            cmp_changed=sorted({int(r['cmp_changed']) for r in cohort}),
            cmp_legacy=sorted({int(r['cmp_legacy']) for r in cohort}),
            cmp_avx=sorted({int(r['cmp_avx']) for r in cohort})))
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
