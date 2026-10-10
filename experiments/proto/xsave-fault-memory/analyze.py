#!/usr/bin/env python3
"""Audit native XSAVE64 outcomes, changed-byte maps and raw/CSV agreement."""
import argparse
from collections import Counter
import csv
import gzip
import itertools
import json
from pathlib import Path
import re
import statistics
import tarfile


def analyze(out):
    here = Path(__file__).resolve().parent
    rows = [r for r in csv.DictReader((here / 'measurements.csv').open()) if r['run'] == out.name]
    if not (out / 'linux-console.log.gz').exists():
        notices = [r for r in rows if r['record'] == 'build_notice']
        errors = [r for r in rows if r['record'] == 'error']
        assert len(rows) == 2 and len(notices) == len(errors) == 1
        assert 'implicit declaration' in notices[0]['notice'] and 'vmalloc_to_page' in notices[0]['notice']
        assert errors[0]['error'].startswith('CalledProcessError:')
        build = gzip.decompress((out / 'build.log.gz').read_bytes()).decode()
        assert notices[0]['notice'] in build
        with tarfile.open(out / 'executed-sources.tar.gz') as archive:
            source = archive.extractfile('probe.c').read().decode()
            assert '#include <linux/mm.h>' not in source and 'vmalloc_to_page' in source
        files = list(out.glob('*.gz'))
        for path in files: gzip.decompress(path.read_bytes())
        summary = dict(run=out.name, phase='host-build', guest_executed=False, csv_rows=len(rows),
                       build_notice=notices[0]['notice'], error=errors[0]['error'], gzip_files_checked=len(files))
        encoded = (json.dumps(summary, indent=2) + '\n').encode()
        (out / 'audit-summary.json.gz').write_bytes(gzip.compress(encoded)); print(encoded.decode(), end='')
        return
    assert not [r for r in rows if r['record'] in ('error', 'log_loss', 'log_truncation', 'build_notice', 'recovery')]
    assert [r['status'] for r in rows if r['record'] == 'exit'] == ['0']
    setups = [r for r in rows if r['record'] == 'setup']; assert len(setups) == 1
    setup = {k: int(v) for k, v in setups[0].items() if v and v.isdecimal()}
    expected = dict(online_cpus=4, dirty_modes=2, layouts=4, slots=5, trials=8,
                    supported=1, enabled=1, xcr0=7, avx_offset=576, page_size=4096, guard_unmapped=1, setup_errors=0)
    assert all(setup[k] == v for k, v in expected.items())
    assert setup['enabled_size'] <= 4096 and setup['supported_mask'] & 7 == 7
    assert not setup['supported_mask'] & (1 << 63)
    masks = [0, 1, 3, 7, 0x8000000000000007]
    offsets = [0, 1, 4096-576, 4096]
    data = [{k: int(v) if v and re.fullmatch(r'-?\d+', v) else v for k, v in r.items()}
            for r in rows if r['record'] == 'case']
    assert len(data) == 640
    coverage = set()
    for r in data:
        dirty, context, layout, slot, trial = (r[k] for k in ('dirty', 'context', 'layout', 'slot', 'trial'))
        key = dirty, context, layout, slot, trial
        assert key not in coverage and r['invocation'] == 1; coverage.add(key)
        mask, offset = masks[slot], offsets[layout]
        vector = 13 if layout == 1 else 14 if layout == 3 or (layout == 2 and mask & 4) else 0
        ax, dx = mask & 0xffffffff, mask >> 32
        if dirty:
            ax |= 0xdecafbad00000000; dx |= 0x8765432100000000
        assert r['mask'] == mask and r['offset'] == offset
        assert r['ax_input'] == ax and r['dx_input'] == r['dx_after'] == dx
        assert r['address'] == r['address_after'] == setup['page_base'] + offset
        assert r['fault'] == bool(vector) and r['ax_after'] == (vector if vector else ax)
        assert r['cr4_before'] == r['cr4_after'] and r['cr4_before'] & (1 << 18)
        assert r['xcr0_before'] == r['xcr0_after'] == 7
        assert r['armed'] == r['returned'] and r['armed'] & 512 == 0
        assert r['task_cpu'] == r['cpu'] == r['cpu_after'] == 1 and r['task_pc'] == 513
        assert r['pc_after'] == r['pc'] and r['hard_after'] == r['hard']
        assert r['irq_after'] == r['irq_disabled'] and r['pf_disabled'] == r['pf_after'] == 0
        assert bool(r['hard']) == bool(r['irq_disabled']) == bool(context) and r['window_irq'] == 1
        assert r['usable'] == r['usable_after'] == 0
        if not context: assert r['pc'] == 513
        for word, value in enumerate([0x1122334455667788 ^ (trial << 48), 0x99aabbccddeeff00 ^ (trial << 48)]):
            assert r[f'pattern{word}'] == r[f'xmm_before{word}'] == r[f'xmm_after{word}'] == r[f'caller_after{word}'] == value
            if not vector and mask & 2: assert r[f'saved{word}'] == value
        assert r['header_mapped'] == (offset + 520 <= 4096)
        assert r['xmm_mapped'] == (offset + 176 <= 4096)
        if not vector:
            effective = mask & 7
            old = 0xa5a5a5a5a5a5a5a5
            assert r['header'] & ~effective == old & ~effective
            if effective & 2: assert r['header'] & 2
        if layout in (1, 3): assert r['changed'] == 0
        assert r['outside_changed'] == 0
        for k in ('value_errors', 'flag_errors', 'context_errors', 'timeout'): assert r[k] == 0
    assert coverage == set(itertools.product(range(2), range(2), range(4), range(5), range(8)))
    totals = dict(cases=640, interrupts=320, gp_cases=sum(r['fault'] and r['ax_after']==13 for r in data),
                  pf_cases=sum(r['fault'] and r['ax_after']==14 for r in data),
                  successes=sum(not r['fault'] for r in data), failures=0)
    results = [r for r in rows if r['record'] == 'result']; assert len(results) == 1
    assert all(int(results[0][k]) == v for k, v in totals.items())
    with tarfile.open(out / 'guest-logs.tar.gz') as archive:
        raw = archive.extractfile('kernel.log').read().decode()
    semantic = [r for r in rows if r['record'] in ('setup', 'case', 'result')]
    matches = list(re.finditer(r'PX3_XSAVE_(SETUP|CASE|STATE|MEMORY|TAIL|CHECK|RESULT) (.*)', raw))
    assert len(matches) == 3202
    cursor, preceding, parts = 0, None, Counter()
    for match in matches:
        if match[1] in ('STATE', 'MEMORY', 'TAIL', 'CHECK'):
            assert preceding is not None; row = preceding; parts[match[1]] += 1
        else:
            row = semantic[cursor]; cursor += 1
            assert match[1].lower() == row['record']
            if match[1] == 'CASE': preceding = row
        for k, v in re.findall(r'(\w+)=([\w.-]+)', match[2]): assert row[k] == v
    assert cursor == 642 and all(parts[k] == 640 for k in ('STATE','MEMORY','TAIL','CHECK'))
    bitmaps = {}
    byte_records = list(re.finditer(r'PX3_XSAVE_BYTES (.*)', raw)); assert len(byte_records) == 5120
    for match in byte_records:
        fields = dict(re.findall(r'(\w+)=(\w+)', match[1]))
        key = tuple(int(fields[k]) for k in ('dirty','context','layout','slot','trial'))
        chunk = int(fields['chunk']); block = bytes.fromhex(fields['bits'])
        assert len(block) == 64 and chunk in range(8)
        chunks = bitmaps.setdefault(key, {}); assert chunk not in chunks; chunks[chunk] = block
    for r in data:
        key = tuple(r[k] for k in ('dirty','context','layout','slot','trial'))
        chunks = bitmaps[key]; assert set(chunks) == set(range(8))
        bitmap = b''.join(chunks[i] for i in range(8))
        changed = [i for i in range(4096) if bitmap[i//8] & (1 << (i%8))]
        assert r['changed'] == len(changed)
        assert r['first'] == (min(changed) if changed else 4096)
        assert r['last'] == (max(changed) if changed else 4096)
        offset = r['offset']
        categories = Counter('outside' if i < offset or i >= offset + setup['enabled_size']
                             else 'legacy' if i < offset+512 else 'header' if i < offset+576 else 'avx' for i in changed)
        for name in ('legacy','header','avx','outside'): assert r[name+'_changed'] == categories[name]
    pairs = {(r['context'],r['layout'],r['slot'],r['trial']): r for r in data if not r['dirty']}
    for r in data:
        if r['dirty']:
            other = pairs[r['context'],r['layout'],r['slot'],r['trial']]
            for k in ('fault','changed','header','saved0','saved1','first','last'): assert r[k] == other[k]
            assert bitmaps[(1,r['context'],r['layout'],r['slot'],r['trial'])] == bitmaps[(0,r['context'],r['layout'],r['slot'],r['trial'])]
    for r in data:
        if r['slot'] == 4:
            other = next(t for t in data if (t['dirty'],t['context'],t['layout'],t['slot'],t['trial']) == (r['dirty'],r['context'],r['layout'],3,r['trial']))
            for k in ('fault','changed','header','saved0','saved1','first','last'): assert r[k] == other[k]
            assert bitmaps[(r['dirty'],r['context'],r['layout'],4,r['trial'])] == bitmaps[(r['dirty'],r['context'],r['layout'],3,r['trial'])]
    files = list(out.glob('*.gz'))
    for path in files: gzip.decompress(path.read_bytes())
    summary = dict(run=out.name, totals=totals, csv_rows=len(rows), csv_bytes=(here/'measurements.csv').stat().st_size,
        semantic_records=len(matches), bitmap_records=len(byte_records), maximum_message_characters=max(len(m[0]) for m in matches+byte_records),
        gzip_files_checked=len(files), task_pc_counts=dict(Counter(r['pc'] for r in data if not r['context'])),
        hard_pc_counts=dict(Counter(r['pc'] for r in data if r['context'])), setup=setup,
        faulting_modified_cases=sum(r['fault'] and r['changed']>0 for r in data),
        notices=[r['notice'] for r in rows if r['record'] == 'notice'],
        guest_warnings=[line for line in raw.splitlines() if any(t in line for t in ('WARNING:', 'BUG:', 'clocksource: Watchdog'))], groups={})
    for context, layout, slot in itertools.product(range(2),range(4),range(5)):
        selected = [r for r in data if (r['context'],r['layout'],r['slot'])==(context,layout,slot)]
        times = [r['elapsed_ns'] for r in selected]; waits=[r['wait_ns'] for r in selected]
        summary['groups'][f'context{context}_layout{layout}_slot{slot}'] = dict(cases=len(selected),
            faults=sum(r['fault'] for r in selected), changed=sorted({r['changed'] for r in selected}),
            first=sorted({r['first'] for r in selected}), last=sorted({r['last'] for r in selected}),
            header_values=sorted({r['header'] for r in selected}),
            saved_xmm_matches=sum(r['saved0']==r['pattern0'] and r['saved1']==r['pattern1'] for r in selected),
            operation_ns=dict(median=statistics.median(times),minimum=min(times),maximum=max(times)),
            wait_ns=dict(median=statistics.median(waits),minimum=min(waits),maximum=max(waits)))
    encoded=(json.dumps(summary,indent=2)+'\n').encode()
    (out/'audit-summary.json.gz').write_bytes(gzip.compress(encoded));print(encoded.decode(),end='')


if __name__ == '__main__':
    parser=argparse.ArgumentParser();parser.add_argument('--out',type=Path,required=True)
    analyze(parser.parse_args().out.resolve())
