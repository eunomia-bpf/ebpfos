#!/usr/bin/env python3
"""Apply every successor relocation into a W^X runtime image.

This stage consumes only authenticated closure artifacts.  It packs the
canonical BPF image, verified KOperations, generated assembly, cross-ISA
portals, the successor verifier, and the policy-free executor at successor
virtual addresses, then applies every supported relocation fail-closed.
Root publication and machine handoff deliberately remain later stages.
"""

from __future__ import annotations

import argparse
import collections
import json
import pathlib
import re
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
import target_successor_executor
import target_successor_verifier
import whole_image


FORMAT_VERSION = 1
PAGE_BYTES = 4096
PERMISSION_RIGHTS = {"r": 1, "rw": 3, "rx": 5}
PORTAL_DIRECTIONS = {"bpf-to-native": 1, "native-to-bpf": 2}
IDT_ENTRIES = 256
IDT_GATE_BYTES = 16
IDT_DATA_BYTES = 24
ALLOCATOR_MAGIC = b"EBPFOSPA"
PUBLICATION_STATE_BYTES = PAGE_BYTES
PUBLICATION_TRANSACTION_BYTES = 3 * PAGE_BYTES // 4
REPLACEMENT_TRANSACTION_STATE_BYTES = 38 * 8
APP_STATE_BYTES = 16 * PAGE_BYTES
APP_STATE_HEADER_BYTES = 264
APP_PAGE_RECORD_BYTES = 32
REPLACEMENT_SOURCE_SYMBOL = "arch_cpu_idle_prepare"
REPLACEMENT_SYMBOL = "arch_cpu_idle_prepare.__ebpfos_replacement_b"
HANDOFF_DIRECT_MAP_BASE = 0xFFFF888000000000
HANDOFF_PREFLIGHT_MAGIC = 0x45425046484F4631
HANDOFF_PREFLIGHT_SYMBOL = "__ebpfos_successor_handoff_preflight"
HANDOFF_PUBLISH_SYMBOL = "__ebpfos_successor_handoff_publish"
PUBLICATION_CPU_FLAGS_SYMBOL = "__ebpfos_successor_publication_cpu_flags"
COMPONENT_PROBE_SYMBOL = "__ebpfos_successor_cpu_component_probe"
COMPONENT_EXECUTOR_SYMBOL = "__ebpfos_successor_cpu_component_executor"


class RuntimeError(ValueError):
    pass


def fail(message: str) -> None:
    raise RuntimeError(message)


def align_up(value: int, alignment: int) -> int:
    if alignment < 1 or alignment & (alignment - 1):
        fail("runtime alignment is not a power of two")
    return (value + alignment - 1) & -alignment


def replacement_component_bytes(source: bytes) -> bytes:
    """Make one verifier-visible, semantics-preserving compiler revision."""
    if source != b"\x95\0\0\0\0\0\0\0":
        fail("replacement source component is not the compiled no-op leaf")
    return b"\xbf\0\0\0\0\0\0\0" + source


def bpf_section_relocation_target(
        buffer: bytes | bytearray, place: int, provider_address: int,
        relocation_type: int, addend: int, provider: Mapping[str, Any],
        section: Mapping[str, Any],
        functions: Mapping[tuple[str, int], Sequence[Mapping[str, Any]]]) \
        -> tuple[int, Sequence[Mapping[str, Any]], int]:
    """Preserve LLVM's implicit offset for a BPF STT_SECTION relocation."""
    if (provider.get("symbol_type") != whole_image.STT_SECTION or
            provider.get("section_id") != section.get("load_section_id") or
            place < 0 or place + 8 > len(buffer)):
        fail("BPF section relocation site or provider identity is malformed")
    if relocation_type == 10:
        if buffer[place] != 0x85 or buffer[place + 1] >> 4 != 1:
            fail("BPF section call site is not a direct canonical call")
        raw = struct.unpack_from("<i", buffer, place + 4)[0]
        encoded_offset = (raw + 1) * 8
    elif relocation_type == 1:
        if (place + 16 > len(buffer) or buffer[place] != 0x18 or
                buffer[place + 8] != 0):
            fail("BPF section LDDW site is malformed")
        encoded_offset = (struct.unpack_from("<I", buffer, place + 4)[0] |
                          struct.unpack_from("<I", buffer, place + 12)[0]
                          << 32)
    elif relocation_type == 2:
        encoded_offset = struct.unpack_from("<Q", buffer, place)[0]
    elif relocation_type == 3:
        encoded_offset = struct.unpack_from("<I", buffer, place)[0]
    else:
        fail("BPF section relocation type has no implicit-offset semantics")
    section_offset = provider["section_offset"] + encoded_offset + addend
    if section_offset < 0 or section_offset >= section["bytes"]:
        fail("BPF section relocation target escapes its owned section")
    candidates = functions.get((provider["section_id"], section_offset), ())
    if section["permissions"] == "rx" and (section_offset & 7 or
                                             not candidates):
        fail("executable BPF section target lacks canonical function identity")
    target = provider_address + encoded_offset + addend
    return target, candidates, encoded_offset


def bpf_implicit_data_addend(buffer: bytes | bytearray, place: int,
                             relocation_type: int) -> int:
    """Decode an ELF SHT_REL addend from its BPF relocation field."""
    if place < 0 or place >= len(buffer):
        fail("BPF implicit relocation site escapes the runtime image")
    if relocation_type == 1:
        if (place + 16 > len(buffer) or buffer[place] != 0x18 or
                buffer[place + 8] != 0):
            fail("BPF implicit LDDW relocation site is malformed")
        value = (struct.unpack_from("<I", buffer, place + 4)[0] |
                 struct.unpack_from("<I", buffer, place + 12)[0] << 32)
        return value if value < 1 << 63 else value - (1 << 64)
    if relocation_type == 2:
        if place + 8 > len(buffer):
            fail("BPF implicit ABS64 relocation site is truncated")
        return struct.unpack_from("<q", buffer, place)[0]
    if relocation_type == 3:
        if place + 4 > len(buffer):
            fail("BPF implicit ABS32 relocation site is truncated")
        return struct.unpack_from("<i", buffer, place)[0]
    fail("BPF relocation type has no implicit data-addend semantics")


def component_probe_prefix(buffer: bytes | bytearray, virtual_base: int,
                           entry: Mapping[str, Any], portal_offset: int,
                           portal_bytes: int,
                           portals: Sequence[Mapping[str, Any]],
                           runtime_symbols: Mapping[str, Mapping[str, Any]]) \
        -> dict[str, Any]:
    """Trace the relocated BPF prefix through its first idle KOperation."""
    idle_components = []
    for name in ("arch_cpu_idle_prepare", "cpuhp_online_idle"):
        component = runtime_symbols.get(name)
        if (component is None or component.get("name") != name or
                component.get("implementation") != "canonical-bpf" or
                component.get("symbol_type") != 2 or
                component.get("donor_resource") is not False):
            fail("successor compiled idle component lineage is absent")
        idle_components.append(component)
    pc = entry["virtual_address"] - virtual_base
    portal_by_offset = {
        value["portal_offset"]: value for value in portals
        if value.get("direction") == "bpf-to-native"
    }
    steps = []
    visited = set()
    calls = []
    selected_portal = None
    idle_portal = None
    idle_calls = []
    state_load = None
    state_or_mask = None
    state_store = None
    for fuel in range(1, 65):
        visit = (pc, tuple(calls), selected_portal is not None,
                 state_store is not None)
        if visit in visited:
            fail("canonical CPU entry probe prefix loops before a portal")
        visited.add(visit)
        if pc < 0 or pc & 7 or 8 > len(buffer) - pc:
            fail("canonical CPU entry probe prefix escapes BPF code")
        code = buffer[pc]
        registers = buffer[pc + 1]
        source = registers >> 4
        immediate = struct.unpack_from("<i", buffer, pc + 4)[0]
        step = {
            "step": fuel, "pc": virtual_base + pc,
            "opcode": f"0x{code:02x}", "source_register": source,
        }
        if code == 0x18:
            if 16 > len(buffer) - pc or buffer[pc + 8] != 0:
                fail("canonical CPU entry probe has an incomplete LDDW")
            step["transition"] = "lddw-continuation"
            pc += 16
        elif code == 0x85 and source == 1:
            step["transition"] = "canonical-bpf-call"
            target = virtual_base + pc + 8 + immediate * 8
            if state_store is not None and not calls:
                if len(idle_calls) >= len(idle_components):
                    fail("canonical CPU entry has an extra top-level idle call")
                component = idle_components[len(idle_calls)]
                if target != component["virtual_address"]:
                    fail("canonical CPU entry idle call target differs")
                step["target_symbol"] = component["name"]
                step["target_identity"] = component["id"]
                idle_calls.append({
                    "name": component["name"],
                    "identity": component["id"],
                    "virtual_address": component["virtual_address"],
                    "call_step": fuel,
                })
            calls.append(pc + 8)
            pc = target - virtual_base
        elif code == 0x85 and source == 15:
            relative = pc - portal_offset
            portal = portal_by_offset.get(relative)
            identities = None if portal is None else \
                portal.get("descriptor_identities")
            if (portal is None or relative < 0 or relative >= portal_bytes or
                    portal.get("index") != immediate or
                    portal.get("provider_kind") != "verified-koperation-leaf" or
                    portal.get("native_fallback") != 0 or
                    not isinstance(identities, list) or len(identities) != 1):
                fail("canonical CPU entry first portal is not one verified KOperation")
            descriptor = identities[0]
            descriptor_low = int(descriptor.removeprefix("sha256:")[:16], 16)
            portal_abi = target_successor_executor.portal_abi(portal)
            if portal_abi != \
                    target_successor_executor.PORTAL_ABI_DYNAMIC_GS_LOAD64:
                fail("canonical CPU entry KOperation portal ABI is not executable")
            step["transition"] = "verified-koperation-portal"
            step["portal_index"] = immediate
            step["descriptor_identity"] = descriptor
            step["portal_abi"] = portal_abi
            portal_lineage = {
                "portal_index": immediate,
                "portal_identity": portal["id"],
                "descriptor_identity": descriptor,
                "descriptor_identity_low": descriptor_low,
                "portal_abi": portal_abi,
                "provider_kind": portal["provider_kind"],
                "portal_step": fuel,
            }
            if selected_portal is None:
                selected_portal = portal_lineage
            elif state_store is None or idle_portal is not None:
                fail("canonical CPU entry portal ordering is ambiguous")
            else:
                idle_portal = portal_lineage
            pc += 8
            if idle_portal is not None:
                if len(idle_calls) != len(idle_components):
                    fail("canonical CPU entry idle component lineage is incomplete")
                steps.append(step)
                return {
                    **selected_portal,
                    "idle_portal_index": idle_portal["portal_index"],
                    "idle_portal_identity": idle_portal["portal_identity"],
                    "idle_descriptor_identity":
                        idle_portal["descriptor_identity"],
                    "idle_descriptor_identity_low":
                        idle_portal["descriptor_identity_low"],
                    "idle_portal_abi": idle_portal["portal_abi"],
                    "idle_provider_kind": idle_portal["provider_kind"],
                    "idle_portal_step": idle_portal["portal_step"],
                    "idle_component_lineage": idle_calls,
                    "portal_count": 2,
                    "source_symbol": entry["name"],
                    "component_identity": entry["id"],
                    "component_entry": entry["virtual_address"],
                    "fuel": fuel,
                    **state_store,
                    "steps": steps,
                    "owner": "generated-successor-root-executor",
                    "donor_resource": False,
                    "native_fallback": 0,
                }
        elif code == 0x95:
            if not calls:
                fail("canonical CPU entry returns before successor state")
            step["transition"] = "canonical-bpf-return"
            pc = calls.pop()
        elif code in {0x61, 0x69, 0x71, 0x79}:
            if selected_portal is None or state_load is not None:
                fail("canonical CPU entry state-load shape is ambiguous")
            load_bytes = {0x61: 4, 0x69: 2, 0x71: 1, 0x79: 8}[code]
            if source != 0:
                fail("canonical CPU entry state load is not portal-derived")
            state_load = {
                "base_register": source, "value_register": registers & 15,
                "offset": struct.unpack_from("<h", buffer, pc + 2)[0],
                "bytes": load_bytes, "step": fuel,
            }
            step["transition"] = "successor-state-load"
            step["state_offset"] = state_load["offset"]
            step["state_bytes"] = load_bytes
            pc += 8
        elif code == 0x47:
            destination = registers & 15
            if (state_load is None or destination !=
                    state_load["value_register"] or state_or_mask is not None or
                    immediate <= 0):
                fail("canonical CPU entry state transform is not one OR mask")
            state_or_mask = immediate
            step["transition"] = "successor-state-or-immediate"
            step["state_or_mask"] = immediate
            pc += 8
        elif code in {0x63, 0x6b, 0x73, 0x7b}:
            store_bytes = {0x63: 4, 0x6b: 2, 0x73: 1, 0x7b: 8}[code]
            destination = registers & 15
            store_offset = struct.unpack_from("<h", buffer, pc + 2)[0]
            if (selected_portal is None or state_load is None or
                    state_or_mask is None or
                    destination != state_load["base_register"] or
                    source != state_load["value_register"] or
                    store_offset != state_load["offset"] or
                    store_bytes != state_load["bytes"] or calls):
                fail("canonical CPU entry first store is not portal-derived state")
            step["transition"] = "successor-state-store"
            step["state_offset"] = store_offset
            step["state_bytes"] = store_bytes
            state_store = {
                "store_step": fuel,
                "store_offset": store_offset,
                "store_bytes": store_bytes,
                "store_or_mask": state_or_mask,
                "load_step": state_load["step"],
            }
            pc += 8
        elif code == 0x05:
            step["transition"] = "unconditional-branch"
            pc = pc + 8 + struct.unpack_from("<h", buffer, pc + 2)[0] * 8
        elif code & 0x07 in {0x05, 0x06}:
            fail("canonical CPU entry probe needs a data-dependent branch")
        else:
            step["transition"] = "linear"
            pc += 8
        steps.append(step)
    fail("canonical CPU entry idle KOperation exceeds probe bound")


def percpu_template_layout(layout: Sequence[Mapping[str, Any]]) \
        -> dict[str, Any]:
    """Derive the Linux per-CPU unit from the compiled section closure."""
    values = sorted(
        (value for value in layout
         if value["section"].startswith(".data..percpu")),
        key=lambda value: value["virtual_offset"])
    if not values:
        fail("compiled successor has no per-CPU data closure")
    if any(value["origin"] != "canonical-bpf" or
           value["permissions"] != "rw" or
           value.get("donor_resource") is not False for value in values):
        fail("compiled per-CPU section is not successor canonical state")
    start = values[0]["virtual_offset"]
    end = max(value["virtual_offset"] + value["bytes"] for value in values)
    for previous, current in zip(values, values[1:]):
        if previous["virtual_offset"] + previous["bytes"] > \
                current["virtual_offset"]:
            fail("compiled per-CPU sections overlap")
    interlopers = [
        value for value in layout
        if not value["section"].startswith(".data..percpu") and
        value["virtual_offset"] < end and
        start < value["virtual_offset"] + value["bytes"]]
    if interlopers:
        fail("compiled per-CPU unit is not a closed runtime interval")
    return {
        "virtual_offset": start, "bytes": end - start,
        "alignment": max(value["alignment"] for value in values),
        "section_ids": {value["load_section_id"] for value in values},
        "fragment_ids": [value["id"] for value in values],
        "sections": len(values),
    }


def allocator_metadata(virtual_start: int, physical_start: int,
                       bytes_count: int) -> tuple[bytes, dict[str, Any]]:
    if (virtual_start & (PAGE_BYTES - 1) or
            physical_start & (PAGE_BYTES - 1) or
            bytes_count < PAGE_BYTES or bytes_count & (PAGE_BYTES - 1)):
        fail("successor free-page arena geometry is invalid")
    pages = bytes_count // PAGE_BYTES
    bitmap_bytes = (pages + 7) // 8
    header = struct.pack(
        "<8sIIQQQQII", ALLOCATOR_MAGIC, 1, PAGE_BYTES, 1,
        virtual_start, physical_start, pages, bitmap_bytes, 0)
    if len(header) + bitmap_bytes > PAGE_BYTES:
        fail("successor allocator bitmap exceeds its metadata page")
    bitmap = bytearray(b"\xff" * bitmap_bytes)
    if pages & 7:
        bitmap[-1] &= (1 << (pages & 7)) - 1
    raw = header + bytes(bitmap) + b"\0" * (PAGE_BYTES - len(header) - bitmap_bytes)
    return raw, {
        "format_version": 1, "page_bytes": PAGE_BYTES,
        "virtual_address": virtual_start, "physical_address": physical_start,
        "bytes": bytes_count, "pages": pages, "free_pages": pages,
        "bitmap_offset": len(header), "bitmap_bytes": bitmap_bytes,
        "epoch": 1, "owner": "successor-page-allocator",
        "donor_resource": False, "native_fallback": 0,
    }


def parse_dwarf_struct(output: str, name: str) -> dict[str, Any]:
    """Read one config-specific C layout from llvm-dwarfdump output."""
    layouts = []
    for block in re.split(
            r"(?=^0x[0-9a-fA-F]+:\s+DW_TAG_structure_type\s*$)",
            output, flags=re.MULTILINE):
        if (not re.match(
                r"^0x[0-9a-fA-F]+:\s+DW_TAG_structure_type\s*$",
                block, flags=re.MULTILINE) or not re.search(
                rf'DW_AT_name\s+\("{re.escape(name)}"\)', block)):
            continue
        size_match = re.search(
            r"DW_AT_byte_size\s+\((0x[0-9a-fA-F]+|[0-9]+)\)", block)
        if size_match is None:
            continue
        members = {}
        member_order = []
        for member in re.split(
                r"(?=^0x[0-9a-fA-F]+:\s+DW_TAG_member\s*$)",
                block, flags=re.MULTILINE)[1:]:
            member_name = re.search(r'DW_AT_name\s+\("([^"]+)"\)', member)
            location = re.search(
                r"DW_AT_data_member_location\s+"
                r"\((0x[0-9a-fA-F]+|[0-9]+)\)", member)
            if member_name is None or location is None:
                continue
            type_match = re.search(r'DW_AT_type\s+\([^\n]*"([^"]+)"\)', member)
            array_match = (re.search(r"\[([0-9]+)\]$", type_match.group(1))
                           if type_match is not None else None)
            value = {
                "offset": int(location.group(1), 0),
                "array_count": (int(array_match.group(1))
                                if array_match is not None else None),
            }
            if member_name.group(1) in members:
                fail(f"compiled DWARF member is duplicated: {name}")
            members[member_name.group(1)] = value
            member_order.append(member_name.group(1))
        layouts.append({
            "name": name, "bytes": int(size_match.group(1), 0),
            "members": members, "member_order": member_order,
        })
    if not layouts:
        fail(f"compiled DWARF structure is absent: {name}")
    canonical = {json.dumps(value, sort_keys=True) for value in layouts}
    if len(canonical) != 1:
        fail(f"compiled DWARF structure layouts disagree: {name}")
    return layouts[0]


def dwarf_struct(vmlinux: pathlib.Path, dwarfdump: pathlib.Path,
                 name: str) -> dict[str, Any]:
    result = subprocess.run([
        str(dwarfdump), "--name=" + name, "--show-children",
        "--recurse-depth=1", str(vmlinux),
    ], check=False, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
       text=True, timeout=120)
    if result.returncode:
        fail(f"failed to read compiled DWARF structure: {name}")
    return parse_dwarf_struct(result.stdout, name)


