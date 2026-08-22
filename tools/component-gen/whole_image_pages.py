#!/usr/bin/env python3
"""Batch exact x86 whole-image basic blocks into page proof obligations."""

from __future__ import annotations

import argparse
import hashlib
import json
import pathlib
import re
import shutil
import struct
import sys
import tempfile
from typing import Any, Mapping, Sequence

import whole_image


PAGE_SIZE = 4096
EFFECT_GPR_COPY = 1
EFFECT_GPR_IMMEDIATE = 2
EFFECT_GPR_EFFECTIVE_ADDRESS = 3
EFFECT_MEMORY_LOAD_GPR = 4
EFFECT_MEMORY_STORE_GPR = 5
EXTENSIONS = {"identity": 1, "sign": 2, "zero": 3}


class PageError(ValueError):
    pass


def fail(message: str) -> None:
    raise PageError(message)


def canonical_x86_64(address: int) -> bool:
    return 0 <= address <= 0xFFFFFFFFFFFFFFFF and \
        (address >> 48 == 0 or address >> 48 == 0xFFFF) and \
        ((address >> 47) & 1) == bool(address >> 48)


def load(path: pathlib.Path, what: str) -> dict[str, Any]:
    try:
        value = whole_image.load_json(path)
        if path.read_bytes() != whole_image.canonical_bytes(value):
            fail(f"{what} is not canonical JSON")
        return value
    except (OSError, whole_image.WholeImageError) as error:
        raise PageError(f"cannot read {what}: {error}") from error


def strings(value: object, what: str, empty: bool = False) -> list[str]:
    if (not isinstance(value, list) or (not empty and not value)
            or value != sorted(set(value))
            or not all(isinstance(item, str) and item for item in value)):
        fail(f"{what} is not a sorted unique string set")
    return value


def records_equal(path: pathlib.Path, expected: Sequence[Mapping[str, Any]]) -> bool:
    records = iter(whole_image.lines(path))
    for value in expected:
        if next(records, None) != value:
            return False
    return next(records, None) is None


def semantics(path: pathlib.Path) -> dict[str, Any]:
    value = load(path, "x86 semantic engine")
    if (set(value) != {"artifact_kind", "donor_manifest", "families",
                      "format_version", "semantic_engine"}
            or value["artifact_kind"] != "ebpfos-x86-ebpf-semantic-engine"
            or value["format_version"] != 5
            or not isinstance(value["semantic_engine"], dict)
            or set(value["semantic_engine"]) !=
            {"id", "proof_input", "state", "state_layout", "transition"}):
        fail("x86 semantic engine envelope is invalid")
    donor = value["donor_manifest"]
    donor_path = path.parent / "koperation-donor.json"
    if (not isinstance(donor, dict)
            or set(donor) != {"file", "sha256"}
            or donor["file"] != "koperation-donor.json"
            or not isinstance(donor["sha256"], str)
            or not re.fullmatch(r"sha256:[0-9a-f]{64}", donor["sha256"])
            or not donor_path.is_file()
            or whole_image.sha256_file(donor_path) != donor["sha256"]):
        fail("x86 semantic donor provenance is missing or stale")
    donor_value = load(donor_path, "KOperation donor manifest")
    if (not isinstance(donor_value, dict)
            or set(donor_value) != {"adaptations", "commit", "excluded", "license",
                                    "source"}
            or donor_value["source"] !=
            "https://github.com/eunomia-bpf/bpf-benchmark"
            or donor_value["license"] != "GPL-2.0"
            or not isinstance(donor_value["commit"], str)
            or not re.fullmatch(r"[0-9a-f]{40}", donor_value["commit"])
            or not isinstance(donor_value["adaptations"], list)
            or not donor_value["adaptations"]
            or not all(isinstance(item, dict)
                       and set(item) == {"local", "source", "status", "summary"}
                       and all(isinstance(item[key], str) and item[key]
                               for key in item)
                       for item in donor_value["adaptations"])
            or not isinstance(donor_value["excluded"], list)
            or not donor_value["excluded"]
            or not all(isinstance(item, dict)
                       and set(item) == {"path", "reason"}
                       and all(isinstance(item[key], str) and item[key]
                               for key in item)
                       for item in donor_value["excluded"])
            or not any(item["path"].endswith("native_lab.c")
                       and "verifier bypass" in item["reason"]
                       for item in donor_value["excluded"])):
        fail("KOperation donor manifest violates the provenance policy")
    engine = value["semantic_engine"]
    if (not all(isinstance(engine[key], str) and engine[key]
                for key in ("id", "proof_input", "state", "transition"))
            or not isinstance(engine["state_layout"], list)
            or not engine["state_layout"]):
        fail("x86 semantic engine state is invalid")
    cursor = 0
    names = set()
    for field in engine["state_layout"]:
        if (not isinstance(field, dict) or set(field) != {"name", "offset", "size"}
                or not isinstance(field["name"], str) or not field["name"]
                or field["name"] in names or field["offset"] != cursor
                or not isinstance(field["size"], int) or field["size"] <= 0):
            fail("x86 semantic state layout has a gap, overlap, or malformed field")
        names.add(field["name"])
        cursor += field["size"]
    rip = next((field for field in engine["state_layout"] if field["name"] == "rip"), None)
    if rip != {"name": "rip", "offset": 0, "size": 8} or cursor % 8:
        fail("x86 semantic state lacks an aligned rip-u64 or aligned total size")
    engine["state_size"] = cursor
    families = value["families"]
    if not isinstance(families, list) or not families:
        fail("x86 semantic engine has no families")
    ids = set()
    raw_encodings = set()
    for family in families:
        if (not isinstance(family, dict)
                or set(family) != {"capabilities", "decoder", "effects", "id",
                                   "preconditions", "transition"}
                or not isinstance(family["id"], str) or not family["id"]
                or family["id"] in ids):
            fail("x86 semantic family is malformed")
        strings(family["effects"], "semantic family effects")
        strings(family["capabilities"], "semantic family capabilities")
        strings(family["preconditions"], "semantic family preconditions")
        transition = family["transition"]
        if (not isinstance(transition, dict)
                or set(transition) != {"operations", "rip"}
                or transition["rip"] != "advance"
                or not isinstance(transition["operations"], list)):
            fail("x86 semantic transition is malformed")
        decoder = family["decoder"]
        if not isinstance(decoder, dict):
            fail("x86 semantic decoder is malformed")
        if decoder.get("kind") == "exact":
            if (set(decoder) != {"encodings", "kind"}
                    or transition["operations"]):
                fail("exact semantic decoder is malformed")
            encodings = decoder["encodings"]
            if not isinstance(encodings, list) or not encodings:
                fail("exact semantic decoder has no encodings")
            for encoded in encodings:
                if (not isinstance(encoded, str) or len(encoded) % 2
                        or not encoded or encoded.lower() != encoded):
                    fail("x86 semantic encoding is not canonical hexadecimal")
                try:
                    raw = bytes.fromhex(encoded)
                except ValueError as error:
                    raise PageError("x86 semantic encoding is invalid") from error
                if raw in raw_encodings:
                    fail("x86 semantic encoding is duplicated")
                raw_encodings.add(raw)
        elif decoder.get("kind") == "rex-modrm-register":
            if (set(decoder) != {"kind", "opcodes", "operand_width"}
                    or transition["operations"] != [{
                        "destination": "decoded", "op": "gpr.copy",
                        "source": "decoded", "width": "decoded",
                    }]
                    or decoder["operand_width"] != {"default": 32, "rex_w": 64}
                    or not isinstance(decoder["opcodes"], list)
                    or not decoder["opcodes"]):
                fail("register ModRM semantic decoder is malformed")
            opcode_values = set()
            for opcode in decoder["opcodes"]:
                if (not isinstance(opcode, dict)
                        or set(opcode) != {"destination", "opcode", "source"}
                        or opcode["destination"] not in {"modrm.reg", "modrm.rm"}
                        or opcode["source"] not in {"modrm.reg", "modrm.rm"}
                        or opcode["destination"] == opcode["source"]
                        or not isinstance(opcode["opcode"], str)
                        or len(opcode["opcode"]) != 2
                        or opcode["opcode"].lower() != opcode["opcode"]):
                    fail("register ModRM opcode descriptor is malformed")
                try:
                    opcode_value = int(opcode["opcode"], 16)
                except ValueError as error:
                    raise PageError("register ModRM opcode is invalid") from error
                if opcode_value in opcode_values:
                    fail("register ModRM opcode is duplicated")
                opcode_values.add(opcode_value)
        elif decoder.get("kind") == "immediate-register":
            if (set(decoder) != {"forms", "kind", "operand_width", "prefixes"}
                    or decoder["operand_width"] != {"default": 32, "rex_w": 64}
                    or decoder["prefixes"] != {
                        "legacy": "reject", "rex": "optional-single",
                    }
                    or transition["operations"] != [{
                        "destination": "decoded",
                        "encoded_value": "proof-input.operand-u64",
                        "encoded_width": "decoded", "extension": "decoded",
                        "op": "gpr.immediate", "width": "decoded",
                    }]
                    or not isinstance(decoder["forms"], list)
                    or not decoder["forms"]):
                fail("immediate-register semantic decoder is malformed")
            kinds = set()
            for form in decoder["forms"]:
                if not isinstance(form, dict) or form.get("kind") in kinds:
                    fail("immediate-register form is malformed or duplicated")
                kind = form["kind"]
                common = {"extension", "immediate_bytes", "kind"}
                if (form.get("immediate_bytes") not in (
                        {"default": 4, "rex_w": 8},
                        {"default": 4, "rex_w": 4})
                        or form.get("extension") not in (
                            {"default": "zero", "rex_w": "identity"},
                            {"default": "zero", "rex_w": "sign"})):
                    fail("immediate-register width/extension descriptor is invalid")
                if kind == "opcode-register":
                    if (set(form) != common | {"opcode_base"}
                            or form["opcode_base"] != "b8"
                            or form["immediate_bytes"] != {"default": 4, "rex_w": 8}
                            or form["extension"] != {
                                "default": "zero", "rex_w": "identity",
                            }):
                        fail("opcode-register immediate form is invalid")
                elif kind == "modrm-group-register":
                    if (set(form) != common | {"group", "opcode"}
                            or form["opcode"] != "c7" or form["group"] != 0
                            or form["immediate_bytes"] != {"default": 4, "rex_w": 4}
                            or form["extension"] != {
                                "default": "zero", "rex_w": "sign",
                            }):
                        fail("ModRM-group immediate form is invalid")
                else:
                    fail("immediate-register form kind is unsupported")
                kinds.add(kind)
        elif decoder.get("kind") == "lea-register":
            if (set(decoder) != {"address_width", "displacement",
                                 "excluded_prefixes", "kind", "opcode",
                                 "operand_width", "prefixes", "scale_log2"}
                    or decoder["address_width"] != 64
                    or decoder["opcode"] != "8d"
                    or decoder["operand_width"] != {"default": 32, "rex_w": 64}
                    or decoder["prefixes"] != {
                        "legacy": "reject", "rex": "optional-single",
                    }
                    or decoder["scale_log2"] != [0, 1, 2, 3]
                    or decoder["displacement"] != {
                        "mod0": "none-or-special-disp32",
                        "mod1": "sign-extended-disp8",
                        "mod2": "sign-extended-disp32",
                    }
                    or decoder["excluded_prefixes"] != {
                        "67": "address-size-override",
                    }
                    or transition["operations"] != [{
                        "base": "decoded", "destination": "decoded",
                        "displacement": "proof-input.operand-u64",
                        "has_base": "decoded", "has_index": "decoded",
                        "index": "decoded", "op": "gpr.effective-address",
                        "rip_relative": "decoded", "scale_log2": "decoded",
                        "width": "decoded",
                    }]):
                fail("LEA register semantic decoder is malformed")
        elif decoder.get("kind") == "memory-register":
            operation = transition["operations"]
            direction = operation[0].get("direction") if len(operation) == 1 \
                and isinstance(operation[0], dict) else None
            expected_opcode = "8b" if direction == "load" else "89"
            directional_forms = {"8a": "operand-width-8-unmodeled",
                                 "a0-a1": "moffs-address-form-unmodeled"} \
                if direction == "load" else {
                    "88": "operand-width-8-unmodeled",
                    "a2-a3": "moffs-address-form-unmodeled",
                    "c6-c7-memory": "immediate-store-unmodeled",
                }
            expected_excluded = {
                "64": "fs-segment-base-unmodeled",
                "65": "gs-segment-base-unmodeled",
                "66": "operand-width-16-unmodeled",
                "67": "address-size-override",
                "sib-absolute": "absolute-address-native-sandbox-unmodeled",
                **directional_forms,
            }
            if (set(decoder) != {"address_width", "displacement", "excluded_forms",
                                 "kind", "opcodes", "operand_width", "prefixes",
                                 "scale_log2"}
                    or decoder["address_width"] != 64
                    or decoder["operand_width"] != {"default": 32, "rex_w": 64}
                    or decoder["prefixes"] != {
                        "legacy": "reject", "rex": "optional-single",
                    }
                    or decoder["scale_log2"] != [0, 1, 2, 3]
                    or decoder["displacement"] != {
                        "mod0": "none-or-special-disp32",
                        "mod1": "sign-extended-disp8",
                        "mod2": "sign-extended-disp32",
                    }
                    or direction not in {"load", "store"}
                    or decoder["opcodes"] != [
                        {"direction": direction, "opcode": expected_opcode},
                    ]
                    or decoder["excluded_forms"] != expected_excluded
                    or operation != [{
                        "base": "decoded", "direction": direction,
                        "displacement": "proof-input.operand-u64",
                        "has_base": "decoded", "has_index": "decoded",
                        "index": "decoded", "op": "memory.gpr",
                        "register": "decoded", "rip_relative": "decoded",
                        "scale_log2": "decoded", "width": "decoded",
                    }]):
                fail("memory-register semantic decoder is malformed")
        else:
            fail("x86 semantic decoder kind is unsupported")
        ids.add(family["id"])
    return value


