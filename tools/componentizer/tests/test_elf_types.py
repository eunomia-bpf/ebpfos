"""Read-only ELF/BTF inspection for compiler regression tests.

No object is produced or rewritten here; product BTF access uses libbpf.
"""
import struct

FIXED = {0: 0, 1: 4, 2: 0, 3: 12, 4: 12, 5: 12, 6: 8, 7: 0,
         8: 0, 9: 0, 10: 0, 11: 0, 12: 0, 13: 8, 14: 4, 15: 12,
         16: 0, 17: 4, 18: 0, 19: 12}
VARIABLE = {4, 5, 6, 13, 15, 19}


def sections(data):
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
