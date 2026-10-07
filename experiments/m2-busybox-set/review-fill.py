#!/usr/bin/env python3
"""Review the original assembly fill's complete private KVM buffer states."""
import argparse
import csv
import hashlib
import importlib
import io
import json
from pathlib import Path
from canonical import selection
from closure_evidence import cases, join

guest_cases = importlib.import_module('review-module-store').guest_cases


def review(text):
    observed = cases(text)
    keys = {(arm, seed) for arm in range(2) for seed in range(512)}
    if set(observed) != keys:
        raise ValueError('missing or unexpected fill case bank')
    for arm, seed in sorted(keys):
        destination = bytearray(((i * 3 + seed * 7) ^ 0xa5) & 255 for i in range(128))
        source = bytes(((i * 17 + seed * 11) ^ 0x5a) & 255 for i in range(128))
        offset, length = 8 + ((seed >> 4) & 7), seed % 97
        destination[offset:offset + length] = bytes([seed & 255]) * length
        expected = (0, 0) + tuple(int.from_bytes(buffer[i:i + 8], 'little')
                                 for buffer in [destination, source] for i in range(0, 128, 8))
        if observed[arm, seed] != expected:
            raise ValueError('fill state differs at ' + str((arm, seed)))
    return {'cases': 1024, 'buffer_bytes_per_case': 256,
            'buffer_bytes_checked': 262144, 'reported_values_checked': 34816,
            'destination_offsets': 8, 'length_range': [0, 96], 'differences': 0}


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--raw', type=Path, required=True)
    raw = p.parse_args().raw
    pilot = raw / 'p-asm-set-scaled-20261007'
    manifest, _ = selection()
    comparisons = json.loads((raw / 'replay-comparison.json').read_text())
    for name, row in comparisons.items():
        if row != {'byte_identical': True, 'sha256': digest(pilot / name)}:
            raise ValueError('compiler replay differs: ' + name)
        if (pilot / name).read_bytes() != (pilot / ('replayed-' + name)).read_bytes():
            raise ValueError('replayed artifact differs: ' + name)
    loaded = pilot / 'canonical-load'
    if (loaded / 'closure.o').read_bytes() != (pilot / 'closure.o').read_bytes():
        raise ValueError('fresh load used a different object')
    if json.loads((loaded / 'canonical.json').read_text())['image_sha256'] != manifest['image_sha256']:
        raise ValueError('fresh load used a different image')
    text = (loaded / 'load-kvm.log').read_text()
    if any(m not in text for m in ['M2_CPUS=4', 'M2_LOAD_RC=0', 'LOAD_COMPLETE']):
        raise ValueError('fresh four-vCPU canonical load incomplete')
    body = next(r for r in json.loads((raw / 'assembly-census.json').read_text())['functions']
                if r['function'] == 'memset_orig')
    if body['size'] != 172 or body['decoded_bytes'] != 172 or not any(
            c['nonrelocated_bytes_match'] for c in body['source_candidates']):
        raise ValueError('original matching-image assembly body differs')
    native, bpf = guest_cases(pilot, 'native'), guest_cases(pilot, 'bpf')
    numeric = {'native': review(native), 'bpf': review(bpf)}
    rows = [r for r in csv.DictReader((raw / 'lifted-graph.log').open(), delimiter='\t')
            if r['caller'] == 'memset_orig']
    stream = io.StringIO()
    writer = csv.DictWriter(stream, fieldnames=['caller', 'callee', 'kind'], delimiter='\t', lineterminator='\n')
    writer.writeheader(); writer.writerows(rows)
    summary = {'functions': ['memset_orig'], 'compiled': 1, 'admitted': 1,
               'running': 1, 'external_source_dependencies': 0, 'cases': 1024,
               'differences': 0, 'fixture_case_groups': ['fill-bank-0', 'fill-bank-1']}
    qualified = join(stream.getvalue(), (raw / 'final-graph.log').read_text(),
                     json.loads((loaded / 'verified-bodies.json').read_text()), native, bpf, summary,
                     markers=('ASM_CPUS=4', 'ASM_RC=0'))
    for row in qualified:
        row.update({'producer_revision': '0e7eaec0', 'source_evidence': str(raw) + '.tar.gz',
                    'canonical_admission_evidence': str(raw) + '.tar.gz',
                    'canonical_admission_member': raw.name + '/p-asm-set-scaled-20261007/canonical-load',
                    'object_sha256': digest(pilot / 'closure.o'), 'source_replay': comparisons,
                    'numeric_state_review': numeric['bpf'], 'source_attribution': body,
                    'execution_scope': 'Recorded separate native canonical #10 and BPF b809cfaaf37b-dirty #63 guests; BPF execution-image hash not recorded.',
                    'context': 'Private 128-byte destination and source buffers; fill lengths0..96 and eight offsets; both input banks repeat the same512 seeds. Complete buffer bytes and returned-pointer identity checked. Arbitrary lengths, kernel objects, exceptional accesses and concurrent contexts unmeasured.'})
    (raw / 'numeric-review.json').write_text(json.dumps(numeric, indent=2) + '\n')
    (raw / 'joined-selections.json').write_text(json.dumps(qualified, indent=2) + '\n')
    print(json.dumps({'functions': qualified[0]['admitted_source_functions'], 'numeric_review': numeric}))


if __name__ == '__main__':
    main()
