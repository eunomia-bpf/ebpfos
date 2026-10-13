#!/usr/bin/env python3
"""Read a saved WK writer ledger; authority membership is not effect closure."""
import argparse
import collections
import csv
import ctypes
import gzip
import hashlib
import json
from pathlib import Path


def report(run, fields, libbpf, output):
    identity = json.load(gzip.open(run / 'identity.json.gz', 'rt'))
    image = Path(identity['kernel_build']) / 'vmlinux'
    # WK's vmlinux.btf key names the selected ELF when kernel_build is set.
    # Its native type IDs must be joined to the table from that same image.
    with image.open('rb') as stream:
        digest = hashlib.file_digest(stream, 'sha256').hexdigest()
    if digest != identity['input']['vmlinux.btf']:
        raise RuntimeError('saved WK image BTF changed: ' + str(image))
    library = ctypes.CDLL(str(libbpf))
    for name, arguments, result in [
        ('btf__parse', [ctypes.c_char_p, ctypes.c_void_p], ctypes.c_void_p),
        ('btf__find_by_name_kind', [ctypes.c_void_p, ctypes.c_char_p, ctypes.c_uint], ctypes.c_int),
        ('btf__type_by_id', [ctypes.c_void_p, ctypes.c_uint], ctypes.c_void_p),
        ('btf__name_by_offset', [ctypes.c_void_p, ctypes.c_uint], ctypes.c_char_p),
        ('btf__free', [ctypes.c_void_p], None),
    ]:
        function = getattr(library, name)
        function.argtypes, function.restype = arguments, result
    btf = library.btf__parse(str(image).encode(), None)
    if not btf or btf >= (1 << 64) - 4095:
        raise RuntimeError('cannot read saved WK image BTF: ' + str(image))
    spans = {}
    try:
        for field in fields:
            record, member = field.rsplit('.', 1)
            ident = library.btf__find_by_name_kind(btf, record.encode(), 4)
            if ident <= 0:
                raise RuntimeError('missing native record: ' + record)
            pointer = library.btf__type_by_id(btf, ident)
            header = (ctypes.c_uint32 * 3).from_address(pointer)
            matches = []
            for index in range(header[1] & 0xffff):
                value = (ctypes.c_uint32 * 3).from_address(pointer + 12 + index * 12)
                name = library.btf__name_by_offset(btf, value[0]).decode()
                if name == member:
                    bit = value[2] & 0xffffff if header[1] >> 31 else value[2]
                    width = value[2] >> 24 if header[1] >> 31 else 0
                    if bit % 8 or width:
                        raise RuntimeError('not a complete callback pointer: ' + field)
                    matches.append((ident, bit // 8, 8))
            if len(matches) != 1:
                raise RuntimeError('missing or ambiguous native member: ' + field)
            spans[field] = matches[0]
    finally:
        library.btf__free(btf)
    grants = collections.Counter()
    authorized = collections.defaultdict(set)
    with gzip.open(run / 'field-authority.tsv.gz', 'rt') as stream:
        for row in csv.DictReader(stream, delimiter='\t'):
            owner = row['function']
            grants[owner] += 1
            ident, offset, size = (int(row[key]) for key in ('btf_id', 'offset', 'size'))
            for field, (native, start, width) in spans.items():
                if native == ident and offset < start + width and start < offset + size:
                    authorized[owner].add(field)
    writes = collections.defaultdict(collections.Counter)
    with gzip.open(run / 'write-sites.tsv.gz', 'rt') as stream:
        for row in csv.DictReader(stream, delimiter='\t'):
            writes[row['function']][row['status']] += 1
    bindings = json.load(gzip.open(run / 'field-bindings.json.gz', 'rt'))
    reasons = collections.defaultdict(collections.Counter)
    for row in bindings['write_effects']['unattributed_write_sites']:
        reasons[row['function']][row['reason']] += 1
    rows = []
    for field, (ident, offset, size) in spans.items():
        sources = [row for row in bindings['fields'] if row['field'] == 'struct ' + field]
        if not sources:
            raise RuntimeError('field absent from saved source effects: ' + field)
        targets = sorted({target for row in sources for target in row['targets']})
        owners = sorted({owner for row in sources for owner in row['writers']})
        rows.append(dict(kind='field', field=field, function='', sites=len(targets),
                         detail=json.dumps(dict(native_btf_id=ident, offset=offset, size=size,
                                                targets=targets, source_writers=owners,
                                                unknown=sorted({reason for row in sources for reason in row['unknown']})),
                                           separators=(',', ':'))))
        for owner in owners:
            rows.append(dict(kind='source_writer', field=field, function=owner,
                             authorized_fields=';'.join(sorted(authorized[owner])),
                             detail='source producer; authority absence does not remove its effect'))
    for owner in sorted(set(reasons) | set(authorized)):
        if not reasons[owner] and not authorized[owner]:
            continue
        rows.append(dict(kind='remaining_writer', function=owner,
                         sites=sum(reasons[owner].values()), authority_rows=grants[owner],
                         authorized_fields=';'.join(sorted(authorized[owner])),
                         typed_field_sites=writes[owner]['field'],
                         unresolved_store_sites=writes[owner]['unresolved'],
                         global_sites=writes[owner]['global'], stack_sites=writes[owner]['stack'],
                         detail=json.dumps(dict(sorted(reasons[owner].items())), separators=(',', ':'))))
    columns = ['kind', 'field', 'function', 'sites', 'authority_rows', 'authorized_fields',
               'typed_field_sites', 'unresolved_store_sites', 'global_sites', 'stack_sites', 'detail']
    with output.open('w', newline='') as stream:
        writer = csv.DictWriter(stream, fieldnames=columns)
        writer.writeheader()
        writer.writerows(rows)
    summary = dict(fields=len(spans), authority_rows=sum(grants.values()),
                   unattributed_sites=sum(sum(value.values()) for value in reasons.values()),
                   unattributed_writers=sum(bool(value) for value in reasons.values()),
                   authorized_writers={field: sorted(owner for owner, value in authorized.items() if field in value)
                                       for field in spans},
                   discharged_sites=0, csv_rows=len(rows), csv_bytes=output.stat().st_size)
    print(json.dumps(summary, indent=2))
    return summary


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--run', type=Path, required=True)
    parser.add_argument('--field', action='append', required=True)
    parser.add_argument('--libbpf', type=Path, required=True)
    parser.add_argument('--out', type=Path, required=True)
    args = parser.parse_args()
    report(args.run, args.field, args.libbpf, args.out)
