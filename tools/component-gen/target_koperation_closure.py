#!/usr/bin/env python3
"""Bind every tinyconfig assembly byte and inline-asm leaf to a KOperation.

The input set is the exact linked Kbuild archive inventory.  This stage never
copies an assembly function into the successor and never treats objdump text as
semantics.  It binds each byte range, relocation, function/state owner, and any
matching declarative x86 semantic family.  Missing semantics remain explicit
build-closing obligations.
"""

from __future__ import annotations

import argparse
import collections
import json
import os
import pathlib
import re
import shutil
import sys
import tempfile
from typing import Any, Mapping, Sequence

import elf_audit
import source_component
import target_source_closure
import whole_image
import whole_image_pages


FORMAT_VERSION = 1
TARGET_SEMANTIC_KEYS = {
    "capabilities", "decoder", "effects", "id", "preconditions", "transition",
}


class KOperationClosureError(ValueError):
    """A deterministic assembly/KOperation closure error."""


def fail(message: str) -> None:
    raise KOperationClosureError(message)


def regular_within(path: pathlib.Path, root: pathlib.Path, what: str) -> pathlib.Path:
    resolved = path.resolve()
    try:
        resolved.relative_to(root)
    except ValueError:
        fail(f"{what} escapes its root: {path}")
    if not resolved.is_file() or resolved.is_symlink():
        fail(f"{what} is not a regular non-symlink file: {path}")
    return resolved


def closure_records(directory: pathlib.Path) -> tuple[dict[str, Any], dict[str, Any]]:
    manifest_path = directory / "closure.manifest.json"
    records_path = directory / "closure-units.ndjson"
    manifest = target_source_closure.load_canonical(manifest_path)
    artifact = manifest.get("artifacts", {}).get("closure-units.ndjson")
    counts = manifest.get("counts", {})
    if (manifest.get("artifact_kind") != "ebpfos-target-source-closure" or
            manifest.get("format_version") != FORMAT_VERSION or
            manifest.get("classification_complete") is not True or
            manifest.get("publication_ready") is not False or
            manifest.get("execution_ready") is not False or
            counts.get("unlowered_translation_units") != 0 or
            counts.get("native_fallback") != 0 or
            counts.get("unknown") != 0 or
            not isinstance(artifact, dict) or
            artifact.get("file") != "closure-units.ndjson" or
            artifact.get("sha256") != source_component.sha256_file(records_path) or
            artifact.get("bytes") != records_path.stat().st_size):
        fail("source closure identity or stage boundary is invalid")
    records: dict[str, Any] = {}
    with records_path.open("r", encoding="ascii") as source:
        for number, line in enumerate(source, 1):
            value = json.loads(line)
            if source_component.canonical(value).decode("ascii") != line:
                fail(f"non-canonical source closure record at line {number}")
            identity = value.get("id")
            if not isinstance(identity, str) or identity in records:
                fail("source closure has a duplicate or invalid unit identity")
            records[identity] = value
    return manifest, records


def target_semantics(path: pathlib.Path, base: Mapping[str, Any]) \
        -> tuple[list[dict[str, Any]], set[str]]:
    value = target_source_closure.load_canonical(path)
    if (not isinstance(value, dict) or
            set(value) != {"artifact_kind", "families", "format_version"} or
            value["artifact_kind"] != "ebpfos-target-x86-semantic-extension" or
            value["format_version"] != FORMAT_VERSION or
            not isinstance(value["families"], list) or not value["families"]):
        fail("target x86 semantic extension envelope is invalid")
    base_ids = {item["id"] for item in base["families"]}
    ids: set[str] = set()
    encodings: set[str] = set()
    result = []
    for family in value["families"]:
        if (not isinstance(family, dict) or set(family) != TARGET_SEMANTIC_KEYS or
                not isinstance(family["id"], str) or not family["id"] or
                family["id"] in ids or family["id"] in base_ids):
            fail("target semantic family is malformed or duplicated")
        for name in ("capabilities", "effects", "preconditions"):
            values = family[name]
            if (not isinstance(values, list) or not values or
                    len(values) != len(set(values)) or
                    not all(isinstance(item, str) and item for item in values)):
                fail(f"target semantic {name} is not a sorted string set")
        transition = family["transition"]
        if (not isinstance(transition, dict) or
                set(transition) != {"operations", "rip"} or
                not isinstance(transition["operations"], list) or
                not transition["operations"] or
                not isinstance(transition["rip"], str) or not transition["rip"] or
                not all(isinstance(item, dict) and item and
                        isinstance(item.get("op"), str) and item["op"]
                        for item in transition["operations"])):
            fail("target semantic transition is malformed")
        decoder = family["decoder"]
        kind = decoder.get("kind") if isinstance(decoder, dict) else None
        if kind == "exact":
            if (set(decoder) != {"encodings", "kind"} or
                    not isinstance(decoder["encodings"], list) or
                    not decoder["encodings"]):
                fail("target exact decoder is malformed")
            for encoded in decoder["encodings"]:
                if (not isinstance(encoded, str) or not encoded or len(encoded) % 2 or
                        encoded != encoded.lower() or
                        not re.fullmatch(r"[0-9a-f]+", encoded) or
                        encoded in encodings):
                    fail("target exact encoding is malformed or duplicated")
                encodings.add(encoded)
        elif kind == "stack-register":
            if (set(decoder) != {"kind", "opcode_base", "operation",
                                 "rex_prefix", "width"} or
                    decoder["operation"] not in {"push", "pop"} or
                    decoder["opcode_base"] not in {0x50, 0x58} or
                    decoder["rex_prefix"] != "optional-r" or
                    decoder["width"] != 64):
                fail("target stack-register decoder is malformed")
        elif kind == "stack-immediate":
            if (set(decoder) != {"immediate_bytes", "kind", "operation", "width"} or
                    decoder["operation"] != "push" or decoder["width"] != 64 or
                    decoder["immediate_bytes"] != {"104": 4, "106": 1}):
                fail("target stack-immediate decoder is malformed")
        elif kind == "relative-control":
            if (set(decoder) != {"immediate_bytes", "kind", "operation",
                                 "opcodes", "width"} or
                    decoder["operation"] not in {"call", "jump"} or
                    decoder["width"] != 64 or
                    not isinstance(decoder["opcodes"], list) or
                    not decoder["opcodes"] or
                    not all(isinstance(item, int) and 0 <= item <= 255
                            for item in decoder["opcodes"]) or
                    not isinstance(decoder["immediate_bytes"], dict) or
                    set(decoder["immediate_bytes"]) != {
                        str(item) for item in decoder["opcodes"]} or
                    not all(value in {1, 4}
                            for value in decoder["immediate_bytes"].values())):
                fail("target relative-control decoder is malformed")
        elif kind == "conditional-control":
            if (set(decoder) != {"conditions", "kind", "near_opcode_base",
                                 "near_prefix", "short_opcode_base"} or
                    decoder["near_prefix"] != 0x0F or
                    decoder["near_opcode_base"] != 0x80 or
                    decoder["short_opcode_base"] != 0x70 or
                    not isinstance(decoder["conditions"], list) or
                    len(decoder["conditions"]) != 16 or
                    len(set(decoder["conditions"])) != 16 or
                    not all(isinstance(item, str) and item
                            for item in decoder["conditions"])):
                fail("target conditional-control decoder is malformed")
        elif kind == "alu":
            if (set(decoder) != {"kind", "operation"} or
                    decoder["operation"] not in {
                        "adc", "add", "and", "cmp", "dec", "imul", "inc",
                        "or", "rol", "ror", "sar", "sbb", "shl", "shr",
                        "sub", "test", "xor",
                    }):
                fail("target ALU decoder is malformed")
        elif kind == "scalar-transfer":
            if (set(decoder) != {"kind", "operation"} or
                    decoder["operation"] not in {
                        "bit", "cmov", "indirect-control", "mov", "mov-gs",
                        "movnti", "movsx", "movzx", "prefetch", "push",
                        "string", "xchg",
                    }):
                fail("target scalar transfer decoder is malformed")
        elif kind == "system":
            if (set(decoder) != {"kind", "operation"} or
                    decoder["operation"] not in {
                        "control-register", "far-return", "gs-base",
                        "gs-memory", "halt", "lgdt", "lidt", "lsl",
                        "mfence", "segment-register", "sidt", "sysret",
                        "ud1", "verw",
                    }):
                fail("target system decoder is malformed")
        elif kind == "vector-profile":
            if (set(decoder) != {"kind", "profile"} or
                    decoder["profile"] != "x86-tinyconfig-v1"):
                fail("target vector profile decoder is malformed")
        elif kind == "inline-profile":
            if (set(decoder) != {"kind", "profile"} or
                    decoder["profile"] != "x86-tinyconfig-inline-v1"):
                fail("target inline profile decoder is malformed")
        elif kind == "unary-alu":
            if (set(decoder) != {"kind", "operation"} or
                    decoder["operation"] not in {
                        "bswap", "divide", "neg", "not",
                    }):
                fail("target unary ALU decoder is malformed")
        else:
            fail("target semantic decoder kind is unsupported")
        ids.add(family["id"])
        result.append(family)
    if result != sorted(result, key=lambda item: item["id"]):
        fail("target semantic families are not sorted")
    return result, ids


def decode_target_instruction(
        raw: bytes, families: Sequence[Mapping[str, Any]],
        target_ids: set[str]) \
        -> tuple[Mapping[str, Any], dict[str, Any]] | None:
    matches: list[tuple[Mapping[str, Any], dict[str, Any]]] = []
    for family in families:
        if family["id"] not in target_ids:
            continue
        decoder = family["decoder"]
        kind = decoder["kind"]
        transition = {
            "operations": [dict(item) for item in family["transition"]["operations"]],
            "rip": family["transition"]["rip"],
            "encoded_size": len(raw),
        }
        if kind == "exact" and raw.hex() in decoder["encodings"]:
            matches.append((family, transition))
            continue
        if kind == "stack-register":
            cursor = 0
            extension = 0
            if len(raw) == 2 and raw[0] == 0x41:
                extension = 8
                cursor = 1
            if len(raw) != cursor + 1:
                continue
            opcode = raw[cursor]
            base = decoder["opcode_base"]
            if not base <= opcode <= base + 7:
                continue
            register = extension + opcode - base
            for operation in transition["operations"]:
                if operation.get("register") == "decoded":
                    operation["register"] = register
            matches.append((family, transition))
            continue
        if kind == "stack-immediate" and raw:
            immediate_size = decoder["immediate_bytes"].get(str(raw[0]))
            if immediate_size is None or len(raw) != 1 + immediate_size:
                continue
            value = int.from_bytes(raw[1:], "little", signed=True)
            for operation in transition["operations"]:
                if operation.get("value") == "decoded":
                    operation["value"] = value
            matches.append((family, transition))
            continue
        if kind == "relative-control" and raw:
            immediate_size = decoder["immediate_bytes"].get(str(raw[0]))
            if immediate_size is None or len(raw) != 1 + immediate_size:
                continue
            displacement = int.from_bytes(raw[1:], "little", signed=True)
            for operation in transition["operations"]:
                if operation.get("displacement") == "decoded":
                    operation["displacement"] = displacement
            matches.append((family, transition))
            continue
        if kind == "conditional-control":
            if (len(raw) == 2 and
                    decoder["short_opcode_base"] <= raw[0] <
                    decoder["short_opcode_base"] + 16):
                condition_index = raw[0] - decoder["short_opcode_base"]
                displacement = int.from_bytes(raw[1:], "little", signed=True)
            elif (len(raw) == 6 and raw[0] == decoder["near_prefix"] and
                  decoder["near_opcode_base"] <= raw[1] <
                  decoder["near_opcode_base"] + 16):
                condition_index = raw[1] - decoder["near_opcode_base"]
                displacement = int.from_bytes(raw[2:], "little", signed=True)
            else:
                continue
            for operation in transition["operations"]:
                if operation.get("condition") == "decoded":
                    operation["condition"] = decoder["conditions"][condition_index]
                if operation.get("displacement") == "decoded":
                    operation["displacement"] = displacement
            matches.append((family, transition))
            continue
        if kind == "alu":
            decoded = decode_alu_instruction(raw, decoder["operation"])
            if decoded is not None:
                matches.append((family, decoded))
        if kind == "scalar-transfer":
            decoded = decode_scalar_transfer_instruction(
                raw, decoder["operation"])
            if decoded is not None:
                matches.append((family, decoded))
        if kind == "system":
            decoded = decode_system_instruction(raw, decoder["operation"])
            if decoded is not None:
                matches.append((family, decoded))
        if kind == "vector-profile":
            decoded = decode_vector_instruction(raw)
            if decoded is not None:
                matches.append((family, decoded))
        if kind == "unary-alu":
            decoded = decode_unary_alu_instruction(raw, decoder["operation"])
            if decoded is not None:
                matches.append((family, decoded))
        if kind == "inline-profile" and not matches:
            decoded = decode_inline_instruction(raw)
            if decoded is not None:
                matches.append((family, decoded))
    base_match = whole_image_pages.decode_instruction(
        raw, [item for item in families if item["id"] not in target_ids])
    if base_match is not None:
        matches.append(base_match)
    if len(matches) > 1:
        fail(f"x86 instruction has multiple target semantic decoders: {raw.hex()}")
    return matches[0] if matches else None


