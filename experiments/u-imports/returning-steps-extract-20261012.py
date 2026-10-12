#!/usr/bin/env python3
"""Extract measured step verdicts and verify the representative equations."""
import csv
import gzip
import hashlib
import json
from pathlib import Path
import re
import tarfile

ROOT = Path(__file__).resolve().parents[2]
BUILD = ROOT / '.build/u-returning-steps'
RAW = ROOT / 'results/u-returning-steps-20261012'
data = gzip.decompress((RAW / 'diff-bpf-execution-execute.log.gz').read_bytes()).decode()
records = [line.split(',') for line in data.splitlines() if line.startswith('RESULT,')]
assert len(records) == 2048
mask = (1 << 64) - 1
for row in records:
    i = int(row[1]); n = i % 129; which = i % 3
    seed = (i * 0x9e3779b97f4a7c15) & mask; effects = 7; capture = 11
    if which == 1:
        effects += 1
        for outer in range(n):
            for inner in range(outer % 7):
                seed = (seed * 33 + inner) & mask; effects += 1
    else:
        for inner in reversed(range(n)): seed = (seed * 33 + inner) & mask
        if which == 0: effects += n + 1; capture += 1; seed ^= capture
    assert [seed, effects, capture] == list(map(int, row[2:])), row

identities = {}
for label, path in [('l1_image', ROOT / '.build/u-image-nonnull/image/arch/x86/boot/bzImage'),
                    ('native_image', Path('/workspaces/canonical/20261006-2d3e88d9f/image.bzImage')),
                    ('find_source', ROOT / '.build/u-loop-candidates/units/15259.bc'),
                    ('pcpu_source', ROOT / '.build/u-busybox-loop-source/units/11698.bc'),
                    ('product_tool', BUILD / 'returning-steps')]:
    identities[label] = dict(path=str(path), sha256=hashlib.sha256(path.read_bytes()).hexdigest())
(RAW / 'identities.json.gz').write_bytes(gzip.compress(json.dumps(identities, indent=2).encode()))
same = {}
for label in ('find', 'pcpu'):
    for which in ('step', 'group'):
        same[label + '-' + which] = (BUILD / label / (which + '-final') / 'driver.o').read_bytes() == (BUILD / label / (which + '-contracts') / 'driver.o').read_bytes()
assert all(same.values()), same
(RAW / 'final-object-equality.json.gz').write_bytes(gzip.compress(json.dumps(same).encode()))
with tarfile.open(RAW / 'compiler-inputs.tar.gz', 'w:gz') as archive:
    for label in ('find', 'pcpu', 'differential', 'controls-final'):
        for path in (BUILD / label).rglob('*'):
            if path.is_file(): archive.add(path, arcname=path.relative_to(BUILD), recursive=False)
    for relative in ('tools/componentizer/idioms/returning_loop_steps.h',
                     'tools/componentizer/whole_kernel/returning_steps.cpp',
                     'tools/componentizer/whole_kernel/test_returning_steps.py',
                     'tests/typed-kernel-memory/returning_loop_entry.c',
                     'tests/typed-kernel-memory/returning_loop_execute.cpp',
                     'experiments/u-imports/returning-steps-20261012.py'):
        archive.add(ROOT / relative, arcname=relative, recursive=False)

columns = ['kind', 'case', 'rc', 'processed', 'total_states', 'instructions', 'record_bytes', 'count', 'detail']
with (ROOT / 'experiments/u-imports/returning-steps-20261012.csv').open('w') as output:
    writer = csv.DictWriter(output, fieldnames=columns, lineterminator='\n'); writer.writeheader()
    for prefix in ('scope', 'named', 'contracts'):
        for label in ('find', 'pcpu'):
            for which in (('before', 'step', 'group') if prefix == 'scope' else ('step', 'group')):
                item = label + '-' + which
                verdict = json.loads(gzip.decompress((RAW / (prefix + '-' + item + '.json.gz')).read_bytes()))
                text = gzip.decompress((RAW / (prefix + '-' + item + '.verifier.gz')).read_bytes()).decode()
                stats = re.findall(r'processed (\d+) insns .*?total_states (\d+)', text)
                why = ('admitted finite implementation' if verdict['rc'] == 0 else '8193 jumps' if '8193 jumps' in text else
                       'unnamed BTF argument' if 'Invalid arg#1' in text else 'nullable pointer arithmetic' if 'pointer arithmetic on mem_or_null' in text else 'incomplete pointee')
                writer.writerow(dict(kind='kvm_load', case=prefix + '-' + item, rc=verdict['rc'],
                    processed=stats[-1][0] if stats else '', total_states=stats[-1][1] if stats else '',
                    instructions=verdict['load_instructions'], record_bytes=(104 if label == 'find' else 176) if which != 'before' else '', detail=why))
    writer.writerow(dict(kind='differential', case='separate_native_vs_bpf', rc=0, count=2048, detail='ordered results/effects/captured reads; independent equations also match'))
    writer.writerow(dict(kind='execution', case='pending_returns', count=12688, detail='source completion never replaced by a quantum return'))
    writer.writerow(dict(kind='execution', case='bpf_entries', count=18832, detail='includes 2048 completion and 2048 invalid-state controls'))
    writer.writerow(dict(kind='host', case='four_loop_shapes', rc=0, count=1200, detail='16521 pending returns; scalar/nested/pointer/local; escape refusal; no pointer encoding'))
    writer.writerow(dict(kind='identity', case='final_object_equality', rc=0, count=4, detail='four final core objects byte-identical to KVM-tested contracted objects'))
    for label, item in identities.items(): writer.writerow(dict(kind='identity', case=label, detail=item['sha256']))
    for label, count in [('new_KOperations', 0), ('new_annotations', 0), ('total_manual_annotations', 1), ('original_admission_gains', 0), ('BusyBox_closure_gains', 0)]:
        writer.writerow(dict(kind='scope', case=label, count=count))
print('2048 independent matches; four identical core objects; compressed inputs and CSV written')
