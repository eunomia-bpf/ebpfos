"""Carry native-sequence ELF records from the shared JIT into an A1 object.

This merges sections and relocations. All executable bytes and all instruction
locations come from the x86 JIT; no instruction is selected here.
"""
import struct

from tools.aot.elf import ELF, RELA


def native_records(image):
    """Read the native ELF for every record referenced by this compiled unit."""
    note = next((section.data for section in image.sections if section.name == '.bpf.native'), b'')
    offsets = sorted({struct.unpack_from('<I', section.data, at+4)[0]
                      for section in image.sections if section.header[2] & 4
                      for at in range(0, len(section.data)-7, 8)
                      if section.data[at] == 0x85 and section.data[at+1] >> 4 == 5})
    for offset in offsets:
        header = struct.unpack_from('<IIHH7I4H4I', note, offset)
        start, size = header[5:7]
        yield offset, header, note[offset+start:offset+start+size]


def merge_native(image, owner=None):
    """owner names the exported body. A source function exported as a
    subprogram copy in several programs has one JIT name; its labels are
    global, so each copy needs its own or every copy's alternatives,
    exception entries and goto targets bind to one of them."""
    note = next((s for s in image.sections if s.name == '.bpf.aot.native'), None)
    if note is None or not note.data:
        return
    data = note.data
    magic, version, count, reserved = struct.unpack_from('<4I', data)
    text = next(i for i, s in enumerate(image.sections) if s.header[2] & 4)
    function = owner or next(image.functions())[1]
    main = bytearray(image.sections[text].data)
    cursor = 16
    for sequence in range(count):
        insn, size, sections, gotos = struct.unpack_from('<4I', data, cursor)
        cursor += 16
        offsets = struct.unpack_from('<' + 'I' * sections, data, cursor)
        cursor += sections * 4
        targets = struct.unpack_from('<' + 'I' * gotos, data, cursor)
        cursor += gotos * 4
        record = data[cursor:cursor + size]
        cursor += size
        header = struct.unpack_from('<IIHH7I4H4I', record)
        elf_offset, elf_size = header[5:7]
        goto_offset, goto_count = header[9:11]
        original = ELF(record[elf_offset:elf_offset + elf_size])
        original_text = next(i for i, s in enumerate(original.sections) if s.name == '.text')
        remap = {original_text: text}
        bases = {original_text: offsets[original_text]}
        goto_offsets = {struct.unpack_from('<I', record, goto_offset + i * 8)[0]: targets[i]
                        for i in range(goto_count)}
        for index, section in enumerate(original.sections):
            h = section.header
            if index == original_text:
                continue
            # Non-allocated payloads include objtool's original assembly
            # annotations. Retain their bytes and relocations for the normal
            # AOT object checks, without assigning them runtime addresses.
            if not h[2] & 2 and h[1] not in (1, 7, 8):
                continue
            destination = next((i for i, old in enumerate(image.sections)
                                if old.name == section.name and old.header[1:3] == h[1:3]), None)
            if destination is None:
                destination = image.add_section(section.name, b'', kind=h[1], flags=h[2],
                                                align=h[8], entsize=h[9])
            target_section = image.sections[destination]
            old_size = target_section.header[5] if h[1] == 8 else len(target_section.data)
            padding = -old_size % max(h[8], 1)
            bases[index] = old_size + padding
            target_section.data += b'\0' * padding + section.data
            target_section.header[5] = bases[index] + h[5]
            target_section.header[8] = max(target_section.header[8], h[8])
            remap[index] = destination
            # Side sections occupy space after the JIT epilogue at runtime.
            # ELF gives them their own sections; retain INT3 padding at their
            # former locations so every JIT branch address stays unchanged.
            if h[2] & 2:
                begin, end = offsets[index], offsets[index] + h[5]
                main[begin:end] = b'\xcc' * (end - begin)

        for index, destination in remap.items():
            if index == original_text:
                continue
            h = original.sections[index].header
            if h[2] & 0x80:  # SHF_LINK_ORDER
                image.sections[destination].header[6] = remap[h[6]]
            if h[2] & 0x40:  # SHF_INFO_LINK
                image.sections[destination].header[7] = remap[h[7]]

        symbols = {0: 0}

        def symbol(index):
            if index in symbols:
                return symbols[index]
            sym = original.symbols[index]
            section = original.symbol_sections[index]
            name = original.symbol_name(sym)
            unique = f'.__bpf_native_{function}_{sequence}_{index}'
            local = (sym[1] >> 4) == 0 or (sym[1] & 15) == 3
            value = sym[4]
            if section == 0 and name.startswith('__bpf_native_goto_'):
                section, value, name = text, goto_offsets[int(name[18:])], unique
            elif section == 0:
                # Preserve the native symbol name for the final kernel link.
                pass
            elif section in (0xfff1,0xfff2):
                name = unique if local else name
            else:
                if section in remap:
                    value += bases[section]
                    section, name = remap[section], unique if local else name
                else:
                    # A non-emitted payload supplies no definition here.
                    # The ordinary final linker resolves its original name.
                    section, value = 0, 0
            if section == 0xfff1:
                image.add_absolute(name, value)
            else:
                image.add_global(name,section,value,sym[5])
                if section==0xfff2:image.symbols[-1][3]=0xfff2
            if section == 0:
                image.symbols[-1][1] = sym[1]
            elif sym[1] & 15 != 3:
                image.symbols[-1][1] = (0x20 if sym[1] >> 4 == 2 else 0x10) | (sym[1] & 15)
            image.symbols[-1][2] = sym[2]
            image.symbols[-1][5] = sym[5]
            symbols[index] = len(image.symbols) - 1
            return symbols[index]

        for index, sym in enumerate(original.symbols[1:], 1):
            section = original.symbol_sections[index]
            if sym[1] >> 4 and (section in remap or section == 0xfff1):
                symbol(index)

        for section in original.sections:
            h = section.header
            if h[1] != 4 or h[7] not in remap:
                continue
            destination = remap[h[7]]
            rela = next((s for s in image.sections if s.header[1] == 4 and
                         s.header[7] == destination), None)
            if rela is None:
                idx = image.add_section('.rela' + image.sections[destination].name, b'',
                                        kind=4, link=image.symtab, info=destination,
                                        align=8, entsize=RELA.size)
                rela = image.sections[idx]
            for at in range(0, len(section.data), RELA.size):
                offset, info, addend = RELA.unpack_from(section.data, at)
                kind, target = info & 0xffffffff, symbol(info >> 32)
                offset += bases[h[7]]
                if h[7] == original_text and kind != 0:
                    width = 8 if kind in (1, 24) else 4
                    main[offset:offset + width] = b'\0' * width
                rela.data += RELA.pack(offset, (target << 32) | kind, addend)
    image.sections[text].data = bytes(main)
    note.data = b''
    note.header[1] = 0  # Consumed export metadata is no longer an ELF payload.