def decode_unary_alu_instruction(raw: bytes,
                                 requested: str) -> dict[str, Any] | None:
    """Decode bounded implicit/unary scalar forms used by the executor."""
    if not raw:
        return None
    cursor = 0
    operand16 = False
    if raw[cursor] == 0x66:
        operand16 = True
        cursor += 1
    rex = 0
    if cursor < len(raw) and 0x40 <= raw[cursor] <= 0x4F:
        rex = raw[cursor]
        cursor += 1
    if cursor >= len(raw):
        return None

    def gpr(code: int, width: int, extension: int = 0) -> dict[str, Any]:
        return {"kind": "gpr", "register": code | extension,
                "register_class": "normal", "width": width}

    if (requested == "bswap" and not operand16 and cursor + 2 == len(raw) and
            raw[cursor] == 0x0F and 0xC8 <= raw[cursor + 1] <= 0xCF):
        width = 64 if rex & 8 else 32
        operand = gpr(raw[cursor + 1] - 0xC8, width, (rex & 1) << 3)
        return {
            "encoded_size": len(raw),
            "operations": [{"destination": operand, "op": "alu.bswap",
                            "source": operand, "write_destination": True}],
            "rip": "advance",
        }
    opcode = raw[cursor]
    cursor += 1
    if opcode not in {0xF6, 0xF7} or cursor >= len(raw):
        return None
    modrm = raw[cursor]
    group = (modrm >> 3) & 7
    operation = {2: "not", 3: "neg", 6: "divide"}.get(group)
    if operation != requested:
        return None
    width = 8 if opcode == 0xF6 else 64 if rex & 8 else 16 if operand16 else 32
    if modrm >> 6 == 3:
        operand = gpr(modrm & 7, width, (rex & 1) << 3)
        end = cursor + 1
    else:
        decoded = whole_image_pages.decode_memory_address(raw, cursor, rex)
        if decoded is None:
            return None
        address, end = decoded
        if address.pop("absolute"):
            return None
        operand = {"address": address, "kind": "memory", "width": width}
    if end != len(raw):
        return None
    if operation == "divide":
        transition = {
            "dividend_high": gpr(2, width), "dividend_low": gpr(0, width),
            "divisor": operand, "op": "alu.divide-unsigned",
            "quotient": gpr(0, width), "remainder": gpr(2, width),
        }
    else:
        transition = {"destination": operand, "op": "alu." + operation,
                      "source": operand, "write_destination": True}
    return {"encoded_size": len(raw), "operations": [transition],
            "rip": "advance"}


def decode_alu_instruction(raw: bytes, requested: str) -> dict[str, Any] | None:
    """Decode bounded integer ALU forms used by the tinyconfig assembly set."""
    if not raw:
        return None
    cursor = 0
    operand16 = False
    if raw[cursor] == 0x66:
        operand16 = True
        cursor += 1
    rex = 0
    if cursor < len(raw) and 0x40 <= raw[cursor] <= 0x4F:
        rex = raw[cursor]
        cursor += 1
    if cursor >= len(raw):
        return None
    opcode = raw[cursor]
    cursor += 1
    width = 64 if rex & 8 else 16 if operand16 else 32

    def gpr(code: int, bits: int, extension: int = 0) -> dict[str, Any]:
        register = code | extension
        return {
            "kind": "gpr",
            "register": register,
            "register_class": ("high8" if bits == 8 and not rex and
                               4 <= code <= 7 else "normal"),
            "width": bits,
        }

    def modrm_operands(bits: int) \
            -> tuple[dict[str, Any], dict[str, Any], int] | None:
        if cursor >= len(raw):
            return None
        modrm = raw[cursor]
        register = gpr((modrm >> 3) & 7, bits, ((rex >> 2) & 1) << 3)
        if modrm >> 6 == 3:
            rm = gpr(modrm & 7, bits, (rex & 1) << 3)
            return register, rm, cursor + 1
        address = whole_image_pages.decode_memory_address(raw, cursor, rex)
        if address is None:
            return None
        fields, end = address
        if fields.pop("absolute"):
            return None
        return register, {"address": fields, "kind": "memory", "width": bits}, end

    rm_destination = {
        0x00: "add", 0x01: "add", 0x08: "or", 0x09: "or",
        0x10: "adc", 0x11: "adc", 0x20: "and", 0x21: "and",
        0x18: "sbb", 0x19: "sbb", 0x28: "sub", 0x29: "sub",
        0x30: "xor", 0x31: "xor",
        0x38: "cmp", 0x39: "cmp",
    }
    reg_destination = {
        0x02: "add", 0x03: "add", 0x0A: "or", 0x0B: "or",
        0x12: "adc", 0x13: "adc", 0x1A: "sbb", 0x1B: "sbb",
        0x22: "and", 0x23: "and", 0x2A: "sub", 0x2B: "sub",
        0x32: "xor", 0x33: "xor",
        0x3A: "cmp", 0x3B: "cmp",
    }
    operation = rm_destination.get(opcode) or reg_destination.get(opcode)
    if operation is not None:
        bits = 8 if opcode & 1 == 0 else width
        operands = modrm_operands(bits)
        if operation != requested or operands is None or operands[2] != len(raw):
            return None
        register, rm, _ = operands
        destination, source = ((rm, register) if opcode in rm_destination else
                               (register, rm))
        return alu_transition(operation, destination, source, len(raw))

    if opcode in {0x84, 0x85}:
        operands = modrm_operands(8 if opcode == 0x84 else width)
        if requested != "test" or operands is None or operands[2] != len(raw):
            return None
        register, rm, _ = operands
        return alu_transition("test", rm, register, len(raw))

    accumulator = {
        0x04: "add", 0x05: "add", 0x0C: "or", 0x0D: "or",
        0x14: "adc", 0x15: "adc", 0x1C: "sbb", 0x1D: "sbb",
        0x24: "and", 0x25: "and", 0x2C: "sub", 0x2D: "sub",
        0x34: "xor", 0x35: "xor", 0x3C: "cmp", 0x3D: "cmp",
        0xA8: "test", 0xA9: "test",
    }
    operation = accumulator.get(opcode)
    if operation is not None:
        bits = 8 if opcode & 1 == 0 else width
        immediate_size = 1 if bits == 8 else 2 if bits == 16 else 4
        if operation != requested or cursor + immediate_size != len(raw):
            return None
        immediate = int.from_bytes(raw[cursor:], "little")
        return alu_transition(
            operation, gpr(0, bits),
            {"extension": "zero", "kind": "immediate",
             "value": immediate, "width": bits}, len(raw))

    group1 = {0: "add", 1: "or", 2: "adc", 3: "sbb", 4: "and",
              5: "sub", 6: "xor", 7: "cmp"}
    if opcode in {0x80, 0x81, 0x83}:
        if cursor >= len(raw):
            return None
        operation = group1.get((raw[cursor] >> 3) & 7)
        bits = 8 if opcode == 0x80 else width
        operands = modrm_operands(bits)
        immediate_size = 1 if opcode in {0x80, 0x83} else 2 if bits == 16 else 4
        if (operation != requested or operands is None or
                operands[2] + immediate_size != len(raw)):
            return None
        immediate = int.from_bytes(raw[operands[2]:], "little", signed=opcode == 0x83)
        source = {"extension": "sign" if opcode == 0x83 else "zero",
                  "kind": "immediate", "value": immediate, "width": bits}
        return alu_transition(operation, operands[1], source, len(raw))

    if opcode in {0xF6, 0xF7} and cursor < len(raw) and \
            (raw[cursor] >> 3) & 7 == 0:
        bits = 8 if opcode == 0xF6 else width
        operands = modrm_operands(bits)
        immediate_size = 1 if bits == 8 else 2 if bits == 16 else 4
        if requested != "test" or operands is None or \
                operands[2] + immediate_size != len(raw):
            return None
        immediate = int.from_bytes(raw[operands[2]:], "little")
        return alu_transition(
            "test", operands[1],
            {"extension": "zero", "kind": "immediate",
             "value": immediate, "width": bits}, len(raw))

    shift_groups = {0: "rol", 1: "ror", 4: "shl", 5: "shr", 7: "sar"}
    if opcode in {0xC0, 0xC1, 0xD0, 0xD1, 0xD2, 0xD3} and cursor < len(raw):
        operation = shift_groups.get((raw[cursor] >> 3) & 7)
        bits = 8 if opcode in {0xC0, 0xD0, 0xD2} else width
        operands = modrm_operands(bits)
        immediate_size = 1 if opcode in {0xC0, 0xC1} else 0
        if (operation != requested or operands is None or
                operands[2] + immediate_size != len(raw)):
            return None
        if immediate_size:
            source = {"kind": "immediate", "value": raw[-1], "width": 8}
        elif opcode in {0xD0, 0xD1}:
            source = {"kind": "immediate", "value": 1, "width": 8}
        else:
            source = gpr(1, 8)
        return alu_transition(operation, operands[1], source, len(raw))

    if opcode in {0xFE, 0xFF} and cursor < len(raw):
        group = (raw[cursor] >> 3) & 7
        operation = "inc" if group == 0 else "dec" if group == 1 else None
        bits = 8 if opcode == 0xFE else width
        operands = modrm_operands(bits)
        if operation != requested or operands is None or operands[2] != len(raw):
            return None
        return alu_transition(operation, operands[1], None, len(raw))

    if opcode == 0x0F and cursor < len(raw) and raw[cursor] == 0xAF:
        cursor += 1
        operands = modrm_operands(width)
        if requested != "imul" or operands is None or operands[2] != len(raw):
            return None
        return alu_transition("imul", operands[0], operands[1], len(raw))
    if opcode in {0x69, 0x6B}:
        operands = modrm_operands(width)
        immediate_size = 1 if opcode == 0x6B else 2 if width == 16 else 4
        if requested != "imul" or operands is None or \
                operands[2] + immediate_size != len(raw):
            return None
        immediate = int.from_bytes(raw[operands[2]:], "little", signed=True)
        source = {"kind": "product", "left": operands[1],
                  "right": {"extension": "sign", "kind": "immediate",
                            "value": immediate, "width": width}}
        return alu_transition("imul", operands[0], source, len(raw))
    return None


def alu_transition(operation: str, destination: Mapping[str, Any],
                   source: Mapping[str, Any] | None,
                   encoded_size: int) -> dict[str, Any]:
    value = {"destination": destination, "op": "alu." + operation,
             "write_destination": operation not in {"cmp", "test"}}
    if source is not None:
        value["source"] = source
    return {"encoded_size": encoded_size, "operations": [value], "rip": "advance"}


