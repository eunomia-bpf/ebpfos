"""Names of BTF FUNC records in a raw .BTF section.

usage: python3 archive/experiments/private-copies/btf_funcs.py BTF [NAME...]
Prints the FUNC count, then for each NAME whether a FUNC record has it.
"""
import struct
import sys

KIND_TRAILER = {1: lambda vlen: 4, 2: lambda vlen: 0, 3: lambda vlen: 12, 4: lambda vlen: 12*vlen,
                5: lambda vlen: 12*vlen, 6: lambda vlen: 8*vlen, 7: lambda vlen: 0, 8: lambda vlen: 0,
                9: lambda vlen: 0, 10: lambda vlen: 0, 11: lambda vlen: 0, 12: lambda vlen: 0,
                13: lambda vlen: 8*vlen, 14: lambda vlen: 4, 15: lambda vlen: 12*vlen, 16: lambda vlen: 0,
                17: lambda vlen: 4, 18: lambda vlen: 0, 19: lambda vlen: 12*vlen}


def funcs(path):
    data = open(path, 'rb').read()
    magic, version, flags, header = struct.unpack_from('<HBBI', data, 0)
    type_off, type_len, str_off, str_len = struct.unpack_from('<IIII', data, 8)
    types = data[header+type_off:header+type_off+type_len]
    strings = data[header+str_off:header+str_off+str_len]
    names, position = set(), 0
    while position < len(types):
        name_off, info, _ = struct.unpack_from('<III', types, position)
        kind, vlen = (info >> 24) & 0x1f, info & 0xffff
        position += 12 + KIND_TRAILER[kind](vlen)
        if kind == 12:
            names.add(strings[name_off:strings.index(b'\0', name_off)].decode())
    return names


if __name__ == '__main__':
    names = funcs(sys.argv[1])
    print('funcs', len(names))
    for name in sys.argv[2:]:
        print(name, name in names)
