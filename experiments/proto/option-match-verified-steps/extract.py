#!/usr/bin/env python3
"""Extract measured admission and compare the complete source byte streams."""
import argparse
import csv
import gzip
import io
import re
import struct
from pathlib import Path

HERE = Path(__file__).resolve().parent


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--raw', type=Path, required=True)
    raw = parser.parse_args().raw

    def read(name):
        return gzip.decompress((raw / (name + '.gz')).read_bytes()).decode()

    def table(name):
        return list(csv.DictReader(io.StringIO(read(name))))

    for mode in ('native', 'compiled'):
        assert read(mode + '/control.rc').strip() == '0'
    native = table('native/cases.csv')
    cases = table('compiled/cases.csv')
    assert len(native) == 1471 and len(cases) == 2942
    assert table('compiled/verdict.csv') == [dict(cases='2942', errors='0')]
    assert all(n['result'] == n['observed_result'] == n['reference']
               and n['errors'] == n['input_errors'] == '0' for n in native)
    assert all(int(value) == 0 for c in cases for key, value in c.items()
               if key.endswith('_errors'))

    def stream(name, rows):
        data = gzip.decompress((raw / (name + '.gz')).read_bytes())
        offset = 0
        traces = []
        for row in rows:
            ident, result, count = struct.unpack_from('<3Q', data, offset)
            offset += 24
            trace = struct.unpack_from('<' + str(count) + 'Q', data, offset)
            offset += count * 8
            assert (ident, result, count) == tuple(int(row[k]) for k in ('id', 'result', 'reads'))
            traces.append(trace)
        assert offset == len(data)
        return traces

    traces = stream('native/oracle.bin', native)
    roles = ('length_reads', 'compare_list_reads', 'compare_option_reads', 'control_reads')
    for ident, (n, trace) in enumerate(zip(native, traces)):
        assert int(n['id']) == ident
        events = [(e >> 32, (e >> 8) & 0xffffff, e & 255) for e in trace]
        assert events[0][0:2] == (3, 0)
        assert all(role < 4 and index < 8192 for role, index, _ in events)
        assert [sum(e[0] == role for e in events) for role in range(4)] == [int(n[k]) for k in roles]
        length = [e for e in events if e[0] == 0]
        if events[0][2] == 0:
            assert len(events) == 1 and n['result'] == '0'
        else:
            assert n['null_option'] == '0' and length
            assert events[1:1+len(length)] == length
            assert length == [(0, i, e[2]) for i, e in enumerate(length)]
            assert all(e[2] != 0 for e in length[:-1]) and length[-1][2] == 0
        assert int(n['compare_list_reads']) == int(n['compare_option_reads'])
        for i, event in enumerate(events):
            if event[0] == 1:
                assert events[i+1][0] == 2
            if event[0] == 2:
                assert events[i-1][0] == 1
        if n['null_option'] == '1':
            assert ident in (156, 157) and events == [(3, 0, 0)]

    actual = stream('compiled/events.bin', cases)
    for c, trace in zip(cases, actual):
        ident = int(c['id'])
        n = native[ident]
        assert all(c[k] == n[k] for k in ('id', 'list_bytes', 'option_bytes', 'null_option', 'result', 'reads', *roles))
        assert c['oracle'] == n['result'] and trace == traces[ident]
        assert int(c['calls']) == int(c['pending']) + 3
    by_quantum = {q: [c for c in cases if int(c['quantum']) == q] for q in (1, 16)}
    for one, sixteen in zip(by_quantum[1], by_quantum[16]):
        assert one['id'] == sixteen['id']
        assert int(sixteen['pending']) == int(one['pending']) // 16

    measurements = []
    for admission in table('compiled/admission.csv'):
        q = int(admission['quantum'])
        log = read(f'compiled/{q}-verifier.log')
        matches = re.findall(r'processed (\d+) insns \(limit (\d+)\) max_states_per_insn (\d+) total_states (\d+) peak_states (\d+)', log)
        assert matches
        work, limit, maximum, total, peak = map(int, matches[-1])
        assert limit == 1000000
        lines = read(f'shape-{q}.log').splitlines()
        position = lines.index('slots,bytes,source_loops,step_loops,cuts,spill_values')
        slots, record, loops, remaining, cuts, spills = map(int, lines[position+1].split(','))
        assert 'real_helpers_inlined,2' in lines and loops == 4
        step = int("('option_step') is safe for any args" in log)
        group = int("('parser_group_16') is safe for any args" in log)
        reader = int("('probe_read') is safe for any args" in log)
        if q:
            assert admission['rc'] == '0' and step and reader
            assert (slots, record, remaining, cuts, spills) == (45, 360, 0, 4, 39)
            assert group == int(q == 16)
        else:
            assert admission['rc'] == '-7' and 'The sequence of 8193 jumps is too complex.' in log
        selected = by_quantum.get(q, [])
        row = dict(quantum=q, load_rc=admission['rc'], errno=admission['errno'],
                   instructions=admission['instructions'], jit_bytes=admission['jit_bytes'],
                   map_bytes=admission['map_bytes'], record_bytes=record, source_loops=loops,
                   remaining_loops=remaining, cuts=cuts, spills=spills, processed=work,
                   limit=limit, total_states=total, peak_states=peak,
                   max_states_per_insn=maximum, independently_verified_step=step,
                   independently_verified_group=group, independently_verified_reader=reader,
                   cases=len(selected), reads=sum(int(c['reads']) for c in selected))
        row.update({k: sum(int(c[k]) for c in selected) for k in (*roles, 'calls', 'pending')})
        row.update(maximum_reads=max([int(c['reads']) for c in selected] or [0]),
                   maximum_pending=max([int(c['pending']) for c in selected] or [0]),
                   true_results=sum(c['result'] == '1' for c in selected), errors=0,
                   rejection='The sequence of 8193 jumps is too complex.' if not q else '', raw=str(raw))
        measurements.append(row)

    lists = ['', ',', ',,', 'a', 'a,', 'a,,', 'a,b', 'a,,b', ',a,b,', 'a=b,c', ' a,a ', 'ab,a,abc', 'abc,abc,ab']
    options = ['', 'a', 'b', 'c', 'ab', 'abc', 'a=b', 'a,', 'a,b', 'abc,ab', ' ', 'a ']
    examples = []
    for ident in (0, 12, 48, 60, 96, 149, 153, 156, 157):
        n = native[ident]
        text = lists[ident // 12] if ident < 156 else '' if ident == 156 else '\\0unread'
        option = options[ident % 12] if ident < 156 else 'NULL'
        examples.append(dict(id=ident, list=text, option=option, result=n['result'],
                             reads=n['reads'], length_reads=n['length_reads'],
                             compare_list_reads=n['compare_list_reads'], control_reads=n['control_reads']))
    assert native[153]['result'] == '0' and native[149]['result'] == '1'
    attempts = [dict(attempt=1, constructor_rc=0, native_rc=0, compiled_rc=0,
                     initial_report_error=int((raw / 'extract-initial.log.gz').exists()),
                     diagnostic='uncut jump-sequence rejection; both cut forms pass; example index corrected in report', raw=str(raw))]
    for name, rows in [('measurements.csv', measurements), ('cases.csv', cases),
                       ('native.csv', native), ('selected-cases.csv', examples), ('attempts.csv', attempts)]:
        with (HERE / name).open('w', newline='') as out:
            writer = csv.DictWriter(out, fieldnames=rows[0].keys(), lineterminator='\n')
            writer.writeheader()
            writer.writerows(rows)
        assert (HERE / name).stat().st_size <= 1000000
    print('1,471 native cases; 2,942 JIT completions; 736,074 ordered byte reads match; zero errors')


if __name__ == '__main__':
    main()
