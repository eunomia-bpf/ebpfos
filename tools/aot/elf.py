"""Shared ELF/BTF reads and the AOT ELF64 relocatable editor.

Section indices and relocation symbol indices are retained. This matters for
kernel patch tables, debug information, objtool records and local symbols.
No instruction decoding or code generation happens here.
"""
from contextlib import ExitStack
from dataclasses import dataclass
from pathlib import Path
import gzip
import io
import json
import struct
import shutil
import subprocess
import tempfile

from elftools.common.exceptions import ELFError

EHDR = struct.Struct('<16sHHIQQQIHHHHHH')
SHDR = struct.Struct('<IIQQQQIIQQ')
SYM = struct.Struct('<IBBHQQ')
RELA = struct.Struct('<QQq')
REL = struct.Struct('<QQ')
WORD = struct.Struct('<I')
XINDEX = 0xffff


def ordinary_index(index):
    return index < 0xff00 or index == XINDEX


@dataclass
class Section:
    header: list
    data: bytes
    name: str = ''


class ELF:
    def __init__(self, path, *, relocatable=True, machine=62, load_symbols=True, load_data=True):
        with ExitStack() as sources:
            stream = io.BytesIO(path) if isinstance(path, bytes) else sources.enter_context(Path(path).open('rb'))
            magic = stream.read(2)
            stream.seek(0)
            if magic == bytes([31,139]):
                stream = sources.enter_context(gzip.GzipFile(fileobj=stream))
                if load_data:
                    stream = io.BytesIO(stream.read())
            # The ELF64 header and section table are read with struct, as
            # write() encodes them (audit 2026-11-07 F32: a general parser
            # took 758 of 866 seconds of one AOT link).
            ident = stream.read(EHDR.size)
            if len(ident) < EHDR.size or ident[:6] != b'\x7fELF\x02\x01':
                raise ValueError('AOT linking needs little-endian x86-64 ET_REL')
            self.header = list(EHDR.unpack(ident))
            if ((machine is not None and self.header[2] != machine) or
                    (relocatable and (self.header[1] != 1 or self.header[5])) or
                    self.header[11] != SHDR.size):
                raise ValueError('AOT linking needs little-endian x86-64 ET_REL')
            table, first = b'', [0]*10
            if self.header[6]:
                stream.seek(self.header[6])
                first = SHDR.unpack(stream.read(SHDR.size))
                stream.seek(self.header[6])
                table = stream.read((self.header[12] or first[5])*SHDR.size)
            # SHN_XINDEX: the index is in the first section header's link.
            self.shstr = first[6] if self.header[13] == XINDEX else self.header[13]
            self.sections = []
            for header in SHDR.iter_unpack(table):
                header = list(header)
                payload = b''
                if header[1] not in (0, 8) and (load_data or header[1] in (2, 3, 18)):
                    stream.seek(header[4])
                    payload = stream.read(header[5])
                self.sections.append(Section(header, payload))
            names = self.sections[self.shstr].data
            for section in self.sections:
                section.name = self.string(names, section.header[0])
            if not load_symbols:
                return
            self.symtab = next(i for i, s in enumerate(self.sections) if s.header[1] == 2)
            self.symbols = list(self.symbol_entries(self.symtab))
            self.extended = next((i for i, s in enumerate(self.sections)
                                  if s.header[1] == 18 and s.header[6] == self.symtab), None)
            extended = self.sections[self.extended].data if self.extended is not None else b''
            self.symbol_sections = [WORD.unpack_from(extended, 4*i)[0] if sym[3] == XINDEX else sym[3]
                                    for i, sym in enumerate(self.symbols)]

    def symbol_entries(self, index):
        """Decode the ELF64 symbol wire fields without constructing parser objects."""
        table = self.sections[index]
        if table.header[9] == SYM.size:
            yield from map(list, SYM.iter_unpack(table.data))
            return
        for offset in range(0, len(table.data), table.header[9]):
            yield list(SYM.unpack_from(table.data, offset))

    def relocation_entries(self, index):
        """Decode ELF64 Rela (r_offset, r_info, r_addend) or Rel (r_offset, r_info) entries."""
        section = self.sections[index]
        wire = RELA if section.header[1] == 4 else REL
        for offset in range(0, len(section.data), section.header[9]):
            yield wire.unpack_from(section.data, offset)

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
            ordinary = ordinary_index(sym[3])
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
        self.symbol_sections = [remap.get(n, n) if ordinary_index(sym[3]) else n
                                for sym, n in zip(self.symbols, self.symbol_sections)]
        return remap

    def write(self, path):
        if self.header[1] != 1:
            raise ValueError('Only relocatable ELF objects can be written')
        # Encode section indices above SHN_LORESERVE through SHT_SYMTAB_SHNDX.
        extended = []
        for symbol, section in zip(self.symbols, self.symbol_sections):
            ordinary = ordinary_index(symbol[3])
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
        # A BPF loader derives one map per .rodata/.data/.bss name, so two
        # sections of the same name in one object are rejected outright
        # (-EINVAL on object_0.rodata). A module compiled beside the reporter
        # carries both its own constants and image tables, each under
        # `.rodata`. The first keeps the name the loader knows; the rest are
        # told apart by index, which nothing reads.
        for index, name in repeated_section_names([s.name for s in self.sections]):
            self.sections[index].name = name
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



