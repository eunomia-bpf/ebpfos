#!/usr/bin/env python3
"""Inventory a complete kernel image into fail-closed component obligations.

This is the first whole-image compiler stage, not an execution certificate.
It accounts for every allocatable symbol, executable byte, BTF function/state
record, relocation, ORC row, and externally reachable ELF/BTF root candidate.
Native x86 code remains source-recompile or binary-only unresolved until an
exact source/LLVM or explicit KOperation binding upgrades it.  Existing EM_BPF
code is recorded as canonical BPF awaiting verifier admission.  No native
instruction is thereby approved for successor execution.
"""

from __future__ import annotations

import argparse
import bisect
import gzip
import hashlib
import json
import mmap
import os
import pathlib
import re
import shutil
import struct
import subprocess
import sys
import tempfile
from collections import Counter, defaultdict
from typing import Any, Iterable, Iterator, Mapping, Sequence


FORMAT_VERSION = 3
EM_X86_64 = 62
EM_BPF = 247
ET_REL = 1
ET_EXEC = 2
ET_DYN = 3
SHT_SYMTAB = 2
SHT_RELA = 4
SHT_NOBITS = 8
SHT_REL = 9
SHT_DYNSYM = 11
SHF_WRITE = 0x1
SHF_ALLOC = 0x2
SHF_EXECINSTR = 0x4
STB_GLOBAL = 1
STB_WEAK = 2
STT_NOTYPE = 0
STT_OBJECT = 1
STT_FUNC = 2
STT_SECTION = 3
SHN_UNDEF = 0
SHN_ABS = 0xFFF1

BTF_KIND_INT = 1
BTF_KIND_PTR = 2
BTF_KIND_ARRAY = 3
BTF_KIND_STRUCT = 4
BTF_KIND_UNION = 5
BTF_KIND_ENUM = 6
BTF_KIND_FWD = 7
BTF_KIND_TYPEDEF = 8
BTF_KIND_VOLATILE = 9
BTF_KIND_CONST = 10
BTF_KIND_RESTRICT = 11
BTF_KIND_FUNC = 12
BTF_KIND_FUNC_PROTO = 13
BTF_KIND_VAR = 14
BTF_KIND_DATASEC = 15
BTF_KIND_FLOAT = 16
BTF_KIND_DECL_TAG = 17
BTF_KIND_TYPE_TAG = 18
BTF_KIND_ENUM64 = 19

BTF_KIND_NAMES = {
    BTF_KIND_FUNC: "FUNC",
    BTF_KIND_VAR: "VAR",
    BTF_KIND_DATASEC: "DATASEC",
}

CONTROL_TERMINATORS = {
    "ret",
    "retq",
    "lret",
    "iret",
    "iretq",
    "sysret",
    "sysretq",
    "sysexit",
    "ud2",
    "hlt",
    "int",
    "int3",
}
PRIVILEGED_MNEMONICS = {
    "cli",
    "clts",
    "hlt",
    "in",
    "ins",
    "insb",
    "insl",
    "insw",
    "invlpg",
    "invpcid",
    "iret",
    "iretq",
    "lgdt",
    "lidt",
    "lldt",
    "lmsw",
    "ltr",
    "movdir64b",
    "out",
    "outs",
    "outsb",
    "outsl",
    "outsw",
    "rdmsr",
    "rsm",
    "stgi",
    "sti",
    "swapgs",
    "sysret",
    "sysretq",
    "vmcall",
    "vmfunc",
    "vmlaunch",
    "vmload",
    "vmmcall",
    "vmresume",
    "vmrun",
    "vmsave",
    "vmwrite",
    "wbinvd",
    "wrmsr",
}

SECTION_RE = re.compile(r"^Disassembly of section (.+):$")
LABEL_RE = re.compile(r"^\s*([0-9a-fA-F]+)\s+<[^>]+>:$")
HEX_TARGET_RE = re.compile(r"(?:^|[,\s])(?:0x)?([0-9a-fA-F]{6,16})(?:\s*<|\s*$)")


class WholeImageError(ValueError):
    """A deterministic whole-image inventory or verification failure."""


def fail(message: str) -> None:
    raise WholeImageError(message)


def canonical_bytes(value: Mapping[str, Any]) -> bytes:
    return (json.dumps(value, sort_keys=True, separators=(",", ":")) + "\n").encode(
        "ascii"
    )


def sha256_bytes(data: bytes) -> str:
    return "sha256:" + hashlib.sha256(data).hexdigest()


