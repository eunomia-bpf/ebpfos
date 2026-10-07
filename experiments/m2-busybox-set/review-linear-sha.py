#!/usr/bin/env python3
"""Join original linear FIFO and SHA-NI closures from structured evidence."""
import argparse
from collections import Counter
import csv
import hashlib
import importlib
import io
import json
from pathlib import Path
from canonical import selection
from closure_evidence import cases, join, loaded_symbols

records = importlib.import_module('review-fifo-records')
guest_cases = importlib.import_module('review-module-store').guest_cases


def linear_expected(mode, seed, counts):
    base = records.expected(mode, seed, counts)
    values = base[2:]
    capacity, header = (8 if seed & 1 else 16), mode + 1
    initial = seed % 17
    incoming = initial + header if initial + header <= capacity else 0
    states = [(incoming, 0, initial if incoming else 0, seed % 19),
              (values[6], values[7], values[38], (seed // 3) % 19),
              (values[46], values[47], 0, (seed // 7) % 19)]
    result = list(base)
    for incoming, outgoing, payload_length, requested in states:
        tail = outgoing % capacity
        plain = min(requested, incoming - outgoing, capacity - tail)
        length = min(requested, payload_length) if incoming != outgoing else 0
        record_tail = outgoing + header if incoming != outgoing else 0xdeadbeef
        guard = 0xa5f03c96 ^ seed
        result.extend([plain, tail, plain, length, record_tail, length, guard, guard])
        counts['linear_calls'] += 2
        counts['record_linear_calls'] += 2
        counts['empty_states'] += incoming == outgoing
        counts['unmasked_record_tail'] += incoming != outgoing and record_tail >= capacity
        counts['clipped_by_wrap'] += plain < min(requested, incoming - outgoing)
        counts['truncated_linear_record'] += incoming != outgoing and length < payload_length
    assert len(result) == 74
    return tuple(result)


def linear_review(text):
    observed = cases(text)
    keys = {(mode, seed) for mode in range(2) for seed in range(512)}
    if set(observed) != keys:
        raise ValueError('missing or unexpected linear case bank')
    counts = Counter()
    for mode, seed in sorted(keys):
        if observed[mode, seed] != linear_expected(mode, seed, counts):
            raise ValueError('linear state differs at ' + str((mode, seed)))
    return {'cases': 1024, 'reported_values_checked': 75776,
            'differences': 0, 'coverage': dict(counts)}


def sha_review(text, equations):
    observed = cases(text)
    keys = {(mode, seed) for mode in range(2) for seed in range(512)}
    if set(observed) != keys:
        raise ValueError('missing or unexpected SHA case bank')
    for mode, seed in sorted(keys):
        if observed[mode, seed] != (0, 0, *equations.expected_case(seed + mode * 512)):
            raise ValueError('SHA state differs at ' + str((mode, seed)))
    return {'cases': 1024, 'reported_values_checked': 34816,
            'buffer_bytes_checked': 262144, 'state_offsets': list(range(8, 16)),
            'block_counts': [1, 2], 'differences': 0}


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--raw', type=Path, required=True)
    raw = parser.parse_args().raw
    manifest, _ = selection()
    numeric, qualified = {}, []
    for label in ['linear', 'sha']:
        folder = raw / label
        choice = json.loads((folder / 'selection.json').read_text())
        pilot = folder / choice['pilot']
        comparisons = json.loads((folder / 'replay-comparison.json').read_text())
        for name, row in comparisons.items():
            original, replayed = [folder / (prefix + name) for prefix in ['recorded-', 'replayed-']]
            if row != {'byte_identical': True, 'sha256': digest(original)} or original.read_bytes() != replayed.read_bytes():
                raise ValueError('compiler replay differs: ' + label + '/' + name)
        loaded = folder / 'canonical-load'
        if (loaded / 'closure.o').read_bytes() != (folder / 'replayed-closure.o').read_bytes():
            raise ValueError('fresh loaded object differs')
        if json.loads((loaded / 'canonical.json').read_text())['image_sha256'] != manifest['image_sha256']:
            raise ValueError('fresh canonical image differs')
        if any(marker not in (loaded / 'load-kvm.log').read_text() for marker in ['M2_CPUS=4', 'M2_LOAD_RC=0', 'LOAD_COMPLETE']):
            raise ValueError('fresh stock admission incomplete')
        actual = json.loads((loaded / 'verified-bodies.json').read_text())
        if label == 'linear':
            native, bpf = [(pilot / (arm + '-kvm.log')).read_text() for arm in ['native', 'bpf']]
            numeric[label] = {'native': linear_review(native), 'bpf': linear_review(bpf)}
            for name in ['source-closure', 'final-closure', 'function-names', 'inlined-bodies']:
                if (folder / ('replay-' + name + '.log')).read_bytes() != (pilot / (name + '.log')).read_bytes():
                    raise ValueError('source body evidence differs')
            source, final = [(folder / ('replay-' + name + '.log')).read_text() for name in ['source-closure', 'final-closure']]
            names = list(csv.DictReader((folder / 'replay-function-names.log').open(), delimiter='\t'))
            inlined = list(csv.DictReader((folder / 'replay-inlined-bodies.log').open(), delimiter='\t'))
            if [row for row in inlined if row['inlined_source'] == '__kfifo_init'] != [{'containing_function': 'write_closure_driver', 'inlined_source': '__kfifo_init', 'instructions': '51'}]:
                raise ValueError('constructor source lineage differs')
            summary = json.loads((pilot / 'summary.json').read_text())
            summary['fixture_case_groups'] = ['header1', 'header2']
            rows = join(source, final, loaded_symbols(final, names, actual), native, bpf, summary, inlined,
                        markers=('U_WRITE_CPUS=4', 'U_WRITE_RC=0'), replayed_source=summary['functions'])
            image = json.loads((pilot / 'identities.json').read_text())['/workspaces/repository/.build/u-endstate-kernel/arch/x86/boot/bzImage']
            context = 'Private64-byte nonaliasing borrowed backing, capacities8/16, byte elements, source-created1/2-byte headers. Optional stack-cell and NULL tails; integer record tails observed without physical dereference. Ownership, lifetime, concurrency and arbitrary extents unmeasured.'
        else:
            from importlib.util import spec_from_file_location, module_from_spec
            spec = spec_from_file_location('frozen_sha_equations', folder / 'producer/experiments/p-asm-files/sha256_review.py')
            equations = module_from_spec(spec); spec.loader.exec_module(equations)
            native, bpf = [guest_cases(folder / 'fresh-guests', arm) for arm in ['native', 'bpf']]
            numeric[label] = {arm: sha_review(guest_cases(pilot, arm), equations) for arm in ['native', 'bpf', 'lifted-native']}
            numeric[label].update({'fresh_native': sha_review(native, equations), 'fresh_bpf': sha_review(bpf, equations)})
            graph = [row for row in csv.DictReader((folder / 'lifted-graph.log').open(), delimiter='\t') if row['caller'] == 'sha256_ni_transform']
            stream = io.StringIO(); writer = csv.DictWriter(stream, fieldnames=['caller', 'callee', 'kind'], delimiter='\t', lineterminator='\n'); writer.writeheader(); writer.writerows(graph)
            summary = {'functions': ['sha256_ni_transform'], 'compiled': 1, 'admitted': 1, 'running': 1,
                       'external_source_dependencies': 0, 'cases': 1024, 'differences': 0,
                       'fixture_case_groups': ['low-seeds', 'high-seeds']}
            rows = join(stream.getvalue(), (folder / 'final-graph.log').read_text(), actual, native, bpf, summary, markers=('ASM_CPUS=4', 'ASM_RC=0'))
            identities = json.loads((folder / 'fresh-execution-identities.json').read_text())
            image = identities[str(Path.cwd() / '.build/kvm-test-kernel-x86_64/arch/x86/boot/bzImage')]
            context = 'Private128-byte state/guard and128-byte source, offsets8..15, one/two full blocks; original image-matching assembly oracle. Zero blocks, arbitrary extents, kernel caller/FPU/task contexts and concurrency unmeasured.'
        for row in rows:
            row.update({'producer_revision': choice['producer_revision'], 'source_evidence': str(raw) + '.tar.gz',
                        'canonical_admission_evidence': str(raw) + '.tar.gz', 'canonical_admission_member': raw.name + '/' + label + '/canonical-load',
                        'object_sha256': digest(folder / 'replayed-closure.o'), 'source_replay': comparisons,
                        'numeric_state_review': numeric[label]['bpf'], 'execution_image_sha256': image, 'context': context})
        qualified.extend(rows)
    (raw / 'numeric-review.json').write_text(json.dumps(numeric, indent=2) + '\n')
    (raw / 'joined-selections.json').write_text(json.dumps(qualified, indent=2) + '\n')
    print(json.dumps({'selections': len(qualified), 'numeric': numeric}))


if __name__ == '__main__':
    main()
