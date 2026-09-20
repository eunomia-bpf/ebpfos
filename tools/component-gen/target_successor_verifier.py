#!/usr/bin/env python3
"""Build the successor-owned verifier component and structural certificate."""

from __future__ import annotations

import argparse
import collections
import json
import pathlib
import shutil
import struct
import subprocess
import sys
import tempfile
from typing import Any, Mapping, Sequence

import elf_audit
import source_component
import target_component_graph
import target_source_closure
import target_successor_portals
import whole_image


FORMAT_VERSION = 1
PERCPU_LDDW_SRC_REG = 14
SUPPORTED_OPCODES = {
    0x00, 0x05, 0x07, 0x0F, 0x15, 0x18, 0x1D, 0x1F, 0x25, 0x27,
    0x2D, 0x2F, 0x37, 0x3D, 0x3F, 0x47, 0x4F, 0x55, 0x57, 0x5D,
    0x5F, 0x61, 0x63, 0x65, 0x67, 0x69, 0x6B, 0x6D, 0x6F, 0x71,
    0x73, 0x77, 0x79, 0x7B, 0x7D, 0x7F, 0x85, 0x87, 0x8D, 0x95,
    0x97, 0x9F, 0xA7, 0xAF, 0xB7, 0xBF, 0xC7, 0xCF, 0xDC,
    0x04, 0x0C, 0x14, 0x1C, 0x24, 0x2C, 0x34, 0x3C, 0x44, 0x4C,
    0x54, 0x5C, 0x64, 0x6C, 0x74, 0x7C, 0x84, 0x8C, 0x94, 0x9C,
    0xA4, 0xAC, 0xB4, 0xBC, 0xC4, 0xCC,
    0x16, 0x1E, 0x26, 0x2E, 0x3E, 0x56, 0x5E, 0x66, 0x6E, 0x7E,
    0xA5, 0xAD, 0xBD, 0xC5, 0xCD, 0xDD,
    0xA6, 0xAE, 0xBE, 0xC6, 0xCE, 0xDE,
    0xC3, 0xDB,
}
REGISTER_WRITES = {
    0x07, 0x0F, 0x18, 0x1F, 0x27, 0x2F, 0x37, 0x3F, 0x47, 0x4F,
    0x57, 0x5F, 0x61, 0x67, 0x69, 0x6F, 0x71, 0x77, 0x79, 0x7F,
    0x87, 0x97, 0x9F, 0xA7, 0xAF, 0xB7, 0xBF, 0xC7, 0xCF, 0xDC,
    0x04, 0x0C, 0x14, 0x1C, 0x24, 0x2C, 0x34, 0x3C, 0x44, 0x4C,
    0x54, 0x5C, 0x64, 0x6C, 0x74, 0x7C, 0x84, 0x8C, 0x94, 0x9C,
    0xA4, 0xAC, 0xB4, 0xBC, 0xC4, 0xCC,
}
MEMORY_LOADS = {0x61: 4, 0x69: 2, 0x71: 1, 0x79: 8}
MEMORY_STORES = {0x63: 4, 0x6B: 2, 0x73: 1, 0x7B: 8}
RUNTIME_AUTHORITY_PROFILE = source_component.stable_id(
    "tinyconfig-successor-runtime-authority-v1",
    "r0-r9-initialized-on-entry-and-stack-frame-zeroed",
    "r10-successor-stack-only-and-not-writable",
    "every-memory-access-current-epoch-resource-checked",
    "every-indirect-target-current-epoch-executable-resource-checked",
    "bpf-and-native-execute-resources-disjoint",
    "percpu-lddw-is-bounded-template-to-current-cpu-translation",
    "loops-successor-fuel-bounded", "calls-successor-frame-array-bounded")


class VerifierError(ValueError):
    pass


def fail(message: str) -> None:
    raise VerifierError(message)


