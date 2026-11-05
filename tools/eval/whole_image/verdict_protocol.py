"""Scope offline verdict receipts to authority rows named by the loaded ELF."""
from tools.aot.elf import ELF, EHDR, BTF_HEADER, ELFError
import gzip
import struct

from cache import content


def btf_strings(obj):
    """A conservative superset of loaded function names; unknown ELF falls back."""
    try:
        if obj[:6] != b'\x7fELF\x02\x01':
            return None
        header = EHDR.unpack_from(obj)
        size, count, names = header[11:14]
        if size != 64 or not count or names >= count:
            return None
        image = ELF(obj, relocatable=False, machine=None, load_symbols=False)
        sections = [section.header for section in image.sections]
        table = sections[names]
        strings = obj[table[4]:table[4]+table[5]]
        for section in sections:
            if strings[section[0]:].split(b'\0', 1)[0] != b'.BTF':
                continue
            data = obj[section[4]:section[4]+section[5]]
            magic, version, flags, header, _, _, start, length = BTF_HEADER.unpack_from(data)
            if magic != 0xeb9f or version != 1 or flags or header < 24:
                return None
            begin = header+start
            if begin+length > len(data):
                return None
            return set(data[begin:begin+length].split(b'\0'))
    except (struct.error, IndexError, ValueError, ELFError):
        pass
    return None


def _legacy_btf_strings(obj):
    """A conservative superset of loaded function names; unknown ELF falls back."""
    try:
        if obj[:6] != b'\x7fELF\x02\x01':
            return None
        offset = struct.unpack_from('<Q', obj, 40)[0]
        size, count, names = struct.unpack_from('<HHH', obj, 58)
        if size != 64 or not count or names >= count:
            return None
        sections = [struct.unpack_from('<IIQQQQIIQQ', obj, offset+i*size)
                    for i in range(count)]
        table = sections[names]
        strings = obj[table[4]:table[4]+table[5]]
        for section in sections:
            if strings[section[0]:].split(b'\0', 1)[0] != b'.BTF':
                continue
            data = obj[section[4]:section[4]+section[5]]
            magic, version, flags, header, _, _, start, length = struct.unpack_from('<HBBIIIII', data)
            if magic != 0xeb9f or version != 1 or flags or header < 24:
                return None
            begin = header+start
            if begin+length > len(data):
                return None
            return set(data[begin:begin+length].split(b'\0'))
    except (struct.error, IndexError):
        pass
    return None


class VerdictProtocols:
    def __init__(self, run, protocol):
        self.run = run
        self.full = dict(protocol)
        self.rows = None
        path = run/'field-authority.tsv.gz'
        if not path.is_file():
            self.full.pop('field_authority_sha256', None)
            return
        data = gzip.decompress(path.read_bytes())
        self.full['field_authority_sha256'] = content(data)
        if b'\0' in data:
            return
        rows = []
        for line in data.splitlines(keepends=True):
            if line == b'function\tbtf_id\toffset\tsize\n' and not rows:
                continue
            if not line.strip():
                continue
            fields = line.split()
            try:
                if len(fields) != 4 or not all(value.isdigit() for value in fields[1:]):
                    return
                identifier, offset, size = map(int, fields[1:])
                if not (0 < identifier <= 0xffffffff and 0 < size <= 8
                        and 0 <= offset <= 0xffffffff-size):
                    return
            except ValueError:
                return
            name = fields[0]
            rows.append((name, b'__wk_btf_'+name.hex().encode(), line))
        self.rows = {}
        for index, (name, encoded, line) in enumerate(rows):
            for spelling in (name, encoded):
                self.rows.setdefault(spelling, []).append((index, line))

    def for_object(self, obj, index=None):
        if index is not None:
            local = self.run/'link'/str(index)/'field-authority.tsv.gz'
            if local.is_file():
                # This exact sidecar also goes to the guest. Do not migrate a
                # verdict measured with only the older prepared-source table.
                return dict(self.for_object(obj),
                    linked_field_authority_sha256=content(gzip.decompress(local.read_bytes())))
        if self.rows is None:
            return self.full
        names = btf_strings(obj)
        if names is None:
            return self.full
        # The loader binds exact source names or their injective BTF encoding.
        # Including all BTF names can retain extra rows, never omit a binding.
        matched = {index: line for name in names
                   for index, line in self.rows.get(name, ())}
        selected = b''.join(matched[index] for index in sorted(matched))
        return dict(self.full, field_authority_sha256=content(selected),
                    field_authority_scope='object BTF names')
