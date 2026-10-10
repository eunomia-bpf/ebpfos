#!/usr/bin/env python3
"""Read actual guest comparisons and loaded callee bytes from the saved run."""
import argparse
import gzip
import json
import re
import tarfile
from pathlib import Path


def audit(out):
    report = json.loads(gzip.decompress((out / 'results.json.gz').read_bytes()))
    checks = []
    with tarfile.open(out / 'kvm/loop-volatile-grouping.tar.gz', 'r:gz') as archive:
        for row in report['cases']:
            mode, case = row['mode'], row['case']
            loader = archive.extractfile(f'./{mode}.libbpf').read().decode()
            comparisons = [line for line in loader.splitlines() if line.startswith('comparison ')]
            assert len(comparisons) == row['comparisons']
            assert all(re.search(r'got=(\d+) expected=\1 observed=(\d+) expected_observed=\2$', line) for line in comparisons)
            counts = [int(re.search(r' count=(\d+)', line)[1]) for line in comparisons]
            check = dict(case=case, matched_comparisons=len(comparisons), load_rc=row['rc'],
                         matched_observed_values=len(comparisons),
                         odd_count_cases=sum(count & 1 for count in counts),
                         even_nonzero_count_cases=sum(count > 0 and count % 2 == 0 for count in counts),
                         zero_count_cases=counts.count(0))
            check.update({f'remainder_{remainder}_cases': sum(count % 32 == remainder for count in counts)
                          for remainder in range(32)})
            check['nonzero_group_cases'] = sum(count >= row['steps_per_iteration'] for count in counts)
            check['count_above_63_cases'] = sum(count > 63 for count in counts)
            check['maximum_count'] = max(counts) if counts else ''
            check.update({f'group_{groups}_cases': sum(count // row['steps_per_iteration'] == groups for count in counts)
                          for groups in range(8)})
            if row['rc'] == 0:
                translated = archive.extractfile(f'./{mode}.xlated').read()
                loaded_body = translated[-row['callee_slots'] * 8:]
                text = gzip.decompress((out / (case + '-disassembly.gz')).read_bytes()).decode()
                callee = text.split('Disassembly of section .text:', 1)[1].split('Disassembly of section raw_tp', 1)[0]
                emitted_body = b''.join(bytes.fromhex(chunk) for chunk in
                                       re.findall(r'^\s*\d+:\s+((?:[0-9a-f]{2} ?)+)\s+', callee, re.M))
                relocations = [int(offset, 16) // 8 for offset in
                               re.findall(r'^\s*([0-9a-f]+):\s+R_BPF_64_64\s+data\b', callee, re.M)]
                changed = [i for i in range(row['callee_slots'])
                           if loaded_body[i*8:(i+1)*8] != emitted_body[i*8:(i+1)*8]]
                relocation_slots = {i + half for i in relocations for half in [0, 1]}
                check.update(data_relocation_slots=relocations, loaded_changed_slots=changed,
                             loaded_matches_except_data_relocations=(len(loaded_body) == len(emitted_body)
                                 and all(i in relocation_slots for i in changed)))
                check.update(loaded_callee_matches_emitted=loaded_body == emitted_body,
                             loaded_callee_opcodes=[hex(op) for op in loaded_body[::8]])
            checks.append(check)
    serial = gzip.decompress((out / 'kvm/loop-volatile-grouping.serial.gz').read_bytes()).decode()
    result = dict(cases=checks, comparisons=sum(row['matched_comparisons'] for row in checks),
                  guest_identity=re.findall(r'Linux \([^)]*\) [^\r\n]+', serial),
                  complete='WK_COMPLETE' in serial)
    assert result['complete'] and result['guest_identity']
    (out / 'audit.json.gz').write_bytes(gzip.compress(json.dumps(result, indent=2).encode(), compresslevel=6))
    return result


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--out', type=Path, required=True)
    print(json.dumps(audit(parser.parse_args().out), indent=2))