def decode_memory_address(raw: bytes, cursor: int, rex: int) \
        -> tuple[dict[str, Any], int] | None:
    """Decode one 64-bit ModRM/SIB address starting at its ModRM byte."""
    if cursor >= len(raw):
        return None
    modrm = raw[cursor]
    mod = modrm >> 6
    rm = modrm & 7
    if mod == 3:
        return None
    cursor += 1
    base = index = scale_log2 = 0
    has_base = True
    has_index = rip_relative = absolute = False
    special_disp32 = False
    if rm == 4:
        if cursor == len(raw):
            return None
        sib = raw[cursor]
        cursor += 1
        scale_log2 = sib >> 6
        index_code = (sib >> 3) & 7
        if index_code != 4 or rex & 2:
            index = index_code | (((rex >> 1) & 1) << 3)
            has_index = True
        else:
            scale_log2 = 0
        base_code = sib & 7
        if mod == 0 and base_code == 5:
            has_base = False
            absolute = not has_index
            special_disp32 = True
        else:
            base = base_code | ((rex & 1) << 3)
    elif mod == 0 and rm == 5:
        has_base = False
        rip_relative = True
        special_disp32 = True
    else:
        base = rm | ((rex & 1) << 3)
    displacement_size = 1 if mod == 1 else 4 if mod == 2 or special_disp32 else 0
    if len(raw) < cursor + displacement_size:
        return None
    displacement = int.from_bytes(raw[cursor:cursor + displacement_size],
                                  "little", signed=True) if displacement_size else 0
    return ({
        "absolute": absolute, "base": base, "displacement": displacement,
        "has_base": has_base, "has_index": has_index, "index": index,
        "rip_relative": rip_relative, "scale_log2": scale_log2,
    }, cursor + displacement_size)


def decode_instruction(raw: bytes, families: Sequence[Mapping[str, Any]]) \
        -> tuple[Mapping[str, Any], dict[str, Any]] | None:
    matches = []
    for family in families:
        decoder = family["decoder"]
        transition = {"operations": [], "rip_advance": len(raw)}
        if decoder["kind"] == "exact":
            if raw.hex() in decoder["encodings"]:
                matches.append((family, transition))
            continue
        cursor = 0
        rex = 0
        if raw and 0x40 <= raw[0] <= 0x4F:
            rex = raw[0]
            cursor = 1
        if decoder["kind"] == "immediate-register":
            mode = "rex_w" if rex & 8 else "default"
            for form in decoder["forms"]:
                immediate_bytes = form["immediate_bytes"][mode]
                opcode_end = cursor + 1
                if form["kind"] == "opcode-register":
                    if (len(raw) != opcode_end + immediate_bytes
                            or raw[cursor] & 0xF8 != int(form["opcode_base"], 16)):
                        continue
                    destination = (raw[cursor] & 7) | ((rex & 1) << 3)
                else:
                    opcode_end += 1
                    if (len(raw) != opcode_end + immediate_bytes
                            or raw[cursor] != int(form["opcode"], 16)
                            or raw[cursor + 1] & 0xC0 != 0xC0
                            or (raw[cursor + 1] >> 3) & 7 != form["group"]):
                        continue
                    destination = (raw[cursor + 1] & 7) | ((rex & 1) << 3)
                transition["operations"].append({
                    "destination": destination,
                    "encoded_value": int.from_bytes(raw[opcode_end:], "little"),
                    "encoded_width": immediate_bytes * 8,
                    "extension": form["extension"][mode],
                    "op": "gpr.immediate",
                    "width": decoder["operand_width"][mode],
                })
                matches.append((family, transition))
            continue
        if decoder["kind"] in {"lea-register", "memory-register"}:
            if len(raw) < cursor + 2:
                continue
            if (decoder["kind"] == "lea-register"
                    and raw[cursor] != int(decoder["opcode"], 16)):
                continue
            opcode = raw[cursor]
            if decoder["kind"] == "memory-register":
                descriptor = next((item for item in decoder["opcodes"]
                                   if int(item["opcode"], 16) == opcode), None)
                if descriptor is None:
                    continue
            modrm = raw[cursor + 1]
            address = decode_memory_address(raw, cursor + 1, rex)
            if address is None or address[1] != len(raw):
                continue
            fields, _ = address
            if decoder["kind"] == "memory-register" and fields.pop("absolute"):
                continue
            register = ((modrm >> 3) & 7) | (((rex >> 2) & 1) << 3)
            fields["width"] = decoder["operand_width"]["rex_w"] \
                if rex & 8 else decoder["operand_width"]["default"]
            if decoder["kind"] == "lea-register":
                fields.pop("absolute")
                fields.update(destination=register, op="gpr.effective-address")
            else:
                fields.update(direction=descriptor["direction"], op="memory.gpr",
                              register=register)
            transition["operations"].append(fields)
            matches.append((family, transition))
            continue
        if len(raw) != cursor + 2 or raw[cursor + 1] & 0xC0 != 0xC0:
            continue
        opcode = next((item for item in decoder["opcodes"]
                       if int(item["opcode"], 16) == raw[cursor]), None)
        if opcode is None:
            continue
        modrm = raw[cursor + 1]
        fields = {
            "modrm.reg": ((modrm >> 3) & 7) | ((rex >> 2) & 1) << 3,
            "modrm.rm": (modrm & 7) | (rex & 1) << 3,
        }
        transition["operations"].append({
            "destination": fields[opcode["destination"]],
            "op": "gpr.copy",
            "source": fields[opcode["source"]],
            "width": decoder["operand_width"]["rex_w"]
            if rex & 8 else decoder["operand_width"]["default"],
        })
        matches.append((family, transition))
    if len(matches) > 1:
        fail(f"x86 encoding has multiple semantic decoders: {raw.hex()}")
    return matches[0] if matches else None


def excluded_instruction(raw: bytes, families: Sequence[Mapping[str, Any]]) \
        -> tuple[Mapping[str, Any], str] | None:
    matches = []
    for family in families:
        decoder = family["decoder"]
        prefixes = decoder.get("excluded_prefixes", {})
        for encoded, reason in prefixes.items():
            prefix = bytes.fromhex(encoded)
            if raw.startswith(prefix) and decode_instruction(raw[len(prefix):], [family]):
                matches.append((family, reason))
        if decoder.get("kind") != "memory-register" or not raw:
            continue
        forms = decoder["excluded_forms"]
        cursor = 0
        legacy = []
        while cursor < len(raw) and raw[cursor] in {
                0x26, 0x2E, 0x36, 0x3E, 0x64, 0x65, 0x66, 0x67, 0xF0, 0xF2, 0xF3}:
            legacy.append(raw[cursor])
            cursor += 1
        rex_cursor = cursor
        if cursor < len(raw) and 0x40 <= raw[cursor] <= 0x4F:
            cursor += 1
        direction = decoder["opcodes"][0]["direction"]
        opcode = raw[cursor] if cursor < len(raw) else -1
        expected = int(decoder["opcodes"][0]["opcode"], 16)
        narrow = 0x8A if direction == "load" else 0x88
        if legacy and opcode in {expected, narrow}:
            reason = next((forms[f"{prefix:02x}"] for prefix in (0x65, 0x64, 0x66, 0x67)
                           if prefix in legacy and f"{prefix:02x}" in forms), None)
            if reason is not None:
                matches.append((family, reason))
            elif opcode == narrow:
                matches.append((family, forms[f"{opcode:02x}"]))
            continue
        if legacy:
            continue
        rex = raw[rex_cursor] if cursor > rex_cursor else 0
        if opcode == narrow:
            address = decode_memory_address(raw, cursor + 1, rex)
            if address is not None and address[1] == len(raw):
                matches.append((family, forms[f"{opcode:02x}"]))
            continue
        if ((direction == "load" and opcode in {0xA0, 0xA1})
                or (direction == "store" and opcode in {0xA2, 0xA3})):
            key = "a0-a1" if direction == "load" else "a2-a3"
            matches.append((family, forms[key]))
            continue
        if direction == "store" and opcode in {0xC6, 0xC7} \
                and cursor + 1 < len(raw) and (raw[cursor + 1] >> 3) & 7 == 0:
            address = decode_memory_address(raw, cursor + 1, rex)
            immediate = 1 if opcode == 0xC6 else 4
            if address is not None and address[1] + immediate == len(raw):
                matches.append((family, forms["c6-c7-memory"]))
            continue
        if opcode == expected:
            address = decode_memory_address(raw, cursor + 1, rex)
            if address is not None and address[1] == len(raw) and address[0]["absolute"]:
                matches.append((family, forms["sib-absolute"]))
    if len(matches) > 1:
        fail(f"x86 encoding has multiple excluded semantic families: {raw.hex()}")
    return matches[0] if matches else None


