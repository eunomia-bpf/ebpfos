#!/usr/bin/env python3
"""Build and inspect canonical eBPF component ELF objects using stdlib parsing."""

from __future__ import annotations

import collections
import hashlib
import os
import pathlib
import re
import shlex
import shutil
import struct
import subprocess
from typing import Any, Mapping, Sequence


EM_BPF = 247
ET_REL = 1
SHT_SYMTAB = 2
SHT_RELA = 4
SHT_NOBITS = 8
SHT_REL = 9
SHF_ALLOC = 0x2
SHF_EXECINSTR = 0x4
STB_GLOBAL = 1
STT_OBJECT = 1
STT_FUNC = 2
BPF_CALL = 0x85
BPF_PSEUDO_MAP_FD = 1
BPF_PSEUDO_CALL = 1
BPF_PSEUDO_KFUNC_CALL = 2


class ElfAuditError(ValueError):
    pass


def _fail(message: str) -> None:
    raise ElfAuditError(message)


def sha256_file(path: os.PathLike[str] | str) -> str:
    digest = hashlib.sha256()
    with pathlib.Path(path).open("rb") as source:
        for chunk in iter(lambda: source.read(1024 * 1024), b""):
            digest.update(chunk)
    return "sha256:" + digest.hexdigest()


def controlled_environment() -> dict[str, str]:
    """Return the fixed environment used by every admission subprocess."""
    return {
        "LANG": "C",
        "LC_ALL": "C",
        "PATH": "/usr/bin:/bin",
        "SOURCE_DATE_EPOCH": "0",
        "TZ": "UTC",
    }


def resolve_pinned_tool(
    configured: str, expected_hash: str, override: str | None = None
) -> pathlib.Path:
    selected = override or configured
    candidate = pathlib.Path(selected)
    if not candidate.is_absolute():
        found = shutil.which(selected)
        if found is None:
            _fail(f"required tool is unavailable: {selected}")
        candidate = pathlib.Path(found)
    candidate = candidate.resolve()
    if not candidate.is_file() or not os.access(candidate, os.X_OK):
        _fail(f"required tool is not executable: {candidate}")
    actual_hash = sha256_file(candidate)
    if actual_hash != expected_hash:
        _fail(
            f"tool digest mismatch for {candidate}: expected {expected_hash}, got {actual_hash}"
        )
    return candidate


def _run(command: Sequence[str], cwd: pathlib.Path, description: str) -> str:
    try:
        result = subprocess.run(
            list(command),
            cwd=cwd,
            env=controlled_environment(),
            check=True,
            text=True,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
        )
    except (OSError, subprocess.CalledProcessError) as exc:
        if isinstance(exc, subprocess.CalledProcessError):
            detail = (exc.stderr or exc.stdout or "command failed").strip()
        else:
            detail = str(exc)
        _fail(f"{description} failed: {detail}")
    return result.stdout


def dependency_paths(depfile: pathlib.Path, cwd: pathlib.Path) -> list[pathlib.Path]:
    text = depfile.read_text(encoding="utf-8").replace("\\\n", " ")
    if ":" not in text:
        _fail(f"malformed compiler dependency file: {depfile}")
    try:
        dependencies = shlex.split(text.split(":", 1)[1], posix=True)
    except ValueError as exc:
        raise ElfAuditError(f"malformed compiler dependency file: {depfile}") from exc
    result: list[pathlib.Path] = []
    for item in dependencies:
        path = pathlib.Path(item)
        if not path.is_absolute():
            path = cwd / path
        result.append(path.resolve())
    return sorted(set(result), key=lambda path: os.fsencode(path))


def _repository_dependency_paths(
    depfile: pathlib.Path, root: pathlib.Path
) -> list[str]:
    result: list[str] = []
    for path in dependency_paths(depfile, root):
        try:
            relative = path.relative_to(root).as_posix()
        except ValueError:
            _fail(f"compiler dependency escapes source root: {path}")
        result.append(relative)
    return sorted(set(result))