def decode_scalar_transfer_instruction(
        raw: bytes, requested: str) -> dict[str, Any] | None:
    """Decode bounded non-ALU scalar forms from the tinyconfig assembly set."""
    if not raw:
        return None
    cursor = 0
    operand16 = False
    segment = "flat"
    repeat = False
    while cursor < len(raw) and raw[cursor] in {0x65, 0x66, 0xF2, 0xF3}:
        prefix = raw[cursor]
        cursor += 1
        if prefix == 0x65:
            if segment != "flat":
                return None
            segment = "gs"
        elif prefix == 0x66:
            if operand16:
                return None
            operand16 = True
        else:
            if repeat:
                return None
            repeat = True
    rex = 0
    if cursor < len(raw) and 0x40 <= raw[cursor] <= 0x4F:
        rex = raw[cursor]
        cursor += 1
    if cursor >= len(raw):
        return None
    opcode = raw[cursor]
    cursor += 1
    width = 64 if rex & 8 else 16 if operand16 else 32

    def gpr(code: int, bits: int, extension: int = 0) -> dict[str, Any]:
        return {
            "kind": "gpr", "register": code | extension,
            "register_class": ("high8" if bits == 8 and not rex and
                               4 <= code <= 7 else "normal"),
            "width": bits,
        }

    def operands(bits: int) \
            -> tuple[dict[str, Any], dict[str, Any], int] | None:
        if cursor >= len(raw):
            return None
        modrm = raw[cursor]
        register = gpr((modrm >> 3) & 7, bits, ((rex >> 2) & 1) << 3)
        if modrm >> 6 == 3:
            return register, gpr(modrm & 7, bits, (rex & 1) << 3), cursor + 1
        decoded = whole_image_pages.decode_memory_address(raw, cursor, rex)
        if decoded is None:
            return None
        address, end = decoded
        if address.pop("absolute"):
            return None
        address["segment"] = segment
        return register, {"address": address, "kind": "memory", "width": bits}, end

    if requested in {"mov", "mov-gs"}:
        expected_segment = "gs" if requested == "mov-gs" else "flat"
        if segment != expected_segment or repeat:
            return None
        if opcode in {0x88, 0x89, 0x8A, 0x8B}:
            bits = 8 if opcode in {0x88, 0x8A} else width
            # The base semantic engine owns flat 32/64-bit forms.
            if requested == "mov" and bits in {32, 64}:
                return None
            decoded = operands(bits)
            if decoded is None or decoded[2] != len(raw):
                return None
            register, rm, _ = decoded
            destination, source = ((rm, register) if opcode in {0x88, 0x89}
                                   else (register, rm))
            return scalar_transition("move", len(raw), destination=destination,
                                     source=source)
        if requested == "mov" and opcode in {0xC6, 0xC7}:
            bits = 8 if opcode == 0xC6 else width
            decoded = operands(bits)
            if (decoded is None or raw[cursor] >> 3 & 7 or
                    decoded[1]["kind"] != "memory"):
                return None
            immediate_size = 1 if bits == 8 else 2 if bits == 16 else 4
            if decoded[2] + immediate_size != len(raw):
                return None
            value = int.from_bytes(raw[decoded[2]:], "little",
                                   signed=bits == 64)
            source = {"extension": "sign" if bits == 64 else "zero",
                      "kind": "immediate", "value": value,
                      "width": 8 * immediate_size}
            return scalar_transition("move", len(raw),
                                     destination=decoded[1], source=source)
        if requested == "mov" and 0xB0 <= opcode <= 0xB7 and not operand16:
            if cursor + 1 != len(raw):
                return None
            destination = gpr(opcode - 0xB0, 8, (rex & 1) << 3)
            source = {"extension": "zero", "kind": "immediate",
                      "value": raw[cursor], "width": 8}
            return scalar_transition("move", len(raw),
                                     destination=destination, source=source)
        if (requested == "mov" and operand16 and 0xB8 <= opcode <= 0xBF and
                cursor + 2 == len(raw)):
            destination = gpr(opcode - 0xB8, 16, (rex & 1) << 3)
            source = {"extension": "zero", "kind": "immediate",
                      "value": int.from_bytes(raw[cursor:], "little"),
                      "width": 16}
            return scalar_transition("move", len(raw),
                                     destination=destination, source=source)
        return None

    if requested == "string":
        if segment != "flat" or not repeat or opcode not in {0xA4, 0xA5, 0xAA, 0xAB}:
            return None
        element_width = 8 if opcode in {0xA4, 0xAA} else width
        return scalar_transition(
            "string." + ("move" if opcode in {0xA4, 0xA5} else "store"),
            len(raw), count_register=1, direction_flag="rflags.df",
            destination_register=7, element_width=element_width,
            source_register=6 if opcode in {0xA4, 0xA5} else 0)

    if segment != "flat" or repeat:
        return None
    if requested in {"movzx", "movsx"}:
        if opcode == 0x0F and cursor < len(raw):
            second = raw[cursor]
            cursor += 1
            widths = ({0xB6: 8, 0xB7: 16} if requested == "movzx" else
                      {0xBE: 8, 0xBF: 16})
            source_width = widths.get(second)
            if source_width is None:
                return None
            decoded = operands(source_width)
            if decoded is None or decoded[2] != len(raw):
                return None
            destination = dict(decoded[0])
            destination["width"] = width
            return scalar_transition(
                requested, len(raw), destination=destination,
                extension="zero" if requested == "movzx" else "sign",
                source=decoded[1])
        if requested == "movsx" and opcode == 0x63:
            decoded = operands(32)
            if decoded is None or decoded[2] != len(raw):
                return None
            destination = dict(decoded[0])
            destination["width"] = width
            return scalar_transition("movsx", len(raw),
                                     destination=destination, extension="sign",
                                     source=decoded[1])
        return None

    if requested == "push" and opcode == 0xFF:
        decoded = operands(64)
        if (decoded is None or (raw[cursor] >> 3) & 7 != 6 or
                decoded[2] != len(raw)):
            return None
        return scalar_transition("stack.push", len(raw), source=decoded[1])

    if requested == "indirect-control" and opcode == 0xFF:
        decoded = operands(64)
        group = (raw[cursor] >> 3) & 7 if cursor < len(raw) else -1
        action = "call" if group == 2 else "jump" if group == 4 else None
        if action is None or decoded is None or decoded[2] != len(raw):
            return None
        return scalar_transition("control." + action, len(raw),
                                 target=decoded[1])

    if requested == "xchg" and opcode in {0x86, 0x87}:
        decoded = operands(8 if opcode == 0x86 else width)
        if decoded is None or decoded[2] != len(raw):
            return None
        return scalar_transition("exchange", len(raw),
                                 destination=decoded[1], source=decoded[0])

    if requested == "cmov" and opcode == 0x0F and cursor < len(raw):
        second = raw[cursor]
        cursor += 1
        if not 0x40 <= second <= 0x4F:
            return None
        decoded = operands(width)
        if decoded is None or decoded[2] != len(raw):
            return None
        return scalar_transition(
            "conditional-move", len(raw), condition=second - 0x40,
            destination=decoded[0], source=decoded[1])

    if requested == "bit" and opcode == 0x0F and cursor < len(raw):
        second = raw[cursor]
        cursor += 1
        register_forms = {0xA3: "test", 0xAB: "set", 0xB3: "reset",
                          0xBB: "complement"}
        if second in register_forms:
            decoded = operands(width)
            if decoded is None or decoded[2] != len(raw):
                return None
            return scalar_transition(
                "bit." + register_forms[second], len(raw),
                destination=decoded[1], index=decoded[0])
        if second == 0xBA and cursor < len(raw):
            actions = {4: "test", 5: "set", 6: "reset", 7: "complement"}
            action = actions.get((raw[cursor] >> 3) & 7)
            decoded = operands(width)
            if action is None or decoded is None or decoded[2] + 1 != len(raw):
                return None
            return scalar_transition(
                "bit." + action, len(raw), destination=decoded[1],
                index={"kind": "immediate", "value": raw[-1], "width": 8})
        return None

    if requested == "movnti" and opcode == 0x0F and cursor < len(raw) and \
            raw[cursor] == 0xC3:
        cursor += 1
        decoded = operands(width)
        if (decoded is None or decoded[1]["kind"] != "memory" or
                decoded[2] != len(raw)):
            return None
        return scalar_transition("non-temporal-move", len(raw),
                                 destination=decoded[1], source=decoded[0])

    if requested == "prefetch" and opcode == 0x0F and cursor < len(raw) and \
            raw[cursor] == 0x18:
        cursor += 1
        decoded = operands(8)
        if (decoded is None or decoded[1]["kind"] != "memory" or
                decoded[2] != len(raw)):
            return None
        hint = (raw[cursor] >> 3) & 7
        return scalar_transition("prefetch", len(raw), hint=hint,
                                 source=decoded[1])

    return None


def scalar_transition(operation: str, encoded_size: int,
                      **fields: Any) -> dict[str, Any]:
    return {
        "encoded_size": encoded_size,
        "operations": [{"op": "scalar." + operation, **fields}],
        "rip": "advance",
    }


def decode_system_instruction(raw: bytes, requested: str) -> dict[str, Any] | None:
    """Decode privileged/context forms as verifier-visible KOperation leaves."""
    if not raw:
        return None

    def transition(operation: str, **fields: Any) -> dict[str, Any]:
        return {
            "encoded_size": len(raw),
            "operations": [{"op": "system." + operation, **fields}],
            "rip": "advance",
        }

    if requested == "halt" and raw == b"\xf4":
        return transition("halt")
    if requested == "mfence" and raw == b"\x0f\xae\xf0":
        return transition("memory-fence")
    if requested == "far-return" and raw in {b"\xcb", b"\x48\xcb"}:
        return transition("far-return", width=64 if raw[0] == 0x48 else 32)
    if requested == "sysret" and raw in {b"\x0f\x07", b"\x48\x0f\x07"}:
        return transition("sysret", width=64 if raw[0] == 0x48 else 32)
    if requested == "ud1":
        ud_cursor = 0
        address32 = False
        if raw[ud_cursor] == 0x67:
            address32 = True
            ud_cursor += 1
        ud_rex = 0
        if ud_cursor < len(raw) and 0x40 <= raw[ud_cursor] <= 0x4F:
            ud_rex = raw[ud_cursor]
            ud_cursor += 1
        if (ud_cursor + 3 <= len(raw) and
                raw[ud_cursor:ud_cursor + 2] == b"\x0f\xb9"):
            modrm_cursor = ud_cursor + 2
            if raw[modrm_cursor] >> 6 == 3:
                end = modrm_cursor + 1
            elif address32:
                # The fixed successor profile uses one address-size-overridden
                # register-indirect UD1 encoding; it has no displacement/SIB.
                end = modrm_cursor + 1 if raw[modrm_cursor] & 7 != 4 else -1
            else:
                decoded = whole_image_pages.decode_memory_address(
                    raw, modrm_cursor, ud_rex)
                end = decoded[1] if decoded is not None else -1
            if end == len(raw):
                return transition("undefined-instruction", vector=6)

    cursor = 0
    repeat = False
    if raw[cursor] == 0xF3:
        repeat = True
        cursor += 1
    rex = 0
    if cursor < len(raw) and 0x40 <= raw[cursor] <= 0x4F:
        rex = raw[cursor]
        cursor += 1

    if requested == "control-register" and not repeat and \
            cursor + 3 == len(raw) and raw[cursor] == 0x0F and \
            raw[cursor + 1] in {0x20, 0x22}:
        opcode = raw[cursor + 1]
        modrm = raw[cursor + 2]
        if modrm >> 6 != 3:
            return None
        control = ((modrm >> 3) & 7) | (((rex >> 2) & 1) << 3)
        register = (modrm & 7) | ((rex & 1) << 3)
        return transition(
            "control-register-transfer", control_register=control,
            direction="read" if opcode == 0x20 else "write",
            general_register=register)

    if requested == "segment-register" and not repeat and \
            cursor + 2 == len(raw) and raw[cursor] == 0x8E:
        modrm = raw[cursor + 1]
        segment = (modrm >> 3) & 7
        if modrm >> 6 != 3 or segment > 5:
            return None
        return transition("segment-register-load", general_register=modrm & 7,
                          segment_register=segment)

    if requested == "gs-base" and repeat and cursor + 3 == len(raw) and \
            raw[cursor:cursor + 2] == b"\x0f\xae":
        modrm = raw[cursor + 2]
        group = (modrm >> 3) & 7
        operations = {0: "read-fs-base", 1: "read-gs-base",
                      2: "write-fs-base", 3: "write-gs-base"}
        operation = operations.get(group)
        if modrm >> 6 != 3 or operation is None:
            return None
        return transition(operation, general_register=(modrm & 7) | ((rex & 1) << 3),
                          width=64 if rex & 8 else 32)

    if requested == "lgdt" and not repeat and raw[:2] == b"\x0f\x01" and \
            len(raw) >= 3 and (raw[2] >> 3) & 7 == 2:
        decoded = whole_image_pages.decode_memory_address(raw, 2, 0)
        if decoded is None or decoded[1] != len(raw):
            return None
        address = decoded[0]
        if address.pop("absolute"):
            return None
        address["segment"] = "flat"
        return transition("load-gdtr", source={"address": address,
                                               "kind": "memory", "width": 80})

    if requested in {"lidt", "sidt"} and not repeat and \
            raw[:2] == b"\x0f\x01" and len(raw) >= 3:
        expected_group = 3 if requested == "lidt" else 1
        if (raw[2] >> 3) & 7 != expected_group:
            return None
        decoded = whole_image_pages.decode_memory_address(raw, 2, 0)
        if decoded is None or decoded[1] != len(raw):
            return None
        address = decoded[0]
        if address.pop("absolute"):
            return None
        address["segment"] = "flat"
        memory = {"address": address, "kind": "memory", "width": 80}
        return transition("load-idtr", source=memory) if requested == "lidt" \
            else transition("store-idtr", destination=memory)

    if requested in {"lsl", "verw"} and not repeat and \
            cursor + 2 < len(raw) and raw[cursor] == 0x0F:
        expected = 0x03 if requested == "lsl" else 0x00
        if raw[cursor + 1] != expected:
            return None
        operand_cursor = cursor + 2
        modrm = raw[operand_cursor]
        if requested == "verw" and (modrm >> 3) & 7 != 5:
            return None
        if modrm >> 6 == 3:
            source: dict[str, Any] = {"kind": "gpr", "register": modrm & 7,
                                      "width": 16}
            end = operand_cursor + 1
        else:
            decoded = whole_image_pages.decode_memory_address(
                raw, operand_cursor, rex)
            if decoded is None:
                return None
            address, end = decoded
            if address.pop("absolute"):
                return None
            address["segment"] = "flat"
            source = {"address": address, "kind": "memory", "width": 16}
        if end != len(raw):
            return None
        if requested == "verw":
            return transition("verify-write-segment", source=source)
        return transition("load-segment-limit", destination=(modrm >> 3) & 7,
                          source=source, width=64 if rex & 8 else 32)

    if requested == "gs-memory" and raw[0] == 0x65:
        cursor = 1
        rex = 0
        if cursor < len(raw) and 0x40 <= raw[cursor] <= 0x4F:
            rex = raw[cursor]
            cursor += 1
        if cursor >= len(raw):
            return None
        opcode = raw[cursor]
        cursor += 1
        if cursor >= len(raw):
            return None
        modrm = raw[cursor]
        decoded = whole_image_pages.decode_memory_address(raw, cursor, rex)
        if decoded is None or decoded[1] != len(raw):
            return None
        address = decoded[0]
        if address.pop("absolute"):
            return None
        address["segment"] = "gs"
        memory = {"address": address, "kind": "memory", "width": 64}
        if opcode == 0x3B:
            return transition("gs-compare", destination=(modrm >> 3) & 7,
                              source=memory)
        if opcode == 0xFF and (modrm >> 3) & 7 == 6:
            return transition("gs-stack-push", source=memory)
    return None


