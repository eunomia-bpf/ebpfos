"""Offsets the guest witness needs to say which task ran a version.

Reading them needs no bpftool: the image's own BTF is a flat list of type
records, and the two numbers are one member offset each. `comm` identifies
the executing task, so a deferred completion (a worker or RCU thread) is
distinguishable from the application itself.

usage: python3 -m tools.aot.tasks IMAGE
"""
import json
import struct
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from tools.aot.elf import ELF  # noqa: E402

KINDS_WITH_SIZE = {1: 4, 3: 12, 14: 4, 17: 4}          # INT, ARRAY, VAR, DECL_TAG
KINDS_WITH_MEMBERS = {4: 12, 5: 12, 15: 12, 19: 12}    # STRUCT, UNION, DATASEC, ENUM64
KINDS_WITH_PARAMS = {6: 8, 13: 8}                      # ENUM, FUNC_PROTO


def btf_sections(image):
    """The image's BTF type records and string table."""
    elf = ELF(image, machine=None, relocatable=False, load_symbols=False)
    data = next(section.data for section in elf.sections if section.name == '.BTF')
    magic, _version, _flags, hdr_len, type_off, type_len, str_off, str_len = \
        struct.unpack_from('<HBBIIIII', data, 0)
    if magic != 0xeb9f:
        raise SystemExit(f'{image} carries no BTF magic')
    return (data[hdr_len+type_off:hdr_len+type_off+type_len],
            data[hdr_len+str_off:hdr_len+str_off+str_len])


def btf_types(image):
    """Every BTF type as (name, kind, size_or_type, payload) in file order."""
    types, strings = btf_sections(image)

    def name(offset):
        return strings[offset:strings.index(b'\0', offset)].decode()

    index, position = 1, 0
    while position < len(types):
        name_off, info, size = struct.unpack_from('<III', types, position)
        kind, count = (info >> 24) & 0x1f, info & 0xffff
        payload = types[position+12:position+12+KINDS_WITH_MEMBERS.get(kind, 0)*count]
        yield index, name(name_off), kind, size, payload
        step = 12 + KINDS_WITH_MEMBERS.get(kind, KINDS_WITH_PARAMS.get(kind, 0))*count
        step += KINDS_WITH_SIZE.get(kind, 0)
        position += step
        index += 1


def struct_members(image, wanted):
    """Offset in bytes of each named member of each named struct."""
    types, strings = btf_sections(image)

    def name(offset):
        return strings[offset:strings.index(b'\0', offset)].decode()

    found = {}
    for _index, structure, kind, _size, payload in btf_types(image):
        if kind not in (4, 5) or not structure:
            continue
        found[structure] = {name(member): bit_offset // 8
                            for member, _type, bit_offset
                            in (struct.unpack_from('<III', payload, at)
                                for at in range(0, len(payload), 12))}
    result = {}
    for structure, members in wanted.items():
        table = found.get(structure) or {}
        for member in members:
            if member not in table:
                raise SystemExit(f'{structure}.{member} is not in {image}\'s BTF')
            result[f'{structure}.{member}'] = table[member]
    return result


def main():
    if len(sys.argv) != 2:
        raise SystemExit(__doc__.splitlines()[-1])
    print(json.dumps(struct_members(sys.argv[1], dict(task_struct=['comm']))))


if __name__ == '__main__':
    main()