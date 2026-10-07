#!/usr/bin/env python3
"""Join original key-erasure closure evidence; structured reports only."""
import argparse
import hashlib
import json
from pathlib import Path
from canonical import selection
from closure_evidence import join
from key_erasure_state_review import review


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--raw', type=Path, required=True)
    parser.add_argument('--producer-revision', required=True)
    args = parser.parse_args()
    raw, p = args.raw, args.raw/'keyerasure'
    loaded = p/'canonical-load'
    manifest, _ = selection()
    if (loaded/'closure.o').read_bytes() != (p/'closure.o').read_bytes():
        raise ValueError('canonical load used another object')
    if json.loads((loaded/'canonical.json').read_text())['image_sha256'] != manifest['image_sha256']:
        raise ValueError('canonical admission image differs')
    if any(marker not in (loaded/'load-kvm.log').read_text()
           for marker in ('M2_CPUS=4', 'M2_LOAD_RC=0', 'LOAD_COMPLETE')):
        raise ValueError('canonical stock KVM admission did not complete')
    ids = json.loads((p/'identities.json').read_text())
    for key in ('ir', 'btf', 'config'):
        if ids[manifest[key]] != manifest[key+'_sha256']:
            raise ValueError('original source input differs')
    replay = json.loads((p/'replay-comparison.json').read_text())
    for name, row in replay.items():
        if row != {'byte_identical': True, 'sha256': digest(p/name)} or (
                (p/name).read_bytes() != (p/('replayed-'+name)).read_bytes()):
            raise ValueError('original data/compiler replay differs: '+name)
    rebuilt = json.loads((p/'frozen-replay-comparison.json').read_text())
    for name, row in rebuilt.items():
        if row != {'byte_identical': True, 'sha256': digest(p/name)} or (
                (p/name).read_bytes() != (p/'frozen-replay'/name).read_bytes()):
            raise ValueError('rebuilt C++ producer replay differs: '+name)
    source = (p/'fresh-source-graph.tsv').read_text()
    final = (p/'fresh-final-graph.tsv').read_text()
    if source != (p/'source-closure.log').read_text() or final != (p/'final-closure.log').read_text():
        raise ValueError('read-only named body graph differs')
    native, bpf = [(p/(arm+'-kvm.log')).read_text() for arm in ('native', 'bpf')]
    numeric = review(native, bpf)
    summary = json.loads((p/'summary.json').read_text())
    summary['tested_functions'] = ['crng_fast_key_erasure']
    summary['fixture_case_groups'] = ['separate-output', 'state-alias-output']
    rows = join(source, final, json.loads((loaded/'verified-bodies.json').read_text()),
                native, bpf, summary, markers=('U_WRITE_CPUS=4', 'U_WRITE_RC=0'))
    for row in rows:
        row.update({'producer_revision': args.producer_revision,
                    'source_evidence': 'results/u-key-erasure-closures-20261007.tar.gz',
                    'canonical_admission_evidence': str(raw)+'.tar.gz',
                    'canonical_admission_member': raw.name+'/keyerasure/canonical-load',
                    'object_sha256': digest(p/'closure.o'),
                    'source_replay': replay, 'rebuilt_producer_replay': rebuilt,
                    'numeric_state_review': numeric,
                    'execution_verifier': {
                        'source_revision': 'e5604910b',
                        'image_sha256': '171cf5a0b3e34cb7e5f766e4cd75a52ccdf3b009f71593361bad1c177ab100ca',
                        'verifier_source_sha256': ids['/workspaces/repository/kernel/kernel/bpf/verifier.c']}})
    (raw/'joined-selections.json').write_text(json.dumps(rows, indent=2)+'\n')
    (p/'numeric-review.json').write_text(json.dumps(numeric, indent=2)+'\n')
    print(json.dumps({'source_functions': rows[0]['admitted_source_functions'],
                      'selections': len(rows), 'paired_cases': sum(r['paired_cases'] for r in rows)}))


if __name__ == '__main__':
    main()
