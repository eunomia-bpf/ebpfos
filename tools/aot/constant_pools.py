"""Bind address-insignificant source constants to final-image ELF data pools.

This copies data and translates data relocations. Machine instructions continue
through the upstream verifier and JIT. Section layout is retained, including
one-past pointers and offsets between adjacent constants.
"""
import argparse
import json
from pathlib import Path
import struct
import subprocess

from tools.aot.elf import ELF, RELA


def describe_machine_pools(image, selected, namespace):
    """Describe untyped LLVM machine pools without changing instructions.

    LLVM can leave an empty DATASEC for anonymous tables, or emit several
    ELF sections with that same name. Give each actual allocation its own
    byte extent so libbpf and AOT export identify the right read-only map.
    Existing source types and all existing BTF IDs remain intact.
    """
    btf = next(section for section in image.sections if section.name == '.BTF')
    blob = btf.data
    header = list(struct.unpack_from('<HBBIIIII', blob))
    size, type_at, type_size, str_at, str_size = header[3:]
    types = blob[size+type_at:size+type_at+type_size]
    strings = bytearray(blob[size+str_at:size+str_at+str_size])
    records, datasecs, offset = [], {}, 0
    while offset < len(types):
        name, info, _ = struct.unpack_from('<III', types, offset)
        kind, count = info >> 24 & 31, info & 65535
        extra = {1: 4, 3: 12, 4: count*12, 5: count*12, 6: count*8,
                 13: count*8, 14: 4, 15: count*12, 17: 4, 19: count*12}.get(kind, 0)
        if kind == 15:
            datasecs[ELF.string(strings, name)] = (len(records), count)
        records.append(types[offset:offset+12+extra])
        offset += 12+extra
    names = {image.sections[index].name for index in selected
             if datasecs.get(image.sections[index].name, (None, 0))[1] == 0}
    if not names:
        return

    def string(value):
        at = len(strings)
        strings.extend(value.encode()+b'\0')
        return at

    def record(value):
        records.append(value)
        return len(records)

    byte = record(struct.pack('<IIII', string('__aot_pool_byte'), 1 << 24, 1, 8))
    index_type = record(struct.pack('<IIII', string('__aot_pool_index'), 1 << 24, 4, 32))
    claimed = set()
    # Include unnamed, unreferenced duplicates too: libbpf creates their maps
    # even when this particular function never loads their address.
    for index, section in enumerate(image.sections):
        original = section.name
        if (original not in names or section.header[1] != 1 or
                section.header[2] & 7 != 2 or not section.data):
            continue
        if original in claimed:
            section.name = f'.rodata.aot.{index}'
        claimed.add(original)
        symbol = f'__aot_pool_bytes_{index}'
        array = record(struct.pack('<IIIIII', 0, 3 << 24, 0,
                                   byte, index_type, len(section.data)))
        variable = record(struct.pack('<IIII', string(symbol), 14 << 24, array, 1))
        image.add_global(symbol, index, size=len(section.data))
        image.symbols[-1][1] = 0x11  # STB_GLOBAL | STT_OBJECT
        description = struct.pack('<IIIIII', string(section.name),
            (15 << 24) | 1, len(section.data), variable, 0, len(section.data))
        existing = datasecs.get(original) if section.name == original else None
        if existing is not None:
            records[existing[0]] = description
        else:
            record(description)
    types = b''.join(records)
    header[4:8] = [0, len(types), len(types), len(strings)]
    btf.data = struct.pack('<HBBIIIII', *header)+blob[24:size]+types+strings


def tag_functions(blob, bindings):
    """Append DECL_TAG records without changing any existing BTF type ID."""
    header = list(struct.unpack_from('<HBBIIIII', blob))
    magic, version, flags, size, type_at, type_size, str_at, str_size = header
    if magic != 0xeb9f or version != 1 or flags:
        raise ValueError('unsupported BTF header')
    types = bytearray(blob[size+type_at:size+type_at+type_size])
    strings = bytearray(blob[size+str_at:size+str_at+str_size])
    ids, offset, index = [], 0, 1
    while offset < type_size:
        _, info, _ = struct.unpack_from('<III', types, offset)
        kind, count = info >> 24 & 31, info & 65535
        if kind == 12:
            ids.append(index)
        extra = {1: 4, 3: 12, 4: count*12, 5: count*12, 6: count*8,
                 13: count*8, 14: 4, 15: count*12, 17: 4, 19: count*12}.get(kind, 0)
        offset += 12 + extra
        index += 1
    if offset != type_size:
        raise ValueError('invalid BTF type layout')
    for section, symbol in bindings.items():
        key = f'aot:constant-pool:{section}:{symbol}'.encode()+b'\0'
        name = len(strings)
        strings += key
        for target in ids:
            types += struct.pack('<IIIi', name, 17 << 24, target, -1)
    header[4:8] = [0, len(types), len(types), len(strings)]
    return struct.pack('<HBBIIIII', *header) + blob[24:size] + types + strings


