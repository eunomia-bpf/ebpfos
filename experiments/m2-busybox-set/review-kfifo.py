#!/usr/bin/env python3
"""Check recorded FIFO streams against an independent queue and physical ring."""
import argparse
from collections import Counter, deque
import csv
import hashlib
import json
from pathlib import Path
from canonical import selection
from closure_evidence import cases, join, loaded_symbols


def expected(mode, seed, counts, backing_bytes=64):
    capacity = 16 if mode == 0 else 8
    backing = bytearray((seed * 7 + i * 31) & 255 for i in range(backing_bytes))
    source = bytes((seed * 13 + i * 29) & 255 for i in range(16))
    output = bytearray((seed * 17 + i * 19) & 255 for i in range(16))
    queue = deque()
    incoming = outgoing = 0
    values = []
    def put(request):
        nonlocal incoming
        transferred = 0
        for byte in source[:request]:
            if len(queue) == capacity:
                break
            queue.append(byte)
            backing[incoming % capacity] = byte
            incoming += 1
            transferred += 1
        counts['nonempty_put'] += transferred != 0
        counts['wrapped_put'] += (incoming - transferred) % capacity + transferred > capacity
        counts['clamped_put'] += transferred != request
        return transferred
    def get(request, peek=False):
        nonlocal outgoing
        transferred = min(request, len(queue))
        for i, byte in enumerate(list(queue)[:transferred]):
            output[i] = byte
            assert backing[(outgoing + i) % capacity] == byte
        counts['nonempty_peek' if peek else 'nonempty_get'] += transferred != 0
        counts['wrapped_get'] += outgoing % capacity + transferred > capacity
        counts['clamped_get'] += transferred != request
        if not peek:
            for _ in range(transferred):
                queue.popleft()
            outgoing += transferred
        return transferred
    def words(buffer):
        return [int.from_bytes(buffer[i:i + 8], 'little') for i in range(0, len(buffer), 8)]
    def observe():
        values.extend([incoming, outgoing, *words(backing[:16]), *words(output)])
    requests = [seed % 17, (seed // 3) % 17, (seed // 5) % 17, (seed // 7) % 17]
    a = put(requests[0]); b = get(requests[1]); observe()
    c = put(requests[2]); d = get(requests[3], True); observe()
    e = get(16); observe()
    guard = 0xfedcba9876543210 ^ seed
    values.extend([0, a, b, c, d, e, capacity - 1, 1, 1, *words(source),
                   *([guard] * 8), *requests[:3],
                   *[int.from_bytes(backing[i:i + 8], 'little') if i < backing_bytes else 0
                     for i in range(16, 64, 8)], incoming, outgoing])
    assert len(values) == 48 and not queue
    return (0, 0, *values)


def review(text, backing_bytes=64):
    observed = cases(text)
    keys = {(mode, seed) for mode in range(2) for seed in range(512)}
    if set(observed) != keys:
        raise ValueError('missing or unexpected FIFO case bank')
    counts = Counter()
    for mode, seed in sorted(keys):
        if observed[mode, seed] != expected(mode, seed, counts, backing_bytes):
            raise ValueError('FIFO state differs at ' + str((mode, seed)))
    return {'cases': 1024, 'reported_values_checked': 51200,
            'logical_capacities': [8, 16], 'backing_bytes': backing_bytes,
            'differences': 0, 'coverage': dict(counts)}


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--raw', type=Path, required=True)
    raw = p.parse_args().raw
    pilot = raw / 'u-kfifo-source-closures-20261007'
    manifest, _ = selection()
    comparisons = json.loads((raw / 'replay-comparison.json').read_text())
    if not all(row['byte_identical'] for row in comparisons.values()):
        raise ValueError('source-to-object replay incomplete')
    for name in ['source.bc', 'closure.bc', 'final.bc', 'closure.o', 'types.h']:
        if (raw / name).read_bytes() != (raw / ('replayed-' + name)).read_bytes():
            raise ValueError('replayed artifact differs: ' + name)
    loaded = raw / 'canonical-load'
    if (loaded / 'closure.o').read_bytes() != (raw / 'closure.o').read_bytes():
        raise ValueError('fresh load used another object')
    if json.loads((loaded / 'canonical.json').read_text())['image_sha256'] != manifest['image_sha256']:
        raise ValueError('fresh load used another image')
    text = (loaded / 'load-kvm.log').read_text()
    if any(m not in text for m in ['M2_CPUS=4', 'M2_LOAD_RC=0', 'LOAD_COMPLETE']):
        raise ValueError('fresh canonical four-vCPU load incomplete')
    native, bpf = [(pilot / (arm + '-kvm.log')).read_text() for arm in ['native', 'bpf']]
    numeric = {'native': review(native), 'bpf': review(bpf)}
    source_graph = (raw / 'replay-source-closure.log').read_text()
    final_graph = (raw / 'replay-final-closure.log').read_text()
    for label in ['source-closure', 'final-closure', 'function-names', 'inlined-bodies']:
        if (raw / ('replay-' + label + '.log')).read_bytes() != (pilot / (label + '.log')).read_bytes():
            raise ValueError('replayed body evidence differs: ' + label)
    names = list(csv.DictReader((raw / 'replay-function-names.log').open(), delimiter='\t'))
    verified = loaded_symbols(final_graph, names,
                              json.loads((loaded / 'verified-bodies.json').read_text()))
    inlined = list(csv.DictReader((raw / 'replay-inlined-bodies.log').open(), delimiter='\t'))
    roots = ['__kfifo_init', '__kfifo_in', '__kfifo_out', '__kfifo_out_peek']
    constructor = [r for r in inlined if r['inlined_source'] == '__kfifo_init']
    if constructor != [{'containing_function': 'write_closure_driver',
                        'inlined_source': '__kfifo_init', 'instructions': '51'}]:
        raise ValueError('original constructor scopes absent or changed')
    summary = {**json.loads((pilot / 'summary.json').read_text()),
               'fixture_case_groups': ['capacity16', 'round15-to8']}
    qualified = join(source_graph, final_graph, verified, native, bpf, summary,
                     inlined, markers=('U_WRITE_CPUS=4', 'U_WRITE_RC=0'), replayed_source=roots)
    identities = json.loads((pilot / 'identities.json').read_text())
    for row in qualified:
        row.update({'producer_revision': '0888ed23', 'source_evidence': str(raw) + '.tar.gz',
                    'canonical_admission_evidence': str(raw) + '.tar.gz',
                    'canonical_admission_member': raw.name + '/canonical-load',
                    'object_sha256': digest(raw / 'closure.o'), 'source_replay': comparisons,
                    'numeric_state_review': numeric['bpf'],
                    'execution_image_sha256': identities['/workspaces/repository/.build/u-endstate-kernel/arch/x86/boot/bzImage'],
                    'context': 'Private source-constructed descriptor with nonaliasing caller-owned input/output and64-byte backing; logical capacities8/16, element size1. Three observed ring stages, five consumer calls, complete input/backing tails, cursors, returns and guards. No allocation/free, shared publication, synchronization or arbitrary-context proof.'})
    (raw / 'numeric-review.json').write_text(json.dumps(numeric, indent=2) + '\n')
    (raw / 'joined-selections.json').write_text(json.dumps(qualified, indent=2) + '\n')
    print(json.dumps({'functions': roots, 'inlined_constructor_instructions': 51, 'numeric_review': numeric}))


if __name__ == '__main__':
    main()
