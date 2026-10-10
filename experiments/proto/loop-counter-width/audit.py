#!/usr/bin/env python3
"""Audit saved KVM comparisons and refresh IR metadata using the named callee."""
import argparse
import gzip
import json
import re
import tarfile
from pathlib import Path


def packed(path, data):
    path.write_bytes(gzip.compress(data, compresslevel=6))


def audit(out):
    initial = out / 'results-initial.json.gz'
    if not initial.exists():
        initial.write_bytes((out / 'results.json.gz').read_bytes())
    report = json.loads(gzip.decompress(initial.read_bytes()))
    checks = []
    with tarfile.open(out / 'kvm/counter-width.tar.gz', 'r:gz') as archive:
        for row in report['cases']:
            mode, case = row['mode'], row['case']
            ir = gzip.decompress((out / (case + '-optimized-ir.gz')).read_bytes()).decode()
            function = re.search(r'^define[^\n]*@recurrence\([^\n]*\).*?^}', ir, re.M | re.S)[0]
            row['callee_phi_integer_types'] = re.findall(r'phi (i[0-9]+)', function)
            assert ('i32' in row['callee_phi_integer_types']) == (row['counter_bits'] == 32)
            loader = archive.extractfile(f'./{mode}.libbpf').read().decode()
            comparisons = [line for line in loader.splitlines() if line.startswith('comparison ')]
            assert len(comparisons) == row['comparisons'] == 4096
            assert all(re.search(r'got=(\d+) expected=\1$', line) for line in comparisons)
            assert row['rc'] == 0
            translated = archive.extractfile(f'./{mode}.xlated').read()
            # The emitted object places the sole nine-slot callee after entry.
            opcodes = list(translated[-9 * 8::8])
            expected = ([0xbf, 0x54, 0x16, 0xb4, 0x27, 0x07, 0x04, 0xae, 0x95]
                        if row['counter_bits'] == 32 else
                        [0xbf, 0x57, 0x15, 0xb7, 0x27, 0x07, 0x07, 0xad, 0x95])
            assert opcodes == expected
            checks.append(dict(case=case, matched_comparisons=len(comparisons),
                               translated_callee_opcodes=[hex(op) for op in opcodes]))
    here = Path(__file__).resolve().parent
    for name in ['run.py', 'audit.py']:
        packed(out / (name + '-final.gz'), (here / name).read_bytes())
    report['host_audit'] = 'audit.json.gz; phi types selected by named recurrence definition'
    packed(out / 'results.json.gz', json.dumps(report, indent=2).encode())
    serial = gzip.decompress((out / 'kvm/counter-width.serial.gz').read_bytes()).decode()
    audit = dict(cases=checks, comparisons=sum(row['matched_comparisons'] for row in checks),
                 guest_identity=re.findall(r'Linux \([^)]*\) [^\r\n]+', serial),
                 complete='WK_COMPLETE' in serial)
    assert audit['complete'] and audit['guest_identity']
    packed(out / 'audit.json.gz', json.dumps(audit, indent=2).encode())
    return audit


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--out', type=Path, required=True)
    print(json.dumps(audit(parser.parse_args().out), indent=2))