def lift(decoded: Sequence[tuple[bytes, str, str]],
         families: Sequence[Mapping[str, Any]]) -> list[dict[str, Any]]:
    offset = 0
    result = []
    for raw, mnemonic, operands in decoded:
        match = decode_instruction(raw, families)
        if match is not None:
            family, transition = match
            result.append({"family": family["id"], "mnemonic": mnemonic,
                           "native": raw.hex(), "offset": offset,
                           "operands": operands, "size": len(raw),
                           "transition": transition})
        offset += len(raw)
    return result


def proof_address_operation(operation: Mapping[str, Any]) -> dict[str, Any]:
    kind = operation.get("op")
    if kind not in {"gpr.effective-address", "memory.gpr"}:
        fail("proof-program address operation is unsupported")
    if (set(operation) == {"descriptor", "displacement", "op"}
            and operation["descriptor"] == "proof-input.operand-shape-u64"
            and operation["displacement"] == "proof-input.operand-u64"):
        return dict(operation)
    common = {"base", "displacement", "has_base", "has_index", "index", "op",
              "rip_relative", "scale_log2", "width"}
    specific = {"destination"} if kind == "gpr.effective-address" \
        else {"direction", "register"}
    base = operation.get("base")
    index = operation.get("index")
    displacement = operation.get("displacement")
    has_base = operation.get("has_base")
    has_index = operation.get("has_index")
    rip_relative = operation.get("rip_relative")
    register = operation.get("destination" if kind == "gpr.effective-address"
                             else "register")
    if (set(operation) != common | specific
            or not isinstance(register, int) or not 0 <= register < 16
            or kind == "memory.gpr" and operation.get("direction") not in
            {"load", "store"}
            or not isinstance(has_base, bool) or not isinstance(has_index, bool)
            or not isinstance(rip_relative, bool)
            or not isinstance(base, int) or not 0 <= base < 16
            or not isinstance(index, int) or not 0 <= index < 16
            or not has_base and base != 0 or not has_index and index != 0
            or operation.get("scale_log2") not in {0, 1, 2, 3}
            or not has_index and operation["scale_log2"] != 0
            or rip_relative and (has_base or has_index)
            or operation.get("width") not in {32, 64}
            or not (isinstance(displacement, int)
                    and -(1 << 31) <= displacement < 1 << 31
                    or displacement == "proof-input.operand-u64")):
        fail(f"proof-program {kind} operation is malformed")
    return {"descriptor": "proof-input.operand-shape-u64",
            "displacement": "proof-input.operand-u64", "op": kind}


def proof_transition(transition: Mapping[str, Any]) -> dict[str, Any]:
    advance = transition.get("rip_advance")
    operations = transition.get("operations")
    if not isinstance(advance, int) or not 0 < advance <= 0x7FFFFFFF:
        fail("proof-program PC advance is out of range")
    if not isinstance(operations, list):
        fail("proof-program transition operations are malformed")
    normalized = {"operations": [], "rip_advance": advance}
    for operation in operations:
        if not isinstance(operation, dict):
            fail("proof-program transition operation is unsupported")
        if operation.get("op") == "gpr.copy":
            if (set(operation) != {"destination", "op", "source", "width"}
                    or not isinstance(operation["destination"], int)
                    or not 0 <= operation["destination"] < 16
                    or not isinstance(operation["source"], int)
                    or not 0 <= operation["source"] < 16
                    or operation["width"] not in {32, 64}):
                fail("proof-program GPR-copy operation is malformed")
            normalized["operations"].append(dict(operation))
            continue
        if operation.get("op") == "gpr.immediate":
            if (set(operation) != {"destination", "encoded_value", "encoded_width",
                                   "extension", "op", "width"}
                    or not isinstance(operation["destination"], int)
                    or not 0 <= operation["destination"] < 16
                    or operation["width"] not in {32, 64}
                    or operation["encoded_width"] not in {32, 64}
                    or operation["extension"] not in {"identity", "sign", "zero"}
                    or not (isinstance(operation["encoded_value"], int)
                            and 0 <= operation["encoded_value"] <
                            1 << operation["encoded_width"]
                            or operation["encoded_value"] == "proof-input.operand-u64")
                    or (operation["extension"], operation["encoded_width"],
                        operation["width"]) not in {
                            ("zero", 32, 32), ("sign", 32, 64),
                            ("identity", 64, 64),
                        }):
                fail("proof-program GPR-immediate operation is malformed")
            value = dict(operation)
            value["encoded_value"] = "proof-input.operand-u64"
            normalized["operations"].append(value)
            continue
        if operation.get("op") in {"gpr.effective-address", "memory.gpr"}:
            normalized["operations"].append(proof_address_operation(operation))
            continue
        fail("proof-program transition operation is unsupported")
    return normalized


