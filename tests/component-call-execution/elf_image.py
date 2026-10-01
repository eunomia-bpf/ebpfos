"""Read BPF ELF sections and relocations needed for package image digests."""

import pathlib
import struct


def parse_elf(path):
    data = pathlib.Path(path).read_bytes()
    if len(data) < 64 or data[:6] != b"\x7fELF\x02\x01":
        raise ValueError("expected little-endian ELF64")
    header = struct.unpack_from("<16sHHIQQQIHHHHHH", data)
    if header[1:3] != (1, 247) or header[11] != 64:
        raise ValueError("expected relocatable BPF ELF")
    raw = [struct.unpack_from("<IIQQQQIIQQ", data, header[6] + i * 64)
           for i in range(header[12])]

    def string(table, offset):
        end = table.index(0, offset)
        return table[offset:end].decode()

    names = data[raw[header[13]][4]:][:raw[header[13]][5]]
    sections = []
    by_name = {}
    for i, row in enumerate(raw):
        section = {"index": i, "offset": row[4], "size": row[5],
                   "type": row[1], "link": row[6], "info": row[7],
                   "entry_size": row[9]}
        by_name[string(names, row[0])] = section
        sections.append(section)

    symbols = {}
    for section in sections:
        if section["type"] != 2:
            continue
        strings = sections[section["link"]]
        table = data[strings["offset"]:strings["offset"] + strings["size"]]
        symbols[section["index"]] = [
            string(table, struct.unpack_from("<I", data, section["offset"] + off)[0])
            for off in range(0, section["size"], 24)]

    relocations = []
    for section in sections:
        if section["type"] not in (4, 9):
            continue
        step = 24 if section["type"] == 4 else 16
        for off in range(0, section["size"], step):
            reloc_off, info = struct.unpack_from("<QQ", data, section["offset"] + off)
            relocations.append({"target_index": section["info"],
                                "offset": reloc_off,
                                "symbol": symbols[section["link"]][info >> 32]})
    return {"data": data, "section_by_name": by_name,
            "relocations": relocations}