def decode_vector_instruction(raw: bytes) -> dict[str, Any] | None:
    """Decode the SSE/VEX/EVEX integer-vector profile selected by tinyconfig."""
    if len(raw) == 3 and raw == b"\xc5\xf8\x77":
        return {
            "encoded_size": 3,
            "operations": [{"op": "vector.upper-zero", "registers": "ymm"}],
            "rip": "advance",
        }
    cursor = 0
    encoding = "legacy"
    opcode_map = 1
    mandatory_prefix = 0
    vector_width = 128
    rex = 0
    source_register: int | None = None
    if raw[0] == 0xC5:
        if len(raw) < 4:
            return None
        encoding = "vex2"
        prefix = raw[1]
        rex = ((~prefix >> 7) & 1) << 2
        source_register = (~prefix >> 3) & 0xF
        vector_width = 256 if prefix & 4 else 128
        mandatory_prefix = prefix & 3
        cursor = 2
    elif raw[0] == 0xC4:
        if len(raw) < 5:
            return None
        encoding = "vex3"
        p0, p1 = raw[1], raw[2]
        opcode_map = p0 & 0x1F
        rex = (((~p0 >> 7) & 1) << 2) | (((~p0 >> 6) & 1) << 1) | \
            ((~p0 >> 5) & 1) | ((p1 >> 7) & 1) << 3
        source_register = (~p1 >> 3) & 0xF
        vector_width = 256 if p1 & 4 else 128
        mandatory_prefix = p1 & 3
        cursor = 3
    elif raw[0] == 0x62:
        if len(raw) < 6:
            return None
        encoding = "evex"
        p0, p1, p2 = raw[1], raw[2], raw[3]
        opcode_map = p0 & 3
        rex = (((~p0 >> 7) & 1) << 2) | (((~p0 >> 6) & 1) << 1) | \
            ((~p0 >> 5) & 1) | ((p1 >> 7) & 1) << 3
        source_register = ((~p1 >> 3) & 0xF) | (((~p2 >> 3) & 1) << 4)
        length_code = (p2 >> 5) & 3
        if length_code == 3:
            return None
        vector_width = (128, 256, 512)[length_code]
        mandatory_prefix = p1 & 3
        cursor = 4
    else:
        prefix_values = {0x66: 1, 0xF3: 2, 0xF2: 3}
        if raw[cursor] in prefix_values:
            mandatory_prefix = prefix_values[raw[cursor]]
            cursor += 1
        if cursor < len(raw) and 0x40 <= raw[cursor] <= 0x4F:
            rex = raw[cursor]
            cursor += 1
        if cursor >= len(raw) or raw[cursor] != 0x0F:
            return None
        cursor += 1
        if cursor < len(raw) and raw[cursor] in {0x38, 0x3A}:
            opcode_map = 2 if raw[cursor] == 0x38 else 3
            cursor += 1
    if cursor >= len(raw):
        return None
    opcode = raw[cursor]
    cursor += 1
    is_vector = encoding != "legacy"
    operation_table = {
        (1, 1, 0x62): "punpckldq",
        (1, 1, 0x6C): "punpcklqdq",
        (1, 1, 0x6E): "movd",
        (1, 1, 0x6F): "movdqa",
        (1, 2, 0x6F): "movdqu",
        (1, 1, 0x70): "pshufd",
        (1, 1, 0x72): "packed-shift",
        (1, 1, 0x7F): "movdqa",
        (1, 2, 0x7F): "movdqu",
        (1, 1, 0xD4): "paddq",
        (1, 1, 0xD6): "movq",
        (1, 1, 0xEB): "por",
        (1, 1, 0xEF): "pxor",
        (1, 1, 0xFE): "paddd",
        (2, 1, 0x00): "pshufb",
        (2, 1, 0x31): "pmovzxbd",
        (2, 1, 0x76): "permi2d",
        (3, 1, 0x25): "pternlogd",
        (3, 1, 0x39): "extracti128",
    }
    operation = operation_table.get((opcode_map, mandatory_prefix, opcode))
    if encoding == "evex" and operation == "packed-shift":
        operation = "prord"
    if operation is None or cursor >= len(raw):
        return None
    modrm_cursor = cursor
    modrm = raw[cursor]
    group = (modrm >> 3) & 7
    register = group | (((rex >> 2) & 1) << 3)
    if modrm >> 6 == 3:
        rm: dict[str, Any] = {
            "kind": "vector", "register": (modrm & 7) | ((rex & 1) << 3),
            "width": vector_width,
        }
        end = cursor + 1
    else:
        decoded = whole_image_pages.decode_memory_address(raw, cursor, rex)
        if decoded is None:
            return None
        address, end = decoded
        if address.pop("absolute"):
            return None
        address["segment"] = "flat"
        rm = {"address": address, "kind": "memory", "width": vector_width}
    immediate_size = 1 if operation in {
        "extracti128", "packed-shift", "prord", "pshufd", "pternlogd",
    } else 0
    if end + immediate_size != len(raw):
        return None
    immediate = raw[-1] if immediate_size else None
    name = ("v" + operation if is_vector else operation)
    destination: dict[str, Any] = {
        "kind": "vector", "register": register, "width": vector_width,
    }
    sources: list[Mapping[str, Any]] = []
    if operation == "packed-shift":
        shift = {2: "right-logical", 6: "left-logical"}.get(group)
        if shift is None or rm["kind"] != "vector":
            return None
        name = ("v" if is_vector else "") + "ps" + \
            ("r" if shift == "right-logical" else "l") + "ld"
        destination = rm
        sources = [rm]
    elif operation in {"movdqa", "movdqu"} and opcode == 0x7F:
        destination = rm
        sources = [{"kind": "vector", "register": register,
                    "width": vector_width}]
    elif operation == "movq":
        destination = dict(rm)
        destination["width"] = 64
        sources = [{"kind": "vector", "register": register, "width": 128}]
    elif operation == "extracti128":
        destination = dict(rm)
        destination["width"] = 128
        sources = [{"kind": "vector", "register": register,
                    "width": vector_width}]
    elif operation == "movd":
        destination["width"] = 128
        source = dict(rm)
        source["width"] = 32
        sources = [source]
    elif is_vector and operation not in {"pmovzxbd", "pshufd"}:
        if source_register is None:
            return None
        sources = [{"kind": "vector", "register": source_register,
                    "width": vector_width}, rm]
    else:
        sources = [rm]
        if operation not in {"movdqa", "movdqu", "pmovzxbd", "pshufd"}:
            sources.insert(0, destination)
    value: dict[str, Any] = {
        "destination": destination,
        "encoding_class": encoding,
        "op": "vector." + name,
        "sources": sources,
    }
    if immediate is not None:
        value["immediate"] = immediate
    return {"encoded_size": len(raw), "operations": [value], "rip": "advance"}