def proof_program(transition: Mapping[str, Any], engine: Mapping[str, Any],
                  semantic_sha256: str) -> dict[str, Any]:
    normalized = proof_transition(transition)
    advance = normalized["rip_advance"]
    state_size = engine.get("state_size")
    if not isinstance(state_size, int) or state_size <= 0:
        fail("proof-program semantic state size is invalid")
    operations = normalized["operations"]
    operand = next((field["offset"] for field in engine.get("state_layout", [])
                    if field.get("name") == "operand_u64"), None)
    operand_shape = next((field["offset"] for field in engine.get("state_layout", [])
                         if field.get("name") == "operand_shape_u64"), None)
    if any(item["op"] in {"gpr.immediate", "gpr.effective-address", "memory.gpr"}
           for item in operations) \
            and not isinstance(operand, int):
        fail("proof-program semantic state lacks its staged operand")
    if any(item["op"] in {"gpr.effective-address", "memory.gpr"}
           for item in operations) \
            and not isinstance(operand_shape, int):
        fail("proof-program semantic state lacks its staged shape")
    layout = {field.get("name"): field.get("offset")
              for field in engine.get("state_layout", [])}
    if any(item["op"] == "memory.gpr" for item in operations):
        required = {"external_memory_sha256", "memory_portal_base_u64",
                    "memory_portal_size_u32",
                    "memory_portal_capabilities_u32", "memory_arena"}
        if not required <= layout.keys():
            fail("proof-program semantic state lacks its memory portal")

    insns: list[dict[str, int | str]] = []

    def emit(code: int, dst: int = 0, src: int = 0, off: int = 0,
             imm: int = 0) -> None:
        insns.append({"code": code, "dst_reg": dst, "src_reg": src,
                      "off": off, "imm": imm})

    labels: dict[str, int] = {}
    jumps: list[tuple[int, str]] = []

    def jump(code: int, dst: int, src: int, label: str, imm: int = 0) -> None:
        jumps.append((len(insns), label))
        emit(code, dst, src, 0, imm)

    def gpr_pointer() -> None:
        """Turn the masked GPR number in r7 into a verifier-bounded r8."""
        emit(0x67, 7, imm=3)
        emit(0x07, 7, imm=16)
        emit(0xBF, 8, 2)
        emit(0x0F, 8, 7)
        emit(0xBF, 7, 8)
        emit(0x07, 7, imm=8)
        jump(0x2D, 7, 3, "exit")

    emit(0xB7, 0, imm=0)                 # fail action
    emit(0x61, 2, 1, 0)                 # data
    emit(0x61, 3, 1, 4)                 # data_end
    emit(0xBF, 4, 2)                    # bounds cursor
    emit(0x07, 4, imm=state_size)
    jump(0x2D, 4, 3, "exit")           # if cursor > data_end
    emit(0x79, 5, 2, 0)                 # old RIP
    emit(0xBF, 6, 5)
    emit(0x07, 6, imm=advance)
    jump(0xAD, 6, 5, "exit")           # unsigned overflow
    emit(0xBF, 7, 6)
    emit(0x77, 7, imm=47)
    jump(0x15, 7, 0, "apply", 0)       # lower canonical half
    jump(0x55, 7, 0, "exit", 0x1FFFF)  # upper canonical half
    labels["apply"] = len(insns)
    for operation_index, operation in enumerate(operations):
        destination = 16 + operation.get("destination", 0) * 8
        if operation["op"] == "gpr.copy":
            emit(0x79, 5, 2, 16 + operation["source"] * 8)
            if operation["width"] == 32:
                emit(0xBC, 5, 5)        # ALU32 MOV zero-extends
        elif operation["op"] == "gpr.immediate":
            emit(0x79, 5, 2, operand)   # exact encoded immediate input
            if operation["extension"] == "zero":
                emit(0xBC, 5, 5)
            elif operation["extension"] == "sign":
                emit(0x67, 5, imm=32)   # LSH64/ARSH64 sign extension
                emit(0xC7, 5, imm=32)
        elif operation["op"] == "gpr.effective-address":
            prefix = f"ea{operation_index}"
            emit(0x79, 9, 2, operand_shape)
            emit(0xBF, 8, 9)
            emit(0x77, 8, imm=18)
            jump(0x55, 8, 0, "exit", 0)  # descriptor reserved bits
            jump(0x45, 9, 0, f"{prefix}_rip", 1 << 16)
            jump(0x45, 9, 0, f"{prefix}_base", 1 << 14)
            emit(0xBF, 7, 9)
            emit(0x57, 7, imm=0xF0)
            jump(0x55, 7, 0, "exit", 0)
            emit(0xB7, 5, imm=0)
            jump(0x05, 0, 0, f"{prefix}_after_base")
            labels[f"{prefix}_base"] = len(insns)
            emit(0xBF, 7, 9)
            emit(0x77, 7, imm=4)
            emit(0x57, 7, imm=0xF)
            gpr_pointer()
            emit(0x79, 5, 8, 0)
            jump(0x05, 0, 0, f"{prefix}_after_base")
            labels[f"{prefix}_rip"] = len(insns)
            emit(0xBF, 7, 9)
            emit(0x57, 7, imm=0xF0 | (1 << 14) | (1 << 15))
            jump(0x55, 7, 0, "exit", 0)
            emit(0xBF, 5, 6)            # RIP-relative base is next RIP
            labels[f"{prefix}_after_base"] = len(insns)
            jump(0x45, 9, 0, f"{prefix}_index", 1 << 15)
            emit(0xBF, 7, 9)
            emit(0x57, 7, imm=0x3F00)
            jump(0x55, 7, 0, "exit", 0)
            jump(0x05, 0, 0, f"{prefix}_after_index")
            labels[f"{prefix}_index"] = len(insns)
            emit(0xBF, 7, 9)
            emit(0x77, 7, imm=8)
            emit(0x57, 7, imm=0xF)
            gpr_pointer()
            emit(0x79, 7, 8, 0)
            emit(0xBF, 8, 9)
            emit(0x77, 8, imm=12)
            emit(0x57, 8, imm=3)
            emit(0x6F, 7, 8)
            emit(0x0F, 5, 7)
            labels[f"{prefix}_after_index"] = len(insns)
            emit(0x79, 8, 2, operand)
            emit(0x0F, 5, 8)            # sign-extended displacement as staged u64
            jump(0x45, 9, 0, f"{prefix}_width64", 1 << 17)
            emit(0xBC, 5, 5)            # LEA r32 zero-extends
            labels[f"{prefix}_width64"] = len(insns)
            emit(0xBF, 7, 9)
            emit(0x57, 7, imm=0xF)
            gpr_pointer()
            emit(0x7B, 8, 5, 0)
            continue
        else:
            prefix = f"mem{operation_index}"
            emit(0x79, 9, 2, operand_shape)
            emit(0xBF, 8, 9)
            emit(0x77, 8, imm=19)
            jump(0x55, 8, 0, "exit", 0)  # descriptor reserved bits
            jump(0x45, 9, 0, f"{prefix}_rip", 1 << 16)
            jump(0x45, 9, 0, f"{prefix}_base", 1 << 14)
            emit(0xBF, 7, 9)
            emit(0x57, 7, imm=0xF0)
            jump(0x55, 7, 0, "exit", 0)
            emit(0xB7, 5, imm=0)
            jump(0x05, 0, 0, f"{prefix}_after_base")
            labels[f"{prefix}_base"] = len(insns)
            emit(0xBF, 7, 9)
            emit(0x77, 7, imm=4)
            emit(0x57, 7, imm=0xF)
            gpr_pointer()
            emit(0x79, 5, 8, 0)
            jump(0x05, 0, 0, f"{prefix}_after_base")
            labels[f"{prefix}_rip"] = len(insns)
            emit(0xBF, 7, 9)
            emit(0x57, 7, imm=0xF0 | (1 << 14) | (1 << 15))
            jump(0x55, 7, 0, "exit", 0)
            emit(0xBF, 5, 6)
            labels[f"{prefix}_after_base"] = len(insns)
            jump(0x45, 9, 0, f"{prefix}_index", 1 << 15)
            emit(0xBF, 7, 9)
            emit(0x57, 7, imm=0x3F00)
            jump(0x55, 7, 0, "exit", 0)
            jump(0x05, 0, 0, f"{prefix}_after_index")
            labels[f"{prefix}_index"] = len(insns)
            emit(0xBF, 7, 9)
            emit(0x77, 7, imm=8)
            emit(0x57, 7, imm=0xF)
            gpr_pointer()
            emit(0x79, 7, 8, 0)
            emit(0xBF, 8, 9)
            emit(0x77, 8, imm=12)
            emit(0x57, 8, imm=3)
            emit(0x6F, 7, 8)
            emit(0x0F, 5, 7)
            labels[f"{prefix}_after_index"] = len(insns)
            emit(0x79, 8, 2, operand)
            emit(0x0F, 5, 8)
            # Reject non-canonical raw virtual addresses before portal access.
            emit(0xBF, 7, 5)
            emit(0x77, 7, imm=47)
            jump(0x15, 7, 0, f"{prefix}_canonical", 0)
            jump(0x55, 7, 0, "exit", 0x1FFFF)
            labels[f"{prefix}_canonical"] = len(insns)
            # The portal base and last valid byte must both be canonical, and
            # [base, base + size) must not wrap.
            emit(0x79, 7, 2, layout["memory_portal_base_u64"])
            emit(0xBF, 4, 7)
            emit(0x77, 4, imm=47)
            jump(0x15, 4, 0, f"{prefix}_base_canonical", 0)
            jump(0x55, 4, 0, "exit", 0x1FFFF)
            labels[f"{prefix}_base_canonical"] = len(insns)
            emit(0x61, 8, 2, layout["memory_portal_size_u32"])
            jump(0x15, 8, 0, "exit", 0)
            jump(0x25, 8, 0, "exit", 64)
            emit(0xBF, 4, 7)
            emit(0x0F, 4, 8)
            jump(0xAD, 4, 7, "exit")
            emit(0x17, 4, imm=1)
            emit(0xBF, 8, 4)
            emit(0x77, 8, imm=47)
            jump(0x15, 8, 0, f"{prefix}_end_canonical", 0)
            jump(0x55, 8, 0, "exit", 0x1FFFF)
            labels[f"{prefix}_end_canonical"] = len(insns)
            jump(0xAD, 5, 7, "exit")
            emit(0x1F, 5, 7)
            # r4 is the access width in bytes; offset+width is checked without wrap.
            emit(0xB7, 4, imm=4)
            jump(0x45, 9, 0, f"{prefix}_width8", 1 << 17)
            jump(0x25, 5, 0, "exit", 60)
            jump(0x05, 0, 0, f"{prefix}_width_ready")
            labels[f"{prefix}_width8"] = len(insns)
            emit(0xB7, 4, imm=8)
            jump(0x25, 5, 0, "exit", 56)
            labels[f"{prefix}_width_ready"] = len(insns)
            emit(0x61, 8, 2, layout["memory_portal_size_u32"])
            jump(0xAD, 8, 4, "exit")
            emit(0x1F, 8, 4)
            jump(0x2D, 5, 8, "exit")
            emit(0x61, 7, 2, layout["memory_portal_capabilities_u32"])
            jump(0x45, 9, 0, f"{prefix}_store_cap", 1 << 18)
            emit(0x57, 7, imm=1)
            jump(0x55, 7, 0, "exit", 1)
            jump(0x05, 0, 0, f"{prefix}_cap_ready")
            labels[f"{prefix}_store_cap"] = len(insns)
            emit(0x57, 7, imm=2)
            jump(0x55, 7, 0, "exit", 2)
            labels[f"{prefix}_cap_ready"] = len(insns)
            emit(0xBF, 8, 2)
            emit(0x07, 8, imm=layout["memory_arena"])
            emit(0x0F, 8, 5)
            emit(0xBF, 7, 8)
            emit(0x0F, 7, 4)
            jump(0x2D, 7, 3, "exit")
            emit(0xBF, 4, 8)            # preserve checked arena pointer
            jump(0x45, 9, 0, f"{prefix}_store", 1 << 18)
            emit(0xB7, 5, imm=0)
            for byte in range(4):
                emit(0x71, 7, 4, byte)
                if byte:
                    emit(0x67, 7, imm=byte * 8)
                emit(0x4F, 5, 7)
            jump(0x45, 9, 0, f"{prefix}_load64", 1 << 17)
            jump(0x05, 0, 0, f"{prefix}_load_commit")
            labels[f"{prefix}_load64"] = len(insns)
            for byte in range(4, 8):
                emit(0x71, 7, 4, byte)
                emit(0x67, 7, imm=byte * 8)
                emit(0x4F, 5, 7)
            labels[f"{prefix}_load_commit"] = len(insns)
            emit(0xBF, 7, 9)
            emit(0x57, 7, imm=0xF)
            gpr_pointer()
            emit(0x7B, 8, 5, 0)
            jump(0x05, 0, 0, f"{prefix}_done")
            labels[f"{prefix}_store"] = len(insns)
            emit(0xBF, 7, 9)
            emit(0x57, 7, imm=0xF)
            gpr_pointer()
            emit(0x79, 5, 8, 0)
            jump(0x45, 9, 0, f"{prefix}_store64", 1 << 17)
            for byte in range(4):
                emit(0xBF, 7, 5)
                if byte:
                    emit(0x77, 7, imm=byte * 8)
                emit(0x73, 4, 7, byte)
            jump(0x05, 0, 0, f"{prefix}_done")
            labels[f"{prefix}_store64"] = len(insns)
            for byte in range(8):
                emit(0xBF, 7, 5)
                if byte:
                    emit(0x77, 7, imm=byte * 8)
                emit(0x73, 4, 7, byte)
            labels[f"{prefix}_done"] = len(insns)
            continue
        emit(0x7B, 2, 5, destination)
    emit(0x7B, 2, 6, 0)                 # commit RIP after checks/effects
    emit(0xB7, 0, imm=2)                # XDP_PASS
    labels["exit"] = len(insns)
    emit(0x95)
    for index, label in jumps:
        if label not in labels:
            fail("proof-program lowering has an unresolved label")
        insns[index]["off"] = labels[label] - index - 1
    raw = b"".join(struct.pack("<BBhi", item["code"],
                               item["dst_reg"] | item["src_reg"] << 4,
                               item["off"], item["imm"]) for item in insns)
    identity = whole_image.stable_id("x86-ebpf-program-v3", semantic_sha256,
                                     whole_image.canonical_bytes(normalized).hex(),
                                     raw.hex())
    return {"advance": advance, "id": identity, "insns": insns,
            "insns_sha256": whole_image.sha256_bytes(raw), "insns_size": len(raw),
            "program_type": "xdp", "semantic_engine": engine["id"],
            "semantic_artifact_sha256": semantic_sha256,
            "state_size": state_size, "transition": normalized,
            "verifier_admission": "required"}


def effect_wire(operation: Mapping[str, Any]) -> bytes:
    if operation["op"] == "gpr.copy":
        return struct.pack("<BBBBBBHQ", EFFECT_GPR_COPY,
                           operation["destination"], operation["source"],
                           operation["width"], 0, 0, 0, 0)
    if operation["op"] == "gpr.immediate":
        return struct.pack("<BBBBBBHQ", EFFECT_GPR_IMMEDIATE,
                           operation["destination"], 0, operation["width"],
                           operation["encoded_width"], EXTENSIONS[operation["extension"]],
                           0, operation["encoded_value"])
    flags = int(operation["has_base"]) | int(operation["has_index"]) << 1 | \
        int(operation["rip_relative"]) << 2
    if operation["op"] == "gpr.effective-address":
        kind = EFFECT_GPR_EFFECTIVE_ADDRESS
        register = operation["destination"]
    else:
        kind = EFFECT_MEMORY_LOAD_GPR if operation["direction"] == "load" \
            else EFFECT_MEMORY_STORE_GPR
        register = operation["register"]
    return struct.pack("<BBBBBBHQ", kind, register, operation["base"],
                       operation["width"], operation["index"],
                       operation["scale_log2"], flags,
                       operation["displacement"] & 0xFFFFFFFFFFFFFFFF)


def instance_binding(family: str, raw: bytes, transition: Mapping[str, Any],
                     program_id: str, semantic_sha256: str) -> str:
    operations = transition["operations"]
    wire = bytearray(b"ebpfos-x86-instance-binding-v1")
    wire.extend(semantic_sha256.encode("ascii"))
    wire.extend(program_id.encode("ascii"))
    wire.extend(family.encode("ascii") + b"\0")
    wire.extend(struct.pack("<II", transition["rip_advance"], len(raw)))
    wire.extend(raw)
    wire.extend(struct.pack("<I", len(operations)))
    for operation in operations:
        wire.extend(effect_wire(operation))
    return whole_image.sha256_bytes(bytes(wire))


def semantic_instance(raw: bytes, family: Mapping[str, Any],
                      transition: Mapping[str, Any], engine: Mapping[str, Any],
                      semantic_sha256: str) -> dict[str, Any]:
    program = proof_program(transition, engine, semantic_sha256)
    identity = whole_image.stable_id("x86-semantic-instance-v1", semantic_sha256,
                                     family["id"], raw.hex(),
                                     whole_image.canonical_bytes(transition).hex())
    return {
        "binding_sha256": instance_binding(family["id"], raw, transition,
                                            program["id"], semantic_sha256),
        "capabilities": family["capabilities"], "effects": family["effects"],
        "family": family["id"], "id": identity, "native": raw.hex(),
        "native_sha256": whole_image.sha256_bytes(raw), "program_id": program["id"],
        "semantic_artifact_sha256": semantic_sha256, "size": len(raw),
        "transition": transition,
    }


