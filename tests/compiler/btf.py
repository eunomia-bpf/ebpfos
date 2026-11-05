"""ELF/BTF inspection and storage extents used by compiler fixture assertions."""
from tools.aot.elf import btf_types as read_btf_types
from tools.aot.elf import sections as elf_sections
import struct


def storage_size(types, identity):
    item = types[identity]
    if item['kind'] in (8, 9, 10, 11, 18):
        return storage_size(types, item['target'])
    if item['kind'] == 3:
        element, _, count = struct.unpack('<III', item['payload'])
        return count * storage_size(types, element)
    if item['kind'] in (1, 4, 5, 6, 16, 19):
        return item['target']
    raise AssertionError('expected a sized BTF storage type: ' + repr(item))


FIXED = {0: 0, 1: 4, 2: 0, 3: 12, 4: 12, 5: 12, 6: 8, 7: 0,
         8: 0, 9: 0, 10: 0, 11: 0, 12: 0, 13: 8, 14: 4, 15: 12,
         16: 0, 17: 4, 18: 0, 19: 12}
VARIABLE = {4, 5, 6, 13, 15, 19}


def sections(data):
    assert data[:6] == b'\x7fELF\x02\x01'
    return elf_sections(data)


def _legacy_sections(data):
    assert data[:6] == b'\x7fELF\x02\x01'
    header = struct.unpack_from('<16sHHIQQQIHHHHHH', data)
    start, size, count, names_index = header[6], header[11], header[12], header[13]
    entries = [struct.unpack_from('<IIQQQQIIQQ', data, start + size*i)
               for i in range(count)]
    names_header = entries[names_index]
    names = data[names_header[4]:names_header[4] + names_header[5]]
    result = {}
    for entry in entries:
        name = names[entry[0]:names.index(0, entry[0])].decode()
        result[name] = (entry, data[entry[4]:entry[4] + entry[5]])
    return header, result


def btf_types(path):
    return read_btf_types(path)


def _legacy_btf_types(path):
    btf = sections(path.read_bytes())[1]['.BTF'][1]
    _, _, _, header, type_off, type_len, str_off, _ = struct.unpack_from('<HBBIIIII', btf)
    strings, result = btf[header + str_off:], {}
    offset, end, ident = header + type_off, header + type_off + type_len, 1
    while offset < end:
        spelling, info, target = struct.unpack_from('<III', btf, offset)
        kind, count = (info >> 24) & 31, info & 0xffff
        length = FIXED[kind] * (count if kind in VARIABLE else 1)
        result[ident] = dict(name=strings[spelling:strings.index(0, spelling)].decode(),
                             kind=kind, count=count, target=target,
                             payload=btf[offset + 12:offset + 12 + length])
        offset += 12 + length
        ident += 1
    return result