def decode_inline_instruction(raw: bytes) -> dict[str, Any] | None:
    """Decode the bounded compiler-emitted tinyconfig inline-asm profile.

    This is deliberately not an arbitrary x86 escape hatch.  It admits only
    instruction families present in the generated inline-asm providers and
    binds the exact encoding into the verifier-visible transition.
    """
    if not raw:
        return None
    encoded = raw.hex()

    def transition(operation: str, instruction_class: str,
                   **fields: Any) -> dict[str, Any]:
        return {
            "encoded_size": len(raw),
            "operations": [{
                "encoding": encoded,
                "instruction_class": instruction_class,
                "op": operation,
                **fields,
            }],
            "rip": "advance",
        }

    # LOCK is admitted only as an atomic read/modify/write leaf.  The exact
    # opcode/modrm/immediate bytes remain part of the transition identity.
    if raw[0] == 0xF0 and len(raw) >= 2:
        body = raw[1:]
        cursor = 1 if body[0] in {0x65, 0x66} else 0
        if cursor < len(body) and 0x40 <= body[cursor] <= 0x4F:
            cursor += 1
        if cursor >= len(body):
            return None
        opcode = body[cursor]
        operation = "atomic.rmw"
        if opcode == 0x0F and cursor + 1 < len(body):
            second = body[cursor + 1]
            operation = {
                0xAB: "atomic.bit-set", 0xB0: "atomic.compare-exchange",
                0xB1: "atomic.compare-exchange", 0xB3: "atomic.bit-reset",
                0xBA: "atomic.bit-immediate", 0xC0: "atomic.exchange-add",
                0xC1: "atomic.exchange-add", 0xC7: "atomic.compare-exchange-wide",
            }.get(second, "")
        elif opcode not in {
                0x01, 0x09, 0x21, 0x29, 0x30, 0x40, 0x48,
                0x80, 0x81, 0x83, 0xFF}:
            operation = ""
        if operation:
            return transition(operation, "atomic-memory",
                              ordering="sequentially-consistent")

    # GS-relative scalar state belongs to the successor per-CPU arena.
    if raw[0] == 0x65 and len(raw) >= 3:
        body = raw[1:]
        cursor = 1 if body[0] == 0x66 else 0
        if cursor < len(body) and 0x40 <= body[cursor] <= 0x4F:
            cursor += 1
        if cursor < len(body) and body[cursor] in {
                0x01, 0x09, 0x21, 0x29, 0x81, 0x83, 0xC6, 0xC7, 0xFF}:
            return transition("percpu.scalar-rmw", "gs-relative-memory",
                              segment="gs")
        if cursor + 1 < len(body) and body[cursor:cursor + 2] in {
                b"\x0f\xb0", b"\x0f\xb1", b"\x0f\xc0", b"\x0f\xc1"}:
            return transition("percpu.atomic-rmw", "gs-relative-memory",
                              segment="gs")

    # SETcc materializes one named RFLAGS predicate into a byte destination.
    cursor = 0
    rex = 0
    if 0x40 <= raw[cursor] <= 0x4F:
        rex = raw[cursor]
        cursor += 1
    if (cursor + 2 < len(raw) and raw[cursor] == 0x0F and
            0x90 <= raw[cursor + 1] <= 0x9F):
        condition = (
            "overflow", "not-overflow", "below", "above-or-equal",
            "equal", "not-equal", "below-or-equal", "above",
            "sign", "not-sign", "parity", "not-parity",
            "less", "greater-or-equal", "less-or-equal", "greater",
        )[raw[cursor + 1] - 0x90]
        if cursor + 3 == len(raw):
            return transition("rflags.materialize", "condition-code",
                              condition=condition, rex=rex)

    # Port I/O has a fixed accumulator/port ABI; no ordinary native policy is
    # hidden behind it.
    port = raw
    width = 32
    if port[0] == 0x66:
        port = port[1:]
        width = 16
    if port and port[0] in {0xE4, 0xE5, 0xEC, 0xED}:
        if len(port) == (2 if port[0] in {0xE4, 0xE5} else 1):
            return transition(
                "device.port-read", "port-io", direction="input",
                port=(port[1] if len(port) == 2 else "dx"),
                width=8 if port[0] in {0xE4, 0xEC} else width)
    if port and port[0] in {0xE6, 0xE7, 0xEE, 0xEF}:
        if len(port) == (2 if port[0] in {0xE6, 0xE7} else 1):
            return transition(
                "device.port-write", "port-io", direction="output",
                port=(port[1] if len(port) == 2 else "dx"),
                width=8 if port[0] in {0xE6, 0xEE} else width)
    if len(raw) == 2 and raw[0] == 0xF3 and 0x6C <= raw[1] <= 0x6F:
        return transition("device.port-string", "port-io",
                          direction="input" if raw[1] < 0x6E else "output",
                          repeat="rcx")
    if (len(raw) == 3 and raw[:2] == b"\xf3\x66" and
            raw[2] in {0x6D, 0x6F}):
        return transition("device.port-string", "port-io",
                          direction="input" if raw[2] == 0x6D else "output",
                          repeat="rcx", width=16)
    if raw in {b"\xa4", b"\xa5", b"\x66\xa5"}:
        return transition("scalar.string-move", "string-memory",
                          repeat="once", width=8 if raw == b"\xa4" else 16)

    # Integer scans, implicit-register multiply/divide, and population count.
    scan = raw
    mandatory = "none"
    if scan[0] in {0xF2, 0xF3}:
        mandatory = "f2" if scan[0] == 0xF2 else "f3"
        scan = scan[1:]
    if scan and 0x40 <= scan[0] <= 0x4F:
        scan = scan[1:]
    if len(scan) >= 3 and scan[:2] == b"\x0f\xbc":
        return transition("scalar.bit-scan-forward", "integer-scan",
                          mandatory_prefix=mandatory)
    if len(scan) >= 3 and scan[:2] == b"\x0f\xbd":
        return transition("scalar.bit-scan-reverse", "integer-scan",
                          mandatory_prefix=mandatory)
    if len(scan) >= 3 and scan[:2] == b"\x0f\xb8" and mandatory == "f3":
        return transition("scalar.population-count", "integer-scan")
    if len(scan) >= 3 and scan[:2] in {
            b"\x0f\xb0", b"\x0f\xb1", b"\x0f\xc0", b"\x0f\xc1"}:
        return transition(
            "scalar.compare-exchange" if scan[1] in {0xB0, 0xB1}
            else "scalar.exchange-add", "read-modify-write")
    arithmetic = raw[1:] if raw[0] == 0x48 else raw
    if len(arithmetic) >= 2 and arithmetic[0] in {0xF6, 0xF7}:
        group = (arithmetic[1] >> 3) & 7
        operation = {4: "scalar.multiply-wide", 6: "scalar.divide-wide"}.get(group)
        if operation:
            return transition(operation, "implicit-register-arithmetic")

    # Descriptor/control/debug register, MMU, timing, monitor, cache and
    # extended-state instructions in this fixed tinyconfig compiler profile.
    exact_system = {
        "0f0007": "segment.read-ldt", "0f00d0": "segment.load-ldt",
        "0f00d8": "segment.load-task", "480f00c8": "segment.read-task",
        "0f0107": "descriptor.read-gdt", "0f010f": "descriptor.read-idt",
        "0f011f": "descriptor.load-idt", "0f013f": "mmu.invalidate-page",
        "0f01c8": "monitor.arm", "0f01c9": "monitor.wait",
        "0f01d0": "xstate.read-control", "0f01d1": "xstate.write-control",
        "0f01e8": "cpu.serialize", "0f01f9": "time.read-tscp",
        "0f01fa": "monitor.arm-extended", "0f01fb": "monitor.wait-extended",
        "0f024424fe": "segment.query-access", "0f09": "cache.writeback-invalidate",
        "0f31": "time.read-tsc", "0f33": "counter.read-performance",
        "660f388207": "mmu.invalidate-pcid", "660faef1": "monitor.timed-pause",
        "f20f00f7": "segment.load-gs", "f30f09": "cache.writeback-no-invalidate",
        "480fc7f1": "random.read", "480fc7f9": "random.seed-read",
        "c4e27849c0": "tile.release", "fb": "interrupt.enable-local",
        "ff28": "control.far-jump-indirect",
    }
    if encoded in exact_system:
        return transition("system." + exact_system[encoded], "system-exact")
    if (len(raw) >= 3 and raw[0] == 0x0F and raw[1] in {0x21, 0x23}):
        return transition("system.debug-register-transfer", "debug-register",
                          direction="read" if raw[1] == 0x21 else "write")
    if raw[0] in {0x8C, 0x8E} and len(raw) >= 2:
        return transition("system.segment-register-transfer", "segment-register",
                          direction="read" if raw[0] == 0x8C else "write")

    # Exact memory operand bytes remain bound while the operation identifies
    # the architectural state resource touched by the instruction.
    state = raw
    prefixes = []
    while state and state[0] in {0x3E, 0x48, 0x66, 0xF2, 0xF3}:
        prefixes.append(state[0])
        state = state[1:]
    if len(state) >= 3 and state[:2] == b"\x0f\xae":
        group = (state[2] >> 3) & 7
        if 0x66 in prefixes and group in {6, 7}:
            operation = "cache.writeback" if group == 6 else "cache.flush-optimized"
        elif 0x3E in prefixes and group == 7:
            operation = "cache.writeback"
        else:
            operation = {
                0: "xstate.fxsave", 1: "xstate.fxrstor", 2: "xstate.ldmxcsr",
                3: "cache.flush", 4: "xstate.xsave", 5: "xstate.xrstor",
                6: "xstate.xsaveopt", 7: "cache.flush",
            }.get(group)
        if operation:
            return transition("system." + operation, "extended-state-memory",
                              prefixes=prefixes)
    if len(state) >= 3 and state[:2] == b"\x0f\xc7":
        group = (state[2] >> 3) & 7
        operation = {3: "xstate.xrstors", 4: "xstate.xsavec",
                     5: "xstate.xsaves"}.get(group)
        if operation:
            return transition("system." + operation, "extended-state-memory",
                              prefixes=prefixes)
    if len(state) >= 3 and state[:2] == b"\x0f\x0d":
        return transition("system.cache-prefetch-write", "cache-memory")

    # The bounded x87/MMX seed is represented as exact FPU-state transitions;
    # no host FPU object or donor save area is referenced by this binding.
    if raw == b"\x9b":
        return transition("system.fpu-wait", "legacy-fpu")
    fpu = raw[1:] if raw[0] == 0x9B and len(raw) > 1 else raw
    if fpu and (0xD8 <= fpu[0] <= 0xDF or fpu == b"\x0f\x77"):
        return transition("system.fpu-state-transition", "legacy-fpu")
    return None


def semantic_lowering_kind(family: Mapping[str, Any]) -> str:
    capabilities = family["capabilities"]
    hardware = any(value.startswith(("cpu.", "hardware.", "device."))
                   for value in capabilities)
    return ("verified-koperation-leaf-binding" if hardware else
            "canonical-bpf-semantic-component")


def symbol_inventory(image: whole_image.ElfImage, symbol_type: int) -> list[dict[str, Any]]:
    return sorted(
        ({"bind": symbol["bind"], "name": symbol["name"],
          "section": image.sections[symbol["section_index"]]["name"],
          "size": symbol["size"]}
         for symbol in image.symbols
         if symbol["type"] == symbol_type and symbol["size"] and
         symbol["section_index"] < len(image.sections) and symbol["name"]),
        key=lambda item: (item["name"], item["section"], item["size"]),
    )


def function_entities(image: whole_image.ElfImage, unit: Mapping[str, Any]) \
        -> list[dict[str, Any]]:
    grouped: dict[tuple[int, int, int], list[Mapping[str, Any]]] = \
        collections.defaultdict(list)
    for symbol in image.symbols:
        if (symbol["type"] != whole_image.STT_FUNC or not symbol["size"] or
                symbol["section_index"] >= len(image.sections) or
                not symbol["name"]):
            continue
        section = image.sections[symbol["section_index"]]
        if (not section["flags"] & whole_image.SHF_ALLOC or
                not section["flags"] & whole_image.SHF_EXECINSTR or
                section["flags"] & whole_image.SHF_WRITE):
            fail(f"assembly function is outside immutable executable text: "
                 f"{unit['member']}:{symbol['name']}")
        grouped[(symbol["section_index"], symbol["address"],
                 symbol["size"])].append(symbol)
    result = []
    for (section_index, address, size), symbols in sorted(grouped.items()):
        section = image.sections[section_index]
        raw = image.bytes_at(section, address, size)
        aliases = sorted({symbol["name"] for symbol in symbols})
        result.append({
            "id": whole_image.stable_id(
                "tinyconfig-assembly-function-v1", unit["id"], section_index,
                address, size, whole_image.sha256_bytes(raw)),
            "section_index": section_index,
            "section": section["name"],
            "address": address,
            "size": size,
            "sha256": whole_image.sha256_bytes(raw),
            "aliases": aliases,
            "owner": "generated-assembly-component",
            "native_fallback": 0,
        })
    return result


def state_entities(image: whole_image.ElfImage, unit: Mapping[str, Any]) \
        -> list[dict[str, Any]]:
    result = []
    for symbol in image.symbols:
        if (symbol["type"] != whole_image.STT_OBJECT or not symbol["size"] or
                symbol["section_index"] >= len(image.sections) or
                not symbol["name"]):
            continue
        section = image.sections[symbol["section_index"]]
        if not section["flags"] & whole_image.SHF_ALLOC:
            fail(f"assembly state is outside allocatable storage: "
                 f"{unit['member']}:{symbol['name']}")
        raw = image.bytes_at(section, symbol["address"], symbol["size"])
        result.append({
            "id": whole_image.stable_id(
                "tinyconfig-assembly-state-v1", unit["id"],
                symbol["name"], symbol["section_index"], symbol["address"],
                symbol["size"], whole_image.sha256_bytes(raw)),
            "name": symbol["name"],
            "bind": symbol["bind"],
            "section_index": symbol["section_index"],
            "section": section["name"],
            "address": symbol["address"],
            "size": symbol["size"],
            "sha256": whole_image.sha256_bytes(raw),
            "owner": "canonical-successor-state-arena",
            "donor_resource": False,
        })
    return sorted(result, key=lambda item: (item["name"], item["section_index"],
                                             item["address"], item["size"]))


def executable_entry_points(
        image: whole_image.ElfImage, unit: Mapping[str, Any],
        functions: Sequence[Mapping[str, Any]]) -> list[dict[str, Any]]:
    """Retain every external asm entry, including zero-sized STT_NOTYPE roots."""
    result = []
    seen: dict[str, tuple[int, int]] = {}
    for symbol in image.symbols:
        if (not symbol["name"] or
                (symbol["type"] != whole_image.STT_FUNC and not
                 (symbol["type"] == whole_image.STT_NOTYPE and
                  symbol["bind"] in {whole_image.STB_GLOBAL,
                                     whole_image.STB_WEAK})) or
                symbol["section_index"] >= len(image.sections)):
            continue
        section = image.sections[symbol["section_index"]]
        if (not section["flags"] & whole_image.SHF_ALLOC or
                not section["flags"] & whole_image.SHF_EXECINSTR or
                section["flags"] & whole_image.SHF_WRITE or
                not section["address"] <= symbol["address"] <
                section["address"] + section["size"]):
            continue
        location = (symbol["section_index"], symbol["address"])
        previous = seen.setdefault(symbol["name"], location)
        if previous != location:
            fail(f"assembly entry name has multiple definitions in one object: "
                 f"{unit['member']}:{symbol['name']}")
        owners = [value["id"] for value in functions
                  if value["section_index"] == symbol["section_index"] and
                  value["address"] <= symbol["address"] <
                  value["address"] + value["size"]]
        if len(set(owners)) > 1:
            fail("assembly entry belongs to overlapping function extents")
        section_owner = whole_image.stable_id(
            "tinyconfig-assembly-executable-section-v1", unit["id"],
            section["index"], section["name"], section["size"],
            whole_image.sha256_bytes(image.section_bytes(section)))
        result.append({
            "id": whole_image.stable_id(
                "tinyconfig-assembly-entry-v1", unit["id"], symbol["name"],
                symbol["section_index"], symbol["address"], symbol["bind"],
                symbol["type"]),
            "name": symbol["name"],
            "bind": symbol["bind"],
            "symbol_type": symbol["type"],
            "section_index": symbol["section_index"],
            "section": section["name"],
            "address": symbol["address"],
            "owner_entity_id": owners[0] if owners else section_owner,
            "owner": "generated-assembly-semantic-component-entry",
            "native_fallback": 0,
        })
    return sorted(result, key=lambda item: (item["name"], item["section_index"],
                                             item["address"]))


def relocation_records(image: whole_image.ElfImage,
                       unit: Mapping[str, Any]) -> list[dict[str, Any]]:
    result = []
    for value in image.relocations:
        result.append({
            **value,
            "id": whole_image.stable_id(
                "tinyconfig-assembly-relocation-v1", unit["id"],
                value["table"], value["index"], value["target_section"],
                value["offset"], value["type"], value["symbol"],
                value["addend"] if value["addend"] is not None else "implicit"),
        })
    return result


