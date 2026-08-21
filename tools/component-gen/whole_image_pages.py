#!/usr/bin/env python3
"""Batch exact x86 whole-image basic blocks into page proof obligations."""

from __future__ import annotations

import argparse
import hashlib
import json
import pathlib
import shutil
import struct
import sys
import tempfile
from typing import Any, Mapping, Sequence

import whole_image


PAGE_SIZE = 4096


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


def semantics(path: pathlib.Path) -> tuple[dict[str, Any], list[tuple[bytes, dict[str, Any]]]]:
    value = load(path, "x86 semantic engine")
    if (set(value) != {"artifact_kind", "families", "format_version", "semantic_engine"}
            or value["artifact_kind"] != "ebpfos-x86-ebpf-semantic-engine"
            or value["format_version"] != 1
            or not isinstance(value["semantic_engine"], dict)
            or set(value["semantic_engine"]) !=
            {"id", "proof_input", "state", "state_layout", "transition"}):
        fail("x86 semantic engine envelope is invalid")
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
    encodings: list[tuple[bytes, dict[str, Any]]] = []
    ids = set()
    raw_encodings = set()
    for family in families:
        if (not isinstance(family, dict)
                or set(family) != {"capabilities", "effects", "encodings", "id",
                                   "preconditions", "proof_template", "state_transition"}
                or not isinstance(family["id"], str) or not family["id"]
                or family["id"] in ids
                or family["proof_template"] != "xdp-state-rip-add-u64"
                or family["state_transition"] !=
                "rip+=encoding-size;registers,flags,memory,control=preserve"):
            fail("x86 semantic family is malformed or unsupported by the generic engine")
        strings(family["effects"], "semantic family effects")
        strings(family["capabilities"], "semantic family capabilities")
        strings(family["preconditions"], "semantic family preconditions")
        if not isinstance(family["encodings"], list) or not family["encodings"]:
            fail("x86 semantic family has no encodings")
        for encoded in family["encodings"]:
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
            encodings.append((raw, family))
        ids.add(family["id"])
    encodings.sort(key=lambda item: (-len(item[0]), item[0]))
    return value, encodings


def lift(decoded: Sequence[tuple[bytes, str, str]],
         encodings: Sequence[tuple[bytes, Mapping[str, Any]]]) -> list[dict[str, Any]] | None:
    offset = 0
    result = []
    for raw, mnemonic, operands in decoded:
        match = next(((encoding, family) for encoding, family in encodings
                      if raw == encoding), None)
        if match is None:
            return None
        encoding, family = match
        result.append({"encoding_sha256": whole_image.sha256_bytes(encoding),
                       "family": family["id"], "mnemonic": mnemonic,
                       "offset": offset, "operands": operands, "size": len(encoding)})
        offset += len(encoding)
    return result