def inventory(directory: pathlib.Path, vmlinux: pathlib.Path) -> tuple[dict[str, Any], dict[str, Any]]:
    manifest_path = directory / "whole-image.manifest.json"
    manifest = load(manifest_path, "whole-image manifest")
    if (manifest.get("artifact_kind") != "ebpfos-whole-image-inventory"
            or manifest.get("format_version") not in {1, 2}
            or manifest.get("classification_complete") is not True
            or manifest.get("execution_proof_complete") is not False):
        fail("whole-image inventory has an invalid stage boundary")
    inputs = manifest.get("inputs")
    matches = [item for item in inputs if isinstance(item, dict) and item.get("id") == "vmlinux"] \
        if isinstance(inputs, list) else []
    if len(matches) != 1 or matches[0].get("machine") != "x86_64":
        fail("inventory lacks one x86_64 vmlinux input")
    source = matches[0]
    if source.get("sha256") != whole_image.sha256_file(vmlinux):
        fail("inventory vmlinux identity differs from the input image")
    for name in ("entities.ndjson", "relocations.ndjson"):
        artifact = manifest.get("artifacts", {}).get(name)
        stream = directory / name
        if (not isinstance(artifact, dict)
                or set(artifact) != {"bytes", "file", "records", "sha256"}
                or artifact["file"] != name
                or stream.stat().st_size != artifact["bytes"]
                or whole_image.sha256_file(stream) != artifact["sha256"]):
            fail(f"{name} differs from its inventory identity")
    return manifest, source


def validate_batch(pages: Sequence[Mapping[str, Any]],
                   fragments: Sequence[Mapping[str, Any]],
                   programs: Sequence[Mapping[str, Any]],
                   instances: Sequence[Mapping[str, Any]],
                   semantic_value: Mapping[str, Any],
                   semantic_sha256: str,
                   vmlinux: pathlib.Path | None = None,
                   relocation_sha256: str | None = None,
                   relocation_pages: Mapping[int, set[str]] | None = None) -> None:
    program_by_id = {}
    for program in programs:
        if (set(program) != {"advance", "id", "insns", "insns_sha256", "insns_size",
                            "program_type", "semantic_artifact_sha256", "semantic_engine",
                            "state_size", "transition", "verifier_admission"}
                or program["id"] in program_by_id
                or program["semantic_artifact_sha256"] != semantic_sha256
                or program["semantic_engine"] != semantic_value["semantic_engine"]["id"]
                or program["verifier_admission"] != "required"
                or program["program_type"] != "xdp"
                or program["state_size"] != semantic_value["semantic_engine"]["state_size"]
                or not isinstance(program["advance"], int) or program["advance"] <= 0):
            fail("proof-program record is malformed, duplicate, or stale")
        expected = proof_program(program["transition"],
                                 semantic_value["semantic_engine"], semantic_sha256)
        if program != expected:
            fail("proof-program differs from the canonical semantic lowering")
        program_by_id[program["id"]] = program
    family_by_id = {family["id"]: family for family in semantic_value["families"]}
    instance_by_id = {}
    for instance in instances:
        if (not isinstance(instance, dict)
                or set(instance) != {"binding_sha256", "capabilities", "effects",
                                    "family", "id", "native", "native_sha256", "program_id",
                                    "semantic_artifact_sha256", "size", "transition"}
                or instance.get("id") in instance_by_id
                or instance.get("semantic_artifact_sha256") != semantic_sha256
                or not isinstance(instance.get("native"), str)):
            fail("semantic instance record is malformed, duplicate, or stale")
        try:
            raw = bytes.fromhex(instance["native"])
        except ValueError as error:
            raise PageError("semantic instance native encoding is invalid") from error
        match = decode_instruction(raw, semantic_value["families"])
        family = family_by_id.get(instance["family"])
        if match is None or family is None or match[0]["id"] != family["id"]:
            fail("semantic instance has no exact declarative decoder")
        expected = semantic_instance(raw, family, match[1],
                                     semantic_value["semantic_engine"], semantic_sha256)
        if instance != expected or instance["program_id"] not in program_by_id:
            fail("semantic instance differs from its canonical lowering")
        instance_by_id[instance["id"]] = instance
    page_by_id = {}
    for page in pages:
        if (not isinstance(page.get("address"), int) or page["address"] % PAGE_SIZE
                or page.get("size") != PAGE_SIZE
                or page.get("id") != whole_image.stable_id(
                    "koperation-page-v2", "vmlinux", page["address"], PAGE_SIZE)
                or page["id"] in page_by_id
                or page.get("status") != "required-unproved"
                or page.get("execution_proof_complete") is not False):
            fail("page record is malformed, duplicate, or prematurely proved")
        cursor = page["address"]
        total = 0
        for extent in page.get("executable_extents", []):
            if (set(extent) != {"address", "native_bytes_sha256", "section", "size"}
                    or not isinstance(extent["address"], int)
                    or not isinstance(extent["size"], int) or extent["size"] <= 0
                    or extent["address"] < cursor
                    or extent["address"] + extent["size"] > page["address"] + PAGE_SIZE):
                fail("page executable extents overlap or leave their runtime page")
            cursor = extent["address"] + extent["size"]
            total += extent["size"]
        if (not total or total != page.get("executable_bytes")
                or not isinstance(page.get("lifted_bytes"), int)
                or not 0 <= page["lifted_bytes"] <= total):
            fail("page executable extent count differs from its byte total")
        page_by_id[page["id"]] = page
    page_fragments: dict[str, list[Mapping[str, Any]]] = {
        identity: [] for identity in page_by_id
    }
    page_programs: dict[str, set[str]] = {identity: set() for identity in page_by_id}
    image = whole_image.ElfImage(vmlinux, "vmlinux") if vmlinux else None
    sections = {
        section["name"]: section for section in image.sections
        if section["flags"] & whole_image.SHF_ALLOC
        and section["flags"] & whole_image.SHF_EXECINSTR
    } if image else {}
    source_sha256 = whole_image.sha256_file(vmlinux) if vmlinux else None
    try:
        if image:
            expected_pages: dict[int, list[dict[str, Any]]] = {}
            for section in sorted(sections.values(), key=lambda item: item["address"]):
                address = section["address"]
                end = address + section["size"]
                while address < end:
                    base = address & ~(PAGE_SIZE - 1)
                    size = min(base + PAGE_SIZE, end) - address
                    raw = image.bytes_at(section, address, size)
                    expected_pages.setdefault(base, []).append({
                        "address": address, "section": section["name"], "size": size,
                        "native_bytes_sha256": whole_image.sha256_bytes(raw),
                    })
                    address += size
            expected_ids = {
                whole_image.stable_id("koperation-page-v2", "vmlinux", base, PAGE_SIZE)
                for base in expected_pages
            }
            if set(page_by_id) != expected_ids:
                fail("page set omits or invents an exact executable runtime page")
            for base, extents in expected_pages.items():
                identity = whole_image.stable_id(
                    "koperation-page-v2", "vmlinux", base, PAGE_SIZE)
                page = page_by_id[identity]
                extents.sort(key=lambda item: (item["address"], item["section"]))
                cursor = base
                native_digest = hashlib.sha256()
                for extent in extents:
                    if extent["address"] < cursor:
                        fail("exact executable sections overlap within a runtime page")
                    section = sections[extent["section"]]
                    native_digest.update(image.bytes_at(
                        section, extent["address"], extent["size"]))
                    cursor = extent["address"] + extent["size"]
                expected_relocations = sorted(
                    relocation_pages.get(base, set())) if relocation_pages is not None else None
                mapping = page.get("runtime_mapping")
                if (page.get("executable_extents") != extents
                        or page.get("executable_bytes") !=
                        sum(extent["size"] for extent in extents)
                        or page.get("executable_bytes_sha256") !=
                        "sha256:" + native_digest.hexdigest()
                        or page.get("source_sha256") != source_sha256
                        or not isinstance(mapping, dict)
                        or mapping.get("address") != "link-address+kernel-runtime-slide"
                        or mapping.get("link_address") != base
                        or mapping.get("slide_source") != "x86_64-kernel-load-base"
                        or (relocation_sha256 is not None and
                            mapping.get("relocation_artifact_sha256") != relocation_sha256)
                        or (expected_relocations is not None and
                            page.get("relocation_ids") != expected_relocations)):
                    fail("page bytes or runtime/relocation provenance differs from exact vmlinux")
        previous = (-1, "")
        fragment_ids = set()
        for fragment in fragments:
            order = (fragment.get("native_address"), fragment.get("id"))
            steps = fragment.get("semantic_steps")
            if not isinstance(steps, list) or not steps:
                fail("fragment semantic step list is empty or malformed")
            if (not isinstance(order[0], int) or order <= previous
                    or not isinstance(order[1], str) or order[1] in fragment_ids
                    or order[1] != whole_image.stable_id(
                        "x86-ebpf-fragment-v4", fragment.get("basic_block_id"),
                        fragment.get("native_address"), fragment.get("native_size"),
                        whole_image.canonical_bytes(steps).hex(),
                        semantic_sha256)
                    or fragment.get("semantic_artifact_sha256") != semantic_sha256
                    or fragment.get("semantic_engine") != semantic_value["semantic_engine"]["id"]
                    or fragment.get("verifier_admission") != "required"
                    or fragment.get("equivalence_status") != "verifier-runtime-required"):
                fail("fragment ordering, identity, semantics, or program binding is invalid")
            step_cursor = 0
            expected_preconditions = set()
            expected_effects = set()
            expected_capabilities = set()
            fragment_programs = set()
            native_steps = bytearray()
            for step in steps:
                instance = instance_by_id.get(step.get("instance_id")) \
                    if isinstance(step, dict) else None
                program = program_by_id.get(instance["program_id"]) if instance else None
                if (not isinstance(step, dict)
                        or set(step) != {"instance_id", "offset"}
                        or step["offset"] != step_cursor
                        or instance is None or program is None
                        or instance["size"] != program["advance"]):
                    fail("fragment semantic steps have a gap or stale instance")
                family = family_by_id[instance["family"]]
                step_cursor += instance["size"]
                native_steps.extend(bytes.fromhex(instance["native"]))
                fragment_programs.add(program["id"])
                expected_preconditions.update(family["preconditions"])
                expected_effects.update(instance["effects"])
                expected_capabilities.update(instance["capabilities"])
            if (step_cursor != fragment.get("native_size")
                    or fragment.get("semantic_preconditions") !=
                    sorted(expected_preconditions)
                    or fragment.get("effects") != sorted(expected_effects)
                    or fragment.get("capabilities") != sorted(expected_capabilities)
                    or whole_image.sha256_bytes(bytes(native_steps)) !=
                    fragment.get("native_bytes_sha256")):
                fail("fragment semantic steps do not cover its exact native range")
            extent_cursor = fragment["native_address"]
            page_ids = []
            for extent in fragment.get("page_extents", []):
                page = page_by_id.get(extent.get("page_id"))
                if (not isinstance(extent, dict)
                        or set(extent) != {"address", "native_bytes_sha256", "page_id", "size"}
                        or page is None or extent["address"] != extent_cursor
                        or not isinstance(extent["size"], int) or extent["size"] <= 0
                        or extent["address"] < page["address"]
                        or extent["address"] + extent["size"] > page["address"] + PAGE_SIZE):
                    fail("fragment page extents have a gap, overlap, or cross-page loss")
                extent_cursor += extent["size"]
                page_ids.append(page["id"])
                page_fragments[page["id"]].append(extent)
                page_programs[page["id"]].update(fragment_programs)
            if (extent_cursor != fragment["native_address"] + fragment["native_size"]
                    or page_ids != fragment.get("page_ids")):
                fail("fragment page extents do not cover its exact native range")
            if image:
                section = sections.get(fragment.get("section"))
                raw = image.bytes_at(section, fragment["native_address"],
                                     fragment["native_size"]) if section else b""
                if (whole_image.sha256_bytes(raw) != fragment.get("native_bytes_sha256")
                        or raw != bytes(native_steps)
                        or fragment.get("source_sha256") != source_sha256):
                    fail("fragment native bytes differ from exact vmlinux")
                offset = 0
                for extent in fragment["page_extents"]:
                    if whole_image.sha256_bytes(raw[offset:offset + extent["size"]]) != \
                            extent["native_bytes_sha256"]:
                        fail("fragment page extent bytes differ from exact vmlinux")
                    offset += extent["size"]
            previous = order
            fragment_ids.add(fragment["id"])
        for identity, page in page_by_id.items():
            extents = sorted(page_fragments[identity], key=lambda item: item["address"])
            last_end = page["address"]
            lifted_bytes = 0
            for extent in extents:
                if extent["address"] < last_end:
                    fail("lifted fragment extents overlap within a runtime page")
                last_end = extent["address"] + extent["size"]
                lifted_bytes += extent["size"]
            if (lifted_bytes != page.get("lifted_bytes")
                    or sorted(page_programs[identity]) != page.get("program_ids")):
                fail("page lifted-byte total differs from its fragment extents")
    finally:
        if image:
            image.close()