def build_bpf_object(
    provider: Mapping[str, Any],
    toolchain: Mapping[str, Any],
    source_root: pathlib.Path,
    work_dir: pathlib.Path,
    clang: pathlib.Path,
) -> pathlib.Path:
    source = provider["source"]
    object_path = work_dir / f"{provider['name']}.bpf.o"
    ir_path = work_dir / f"{provider['name']}.ll"
    dep_path = work_dir / f"{provider['name']}.d"
    common = [str(clang), *toolchain["cflags"]]
    for include_dir in toolchain["include_dirs"]:
        common.extend(["-I", include_dir])
    _run(
        [
            *common,
            "-S",
            "-emit-llvm",
            "-MMD",
            "-MF",
            str(dep_path),
            source,
            "-o",
            str(ir_path),
        ],
        source_root,
        f"LLVM IR build for {provider['name']}",
    )
    llvm_ir = ir_path.read_text(encoding="utf-8")
    if re.search(r"(?m)(?:^|\s)(?:module\s+)?asm(?:\s|\()", llvm_ir):
        _fail(
            f"{provider['name']}: LLVM IR contains inline/module assembly; "
            "only policy-proved leaves are admissible"
        )
    # Compile the exact textual LLVM module inspected above. Re-reading the C
    # source here would leave a check/build race and make assembly rejection
    # advisory instead of part of the admitted artifact path.
    _run(
        [
            str(clang),
            *toolchain["ir_cflags"],
            "-c",
            str(ir_path),
            "-o",
            str(object_path),
        ],
        source_root,
        f"BPF ELF build for {provider['name']}",
    )
    actual_dependencies = _repository_dependency_paths(dep_path, source_root)
    expected_dependencies = sorted(provider["dependencies"])
    if actual_dependencies != expected_dependencies:
        _fail(
            f"{provider['name']}: compiler dependency closure mismatch: "
            f"expected {expected_dependencies}, got {actual_dependencies}"
        )
    return object_path


def _c_string(table: bytes, offset: int, context: str) -> str:
    if offset < 0 or offset >= len(table):
        _fail(f"invalid string offset for {context}")
    end = table.find(b"\0", offset)
    if end < 0:
        _fail(f"unterminated string for {context}")
    try:
        return table[offset:end].decode("utf-8")
    except UnicodeDecodeError as exc:
        raise ElfAuditError(f"non-UTF-8 ELF string for {context}") from exc


def _slice(data: bytes, offset: int, size: int, context: str) -> bytes:
    if offset < 0 or size < 0 or offset > len(data) or size > len(data) - offset:
        _fail(f"out-of-range ELF data for {context}")
    return data[offset : offset + size]


def normalized_load_image(
    parsed: Mapping[str, Any], program: Mapping[str, Any], relocation_offset: int
) -> bytes:
    """Return the exact pre-resolution instruction image hashed by Linux.

    The audited ELF contains a canonical ``ldimm64 r1, 0`` plus one
    R_BPF_64_64 map relocation.  BPF_PROG_LOAD instead presents that pair as
    ``src_reg=BPF_PSEUDO_MAP_FD`` with a userspace fd in the first immediate.
    Linux's stable program identity preserves the pseudo source-register and
    clears both fd-bearing immediates before hashing.  Keep this transform in
    the ELF auditor so the digest is derived from the same section and sole
    relocation that passed admission.
    """
    if relocation_offset % 8 or relocation_offset + 16 > program["size"]:
        _fail("map relocation is not on a complete BPF ldimm64")
    image = bytearray(
        _slice(
            parsed["data"],
            program["offset"],
            program["size"],
            "program load image",
        )
    )
    code, registers, branch_offset, immediate = struct.unpack_from(
        "<BBhi", image, relocation_offset
    )
    second = struct.unpack_from("<BBhi", image, relocation_offset + 8)
    if (code, registers, branch_offset, immediate) != (0x18, 0x01, 0, 0):
        _fail("map relocation does not target canonical BPF ldimm64")
    if second != (0, 0, 0, 0):
        _fail("map relocation continuation is not canonical")
    image[relocation_offset + 1] = (BPF_PSEUDO_MAP_FD << 4) | 1
    struct.pack_into("<i", image, relocation_offset + 4, 0)
    struct.pack_into("<i", image, relocation_offset + 12, 0)
    return bytes(image)


