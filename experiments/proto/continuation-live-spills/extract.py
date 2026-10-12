#!/usr/bin/env python3
"""Compare conservative and live continuation cells on complete byte scans."""
import argparse
import csv
import gzip
import io
import json
import re
import struct
from pathlib import Path

HERE = Path(__file__).resolve().parent
NULL_RESULT = (1 << 64) - 1


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--raw', type=Path, required=True)
    args = parser.parse_args()
    raw = args.raw

    def read(name, directory=raw):
        return gzip.decompress((directory / (name + '.gz')).read_bytes()).decode()

    def table(name):
        return list(csv.DictReader(io.StringIO(read(name))))

    for mode in ('native', 'compiled'):
        assert read(mode + '/control.rc').strip() == '0'
    native = table('native/cases.csv')
    cases = table('compiled/cases.csv')
    assert len(native) == 1961 and len(cases) == 7844
    assert table('compiled/verdict.csv') == [dict(cases='7844', errors='0')]
    assert all(n['result'] == n['observed_result'] == n['reference'] for n in native)
    assert all(int(value) == 0 for rows in (native, cases) for row in rows
               for key, value in row.items() if key.endswith('_errors') or key == 'errors')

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

    def model(trace):
        # Replay the source's cached-byte ordering, independently of the cut.
        events = [(e >> 32, (e >> 8) & 0xffffff, e & 255) for e in trace]
        cursor = 0
        bytes_seen = {}

        def take(role, index):
            nonlocal cursor
            event = events[cursor]
            cursor += 1
            assert event[:2] == (role, index) and index < 8192
            previous = bytes_seen.setdefault((role, index), event[2])
            assert previous == event[2]
            return event[2]

        position = 0
        byte = take(0, 0)
        result = NULL_RESULT
        if byte:
            first = take(1, 0)
            while byte:
                accept_position = 0
                accepted = first
                while accepted != byte and accepted:
                    accept_position += 1
                    accepted = take(1, accept_position)
                if accepted == byte:
                    result = position
                    break
                position += 1
                byte = take(0, position)
        assert cursor == len(events)
        assert sum(e[:2] == (1, 0) for e in events) == int(events[0][2] != 0)
        return result

    traces = stream('native/oracle.bin', native)
    for ident, (n, trace) in enumerate(zip(native, traces)):
        assert int(n['id']) == ident and model(trace) == int(n['result'])
        assert sum(e >> 32 == 0 for e in trace) == int(n['input_reads'])
        assert sum(e >> 32 == 1 for e in trace) == int(n['accept_reads'])
        answer = int(n['result'])
        expected_pointer = 0 if answer == NULL_RESULT else int(n['input_base']) + answer
        assert int(n['result_pointer']) == int(n['observed_pointer']) == expected_pointer
        if n['null_accept'] == '1':
            assert ident in (400, 401) and trace == (0,) and answer == NULL_RESULT

    actual = stream('compiled/events.bin', cases)
    for c, trace in zip(cases, actual):
        ident = int(c['id'])
        n = native[ident]
        assert all(c[k] == n[k] for k in ('id', 'input_bytes', 'accept_bytes', 'null_accept', 'result', 'reads', 'input_reads', 'accept_reads'))
        assert c['oracle'] == n['result'] and trace == traces[ident]
        answer = int(c['result'])
        assert int(c['result_pointer']) == (0 if answer == NULL_RESULT else int(c['input_base']) + answer)
        assert int(c['calls']) == int(c['pending']) + 3
    by_variant = {v: [c for c in cases if int(c['variant']) == v] for v in (1, 16, 101, 116)}
    for first, grouped in ((1, 16), (101, 116)):
        for one, sixteen in zip(by_variant[first], by_variant[grouped]):
            assert one['id'] == sixteen['id'] and int(sixteen['pending']) == int(one['pending']) // 16
    for first, compact in ((1, 101), (16, 116)):
        for old, new in zip(by_variant[first], by_variant[compact]):
            assert all(old[k] == new[k] for k in ('id', 'result', 'reads', 'input_reads', 'accept_reads', 'calls', 'pending'))

    measurements = []
    layout = []
    for admission in table('compiled/admission.csv'):
        v = int(admission['variant'])
        q = int(admission['quantum'])
        log = read(f'compiled/{v}-verifier.log')
        stats = re.findall(r'processed (\d+) insns \(limit (\d+)\) max_states_per_insn (\d+) total_states (\d+) peak_states (\d+)', log)
        assert stats
        work, limit, maximum, total, peak = map(int, stats[-1])
        assert limit == 1000000
        lines = read(f'shape-{v}.log').splitlines()
        index = lines.index('slots,bytes,source_loops,step_loops,cuts,spill_values')
        slots, record, loops, remaining, cuts, spills = map(int, lines[index+1].split(','))
        assert (slots, record, loops, remaining, cuts, spills) == (23, 184, 2, 0, 2, 17)
        promoted = 0
        if v >= 100:
            index = lines.index('record_layout,old_slots,old_bytes,new_slots,new_bytes,promoted_cells')
            tag, old_slots, old_bytes, slots, record, promoted = lines[index+1].split(',')
            slots, record, promoted = map(int, (slots, record, promoted))
            assert (slots, record, promoted) == (14, 112, 9)
            first = lines.index('old_slot,needed_phases,new_slot,storage') + 1
            selected_layout = [dict(old_slot=r[0], needed_phases=r[1], new_slot=r[2], storage=r[3]) for r in csv.reader(lines[first:index])]
            assert len(selected_layout) == 17
            if layout:
                assert layout == selected_layout
            else:
                layout = selected_layout
            spills = slots - 6
        step = int("('strpbrk_step') is safe for any args" in log)
        group = int("('parser_group_16') is safe for any args" in log)
        reader = int("('probe_read') is safe for any args" in log)
        assert admission['rc'] == '0' and step and reader and group == int(q == 16)
        signature = re.search(r'Validating strpbrk_step\(\).*?R1=mem_or_null\([^\n]*sz=(\d+)\)', log, re.S)
        assert signature and int(signature.group(1)) == record
        selected = by_variant[v]
        ir = read(f'{v}.ll')
        match = re.search(r'^define[^\n]*@strpbrk_step\([^\n]*\).*?^}', ir, re.M | re.S)
        assert match
        body = match.group()
        assert 'alloca ' not in body
        row = dict(variant='live' if v >= 100 else 'conservative', variant_id=v, quantum=q,
                   load_rc=admission['rc'], instructions=admission['instructions'],
                   jit_bytes=admission['jit_bytes'], map_bytes=admission['map_bytes'],
                   record_slots=slots, record_bytes=record, source_loops=loops,
                   verifier_record_bytes=int(signature.group(1)),
                   remaining_loops=remaining, cuts=cuts, persistent_spills=spills,
                   promoted_cells=promoted, processed=work, limit=limit,
                   total_states=total, peak_states=peak, max_states_per_insn=maximum,
                   independently_verified_step=step, independently_verified_group=group,
                   independently_verified_reader=reader,
                   record_load_sites=len(re.findall(r'\bload i64,', body)),
                   record_store_sites=len(re.findall(r'^\s*store ', body, re.M)),
                   cases=len(selected))
        row.update({k: sum(int(c[k]) for c in selected) for k in ('reads', 'input_reads', 'accept_reads', 'calls', 'pending')})
        row.update(maximum_reads=max(int(c['reads']) for c in selected),
                   maximum_pending=max(int(c['pending']) for c in selected),
                   matches=sum(int(c['result']) != NULL_RESULT for c in selected),
                   null_results=sum(int(c['result']) == NULL_RESULT for c in selected),
                   errors=0, raw=str(raw))
        measurements.append(row)

    small = ['', 'a', 'b', 'ab', 'ba', 'aaa', 'bbb', 'aba', 'bab', 'abc', 'cba', 'xyz', 'axbycz', '!a!', 'a,b', ' ', ',,', 'Qxy', 'xyQ', 'Q']
    examples = []
    for ident in (0, 80+3, 60+4, 360+19, 340+19, 20, 400, 401):
        n = native[ident]
        text = small[ident // 20] if ident < 400 else '' if ident == 400 else '\\0unread'
        accept = small[ident % 20] if ident < 400 else 'NULL'
        examples.append(dict(id=ident, input=text, accept=accept,
                             result_offset='NULL' if int(n['result']) == NULL_RESULT else n['result'],
                             reads=n['reads'], input_reads=n['input_reads'], accept_reads=n['accept_reads']))
    attempts = [dict(attempt=1, native_rc=read('native/control.rc').strip(),
                     compiled_rc=read('compiled/control.rc').strip(), cases=len(cases),
                     errors=0, diagnostic='four cut forms admitted and executed; source reads and pointers match', raw=str(raw))]
    for name, rows in [('measurements.csv', measurements), ('cases.csv', cases), ('native.csv', native),
                       ('selected-cases.csv', examples), ('layout.csv', layout), ('attempts.csv', attempts)]:
        with (HERE / name).open('w', newline='') as out:
            writer = csv.DictWriter(out, fieldnames=rows[0].keys(), lineterminator='\n')
            writer.writeheader()
            writer.writerows(rows)
        assert (HERE / name).stat().st_size <= 1000000
    print(f'{len(native):,} native cases; {len(cases):,} JIT completions; {sum(int(c["reads"]) for c in cases):,} ordered byte reads; zero errors')


if __name__ == '__main__':
    main()
