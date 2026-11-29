"""Read LLVM's ELF stack-size metadata without starting readelf per unit."""
import struct

from tools.aot.elf import ELF, RELA


def symbolize_relocations(path):
    """Keep stack sizes linkable by naming their existing function symbols."""
    image=ELF(path,machine=247)
    locations={(section,offset):index for index,_,section,offset,_ in image.functions()}
    changed=False
    for rel in image.sections:
        if rel.header[1]not in(4,9)or image.sections[rel.header[7]].name!='.stack_sizes':continue
        section=image.sections[rel.header[7]]
        data=bytearray(rel.data);payload=bytearray(section.data)
        record=RELA if rel.header[1]==4 else struct.Struct('<QQ')
        for at in range(0,len(data),record.size):
            fields=list(record.unpack_from(data,at));offset,info=fields[:2];symbol=info>>32
            if image.symbols[symbol][1]&15!=3:continue
            addend=fields[2]if len(fields)==3 else struct.unpack_from('<Q',payload,offset)[0]
            function=locations.get((image.symbol_sections[symbol],image.symbols[symbol][4]+addend))
            if function is None:continue
            fields[1]=(function<<32)|(info&0xffffffff)
            if len(fields)==3:fields[2]=0
            else:struct.pack_into('<Q',payload,offset,0)
            record.pack_into(data,at,*fields);changed=True
        rel.data=bytes(data);section.data=bytes(payload)
    if changed:image.write(path)


def frames(path):
    image = ELF(path, machine=247)  # EM_BPF; no instructions are interpreted.
    locations = {}
    for _, name, section, offset, _ in image.functions():
        locations.setdefault((section, offset), []).append(name)
    sizes = {}
    for index, section in enumerate(image.sections):
        if section.name != '.stack_sizes':
            continue
        targets = {}
        for rel in image.sections:
            if rel.header[7] != index or rel.header[1] not in (4, 9):
                continue
            record = RELA if rel.header[1] == 4 else struct.Struct('<QQ')
            for at in range(0, len(rel.data), record.size):
                fields = record.unpack_from(rel.data, at)
                offset, info = fields[:2]
                symbol = info >> 32
                addend = fields[2] if len(fields) == 3 else struct.unpack_from('<Q', section.data, offset)[0]
                targets[offset] = (image.symbol_sections[symbol], image.symbols[symbol][4] + addend)
        cursor = 0
        while cursor < len(section.data):
            address = cursor
            cursor += 8
            size = shift = 0
            while True:
                byte = section.data[cursor]
                cursor += 1
                size |= (byte & 127) << shift
                if byte < 128:
                    break
                shift += 7
            names = locations.get(targets.get(address), [])
            for name in names:
                sizes[name] = size
    return sizes