def load_image_sha256(
    parsed: Mapping[str, Any], program: Mapping[str, Any], relocation_offset: int
) -> str:
    return "sha256:" + hashlib.sha256(
        normalized_load_image(parsed, program, relocation_offset)
    ).hexdigest()


def parse_elf(
    path: os.PathLike[str] | str, *, allow_duplicate_section_names: bool = False
) -> dict[str, Any]:
    data = pathlib.Path(path).read_bytes()
    if len(data) < 64 or data[:4] != b"\x7fELF" or data[4] != 2 or data[5] != 1:
        _fail("object must be a little-endian ELF64 file")
    header = struct.unpack_from("<16sHHIQQQIHHHHHH", data, 0)
    e_type, e_machine = header[1], header[2]
    section_offset, section_entry_size = header[6], header[11]
    section_count, shstr_index = header[12], header[13]
    if e_type != ET_REL or e_machine != EM_BPF:
        _fail(f"object is not relocatable EM_BPF (type={e_type}, machine={e_machine})")
    if section_entry_size != 64 or not section_count or shstr_index >= section_count:
        _fail("invalid ELF section table")
    raw_sections: list[tuple[int, ...]] = []
    for index in range(section_count):
        offset = section_offset + index * section_entry_size
        _slice(data, offset, 64, f"section header {index}")
        raw_sections.append(struct.unpack_from("<IIQQQQIIQQ", data, offset))
    shstr = raw_sections[shstr_index]
    names = _slice(data, shstr[4], shstr[5], "section-name table")
    sections: list[dict[str, Any]] = []
    section_by_name: dict[str, dict[str, Any]] = {}
    for index, raw in enumerate(raw_sections):
        name = _c_string(names, raw[0], f"section {index}")
        section = {
            "index": index,
            "name": name,
            "type": raw[1],
            "flags": raw[2],
            "offset": raw[4],
            "size": raw[5],
            "link": raw[6],
            "info": raw[7],
            "align": raw[8],
            "entry_size": raw[9],
        }
        if section["type"] != SHT_NOBITS:
            _slice(data, section["offset"], section["size"],
                   f"section {name!r}")
        if name and name in section_by_name and not allow_duplicate_section_names:
            _fail(f"duplicate ELF section name: {name}")
        if name and name not in section_by_name:
            section_by_name[name] = section
        sections.append(section)

    symbols: list[dict[str, Any]] = []
    symbols_by_table: dict[int, list[dict[str, Any]]] = {}
    for section in sections:
        if section["type"] != SHT_SYMTAB:
            continue
        if section["entry_size"] != 24 or section["link"] >= len(sections):
            _fail("invalid ELF symbol table")
        string_section = sections[section["link"]]
        strings = _slice(data, string_section["offset"], string_section["size"], "symbol strings")
        table_symbols: list[dict[str, Any]] = []
        for offset in range(0, section["size"], 24):
            raw = struct.unpack_from("<IBBHQQ", data, section["offset"] + offset)
            symbol = {
                "index": len(table_symbols),
                "symbol_table_index": section["index"],
                "name": _c_string(strings, raw[0], "symbol"),
                "bind": raw[1] >> 4,
                "type": raw[1] & 0xF,
                "section_index": raw[3],
                "value": raw[4],
                "size": raw[5],
            }
            table_symbols.append(symbol)
            symbols.append(symbol)
        symbols_by_table[section["index"]] = table_symbols

    relocations: list[dict[str, Any]] = []
    for section in sections:
        if section["type"] not in {SHT_REL, SHT_RELA}:
            continue
        if section["link"] not in symbols_by_table or section["info"] >= len(sections):
            _fail(f"invalid relocation section {section['name']}")
        entry_size = 16 if section["type"] == SHT_REL else 24
        if section["entry_size"] != entry_size or section["size"] % entry_size:
            _fail(f"invalid relocation entry size in {section['name']}")
        symbol_table = symbols_by_table[section["link"]]
        for offset in range(0, section["size"], entry_size):
            r_offset, r_info = struct.unpack_from("<QQ", data, section["offset"] + offset)
            symbol_index = r_info >> 32
            if symbol_index >= len(symbol_table):
                _fail(f"invalid relocation symbol in {section['name']}")
            symbol = symbol_table[symbol_index]
            addend = (struct.unpack_from(
                "<q", data, section["offset"] + offset + 16)[0]
                if section["type"] == SHT_RELA else 0)
            relocations.append(
                {
                    "target_index": section["info"],
                    "target": sections[section["info"]]["name"],
                    "offset": r_offset,
                    "type": r_info & 0xFFFFFFFF,
                    "addend": addend,
                    "addend_kind": (
                        "explicit" if section["type"] == SHT_RELA
                        else "implicit"),
                    "symbol_table_index": section["link"],
                    "symbol_index": symbol_index,
                    "symbol": symbol["name"],
                    "symbol_bind": symbol["bind"],
                    "symbol_type": symbol["type"],
                    "symbol_section_index": symbol["section_index"],
                    "symbol_value": symbol["value"],
                    "symbol_size": symbol["size"],
                }
            )
    return {
        "data": data,
        "sections": sections,
        "section_by_name": section_by_name,
        "symbols": symbols,
        "relocations": relocations,
    }


