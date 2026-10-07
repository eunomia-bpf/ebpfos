#!/usr/bin/env python3
"""Review original copy/fill closure states and their actual allocation context."""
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

guest_cases = importlib.import_module('review-module-store').guest_cases


def review(text):
    observed = cases(text)
    keys = {(arm, seed) for arm in range(2) for seed in range(512)}
    if set(observed) != keys:
        raise ValueError('missing or unexpected copy/fill case bank')
    counts = Counter()
    for arm, seed in sorted(keys):
        destination = bytearray(((i * 3 + seed * 7) ^ 0xa5) & 255 for i in range(128))
        source = bytes(((i * 17 + seed * 11) ^ 0x5a) & 255 for i in range(128))
        dst, src, length = 8 + ((seed >> 4) & 7), 8 + (seed & 7), seed % 97
        for i in range(length):
            destination[dst + i] = (seed & 255) if arm else source[src + i]
        expected = (0, 0) + tuple(int.from_bytes(buffer[i:i + 8], 'little')
                                 for buffer in [destination, source] for i in range(0, 128, 8))
        if observed[arm, seed] != expected:
            raise ValueError('copy/fill state differs at ' + str((arm, seed)))
        counts['fill' if arm else 'copy'] += 1
        counts['zero_length'] += length == 0
        if not arm:
            counts['source_offset_less_than_destination'] += src < dst
            counts['source_offset_equal_to_destination'] += src == dst
            counts['source_offset_greater_than_destination'] += src > dst
    return {'cases': 1024, 'buffer_bytes_per_case': 256,
            'buffer_bytes_checked': 262144, 'reported_values_checked': 34816,
            'length_range': [0, 96], 'differences': 0, 'coverage': dict(counts)}


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--raw', type=Path, required=True)
    raw = p.parse_args().raw
    pilot = raw / 'p-asm-memory-narrow-count-20261007'
    manifest, _ = selection()
    comparisons = json.loads((raw / 'replay-comparison.json').read_text())
    for name, row in comparisons.items():
        original = raw / ('recorded-' + name) if name in ['driver.bc', 'memory.bc'] else pilot / name
        if row != {'byte_identical': True, 'sha256': digest(original)}:
            raise ValueError('source-to-object replay incomplete: ' + name)
        if original.read_bytes() != (raw / ('replayed-' + name)).read_bytes():
            raise ValueError('replayed artifact differs: ' + name)
    if not json.loads((raw / 'native-replay-comparison.json').read_text())['byte_identical']:
        raise ValueError('native source oracle replay differs')
    recorded = {arm: guest_cases(pilot, arm) for arm in ['native', 'bpf']}
    fresh = {}
    for arm in ['native', 'bpf']:
        temporary = raw / ('fresh-' + arm)
        fresh[arm] = guest_cases(temporary, arm)
    numeric = {label: review(text) for label, text in {
        **{'recorded_' + arm: text for arm, text in recorded.items()},
        **{'fresh_' + arm: text for arm, text in fresh.items()}}.items()}
    canonical = raw / 'canonical-execution-unavailable'
    admission_text = (canonical / 'bpf-execution.log').read_text()
    if 'MEMORY_MAP name=closure.bss flags=1024 requested_alignment=256' not in admission_text:
        raise ValueError('canonical allocation guarantee absent')
    if 'MEMORY_MAP name=closure.bss flags=1024 requested_alignment=256' not in fresh['bpf']:
        raise ValueError('execution allocation guarantee absent')
    attempts = json.loads((raw / 'canonical-attempt-commands.json').read_text())
    if any(r['image_sha256'] != manifest['image_sha256'] for r in attempts):
        raise ValueError('canonical admission/native image differs')
    actual = [line.split('=', 1)[1] for line in admission_text.splitlines()
              if line.startswith('WRITE_BODY name=')]
    final = (raw / 'final-graph.log').read_text()
    names = list(csv.DictReader((raw / 'final-names.log').open(), delimiter='\t'))
    verified = loaded_symbols(final, names, {'write_closure_driver': actual})
    # The original-source dependency proof excludes only the artificial driver;
    # the final graph still requires its complete same-program loaded membership.
    rows = [r for r in csv.DictReader((raw / 'source-graph.log').open(), delimiter='\t')
            if r['caller'] in ['memcpy_orig', 'memset_orig']]
    stream = io.StringIO()
    writer = csv.DictWriter(stream, fieldnames=['caller', 'callee', 'kind'],
                            delimiter='\t', lineterminator='\n')
    writer.writeheader(); writer.writerows(rows)
    summary = {'functions': ['memcpy_orig', 'memset_orig'], 'compiled': 2,
               'admitted': 2, 'running': 2, 'external_source_dependencies': 0,
               'cases': 1024, 'differences': 0,
               'fixture_case_groups': ['copy', 'fill']}
    qualified = join(stream.getvalue(), final, verified, fresh['native'], fresh['bpf'],
                     summary, markers=('ASM_CPUS=4', 'ASM_RC=0'))
    execution = json.loads((raw / 'fresh-guest-commands.json').read_text())[0]
    for row in qualified:
        row.update({'producer_revision': '48e6f072',
                    'source_evidence': str(raw) + '.tar.gz',
                    'canonical_admission_evidence': str(raw) + '.tar.gz',
                    'canonical_admission_member': raw.name + '/canonical-execution-unavailable',
                    'object_sha256': digest(raw / 'replayed-closure.o'),
                    'source_replay': comparisons, 'numeric_state_review': numeric['fresh_bpf'],
                    'execution_image_sha256': execution['image_sha256'],
                    'context': 'Two nonaliasing private128-byte buffers with actual256-byte-aligned native allocations and page-aligned mmapable BPF data. Copy/fill lengths0..96 and offsets8..15; all buffer bytes and return identity checked. Original kernel callers, overlapping buffers, arbitrary sizes, fault recovery and concurrency unmeasured.'})
    (raw / 'numeric-review.json').write_text(json.dumps(numeric, indent=2) + '\n')
    (raw / 'joined-selections.json').write_text(json.dumps(qualified, indent=2) + '\n')
    print(json.dumps({'functions': qualified[0]['admitted_source_functions'],
                      'numeric_review': numeric['fresh_bpf']}))


if __name__ == '__main__':
    main()