def sha256_file(path: pathlib.Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as source:
        for chunk in iter(lambda: source.read(1024 * 1024), b""):
            digest.update(chunk)
    return "sha256:" + digest.hexdigest()


def sha256_section(image: "ElfImage", section: Mapping[str, Any]) -> str:
    digest = hashlib.sha256()
    remaining = section["size"]
    offset = section["offset"]
    zeroes = b"\0" * (1024 * 1024)
    while remaining:
        size = min(remaining, len(zeroes))
        if section["type"] == SHT_NOBITS:
            digest.update(zeroes[:size])
        else:
            digest.update(image.slice(offset, size, section["name"]))
            offset += size
        remaining -= size
    return "sha256:" + digest.hexdigest()


def stable_id(*parts: object) -> str:
    wire = "\0".join(str(part) for part in parts).encode("utf-8")
    return "sha256:" + hashlib.sha256(wire).hexdigest()


def section_set_summary(kind: str, descriptors: Sequence[Mapping[str, Any]]) -> dict[str, Any]:
    plural = kind + "s"
    return {
        plural: len(descriptors),
        "bytes": sum(value["size"] for value in descriptors),
        "writable_" + plural: sum(value["writable"] for value in descriptors),
        "writable_bytes": sum(
            value["size"] for value in descriptors if value["writable"]
        ),
        kind + "_set_sha256": sha256_bytes(
            canonical_bytes({plural: list(descriptors)})
        ),
    }


def controlled_environment() -> dict[str, str]:
    return {
        "LANG": "C",
        "LC_ALL": "C",
        "PATH": "/usr/bin:/bin",
        "SOURCE_DATE_EPOCH": "0",
        "TZ": "UTC",
    }


def executable(path: pathlib.Path, description: str) -> pathlib.Path:
    resolved = path.resolve()
    if not resolved.is_file() or not os.access(resolved, os.X_OK):
        fail(f"{description} is not executable: {resolved}")
    return resolved


class ElfImage:
    """Minimal strict ELF64 reader for linked kernels, modules, and BPF ELF."""

    def __init__(self, path: pathlib.Path, image_id: str,
                 *, allow_duplicate_section_names: bool = False):
        self.path = path.resolve()
        self.image_id = image_id
        if not self.path.is_file() or self.path.is_symlink():
            fail(f"input image must be a regular non-symlink file: {self.path}")
        self.file = self.path.open("rb")
        self.data = mmap.mmap(self.file.fileno(), 0, access=mmap.ACCESS_READ)
        self.sections: list[dict[str, Any]] = []
        self.section_by_name: dict[str, dict[str, Any]] = {}
        self.symbols: list[dict[str, Any]] = []
        self.relocations: list[dict[str, Any]] = []
        self.allow_duplicate_section_names = allow_duplicate_section_names
        self._parse()

    def close(self) -> None:
        self.data.close()
        self.file.close()

    def __enter__(self) -> "ElfImage":
        return self

    def __exit__(self, *_args: object) -> None:
        self.close()

    def slice(self, offset: int, size: int, what: str) -> bytes:
        if offset < 0 or size < 0 or offset > len(self.data) or size > len(self.data) - offset:
            fail(f"out-of-range {what} in {self.image_id}")
        return self.data[offset : offset + size]

    @staticmethod
    def _string(table: bytes, offset: int, what: str) -> str:
        if offset < 0 or offset >= len(table):
            fail(f"invalid string offset for {what}")
        end = table.find(b"\0", offset)
        if end < 0:
            fail(f"unterminated string for {what}")
        try:
            return table[offset:end].decode("utf-8")
        except UnicodeDecodeError as exc:
            raise WholeImageError(f"non-UTF-8 string for {what}") from exc

    def _parse(self) -> None:
        if len(self.data) < 64 or self.data[:4] != b"\x7fELF":
            fail(f"not an ELF file: {self.path}")
        if self.data[4] != 2 or self.data[5] != 1:
            fail(f"only little-endian ELF64 is supported: {self.path}")
        header = struct.unpack_from("<16sHHIQQQIHHHHHH", self.data, 0)
        self.elf_type = header[1]
        self.machine = header[2]
        self.entry = header[4]
        section_offset = header[6]
        section_entry_size = header[11]
        section_count = header[12]
        shstr_index = header[13]
        if self.elf_type not in {ET_REL, ET_EXEC, ET_DYN}:
            fail(f"unsupported ELF type {self.elf_type} in {self.image_id}")
        if self.machine not in {EM_X86_64, EM_BPF}:
            fail(f"unsupported ELF machine {self.machine} in {self.image_id}")
        if section_entry_size != 64 or not section_count or shstr_index >= section_count:
            fail(f"invalid ELF section table in {self.image_id}")
        raw_sections = []
        for index in range(section_count):
            offset = section_offset + index * section_entry_size
            self.slice(offset, 64, f"section header {index}")
            raw_sections.append(struct.unpack_from("<IIQQQQIIQQ", self.data, offset))
        shstr = raw_sections[shstr_index]
        names = self.slice(shstr[4], shstr[5], "section-name table")
        for index, raw in enumerate(raw_sections):
            name = self._string(names, raw[0], f"section {index}")
            section = {
                "index": index,
                "name": name,
                "type": raw[1],
                "flags": raw[2],
                "address": raw[3],
                "offset": raw[4],
                "size": raw[5],
                "link": raw[6],
                "info": raw[7],
                "align": raw[8],
                "entry_size": raw[9],
            }
            if section["type"] != SHT_NOBITS:
                self.slice(section["offset"], section["size"], f"section {name!r}")
            if name:
                if name in self.section_by_name:
                    if not self.allow_duplicate_section_names:
                        fail(f"duplicate ELF section {name!r} in {self.image_id}")
                else:
                    self.section_by_name[name] = section
            self.sections.append(section)

        symbols_by_table: dict[int, list[dict[str, Any]]] = {}
        for section in self.sections:
            if section["type"] not in {SHT_SYMTAB, SHT_DYNSYM}:
                continue
            if section["entry_size"] != 24 or section["size"] % 24:
                fail(f"invalid symbol table {section['name']} in {self.image_id}")
            if section["link"] >= len(self.sections):
                fail(f"invalid symbol strings for {section['name']} in {self.image_id}")
            strings_section = self.sections[section["link"]]
            strings = self.slice(strings_section["offset"], strings_section["size"], "symbol strings")
            table = []
            for index, offset in enumerate(range(0, section["size"], 24)):
                raw = struct.unpack_from("<IBBHQQ", self.data, section["offset"] + offset)
                symbol = {
                    "table": section["index"],
                    "index": index,
                    "name": self._string(strings, raw[0], "symbol"),
                    "bind": raw[1] >> 4,
                    "type": raw[1] & 0xF,
                    "section_index": raw[3],
                    "address": raw[4],
                    "size": raw[5],
                }
                table.append(symbol)
                self.symbols.append(symbol)
            symbols_by_table[section["index"]] = table

        for section in self.sections:
            if section["type"] not in {SHT_REL, SHT_RELA}:
                continue
            entry_size = 16 if section["type"] == SHT_REL else 24
            if section["entry_size"] != entry_size or section["size"] % entry_size:
                fail(f"invalid relocation table {section['name']} in {self.image_id}")
            if section["link"] not in symbols_by_table or section["info"] >= len(self.sections):
                fail(f"unbound relocation table {section['name']} in {self.image_id}")
            symbols = symbols_by_table[section["link"]]
            for index, offset in enumerate(range(0, section["size"], entry_size)):
                relocation_offset, info = struct.unpack_from(
                    "<QQ", self.data, section["offset"] + offset
                )
                symbol_index = info >> 32
                if symbol_index >= len(symbols):
                    fail(f"bad relocation symbol in {section['name']} of {self.image_id}")
                symbol = symbols[symbol_index]
                addend = (
                    struct.unpack_from("<q", self.data, section["offset"] + offset + 16)[0]
                    if section["type"] == SHT_RELA
                    else None
                )
                if symbol["section_index"] == SHN_UNDEF:
                    symbol_section = "SHN_UNDEF"
                elif symbol["section_index"] == SHN_ABS:
                    symbol_section = "SHN_ABS"
                elif symbol["section_index"] < len(self.sections):
                    symbol_section = self.sections[symbol["section_index"]]["name"]
                else:
                    symbol_section = f"SHN_{symbol['section_index']}"
                self.relocations.append(
                    {
                        "index": index,
                        "table": section["name"],
                        "table_index": section["index"],
                        "target_section": self.sections[section["info"]]["name"],
                        "target_section_index": section["info"],
                        "offset": relocation_offset,
                        "type": info & 0xFFFFFFFF,
                        "addend": addend,
                        "addend_kind": "explicit" if addend is not None else "implicit",
                        "symbol": symbol["name"],
                        "symbol_table": section["link"],
                        "symbol_index": symbol_index,
                        "symbol_bind": symbol["bind"],
                        "symbol_type": symbol["type"],
                        "symbol_section_index": symbol["section_index"],
                        "symbol_section": symbol_section,
                    }
                )

    def section_bytes(self, section: Mapping[str, Any]) -> bytes:
        if section["type"] == SHT_NOBITS:
            return b"\0" * section["size"]
        return self.slice(section["offset"], section["size"], section["name"])

    def bytes_at(self, section: Mapping[str, Any], address: int, size: int) -> bytes:
        relative = address - section["address"]
        if relative < 0 or size > section["size"] - relative:
            fail(f"address outside section {section['name']} in {self.image_id}")
        if section["type"] == SHT_NOBITS:
            return b"\0" * size
        return self.slice(section["offset"] + relative, size, section["name"])

    def executable_sections(self) -> list[dict[str, Any]]:
        return [
            section
            for section in self.sections
            if section["size"]
            and section["flags"] & SHF_ALLOC
            and section["flags"] & SHF_EXECINSTR
            and not section["flags"] & SHF_WRITE
        ]

    def state_sections(self) -> list[dict[str, Any]]:
        return [
            section
            for section in self.sections
            if section["size"]
            and section["flags"] & SHF_ALLOC
            and (
                section["flags"] & SHF_WRITE
                or not section["flags"] & SHF_EXECINSTR
            )
        ]


def btf_records(image: ElfImage) -> tuple[list[dict[str, Any]], dict[str, Any]]:
    section = image.section_by_name.get(".BTF")
    if section is None or not section["size"]:
        return [], {"present": False, "records": 0}
    data = image.section_bytes(section)
    if len(data) < 24:
        fail(f"truncated BTF in {image.image_id}")
    magic, version, flags, header_len, type_off, type_len, str_off, str_len = struct.unpack_from(
        "<HBBIIIII", data, 0
    )
    if magic != 0xEB9F or version != 1 or flags != 0 or header_len < 24:
        fail(f"unsupported BTF header in {image.image_id}")
    type_start = header_len + type_off
    type_end = type_start + type_len
    str_start = header_len + str_off
    str_end = str_start + str_len
    if type_end > len(data) or str_end > len(data) or type_end > str_start:
        fail(f"invalid BTF ranges in {image.image_id}")
    strings = data[str_start:str_end]

    def string(offset: int) -> str:
        return ElfImage._string(strings, offset, f"BTF string in {image.image_id}")

    records: list[dict[str, Any]] = []
    offset = type_start
    type_id = 1
    kind_counts: Counter[str] = Counter()
    while offset < type_end:
        if type_end - offset < 12:
            fail(f"truncated BTF type in {image.image_id}")
        name_off, info, size_type = struct.unpack_from("<III", data, offset)
        offset += 12
        vlen = info & 0xFFFF
        kind = (info >> 24) & 0x1F
        kind_flag = bool(info >> 31)
        extra = 0
        if kind == BTF_KIND_INT:
            extra = 4
        elif kind == BTF_KIND_ARRAY:
            extra = 12
        elif kind in {BTF_KIND_STRUCT, BTF_KIND_UNION}:
            extra = 12 * vlen
        elif kind == BTF_KIND_ENUM:
            extra = 8 * vlen
        elif kind == BTF_KIND_FUNC_PROTO:
            extra = 8 * vlen
        elif kind == BTF_KIND_VAR:
            extra = 4
        elif kind == BTF_KIND_DATASEC:
            extra = 12 * vlen
        elif kind == BTF_KIND_DECL_TAG:
            extra = 4
        elif kind == BTF_KIND_ENUM64:
            extra = 12 * vlen
        elif kind not in {
            BTF_KIND_PTR,
            BTF_KIND_FWD,
            BTF_KIND_TYPEDEF,
            BTF_KIND_VOLATILE,
            BTF_KIND_CONST,
            BTF_KIND_RESTRICT,
            BTF_KIND_FUNC,
            BTF_KIND_FLOAT,
            BTF_KIND_TYPE_TAG,
        }:
            fail(f"unknown BTF kind {kind} in {image.image_id}")
        if offset + extra > type_end:
            fail(f"truncated BTF kind {kind} in {image.image_id}")
        name = string(name_off)
        if kind in BTF_KIND_NAMES:
            record = {
                "id": type_id,
                "kind": BTF_KIND_NAMES[kind],
                "name": name,
                "type_id": size_type,
                "vlen": vlen,
                "kind_flag": kind_flag,
            }
            if kind == BTF_KIND_VAR:
                record["linkage"] = struct.unpack_from("<I", data, offset)[0]
            elif kind == BTF_KIND_DATASEC:
                entries = []
                for entry_offset in range(offset, offset + extra, 12):
                    entry_type, entry_position, entry_size = struct.unpack_from(
                        "<III", data, entry_offset
                    )
                    entries.append(
                        {"type_id": entry_type, "offset": entry_position, "size": entry_size}
                    )
                record["entries"] = entries
            records.append(record)
        kind_counts[str(kind)] += 1
        offset += extra
        type_id += 1
    if offset != type_end:
        fail(f"BTF type boundary mismatch in {image.image_id}")
    return records, {
        "present": True,
        "sha256": sha256_bytes(data),
        "records": type_id - 1,
        "selected_records": len(records),
        "kind_counts": dict(sorted(kind_counts.items())),
    }


class JsonLinesWriter:
    def __init__(self, path: pathlib.Path):
        self.path = path
        self.file = path.open("wb")
        self.digest = hashlib.sha256()
        self.count = 0

    def write(self, value: Mapping[str, Any]) -> None:
        wire = canonical_bytes(value)
        self.file.write(wire)
        self.digest.update(wire)
        self.count += 1

    def close(self) -> dict[str, Any]:
        self.file.close()
        return {
            "file": self.path.name,
            "sha256": "sha256:" + self.digest.hexdigest(),
            "records": self.count,
            "bytes": self.path.stat().st_size,
        }


def classification(
    machine: int,
    entity_kind: str,
    effects: Iterable[str],
    *,
    binary_only: bool = False,
) -> dict[str, Any]:
    effect_set = sorted(set(effects))
    if entity_kind == "state":
        capability_set = {"image.state"}
        if "code.execute" in effect_set:
            capability_set.add("image.execute")
    else:
        capability_set = set(capabilities(effect_set))
    if machine == EM_BPF:
        return {
            "kind": "canonical-bpf",
            "lowering": (
                "component-state-arena" if entity_kind == "state"
                else "existing-em-bpf"
            ),
            "proof_status": (
                "migration-required" if entity_kind == "state"
                else "verifier-admission-required"
            ),
            "classification_source": "exact-em-bpf-elf",
            "effects": effect_set,
            "capabilities": sorted(capability_set),
            "provenance": {"elf_machine": "EM_BPF", "source_binding": "embedded"},
        }
    return {
        "kind": "binary-only-unresolved" if binary_only else "source-recompile-required",
        "lowering": "binary-inventory-audit" if binary_only else "source-llvm-first",
        "proof_status": (
            "explicit-koperation-binding-required" if binary_only
            else "source-component-binding-required"
        ),
        "classification_source": "exact-x86-elf-inventory",
        "effects": effect_set,
        "capabilities": sorted(capability_set),
        "provenance": {"elf_machine": "x86_64", "source_binding": "absent"},
    }


def bind_classification(
    value: Mapping[str, Any], subject: Mapping[str, Any]
) -> dict[str, Any]:
    core = {
        key: value[key]
        for key in (
            "kind",
            "lowering",
            "proof_status",
            "classification_source",
            "effects",
            "capabilities",
            "provenance",
        )
    }
    identity = {
        key: subject.get(key)
        for key in (
            "id",
            "image",
            "source_sha256",
            "kind",
            "section",
            "address",
            "size",
            "sha256",
        )
    }
    return {
        **core,
        "binding_sha256": sha256_bytes(
            canonical_bytes({"classification": core, "subject": identity})
        ),
    }


def bind_entity_classification(entity: dict[str, Any]) -> dict[str, Any]:
    entity["classification"] = bind_classification(entity["classification"], entity)
    return entity


def capabilities(effects: Iterable[str]) -> list[str]:
    effect_set = set(effects)
    result = {"image.execute"}
    if "memory.access" in effect_set:
        result.add("memory.access")
    if "control.transfer" in effect_set:
        result.add("control.transfer")
    if "atomic" in effect_set:
        result.add("atomic")
    if "arch.privileged" in effect_set:
        result.add("arch.privileged")
    if "instruction.raw" in effect_set:
        result.add("instruction.decode")
    return sorted(result)


def state_effects(writable: bool, executable_state: bool = False) -> list[str]:
    effects = ["state.read", "state.write"] if writable else ["state.read"]
    if executable_state:
        effects.append("code.execute")
    return effects


def instruction_effects(mnemonic: str, operands: str) -> set[str]:
    base = mnemonic.removeprefix("lock ").lower()
    result = {"code.execute"}
    if "(" in operands or ")" in operands or "[" in operands or "]" in operands:
        result.add("memory.access")
    if base.startswith("j") or base.startswith("call") or base in CONTROL_TERMINATORS:
        result.add("control.transfer")
    if mnemonic.startswith("lock") or base.startswith("cmpxchg") or base.startswith("xchg"):
        result.add("atomic")
    if base in PRIVILEGED_MNEMONICS or base.startswith(("invept", "invvpid", "vmread")):
        result.add("arch.privileged")
    if base in {".byte", "(bad)"}:
        result.add("instruction.raw")
    return result


def parse_objdump_instruction(line: str) -> tuple[int, bytes, str, str] | None:
    if ":" not in line:
        return None
    address_text, tail = line.split(":", 1)
    try:
        address = int(address_text.strip(), 16)
    except ValueError:
        return None
    fields = [field.strip() for field in tail.split("\t") if field.strip()]
    if len(fields) < 2 or not re.fullmatch(r"(?:[0-9a-fA-F]{2}\s*)+", fields[0]):
        return None
    raw = bytes.fromhex(fields[0])
    operation = fields[1].split(None, 1)
    mnemonic = operation[0]
    operands = operation[1] if len(operation) == 2 else ""
    return address, raw, mnemonic, operands


def run_objdump(image: ElfImage, objdump: pathlib.Path) -> Iterator[tuple[str, Any]]:
    command = [str(objdump), "-d", "-w", "--insn-width=16", str(image.path)]
    process = subprocess.Popen(
        command,
        env=controlled_environment(),
        text=True,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
    )
    assert process.stdout is not None
    current_section = ""
    for line in process.stdout:
        stripped = line.rstrip("\n")
        section_match = SECTION_RE.match(stripped)
        if section_match:
            current_section = section_match.group(1)
            yield "section", current_section
            continue
        label_match = LABEL_RE.match(stripped)
        if label_match and current_section:
            yield "label", (current_section, int(label_match.group(1), 16))
            continue
        parsed = parse_objdump_instruction(stripped)
        if parsed is not None and current_section:
            yield "instruction", (current_section, *parsed)
    stderr = process.stderr.read() if process.stderr is not None else ""
    returncode = process.wait()
    if returncode:
        fail(f"objdump failed for {image.image_id}: {stderr.strip()}")


def native_boundaries(image: ElfImage, objdump: pathlib.Path) -> dict[str, set[int]]:
    executable = {section["name"]: section for section in image.executable_sections()}
    boundaries: dict[str, set[int]] = {
        name: {section["address"]} for name, section in executable.items()
    }
    for symbol in image.symbols:
        if symbol["type"] != STT_FUNC or symbol["section_index"] >= len(image.sections):
            continue
        section = image.sections[symbol["section_index"]]
        if section["name"] in executable:
            boundaries[section["name"]].add(symbol["address"])
    pending: dict[str, bool] = defaultdict(bool)
    for kind, value in run_objdump(image, objdump):
        if kind != "instruction":
            continue
        section_name, address, raw, mnemonic, operands = value
        section = executable.get(section_name)
        if section is None:
            continue
        if pending[section_name]:
            boundaries[section_name].add(address)
            pending[section_name] = False
        base = mnemonic.lower()
        if base.startswith("j") or base in CONTROL_TERMINATORS:
            pending[section_name] = True
            target = HEX_TARGET_RE.search(operands)
            if target:
                target_address = int(target.group(1), 16)
                if section["address"] <= target_address < section["address"] + section["size"]:
                    boundaries[section_name].add(target_address)
        if not raw:
            fail(f"zero-length instruction at {address:x} in {image.image_id}")
    return boundaries


def executable_symbol_sizes(image: ElfImage) -> dict[tuple[int, int], int]:
    """Return exact extents for ELF function symbols and global asm entries.

    Generated BPF assembly uses global STT_NOTYPE entry symbols.  A zero-sized
    entry owns bytes up to the next function-like entry or the section end;
    local branch labels do not split that component entry.
    """
    by_section: dict[int, list[Mapping[str, Any]]] = defaultdict(list)
    for symbol in image.symbols:
        if (not symbol["name"] or
                symbol["section_index"] >= len(image.sections)):
            continue
        section = image.sections[symbol["section_index"]]
        if (not section["flags"] & SHF_ALLOC or
                not section["flags"] & SHF_EXECINSTR or
                section["flags"] & SHF_WRITE):
            continue
        if (not symbol["size"] and
                symbol["address"] == section["address"] + section["size"]):
            # Linker boundary symbols such as _einittext name the first byte
            # outside the section; they are not executable entries.
            continue
        if (symbol["type"] == STT_FUNC or
                (image.machine == EM_BPF and symbol["type"] == STT_NOTYPE and
                 symbol["bind"] in {STB_GLOBAL, STB_WEAK})):
            by_section[section["index"]].append(symbol)

    result: dict[tuple[int, int], int] = {}
    for section_index, symbols in by_section.items():
        section = image.sections[section_index]
        aliases_by_address: dict[int, list[Mapping[str, Any]]] = defaultdict(list)
        for symbol in symbols:
            aliases_by_address[symbol["address"]].append(symbol)
        addresses = sorted(aliases_by_address)
        section_end = section["address"] + section["size"]
        for address, aliases in aliases_by_address.items():
            if address < section["address"] or address >= section_end:
                fail(
                    f"executable symbol lies outside its section in "
                    f"{image.image_id}:{section['name']}:{aliases[0]['name']}"
                )
            explicit_sizes = {symbol["size"] for symbol in aliases if symbol["size"]}
            if len(explicit_sizes) > 1:
                fail(
                    f"same-address executable aliases disagree on their extent in "
                    f"{image.image_id}:{section['name']}:{address:x}"
                )
            if explicit_sizes:
                size = next(iter(explicit_sizes))
            else:
                size = next(
                    (candidate - address for candidate in addresses
                     if candidate > address),
                    section_end - address,
                )
            if size <= 0 or size > section_end - address:
                fail(
                    f"executable symbol extent escapes its section in "
                    f"{image.image_id}:{section['name']}:{aliases[0]['name']}"
                )
            for symbol in aliases:
                result[(symbol["table"], symbol["index"])] = size
    return result


def group_entities(
    image: ElfImage,
    btf: Sequence[Mapping[str, Any]],
    source_sha256: str,
    state_regions: Mapping[int, str],
) -> tuple[list[dict[str, Any]], list[dict[str, Any]], dict[tuple[int, int], str]]:
    btf_by_name: dict[str, list[int]] = defaultdict(list)
    btf_global: set[str] = set()
    for record in btf:
        if record["kind"] in {"FUNC", "VAR"} and record["name"]:
            btf_by_name[record["name"]].append(record["id"])
        if record["kind"] == "FUNC" and record["vlen"] in {1, 2}:
            btf_global.add(record["name"])

    allocated_symbols = []
    executable_sizes = executable_symbol_sizes(image)
    grouped: dict[tuple[str, int, int, int], list[dict[str, Any]]] = defaultdict(list)
    for symbol in image.symbols:
        if not symbol["name"] or symbol["section_index"] >= len(image.sections):
            continue
        section = image.sections[symbol["section_index"]]
        if not section["flags"] & SHF_ALLOC:
            continue
        allocated_symbols.append(symbol)
        symbol_key = (symbol["table"], symbol["index"])
        if symbol_key in executable_sizes:
            grouped[("function", section["index"], symbol["address"],
                     executable_sizes[symbol_key])].append(symbol)
        elif symbol["type"] == STT_OBJECT:
            grouped[("state", section["index"], symbol["address"],
                     symbol["size"])].append(symbol)

    entities = []
    symbol_links: dict[tuple[int, int], str] = {}
    for (kind, section_index, address, size), symbols in sorted(
        grouped.items(), key=lambda item: (item[0][1], item[0][2], item[0][0], item[0][3])
    ):
        section = image.sections[section_index]
        if kind == "function" and not (
            section["flags"] & SHF_EXECINSTR and not section["flags"] & SHF_WRITE
        ):
            continue
        if (
            kind == "state"
            and section["flags"] & SHF_EXECINSTR
            and not section["flags"] & SHF_WRITE
        ):
            continue
        aliases = sorted({symbol["name"] for symbol in symbols})
        entity_id = stable_id(image.image_id, kind, section["name"], address, size)
        roots = []
        if any(symbol["bind"] in {STB_GLOBAL, STB_WEAK} for symbol in symbols):
            roots.append("external-code" if kind == "function" else "external-state")
        if kind == "function" and any(name in btf_global for name in aliases):
            roots.append("btf-global-code")
        effects = ["code.execute"] if kind == "function" else state_effects(
            bool(section["flags"] & SHF_WRITE),
            bool(section["flags"] & SHF_EXECINSTR),
        )
        raw = image.bytes_at(section, address, size) if size else b""
        entity = {
            "id": entity_id,
            "image": image.image_id,
            "source_sha256": source_sha256,
            "kind": kind,
            "section": section["name"],
            "address": address,
            "size": size,
            "sha256": sha256_bytes(raw),
            "aliases": aliases,
            "btf_ids": sorted(
                {btf_id for alias in aliases for btf_id in btf_by_name.get(alias, [])}
            ),
            "root_kinds": sorted(set(roots)),
            "classification": classification(image.machine, kind, effects),
        }
        if kind == "state":
            region_id = state_regions.get(section_index)
            if region_id is None:
                fail(
                    f"state symbol lacks an allocatable section owner in "
                    f"{image.image_id}:{section['name']}"
                )
            entity["state_region_id"] = region_id
        entities.append(bind_entity_classification(entity))
        for symbol in symbols:
            symbol_links[(symbol["table"], symbol["index"])] = entity_id
    return entities, allocated_symbols, symbol_links


def state_region_id(image: ElfImage, section: Mapping[str, Any]) -> str:
    return stable_id(
        image.image_id,
        "state-region",
        section["index"],
        section["name"],
        section["address"],
        section["size"],
    )


def section_descriptor(image: ElfImage, section: Mapping[str, Any]) -> dict[str, Any]:
    return {
        "section": section["name"],
        "section_index": section["index"],
        "address": section["address"],
        "size": section["size"],
        "sha256": sha256_section(image, section),
    }


def state_region_ids(image: ElfImage) -> dict[int, str]:
    return {
        section["index"]: state_region_id(image, section)
        for section in image.state_sections()
    }


def state_region_entities(
    image: ElfImage, source_sha256: str
) -> tuple[list[dict[str, Any]], dict[int, str], dict[str, Any]]:
    entities = []
    section_ids = state_region_ids(image)
    descriptors = []
    for section in image.state_sections():
        writable = bool(section["flags"] & SHF_WRITE)
        executable_state = bool(section["flags"] & SHF_EXECINSTR)
        entity_id = state_region_id(image, section)
        descriptor = {
            "id": entity_id,
            **section_descriptor(image, section),
            "storage": "zero-fill" if section["type"] == SHT_NOBITS else "file-bytes",
            "executable": executable_state,
            "writable": writable,
        }
        descriptors.append(descriptor)
        entities.append(bind_entity_classification({
            **descriptor,
            "image": image.image_id,
            "source_sha256": source_sha256,
            "kind": "state",
            "origin": "allocatable-state-section",
            "root_kinds": [],
            "classification": classification(
                image.machine, "state", state_effects(writable, executable_state)
            ),
        }))
    return entities, section_ids, section_set_summary("region", descriptors)


def dual_use_executable_views(
    image: ElfImage,
    state_regions: Mapping[int, str],
    source_sha256: str,
) -> tuple[list[dict[str, Any]], dict[int, str], dict[str, Any]]:
    views = []
    view_ids = {}
    descriptors = []
    for section in image.sections:
        if (
            not section["size"]
            or not section["flags"] & SHF_ALLOC
            or not section["flags"] & SHF_EXECINSTR
        ):
            continue
        writable = bool(section["flags"] & SHF_WRITE)
        descriptor = section_descriptor(image, section)
        view_id = None
        if writable:
            region_id = state_regions.get(section["index"])
            if region_id is None:
                fail(
                    f"writable executable section lacks a state owner in "
                    f"{image.image_id}:{section['name']}"
                )
            view_id = stable_id(
                image.image_id,
                "dual-use-executable-view",
                section["index"],
                section["name"],
                section["address"],
                section["size"],
            )
            view_ids[section["index"]] = view_id
            views.append(bind_entity_classification({
                "id": view_id,
                "image": image.image_id,
                "source_sha256": source_sha256,
                "kind": "basic-block",
                "origin": "dual-use-writable-executable-section",
                **descriptor,
                "instructions": 0,
                "function_id": None,
                "state_region_id": region_id,
                "root_kinds": [],
                "classification": classification(
                    image.machine,
                    "basic-block",
                    ["code.execute", "instruction.raw", "memory.access"],
                    binary_only=True,
                ),
            }))
        descriptors.append(
            {
                **descriptor,
                "writable": writable,
                "coverage": (
                    "dual-use-raw-obligation" if writable else "decoded-basic-blocks"
                ),
                "view_id": view_id,
            }
        )
    return views, view_ids, section_set_summary("section", descriptors)


def symbol_entity_id(
    image: ElfImage, symbol: Mapping[str, Any], state_regions: Mapping[int, str],
    executable_sizes: Mapping[tuple[int, int], int],
) -> str | None:
    section_index = symbol["section_index"]
    if section_index >= len(image.sections):
        return None
    section = image.sections[section_index]
    if not section["flags"] & SHF_ALLOC:
        return None
    symbol_key = (symbol["table"], symbol["index"])
    if symbol_key in executable_sizes:
        if not section["flags"] & SHF_EXECINSTR or section["flags"] & SHF_WRITE:
            return None
        return stable_id(
            image.image_id,
            "function",
            section["name"],
            symbol["address"],
            executable_sizes[symbol_key],
        )
    if symbol["type"] == STT_OBJECT:
        if section["flags"] & SHF_EXECINSTR and not section["flags"] & SHF_WRITE:
            return None
        return stable_id(
            image.image_id,
            "state",
            section["name"],
            symbol["address"],
            symbol["size"],
        )
    if symbol["type"] == STT_SECTION and not section["flags"] & SHF_EXECINSTR:
        return state_regions.get(section_index)
    return None


def global_symbol_definitions(
    inputs: Sequence[tuple[str, pathlib.Path]],
) -> dict[str, list[dict[str, Any]]]:
    definitions: dict[str, list[dict[str, Any]]] = defaultdict(list)
    for image_id, path in inputs:
        with ElfImage(path, image_id) as image:
            state_regions = state_region_ids(image)
            executable_sizes = executable_symbol_sizes(image)
            for symbol in image.symbols:
                if (
                    not symbol["name"]
                    or symbol["bind"] not in {STB_GLOBAL, STB_WEAK}
                    or symbol["section_index"] == SHN_UNDEF
                ):
                    continue
                entity_id = symbol_entity_id(
                    image, symbol, state_regions, executable_sizes
                )
                if entity_id is None:
                    continue
                value = {
                    "entity_id": entity_id,
                    "image": image_id,
                    "bind": symbol["bind"],
                }
                if value not in definitions[symbol["name"]]:
                    definitions[symbol["name"]].append(value)
    return definitions


def bind_relocations(
    image: ElfImage,
    intervals: Mapping[str, tuple[list[int], list[Mapping[str, Any]]]],
    symbol_links: Mapping[tuple[int, int], str],
    state_regions: Mapping[int, str],
    dual_use_views: Mapping[int, str],
    global_definitions: Mapping[str, Sequence[Mapping[str, Any]]],
    source_sha256: str,
) -> list[dict[str, Any]]:
    records = []
    for relocation in image.relocations:
        target_section = image.section_by_name[relocation["target_section"]]
        runtime = bool(target_section["flags"] & SHF_ALLOC)
        source_entity_id = None
        source_executable_entity_id = None
        source_binding = "non-runtime-metadata"
        target_entity_id = None
        target_image = None
        provenance = "non-runtime-metadata"
        if runtime:
            if image.elf_type != ET_REL:
                fail(
                    f"allocatable relocation address semantics are only modelled for "
                    f"ET_REL: {image.image_id}:{relocation['table']}"
                    f"[{relocation['index']}]"
                )
            if (
                target_section["flags"] & SHF_EXECINSTR
                and not target_section["flags"] & SHF_WRITE
            ):
                source_address = target_section["address"] + relocation["offset"]
                source_entity_id = find_owner(
                    intervals,
                    target_section["name"],
                    source_address,
                    source_address + 1,
                )
                source_executable_entity_id = source_entity_id
                source_binding = "function-owner"
            else:
                source_entity_id = state_regions.get(target_section["index"])
                if target_section["flags"] & SHF_EXECINSTR:
                    source_executable_entity_id = dual_use_views.get(
                        target_section["index"]
                    )
                    source_binding = "dual-use-raw-obligation"
                else:
                    source_binding = "state-owner"
            if source_entity_id is None:
                fail(
                    f"runtime relocation lacks a classified source owner: "
                    f"{image.image_id}:{relocation['table']}[{relocation['index']}]"
                )
            if (
                source_binding == "dual-use-raw-obligation"
                and source_executable_entity_id is None
            ):
                fail(
                    f"runtime relocation in writable executable state lacks its "
                    f"executable obligation: {image.image_id}:"
                    f"{relocation['table']}[{relocation['index']}]"
                )

            symbol_key = (relocation["symbol_table"], relocation["symbol_index"])
            target_entity_id = symbol_links.get(symbol_key)
            if target_entity_id is not None:
                target_image = image.image_id
                provenance = "local-entity"
            elif relocation["symbol_section_index"] == SHN_UNDEF:
                candidates = list(global_definitions.get(relocation["symbol"], []))
                strong = [value for value in candidates if value["bind"] == STB_GLOBAL]
                selected = strong if strong else candidates
                unique = {
                    (value["entity_id"], value["image"]): value for value in selected
                }
                if len(unique) != 1:
                    fail(
                        f"runtime relocation has unresolved or ambiguous external target "
                        f"{relocation['symbol']!r} in {image.image_id}: "
                        f"{len(unique)} candidates"
                    )
                target = next(iter(unique.values()))
                target_entity_id = target["entity_id"]
                target_image = target["image"]
                provenance = "cross-image-global"
            elif relocation["symbol_section_index"] < len(image.sections):
                if relocation["symbol_type"] != STT_SECTION:
                    fail(
                        f"defined relocation fallback requires an STT_SECTION target: "
                        f"{image.image_id}:{relocation['table']}"
                        f"[{relocation['index']}] type={relocation['symbol_type']}"
                    )
                symbol_section = image.sections[relocation["symbol_section_index"]]
                if relocation["addend_kind"] == "implicit":
                    fail(
                        f"runtime REL section target has an unmodelled implicit addend: "
                        f"{image.image_id}:{relocation['table']}[{relocation['index']}]"
                    )
                if (
                    not symbol_section["flags"] & SHF_EXECINSTR
                    or symbol_section["flags"] & SHF_WRITE
                ):
                    target_entity_id = state_regions.get(symbol_section["index"])
                else:
                    target_address = symbol_section["address"] + relocation["addend"]
                    target_entity_id = find_owner(
                        intervals,
                        symbol_section["name"],
                        target_address,
                        target_address + 1,
                    )
                target_image = image.image_id if target_entity_id is not None else None
                provenance = "local-section"
            elif relocation["symbol_section_index"] == SHN_ABS:
                fail(
                    f"runtime relocation to absolute symbol is not represented by an "
                    f"owned state entity: {image.image_id}:{relocation['table']}"
                    f"[{relocation['index']}] symbol={relocation['symbol']!r}"
                )
            if target_entity_id is None or target_image is None:
                weak = " weak-to-zero" if relocation["symbol_bind"] == STB_WEAK else ""
                fail(
                    f"runtime relocation lacks a classified{weak} target owner: "
                    f"{image.image_id}:{relocation['table']}[{relocation['index']}] "
                    f"symbol={relocation['symbol']!r}"
                )
        records.append(
            {
                "id": stable_id(
                    image.image_id,
                    "relocation",
                    relocation["table"],
                    relocation["index"],
                ),
                "image": image.image_id,
                "source_sha256": source_sha256,
                **relocation,
                "runtime": runtime,
                "source_entity_id": source_entity_id,
                "source_executable_entity_id": source_executable_entity_id,
                "source_binding": source_binding,
                "target_entity_id": target_entity_id,
                "target_image": target_image,
                "provenance": provenance,
            }
        )
    return records


def function_intervals(entities: Sequence[Mapping[str, Any]]) -> dict[str, tuple[list[int], list[Mapping[str, Any]]]]:
    by_section: dict[str, list[Mapping[str, Any]]] = defaultdict(list)
    for entity in entities:
        if entity["kind"] == "function" and entity["size"]:
            by_section[entity["section"]].append(entity)
    result = {}
    for section, values in by_section.items():
        ordered = sorted(values, key=lambda value: (value["address"], value["size"], value["id"]))
        result[section] = ([value["address"] for value in ordered], ordered)
    return result


def find_owner(
    intervals: Mapping[str, tuple[list[int], list[Mapping[str, Any]]]],
    section: str,
    start: int,
    end: int,
) -> str | None:
    if section not in intervals:
        return None
    starts, entities = intervals[section]
    index = bisect.bisect_right(starts, start)
    candidates = []
    for candidate in entities[max(0, index - 32) : index]:
        if candidate["address"] <= start and end <= candidate["address"] + candidate["size"]:
            candidates.append(candidate)
    if not candidates:
        return None
    return min(candidates, key=lambda value: (value["size"], value["id"]))["id"]


def write_root(
    roots: JsonLinesWriter,
    portals: JsonLinesWriter,
    root_id: str,
    image_id: str,
    source_sha256: str,
    entity_id: str | None,
    kinds: Sequence[str],
    binding: Mapping[str, Any],
    address: int | None = None,
) -> None:
    record: dict[str, Any] = {
        "id": root_id,
        "image": image_id,
        "source_sha256": source_sha256,
        "entity_id": entity_id,
        "kinds": sorted(set(kinds)),
        "candidate_kind": "inventory-root-candidate",
        "classification": dict(binding),
        "publication_eligible": False,
    }
    if address is not None:
        record["address"] = address
    roots.write(record)
    portals.write(
        {
            "root_id": root_id,
            "entity_id": entity_id,
            "dispatch": "inventory-candidate",
            "classification": dict(binding),
            "publication_eligible": False,
        }
    )


def emit_native_blocks(
    image: ElfImage,
    objdump: pathlib.Path,
    boundaries: Mapping[str, set[int]],
    intervals: Mapping[str, tuple[list[int], list[Mapping[str, Any]]]],
    entities: JsonLinesWriter,
    counts: Counter[str],
    source_sha256: str,
) -> dict[str, int]:
    executable = {section["name"]: section for section in image.executable_sections()}
    current: dict[str, Any] | None = None
    cursors = {name: section["address"] for name, section in executable.items()}
    decoded = Counter()

    def emit_gap(section: Mapping[str, Any], start: int, end: int) -> None:
        if end <= start:
            return
        raw = image.bytes_at(section, start, end - start)
        value = {
            "id": stable_id(image.image_id, "executable-gap", section["name"], start, end),
            "image": image.image_id,
            "source_sha256": source_sha256,
            "kind": "basic-block",
            "origin": "undecoded-executable-bytes",
            "section": section["name"],
            "address": start,
            "size": end - start,
            "sha256": sha256_bytes(raw),
            "instructions": 0,
            "function_id": find_owner(intervals, section["name"], start, end),
            "root_kinds": [],
            "classification": classification(
                image.machine, "basic-block", ["code.execute", "instruction.raw"],
                binary_only=True,
            ),
        }
        bind_entity_classification(value)
        entities.write(value)
        counts[value["classification"]["kind"]] += 1
        counts["basic-block"] += 1
        counts["raw-byte-block"] += 1

    def flush() -> None:
        nonlocal current
        if current is None:
            return
        section = executable[current["section"]]
        value = {
            "id": stable_id(
                image.image_id,
                "basic-block",
                current["section"],
                current["address"],
                current["end"],
            ),
            "image": image.image_id,
            "source_sha256": source_sha256,
            "kind": "basic-block",
            "origin": "objdump-decoded",
            "section": current["section"],
            "address": current["address"],
            "size": current["end"] - current["address"],
            "sha256": "sha256:" + current["digest"].hexdigest(),
            "instructions": current["instructions"],
            "function_id": find_owner(
                intervals, current["section"], current["address"], current["end"]
            ),
            "root_kinds": [],
            "classification": classification(
                image.machine, "basic-block", current["effects"]
            ),
        }
        bind_entity_classification(value)
        entities.write(value)
        counts[value["classification"]["kind"]] += 1
        counts["basic-block"] += 1
        current = None

    for kind, value in run_objdump(image, objdump):
        if kind != "instruction":
            continue
        section_name, address, raw, mnemonic, operands = value
        section = executable.get(section_name)
        if section is None:
            continue
        if current is not None and current["section"] != section_name:
            flush()
        cursor = cursors[section_name]
        if address < cursor:
            fail(f"overlapping disassembly at {address:x} in {image.image_id}:{section_name}")
        if address > cursor:
            flush()
            emit_gap(section, cursor, address)
        actual = image.bytes_at(section, address, len(raw))
        if actual != raw:
            fail(f"objdump bytes differ from ELF at {address:x} in {image.image_id}")
        if current is not None and address in boundaries[section_name] and address != current["address"]:
            flush()
        if current is None:
            current = {
                "section": section_name,
                "address": address,
                "end": address,
                "digest": hashlib.sha256(),
                "instructions": 0,
                "effects": set(),
            }
        current["digest"].update(raw)
        current["instructions"] += 1
        current["effects"].update(instruction_effects(mnemonic, operands))
        current["end"] = address + len(raw)
        cursors[section_name] = current["end"]
        decoded[section_name] += len(raw)
    flush()
    for section_name, section in executable.items():
        emit_gap(section, cursors[section_name], section["address"] + section["size"])
    return {
        "executable_bytes": sum(section["size"] for section in executable.values()),
        "decoded_bytes": sum(decoded.values()),
        "raw_bytes": sum(section["size"] for section in executable.values())
        - sum(decoded.values()),
    }


def emit_bpf_blocks(
    image: ElfImage,
    intervals: Mapping[str, tuple[list[int], list[Mapping[str, Any]]]],
    entities: JsonLinesWriter,
    counts: Counter[str],
    source_sha256: str,
) -> dict[str, int]:
    total_bytes = 0
    instructions = 0
    for section in image.executable_sections():
        raw = image.section_bytes(section)
        if len(raw) % 8:
            fail(f"BPF executable section is not instruction-aligned: {image.image_id}:{section['name']}")
        starts = {0}
        slot = 0
        while slot < len(raw) // 8:
            code, _registers, offset, _immediate = struct.unpack_from("<BBhi", raw, slot * 8)
            width = 2 if code == 0x18 else 1
            if slot + width > len(raw) // 8:
                fail(f"truncated BPF ldimm64 in {image.image_id}:{section['name']}")
            op_class = code & 0x07
            op = code & 0xF0
            if op_class in {0x05, 0x06}:
                if op not in {0x80, 0x90}:
                    target = slot + 1 + offset
                    if 0 <= target < len(raw) // 8:
                        starts.add(target)
                if slot + width < len(raw) // 8:
                    starts.add(slot + width)
            slot += width
            instructions += 1
        ordered = sorted(starts)
        ordered.append(len(raw) // 8)
        for start, end in zip(ordered, ordered[1:]):
            if end <= start:
                continue
            block = raw[start * 8 : end * 8]
            address = section["address"] + start * 8
            limit = section["address"] + end * 8
            value = {
                "id": stable_id(image.image_id, "basic-block", section["name"], address, limit),
                "image": image.image_id,
                "source_sha256": source_sha256,
                "kind": "basic-block",
                "origin": "bpf-bytecode-decoded",
                "section": section["name"],
                "address": address,
                "size": len(block),
                "sha256": sha256_bytes(block),
                "instructions": end - start,
                "function_id": find_owner(intervals, section["name"], address, limit),
                "root_kinds": [],
                "classification": classification(
                    image.machine, "basic-block", ["code.execute", "bpf.execute"]
                ),
            }
            bind_entity_classification(value)
            entities.write(value)
            counts["canonical-bpf"] += 1
            counts["basic-block"] += 1
        total_bytes += len(raw)
    return {"executable_bytes": total_bytes, "decoded_bytes": total_bytes, "raw_bytes": 0}


def orc_metadata(image: ElfImage, objtool: pathlib.Path | None) -> dict[str, Any]:
    ip = image.section_by_name.get(".orc_unwind_ip")
    unwind = image.section_by_name.get(".orc_unwind")
    if ip is None and unwind is None:
        return {"present": False, "records": 0}
    if ip is None or unwind is None or ip["size"] % 4 or not ip["size"]:
        fail(f"incomplete ORC metadata in {image.image_id}")
    records = ip["size"] // 4
    if unwind["size"] % records:
        fail(f"ORC row width mismatch in {image.image_id}")
    if objtool is None:
        fail(f"objtool is required for ORC-bearing image {image.image_id}")
    command = [str(objtool), "--dump=orc", str(image.path)]
    process = subprocess.Popen(
        command,
        env=controlled_environment(),
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
    )
    assert process.stdout is not None
    digest = hashlib.sha256()
    lines = 0
    for line in process.stdout:
        digest.update(line)
        if line.strip():
            lines += 1
    stderr = process.stderr.read() if process.stderr is not None else b""
    returncode = process.wait()
    if returncode:
        fail(f"objtool ORC dump failed for {image.image_id}: {stderr.decode(errors='replace').strip()}")
    if lines != records:
        fail(f"objtool ORC count mismatch for {image.image_id}: section={records}, dump={lines}")
    return {
        "present": True,
        "records": records,
        "row_bytes": unwind["size"] // records,
        "ip_sha256": sha256_bytes(image.section_bytes(ip)),
        "unwind_sha256": sha256_bytes(image.section_bytes(unwind)),
        "objtool_dump_sha256": "sha256:" + digest.hexdigest(),
    }


def initramfs_bpf_blobs(path: pathlib.Path) -> list[tuple[str, bytes]]:
    try:
        archive = gzip.open(path, "rb").read()
    except (OSError, EOFError) as exc:
        raise WholeImageError(f"cannot read initramfs {path}: {exc}") from exc
    offset = 0
    blobs: dict[str, bytes] = {}
    trailer = False
    while offset < len(archive):
        if len(archive) - offset < 110:
            if any(archive[offset:]):
                fail("truncated initramfs cpio header")
            break
        header = archive[offset : offset + 110]
        if header[:6] not in {b"070701", b"070702"}:
            if any(archive[offset:]):
                fail("initramfs is not a newc archive")
            break
        try:
            fields = [
                int(header[6 + index * 8 : 14 + index * 8], 16)
                for index in range(13)
            ]
        except ValueError as exc:
            raise WholeImageError("malformed initramfs cpio header") from exc
        data_size = fields[6]
        name_size = fields[11]
        offset += 110
        if name_size <= 0 or name_size > len(archive) - offset:
            fail("invalid initramfs cpio name size")
        raw_name = archive[offset : offset + name_size]
        if raw_name[-1:] != b"\0":
            fail("unterminated initramfs cpio name")
        try:
            name = raw_name[:-1].decode("utf-8")
        except UnicodeDecodeError as exc:
            raise WholeImageError("non-UTF-8 initramfs cpio name") from exc
        if name.startswith("/") or ".." in pathlib.PurePosixPath(name).parts:
            fail(f"unsafe initramfs cpio path {name!r}")
        offset = (offset + name_size + 3) & ~3
        if data_size > len(archive) - offset:
            fail("truncated initramfs cpio data")
        data = archive[offset : offset + data_size]
        offset = (offset + data_size + 3) & ~3
        if name == "TRAILER!!!":
            trailer = True
            break
        if name.endswith(".bpf.o"):
            if not name or name in blobs:
                fail(f"duplicate initramfs BPF ELF {name!r}")
            blobs[name] = data
    if not trailer or not blobs:
        fail("initramfs lacks a cpio trailer or BPF ELF members")
    return sorted(blobs.items(), key=lambda item: os.fsencode(item[0]))


def image_inputs(
    vmlinux: pathlib.Path,
    modules_dir: pathlib.Path | None,
    bpf_dir: pathlib.Path | None,
    initramfs: pathlib.Path | None = None,
    input_stage: pathlib.Path | None = None,
) -> list[tuple[str, pathlib.Path]]:
    result = [("vmlinux", vmlinux)]
    if modules_dir is not None:
        if not modules_dir.is_dir():
            fail(f"modules directory does not exist: {modules_dir}")
        for module in sorted(modules_dir.rglob("*.ko"), key=lambda path: os.fsencode(path.relative_to(modules_dir))):
            result.append(("module/" + module.relative_to(modules_dir).as_posix(), module))
    if bpf_dir is not None and initramfs is not None:
        fail("BPF directory and initramfs inputs are mutually exclusive")
    if bpf_dir is not None:
        if not bpf_dir.is_dir():
            fail(f"BPF directory does not exist: {bpf_dir}")
        bpf_objects = sorted(
            bpf_dir.rglob("*.bpf.o"),
            key=lambda path: os.fsencode(path.relative_to(bpf_dir)),
        )
        if not bpf_objects:
            fail(f"BPF directory contains no canonical ELF inputs: {bpf_dir}")
        for bpf_object in bpf_objects:
            result.append(("bpf/" + bpf_object.relative_to(bpf_dir).as_posix(), bpf_object))
    if initramfs is not None:
        if input_stage is None:
            fail("initramfs inventory requires an owner temporary directory")
        for index, (member, data) in enumerate(initramfs_bpf_blobs(initramfs)):
            materialized = input_stage / f"{index:08d}.bpf.o"
            materialized.write_bytes(data)
            result.append(("initramfs/" + member, materialized))
    return result


def artifact_record(path: pathlib.Path, records: int) -> dict[str, Any]:
    return {"file": path.name, "sha256": sha256_file(path), "records": records, "bytes": path.stat().st_size}


def source_state_component_binding(
    manifest_path: pathlib.Path,
    manifest: Mapping[str, Any],
    vmlinux_sha256: str,
) -> tuple[str, dict[str, Any], dict[str, Any]]:
    package = manifest_path.parent
    artifacts = manifest.get("artifacts")
    inputs = manifest.get("inputs")
    state = manifest.get("state_schema")
    required = {
        "classifications.ndjson", "contract.json", "source.native.ll",
        "source-state.bpf.o", "state-arena.bin",
    }
    if (
        manifest.get("artifact_kind") != "ebpfos-source-state-component-package"
        or manifest.get("format_version") != 2
        or not isinstance(manifest.get("component_id"), str)
        or not manifest["component_id"]
        or not isinstance(artifacts, dict)
        or not required <= set(artifacts)
        or not isinstance(inputs, dict)
        or inputs.get("kernel_vmlinux_sha256") != vmlinux_sha256
        or not isinstance(state, dict)
        or not re.fullmatch(r"sha256:[0-9a-f]{64}", str(inputs.get("source_sha256")))
        or not isinstance(state.get("global"), str)
        or not state["global"]
        or not re.fullmatch(r"sha256:[0-9a-f]{64}", str(state.get("schema_sha256")))
    ):
        fail(f"source-state package identity is incompatible: {manifest_path}")
    for name, record in artifacts.items():
        path = package / name
        if (
            not isinstance(name, str)
            or pathlib.PurePath(name).name != name
            or not isinstance(record, dict)
            or set(record) != {"sha256", "bytes"}
            or not path.is_file()
            or path.is_symlink()
            or record["sha256"] != sha256_file(path)
            or record["bytes"] != path.stat().st_size
        ):
            fail(f"source-state artifact identity mismatch: {path}")
    contract_path = package / "contract.json"
    contract = load_json(contract_path)
    if (
        contract_path.read_bytes() != canonical_bytes(contract)
        or contract.get("artifact_kind") != "ebpfos-generated-component-contract"
        or contract.get("component_id") != manifest["component_id"]
        or contract.get("implementation") != "canonical-bpf"
        or contract.get("state_schema") != [state]
        or not isinstance(contract.get("capabilities"), list)
        or not isinstance(contract.get("effects"), list)
        or any(not isinstance(item, str) or not item
               for item in contract.get("capabilities", []) + contract.get("effects", []))
    ):
        fail(f"source-state contract is malformed: {contract_path}")
    arena = (package / "state-arena.bin").read_bytes()
    native = inputs.get("inventory_entity")
    if (
        not arena
        or state.get("initializer_sha256") != sha256_bytes(arena)
        or not isinstance(native, dict)
        or native.get("source_image_sha256") != vmlinux_sha256
        or native.get("entity_sha256") != sha256_bytes(arena)
        or not re.fullmatch(r"sha256:[0-9a-f]{64}", str(native.get("entity_id")))
        or not isinstance(native.get("address"), int)
        or native.get("size") != len(arena)
    ):
        fail(f"source-state arena/native identity differs: {manifest_path}")
    try:
        lines = (package / "classifications.ndjson").read_text(
            encoding="ascii"
        ).splitlines(keepends=True)
        classification = json.loads(lines[0]) if len(lines) == 1 else None
    except (OSError, UnicodeError, json.JSONDecodeError) as exc:
        raise WholeImageError(
            f"cannot read source-state classification {manifest_path}: {exc}"
        ) from exc
    if len(lines) != 1:
        fail(f"source-state package must classify one exact state entity: {manifest_path}")
    if (
        not isinstance(classification, dict)
        or canonical_bytes(classification).decode("ascii") != lines[0]
        or classification.get("kind") != "state"
        or classification.get("classification") != "canonical-bpf"
        or classification.get("entity_id") != native["entity_id"]
        or classification.get("entity_sha256") != native["entity_sha256"]
        or classification.get("source_image_sha256") != vmlinux_sha256
        or classification.get("state_schema_sha256") != state.get("schema_sha256")
        or classification.get("lowering") != "source-llvm-typed-readonly-arena-v1"
        or not re.fullmatch(r"sha256:[0-9a-f]{64}", str(classification.get("ir_sha256")))
    ):
        fail(f"source-state classification differs from exact state: {manifest_path}")
    package_sha256 = sha256_file(manifest_path)
    provenance = {
        "component_id": manifest["component_id"],
        "manifest_sha256": package_sha256,
        "source_sha256": inputs["source_sha256"],
        "source_ir_sha256": artifacts["source.native.ll"]["sha256"],
        "state_ir_sha256": classification["ir_sha256"],
        "bpf_object_sha256": artifacts["source-state.bpf.o"]["sha256"],
        "contract_sha256": artifacts["contract.json"]["sha256"],
        "state_schema_sha256": state["schema_sha256"],
        "state_arena_sha256": artifacts["state-arena.bin"]["sha256"],
        "native_entity_sha256": native["entity_sha256"],
        "native_address": native["address"],
        "native_size": native["size"],
    }
    binding = {
        "name": state["global"],
        "entity_kind": "state",
        "lowering": classification["lowering"],
        "proof_status": "verifier-admission-and-state-migration-required",
        "classification_source": "source-state-package-v2",
        "provenance": provenance,
        "capabilities": sorted(set(contract["capabilities"])),
        "effects": sorted(set(contract["effects"])),
    }
    input_record = {
        "component_id": manifest["component_id"],
        "manifest_sha256": package_sha256,
        "entity_ids": [native["entity_id"]],
    }
    return native["entity_id"], binding, input_record


def source_component_bindings(
    packages: Sequence[str], vmlinux_sha256: str
) -> tuple[dict[str, dict[str, Any]], list[dict[str, Any]]]:
    bindings: dict[str, dict[str, Any]] = {}
    inputs = []
    for value in packages:
        supplied = pathlib.Path(value)
        if supplied.is_symlink():
            fail(f"source-component package may not be a symlink: {supplied}")
        package = supplied.resolve()
        if package.is_dir():
            candidates = [
                path for path in (
                    package / "source-component.manifest.json",
                    package / "source-state.manifest.json",
                ) if path.is_file() and not path.is_symlink()
            ]
            if len(candidates) != 1:
                fail(f"source package must contain one recognized manifest: {package}")
            manifest_path = candidates[0]
        else:
            manifest_path = package
        package = manifest_path.parent
        if not manifest_path.is_file() or manifest_path.is_symlink():
            fail(f"source-component manifest must be a regular file: {manifest_path}")
        manifest = load_json(manifest_path)
        if manifest_path.read_bytes() != canonical_bytes(manifest):
            fail(f"source-component manifest is not canonical: {manifest_path}")
        if manifest.get("artifact_kind") == "ebpfos-source-state-component-package":
            entity_id, binding, input_record = source_state_component_binding(
                manifest_path, manifest, vmlinux_sha256
            )
            if entity_id in bindings:
                fail(f"multiple source components bind whole-image entity {entity_id}")
            bindings[entity_id] = binding
            inputs.append(input_record)
            continue
        artifacts = manifest.get("artifacts")
        required_artifacts = {
            "source.ll",
            "linked.ll",
            "source-component.bpf.o",
            "contract.json",
            "classifications.ndjson",
        }
        component_inputs = manifest.get("inputs")
        if (
            manifest.get("artifact_kind") != "ebpfos-source-component-package"
            or manifest.get("format_version") != 1
            or not isinstance(manifest.get("component_id"), str)
            or not manifest["component_id"]
            or not isinstance(artifacts, dict)
            or not required_artifacts <= set(artifacts)
            or not isinstance(component_inputs, dict)
            or component_inputs.get("kernel_vmlinux_sha256") != vmlinux_sha256
        ):
            fail(f"source-component package identity is incompatible: {manifest_path}")
        for name, record in artifacts.items():
            if not isinstance(name, str) or pathlib.PurePath(name).name != name:
                fail(f"source-component artifact name escapes its package: {name!r}")
            path = package / name
            if (
                not isinstance(record, dict)
                or set(record) != {"sha256", "bytes"}
                or not path.is_file()
                or path.is_symlink()
                or record["sha256"] != sha256_file(path)
                or record["bytes"] != path.stat().st_size
            ):
                fail(f"source-component artifact identity mismatch: {path}")

        contract_path = package / "contract.json"
        contract = load_json(contract_path)
        exports = contract.get("exports")
        if (
            contract_path.read_bytes() != canonical_bytes(contract)
            or contract.get("artifact_kind") != "ebpfos-generated-component-contract"
            or contract.get("component_id") != manifest["component_id"]
            or contract.get("implementation") != "canonical-bpf"
            or not isinstance(exports, list)
            or not isinstance(contract.get("capabilities"), list)
            or not isinstance(contract.get("effects"), list)
        ):
            fail(f"source-component contract is malformed: {contract_path}")
        export_names = {
            item.get("name") for item in exports if isinstance(item, dict)
        }
        if None in export_names or len(export_names) != len(exports):
            fail(f"source-component exports are malformed or duplicate: {contract_path}")

        functions: dict[str, dict[str, Any]] = {}
        classifications_path = package / "classifications.ndjson"
        try:
            with classifications_path.open("r", encoding="ascii") as source:
                for number, line in enumerate(source, 1):
                    record = json.loads(line)
                    if (
                        not isinstance(record, dict)
                        or canonical_bytes(record).decode("ascii") != line
                    ):
                        fail(
                            f"non-canonical source classification at "
                            f"{classifications_path}:{number}"
                        )
                    if record.get("kind") != "function":
                        continue
                    name = record.get("name")
                    if (
                        not isinstance(name, str)
                        or not name
                        or name in functions
                        or record.get("classification") != "canonical-bpf"
                        or record.get("source_sha256")
                        != component_inputs.get("source_sha256")
                        or record.get("object_sha256")
                        != artifacts["source-component.bpf.o"]["sha256"]
                        or not re.fullmatch(
                            r"sha256:[0-9a-f]{64}", str(record.get("ir_sha256"))
                        )
                    ):
                        fail(f"invalid source function classification for {name!r}")
                    functions[name] = record
        except (OSError, UnicodeError, json.JSONDecodeError) as exc:
            raise WholeImageError(
                f"cannot read source classifications {classifications_path}: {exc}"
            ) from exc

        reconciliation = manifest.get("whole_image_reconciliation")
        if not isinstance(reconciliation, dict) or not reconciliation:
            fail(f"source-component package has no whole-image reconciliation")
        package_sha256 = sha256_file(manifest_path)
        entity_ids = []
        for name, native in sorted(reconciliation.items()):
            function = functions.get(name)
            if (
                name not in export_names
                or function is None
                or not isinstance(native, dict)
                or not re.fullmatch(
                    r"sha256:[0-9a-f]{64}", str(native.get("entity_id"))
                )
                or not re.fullmatch(
                    r"sha256:[0-9a-f]{64}", str(native.get("entity_sha256"))
                )
                or native.get("source_image_sha256") != vmlinux_sha256
                or not isinstance(native.get("address"), int)
                or not isinstance(native.get("size"), int)
                or native["size"] <= 0
            ):
                fail(f"invalid source/native reconciliation for {name!r}")
            entity_id = native["entity_id"]
            if entity_id in bindings:
                fail(f"multiple source components bind whole-image entity {entity_id}")
            provenance = {
                "component_id": manifest["component_id"],
                "manifest_sha256": package_sha256,
                "source_sha256": component_inputs["source_sha256"],
                "source_ir_sha256": artifacts["source.ll"]["sha256"],
                "linked_ir_sha256": artifacts["linked.ll"]["sha256"],
                "function_ir_sha256": function["ir_sha256"],
                "bpf_object_sha256": artifacts["source-component.bpf.o"]["sha256"],
                "contract_sha256": artifacts["contract.json"]["sha256"],
                "native_entity_sha256": native["entity_sha256"],
                "native_address": native["address"],
                "native_size": native["size"],
            }
            bindings[entity_id] = {
                "name": name,
                "entity_kind": "function",
                "lowering": "source-llvm-to-canonical-bpf",
                "proof_status": "verifier-admission-required",
                "classification_source": "source-component-package-v1",
                "provenance": provenance,
                "capabilities": sorted(set(contract["capabilities"])),
                "effects": sorted(set(contract["effects"])),
            }
            entity_ids.append(entity_id)
        inputs.append(
            {
                "component_id": manifest["component_id"],
                "manifest_sha256": package_sha256,
                "entity_ids": sorted(entity_ids),
            }
        )
    return bindings, sorted(inputs, key=lambda item: item["manifest_sha256"])


def koperation_bindings(args: argparse.Namespace) -> tuple[
    dict[str, dict[str, Any]], list[dict[str, Any]]
]:
    names = (
        "koperation_generator",
        "koperation_spec",
        "koperation_certificate",
        "koperation_assembly",
    )
    supplied = [getattr(args, name, None) for name in names]
    if not any(supplied):
        return {}, []
    if not all(supplied):
        fail("explicit KOperation binding requires generator, spec, certificate, and assembly")
    paths = {}
    for name, value in zip(names, supplied):
        supplied_path = pathlib.Path(value)
        path = supplied_path.resolve()
        if supplied_path.is_symlink() or not path.is_file():
            fail(f"KOperation {name} must be a regular non-symlink file: {path}")
        paths[name] = path

    temporary = pathlib.Path(tempfile.mkdtemp(prefix="ebpfos-koperation-replay."))
    try:
        command = [
            sys.executable,
            str(paths["koperation_generator"]),
            "--spec", str(paths["koperation_spec"]),
            "--header", str(temporary / "generated.h"),
            "--assembly", str(temporary / "generated.S"),
            "--certificate", str(temporary / "certificate.json"),
            "--userspace-header", str(temporary / "commitments.h"),
        ]
        process = subprocess.run(
            command,
            env=controlled_environment(),
            capture_output=True,
            text=True,
            check=False,
        )
        if process.returncode:
            fail(f"KOperation generator replay failed: {process.stderr.strip()}")
        for name, generated in (
            ("koperation_certificate", temporary / "certificate.json"),
            ("koperation_assembly", temporary / "generated.S"),
        ):
            if generated.read_bytes() != paths[name].read_bytes():
                fail(f"KOperation {name} differs from exact declarative replay")
    finally:
        shutil.rmtree(temporary, ignore_errors=True)

    certificate = load_json(paths["koperation_certificate"])
    operations = certificate.get("operations")
    if (
        certificate.get("format_version") != 1
        or certificate.get("architecture") != "x86_64"
        or certificate.get("execution_proof_complete") is not False
        or certificate.get("native_fallbacks") != 0
        or not isinstance(operations, list)
        or not operations
    ):
        fail("KOperation certificate envelope is incompatible")

    bodies: dict[str, bytes] = {}
    current: str | None = None
    body = bytearray()
    for line in paths["koperation_assembly"].read_text(encoding="ascii").splitlines():
        start = re.fullmatch(r"SYM_FUNC_START\(([A-Za-z0-9_]+)\)", line)
        if start:
            if current is not None:
                fail("nested KOperation generated function")
            current = start.group(1)
            body = bytearray()
            continue
        if current is None:
            continue
        if line == f".L{current}_body_end:":
            if current in bodies or not body:
                fail(f"duplicate or empty KOperation native body {current}")
            bodies[current] = bytes(body)
            current = None
            continue
        byte_line = re.fullmatch(r"\s*\.byte\s+(.+)", line)
        if byte_line:
            try:
                body.extend(int(item.strip(), 0) for item in byte_line.group(1).split(","))
            except ValueError as exc:
                raise WholeImageError("invalid generated KOperation byte sequence") from exc
    if current is not None:
        fail(f"unterminated KOperation native body {current}")

    bindings: dict[str, dict[str, Any]] = {}
    operation_inputs = []
    ids = set()
    operation_names = set()
    for operation in operations:
        if not isinstance(operation, dict):
            fail("KOperation certificate contains a non-object operation")
        operation_id = operation.get("id")
        name = operation.get("name")
        symbol_name = "ebpfos_koperation_native_" + "".join(
            character if character.isalnum() else "_" for character in str(name)
        )
        native = bodies.get(symbol_name)
        equivalence = operation.get("equivalence_obligation")
        if (
            not isinstance(operation_id, int)
            or operation_id <= 0
            or operation_id in ids
            or not isinstance(name, str)
            or not name
            or name in operation_names
            or not isinstance(native, bytes)
            or operation.get("native_body_size") != len(native)
            or operation.get("native_bytes_sha256")
            != hashlib.sha256(native).hexdigest()
            or not isinstance(equivalence, dict)
            or operation.get("equivalence_sha256")
            != hashlib.sha256(canonical_bytes(equivalence)).hexdigest()
            or operation.get("native_source") != "generated-from-native-ir"
            or operation.get("generator_proof_status") != "bound-unproved"
            or operation.get("verifier_admission") != "runtime-required"
            or operation.get("execution_proof_complete") is not False
            or any(
                not re.fullmatch(r"[0-9a-f]{64}", str(operation.get(field)))
                for field in (
                    "semantic_sha256",
                    "proof_template_sha256",
                    "native_bytes_sha256",
                    "equivalence_sha256",
                )
            )
            or not isinstance(operation.get("effects"), list)
            or not all(isinstance(item, str) and item for item in operation["effects"])
            or operation["effects"] != sorted(set(operation["effects"]))
            or not isinstance(operation.get("capabilities"), list)
            or not all(
                isinstance(item, str) and item for item in operation["capabilities"]
            )
            or operation["capabilities"] != sorted(set(operation["capabilities"]))
        ):
            fail(f"KOperation certificate operation is malformed: {name!r}")
        ids.add(operation_id)
        operation_names.add(name)
        provenance = {
            "operation_id": operation_id,
            "operation_name": name,
            "native_symbol": symbol_name,
            "semantic_sha256": "sha256:" + operation["semantic_sha256"],
            "proof_template_sha256": "sha256:" + operation["proof_template_sha256"],
            "native_bytes_sha256": "sha256:" + operation["native_bytes_sha256"],
            "equivalence_sha256": "sha256:" + operation["equivalence_sha256"],
            "native_body_size": len(native),
        }
        bindings[symbol_name] = {
            "provenance": provenance,
            "native": native,
            "effects": operation["effects"],
            "capabilities": operation["capabilities"],
        }
        operation_inputs.append(provenance)
    if set(bodies) != set(bindings):
        fail("generated KOperation native functions differ from certificate operations")
    return bindings, [{
        "generator_sha256": sha256_file(paths["koperation_generator"]),
        "spec_sha256": sha256_file(paths["koperation_spec"]),
        "certificate_sha256": sha256_file(paths["koperation_certificate"]),
        "assembly_sha256": sha256_file(paths["koperation_assembly"]),
        "operations": sorted(operation_inputs, key=lambda item: item["operation_id"]),
    }]


def apply_source_binding(
    entity: dict[str, Any], source: Mapping[str, Any]
) -> None:
    provenance = source["provenance"]
    if (
        entity["image"] != "vmlinux"
        or entity["kind"] != source["entity_kind"]
        or entity["sha256"] != provenance["native_entity_sha256"]
        or entity["address"] != provenance["native_address"]
        or entity["size"] != provenance["native_size"]
    ):
        fail(f"source-component binding differs from exact entity {entity['id']}")
    entity["classification"] = bind_classification(
        {
            "kind": "canonical-bpf",
            "lowering": source["lowering"],
            "proof_status": source["proof_status"],
            "classification_source": source["classification_source"],
            "effects": source["effects"],
            "capabilities": source["capabilities"],
            "provenance": provenance,
        },
        entity,
    )


def bind_koperation_classification(
    entity: dict[str, Any], binding: Mapping[str, Any]
) -> None:
    provenance = binding["provenance"]
    entity["classification"] = bind_classification(
        {
            "kind": "koperation",
            "lowering": "declarative-koperation-derived-cache",
            "proof_status": "runtime-equivalence-and-verifier-admission-required",
            "classification_source": "explicit-koperation-certificate-v1",
            "effects": binding["effects"],
            "capabilities": binding["capabilities"],
            "provenance": provenance,
        },
        entity,
    )


def apply_koperation_binding(
    entity: dict[str, Any], binding: Mapping[str, Any], image: ElfImage
) -> None:
    provenance = binding["provenance"]
    if (
        image.image_id != "vmlinux"
        or entity["image"] != "vmlinux"
        or entity["kind"] != "function"
        or provenance["native_symbol"] not in entity.get("aliases", [])
        or entity["size"] < provenance["native_body_size"]
    ):
        fail(f"KOperation binding differs from exact entity {entity['id']}")
    section = image.section_by_name.get(entity["section"])
    if section is None:
        fail(f"KOperation entity has no executable section {entity['id']}")
    native = image.bytes_at(section, entity["address"], provenance["native_body_size"])
    if native != binding["native"]:
        fail(f"KOperation native bytes differ from exact entity {entity['id']}")
    bind_koperation_classification(entity, binding)


def generate(args: argparse.Namespace) -> dict[str, Any]:
    vmlinux = pathlib.Path(args.vmlinux).resolve()
    modules_dir = pathlib.Path(args.modules_dir).resolve() if args.modules_dir else None
    bpf_dir = pathlib.Path(args.bpf_dir).resolve() if args.bpf_dir else None
    initramfs = pathlib.Path(args.initramfs).resolve() if args.initramfs else None
    output = pathlib.Path(args.output).resolve()
    objdump = executable(pathlib.Path(args.objdump), "objdump")
    objtool = executable(pathlib.Path(args.objtool), "objtool") if args.objtool else None
    if output.exists():
        fail(f"output already exists: {output}")
    if not output.parent.is_dir():
        fail(f"output parent does not exist: {output.parent}")
    input_stage = pathlib.Path(
        tempfile.mkdtemp(prefix=".whole-image-inputs.", dir=output.parent)
    )
    stage: pathlib.Path | None = None
    writers: dict[str, JsonLinesWriter] = {}
    try:
        inputs = image_inputs(vmlinux, modules_dir, bpf_dir, initramfs, input_stage)
        if len({image_id for image_id, _path in inputs}) != len(inputs):
            fail("duplicate image identity")
        vmlinux_sha256 = sha256_file(vmlinux)
        source_bindings, source_inputs = source_component_bindings(
            args.source_component, vmlinux_sha256
        )
        consumed_source_bindings: set[str] = set()
        kop_bindings, kop_inputs = koperation_bindings(args)
        kop_symbol_set = set(kop_bindings)
        consumed_kop_bindings: set[str] = set()
        global_definitions = global_symbol_definitions(inputs)
        stage = pathlib.Path(tempfile.mkdtemp(prefix=".whole-image.", dir=output.parent))
        writers = {
            name: JsonLinesWriter(stage / name)
            for name in ("entities.ndjson", "symbols.ndjson", "btf.ndjson", "relocations.ndjson", "roots.ndjson", "portal-roots.ndjson")
        }
        counts: Counter[str] = Counter()
        input_records = []
        entry_roots = []
        for image_id, path in inputs:
            with ElfImage(path, image_id) as image:
                source_sha256 = sha256_file(path)
                if image_id == "vmlinux" and image.machine != EM_X86_64:
                    fail("vmlinux must be an x86_64 ELF image")
                btf, btf_summary = btf_records(image)
                if image_id == "vmlinux" and not btf_summary["present"]:
                    fail("vmlinux lacks BTF; whole-image enumeration would be incomplete")
                for record in btf:
                    writers["btf.ndjson"].write(
                        {"image": image_id, "source_sha256": source_sha256, **record}
                    )
                state_entities, state_regions, state_summary = state_region_entities(
                    image, source_sha256
                )
                dual_use_views, dual_use_view_ids, executable_summary = (
                    dual_use_executable_views(
                        image, state_regions, source_sha256
                    )
                )
                grouped, allocated_symbols, symbol_links = group_entities(
                    image, btf, source_sha256, state_regions
                )
                for entity in [*state_entities, *grouped, *dual_use_views]:
                    source_binding = source_bindings.get(entity["id"])
                    kop_symbols = sorted(
                        set(entity.get("aliases", [])) & kop_symbol_set
                    )
                    if source_binding is not None and kop_symbols:
                        fail(f"entity has both source and KOperation bindings {entity['id']}")
                    if len(kop_symbols) > 1:
                        fail(f"entity has multiple KOperation bindings {entity['id']}")
                    if source_binding is not None:
                        apply_source_binding(entity, source_binding)
                        consumed_source_bindings.add(entity["id"])
                    elif kop_symbols:
                        symbol_name = kop_symbols[0]
                        apply_koperation_binding(entity, kop_bindings[symbol_name], image)
                        consumed_kop_bindings.add(symbol_name)
                    writers["entities.ndjson"].write(entity)
                    counts[entity["classification"]["kind"]] += 1
                    counts[entity["kind"]] += 1
                    if entity.get("origin") == "allocatable-state-section":
                        counts["state-regions"] += 1
                        counts["state-bytes"] += entity["size"]
                        if entity["writable"]:
                            counts["writable-state-regions"] += 1
                            counts["writable-state-bytes"] += entity["size"]
                    elif entity.get("origin") == "dual-use-writable-executable-section":
                        counts["dual-use-executable-views"] += 1
                        counts["dual-use-executable-bytes"] += entity["size"]
                        counts["raw-byte-block"] += 1
                    if entity["root_kinds"]:
                        root_id = stable_id("root", entity["id"])
                        write_root(
                            writers["roots.ndjson"],
                            writers["portal-roots.ndjson"],
                            root_id,
                            image_id,
                            source_sha256,
                            entity["id"],
                            entity["root_kinds"],
                            entity["classification"],
                        )
                        counts["roots"] += 1
                entity_classifications = {
                    entity["id"]: entity["classification"]
                    for entity in [*state_entities, *grouped, *dual_use_views]
                }
                for symbol in allocated_symbols:
                    section = image.sections[symbol["section_index"]]
                    entity_id = symbol_links.get((symbol["table"], symbol["index"]))
                    if entity_id in entity_classifications:
                        symbol_class = entity_classifications[entity_id]
                    elif section["flags"] & SHF_EXECINSTR and not section["flags"] & SHF_WRITE:
                        symbol_class = classification(image.machine, "function", ["code.execute"])
                    else:
                        symbol_class = classification(
                            image.machine,
                            "state",
                            state_effects(
                                bool(section["flags"] & SHF_WRITE),
                                bool(section["flags"] & SHF_EXECINSTR),
                            ),
                        )
                    writers["symbols.ndjson"].write(
                        {
                            "id": stable_id(image_id, "symbol", symbol["table"], symbol["index"]),
                            "image": image_id,
                            "source_sha256": source_sha256,
                            "name": symbol["name"],
                            "bind": symbol["bind"],
                            "type": symbol["type"],
                            "section": section["name"],
                            "address": symbol["address"],
                            "size": symbol["size"],
                            "entity_id": entity_id,
                            "classification": symbol_class["kind"],
                        }
                    )
                intervals = function_intervals(grouped)
                relocations = bind_relocations(
                    image,
                    intervals,
                    symbol_links,
                    state_regions,
                    dual_use_view_ids,
                    global_definitions,
                    source_sha256,
                )
                for relocation in relocations:
                    writers["relocations.ndjson"].write(relocation)
                    if relocation["runtime"]:
                        counts["runtime-relocations"] += 1
                if image.machine == EM_X86_64:
                    boundaries = native_boundaries(image, objdump)
                    code_summary = emit_native_blocks(
                        image,
                        objdump,
                        boundaries,
                        intervals,
                        writers["entities.ndjson"],
                        counts,
                        source_sha256,
                    )
                else:
                    code_summary = emit_bpf_blocks(
                        image,
                        intervals,
                        writers["entities.ndjson"],
                        counts,
                        source_sha256,
                    )
                orc = orc_metadata(image, objtool if image.machine == EM_X86_64 else None)
                entry_record = None
                if image.entry:
                    root_id = stable_id("root", image_id, "elf-entry", image.entry)
                    root_subject = {
                        "id": root_id,
                        "image": image_id,
                        "source_sha256": source_sha256,
                        "kind": "entry-root-candidate",
                        "section": None,
                        "address": image.entry,
                        "size": None,
                        "sha256": None,
                    }
                    binding = bind_classification(
                        classification(
                            image.machine,
                            "function",
                            ["code.execute", "control.transfer"],
                            binary_only=image.machine == EM_X86_64,
                        ),
                        root_subject,
                    )
                    write_root(
                        writers["roots.ndjson"],
                        writers["portal-roots.ndjson"],
                        root_id,
                        image_id,
                        source_sha256,
                        None,
                        ["elf-entry"],
                        binding,
                        image.entry,
                    )
                    entry_record = root_id
                    entry_roots.append(root_id)
                    counts["roots"] += 1
                input_records.append(
                    {
                        "id": image_id,
                        "file": (
                            image_id.removeprefix("initramfs/")
                            if image_id.startswith("initramfs/")
                            else path.name
                        ),
                        "sha256": source_sha256,
                        "bytes": path.stat().st_size,
                        "elf_type": image.elf_type,
                        "machine": "x86_64" if image.machine == EM_X86_64 else "EM_BPF",
                        "entry": image.entry,
                        "entry_root_candidate": entry_record,
                        "sections": len(image.sections),
                        "alloc_symbols": len(allocated_symbols),
                        "relocations": len(image.relocations),
                        "runtime_relocations": sum(
                            relocation["runtime"] for relocation in relocations
                        ),
                        "btf": btf_summary,
                        "orc": orc,
                        "code": code_summary,
                        "executable": executable_summary,
                        "state": state_summary,
                    }
                )
        missing_source_bindings = sorted(
            set(source_bindings) - consumed_source_bindings
        )
        if missing_source_bindings:
            fail(
                "source-component bindings do not resolve exact whole-image entities: "
                f"{missing_source_bindings}"
            )
        missing_kop_bindings = sorted(set(kop_bindings) - consumed_kop_bindings)
        if missing_kop_bindings:
            fail(
                "KOperation bindings do not resolve exact whole-image entities: "
                f"{missing_kop_bindings}"
            )
        artifact_records = {}
        for name, writer in writers.items():
            artifact_records[name] = writer.close()
        writers.clear()
        total = sum(
            counts[name]
            for name in (
                "canonical-bpf",
                "koperation",
                "source-recompile-required",
                "binary-only-unresolved",
            )
        )
        if not input_records or not counts["function"] or not counts["basic-block"] or not counts["state"] or not counts["roots"]:
            fail("whole-image input produced an empty function/basic-block/state/root class")
        manifest = {
            "format_version": FORMAT_VERSION,
            "artifact_kind": "ebpfos-whole-image-inventory",
            "coverage_schema": "source-first-provenance-v3",
            "classification_complete": not (
                counts["source-recompile-required"]
                or counts["binary-only-unresolved"]
            ),
            "state_byte_coverage_complete": True,
            "runtime_relocation_entity_binding_complete": True,
            "execution_proof_complete": False,
            "terminal_zero_donor_certificate": False,
            "publication_ready": False,
            "runtime_generated_roots_only": False,
            "classification_inputs": {
                "source_components": source_inputs,
                "explicit_koperations": kop_inputs,
            },
            "inputs": input_records,
            "runtime_archive": (
                {
                    "file": initramfs.name,
                    "sha256": sha256_file(initramfs),
                    "bpf_elf_members": sum(
                        record["id"].startswith("initramfs/")
                        for record in input_records
                    ),
                }
                if initramfs is not None
                else None
            ),
            "module_inputs": {
                "requested": modules_dir is not None,
                "objects": sum(record["id"].startswith("module/") for record in input_records),
                "set_sha256": sha256_bytes(
                    canonical_bytes(
                        {
                            record["id"]: record["sha256"]
                            for record in input_records
                            if record["id"].startswith("module/")
                        }
                    )
                ),
            },
            "tools": {
                "objdump": {"file": objdump.name, "sha256": sha256_file(objdump)},
                "objtool": (
                    {"file": objtool.name, "sha256": sha256_file(objtool)} if objtool else None
                ),
            },
            "artifacts": artifact_records,
            "entry_root_candidates": sorted(entry_roots),
            "counts": {
                "total": total,
                "canonical_bpf": counts["canonical-bpf"],
                "koperation_explicit": counts["koperation"],
                "source_unresolved": counts["source-recompile-required"],
                "binary_only_unresolved": counts["binary-only-unresolved"],
                "required_unproved": total,
                "unknown": 0,
                "functions": counts["function"],
                "basic_blocks": counts["basic-block"],
                "raw_byte_blocks": counts["raw-byte-block"],
                "state": counts["state"],
                "state_regions": counts["state-regions"],
                "state_bytes": counts["state-bytes"],
                "writable_state_regions": counts["writable-state-regions"],
                "writable_state_bytes": counts["writable-state-bytes"],
                "executable_bytes": sum(
                    record["executable"]["bytes"] for record in input_records
                ),
                "writable_executable_bytes": counts["dual-use-executable-bytes"],
                "writable_executable_views": counts["dual-use-executable-views"],
                "symbols": artifact_records["symbols.ndjson"]["records"],
                "btf_records": artifact_records["btf.ndjson"]["records"],
                "relocations": artifact_records["relocations.ndjson"]["records"],
                "runtime_relocations": counts["runtime-relocations"],
                "inventory_root_candidates": counts["roots"],
            },
            "boundary": {
                "classification": "unresolved native candidates cannot publish without exact source or explicit KOperation bindings",
                "state": "every allocatable storage byte has one section owner; symbol entities are typed views",
                "dual_use": "writable executable storage also has a distinct binary-only unresolved executable view",
                "relocations": "every allocatable relocation has entity owners; WAX control flow remains unresolved",
                "koperation": "only exact generator/spec/certificate/assembly replay bindings may select KOperation; proof and admission remain explicit obligations",
                "canonical_bpf": "EM_BPF or exact source/LLVM bindings only; verifier/migration obligations remain",
                "roots": "ELF/BTF/symbol records are conservative inventory candidates, not runtime or hardware roots",
                "runtime": "no root cutover, donor retirement, or execution claim",
            },
        }
        (stage / "whole-image.manifest.json").write_bytes(canonical_bytes(manifest))
        stage.rename(output)
        return manifest
    except BaseException:
        for writer in writers.values():
            writer.file.close()
        if stage is not None:
            shutil.rmtree(stage, ignore_errors=True)
        raise
    finally:
        shutil.rmtree(input_stage, ignore_errors=True)


def load_json(path: pathlib.Path) -> dict[str, Any]:
    try:
        value = json.loads(path.read_text(encoding="ascii"))
    except (OSError, UnicodeError, json.JSONDecodeError) as exc:
        raise WholeImageError(f"cannot read {path}: {exc}") from exc
    if not isinstance(value, dict):
        fail(f"JSON root is not an object: {path}")
    return value


def lines(path: pathlib.Path) -> Iterator[dict[str, Any]]:
    try:
        with path.open("r", encoding="ascii") as source:
            for number, line in enumerate(source, 1):
                value = json.loads(line)
                if not isinstance(value, dict):
                    fail(f"non-object at {path.name}:{number}")
                if canonical_bytes(value).decode("ascii") != line:
                    fail(f"non-canonical record at {path.name}:{number}")
                yield value
    except (OSError, UnicodeError, json.JSONDecodeError) as exc:
        raise WholeImageError(f"cannot read {path}: {exc}") from exc


def verify(args: argparse.Namespace) -> dict[str, Any]:
    if not args.vmlinux or not (args.bpf_dir or args.initramfs):
        fail("format-v3 verification requires exact vmlinux and BPF/initramfs inputs")
    directory = pathlib.Path(args.manifest_dir).resolve()
    manifest_path = directory / "whole-image.manifest.json"
    manifest = load_json(manifest_path)
    if manifest_path.read_bytes() != canonical_bytes(manifest):
        fail("whole-image manifest is not canonical")
    if (
        manifest.get("format_version") != FORMAT_VERSION
        or manifest.get("artifact_kind") != "ebpfos-whole-image-inventory"
        or manifest.get("coverage_schema")
        != "source-first-provenance-v3"
        or manifest.get("state_byte_coverage_complete") is not True
        or manifest.get("runtime_relocation_entity_binding_complete") is not True
        or manifest.get("publication_ready") is not False
        or manifest.get("runtime_generated_roots_only") is not False
    ):
        fail("wrong whole-image manifest format")
    expected_files = {
        "whole-image.manifest.json",
        "entities.ndjson",
        "symbols.ndjson",
        "btf.ndjson",
        "relocations.ndjson",
        "roots.ndjson",
        "portal-roots.ndjson",
    }
    actual_files = {path.name for path in directory.iterdir() if path.is_file()}
    if actual_files != expected_files:
        fail(f"whole-image artifact inventory mismatch: {sorted(actual_files ^ expected_files)}")
    expected_artifacts = expected_files - {"whole-image.manifest.json"}
    if not isinstance(manifest.get("artifacts"), dict) or set(manifest["artifacts"]) != expected_artifacts:
        fail("whole-image manifest does not bind the exact six stream artifacts")
    for name, record in manifest["artifacts"].items():
        path = directory / name
        if set(record) != {"file", "sha256", "records", "bytes"} or record["file"] != name:
            fail(f"invalid artifact record for {name}")
        if sha256_file(path) != record["sha256"] or path.stat().st_size != record["bytes"]:
            fail(f"artifact identity mismatch for {name}")

    inputs = manifest.get("inputs")
    if not isinstance(inputs, list) or not inputs:
        fail("whole-image manifest has no input images")
    source_bindings, source_inputs = source_component_bindings(
        args.source_component, sha256_file(pathlib.Path(args.vmlinux).resolve())
    )
    kop_bindings, kop_inputs = koperation_bindings(args)
    kop_symbol_set = set(kop_bindings)
    expected_classification_inputs = {
        "source_components": source_inputs,
        "explicit_koperations": kop_inputs,
    }
    if manifest.get("classification_inputs") != expected_classification_inputs:
        fail("classification inputs differ from exact source/KOperation bindings")

    def valid_section_summary(value: object, kind: str) -> bool:
        plural = kind + "s"
        keys = {plural, "bytes", "writable_" + plural, "writable_bytes",
                kind + "_set_sha256"}
        return (
            isinstance(value, dict)
            and set(value) == keys
            and all(
                isinstance(value[key], int) and value[key] >= 0
                for key in (plural, "bytes", "writable_" + plural, "writable_bytes")
            )
            and bool(re.fullmatch(
                r"sha256:[0-9a-f]{64}", str(value[kind + "_set_sha256"])
            ))
        )

    input_records: dict[str, dict[str, Any]] = {}
    expected_entry_roots = set()
    for record in inputs:
        if (
            not isinstance(record, dict)
            or not isinstance(record.get("id"), str)
            or not record["id"]
            or not re.fullmatch(r"sha256:[0-9a-f]{64}", str(record.get("sha256")))
            or record.get("machine") not in {"x86_64", "EM_BPF"}
            or record["id"] in input_records
            or not valid_section_summary(record.get("state"), "region")
            or not valid_section_summary(record.get("executable"), "section")
        ):
            fail("invalid or duplicate whole-image input identity")
        input_records[record["id"]] = record
        if record.get("entry_root_candidate") is not None:
            if not re.fullmatch(
                r"sha256:[0-9a-f]{64}", str(record["entry_root_candidate"])
            ):
                fail(f"invalid entry-root identity for {record['id']}")
            expected_entry_roots.add(record["entry_root_candidate"])
    if manifest.get("entry_root_candidates") != sorted(expected_entry_roots):
        fail("manifest entry-root index differs from input identities")
    module_inputs = manifest.get("module_inputs")
    module_set = {
        image_id: record["sha256"]
        for image_id, record in input_records.items()
        if image_id.startswith("module/")
    }
    expected_module_inputs = {
        "requested": bool(module_inputs.get("requested"))
        if isinstance(module_inputs, dict)
        else False,
        "objects": len(module_set),
        "set_sha256": sha256_bytes(canonical_bytes(module_set)),
    }
    if not isinstance(module_inputs, dict) or module_inputs != expected_module_inputs:
        fail("module input closure is malformed or differs from input identities")

    def image_source(value: Mapping[str, Any], what: str) -> dict[str, Any]:
        image_id = value.get("image")
        if image_id not in input_records:
            fail(f"{what} references unknown image {image_id!r}")
        image = input_records[image_id]
        if value.get("source_sha256") != image["sha256"]:
            fail(f"{what} source identity differs from input {image_id}")
        return image

    def valid_strings(value: object) -> bool:
        return (
            isinstance(value, list)
            and value == sorted(set(value))
            and all(isinstance(item, str) and item for item in value)
        )

    def binding(
        value: object, what: str, subject: Mapping[str, Any]
    ) -> dict[str, Any]:
        required = {
            "kind",
            "lowering",
            "proof_status",
            "classification_source",
            "effects",
            "capabilities",
            "provenance",
            "binding_sha256",
        }
        if (
            not isinstance(value, dict)
            or set(value) != required
            or value.get("kind") not in {
                "canonical-bpf",
                "koperation",
                "source-recompile-required",
                "binary-only-unresolved",
            }
            or not isinstance(value.get("lowering"), str)
            or not value["lowering"]
            or not isinstance(value.get("proof_status"), str)
            or not value["proof_status"]
            or not isinstance(value.get("classification_source"), str)
            or not value["classification_source"]
            or not valid_strings(value.get("effects"))
            or not valid_strings(value.get("capabilities"))
            or not isinstance(value.get("provenance"), dict)
            or not value["provenance"]
        ):
            fail(f"incomplete or unknown classification for {what}")
        expected = bind_classification(value, subject)
        if expected != value:
            fail(f"classification provenance binding mismatch for {what}")
        return value

    relocation_entity_references = set()
    for relocation in lines(directory / "relocations.ndjson"):
        for key in (
            "source_entity_id",
            "source_executable_entity_id",
            "target_entity_id",
        ):
            entity_id = relocation.get(key)
            if entity_id is not None:
                relocation_entity_references.add(entity_id)

    entity_ids = set()
    entity_bindings: dict[str, dict[str, Any]] = {}
    relocation_entities: dict[str, str] = {}
    state_regions: dict[str, tuple[str, str]] = {}
    state_region_records: dict[str, dict[str, Any]] = {}
    dual_use_views: dict[str, dict[str, Any]] = {}
    state_region_descriptors: dict[str, list[dict[str, Any]]] = defaultdict(list)
    expected_roots: dict[str, dict[str, Any]] = {}
    classification_counts = Counter()
    entity_kind_counts = Counter()
    consumed_kop_bindings: set[str] = set()
    exact_kop_entities: dict[str, dict[str, Any]] = {}
    for entity in lines(directory / "entities.ndjson"):
        required = {
            "id",
            "image",
            "source_sha256",
            "kind",
            "section",
            "address",
            "size",
            "root_kinds",
            "classification",
        }
        if not required <= set(entity):
            fail(f"entity lacks classification or identity: {entity.get('id', '<missing>')}")
        if entity["id"] in entity_ids:
            fail(f"duplicate entity id {entity['id']}")
        entity_ids.add(entity["id"])
        image_source(entity, f"entity {entity['id']}")
        entity_binding = binding(
            entity["classification"], f"entity {entity['id']}", entity
        )
        if (
            not re.fullmatch(r"sha256:[0-9a-f]{64}", str(entity["id"]))
            or entity["kind"] not in {"function", "basic-block", "state"}
            or not isinstance(entity["section"], str)
            or not entity["section"]
            or not isinstance(entity["address"], int)
            or entity["address"] < 0
            or not isinstance(entity["size"], int)
            or entity["size"] < 0
            or not re.fullmatch(r"sha256:[0-9a-f]{64}", str(entity.get("sha256")))
            or not isinstance(entity["root_kinds"], list)
            or entity["root_kinds"] != sorted(set(entity["root_kinds"]))
            or not all(isinstance(item, str) and item for item in entity["root_kinds"])
        ):
            fail(f"unknown entity classification for {entity['id']}")
        entity_bindings[entity["id"]] = entity_binding
        source_binding = source_bindings.get(entity["id"])
        kop_symbols = sorted(set(entity.get("aliases", [])) & kop_symbol_set)
        if source_binding is not None and kop_symbols:
            fail(f"entity has both source and KOperation bindings {entity['id']}")
        if len(kop_symbols) > 1:
            fail(f"entity has multiple KOperation bindings {entity['id']}")
        if source_binding is not None:
            expected_entity = dict(entity)
            apply_source_binding(expected_entity, source_binding)
            if expected_entity["classification"] != entity_binding:
                fail(f"source-component classification mismatch for {entity['id']}")
        elif kop_symbols:
            symbol_name = kop_symbols[0]
            expected_entity = dict(entity)
            bind_koperation_classification(expected_entity, kop_bindings[symbol_name])
            if expected_entity["classification"] != entity_binding:
                fail(f"KOperation classification mismatch for {entity['id']}")
            consumed_kop_bindings.add(symbol_name)
            exact_kop_entities[symbol_name] = entity
        elif input_records[entity["image"]]["machine"] == "x86_64":
            expected_kind = (
                "binary-only-unresolved"
                if entity.get("origin") in {
                    "dual-use-writable-executable-section",
                    "undecoded-executable-bytes",
                }
                else "source-recompile-required"
            )
            if (
                entity_binding["kind"] != expected_kind
                or entity_binding["classification_source"]
                != "exact-x86-elf-inventory"
                or entity_binding["lowering"]
                != (
                    "binary-inventory-audit"
                    if expected_kind == "binary-only-unresolved"
                    else "source-llvm-first"
                )
                or entity_binding["provenance"]
                != {"elf_machine": "x86_64", "source_binding": "absent"}
            ):
                fail(
                    f"native entity lacks an exact source or explicit KOperation "
                    f"binding {entity['id']}"
                )
        elif (
            entity_binding["kind"] != "canonical-bpf"
            or entity_binding["classification_source"] != "exact-em-bpf-elf"
            or entity_binding["provenance"]
            != {"elf_machine": "EM_BPF", "source_binding": "embedded"}
        ):
            fail(f"EM_BPF entity has a forged classification {entity['id']}")
        if entity["id"] in relocation_entity_references:
            relocation_entities[entity["id"]] = entity["image"]
        if entity.get("origin") == "allocatable-state-section":
            region_required = {"section_index", "storage", "executable", "writable"}
            if (
                not region_required <= set(entity)
                or entity["kind"] != "state"
                or entity["size"] <= 0
                or not isinstance(entity["section_index"], int)
                or entity["storage"] not in {"file-bytes", "zero-fill"}
                or not isinstance(entity["executable"], bool)
                or not isinstance(entity["writable"], bool)
                or entity["root_kinds"]
            ):
                fail(f"invalid allocatable state-region entity {entity['id']}")
            section_identity = (entity["image"], entity["section"])
            if section_identity in state_regions.values():
                fail(f"duplicate allocatable state section {section_identity}")
            state_regions[entity["id"]] = section_identity
            state_region_records[entity["id"]] = entity
            state_region_descriptors[entity["image"]].append(
                {
                    key: entity[key]
                    for key in (
                        "id",
                        "section",
                        "section_index",
                        "address",
                        "size",
                        "sha256",
                        "storage",
                        "executable",
                        "writable",
                    )
                }
            )
        elif entity.get("origin") == "dual-use-writable-executable-section":
            region_id = entity.get("state_region_id")
            if (
                entity["kind"] != "basic-block"
                or entity["size"] <= 0
                or not isinstance(entity.get("section_index"), int)
                or entity.get("instructions") != 0
                or entity.get("function_id") is not None
                or entity["root_kinds"]
                or region_id not in state_regions
                or not state_region_records[region_id]["writable"]
                or not state_region_records[region_id]["executable"]
                or entity["sha256"] != state_region_records[region_id]["sha256"]
                or state_regions[region_id]
                != (entity["image"], entity["section"])
            ):
                fail(f"invalid writable executable view {entity['id']}")
            dual_use_views[entity["id"]] = entity
        elif entity["kind"] == "state":
            region_id = entity.get("state_region_id")
            if (
                region_id not in state_regions
                or state_regions[region_id] != (entity["image"], entity["section"])
            ):
                fail(f"state view {entity['id']} lacks its exact section owner")
        classification_counts[entity_binding["kind"]] += 1
        entity_kind_counts[entity["kind"]] += 1
        if entity["root_kinds"]:
            root_id = stable_id("root", entity["id"])
            expected_roots[root_id] = {
                "entity_id": entity["id"],
                "image": entity["image"],
                "source_sha256": entity["source_sha256"],
                "kinds": entity["root_kinds"],
                "candidate_kind": "inventory-root-candidate",
                "classification": entity_binding,
                "publication_eligible": False,
            }
    if len(entity_ids) != manifest["artifacts"]["entities.ndjson"]["records"]:
        fail("entity record count mismatch")
    if not set(source_bindings) <= entity_ids:
        fail("source-component bindings are absent from the entity inventory")
    if consumed_kop_bindings != kop_symbol_set:
        fail("KOperation bindings are absent from the entity inventory")
    for image_id, record in input_records.items():
        descriptors = sorted(
            state_region_descriptors[image_id], key=lambda value: value["section_index"]
        )
        measured_state = section_set_summary("region", descriptors)
        if measured_state != record["state"]:
            fail(f"allocatable state-byte closure differs for {image_id}")
    for image_id, record in input_records.items():
        root_id = record.get("entry_root_candidate")
        if root_id is None:
            continue
        entry_binding = classification(
            EM_X86_64 if record["machine"] == "x86_64" else EM_BPF,
            "function",
            ["code.execute", "control.transfer"],
            binary_only=record["machine"] == "x86_64",
        )
        entry_subject = {
            "id": root_id,
            "image": image_id,
            "source_sha256": record["sha256"],
            "kind": "entry-root-candidate",
            "section": None,
            "address": record["entry"],
            "size": None,
            "sha256": None,
        }
        entry_binding = bind_classification(entry_binding, entry_subject)
        expected_roots[root_id] = {
            "entity_id": None,
            "image": image_id,
            "source_sha256": record["sha256"],
            "kinds": ["elf-entry"],
            "candidate_kind": "inventory-root-candidate",
            "classification": entry_binding,
            "publication_eligible": False,
        }

    symbol_ids = set()
    symbol_records = 0
    for symbol in lines(directory / "symbols.ndjson"):
        required = {
            "id",
            "image",
            "source_sha256",
            "name",
            "bind",
            "type",
            "section",
            "address",
            "size",
            "entity_id",
            "classification",
        }
        if set(symbol) != required:
            fail(f"symbol record has incomplete schema: {symbol.get('id', '<missing>')}")
        image_source(symbol, f"symbol {symbol['id']}")
        if (
            not re.fullmatch(r"sha256:[0-9a-f]{64}", str(symbol["id"]))
            or symbol["id"] in symbol_ids
            or not isinstance(symbol["name"], str)
            or not symbol["name"]
            or not isinstance(symbol["section"], str)
            or not symbol["section"]
            or not isinstance(symbol["bind"], int)
            or symbol["bind"] < 0
            or not isinstance(symbol["type"], int)
            or symbol["type"] < 0
            or not isinstance(symbol["address"], int)
            or symbol["address"] < 0
            or not isinstance(symbol["size"], int)
            or symbol["size"] < 0
            or symbol["classification"] not in {
                "canonical-bpf",
                "koperation",
                "source-recompile-required",
                "binary-only-unresolved",
            }
        ):
            fail(f"invalid or duplicate symbol record {symbol['id']}")
        symbol_ids.add(symbol["id"])
        entity_id = symbol["entity_id"]
        if entity_id is not None:
            if entity_id not in entity_ids:
                fail(f"symbol {symbol['id']} references unknown entity {entity_id}")
            if entity_bindings[entity_id]["kind"] != symbol["classification"]:
                fail(f"symbol/entity classification mismatch for {symbol['id']}")
        symbol_records += 1
    if (
        symbol_records != manifest["artifacts"]["symbols.ndjson"]["records"]
        or symbol_records != manifest["counts"].get("symbols")
    ):
        fail("symbol record count mismatch")

    btf_ids = set()
    btf_records_measured = 0
    for record in lines(directory / "btf.ndjson"):
        required = {
            "image",
            "source_sha256",
            "id",
            "kind",
            "name",
            "type_id",
            "vlen",
            "kind_flag",
        }
        if not required <= set(record):
            fail("BTF record has incomplete schema")
        image_source(record, f"BTF record {record.get('id')}")
        identity = (record["image"], record["id"])
        if (
            not isinstance(record["id"], int)
            or record["id"] <= 0
            or identity in btf_ids
            or record["kind"] not in {"FUNC", "VAR", "DATASEC"}
            or not isinstance(record["name"], str)
            or not record["name"]
            or not isinstance(record["type_id"], int)
            or record["type_id"] < 0
            or not isinstance(record["vlen"], int)
            or record["vlen"] < 0
            or not isinstance(record["kind_flag"], bool)
        ):
            fail(f"invalid or duplicate BTF record {identity}")
        btf_ids.add(identity)
        if record["kind"] == "VAR":
            if not isinstance(record.get("linkage"), int) or record["linkage"] < 0:
                fail(f"invalid BTF VAR linkage for {identity}")
        if record["kind"] == "DATASEC":
            entries = record.get("entries")
            if not isinstance(entries, list) or len(entries) != record["vlen"]:
                fail(f"invalid BTF DATASEC entries for {identity}")
            for entry in entries:
                if (
                    not isinstance(entry, dict)
                    or set(entry) != {"type_id", "offset", "size"}
                    or any(not isinstance(entry[name], int) or entry[name] < 0 for name in entry)
                ):
                    fail(f"invalid BTF DATASEC entry for {identity}")
        btf_records_measured += 1
    if (
        btf_records_measured != manifest["artifacts"]["btf.ndjson"]["records"]
        or btf_records_measured != manifest["counts"].get("btf_records")
    ):
        fail("BTF record count mismatch")

    relocation_ids = set()
    relocation_records = 0
    runtime_relocations = 0
    for relocation in lines(directory / "relocations.ndjson"):
        required = {
            "image",
            "source_sha256",
            "index",
            "table",
            "runtime",
            "source_entity_id",
            "source_executable_entity_id",
            "source_binding",
            "target_entity_id",
            "target_image",
            "provenance",
        }
        if not required <= set(relocation):
            fail("relocation record lacks an entity binding")
        image_source(relocation, f"relocation {relocation.get('index')}")
        identity = (relocation["image"], relocation["table"], relocation["index"])
        if identity in relocation_ids or not isinstance(relocation["runtime"], bool):
            fail(f"invalid or duplicate relocation record {identity}")
        if relocation["runtime"]:
            if input_records[relocation["image"]].get("elf_type") != ET_REL:
                fail(f"runtime relocation has unmodelled ELF address semantics {identity}")
            source = relocation_entities.get(relocation["source_entity_id"])
            executable_source = relocation_entities.get(
                relocation["source_executable_entity_id"]
            )
            target = relocation_entities.get(relocation["target_entity_id"])
            if (
                relocation["provenance"]
                not in {"local-entity", "local-section", "cross-image-global"}
                or source is None
                or source != relocation["image"]
                or target is None
                or target != relocation["target_image"]
                or relocation["target_image"] not in input_records
            ):
                fail(f"runtime relocation has an unbound entity owner {identity}")
            if relocation["source_binding"] == "function-owner":
                if (
                    relocation["source_executable_entity_id"]
                    != relocation["source_entity_id"]
                    or executable_source is None
                ):
                    fail(f"executable relocation lacks its function owner {identity}")
            elif relocation["source_binding"] == "state-owner":
                if relocation["source_executable_entity_id"] is not None:
                    fail(f"state relocation claims an executable owner {identity}")
            elif relocation["source_binding"] == "dual-use-raw-obligation":
                view = dual_use_views.get(relocation["source_executable_entity_id"])
                if (
                    executable_source is None
                    or view is None
                    or view["image"] != relocation["image"]
                    or view["state_region_id"] != relocation["source_entity_id"]
                ):
                    fail(f"WAX relocation lacks its dual-use obligation {identity}")
            else:
                fail(f"runtime relocation has unknown source semantics {identity}")
            runtime_relocations += 1
        elif (
            relocation["provenance"] != "non-runtime-metadata"
            or relocation["source_binding"] != "non-runtime-metadata"
            or relocation["source_entity_id"] is not None
            or relocation["source_executable_entity_id"] is not None
            or relocation["target_entity_id"] is not None
            or relocation["target_image"] is not None
        ):
            fail(f"non-runtime relocation carries a runtime binding {identity}")
        relocation_ids.add(identity)
        relocation_records += 1
    if (
        relocation_records != manifest["artifacts"]["relocations.ndjson"]["records"]
        or relocation_records != manifest["counts"].get("relocations")
        or runtime_relocations != manifest["counts"].get("runtime_relocations")
    ):
        fail("relocation record count mismatch")

    root_ids = set()
    root_bindings = {}
    for root in lines(directory / "roots.ndjson"):
        image_source(root, f"root {root.get('id')}")
        required = {
            "id",
            "image",
            "source_sha256",
            "entity_id",
            "kinds",
            "candidate_kind",
            "classification",
            "publication_eligible",
        }
        if (
            frozenset(root)
            not in {frozenset(required), frozenset(required | {"address"})}
            or root.get("id") in root_ids
        ):
            fail(f"duplicate root id {root.get('id')}")
        root_ids.add(root.get("id"))
        root_bindings[root.get("id")] = root
    if root_ids != set(expected_roots):
        fail("generated root set differs from classified entity/ELF roots")
    for root_id, expected in expected_roots.items():
        root = root_bindings[root_id]
        if any(root.get(name) != expected[name] for name in expected):
            fail(f"root type/classification mismatch for {root_id}")

    portal_ids = set()
    for portal in lines(directory / "portal-roots.ndjson"):
        root_id = portal.get("root_id")
        if (
            set(portal)
            != {
                "root_id",
                "entity_id",
                "dispatch",
                "classification",
                "publication_eligible",
            }
            or root_id in portal_ids
            or root_id not in root_ids
        ):
            fail(f"duplicate or unknown generated portal root {root_id}")
        if portal.get("dispatch") != "inventory-candidate":
            fail(f"non-generated portal binding for {root_id}")
        root = root_bindings[root_id]
        if any(
            portal.get(name) != root.get(name)
            for name in ("entity_id", "classification", "publication_eligible")
        ):
            fail(f"portal/root binding mismatch for {root_id}")
        portal_ids.add(root_id)
    if portal_ids != root_ids:
        fail("generated portal bindings do not exactly cover roots")

    counts = manifest["counts"]
    measured = {
        "total": sum(classification_counts.values()),
        "canonical_bpf": classification_counts["canonical-bpf"],
        "koperation_explicit": classification_counts["koperation"],
        "source_unresolved": classification_counts["source-recompile-required"],
        "binary_only_unresolved": classification_counts["binary-only-unresolved"],
        "required_unproved": sum(classification_counts.values()),
        "unknown": 0,
        "functions": entity_kind_counts["function"],
        "basic_blocks": entity_kind_counts["basic-block"],
        "state": entity_kind_counts["state"],
        "state_regions": sum(record["state"]["regions"] for record in input_records.values()),
        "state_bytes": sum(record["state"]["bytes"] for record in input_records.values()),
        "writable_state_regions": sum(
            record["state"]["writable_regions"] for record in input_records.values()
        ),
        "writable_state_bytes": sum(
            record["state"]["writable_bytes"] for record in input_records.values()
        ),
        "executable_bytes": sum(
            record["executable"]["bytes"] for record in input_records.values()
        ),
        "writable_executable_bytes": sum(
            value["size"] for value in dual_use_views.values()
        ),
        "writable_executable_views": len(dual_use_views),
        "runtime_relocations": runtime_relocations,
        "inventory_root_candidates": len(root_ids),
    }
    for key, value in measured.items():
        if counts.get(key) != value:
            fail(f"manifest count mismatch for {key}: expected {value}, got {counts.get(key)}")
    if not all(
        measured[key]
        for key in (
            "total",
            "functions",
            "basic_blocks",
            "state",
            "inventory_root_candidates",
        )
    ):
        fail("empty whole-image inventory class")
    expected_complete = not (
        measured["source_unresolved"] or measured["binary_only_unresolved"]
    )
    if (
        manifest.get("classification_complete") is not expected_complete
        or not manifest.get("state_byte_coverage_complete")
        or not manifest.get("runtime_relocation_entity_binding_complete")
        or counts.get("unknown") != 0
    ):
        fail("whole-image classification boundary is inconsistent")
    if manifest.get("execution_proof_complete") or manifest.get("terminal_zero_donor_certificate"):
        fail("inventory stage cannot claim execution or zero-donor completion")

    if args.vmlinux:
        input_stage = pathlib.Path(
            tempfile.mkdtemp(prefix="ebpfos-whole-image-verify.")
        )
        try:
            initramfs = pathlib.Path(args.initramfs).resolve() if args.initramfs else None
            current = image_inputs(
                pathlib.Path(args.vmlinux).resolve(),
                pathlib.Path(args.modules_dir).resolve() if args.modules_dir else None,
                pathlib.Path(args.bpf_dir).resolve() if args.bpf_dir else None,
                initramfs,
                input_stage,
            )
            identities = {image_id: sha256_file(path) for image_id, path in current}
            recorded = {record["id"]: record["sha256"] for record in manifest["inputs"]}
            if identities != recorded:
                fail("manifest inputs differ from the current vmlinux/modules/BPF objects")
            current_module_set = {
                image_id: identities[image_id]
                for image_id in identities
                if image_id.startswith("module/")
            }
            exact_module_inputs = {
                "requested": args.modules_dir is not None,
                "objects": len(current_module_set),
                "set_sha256": sha256_bytes(canonical_bytes(current_module_set)),
            }
            if module_inputs != exact_module_inputs:
                fail("manifest module closure differs from the exact modules input")
            archive = manifest.get("runtime_archive")
            if initramfs is not None:
                if (
                    not isinstance(archive, dict)
                    or set(archive) != {"bpf_elf_members", "file", "sha256"}
                    or archive["file"] != initramfs.name
                    or archive["sha256"] != sha256_file(initramfs)
                    or archive["bpf_elf_members"]
                    != sum(image_id.startswith("initramfs/") for image_id in identities)
                ):
                    fail("manifest runtime archive differs from the exact initramfs")
            elif archive is not None:
                fail("manifest requires exact initramfs provenance")

            definitions = global_symbol_definitions(current)
            relocation_digest = hashlib.sha256()
            relocation_count = 0
            exact_runtime_relocations = 0
            exact_state_region_records = {}
            exact_dual_use_views = {}
            for image_id, path in current:
                with ElfImage(path, image_id) as image:
                    source_sha256 = identities[image_id]
                    btf, _btf_summary = btf_records(image)
                    exact_state_entities, exact_state_regions, exact_state = (
                        state_region_entities(image, source_sha256)
                    )
                    exact_state_region_records.update(
                        {entity["id"]: entity for entity in exact_state_entities}
                    )
                    if exact_state != input_records[image_id]["state"]:
                        fail(
                            f"manifest state-byte closure differs from exact ELF "
                            f"{image_id}"
                        )
                    exact_views, exact_view_ids, exact_executable = (
                        dual_use_executable_views(
                            image, exact_state_regions, source_sha256
                        )
                    )
                    if exact_executable != input_records[image_id]["executable"]:
                        fail(
                            f"manifest executable-byte closure differs from exact ELF "
                            f"{image_id}"
                        )
                    exact_dual_use_views.update(
                        {view["id"]: view for view in exact_views}
                    )
                    grouped, _symbols, symbol_links = group_entities(
                        image, btf, source_sha256, exact_state_regions
                    )
                    for entity in grouped:
                        symbols = sorted(set(entity.get("aliases", [])) & kop_symbol_set)
                        if not symbols:
                            continue
                        if len(symbols) != 1:
                            fail(f"exact entity has multiple KOperation bindings {entity['id']}")
                        symbol_name = symbols[0]
                        apply_koperation_binding(entity, kop_bindings[symbol_name], image)
                        if exact_kop_entities.get(symbol_name) != entity:
                            fail(
                                f"KOperation entity differs from exact ELF input "
                                f"{symbol_name}"
                            )
                    relocations = bind_relocations(
                        image,
                        function_intervals(grouped),
                        symbol_links,
                        exact_state_regions,
                        exact_view_ids,
                        definitions,
                        source_sha256,
                    )
                    for relocation in relocations:
                        relocation_digest.update(canonical_bytes(relocation))
                        relocation_count += 1
                        exact_runtime_relocations += relocation["runtime"]
            relocation_artifact = manifest["artifacts"]["relocations.ndjson"]
            if (
                "sha256:" + relocation_digest.hexdigest()
                != relocation_artifact["sha256"]
                or relocation_count != relocation_artifact["records"]
                or exact_runtime_relocations != counts["runtime_relocations"]
                    ):
                fail("runtime relocation bindings differ from exact ELF inputs")
            if exact_dual_use_views != dual_use_views:
                fail("writable executable views differ from exact ELF inputs")
            if exact_state_region_records != state_region_records:
                fail("allocatable state-region entities differ from exact ELF inputs")
        finally:
            shutil.rmtree(input_stage, ignore_errors=True)
    return manifest


def parse_args(argv: Sequence[str]) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    subparsers = parser.add_subparsers(dest="command", required=True)
    inventory = subparsers.add_parser("inventory", help="generate a whole-image manifest")
    inventory.add_argument("--vmlinux", required=True)
    inventory.add_argument("--modules-dir")
    inventory_bpf = inventory.add_mutually_exclusive_group(required=True)
    inventory_bpf.add_argument("--bpf-dir")
    inventory_bpf.add_argument("--initramfs")
    inventory.add_argument("--objdump", default="/usr/bin/objdump")
    inventory.add_argument("--objtool", required=True)
    inventory.add_argument("--source-component", action="append", default=[])
    inventory.add_argument("--koperation-generator")
    inventory.add_argument("--koperation-spec")
    inventory.add_argument("--koperation-certificate")
    inventory.add_argument("--koperation-assembly")
    inventory.add_argument("--output", required=True)
    check = subparsers.add_parser("verify", help="verify a generated manifest fail-closed")
    check.add_argument("--manifest-dir", required=True)
    check.add_argument("--vmlinux")
    check.add_argument("--modules-dir")
    check_bpf = check.add_mutually_exclusive_group()
    check_bpf.add_argument("--bpf-dir")
    check_bpf.add_argument("--initramfs")
    check.add_argument("--source-component", action="append", default=[])
    check.add_argument("--koperation-generator")
    check.add_argument("--koperation-spec")
    check.add_argument("--koperation-certificate")
    check.add_argument("--koperation-assembly")
    return parser.parse_args(argv)


def main(argv: Sequence[str] | None = None) -> int:
    args = parse_args(sys.argv[1:] if argv is None else argv)
    try:
        manifest = generate(args) if args.command == "inventory" else verify(args)
    except WholeImageError as exc:
        print(f"whole-image: {exc}", file=sys.stderr)
        return 2
    counts = manifest["counts"]
    print(
        "WHOLE_IMAGE_COVERAGE "
        f"total={counts['total']} bpf={counts['canonical_bpf']} "
        f"koperation_explicit={counts['koperation_explicit']} "
        f"source_unresolved={counts['source_unresolved']} "
        f"binary_only_unresolved={counts['binary_only_unresolved']} "
        f"unknown={counts['unknown']} "
        f"root_candidates={counts['inventory_root_candidates']} "
        "publication_ready=0 proofs_complete=0"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