BTF_HEADER_RE = re.compile(r"^\[(\d+)\]\s+(\w+)\s+'([^']*)'(.*)$")
BTF_ATTR_RE = re.compile(r"([A-Za-z_]+)=([^\s,]+)")
BTF_MEMBER_RE = re.compile(r"^\s*'([^']*)'\s+type_id=(\d+)\s+bits_offset=(\d+)")
BTF_PARAM_RE = re.compile(r"^\s*'([^']*)'\s+type_id=(\d+)\s*$")
BTF_DATASEC_RE = re.compile(r"^\s*type_id=(\d+)\s+offset=(\d+)\s+size=(\d+)")


def parse_btf_raw(text: str) -> dict[int, dict[str, Any]]:
    types: dict[int, dict[str, Any]] = {}
    current: dict[str, Any] | None = None
    for line in text.splitlines():
        header = BTF_HEADER_RE.match(line)
        if header:
            type_id = int(header.group(1))
            attrs = {key: value.strip("'") for key, value in BTF_ATTR_RE.findall(header.group(4))}
            current = {
                "id": type_id,
                "kind": header.group(2),
                "name": header.group(3),
                "attrs": attrs,
                "members": [],
                "entries": [],
            }
            if type_id in types:
                _fail(f"duplicate BTF type id {type_id}")
            types[type_id] = current
            continue
        if current is None:
            continue
        member = BTF_MEMBER_RE.match(line)
        if member:
            current["members"].append(
                {
                    "name": member.group(1),
                    "type_id": int(member.group(2)),
                    "bits_offset": int(member.group(3)),
                }
            )
            continue
        parameter = BTF_PARAM_RE.match(line)
        if parameter and current["kind"] == "FUNC_PROTO":
            current["members"].append(
                {
                    "name": parameter.group(1),
                    "type_id": int(parameter.group(2)),
                    "bits_offset": 0,
                }
            )
            continue
        entry = BTF_DATASEC_RE.match(line)
        if entry:
            current["entries"].append(int(entry.group(1)))
    if not types:
        _fail("BTF dump is empty")
    return types


def _btf_type(types: Mapping[int, Mapping[str, Any]], type_id: int) -> Mapping[str, Any]:
    if type_id not in types:
        _fail(f"BTF references unknown type id {type_id}")
    return types[type_id]


def _btf_resolve(types: Mapping[int, Mapping[str, Any]], type_id: int) -> Mapping[str, Any]:
    seen: set[int] = set()
    while True:
        if type_id in seen:
            _fail("cyclic BTF alias")
        seen.add(type_id)
        item = _btf_type(types, type_id)
        if item["kind"] not in {"TYPEDEF", "CONST", "VOLATILE", "RESTRICT", "TYPE_TAG"}:
            return item
        type_id = int(item["attrs"]["type_id"])


def _btf_pointee(types: Mapping[int, Mapping[str, Any]], type_id: int) -> Mapping[str, Any]:
    pointer = _btf_resolve(types, type_id)
    if pointer["kind"] != "PTR":
        _fail("BTF map declaration member is not a pointer")
    return _btf_resolve(types, int(pointer["attrs"]["type_id"]))


