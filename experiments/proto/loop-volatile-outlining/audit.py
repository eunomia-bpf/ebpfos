#!/usr/bin/env python3
"""Extract guest comparisons and call targets without assuming helper order."""
import argparse
import gzip
import json
import re
import struct
import tarfile
from pathlib import Path


def code_bytes(text):
    return b''.join(bytes.fromhex(chunk) for chunk in
                    re.findall(r'^\s*\d+:\s+((?:[0-9a-f]{2} ?)+)\s+', text, re.M))


def audit(out):
    report = json.loads(gzip.decompress((out / 'results.json.gz').read_bytes()))
    checks = []
    with tarfile.open(out / 'kvm/loop-volatile-outlining.tar.gz', 'r:gz') as archive:
        for row in report['cases']:
            mode, case = row['mode'], row['case']
            loader = archive.extractfile(f'./{mode}.libbpf').read().decode()
            comparisons = [line for line in loader.splitlines() if line.startswith('comparison ')]
            assert len(comparisons) == row['comparisons']
            assert all(re.search(r'got=(\d+) expected=\1 observed=(\d+) expected_observed=\2$', line) for line in comparisons)
            counts = [int(re.search(r' count=(\d+)', line)[1]) for line in comparisons]
            check = dict(case=case, matched_comparisons=len(comparisons),
                         matched_observed_values=len(comparisons), zero_count_cases=counts.count(0),
                         count_above_63_cases=sum(count > 63 for count in counts),
                         maximum_count=max(counts) if counts else '', native_total_steps=sum(counts))
            check.update({f'remainder_{i}_cases': sum(count % 16 == i for count in counts) for i in range(16)})
            check.update({f'group_{i}_cases': sum(count // 16 == i for count in counts) for i in range(8)})
            if row['rc'] == 0:
                translated = archive.extractfile(f'./{mode}.xlated').read()
                assert len(translated) == row['translated_slots'] * 8
                offsets = row['function_offsets']
                assert offsets == sorted(set(offsets)) and offsets[0] == 0
                calls = []
                for slot in range(row['translated_slots']):
                    opcode, registers, offset, immediate = struct.unpack_from('<BBhi', translated, slot * 8)
                    if opcode == 0x85 and registers >> 4 == 1:
                        # Stock prepare_dump_pseudo_call publishes subprog ID in
                        # imm and the short relative offset in off. This is not
                        # the submitted ELF call encoding; never modify input.
                        assert 0 <= immediate < len(offsets)
                        calls.append(dict(slot=slot, subprog_id=immediate,
                                          relative_offset=offset, target=offsets[immediate],
                                          relative_target=slot + 1 + offset))
                bounds = offsets + [row['translated_slots']]
                def local_calls(start):
                    end = bounds[bounds.index(start) + 1]
                    return [call for call in calls if start <= call['slot'] < end]
                entry_calls = local_calls(0)
                assert len(entry_calls) == 1
                recurrence_start = entry_calls[0]['target']
                assert recurrence_start in offsets
                recurrence_calls = local_calls(recurrence_start)
                names = {0: 'entry', recurrence_start: 'recurrence'}
                if recurrence_calls:
                    targets = sorted(set(call['target'] for call in recurrence_calls))
                    assert len(targets) == 1 and targets[0] in offsets
                    names[targets[0]] = 'step'
                assert set(names) == set(offsets)
                functions = {}
                for start, name in names.items():
                    end = bounds[bounds.index(start) + 1]
                    functions[name] = dict(offset=start, slots=end-start, calls=len(local_calls(start)),
                        stores=sum(translated[i*8] == 0x7b for i in range(start, end)))
                check.update(loaded_functions=functions, loaded_calls=calls,
                    loaded_call_offset_targets_match=all(call['target'] == call['relative_target'] for call in calls),
                    loaded_function_sizes_match_emitted=all(functions[name]['slots'] == fact['slots']
                        for name, fact in row['functions'].items()))
            checks.append(check)
    serial = gzip.decompress((out / 'kvm/loop-volatile-outlining.serial.gz').read_bytes()).decode()
    result = dict(cases=checks, comparisons=sum(row['matched_comparisons'] for row in checks),
                  guest_identity=re.findall(r'Linux \([^)]*\) [^\r\n]+', serial), complete='WK_COMPLETE' in serial)
    assert result['complete'] and result['guest_identity']
    (out / 'audit.json.gz').write_bytes(gzip.compress(json.dumps(result, indent=2).encode(), compresslevel=6))
    return result


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--out', type=Path, required=True)
    print(json.dumps(audit(parser.parse_args().out), indent=2))