def relocation_for_range(relocations: Sequence[Mapping[str, Any]],
                         section: str, start: int, size: int) -> list[str]:
    return sorted(
        value["id"] for value in relocations
        if value["target_section"] == section and
        start <= value["offset"] < start + size)


def code_owner(functions: Sequence[Mapping[str, Any]], section_index: int,
               address: int, size: int, section_identity: str) -> str:
    owners = [value["id"] for value in functions
              if value["section_index"] == section_index and
              value["address"] <= address and
              address + size <= value["address"] + value["size"]]
    if len(set(owners)) > 1:
        fail("assembly instruction belongs to overlapping function extents")
    return owners[0] if owners else section_identity


def instruction_record(unit: Mapping[str, Any], section: Mapping[str, Any],
                       address: int, raw: bytes, mnemonic: str, operands: str,
                       owner: str, relocations: Sequence[str],
                       semantic: tuple[Mapping[str, Any], Mapping[str, Any]] | None,
                       excluded: tuple[Mapping[str, Any], str] | None) \
        -> dict[str, Any]:
    raw_sha = whole_image.sha256_bytes(raw)
    if semantic is not None:
        family, transition = semantic
        status = "semantic-binding-complete"
        reason = ""
        semantic_family = family["id"]
        lowering_kind = semantic_lowering_kind(family)
        transition_value: Mapping[str, Any] | None = transition
        graph_resolution = "required" if relocations else "not-required"
    else:
        status = "equivalence-proof-required"
        reason = ("runtime-relocation-resolution-required" if relocations else
                  excluded[1] if excluded is not None else
                  "semantic-family-missing")
        semantic_family = semantic[0]["id"] if semantic is not None else None
        lowering_kind = (semantic_lowering_kind(semantic[0])
                         if semantic is not None else None)
        transition_value = semantic[1] if semantic is not None else None
        graph_resolution = "required" if relocations else "not-required"
    descriptor = whole_image.stable_id(
        "tinyconfig-koperation-instruction-v1", unit["id"],
        section["index"], address, raw_sha, semantic_family or "unbound",
        source_component.canonical(transition_value).decode("ascii")
        if transition_value is not None else "unbound",
        *relocations)
    return {
        "id": descriptor,
        "unit_id": unit["id"],
        "owner_entity_id": owner,
        "section_index": section["index"],
        "section": section["name"],
        "address": address,
        "size": len(raw),
        "sha256": raw_sha,
        "encoding": raw.hex(),
        "mnemonic": mnemonic,
        "operands_sha256": whole_image.sha256_bytes(operands.encode("utf-8")),
        "semantic_family": semantic_family,
        "lowering_kind": lowering_kind,
        "transition": transition_value,
        "relocation_ids": list(relocations),
        "graph_resolution": graph_resolution,
        "proof_status": status,
        "unresolved_reason": reason,
        "verifier_admission": "required",
        "native_fallback": 0,
    }


def raw_gap_record(unit: Mapping[str, Any], section: Mapping[str, Any],
                   address: int, raw: bytes, owner: str,
                   relocations: Sequence[str]) -> dict[str, Any]:
    return {
        "id": whole_image.stable_id(
            "tinyconfig-koperation-raw-gap-v1", unit["id"], section["index"],
            address, whole_image.sha256_bytes(raw), *relocations),
        "unit_id": unit["id"],
        "owner_entity_id": owner,
        "section_index": section["index"],
        "section": section["name"],
        "address": address,
        "size": len(raw),
        "sha256": whole_image.sha256_bytes(raw),
        "encoding": raw.hex(),
        "mnemonic": ".raw-gap",
        "operands_sha256": whole_image.sha256_bytes(b""),
        "semantic_family": None,
        "lowering_kind": None,
        "transition": None,
        "relocation_ids": list(relocations),
        "graph_resolution": "required" if relocations else "not-required",
        "proof_status": "equivalence-proof-required",
        "unresolved_reason": "objdump-byte-gap",
        "verifier_admission": "required",
        "native_fallback": 0,
    }


def code_records(image: whole_image.ElfImage, unit: Mapping[str, Any],
                 functions: Sequence[Mapping[str, Any]],
                 relocations: Sequence[Mapping[str, Any]], objdump: pathlib.Path,
                 families: Sequence[Mapping[str, Any]], target_ids: set[str]) \
        -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
    executable = image.executable_sections()
    names = [section["name"] for section in executable]
    if len(names) != len(set(names)):
        fail(f"duplicate executable section names are not objdump-addressable: "
             f"{unit['member']}")
    decoded: dict[str, list[tuple[int, bytes, str, str]]] = \
        collections.defaultdict(list)
    for kind, value in whole_image.run_objdump(image, objdump):
        if kind == "instruction":
            section_name, address, raw, mnemonic, operands = value
            decoded[section_name].append((address, raw, mnemonic, operands))
    records: list[dict[str, Any]] = []
    sections: list[dict[str, Any]] = []
    for section in executable:
        section_identity = whole_image.stable_id(
            "tinyconfig-assembly-executable-section-v1", unit["id"],
            section["index"], section["name"], section["size"],
            whole_image.sha256_bytes(image.section_bytes(section)))
        values = sorted(decoded.get(section["name"], []), key=lambda item: item[0])
        cursor = section["address"]
        for address, raw, mnemonic, operands in values:
            if address < cursor:
                fail(f"overlapping objdump instructions in {unit['member']}:"
                     f"{section['name']}")
            if address > section["address"] + section["size"] or \
                    len(raw) > section["address"] + section["size"] - address:
                fail("objdump instruction escapes executable section")
            if address > cursor:
                gap = image.bytes_at(section, cursor, address - cursor)
                owner = code_owner(functions, section["index"], cursor,
                                   len(gap), section_identity)
                bound = relocation_for_range(relocations, section["name"],
                                             cursor - section["address"], len(gap))
                records.append(raw_gap_record(
                    unit, section, cursor, gap, owner, bound))
            owner = code_owner(functions, section["index"], address,
                               len(raw), section_identity)
            bound = relocation_for_range(
                relocations, section["name"],
                address - section["address"], len(raw))
            semantic = decode_target_instruction(raw, families, target_ids)
            excluded = whole_image_pages.excluded_instruction(raw, families)
            records.append(instruction_record(
                unit, section, address, raw, mnemonic, operands, owner, bound,
                semantic, excluded))
            cursor = address + len(raw)
        end = section["address"] + section["size"]
        if cursor < end:
            gap = image.bytes_at(section, cursor, end - cursor)
            owner = code_owner(functions, section["index"], cursor,
                               len(gap), section_identity)
            bound = relocation_for_range(relocations, section["name"],
                                         cursor - section["address"], len(gap))
            records.append(raw_gap_record(unit, section, cursor, gap, owner, bound))
        sections.append({
            "id": section_identity,
            "section_index": section["index"],
            "section": section["name"],
            "address": section["address"],
            "size": section["size"],
            "sha256": whole_image.sha256_bytes(image.section_bytes(section)),
            "owner": "generated-koperation-closure",
        })
    return records, sections


def compile_assembly_unit(unit: Mapping[str, Any], kernel_out: pathlib.Path,
                          objdump: pathlib.Path,
                          families: Sequence[Mapping[str, Any]],
                          target_ids: set[str]) \
        -> tuple[dict[str, Any], list[dict[str, Any]]]:
    object_path = regular_within(kernel_out / unit["member"], kernel_out,
                                 "assembly Kbuild object")
    if source_component.sha256_file(object_path) != unit["object_sha256"]:
        fail(f"assembly object identity changed: {unit['member']}")
    return compile_semantic_object({**unit, "inventory_audit": True},
                                   object_path, objdump, families,
                                   target_ids)


def compile_semantic_object(unit: Mapping[str, Any], object_path: pathlib.Path,
                            objdump: pathlib.Path,
                            families: Sequence[Mapping[str, Any]],
                            target_ids: set[str]) \
        -> tuple[dict[str, Any], list[dict[str, Any]]]:
    with whole_image.ElfImage(
            object_path, unit["member"],
            allow_duplicate_section_names=True) as image:
        if image.machine != whole_image.EM_X86_64 or image.elf_type != whole_image.ET_REL:
            fail(f"assembly object is not relocatable x86_64: {unit['member']}")
        if (unit.get("inventory_audit") is True and
                (symbol_inventory(image, whole_image.STT_FUNC) != unit["functions"] or
                 symbol_inventory(image, whole_image.STT_OBJECT) != unit["states"] or
                 len(image.relocations) != unit["relocations"])):
            fail(f"assembly object entities differ from inventory: {unit['member']}")
        functions = function_entities(image, unit)
        entry_points = executable_entry_points(image, unit, functions)
        states = state_entities(image, unit)
        relocations = relocation_records(image, unit)
        instructions, sections = code_records(
            image, unit, functions, relocations, objdump, families, target_ids)
    bound = sum(value["proof_status"] == "semantic-binding-complete"
                for value in instructions)
    unresolved = len(instructions) - bound
    return ({
        "id": unit["id"],
        "member": unit["member"],
        "source": unit["source"],
        "source_sha256": unit["source_sha256"],
        "object_sha256": unit["object_sha256"],
        "origin_kind": unit.get("origin_kind", "kbuild-assembly-translation-unit"),
        "classification": ("koperation-semantic-closure" if not unresolved else
                           "koperation-semantic-closure-incomplete"),
        "functions": functions,
        "entry_points": entry_points,
        "states": states,
        "executable_sections": sections,
        "relocations": relocations,
        "counts": {
            "functions": len(functions),
            "entry_points": len(entry_points),
            "states": len(states),
            "executable_sections": len(sections),
            "instructions_and_raw_gaps": len(instructions),
            "semantic_bindings": bound,
            "unresolved_semantics": unresolved,
            "relocations": len(relocations),
        },
        "native_fallback": 0,
        "publication_ready": False,
        "execution_ready": False,
    }, instructions)


def llvm_quoted_bytes(value: str) -> bytes:
    if not value.startswith('module asm "') or not value.endswith('"'):
        fail("LLVM module assembly line is malformed")
    text = value[len('module asm "'):-1]
    result = bytearray()
    cursor = 0
    while cursor < len(text):
        character = text[cursor]
        if character != "\\":
            code = ord(character)
            if code > 0x7F:
                fail("LLVM module assembly contains non-ASCII source")
            result.append(code)
            cursor += 1
            continue
        if cursor + 2 >= len(text) or not re.fullmatch(
                r"[0-9A-Fa-f]{2}", text[cursor + 1:cursor + 3]):
            fail("LLVM module assembly escape is not a byte escape")
        result.append(int(text[cursor + 1:cursor + 3], 16))
        cursor += 3
    return bytes(result)


def compile_module_asm_unit(
        source_record: Mapping[str, Any], source_closure: pathlib.Path,
        stage: pathlib.Path, clang: pathlib.Path, objdump: pathlib.Path,
        families: Sequence[Mapping[str, Any]], target_ids: set[str]) \
        -> tuple[dict[str, Any], list[dict[str, Any]]]:
    llvm_value = source_record.get("llvm")
    obligations = source_record.get("module_asm_obligations")
    if not isinstance(llvm_value, dict) or not isinstance(obligations, list) or \
            not obligations:
        fail("module assembly source record is invalid")
    llvm_path = regular_within(
        source_closure / llvm_value["file"], source_closure,
        "module assembly LLVM source")
    if (source_component.sha256_file(llvm_path) != llvm_value["sha256"] or
            llvm_path.stat().st_size != llvm_value["bytes"]):
        fail("module assembly LLVM source identity changed")
    lines = llvm_path.read_text(encoding="ascii").splitlines()
    selected = [(number, line) for number, line in enumerate(lines, 1)
                if line.startswith('module asm "')]
    if ([number for number, _ in selected] !=
            [value["line"] for value in obligations] or
            any(source_component.stable_id("llvm-module-asm-v1", line) !=
                obligation["obligation_sha256"]
                for (_, line), obligation in zip(selected, obligations))):
        fail("module assembly obligation identity changed")
    # Each LLVM ``module asm`` record is one assembler line even when Clang's
    # quoted payload ends in alignment tabs rather than an explicit LF.
    raw = b"".join(llvm_quoted_bytes(line) + b"\n" for _, line in selected)
    identity = source_component.stable_id(
        "tinyconfig-llvm-module-asm-v1", source_record["id"],
        source_component.sha256_bytes(raw),
        *(value["obligation_sha256"] for value in obligations))
    name = identity.removeprefix("sha256:")
    source_path = stage / "module-asm" / (name + ".S")
    object_path = stage / "module-asm" / (name + ".o")
    source_path.write_bytes(raw)
    ok, detail = target_source_closure.invoke(
        [str(clang), "-target", "x86_64-linux-gnu", "-x", "assembler", "-c",
         str(source_path), "-o", str(object_path)], stage)
    if not ok:
        fail(f"LLVM module assembly isolation failed for "
             f"{source_record['member']}: {detail[:1024]}")
    unit = {
        "id": identity,
        "member": "module-asm/" + source_record["member"],
        "source": source_record["source"] + "#llvm-module-asm",
        "source_sha256": source_component.sha256_bytes(raw),
        "object_sha256": source_component.sha256_file(object_path),
        "origin_kind": "llvm-module-assembly",
        "inventory_audit": False,
    }
    record, instructions = compile_semantic_object(
        unit, object_path, objdump, families, target_ids)
    record["generated_object"] = {
        "file": object_path.relative_to(stage).as_posix(),
        "bytes": object_path.stat().st_size,
        "sha256": source_component.sha256_file(object_path),
    }
    record["generated_source"] = {
        "file": source_path.relative_to(stage).as_posix(),
        "bytes": source_path.stat().st_size,
        "sha256": source_component.sha256_file(source_path),
    }
    record["source_unit_id"] = source_record["id"]
    record["source_object_sha256"] = source_record["object_sha256"]
    record["module_asm_obligations"] = obligations
    return record, instructions