def _btf_size(types: Mapping[int, Mapping[str, Any]], type_id: int) -> int:
    item = _btf_resolve(types, type_id)
    if item["kind"] in {"INT", "STRUCT", "UNION", "ENUM", "ENUM64"}:
        return int(item["attrs"]["size"])
    if item["kind"] == "ARRAY":
        return int(item["attrs"]["nr_elems"]) * _btf_size(types, int(item["attrs"]["type_id"]))
    _fail(f"cannot determine BTF size for {item['kind']}")


def _btf_map_tuple(
    types: Mapping[int, Mapping[str, Any]], symbol: str
) -> dict[str, int]:
    variables = [item for item in types.values() if item["kind"] == "VAR" and item["name"] == symbol]
    if len(variables) != 1:
        _fail(f"BTF must contain exactly one map VAR {symbol!r}")
    declaration = _btf_resolve(types, int(variables[0]["attrs"]["type_id"]))
    if declaration["kind"] != "STRUCT":
        _fail(f"BTF map {symbol!r} does not use a struct declaration")
    members = {member["name"]: member for member in declaration["members"]}
    if set(members) != {"type", "max_entries", "key", "value"}:
        _fail(f"BTF map {symbol!r} has unsupported declaration members")
    type_array = _btf_pointee(types, members["type"]["type_id"])
    entries_array = _btf_pointee(types, members["max_entries"]["type_id"])
    if type_array["kind"] != "ARRAY" or entries_array["kind"] != "ARRAY":
        _fail(f"BTF map {symbol!r} type/max_entries are not constants")
    key = _btf_pointee(types, members["key"]["type_id"])
    value = _btf_pointee(types, members["value"]["type_id"])
    return {
        "type_id": int(type_array["attrs"]["nr_elems"]),
        "max_entries": int(entries_array["attrs"]["nr_elems"]),
        "key_size": _btf_size(types, key["id"]),
        "value_size": _btf_size(types, value["id"]),
    }


