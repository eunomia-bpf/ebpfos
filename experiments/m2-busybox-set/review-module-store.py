#!/usr/bin/env python3
"""Review original module-assembly store closure and its private KVM states."""
import argparse
import base64
import csv
import gzip
import hashlib
import io
import json
from pathlib import Path
from canonical import selection
from closure_evidence import cases, join


def review(text):
    observed = cases(text)
    keys = {(arm, seed) for arm in range(2) for seed in range(512)}
    if set(observed) != keys:
        raise ValueError('missing or unexpected module-store case bank')
    for arm, seed in sorted(keys):
        words = [((seed * 0x01010101) ^ (i * 0x1234567) ^ 0xa5a5a5a5) & 0xffffffff
                 for i in range(8)]
        index = seed & 7 if arm else (seed >> 3) & 7
        words[index] = 0x1234
        expected = (0, 0) + tuple(words[2*i] | (words[2*i+1] << 32) for i in range(4))
        if observed[arm, seed] != expected:
            raise ValueError('module-store state differs at ' + str((arm, seed)))
    return {'cases': 1024, 'buffer_bytes_per_case': 32,
            'buffer_bytes_checked': 32768, 'reported_values_checked': 6144,
            'store_positions': 8, 'differences': 0}


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def guest_cases(pilot, arm):
    text = (pilot / (arm + '-kvm.log')).read_text()
    if any(m not in text for m in ['ASM_CPUS=4', 'ASM_RC=0']):
        raise ValueError('recorded guest incomplete: ' + arm)
    encoded = text.split('EXECUTION_BEGIN', 1)[1].split('EXECUTION_END', 1)[0]
    decoded = gzip.decompress(base64.b64decode(encoded)).decode()
    if decoded != (pilot / (arm + '-execution.log')).read_text():
        raise ValueError('decoded guest cases differ: ' + arm)
    return decoded + '\nASM_CPUS=4\nASM_RC=0\n'


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--raw', type=Path, required=True)
    raw = p.parse_args().raw
    pilot = raw / 'p-asm-module-store-20261007'
    manifest, _ = selection()
    comparisons = json.loads((raw / 'replay-comparison.json').read_text())
    for name, row in comparisons.items():
        if row != {'byte_identical': True, 'sha256': digest(pilot / name)}:
            raise ValueError('original/module compiler replay differs: ' + name)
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
    data = json.loads((raw / 'census-with-module.json').read_text())
    body = next(r for r in data['functions'] if r['function'] == 'int3_selftest_callee')
    if body['size'] != 7 or body['decoded_bytes'] != 7 or body['ir_signature'] != 'void (ptr)' or not any(c['nonrelocated_bytes_match'] for c in body['source_candidates']):
        raise ValueError('original image-matching helper body differs')
    actual = json.loads((loaded / 'verified-bodies.json').read_text())
    native = guest_cases(pilot, 'native')
    bpf = guest_cases(pilot, 'bpf')
    numeric = {'native': review(native), 'bpf': review(bpf)}
    # Source roots omit the artificial driver, whose entire final graph is
    # nevertheless checked against actual same-program verifier body records.
    rows = [r for r in csv.DictReader((raw / 'lifted-graph.log').open(), delimiter='\t')
            if r['caller'] == 'int3_selftest_callee']
    stream = io.StringIO()
    writer = csv.DictWriter(stream, fieldnames=['caller', 'callee', 'kind'], delimiter='\t', lineterminator='\n')
    writer.writeheader(); writer.writerows(rows)
    summary = {'functions': ['int3_selftest_callee'], 'compiled': 1, 'admitted': 1,
               'running': 1, 'external_source_dependencies': 0, 'cases': 1024,
               'differences': 0, 'fixture_case_groups': ['low-seed-index', 'high-seed-index']}
    qualified = join(stream.getvalue(), (raw / 'final-graph.log').read_text(), actual,
                     native, bpf, summary, markers=('ASM_CPUS=4', 'ASM_RC=0'))
    for row in qualified:
        row.update({'producer_revision': '4ce8299f', 'source_evidence': str(raw)+'.tar.gz',
                    'canonical_admission_evidence': str(raw)+'.tar.gz',
                    'canonical_admission_member': raw.name+'/p-asm-module-store-20261007/canonical-load',
                    'object_sha256': digest(pilot/'closure.o'), 'source_replay': comparisons,
                    'numeric_state_review': numeric['bpf'], 'source_attribution': body,
                    'execution_scope': 'Recorded separate native canonical #10 and BPF b809cfaaf37b-dirty #63 guests; BPF execution-image hash not recorded.',
                    'context': 'Private 32-byte buffer with eight store positions and unchanged surrounding words; INT3 exceptional entry and arbitrary kernel callers unmeasured.'})
    (raw/'numeric-review.json').write_text(json.dumps(numeric,indent=2)+'\n')
    (raw/'joined-selections.json').write_text(json.dumps(qualified,indent=2)+'\n')
    print(json.dumps({'functions':qualified[0]['admitted_source_functions'], 'numeric_review':numeric}))


if __name__ == '__main__':
    main()