def inline_koperation_descriptors(
        records: Mapping[str, Mapping[str, Any]]) -> list[dict[str, Any]]:
    """Return one exact descriptor for every generated inline KOperation."""
    grouped: dict[str, list[dict[str, Any]]] = collections.defaultdict(list)
    for record in records.values():
        for value in record.get("lowered_inline_asm", []):
            if not isinstance(value, dict) or not isinstance(value.get("symbol"), str):
                fail("source closure has a malformed inline KOperation descriptor")
            grouped[value["symbol"]].append(value)
    result = []
    for symbol, values in sorted(grouped.items()):
        normalized = {
            source_component.canonical({key: item for key, item in value.items()
                                        if key != "line"})
            for value in values
        }
        if len(normalized) != 1:
            fail(f"inline KOperation descriptor is ambiguous: {symbol}")
        descriptor = json.loads(next(iter(normalized)))
        if (descriptor.get("symbol") != symbol or
                descriptor.get("descriptor_identity") !=
                "sha256:" + symbol.removeprefix("__ebpfos_koperation_") or
                descriptor.get("qualifiers") not in {"", "sideeffect"} or
                not isinstance(descriptor.get("template"), str) or
                not isinstance(descriptor.get("constraints"), str) or
                not isinstance(descriptor.get("signature"), str) or
                descriptor.get("abi") not in {"direct", "typed-frame"} or
                not isinstance(descriptor.get("arguments"), list)):
            fail(f"inline KOperation descriptor envelope is invalid: {symbol}")
        result.append(descriptor)
    special: dict[str, list[tuple[str, dict[str, Any]]]] = collections.defaultdict(list)
    for record in records.values():
        for key in ("named_register_koperations", "context_koperations"):
            for value in record.get(key, []):
                if not isinstance(value, dict) or not isinstance(value.get("symbol"), str):
                    fail("source closure has a malformed intrinsic KOperation")
                special[value["symbol"]].append((key, value))
    for symbol, values in sorted(special.items()):
        normalized = {
            source_component.canonical({key: item for key, item in value.items()
                                        if key != "line"})
            for _, value in values
        }
        kinds = {key for key, _ in values}
        if len(normalized) != 1 or len(kinds) != 1:
            fail(f"intrinsic KOperation descriptor is ambiguous: {symbol}")
        source_descriptor = json.loads(next(iter(normalized)))
        kind = next(iter(kinds))
        operation = source_descriptor["operation"]
        if kind == "named_register_koperations":
            value_type = source_descriptor.get("value_type")
            register = source_descriptor.get("register")
            if value_type != "i64" or register != "rsp" or operation not in {
                    "read", "write"}:
                fail("named-register KOperation profile is unsupported")
            signature = "i64()" if operation == "read" else "void(i64)"
            arguments = ([] if operation == "read" else [{
                "llvm_prefix": "i64", "type": "i64", "value": "dynamic",
                "value_kind": "dynamic",
            }])
            template = ("movq %rsp, $0" if operation == "read" else
                        "movq $0, %rsp")
            constraints = "=r" if operation == "read" else "r,~{rsp},~{memory}"
        elif kind == "context_koperations" and operation in {
                "frameaddress.p0", "returnaddress"}:
            signature = "ptr(i32)"
            arguments = [{
                "llvm_prefix": "i32", "type": "i32", "value": "dynamic",
                "value_kind": "dynamic",
            }]
            template = ("movq %rbp, $0" if operation == "frameaddress.p0" else
                        "movq (%rsp), $0")
            constraints = "=r,r,~{memory}"
        else:
            fail("context KOperation profile is unsupported")
        descriptor = {
            **source_descriptor,
            "signature": signature,
            "arguments": arguments,
            "argument_profile": [
                f"{value['value_kind']}:{value['type']}:{value['value']}:"
                f"{value['llvm_prefix']}" for value in arguments],
            "qualifiers": "sideeffect",
            "template": template,
            "constraints": constraints,
            "template_sha256": source_component.sha256_bytes(template.encode()),
            "constraints_sha256": source_component.sha256_bytes(
                constraints.encode()),
            "source_binding_kind": kind,
            "source_semantic_descriptor": source_descriptor,
        }
        result.append(descriptor)
    result.sort(key=lambda item: item["symbol"])
    if not result:
        fail("source closure has no inline KOperation descriptors")
    return result


def split_inline_signature(signature: str) -> tuple[str, list[str], int | None]:
    branch_destinations = None
    if signature.startswith("branch:"):
        value = signature.removeprefix("branch:")
        match = re.fullmatch(r"(.+)\(([^()]*)\)/(\d+)", value)
        if match is None:
            fail(f"inline KOperation branch signature is malformed: {signature}")
        return_type, arguments, destinations = match.groups()
        branch_destinations = int(destinations)
        if branch_destinations < 2:
            fail("inline KOperation branch has fewer than two destinations")
    else:
        value = signature.removeprefix("sret:")
        match = re.fullmatch(r"(.+)\(([^()]*)\)", value)
        if match is None:
            fail(f"inline KOperation signature is malformed: {signature}")
        return_type, arguments = match.groups()
    argument_types = [] if not arguments else arguments.split(",")
    if (return_type != "void" and
            not (target_source_closure.LLVM_LEAF_TYPE.fullmatch(return_type) or
                 return_type.startswith("{"))):
        fail(f"inline KOperation return type is unsupported: {return_type}")
    if any(target_source_closure.LLVM_LEAF_TYPE.fullmatch(value) is None
           for value in argument_types):
        fail("inline KOperation argument signature is not leaf-typed")
    return return_type, argument_types, branch_destinations


def inline_consuming_constraints(constraints: str) -> list[str]:
    values = [] if not constraints else constraints.split(",")
    return [value for value in values
            if value.startswith("=*") or not value.startswith(("=", "~", "!"))]


