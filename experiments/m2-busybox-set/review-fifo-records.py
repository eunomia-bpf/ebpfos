#!/usr/bin/env python3
"""Check original FIFO record streams using a record queue and physical ring."""
import argparse
from collections import Counter, deque
import csv
import hashlib
import importlib
import json
from pathlib import Path
from canonical import selection
from closure_evidence import cases, join, loaded_symbols

byte_review = importlib.import_module('review-kfifo').review


def expected(mode, seed, counts):
    capacity = 8 if seed & 1 else 16
    header = mode + 1
    backing = bytearray((seed * 7 + i * 31) & 255 for i in range(64))
    source = bytes((seed * 13 + i * 29) & 255 for i in range(16))
    output = bytearray((seed * 17 + i * 19) & 255 for i in range(16))
    records = deque()
    incoming = outgoing = 0
    values = []
    def put(request):
        nonlocal incoming
        occupied = sum(header + len(record) for record in records)
        assert occupied == incoming - outgoing
        if request + header > capacity - occupied:
            counts['rejected_put'] += 1
            return 0
        record = source[:request]
        records.append(record)
        counts['accepted_put'] += 1
        counts['zero_length_record'] += not record
        counts['wrapped_put'] += incoming % capacity + header + request > capacity
        counts['wrapped_header'] += incoming % capacity + header > capacity
        encoded = len(record).to_bytes(header, 'little') + record
        for i, byte in enumerate(encoded):
            backing[(incoming + i) % capacity] = byte
        incoming += len(encoded)
        return len(record)
    def length():
        if not records:
            assert incoming == outgoing
            return 0
        encoded = bytes(backing[(outgoing + i) % capacity] for i in range(header))
        assert int.from_bytes(encoded, 'little') == len(records[0])
        return len(records[0])
    def get(request, peek=False):
        nonlocal outgoing
        if not records:
            counts['empty_peek' if peek else 'empty_get'] += 1
            return 0
        record = records[0]
        assert length() == len(record)
        transferred = record[:request]
        counts['peek' if peek else 'get'] += 1
        counts['truncated_peek' if peek else 'truncated_get'] += len(transferred) < len(record)
        counts['wrapped_copy'] += (outgoing + header) % capacity + len(transferred) > capacity
        for i, byte in enumerate(transferred):
            assert backing[(outgoing + header + i) % capacity] == byte
            output[i] = byte
        if not peek:
            outgoing += header + len(records.popleft())
        return len(transferred)
    def words(buffer):
        return [int.from_bytes(buffer[i:i + 8], 'little') for i in range(0, len(buffer), 8)]
    def observe():
        values.extend([incoming, outgoing, *words(backing[:16]), *words(output)])
    a = put(seed % 17); first = length(); b = get((seed // 3) % 17); observe()
    c = put((seed // 5) % 17); second = length(); d = get((seed // 7) % 17, True); observe()
    skipped = 0
    if records:
        skipped = header + len(records.popleft())
        outgoing += skipped
        counts['skip'] += 1
    e = get(16); observe()
    guard = 0xfedcba9876543210 ^ seed
    values.extend([0, a, b, c, d, e, capacity - 1, 1, 1, *words(source),
                   *([guard] * 8), first, second, skipped, *words(backing[16:]), incoming, outgoing])
    assert len(values) == 48 and not records and incoming == outgoing
    return (0, 0, *values)


def review(text):
    observed = cases(text)
    keys = {(mode, seed) for mode in range(2) for seed in range(512)}
    if set(observed) != keys:
        raise ValueError('missing or unexpected record case bank')
    counts = Counter()
    for mode, seed in sorted(keys):
        if observed[mode, seed] != expected(mode, seed, counts):
            raise ValueError('record state differs at ' + str((mode, seed)))
    return {'cases': 1024, 'reported_values_checked': 51200,
            'header_bytes': [1, 2], 'logical_capacities': [8, 16],
            'backing_bytes': 64, 'differences': 0, 'coverage': dict(counts)}


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--raw', type=Path, required=True)
    raw = p.parse_args().raw
    manifest, _ = selection()
    joined, numeric = [], {}
    for label in ['tight', 'records']:
        folder = raw / label
        choice = json.loads((folder / 'selection.json').read_text())
        pilot = folder / choice['pilot']
        comparisons = json.loads((folder / 'replay-comparison.json').read_text())
        for name, row in comparisons.items():
            if row != {'byte_identical': True, 'sha256': digest(folder / ('recorded-' + name))}:
                raise ValueError('source-to-object replay differs: ' + label + '/' + name)
            if (folder / ('recorded-' + name)).read_bytes() != (folder / ('replayed-' + name)).read_bytes():
                raise ValueError('replayed artifact differs: ' + label + '/' + name)
        loaded = folder / 'canonical-load'
        if (loaded / 'closure.o').read_bytes() != (folder / 'replayed-closure.o').read_bytes():
            raise ValueError('fresh loaded object differs')
        if json.loads((loaded / 'canonical.json').read_text())['image_sha256'] != manifest['image_sha256']:
            raise ValueError('fresh canonical image differs')
        if any(m not in (loaded / 'load-kvm.log').read_text() for m in ['M2_CPUS=4', 'M2_LOAD_RC=0', 'LOAD_COMPLETE']):
            raise ValueError('fresh stock admission incomplete')
        for name in ['source-closure', 'final-closure', 'function-names', 'inlined-bodies']:
            if (folder / ('replay-' + name + '.log')).read_bytes() != (pilot / (name + '.log')).read_bytes():
                raise ValueError('replayed body evidence differs')
        native, bpf = [(pilot / (arm + '-kvm.log')).read_text() for arm in ['native', 'bpf']]
        check = (lambda text: byte_review(text, 32)) if label == 'tight' else review
        numeric[label] = {'native': check(native), 'bpf': check(bpf)}
        source = (folder / 'replay-source-closure.log').read_text()
        final = (folder / 'replay-final-closure.log').read_text()
        names = list(csv.DictReader((folder / 'replay-function-names.log').open(), delimiter='\t'))
        actual = json.loads((loaded / 'verified-bodies.json').read_text())
        verified = loaded_symbols(final, names, actual)
        inlined = list(csv.DictReader((folder / 'replay-inlined-bodies.log').open(), delimiter='\t'))
        constructor = [r for r in inlined if r['inlined_source'] == '__kfifo_init']
        if constructor != [{'containing_function': 'write_closure_driver',
                            'inlined_source': '__kfifo_init', 'instructions': '51'}]:
            raise ValueError('source constructor lineage absent or changed')
        summary = json.loads((pilot / 'summary.json').read_text())
        summary['fixture_case_groups'] = ['capacity16', 'round15-to8'] if label == 'tight' else ['header1', 'header2']
        rows = join(source, final, verified, native, bpf, summary, inlined,
                    markers=('U_WRITE_CPUS=4', 'U_WRITE_RC=0'), replayed_source=summary['functions'])
        identities = json.loads((pilot / 'identities.json').read_text())
        for row in rows:
            row.update({'producer_revision': choice['producer_revision'],
                        'source_evidence': str(raw) + '.tar.gz',
                        'canonical_admission_evidence': str(raw) + '.tar.gz',
                        'canonical_admission_member': raw.name + '/' + label + '/canonical-load',
                        'object_sha256': digest(folder / 'replayed-closure.o'),
                        'source_replay': comparisons, 'numeric_state_review': numeric[label]['bpf'],
                        'execution_image_sha256': identities['/workspaces/repository/.build/u-endstate-kernel/arch/x86/boot/bzImage'],
                        'context': ('Private32-byte nonaliasing caller backing, logical capacities8/16, byte elements; full byte-FIFO cursor/output/input/backing/guard states.' if label == 'tight' else
                                    'Private64-byte nonaliasing caller backing, source-created1/2-byte record headers, logical capacities8/16; complete record, truncated-read, peek, skip, zero-length and guard states.') +
                                   ' No allocation/ownership transfer, shared synchronization, arbitrary extent or independently admitted consumer context proof.'})
        joined.extend(rows)
    (raw / 'numeric-review.json').write_text(json.dumps(numeric, indent=2) + '\n')
    (raw / 'joined-selections.json').write_text(json.dumps(joined, indent=2) + '\n')
    print(json.dumps({'selections': len(joined), 'numeric_review': numeric}))


if __name__ == '__main__':
    main()
