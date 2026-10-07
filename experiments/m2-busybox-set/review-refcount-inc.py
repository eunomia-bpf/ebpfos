#!/usr/bin/env python3
"""Join replayed LTO counter bodies to saved and fresh KVM evidence."""
import argparse
import csv
import hashlib
import importlib.util
import json
from pathlib import Path
from canonical import selection
from closure_evidence import cases, graph, join, loaded_symbols


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--raw', type=Path, required=True)
    raw = parser.parse_args().raw
    path = raw / 'refinc'
    manifest, _ = selection()
    identities = json.loads((path / 'identities.json').read_text())
    for key in ['ir', 'btf', 'config']:
        if identities[manifest[key]] != manifest[key + '_sha256']:
            raise ValueError('original source input differs: ' + key)
    producer_files = {}
    for name, expected in identities.items():
        if '/tools/componentizer/' in name:
            frozen = raw / 'frozen-producers/cbced828' / Path(name).relative_to('/workspaces/repository')
            if digest(frozen) != expected:
                raise ValueError('committed C++ producer differs: ' + name)
            producer_files[name] = expected
    comparisons = json.loads((raw / 'replay-comparison.json').read_text())
    for name, row in comparisons.items():
        if row != {'byte_identical': True, 'sha256': digest(path / name)} or (path / name).read_bytes() != (path / ('replayed-' + name)).read_bytes():
            raise ValueError('original/compiler replay differs: ' + name)
    for name in ['source-closure', 'final-closure', 'function-names']:
        if (raw / ('replay-' + name + '.log')).read_bytes() != (path / (name + '.log')).read_bytes():
            raise ValueError('read-only C++ body report differs: ' + name)
    loaded = path / 'canonical-load'
    if (loaded / 'closure.o').read_bytes() != (path / 'closure.o').read_bytes():
        raise ValueError('fresh canonical stock load used another object')
    if json.loads((loaded / 'canonical.json').read_text())['image_sha256'] != manifest['image_sha256']:
        raise ValueError('fresh canonical stock load used another image')
    kvm = (loaded / 'load-kvm.log').read_text()
    if any(marker not in kvm for marker in ['M2_CPUS=4', 'M2_LOAD_RC=0', 'LOAD_COMPLETE']):
        raise ValueError('fresh canonical stock load did not complete')
    source = (path / 'source-closure.log').read_text()
    final = (path / 'final-closure.log').read_text()
    with (path / 'function-names.log').open() as stream:
        name_rows = list(csv.DictReader(stream, delimiter='\t'))
    actual = json.loads((loaded / 'verified-bodies.json').read_text())
    symbols = loaded_symbols(final, name_rows, actual)
    if graph(source)[0] != {'refcount_inc.3570', 'refcount_dec_if_one'}:
        raise ValueError('original selected source graph differs')
    native = (path / 'native-kvm.log').read_text()
    bpf = (path / 'bpf-kvm.log').read_text()
    oracle_path = raw / 'frozen-producers/cbced828/experiments/u-imports/refcount_inc_review.py'
    spec = importlib.util.spec_from_file_location('frozen_refcount_review', oracle_path)
    oracle = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(oracle)
    reviews = {arm: oracle.review(path / (arm + '-kvm.log')) for arm in ['native', 'bpf']}
    if reviews['native'] != reviews['bpf'] or cases(native) != cases(bpf):
        raise ValueError('paired numeric state review differs')
    summary = json.loads((path / 'summary.json').read_text())
    summary['fixture_case_groups'] = ['increment-then-decrement', 'decrement-then-increment']
    rows = join(source, final, symbols, native, bpf, summary,
                markers=('U_WRITE_CPUS=4', 'U_WRITE_RC=0'))
    for row in rows:
        row.update({
            'producer_revision': 'cbced828',
            'source_evidence': 'results/u-refcount-inc-closures-20261007.tar.gz',
            'canonical_admission_evidence': str(raw) + '.tar.gz',
            'canonical_admission_member': raw.name + '/refinc/canonical-load',
            'object_sha256': digest(path / 'closure.o'),
            'source_replay': comparisons,
            'verified_program_btf_functions': actual[row['entry']],
            'final_module_function_names': name_rows,
            'numeric_state_review': reviews['bpf'],
            'execution_verifier': {
                'source_revision': 'e5604910b',
                'image_sha256': identities['/workspaces/repository/.build/u-endstate-kernel/arch/x86/boot/bzImage'],
                'verifier_source_sha256': identities['/workspaces/repository/kernel/kernel/bpf/verifier.c'],
            },
        })
    (raw / 'producer-source-review.json').write_text(json.dumps(producer_files, indent=2) + '\n')
    (raw / 'numeric-review.json').write_text(json.dumps(reviews, indent=2) + '\n')
    (raw / 'joined-selections.json').write_text(json.dumps(rows, indent=2) + '\n')
    print(json.dumps({'functions': rows[0]['admitted_source_functions'],
                      'paired_cases': rows[0]['paired_cases'], 'review': reviews['bpf']}))


if __name__ == '__main__':
    main()
