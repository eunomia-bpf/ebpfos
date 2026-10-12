#!/usr/bin/env python3
"""Compare observed-width store removal, including dirty resumed cells."""
import argparse
import csv
import gzip
import io
import json
import re
import struct
import subprocess
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
NULL_RESULT = (1 << 64) - 1


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--raw', type=Path, required=True)
    parser.add_argument('--initial', type=Path)
    args = parser.parse_args()
    raw = args.raw

    def read(name, directory=raw):
        return gzip.decompress((directory / (name + '.gz')).read_bytes()).decode()

    def table(name):
        return list(csv.DictReader(io.StringIO(read(name))))

    for mode in ('native', 'compiled'):
        assert read(mode + '/control.rc').strip() == '0'
    native = table('native/cases.csv')
    all_cases = table('compiled/cases.csv')
    cases = all_cases
    assert len(native) == 1961 and len(cases) == 15688
    verdict = table('compiled/verdict.csv')[0]
    assert len(all_cases) == 15688
    assert verdict['cases'] == '15688' and verdict['errors'] == '0'
    assert all(n['result'] == n['observed_result'] == n['reference'] for n in native)
    assert all(int(value) == 0 for rows in (native, cases) for row in rows
               for key, value in row.items() if key.endswith('_errors') or key == 'errors')
    assert all(c['status'] == '1' for c in cases)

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

    actual = stream('compiled/events.bin', all_cases)
    for c, trace in zip(all_cases, actual):
        ident = int(c['id'])
        n = native[ident]
        assert all(c[k] == n[k] for k in ('id', 'input_bytes', 'accept_bytes', 'null_accept', 'result', 'reads', 'input_reads', 'accept_reads'))
        assert c['oracle'] == n['result'] and trace == traces[ident]
        answer = int(c['result'])
        assert int(c['result_pointer']) == (0 if answer == NULL_RESULT else int(c['input_base']) + answer)
        assert int(c['calls']) == int(c['pending']) + 3
        assert int(c['high_entries']) == int(c['high_bits']) * int(c['pending'])
        assert int(c['injected_cells']) == 3 * int(c['high_entries'])
        assert 0 <= int(c['retained_cells']) <= int(c['injected_cells'])
    by_variant = {v: [c for c in cases if int(c['variant']) == v] for v in (401, 416, 501, 516)}
    for first, grouped in ((401, 416), (501, 516)):
        for one, sixteen in zip(by_variant[first], by_variant[grouped]):
            assert one['id'] == sixteen['id'] and int(sixteen['pending']) == int(one['pending']) // 16
    for first, compact in ((401, 501), (416, 516)):
        for old, new in zip(by_variant[first], by_variant[compact]):
            assert all(old[k] == new[k] for k in ('id', 'result', 'reads', 'input_reads', 'accept_reads', 'calls', 'pending'))

    for v, rows in by_variant.items():
        clean = [r for r in rows if r['high_bits'] == '0']
        dirty = [r for r in rows if r['high_bits'] == '1']
        assert len(clean) == len(dirty) == 1961
        for low, high in zip(clean, dirty):
            assert all(low[k] == high[k] for k in ('id', 'result', 'reads', 'calls', 'pending'))
    measurements = []
    widths = []
    normalizations = []
    executions = []
    layout = []
    graph = []
    transfers = []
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
            spills = slots - 6
        conflicts = 0
        if v >= 200:
            index = lines.index('sharing_layout,previous_slots,previous_bytes,colors,new_slots,new_bytes')
            tag, previous_slots, previous_bytes, colors, slots, record = lines[index+1].split(',')
            slots, record, colors = map(int, (slots, record, colors))
            assert (slots, record, colors) == (12, 96, 6)
            strategy = 'store_removed' if v >= 500 else 'store_retained'
            transfer_start = lines.index('transfer_source,transfer_destination,conversion,interferes,baseline_same,selected_same') + 1
            first = lines.index('shared_cell,direct_phases,future_phases,color,new_slot') + 1
            last = lines.index('graph_left,graph_right,interferes,phase_only_same,selected_same,witness')
            current_layout = [dict(strategy=strategy, cell=r[0], direct_phases=r[1], future_phases=r[2], color=r[3], new_slot=r[4]) for r in csv.reader(lines[first:last])]
            current_graph = [dict(strategy=strategy, left=r[0], right=r[1], interferes=r[2], phase_only_same=r[3], selected_same=r[4], witness=r[5]) for r in csv.reader(lines[last+1:index])]
            assert len(current_layout) == 8 and len(current_graph) == 28
            current_transfers = [dict(strategy=strategy, source=r[0], destination=r[1], conversion=r[2], interferes=r[3], baseline_same=r[4], selected_same=r[5]) for r in csv.reader(lines[transfer_start:first-1])]
            if v in (401, 501):
                layout.extend(current_layout)
                graph.extend(current_graph)
                transfers.extend(current_transfers)
            else:
                assert current_layout == [r for r in layout if r['strategy'] == strategy]
                assert current_graph == [r for r in graph if r['strategy'] == strategy]
                assert current_transfers == [r for r in transfers if r['strategy'] == strategy]
            conflicts = sum(r['interferes'] == r['selected_same'] == '1' for r in current_graph)
            assert conflicts == 0
            spills = colors
        observation_start = lines.index('cell_observation,physical_slot,observed_bits,loads,stores') + 1
        observation_end = next(i for i, line in enumerate(lines) if line.startswith('byte_cells_mask,'))
        byte_mask = int(lines[observation_end].split(',')[1])
        current_widths = [dict(strategy=strategy, physical_slot=r[1], observed_bits=r[2], loads=r[3], stores=r[4]) for r in csv.reader(lines[observation_start:observation_end])]
        assert len(current_widths) == 6
        assert byte_mask == sum(1 << int(r['physical_slot']) for r in current_widths if r['observed_bits'] == '8')
        assert byte_mask.bit_count() == 3
        normal_start = lines.index('normalization_source,normalization_destination,observed_bits,stored_bits,eligible,removed') + 1
        normal_end = lines.index('normalization_summary,candidates,removed')
        candidates, removed = map(int, lines[normal_end+1].split(',')[1:])
        current_norms = [dict(strategy=strategy, source=r[0], destination=r[1], observed_bits=r[2], stored_bits=r[3], eligible=r[4], removed=r[5]) for r in csv.reader(lines[normal_start:normal_end])]
        assert candidates == len(current_norms) == 2
        assert sum(int(r['eligible']) for r in current_norms) == 1
        assert removed == sum(int(r['removed']) for r in current_norms) == int(v >= 500)
        if q == 1:
            widths.extend(current_widths)
            normalizations.extend(current_norms)
        else:
            assert current_widths == [r for r in widths if r['strategy'] == strategy]
            assert current_norms == [r for r in normalizations if r['strategy'] == strategy]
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
        # Full disassembly includes local branch labels inside the step.
        with tempfile.TemporaryDirectory(prefix='proto-copy-') as temp:
            obj = Path(temp) / f'{v}.o'
            obj.write_bytes(gzip.decompress((raw / f'{v}.o.gz').read_bytes()))
            argv = ['llvm-objdump-18', '-d', '--no-show-raw-insn', str(obj)]
            dump = subprocess.run(argv, capture_output=True, check=True)
            (raw / f'object-{v}.log.gz').write_bytes(gzip.compress(
                json.dumps(dict(argv=argv, rc=dump.returncode)).encode() + b'\n' + dump.stdout + dump.stderr))
        step_dump = re.search(r'<strpbrk_step>:\n(.*?)(?=\n[0-9a-f]+ <(?:parser_group_16|strpbrk_entry)>:|\nDisassembly of section|\Z)', dump.stdout.decode(), re.S).group(1)
        record_loads = re.findall(r'r\d+ = \*\(u64 \*\)\(r6 \+', step_dump)
        record_stores = re.findall(r'\*\(u64 \*\)\(r6 \+[^\n]+ = r\d+', step_dump)
        assert record_loads and record_stores
        assert len(record_loads) + len(record_stores) == sum("*(u" in line for line in step_dump.splitlines())
        row = dict(variant=strategy, variant_id=v, quantum=q,
                   load_rc=admission['rc'], instructions=admission['instructions'],
                   jit_bytes=admission['jit_bytes'], map_bytes=admission['map_bytes'],
                   record_slots=slots, record_bytes=record, source_loops=loops,
                   byte_cells_mask=byte_mask, normalization_candidates=candidates, removed_normalizations=removed,
                   verifier_record_bytes=int(signature.group(1)),
                   remaining_loops=remaining, cuts=cuts, persistent_spills=spills,
                   promoted_cells=promoted, sharing_conflicts=conflicts, processed=work, limit=limit,
                   total_states=total, peak_states=peak, max_states_per_insn=maximum,
                   independently_verified_step=step, independently_verified_group=group,
                   independently_verified_reader=reader,
                   step_bpf_instructions=len(re.findall(r"^\s*\d+:", step_dump, re.M)),
                   step_bpf_record_load_sites=len(record_loads),
                   step_bpf_record_store_sites=len(record_stores),
                   record_load_sites=len(re.findall(r'\bload i64,', body)),
                   record_store_sites=len(re.findall(r'^\s*store ', body, re.M)),
                   cases=len(selected))
        row.update({k: sum(int(c[k]) for c in selected) for k in ('reads', 'input_reads', 'accept_reads', 'calls', 'pending')})
        row.update(maximum_reads=max(int(c['reads']) for c in selected),
                   maximum_pending=max(int(c['pending']) for c in selected),
                   matches=sum(int(c['result']) != NULL_RESULT for c in selected),
                   null_results=sum(int(c['result']) == NULL_RESULT for c in selected),
                   errors=sum(sum(int(value) for key, value in c.items() if key.endswith('_errors')) for c in selected), raw=str(raw))
        row.update({k: sum(int(c[k]) for c in selected) for k in ('high_entries', 'injected_cells', 'retained_cells')})
        measurements.append(row)
        for high in ('0', '1'):
            selected_mode = [c for c in selected if c['high_bits'] == high]
            execution = dict(variant=strategy, variant_id=v, quantum=q, high_bits=high, cases=len(selected_mode))
            execution.update({k: sum(int(c[k]) for c in selected_mode) for k in ('reads', 'input_reads', 'accept_reads', 'calls', 'pending', 'high_entries', 'injected_cells', 'retained_cells')})
            execution.update(errors=sum(sum(int(value) for key, value in c.items() if key.endswith('_errors')) for c in selected_mode), raw=str(raw))
            executions.append(execution)

    small = ['', 'a', 'b', 'ab', 'ba', 'aaa', 'bbb', 'aba', 'bab', 'abc', 'cba', 'xyz', 'axbycz', '!a!', 'a,b', ' ', ',,', 'Qxy', 'xyQ', 'Q']
    examples = []
    for ident in (0, 80+3, 60+2, 60+4, 360+19, 340+19, 20, 400, 401):
        n = native[ident]
        text = small[ident // 20] if ident < 400 else '' if ident == 400 else '\\0unread'
        accept = small[ident % 20] if ident < 400 else 'NULL'
        examples.append(dict(id=ident, input=text, accept=accept,
                             result_offset='NULL' if int(n['result']) == NULL_RESULT else n['result'],
                             reads=n['reads'], input_reads=n['input_reads'], accept_reads=n['accept_reads']))
    attempts = []
    if args.initial:
        initial = args.initial
        failure = gzip.decompress((initial / 'control-build.log.gz').read_bytes()).decode()
        assert 'misleading indentation' in failure and '"rc": 1' in failure
        assert not (initial / 'native-command.json.gz').exists()
        attempts.append(dict(attempt=1, native_rc='not_run', compiled_rc='not_run', cases=0,
                             errors='not_run', diagnostic='host controller build rejects unbraced nested test loops under -Werror; no guest runs', raw=str(initial)))
    attempts.append(dict(attempt=len(attempts)+1, native_rc=read('native/control.rc').strip(),
                         compiled_rc=read('compiled/control.rc').strip(), cases=len(cases),
                         errors=0, diagnostic='four forms admit and both resume modes match separate original Linux execution', raw=str(raw)))
    for name, rows in [('measurements.csv', measurements), ('execution.csv', executions),
                       ('clean-cases.csv', [c for c in cases if c['high_bits'] == '0']),
                       ('high-bit-cases.csv', [c for c in cases if c['high_bits'] == '1']),
                       ('native.csv', native), ('selected-cases.csv', examples),
                       ('cell-widths.csv', widths), ('normalizations.csv', normalizations), ('attempts.csv', attempts)]:
        with (HERE / name).open('w', newline='') as out:
            writer = csv.DictWriter(out, fieldnames=rows[0].keys(), lineterminator='\n')
            writer.writeheader()
            writer.writerows(rows)
        assert (HERE / name).stat().st_size <= 1000000
    print(f'{len(native):,} native cases; {len(cases):,} JIT completions; {sum(int(c["reads"]) for c in cases):,} ordered byte reads; zero errors')


if __name__ == '__main__':
    main()