def parse_dwarf_nested_member(output: str, structure_name: str,
                              member_name: str) -> dict[str, Any]:
    """Resolve a member through config-specific anonymous C structures.

    Linux uses anonymous aggregate members in structures such as mm_struct.
    A shallow textual member scan cannot see those fields, so follow the
    actual DWARF type DIE referenced by each anonymous member and accumulate
    its data-member displacement.  Raw DIE offsets are deliberately excluded
    from the result because equivalent definitions in different compilation
    units have different offsets.
    """
    tag_pattern = re.compile(
        r"^0x([0-9a-fA-F]+):(\s+)(DW_TAG_[A-Za-z0-9_]+|NULL)\s*$")
    roots: list[dict[str, Any]] = []
    stack: list[dict[str, Any]] = []
    current: dict[str, Any] | None = None
    for line in output.splitlines():
        tag_match = tag_pattern.match(line)
        if tag_match is not None:
            spaces = len(tag_match.group(2))
            if spaces < 1 or not spaces & 1:
                fail("compiled DWARF indentation is malformed")
            depth = (spaces - 1) // 2
            tag = tag_match.group(3)
            if tag == "NULL":
                current = None
                if depth < len(stack):
                    stack = stack[:depth]
                continue
            node = {
                "die": int(tag_match.group(1), 16), "tag": tag,
                "attributes": [], "children": [],
            }
            if depth == 0:
                roots.append(node)
                stack = [node]
            else:
                if depth > len(stack):
                    fail("compiled DWARF child has no parent")
                stack = stack[:depth]
                stack[-1]["children"].append(node)
                stack.append(node)
            current = node
        elif current is not None:
            current["attributes"].append(line.strip())

    def attribute(node: Mapping[str, Any], name: str) -> str | None:
        values = [value for value in node["attributes"]
                  if value.startswith(name + "\t") or
                  value.startswith(name + " ")]
        if len(values) > 1:
            fail(f"compiled DWARF attribute is duplicated: {name}")
        return values[0] if values else None

    def name_of(node: Mapping[str, Any]) -> str | None:
        value = attribute(node, "DW_AT_name")
        match = re.search(r'\("([^"]+)"\)', value or "")
        return match.group(1) if match is not None else None

    def unsigned_attribute(node: Mapping[str, Any], name: str) -> int | None:
        value = attribute(node, name)
        match = re.search(r"\((0x[0-9a-fA-F]+|[0-9]+)\)", value or "")
        return int(match.group(1), 0) if match is not None else None

    def type_die(node: Mapping[str, Any]) -> int | None:
        value = attribute(node, "DW_AT_type")
        match = re.search(r"\(0x([0-9a-fA-F]+)", value or "")
        return int(match.group(1), 16) if match is not None else None

    layouts = []
    for root in roots:
        if (root["tag"] != "DW_TAG_structure_type" or
                name_of(root) != structure_name):
            continue
        structure_bytes = unsigned_attribute(root, "DW_AT_byte_size")
        if structure_bytes is None:
            continue
        local_nodes: dict[int, dict[str, Any]] = {}

        def index(node: dict[str, Any]) -> None:
            previous = local_nodes.setdefault(node["die"], node)
            if previous is not node:
                fail("compiled DWARF DIE is duplicated in one structure")
            for child in node["children"]:
                index(child)

        index(root)

        def resolve_container(die: int, seen: set[int]) \
                -> Mapping[str, Any] | None:
            if die in seen:
                fail("compiled DWARF anonymous type cycle is invalid")
            node = local_nodes.get(die)
            if node is None:
                return None
            if node["tag"] in {"DW_TAG_structure_type", "DW_TAG_union_type"}:
                return node
            next_die = type_die(node)
            if next_die is None:
                return None
            return resolve_container(next_die, {*seen, die})

        found = []

        def visit(container: Mapping[str, Any], base: int,
                  anonymous_offsets: list[int], seen: set[int]) -> None:
            if container["die"] in seen:
                fail("compiled DWARF anonymous aggregate cycle is invalid")
            next_seen = {*seen, container["die"]}
            for child in container["children"]:
                if child["tag"] != "DW_TAG_member":
                    continue
                location = unsigned_attribute(
                    child, "DW_AT_data_member_location")
                if location is None:
                    continue
                child_name = name_of(child)
                if child_name == member_name:
                    found.append({
                        "offset": base + location,
                        "anonymous_offsets": [*anonymous_offsets],
                        "anonymous_depth": len(anonymous_offsets),
                    })
                elif child_name is None:
                    child_type = type_die(child)
                    nested = (resolve_container(child_type, set())
                              if child_type is not None else None)
                    if nested is not None:
                        visit(nested, base + location,
                              [*anonymous_offsets, location], next_seen)

        visit(root, 0, [], set())
        if len(found) > 1:
            fail(f"compiled DWARF nested member is ambiguous: "
                 f"{structure_name}.{member_name}")
        if found:
            value = found[0]
            # A C flexible-array member begins exactly at sizeof(struct).
            if value["offset"] > structure_bytes:
                fail(f"compiled DWARF nested member escapes structure: "
                     f"{structure_name}.{member_name}")
            layouts.append({
                "structure": structure_name, "structure_bytes": structure_bytes,
                "member": member_name, **value,
            })
    if not layouts:
        fail(f"compiled DWARF nested member is absent: "
             f"{structure_name}.{member_name}")
    canonical = {json.dumps(value, sort_keys=True) for value in layouts}
    if len(canonical) != 1:
        fail(f"compiled DWARF nested member layouts disagree: "
             f"{structure_name}.{member_name}")
    return layouts[0]


def dwarf_nested_member(vmlinux: pathlib.Path, dwarfdump: pathlib.Path,
                        structure_name: str, member_name: str) -> dict[str, Any]:
    result = subprocess.run([
        str(dwarfdump), "--name=" + structure_name, "--show-children",
        "--recurse-depth=8", str(vmlinux),
    ], check=False, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
       text=True, timeout=120)
    if result.returncode:
        fail(f"failed to read compiled DWARF nested member: "
             f"{structure_name}.{member_name}")
    return parse_dwarf_nested_member(
        result.stdout, structure_name, member_name)


def descriptor_portal(portals: Sequence[Mapping[str, Any]],
                      template: str) -> Mapping[str, Any]:
    values = [
        value for value in portals
        if (value.get("semantic_descriptor") or {}).get("template") == template]
    if (len(values) != 1 or
            values[0].get("provider_kind") != "verified-koperation-leaf" or
            values[0].get("verifier_admission") != "required" or
            values[0].get("native_fallback") != 0):
        fail(f"compiled descriptor KOperation is absent or ambiguous: {template}")
    descriptor = values[0]["semantic_descriptor"]
    if (descriptor.get("descriptor_identity") not in
            values[0].get("descriptor_identities", [])):
        fail(f"compiled descriptor KOperation identity differs: {template}")
    return values[0]


def compiled_gdt_limit(buffer: bytes | bytearray,
                       symbol: Mapping[str, Any]) -> tuple[int, str]:
    """Extract common_startup_64's authenticated immediate GDTR limit."""
    start = symbol["virtual_offset"]
    raw = bytes(buffer[start:start + symbol["bytes"]])
    lgdt = []
    cursor = 0
    while True:
        cursor = raw.find(b"\x0f\x01\x14\x24", cursor)
        if cursor < 0:
            break
        lgdt.append(cursor)
        cursor += 1
    if len(lgdt) != 1:
        fail("compiled common_startup_64 lgdt identity is ambiguous")
    candidates = [
        (index, int.from_bytes(raw[index + 4:index + 6], "little"))
        for index in range(max(0, lgdt[0] - 64), lgdt[0])
        if raw[index:index + 4] == b"\x66\xc7\x04\x24"]
    if len(candidates) != 1 or candidates[0][0] >= lgdt[0]:
        fail("compiled common_startup_64 GDTR limit is absent")
    sequence = raw[candidates[0][0]:lgdt[0] + 4]
    return candidates[0][1], source_component.sha256_bytes(sequence)


def encode_tss_descriptor(address: int, limit: int) -> bytes:
    if (address < 0 or address >= 1 << 64 or limit < 0 or
            limit >= 1 << 20):
        fail("compiled successor TSS descriptor geometry is invalid")
    return struct.pack(
        "<HHBBBBII", limit & 0xffff, address & 0xffff,
        (address >> 16) & 0xff, 0x89, (limit >> 16) & 0x0f,
        (address >> 24) & 0xff, (address >> 32) & 0xffffffff, 0)


def authenticated_manifest(directory: pathlib.Path, name: str, kind: str) \
        -> tuple[dict[str, Any], str]:
    path = directory / name
    value = target_source_closure.load_canonical(path)
    if (value.get("artifact_kind") != kind or
            value.get("format_version") != FORMAT_VERSION or
            value.get("counts", {}).get("unknown") != 0 or
            value.get("counts", {}).get("native_fallback") != 0):
        fail(f"runtime input manifest is incomplete: {name}")
    return value, source_component.sha256_file(path)


def artifact(directory: pathlib.Path, manifest: Mapping[str, Any], name: str,
             *, records: bool = False) -> pathlib.Path:
    value = manifest.get("artifacts", {}).get(name)
    path = directory / name
    if (not isinstance(value, dict) or value.get("file") != name or
            value.get("sha256") != source_component.sha256_file(path) or
            value.get("bytes") != path.stat().st_size or
            (records and not isinstance(value.get("records"), int))):
        fail(f"runtime input artifact identity differs: {name}")
    return path


def records(directory: pathlib.Path, manifest: Mapping[str, Any],
            name: str) -> list[dict[str, Any]]:
    path = artifact(directory, manifest, name, records=True)
    return target_component_graph.load_records(
        path, manifest["artifacts"][name]["records"])


def write_unsigned(buffer: bytearray, offset: int, value: int,
                   bytes_count: int, what: str) -> None:
    if offset < 0 or bytes_count > len(buffer) - offset:
        fail(f"{what} relocation target escapes the runtime image")
    mask = (1 << (bytes_count * 8)) - 1
    buffer[offset:offset + bytes_count] = (value & mask).to_bytes(
        bytes_count, "little")


def cpu_topology_mask(cpu_count: int, bytes_count: int) -> int:
    if (type(cpu_count) is not int or type(bytes_count) is not int or
            cpu_count <= 0 or bytes_count <= 0 or
            cpu_count > bytes_count * 8):
        fail("successor CPU topology exceeds its compiled cpumask")
    return (1 << cpu_count) - 1


def executor_stack_bytes(frame_bytes: int, max_call_depth: int) -> int:
    """Reserve the base BPF frame plus every admitted call frame."""
    if (frame_bytes < 512 or frame_bytes & 7 or
            not 1 <= max_call_depth <= 64):
        fail("successor executor stack geometry is invalid")
    return frame_bytes * (max_call_depth + 1)


def write_signed(buffer: bytearray, offset: int, value: int,
                 bytes_count: int, what: str) -> None:
    low = -(1 << (bytes_count * 8 - 1))
    high = (1 << (bytes_count * 8 - 1)) - 1
    if not low <= value <= high:
        fail(f"{what} relocation overflows signed {bytes_count * 8}-bit field")
    if offset < 0 or bytes_count > len(buffer) - offset:
        fail(f"{what} relocation target escapes the runtime image")
    buffer[offset:offset + bytes_count] = value.to_bytes(
        bytes_count, "little", signed=True)


def append_segment(buffer: bytearray, segments: list[dict[str, Any]],
                   name: str, data: bytes, permissions: str,
                   owner: str, alignment: int = PAGE_BYTES) -> int:
    if permissions not in PERMISSION_RIGHTS or not data:
        fail("runtime segment permissions/data are invalid")
    offset = align_up(len(buffer), alignment)
    buffer.extend(b"\0" * (offset - len(buffer)))
    buffer.extend(data)
    segments.append({
        "id": source_component.stable_id(
            "tinyconfig-successor-runtime-segment-v1", name, offset, len(data),
            permissions, owner, source_component.sha256_bytes(data)),
        "name": name, "virtual_offset": offset, "bytes": len(data),
        "permissions": permissions, "rights": PERMISSION_RIGHTS[permissions],
        "owner": owner, "donor_resource": False,
        "sha256_before_relocation": source_component.sha256_bytes(data),
    })
    return offset


def encode_idt_gate(target: int, segment: int, bits: int) -> bytes:
    if (not 0 <= target < 1 << 64 or not 0 <= segment < 1 << 16 or
            not 0 <= bits < 1 << 16 or not bits & 0x8000 or
            ((bits >> 8) & 0x1f) not in {0x0e, 0x0f}):
        fail("compiled IDT gate fields are invalid")
    return struct.pack(
        "<HHHHII", target & 0xffff, segment, bits,
        (target >> 16) & 0xffff, (target >> 32) & 0xffffffff, 0)


def decode_vector_stubs(raw: bytes, name: str, *, early: bool) \
        -> tuple[int, int, int]:
    """Derive vector range and alignment from the converted stub bytes."""
    prefix_bytes = 5 if early else 3
    candidates = []
    for width in range(prefix_bytes + 4, min(64, len(raw)) + 1):
        if len(raw) % width:
            continue
        count = len(raw) // width
        if count < 2 or count > IDT_ENTRIES:
            continue
        first = raw[3] if early else raw[1]
        valid = True
        for index in range(count):
            offset = index * width
            if early:
                no_error_code = raw[offset:offset + 3] == b"\x6a\x00\x6a"
                vector_offset = offset + 3 if no_error_code else offset + 1
                branch_offset = vector_offset + 1
                valid = (raw[offset] == 0x6a and
                         raw[vector_offset] == (first + index) & 0xff and
                         raw[branch_offset] in {0xe9, 0xeb})
            else:
                valid = (raw[offset] == 0x6a and
                         raw[offset + 1] == (first + index) & 0xff and
                         raw[offset + 2] == 0xe9)
            if not valid:
                break
        if valid:
            candidates.append((first, count, width))
    if len(candidates) != 1:
        fail(f"{name} does not have one generated vector-stub geometry")
    return candidates[0]