def _btf_context(
    types: Mapping[int, Mapping[str, Any]], symbol: str
) -> dict[str, Any]:
    functions = [item for item in types.values() if item["kind"] == "FUNC" and item["name"] == symbol]
    if len(functions) != 1:
        _fail(f"BTF must contain exactly one FUNC {symbol!r}")
    prototype = _btf_type(types, int(functions[0]["attrs"]["type_id"]))
    if prototype["kind"] != "FUNC_PROTO" or len(prototype["members"]) != 1:
        _fail(f"BTF function {symbol!r} must take exactly one context argument")
    context = _btf_pointee(types, prototype["members"][0]["type_id"])
    if context["kind"] != "STRUCT":
        _fail(f"BTF function {symbol!r} context is not a struct pointer")
    return {
        "name": context["name"],
        "size": int(context["attrs"]["size"]),
        "fields": [
            {"name": member["name"], "offset": member["bits_offset"] // 8}
            for member in context["members"]
        ],
    }


def audit_bpf_object(
    object_path: os.PathLike[str] | str,
    provider: Mapping[str, Any],
    abi_context: Mapping[str, Any],
    bpftool: pathlib.Path,
    source_root: pathlib.Path,
) -> dict[str, Any]:
    parsed = parse_elf(object_path)
    source_root_bytes = os.fsencode(str(source_root.resolve()))
    if len(source_root_bytes) > 1 and source_root_bytes in parsed["data"]:
        _fail(
            f"{provider['name']}: final ELF embeds the checkout path; "
            "the controlled build must be location-independent"
        )
    section_by_name = parsed["section_by_name"]
    section_name = provider["program"]["section"]
    program_symbol = provider["program"]["symbol"]
    if len(provider["maps"]) != 1:
        _fail(f"{provider['name']}: MVP admission requires exactly one map")
    map_spec = provider["maps"][0]
    map_symbol = map_spec["symbol"]
    required_sections = {section_name, ".maps", ".BTF", ".BTF.ext", "license"}
    missing = sorted(required_sections - set(section_by_name))
    if missing:
        _fail(f"{provider['name']}: ELF lacks required section(s): {', '.join(missing)}")
    expected_sections = {
        ".BTF",
        ".BTF.ext",
        ".debug_abbrev",
        ".debug_addr",
        ".debug_frame",
        ".debug_info",
        ".debug_line",
        ".debug_line_str",
        ".debug_loclists",
        ".debug_str",
        ".debug_str_offsets",
        ".llvm_addrsig",
        ".maps",
        ".rel.BTF",
        ".rel.BTF.ext",
        ".rel.debug_addr",
        ".rel.debug_frame",
        ".rel.debug_info",
        ".rel.debug_line",
        ".rel.debug_str_offsets",
        ".strtab",
        ".symtab",
        ".text",
        ".rel" + section_name,
        "license",
        section_name,
    }
    actual_sections = set(section_by_name)
    # Clang omits an empty DWARF range-list section for a single straight-line
    # entry.  Its presence is diagnostic metadata, not a loadable identity;
    # every loadable/executable section remains exact below.
    optional_sections = {".debug_rnglists"}
    if actual_sections - optional_sections != expected_sections:
        _fail(
            f"{provider['name']}: final ELF section inventory mismatch: "
            f"missing={sorted(expected_sections - actual_sections)}, "
            f"unexpected={sorted(actual_sections - expected_sections - optional_sections)}"
        )
    program = section_by_name[section_name]
    if not program["flags"] & SHF_EXECINSTR or program["size"] == 0 or program["size"] % 8:
        _fail(f"{provider['name']}: invalid BPF program section")
    executable = sorted(
        section["name"]
        for section in parsed["sections"]
        if section["size"] and section["flags"] & SHF_EXECINSTR
    )
    if executable != [section_name]:
        _fail(f"{provider['name']}: unexpected executable sections: {executable}")
    allowed_alloc = {section_name, ".maps", "license"}
    unexpected_alloc = sorted(
        section["name"]
        for section in parsed["sections"]
        if section["size"] and section["flags"] & SHF_ALLOC and section["name"] not in allowed_alloc
    )
    if unexpected_alloc:
        _fail(f"{provider['name']}: unexpected loadable sections: {unexpected_alloc}")

    global_functions = [
        symbol
        for symbol in parsed["symbols"]
        if symbol["bind"] == STB_GLOBAL and symbol["type"] == STT_FUNC
    ]
    if [symbol["name"] for symbol in global_functions] != [program_symbol]:
        _fail(f"{provider['name']}: global function inventory does not match policy")
    function = global_functions[0]
    if function["section_index"] != program["index"] or function["size"] != program["size"]:
        _fail(f"{provider['name']}: program symbol does not cover its exact section")
    global_object_records = [
        symbol
        for symbol in parsed["symbols"]
        if symbol["bind"] == STB_GLOBAL and symbol["type"] == STT_OBJECT
    ]
    global_objects = {symbol["name"]: symbol for symbol in global_object_records}
    if len(global_objects) != len(global_object_records) or set(global_objects) != {
        map_symbol,
        "LICENSE",
    }:
        _fail(f"{provider['name']}: global object inventory does not match policy")
    map_section = section_by_name[".maps"]
    license_section = section_by_name["license"]
    if (
        global_objects[map_symbol]["section_index"] != map_section["index"]
        or global_objects[map_symbol]["value"] != 0
        or global_objects[map_symbol]["size"] != map_section["size"]
        or global_objects["LICENSE"]["section_index"] != license_section["index"]
        or global_objects["LICENSE"]["value"] != 0
        or global_objects["LICENSE"]["size"] != license_section["size"]
    ):
        _fail(f"{provider['name']}: global object layout does not match policy")
    license_bytes = _slice(
        parsed["data"], license_section["offset"], license_section["size"], "license"
    )
    if license_bytes != b"GPL\0":
        _fail(f"{provider['name']}: license section must contain canonical GPL string")

    program_relocations = [
        relocation for relocation in parsed["relocations"] if relocation["target_index"] == program["index"]
    ]
    expected_relocations = [{"offset": program_relocations[0]["offset"], "type": 1, "symbol": map_symbol}] if len(program_relocations) == 1 else []
    comparable_relocations = [
        {"offset": item["offset"], "type": item["type"], "symbol": item["symbol"]}
        for item in program_relocations
    ]
    if not expected_relocations or comparable_relocations != expected_relocations:
        _fail(f"{provider['name']}: program must have exactly one R_BPF_64_64 relocation to {map_symbol}")
    relocation_offset = program_relocations[0]["offset"]
    if relocation_offset % 8 or relocation_offset + 16 > program["size"]:
        _fail(f"{provider['name']}: map relocation is not on a complete BPF ldimm64")
    relocated_pair = _slice(
        parsed["data"],
        program["offset"] + relocation_offset,
        16,
        "relocated ldimm64",
    )
    first = struct.unpack_from("<BBhi", relocated_pair, 0)
    second = struct.unpack_from("<BBhi", relocated_pair, 8)
    if first != (0x18, 0x01, 0, 0) or second != (0, 0, 0, 0):
        _fail(f"{provider['name']}: map relocation does not target canonical BPF ldimm64")

    instructions = _slice(parsed["data"], program["offset"], program["size"], "program instructions")
    helper_counts: collections.Counter[int] = collections.Counter()
    pseudo_calls = 0
    kfunc_calls = 0
    for offset in range(0, len(instructions), 8):
        code, registers, _branch_offset, immediate = struct.unpack_from("<BBhi", instructions, offset)
        if code != BPF_CALL:
            continue
        source_register = registers >> 4
        if source_register == 0:
            helper_counts[immediate] += 1
        elif source_register == BPF_PSEUDO_CALL:
            pseudo_calls += 1
        elif source_register == BPF_PSEUDO_KFUNC_CALL:
            kfunc_calls += 1
        else:
            _fail(f"{provider['name']}: unsupported BPF call encoding")
    actual_helpers = [
        {"id": helper_id, "count": count} for helper_id, count in sorted(helper_counts.items())
    ]
    if actual_helpers != provider["allowed_helpers"] or pseudo_calls or kfunc_calls:
        _fail(
            f"{provider['name']}: helper/kfunc/subprogram inventory mismatch: "
            f"helpers={actual_helpers}, pseudo={pseudo_calls}, kfunc={kfunc_calls}"
        )

    btf_text = _run(
        [str(bpftool), "btf", "dump", "file", str(pathlib.Path(object_path).resolve()), "format", "raw"],
        source_root,
        f"BTF audit for {provider['name']}",
    )
    btf_types = parse_btf_raw(btf_text)
    map_tuple = _btf_map_tuple(btf_types, map_symbol)
    expected_tuple = {
        "type_id": provider["maps"][0]["type_id"],
        "key_size": map_spec["key_size"],
        "value_size": map_spec["value_size"],
        "max_entries": map_spec["max_entries"],
    }
    if map_tuple != expected_tuple:
        _fail(f"{provider['name']}: BTF map tuple mismatch: expected {expected_tuple}, got {map_tuple}")
    context = _btf_context(btf_types, program_symbol)
    expected_context = {
        "name": abi_context["name"],
        "size": abi_context["size"],
        "fields": [
            {"name": field["name"], "offset": field["offset"]}
            for field in abi_context["fields"]
        ],
    }
    if context != expected_context:
        _fail(f"{provider['name']}: BTF context layout mismatch")
    instruction_count = program["size"] // 8
    if instruction_count > provider["max_static_instructions"]:
        _fail(f"{provider['name']}: instruction budget exceeded")
    return {
        "elf_sha256": sha256_file(object_path),
        "load_image_sha256": load_image_sha256(
            parsed, program, relocation_offset
        ),
        "machine": "EM_BPF",
        "program": {
            "section": section_name,
            "symbol": program_symbol,
            "instructions": instruction_count,
        },
        "maps": [{**expected_tuple, "symbol": map_symbol, "relocations": 1}],
        "logical_map_bytes": (
            expected_tuple["key_size"] + expected_tuple["value_size"]
        )
        * expected_tuple["max_entries"],
        "helpers": actual_helpers,
        "kfuncs": [],
        "subprogram_calls": 0,
        "btf_context": context,
        "derived_effects": sorted(provider["derived_effects"]),
        "policy_static_instruction_limit": provider["max_static_instructions"],
        "native_blob_allowed": False,
    }