def pool(source, output, sidecar, names, namespace):
    image = ELF(source, machine=247)
    anonymous = isinstance(names, dict) and names['anonymous']
    eligible = set(names['names'] if isinstance(names, dict) else names)
    sections = {}
    # LLVM can fold an unnamed source constant into an anonymous machine
    # constant pool. The source must also permit copying every contributing
    # constant: private linkage alone does not make an address insignificant.
    # Only consider pools actually addressed by BPF instructions;
    # unrelated read-only metadata such as .eh_frame is not program data.
    addressed = set()
    for rel in image.sections:
        if rel.header[1] not in (4, 9) or not image.sections[rel.header[7]].header[2] & 4:
            continue
        width = 24 if rel.header[1] == 4 else 16
        for at in range(0, len(rel.data), width):
            _, info = struct.unpack_from('<QQ', rel.data, at)
            if info & 0xffffffff == 1:  # R_BPF_64_64
                addressed.add(image.symbol_sections[info >> 32])
    for i, section in enumerate(image.sections):
        if section.header[1] != 1 or section.header[2] & 7 != 2 or not section.data:
            continue
        objects = [image.symbol_name(sym) for sym, at in zip(image.symbols, image.symbol_sections)
                   if at == i and sym[1] & 15 == 1]
        if (objects and all(name in eligible for name in objects)) or (anonymous and not objects and i in addressed):
            sections[i] = f'__aot_pool_{namespace}_{i}'
    if not sections:
        Path(output).symlink_to(Path(source).resolve())
        return False
    data = ELF.empty()
    targets, signatures, members = {}, {}, {}
    for index, symbol in sections.items():
        original = image.sections[index]
        targets[index] = data.add_section('.rodata.aot.'+symbol, original.data,
                                          flags=0x202, align=original.header[8])
        data.add_global(symbol, targets[index], size=len(original.data))
        signatures[index] = len(data.symbols)-1
        members[index] = [targets[index]]
    for rel in image.sections:
        index = rel.header[7]
        if index not in sections or rel.header[1] not in (4, 9):
            continue
        records = []
        width = 24 if rel.header[1] == 4 else 16
        for at in range(0, len(rel.data), width):
            offset, info = struct.unpack_from('<QQ', rel.data, at)
            if info & 0xffffffff != 2:  # R_BPF_64_ABS64, an eight-byte address in data
                raise ValueError('unsupported constant data relocation')
            sym_index = info >> 32
            sym = image.symbols[sym_index]
            target = image.symbol_sections[sym_index]
            addend = struct.unpack_from('<q', rel.data, at+16)[0] if width == 24 else struct.unpack_from('<q', image.sections[index].data, offset)[0]
            if target in sections:
                symbol = sections[target]
                addend += sym[4]
            else:
                symbol = image.symbol_name(sym)
                if not symbol or (target and sym[1] & 15 != 2):
                    raise ValueError('constant points into non-private source storage')
            data.add_global(symbol, 0)
            records.append(RELA.pack(offset, ((len(data.symbols)-1) << 32) | 1, addend))
            payload = bytearray(data.sections[targets[index]].data)
            payload[offset:offset+8] = b'\0'*8
            data.sections[targets[index]].data = bytes(payload)
        members[index].append(data.add_section('.rela'+data.sections[targets[index]].name, b''.join(records),
                         kind=4, flags=0x200, link=data.symtab, info=targets[index], align=8, entsize=24))
    for index, group in members.items():
        data.add_section('.group.'+sections[index], struct.pack('<'+'I'*(1+len(group)), 1, *group),
                         kind=17, link=data.symtab, info=signatures[index], align=4, entsize=4)
    data.add_section('.note.GNU-stack', b'')
    describe_machine_pools(image, sections, namespace)
    btf = next(section for section in image.sections if section.name == '.BTF')
    btf.data = tag_functions(btf.data, {image.sections[i].name: name for i, name in sections.items()})
    data.write(sidecar)
    image.write(output)
    return True


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--object', type=Path, required=True)
    parser.add_argument('--source', type=Path, required=True)
    parser.add_argument('--names-tool', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True)
    parser.add_argument('--namespace', required=True)
    args = parser.parse_args()
    args.output.mkdir(parents=True, exist_ok=True)
    names = json.loads(subprocess.check_output([args.names_tool, args.source]))
    present = pool(args.object, args.output/'program.o', args.output/'constants.o', names, args.namespace)
    print(json.dumps(dict(constants=present)))


if __name__ == '__main__':
    main()