def collect(args: argparse.Namespace) -> tuple[
        dict[str, Any], list[dict[str, Any]], list[dict[str, Any]],
        list[dict[str, Any]], list[dict[str, Any]]]:
    directory = pathlib.Path(args.manifest_dir).resolve()
    vmlinux = pathlib.Path(args.vmlinux).resolve()
    semantics_path = pathlib.Path(args.semantics).resolve()
    semantic_value = semantics(semantics_path)
    semantic_sha256 = whole_image.sha256_file(semantics_path)
    engine = semantic_value["semantic_engine"]
    family_by_id = {family["id"]: family for family in semantic_value["families"]}
    manifest, source = inventory(directory, vmlinux)
    objdump = pathlib.Path(args.objdump).resolve()
    tool = manifest.get("tools", {}).get("objdump")
    if (not objdump.is_file() or not isinstance(tool, dict)
            or tool.get("sha256") != whole_image.sha256_file(objdump)):
        fail("objdump decoder differs from exact inventory provenance")
    pages: dict[int, dict[str, Any]] = {}
    programs: dict[str, dict[str, Any]] = {}
    instances: dict[str, dict[str, Any]] = {}
    fragments: list[dict[str, Any]] = []
    family_coverage = {
        family["id"]: {
            "excluded": {
                reason: {"bytes": 0, "instructions": 0}
                for reason in sorted({"dual-use-writable-executable-state",
                                      *family["decoder"].get(
                                          "excluded_prefixes", {}).values(),
                                      *family["decoder"].get(
                                          "excluded_forms", {}).values()})
            },
            "family": family["id"],
            "lifted": {"bytes": 0, "instructions": 0},
        }
        for family in semantic_value["families"]
    }
    relocations = [record for record in whole_image.lines(directory / "relocations.ndjson")
                   if record.get("image") == "vmlinux"]
    if len(relocations) != source.get("relocations"):
        fail("vmlinux relocation records differ from inventory input")
    with whole_image.ElfImage(vmlinux, "vmlinux") as image:
        sections = {
            section["name"]: section for section in image.sections
            if section["flags"] & whole_image.SHF_ALLOC
            and section["flags"] & whole_image.SHF_EXECINSTR
        }
        decoded_sections = {
            section["name"]: section for section in image.executable_sections()
        }
        dual_use_sections = {
            name for name, section in sections.items()
            if section["flags"] & whole_image.SHF_WRITE
        }
        cursors = {name: section["address"] for name, section in sections.items()}

        def decoded_stream():
            for kind, value in whole_image.run_objdump(image, objdump):
                if kind != "instruction":
                    continue
                if value[0] in decoded_sections:
                    excluded_match = excluded_instruction(
                        value[2], semantic_value["families"])
                    if excluded_match is not None:
                        excluded = family_coverage[excluded_match[0]["id"]]["excluded"][
                            excluded_match[1]]
                        excluded["bytes"] += len(value[2])
                        excluded["instructions"] += 1
                    yield value
                    continue
                if value[0] in dual_use_sections:
                    match = decode_instruction(value[2], semantic_value["families"])
                    if match is not None:
                        excluded = family_coverage[match[0]["id"]]["excluded"][
                            "dual-use-writable-executable-state"]
                        excluded["bytes"] += len(value[2])
                        excluded["instructions"] += 1

        decoded_iter = decoded_stream()
        relocation_pages: dict[int, set[str]] = {}
        for relocation in relocations:
            section = sections.get(relocation.get("target_section"))
            if section is None:
                continue
            offset = relocation.get("offset")
            if not isinstance(offset, int) or offset < 0:
                fail("vmlinux executable relocation has an invalid offset")
            address = offset if section["address"] <= offset < section["address"] + section["size"] \
                else section["address"] + offset
            if not section["address"] <= address < section["address"] + section["size"]:
                fail("vmlinux executable relocation lies outside its target section")
            identity = whole_image.stable_id("runtime-relocation-v1",
                                             whole_image.canonical_bytes(relocation).hex())
            relocation_pages.setdefault(address & ~(PAGE_SIZE - 1), set()).add(identity)
        blocks = 0
        instructions = 0
        for entity in whole_image.lines(directory / "entities.ndjson"):
            if entity.get("image") != "vmlinux" or entity.get("kind") != "basic-block":
                continue
            required = {"address", "classification", "function_id", "id", "instructions",
                        "origin", "root_kinds", "section", "sha256", "size", "source_sha256"}
            classification = entity.get("classification")
            section = sections.get(entity.get("section"))
            decoded_origin = entity.get("origin") == "objdump-decoded"
            dual_use_origin = entity.get("origin") == \
                "dual-use-writable-executable-section"
            if (not required <= set(entity) or section is None
                    or entity["source_sha256"] != source["sha256"]
                    or not isinstance(classification, dict)
                    or classification.get("kind") != "koperation"
                    or classification.get("lowering") != "x86-instruction-lifter"
                    or classification.get("proof_status") != "equivalence-proof-required"
                    or not isinstance(entity["id"], str)
                    or not isinstance(entity["address"], int)
                    or not isinstance(entity["size"], int) or entity["size"] <= 0
                    or not isinstance(entity["instructions"], int)
                    or (decoded_origin and entity["instructions"] <= 0)
                    or (dual_use_origin and
                        (entity["instructions"] != 0
                         or not section["flags"] & whole_image.SHF_WRITE
                         or not isinstance(entity.get("state_region_id"), str)))
                    or not (decoded_origin or dual_use_origin)
                    or entity["address"] != cursors[entity["section"]]
                    or entity["address"] + entity["size"] > section["address"] + section["size"]):
                fail("x86 basic-block stream has a gap, overlap, or invalid binding")
            effects = strings(classification.get("effects"), "basic-block effects")
            capabilities = strings(classification.get("capabilities"), "basic-block capabilities")
            roots = strings(entity["root_kinds"], "basic-block roots", empty=True)
            raw = image.bytes_at(section, entity["address"], entity["size"])
            if whole_image.sha256_bytes(raw) != entity["sha256"]:
                fail("basic-block bytes differ from exact vmlinux")
            decoded = []
            if decoded_origin:
                decoded_bytes = 0
                while decoded_bytes < entity["size"]:
                    try:
                        decoded_section, decoded_address, instruction, mnemonic, operands = \
                            next(decoded_iter)
                    except StopIteration as error:
                        raise PageError(
                            "objdump instruction stream ended inside a basic block") from error
                    if (decoded_section != entity["section"]
                            or decoded_address != entity["address"] + decoded_bytes
                            or decoded_bytes + len(instruction) > entity["size"]
                            or raw[decoded_bytes:decoded_bytes + len(instruction)] != instruction):
                        fail("objdump instruction stream differs from exact basic-block bytes")
                    decoded.append((instruction, mnemonic, operands))
                    decoded_bytes += len(instruction)
                if len(decoded) != entity["instructions"]:
                    fail("objdump instruction count differs from exact basic-block record")
            cursors[entity["section"]] += entity["size"]
            blocks += 1
            instructions += entity["instructions"]
            offset = 0
            while offset < entity["size"]:
                address = entity["address"] + offset
                base = address & ~(PAGE_SIZE - 1)
                start = max(base, section["address"])
                end = min(base + PAGE_SIZE, section["address"] + section["size"])
                size = min(end - address, entity["size"] - offset)
                page = pages.setdefault(base, {
                    "address": base, "last_end": base, "blocks": 0,
                    "extents": 0, "instructions": 0, "executable_bytes": 0,
                    "effects": set(), "capabilities": set(), "roots": set(),
                    "membership": hashlib.sha256(), "last_block": None, "sections": set(),
                    "lifted_fragments": 0, "lifted_bytes": 0, "programs": set(),
                    "relocations": relocation_pages.get(base, set()),
                })
                if address < page["last_end"]:
                    fail("runtime executable page membership overlaps")
                extent = raw[offset:offset + size]
                page["membership"].update(whole_image.canonical_bytes({
                    "block_id": entity["id"], "address": address, "size": size,
                    "sha256": whole_image.sha256_bytes(extent),
                }))
                if page["last_block"] != entity["id"]:
                    page["blocks"] += 1
                    page["last_block"] = entity["id"]
                page["extents"] += 1
                page["instructions"] += entity["instructions"] if offset == 0 else 0
                page["effects"].update(effects)
                page["capabilities"].update(capabilities)
                page["roots"].update(roots)
                page["sections"].add(entity["section"])
                page["last_end"] = address + size
                page["executable_bytes"] += size
                offset += size
            runs: list[list[dict[str, Any]]] = []
            for step in lift(decoded, semantic_value["families"]):
                lifted = family_coverage[step["family"]]["lifted"]
                lifted["bytes"] += step["size"]
                lifted["instructions"] += 1
                if (not runs
                        or step["offset"] !=
                        runs[-1][-1]["offset"] + runs[-1][-1]["size"]):
                    runs.append([])
                runs[-1].append(step)
            for run in runs:
                run_offset = run[0]["offset"]
                run_size = run[-1]["offset"] + run[-1]["size"] - run_offset
                native = raw[run_offset:run_offset + run_size]
                address = entity["address"] + run_offset
                if (address > 0xFFFFFFFFFFFFFFFF - len(native)
                        or not canonical_x86_64(address)
                        or not canonical_x86_64(address + len(native))):
                    fail("lifted fragment violates its canonical RIP preconditions")
                semantic_steps = []
                semantic_effects = set()
                semantic_capabilities = set()
                semantic_preconditions = set()
                program_ids = set()
                for step in run:
                    step_native = bytes.fromhex(step["native"])
                    family = family_by_id[step["family"]]
                    instance = semantic_instance(
                        step_native, family, step["transition"], engine, semantic_sha256)
                    program = proof_program(step["transition"], engine, semantic_sha256)
                    instances.setdefault(instance["id"], instance)
                    programs.setdefault(program["id"], program)
                    program_ids.add(program["id"])
                    semantic_effects.update(instance["effects"])
                    semantic_capabilities.update(instance["capabilities"])
                    semantic_preconditions.update(family["preconditions"])
                    semantic_steps.append({
                        "instance_id": instance["id"],
                        "offset": step["offset"] - run_offset,
                    })
                page_ids = []
                page_extents = []
                remaining = len(native)
                extent_address = address
                while remaining:
                    base = extent_address & ~(PAGE_SIZE - 1)
                    page = pages[base]
                    size = min(base + PAGE_SIZE - extent_address, remaining)
                    page["lifted_fragments"] += 1
                    page["lifted_bytes"] += size
                    page["programs"].update(program_ids)
                    page_id = whole_image.stable_id(
                        "koperation-page-v2", "vmlinux", page["address"], PAGE_SIZE)
                    page_ids.append(page_id)
                    native_offset = extent_address - address
                    page_extents.append({
                        "address": extent_address, "page_id": page_id, "size": size,
                        "native_bytes_sha256": whole_image.sha256_bytes(
                            native[native_offset:native_offset + size]),
                    })
                    extent_address += size
                    remaining -= size
                fragments.append({
                    "basic_block_id": entity["id"],
                    "capabilities": sorted(semantic_capabilities),
                    "decoder": {"kind": "objdump+declarative-x86-v2",
                                "objdump_sha256": tool["sha256"],
                                "version": engine["id"]},
                    "effects": sorted(semantic_effects),
                    "equivalence_status": "verifier-runtime-required",
                    "id": whole_image.stable_id(
                        "x86-ebpf-fragment-v4", entity["id"], address, len(native),
                        whole_image.canonical_bytes(semantic_steps).hex(),
                        semantic_sha256),
                    "native_address": address,
                    "native_bytes_sha256": whole_image.sha256_bytes(native),
                    "native_size": len(native), "page_extents": page_extents,
                    "page_ids": page_ids,
                    "semantic_engine": engine["id"],
                    "semantic_preconditions": sorted(semantic_preconditions),
                    "semantic_artifact_sha256": semantic_sha256,
                    "semantic_steps": semantic_steps,
                    "section": entity["section"], "source_sha256": source["sha256"],
                    "verifier_admission": "required",
                })
        for name, section in sections.items():
            if cursors[name] != section["address"] + section["size"]:
                fail(f"executable section {name} is not fully covered by basic blocks")
        try:
            next(decoded_iter)
        except StopIteration:
            pass
        else:
            fail("objdump has instructions beyond the exact basic-block closure")
        records = []
        covered = 0
        for base in sorted(pages):
            page = pages[base]
            section_extents = []
            native_digest = hashlib.sha256()
            for section in sorted(sections.values(), key=lambda item: item["address"]):
                start = max(base, section["address"])
                end = min(base + PAGE_SIZE, section["address"] + section["size"])
                if end <= start:
                    continue
                raw = image.bytes_at(section, start, end - start)
                native_digest.update(raw)
                section_extents.append({
                    "address": start, "section": section["name"], "size": end - start,
                    "native_bytes_sha256": whole_image.sha256_bytes(raw),
                })
            executable_bytes = sum(item["size"] for item in section_extents)
            if (not section_extents or executable_bytes != page["executable_bytes"]
                    or {item["section"] for item in section_extents} != page["sections"]):
                fail("runtime page executable extents have a gap, overlap, or cross-section loss")
            covered += executable_bytes
            records.append({
                "address": page["address"], "basic_block_extents": page["extents"],
                "basic_blocks": page["blocks"],
                "capabilities": sorted(page["capabilities"]),
                "effects": sorted(page["effects"]), "execution_proof_complete": False,
                "id": whole_image.stable_id("koperation-page-v2", "vmlinux",
                                             page["address"], PAGE_SIZE),
                "image": "vmlinux", "instructions": page["instructions"],
                "lifted_fragments": page["lifted_fragments"],
                "lifted_bytes": page["lifted_bytes"],
                "executable_bytes": executable_bytes,
                "executable_bytes_sha256": "sha256:" + native_digest.hexdigest(),
                "executable_extents": section_extents,
                "kind": "executable-page",
                "page_size": PAGE_SIZE, "proof_status": "bulk-equivalence-proof-required",
                "status": "required-unproved",
                "relocation_ids": sorted(page["relocations"]),
                "root_kinds": sorted(page["roots"]), "sections": sorted(page["sections"]),
                "size": PAGE_SIZE, "source_sha256": source["sha256"],
                "membership_sha256": "sha256:" + page["membership"].hexdigest(),
                "program_ids": sorted(page["programs"]),
                "runtime_mapping": {
                    "address": "link-address+kernel-runtime-slide",
                    "link_address": page["address"],
                    "relocation_artifact_sha256":
                    manifest["artifacts"]["relocations.ndjson"]["sha256"],
                    "slide_source": "x86_64-kernel-load-base",
                },
            })
        executable = sum(section["size"] for section in sections.values())
        measured_executable = source.get("executable", {}).get(
            "bytes", source["code"]["executable_bytes"])
        if not records or covered != executable or executable != measured_executable:
            fail("page batching does not close the exact executable-byte set")
    program_records = sorted(programs.values(), key=lambda item: item["id"])
    instance_records = sorted(instances.values(), key=lambda item: item["id"])
    fragments.sort(key=lambda item: (item["native_address"], item["id"]))
    validate_batch(records, fragments, program_records, instance_records,
                   semantic_value, semantic_sha256, vmlinux,
                   manifest["artifacts"]["relocations.ndjson"]["sha256"],
                   relocation_pages)
    streams = {
        "page-obligations.ndjson": records,
        "fragment-proofs.ndjson": fragments,
        "proof-programs.ndjson": program_records,
        "semantic-instances.ndjson": instance_records,
    }
    artifacts = {}
    for name, values in streams.items():
        digest = hashlib.sha256()
        size = 0
        for record in values:
            wire = whole_image.canonical_bytes(record)
            digest.update(wire)
            size += len(wire)
        artifacts[name] = {
            "bytes": size, "file": name, "records": len(values),
            "sha256": "sha256:" + digest.hexdigest(),
        }
    pages_touched = sum(record["lifted_fragments"] > 0 for record in records)
    lifted_bytes = sum(record["native_size"] for record in fragments)
    if sum(item["lifted"]["bytes"] for item in family_coverage.values()) != lifted_bytes:
        fail("semantic-family lifted-byte accounting differs from fragment coverage")
    result = {
        "artifact_kind": "ebpfos-whole-image-page-obligations",
        "counts": {"basic_blocks": blocks, "executable_bytes": covered,
                   "instructions": instructions, "lifted_fragments": len(fragments),
                   "lifted_bytes": lifted_bytes, "lifted_pages_touched": pages_touched,
                   "pages": len(records), "proof_programs": len(program_records),
                   "semantic_instances": len(instance_records),
                   "page_bytes_proved": 0, "page_bytes_required": covered,
                   "page_proofs_proved": 0, "page_proofs_required": len(records),
                   "unproved_bytes": covered - lifted_bytes},
        "artifacts": artifacts,
        "entities_sha256": manifest["artifacts"]["entities.ndjson"]["sha256"],
        "execution_proof_complete": False,
        "family_coverage": [family_coverage[key] for key in sorted(family_coverage)],
        "format_version": 3,
        "inventory_manifest_sha256": whole_image.sha256_file(
            directory / "whole-image.manifest.json"),
        "native_fallback_policy": "forbidden", "page_size": PAGE_SIZE,
        "decoder": {"file": objdump.name, "sha256": tool["sha256"]},
        "relocations_sha256": manifest["artifacts"]["relocations.ndjson"]["sha256"],
        "semantic_engine": engine,
        "semantic_engine_sha256": semantic_sha256,
        "source": {"id": "vmlinux", "sha256": source["sha256"]},
    }
    return result, records, fragments, program_records, instance_records


