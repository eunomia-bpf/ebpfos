#!/usr/bin/env python3
"""Finalize resolver metadata after generated types, before numeric ID lookup."""
import argparse
import gzip
import json
from pathlib import Path
import struct
import subprocess
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]/"tests"))
from test_elf_types import sections, FIXED, VARIABLE


def main():
    p = argparse.ArgumentParser(__doc__)
    for name in ('before', 'after', 'out'):
        p.add_argument('--' + name, type=Path, required=True)
    a = p.parse_args()
    a.out.mkdir(parents=True, exist_ok=True)
    commands = []

    def run(label, argv, env=None):
        argv = list(map(str, argv))
        result = subprocess.run(argv, capture_output=True, env=env)
        commands.append(dict(label=label, argv=argv, rc=result.returncode))
        (a.out / (label + '.log.gz')).write_bytes(gzip.compress(result.stdout + result.stderr))
        (a.out / 'commands.json').write_text(json.dumps(commands, indent=2) + '\n')
        result.check_returncode()
        return result.stdout.decode()

    source = a.out / 'source.c'
    source.write_text('''typedef unsigned long word;
struct node { struct node *next; word value; };
void writer(struct node *p) { p->value++; }
word reader(const struct node *p) { return p->value; }
''')
    run('native', ['clang-18', '-O2', '-g', '-target', 'bpf', '-c', source, '-o', a.out / 'native.o'])
    raw = sections((a.out / 'native.o').read_bytes())[1]['.BTF'][1]
    magic, version, flags, header, toff, tlen, soff, slen = struct.unpack_from('<HBBIIIII', raw)
    original = raw[header + toff:header + toff + tlen]
    original_strings = raw[header + soff:header + soff + slen]
    nodes = []
    at = 0
    while at < len(original):
        name, info, target = struct.unpack_from('<III', original, at)
        kind, count = (info >> 24) & 31, info & 0xffff
        size = 12 + FIXED[kind] * (count if kind in VARIABLE else 1)
        spelling = original_strings[name:original_strings.index(0, name)].decode()
        nodes.append((spelling, kind, original[at:at + size]))
        at += size
    record_id, record = next((i + 1, node[2]) for i, node in enumerate(nodes) if node[:2] == ('node', 4))
    n = len(nodes)
    rows = []
    for case in ('single', 'identical', 'recursive', 'offset', 'name', 'qualifier', 'type_tag', 'bitfield', 'flavour'):
        strings = bytearray(original_strings)

        def string(value):
            offset = len(strings)
            strings.extend(value.encode() + b'\0')
            return offset

        clone = bytearray(record)
        extra = b''
        if case == 'recursive':
            # The second graph has its own self pointer, not the first ID.
            extra = struct.pack('<III', 0, 2 << 24, n + 2)
            struct.pack_into('<I', clone, 16, n + 1)
        elif case == 'offset':
            struct.pack_into('<I', clone, 32, 32)
        elif case == 'name':
            struct.pack_into('<I', clone, 24, string('other_value'))
        elif case in ('qualifier', 'type_tag'):
            if case == 'qualifier':
                extra = struct.pack('<III', 0, 10 << 24, record_id)
            else:
                extra = struct.pack('<III', string('user'), 18 << 24, record_id)
            extra += struct.pack('<III', 0, 2 << 24, n + 1)
            struct.pack_into('<I', clone, 16, n + 2)
        elif case == 'bitfield':
            info = struct.unpack_from('<I', clone, 4)[0]
            struct.pack_into('<I', clone, 4, info | (1 << 31))
            struct.pack_into('<I', clone, 32, (32 << 24) | 64)
        elif case == 'flavour':
            struct.pack_into('<I', clone, 0, string('node___different'))
        if case != 'single':
            extra += clone
        types = original + extra
        image = a.out / (case + '.btf')
        image.write_bytes(struct.pack('<HBBIIIII', magic, version, flags, header, 0,
                                      len(types), len(types), len(strings)) + types + strings)
        def record_count(path):
            data = path.read_bytes()
            _, _, _, h, t, length, st, sl = struct.unpack_from('<HBBIIIII', data)
            names = data[h + st:h + st + sl]
            cursor, end, count = h + t, h + t + length, 0
            while cursor < end:
                off, info, _ = struct.unpack_from('<III', data, cursor)
                kind, n = (info >> 24) & 31, info & 0xffff
                name = names[off:names.index(0, off)].decode()
                count += kind == 4 and name.split('___')[0] == 'node'
                cursor += 12 + FIXED[kind] * (n if kind in VARIABLE else 1)
            assert cursor == end
            return count

        for arm, resolver in (('before', a.before), ('after', a.after)):
            obj = a.out / (case + '-' + arm + '.o')
            obj.write_bytes((a.out / 'native.o').read_bytes())
            run(case + '-' + arm, [resolver.resolve(), '--btf', image, obj])
            output = Path(str(obj) + '.BTF')
            count = record_count(output)
            expected = 1 if case == 'single' or (arm == 'after' and case in ('identical', 'recursive')) else 2
            assert count == expected, (case, arm, count, expected)
            assert obj.read_bytes() == (a.out / 'native.o').read_bytes()
            if arm == 'after':
                # Retained executable IDs must still bypass all transforms.
                preserved = a.out / (case + '-preserved.o')
                preserved.write_bytes(obj.read_bytes())
                run(case + '-preserved', [resolver.resolve(), '--preserve-ids', '--btf', image, preserved])
                assert Path(str(preserved) + '.BTF').read_bytes() == image.read_bytes(), case
                run(case + '-repeat', [resolver.resolve(), '--btf', output, obj])
                assert record_count(output) == count, case
            rows.append(dict(case=case, arm=arm, record_count=count, expected=expected))
    (a.out / 'summary.json').write_text(json.dumps(rows, indent=2) + '\n')
    print(json.dumps(dict(cases=9, rows=len(rows), object_unchanged=True, preserved_ids=True, repeat_counts=True)))


if __name__ == '__main__':
    main()
