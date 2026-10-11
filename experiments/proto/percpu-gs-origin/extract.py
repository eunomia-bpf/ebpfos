#!/usr/bin/env python3
"""Extract the native observations and load-only verdicts from compressed raw."""
import argparse
import csv
import gzip
import json
import re
from pathlib import Path

HERE = Path(__file__).resolve().parent
HEX = {'gs', 'delta', 'template', 'selected', 'plain_lea', 'gs_lea', 'rdgsbase', 'cr4'}


def read(path):
    return gzip.open(path, 'rt').read()


def fields(line):
    return dict(re.findall(r'(\w+)=(\S+)', line))


def table(name, rows):
    assert rows
    with (HERE / name).open('w', newline='') as stream:
        writer = csv.DictWriter(stream, fieldnames=list(rows[0]), lineterminator='\n')
        writer.writeheader()
        writer.writerows(rows)
    assert (HERE / name).stat().st_size <= 1_000_000


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--raw', type=Path, required=True)
    raw = parser.parse_args().raw
    native = read(raw / 'native/kernel.log.gz')
    cases = []
    for line in native.splitlines():
        if 'PX_GS_CASE ' not in line:
            continue
        row = fields(line)
        numbers = {k: int(v, 16 if k in HEX else 10) for k, v in row.items()}
        assert numbers['bad'] == 0
        assert numbers['cpu'] == numbers['observed']
        assert numbers['gs'] == numbers['delta'] == numbers['rdgsbase']
        assert numbers['selected'] == (numbers['template'] + numbers['gs']) % (1 << 64)
        assert numbers['gs_lea'] == numbers['plain_lea'] == numbers['template']
        assert numbers['selected'] != numbers['gs_lea']
        assert numbers['gs_value'] == numbers['wanted']
        assert numbers['pc'] == numbers['post_pc'] == 1
        for key in HEX:
            row[key] = '0x' + row[key]
        cases.append(row)
    result = fields(next(l for l in native.splitlines() if 'PX_GS_RESULT ' in l))
    assert len(cases) == int(result['cases']) == 64
    assert {(int(r['round']), int(r['cpu'])) for r in cases} == {(r, c) for r in range(16) for c in range(4)}
    assert result['failures'] == result['affinity_restore'] == '0'
    for name in ['insmod', 'rmmod']:
        assert read(raw / f'native/{name}.rc.gz').strip() == '0'
    table('native.csv', cases)

    loads = []
    guests = []
    for label in ['native', 'landed', 'bounds']:
        command = json.loads(read(raw / f'{label}-command.json.gz'))
        args = command['argv']
        guests.append(dict(guest=label, image=args[args.index('-kernel') + 1],
                           image_sha256=command['image_sha256'],
                           vcpus=args[args.index('-smp') + 1],
                           version=read(raw / label / 'version.gz').strip(),
                           raw=f'{raw.as_posix()}/{label}-serial.log.gz'))
        log = read(raw / label / 'kernel.log.gz')
        assert not any(s in log for s in ['WARNING:', 'Oops:', 'BUG:', 'watchdog: BUG:'])
        if label == 'native':
            continue
        assert read(raw / label / 'typing.rc.gz').strip() == '0'
        output = read(raw / label / 'typing.log.gz')
        btf = fields(next(l for l in output.splitlines() if l.startswith('PX_GS_BTF ')))
        for line in output.splitlines():
            if not line.startswith('PX_GS_TYPE '):
                continue
            row = fields(line)
            name = row['case']
            verifier_path = raw / label / f'{name}.verifier.gz'
            verifier = read(verifier_path)
            match = re.search(r'processed (\d+) insns \(limit (\d+)\) max_states_per_insn (\d+) total_states (\d+) peak_states (\d+)', verifier)
            assert match and row['executed'] == '0'
            failures = [l for l in verifier.splitlines() if any(s in l for s in
                        ['pointer store: field authority missing', 'access percpu memory',
                         'unbounded min value is not allowed', 'access beyond struct'])]
            assert bool(failures) == (row['admitted'] == '0')
            attempted = int(btf['size']) if name in ['selected_outside_record', 'outside_authority_row'] else int(btf['cpu_offset'])
            authority = int(btf['size']) if name == 'outside_authority_row' else int(btf['cpu_offset'])
            row.update(guest=label, type_id=btf['type'], record_size=btf['size'],
                       access_offset=attempted, access_size=4,
                       authority_offset=authority if row['authority'] == '1' else '',
                       processed=match[1], instruction_limit=match[2],
                       max_states_per_insn=match[3], total_states=match[4], peak_states=match[5],
                       terminal_message=failures[-1] if failures else '', raw=verifier_path.as_posix())
            loads.append(row)
    assert len(loads) == 8
    assert sum(int(r['admitted']) for r in loads) == 2
    table('admission.csv', loads)
    table('guests.csv', guests)
    table('summary.csv', [dict(native_cases=len(cases), vcpus=result['cpus'],
                              rdgsbase_reads=result['rdgsbase_reads'],
                              native_failures=result['failures'], affinity_restore=result['affinity_restore'],
                              loads=len(loads), admitted=2, rejected=6, bpf_executions=0,
                              raw=raw.as_posix())])
    print('Extracted 64 native cases, eight load verdicts, three guests; CSV bytes:',
          sum((HERE / n).stat().st_size for n in ['native.csv', 'admission.csv', 'guests.csv', 'summary.csv']))


if __name__ == '__main__':
    main()
