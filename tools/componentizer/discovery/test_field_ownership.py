#!/usr/bin/env python3
"""Check that field ambiguity cannot become a selected write owner."""

import csv
import json
from pathlib import Path
import tempfile

from field_ownership import COLUMNS, ownership_rows, write_candidates
from generate import load_btf


def access(writers, sources):
    return {'readers': [], 'writers': writers, 'writer_sources': sources}


def member(name, offset=0, ident=1):
    return {'field': name, 'bits_offset': offset, 'bitfield_size': 0,
            'btf_type': 'int', 'btf_type_id': ident}


def main():
    fields = {
        'private': access(['a'], ['owner.c']),
        'shared': access(['a', 'b'], ['owner.c', 'other.c']),
        'unknown': access(['c'], ['<unknown>']),
        'read_only': access([], []),
        'missing': access(['a'], ['owner.c']),
        'overlap': access(['a'], ['owner.c']),
    }
    manifest = {'components': [{'id': 'struct:state', 'object_type': 'state',
                               'owned_type_version': 'version',
                               'ownership': 'shared_or_unresolved',
                               'field_accesses': fields,
                               'offset_accesses': {'@bit16': access(['a'], ['owner.c'])}}]}
    layouts = {'state': [{'version': 'version', 'named_fields':
                        [member(name, index * 32) for index, name in enumerate(fields)
                         if name != 'missing'] + [member('overlap', 224)]}]}
    rows = ownership_rows(manifest, layouts)
    by_field = {row['field']: row for row in rows}
    assert by_field['private']['owning_component'] == 'struct:state'
    assert by_field['private']['status'] == 'single_source_candidate'
    assert by_field['read_only']['status'] == 'no_writer'
    for name in ('shared', 'unknown', 'missing', 'overlap', '@bit16'):
        assert by_field[name]['status'] == 'ambiguous'
        assert not by_field[name]['owning_component']
    assert by_field['shared']['reason'] == 'multiple_writer_sources'
    assert by_field['unknown']['reason'] == 'unknown_writer_source'
    assert by_field['overlap']['reason'] == 'ambiguous_btf_field'
    with tempfile.TemporaryDirectory() as directory:
        path = Path(directory) / 'ownership.tsv'
        with path.open('w', newline='') as stream:
            writer = csv.DictWriter(stream, fieldnames=COLUMNS, delimiter='\t')
            writer.writeheader()
            writer.writerows(rows)
        selected = list(write_candidates(path, 'struct:state', 'version'))
        assert [row['field'] for row in selected] == ['private']
        assert not list(write_candidates(path, 'struct:other', 'version'))
        assert not list(write_candidates(path, 'struct:state', 'wrong-version'))
        bpftool = Path(directory) / 'bpftool'
        bpftool.write_text('#!/bin/sh\ncat "$5"\n')
        bpftool.chmod(0o755)
        btf = Path(directory) / 'btf.json'
        btf.write_text(json.dumps({'types': [
            {'id': 1, 'kind': 'INT', 'name': 'int', 'size': 4, 'encoding': 'SIGNED'},
            {'id': 2, 'kind': 'STRUCT', 'name': '(anon)', 'size': 4,
             'members': [{'name': 'hidden', 'type_id': 1, 'bits_offset': 0}]},
            {'id': 3, 'kind': 'STRUCT', 'name': 'state', 'size': 8,
             'members': [{'name': '', 'type_id': 2, 'bits_offset': 32}]},
            {'id': 4, 'kind': 'TYPEDEF', 'name': 'alias_state', 'type_id': 2},
        ]}))
        original, _, _ = load_btf(bpftool, btf)
        detailed, _, _ = load_btf(bpftool, btf, include_field_layouts=True)
        assert detailed['state'][0]['named_fields'][0]['field'] == 'hidden'
        assert detailed['state'][0]['named_fields'][0]['bits_offset'] == 32
        assert detailed['alias_state'][0]['named_fields'][0]['bits_offset'] == 0
        for name, entries in detailed.items():
            assert [{k: v for k, v in entry.items() if k != 'named_fields'}
                    for entry in entries] == original[name]
    # Different layout versions never retain a selected owner, even if the
    # spelling of the struct and field still matches.
    layouts['state'][0]['version'] = 'changed'
    wrong = ownership_rows(manifest, layouts)
    assert all(row['status'] == 'ambiguous' and not row['owning_component'] for row in wrong)
    assert {row['reason'] for row in wrong} == {'type_version_mismatch'}
    # A missing definition makes every field layout unresolved.
    absent = ownership_rows(manifest, {})
    assert all(row['status'] == 'ambiguous' and not row['owning_component'] for row in absent)
    print('Field owners: shared/unknown writers and conflicting/missing versions stay ambiguous; U selects candidates only')


if __name__ == '__main__':
    main()