def object_input(path, loaded):
    """Read an immutable JIT input once for this link's BTF/import/replace phases."""
    name = str(path)
    if name not in loaded:
        loaded[name] = ELF(path)
    return loaded[name]


def sections(data):
    """Read raw section extents, including the editor's numeric headers."""
    image = ELF(bytes(data), relocatable=False, machine=None, load_symbols=False)
    return tuple(image.header), {s.name: (tuple(s.header), data[s.header[4]:s.header[4]+s.header[5]])
                                 for s in image.sections}


def repeated_section_names(names):
    """Indices and new names for repeated .rodata/.data/.bss names.

    A BPF loader derives one map per section of these names and rejects an
    object in which a name repeats, so the first keeps its name and the rest
    are told apart by index. Nothing but the loader reads these names.
    """
    seen, renamed = {}, []
    for index, name in enumerate(names):
        if not name.startswith(('.rodata', '.data', '.bss')):
            continue
        count = seen.get(name, 0)
        seen[name] = count + 1
        if count:
            renamed.append((index, name + '.' + str(count)))
    return renamed


def rename_repeated_sections(path):
    """Rewrite one object so no .rodata/.data/.bss name repeats.

    llvm-objcopy's --rename-section renames every section of that name, so
    two duplicates collapse into one name again; this walks the object and
    renames by index.
    """
    image = ELF(path, machine=None)
    renamed = repeated_section_names([s.name for s in image.sections])
    if not renamed:
        return 0
    for index, name in renamed:
        image.sections[index].name = name
    image.write(path)
    return len(renamed)


BTF_HEADER = struct.Struct('<HBBIIIII')


def btf_records(data):
    """Use bpftool/libbpf to delimit types; retain their original wire fields.

    Raw payloads and string offsets are part of the existing fixture/report
    interface. bpftool's JSON identifies record extents without reimplementing
    BTF type parsing in Python.
    """
    header = BTF_HEADER.unpack_from(data)
    strings = data[header[3]+header[6]:]
    with tempfile.NamedTemporaryFile() as stream:
        stream.write(data)
        stream.flush()
        metadata = btf_dump(stream.name)
    position = header[3]+header[4]
    rows = []
    for item in metadata:
        size = {'INT': 4, 'ARRAY': 12, 'VAR': 4, 'DECL_TAG': 4}.get(item['kind'], 0)
        for field, stride in [('members', 12), ('values', 12 if item['kind'] == 'ENUM64' else 8),
                              ('params', 8), ('vars', 12)]:
            if field in item:
                size = stride*len(item[field])
        spelling, info, target = struct.unpack_from('<III', data, position)
        rows.append((spelling, info, target, data[position+12:position+12+size]))
        position += 12+size
    return strings, rows, position


def btf_types(path):
    """Keep the compiler fixtures' exact raw-payload type interface."""
    data = sections(Path(path).read_bytes())[1]['.BTF'][1]
    strings, records, _ = btf_records(data)
    return {i: dict(name=strings[name:strings.index(0, name)].decode(),
                    kind=(info >> 24) & 31, count=info & 0xffff,
                    target=target, payload=payload)
            for i, (name, info, target, payload) in enumerate(records, 1)}


def btf_extensions(data, btf, mapping=None):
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


def btf_dump(path, base=None, *, search_path=None):
    """Read ordinary or split BTF with the repository's bpftool/libbpf."""
    tool = (shutil.which('bpftool') if search_path is None else
            shutil.which('bpftool', path=search_path))
    tool = tool or Path(__file__).resolve().parents[2]/'kernel/tools/bpf/bpftool/bpftool'
    command = [str(tool), '-j']
    if base is not None:
        command += ['-B', str(base)]
    return json.loads(subprocess.check_output(
        [*command, 'btf', 'dump', 'file', str(path), 'format', 'raw']))['types']