def header_bytes(programs: Sequence[Mapping[str, Any]],
                 instances: Sequence[Mapping[str, Any]],
                 semantic_value: Mapping[str, Any],
                 manifest: Mapping[str, Any]) -> bytes:
    state_size = semantic_value["semantic_engine"]["state_size"]
    semantic_sha256 = manifest["semantic_engine_sha256"]
    encodings = [{**item, "bytes": bytes.fromhex(item["native"])}
                 for item in instances]
    program_set = whole_image.sha256_bytes(whole_image.canonical_bytes({
        "semantic_artifact_sha256": semantic_sha256,
        "programs": [{"id": item["id"], "sha256": item["insns_sha256"],
                      "transition": item["transition"]}
                     for item in programs],
    }))
    encoding_set = whole_image.sha256_bytes(whole_image.canonical_bytes({
        "semantic_artifact_sha256": semantic_sha256,
        "encodings": [{"binding_sha256": item["binding_sha256"],
                       "id": item["id"], "program_id": item["program_id"],
                       "sha256": item["native_sha256"],
                       "transition": item["transition"]}
                      for item in encodings],
    }))
    output = [
        "/* Generated by whole_image_pages.py; do not edit. */",
        "#ifndef EBPFOS_BULK_PROOF_GENERATED_H",
        "#define EBPFOS_BULK_PROOF_GENERATED_H",
        "#include <linux/bpf.h>",
        "#include <stddef.h>",
        "#include <stdint.h>",
        f"#define EBPFOS_BULK_STATE_SIZE {state_size}u",
        f'#define EBPFOS_BULK_SEMANTIC_SHA256 "{semantic_sha256}"',
        f'#define EBPFOS_BULK_FRAGMENT_SHA256 "{manifest["artifacts"]["fragment-proofs.ndjson"]["sha256"]}"',
        f'#define EBPFOS_BULK_PAGE_SHA256 "{manifest["artifacts"]["page-obligations.ndjson"]["sha256"]}"',
        f'#define EBPFOS_BULK_INVENTORY_SHA256 "{manifest["inventory_manifest_sha256"]}"',
        f'#define EBPFOS_BULK_SOURCE_SHA256 "{manifest["source"]["sha256"]}"',
        f'#define EBPFOS_BULK_RELOCATIONS_SHA256 "{manifest["relocations_sha256"]}"',
        f'#define EBPFOS_BULK_OBLIGATION_CLOSURE_SHA256 "{manifest["obligation_closure_sha256"]}"',
        f'#define EBPFOS_BULK_PROGRAM_SET_SHA256 "{program_set}"',
        f'#define EBPFOS_BULK_ENCODING_SET_SHA256 "{encoding_set}"',
        "#define EBPFOS_BULK_EFFECT_GPR_COPY 1u",
        "#define EBPFOS_BULK_EFFECT_GPR_IMMEDIATE 2u",
        "#define EBPFOS_BULK_EFFECT_GPR_EFFECTIVE_ADDRESS 3u",
        "#define EBPFOS_BULK_EFFECT_MEMORY_LOAD_GPR 4u",
        "#define EBPFOS_BULK_EFFECT_MEMORY_STORE_GPR 5u",
        "#define EBPFOS_BULK_MEMORY_CAP_READ 1u",
        "#define EBPFOS_BULK_MEMORY_CAP_WRITE 2u",
        "#define EBPFOS_BULK_MEMORY_ARENA_SIZE 64u",
        "#define EBPFOS_BULK_EA_HAS_BASE 1u",
        "#define EBPFOS_BULK_EA_HAS_INDEX 2u",
        "#define EBPFOS_BULK_EA_RIP_RELATIVE 4u",
        "#define EBPFOS_BULK_EXTENSION_IDENTITY 1u",
        "#define EBPFOS_BULK_EXTENSION_SIGN 2u",
        "#define EBPFOS_BULK_EXTENSION_ZERO 3u",
        "struct ebpfos_bulk_effect { uint8_t kind, destination, source, width; "
        "uint8_t encoded_width, extension; uint16_t reserved; uint64_t value; };",
        "struct ebpfos_bulk_program { const char *id; const char *sha256; "
        "uint32_t advance; const struct bpf_insn *insns; size_t count; };",
        "struct ebpfos_bulk_encoding { const char *id; const char *family; "
        "const char *sha256; const char *binding_sha256; const uint8_t *bytes; "
        "size_t size; size_t program_index; const struct ebpfos_bulk_effect *effects; "
        "size_t effect_count; };",
        "struct ebpfos_bulk_family { const char *name; size_t programs, encodings; };",
    ]
    transitions: dict[bytes, int] = {}

    def effects(transition: Mapping[str, Any]) -> tuple[str, int]:
        operations = transition["operations"]
        if not operations:
            return "NULL", 0
        key = whole_image.canonical_bytes(operations)
        index = transitions.get(key)
        if index is None:
            index = len(transitions)
            transitions[key] = index
            output.append(
                f"static const struct ebpfos_bulk_effect ebpfos_bulk_effects_{index}[] = {{")
            for operation in operations:
                if operation["op"] == "gpr.copy":
                    output.append("\t{ EBPFOS_BULK_EFFECT_GPR_COPY, %du, %du, %du, "
                                  "0u, 0u, 0u, UINT64_C(0) }," %
                                  (operation["destination"], operation["source"],
                                   operation["width"]))
                elif operation["op"] == "gpr.immediate":
                    output.append("\t{ EBPFOS_BULK_EFFECT_GPR_IMMEDIATE, %du, 0u, %du, "
                                  "%du, EBPFOS_BULK_EXTENSION_%s, 0u, UINT64_C(%u) }," %
                                  (operation["destination"], operation["width"],
                                   operation["encoded_width"],
                                   operation["extension"].upper(),
                                   operation["encoded_value"]))
                else:
                    flags = int(operation["has_base"]) | \
                        int(operation["has_index"]) << 1 | \
                        int(operation["rip_relative"]) << 2
                    kind = "GPR_EFFECTIVE_ADDRESS"
                    register = operation.get("destination")
                    if operation["op"] == "memory.gpr":
                        kind = "MEMORY_LOAD_GPR" if operation["direction"] == "load" \
                            else "MEMORY_STORE_GPR"
                        register = operation["register"]
                    output.append(
                        f"\t{{ EBPFOS_BULK_EFFECT_{kind}, %du, %du, %du, "
                        "%du, %du, %du, UINT64_C(%u) }," %
                        (register, operation["base"], operation["width"],
                         operation["index"], operation["scale_log2"], flags,
                         operation["displacement"] & 0xFFFFFFFFFFFFFFFF))
            output.append("};")
        return f"ebpfos_bulk_effects_{index}", len(operations)

    for item in encodings:
        effects(item["transition"])
    for index, program in enumerate(programs):
        output.append(f"static const struct bpf_insn ebpfos_bulk_insns_{index}[] = {{")
        for insn in program["insns"]:
            output.append("\t{ .code = %du, .dst_reg = %du, .src_reg = %du, "
                          ".off = %d, .imm = %d }," %
                          (insn["code"], insn["dst_reg"], insn["src_reg"],
                           insn["off"], insn["imm"]))
        output.append("};")
    for index, encoding in enumerate(encodings):
        values = ", ".join(f"0x{byte:02x}" for byte in encoding["bytes"])
        output.append(f"static const uint8_t ebpfos_bulk_native_{index}[] = {{ {values} }};")
    output.append("static const struct ebpfos_bulk_program ebpfos_bulk_programs[] = {")
    for index, program in enumerate(programs):
        output.append("\t{ \"%s\", \"%s\", %du, ebpfos_bulk_insns_%d, "
                      "sizeof(ebpfos_bulk_insns_%d) / sizeof(ebpfos_bulk_insns_%d[0]) }," %
                      (program["id"], program["insns_sha256"], program["advance"],
                       index, index, index))
    output.append("};")
    output.append("static const struct ebpfos_bulk_encoding ebpfos_bulk_encodings[] = {")
    program_indexes = {item["id"]: index for index, item in enumerate(programs)}
    for index, encoding in enumerate(encodings):
        effect_name, effect_count = effects(encoding["transition"])
        output.append("\t{ \"%s\", \"%s\", \"%s\", \"%s\", ebpfos_bulk_native_%d, "
                      "sizeof(ebpfos_bulk_native_%d), %du, %s, %du }," %
                      (encoding["id"], encoding["family"], encoding["native_sha256"],
                       encoding["binding_sha256"], index, index,
                       program_indexes[encoding["program_id"]], effect_name, effect_count))
    output.extend([
        "};",
        "static const struct ebpfos_bulk_family ebpfos_bulk_families[] = {",
    ])
    for family in sorted({item["family"] for item in encodings}):
        family_encodings = [item for item in encodings if item["family"] == family]
        family_programs = {item["program_id"] for item in family_encodings}
        output.append(f'\t{{ "{family}", {len(family_programs)}u, '
                      f'{len(family_encodings)}u }},')
    output.extend([
        "};",
        "#define EBPFOS_BULK_PROGRAM_COUNT "
        "(sizeof(ebpfos_bulk_programs) / sizeof(ebpfos_bulk_programs[0]))",
        "#define EBPFOS_BULK_ENCODING_COUNT "
        "(sizeof(ebpfos_bulk_encodings) / sizeof(ebpfos_bulk_encodings[0]))",
        "#define EBPFOS_BULK_FAMILY_COUNT "
        "(sizeof(ebpfos_bulk_families) / sizeof(ebpfos_bulk_families[0]))",
        "#endif",
        "",
    ])
    return "\n".join(output).encode("ascii")


