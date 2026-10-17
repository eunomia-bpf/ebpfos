#!/usr/bin/env python3
"""Extract counted byte reads, integer character conversion and first pointer."""
import argparse
import csv
import gzip
import io
import json
import re
import struct
from pathlib import Path

HERE = Path(__file__).resolve().parent


def elf_sections(blob):
    assert blob[:6] == b'\x7fELF\x02\x01'
    offset = struct.unpack_from('<Q', blob, 40)[0]
    stride, count, names = struct.unpack_from('<HHH', blob, 58)
    headers = [struct.unpack_from('<IIQQQQIIQQ', blob, offset+i*stride) for i in range(count)]
    names = blob[headers[names][4]:headers[names][4]+headers[names][5]]
    return {names[h[0]:].split(b'\0',1)[0].decode():blob[h[4]:h[4]+h[5]] for h in headers if h[1] != 8}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--raw', type=Path, required=True)
    parser.add_argument('--failed', type=Path, nargs='*', default=[])
    parser.add_argument('--out', type=Path, default=HERE)
    args = parser.parse_args()

    def read(name, folder=args.raw):
        return gzip.decompress((folder / (name + '.gz')).read_bytes()).decode()

    def rows(name, folder=args.raw):
        return list(csv.DictReader(io.StringIO(read(name, folder))))

    def write(name, data):
        with (args.out / name).open('w') as stream:
            writer = csv.DictWriter(stream, fieldnames=list(data[0]), lineterminator='\n')
            writer.writeheader()
            writer.writerows(data)
        assert (args.out / name).stat().st_size <= 1000000

    assert read('native/control.rc').strip() == read('compiled/control.rc').strip() == '0'
    native, cases = rows('native/cases.csv'), rows('compiled/cases.csv')
    assert len(native) == 1226 and len(cases) == 2452
    assert rows('compiled/verdict.csv') == [dict(cases=str(len(cases)), admitted='2', errors='0')]
    lines = read('native/oracle.txt').splitlines()
    assert len(lines) == len(native)
    for original, line in zip(native, lines):
        words = list(map(int, line.split()))
        ident, result, count = words[:3]
        indices, values = words[3::2], words[4::2]
        assert ident == int(original['id']) and len(indices) == len(values) == count == int(original['reads'])
        assert original['result'] == original['traced_result'] == original['model'] == str(result)
        assert original['errors'] == original['input_errors'] == '0'
        extent,start,target = int(original['bytes']),int(original['start']),int(original['byte_value'])
        assert target == int(original['character']) & 255
        expected_count = result-(0x100000000+start)+1 if result else extent
        assert count == expected_count and indices == list(range(start,start+count))
        if result:
            assert values[-1] == target and result == 0x100000000+indices[-1]
            assert all(value!=target for value in values[:-1])
        else:
            assert all(value!=target for value in values)
        original.update(backedges=sum(value!=target for value in values),found=int(bool(result)))
    for row in cases:
        original = native[int(row['id'])]
        assert all(row[key] == original[key] for key in ('bytes','start','pattern','character','byte_value','null_input','result','reads'))
        assert row['result'] == row['oracle']
        assert all(int(value) == 0 for key, value in row.items() if key.endswith('_errors'))
        assert int(row['pending']) == original['backedges']//int(row['quantum'])
        assert int(row['calls']) == int(row['pending']) + 3
    measurements = []
    for admission in rows('compiled/admission.csv'):
        q = int(admission['quantum'])
        log = read(f'compiled/{q}-verifier.log')
        stats = re.findall(r'processed (\d+) insns \(limit (\d+)\) max_states_per_insn (\d+) total_states (\d+) peak_states (\d+)', log)[-1]
        assert stats[1] == '1000000'
        shape = read(f'shape-{q}.log').splitlines()
        at = shape.index('slots,bytes,source_loops,step_loops,cuts,spill_values')
        cells, size, loops, remaining, cuts, spills = map(int, shape[at+1].split(','))
        selected = [row for row in cases if int(row['quantum']) == q]
        independent = int("('search_step') is safe for any args" in log)
        if q:
            assert admission['rc'] == '0' and independent and cuts == 1 and remaining == 0
        else:
            assert admission['rc'] != '0'
        measurements.append(dict(quantum=q, load_rc=admission['rc'], instructions=admission['instructions'],
                                 jit_bytes=admission['jit_bytes'], map_bytes=admission['map_bytes'],
                                 record_cells=cells, record_bytes=size, spills=spills, source_loops=loops,
                                 remaining_loops=remaining, cuts=cuts, processed=stats[0], limit=stats[1],
                                 total_states=stats[3], peak_states=stats[4], independently_verified_step=independent,
                                 independently_verified_group=int("('parser_group_16') is safe for any args" in log),
                                 cases=len(selected), reads=sum(int(row['reads']) for row in selected),
                                 pending=sum(int(row['pending']) for row in selected),
                                 maximum_pending=max([int(row['pending']) for row in selected] or [0]),
                                 errors=0, rejection=next((reason for reason in ('infinite loop detected','The sequence of 8193 jumps is too complex.','Processed 1000001 insn') if reason in log),''), raw=str(args.raw)))
    shape = read('shape-1.log').splitlines()
    write('boundaries.csv', [dict(latch=fields[1], header=fields[2], phase=1,
                                   after='nonmatching byte; save advanced cursor and decremented count; resume zero-count test',
                                   raw=str(args.raw)) for line in shape
                             if len(fields := line.split(',')) == 3 and fields[0] == 'source_edge'])
    selection=json.loads(read('selection.json'))
    write('priority.csv',[dict(function='memchr',wk_run=selection['wk_run'],
                               cause=selection['blocker']['cause'],wk_state=selection['blocker']['state'],
                               overlapping_BusyBox_paths=selection['blocker']['functions'],
                               trace_root=selection['trace_root']['function'],trace_root_events=selection['trace_root']['events'],
                               path=' -> '.join(selection['path']),direct_callee_events='unmeasured',
                               previous_measured_readmes=len(selection['previous_measured_readmes']),
                               archive=selection['archive'],member=selection['member'],raw=str(args.raw))])
    write('measurements.csv', measurements)
    write('native.csv', native)
    write('cases.csv', cases)
    write('coverage.csv',[dict(native_cases=len(native),compiled_comparisons=len(cases),
                               zero_length=sum(row['bytes']=='0' for row in native),
                               null_empty_input=sum(row['null_input']=='1' for row in native),
                               matches=sum(row['found'] for row in native),
                               misses=sum(not row['found'] for row in native),
                               out_of_byte_characters=sum(not 0<=int(row['character'])<=255 for row in native),
                               zero_byte_searches=sum(row['byte_value']=='0' for row in native),
                               post_extent_only=sum(row['pattern']=='6' for row in native),
                               maximum_count=max(int(row['bytes']) for row in native),source_count_width=64,errors=0)])
    # Matching low-byte character triples should give the same pointer/read count.
    triples = {}
    for row in native:
        if row['pattern']=='5' and row['start']=='3':
            triples.setdefault(row['byte_value'],[]).append(row)
    assert len(triples)==256 and all(len(group)==3 for group in triples.values())
    conversions=[]
    for byte,group in triples.items():
        assert len({(row['result'],row['reads']) for row in group})==1
        conversions.append(dict(byte_value=byte,characters=';'.join(row['character'] for row in group),
                                result=group[0]['result'],reads=group[0]['reads'],errors=0))
    write('character-conversions.csv',conversions)
    attempts=[]
    for folder in args.failed:
        prior=rows('compiled/cases.csv',folder)
        failures=[row for row in prior if any(int(value) for key,value in row.items() if key.endswith('_errors'))]
        assert read('native/control.rc',folder).strip()=='0'
        assert all(row['quantum']=='1' and int(row['pending'])==4096 for row in failures)
        assert all(row['pending_result_errors']=='0' and row['access_errors']=='0' and row['input_errors']=='0' for row in prior)
        attempts.append(dict(raw=str(folder),scope='old compiled-driver ceiling; source stays pending',
                             native_rc=0,compiled_rc=read('compiled/control.rc',folder).strip(),
                             attempted_comparisons=len(prior),failed_requests=len(failures),
                             error_fields=sum(int(value) for row in prior for key,value in row.items() if key.endswith('_errors')),
                             primitive_driver_ceiling=4096,native_reused=0))
    attempts.append(dict(raw=str(args.raw),scope='compiled-driver ceiling repaired; final comparisons counted once',
                         native_rc=0,compiled_rc=0,attempted_comparisons=len(cases),failed_requests=0,error_fields=0,
                         primitive_driver_ceiling=32768,native_reused=int((args.raw/'native-reuse.json.gz').exists())))
    write('attempts.csv', attempts)
    code = []
    for folder in args.failed:
        for q in (0,1,16):
            old = gzip.decompress((folder/(str(q)+'.o.gz')).read_bytes())
            new = gzip.decompress((args.raw/(str(q)+'.o.gz')).read_bytes())
            before, after = elf_sections(old), elf_sections(new)
            for section in ('.text','tc','.rel.text','.reltc'):
                assert before[section] == after[section]
                code.append(dict(before=str(folder),after=str(args.raw),quantum=q,section=section,
                                 bytes=len(before[section]),identical=1,whole_ELF_identical=int(old==new),
                                 scope='driver ceiling repair; executable instructions and relocations unchanged'))
    if code:
        write('code-comparison.csv',code)
    for folder in [args.raw, *args.failed]:
        (folder/'extract.py.gz').write_bytes(gzip.compress(Path(__file__).read_bytes(), mtime=0))
    print(json.dumps(dict(native_cases=len(native), compiled_comparisons=len(cases),
                          reads=sum(int(row['reads']) for row in cases), measurements=measurements), indent=2))


if __name__ == '__main__':
    main()
