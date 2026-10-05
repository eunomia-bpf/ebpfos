#!/usr/bin/env python3
"""Publish field owner candidates for U's per-program field write declarations.

Single-source writer evidence is a discovery candidate, not a proof of
exclusive ownership, synchronization or lifetime, and not a write permission.
"""

import argparse
from collections import Counter
import csv
import gzip
import json
from pathlib import Path

from generate import load_btf

COLUMNS = ('object_type', 'type_version', 'field', 'owning_component', 'status',
           'reason', 'bits_offset', 'bitfield_size', 'btf_type', 'btf_type_ids',
           'candidate_component', 'writer_functions', 'writer_sources', 'overlapping_fields')


def elf_pointer_size(path):
    """Read the matching image's ABI width, which raw BTF cannot encode."""
    with Path(path).open('rb') as stream:
        ident = stream.read(5)
    if ident[:4] != b'\x7fELF' or len(ident) != 5 or ident[4] not in (1, 2):
        raise ValueError(f'{path}: expected an ELF32 or ELF64 image')
    return {1: 4, 2: 8}[ident[4]]


def overlaps(left, right):
    left_size, right_size = left.get('bits_size'), right.get('bits_size')
    if left_size == 0 or right_size == 0:
        return False  # Empty structs and zero-length arrays occupy no bytes.
    if left['bits_offset'] == right['bits_offset']:
        return True
    return (left_size is not None and right_size is not None and
            left['bits_offset'] < right['bits_offset'] + right_size and
            right['bits_offset'] < left['bits_offset'] + left_size)


def ownership_rows(manifest, layouts):
    rows = []
    for component in manifest['components']:
        name, version = component['object_type'], component['owned_type_version']
        available = layouts.get(name, [])
        version_matches = {entry['version'] for entry in available} == {version}
        for field, access in sorted({**component['field_accesses'],
                                     **component['offset_accesses']}.items()):
            matching = [member for entry in available if entry['version'] == version
                        for member in entry['named_fields'] if member['field'] == field]
            shapes = {(m['bits_offset'], m['bitfield_size'], m['btf_type']) for m in matching}
            aliases = {other['field']
                       for entry in available if entry['version'] == version
                       for other in entry['named_fields'] if other['field'] != field
                       for member in matching if overlaps(other, member)}
            status, reason, owner = 'ambiguous', '', ''
            if not version_matches:
                reason = 'type_version_mismatch'
            elif not matching:
                reason = 'unresolved_btf_field'
            elif len(shapes) != 1:
                reason = 'ambiguous_btf_field'
            elif aliases:
                reason = 'overlapping_btf_members'
            elif not access['writers']:
                status, reason = 'no_writer', 'no_observed_writer'
            elif not access['writer_sources'] or '<unknown>' in access['writer_sources']:
                reason = 'unknown_writer_source'
            elif len(access['writer_sources']) != 1:
                reason = 'multiple_writer_sources'
            else:
                status, reason, owner = ('single_source_candidate',
                                         'exact_writers_single_source', component['id'])
            offset, width, btf_type = next(iter(shapes)) if len(shapes) == 1 else ('', '', '')
            rows.append(dict(zip(COLUMNS, (
                name, version, field, owner, status, reason, offset, width, btf_type,
                ','.join(map(str, sorted({m['btf_type_id'] for m in matching}))),
                component['id'], ','.join(access['writers']),
                ','.join(access['writer_sources']), ','.join(sorted(aliases)) or '<none>'))))
    return sorted(rows, key=lambda row: (row['object_type'], row['type_version'], row['field']))


