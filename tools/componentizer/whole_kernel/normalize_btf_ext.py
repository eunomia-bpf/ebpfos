#!/usr/bin/env python3
"""Remove duplicate BTF line records at one instruction, preserving the first.

LLVM 18 can emit two source locations for the same BPF instruction. The stock
verifier requires strictly increasing line offsets after libbpf joins a call
closure. This changes only .BTF.ext; executable sections and BTF types stay
byte-for-byte identical.
"""

import argparse
from pathlib import Path
import struct
import subprocess
import tempfile


def sections(data):
    if data[:6] != b"\x7fELF\x02\x01":
        raise ValueError("expected little-endian ELF64")
    offset, size, count, names_index = struct.unpack_from("<Q10xHHH", data, 40)
    headers = [struct.unpack_from("<IIQQQQIIQQ", data, offset + i * size)
               for i in range(count)]
    names = data[headers[names_index][4]:][:headers[names_index][5]]
    result = {}
    for header in headers:
        start = header[0]
        name = names[start:names.index(0, start)].decode()
        result[name] = (header, data[header[4]:header[4] + header[5]])
    return headers, result


def records(ext, start, length, record_size):
    end = start + length
    if end > len(ext) or length < 4:
        raise ValueError("invalid BTF.ext region")
    size = struct.unpack_from("<I", ext, start)[0]
    if size != record_size:
        raise ValueError(f"unsupported BTF.ext record size {size}")
    position = start + 4
    groups = []
    while position < end:
        name, count = struct.unpack_from("<II", ext, position)
        position += 8
        entries = []
        for _ in range(count):
            entries.append((position, ext[position:position + size]))
            position += size
        groups.append((name, entries))
    if position != end:
        raise ValueError("misaligned BTF.ext records")
    return groups


def normalize(source, output):
    data = source.read_bytes()
    headers, parsed = sections(data)
    ext = parsed[".BTF.ext"][1]
    magic, version, flags, header_len, func_off, func_len, line_off, line_len, core_off, core_len = \
        struct.unpack_from("<HBB7I", ext)
    if (magic, version, flags, header_len) != (0xeb9f, 1, 0, 32) or core_len:
        raise ValueError("unsupported BTF.ext header or CO-RE records")
    func = records(ext, header_len + func_off, func_len, 8)
    line = records(ext, header_len + line_off, line_len, 16)
    fields = {position for _, group in func + line for position, _ in group}
    relocation = parsed.get(".rel.BTF.ext")
    if relocation:
        rel_header, rel_data = relocation
        symbols = headers[rel_header[6]]
        sym_data = data[symbols[4]:symbols[4] + symbols[5]]
        for position in range(0, len(rel_data), 16):
            target, info = struct.unpack_from("<QQ", rel_data, position)
            symbol = info >> 32
            sym = struct.unpack_from("<IBBHQQ", sym_data, symbol * 24)
            if (target not in fields or (info & 0xffffffff) != 4 or
                    (sym[1] & 15) != 3 or sym[4]):
                raise ValueError("BTF.ext has a relocation requiring resolution")
    line_region = bytearray(struct.pack("<I", 16))
    removed = 0
    for name, group in line:
        kept = []
        previous = -1
        for _, entry in group:
            insn = struct.unpack_from("<I", entry)[0]
            if insn < previous:
                raise ValueError("BTF line records are out of order")
            if insn == previous:
                removed += 1
                continue
            kept.append(entry)
            previous = insn
        line_region += struct.pack("<II", name, len(kept)) + b"".join(kept)
    if not removed:
        if source != output:
            output.write_bytes(data)
        return 0
    header = struct.pack("<HBB7I", magic, version, flags, header_len,
                         func_off, func_len, line_off, len(line_region),
                         line_off + len(line_region), core_len)
    revised = header + ext[header_len:header_len + line_off] + line_region
    with tempfile.TemporaryDirectory() as folder:
        updated = Path(folder) / "btf.ext"
        updated.write_bytes(revised)
        subprocess.run(["llvm-objcopy", "--remove-section=.rel.BTF.ext",
                        "--update-section=.BTF.ext=" + str(updated),
                        str(source), str(output)], check=True)
    _, new_sections = sections(output.read_bytes())
    for name, (section, contents) in parsed.items():
        if section[2] & 4 and new_sections[name][1] != contents:
            raise ValueError(f"executable section changed: {name}")
    if new_sections[".BTF"][1] != parsed[".BTF"][1]:
        raise ValueError("BTF types changed")
    return removed


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    print(f"duplicate_line_records_removed={normalize(args.source, args.output)}")