def llvm_alignment(value_type: str) -> int:
    if value_type == "ptr" or value_type.startswith("{"):
        return 8
    if not value_type.startswith("i"):
        fail(f"inline KOperation alignment type is unsupported: {value_type}")
    return min(8, max(1, int(value_type[1:]) // 8))


def inline_operand_values(
        descriptor: Mapping[str, Any], values: Sequence[str]) \
        -> tuple[list[str], list[str]]:
    arguments = descriptor["arguments"]
    consuming = inline_consuming_constraints(descriptor["constraints"])
    if len(arguments) != len(values) or len(consuming) != len(arguments):
        fail(f"inline KOperation constraint arity changed: {descriptor['symbol']}")
    declarations = []
    operands = []
    for index, (argument, value, constraint) in enumerate(
            zip(arguments, values, consuming)):
        if (not isinstance(argument, dict) or
                argument.get("type") not in {"ptr", "i8", "i16", "i32", "i64"} or
                argument.get("value_kind") not in {"constant", "dynamic"} or
                not isinstance(argument.get("llvm_prefix"), str)):
            fail("inline KOperation argument descriptor is malformed")
        prefix = argument["llvm_prefix"]
        if argument["value_kind"] == "constant":
            operand = argument["value"]
        elif constraint == "i":
            if argument["type"] != "ptr":
                fail("dynamic immediate KOperation operand is not relocatable pointer")
            name = ("__ebpfos_koperation_operand_" +
                    descriptor["symbol"].removeprefix("__ebpfos_koperation_") +
                    "_" + str(index))
            declarations.append(
                f"@{name} = dso_local global i8 0, "
                'section ".ebpfos.koperation.operands", align 1')
            operand = "@" + name
        else:
            operand = value
        operands.append(f"{prefix} {operand}")
    return operands, declarations


def frame_loads(frame: str, frame_type: str, argument_types: Sequence[str],
                first_field: int) -> tuple[list[str], list[str]]:
    lines = []
    values = []
    for index, value_type in enumerate(argument_types):
        pointer = f"%argument.pointer.{index}"
        value = f"%argument.{index}"
        lines.extend((
            f"  {pointer} = getelementptr inbounds {frame_type}, ptr {frame}, "
            f"i32 0, i32 {first_field + index}",
            f"  {value} = load {value_type}, ptr {pointer}, "
            f"align {llvm_alignment(value_type)}",
        ))
        values.append(value)
    return lines, values


def inline_koperation_definition(descriptor: Mapping[str, Any]) \
        -> tuple[str, list[str]]:
    """Generate the exact provider ABI around one original inline-asm body."""
    return_type, argument_types, destinations = split_inline_signature(
        descriptor["signature"])
    symbol = descriptor["symbol"]
    aggregate = descriptor["signature"].startswith("sret:")
    framed = descriptor["abi"] == "typed-frame"
    branch = destinations is not None
    if branch and framed:
        fail("framed inline KOperation branch ABI is not implemented")
    if framed:
        frame_members = ([return_type] if return_type != "void" else []) + \
            list(argument_types)
        frame_type = "{ " + ", ".join(frame_members) + " }"
        header = f"define dso_local void @{symbol}(ptr %frame) #0 align 1 {{"
        loads, values = frame_loads(
            "%frame", frame_type, argument_types,
            1 if return_type != "void" else 0)
        lines = [header, "entry:", *loads]
    elif branch and return_type != "void":
        parameters = ["ptr %result"] + [
            f"{value_type} %argument.{index}"
            for index, value_type in enumerate(argument_types)]
        lines = [f"define dso_local void @{symbol}({', '.join(parameters)}) #0 align 1 {{",
                 "entry:"]
        values = [f"%argument.{index}" for index in range(len(argument_types))]
    elif aggregate:
        parameters = ["ptr %result"] + [
            f"{value_type} %argument.{index}"
            for index, value_type in enumerate(argument_types)]
        lines = [f"define dso_local void @{symbol}({', '.join(parameters)}) #0 align 1 {{",
                 "entry:"]
        values = [f"%argument.{index}" for index in range(len(argument_types))]
    else:
        parameters = [f"{value_type} %argument.{index}"
                      for index, value_type in enumerate(argument_types)]
        provider_return = "i32" if branch else return_type
        lines = [f"define dso_local {provider_return} @{symbol}"
                 f"({', '.join(parameters)}) #0 align 1 {{", "entry:"]
        values = [f"%argument.{index}" for index in range(len(argument_types))]
    operands, declarations = inline_operand_values(descriptor, values)
    qualifier = (" " + descriptor["qualifiers"]
                 if descriptor["qualifiers"] else "")
    call = (f"asm{qualifier} \"{descriptor['template']}\", "
            f"\"{descriptor['constraints']}\"({', '.join(operands)})")
    if branch:
        assert destinations is not None
        indirect = [f"indirect.{index}" for index in range(1, destinations)]
        assignment = "%asm.result = " if return_type != "void" else ""
        labels = ", ".join("label %" + value for value in indirect)
        lines.append(f"  {assignment}callbr {return_type} {call} "
                     f"to label %fallthrough [ {labels} ]")
        for index, label in enumerate(["fallthrough", *indirect]):
            lines.append(f"{label}:")
            if return_type != "void":
                lines.append(f"  store {return_type} %asm.result, ptr %result, "
                             f"align {llvm_alignment(return_type)}")
            if return_type != "void":
                lines.append(f"  %selector.pointer.{index} = getelementptr "
                             f"inbounds {{ {return_type}, i32 }}, ptr %result, "
                             f"i32 0, i32 1")
                lines.append(f"  store i32 {index}, ptr %selector.pointer.{index}, "
                             "align 4")
                lines.append("  ret void")
            else:
                lines.append(f"  ret i32 {index}")
    else:
        assignment = "%asm.result = " if return_type != "void" else ""
        lines.append(f"  {assignment}call {return_type} {call}")
        if aggregate or framed:
            if return_type != "void":
                output = "%frame" if framed else "%result"
                lines.append(f"  store {return_type} %asm.result, ptr {output}, "
                             f"align {llvm_alignment(return_type)}")
            lines.append("  ret void")
        elif return_type == "void":
            lines.append("  ret void")
        else:
            lines.append(f"  ret {return_type} %asm.result")
    lines.append("}")
    return "\n".join(lines), declarations


def inline_koperation_module(descriptors: Sequence[Mapping[str, Any]]) -> str:
    definitions = []
    declarations: set[str] = set()
    named_types: set[str] = set()
    for descriptor in descriptors:
        definition, external = inline_koperation_definition(descriptor)
        definitions.append(definition)
        declarations.update(external)
        for argument in descriptor["arguments"]:
            named_types.update(re.findall(r"%[-\w.]+", argument["llvm_prefix"]))
    lines = [
        "; Generated exact tinyconfig inline-KOperation providers",
        'target triple = "x86_64-unknown-linux-gnu"',
        "",
        *(f"{name} = type opaque" for name in sorted(named_types)),
        *([""] if named_types else []),
        *sorted(declarations),
        *([""] if declarations else []),
        "\n\n".join(definitions),
        "",
        'attributes #0 = { noinline nounwind "no-red-zone"="true" }',
        "",
    ]
    return "\n".join(lines)


def compile_inline_koperations(
        descriptors: Sequence[Mapping[str, Any]], stage: pathlib.Path,
        clang: pathlib.Path, objdump: pathlib.Path,
        families: Sequence[Mapping[str, Any]], target_ids: set[str]) \
        -> tuple[dict[str, Any], list[dict[str, Any]]]:
    llvm_path = stage / "inline-koperations.ll"
    object_path = stage / "inline-koperations.o"
    llvm_path.write_text(inline_koperation_module(descriptors), encoding="ascii")
    ok, detail = target_source_closure.invoke(
        [str(clang), "-target", "x86_64-linux-gnu", "-O2", "-x", "ir", "-c",
         str(llvm_path), "-o", str(object_path)], stage)
    if not ok:
        fail(f"inline KOperation native emission failed: {detail[:4096]}")
    source_sha = source_component.sha256_file(llvm_path)
    identity = source_component.stable_id(
        "tinyconfig-inline-koperation-module-v1", source_sha,
        *(value["descriptor_identity"] for value in descriptors))
    unit = {
        "id": identity,
        "member": "generated/inline-koperations.o",
        "source": "generated/inline-koperations.ll",
        "source_sha256": source_sha,
        "object_sha256": source_component.sha256_file(object_path),
        "origin_kind": "generated-inline-koperation-providers",
        "inventory_audit": False,
    }
    record, instructions = compile_semantic_object(
        unit, object_path, objdump, families, target_ids)
    aliases = {alias for function in record["functions"]
               for alias in function["aliases"]}
    expected = {value["symbol"] for value in descriptors}
    if aliases != expected:
        missing = sorted(expected - aliases)[:8]
        extra = sorted(aliases - expected)[:8]
        fail(f"inline KOperation object symbol mismatch: missing={missing} extra={extra}")
    record["generated_koperation_descriptors"] = list(descriptors)
    record["generated_source"] = {
        "file": llvm_path.relative_to(stage).as_posix(),
        "bytes": llvm_path.stat().st_size,
        "sha256": source_sha,
    }
    record["generated_object"] = {
        "file": object_path.relative_to(stage).as_posix(),
        "bytes": object_path.stat().st_size,
        "sha256": source_component.sha256_file(object_path),
    }
    return record, instructions


def generate(args: argparse.Namespace) -> dict[str, Any]:
    kernel_out = pathlib.Path(args.kernel_out).resolve()
    inventory = pathlib.Path(args.inventory).resolve()
    source_closure = pathlib.Path(args.source_closure).resolve()
    semantics_path = pathlib.Path(args.semantics).resolve()
    extension_paths = [pathlib.Path(value).resolve()
                       for value in args.semantic_extension]
    output = pathlib.Path(args.output).resolve()
    objdump = pathlib.Path(args.objdump).resolve()
    clang = source_component.tool(args.clang_x86)
    if (not output.parent.is_dir() or output.exists() or
            not objdump.is_file() or objdump.is_symlink() or
            not os.access(objdump, os.X_OK)):
        fail("output/tool boundary is invalid")
    inventory_manifest, units = target_source_closure.input_units(inventory)
    source_manifest, source_records = closure_records(source_closure)
    if (source_manifest["inputs"]["inventory_manifest_sha256"] !=
            source_component.sha256_file(inventory / "whole-image.manifest.json")):
        fail("source closure does not bind the supplied inventory")
    assembly = [unit for unit in units if unit["language"] == "assembly"]
    if not assembly:
        fail("tinyconfig inventory has no assembly closure")
    for unit in assembly:
        record = source_records.get(unit["id"])
        if (record is None or record.get("classification") != "koperation-required" or
                record.get("native_fallback") != 0):
            fail("assembly unit is missing its source-closure KOperation obligation")
    semantic_value = whole_image_pages.semantics(semantics_path)
    extension: list[dict[str, Any]] = []
    target_ids: set[str] = set()
    for extension_path in extension_paths:
        values, ids = target_semantics(
            extension_path,
            {"families": [*semantic_value["families"], *extension]})
        extension.extend(values)
        target_ids.update(ids)
    families = [*semantic_value["families"], *extension]
    stage = pathlib.Path(tempfile.mkdtemp(
        prefix=".target-koperation-closure-", dir=output.parent))
    try:
        (stage / "module-asm").mkdir()
        unit_records = []
        instruction_records = []
        for unit in assembly:
            record, instructions = compile_assembly_unit(
                unit, kernel_out, objdump, families, target_ids)
            unit_records.append(record)
            instruction_records.extend(instructions)
        module_sources = sorted(
            (record for record in source_records.values()
             if record.get("module_asm_obligations")),
            key=lambda item: item["member"])
        for source_record in module_sources:
            record, instructions = compile_module_asm_unit(
                source_record, source_closure, stage, clang, objdump,
                families, target_ids)
            unit_records.append(record)
            instruction_records.extend(instructions)
        inline_descriptors = inline_koperation_descriptors(source_records)
        record, instructions = compile_inline_koperations(
            inline_descriptors, stage, clang, objdump, families, target_ids)
        unit_records.append(record)
        instruction_records.extend(instructions)
        unit_records.sort(key=lambda item: item["member"])
        instruction_records.sort(
            key=lambda item: (item["unit_id"], item["section_index"],
                              item["address"], item["id"]))
        (stage / "koperation-units.ndjson").write_bytes(
            b"".join(source_component.canonical(item) for item in unit_records))
        (stage / "koperation-instructions.ndjson").write_bytes(
            b"".join(source_component.canonical(item)
                     for item in instruction_records))
        bound = sum(item["proof_status"] == "semantic-binding-complete"
                    for item in instruction_records)
        unresolved = len(instruction_records) - bound
        canonical_semantics = sum(
            item["proof_status"] == "semantic-binding-complete" and
            item["lowering_kind"] == "canonical-bpf-semantic-component"
            for item in instruction_records)
        koperation_semantics = sum(
            item["proof_status"] == "semantic-binding-complete" and
            item["lowering_kind"] == "verified-koperation-leaf-binding"
            for item in instruction_records)
        reasons = collections.Counter(
            item["unresolved_reason"] for item in instruction_records
            if item["unresolved_reason"])
        artifacts = {}
        for name in ("koperation-units.ndjson", "koperation-instructions.ndjson"):
            path = stage / name
            artifacts[name] = {
                "file": name,
                "bytes": path.stat().st_size,
                "sha256": source_component.sha256_file(path),
                "records": (len(unit_records) if name == "koperation-units.ndjson"
                            else len(instruction_records)),
            }
        manifest = {
            "artifact_kind": "ebpfos-target-koperation-closure",
            "format_version": FORMAT_VERSION,
            "inputs": {
                "generator_sha256": source_component.sha256_file(
                    pathlib.Path(__file__).resolve()),
                "elf_audit_sha256": source_component.sha256_file(
                    pathlib.Path(elf_audit.__file__).resolve()),
                "source_component_sha256": source_component.sha256_file(
                    pathlib.Path(source_component.__file__).resolve()),
                "target_source_closure_sha256": source_component.sha256_file(
                    pathlib.Path(target_source_closure.__file__).resolve()),
                "whole_image_sha256": source_component.sha256_file(
                    pathlib.Path(whole_image.__file__).resolve()),
                "inventory_manifest_sha256": source_component.sha256_file(
                    inventory / "whole-image.manifest.json"),
                "source_closure_manifest_sha256": source_component.sha256_file(
                    source_closure / "closure.manifest.json"),
                "semantics_sha256": source_component.sha256_file(semantics_path),
                "semantic_extensions": [
                    {"file": path.name,
                     "sha256": source_component.sha256_file(path)}
                    for path in extension_paths
                ],
                "semantic_engine": semantic_value["semantic_engine"]["id"],
                "objdump_sha256": source_component.sha256_file(objdump),
                "clang_x86_sha256": source_component.sha256_file(clang),
            },
            "counts": {
                "assembly_translation_units": len(assembly),
                "module_asm_translation_units": len(module_sources),
                "inline_koperation_translation_units": 1,
                "inline_koperation_descriptors": sum(
                    "source_binding_kind" not in value
                    for value in inline_descriptors),
                "intrinsic_koperation_descriptors": sum(
                    "source_binding_kind" in value
                    for value in inline_descriptors),
                "generated_koperation_descriptors": len(inline_descriptors),
                "semantic_translation_units": len(unit_records),
                "function_entities": sum(item["counts"]["functions"]
                                         for item in unit_records),
                "entry_points": sum(item["counts"]["entry_points"]
                                    for item in unit_records),
                "state_entities": sum(item["counts"]["states"]
                                      for item in unit_records),
                "executable_sections": sum(
                    item["counts"]["executable_sections"] for item in unit_records),
                "instructions_and_raw_gaps": len(instruction_records),
                "semantic_bindings": bound,
                "canonical_bpf_semantic_bindings": canonical_semantics,
                "koperation_semantic_bindings": koperation_semantics,
                "unresolved_semantics": unresolved,
                "relocations": sum(item["counts"]["relocations"]
                                   for item in unit_records),
                "unknown": 0,
                "native_fallback": 0,
            },
            "unresolved_reasons": dict(sorted(reasons.items())),
            "artifacts": artifacts,
            "byte_ownership_complete": True,
            "semantic_closure_complete": unresolved == 0,
            "publication_ready": False,
            "execution_ready": False,
            "boundary": {
                "semantic_binding": "declarative verifier-visible transition is bound; generated BPF proof admission remains",
                "unresolved": "missing family, relocation resolution, or raw byte gap closes the successor build",
                "native_fallback": "forbidden",
            },
        }
        (stage / "closure.manifest.json").write_bytes(
            source_component.canonical(manifest))
        stage.rename(output)
        return manifest
    except BaseException:
        shutil.rmtree(stage, ignore_errors=True)
        raise


def parse_args(argv: Sequence[str]) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--kernel-out", required=True)
    parser.add_argument("--inventory", required=True)
    parser.add_argument("--source-closure", required=True)
    parser.add_argument("--semantics", required=True)
    parser.add_argument("--semantic-extension", required=True, action="append")
    parser.add_argument("--objdump", default="/usr/bin/objdump")
    parser.add_argument("--clang-x86", default="/usr/bin/clang")
    parser.add_argument("--output", required=True)
    return parser.parse_args(argv)


def main(argv: Sequence[str] | None = None) -> int:
    try:
        manifest = generate(parse_args(sys.argv[1:] if argv is None else argv))
    except (KOperationClosureError, target_source_closure.ClosureError,
            whole_image.WholeImageError, whole_image_pages.PageError,
            OSError, json.JSONDecodeError) as exc:
        print(f"target-koperation-closure: {exc}", file=sys.stderr)
        return 2
    counts = manifest["counts"]
    print("TARGET_KOPERATION_CLOSURE_%s assembly=%d functions=%d state=%d "
          "code_records=%d semantic_bindings=%d unresolved=%d unknown=0 "
          "native_fallback=0 publication_ready=0 execution_ready=0" % (
              "PASS" if manifest["semantic_closure_complete"] else "INCOMPLETE",
              counts["assembly_translation_units"], counts["function_entities"],
              counts["state_entities"], counts["instructions_and_raw_gaps"],
              counts["semantic_bindings"], counts["unresolved_semantics"]))
    return 0 if manifest["semantic_closure_complete"] else 2


if __name__ == "__main__":
    raise SystemExit(main())
