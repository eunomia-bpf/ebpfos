#!/usr/bin/env python3
"""Raw BTF pointer arrays must use the matching ELF ABI for overlap checks."""

import json
from pathlib import Path
import tempfile

from field_ownership import ownership_rows
from generate import elf_pointer_size, generate, load_btf


def main():
    with tempfile.TemporaryDirectory() as directory:
        root = Path(directory)
        bpftool = root / 'bpftool'
        bpftool.write_text('#!/bin/sh\ncat "$5"\n')
        bpftool.chmod(0o755)
        btf = root / 'btf.json'
        btf.write_text(json.dumps({'types': [
            {'id': 1, 'kind': 'INT', 'name': 'int', 'size': 4, 'encoding': 'SIGNED'},
            {'id': 2, 'kind': 'PTR', 'type_id': 1},
            {'id': 3, 'kind': 'CONST', 'type_id': 2},
            {'id': 4, 'kind': 'TYPEDEF', 'name': 'pointer_t', 'type_id': 3},
            {'id': 5, 'kind': 'ARRAY', 'type_id': 4, 'nr_elems': 4},
            {'id': 6, 'kind': 'STRUCT', 'name': '(anon)', 'size': 32,
             'members': [{'name': 'meta', 'type_id': 1, 'bits_offset': 192}]},
            {'id': 7, 'kind': 'UNION', 'name': '(anon)', 'size': 32,
             'members': [{'name': 'slot', 'type_id': 5, 'bits_offset': 0},
                         {'name': '', 'type_id': 6, 'bits_offset': 0}]},
            {'id': 8, 'kind': 'STRUCT', 'name': 'state', 'size': 40,
             'members': [{'name': '', 'type_id': 7, 'bits_offset': 0},
                         {'name': 'next', 'type_id': 4, 'bits_offset': 256}]},
            {'id': 9, 'kind': 'ARRAY', 'type_id': 2, 'nr_elems': 0},
            {'id': 10, 'kind': 'STRUCT', 'name': 'flex', 'size': 0,
             'members': [{'name': 'items', 'type_id': 9, 'bits_offset': 0}]},
        ]}))
        original, _, _ = load_btf(bpftool, btf)
        version = original['state'][0]['version']
        manifest = {'components': [{'id': 'struct:state', 'object_type': 'state',
                    'owned_type_version': version, 'offset_accesses': {},
                    'field_accesses': {field: {'writers': ['writer'],
                                              'writer_sources': ['owner.c']}
                                       for field in ('meta', 'next')}}]}
        ownership, ops = root / 'ownership', root / 'ops'
        ownership.mkdir()
        ops.mkdir()
        (ownership / 'unit.tsv').write_text(''.join(
            f'E2IR\taccess\tunit\twriter\tstate\t@bit{offset}\tW\texact\tfile.c:1\t-\tdef\n'
            for offset in (64, 72, 128, 192)))
        (ops / 'unit.tsv').write_text(
            'PPLAN\tfunction_source\tunit\twriter\t/src/owner.c\n')
        busybox = root / 'busybox.tsv'
        busybox.write_text('function\nwriter\n')
        for elf_class, width in ((1, 4), (2, 8)):
            elf = root / f'elf{width * 8}'
            elf.write_bytes(b'\x7fELF' + bytes([elf_class]))
            assert elf_pointer_size(elf) == width
            layouts, _, _ = load_btf(bpftool, btf, include_field_layouts=True,
                                     pointer_size=elf_pointer_size(elf))
            sizes = {m['field']: m['bits_size'] for m in layouts['state'][0]['named_fields']}
            assert sizes == {'slot': 4 * width * 8, 'meta': 32, 'next': width * 8}
            assert layouts['flex'][0]['named_fields'][0]['bits_size'] == 0
            rows = {r['field']: r for r in ownership_rows(manifest, layouts)}
            assert rows['next']['status'] == 'single_source_candidate'
            if width == 8:
                assert rows['meta']['status'] == 'ambiguous'
                assert rows['meta']['overlapping_fields'] == 'slot'
                assert not rows['meta']['owning_component']
            else:
                assert rows['meta']['status'] == 'single_source_candidate'
            for name, entries in layouts.items():
                assert [{k: v for k, v in entry.items() if k != 'named_fields'}
                        for entry in entries] == original[name]
            discovered = generate(ownership, ops, btf, bpftool, busybox, elf=elf)
            resolved = {r['bit_offset']: r['btf_field']
                        for r in discovered['resolved_named_offset_accesses']}
            assert resolved == ({64: 'slot', 128: 'slot'} if width == 8
                                else {64: 'slot', 192: 'meta'})
            state = discovered['components'][0]
            # Interior non-boundaries, one-past array positions and union
            # element aliases retain their raw offsets instead of a field name.
            assert set(state['offset_accesses']) == ({'@bit72', '@bit192'} if width == 8
                                                    else {'@bit72', '@bit128'})
            assert discovered['type_versions'] == original
        # No ABI is inferred from the build host or from a field's neighbours.
        unknown, _, _ = load_btf(bpftool, btf, include_field_layouts=True)
        assert unknown['state'][0]['named_fields'][0]['bits_size'] is None
        unbound = generate(ownership, ops, btf, bpftool, busybox)
        assert [(r['bit_offset'], r['btf_field']) for r in
                unbound['resolved_named_offset_accesses']] == [(192, 'meta')]
        for content in (b'', b'not ELF', b'\x7fELF\x03'):
            elf.write_bytes(content)
            try:
                elf_pointer_size(elf)
            except ValueError:
                pass
            else:
                raise AssertionError('invalid ELF class supplied a pointer width')
    print('ELF32/ELF64 pointer-array offsets resolve; union aliases/non-boundaries stay unresolved; hashes retained')


if __name__ == '__main__':
    main()
