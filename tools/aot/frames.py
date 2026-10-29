"""Read LLVM's ELF stack-size metadata without starting readelf per unit."""
import struct

from tools.aot.elf import ELF, RELA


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
                if cursor >= len(section.data) or shift >= 35:
                    raise ValueError('invalid compiler stack-size record')
                byte = section.data[cursor]
                cursor += 1
                size |= (byte & 127) << shift
                if byte < 128:
                    break
                shift += 7
            names = locations.get(targets.get(address), [])
            if not names:
                raise ValueError('compiler stack record has no function')
            for name in names:
                if name in sizes and sizes[name] != size:
                    raise ValueError('ambiguous compiler stack size: '+name)
                sizes[name] = size
    return sizes