def instantiate_compiled_idt(
        kernel_out: pathlib.Path, buffer: bytearray, virtual_base: int,
        runtime_symbol_by_name: Mapping[str, Mapping[str, Any]],
        ud_root_address: int) -> tuple[list[dict[str, Any]], dict[str, Any]]:
    """Materialize the final tinyconfig IDT from compiled Kbuild artifacts."""
    idt_object = kernel_out / "arch/x86/kernel/idt.o"
    vmlinux = kernel_out / "vmlinux"
    config = kernel_out / ".config"
    for path in (idt_object, vmlinux, config):
        if not path.is_file() or path.is_symlink():
            fail(f"compiled IDT lineage input is absent: {path}")

    def runtime_symbol(name: str) -> Mapping[str, Any]:
        value = runtime_symbol_by_name.get(name)
        if value is None or value.get("donor_resource") is not False:
            fail(f"compiled IDT target is absent from successor runtime: {name}")
        return value

    def runtime_bytes(value: Mapping[str, Any]) -> bytes:
        offset, size = value["virtual_offset"], value["bytes"]
        if offset < 0 or size < 1 or size > len(buffer) - offset:
            fail("compiled IDT target escapes successor runtime")
        return bytes(buffer[offset:offset + size])

    generic_tables = []
    for name, early in (("early_idt_handler_array", True),
                        ("irq_entries_start", False),
                        ("spurious_entries_start", False)):
        value = runtime_symbol(name)
        first, count, width = decode_vector_stubs(
            runtime_bytes(value), name, early=early)
        generic_tables.append({
            "name": name, "first": first, "count": count, "width": width,
            "symbol": value,
        })
    early_table, irq_table, spurious_table = generic_tables
    if (early_table["first"] != 0 or
            irq_table["first"] != early_table["count"] or
            spurious_table["first"] != irq_table["first"] + irq_table["count"] or
            spurious_table["first"] + spurious_table["count"] != IDT_ENTRIES):
        fail("compiled vector-stub tables do not cover one dense IDT")

    vectors: list[dict[str, Any] | None] = [None] * IDT_ENTRIES

    def install(vector: int, target: int, segment: int, bits: int,
                target_name: str, provenance: str,
                implementation: str) -> None:
        if not 0 <= vector < IDT_ENTRIES:
            fail("compiled IDT vector is outside architectural bounds")
        vectors[vector] = {
            "vector": vector, "target": target, "target_name": target_name,
            "segment": segment, "bits": bits, "provenance": provenance,
            "implementation": implementation, "native_fallback": 0,
            "donor_resource": False,
        }

    for table in generic_tables:
        symbol = table["symbol"]
        for index in range(table["count"]):
            vector = table["first"] + index
            install(
                vector, symbol["virtual_address"] + index * table["width"],
                0x10, 0x8e00, table["name"],
                "compiled-generated-vector-stub",
                symbol["implementation"])

    array_names = ("early_idts", "def_idts", "early_pf_idts", "apic_idts")
    with whole_image.ElfImage(
            idt_object, "successor-compiled-idt", allow_duplicate_section_names=True) \
            as image:
        if image.elf_type != whole_image.ET_REL or \
                image.machine != whole_image.EM_X86_64:
            fail("compiled IDT source is not relocatable x86_64")
        symbols = {value["name"]: value for value in image.symbols
                   if value["name"] in array_names}
        if set(symbols) != set(array_names):
            fail("compiled IDT initializer arrays are incomplete")
        relocations = {}
        for value in image.relocations:
            key = (value["target_section"], value["offset"])
            if key in relocations:
                fail("compiled IDT initializer relocation is ambiguous")
            relocations[key] = value
        for array_name in array_names:
            symbol = symbols[array_name]
            if symbol["size"] < IDT_DATA_BYTES or \
                    symbol["size"] % IDT_DATA_BYTES or \
                    symbol["section_index"] >= len(image.sections):
                fail(f"compiled IDT initializer shape is invalid: {array_name}")
            section = image.sections[symbol["section_index"]]
            raw = image.section_bytes(section)
            for index in range(symbol["size"] // IDT_DATA_BYTES):
                offset = symbol["address"] + index * IDT_DATA_BYTES
                if offset < 0 or IDT_DATA_BYTES > len(raw) - offset:
                    fail("compiled IDT initializer escapes its section")
                vector, segment = struct.unpack_from("<II", raw, offset)
                bits = struct.unpack_from("<H", raw, offset + 8)[0]
                relocation = relocations.get((section["name"], offset + 16))
                if (relocation is None or relocation["type"] != 1 or
                        relocation["addend"] != 0 or not relocation["symbol"]):
                    fail("compiled IDT initializer lacks exact handler relocation")
                target_symbol = runtime_symbol(relocation["symbol"])
                install(
                    vector, target_symbol["virtual_address"], segment, bits,
                    relocation["symbol"], "compiled-" + array_name,
                    target_symbol["implementation"])

    if any(value is None for value in vectors):
        fail("compiled IDT instantiation left an unowned vector")
    completed = [value for value in vectors if value is not None]
    invalid_op = completed[6]
    if invalid_op["target_name"] != "asm_exc_invalid_op":
        fail("compiled invalid-op descriptor identity differs")
    invalid_op["canonical_target"] = invalid_op["target"]
    invalid_op["canonical_target_name"] = invalid_op["target_name"]
    invalid_op["target"] = ud_root_address
    invalid_op["target_name"] = "__ebpfos_successor_ud_root_entry"
    invalid_op["implementation"] = "verified-policy-free-successor-executor"
    invalid_op["provenance"] = "generated-native-to-bpf-portal-root"

    idt = bytearray()
    for value in completed:
        value["descriptor_id"] = source_component.stable_id(
            "tinyconfig-successor-idt-descriptor-v1", value["vector"],
            value["target"], value["target_name"], value["segment"],
            value["bits"], value["provenance"], value["implementation"])
        idt.extend(encode_idt_gate(
            value["target"], value["segment"], value["bits"]))
    if len(idt) != IDT_ENTRIES * IDT_GATE_BYTES:
        fail("compiled IDT byte size differs")
    idt_symbol = runtime_symbol("idt_table")
    if idt_symbol["bytes"] != len(idt):
        fail("successor canonical idt_table size differs")
    start = idt_symbol["virtual_offset"]
    buffer[start:start + len(idt)] = idt
    lineage = {
        "config_sha256": source_component.sha256_file(config),
        "vmlinux_sha256": source_component.sha256_file(vmlinux),
        "idt_object_sha256": source_component.sha256_file(idt_object),
        "idt_virtual_address": idt_symbol["virtual_address"],
        "idt_bytes": len(idt),
        "vector_count": len(completed),
        "generic_stub_tables": [{
            "name": value["name"], "first": value["first"],
            "count": value["count"], "width": value["width"],
            "symbol_id": value["symbol"]["id"],
        } for value in generic_tables],
        "initializer_arrays": list(array_names),
        "ud_canonical_target": invalid_op["canonical_target"],
    }
    return completed, lineage


def mapped_pages(segments: Sequence[Mapping[str, Any]], virtual_base: int,
                 permission_overrides: Mapping[int, str]) \
        -> dict[int, dict[str, Any]]:
    pages: dict[int, dict[str, Any]] = {}
    for segment in segments:
        start = segment["virtual_offset"]
        if start & (PAGE_BYTES - 1):
            fail("successor mapped segment is not page aligned")
        end = align_up(start + segment["bytes"], PAGE_BYTES)
        for offset in range(start, end, PAGE_BYTES):
            permissions = permission_overrides.get(offset,
                                                   segment["permissions"])
            previous = pages.setdefault(offset, {
                "virtual_address": virtual_base + offset,
                "virtual_offset": offset,
                "permissions": permissions,
                "owners": [],
            })
            if previous["permissions"] != permissions:
                fail("successor page has conflicting W^X permissions")
            previous["owners"].append(segment["name"])
    return pages


def page_table_page_count(segments: Sequence[Mapping[str, Any]],
                          virtual_base: int,
                          permission_overrides: Mapping[int, str],
                          aliases: Sequence[Mapping[str, Any]] = ()) -> int:
    pages = page_mappings(
        segments, virtual_base, 0, permission_overrides, aliases)
    pml4 = set()
    pdpt = set()
    pd = set()
    for value in pages:
        address = value["virtual_address"]
        indices = ((address >> 39) & 0x1ff, (address >> 30) & 0x1ff,
                   (address >> 21) & 0x1ff)
        pml4.add(indices[0])
        pdpt.add(indices[:2])
        pd.add(indices)
    return 1 + len(pml4) + len(pdpt) + len(pd)


def successor_direct_map_aliases(
        segments: Sequence[Mapping[str, Any]], virtual_base: int,
        physical_base: int, permission_overrides: Mapping[int, str],
        special: Sequence[Mapping[str, Any]] = ()) -> list[dict[str, Any]]:
    """Mirror every successor-owned physical page through Linux's direct map."""
    primary = mapped_pages(segments, virtual_base, permission_overrides)
    special_by_address = {value["virtual_address"]: value for value in special}
    if len(special_by_address) != len(special):
        fail("successor direct-map special aliases are duplicated")
    aliases = []
    consumed = set()
    for offset, value in sorted(primary.items()):
        physical = physical_base + offset
        address = HANDOFF_DIRECT_MAP_BASE + physical
        owners = ["successor-physical-direct-map"]
        selected = special_by_address.get(address)
        if selected is not None:
            if (selected.get("physical_address") != physical or
                    selected.get("permissions") != value["permissions"]):
                fail("successor direct-map special alias geometry differs")
            owners.extend(selected["owners"])
            consumed.add(address)
        aliases.append({
            "virtual_address": address, "physical_address": physical,
            "permissions": value["permissions"], "owners": owners,
        })
    if consumed != set(special_by_address):
        fail("successor direct-map special alias lacks a primary page")
    return aliases


def page_mappings(
        segments: Sequence[Mapping[str, Any]], virtual_base: int,
        physical_base: int, permission_overrides: Mapping[int, str],
        aliases: Sequence[Mapping[str, Any]] = ()) -> list[dict[str, Any]]:
    primary = mapped_pages(segments, virtual_base, permission_overrides)
    pages = [{
        **value,
        "physical_address": physical_base + offset,
    } for offset, value in primary.items()]
    occupied = {value["virtual_address"] for value in pages}
    for alias in aliases:
        address = alias.get("virtual_address")
        physical = alias.get("physical_address")
        permissions = alias.get("permissions")
        owners = alias.get("owners")
        if (not isinstance(address, int) or address & (PAGE_BYTES - 1) or
                not isinstance(physical, int) or physical & (PAGE_BYTES - 1) or
                permissions not in PERMISSION_RIGHTS or
                not isinstance(owners, list) or not owners or
                any(not isinstance(value, str) or not value for value in owners) or
                address in occupied):
            fail("successor alias page mapping is invalid")
        occupied.add(address)
        pages.append({
            "virtual_address": address, "virtual_offset": None,
            "physical_address": physical, "permissions": permissions,
            "owners": owners,
        })
    return pages


def instantiate_page_tables(
        segments: Sequence[Mapping[str, Any]], virtual_base: int,
        physical_base: int, page_table_offset: int, page_table_bytes: int,
        permission_overrides: Mapping[int, str],
        aliases: Sequence[Mapping[str, Any]] = ()) \
        -> tuple[bytes, list[dict[str, Any]], int]:
    pages = page_mappings(
        segments, virtual_base, physical_base, permission_overrides, aliases)
    triples = sorted({
        ((value["virtual_address"] >> 39) & 0x1ff,
         (value["virtual_address"] >> 30) & 0x1ff,
         (value["virtual_address"] >> 21) & 0x1ff)
        for value in pages
    })
    pairs = sorted({value[:2] for value in triples})
    singles = sorted({value[0] for value in pairs})
    keys: list[tuple[Any, ...]] = [("pml4",)]
    keys.extend(("pdpt", value) for value in singles)
    keys.extend(("pd", *value) for value in pairs)
    keys.extend(("pt", *value) for value in triples)
    if len(keys) * PAGE_BYTES != page_table_bytes:
        fail("successor page-table arena geometry differs")
    table_offsets = {
        key: page_table_offset + index * PAGE_BYTES
        for index, key in enumerate(keys)
    }
    raw = bytearray(page_table_bytes)

    def table_entry(key: tuple[Any, ...], index: int, value: int) -> None:
        if not 0 <= index < 512:
            fail("successor page-table index is invalid")
        struct.pack_into("<Q", raw,
                         table_offsets[key] - page_table_offset + index * 8,
                         value)

    for pml4_index in singles:
        table_entry(("pml4",), pml4_index,
                    physical_base + table_offsets[("pdpt", pml4_index)] | 3)
    for pml4_index, pdpt_index in pairs:
        table_entry(("pdpt", pml4_index), pdpt_index,
                    physical_base +
                    table_offsets[("pd", pml4_index, pdpt_index)] | 3)
    for pml4_index, pdpt_index, pd_index in triples:
        table_entry(("pd", pml4_index, pdpt_index), pd_index,
                    physical_base + table_offsets[
                        ("pt", pml4_index, pdpt_index, pd_index)] | 3)
    mappings = []
    for value in sorted(pages, key=lambda item: item["virtual_address"]):
        address = value["virtual_address"]
        key = ("pt", (address >> 39) & 0x1ff,
               (address >> 30) & 0x1ff, (address >> 21) & 0x1ff)
        index = (address >> 12) & 0x1ff
        permissions = value["permissions"]
        flags = 1 | (2 if "w" in permissions else 0)
        if "x" not in permissions:
            flags |= 1 << 63
        physical = value["physical_address"]
        table_entry(key, index, physical | flags)
        mappings.append({
            "id": source_component.stable_id(
                "tinyconfig-successor-page-mapping-v1", address, physical,
                permissions, *value["owners"]),
            "virtual_address": address, "physical_address": physical,
            "bytes": PAGE_BYTES, "permissions": permissions,
            "pte_flags": flags, "owners": value["owners"],
            "epoch": 1, "donor_resource": False,
        })
    cr3 = physical_base + page_table_offset
    if cr3 & (PAGE_BYTES - 1):
        fail("successor CR3 is not page aligned")
    return bytes(raw), mappings, cr3


def pack_extra_bpf(path: pathlib.Path, buffer: bytearray,
                   segments: list[dict[str, Any]]) \
        -> tuple[dict[int, int], dict[str, int], dict[str, Any]]:
    parsed = elf_audit.parse_elf(path, allow_duplicate_section_names=True)
    layouts: dict[int, int] = {}
    for section in parsed["sections"]:
        if not section["size"] or not section["flags"] & elf_audit.SHF_ALLOC:
            continue
        writable = bool(section["flags"] & whole_image.SHF_WRITE)
        executable = bool(section["flags"] & whole_image.SHF_EXECINSTR)
        if writable and executable:
            fail("successor verifier BPF section is W+X")
        permissions = "rx" if executable else "rw" if writable else "r"
        raw = parsed["data"][section["offset"]:section["offset"] + section["size"]]
        layouts[section["index"]] = append_segment(
            buffer, segments, "successor-verifier:" + section["name"], raw,
            permissions, "canonical-successor-verifier")
    if parsed["relocations"]:
        fail("successor verifier has unresolved relocations")
    symbols = {}
    for value in parsed["symbols"]:
        base = layouts.get(value["section_index"])
        if base is not None and value["name"]:
            if value["name"] in symbols:
                fail("successor verifier symbol name is ambiguous")
            symbols[value["name"]] = base + value["value"]
    return layouts, symbols, parsed


def pack_extra_x86(path: pathlib.Path, buffer: bytearray,
                   segments: list[dict[str, Any]]) \
        -> tuple[dict[int, int], dict[tuple[int, int], int],
                 dict[str, int], list[dict[str, Any]]]:
    with whole_image.ElfImage(
            path, "successor-executor", allow_duplicate_section_names=True) as image:
        if image.elf_type != whole_image.ET_REL or image.machine != whole_image.EM_X86_64:
            fail("successor executor is not relocatable x86_64")
        layouts: dict[int, int] = {}
        names: dict[str, int] = {}
        for section in image.sections:
            if not section["size"] or not section["flags"] & whole_image.SHF_ALLOC:
                continue
            writable = bool(section["flags"] & whole_image.SHF_WRITE)
            executable = bool(section["flags"] & whole_image.SHF_EXECINSTR)
            if writable and executable:
                fail("successor executor section is W+X")
            permissions = "rx" if executable else "rw" if writable else "r"
            layouts[section["index"]] = append_segment(
                buffer, segments, "successor-executor:" + section["name"],
                image.section_bytes(section), permissions,
                "verified-policy-free-successor-executor")
        symbols: dict[tuple[int, int], int] = {}
        for value in image.symbols:
            section_base = layouts.get(value["section_index"])
            if section_base is None:
                continue
            address = section_base + value["address"]
            symbols[(value["table"], value["index"])] = address
            if value["name"]:
                previous = names.setdefault(value["name"], address)
                if previous != address:
                    fail("successor executor symbol name is ambiguous")
        relocations = [dict(value) for value in image.relocations]
    return layouts, symbols, names, relocations


def x86_apply(buffer: bytearray, place: int, target: int, relocation_type: int,
              addend: int, virtual_base: int, what: str) -> int:
    value = target + addend
    if relocation_type == 1:  # R_X86_64_64
        write_unsigned(buffer, place, value, 8, what)
    elif relocation_type in {2, 4}:  # PC32 / PLT32
        value -= virtual_base + place
        write_signed(buffer, place, value, 4, what)
    elif relocation_type == 10:  # R_X86_64_32
        if not 0 <= value <= 0xFFFFFFFF:
            fail(f"{what} relocation overflows unsigned 32-bit field")
        write_unsigned(buffer, place, value, 4, what)
    elif relocation_type == 11:  # R_X86_64_32S
        signed = value if value < 1 << 63 else value - (1 << 64)
        write_signed(buffer, place, signed, 4, what)
    else:
        fail(f"{what} has unsupported x86 relocation type {relocation_type}")
    return value


def generate(args: argparse.Namespace) -> dict[str, Any]:
    image_dir = pathlib.Path(args.successor_image).resolve()
    portal_dir = pathlib.Path(args.portals).resolve()
    verifier_dir = pathlib.Path(args.verifier).resolve()
    executor_dir = pathlib.Path(args.executor).resolve()
    kernel_out = pathlib.Path(args.kernel_out).resolve()
    output = pathlib.Path(args.output).resolve()
    virtual_base = int(args.virtual_base, 0)
    physical_base = int(args.physical_base, 0)
    if (not output.parent.is_dir() or output.exists() or
            virtual_base & (PAGE_BYTES - 1) or virtual_base >= 1 << 64 or
            physical_base < 0x100000 or physical_base & ((1 << 21) - 1) or
            args.cpu_count != 4 or args.cpu_stack_bytes < 16384 or
            args.cpu_stack_bytes & (PAGE_BYTES - 1) or
            args.free_page_bytes < PAGE_BYTES or
            args.free_page_bytes & (PAGE_BYTES - 1) or
            args.physical_reservation_bytes < args.free_page_bytes or
            args.physical_reservation_bytes & (PAGE_BYTES - 1)):
        fail("runtime output/base boundary is invalid")
    image, image_sha = authenticated_manifest(
        image_dir, "successor-load-image.manifest.json",
        "ebpfos-target-successor-load-image")
    portals, portal_sha = authenticated_manifest(
        portal_dir, "portal-closure.manifest.json",
        "ebpfos-target-successor-portal-closure")
    verifier, verifier_sha = authenticated_manifest(
        verifier_dir, "verifier-closure.manifest.json",
        "ebpfos-target-successor-verifier-closure")
    executor, executor_sha = authenticated_manifest(
        executor_dir, "executor-closure.manifest.json",
        "ebpfos-target-successor-executor-closure")
    if (portals.get("inputs", {}).get("successor_image_manifest_sha256") !=
            image_sha or
            verifier.get("inputs", {}).get("portal_manifest_sha256") != portal_sha or
            executor.get("inputs", {}).get("verifier_manifest_sha256") != verifier_sha or
            executor.get("successor_memory_authority_enforced") is not True or
            executor.get("native_instruction_semantic_closure_complete") is not True):
        fail("runtime inputs are not one authenticated closure chain")

    layout = records(image_dir, image, "runtime-section-layout.ndjson")
    percpu_template = percpu_template_layout(layout)
    bpf_relocations = records(image_dir, image, "load-relocations.ndjson")
    bpf_symbols = records(image_dir, image, "load-symbols.ndjson")
    bpf_symbol_record_by_id = {value["id"]: value for value in bpf_symbols}
    if len(bpf_symbol_record_by_id) != len(bpf_symbols):
        fail("successor BPF symbol identity is duplicated")
    koperation_relocations = records(
        image_dir, image, "koperation-load-relocations.ndjson")
    koperation_symbols = records(
        image_dir, image, "koperation-load-symbols.ndjson")
    assembly_relocations = records(
        image_dir, image, "assembly-load-relocations.ndjson")
    assembly_symbols = records(
        image_dir, image, "assembly-load-symbols.ndjson")
    linker_instances = records(
        image_dir, image, "linker-provider-instances.ndjson")
    portal_table = records(portal_dir, portals, "portal-table.ndjson")
    native_direct = records(
        portal_dir, portals, "native-direct-relocations.ndjson")
    vmlinux = kernel_out / "vmlinux"
    dwarfdump = pathlib.Path(args.dwarfdump).resolve()
    if not vmlinux.is_file() or not dwarfdump.is_file():
        fail("compiled successor DWARF inputs are absent")
    x86_tss_layout = dwarf_struct(vmlinux, dwarfdump, "x86_hw_tss")
    exception_stack_layout = dwarf_struct(
        vmlinux, dwarfdump, "exception_stacks")
    task_struct_layout = dwarf_struct(vmlinux, dwarfdump, "task_struct")
    files_struct_layout = dwarf_struct(vmlinux, dwarfdump, "files_struct")
    mm_struct_layout = dwarf_struct(vmlinux, dwarfdump, "mm_struct")
    mm_pgd_layout = dwarf_nested_member(
        vmlinux, dwarfdump, "mm_struct", "pgd")
    required_task_members = {"stack", "mm", "active_mm", "pid", "tgid",
                             "files"}
    if (not required_task_members.issubset(task_struct_layout["members"]) or
            mm_pgd_layout["structure_bytes"] != mm_struct_layout["bytes"]):
        fail("compiled boot task/MM DWARF layout is incomplete")
    stdio_layout = {
        "file_f_mode": dwarf_nested_member(
            vmlinux, dwarfdump, "file", "f_mode"),
        "file_f_op": dwarf_nested_member(
            vmlinux, dwarfdump, "file", "f_op"),
        "file_f_inode": dwarf_nested_member(
            vmlinux, dwarfdump, "file", "f_inode"),
        "fops_write": dwarf_nested_member(
            vmlinux, dwarfdump, "file_operations", "write"),
        "inode_i_mode": dwarf_nested_member(
            vmlinux, dwarfdump, "inode", "i_mode"),
        "console_data": dwarf_nested_member(
            vmlinux, dwarfdump, "console", "data"),
        "earlycon_port": dwarf_nested_member(
            vmlinux, dwarfdump, "earlycon_device", "port"),
        "uart_iobase": dwarf_nested_member(
            vmlinux, dwarfdump, "uart_port", "iobase"),
        "uart_regshift": dwarf_nested_member(
            vmlinux, dwarfdump, "uart_port", "regshift"),
        "uart_iotype": dwarf_nested_member(
            vmlinux, dwarfdump, "uart_port", "iotype"),
        "pid_numbers": dwarf_nested_member(
            vmlinux, dwarfdump, "pid", "numbers"),
        "upid_nr": dwarf_nested_member(
            vmlinux, dwarfdump, "upid", "nr"),
    }
    process_layout_lineage = {
        "id": source_component.stable_id(
            "tinyconfig-successor-process-layout-lineage-v1",
            source_component.sha256_file(vmlinux),
            source_component.sha256_file(dwarfdump),
            task_struct_layout, mm_struct_layout, mm_pgd_layout),
        "vmlinux_sha256": source_component.sha256_file(vmlinux),
        "dwarfdump_sha256": source_component.sha256_file(dwarfdump),
        "task_struct": task_struct_layout,
        "mm_struct": mm_struct_layout,
        "mm_pgd": mm_pgd_layout,
        "source": "compiled-tinyconfig-elf-dwarf-anonymous-member-closure",
        "donor_resource": False, "native_fallback": 0,
    }
    ltr_portal = descriptor_portal(portal_table, "ltr ${0:w}")
    lgdt_portal = descriptor_portal(portal_table, "lgdt $0")
    ltr_arguments = ltr_portal["semantic_descriptor"].get("arguments", [])
    if (len(ltr_arguments) != 1 or
            ltr_arguments[0].get("value_kind") != "constant"):
        fail("compiled TSS selector is not a constant KOperation argument")
    try:
        tss_selector = int(ltr_arguments[0]["value"], 0)
    except (KeyError, TypeError, ValueError):
        fail("compiled TSS selector value is malformed")

    base_end = max(value["virtual_offset"] + value["bytes"] for value in layout)
    buffer = bytearray(base_end)
    occupied: list[tuple[int, int, str]] = []
    for value in layout:
        arena_name = value["source_arena"] + ".bin"
        arena_path = artifact(image_dir, image, arena_name)
        raw_arena = arena_path.read_bytes()
        source = value["source_arena_offset"]
        raw = raw_arena[source:source + value["bytes"]]
        if len(raw) != value["bytes"]:
            fail("runtime layout fragment escapes its authenticated arena")
        start, end = value["virtual_offset"], value["virtual_offset"] + len(raw)
        if any(start < previous_end and previous_start < end
               for previous_start, previous_end, _ in occupied):
            fail("runtime layout fragments overlap")
        buffer[start:end] = raw
        occupied.append((start, end, value["id"]))

    boundaries = []
    last_permission = None
    for value in sorted(layout, key=lambda item: item["virtual_offset"]):
        if value["permissions"] != last_permission:
            boundaries.append(value["virtual_offset"])
            last_permission = value["permissions"]
    boundaries.append(base_end)
    if len(boundaries) != 4:
        fail("base runtime image is not the expected RX/R/RW W^X layout")
    base_segments = []
    for index, permissions in enumerate(("rx", "r", "rw")):
        start, end = boundaries[index], boundaries[index + 1]
        base_segments.append({
            "id": source_component.stable_id(
                "tinyconfig-successor-base-runtime-segment-v1", permissions,
                start, end, source_component.sha256_bytes(buffer[start:end])),
            "name": "successor-base-" + permissions,
            "virtual_offset": start, "bytes": end - start,
            "permissions": permissions, "rights": PERMISSION_RIGHTS[permissions],
            "owner": "successor-runtime-layout", "donor_resource": False,
            "sha256_before_relocation": source_component.sha256_bytes(
                buffer[start:end]),
        })
    segments = base_segments

    bpf_portal_path = artifact(portal_dir, portals, "bpf-portals.bin")
    x86_portal_path = artifact(portal_dir, portals, "x86-portals.bin")
    bpf_portal_raw = bpf_portal_path.read_bytes()
    bpf_portal_offset = append_segment(
        buffer, segments, "successor-bpf-portals", bpf_portal_raw,
        "rx", "generated-policy-free-portals")
    x86_portal_offset = append_segment(
        buffer, segments, "successor-x86-portals", x86_portal_path.read_bytes(),
        "rx", "generated-policy-free-portals")

    verifier_object = artifact(
        verifier_dir, verifier, "successor-verifier.bpf.o")
    _, verifier_symbols, _ = pack_extra_bpf(
        verifier_object, buffer, segments)
    executor_object = artifact(
        executor_dir, executor, "successor-executor.o")
    executor_layout, executor_symbols, executor_names, executor_relocations = \
        pack_extra_x86(executor_object, buffer, segments)
    executor_semantic_path = artifact(
        executor_dir, executor, "executor-semantic-unit.json")
    executor_semantic = target_source_closure.load_canonical(
        executor_semantic_path)
    handoff_preflight_functions = [
        value for value in executor_semantic.get("functions", [])
        if HANDOFF_PREFLIGHT_SYMBOL in value.get("aliases", [])]
    handoff_publish_functions = [
        value for value in executor_semantic.get("functions", [])
        if HANDOFF_PUBLISH_SYMBOL in value.get("aliases", [])]
    handoff_offset = executor_names.get(HANDOFF_PREFLIGHT_SYMBOL)
    handoff_publish_offset = executor_names.get(HANDOFF_PUBLISH_SYMBOL)
    executor_publication_cpu_flags = executor_names.get(
        PUBLICATION_CPU_FLAGS_SYMBOL)
    if (len(handoff_preflight_functions) != 1 or
            len(handoff_publish_functions) != 1 or handoff_offset is None or
            handoff_publish_offset is None or
            executor_publication_cpu_flags is None or
            any(value.get("native_fallback") != 0 or
                value.get("owner") != "generated-assembly-component" or
                not isinstance(value.get("size"), int) or value["size"] < 1
                for value in (handoff_preflight_functions[0],
                              handoff_publish_functions[0])) or
            handoff_offset // PAGE_BYTES !=
            (handoff_offset + handoff_preflight_functions[0]["size"] - 1) //
            PAGE_BYTES or handoff_publish_offset // PAGE_BYTES !=
            (handoff_publish_offset + handoff_publish_functions[0]["size"] -
             1) // PAGE_BYTES or handoff_offset // PAGE_BYTES !=
            handoff_publish_offset // PAGE_BYTES):
        fail("successor handoff bridge semantic identity is incomplete")
    handoff_bytes = handoff_preflight_functions[0]["size"]
    handoff_publish_bytes = handoff_publish_functions[0]["size"]
    handoff_physical = physical_base + handoff_offset
    handoff_publish_physical = physical_base + handoff_publish_offset
    handoff_alias = HANDOFF_DIRECT_MAP_BASE + handoff_physical
    handoff_publish_alias = HANDOFF_DIRECT_MAP_BASE + handoff_publish_physical
    publication_cpu_flags_physical = (physical_base +
                                      executor_publication_cpu_flags)
    publication_cpu_flags_alias = (HANDOFF_DIRECT_MAP_BASE +
                                   publication_cpu_flags_physical)
    if ((publication_cpu_flags_physical & -PAGE_BYTES) ==
            (handoff_physical & -PAGE_BYTES)):
        fail("successor publication flags must have a distinct handoff alias")
    handoff_descriptor_identity = source_component.stable_id(
        "tinyconfig-successor-handoff-bridge-v2",
        handoff_preflight_functions[0]["id"],
        handoff_publish_functions[0]["id"], handoff_offset,
        handoff_publish_offset)
    handoff_aliases = [
        {
            "virtual_address": handoff_alias & -PAGE_BYTES,
            "physical_address": handoff_physical & -PAGE_BYTES,
            "permissions": "rx",
            "owners": ["successor-handoff-bridge-alias"],
        },
        {
            "virtual_address": publication_cpu_flags_alias & -PAGE_BYTES,
            "physical_address": publication_cpu_flags_physical & -PAGE_BYTES,
            "permissions": "rw",
            "owners": ["successor-publication-flags-alias"],
        },
    ]

    stack_bytes = executor_stack_bytes(
        executor["inputs"]["stack_frame_bytes"],
        executor["inputs"]["max_call_depth"])
    # Persistent compiled execution, asynchronous IRQ return, and an
    # independent epoch/root-graph transaction lane must not share BPF frames.
    executor_lanes = 3
    executor_stack_offset = append_segment(
        buffer, segments, "successor-executor-bpf-stack",
        b"\0" * (args.cpu_count * executor_lanes * stack_bytes), "rw",
        "successor-typed-executor-stack")
    cpu_stacks_offset = append_segment(
        buffer, segments, "successor-cpu-stacks",
        b"\0" * (args.cpu_count * args.cpu_stack_bytes), "rw",
        "successor-typed-cpu-stacks")

    layout_by_id = {value["load_section_id"]: value for value in layout}
    if len(layout_by_id) != len(layout):
        fail("runtime layout has duplicate section identities")
    symbol_by_id = {}
    symbol_by_name = {}
    runtime_symbols = []
    runtime_symbol_by_name = {}
    bpf_functions_by_section_offset = collections.defaultdict(list)
    for value in bpf_symbols:
        if value["symbol_type"] == 2:
            bpf_functions_by_section_offset[
                (value["section_id"], value["section_offset"])].append(value)
    for values, implementation in (
            (bpf_symbols, "canonical-bpf"),
            (koperation_symbols, "verified-koperation"),
            (assembly_symbols, "generated-assembly-semantic")):
        for value in values:
            section = layout_by_id.get(value["section_id"])
            if section is None:
                fail("successor symbol lacks a runtime section")
            address = (virtual_base + section["virtual_offset"] +
                       value["section_offset"])
            if value["id"] in symbol_by_id:
                fail("successor symbol identity is duplicated")
            symbol_by_id[value["id"]] = address
            if value["name"]:
                previous = symbol_by_name.setdefault(value["name"], address)
                if previous != address:
                    fail("successor symbol name is ambiguous")
                runtime_symbols.append({
                    "id": value["id"], "name": value["name"],
                    "virtual_address": address,
                    "virtual_offset": address - virtual_base,
                    "bytes": value["bytes"],
                    "symbol_type": value["symbol_type"],
                    "implementation": implementation,
                    "section": value["section"],
                    "section_id": value["section_id"],
                    "donor_resource": False,
                })
                previous_record = runtime_symbol_by_name.setdefault(
                    value["name"], runtime_symbols[-1])
                if previous_record["virtual_address"] != address:
                    fail("successor runtime symbol record is ambiguous")
    replacement_source = runtime_symbol_by_name.get(REPLACEMENT_SOURCE_SYMBOL)
    if (replacement_source is None or
            replacement_source.get("implementation") != "canonical-bpf" or
            replacement_source.get("symbol_type") != whole_image.STT_FUNC or
            replacement_source.get("bytes") != 8):
        fail("compiled replacement source component is absent")
    replacement_source_offset = replacement_source["virtual_offset"]
    replacement_source_raw = bytes(buffer[
        replacement_source_offset:
        replacement_source_offset + replacement_source["bytes"]])
    replacement_raw = replacement_component_bytes(replacement_source_raw)
    replacement_offset = append_segment(
        buffer, segments, "successor-canonical-replacement-b",
        replacement_raw, "rx", "canonical-bpf-hot-replacement")
    replacement_source_digest = source_component.sha256_bytes(
        replacement_source_raw)
    replacement_digest = source_component.sha256_bytes(replacement_raw)
    if replacement_source_digest == replacement_digest:
        fail("generated replacement component digest did not change")
    replacement_component = {
        "id": source_component.stable_id(
            "tinyconfig-successor-compiled-hot-replacement-v1",
            replacement_source["id"], replacement_source_digest,
            "canonical-register-self-move-prefix-v1", replacement_digest),
        "source_symbol": REPLACEMENT_SOURCE_SYMBOL,
        "source_identity": replacement_source["id"],
        "source_address": replacement_source["virtual_address"],
        "source_bytes": replacement_source["bytes"],
        "source_digest": replacement_source_digest,
        "replacement_symbol": REPLACEMENT_SYMBOL,
        "replacement_address": virtual_base + replacement_offset,
        "replacement_bytes": len(replacement_raw),
        "replacement_digest": replacement_digest,
        "compiler_transform": "canonical-register-self-move-prefix-v1",
        "abstract_contract": "compiled-no-op-idle-prepare-leaf-v1",
        "implementation": "canonical-bpf",
        "owner": "successor-root-graph",
        "donor_resource": False,
        "native_fallback": 0,
    }
    runtime_symbols.append({
        "id": replacement_component["id"], "name": REPLACEMENT_SYMBOL,
        "virtual_address": replacement_component["replacement_address"],
        "virtual_offset": replacement_offset,
        "bytes": replacement_component["replacement_bytes"],
        "symbol_type": whole_image.STT_FUNC,
        "implementation": "canonical-bpf",
        "section": ".text.ebpfos.replacement",
        "section_id": replacement_component["id"],
        "donor_resource": False,
    })
    linker_by_provider = {}
    linker_by_id = {}
    for value in linker_instances:
        resolution = value["resolution"]
        if "virtual_offset" in resolution:
            address = virtual_base + resolution["virtual_offset"]
        elif resolution.get("kind") == "successor-computed-constant" and \
                isinstance(resolution.get("value"), int):
            address = resolution["value"]
        else:
            fail("successor linker instance has no concrete runtime value")
        linker_by_provider[value["provider_id"]] = address
        linker_by_id[value["id"]] = address

    portal_by_relocation = {}
    portals_by_index = {}
    for value in portal_table:
        if value["index"] in portals_by_index:
            fail("successor portal index is duplicated")
        portals_by_index[value["index"]] = value
        for relocation_id in value["relocation_ids"]:
            if relocation_id in portal_by_relocation:
                fail("successor relocation belongs to multiple portals")
            portal_by_relocation[relocation_id] = value
    direct_by_relocation = {value["id"]: value for value in native_direct}
    if len(direct_by_relocation) != len(native_direct):
        fail("native direct relocation identity is duplicated")

    def section_place(value: Mapping[str, Any]) -> int:
        section = layout_by_id.get(value["target_section_id"])
        if section is None or value["offset"] > section["bytes"]:
            fail("relocation target section is absent or out of bounds")
        return section["virtual_offset"] + value["offset"]

    def provider_address(value: Mapping[str, Any]) -> int:
        found = symbol_by_id.get(value["provider_id"])
        if found is None:
            found = linker_by_provider.get(value["provider_id"])
        if found is None:
            found = symbol_by_name.get(value["symbol"])
        if found is None:
            fail(f"successor provider has no runtime address: {value['symbol']}")
        return found

    relocation_certificates = []
    percpu_bpf_relocations = 0
    section_offset_relocations = 0
    for value in bpf_relocations:
        place = section_place(value)
        portal = portal_by_relocation.get(value["id"])
        provider_record = bpf_symbol_record_by_id.get(value["provider_id"])
        percpu_provider = (provider_record is not None and
                           provider_record["section_id"] in
                           percpu_template["section_ids"])
        if portal is not None:
            if percpu_provider:
                fail("per-CPU state relocation was classified as a portal")
            if portal["direction"] != "bpf-to-native" or \
                    value["type"] not in {1, 2, 10}:
                fail("BPF relocation has a mismatched cross-ISA portal")
            target = virtual_base + bpf_portal_offset + portal["portal_offset"]
            resolution = "generated-bpf-to-native-portal"
        else:
            target = provider_address(value)
            resolution = ("successor-percpu-template-address"
                          if percpu_provider else "successor-provider")
        addend = value["addend"]
        addend_kind = value.get("addend_kind")
        if addend_kind not in {"explicit", "implicit"}:
            fail("BPF relocation addend provenance is absent")
        section_targets = ()
        encoded_section_offset = None
        if (portal is None and value["type"] in {1, 2, 3, 10} and
                provider_record is not None and
                provider_record["symbol_type"] == whole_image.STT_SECTION):
            section = layout_by_id.get(provider_record["section_id"])
            if section is None:
                fail("BPF section provider lacks its runtime section")
            target, section_targets, encoded_section_offset = \
                bpf_section_relocation_target(
                    buffer, place, target, value["type"], addend,
                    provider_record, section, bpf_functions_by_section_offset)
            addend = 0
            resolution = "successor-section-offset-provider"
            section_offset_relocations += 1
        elif addend_kind == "implicit" and value["type"] in {1, 2, 3}:
            addend += bpf_implicit_data_addend(
                buffer, place, value["type"])
            resolution += "-implicit-addend"
        if value["type"] == 10:
            delta = target + addend - (virtual_base + place + 8)
            if delta & 7:
                fail("BPF call relocation target is not instruction aligned")
            write_signed(buffer, place + 4, delta // 8, 4, "BPF call")
            applied = delta // 8
        elif value["type"] == 1:
            if buffer[place] != 0x18 or place + 16 > len(buffer):
                fail("BPF LDDW relocation is not on a complete instruction pair")
            applied = target + addend
            if percpu_provider:
                template_address = virtual_base + \
                    percpu_template["virtual_offset"]
                if (buffer[place + 1] >> 4 or
                        applied < template_address or
                        applied - template_address >= percpu_template["bytes"]):
                    fail("BPF per-CPU LDDW is outside its generated template")
                buffer[place + 1] = ((
                    target_successor_verifier.PERCPU_LDDW_SRC_REG << 4) |
                    (buffer[place + 1] & 15))
                percpu_bpf_relocations += 1
                resolution = "successor-percpu-lddw-translation"
            write_unsigned(buffer, place + 4, applied, 4, "BPF LDDW low")
            write_unsigned(buffer, place + 12, applied >> 32, 4, "BPF LDDW high")
        elif value["type"] == 2:
            applied = target + addend
            write_unsigned(buffer, place, applied, 8, "BPF ABS64")
        elif value["type"] == 3:
            applied = target + addend
            write_unsigned(buffer, place, applied, 4, "BPF ABS32")
        else:
            fail("runtime image has an unsupported BPF relocation")
        certificate = {
            "id": value["id"], "isa": "bpf", "place": virtual_base + place,
            "target": target, "applied_value": applied,
            "type": value["relocation"], "resolution": resolution,
            "percpu_translation": bool(
                value["type"] == 1 and percpu_provider),
            "native_fallback": 0,
        }
        if encoded_section_offset is not None:
            certificate.update({
                "encoded_section_offset": encoded_section_offset,
                "target_symbols": [item["name"] for item in section_targets],
                "target_symbol_ids": [item["id"] for item in section_targets],
            })
        relocation_certificates.append(certificate)
    expected_percpu_bpf_relocations = sum(
        value["type"] == 1 and
        bpf_symbol_record_by_id.get(value["provider_id"], {}).get(
            "section_id") in percpu_template["section_ids"]
        for value in bpf_relocations)
    if (not percpu_bpf_relocations or
            percpu_bpf_relocations != expected_percpu_bpf_relocations):
        fail("BPF per-CPU relocation translation closure differs")
    cpu_entry_component = runtime_symbol_by_name.get("cpu_startup_entry")
    if (cpu_entry_component is None or
            cpu_entry_component["implementation"] != "canonical-bpf"):
        fail("successor canonical CPU entry component is absent")
    component_probe = component_probe_prefix(
        buffer, virtual_base, cpu_entry_component, bpf_portal_offset,
        len(bpf_portal_raw), portal_table, runtime_symbol_by_name)

    def native_target(value: Mapping[str, Any]) -> tuple[int, str]:
        portal = portal_by_relocation.get(value["id"])
        if portal is not None:
            if portal["direction"] != "native-to-bpf":
                fail("native relocation has a mismatched cross-ISA portal")
            return (virtual_base + x86_portal_offset + portal["portal_offset"],
                    "generated-native-to-bpf-portal")
        direct = direct_by_relocation.get(value["id"])
        if direct is not None:
            if "target_virtual_offset" in direct:
                return (virtual_base + direct["target_virtual_offset"],
                        direct["resolution"])
            linked = linker_by_id.get(direct.get("linker_instance_id"))
            if linked is None:
                fail("native direct linker instance is absent")
            return linked, direct["resolution"]
        return provider_address(value), "successor-provider"

    for value in [*koperation_relocations, *assembly_relocations]:
        place = section_place(value)
        target, resolution = native_target(value)
        applied = x86_apply(
            buffer, place, target, value["type"], value["addend"],
            virtual_base, "successor native " + value["id"])
        relocation_certificates.append({
            "id": value["id"], "isa": "x86_64",
            "place": virtual_base + place, "target": target,
            "applied_value": applied, "type": value["relocation"],
            "resolution": resolution, "native_fallback": 0,
        })

    executor_section_by_name = {}
    with whole_image.ElfImage(
            executor_object, "successor-executor-relocations",
            allow_duplicate_section_names=True) as executor_image:
        for section in executor_image.sections:
            if section["index"] in executor_layout:
                if section["name"] in executor_section_by_name:
                    fail("executor relocation section name is ambiguous")
                executor_section_by_name[section["name"]] = section["index"]
    for index, value in enumerate(executor_relocations):
        target_index = value["symbol_section_index"]
        target_relative = executor_symbols.get(
            (value["symbol_table"], value["symbol_index"]))
        target_section_index = executor_section_by_name.get(value["target_section"])
        if target_relative is None or target_section_index is None:
            fail("executor relocation has an undefined symbol/section")
        place = executor_layout[target_section_index] + value["offset"]
        target = virtual_base + target_relative
        applied = x86_apply(
            buffer, place, target, value["type"], value["addend"] or 0,
            virtual_base, "successor executor")
        relocation_certificates.append({
            "id": source_component.stable_id(
                "tinyconfig-successor-executor-relocation-v1", index,
                value["target_section"], value["offset"], value["type"],
                value["symbol"], value["addend"]),
            "isa": "x86_64", "place": virtual_base + place,
            "target": target, "applied_value": applied,
            "type": f"R_X86_64_{value['type']}",
            "resolution": "executor-internal", "native_fallback": 0,
        })

    vector_roots, idt_lineage = instantiate_compiled_idt(
        kernel_out, buffer, virtual_base, runtime_symbol_by_name,
        virtual_base + executor_names["__ebpfos_successor_ud_root_entry"])
    timer_roots = [value for value in vector_roots
                   if value["target_name"] ==
                   "asm_sysvec_apic_timer_interrupt"]
    timer_portals = [value for value in portal_table
                     if value["direction"] == "native-to-bpf" and
                     value["target_symbol"] ==
                     timer_roots[0]["target_name"].removeprefix("asm_")] \
        if len(timer_roots) == 1 else []
    if len(timer_portals) != 1:
        fail("successor APIC timer root has no unique canonical portal")
    apic_timer_portal = {
        "vector": timer_roots[0]["vector"],
        "root_descriptor_id": timer_roots[0]["descriptor_id"],
        "root_target": timer_roots[0]["target"],
        "index": timer_portals[0]["index"],
        "portal_identity": timer_portals[0]["id"],
        "component_identity": timer_portals[0]["target_symbol_id"],
        "component": timer_portals[0]["target_symbol"],
        "donor_resource": False,
        "native_fallback": 0,
    }

    template_offset = percpu_template["virtual_offset"]
    template_bytes = percpu_template["bytes"]
    template_address = virtual_base + template_offset
    template_raw = bytes(buffer[template_offset:template_offset + template_bytes])
    if len(template_raw) != template_bytes:
        fail("compiled per-CPU template escapes the successor image")
    percpu_instance_offsets = [template_offset]
    percpu_congruence = template_offset % percpu_template["alignment"]
    for cpu in range(1, args.cpu_count):
        segment_offset = append_segment(
            buffer, segments, f"successor-percpu:{cpu}",
            b"\0" * percpu_congruence + template_raw, "rw",
            "successor-typed-percpu-arena",
            alignment=percpu_template["alignment"])
        percpu_instance_offsets.append(segment_offset + percpu_congruence)
    percpu_instance_addresses = [
        virtual_base + value for value in percpu_instance_offsets]
    percpu_deltas = [value - template_address
                      for value in percpu_instance_addresses]

    internal_percpu_fixups = []
    for value in bpf_relocations:
        if value["target_section_id"] not in percpu_template["section_ids"]:
            continue
        provider = bpf_symbol_record_by_id.get(value["provider_id"])
        if provider is None or \
                provider["section_id"] not in percpu_template["section_ids"]:
            continue
        if value["type"] != 2:
            fail("per-CPU template contains a non-ABS64 internal pointer")
        place = section_place(value)
        if place < template_offset or place + 8 > template_offset + template_bytes:
            fail("per-CPU internal pointer escapes its generated unit")
        internal_percpu_fixups.append(place - template_offset)
    for instance_offset, delta in zip(
            percpu_instance_offsets[1:], percpu_deltas[1:]):
        for relative in internal_percpu_fixups:
            value = int.from_bytes(
                buffer[instance_offset + relative:instance_offset + relative + 8],
                "little")
            write_unsigned(
                buffer, instance_offset + relative, value + delta, 8,
                "successor per-CPU internal pointer")

    def runtime_symbol(name: str, bytes_count: int | None = None) \
            -> Mapping[str, Any]:
        value = runtime_symbol_by_name.get(name)
        if value is None or (bytes_count is not None and
                             value["bytes"] != bytes_count):
            fail(f"compiled per-CPU ABI symbol is absent or malformed: {name}")
        return value

    def percpu_relative(name: str, bytes_count: int | None = None) -> int:
        value = runtime_symbol(name, bytes_count)
        relative = value["virtual_address"] - template_address
        if relative < 0 or value["bytes"] > template_bytes - relative:
            fail(f"compiled per-CPU ABI symbol escapes its unit: {name}")
        return relative

    cpu_topology_state = {
        "cpu_count": args.cpu_count,
        "masks": {},
        "counts": {},
        "owner": "successor-compiled-linux-state",
        "donor_resource": False,
        "native_fallback": 0,
    }
    for name in (
            "__cpu_online_mask", "__cpu_present_mask",
            "__cpu_possible_mask", "__cpu_active_mask"):
        value = runtime_symbol(name)
        if (value.get("implementation") != "canonical-bpf" or
                value.get("donor_resource") is not False):
            fail(f"compiled CPU topology symbol is not canonical: {name}")
        mask = cpu_topology_mask(args.cpu_count, value["bytes"])
        write_unsigned(
            buffer, value["virtual_offset"], mask, value["bytes"],
            f"successor {name}")
        cpu_topology_state["masks"][name] = {
            "identity": value["id"],
            "address": value["virtual_address"],
            "bytes": value["bytes"],
            "value": mask,
        }
    for name in ("nr_cpu_ids", "__num_online_cpus"):
        value = runtime_symbol(name, 4)
        if (value.get("implementation") != "canonical-bpf" or
                value.get("donor_resource") is not False):
            fail(f"compiled CPU topology count is not canonical: {name}")
        write_unsigned(
            buffer, value["virtual_offset"], args.cpu_count, value["bytes"],
            f"successor {name}")
        cpu_topology_state["counts"][name] = {
            "identity": value["id"],
            "address": value["virtual_address"],
            "bytes": value["bytes"],
            "value": args.cpu_count,
        }

    per_cpu_offset_symbol = runtime_symbol("__per_cpu_offset")
    if per_cpu_offset_symbol["bytes"] != args.cpu_count * 8:
        fail("compiled __per_cpu_offset cardinality differs from CPU roots")
    pcpu_base_symbol = runtime_symbol("pcpu_base_addr", 8)
    write_unsigned(
        buffer, pcpu_base_symbol["virtual_offset"], template_address, 8,
        "successor pcpu_base_addr")
    for cpu, delta in enumerate(percpu_deltas):
        write_unsigned(
            buffer, per_cpu_offset_symbol["virtual_offset"] + cpu * 8,
            delta, 8, "successor __per_cpu_offset")

    this_cpu_off_relative = percpu_relative("this_cpu_off", 8)
    cpu_number_relative = percpu_relative("cpu_number", 4)
    cpu_stack_top_relative = percpu_relative("cpu_current_top_of_stack", 8)
    hardirq_stack_ptr_relative = percpu_relative("hardirq_stack_ptr", 8)
    irq_stack_relative = percpu_relative("irq_stack_backing_store")
    irq_stack_bytes = runtime_symbol("irq_stack_backing_store")["bytes"]
    gdt_relative = percpu_relative("gdt_page", PAGE_BYTES)
    tss_relative = percpu_relative("cpu_tss_rw")
    exception_stack_relative = percpu_relative("exception_stacks")
    current_task_relative = percpu_relative("current_task", 8)
    common_startup = runtime_symbol("common_startup_64")
    if common_startup["implementation"] != "generated-assembly-semantic":
        fail("compiled common_startup_64 is not semantic assembly")
    common_startup_extent = dict(common_startup)
    if not common_startup_extent["bytes"]:
        common_section = layout_by_id.get(common_startup["section_id"])
        if common_section is None:
            fail("compiled common_startup_64 section is absent")
        common_startup_extent["bytes"] = (
            common_section["virtual_offset"] + common_section["bytes"] -
            common_startup["virtual_offset"])
    gdt_limit, gdt_limit_sequence_sha = compiled_gdt_limit(
        buffer, common_startup_extent)
    gdt_bytes = runtime_symbol("gdt_page", PAGE_BYTES)["bytes"]
    tss_bytes = runtime_symbol("cpu_tss_rw")["bytes"]
    exception_stack_bytes = runtime_symbol("exception_stacks")["bytes"]
    if (tss_selector & 7 or tss_selector + 16 > gdt_limit + 1 or
            gdt_limit + 1 > gdt_bytes or
            x86_tss_layout["bytes"] > tss_bytes or
            exception_stack_layout["bytes"] != exception_stack_bytes):
        fail("compiled CPU descriptor geometry differs from successor state")
    required_tss_members = {"sp0", "ist", "io_bitmap_base"}
    if not required_tss_members.issubset(x86_tss_layout["members"]):
        fail("compiled x86_hw_tss DWARF members are incomplete")
    sp0_offset = x86_tss_layout["members"]["sp0"]["offset"]
    ist_offset = x86_tss_layout["members"]["ist"]["offset"]
    ist_count = x86_tss_layout["members"]["ist"]["array_count"]
    io_bitmap_offset = x86_tss_layout["members"]["io_bitmap_base"]["offset"]
    if (ist_count is None or ist_count < 1 or
            sp0_offset + 8 > x86_tss_layout["bytes"] or
            ist_offset + ist_count * 8 > x86_tss_layout["bytes"] or
            io_bitmap_offset + 2 > x86_tss_layout["bytes"]):
        fail("compiled x86_hw_tss DWARF bounds are invalid")
    tss_template_offset = template_offset + tss_relative
    tss_limit = int.from_bytes(
        buffer[tss_template_offset + io_bitmap_offset:
               tss_template_offset + io_bitmap_offset + 2], "little") - 1
    if tss_limit < x86_tss_layout["bytes"] - 1:
        fail("compiled TSS limit excludes the hardware TSS")
    stack_members = [
        name for name in exception_stack_layout["member_order"]
        if name.endswith("_stack") and
        exception_stack_layout["members"][name]["array_count"]]
    active_ist = sorted({value["bits"] & 7 for value in vector_roots
                         if value["bits"] & 7})
    if (not active_ist or active_ist[-1] > ist_count or
            active_ist[-1] > len(stack_members)):
        fail("compiled IDT IST roots exceed compiled exception stacks")
    ist_stack_ranges = {}
    for ist in active_ist:
        member = exception_stack_layout["members"][stack_members[ist - 1]]
        top = member["offset"] + member["array_count"]
        if top > exception_stack_bytes:
            fail("compiled exception stack escapes its per-CPU state")
        ist_stack_ranges[ist] = (member["offset"], top)
    descriptor_lineage = {
        "id": source_component.stable_id(
            "tinyconfig-successor-cpu-descriptor-lineage-v1",
            source_component.sha256_file(vmlinux),
            source_component.sha256_file(dwarfdump),
            common_startup["id"], gdt_limit_sequence_sha,
            lgdt_portal["semantic_descriptor"]["descriptor_identity"],
            ltr_portal["semantic_descriptor"]["descriptor_identity"],
            tss_selector, gdt_limit, tss_limit,
            x86_tss_layout, exception_stack_layout, active_ist),
        "vmlinux_sha256": source_component.sha256_file(vmlinux),
        "dwarfdump_sha256": source_component.sha256_file(dwarfdump),
        "common_startup_identity": common_startup["id"],
        "common_startup_gdtr_sequence_sha256": gdt_limit_sequence_sha,
        "lgdt_koperation_identity":
            lgdt_portal["semantic_descriptor"]["descriptor_identity"],
        "ltr_koperation_identity":
            ltr_portal["semantic_descriptor"]["descriptor_identity"],
        "gdt_limit": gdt_limit, "tss_selector": tss_selector,
        "tss_limit": tss_limit, "x86_hw_tss": x86_tss_layout,
        "exception_stacks": exception_stack_layout,
        "active_ist_indices": active_ist,
        "source": "compiled-tinyconfig-elf-dwarf-koperation-semantics",
        "donor_resource": False, "native_fallback": 0,
    }
    percpu_layout_values = [
        value for value in layout
        if value["load_section_id"] in percpu_template["section_ids"]]
    percpu_instances = []
    for cpu, (instance_offset, instance_address, delta) in enumerate(zip(
            percpu_instance_offsets, percpu_instance_addresses,
            percpu_deltas)):
        cpu_stack_top = (virtual_base + cpu_stacks_offset +
                         (cpu + 1) * args.cpu_stack_bytes)
        if any((instance_offset + value["virtual_offset"] - template_offset) %
               value["alignment"] for value in percpu_layout_values):
            fail("successor per-CPU instance lost compiled section alignment")
        write_unsigned(
            buffer, instance_offset + this_cpu_off_relative, delta, 8,
            "successor this_cpu_off")
        write_unsigned(
            buffer, instance_offset + cpu_number_relative, cpu, 4,
            "successor cpu_number")
        write_unsigned(
            buffer, instance_offset + cpu_stack_top_relative, cpu_stack_top, 8,
            "successor cpu_current_top_of_stack")
        write_unsigned(
            buffer, instance_offset + hardirq_stack_ptr_relative,
            instance_address + irq_stack_relative + irq_stack_bytes, 8,
            "successor hardirq_stack_ptr")
        write_unsigned(
            buffer, instance_offset + tss_relative + sp0_offset,
            cpu_stack_top, 8, "successor TSS ring-zero stack")
        for ist, (_, top) in ist_stack_ranges.items():
            write_unsigned(
                buffer, instance_offset + tss_relative + ist_offset +
                (ist - 1) * 8,
                instance_address + exception_stack_relative + top, 8,
                "successor TSS IST stack")
        descriptor = encode_tss_descriptor(
            instance_address + tss_relative, tss_limit)
        descriptor_offset = instance_offset + gdt_relative + tss_selector
        if buffer[descriptor_offset:descriptor_offset + 16] != b"\0" * 16:
            fail("compiled static GDT TSS slot is not available")
        buffer[descriptor_offset:descriptor_offset + 16] = descriptor
        percpu_instances.append({
            "id": source_component.stable_id(
                "tinyconfig-successor-percpu-instance-v1", cpu,
                instance_address, template_bytes, delta,
                *percpu_template["fragment_ids"]),
            "cpu": cpu, "virtual_offset": instance_offset,
            "virtual_address": instance_address, "bytes": template_bytes,
            "template_virtual_address": template_address,
            "percpu_delta": delta, "gs_base": delta,
            "cpu_number_address": instance_address + cpu_number_relative,
            "current_task_address": instance_address + current_task_relative,
            "cpu_stack_top_address": instance_address + cpu_stack_top_relative,
            "cpu_stack_top": cpu_stack_top,
            "hardirq_stack_pointer_address":
                instance_address + hardirq_stack_ptr_relative,
            "hardirq_stack_top":
                instance_address + irq_stack_relative + irq_stack_bytes,
            "gdt_address": instance_address + gdt_relative,
            "gdt_limit": gdt_limit,
            "tss_address": instance_address + tss_relative,
            "tss_selector": tss_selector,
            "tss_limit": tss_limit,
            "tss_descriptor_sha256": source_component.sha256_bytes(descriptor),
            "tss_sp0": cpu_stack_top,
            "tss_ist": {
                str(ist): instance_address + exception_stack_relative + top
                for ist, (_, top) in ist_stack_ranges.items()},
            "tss_ist_low": {
                str(ist): instance_address + exception_stack_relative + low
                for ist, (low, _) in ist_stack_ranges.items()},
            "descriptor_lineage_id": descriptor_lineage["id"],
            "internal_pointer_fixups": len(internal_percpu_fixups),
            "owner": "successor-typed-percpu-arena",
            "donor_resource": False, "native_fallback": 0,
        })

    # A separate low-address relocation of the exact same executor object is
    # emitted only so a host process can execute the generated mechanism.  It
    # is not referenced by the authoritative high-half successor image.
    probe_base = 0x40000000
    probe_buffer = bytearray()
    probe_segments: list[dict[str, Any]] = []
    probe_layout, probe_symbols, probe_names, probe_relocations = pack_extra_x86(
        executor_object, probe_buffer, probe_segments)
    probe_section_by_name = {}
    with whole_image.ElfImage(
            executor_object, "successor-executor-probe-relocations",
            allow_duplicate_section_names=True) as probe_image:
        for section in probe_image.sections:
            if section["index"] in probe_layout:
                if section["name"] in probe_section_by_name:
                    fail("executor probe relocation section name is ambiguous")
                probe_section_by_name[section["name"]] = section["index"]
    for value in probe_relocations:
        target_relative = probe_symbols.get(
            (value["symbol_table"], value["symbol_index"]))
        target_section_index = probe_section_by_name.get(value["target_section"])
        if target_relative is None or target_section_index is None:
            fail("executor probe relocation has an undefined symbol/section")
        place = probe_layout[target_section_index] + value["offset"]
        x86_apply(
            probe_buffer, place, probe_base + target_relative, value["type"],
            value["addend"] or 0, probe_base, "successor executor probe")
    for value in probe_segments:
        start = value["virtual_offset"]
        end = start + value["bytes"]
        value["virtual_address"] = probe_base + start
        value["sha256"] = source_component.sha256_bytes(
            probe_buffer[start:end])
    probe_entry_points = {
        "root_executor": probe_base + probe_names[
            "__ebpfos_successor_root_executor"],
        "native_portal_trap": probe_base + probe_names[
            "__ebpfos_successor_native_portal_trap"],
        "cpu_bootstrap": probe_base + probe_names[
            "__ebpfos_successor_cpu_bootstrap"],
        "verifier_entry_pointer": probe_base + probe_names[
            "__ebpfos_successor_verifier_entry"],
        "verifier_jobs_pointer": probe_base + probe_names[
            "__ebpfos_successor_verifier_jobs"],
        "verifier_job_count_pointer": probe_base + probe_names[
            "__ebpfos_successor_verifier_job_count"],
    }

    binary_portals = bytearray()
    portal_abis = []
    halt_koperations = []
    for index in range(len(portals_by_index)):
        value = portals_by_index.get(index)
        if value is None:
            fail("successor portal table index is not dense")
        target = virtual_base + value["target_virtual_offset"]
        identities = value["descriptor_identities"]
        tag = int(identities[0].removeprefix("sha256:")[:16], 16)
        abi = target_successor_executor.portal_abi(value)
        portal_abis.append(abi)
        semantic_targets = [0, 0]
        if abi == target_successor_executor.PORTAL_ABI_IRQ_STACK_CALL:
            for slot, name in enumerate(("irq_enter_rcu", "irq_exit_rcu")):
                symbol = runtime_symbol_by_name.get(name)
                if (symbol is None or symbol.get("symbol_type") != 2 or
                        symbol.get("implementation") != "canonical-bpf" or
                        symbol.get("donor_resource") is not False):
                    fail(f"successor IRQ stack semantic target is absent: {name}")
                semantic_targets[slot] = symbol["virtual_address"]
        binary_portals.extend(struct.pack(
            "<QQQQIIII", target, tag, *semantic_targets, index,
            PORTAL_DIRECTIONS[value["direction"]], abi, 0))
        template = (value.get("semantic_descriptor") or {}).get("template")
        if template in {"hlt", "sti; hlt"}:
            symbol = runtime_symbol_by_name.get(value.get("target_symbol"))
            if (value.get("direction") != "bpf-to-native" or
                    value.get("provider_kind") != "verified-koperation-leaf" or
                    value.get("native_fallback") != 0 or
                    abi != target_successor_executor.PORTAL_ABI_DIRECT or
                    symbol is None or
                    symbol.get("implementation") != "verified-koperation" or
                    symbol.get("virtual_address") != target or
                    not isinstance(symbol.get("bytes"), int) or
                    symbol["bytes"] < 2):
                fail("successor halt portal is not one verified KOperation")
            halt_koperations.append({
                "portal_index": index,
                "portal_identity": value["id"],
                "descriptor_identity": identities[0],
                "template": template,
                "virtual_address": target,
                "bytes": symbol["bytes"],
                "symbol": symbol["name"],
                "implementation": "verified-koperation",
                "donor_resource": False,
                "native_fallback": 0,
            })
    if len(halt_koperations) < 1:
        fail("successor compiled closure has no verified halt KOperation")
    portal_table_offset = append_segment(
        buffer, segments, "successor-portal-table", bytes(binary_portals), "r",
        "successor-root-graph")

    authority_tag = int(
        target_successor_verifier.RUNTIME_AUTHORITY_PROFILE.removeprefix(
            "sha256:")[:16], 16)
    verifier_jobs = []
    binary_verifier_jobs = bytearray()
    for value in layout:
        if value["origin"] != "canonical-bpf" or value["permissions"] != "rx":
            continue
        job = {
            "id": source_component.stable_id(
                "tinyconfig-successor-verifier-job-v1",
                value["load_section_id"], value["virtual_offset"],
                value["bytes"], len(portal_table),
                executor["inputs"]["stack_frame_bytes"],
                executor["inputs"]["max_call_depth"],
                executor["inputs"]["max_steps"], authority_tag),
            "section_id": value["load_section_id"],
            "section": value["section"],
            "program": virtual_base + value["virtual_offset"],
            "program_bytes": value["bytes"],
            "portal_count": len(portal_table),
            "stack_bytes": executor["inputs"]["stack_frame_bytes"],
            "max_steps": executor["inputs"]["max_steps"],
            "max_call_depth": executor["inputs"]["max_call_depth"],
            "runtime_authority_profile":
                target_successor_verifier.RUNTIME_AUTHORITY_PROFILE,
            "percpu_template_start": template_address,
            "percpu_bytes": template_bytes,
            "donor_resource": False, "native_fallback": 0,
        }
        verifier_jobs.append(job)
        binary_verifier_jobs.extend(struct.pack(
            "<QQQQQIIQQQ", job["program"], job["program_bytes"],
            job["portal_count"], job["stack_bytes"], job["max_steps"],
            job["max_call_depth"], 0, authority_tag,
            template_address, template_bytes))
    replacement_job = {
        "id": source_component.stable_id(
            "tinyconfig-successor-verifier-job-v1",
            replacement_component["id"], replacement_offset,
            len(replacement_raw), len(portal_table),
            executor["inputs"]["stack_frame_bytes"],
            executor["inputs"]["max_call_depth"],
            executor["inputs"]["max_steps"], authority_tag),
        "section_id": replacement_component["id"],
        "section": ".text.ebpfos.replacement",
        "program": replacement_component["replacement_address"],
        "program_bytes": len(replacement_raw),
        "portal_count": len(portal_table),
        "stack_bytes": executor["inputs"]["stack_frame_bytes"],
        "max_steps": executor["inputs"]["max_steps"],
        "max_call_depth": executor["inputs"]["max_call_depth"],
        "runtime_authority_profile":
            target_successor_verifier.RUNTIME_AUTHORITY_PROFILE,
        "percpu_template_start": template_address,
        "percpu_bytes": template_bytes,
        "donor_resource": False, "native_fallback": 0,
    }
    verifier_jobs.append(replacement_job)
    binary_verifier_jobs.extend(struct.pack(
        "<QQQQQIIQQQ", replacement_job["program"],
        replacement_job["program_bytes"], replacement_job["portal_count"],
        replacement_job["stack_bytes"], replacement_job["max_steps"],
        replacement_job["max_call_depth"], 0, authority_tag,
        template_address, template_bytes))
    if len(verifier_jobs) != verifier["counts"]["executable_sections"] + 1:
        fail("successor verifier job table differs from verified sections")
    verifier_job_offset = append_segment(
        buffer, segments, "successor-verifier-jobs",
        bytes(binary_verifier_jobs), "r", "successor-verifier-state")

    context_header_bytes = 288
    context_bytes = (context_header_bytes +
                     executor["inputs"]["max_call_depth"] * 48)
    context_offset = append_segment(
        buffer, segments, "successor-executor-context",
        b"\0" * (args.cpu_count * executor_lanes * context_bytes), "rw",
        "successor-executor-state")
    allocator_metadata_offset = align_up(len(buffer), PAGE_BYTES)
    allocator_arena_offset = allocator_metadata_offset + PAGE_BYTES
    allocator_raw, allocator_state = allocator_metadata(
        virtual_base + allocator_arena_offset,
        physical_base + allocator_arena_offset, args.free_page_bytes)
    actual_allocator_metadata_offset = append_segment(
        buffer, segments, "successor-allocator-metadata", allocator_raw, "rw",
        "successor-page-allocator-state")
    actual_allocator_arena_offset = append_segment(
        buffer, segments, "successor-free-page-arena",
        b"\0" * args.free_page_bytes, "rw",
        "successor-free-page-arena")
    publication_state_offset = append_segment(
        buffer, segments, "successor-root-publication-state",
        b"\0" * PUBLICATION_STATE_BYTES, "rw",
        "successor-root-graph-state")
    app_state_offset = append_segment(
        buffer, segments, "successor-application-migration-state",
        b"\0" * APP_STATE_BYTES, "rw",
        "successor-application-state")
    if (actual_allocator_metadata_offset != allocator_metadata_offset or
            actual_allocator_arena_offset != allocator_arena_offset):
        fail("successor allocator arena layout changed during materialization")

    idt_offset = idt_lineage["idt_virtual_address"] - virtual_base
    if idt_offset & (PAGE_BYTES - 1):
        fail("compiled successor IDT is not page aligned")
    permission_overrides = {idt_offset: "r"}
    layout_resource_count = 0
    for value in layout:
        start = value["virtual_offset"]
        end = start + value["bytes"]
        if start <= idt_offset and idt_offset + PAGE_BYTES <= end:
            layout_resource_count += (int(start < idt_offset) + 1 +
                                      int(idt_offset + PAGE_BYTES < end))
        else:
            layout_resource_count += 1
    nonbase_segment_count = sum(
        not value["name"].startswith("successor-base-") for value in segments)
    primary_resource_count = (layout_resource_count + nonbase_segment_count +
                              2)  # page-table arena and resource table
    # Each owned range has an authority-preserving direct-map view of the same
    # physical backing.  It has identical rights and never creates W+X.
    planned_resource_count = primary_resource_count * 2
    resource_table_bytes = planned_resource_count * 40
    page_table_pages = 1
    for _ in range(16):
        page_table_offset = align_up(len(buffer), PAGE_BYTES)
        resource_table_offset = align_up(
            page_table_offset + page_table_pages * PAGE_BYTES, PAGE_BYTES)
        planned_segments = [*segments, {
            "name": "successor-page-tables",
            "virtual_offset": page_table_offset,
            "bytes": page_table_pages * PAGE_BYTES,
            "permissions": "rw",
        }, {
            "name": "successor-resource-table",
            "virtual_offset": resource_table_offset,
            "bytes": resource_table_bytes,
            "permissions": "r",
        }]
        planned_direct_aliases = successor_direct_map_aliases(
            planned_segments, virtual_base, physical_base,
            permission_overrides, handoff_aliases)
        required_pages = page_table_page_count(
            planned_segments, virtual_base, permission_overrides,
            planned_direct_aliases)
        if required_pages == page_table_pages:
            break
        page_table_pages = required_pages
    else:
        fail("successor page-table arena geometry did not converge")
    actual_page_table_offset = append_segment(
        buffer, segments, "successor-page-tables",
        b"\0" * (page_table_pages * PAGE_BYTES), "rw",
        "successor-page-table-allocator")
    actual_resource_table_offset = append_segment(
        buffer, segments, "successor-resource-table",
        b"\0" * resource_table_bytes, "r",
        "successor-resource-authority")
    if (actual_page_table_offset != page_table_offset or
            actual_resource_table_offset != resource_table_offset):
        fail("successor physical layout changed after page-table planning")
    authority_resources = []

    def add_resource(name: str, offset: int, bytes_count: int,
                     permissions: str, kind: int, owner: str,
                     virtual_address: int | None = None,
                     host_address: int | None = None) -> None:
        if virtual_address is None:
            virtual_address = virtual_base + offset
        if host_address is None:
            host_address = virtual_base + offset
        authority_resources.append({
            "id": source_component.stable_id(
                "tinyconfig-successor-authority-resource-v2", name, offset,
                virtual_address, host_address, bytes_count, permissions,
                kind, owner),
            "name": name, "virtual_offset": offset,
            "virtual_address": virtual_address,
            "host_address": host_address, "bytes": bytes_count,
            "permissions": permissions, "rights": PERMISSION_RIGHTS[permissions],
            "kind": kind, "epoch": 1, "owner": owner,
            "donor_resource": False,
        })

    for value in layout:
        if value["permissions"] == "rx":
            kind = 1 if value["origin"] == "canonical-bpf" else 2
        elif value["section"] == ".init.stack":
            kind = 4
        else:
            kind = 3
        start = value["virtual_offset"]
        end = start + value["bytes"]
        pieces = [(start, value["bytes"], value["permissions"], "")]
        if start <= idt_offset and idt_offset + PAGE_BYTES <= end:
            pieces = []
            if start < idt_offset:
                pieces.append((start, idt_offset - start,
                               value["permissions"], ":before-idt"))
            pieces.append((idt_offset, PAGE_BYTES, "r", ":immutable-idt"))
            if idt_offset + PAGE_BYTES < end:
                pieces.append((idt_offset + PAGE_BYTES,
                               end - idt_offset - PAGE_BYTES,
                               value["permissions"], ":after-idt"))
        for piece_offset, piece_bytes, permissions, suffix in pieces:
            add_resource(
                "base:" + value["id"] + suffix, piece_offset, piece_bytes,
                permissions, kind, value["owner"])
    for value in segments:
        name = value["name"]
        if name.startswith("successor-base-"):
            continue
        if (name in {"successor-bpf-portals",
                     "successor-canonical-replacement-b"} or
                (name.startswith("successor-verifier:") and
                 value["permissions"] == "rx")):
            kind = 1
        elif (name == "successor-x86-portals" or
              (name.startswith("successor-executor:") and
               value["permissions"] == "rx")):
            kind = 2
        elif name in {"successor-executor-bpf-stack", "successor-cpu-stacks"}:
            kind = 4
        elif name == "successor-portal-table":
            kind = 5
        elif name == "successor-executor-context":
            kind = 6
        elif name == "successor-page-tables":
            kind = 7
        elif name == "successor-allocator-metadata":
            kind = 8
        elif name == "successor-free-page-arena":
            kind = 9
        elif name == "successor-root-publication-state":
            kind = 10
        else:
            kind = 3
        add_resource(
            name, value["virtual_offset"], value["bytes"],
            value["permissions"], kind, value["owner"])
    primary_authority_resources = list(authority_resources)
    for value in primary_authority_resources:
        add_resource(
            "direct-map:" + value["name"], value["virtual_offset"],
            value["bytes"], value["permissions"], value["kind"],
            value["owner"],
            HANDOFF_DIRECT_MAP_BASE + physical_base + value["virtual_offset"],
            value["virtual_address"])
    resource_count = len(authority_resources)
    if resource_count != planned_resource_count:
        fail("successor resource table cardinality is unstable")
    authority_resources.sort(key=lambda value: value["virtual_address"])
    for previous, current in zip(authority_resources, authority_resources[1:]):
        if previous["virtual_address"] + previous["bytes"] > \
                current["virtual_address"]:
            fail("successor authority resources overlap")
    probe_state_symbol = runtime_symbol_by_name.get("init_task")
    if (probe_state_symbol is None or
            probe_state_symbol.get("implementation") != "canonical-bpf"):
        fail("successor component probe state symbol is absent")
    probe_store_address = (probe_state_symbol["virtual_address"] +
                           component_probe["store_offset"])
    probe_store_resources = [
        (index, value) for index, value in enumerate(authority_resources)
        if (value["rights"] & PERMISSION_RIGHTS["rw"] ==
            PERMISSION_RIGHTS["rw"] and value["kind"] == 3 and
            value["virtual_address"] <= probe_store_address and
            component_probe["store_bytes"] <= value["bytes"] -
            (probe_store_address - value["virtual_address"]))]
    if len(probe_store_resources) != 1:
        fail("successor component probe store authority is not unique")
    probe_store_resource_index, probe_store_resource = \
        probe_store_resources[0]
    component_probe.update({
        "store_address": probe_store_address,
        "store_resource_index": probe_store_resource_index,
        "store_resource_identity": probe_store_resource["id"],
        "store_resource_kind": probe_store_resource["kind"],
        "store_resource_owner": probe_store_resource["owner"],
    })
    component_probe["id"] = source_component.stable_id(
        "tinyconfig-successor-component-state-probe-v2",
        cpu_entry_component["id"], component_probe)
    binary_resources = bytearray()
    for value in authority_resources:
        binary_resources.extend(struct.pack(
            "<QQQQII", value["virtual_address"], value["bytes"],
            value["host_address"], 1,
            value["rights"], value["kind"]))
    buffer[resource_table_offset:resource_table_offset + resource_table_bytes] = \
        binary_resources

    executor_contexts = []
    executor_stacks = []
    portal_contexts = []
    portal_stacks = []
    transaction_contexts = []
    transaction_stacks = []
    for lane in range(executor_lanes):
      for cpu in range(args.cpu_count):
        slot = lane * args.cpu_count + cpu
        context_address = virtual_base + context_offset + slot * context_bytes
        stack_address = virtual_base + executor_stack_offset + slot * stack_bytes
        context_header = struct.pack(
            "<9Q2I26Q",
            virtual_base + resource_table_offset,
            virtual_base + portal_table_offset,
            resource_count, len(portal_table), 1, authority_tag,
            stack_address, stack_bytes,
            executor["inputs"]["max_steps"], 0, 0,
            template_address, percpu_instance_addresses[cpu],
            template_bytes, percpu_deltas[cpu],
            percpu_instances[cpu]["gdt_address"],
            percpu_instances[cpu]["tss_address"], gdt_limit, tss_selector,
            0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0,
            0, 0, 0, 0)
        if len(context_header) != context_header_bytes:
            fail("successor executor context ABI size changed")
        destination = context_offset + slot * context_bytes
        buffer[destination:destination + len(context_header)] = context_header
        if lane == 0:
            executor_contexts.append(context_address)
            executor_stacks.append(stack_address)
        elif lane == 1:
            portal_contexts.append(context_address)
            portal_stacks.append(stack_address)
        else:
            transaction_contexts.append(context_address)
            transaction_stacks.append(stack_address)
    executor_context_pointer = executor_names.get(
        "__ebpfos_successor_context_pointer")
    executor_ud_fallback_pointer = executor_names.get(
        "__ebpfos_successor_ud_fallback_pointer")
    executor_cpu_entry_target = executor_names.get(
        "__ebpfos_successor_cpu_entry_target")
    executor_cpu_contexts = executor_names.get(
        "__ebpfos_successor_cpu_contexts")
    executor_cpu_portal_contexts = executor_names.get(
        "__ebpfos_successor_cpu_portal_contexts")
    executor_cpu_transaction_contexts = executor_names.get(
        "__ebpfos_successor_cpu_transaction_contexts")
    executor_cpu_stack_lows = executor_names.get(
        "__ebpfos_successor_cpu_stack_lows")
    executor_cpu_stack_highs = executor_names.get(
        "__ebpfos_successor_cpu_stack_highs")
    executor_cpu_ist_stack_lows = executor_names.get(
        "__ebpfos_successor_cpu_ist_stack_lows")
    executor_cpu_ist_stack_highs = executor_names.get(
        "__ebpfos_successor_cpu_ist_stack_highs")
    executor_verifier_entry = executor_names.get(
        "__ebpfos_successor_verifier_entry")
    executor_verifier_jobs = executor_names.get(
        "__ebpfos_successor_verifier_jobs")
    executor_verifier_job_count = executor_names.get(
        "__ebpfos_successor_verifier_job_count")
    executor_component_probe_fuel = executor_names.get(
        "__ebpfos_successor_component_probe_fuel")
    executor_component_probe_portal = executor_names.get(
        "__ebpfos_successor_component_probe_portal")
    executor_component_probe_descriptor = executor_names.get(
        "__ebpfos_successor_component_probe_descriptor_identity_low")
    executor_component_probe_idle_portal = executor_names.get(
        "__ebpfos_successor_component_probe_idle_portal")
    executor_component_probe_idle_descriptor = executor_names.get(
        "__ebpfos_successor_component_probe_idle_descriptor_identity_low")
    executor_component_probe_store_address = executor_names.get(
        "__ebpfos_successor_component_probe_store_address")
    executor_component_probe_store_resource = executor_names.get(
        "__ebpfos_successor_component_probe_store_resource_index")
    executor_component_probe_store_bytes = executor_names.get(
        "__ebpfos_successor_component_probe_store_bytes")
    executor_component_probe_store_or_mask = executor_names.get(
        "__ebpfos_successor_component_probe_store_or_mask")
    executor_transaction_state = executor_names.get(
        "__ebpfos_successor_transaction_state_pointer")
    executor_transaction_source_target = executor_names.get(
        "__ebpfos_successor_transaction_source_target")
    executor_transaction_replacement_target = executor_names.get(
        "__ebpfos_successor_transaction_replacement_target")
    executor_transaction_source_digest = executor_names.get(
        "__ebpfos_successor_transaction_source_digest")
    executor_transaction_replacement_digest = executor_names.get(
        "__ebpfos_successor_transaction_replacement_digest")
    executor_application_state = executor_names.get(
        "__ebpfos_successor_application_state_pointer")
    executor_application_kernel_gs = executor_names.get(
        "__ebpfos_successor_application_kernel_gs_base")
    executor_task_pid_address = executor_names.get(
        "__ebpfos_successor_task_pid_address")
    executor_task_tgid_address = executor_names.get(
        "__ebpfos_successor_task_tgid_address")
    executor_pid_number_address = executor_names.get(
        "__ebpfos_successor_pid_number_address")
    if (executor_context_pointer is None or
            executor_ud_fallback_pointer is None or
            executor_cpu_entry_target is None or executor_cpu_contexts is None or
            executor_cpu_portal_contexts is None or
            executor_cpu_transaction_contexts is None or
            executor_cpu_stack_lows is None or
            executor_cpu_stack_highs is None or
            executor_cpu_ist_stack_lows is None or
            executor_cpu_ist_stack_highs is None or
            executor_verifier_entry is None or
            executor_verifier_jobs is None or
            executor_verifier_job_count is None or
            executor_component_probe_fuel is None or
            executor_component_probe_portal is None or
            executor_component_probe_descriptor is None or
            executor_component_probe_idle_portal is None or
            executor_component_probe_idle_descriptor is None or
            executor_component_probe_store_address is None or
            executor_component_probe_store_resource is None or
            executor_component_probe_store_bytes is None or
            executor_component_probe_store_or_mask is None or
            executor_transaction_state is None or
            executor_transaction_source_target is None or
            executor_transaction_replacement_target is None or
            executor_transaction_source_digest is None or
            executor_transaction_replacement_digest is None or
            executor_application_state is None or
            executor_application_kernel_gs is None or
            executor_task_pid_address is None or
            executor_task_tgid_address is None or
            executor_pid_number_address is None or
            executor_publication_cpu_flags is None or
            cpu_entry_component is None):
        fail("successor executor root pointer symbols are absent")
    write_unsigned(
        buffer, executor_context_pointer, executor_contexts[0], 8,
        "successor executor context pointer")
    write_unsigned(
        buffer, executor_ud_fallback_pointer,
        vector_roots[6]["canonical_target"], 8,
        "successor invalid-op canonical fallback pointer")
    write_unsigned(
        buffer, executor_cpu_entry_target,
        cpu_entry_component["virtual_address"], 8,
        "successor canonical CPU entry target pointer")
    write_unsigned(
        buffer, executor_verifier_entry,
        virtual_base + verifier_symbols["__ebpfos_successor_verify_program"],
        8, "successor verifier component entry pointer")
    write_unsigned(
        buffer, executor_verifier_jobs,
        virtual_base + verifier_job_offset, 8,
        "successor verifier job table pointer")
    write_unsigned(
        buffer, executor_verifier_job_count, len(verifier_jobs), 8,
        "successor verifier job count")
    write_unsigned(
        buffer, executor_component_probe_fuel, component_probe["fuel"], 8,
        "successor generated component probe fuel")
    write_unsigned(
        buffer, executor_component_probe_portal,
        component_probe["portal_index"], 8,
        "successor generated component probe portal")
    write_unsigned(
        buffer, executor_component_probe_descriptor,
        component_probe["descriptor_identity_low"], 8,
        "successor generated component probe descriptor identity")
    write_unsigned(
        buffer, executor_component_probe_idle_portal,
        component_probe["idle_portal_index"], 8,
        "successor generated component idle portal")
    write_unsigned(
        buffer, executor_component_probe_idle_descriptor,
        component_probe["idle_descriptor_identity_low"], 8,
        "successor generated component idle descriptor identity")
    write_unsigned(
        buffer, executor_component_probe_store_address,
        component_probe["store_address"], 8,
        "successor generated component probe store address")
    write_unsigned(
        buffer, executor_component_probe_store_resource,
        component_probe["store_resource_index"], 8,
        "successor generated component probe store resource")
    write_unsigned(
        buffer, executor_component_probe_store_bytes,
        component_probe["store_bytes"], 8,
        "successor generated component probe store width")
    write_unsigned(
        buffer, executor_component_probe_store_or_mask,
        component_probe["store_or_mask"], 8,
        "successor generated component probe store transform")
    replacement_transaction_state = (virtual_base + publication_state_offset +
                                     PUBLICATION_TRANSACTION_BYTES)
    if (PUBLICATION_TRANSACTION_BYTES +
            REPLACEMENT_TRANSACTION_STATE_BYTES > PUBLICATION_STATE_BYTES):
        fail("successor replacement transaction state escapes root graph")
    write_unsigned(
        buffer, executor_transaction_state, replacement_transaction_state, 8,
        "successor replacement transaction state pointer")
    write_unsigned(
        buffer, executor_application_state, virtual_base + app_state_offset, 8,
        "successor application migration state pointer")
    write_unsigned(
        buffer, executor_application_kernel_gs, percpu_deltas[0], 8,
        "successor application kernel GS base")
    write_unsigned(
        buffer, executor_transaction_source_target,
        replacement_component["source_address"], 8,
        "successor replacement source target")
    write_unsigned(
        buffer, executor_transaction_replacement_target,
        replacement_component["replacement_address"], 8,
        "successor replacement target")
    for digest_pointer, digest_value, description in (
            (executor_transaction_source_digest,
             replacement_component["source_digest"],
             "successor replacement source digest"),
            (executor_transaction_replacement_digest,
             replacement_component["replacement_digest"],
             "successor replacement target digest")):
        raw_digest = bytes.fromhex(digest_value.removeprefix("sha256:"))
        for index in range(4):
            write_unsigned(
                buffer, digest_pointer + index * 8,
                int.from_bytes(raw_digest[index * 8:(index + 1) * 8],
                               "little"), 8, description)
    publication_cpu_flags_bytes = args.cpu_count * 8
    if any(buffer[executor_publication_cpu_flags:
                  executor_publication_cpu_flags +
                  publication_cpu_flags_bytes]):
        fail("successor publication CPU flags are not initially empty")
    publication_cpu_flags = virtual_base + executor_publication_cpu_flags
    for cpu in range(args.cpu_count):
        write_unsigned(
            buffer, executor_cpu_contexts + cpu * 8,
            executor_contexts[cpu], 8,
            "successor per-CPU executor context pointer")
        write_unsigned(
            buffer, executor_cpu_portal_contexts + cpu * 8,
            portal_contexts[cpu], 8,
            "successor per-CPU portal context pointer")
        write_unsigned(
            buffer, executor_cpu_transaction_contexts + cpu * 8,
            transaction_contexts[cpu], 8,
            "successor per-CPU transaction context pointer")
        write_unsigned(
            buffer, executor_cpu_stack_lows + cpu * 8,
            virtual_base + cpu_stacks_offset + cpu * args.cpu_stack_bytes, 8,
            "successor per-CPU hardware stack low")
        write_unsigned(
            buffer, executor_cpu_stack_highs + cpu * 8,
            virtual_base + cpu_stacks_offset +
            (cpu + 1) * args.cpu_stack_bytes, 8,
            "successor per-CPU hardware stack high")
        for ist in range(1, 8):
            low = percpu_instances[cpu]["tss_ist_low"].get(str(ist), 0)
            high = percpu_instances[cpu]["tss_ist"].get(str(ist), 0)
            if bool(low) != bool(high) or (low and low >= high):
                fail("successor per-CPU IST stack range is invalid")
            slot = (cpu * 7 + ist - 1) * 8
            write_unsigned(
                buffer, executor_cpu_ist_stack_lows + slot, low, 8,
                "successor per-CPU IST stack low")
            write_unsigned(
                buffer, executor_cpu_ist_stack_highs + slot, high, 8,
                "successor per-CPU IST stack high")

    direct_map_aliases = successor_direct_map_aliases(
        segments, virtual_base, physical_base, permission_overrides,
        handoff_aliases)
    page_table_raw, page_mappings, successor_cr3 = instantiate_page_tables(
        segments, virtual_base, physical_base, page_table_offset,
        page_table_pages * PAGE_BYTES, permission_overrides,
        direct_map_aliases)
    buffer[page_table_offset:page_table_offset + len(page_table_raw)] = \
        page_table_raw

    # Bind the actual compiled Linux boot task/MM state to the generated
    # successor address space.  These are not parallel test structs: their
    # offsets come from this vmlinux's DWARF and their initial pointer values
    # come from the fully relocated canonical state image.
    init_task = runtime_symbol("init_task")
    init_mm = runtime_symbol("init_mm")
    init_top_pgt = runtime_symbol("init_top_pgt", PAGE_BYTES)
    init_files = runtime_symbol("init_files")
    init_struct_pid = runtime_symbol("init_struct_pid")
    if (init_task["implementation"] != "canonical-bpf" or
            init_task["bytes"] != task_struct_layout["bytes"] or
            init_mm["implementation"] != "canonical-bpf" or
            init_mm["bytes"] < mm_struct_layout["bytes"] or
            init_files["implementation"] != "canonical-bpf" or
            init_struct_pid["implementation"] != "canonical-bpf" or
            init_top_pgt["implementation"] !=
            "generated-assembly-semantic"):
        fail("compiled boot task/MM symbols are not successor-owned state")
    init_stack_instances = [
        value for value in linker_instances
        if value.get("symbol") == "init_stack" and
        value.get("resolution", {}).get("kind") ==
        "successor-typed-resource-boundary"]
    if len(init_stack_instances) != 1:
        fail("compiled init_stack typed resource boundary is ambiguous")
    init_stack_instance = init_stack_instances[0]
    init_stack_address = linker_by_id.get(init_stack_instance["id"])
    if init_stack_address is None:
        fail("compiled init_stack typed resource has no successor address")

    def state_pointer(symbol: Mapping[str, Any], member_offset: int,
                      what: str) -> int:
        offset = symbol["virtual_offset"] + member_offset
        if offset < 0 or 8 > len(buffer) - offset:
            fail(f"{what} escapes compiled successor state")
        return int.from_bytes(buffer[offset:offset + 8], "little")

    stack_pointer = state_pointer(
        init_task, task_struct_layout["members"]["stack"]["offset"],
        "compiled init_task.stack")
    task_mm_pointer = state_pointer(
        init_task, task_struct_layout["members"]["mm"]["offset"],
        "compiled init_task.mm")
    active_mm_pointer = state_pointer(
        init_task, task_struct_layout["members"]["active_mm"]["offset"],
        "compiled init_task.active_mm")
    initial_pgd_pointer = state_pointer(
        init_mm, mm_pgd_layout["offset"], "compiled init_mm.pgd")
    current_task_pointers = [
        state_pointer(
            {"virtual_offset": value["current_task_address"] - virtual_base},
            0, f"compiled CPU {value['cpu']} current_task")
        for value in percpu_instances]
    if (stack_pointer != init_stack_address or task_mm_pointer != 0 or
            active_mm_pointer != init_mm["virtual_address"] or
            initial_pgd_pointer != init_top_pgt["virtual_address"] or
            current_task_pointers !=
            [init_task["virtual_address"]] * args.cpu_count):
        fail("compiled boot task/MM relocation state differs from Linux ABI")

    def owning_resource(address: int, bytes_count: int, kind: int) \
            -> Mapping[str, Any]:
        values = [
            value for value in authority_resources
            if value["kind"] == kind and value["rights"] == 3 and
            value["virtual_address"] <= address and
            bytes_count <= value["bytes"] -
            (address - value["virtual_address"])]
        if len(values) != 1:
            fail("compiled boot state lacks exact successor typed ownership")
        return values[0]

    task_resource = owning_resource(
        init_task["virtual_address"], init_task["bytes"], 3)
    mm_resource = owning_resource(
        init_mm["virtual_address"], init_mm["bytes"], 3)
    stack_resources = [
        value for value in authority_resources
        if value["kind"] == 4 and value["rights"] == 3 and
        value["virtual_address"] == init_stack_address]
    if len(stack_resources) != 1:
        fail("compiled init_stack lacks one successor stack resource")
    stack_resource = stack_resources[0]
    page_table_resource = owning_resource(
        virtual_base + page_table_offset, page_table_pages * PAGE_BYTES, 7)
    successor_pgd_pointer = virtual_base + page_table_offset
    write_unsigned(
        buffer, init_mm["virtual_offset"] + mm_pgd_layout["offset"],
        successor_pgd_pointer, 8,
        "successor-generated init_mm.pgd root")
    if state_pointer(init_mm, mm_pgd_layout["offset"],
                     "successor init_mm.pgd") != successor_pgd_pointer:
        fail("successor init_mm page-table binding was not materialized")

    stdio_file = runtime_symbol("__ebpfos_successor_stdio_file", PAGE_BYTES)
    stdio_fops = runtime_symbol("__ebpfos_successor_stdio_fops", PAGE_BYTES)
    stdio_inode = runtime_symbol("__ebpfos_successor_stdio_inode", PAGE_BYTES)
    early_console = runtime_symbol(
        "__ebpfos_successor_early_console", PAGE_BYTES)
    earlycon_device = runtime_symbol(
        "__ebpfos_successor_earlycon_device", PAGE_BYTES)
    console_write = runtime_symbol(
        "__ebpfos_successor_linux_console_file_write")
    early_console_write = runtime_symbol("early_serial8250_write")
    if any(value["implementation"] != "canonical-bpf" for value in (
            stdio_file, stdio_fops, stdio_inode, early_console,
            earlycon_device, console_write, early_console_write)):
        fail("successor stdio component graph is not canonical BPF")

    def member_write(symbol: Mapping[str, Any], layout_name: str,
                     value: int, bytes_count: int, what: str) -> None:
        layout_value = stdio_layout[layout_name]
        if (layout_value["structure_bytes"] > symbol["bytes"] or
                layout_value["offset"] + bytes_count > symbol["bytes"]):
            fail(f"{what} escapes its successor typed object")
        write_unsigned(buffer, symbol["virtual_offset"] +
                       layout_value["offset"], value, bytes_count, what)

    # Standard Linux fd lookup and vfs_write remain canonical components.
    # Only object instantiation and the signature adapter are generated here.
    member_write(stdio_file, "file_f_mode",
                 (1 << 1) | (1 << 18) | (1 << 21), 4,
                 "successor stdio file mode")
    member_write(stdio_file, "file_f_op", stdio_fops["virtual_address"], 8,
                 "successor stdio file operations")
    member_write(stdio_file, "file_f_inode",
                 stdio_inode["virtual_address"], 8,
                 "successor stdio inode")
    member_write(stdio_fops, "fops_write",
                 console_write["virtual_address"], 8,
                 "successor stdio canonical write component")
    member_write(stdio_inode, "inode_i_mode", 0x2000, 2,
                 "successor stdio character inode mode")
    member_write(early_console, "console_data",
                 earlycon_device["virtual_address"], 8,
                 "successor early console device")
    port_address = (earlycon_device["virtual_address"] +
                    stdio_layout["earlycon_port"]["offset"])
    def port_member_write(layout_name: str, value: int, bytes_count: int,
                          what: str) -> None:
        member = stdio_layout[layout_name]
        offset = stdio_layout["earlycon_port"]["offset"] + member["offset"]
        if offset + bytes_count > earlycon_device["bytes"]:
            fail(f"{what} escapes successor earlycon device")
        write_unsigned(buffer, earlycon_device["virtual_offset"] + offset,
                       value, bytes_count, what)

    port_member_write("uart_iobase", 0x3f8, 8,
                      "successor UART PIO base")
    port_member_write("uart_regshift", 0, 1,
                      "successor UART register shift")
    port_member_write("uart_iotype", 0, 4,
                      "successor UART PIO type")
    if port_address != (earlycon_device["virtual_address"] +
                        stdio_layout["earlycon_port"]["offset"]):
        fail("successor early console port address differs")
    fd_array_offset = files_struct_layout["members"]["fd_array"]["offset"]
    if files_struct_layout["members"]["fd_array"]["array_count"] < 2:
        fail("compiled init_files lacks stdout descriptor capacity")
    write_unsigned(buffer, init_files["virtual_offset"] + fd_array_offset + 8,
                   stdio_file["virtual_address"], 8,
                   "successor stdout file descriptor")

    pid_number_address = (init_struct_pid["virtual_address"] +
                          stdio_layout["pid_numbers"]["offset"] +
                          stdio_layout["upid_nr"]["offset"])
    task_pid_address = (init_task["virtual_address"] +
                        task_struct_layout["members"]["pid"]["offset"])
    task_tgid_address = (init_task["virtual_address"] +
                         task_struct_layout["members"]["tgid"]["offset"])
    for pointer, address, what in (
            (executor_task_pid_address, task_pid_address,
             "successor task PID migration target"),
            (executor_task_tgid_address, task_tgid_address,
             "successor task TGID migration target"),
            (executor_pid_number_address, pid_number_address,
             "successor struct pid migration target")):
        write_unsigned(buffer, pointer, address, 8, what)
    boot_state = {
        "id": source_component.stable_id(
            "tinyconfig-successor-boot-task-mm-state-v1",
            process_layout_lineage["id"], init_task["id"], init_mm["id"],
            init_stack_instance["id"], init_top_pgt["id"],
            successor_pgd_pointer, successor_cr3,
            *current_task_pointers),
        "layout_lineage_id": process_layout_lineage["id"],
        "task": {
            "symbol": "init_task", "identity": init_task["id"],
            "address": init_task["virtual_address"],
            "bytes": init_task["bytes"],
            "implementation": init_task["implementation"],
            "resource_identity": task_resource["id"],
        },
        "mm": {
            "symbol": "init_mm", "identity": init_mm["id"],
            "address": init_mm["virtual_address"],
            "symbol_bytes": init_mm["bytes"],
            "type_bytes": mm_struct_layout["bytes"],
            "implementation": init_mm["implementation"],
            "resource_identity": mm_resource["id"],
            "pgd_member_offset": mm_pgd_layout["offset"],
            "compiled_initial_pgd": initial_pgd_pointer,
            "compiled_initial_pgd_identity": init_top_pgt["id"],
            "successor_pgd": successor_pgd_pointer,
            "cr3": successor_cr3,
            "page_table_resource_identity": page_table_resource["id"],
        },
        "stack": {
            "symbol": "init_stack",
            "identity": init_stack_instance["id"],
            "address": init_stack_address,
            "bytes": stack_resource["bytes"],
            "resource_identity": stack_resource["id"],
        },
        "compiled_task_mm": task_mm_pointer,
        "compiled_task_active_mm": active_mm_pointer,
        "stdio": {
            "file": stdio_file["virtual_address"],
            "file_operations": stdio_fops["virtual_address"],
            "inode": stdio_inode["virtual_address"],
            "write_component": console_write["virtual_address"],
            "write_component_identity": console_write["id"],
            "early_console_component": early_console_write["virtual_address"],
            "early_console_component_identity": early_console_write["id"],
            "early_console": early_console["virtual_address"],
            "earlycon_device": earlycon_device["virtual_address"],
            "uart_port": port_address,
            "uart_iobase": 0x3f8,
            "stdout_fd": 1,
            "owner": "successor-typed-stdio-object-graph",
            "donor_resource": False,
            "native_fallback": 0,
        },
        "pid_migration": {
            "task_pid": task_pid_address,
            "task_tgid": task_tgid_address,
            "pid_number": pid_number_address,
            "source": "successor-application-state.donor_pid_tgid",
            "owner": "generated-handoff-state-instantiation",
            "donor_resource": False,
            "native_fallback": 0,
        },
        "current_task_addresses": [
            value["current_task_address"] for value in percpu_instances],
        "current_task_pointers": current_task_pointers,
        "cpu_count": args.cpu_count,
        "cpu_topology": cpu_topology_state,
        "owner": "successor-compiled-linux-state",
        "donor_resource": False, "native_fallback": 0,
        "published": False,
    }
    handoff_sha256 = source_component.sha256_bytes(
        bytes(buffer[handoff_offset:handoff_offset + handoff_bytes]))
    handoff_publish_sha256 = source_component.sha256_bytes(bytes(
        buffer[handoff_publish_offset:
               handoff_publish_offset + handoff_publish_bytes]))
    if physical_base + len(buffer) >= 1 << 52:
        fail("successor physical image exceeds x86_64 physical address bounds")
    if len(buffer) > args.physical_reservation_bytes:
        fail("successor runtime exceeds its donor physical reservation")

    for value in segments:
        start = value["virtual_offset"]
        end = start + value["bytes"]
        value["virtual_address"] = virtual_base + start
        value["sha256"] = source_component.sha256_bytes(buffer[start:end])
    segments.sort(key=lambda item: item["virtual_offset"])
    for previous, current in zip(segments, segments[1:]):
        if previous["virtual_offset"] + previous["bytes"] > current["virtual_offset"]:
            fail("successor runtime segments overlap")

    stage = pathlib.Path(tempfile.mkdtemp(
        prefix=".target-successor-runtime-", dir=output.parent))
    try:
        runtime_path = stage / "successor-runtime.bin"
        runtime_path.write_bytes(buffer)
        (stage / "successor-executor-probe.bin").write_bytes(probe_buffer)
        (stage / "executor-probe-segments.ndjson").write_bytes(b"".join(
            source_component.canonical(value) for value in probe_segments))
        (stage / "executor-probe-entry-points.json").write_bytes(
            source_component.canonical(probe_entry_points))
        (stage / "runtime-segments.ndjson").write_bytes(b"".join(
            source_component.canonical(value) for value in segments))
        (stage / "runtime-resources.ndjson").write_bytes(b"".join(
            source_component.canonical(value)
            for value in authority_resources))
        runtime_symbols.sort(key=lambda value: (value["name"], value["id"]))
        (stage / "runtime-symbols.ndjson").write_bytes(b"".join(
            source_component.canonical(value) for value in runtime_symbols))
        (stage / "percpu-instances.ndjson").write_bytes(b"".join(
            source_component.canonical(value) for value in percpu_instances))
        (stage / "allocator-state.json").write_bytes(
            source_component.canonical(allocator_state))
        (stage / "vector-root-table.ndjson").write_bytes(b"".join(
            source_component.canonical(value) for value in vector_roots))
        (stage / "compiled-idt-lineage.json").write_bytes(
            source_component.canonical(idt_lineage))
        (stage / "cpu-descriptor-lineage.json").write_bytes(
            source_component.canonical(descriptor_lineage))
        (stage / "process-layout-lineage.json").write_bytes(
            source_component.canonical(process_layout_lineage))
        (stage / "boot-task-mm-state.json").write_bytes(
            source_component.canonical(boot_state))
        (stage / "component-probe-lineage.json").write_bytes(
            source_component.canonical(component_probe))
        (stage / "replacement-transaction-lineage.json").write_bytes(
            source_component.canonical(replacement_component))
        (stage / "page-mappings.ndjson").write_bytes(b"".join(
            source_component.canonical(value) for value in page_mappings))
        (stage / "verifier-jobs.ndjson").write_bytes(b"".join(
            source_component.canonical(value) for value in verifier_jobs))
        relocation_certificates.sort(key=lambda value: value["id"])
        (stage / "applied-relocations.ndjson").write_bytes(b"".join(
            source_component.canonical(value)
            for value in relocation_certificates))
        native_execution_ranges = [{
            "id": value["id"],
            "virtual_address": value["virtual_address"],
            "bytes": value["bytes"],
            "owner": value["owner"],
            "donor_resource": False,
            "native_fallback": 0,
        } for value in authority_resources
            if value["kind"] == 2 and
            not value["name"].startswith("direct-map:")]
        if not native_execution_ranges:
            fail("successor native execution authority is absent")
        entry_points = {
            "root_executor": virtual_base + executor_names[
                "__ebpfos_successor_root_executor"],
            "native_portal_trap": virtual_base + executor_names[
                "__ebpfos_successor_native_portal_trap"],
            "ud_root_entry": virtual_base + executor_names[
                "__ebpfos_successor_ud_root_entry"],
            "cpu_root_entry": virtual_base + executor_names[
                "__ebpfos_successor_cpu_root_entry"],
            "application_resume": virtual_base + executor_names[
                "__ebpfos_successor_application_resume"],
            "component_probe": virtual_base + executor_names[
                COMPONENT_PROBE_SYMBOL],
            "component_executor": virtual_base + executor_names[
                COMPONENT_EXECUTOR_SYMBOL],
            "handoff_preflight": virtual_base + handoff_offset,
            "handoff_alias": handoff_alias,
            "handoff_physical": handoff_physical,
            "handoff_bytes": handoff_bytes,
            "handoff_magic": HANDOFF_PREFLIGHT_MAGIC,
            "handoff_sha256": handoff_sha256,
            "handoff_publish": virtual_base + handoff_publish_offset,
            "handoff_publish_alias": handoff_publish_alias,
            "handoff_publish_physical": handoff_publish_physical,
            "handoff_publish_bytes": handoff_publish_bytes,
            "handoff_publish_sha256": handoff_publish_sha256,
            "handoff_descriptor_identity": handoff_descriptor_identity,
            "publication_cpu_flags": publication_cpu_flags,
            "publication_cpu_flags_alias": publication_cpu_flags_alias,
            "publication_cpu_flags_physical":
                publication_cpu_flags_physical,
            "publication_cpu_flags_bytes": publication_cpu_flags_bytes,
            "executor_context_pointer": virtual_base +
                executor_context_pointer,
            "ud_fallback_pointer": virtual_base +
                executor_ud_fallback_pointer,
            "cpu_entry_target_pointer": virtual_base +
                executor_cpu_entry_target,
            "component_probe_fuel_pointer": virtual_base +
                executor_component_probe_fuel,
            "component_probe_portal_pointer": virtual_base +
                executor_component_probe_portal,
            "component_probe_descriptor_pointer": virtual_base +
                executor_component_probe_descriptor,
            "component_probe_idle_portal_pointer": virtual_base +
                executor_component_probe_idle_portal,
            "component_probe_idle_descriptor_pointer": virtual_base +
                executor_component_probe_idle_descriptor,
            "component_probe_store_address_pointer": virtual_base +
                executor_component_probe_store_address,
            "component_probe_store_resource_pointer": virtual_base +
                executor_component_probe_store_resource,
            "component_probe_store_bytes_pointer": virtual_base +
                executor_component_probe_store_bytes,
            "component_probe_store_or_mask_pointer": virtual_base +
                executor_component_probe_store_or_mask,
            "publication_cpu_flags_pointer": publication_cpu_flags,
            "cpu_context_table": virtual_base + executor_cpu_contexts,
            "cpu_portal_context_table": virtual_base +
                executor_cpu_portal_contexts,
            "cpu_transaction_context_table": virtual_base +
                executor_cpu_transaction_contexts,
            "cpu_stack_low_table": virtual_base + executor_cpu_stack_lows,
            "cpu_stack_high_table": virtual_base + executor_cpu_stack_highs,
            "cpu_entry_component": cpu_entry_component["virtual_address"],
            "verifier_jobs": virtual_base + verifier_job_offset,
            "verifier_job_count": len(verifier_jobs),
            "verifier_component": virtual_base + verifier_symbols[
                "__ebpfos_successor_verify_program"],
            "verifier_entry_pointer": virtual_base + executor_verifier_entry,
            "verifier_jobs_pointer": virtual_base + executor_verifier_jobs,
            "verifier_job_count_pointer": virtual_base +
                executor_verifier_job_count,
            "idt": idt_lineage["idt_virtual_address"],
            "lstar": symbol_by_name["entry_SYSCALL_64"],
            "cr3": successor_cr3,
            "physical_load_base": physical_base,
            "virtual_base": virtual_base,
            "page_tables": virtual_base + page_table_offset,
            "successor_verifier_program": virtual_base + verifier_symbols[
                "__ebpfos_successor_verify_program"],
            "successor_verifier_instruction": virtual_base + verifier_symbols[
                "__ebpfos_successor_verify_instruction"],
            "resource_table": virtual_base + resource_table_offset,
            "portal_table": virtual_base + portal_table_offset,
            "executor_context": virtual_base + context_offset,
            "executor_stack": virtual_base + executor_stack_offset,
            "executor_contexts": executor_contexts,
            "executor_stacks": executor_stacks,
            "portal_contexts": portal_contexts,
            "portal_stacks": portal_stacks,
            "portal_contexts_physical": [
                physical_base + value - virtual_base
                for value in portal_contexts
            ],
            "transaction_contexts": transaction_contexts,
            "transaction_stacks": transaction_stacks,
            "transaction_contexts_physical": [
                physical_base + value - virtual_base
                for value in transaction_contexts
            ],
            "percpu_template": template_address,
            "percpu_bytes": template_bytes,
            "percpu_instances": percpu_instance_addresses,
            "percpu_deltas": percpu_deltas,
            "cpu_topology": cpu_topology_state,
            "gdt_limit": gdt_limit,
            "tss_selector": tss_selector,
            "cpu_descriptor_lineage": descriptor_lineage["id"],
            "allocator_metadata": virtual_base + allocator_metadata_offset,
            "free_page_arena": virtual_base + allocator_arena_offset,
            "free_page_arena_physical": physical_base + allocator_arena_offset,
            "free_page_bytes": args.free_page_bytes,
            "application_state": virtual_base + app_state_offset,
            "application_state_physical": physical_base + app_state_offset,
            "application_state_bytes": APP_STATE_BYTES,
            "application_page_capacity":
                (APP_STATE_BYTES - APP_STATE_HEADER_BYTES) //
                APP_PAGE_RECORD_BYTES,
            "application_page_arena": virtual_base + allocator_arena_offset,
            "application_page_arena_physical":
                physical_base + allocator_arena_offset,
            "application_page_arena_bytes": args.free_page_bytes,
            "publication_state": virtual_base + publication_state_offset,
            "publication_capacity": PUBLICATION_TRANSACTION_BYTES,
            "replacement_transaction_state": replacement_transaction_state,
            "replacement_transaction_state_physical": (physical_base +
                replacement_transaction_state - virtual_base),
            "replacement_transaction_state_bytes":
                REPLACEMENT_TRANSACTION_STATE_BYTES,
            "replacement_transaction": replacement_component,
            "boot_task": boot_state["task"]["address"],
            "boot_mm": boot_state["mm"]["address"],
            "boot_stack": boot_state["stack"]["address"],
            "boot_mm_pgd": boot_state["mm"]["successor_pgd"],
            "boot_state_identity": boot_state["id"],
            "process_layout_lineage": process_layout_lineage["id"],
            "cpu_stack_tops": [
                virtual_base + cpu_stacks_offset +
                (index + 1) * args.cpu_stack_bytes
                for index in range(args.cpu_count)
            ],
            "cpu_stack_lows": [
                virtual_base + cpu_stacks_offset +
                index * args.cpu_stack_bytes
                for index in range(args.cpu_count)
            ],
            "cpu_ist_stack_lows": [
                [percpu_instances[cpu]["tss_ist_low"].get(str(ist), 0)
                 for ist in range(1, 8)]
                for cpu in range(args.cpu_count)
            ],
            "cpu_ist_stack_highs": [
                [percpu_instances[cpu]["tss_ist"].get(str(ist), 0)
                 for ist in range(1, 8)]
                for cpu in range(args.cpu_count)
            ],
            "halt_koperations": halt_koperations,
            "apic_timer_portal": apic_timer_portal,
            "native_execution_ranges": native_execution_ranges,
        }
        machine_roots = []
        for cpu, stack_top in enumerate(entry_points["cpu_stack_tops"]):
            machine_roots.append({
                "id": source_component.stable_id(
                    "tinyconfig-successor-cpu-root-v5", cpu,
                    entry_points["cpu_root_entry"], stack_top,
                    entry_points["lstar"], entry_points["idt"],
                    entry_points["cr3"], percpu_instance_addresses[cpu],
                    percpu_deltas[cpu],
                    entry_points["component_probe"],
                    component_probe["id"],
                    component_probe["store_address"],
                    component_probe["store_resource_identity"],
                    percpu_instances[cpu]["gdt_address"],
                    percpu_instances[cpu]["tss_address"],
                    gdt_limit, tss_selector, descriptor_lineage["id"],
                    cpu_entry_component["id"]),
                "kind": "cpu-context", "cpu": cpu,
                "pc": entry_points["cpu_root_entry"], "sp": stack_top,
                "lstar": entry_points["lstar"],
                "idtr_address": entry_points["idt"],
                "idtr_limit": IDT_ENTRIES * IDT_GATE_BYTES - 1,
                "cr3": entry_points["cr3"],
                "executor_context": executor_contexts[cpu],
                "executor_stack": executor_stacks[cpu],
                "portal_context": portal_contexts[cpu],
                "portal_stack": portal_stacks[cpu],
                "transaction_context": transaction_contexts[cpu],
                "transaction_stack": transaction_stacks[cpu],
                "percpu_instance": percpu_instance_addresses[cpu],
                "percpu_bytes": template_bytes,
                "gs_base": percpu_deltas[cpu],
                "gdt_address": percpu_instances[cpu]["gdt_address"],
                "gdt_limit": gdt_limit,
                "tss_address": percpu_instances[cpu]["tss_address"],
                "tss_selector": tss_selector,
                "tss_limit": tss_limit,
                "tss_descriptor_sha256":
                    percpu_instances[cpu]["tss_descriptor_sha256"],
                "tss_sp0": percpu_instances[cpu]["tss_sp0"],
                "tss_ist": percpu_instances[cpu]["tss_ist"],
                "descriptor_lineage_id": descriptor_lineage["id"],
                "component_target": entry_points["cpu_entry_component"],
                "component_probe": entry_points["component_probe"],
                "component_probe_lineage_id": component_probe["id"],
                "component_probe_fuel": component_probe["fuel"],
                "component_probe_portal_index":
                    component_probe["portal_index"],
                "component_probe_portal_abi":
                    component_probe["portal_abi"],
                "component_probe_descriptor_identity":
                    component_probe["descriptor_identity"],
                "component_probe_idle_portal_index":
                    component_probe["idle_portal_index"],
                "component_probe_idle_portal_abi":
                    component_probe["idle_portal_abi"],
                "component_probe_idle_descriptor_identity":
                    component_probe["idle_descriptor_identity"],
                "component_probe_store_address":
                    component_probe["store_address"],
                "component_probe_store_resource_index":
                    component_probe["store_resource_index"],
                "component_probe_store_resource_identity":
                    component_probe["store_resource_identity"],
                "component_probe_store_bytes":
                    component_probe["store_bytes"],
                "component_probe_idle_portals": 1,
                "verified_halt_koperations": len(halt_koperations),
                "dynamic_gs_load64_portals": portal_abis.count(
                    target_successor_executor.PORTAL_ABI_DYNAMIC_GS_LOAD64),
                "unbound_dynamic_immediate_portals": portal_abis.count(
                    target_successor_executor.
                    PORTAL_ABI_UNBOUND_DYNAMIC_IMMEDIATE),
                "logical_stack_portals": sum(
                    portal_abis.count(value) for value in (
                        target_successor_executor.PORTAL_ABI_STACK_POINTER_READ,
                        target_successor_executor.PORTAL_ABI_STACK_POINTER_WRITE,
                        target_successor_executor.PORTAL_ABI_STACK_CALL,
                        target_successor_executor.PORTAL_ABI_IRQ_STACK_CALL)),
                "component_probe_store_or_mask":
                    component_probe["store_or_mask"],
                "component_identity": cpu_entry_component["id"],
                "implementation": "generated-policy-free-root-executor-to-canonical-bpf",
                "published": False, "donor_resource": False,
                "native_fallback": 0,
                "successor_reverification_jobs": len(verifier_jobs),
            })
        machine_roots.append({
            "id": source_component.stable_id(
                "tinyconfig-successor-boot-task-mm-root-v1",
                boot_state["id"], boot_state["task"]["identity"],
                boot_state["mm"]["identity"],
                boot_state["stack"]["identity"], successor_cr3),
            "kind": "boot-task-single-mm",
            "task_address": boot_state["task"]["address"],
            "task_identity": boot_state["task"]["identity"],
            "mm_address": boot_state["mm"]["address"],
            "mm_identity": boot_state["mm"]["identity"],
            "stack_address": boot_state["stack"]["address"],
            "stack_identity": boot_state["stack"]["identity"],
            "pgd": boot_state["mm"]["successor_pgd"],
            "cr3": successor_cr3,
            "current_task_addresses": boot_state["current_task_addresses"],
            "layout_lineage_id": process_layout_lineage["id"],
            "state_identity": boot_state["id"],
            "implementation":
                "canonical-bpf-state-bound-to-generated-page-tables",
            "published": False, "donor_resource": False,
            "native_fallback": 0,
        })
        uart_component = runtime_symbol_by_name.get("early_serial8250_write")
        if len(timer_roots) != 1 or uart_component is None or \
                uart_component["implementation"] != "canonical-bpf":
            fail("successor APIC/UART compiled roots are absent")
        for kind, target, identity, implementation in (
                ("apic-timer-vector", timer_roots[0]["target"],
                 timer_roots[0]["descriptor_id"],
                 timer_roots[0]["implementation"]),
                ("uart-pio-component", uart_component["virtual_address"],
                 uart_component["id"], uart_component["implementation"])):
            machine_roots.append({
                "id": source_component.stable_id(
                    "tinyconfig-successor-machine-root-v1", kind, target,
                    identity, implementation),
                "kind": kind, "target": target,
                "component_identity": identity,
                "implementation": implementation,
                "published": False, "donor_resource": False,
                "native_fallback": 0,
            })
        machine_roots.append({
            "id": source_component.stable_id(
                "tinyconfig-successor-handoff-bridge-v1",
                entry_points["handoff_preflight"], handoff_alias,
                handoff_physical, handoff_bytes, HANDOFF_PREFLIGHT_MAGIC,
                handoff_sha256, entry_points["handoff_publish"],
                handoff_publish_alias, handoff_publish_physical,
                handoff_publish_bytes, handoff_publish_sha256,
                publication_cpu_flags, handoff_descriptor_identity),
            "kind": "handoff-bridge",
            "target": entry_points["handoff_preflight"],
            "alias": handoff_alias,
            "physical": handoff_physical,
            "bytes": handoff_bytes,
            "magic": HANDOFF_PREFLIGHT_MAGIC,
            "code_sha256": handoff_sha256,
            "publish_target": entry_points["handoff_publish"],
            "publish_alias": handoff_publish_alias,
            "publish_physical": handoff_publish_physical,
            "publish_bytes": handoff_publish_bytes,
            "publish_code_sha256": handoff_publish_sha256,
            "publication_cpu_flags": publication_cpu_flags,
            "publication_cpu_flags_alias": publication_cpu_flags_alias,
            "publication_cpu_flags_physical":
                publication_cpu_flags_physical,
            "publication_cpu_flags_bytes": publication_cpu_flags_bytes,
            "descriptor_identity": handoff_descriptor_identity,
            "implementation": "generated-verified-koperation-bridge",
            "published": False, "donor_resource": False,
            "native_fallback": 0,
        })
        (stage / "runtime-entry-points.json").write_bytes(
            source_component.canonical(entry_points))
        (stage / "machine-root-table.ndjson").write_bytes(b"".join(
            source_component.canonical(value) for value in machine_roots))
        artifacts = {}
        for name, count in (
                (runtime_path.name, None),
                ("successor-executor-probe.bin", None),
                ("executor-probe-segments.ndjson", len(probe_segments)),
                ("executor-probe-entry-points.json", None),
                ("runtime-segments.ndjson", len(segments)),
                ("runtime-resources.ndjson", len(authority_resources)),
                ("runtime-symbols.ndjson", len(runtime_symbols)),
                ("percpu-instances.ndjson", len(percpu_instances)),
                ("allocator-state.json", None),
                ("vector-root-table.ndjson", len(vector_roots)),
                ("compiled-idt-lineage.json", None),
                ("cpu-descriptor-lineage.json", None),
                ("process-layout-lineage.json", None),
                ("boot-task-mm-state.json", None),
                ("component-probe-lineage.json", None),
                ("replacement-transaction-lineage.json", None),
                ("page-mappings.ndjson", len(page_mappings)),
                ("verifier-jobs.ndjson", len(verifier_jobs)),
                ("applied-relocations.ndjson", len(relocation_certificates)),
                ("runtime-entry-points.json", None),
                ("machine-root-table.ndjson", len(machine_roots))):
            path = stage / name
            artifacts[name] = {
                "file": name, "bytes": path.stat().st_size,
                "sha256": source_component.sha256_file(path),
            }
            if count is not None:
                artifacts[name]["records"] = count
        expected_relocations = (len(bpf_relocations) +
                                len(koperation_relocations) +
                                len(assembly_relocations) +
                                len(executor_relocations))
        if len(relocation_certificates) != expected_relocations:
            fail("successor applied relocation cardinality differs")
        manifest = {
            "artifact_kind": "ebpfos-target-successor-runtime-image",
            "format_version": FORMAT_VERSION,
            "inputs": {
                "generator_sha256": source_component.sha256_file(
                    pathlib.Path(__file__).resolve()),
                "successor_image_manifest_sha256": image_sha,
                "portal_manifest_sha256": portal_sha,
                "verifier_manifest_sha256": verifier_sha,
                "executor_manifest_sha256": executor_sha,
                "compiled_idt_lineage": idt_lineage,
                "cpu_descriptor_lineage": descriptor_lineage,
                "process_layout_lineage": process_layout_lineage,
                "component_probe_lineage": component_probe,
                "replacement_transaction_lineage": replacement_component,
                "virtual_base": virtual_base,
                "physical_base": physical_base,
                "runtime_authority_profile":
                    target_successor_verifier.RUNTIME_AUTHORITY_PROFILE,
                "executor_probe_virtual_base": probe_base,
                "cpu_count": args.cpu_count,
                "cpu_stack_bytes": args.cpu_stack_bytes,
                "executor_max_steps": executor["inputs"]["max_steps"],
                "free_page_bytes": args.free_page_bytes,
                "physical_reservation_bytes":
                    args.physical_reservation_bytes,
            },
            "counts": {
                "segments": len(segments),
                "bytes": len(buffer),
                "bpf_relocations": len(bpf_relocations),
                "native_relocations": (len(koperation_relocations) +
                                       len(assembly_relocations)),
                "executor_relocations": len(executor_relocations),
                "applied_relocations": len(relocation_certificates),
                "portals": len(portal_table),
                "resources": resource_count,
                "runtime_symbols": len(runtime_symbols),
                "percpu_sections": percpu_template["sections"],
                "percpu_instances": len(percpu_instances),
                "cpu_topology_masks": len(cpu_topology_state["masks"]),
                "cpu_topology_counts": len(cpu_topology_state["counts"]),
                "percpu_bpf_relocations": percpu_bpf_relocations,
                "section_offset_relocations": section_offset_relocations,
                "percpu_internal_pointer_fixups":
                    len(internal_percpu_fixups) * (args.cpu_count - 1),
                "cpu_descriptor_roots": len(percpu_instances),
                "component_probe_roots": len(percpu_instances),
                "component_probe_fuel": component_probe["fuel"],
                "component_probe_store_bytes":
                    component_probe["store_bytes"],
                "component_probe_idle_portals": 1,
                "boot_task_roots": 1,
                "boot_mm_roots": 1,
                "active_ist_roots": len(active_ist),
                "allocator_pages": allocator_state["pages"],
                "allocator_free_pages": allocator_state["free_pages"],
                "application_state_pages": APP_STATE_BYTES // PAGE_BYTES,
                "application_page_capacity":
                    (APP_STATE_BYTES - APP_STATE_HEADER_BYTES) //
                    APP_PAGE_RECORD_BYTES,
                "publication_state_pages":
                    PUBLICATION_STATE_BYTES // PAGE_BYTES,
                "cpu_stacks": args.cpu_count,
                "executor_contexts": len(executor_contexts) +
                    len(portal_contexts) + len(transaction_contexts),
                "executor_stacks": len(executor_stacks) + len(portal_stacks) +
                    len(transaction_stacks),
                "portal_contexts": len(portal_contexts),
                "portal_stacks": len(portal_stacks),
                "transaction_contexts": len(transaction_contexts),
                "transaction_stacks": len(transaction_stacks),
                "replacement_components": 1,
                "idt_vectors": len(vector_roots),
                "mapped_pages": len(page_mappings),
                "handoff_alias_mappings": len(handoff_aliases),
                "direct_map_alias_mappings": len(direct_map_aliases),
                "handoff_bridge_roots": 1,
                "publication_cpu_flags": args.cpu_count,
                "page_table_pages": page_table_pages,
                "machine_roots": len(machine_roots),
                "verifier_jobs": len(verifier_jobs),
                "unknown": 0, "native_fallback": 0,
            },
            "entry_points": entry_points,
            "artifacts": artifacts,
            "all_relocations_applied": True,
            "wx_exclusive": True,
            "successor_verifier_packed": True,
            "policy_free_executor_packed": True,
            "relocated_executor_host_probe_packed": True,
            "successor_resource_table_instantiated": True,
            "successor_portal_table_instantiated": True,
            "compiled_tinyconfig_idt_instantiated": True,
            "all_idt_vectors_owned": True,
            "successor_page_tables_instantiated": True,
            "successor_cr3_materialized": True,
            "compiled_boot_task_mm_state_materialized": True,
            "compiled_boot_mm_bound_to_successor_cr3": True,
            "per_cpu_current_task_bound_to_successor_state": True,
            "compiled_cpu_topology_state_materialized": True,
            "machine_root_values_materialized": True,
            "per_cpu_successor_reverification_materialized": True,
            "per_cpu_canonical_component_probe_materialized": True,
            "component_probe_uses_dynamic_koperation_abi": True,
            "component_probe_runs_successor_reverification": True,
            "component_probe_runs_generated_verified_koperation": True,
            "component_probe_switches_successor_gs": True,
            "component_probe_runs_successor_state_store": True,
            "component_probe_enters_compiled_cpu_idle": True,
            "per_cpu_typed_arenas_instantiated": True,
            "per_cpu_bpf_addressing_verifier_visible": True,
            "per_cpu_gs_roots_materialized": True,
            "per_cpu_gdt_tss_roots_materialized": True,
            "per_cpu_descriptor_koperations_semantic_bound": True,
            "successor_free_page_arena_instantiated": True,
            "successor_application_migration_state_instantiated": True,
            "successor_application_page_arena_instantiated": True,
            "successor_root_publication_state_instantiated": True,
            "successor_replacement_transaction_state_instantiated": True,
            "successor_different_digest_replacement_materialized": True,
            "successor_handoff_bridge_semantic_bound": True,
            "successor_handoff_publish_semantic_bound": True,
            "successor_handoff_alias_instantiated": True,
            "successor_publication_cpu_flags_instantiated": True,
            "successor_allocator_component_state_migration_required": True,
            "root_publication_required": True,
            "machine_handoff_required": True,
            "publication_ready": False,
            "execution_ready": False,
            "boundary": {
                "relocations": "all closure and executor relocations are materialized at successor addresses",
                "publication": "CPU roots and page tables are not yet switched",
                "allocator": "typed free pages are successor-owned; application page consumption and compiled Linux allocator dynamic state migration remain required",
                "process_mm": "the compiled init_task/init_mm/init_stack root is successor-owned and init_mm.pgd is rebound; the typed application migration arena is empty until donor state capture",
                "native_fallback": "forbidden",
            },
        }
        (stage / "runtime-image.manifest.json").write_bytes(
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
    parser.add_argument("--verifier", required=True)
    parser.add_argument("--executor", required=True)
    parser.add_argument("--kernel-out", required=True)
    parser.add_argument("--output", required=True)
    parser.add_argument("--dwarfdump", default="/usr/bin/llvm-dwarfdump")
    parser.add_argument("--virtual-base", default="0xffffffff90000000")
    parser.add_argument("--physical-base", default="0x02000000")
    parser.add_argument("--cpu-count", type=int, default=4)
    parser.add_argument("--cpu-stack-bytes", type=int, default=65536)
    parser.add_argument("--free-page-bytes", type=int, default=8 * 1024 * 1024)
    parser.add_argument("--physical-reservation-bytes", type=int,
                        default=24 * 1024 * 1024)
    return parser.parse_args(argv)


def main(argv: Sequence[str] | None = None) -> int:
    try:
        manifest = generate(parse_args(sys.argv[1:] if argv is None else argv))
    except (RuntimeError, target_source_closure.ClosureError,
            target_component_graph.ComponentGraphError,
            whole_image.WholeImageError, elf_audit.ElfAuditError,
            OSError, UnicodeError, json.JSONDecodeError, KeyError) as error:
        print(f"target-successor-runtime: {error}", file=sys.stderr)
        return 2
    counts = manifest["counts"]
    print("TARGET_SUCCESSOR_RUNTIME_INCOMPLETE bytes=%d segments=%d "
          "relocations=%d portals=%d resources=%d idt_vectors=%d "
          "mapped_pages=%d page_table_pages=%d component_probe_roots=4 "
          "component_probe_fuel=%d component_probe_portal=%d "
          "component_probe_portal_abi=%d "
          "component_probe_idle_portal=%d component_probe_idle_portal_abi=%d "
          "component_probe_store=%x component_probe_store_bytes=%d "
          "unknown=0 native_fallback=0 "
          "root_publication_required=1 execution_ready=0" % (
              counts["bytes"], counts["segments"],
              counts["applied_relocations"], counts["portals"],
              counts["resources"], counts["idt_vectors"],
              counts["mapped_pages"], counts["page_table_pages"],
              counts["component_probe_fuel"],
              manifest["inputs"]["component_probe_lineage"]["portal_index"],
              manifest["inputs"]["component_probe_lineage"]["portal_abi"],
              manifest["inputs"]["component_probe_lineage"][
                  "idle_portal_index"],
              manifest["inputs"]["component_probe_lineage"][
                  "idle_portal_abi"],
              manifest["inputs"]["component_probe_lineage"]["store_address"],
              counts["component_probe_store_bytes"]))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