def write_candidates(path, component, type_version):
    """Yield layout-bound candidate fields; never choose an ambiguous owner."""
    with Path(path).open() as stream:
        for row in csv.DictReader(stream, delimiter='\t'):
            if row['status'] == 'single_source_candidate' and \
                    row['owning_component'] == component and row['type_version'] == type_version:
                yield row


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--manifest', type=Path, required=True)
    parser.add_argument('--btf', type=Path, required=True)
    parser.add_argument('--bpftool', type=Path, required=True)
    parser.add_argument('--elf', type=Path,
                        help='matching ELF image for pointer and pointer-array widths')
    parser.add_argument('--out', type=Path, required=True)
    parser.add_argument('--report', type=Path, required=True)
    args = parser.parse_args()
    with gzip.open(args.manifest, 'rt') if args.manifest.suffix == '.gz' else args.manifest.open() as stream:
        manifest = json.load(stream)
    pointer_size = elf_pointer_size(args.elf) if args.elf else None
    layouts, _, _ = load_btf(args.bpftool, args.btf, include_field_layouts=True,
                           pointer_size=pointer_size)
    rows = ownership_rows(manifest, layouts)
    with args.out.open('w', newline='') as stream:
        writer = csv.DictWriter(stream, fieldnames=COLUMNS, delimiter='\t', lineterminator='\n')
        writer.writeheader()
        writer.writerows(rows)
    counts = Counter(row['status'] for row in rows)
    reasons = Counter(row['reason'] for row in rows if row['status'] == 'ambiguous')
    summary = {'rows': len(rows), **dict(counts), 'ambiguous_reasons': dict(sorted(reasons.items())),
               'pointer_size': pointer_size}
    args.report.write_text(f'''# Generated field ownership for lane U

Generated from `{args.manifest}` and matching BTF `{args.btf}`.

- Observed field/offset rows: **{len(rows)}**.
- Single-source owner candidates: **{counts['single_source_candidate']}**.
- Ambiguous rows with no selected owner: **{counts['ambiguous']}**.
- Resolved fields without observed writers: **{counts['no_writer']}**.

| Ambiguity | Rows |
| --- | ---: |
''' + ''.join(f'| `{reason}` | {count} |\n' for reason, count in sorted(reasons.items())) + '''
`field-ownership.tsv` keys each row by `(object_type, type_version, field)`.
It includes the exact BTF field type, bit offset, bitfield width and BTF type
IDs, plus writer functions and sources. Anonymous aggregate members are
resolved recursively. Unresolved `@bit` offsets remain ambiguous; excluded
out-of-bounds accesses remain in `out-of-bounds-offsets.tsv`.
Fixed-array element boundaries map to the named array field only when no
other BTF member matches that offset. Overlapping union members remain
ambiguous; flexible arrays and unknown element sizes cannot establish a
fixed-array match. Repeated element accesses merge into one field row.
Named members with overlapping BTF ranges also remain ambiguous, even when
each name separately has one writer source. Equal starts detect aliases
even when BTF omits a pointer's size; other overlaps use BTF sizes and
bitfield widths. Unknown-size interiors are not established by this analysis.
''' + (f'The matching ELF `{args.elf}` supplies the {pointer_size}-byte pointer width,\n'
       'including typedef-qualified pointers and fixed arrays of pointers.\n'
       if args.elf else 'No matching ELF was supplied; pointer widths remain unknown.\n') + '''
Empty structs and zero-length arrays occupy no bytes and do not create aliases.
`overlapping_fields` lists those other BTF member names, including members
without an observed writer. Their bytes cannot be attributed to one name
without further alias or active-union analysis.
Rows without a detected overlap use `<none>` in that column.

A field with exact writers from one known source names its discovered object
component as a **candidate** owner. A struct may still have fields written
by other sources, so a candidate field owner does not imply an exclusive
struct owner. Multiple or unknown writer sources, missing field layouts and
conflicting field layouts leave `owning_component` empty. Fields absent
from the table have no observed ownership declaration.

Lane U can read the TSV directly or use
`write_candidates(path, component, type_version)` from `field_ownership.py` for its field
write declarations. This accessor selects only single-source candidates for that version;
it does not select an owner for ambiguous rows. U must bind the declaration
to the component and type version and check actual BTF offsets, access sizes
and types. BTF IDs are local to the input image; consumers resolve the layout
for the target image. This table does not authorize arbitrary writers or
establish alias, synchronization, lifetime or exclusive ownership proofs.

The underlying component census, layout hashes and BusyBox assignments are
unchanged by this publication. No verifier admission or live execution gain
is claimed. The latest four-vCPU G migration/publication/rollback evidence
is in `results/m3-bulk-ownership-20261004/kvm/`; arena compat provides
isolation, not verification of the exported graph.
''')
    print(json.dumps(summary, sort_keys=True))


if __name__ == '__main__':
    main()
