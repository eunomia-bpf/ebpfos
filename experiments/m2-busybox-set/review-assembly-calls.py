#!/usr/bin/env python3
"""Review assembly-call fixture evidence without granting Linux closure credit."""
import argparse
import hashlib
import json
from pathlib import Path
from canonical import selection
from closure_evidence import cases, graph, reachable


def numeric_review(text):
    returns, states = cases(text), cases(text, 'STATE', 16)
    keys = {(arm, seed) for arm in range(2) for seed in range(1024)}
    if set(returns) != keys or set(states) != keys:
        raise ValueError('missing or unexpected assembly-call case bank')
    mask = (1 << 64) - 1
    for arm, seed in sorted(keys):
        value = ((0x9e3779b97f4a7c15 * seed) ^ 0xfedcba9876543210) & mask
        expected = (value, value, (value + arm + 1) & mask,
                    (value + arm + 2) & mask, (~value) & mask,
                    (value + arm + 3) & mask) + (0,) * 34
        if returns[arm, seed] != (seed,) or states[arm, seed] != expected:
            raise ValueError('assembly-call return/state differs at ' + str((arm, seed)))
    return {'cases': len(keys), 'state_words_per_case': 40,
            'state_words_checked': 40 * len(keys), 'source_effect_calls': 7168,
            'differences': 0}


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--raw', type=Path, required=True)
    raw = parser.parse_args().raw
    fixture, rcu = raw / 'fixture', raw / 'rcu'
    manifest, _ = selection()
    identities = json.loads((fixture / 'identities.json').read_text())
    producer = raw / 'frozen-producers/a5856e48/tools/componentizer'
    for name in ['plan/asm_file_lift.cpp', 'plan/asm_function_lifter.h',
                 'plan/asm_vector_state.h', 'abi_debug_pass.cpp']:
        if (producer / name).read_bytes() != (fixture / Path(name).name).read_bytes():
            raise ValueError('recorded producer differs from committed C++: ' + name)
    comparisons = json.loads((raw / 'replay-comparison.json').read_text())
    for name, row in comparisons.items():
        if row != {'byte_identical': True, 'sha256': digest(fixture / name)}:
            raise ValueError('compiler replay differs: ' + name)
        if (fixture / name).read_bytes() != (fixture / ('replayed-' + name)).read_bytes():
            raise ValueError('replayed artifact differs: ' + name)
    loaded = fixture / 'canonical-load'
    if (loaded / 'closure.o').read_bytes() != (fixture / 'closure.o').read_bytes():
        raise ValueError('fresh load used a different BPF object')
    if json.loads((loaded / 'canonical.json').read_text())['image_sha256'] != manifest['image_sha256']:
        raise ValueError('fresh load used a different canonical image')
    load_log = (loaded / 'load-kvm.log').read_text()
    if any(marker not in load_log for marker in ['M2_CPUS=4', 'M2_LOAD_RC=0', 'LOAD_COMPLETE']):
        raise ValueError('fresh four-vCPU load incomplete')
    definitions, edges = graph((raw / 'body-graph.log').read_text())
    bodies = {'assembly_call_driver', 'call_reset', 'call_effect', 'saved_call', 'saved_stack_call'}
    actual = json.loads((loaded / 'verified-bodies.json').read_text())
    if (definitions != bodies or reachable(edges, 'assembly_call_driver') != bodies or
            set(actual) != {'assembly_call_driver'} or set(actual['assembly_call_driver']) != bodies):
        raise ValueError('fixture graph differs from actual admitted bodies')
    reviews = {}
    for arm in ['native', 'bpf']:
        text = (fixture / (arm + '-kvm.log')).read_text()
        if any(marker not in text for marker in ['V_CPUS=4', 'V_CLOSURE_RC=0']):
            raise ValueError('recorded separate guest incomplete: ' + arm)
        reviews[arm] = numeric_review(text)
    native, bpf = [(fixture / (arm + '-kvm.log')).read_text() for arm in ['native', 'bpf']]
    if cases(native) != cases(bpf) or cases(native, 'STATE', 16) != cases(bpf, 'STATE', 16):
        raise ValueError('native/BPF paired states differ')
    refusal = json.loads((rcu / 'replayed-rcu-thunk.json').read_text())
    if refusal != json.loads((rcu / 'rcu-thunk-final.json').read_text()):
        raise ValueError('original thunk refusal was not reproduced')
    result = json.loads((rcu / 'replay-result.json').read_text())
    if result != {'returncode': 3, 'json_matches_recorded': True}:
        raise ValueError('unexpected thunk compiler outcome')
    text_review = json.loads((rcu / 'current-text-review.json').read_text())
    if text_review['current_text_sha256'] != text_review['recorded_frozen_text_sha256']:
        raise ValueError('original executable text differs')
    row = {
        'selection': 'saved-register nested nullary C-call compiler fixture',
        'compiler_fixture_only': True, 'configured_function_credit': 0,
        'admitted_bodies': sorted(bodies), 'paired_cases': 2048, 'differences': 0,
        'numeric_review': reviews, 'producer_revision': 'a5856e48',
        'object_sha256': digest(fixture / 'closure.o'),
        'source_replay': comparisons,
        'source_evidence': 'results/v-asm-calls-kvm-20261007.tar.gz',
        'review_evidence': str(raw) + '.tar.gz',
        'canonical_admission_member': raw.name + '/fixture/canonical-load',
        'execution_image_sha256': identities['/workspaces/repository/.build/kernel-x86_64/arch/x86/boot/bzImage'],
        'execution_verifier_source_sha256': identities['/workspaces/repository/kernel/kernel/bpf/verifier.c'],
        'scope': 'Sequential private call counter and register preservation; not configured Linux bodies, RCU, scheduling, quiescence or switching.',
    }
    (raw / 'numeric-review.json').write_text(json.dumps(reviews, indent=2) + '\n')
    (raw / 'fixture-review.json').write_text(json.dumps(row, indent=2) + '\n')
    print(json.dumps({'paired_cases': 2048, 'configured_function_credit': 0,
                      'numeric_review': reviews, 'thunk_compiler_returncode': 3}))


if __name__ == '__main__':
    main()