def proof_program(advance: int, engine: Mapping[str, Any],
                  semantic_sha256: str) -> dict[str, Any]:
    if not 0 < advance <= 0x7FFFFFFF:
        fail("proof-program PC advance is out of range")
    state_size = engine.get("state_size")
    if not isinstance(state_size, int) or state_size <= 0:
        fail("proof-program semantic state size is invalid")
    # The verifier sees this complete state transition.  Only RIP is changed;
    # the rest of the fixed-size packet is preserved byte-for-byte.
    insns = [
        {"code": 0xB7, "dst_reg": 0, "src_reg": 0, "off": 0, "imm": 0},
        {"code": 0x61, "dst_reg": 2, "src_reg": 1, "off": 0, "imm": 0},
        {"code": 0x61, "dst_reg": 3, "src_reg": 1, "off": 4, "imm": 0},
        {"code": 0xBF, "dst_reg": 4, "src_reg": 2, "off": 0, "imm": 0},
        {"code": 0x07, "dst_reg": 4, "src_reg": 0, "off": 0, "imm": state_size},
        {"code": 0x2D, "dst_reg": 4, "src_reg": 3, "off": 10, "imm": 0},
        {"code": 0x79, "dst_reg": 5, "src_reg": 2, "off": 0, "imm": 0},
        {"code": 0xBF, "dst_reg": 6, "src_reg": 5, "off": 0, "imm": 0},
        {"code": 0x07, "dst_reg": 6, "src_reg": 0, "off": 0, "imm": advance},
        {"code": 0xAD, "dst_reg": 6, "src_reg": 5, "off": 6, "imm": 0},
        {"code": 0xBF, "dst_reg": 7, "src_reg": 6, "off": 0, "imm": 0},
        {"code": 0x77, "dst_reg": 7, "src_reg": 0, "off": 0, "imm": 47},
        {"code": 0x15, "dst_reg": 7, "src_reg": 0, "off": 1, "imm": 0},
        {"code": 0x55, "dst_reg": 7, "src_reg": 0, "off": 2, "imm": 0x1FFFF},
        {"code": 0x7B, "dst_reg": 2, "src_reg": 6, "off": 0, "imm": 0},
        {"code": 0xB7, "dst_reg": 0, "src_reg": 0, "off": 0, "imm": 2},
        {"code": 0x95, "dst_reg": 0, "src_reg": 0, "off": 0, "imm": 0},
    ]
    raw = b"".join(struct.pack("<BBhi", item["code"],
                               item["dst_reg"] | item["src_reg"] << 4,
                               item["off"], item["imm"]) for item in insns)
    identity = whole_image.stable_id("x86-ebpf-program-v2", semantic_sha256, raw.hex())
    return {"advance": advance, "id": identity, "insns": insns,
            "insns_sha256": whole_image.sha256_bytes(raw), "insns_size": len(raw),
            "program_type": "xdp", "semantic_engine": engine["id"],
            "semantic_artifact_sha256": semantic_sha256,
            "state_size": state_size,
            "verifier_admission": "required"}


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
                   semantic_value: Mapping[str, Any],
                   semantic_sha256: str,
                   decoded_encodings: Sequence[tuple[bytes, Mapping[str, Any]]],
                   vmlinux: pathlib.Path | None = None,
                   relocation_sha256: str | None = None,
                   relocation_pages: Mapping[int, set[str]] | None = None) -> None:
    program_by_id = {}
    for program in programs:
        if (set(program) != {"advance", "id", "insns", "insns_sha256", "insns_size",
                            "program_type", "semantic_artifact_sha256", "semantic_engine",
                            "state_size", "verifier_admission"}
                or program["id"] in program_by_id
                or program["semantic_artifact_sha256"] != semantic_sha256
                or program["semantic_engine"] != semantic_value["semantic_engine"]["id"]
                or program["verifier_admission"] != "required"
                or program["program_type"] != "xdp"
                or program["state_size"] != semantic_value["semantic_engine"]["state_size"]
                or not isinstance(program["advance"], int) or program["advance"] <= 0):
            fail("proof-program record is malformed, duplicate, or stale")
        expected = proof_program(program["advance"],
                                 semantic_value["semantic_engine"], semantic_sha256)
        if program != expected:
            fail("proof-program differs from the canonical semantic lowering")
        program_by_id[program["id"]] = program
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
    encodings = {}
    families = {family["id"]: family for family in semantic_value["families"]}
    for raw, family in decoded_encodings:
        encodings[whole_image.sha256_bytes(raw)] = (raw, family)
    page_fragments: dict[str, list[Mapping[str, Any]]] = {
        identity: [] for identity in page_by_id
    }
    page_programs: dict[str, set[str]] = {identity: set() for identity in page_by_id}
    image = whole_image.ElfImage(vmlinux, "vmlinux") if vmlinux else None
    sections = {section["name"]: section for section in image.executable_sections()} \
        if image else {}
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
            program = program_by_id.get(fragment.get("program_id"))
            if (not isinstance(order[0], int) or order <= previous
                    or not isinstance(order[1], str) or order[1] in fragment_ids
                    or order[1] != whole_image.stable_id(
                        "x86-ebpf-fragment-v2", fragment.get("basic_block_id"),
                        fragment.get("program_id"), semantic_sha256)
                    or fragment.get("semantic_artifact_sha256") != semantic_sha256
                    or fragment.get("semantic_engine") != semantic_value["semantic_engine"]["id"]
                    or fragment.get("verifier_admission") != "required"
                    or fragment.get("equivalence_status") != "verifier-runtime-required"
                    or program is None
                    or fragment.get("proof_program_sha256") != program["insns_sha256"]
                    or fragment.get("native_size") != program["advance"]):
                fail("fragment ordering, identity, semantics, or program binding is invalid")
            step_cursor = 0
            expected_preconditions = set()
            expected_effects = set()
            expected_capabilities = set()
            for step in fragment.get("semantic_steps", []):
                match = encodings.get(step.get("encoding_sha256"))
                if (not isinstance(step, dict)
                        or set(step) != {"encoding_sha256", "family", "mnemonic",
                                        "offset", "operands", "size"}
                        or match is None or step["offset"] != step_cursor
                        or step["family"] != match[1]["id"]
                        or step["size"] != len(match[0])):
                    fail("fragment semantic steps have a gap, overlap, or stale encoding")
                step_cursor += step["size"]
                expected_preconditions.update(match[1]["preconditions"])
                expected_effects.update(match[1]["effects"])
                expected_capabilities.update(match[1]["capabilities"])
            if (step_cursor != fragment["native_size"]
                    or fragment.get("semantic_preconditions") != sorted(expected_preconditions)
                    or fragment.get("effects") != sorted(expected_effects)
                    or fragment.get("capabilities") != sorted(expected_capabilities)):
                fail("fragment semantic steps do not cover the exact native range")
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
                page_programs[page["id"]].add(program["id"])
            if (extent_cursor != fragment["native_address"] + fragment["native_size"]
                    or page_ids != fragment.get("page_ids")):
                fail("fragment page extents do not cover its exact native range")
            if image:
                section = sections.get(fragment.get("section"))
                raw = image.bytes_at(section, fragment["native_address"],
                                     fragment["native_size"]) if section else b""
                if (whole_image.sha256_bytes(raw) != fragment.get("native_bytes_sha256")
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
        dict[str, Any], list[dict[str, Any]], list[dict[str, Any]], list[dict[str, Any]]]:
    directory = pathlib.Path(args.manifest_dir).resolve()
    vmlinux = pathlib.Path(args.vmlinux).resolve()
    semantics_path = pathlib.Path(args.semantics).resolve()
    semantic_value, encodings = semantics(semantics_path)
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
    fragments: list[dict[str, Any]] = []
    relocations = [record for record in whole_image.lines(directory / "relocations.ndjson")
                   if record.get("image") == "vmlinux"]
    if len(relocations) != source.get("relocations"):
        fail("vmlinux relocation records differ from inventory input")
    with whole_image.ElfImage(vmlinux, "vmlinux") as image:
        sections = {section["name"]: section for section in image.executable_sections()}
        cursors = {name: section["address"] for name, section in sections.items()}
        decoded_iter = (value for kind, value in whole_image.run_objdump(image, objdump)
                        if kind == "instruction" and value[0] in sections)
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
            if (not required <= set(entity) or section is None
                    or entity["source_sha256"] != source["sha256"]
                    or not isinstance(classification, dict)
                    or classification.get("kind") != "koperation"
                    or classification.get("lowering") != "x86-instruction-lifter"
                    or classification.get("proof_status") != "equivalence-proof-required"
                    or not isinstance(entity["id"], str)
                    or not isinstance(entity["address"], int)
                    or not isinstance(entity["size"], int) or entity["size"] <= 0
                    or not isinstance(entity["instructions"], int) or entity["instructions"] <= 0
                    or entity["origin"] != "objdump-decoded"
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
                    "lifted_blocks": 0, "lifted_bytes": 0, "programs": set(),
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
            lifted = lift(decoded, encodings)
            if lifted is not None:
                if (entity["address"] > 0xFFFFFFFFFFFFFFFF - entity["size"]
                        or not canonical_x86_64(entity["address"])
                        or not canonical_x86_64(entity["address"] + entity["size"])):
                    fail("lifted fragment violates its canonical RIP preconditions")
                semantic_families = [family_by_id[step["family"]] for step in lifted]
                semantic_effects = sorted({effect for family in semantic_families
                                           for effect in family["effects"]})
                semantic_capabilities = sorted({capability for family in semantic_families
                                                for capability in family["capabilities"]})
                preconditions = sorted({condition for family in semantic_families
                                        for condition in family["preconditions"]})
                program = proof_program(entity["size"], engine, semantic_sha256)
                programs.setdefault(program["id"], program)
                page_ids = []
                page_extents = []
                remaining = entity["size"]
                address = entity["address"]
                while remaining:
                    base = address & ~(PAGE_SIZE - 1)
                    page = pages[base]
                    size = min(base + PAGE_SIZE - address, remaining)
                    page["lifted_blocks"] += 1
                    page["lifted_bytes"] += size
                    page["programs"].add(program["id"])
                    page_id = whole_image.stable_id(
                        "koperation-page-v2", "vmlinux", page["address"], PAGE_SIZE)
                    page_ids.append(page_id)
                    native_offset = address - entity["address"]
                    page_extents.append({
                        "address": address, "page_id": page_id, "size": size,
                        "native_bytes_sha256": whole_image.sha256_bytes(
                            raw[native_offset:native_offset + size]),
                    })
                    address += size
                    remaining -= size
                fragments.append({
                    "basic_block_id": entity["id"], "capabilities": semantic_capabilities,
                    "decoder": {"kind": "objdump+exact-encoding-table",
                                "objdump_sha256": tool["sha256"],
                                "version": engine["id"]},
                    "effects": semantic_effects,
                    "equivalence_status": "verifier-runtime-required",
                    "id": whole_image.stable_id("x86-ebpf-fragment-v2", entity["id"],
                                                 program["id"], semantic_sha256),
                    "native_address": entity["address"],
                    "native_bytes_sha256": entity["sha256"],
                    "native_size": entity["size"], "page_extents": page_extents,
                    "page_ids": page_ids,
                    "program_id": program["id"], "proof_program_sha256": program["insns_sha256"],
                    "semantic_engine": engine["id"], "semantic_preconditions": preconditions,
                    "semantic_artifact_sha256": semantic_sha256,
                    "semantic_steps": lifted,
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
                "lifted_basic_blocks": page["lifted_blocks"],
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
        if not records or covered != executable or executable != source["code"]["executable_bytes"]:
            fail("page batching does not close the exact executable-byte set")
    program_records = sorted(programs.values(), key=lambda item: item["id"])
    fragments.sort(key=lambda item: (item["native_address"], item["id"]))
    validate_batch(records, fragments, program_records, semantic_value,
                   semantic_sha256, encodings, vmlinux,
                   manifest["artifacts"]["relocations.ndjson"]["sha256"],
                   relocation_pages)
    streams = {
        "page-obligations.ndjson": records,
        "fragment-proofs.ndjson": fragments,
        "proof-programs.ndjson": program_records,
    }
    artifacts = {}
    for name, values in streams.items():
        wire = b"".join(whole_image.canonical_bytes(record) for record in values)
        artifacts[name] = {"bytes": len(wire), "file": name, "records": len(values),
                           "sha256": whole_image.sha256_bytes(wire)}
    pages_touched = sum(record["lifted_basic_blocks"] > 0 for record in records)
    lifted_bytes = sum(record["native_size"] for record in fragments)
    result = {
        "artifact_kind": "ebpfos-whole-image-page-obligations",
        "counts": {"basic_blocks": blocks, "executable_bytes": covered,
                   "instructions": instructions, "lifted_basic_blocks": len(fragments),
                   "lifted_bytes": lifted_bytes, "lifted_pages_touched": pages_touched,
                   "pages": len(records), "proof_programs": len(program_records),
                   "page_bytes_proved": 0, "page_bytes_required": covered,
                   "page_proofs_proved": 0, "page_proofs_required": len(records),
                   "unproved_basic_blocks": blocks - len(fragments),
                   "unproved_bytes": covered - lifted_bytes},
        "artifacts": artifacts,
        "entities_sha256": manifest["artifacts"]["entities.ndjson"]["sha256"],
        "execution_proof_complete": False, "format_version": 1,
        "inventory_manifest_sha256": whole_image.sha256_file(
            directory / "whole-image.manifest.json"),
        "native_fallback_policy": "forbidden", "page_size": PAGE_SIZE,
        "decoder": {"file": objdump.name, "sha256": tool["sha256"]},
        "relocations_sha256": manifest["artifacts"]["relocations.ndjson"]["sha256"],
        "semantic_engine": engine,
        "semantic_engine_sha256": semantic_sha256,
        "source": {"id": "vmlinux", "sha256": source["sha256"]},
    }
    return result, records, fragments, program_records


def header_bytes(programs: Sequence[Mapping[str, Any]],
                 semantic_value: Mapping[str, Any],
                 manifest: Mapping[str, Any]) -> bytes:
    state_size = semantic_value["semantic_engine"]["state_size"]
    semantic_sha256 = manifest["semantic_engine_sha256"]
    encodings = []
    for family in semantic_value["families"]:
        for encoded in family["encodings"]:
            raw = bytes.fromhex(encoded)
            encodings.append({
                "bytes": raw, "family": family["id"],
                "id": whole_image.stable_id("x86-native-semantic-v2",
                                             semantic_sha256, family["id"], raw.hex()),
                "sha256": whole_image.sha256_bytes(raw),
            })
    encodings.sort(key=lambda item: (item["family"], item["bytes"]))
    program_set = whole_image.sha256_bytes(whole_image.canonical_bytes({
        "semantic_artifact_sha256": semantic_sha256,
        "programs": [{"id": item["id"], "sha256": item["insns_sha256"]}
                     for item in programs],
    }))
    encoding_set = whole_image.sha256_bytes(whole_image.canonical_bytes({
        "semantic_artifact_sha256": semantic_sha256,
        "encodings": [{"id": item["id"], "sha256": item["sha256"]}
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
        "struct ebpfos_bulk_program { const char *id; const char *sha256; "
        "uint32_t advance; const struct bpf_insn *insns; size_t count; };",
        "struct ebpfos_bulk_encoding { const char *id; const char *family; "
        "const char *sha256; const uint8_t *bytes; size_t size; };",
    ]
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
    for index, encoding in enumerate(encodings):
        output.append("\t{ \"%s\", \"%s\", \"%s\", ebpfos_bulk_native_%d, "
                      "sizeof(ebpfos_bulk_native_%d) }," %
                      (encoding["id"], encoding["family"], encoding["sha256"],
                       index, index))
    output.extend([
        "};",
        "#define EBPFOS_BULK_PROGRAM_COUNT "
        "(sizeof(ebpfos_bulk_programs) / sizeof(ebpfos_bulk_programs[0]))",
        "#define EBPFOS_BULK_ENCODING_COUNT "
        "(sizeof(ebpfos_bulk_encodings) / sizeof(ebpfos_bulk_encodings[0]))",
        "#endif",
        "",
    ])
    return "\n".join(output).encode("ascii")


def generate(args: argparse.Namespace) -> dict[str, Any]:
    output = pathlib.Path(args.output).resolve()
    if output.exists() or not output.parent.is_dir():
        fail("page-obligation output exists or has no parent")
    manifest, records, fragments, programs = collect(args)
    manifest["obligation_closure_sha256"] = whole_image.sha256_bytes(
        whole_image.canonical_bytes(manifest))
    semantic_value, _encodings = semantics(pathlib.Path(args.semantics).resolve())
    header = header_bytes(programs, semantic_value, manifest)
    manifest["generated_header_sha256"] = whole_image.sha256_bytes(header)
    stage = pathlib.Path(tempfile.mkdtemp(prefix=".whole-image-pages.", dir=output.parent))
    try:
        for name, values in (("page-obligations.ndjson", records),
                             ("fragment-proofs.ndjson", fragments),
                             ("proof-programs.ndjson", programs)):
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
    expected, records, fragments, programs = collect(args)
    expected["obligation_closure_sha256"] = whole_image.sha256_bytes(
        whole_image.canonical_bytes(expected))
    semantic_value, _encodings = semantics(pathlib.Path(args.semantics).resolve())
    header = header_bytes(programs, semantic_value, expected)
    expected["generated_header_sha256"] = whole_image.sha256_bytes(header)
    directory = pathlib.Path(args.output).resolve()
    actual = load(directory / "page-obligations.manifest.json", "page manifest")
    if actual != expected:
        fail("page manifest differs from exact whole-image obligations")
    for name, values in (("page-obligations.ndjson", records),
                         ("fragment-proofs.ndjson", fragments),
                         ("proof-programs.ndjson", programs)):
        stream = directory / name
        artifact = actual["artifacts"][name]
        if (stream.stat().st_size != artifact["bytes"]
                or whole_image.sha256_file(stream) != artifact["sha256"]
                or list(whole_image.lines(stream)) != values):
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
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
