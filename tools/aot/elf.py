"""Small ELF64 relocatable editor used by the AOT section linker.

Section indices and relocation symbol indices are retained. This matters for
kernel patch tables, debug information, objtool records and local symbols.
No instruction decoding or code generation happens here.
"""
from dataclasses import dataclass
from pathlib import Path
import gzip
import struct

EHDR = struct.Struct('<16sHHIQQQIHHHHHH')
SHDR = struct.Struct('<IIQQQQIIQQ')
SYM = struct.Struct('<IBBHQQ')
RELA = struct.Struct('<QQq')
XINDEX = 0xffff


@dataclass
class Section:
    header: list
    data: bytes
    name: str = ''


class ELF:
    def __init__(self, path, *, relocatable=True, machine=62, load_symbols=True):
        data = path if isinstance(path, bytes) else Path(path).read_bytes()
        # Prepared runtime objects use gzip transport; their ELF contents and
        # metadata are identical to the plain inputs accepted by the loader.
        if data.startswith(b'\x1f\x8b'):
            data = gzip.decompress(data)
        self.header = list(EHDR.unpack_from(data))
        if (self.header[0][:6] != b'\x7fELF\x02\x01' or
                (machine is not None and self.header[2] != machine) or
                (relocatable and (self.header[1] != 1 or self.header[5])) or
                self.header[11] != SHDR.size):
            raise ValueError('AOT linking needs little-endian x86-64 ET_REL')
        offset = self.header[6]
        first = SHDR.unpack_from(data, offset)
        count = self.header[12] or first[5]
        self.shstr = first[6] if self.header[13] == XINDEX else self.header[13]
        self.sections = []
        for index in range(count):
            h = list(SHDR.unpack_from(data, offset + index * SHDR.size))
            payload = b'' if h[1] in (0, 8) else data[h[4]:h[4]+h[5]]
            self.sections.append(Section(h, payload))
        names = self.sections[self.shstr].data
        for section in self.sections:
            section.name = self.string(names, section.header[0])
        if not load_symbols:
            return
        self.symtab = next(i for i, s in enumerate(self.sections) if s.header[1] == 2)
        table = self.sections[self.symtab]
        self.symbols = [list(SYM.unpack_from(table.data, n))
                        for n in range(0, len(table.data), SYM.size)]
        self.extended = next((i for i, s in enumerate(self.sections)
                              if s.header[1] == 18 and s.header[6] == self.symtab), None)
        extended = self.sections[self.extended].data if self.extended else b''
        self.symbol_sections = [struct.unpack_from('<I', extended, i * 4)[0]
                                if sym[3] == XINDEX else sym[3]
                                for i, sym in enumerate(self.symbols)]

    @classmethod
    def empty(cls):
        """Create a data-only native relocatable object."""
        result = cls.__new__(cls)
        ident = b'\x7fELF\x02\x01\x01' + b'\0'*9
        result.header = [ident, 1, 62, 1, 0, 0, 0, 0, EHDR.size, 0, 0,
                         SHDR.size, 4, 1]
        result.sections = [Section([0]*10, b''),
                           Section([0, 3, 0, 0, 0, 1, 0, 0, 1, 0], b'\0', '.shstrtab'),
                           Section([0, 3, 0, 0, 0, 1, 0, 0, 1, 0], b'\0', '.strtab'),
                           Section([0, 2, 0, 0, 0, SYM.size, 2, 1, 8, SYM.size],
                                   b'\0'*SYM.size, '.symtab')]
        result.shstr, result.symtab, result.extended = 1, 3, None
        result.symbols, result.symbol_sections = [[0]*6], [0]
        return result

    @staticmethod
    def string(data, offset):
        return data[offset:data.index(b'\0', offset)].decode('utf-8', errors='surrogateescape')

    def symbol_name(self, symbol):
        strings = self.sections[self.sections[self.symtab].header[6]].data
        return self.string(strings, symbol[0])

    def functions(self):
        for index, sym in enumerate(self.symbols):
            section = self.symbol_sections[index]
            ordinary = sym[3] < 0xff00 or sym[3] == XINDEX
            if ordinary and sym[1] & 15 == 2 and 0 < section < len(self.sections) and sym[5]:
                yield index, self.symbol_name(sym), section, sym[4], sym[5]

    def add_global(self, name, section, offset=0, size=0):
        strings = self.sections[self.sections[self.symtab].header[6]]
        name_offset = len(strings.data)
        strings.data += name.encode() + b'\0'
        self.symbols.append([name_offset, 0x10, 0, 0, offset, size])
        self.symbol_sections.append(section)

    def add_absolute(self, name, value):
        self.add_global(name, 0xfff1, value)
        self.symbols[-1][3] = 0xfff1

    def add_section(self, name, data, *, flags=0, align=1, kind=1, link=0, info=0, entsize=0):
        self.sections.append(Section([0, kind, flags, 0, 0, len(data),
                                      link, info, align, entsize], data, name))
        return len(self.sections) - 1

    def move_sections(self, selected):
        """Remove original section payloads and install their replacements.

        Identity replacements copy both bytes and relocations, then rebind
        every native section reference. There is one executable copy left.
        """
        remap = {}
        for old in sorted(selected):
            src = self.sections[old]
            remap[old] = len(self.sections)
            self.sections.append(Section(src.header.copy(), src.data, src.name))
            self.sections[old] = Section([0, 0, 0, 0, 0, 0, 0, 0, 1, 0],
                                         b'', '.aot.removed.' + str(old))
        for section in self.sections:
            h = section.header
            if h[1] in (4, 9):  # RELA / REL target section
                h[7] = remap.get(h[7], h[7])
            if h[2] & 0x80:  # SHF_LINK_ORDER
                h[6] = remap.get(h[6], h[6])
            if h[1] == 17:  # SHT_GROUP: flags followed by section indices
                words = list(struct.unpack('<' + 'I' * (len(section.data)//4), section.data))
                words[1:] = [remap.get(n, n) for n in words[1:]]
                section.data = struct.pack('<' + 'I' * len(words), *words)
        self.symbol_sections = [remap.get(n, n) if sym[3] < 0xff00 or sym[3] == XINDEX else n
                                for sym, n in zip(self.symbols, self.symbol_sections)]
        return remap

    def write(self, path):
        if self.header[1] != 1:
            raise ValueError('Only relocatable ELF objects can be written')
        # Encode section indices above SHN_LORESERVE through SHT_SYMTAB_SHNDX.
        extended = []
        for symbol, section in zip(self.symbols, self.symbol_sections):
            ordinary = symbol[3] == XINDEX or symbol[3] < 0xff00
            symbol[3] = XINDEX if ordinary and section >= 0xff00 else section
            extended.append(section if symbol[3] == XINDEX else 0)
        self.sections[self.symtab].data = b''.join(SYM.pack(*s) for s in self.symbols)
        if any(extended) and self.extended is None:
            self.extended = self.add_section('.symtab_shndx', b'', kind=18,
                                             link=self.symtab, align=4, entsize=4)
        if self.extended is not None:
            self.sections[self.extended].data = struct.pack('<' + 'I'*len(extended), *extended)
        # LLVM may share .strtab between symbol and section names. Retain its
        # existing offsets; rebuilding only section names corrupts symbols.
        names = bytearray(self.sections[self.shstr].data)
        for section in self.sections:
            section.header[0] = len(names)
            names.extend(section.name.encode('utf-8', errors='surrogateescape') + b'\0')
        self.sections[self.shstr].data = bytes(names)
        output = bytearray(EHDR.size)
        for section in self.sections[1:]:
            h = section.header
            output.extend(b'\0' * (-len(output) % max(h[8], 1)))
            h[4] = len(output)
            if h[1] != 8:
                h[5] = len(section.data)
                output.extend(section.data)
        output.extend(b'\0' * (-len(output) % 8))
        self.header[6] = len(output)
        count = len(self.sections)
        self.header[12] = 0 if count >= 0xff00 else count
        self.header[13] = XINDEX if self.shstr >= 0xff00 else self.shstr
        self.sections[0].header = [0, 0, 0, 0, 0, count if count >= 0xff00 else 0,
                                   self.shstr if self.shstr >= 0xff00 else 0, 0, 0, 0]
        output.extend(b''.join(SHDR.pack(*s.header) for s in self.sections))
        output[:EHDR.size] = EHDR.pack(*self.header)
        Path(path).write_bytes(output)
