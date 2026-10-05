#!/usr/bin/env python3
"""Array field recovery preserves overlapping union ambiguity and BTF hashes."""
import json
from pathlib import Path
import tempfile

from generate import load_btf, generate
from field_ownership import ownership_rows


def main():
    with tempfile.TemporaryDirectory() as directory:
        root = Path(directory)
        bpftool = root / 'bpftool'
        bpftool.write_text('#!/bin/sh\ncat "$5"\n')
        bpftool.chmod(0o755)
        btf = root / 'btf.json'
        data = {'types': [
            {'id': 1, 'kind': 'INT', 'name': 'int', 'size': 4},
            {'id': 2, 'kind': 'ARRAY', 'name': '(anon)', 'type_id': 1, 'nr_elems': 3},
            {'id': 3, 'kind': 'STRUCT', 'name': 'state', 'size': 12,
             'members': [{'name': 'values', 'type_id': 2, 'bits_offset': 0}]},
            {'id': 4, 'kind': 'UNION', 'name': '(anon)', 'size': 12,
             'members': [{'name': 'values', 'type_id': 2, 'bits_offset': 0},
                         {'name': 'alias', 'type_id': 2, 'bits_offset': 0}]},
            {'id': 5, 'kind': 'STRUCT', 'name': 'overlap', 'size': 12,
             'members': [{'name': '', 'type_id': 4, 'bits_offset': 0}]},
            {'id': 6, 'kind': 'ARRAY', 'name': '(anon)', 'type_id': 1, 'nr_elems': 0},
            {'id': 7, 'kind': 'PTR', 'type_id': 1},
            {'id': 8, 'kind': 'ARRAY', 'name': '(anon)', 'type_id': 7, 'nr_elems': 3},
            {'id': 9, 'kind': 'STRUCT', 'name': 'unknown', 'size': 32,
             'members': [{'name': 'pointers', 'type_id': 8, 'bits_offset': 0},
                         {'name': 'flexible', 'type_id': 6, 'bits_offset': 256}]},
            {'id': 10, 'kind': 'TYPEDEF', 'name': 'array_alias', 'type_id': 2},
            {'id': 11, 'kind': 'STRUCT', 'name': 'wrapped', 'size': 16,
             'members': [{'name': 'values', 'type_id': 10, 'bits_offset': 32}]},
            {'id': 12, 'kind': 'STRUCT', 'name': '(anon)', 'size': 8,
             'members': [{'name': 'head', 'type_id': 1, 'bits_offset': 0},
                         {'name': 'tail', 'type_id': 1, 'bits_offset': 32}]},
            {'id': 13, 'kind': 'UNION', 'name': '(anon)', 'size': 12,
             'members': [{'name': 'values', 'type_id': 2, 'bits_offset': 0},
                         {'name': '', 'type_id': 12, 'bits_offset': 0}]},
            {'id': 14, 'kind': 'STRUCT', 'name': 'collision', 'size': 12,
             'members': [{'name': '', 'type_id': 13, 'bits_offset': 0}]},
        ]}
        btf.write_text(json.dumps(data))
        versions, _, offsets = load_btf(bpftool, btf)
        assert {m[0] for m in offsets['state'][64]} == {'values'}
        assert not offsets['state'][16]  # Between element boundaries.
        assert not offsets['state'][96]  # One past the fixed array.
        assert {m[0] for m in offsets['overlap'][32]} == {'values', 'alias'}
        assert not offsets['unknown'][64]  # Pointer width is unavailable.
        assert not offsets['unknown'][288]  # Flexible array has no fixed extent.
        assert {m[0] for m in offsets['wrapped'][64]} == {'values'}
        assert {m[0] for m in offsets['collision'][32]} == {'values', 'tail'}
        ownership, ops = root / 'ownership', root / 'ops'
        ownership.mkdir()
        ops.mkdir()
        (ownership / 'unit.tsv').write_text(
            'E2IR\taccess\tunit\twriter\tstate\t@bit64\tW\texact\tx.c:1\t-\tdef\n'
            'E2IR\taccess\tunit\twriter\toverlap\t@bit32\tW\texact\tx.c:1\t-\tdef\n'
            'E2IR\taccess\tunit\twriter\tcollision\t@bit32\tW\texact\tx.c:1\t-\tdef\n')
        (ops / 'unit.tsv').write_text('PPLAN\tfunction_source\tunit\twriter\t/src/x.c\n')
        busybox = root / 'busybox.tsv'
        busybox.write_text('function\nwriter\n')
        manifest = generate(ownership, ops, btf, bpftool, busybox)
        state = next(c for c in manifest['components'] if c['object_type'] == 'state')
        assert state['field_accesses']['values']['writers'] == ['writer']
        assert not state['offset_accesses']
        assert manifest['summary']['resolved_named_offset_accesses'] == 1
        assert manifest['type_versions'] == versions
        detailed, _, _ = load_btf(bpftool, btf, include_field_layouts=True)
        rows = ownership_rows(manifest, detailed)
        assert next(r for r in rows if r['object_type'] == 'overlap')['status'] == 'ambiguous'
        assert next(r for r in rows if r['object_type'] == 'collision')['status'] == 'ambiguous'
        assert next(r for r in rows if r['object_type'] == 'state')['status'] == 'single_source_candidate'
    print('Array offsets: fixed element boundaries recovered; overlaps, flexible extents and unknown strides unresolved')


if __name__ == '__main__':
    main()