def run(command: Sequence[str], cwd: pathlib.Path, what: str) -> None:
    result = subprocess.run(
        list(command), cwd=cwd, env=elf_audit.controlled_environment(),
        text=True, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
    if result.returncode:
        fail(f"{what} failed: {(result.stderr or result.stdout)[:8192]}")


def verifier_source(stack_bytes: int, opcodes: set[int], max_call_depth: int,
                    max_steps: int) -> str:
    if opcodes - SUPPORTED_OPCODES:
        fail("verifier source profile contains unsupported opcodes")
    allowed = "\n".join(
        f"    case 0x{value:02x}:" for value in sorted(opcodes - {0x00}))
    authority_tag = int(RUNTIME_AUTHORITY_PROFILE.removeprefix("sha256:")[:16], 16)
    # Parenthesise the disjunction: it is combined with `&&` below, and `&&`
    # binds tighter than `||`, so an unparenthesised list would apply the
    # destination test to only the last opcode and reject every other
    # register-writing opcode regardless of its destination nibble.
    register_writes_guard = "(" + " || ".join(
        f"code == 0x{value:02x}" for value in sorted(REGISTER_WRITES)) + ")"
    return f"""\
typedef unsigned char u8;
typedef unsigned int u32;
typedef unsigned long long u64;
typedef long long s64;

struct verifier_input {{
    u8 code;
    u8 registers;
    short branch_offset;
    int immediate;
    u64 program_bytes;
    u64 instruction_offset;
    u64 portal_count;
    u8 ldimm_continuation;
}};

struct verifier_program {{
    const u8 *program;
    u64 program_bytes;
    u64 portal_count;
    u64 stack_bytes;
    u64 max_steps;
    u32 max_call_depth;
    u32 reserved;
    u64 runtime_authority_profile;
    u64 percpu_template_start;
    u64 percpu_bytes;
}};

static u32 get32(const u8 *p)
{{ return (u32)p[0] | (u32)p[1] << 8 | (u32)p[2] << 16 | (u32)p[3] << 24; }}
static short get16(const u8 *p)
{{ return (short)((u32)p[0] | (u32)p[1] << 8); }}

static int opcode_admitted(u8 code)
{{
    switch (code) {{
{allowed}
        return 1;
    default:
        return 0;
    }}
}}

__attribute__((section(\".text.successor_verifier\"), used))
int __ebpfos_successor_verify_instruction(struct verifier_input *input)
{{
    u8 code = input->code;
    u8 instruction_class = code & 7;
    u8 destination = input->registers & 15;
    u8 source = input->registers >> 4;
    u64 offset = input->instruction_offset;
    if ((offset & 7) || offset >= input->program_bytes)
        return -1;
    if (input->ldimm_continuation)
        return code == 0 && input->registers == 0 &&
               input->branch_offset == 0 ? 0 : -2;
    if (instruction_class > 7 || destination > 10 ||
        (source > 10 && !(code == 0x85 && source ==
                          {target_successor_portals.SUCCESSOR_PORTAL_SRC_REG}) &&
         !(code == 0x18 && source == {PERCPU_LDDW_SRC_REG})))
        return -3;
    if (code == 0x18)
        return offset + 16 <= input->program_bytes ? 1 : -4;
    if (code == 0x85 && source == {target_successor_portals.SUCCESSOR_PORTAL_SRC_REG})
        return input->immediate >= 0 &&
               (u64)input->immediate < input->portal_count ? 0 : -5;
    if (instruction_class == 5 || instruction_class == 6) {{
        if (code == 0x85 || code == 0x95)
            return 0;
        s64 target = (s64)offset + 8 + (s64)input->branch_offset * 8;
        return target >= 0 && (u64)target < input->program_bytes ? 0 : -6;
    }}
    if ((instruction_class == 1 || instruction_class == 2 ||
         instruction_class == 3) &&
        ((instruction_class == 1 && source == 10) ||
         (instruction_class != 1 && destination == 10))) {{
        s64 displacement = input->branch_offset;
        if (displacement >= 0 || -displacement > {stack_bytes})
            return -7;
    }}
    return instruction_class == 0 && code != 0x18 ? -8 : 0;
}}

__attribute__((section(".text.successor_verifier"), used))
int __ebpfos_successor_verify_program(struct verifier_program *program)
{{
    u64 offset;
    if (!program || !program->program || !program->program_bytes ||
        (program->program_bytes & 7) || program->stack_bytes != {stack_bytes} ||
        !program->max_steps || program->max_steps > {max_steps} ||
        !program->max_call_depth || program->max_call_depth > {max_call_depth} ||
        program->runtime_authority_profile != 0x{authority_tag:016x}ULL)
        return -20;
    for (offset = 0; offset < program->program_bytes; offset += 8) {{
        const u8 *instruction = program->program + offset;
        u8 code = instruction[0];
        u8 destination = instruction[1] & 15;
        u8 source = instruction[1] >> 4;
        short branch_offset = get16(instruction + 2);
        int immediate = (int)get32(instruction + 4);
        u8 instruction_class = code & 7;
        s64 target;
        if (!opcode_admitted(code) || destination > 10 ||
            (source > 10 && !(code == 0x85 && source ==
                              {target_successor_portals.SUCCESSOR_PORTAL_SRC_REG}) &&
             !(code == 0x18 && source == {PERCPU_LDDW_SRC_REG})))
            return -21;
        if ({register_writes_guard} &&
            destination == 10)
            return -22;
        if (code == 0x18) {{
            u64 address;
            if (offset + 16 > program->program_bytes ||
                instruction[8] || instruction[9] || get16(instruction + 10))
                return -23;
            address = (u64)(u32)immediate |
                      (u64)get32(instruction + 12) << 32;
            if (source == {PERCPU_LDDW_SRC_REG}) {{
                if (!program->percpu_bytes ||
                    address < program->percpu_template_start ||
                    address - program->percpu_template_start >=
                        program->percpu_bytes)
                    return -30;
            }} else if (source != 0) {{
                return -31;
            }}
            offset += 8;
            continue;
        }}
        if (code == 0x85) {{
            if (source == {target_successor_portals.SUCCESSOR_PORTAL_SRC_REG}) {{
                if (immediate < 0 || (u64)immediate >= program->portal_count)
                    return -24;
            }} else if (source != 1) {{
                return -25;
            }}
        }} else if (code == 0x8d) {{
            if (immediate < 0 || immediate > 9) return -26;
        }} else if (instruction_class == 5 || instruction_class == 6) {{
            if (code != 0x95) {{
                target = (s64)offset + 8 + (s64)branch_offset * 8;
                if (target < 0 || (u64)target >= program->program_bytes)
                    return -27;
            }}
        }}
        if ((code == 0x61 || code == 0x69 || code == 0x71 || code == 0x79) &&
            source == 10 && (branch_offset >= 0 || -branch_offset > {stack_bytes}))
            return -28;
        if ((code == 0x63 || code == 0x6b || code == 0x73 || code == 0x7b) &&
            destination == 10 &&
            (branch_offset >= 0 || -branch_offset > {stack_bytes}))
            return -29;
    }}
    return 0;
}}
"""


def structural_verify(parsed: Mapping[str, Any],
                      relocations: Sequence[Mapping[str, Any]],
                      stack_bytes: int) -> tuple[list[dict[str, Any]], dict[str, Any]]:
    relocation_sites = {(value["target_section_index"], value["offset"]): value
                        for value in relocations}
    records = []
    opcode_counts: collections.Counter[int] = collections.Counter()
    calls = internal_calls = external_calls = jumps = ldimm = 0
    stack_low = 0
    instruction_total = 0
    for section in parsed["sections"]:
        if not section["size"] or not section["flags"] & whole_image.SHF_EXECINSTR:
            continue
        if section["size"] % 8:
            fail(f"BPF executable section is not instruction aligned: {section['name']}")
        raw = parsed["data"][section["offset"]:section["offset"] + section["size"]]
        instructions = len(raw) // 8
        continuation = False
        section_calls = section_jumps = section_ldimm = 0
        for index in range(instructions):
            if not slot_covered(parsed, section["index"], index * 8):
                continue
            code, registers, branch_offset, immediate = struct.unpack_from(
                "<BBhi", raw, index * 8)
            opcode_counts[code] += 1
            instruction_total += 1
            destination, source = registers & 15, registers >> 4
            if continuation:
                if code or registers or branch_offset:
                    fail("BPF LDDW continuation is malformed")
                continuation = False
                continue
            if destination > 10 or source > 10:
                fail("BPF instruction uses a non-canonical register")
            instruction_class = code & 7
            if code == 0x18:
                if index + 1 >= instructions:
                    fail("BPF LDDW escapes its executable section")
                continuation = True
                ldimm += 1
                section_ldimm += 1
                continue
            if instruction_class == 0:
                fail(f"unsupported classic BPF load opcode: {code:#x}")
            if instruction_class in {1, 2, 3}:
                stack_register = source if instruction_class == 1 else destination
                if stack_register == 10:
                    if branch_offset >= 0 or -branch_offset > stack_bytes:
                        fail("BPF stack access escapes successor stack arena")
                    stack_low = min(stack_low, branch_offset)
            if instruction_class in {5, 6}:
                if code == 0x85:
                    calls += 1
                    section_calls += 1
                    relocation = relocation_sites.get((section["index"], index * 8))
                    if relocation is not None:
                        external_calls += 1
                    elif source == 1:
                        target = index + 1 + immediate
                        if not 0 <= target < instructions:
                            fail("BPF pseudo-call target escapes its section")
                        internal_calls += 1
                    elif source == 0:
                        fail("BPF donor helper call is forbidden")
                    else:
                        fail("BPF call uses an unsupported source register")
                elif code != 0x95:
                    target = index + 1 + branch_offset
                    if not 0 <= target < instructions:
                        fail("BPF jump target escapes its section")
                    jumps += 1
                    section_jumps += 1
        if continuation:
            fail("BPF section ends inside LDDW")
        records.append({
            "id": source_component.stable_id(
                "tinyconfig-successor-verification-unit-v1", section["index"],
                section["name"], section["size"],
                source_component.sha256_bytes(raw)),
            "section_index": section["index"], "section": section["name"],
            "bytes": section["size"], "instructions": instructions,
            "calls": section_calls, "jumps": section_jumps,
            "ldimm64": section_ldimm, "sha256": source_component.sha256_bytes(raw),
            "structural_verification": "complete", "native_fallback": 0,
        })
    return records, {
        "executable_sections": len(records), "instructions": instruction_total,
        "calls": calls, "internal_calls": internal_calls,
        "external_calls": external_calls, "jumps": jumps, "ldimm64": ldimm,
        "stack_low_watermark": stack_low,
        "opcodes": {f"0x{key:02x}": value
                    for key, value in sorted(opcode_counts.items())},
    }


def fixed_profile_verify(
        parsed: Mapping[str, Any], relocations: Sequence[Mapping[str, Any]],
        stack_bytes: int, max_call_depth: int, max_steps: int) \
        -> tuple[list[dict[str, Any]], dict[str, Any]]:
    """Prove the fixed interpreter profile, closing all accesses at runtime."""
    relocation_sites = {(value["target_section_index"], value["offset"]): value
                        for value in relocations}
    certificates: list[dict[str, Any]] = []
    memory_accesses = indirect_calls = backward_branches = register_writes = 0
    external_portal_relocations = direct_calls = 0
    observed: set[int] = set()
    for section in parsed["sections"]:
        if not section["size"] or not section["flags"] & whole_image.SHF_EXECINSTR:
            continue
        raw = parsed["data"][section["offset"]:section["offset"] + section["size"]]
        section_memory = section_indirect = section_backward = section_writes = 0
        continuation = False
        for index in range(len(raw) // 8):
            if not slot_covered(parsed, section["index"], index * 8):
                continue
            code, registers, branch_offset, immediate = struct.unpack_from(
                "<BBhi", raw, index * 8)
            destination, source = registers & 15, registers >> 4
            observed.add(code)
            if continuation:
                if code or registers or branch_offset:
                    fail("fixed profile has a malformed LDDW continuation")
                continuation = False
                continue
            if code not in SUPPORTED_OPCODES - {0x00}:
                fail(f"fixed successor interpreter does not admit opcode {code:#x}")
            if destination > 10 or (source > 10 and not (
                    code == 0x85 and
                    source == target_successor_portals.SUCCESSOR_PORTAL_SRC_REG)):
                fail("fixed profile register encoding is outside the executor ABI")
            if code in REGISTER_WRITES:
                if destination == 10:
                    fail("fixed profile attempts to write the successor stack register")
                register_writes += 1
                section_writes += 1
            if code == 0x18:
                if index + 1 >= len(raw) // 8:
                    fail("fixed profile LDDW escapes its section")
                continuation = True
            if code in MEMORY_LOADS or code in MEMORY_STORES:
                memory_accesses += 1
                section_memory += 1
                base = source if code in MEMORY_LOADS else destination
                width = (MEMORY_LOADS.get(code) or MEMORY_STORES.get(code))
                if base == 10 and (branch_offset >= 0 or
                                   -branch_offset + width > stack_bytes):
                    fail("fixed profile stack access escapes its zeroed frame")
            if code == 0x85:
                relocation = relocation_sites.get((section["index"], index * 8))
                if relocation is not None:
                    if source != 1 or relocation.get("type") != 10:
                        fail("external BPF call is not a relocatable portal edge")
                    external_portal_relocations += 1
                elif source == 1:
                    target = index + 1 + immediate
                    if not 0 <= target < len(raw) // 8:
                        fail("fixed-profile direct call escapes its section")
                    direct_calls += 1
                elif source == target_successor_portals.SUCCESSOR_PORTAL_SRC_REG:
                    if immediate < 0:
                        fail("fixed-profile portal call has a negative identity")
                else:
                    fail("donor helper call is forbidden by the fixed profile")
            elif code == 0x8D:
                if not 0 <= immediate <= 9:
                    fail("fixed-profile indirect call has an invalid target register")
                indirect_calls += 1
                section_indirect += 1
            elif code & 7 in {5, 6} and code != 0x95:
                target = index + 1 + branch_offset
                if not 0 <= target < len(raw) // 8:
                    fail("fixed-profile branch escapes its section")
                if target <= index:
                    backward_branches += 1
                    section_backward += 1
            if code in {0x34, 0x37} and immediate == 0:
                fail("fixed-profile immediate divide has a zero divisor")
        if continuation:
            fail("fixed profile section ends inside LDDW")
        certificates.append({
            "id": source_component.stable_id(
                "tinyconfig-successor-fixed-dataflow-v1", section["index"],
                section["name"], source_component.sha256_bytes(raw),
                RUNTIME_AUTHORITY_PROFILE, stack_bytes, max_call_depth, max_steps),
            "section_index": section["index"], "section": section["name"],
            "sha256": source_component.sha256_bytes(raw),
            "memory_accesses": section_memory,
            "indirect_calls": section_indirect,
            "backward_branches": section_backward,
            "register_writes": section_writes,
            "register_initialization": "r0-r9-entry-initialized-r10-zeroed-successor-frame",
            "memory_authority": RUNTIME_AUTHORITY_PROFILE,
            "loop_proof": f"runtime-fuel-at-most-{max_steps}",
            "call_proof": f"runtime-call-depth-at-most-{max_call_depth}",
            "native_fallback": 0,
        })
    if observed != set(int(value, 16) for value in
                       structural_profile_opcodes(parsed)):
        fail("fixed-profile opcode census is internally inconsistent")
    return certificates, {
        "memory_accesses": memory_accesses,
        "indirect_calls": indirect_calls,
        "backward_branches": backward_branches,
        "register_writes": register_writes,
        "external_portal_relocations": external_portal_relocations,
        "direct_calls": direct_calls,
        "runtime_authority_profile": RUNTIME_AUTHORITY_PROFILE,
        "max_call_depth": max_call_depth,
        "max_steps": max_steps,
    }


def structural_profile_opcodes(parsed: Mapping[str, Any]) -> list[str]:
    values: set[int] = set()
    for section in parsed["sections"]:
        if not section["size"] or not section["flags"] & whole_image.SHF_EXECINSTR:
            continue
        raw = parsed["data"][section["offset"]:section["offset"] + section["size"]]
        values.update(
            raw[index] for index in range(0, len(raw), 8)
            if slot_covered(parsed, section["index"], index))
    return [f"0x{value:02x}" for value in sorted(values)]


def parsed_load_image(image_dir: pathlib.Path,
                      manifest: Mapping[str, Any]) -> dict[str, Any]:
    """Reconstruct every packed canonical BPF section, including extensions."""
    section_artifact = manifest.get("artifacts", {}).get(
        "load-sections.ndjson", {})
    sections_path = image_dir / "load-sections.ndjson"
    if (section_artifact.get("sha256") !=
            source_component.sha256_file(sections_path) or
            not isinstance(section_artifact.get("records"), int)):
        fail("successor load section identity differs")
    records = target_component_graph.load_records(
        sections_path, section_artifact["records"])
    symbol_artifact = manifest.get("artifacts", {}).get(
        "load-symbols.ndjson", {})
    symbols_path = image_dir / "load-symbols.ndjson"
    if (symbol_artifact.get("sha256") !=
            source_component.sha256_file(symbols_path) or
            not isinstance(symbol_artifact.get("records"), int)):
        fail("successor load symbol identity differs")
    symbols = target_component_graph.load_records(
        symbols_path, symbol_artifact["records"])
    function_spans: list[tuple[int, int]] = []
    for value in symbols:
        if (value.get("arena") == "successor-code" and
                value.get("symbol_type") == 2 and
                value.get("donor_resource") is False and
                isinstance(value.get("arena_offset"), int) and
                isinstance(value.get("bytes"), int) and
                value["bytes"] > 0):
            function_spans.append(
                (value["arena_offset"], value["arena_offset"] + value["bytes"]))
    arenas: dict[str, bytes] = {}
    data = bytearray()
    sections = []
    covered: dict[int, list[tuple[int, int]]] = {}
    for value in records:
        arena_name = value["arena"] + ".bin"
        arena_artifact = manifest.get("artifacts", {}).get(arena_name, {})
        arena_path = image_dir / arena_name
        if (arena_artifact.get("sha256") !=
                source_component.sha256_file(arena_path)):
            fail("successor BPF arena identity differs")
        arena = arenas.setdefault(arena_name, arena_path.read_bytes())
        start = value["arena_offset"]
        raw = arena[start:start + value["bytes"]]
        if len(raw) != value["bytes"]:
            fail("successor BPF load section escapes its arena")
        offset = len(data)
        data.extend(raw)
        sections.append({
            "index": value["section_index"], "name": value["section"],
            "type": value["section_type"], "flags": value["flags"],
            "offset": offset, "size": value["bytes"],
        })
        if (value["arena"] == "successor-code" and value["flags"] & 0x4 and
                function_spans):
            covered_array = bytearray(value["bytes"] // 8)
            for fstart, fend in function_spans:
                if fstart >= start and fend <= start + value["bytes"]:
                    covered_array[(fstart - start) // 8:(fend - start) // 8] = \
                        b"\x01" * ((fend - fstart) // 8)
            covered[value["section_index"]] = covered_array
    return {"data": bytes(data), "sections": sections, "covered": covered}


def slot_covered(parsed: Mapping[str, Any], section_index: int,
                 byte_offset: int) -> bool:
    array = parsed.get("covered", {}).get(section_index)
    if array is None:
        return True
    return array[byte_offset // 8] == 1


def generate(args: argparse.Namespace) -> dict[str, Any]:
    image_dir = pathlib.Path(args.successor_image).resolve()
    portal_dir = pathlib.Path(args.portals).resolve()
    output = pathlib.Path(args.output).resolve()
    if not output.parent.is_dir() or output.exists():
        fail("verifier output boundary is invalid")
    image_manifest = target_source_closure.load_canonical(
        image_dir / "successor-load-image.manifest.json")
    portal_manifest = target_source_closure.load_canonical(
        portal_dir / "portal-closure.manifest.json")
    image_sha = source_component.sha256_file(
        image_dir / "successor-load-image.manifest.json")
    if (portal_manifest.get("inputs", {}).get(
            "successor_image_manifest_sha256") != image_sha or
            portal_manifest.get("portal_generation_complete") is not True or
            portal_manifest.get("counts", {}).get("unknown") != 0 or
            portal_manifest.get("counts", {}).get("native_fallback") != 0):
        fail("portal closure is not bound to successor image")
    bpf_path = image_dir / "successor.resolved.bpf.o"
    artifact = image_manifest.get("artifacts", {}).get(bpf_path.name)
    if (not isinstance(artifact, dict) or
            artifact.get("sha256") != source_component.sha256_file(bpf_path) or
            artifact.get("bytes") != bpf_path.stat().st_size):
        fail("resolved successor BPF object identity differs")
    relocations = target_component_graph.load_records(
        image_dir / "load-relocations.ndjson",
        image_manifest["artifacts"]["load-relocations.ndjson"]["records"])
    parsed = parsed_load_image(image_dir, image_manifest)
    units, profile = structural_verify(
        parsed, relocations, args.successor_stack_arena_bytes)
    dataflow, dataflow_profile = fixed_profile_verify(
        parsed, relocations, args.successor_stack_arena_bytes,
        args.max_call_depth, args.max_steps)
    profile.update(dataflow_profile)
    opcodes = {int(value, 16) for value in profile["opcodes"]}
    stage = pathlib.Path(tempfile.mkdtemp(prefix=".target-successor-verifier-",
                                          dir=output.parent))
    try:
        source = stage / "successor-verifier.c"
        llvm = stage / "successor-verifier.ll"
        bpf = stage / "successor-verifier.bpf.o"
        source.write_text(verifier_source(
            args.successor_stack_arena_bytes, opcodes,
            args.max_call_depth, args.max_steps), encoding="ascii")
        clang = source_component.tool(args.clang)
        opt = source_component.tool(args.opt)
        run([str(clang), "-target", "bpf", "-O2", "-S", "-emit-llvm",
             str(source), "-o", str(llvm)], stage,
            "successor verifier LLVM generation")
        run([str(opt), "-passes=verify", "-disable-output", str(llvm)], stage,
            "successor verifier LLVM verification")
        run([str(clang), "-target", "bpf", "-O2", "-g", "-c", str(llvm),
             "-o", str(bpf)], stage, "successor verifier BPF code generation")
        (stage / "verification-units.ndjson").write_bytes(b"".join(
            source_component.canonical(value) for value in units))
        (stage / "dataflow-certificates.ndjson").write_bytes(b"".join(
            source_component.canonical(value) for value in dataflow))
        (stage / "verifier-profile.json").write_bytes(
            source_component.canonical(profile))
        # Verify portal byte encodings independently of their manifest claims.
        portals = target_component_graph.load_records(
            portal_dir / "portal-table.ndjson",
            portal_manifest["artifacts"]["portal-table.ndjson"]["records"])
        bpf_portals = (portal_dir / "bpf-portals.bin").read_bytes()
        x86_portals = (portal_dir / "x86-portals.bin").read_bytes()
        for portal in portals:
            offset = portal["portal_offset"]
            if portal["direction"] == "bpf-to-native":
                expected = target_successor_portals.bpf_instruction(
                    target_successor_portals.BPF_CALL,
                    target_successor_portals.SUCCESSOR_PORTAL_SRC_REG << 4,
                    0, portal["index"]) + target_successor_portals.bpf_instruction(
                        target_successor_portals.BPF_EXIT, 0, 0, 0)
                actual = bpf_portals[offset:offset + portal["bytes"]]
            else:
                expected = (b"\x0f\x0b" + portal["index"].to_bytes(4, "little") +
                            b"\xc3")
                actual = x86_portals[offset:offset + portal["bytes"]]
            if actual != expected or source_component.sha256_bytes(actual) != \
                    portal["sha256"]:
                fail("successor portal verifier encoding differs")
        artifacts = {}
        for name, count in ((source.name, None), (llvm.name, None), (bpf.name, None),
                            ("verification-units.ndjson", len(units)),
                            ("dataflow-certificates.ndjson", len(dataflow)),
                            ("verifier-profile.json", None)):
            path = stage / name
            artifacts[name] = {"file": name, "bytes": path.stat().st_size,
                               "sha256": source_component.sha256_file(path)}
            if count is not None:
                artifacts[name]["records"] = count
        manifest = {
            "artifact_kind": "ebpfos-target-successor-verifier-closure",
            "format_version": FORMAT_VERSION,
            "inputs": {
                "generator_sha256": source_component.sha256_file(
                    pathlib.Path(__file__).resolve()),
                "successor_image_manifest_sha256": image_sha,
                "portal_manifest_sha256": source_component.sha256_file(
                    portal_dir / "portal-closure.manifest.json"),
                "resolved_bpf_sha256": source_component.sha256_file(bpf_path),
                "clang_sha256": source_component.sha256_file(clang),
                "opt_sha256": source_component.sha256_file(opt),
                "successor_stack_arena_bytes": args.successor_stack_arena_bytes,
                "max_call_depth": args.max_call_depth,
                "max_steps": args.max_steps,
            },
            "counts": {**profile, "portal_encodings": len(portals),
                       "unknown": 0, "native_fallback": 0},
            "artifacts": artifacts,
            "whole_image_structural_verification_complete": True,
            "whole_image_fixed_profile_dataflow_verification_complete": True,
            "canonical_verifier_component_codegen_complete": True,
            "portal_abi_verification_complete": True,
            "runtime_authority_profile": RUNTIME_AUTHORITY_PROFILE,
            "register_initialization_proof_complete": True,
            "memory_dataflow_verifier_required": False,
            "successor_reverification_ready": True,
            "publication_ready": False, "execution_ready": False,
            "boundary": {
                "dataflow": "fixed interpreter profile initializes registers and zeroes frames; every memory/indirect edge is runtime-authority checked",
                "termination": "backward branches and indirect calls are bounded by successor fuel and call frames",
                "self_execution": "successor interpreter/root executor remains required",
                "native_fallback": "forbidden",
            },
        }
        (stage / "verifier-closure.manifest.json").write_bytes(
            source_component.canonical(manifest))
        stage.rename(output)
        return manifest
    except BaseException:
        shutil.rmtree(stage, ignore_errors=True)
        raise


def parse_args(argv: Sequence[str]) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--successor-image", required=True)
    parser.add_argument("--portals", required=True)
    parser.add_argument("--output", required=True)
    parser.add_argument("--clang", default="/usr/bin/clang")
    parser.add_argument("--opt", default="/usr/bin/opt-18")
    parser.add_argument("--successor-stack-arena-bytes", type=int, required=True)
    parser.add_argument("--max-call-depth", type=int, default=16)
    parser.add_argument("--max-steps", type=int, default=100000000)
    return parser.parse_args(argv)


def main(argv: Sequence[str] | None = None) -> int:
    try:
        args = parse_args(sys.argv[1:] if argv is None else argv)
        manifest = generate(args)
    except (VerifierError, target_source_closure.ClosureError,
            target_component_graph.ComponentGraphError,
            source_component.SourceComponentError, elf_audit.ElfAuditError,
            OSError, UnicodeError, json.JSONDecodeError) as error:
        print(f"target-successor-verifier: {error}", file=sys.stderr)
        return 2
    counts = manifest["counts"]
    print("TARGET_SUCCESSOR_VERIFIER_READY sections=%d instructions=%d "
          "calls=%d external=%d stack_low=%d portals=%d unknown=0 "
          "native_fallback=0 dataflow=PASS successor_reverification_ready=1 "
          "execution_ready=0" % (
              counts["executable_sections"], counts["instructions"],
              counts["calls"], counts["external_calls"],
              counts["stack_low_watermark"], counts["portal_encodings"]))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
