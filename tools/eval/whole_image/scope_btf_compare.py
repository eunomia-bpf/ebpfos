"""Compare emitted BTF graphs, retaining every type, name and annotation.

A successful comparison supplies an explicit checked type-ID bijection. This
does not compare verifier results or prove compiler/source equivalence.
"""
from tools.aot.elf import BTF_HEADER, btf_records, btf_extensions
import argparse
from collections import Counter, defaultdict
import gzip
import hashlib
import json
from pathlib import Path
import struct

from scope_codegen import sections


def types(data):
    magic, version, flags, header, offset, length, strings_offset, strings_length = BTF_HEADER.unpack_from(data)
    if (magic, version, flags) != (0xeb9f, 1, 0):
        raise ValueError('expected BTF version 1, little endian, no flags')
    strings = data[header+strings_offset:header+strings_offset+strings_length]
    def name(offset):
        if offset >= len(strings):
            raise ValueError('invalid BTF string offset')
        end = strings.index(0, offset)
        return strings[offset:end].hex()
    strings, records, position = btf_records(data)
    strings = strings[:strings_length]
    end = header+offset+length
    rows = [((0, '', 0, 0, ()), ())]  # void is a real reference target
    for string, info, target, raw_payload in records:
        kind, count = (info >> 24) & 31, info & 65535
        payload = list(struct.unpack('<'+'I'*(len(raw_payload)//4), raw_payload))
        edges = []
        if kind in (2, 8, 9, 10, 11, 12, 13, 14, 17, 18):
            edges.append(target)
            target = 0
        if kind == 3:
            edges.extend(payload[:2]); payload[:2] = [0, 0]
        if kind in (4, 5):
            for index in range(count):
                payload[3*index] = name(payload[3*index])
                edges.append(payload[3*index+1]); payload[3*index+1] = 0
        if kind in (6, 13, 19):
            stride = 3 if kind == 19 else 2
            for index in range(count):
                payload[stride*index] = name(payload[stride*index])
                if kind == 13:
                    edges.append(payload[2*index+1]); payload[2*index+1] = 0
        if kind == 15:
            for index in range(count):
                edges.append(payload[3*index]); payload[3*index] = 0
        rows.append(((kind, name(string), info, target, tuple(payload)), tuple(edges)))
    if position != end or any(edge >= len(rows) for _, edges in rows for edge in edges):
        raise ValueError('invalid BTF type range or reference')
    return rows


def _legacy_types(data):
    magic, version, flags, header, offset, length, strings_offset, strings_length = struct.unpack_from('<HBBIIIII', data)
    if (magic, version, flags) != (0xeb9f, 1, 0):
        raise ValueError('expected BTF version 1, little endian, no flags')
    strings = data[header+strings_offset:header+strings_offset+strings_length]
    def name(offset):
        if offset >= len(strings):
            raise ValueError('invalid BTF string offset')
        end = strings.index(0, offset)
        return strings[offset:end].hex()
    position, end = header+offset, header+offset+length
    rows = [((0, '', 0, 0, ()), ())]  # void is a real reference target
    while position < end:
        string, info, target = struct.unpack_from('<III', data, position)
        position += 12
        kind, count = (info >> 24) & 31, info & 65535
        words = {1:1, 2:0, 3:3, 4:3*count, 5:3*count, 6:2*count,
                 7:0, 8:0, 9:0, 10:0, 11:0, 12:0, 13:2*count,
                 14:1, 15:3*count, 16:0, 17:1, 18:0, 19:3*count}[kind]
        payload = list(struct.unpack_from('<'+'I'*words, data, position))
        position += 4*words
        edges = []
        if kind in (2, 8, 9, 10, 11, 12, 13, 14, 17, 18):
            edges.append(target)
            target = 0
        if kind == 3:
            edges.extend(payload[:2]); payload[:2] = [0, 0]
        if kind in (4, 5):
            for index in range(count):
                payload[3*index] = name(payload[3*index])
                edges.append(payload[3*index+1]); payload[3*index+1] = 0
        if kind in (6, 13, 19):
            stride = 3 if kind == 19 else 2
            for index in range(count):
                payload[stride*index] = name(payload[stride*index])
                if kind == 13:
                    edges.append(payload[2*index+1]); payload[2*index+1] = 0
        if kind == 15:
            for index in range(count):
                edges.append(payload[3*index]); payload[3*index] = 0
        rows.append(((kind, name(string), info, target, tuple(payload)), tuple(edges)))
    if position != end or any(edge >= len(rows) for _, edges in rows for edge in edges):
        raise ValueError('invalid BTF type range or reference')
    return rows


def compare(before, after):
    """Refine candidate classes, then check a complete explicit bijection.

    An unresolved automorphism may conservatively return unknown; partition
    equality alone never establishes equivalence.
    """
    rows = before+after
    labels = [label for label, _ in rows]
    incoming = [[] for _ in rows]
    for index, (_, edges) in enumerate(rows):
        base = len(before) if index >= len(before) else 0
        for position, edge in enumerate(edges):
            incoming[base+edge].append((position, index))
    def number(values):
        palette = {}
        return [palette.setdefault(value, len(palette)) for value in values]
    colors = number(labels)
    while True:
        updated = number([(colors[index], tuple(colors[edge+(len(before) if index >= len(before) else 0)] for edge in edges),
                           tuple(sorted((position, colors[source]) for position, source in incoming[index])))
                          for index, (_, edges) in enumerate(rows)])
        if len(set(updated)) == len(set(colors)):
            colors = updated
            break
        colors = updated
    old, new = colors[:len(before)], colors[len(before):]
    result = dict(before_types=len(before)-1, after_types=len(after)-1,
                  refined_classes=len(set(colors)), partition_counts_equal=Counter(old) == Counter(new))
    if not result['partition_counts_equal']:
        return dict(result, exact_bijection=False, status='different')
    groups = defaultdict(list)
    for index, color in enumerate(new):
        groups[color].append(index)
    mapping = {}
    # Prefer unchanged IDs; remaining equal-class nodes are tried in ID order.
    for index, color in enumerate(old):
        if index < len(new) and new[index] == color:
            mapping[index] = index
            groups[color].remove(index)
    for index, color in enumerate(old):
        if index not in mapping:
            mapping[index] = groups[color].pop(0)
    exact = (len(set(mapping.values())) == len(after) and
             all(label == after[mapping[index]][0] and
                 tuple(mapping[edge] for edge in edges) == after[mapping[index]][1]
                 for index, (label, edges) in enumerate(before)))
    return dict(result, exact_bijection=exact, status='equal_type_graph' if exact else 'unknown',
                changed_type_IDs=sum(index != target for index, target in mapping.items()),
                mapping=mapping if exact else None)


def extensions(data, btf, mapping=None):
    """Resolve BTF.ext type/string references; retain record and section order."""
    if data is None:
        return None
    magic, version, flags, header = struct.unpack_from('<HBBI', data)
    if (magic, version, flags) != (0xeb9f, 1, 0) or header not in (24, 32):
        raise ValueError('unsupported BTF.ext header')
    btf_header = struct.unpack_from('<I', btf, 4)[0]
    strings_offset, strings_length = struct.unpack_from('<II', btf, 16)
    strings = btf[btf_header+strings_offset:btf_header+strings_offset+strings_length]
    def name(offset):
        return strings[offset:strings.index(0, offset)].hex()
    rows = []
    for index, (kind, size) in enumerate([('func', 8), ('line', 16), ('core', 16)]):
        if 8+8*index >= header:
            break
        offset, length = struct.unpack_from('<II', data, 8+8*index)
        if not length:
            continue
        position, end = header+offset, header+offset+length
        stride = struct.unpack_from('<I', data, position)[0]
        position += 4
        if stride != size:
            raise ValueError('unsupported BTF.ext record size')
        while position < end:
            section, count = struct.unpack_from('<II', data, position)
            position += 8
            records = []
            for _ in range(count):
                values = list(struct.unpack_from('<'+'I'*(size//4), data, position))
                position += size
                if kind in ('func', 'core') and mapping is not None:
                    values[1] = mapping[values[1]]
                if kind == 'line':
                    values[1], values[2] = name(values[1]), name(values[2])
                elif kind == 'core':
                    values[2] = name(values[2])
                records.append(values)
            rows.append((kind, name(section), records))
        if position != end:
            raise ValueError('invalid BTF.ext record range')
    return rows


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--before', type=Path, required=True)
    parser.add_argument('--after', type=Path, required=True)
    parser.add_argument('--out', type=Path, required=True)
    args = parser.parse_args()
    elf = [sections(path.read_bytes()) for path in (args.before, args.after)]
    data = [value['.BTF'] for value in elf]
    result = compare(*(types(value) for value in data))
    if result['exact_bijection']:
        before_ext = btf_extensions(elf[0].get('.BTF.ext'), data[0], result['mapping'])
        after_ext = btf_extensions(elf[1].get('.BTF.ext'), data[1])
        result.update(BTF_extensions_equal=before_ext == after_ext,
                      BTF_extension_records={kind: sum(len(records) for label, _, records in (before_ext or []) if label == kind)
                                             for kind in ['func', 'line', 'core']})
    else:
        result['BTF_extensions_equal'] = None
    result.update(before=str(args.before), after=str(args.after),
                  BTF_SHA256=[hashlib.sha256(value).hexdigest() for value in data],
                  raw_BTF_equal=data[0] == data[1], verifier_outcomes_compared=False)
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_bytes(gzip.compress(json.dumps(result).encode(), mtime=0))
    print(json.dumps({key:value for key,value in result.items() if key != 'mapping'}))