def generate(args: argparse.Namespace) -> dict[str, Any]:
    output = pathlib.Path(args.output).resolve()
    if output.exists() or not output.parent.is_dir():
        fail("page-obligation output exists or has no parent")
    manifest, records, fragments, programs, instances = collect(args)
    manifest["obligation_closure_sha256"] = whole_image.sha256_bytes(
        whole_image.canonical_bytes(manifest))
    semantic_value = semantics(pathlib.Path(args.semantics).resolve())
    header = header_bytes(programs, instances, semantic_value, manifest)
    manifest["generated_header_sha256"] = whole_image.sha256_bytes(header)
    stage = pathlib.Path(tempfile.mkdtemp(prefix=".whole-image-pages.", dir=output.parent))
    try:
        for name, values in (("page-obligations.ndjson", records),
                             ("fragment-proofs.ndjson", fragments),
                             ("proof-programs.ndjson", programs),
                             ("semantic-instances.ndjson", instances)):
            with (stage / name).open("wb") as stream:
                for record in values:
                    stream.write(whole_image.canonical_bytes(record))
        (stage / "proof-batch.h").write_bytes(header)
        (stage / "page-obligations.manifest.json").write_bytes(
            whole_image.canonical_bytes(manifest))
        stage.rename(output)
    except BaseException:
        shutil.rmtree(stage, ignore_errors=True)
        raise
    return manifest


def verify(args: argparse.Namespace) -> dict[str, Any]:
    expected, records, fragments, programs, instances = collect(args)
    expected["obligation_closure_sha256"] = whole_image.sha256_bytes(
        whole_image.canonical_bytes(expected))
    semantic_value = semantics(pathlib.Path(args.semantics).resolve())
    header = header_bytes(programs, instances, semantic_value, expected)
    expected["generated_header_sha256"] = whole_image.sha256_bytes(header)
    directory = pathlib.Path(args.output).resolve()
    actual = load(directory / "page-obligations.manifest.json", "page manifest")
    if actual != expected:
        fail("page manifest differs from exact whole-image obligations")
    for name, values in (("page-obligations.ndjson", records),
                         ("fragment-proofs.ndjson", fragments),
                         ("proof-programs.ndjson", programs),
                         ("semantic-instances.ndjson", instances)):
        stream = directory / name
        artifact = actual["artifacts"][name]
        if (stream.stat().st_size != artifact["bytes"]
                or whole_image.sha256_file(stream) != artifact["sha256"]
                or not records_equal(stream, values)):
            fail(f"{name} differs from exact whole-image obligations")
    if (directory / "proof-batch.h").read_bytes() != header:
        fail("generated proof header differs from exact program batch")
    return actual


def parse_args(argv: Sequence[str]) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("command", choices=("generate", "verify"))
    parser.add_argument("--manifest-dir", required=True)
    parser.add_argument("--vmlinux", required=True)
    parser.add_argument("--output", required=True)
    parser.add_argument("--semantics", required=True)
    parser.add_argument("--objdump", default="/usr/bin/objdump")
    return parser.parse_args(argv)


def main(argv: Sequence[str] | None = None) -> int:
    args = parse_args(sys.argv[1:] if argv is None else argv)
    try:
        value = generate(args) if args.command == "generate" else verify(args)
    except (OSError, PageError, whole_image.WholeImageError) as error:
        print(f"whole-image-pages: {error}", file=sys.stderr)
        return 2
    counts = value["counts"]
    print("WHOLE_IMAGE_PAGE_OBLIGATIONS "
          f"pages={counts['pages']} blocks={counts['basic_blocks']} "
          f"bytes={counts['executable_bytes']} proved=0 "
          f"required={counts['page_proofs_required']} execution_proof_complete=0")
    for family in value["family_coverage"]:
        lifted = family["lifted"]
        excluded = ",".join(
            f"{reason}:{counts['instructions']}/{counts['bytes']}"
            for reason, counts in family["excluded"].items())
        print("WHOLE_IMAGE_FAMILY_COVERAGE "
              f"family={family['family']} lifted_instructions={lifted['instructions']} "
              f"lifted_bytes={lifted['bytes']} "
              f"excluded={excluded}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
