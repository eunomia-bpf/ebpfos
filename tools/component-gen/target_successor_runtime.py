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
import hashlib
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
import cold_initializer
import published_roots
import source_component
import target_component_graph
import target_immutable_ramfs
import target_source_closure
import target_successor_executor
import target_successor_verifier
import upstream_jit_binding
import whole_image


FORMAT_VERSION = 1
PAGE_BYTES = 4096
BPF_CALL = 0x85
BPF_MOV64_REG = 0xbf
BPF_LDDW = 0x18
BPF_PSEUDO_CALL = 1
# The canonical numeric-iterator kfuncs and the two verified in-section
# helper copies the image carries for them.  The names are the published
# image ABI of target_successor_image, quoted here to keep this module free
# of a runtime import cycle back into the image producer.
NUMERIC_ITERATOR_KFUNC_SYMBOLS = (
    "bpf_iter_num_new", "bpf_iter_num_next", "bpf_iter_num_destroy")
NUMERIC_ITERATOR_HELPER_PREFIX = "__ebpfos_successor_iter_num_"
# Must mirror cmd/ebpfos-upstream-jit-compiler.c create_arena_map(): the
# runtime-layout arena is manifest slot 1 (index 0), mmap'd at
# EBPFOS_ARENA_BASE + 1 * EBPFOS_ARENA_SLOT_STRIDE. Stored task pointers are
# this user-base + symbol offset so an ADDR_SPACE_CAST yields a PTR_TO_ARENA.
EBPFOS_ARENA_BASE = 1 << 44
EBPFOS_ARENA_SLOT_STRIDE = 1 << 25
RUNTIME_LAYOUT_ARENA_USER_BASE = EBPFOS_ARENA_BASE + 1 * EBPFOS_ARENA_SLOT_STRIDE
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
APPLICATION_ALLOCATOR_FREE_PAGES = 64
LINUX_MAX_PAGE_ORDER = 10
LINUX_MIGRATE_TYPES = 4
LINUX_PCP_LISTS = 12
VFS_HASH_BITS = 10
REPLACEMENT_SOURCE_SYMBOL = "arch_cpu_idle_prepare"
REPLACEMENT_SYMBOL = "arch_cpu_idle_prepare.__ebpfos_replacement_b"
HANDOFF_DIRECT_MAP_BASE = 0xFFFF888000000000
HANDOFF_PREFLIGHT_MAGIC = 0x45425046484F4631
HANDOFF_PREFLIGHT_SYMBOL = "__ebpfos_successor_handoff_preflight"
HANDOFF_PUBLISH_SYMBOL = "__ebpfos_successor_handoff_publish"
PUBLICATION_CPU_FLAGS_SYMBOL = "__ebpfos_successor_publication_cpu_flags"
COMPONENT_PROBE_SYMBOL = "__ebpfos_successor_cpu_component_probe"
COMPONENT_EXECUTOR_SYMBOL = "__ebpfos_successor_cpu_component_executor"
BUSYBOX_LAUNCH_SYMBOL = "__ebpfos_successor_linux_busybox_echo_launch"
INITRAMFS_DATA_SYMBOL = "__ebpfos_successor_initramfs_data"
INITRAMFS_BYTES_SYMBOL = "__ebpfos_successor_initramfs_bytes"
LAUNCH_PATH_SYMBOL = "__ebpfos_successor_launch_path"
LAUNCH_ARGV_SYMBOL = "__ebpfos_successor_launch_argv"
LAUNCH_ENVP_SYMBOL = "__ebpfos_successor_launch_envp"
PCPU_ALLOC_INFO_SYMBOL = "__ebpfos_successor_pcpu_alloc_info"
PCPU_BASE_SYMBOL = "__ebpfos_successor_pcpu_base"
USER_TASK_FLAGS_SYMBOL = "__ebpfos_successor_user_task_flags"
USER_TASK_FLAGS_VALUE_SYMBOL = "__ebpfos_successor_user_task_flags_value"
PREEMPT_COUNT_INPUT_SYMBOL = "__ebpfos_successor_preempt_count"
PREEMPT_ENABLED_VALUE_SYMBOL = "__ebpfos_successor_preempt_enabled_value"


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


def numeric_iterator_helper_symbol(
        symbol: str, runtime_symbol_by_name: Mapping[str, Any] | None,
        section_id: Any) -> Mapping[str, Any] | None:
    """Select the helper copy hosted by the call site's own section."""
    if runtime_symbol_by_name is None or not isinstance(section_id, str):
        return None
    suffix = symbol.removeprefix("bpf_iter_num_")
    matches = []
    for candidate in (NUMERIC_ITERATOR_HELPER_PREFIX + suffix,
                      NUMERIC_ITERATOR_HELPER_PREFIX + suffix + ".init"):
        record = runtime_symbol_by_name.get(candidate)
        if record is None or record.get("section_id") != section_id:
            continue
        if (record.get("implementation") != "canonical-bpf" or
                record.get("symbol_type") != whole_image.STT_FUNC or
                not isinstance(record.get("bytes"), int) or
                record["bytes"] <= 0):
            fail("numeric iterator helper copy is not canonical BPF")
        matches.append(record)
    if len(matches) > 1:
        fail("numeric iterator helper copy is ambiguous")
    return matches[0] if matches else None


def deferred_upstream_kfunc_relocation(
        buffer: bytes | bytearray, place: int, virtual_base: int,
        value: Mapping[str, Any],
        runtime_symbol_by_name: Mapping[str, Any] | None = None
        ) -> dict[str, Any] | None:
    """Authenticate one canonical call left for the upstream verifier/JIT."""
    # Pointer-returning kfuncs bind a positive object BTF ID. Control-only
    # kfuncs such as numeric iterators bind no object type and use zero; the
    # authenticated image producer is responsible for that classification.
    provenance = value.get("provenance")
    application = value.get("application")
    if (provenance != "llvm-btf-kfunc-provenance" and
            application != "compiler-service-required"):
        return None
    if (provenance != "llvm-btf-kfunc-provenance" or
            application != "compiler-service-required" or
            value.get("relocation") != "R_BPF_64_32" or
            value.get("type") != 10 or value.get("addend") != 0 or
            value.get("addend_kind") != "implicit" or
            value.get("native_fallback") != 0 or
            value.get("donor_resource") is True or
            not isinstance(value.get("id"), str) or
            not isinstance(value.get("provider_id"), str) or
            not isinstance(value.get("symbol"), str) or
            not isinstance(value.get("kfunc_btf_id"), int) or
            value["kfunc_btf_id"] <= 0 or
            not isinstance(value.get("object_btf_id"), int) or
            value["object_btf_id"] < 0 or place < 0 or place & 7 or
            place + 8 > len(buffer)):
        fail("upstream BTF kfunc relocation identity is malformed")
    instruction = struct.unpack_from("<BBhi", buffer, place)
    if instruction != (BPF_CALL, BPF_PSEUDO_CALL << 4, 0, -1):
        fail("upstream BTF kfunc relocation placeholder is not canonical")
    if (value["symbol"].startswith("__ebpfos_bpf_rdonly_cast_") and
            value["provider_id"].startswith((
                "llvm-identity-bound-read-only-pointer:",
                "llvm-identity-bound-read-only-pointer-return:",
                "llvm-pointer-chain:"))):
        # kernel/bpf/helpers.c bpf_rdonly_cast() returns obj__ign unchanged.
        # Materialize that runtime behavior; the BTF type check belongs to
        # admission, while a call -1 would recurse in the successor executor.
        struct.pack_into("<BBhi", buffer, place, BPF_MOV64_REG, 0x10, 0, 0)
        return {
            "id": value["id"], "isa": "bpf", "place": virtual_base + place,
            "applied_value": 0, "type": value["relocation"],
            "resolution": "successor-bpf-rdonly-cast-identity",
            "provider_id": value["provider_id"], "symbol": value["symbol"],
            "kfunc_btf_id": value["kfunc_btf_id"],
            "object_btf_id": value["object_btf_id"],
            "compiler_service_required": False,
            "percpu_translation": False, "native_fallback": 0,
        }
    if (value["symbol"] in NUMERIC_ITERATOR_KFUNC_SYMBOLS and
            value["object_btf_id"] == 0 and
            value["provider_id"] ==
            "llvm-upstream-numeric-iterator-kfunc:%s:%d" %
            (value["symbol"], value["kfunc_btf_id"])):
        # The image carries the canonical numeric-iterator implementation as
        # two verified in-section helper copies.  Redirect this call to the
        # copy hosted by the same executable section instead of deferring it
        # to the upstream verifier, which the successor executor cannot reach.
        helper = numeric_iterator_helper_symbol(
            value["symbol"], runtime_symbol_by_name,
            value.get("target_section_id"))
        if helper is not None:
            delta = helper["virtual_address"] - (virtual_base + place + 8)
            if delta & 7 or not -(1 << 31) <= delta // 8 < (1 << 31):
                fail("numeric iterator helper redirect is not instruction aligned")
            struct.pack_into("<BBhi", buffer, place, BPF_CALL,
                             BPF_PSEUDO_CALL << 4, 0, delta // 8)
            return {
                "id": value["id"], "isa": "bpf",
                "place": virtual_base + place,
                "applied_value": delta // 8, "type": value["relocation"],
                "resolution": "successor-bpf-numeric-iterator-identity",
                "provider_id": value["provider_id"], "symbol": value["symbol"],
                "kfunc_btf_id": value["kfunc_btf_id"],
                "object_btf_id": value["object_btf_id"],
                "compiler_service_required": False,
                "percpu_translation": False, "native_fallback": 0,
            }
    return {
        "id": value["id"], "isa": "bpf",
        "place": virtual_base + place,
        "applied_value": -1, "type": value["relocation"],
        "resolution": "upstream-linux-verifier-jit-kfunc-deferred",
        "provider_id": value["provider_id"], "symbol": value["symbol"],
        "kfunc_btf_id": value["kfunc_btf_id"],
        "object_btf_id": value["object_btf_id"],
        "compiler_service_required": True,
        "percpu_translation": False, "native_fallback": 0,
    }


def successor_mutable_arena_root_address(
        buffer: bytes | bytearray, place: int, virtual_base: int,
        value: Mapping[str, Any]) -> int | None:
    """Authenticate a writable-root LDDW and return its admitted arena base."""
    provenance = value.get("provenance")
    application = value.get("application")
    if (provenance != "llvm-mutable-arena-root-provenance" and
            application != "successor-runtime-map-value-relocation"):
        return None
    if (value.get("runtime_segment") is not None or
            value.get("percpu_source_symbol") is not None):
        fail("runtime object roots require object-specific upstream admission; "
             "the legacy whole-arena relocation cannot resolve them")
    runtime_bytes = value.get("runtime_arena_bytes")
    if (provenance != "llvm-mutable-arena-root-provenance" or
            application != "successor-runtime-map-value-relocation" or
            value.get("relocation") != "R_BPF_64_64" or
            value.get("type") != 1 or value.get("addend") != 0 or
            value.get("addend_kind") != "implicit" or
            value.get("runtime_virtual_base") != virtual_base or
            not isinstance(runtime_bytes, int) or runtime_bytes <= 0 or
            len(buffer) > runtime_bytes or
            value.get("donor_resource") is not False or
            value.get("native_fallback") != 0 or
            not isinstance(value.get("provider_id"), str) or
            not isinstance(value.get("symbol"), str) or place < 0 or
            place & 7 or place + 16 > len(buffer)):
        fail("successor mutable arena root relocation is malformed")
    opcode, registers, offset, immediate = struct.unpack_from(
        "<BBhi", buffer, place)
    continuation = struct.unpack_from("<BBhi", buffer, place + 8)
    if (opcode != BPF_LDDW or registers >> 4 or registers & 15 > 10 or
            offset or immediate or continuation != (0, 0, 0, 0)):
        fail("successor mutable arena root placeholder is not canonical")
    return virtual_base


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
    base_load = None
    state_load = None
    state_or_mask = None
    state_store = None
    data_loads = 0
    data_stores = 0
    for fuel in range(1, 65):
        visit = (pc, tuple(calls), selected_portal is not None,
                 base_load is not None, state_store is not None)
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
                if portal_abi != \
                        target_successor_executor.PORTAL_ABI_DYNAMIC_GS_LOAD64:
                    fail("canonical CPU entry state portal ABI is not load64")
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
                    # The executor's provenance counters are what the probe
                    # asserts, so the lineage carries the same loads/stores
                    # this trace proves are executed.
                    "data_loads": data_loads,
                    "data_stores": data_stores,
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
            load_bytes = {0x61: 4, 0x69: 2, 0x71: 1, 0x79: 8}[code]
            offset = struct.unpack_from("<h", buffer, pc + 2)[0]
            is_base_load = (
                code == 0x79 and source == (registers & 15) and offset == 0 and
                base_load is None and state_load is None)
            if is_base_load:
                base_load = {"register": source, "step": fuel}
                step["transition"] = "successor-percpu-base-load"
                step["base_register"] = source
            else:
                if state_load is not None:
                    fail("canonical CPU entry state-load shape is ambiguous")
                if base_load is not None:
                    if source != base_load["register"]:
                        fail("canonical CPU entry state load is not base-derived")
                elif selected_portal is None:
                    fail("canonical CPU entry state-load shape is ambiguous")
                elif source != 0:
                    fail("canonical CPU entry state load is not portal-derived")
                state_load = {
                    "base_register": source, "value_register": registers & 15,
                    "offset": offset, "bytes": load_bytes, "step": fuel,
                }
                step["transition"] = "successor-state-load"
                step["state_offset"] = state_load["offset"]
                step["state_bytes"] = load_bytes
            data_loads += 1
            pc += 8
        elif code in {0x44, 0x47}:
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
            if (state_load is None or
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
            data_stores += 1
            pc += 8
        elif code == 0x05:
            step["transition"] = "unconditional-branch"
            pc = pc + 8 + struct.unpack_from("<h", buffer, pc + 2)[0] * 8
        elif code & 0x07 in {0x05, 0x06}:
            step["transition"] = "data-dependent-jump-fallthrough"
            step["jump_opcode"] = f"0x{code:02x}"
            pc += 8
        else:
            step["transition"] = "linear"
            pc += 8
        steps.append(step)
    fail("canonical CPU entry idle KOperation exceeds probe bound")


# The committed kernel continuation ABI, mirrored exactly from
# `kernel/include/linux/ebpfos.h`.  The runtime serialises what the kernel
# authenticates, so every constant here is a copy of a committed one rather
# than a runtime-side choice: a divergence must fail the load instead of being
# reinterpreted on either side.
CONTINUATION_ABI_VERSION = 1
CONTINUATION_DISPOSITION_CONTINUE = 1
CONTINUATION_DISPOSITION_COMPLETE = 2
CONTINUATION_DISPOSITION_ERROR = 3
CONTINUATION_DISPOSITIONS = frozenset((
    CONTINUATION_DISPOSITION_CONTINUE,
    CONTINUATION_DISPOSITION_COMPLETE,
    CONTINUATION_DISPOSITION_ERROR,
))
# Scalar is the only transport the kernel defines.  A crossing that would carry
# a live page or a local mapping is therefore not representable here, which is
# what keeps `kmap_local_page` lifetime out of the continuation entirely.
CONTINUATION_TRANSPORT_SCALAR = 1
CONTINUATION_EDGE_MAX_ENTRIES = 64
CONTINUATION_SCALAR_SLOTS = 4
CONTINUATION_COMPONENT_ID_BYTES = 16
CONTINUATION_DIGEST_BYTES = 32
CONTINUATION_EDGE = struct.Struct(
    "<Q16s16sQIIII" + "Q" * CONTINUATION_SCALAR_SLOTS + "32s32s32s")
CONTINUATION_MANIFEST_HEADER = struct.Struct("<IIII32s")
CONTINUATION_MANIFEST_BYTES = (CONTINUATION_MANIFEST_HEADER.size +
                               CONTINUATION_EDGE_MAX_ENTRIES *
                               CONTINUATION_EDGE.size)
if CONTINUATION_EDGE.size != 192 or CONTINUATION_MANIFEST_BYTES != 12336:
    fail("continuation ABI layout does not match the committed kernel struct")


def continuation_component_id(identity: Any, label: str) -> bytes:
    """Return the descriptor's 16-byte component id for a closure identity.

    The image already narrows a `sha256:` closure identity to its leading
    hex when it needs a machine word (`int(identity[:16], 16)` for the
    canonical accelerator identity lows).  The kernel descriptor carries
    `component_id` as 16 bytes and says a 64-bit alias would name a different
    identity, so the same prefix convention is taken one step wider here
    rather than a second, narrower identity being invented for the edge.
    """
    if not isinstance(identity, str) or not identity.startswith("sha256:"):
        fail("continuation " + label + " is not a closure identity")
    digits = identity.removeprefix("sha256:")
    if len(digits) != 2 * CONTINUATION_DIGEST_BYTES:
        fail("continuation " + label + " is not a sha256 identity")
    try:
        value = bytes.fromhex(digits[:2 * CONTINUATION_COMPONENT_ID_BYTES])
    except ValueError:
        fail("continuation " + label + " is not hexadecimal")
    # The kernel refuses an all-zero identity, so refuse to emit one.
    if not any(value):
        fail("continuation " + label + " is the zero identity")
    return value


def continuation_digest(value: Any, label: str) -> bytes:
    """Return an exact 32-byte digest the kernel will compare verbatim."""
    if not isinstance(value, str):
        fail("continuation " + label + " is not recorded")
    digits = value.removeprefix("sha256:")
    if len(digits) != 2 * CONTINUATION_DIGEST_BYTES:
        fail("continuation " + label + " is not a sha256 digest")
    try:
        return bytes.fromhex(digits)
    except ValueError:
        fail("continuation " + label + " is not hexadecimal")
    return b""


def continuation_edge_bytes(edge: Mapping[str, Any], ordinal: int) -> bytes:
    """Serialise one authenticated continuation edge, fail-closed.

    Every field is required and every value is checked against the committed
    kernel bounds before it is packed.  Nothing is defaulted: an edge that does
    not name its destination role, method, disposition and digests is a refusal
    rather than a partially-filled record the kernel would then reject with far
    less context.
    """
    required = {
        "boundary_digest", "destination_component_identity",
        "destination_contract_digest", "destination_content_digest",
        "destination_method_id", "destination_role_type", "disposition",
        "scalar_limits", "source_component_identity", "transport_kind",
    }
    if not isinstance(edge, Mapping) or set(edge) != required:
        fail("continuation edge record is incomplete")
    if edge["transport_kind"] != CONTINUATION_TRANSPORT_SCALAR:
        fail("continuation edge transport is not the kernel's scalar transport")
    if edge["disposition"] not in CONTINUATION_DISPOSITIONS:
        fail("continuation edge disposition is not a kernel disposition")
    role = edge["destination_role_type"]
    method = edge["destination_method_id"]
    if (type(role) is not int or not 0 < role < (1 << 64) or
            type(method) is not int or not 0 <= method < (1 << 32)):
        fail("continuation edge destination binding is out of range")
    limits = edge["scalar_limits"]
    if (not isinstance(limits, Sequence) or isinstance(limits, (str, bytes)) or
            len(limits) != CONTINUATION_SCALAR_SLOTS or
            any(type(value) is not int or not 0 <= value < (1 << 64)
                for value in limits)):
        fail("continuation edge scalar limits are not the kernel's slot set")
    source = continuation_component_id(
        edge["source_component_identity"], "source component identity")
    destination = continuation_component_id(
        edge["destination_component_identity"],
        "destination component identity")
    if source == destination:
        fail("continuation edge crosses from a component to itself")
    return CONTINUATION_EDGE.pack(
        ordinal, source, destination, role, method, edge["disposition"],
        CONTINUATION_TRANSPORT_SCALAR, 0, *limits,
        continuation_digest(edge["boundary_digest"], "boundary digest"),
        continuation_digest(edge["destination_content_digest"],
                            "destination content digest"),
        continuation_digest(edge["destination_contract_digest"],
                            "destination contract digest"))


def continuation_manifest_bytes(edges: Sequence[Mapping[str, Any]],
                                session_digest: str) -> bytes:
    """Serialise the authenticated continuation manifest for this image.

    Ordinals are assigned here, densely and in the order the caller
    authenticated, so the manifest cannot carry a gap or a duplicate that the
    kernel would have to interpret.  Unused edge slots stay zero, which the
    kernel reads as absent rather than as a permissive wildcard.
    """
    if not isinstance(edges, Sequence) or isinstance(edges, (str, bytes)):
        fail("continuation manifest edges are not a sequence")
    if not edges:
        fail("continuation manifest carries no authenticated edge")
    if len(edges) > CONTINUATION_EDGE_MAX_ENTRIES:
        fail("continuation manifest exceeds the kernel edge bound")
    packed = bytearray(CONTINUATION_MANIFEST_HEADER.pack(
        CONTINUATION_ABI_VERSION, len(edges), 0, 0,
        continuation_digest(session_digest, "session digest")))
    seen = set()
    for ordinal, edge in enumerate(edges):
        key = (edge.get("source_component_identity"),
               edge.get("destination_component_identity"),
               edge.get("destination_method_id"))
        if key in seen:
            fail("continuation manifest repeats one authenticated crossing")
        seen.add(key)
        packed.extend(continuation_edge_bytes(edge, ordinal))
    packed.extend(bytes(CONTINUATION_EDGE.size *
                        (CONTINUATION_EDGE_MAX_ENTRIES - len(edges))))
    if len(packed) != CONTINUATION_MANIFEST_BYTES:
        fail("continuation manifest is not the committed kernel size")
    return bytes(packed)


def upstream_jit_binding_summary(path: str | None, image_sha: str) \
        -> dict[str, Any] | None:
    """Consume the upstream compiler's binding report for this exact image.

    The runtime image defers its authenticated BTF kfunc calls to the upstream
    Linux verifier/JIT service.  `tools/component-gen/upstream_jit_binding.py`
    reports, from the packed bytes that service verified, how many of those call
    sites really contain a call and how many were replaced by a placeholder.
    Binding it here is what connects the two: a report produced from a different
    successor image, or one that claims an upstream execution guarantee it does
    not support, is a hard failure.  A report that honestly records projected
    sites is accepted and recorded -- this does not admit the projection as
    successor semantics, and it does not mark anything ready.
    """
    if not path:
        return None
    report = json.loads(pathlib.Path(path).read_bytes())
    if (report.get("artifact_kind") != "ebpfos-upstream-jit-binding" or
            report.get("format_version") != 1):
        fail("upstream JIT binding report is not this artifact kind")
    inputs = report.get("inputs", {})
    if inputs.get("successor_image_manifest_sha256") != image_sha:
        fail("upstream JIT binding was produced from a different successor image")
    sites = report.get("call_sites", {})
    projected = report.get("projected_call_sites")
    if projected != (sites.get("placeholder_call", 0) +
                     sites.get("placeholder_mov", 0)):
        fail("upstream JIT binding projected-site count is inconsistent")
    if report.get("upstream_execution_claim_allowed") and not (
            report.get("resolved") and
            report.get("artifact", {}).get("present")):
        fail("upstream JIT binding claims execution without a resolved artifact")
    components = report.get("components", {})
    return {
        "report_sha256": source_component.sha256_file(pathlib.Path(path)),
        "request_manifest_sha256": inputs.get("request_manifest_sha256"),
        "program_sha256": inputs.get("program_sha256"),
        "artifact_bound": bool(report.get("artifact", {}).get("present")),
        "call_sites": sites.get("total"),
        "real_call_sites": sites.get("real_pseudo_call", 0),
        "projected_call_sites": projected,
        "projected_call_sites_without_obligation":
            report.get("projected_call_sites_without_obligation"),
        "components_upstream_executable": components.get("upstream_executable"),
        "components_projection_divergent": components.get("projection_divergent"),
        "upstream_execution_claim_allowed":
            bool(report.get("upstream_execution_claim_allowed")),
    }



ENTRYPOINT_PROGRAM_SET_REQUIRED = {
    "artifact", "binding", "component_identity", "contract_digest",
    "method_id", "request", "role_type",
}


def entrypoint_program_set(path: str | None, image_sha: str) \
        -> list[dict[str, Any]] | None:
    """Authenticate independently verified entrypoint programs as one set.

    Each member is its own upstream-verified program with its own request,
    artifact and binding report, so the set is not a re-packing of one
    mega-program: it is the several programs the kernel will bind to roles and
    publish in a single epoch.  Every member is authenticated against *this*
    image before any of them is usable, and a single bad member refuses the
    whole set rather than yielding a partially bound package the kernel would
    have to reject role by role.

    The returned order is the order the caller recorded, which is also the
    order the continuation manifest assigns ordinals in, so a handle here and
    an edge there name the same member.
    """
    if not path:
        return None
    members = json.loads(pathlib.Path(path).read_bytes())
    if not isinstance(members, list) or not members:
        fail("entrypoint program set names no program")
    if len(members) > CONTINUATION_EDGE_MAX_ENTRIES:
        fail("entrypoint program set exceeds the kernel edge bound")
    resolved: list[dict[str, Any]] = []
    roles: set[int] = set()
    handles: set[tuple[str, int]] = set()
    for member in members:
        if not isinstance(member, Mapping) or \
                set(member) != ENTRYPOINT_PROGRAM_SET_REQUIRED:
            fail("entrypoint program set member is incomplete")
        role = member["role_type"]
        method = member["method_id"]
        if (type(role) is not int or not 0 < role < (1 << 64) or
                type(method) is not int or not 0 <= method < (1 << 32)):
            fail("entrypoint program role binding is out of range")
        if role in roles:
            fail("entrypoint program set binds one role twice")
        roles.add(role)
        # Validating the identity through the edge decoder keeps one notion of
        # a component id: a member the manifest could not name is refused here
        # rather than at serialisation, where the cause would be less clear.
        continuation_component_id(
            member["component_identity"], "entrypoint component identity")
        handle = (member["component_identity"], method)
        if handle in handles:
            fail("entrypoint program set repeats one component method")
        handles.add(handle)
        artifact = pathlib.Path(member["artifact"])
        request = pathlib.Path(member["request"])
        if not artifact.is_file() or not request.is_file():
            fail("entrypoint program artifact or request is absent")
        request_bytes = request.read_bytes()
        program = upstream_jit_binding.role_program_request_program(
            request_bytes)
        program_digest = source_component.sha256_bytes(program)
        if len(program) % 8 or not program:
            fail("entrypoint request carries an invalid packed program")
        # The binding report is what ties a separately verified program to this
        # exact image; `upstream_jit_binding_summary` already refuses a report
        # produced from a different one, so the set reuses it unchanged.
        binding = upstream_jit_binding_summary(member["binding"], image_sha)
        if binding is None:
            fail("entrypoint program set member has no binding report")
        if not binding["artifact_bound"]:
            fail("entrypoint program set member has no resolved artifact")
        if binding["program_sha256"].removeprefix("sha256:") != \
                program_digest.removeprefix("sha256:"):
            fail("entrypoint binding names a different packed program")
        resolved.append({
            "component_identity": member["component_identity"],
            "role_type": role,
            "method_id": method,
            "contract_digest": member["contract_digest"],
            "content_digest": source_component.sha256_bytes(
                artifact.read_bytes()),
            "request_digest": source_component.sha256_bytes(
                request.read_bytes()),
            "binding": binding,
            "program": program,
        })
    return resolved


def packed_program_load_digest(program: bytes) -> str:
    """Mirror ebpfos_measure_load_image for one packed instruction array."""
    if not program or len(program) % 8:
        fail("packed component program has an invalid instruction extent")
    measured = bytearray(program)
    map_second = False
    for offset in range(0, len(measured), 8):
        code = measured[offset]
        registers = measured[offset + 1]
        instruction_offset = int.from_bytes(
            measured[offset + 2:offset + 4], "little", signed=True)
        source_register = registers >> 4
        if (not map_second and code == BPF_LDDW and
                source_register in {1, 2}):
            measured[offset + 4:offset + 8] = bytes(4)
            map_second = True
        elif (map_second and code == 0 and registers == 0 and
              instruction_offset == 0):
            measured[offset + 4:offset + 8] = bytes(4)
            map_second = False
        else:
            map_second = False
    return source_component.sha256_bytes(bytes(measured))


def component_package_files(
        members: Sequence[Mapping[str, Any]] | None) -> dict[str, bytes]:
    """Materialize the exact independently verified programs for the stage."""
    if members is None:
        return {}
    if not members:
        fail("component package names no member")
    contracts = {member["contract_digest"] for member in members}
    if len(contracts) != 1:
        fail("component package members disagree on their contract")
    entries = []
    files: dict[str, bytes] = {}
    for index, member in enumerate(members):
        program = member.get("program")
        if not isinstance(program, bytes) or not program or len(program) % 8:
            fail("component package member has no packed program")
        name = "component-member-%03d.bpf.bin" % index
        files[name] = program
        entries.append({
            "section": "component-member-%03d" % index,
            "symbol": "role-%016x" % member["role_type"],
            "role_type": member["role_type"],
            "methods": [member["method_id"]],
            "load_image_sha256": packed_program_load_digest(
                program).removeprefix("sha256:"),
            "instructions": len(program) // 8,
        })
    files["component-package.json"] = source_component.canonical({
        "format_version": 1,
        "component": "successor",
        "contract_sha256": next(iter(contracts)).removeprefix("sha256:"),
        "entrypoints": entries,
    })
    return files


def entrypoint_program_set_digest(members: Sequence[Mapping[str, Any]]) -> str:
    """Name the exact set, so an edge cannot be replayed against another one.

    The kernel compares the manifest's session digest, so it has to cover every
    member's identity, handle and content.  Reordering the members or swapping
    one artifact produces a different digest and therefore a different session.
    """
    if not members:
        fail("entrypoint program set digest needs at least one member")
    return source_component.stable_id(
        "ebpfos-entrypoint-program-set-v1",
        *(part for member in members
          for part in (member["component_identity"], member["role_type"],
                       member["method_id"], member["content_digest"],
                       member["contract_digest"])))


def continuation_chain(members: Sequence[Mapping[str, Any]],
                       edges: Sequence[Mapping[str, Any]]) -> dict[str, Any]:
    """Bind authenticated crossings to the published set, or bind nothing.

    An edge names a destination by identity, role and method, and the kernel
    will resolve it inside the published bundle.  So every edge here has to
    resolve to a member of *this* set and agree with that member's handle and
    content, otherwise the image would publish a chain whose destination is a
    program the epoch never contained.

    The source endpoint is deliberately not required to be a member: a
    crossing may leave a component that stays inside the aggregate while its
    destination is an independently verified role.  The destination is what
    the kernel dispatches to, and that is what is pinned.
    """
    if not members:
        fail("continuation chain has no published program set")
    by_handle = {(member["component_identity"], member["method_id"]): member
                 for member in members}
    if len(by_handle) != len(members):
        fail("continuation chain set repeats one component method")
    bound = []
    for edge in edges:
        if not isinstance(edge, Mapping):
            fail("continuation chain edge is not a record")
        destination = edge.get("destination_component_identity")
        method = edge.get("destination_method_id")
        member = by_handle.get((destination, method))
        if member is None:
            fail("continuation chain edge leaves the published program set")
        if edge.get("destination_role_type") != member["role_type"] or \
                edge.get("destination_method_id") != member["method_id"]:
            fail("continuation chain edge disagrees with the member's handle")
        if edge.get("destination_content_digest") != \
                member["content_digest"] or \
                edge.get("destination_contract_digest") != \
                member["contract_digest"]:
            fail("continuation chain edge disagrees with the member's content")
        bound.append(edge)
    if not bound:
        fail("continuation chain authenticates no crossing")
    session_digest = entrypoint_program_set_digest(members)
    manifest = continuation_manifest_bytes(bound, session_digest)
    # Reachability is recorded, not assumed: a member no authenticated edge
    # reaches is still published, and saying so keeps a silently unreachable
    # role visible instead of reading as a working chain.
    reached = {(edge["destination_component_identity"],
                edge["destination_method_id"]) for edge in bound}
    return {
        "manifest": manifest,
        "session_digest": session_digest,
        "edge_count": len(bound),
        "member_count": len(members),
        "manifest_sha256": source_component.sha256_bytes(manifest),
        "roles": [{"role_type": member["role_type"],
                   "method_id": member["method_id"],
                   "component_identity": member["component_identity"],
                   "content_digest": member["content_digest"],
                   "reached_by_edge":
                       (member["component_identity"], member["method_id"]) in reached}
                  for member in members],
        "unreached_members": sorted(
            member["component_identity"] for member in members
            if (member["component_identity"], member["method_id"]) not in reached),
    }


def resolve_continuation_chain(args: argparse.Namespace,
                               members: Sequence[Mapping[str, Any]] | None) \
        -> dict[str, Any] | None:
    """Read the authenticated crossings and bind them to the published set.

    The set and the edges only mean something together: a set with no chain
    publishes roles nothing can enter, and a chain with no set names
    destinations the epoch never contained.  Supplying one without the other
    is a refusal rather than a half-configured image.
    """
    path = getattr(args, "continuation_edges", None)
    if not path and members is None:
        return None
    if not path or members is None:
        fail("continuation edges and the entrypoint program set need each other")
    edges = json.loads(pathlib.Path(path).read_bytes())
    if not isinstance(edges, list):
        fail("continuation edges are not a list")
    return continuation_chain(members, edges)


def place_continuation_chain(chain: Mapping[str, Any] | None,
                             buffer: bytearray,
                             segments: list[dict[str, Any]]) \
        -> dict[str, Any] | None:
    """Place the authenticated manifest as read-only image data.

    The manifest is data the kernel reads to authenticate a dispatch, never
    code, so it is placed `r` and never becomes enterable.  It is placed only
    after the whole chain authenticated, which is what makes the failure mode
    all-or-nothing: a refused chain leaves no partial manifest behind.
    """
    if chain is None:
        return None
    manifest = chain["manifest"]
    offset = append_segment(buffer, segments, "successor-continuation-manifest",
                            manifest, "r", "ebpfos-component-continuation")
    record = {key: value for key, value in chain.items() if key != "manifest"}
    record["segment_virtual_offset"] = offset
    record["segment_bytes"] = len(manifest)
    return record


def place_one_upstream_jit_artifact(
        artifact_path: str, request_path: str, bindings_path: str | None,
        fault_sink: bool, buffer: bytearray,
        segments: list[dict[str, Any]], virtual_base: int,
        segment_name: str) -> dict[str, Any]:
    """Carry one upstream verifier/JIT export's own bytes into the image.

    The image defers its authenticated calls to that service and then had no way
    to receive its output.  This places the frozen functions as one `rx` segment
    whose page offset matches the compiler guest's, so every intra-program
    `rel32` and every alignment property survives the move untouched.  Nothing is
    rewritten: an absolute helper or map operand that the compiler guest resolved
    stays exactly as the verifier saw it, and the placement record says the
    segment is not enterable while any of them remain.
    """
    import upstream_jit_artifact
    import upstream_jit_segment
    root = pathlib.Path(__file__).resolve().parents[2]
    data = pathlib.Path(artifact_path).read_bytes()
    frozen = upstream_jit_artifact.read_artifact(
        data, pathlib.Path(request_path).read_bytes(),
        artifact_sha256=hashlib.sha256(data).hexdigest(),
        verifier_source_sha256=hashlib.sha256(
            (root / "kernel/kernel/bpf/verifier.c").read_bytes()).hexdigest(),
        jit_source_sha256=hashlib.sha256(
            (root / "kernel/arch/x86/net/bpf_jit_comp.c").read_bytes()).hexdigest())
    # The address has to be known before the operands can be rebound for it, so
    # predict where append_segment will put the payload and then check it.
    origin = min(function.address for function in frozen.functions)
    page_offset = origin % upstream_jit_segment.IMAGE_ALIGNMENT
    predicted = align_up(len(buffer), PAGE_BYTES)
    base = virtual_base + predicted + page_offset
    # The image's own arena user base is not a supplied constant: it is the
    # same value the compiler's arena map is mmap'd at, so every arena_user_base
    # operand the JIT materialised can be bound from the image itself.
    bindings = {}
    kinds = upstream_jit_segment.upstream_jit_artifact_kinds()
    for reloc in getattr(frozen, "relocations", ()):
        if reloc.kind == kinds["arena_user_base"]:
            bindings[reloc.value] = RUNTIME_LAYOUT_ARENA_USER_BASE
        elif reloc.kind == kinds["arena_base"]:
            # Kernel-side arena offsets address the image's primary mapping;
            # the same offsets have a user-side alias in successor_arena_aliases.
            bindings[reloc.value] = virtual_base
    if bindings_path:
        for value, address in json.loads(pathlib.Path(
                bindings_path).read_bytes()).items():
            bindings[int(value, 0) if isinstance(value, str) else value] = \
                int(address, 0) if isinstance(address, str) else address
    # The image has no fault-fixup installer yet, so a program whose accesses
    # can fault stays unenterable and says so rather than being waved through.
    placed = upstream_jit_segment.placement(
        frozen, image_base=base, bindings=bindings,
        fault_table_sink=bool(fault_sink))
    record = placed["record"]
    payload = bytes([upstream_jit_segment.TRAP]) * page_offset + placed["bytes"]
    offset = append_segment(buffer, segments, segment_name,
                            payload, "rx", "upstream-linux-verifier-jit")
    if offset != predicted:
        fail("placed upstream JIT native segment moved after it was rebound")
    if base % upstream_jit_segment.IMAGE_ALIGNMENT != \
            record["compiler_origin"] % upstream_jit_segment.IMAGE_ALIGNMENT:
        fail("placed upstream JIT native segment lost the emitter's alignment")
    record["supplied_bindings"] = len(bindings)
    record["image_base"] = base
    record["entry_image_address"] = base + record["entry_segment_offset"]
    for function in record["functions"]:
        function["image_address"] = base + function["segment_offset"]
    record["segment_virtual_offset"] = offset
    record["segment_bytes"] = len(payload)
    record["segment_sha256"] = source_component.sha256_bytes(payload)
    instructions_offset = append_segment(
        buffer, segments, segment_name + "-translated",
        frozen.translated_bpf, "r", "upstream-linux-verifier-jit")
    # bpf_func(ctx, insnsi) uses the verifier's translated instruction stream.
    record["insnsi_image_address"] = virtual_base + instructions_offset
    record["insnsi_bytes"] = len(frozen.translated_bpf)
    return record


def upstream_jit_native_members(path: str) -> list[dict[str, Any]]:
    """Read the published set whose natives the image is to place."""
    members = json.loads(pathlib.Path(path).read_bytes())
    if not isinstance(members, list) or not members:
        fail("upstream JIT native set names no member")
    seen: set[str] = set()
    for member in members:
        if not isinstance(member, Mapping):
            fail("upstream JIT native member is not a record")
        for key in ("artifact", "component_identity", "request", "role_type"):
            if key not in member:
                fail("upstream JIT native member is incomplete")
        identity = member["component_identity"]
        if identity in seen:
            fail("upstream JIT native set names one component twice")
        seen.add(identity)
        for key in ("artifact", "request"):
            if not pathlib.Path(member[key]).is_file():
                fail("upstream JIT native member %s is absent" % key)
    return members


def placed_fault_sink(buffer: bytearray,
                      symbol_by_name: Mapping[str, Mapping[str, Any]]) \
        -> dict[str, Any] | None:
    """Say whether this image can really fix up a fault in placed code.

    Three things have to be true of the image itself, not of the donor that
    built it: it carries the placed-region registry, it carries the search that
    walks it, and its own search_exception_tables() reaches that search.  The
    last one is what separates a live sink from inert bytes, so it is decided
    by reading the image's fault path rather than by the symbols being present.
    """
    search = symbol_by_name.get("ebpfos_jit_search_extables")
    head = symbol_by_name.get("ebpfos_jit_fault_regions")
    records = symbol_by_name.get("ebpfos_jit_static_fault_regions")
    tables = symbol_by_name.get("search_exception_tables")
    if search is None or head is None or records is None or tables is None:
        return None
    if (search.get("implementation") != "canonical-bpf" or
            tables.get("implementation") != "canonical-bpf"):
        return None
    target = search["virtual_address"]
    start = tables["virtual_offset"]
    body = bytes(buffer[start:start + tables["bytes"]])
    if len(body) % 8:
        return None
    for instruction in range(len(body) // 8):
        opcode, registers, _, displacement = struct.unpack_from(
            "<BBhi", body, instruction * 8)
        # These functions are canonical BPF, not x86 text.
        if opcode != BPF_CALL or registers >> 4 != BPF_PSEUDO_CALL:
            continue
        if (tables["virtual_address"] +
                (instruction + 1 + displacement) * 8 == target):
            return {
                "search_exception_tables": tables["virtual_address"],
                "search_extables": target,
                "call_offset": instruction * 8,
                "opcode": opcode,
                "list_head": head["virtual_address"],
                "region_storage_bytes": records["bytes"],
                "owner": "ebpfos-placed-fault-sink",
                "donor_resource": False, "native_fallback": 0,
            }
    return None


def publish_placed_fault_regions(
        placed_records: Sequence[Mapping[str, Any]], buffer: bytearray,
        segments: list[dict[str, Any]], virtual_base: int,
        symbol_by_name: Mapping[str, Mapping[str, Any]],
        layout: Mapping[str, Mapping[str, Any]]) -> dict[str, Any] | None:
    """Publish placed fault fixups into the image that will run them.

    The donor adds a placed region to ebpfos_jit_fault_regions at run time,
    from the placement ioctl, and search_exception_tables() reaches it there
    through ebpfos_jit_search_extables().  After handoff there is no donor: the
    successor executes its own image, with its own copy of that list, and
    nothing running would ever populate it.  So each placement's region is
    published statically here -- its entries are materialized as image data, a
    reserved ebpfos_jit_fault_region record is filled, and the records are
    linked into the list head -- which is what makes the fixups survive the
    handoff and lets a fault inside placed code be fixed up rather than kill
    the successor.

    Returns the published record, or None when no placement has a fixup.
    """
    faulting = [record for record in placed_records
                if record.get("exception_table")]
    if not faulting:
        return None
    head = symbol_by_name.get("ebpfos_jit_fault_regions")
    records = symbol_by_name.get("ebpfos_jit_static_fault_regions")
    if head is None or records is None:
        fail("the successor image carries no placed-fault region list")
    region_bytes = layout["region"]["structure_bytes"]
    if region_bytes * len(faulting) > records["bytes"]:
        fail("placed-fault regions do not fit their reserved storage")

    head_address = head["virtual_address"]
    node_offset = layout["node"]["offset"]
    published = []
    for slot, placed_record in enumerate(faulting):
        entries = placed_record["exception_table"]
        segment_address = placed_record["image_base"]
        # search_extable() binary-searches, so the entries are emitted in
        # address order and each insn is made relative to its own location.
        ordered = sorted(entries, key=lambda entry: entry["faulting_address"])
        entry_bytes = 12
        table_offset = append_segment(
            buffer, segments,
            "successor-placed-fault-extable-%d" % slot,
            bytes(entry_bytes * len(ordered)), "r",
            "ebpfos-placed-fault-extable")
        table_address = virtual_base + table_offset
        for index, entry in enumerate(ordered):
            at = table_offset + index * entry_bytes
            insn_address = table_address + index * entry_bytes
            if not segment_address <= entry["faulting_address"] < \
                    segment_address + placed_record["span_bytes"]:
                fail("a placed fault entry falls outside its own code")
            write_unsigned(buffer, at,
                           (entry["faulting_address"] - insn_address) &
                           0xffffffff, 4, "placed fault entry insn")
            # For EX_TYPE_BPF the fixup and data words are not addresses: the
            # JIT packs the faulting instruction length, the destination
            # register and the arena offset into them, so they move verbatim.
            write_unsigned(buffer, at + 4, entry["fixup"] & 0xffffffff, 4,
                           "placed fault entry fixup")
            write_unsigned(buffer, at + 8, entry["data"] & 0xffffffff, 4,
                           "placed fault entry data")

        record_offset = records["virtual_offset"] + slot * region_bytes
        record_address = records["virtual_address"] + slot * region_bytes
        write_unsigned(buffer, record_offset + layout["start"]["offset"],
                       segment_address, 8, "placed fault region start")
        write_unsigned(buffer, record_offset + layout["end"]["offset"],
                       segment_address + placed_record["span_bytes"], 8,
                       "placed fault region end")
        write_unsigned(buffer, record_offset + layout["extable"]["offset"],
                       table_address, 8, "placed fault region table")
        write_unsigned(buffer,
                       record_offset + layout["num_exentries"]["offset"],
                       len(ordered), 8, "placed fault region count")
        published.append({
            "entries": len(ordered),
            "table_address": table_address,
            "region_address": record_address,
            "region_start": segment_address,
            "region_end": segment_address + placed_record["span_bytes"],
            "component_identity": placed_record.get("component_identity"),
        })

    # One closed circular list: head -> r0 -> ... -> rN-1 -> head, so a walk
    # from either direction reaches every published record exactly once.
    nodes = [head_address] + [value["region_address"] + node_offset
                              for value in published]
    for index, node in enumerate(nodes):
        at = (head["virtual_offset"] if index == 0
              else records["virtual_offset"] +
              (index - 1) * region_bytes + node_offset)
        write_unsigned(buffer, at, nodes[(index + 1) % len(nodes)], 8,
                       "placed fault list next")
        write_unsigned(buffer, at + 8, nodes[index - 1], 8,
                       "placed fault list prev")
    return {
        "regions": published,
        "region_count": len(published),
        "entries": sum(value["entries"] for value in published),
        "list_head": head_address,
        "owner": "ebpfos-placed-fault-region-publication",
        "donor_resource": False, "native_fallback": 0,
    }


def place_upstream_jit_native(args: argparse.Namespace, buffer: bytearray,
                              segments: list[dict[str, Any]],
                              virtual_base: int,
                              fault_sink: bool = False) \
        -> dict[str, Any] | None:
    """Place every independently verified entrypoint's native code.

    Each member is placed as its own `rx` segment at its own page offset,
    exactly as a lone artifact is.  That is what keeps the JIT's own semantics
    intact across a set: every intra-program `rel32` stays inside the export
    that emitted it, each export keeps the alignment the compiler guest gave
    it, and one member's fault-fixup state cannot be satisfied by another's.
    Merging them into a shared segment would break all three.

    A set is therefore N independent placements rather than a packed one, and
    the members are placed in the order the set publishes them so the image
    layout follows the published order rather than a filesystem one.
    """
    single = getattr(args, "upstream_jit_artifact", None)
    members_path = getattr(args, "upstream_jit_artifact_set", None)
    if single and members_path:
        fail("place either one upstream JIT artifact or a published set")
    bindings_path = getattr(args, "upstream_jit_bindings", None)
    if single:
        if not getattr(args, "upstream_jit_request", None):
            fail("placing upstream JIT native code needs its request")
        return place_one_upstream_jit_artifact(
            single, args.upstream_jit_request, bindings_path, fault_sink,
            buffer, segments, virtual_base, "successor-upstream-jit-native")
    if not members_path:
        return None
    members = upstream_jit_native_members(members_path)
    placed = []
    for member in members:
        record = place_one_upstream_jit_artifact(
            member["artifact"], member["request"], bindings_path, fault_sink,
            buffer, segments, virtual_base,
            "successor-upstream-jit-native-%016x" % member["role_type"])
        record["component_identity"] = member["component_identity"]
        record["role_type"] = member["role_type"]
        placed.append(record)
    entry_capable = [record for record in placed
                     if record.get("entry_capable")]
    return {
        "members": placed,
        "member_count": len(placed),
        "entry_capable_members": len(entry_capable),
        "native_bytes": sum(record["segment_bytes"] for record in placed),
        # Saying how many members can actually be entered, and what blocks
        # the rest, keeps a set that placed cleanly but has no enterable
        # program from reading as one that does.
        "entry_image_addresses": [
            {"component_identity": record["component_identity"],
             "role_type": record["role_type"],
             "entry_image_address": record.get("entry_image_address"),
             "entry_capable": bool(record.get("entry_capable")),
             "entry_blocked_by": record.get("entry_blocked_by")}
            for record in placed],
    }


def publish_upstream_jit_programs(
        buffer: bytearray, executor_names: Mapping[str, int],
        programs: Sequence[Mapping[str, Any]] | None,
        placed: Mapping[str, Any] | None) -> None:
    """Bind the existing program-set ordinal to its verified JIT operands."""
    if programs is None:
        return
    records = placed.get("members") if placed is not None else None
    if not isinstance(records, list) or len(records) != len(programs):
        fail("placed JIT members differ from the entrypoint program set")
    count_offset = executor_names.get("__ebpfos_successor_jit_program_count")
    entries_offset = executor_names.get("__ebpfos_successor_jit_programs")
    if count_offset is None or entries_offset is None or len(records) > 64:
        fail("successor JIT program array is absent or too small")
    for ordinal, (program, record) in enumerate(zip(programs, records)):
        if (program["component_identity"] != record["component_identity"] or
                program["role_type"] != record["role_type"] or
                program["content_digest"].removeprefix("sha256:") !=
                record["artifact_sha256"].removeprefix("sha256:") or
                program["request_digest"].removeprefix("sha256:") !=
                record["request_sha256"].removeprefix("sha256:")):
            fail("placed JIT member differs from its published ordinal")
        if (not program["binding"]["upstream_execution_claim_allowed"] or
                program["binding"]["projected_call_sites"] != 0):
            fail("published JIT member still contains projected calls")
        if not record["entry_capable"]:
            fail("published JIT member is not enterable: " +
                 ", ".join(record["entry_blocked_by"]))
        write_unsigned(buffer, entries_offset + ordinal * 16,
                       record["entry_image_address"], 8,
                       "published JIT entry")
        write_unsigned(buffer, entries_offset + ordinal * 16 + 8,
                       record["insnsi_image_address"], 8,
                       "published JIT instructions")
    write_unsigned(buffer, count_offset, len(records), 8,
                   "published JIT program count")


def direct_jit_launch(request_path: str | None,
                      binding: Mapping[str, Any] | None,
                      placed: Mapping[str, Any] | None,
                      launch_component: Mapping[str, Any],
                      programs: Sequence[Mapping[str, Any]] | None = None) \
        -> dict[str, int] | None:
    """Select the verified launch entry from its existing program placement."""
    if placed is not None and "members" in placed:
        for program, record in zip(programs or (), placed["members"]):
            if program["component_identity"] == launch_component["id"]:
                return {
                    "entry": record["entry_image_address"],
                    "insnsi": record["insnsi_image_address"],
                }
        return None
    if (not request_path or binding is None or placed is None or
            not placed.get("entry_capable") or
            not binding.get("upstream_execution_claim_allowed") or
            binding.get("projected_call_sites") != 0):
        return None
    request = pathlib.Path(request_path)
    manifest_path = request.with_name("upstream-jit-request.manifest.json")
    if not manifest_path.is_file():
        return None
    manifest = json.loads(manifest_path.read_bytes())
    artifact = manifest.get("artifacts", {}).get(
        "upstream-jit-request.bin", {})
    if (binding.get("request_manifest_sha256") !=
            source_component.sha256_file(manifest_path) or
            artifact.get("sha256") != source_component.sha256_file(request)):
        fail("launch JIT root is not bound to the verified request")
    root = manifest.get("aggregate_root", {})
    if (root.get("root_symbol") != BUSYBOX_LAUNCH_SYMBOL or
            root.get("root_component_identity") != launch_component["id"]):
        return None
    return {
        "entry": placed["entry_image_address"],
        "insnsi": placed["insnsi_image_address"],
    }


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
    if start & (PAGE_BYTES - 1):
        fail("compiled successor __per_cpu_start is not page aligned")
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


def linux_buddy_blocks(first_pfn: int, start_page: int,
                       pages: int) -> list[tuple[int, int]]:
    """Partition one successor-owned PFN interval into aligned buddy heads."""
    if first_pfn < 0 or start_page < 0 or pages <= 0:
        fail("successor Linux buddy interval is invalid")
    cursor = start_page
    end = start_page + pages
    blocks = []
    while cursor < end:
        order = min(LINUX_MAX_PAGE_ORDER,
                    (end - cursor).bit_length() - 1)
        while order and (first_pfn + cursor) & ((1 << order) - 1):
            order -= 1
        blocks.append((cursor, order))
        cursor += 1 << order
    if sum(1 << order for _, order in blocks) != pages:
        fail("successor Linux buddy partition lost pages")
    return blocks


def compiled_kmalloc_sizes(ir_path: pathlib.Path) -> dict[int, int]:
    """Read size classes from authenticated LLVM, never infer pointer identity."""
    source = ir_path.read_text()
    if not re.search(r"^%struct\.kmalloc_info_struct = type \{ \[1 x ptr\], i32 \}$",
                     source, re.MULTILINE):
        fail("compiled kmalloc_info layout is unsupported")
    roots = re.findall(r"^@kmalloc_caches = [^\n]*?global \[1 x \[(\d+) x ptr\]\] ",
                       source, re.MULTILINE)
    tables = re.findall(r"^@kmalloc_info = [^\n]*?constant \[(\d+) x "
                        r"%struct\.kmalloc_info_struct\] \[(.*)\], section ",
                        source, re.MULTILINE)
    if len(roots) != 1 or len(tables) != 1:
        fail("compiled kmalloc size table or root is absent or ambiguous")
    count = int(roots[0])
    declared, body = tables[0]
    entries = source_component.split_arguments(body)
    if len(entries) != int(declared) or count < 2 or count > len(entries):
        fail("compiled kmalloc size table extent differs from its root")
    sizes = []
    for entry in entries:
        match = re.fullmatch(r"%struct\.kmalloc_info_struct \{ (.*) \}", entry.strip())
        if not match:
            fail("compiled kmalloc size entry is not a constant structure")
        fields = source_component.split_arguments(match[1])
        if len(fields) != 2 or not re.fullmatch(r"\[1 x ptr\] \[.*\]", fields[0].strip()):
            fail("compiled kmalloc size entry layout differs")
        size = re.fullmatch(r"i32 ([0-9]+)", fields[1].strip())
        if not size or int(size[1]) > 0xffffffff:
            fail("compiled kmalloc object size is not an unsigned constant")
        sizes.append(int(size[1]))
    if sizes[0] != 0 or any(size < 8 or size > 8192 for size in sizes[1:count]):
        fail("compiled kmalloc size class is unsupported by this runtime")
    return dict(enumerate(sizes[1:count], 1))


def compiled_cache_specs(ir_path: pathlib.Path) -> list[dict[str, Any]]:
    """Extract constant Linux kmem-cache creation bindings from linked LLVM."""
    source = ir_path.read_text()
    found: dict[str, tuple[int, str | None]] = {}
    for function in re.split(r"(?=^define )", source, flags=re.MULTILINE):
        ctor_slots = {
            match.group(1): match.group(2)
            for match in re.finditer(
                r"^\s*(%[A-Za-z0-9._]+) = getelementptr inbounds "
                r"%struct\.kmem_cache_args, ptr "
                r"(%[A-Za-z0-9._]+), i64 0, i32 5",
                function, flags=re.MULTILINE)
        }
        ctor_by_args = {}
        for match in re.finditer(
                r"^\s*store ptr @([A-Za-z0-9_.$]+), ptr "
                r"(%[A-Za-z0-9._]+)", function, flags=re.MULTILINE):
            argument = ctor_slots.get(match.group(2))
            if argument is not None:
                ctor_by_args[argument] = match.group(1)
        calls = {
            match.group(1): (int(match.group(2)),
                             ctor_by_args.get(match.group(3)))
            for match in re.finditer(
                r"^\s*(%[A-Za-z0-9._]+) = (?:tail )?call ptr "
                r"@__kmem_cache_create_args\([^\n]*?i32 noundef ([0-9]+), "
                r"ptr(?: [^,]*)? (%[A-Za-z0-9._]+), i32",
                function, flags=re.MULTILINE)
        }
        for match in re.finditer(
                r"^\s*store ptr (%[A-Za-z0-9._]+), ptr "
                r"@([A-Za-z0-9_.$]+)", function, flags=re.MULTILINE):
            binding = calls.get(match.group(1))
            if binding is None:
                continue
            name = match.group(2)
            previous = found.setdefault(name, binding)
            if previous != binding:
                fail(f"compiled cache binding is ambiguous: {name}")
    if "__names_cache" not in found or any(
            size < 8 or size > 8192 for size, _ in found.values()):
        fail("compiled Linux cache creation closure is incomplete")
    return [{
        "id": source_component.stable_id(
            "tinyconfig-successor-compiled-cache-spec-v1", name, size,
            constructor),
        "name": name, "object_bytes": size, "constructor": constructor,
        "source": "authenticated-linked-llvm-kmem-cache-create",
    } for name, (size, constructor) in sorted(found.items())]


def compiled_percpu_counter_specs(ir_path: pathlib.Path) -> list[dict[str, Any]]:
    """Extract standalone Linux percpu_counter roots from linked LLVM."""
    source = ir_path.read_text()
    names = sorted(set(re.findall(
        r"^@([A-Za-z0-9_.$]+)\s*=\s*[^\n]*\bglobal\s+"
        r"%struct\.percpu_counter\s+(?:zeroinitializer|\{)",
        source, flags=re.MULTILINE)))
    if "nr_files" not in names:
        fail("compiled Linux percpu-counter closure is incomplete")
    return [{
        "id": source_component.stable_id(
            "tinyconfig-successor-compiled-percpu-counter-spec-v1", name),
        "name": name,
        "source": "authenticated-linked-llvm-percpu-counter-global",
    } for name in names]


def compiled_list_lru_specs(ir_path: pathlib.Path) -> list[dict[str, Any]]:
    """Extract global list_lru roots selected by compiled init functions."""
    source = ir_path.read_text()
    names = sorted(set(re.findall(
        r"@__list_lru_init\(ptr(?: [^,]*)? @([A-Za-z0-9_.$]+),",
        source)))
    if not names:
        fail("compiled Linux list_lru initialization closure is absent")
    return [{
        "id": source_component.stable_id(
            "tinyconfig-successor-compiled-list-lru-spec-v1", name),
        "name": name,
        "source": "authenticated-linked-llvm-list-lru-init",
    } for name in names]


def compiled_sparsemem_profile(
        ir_path: pathlib.Path, mem_section_layout: Mapping[str, Any],
        usage_layout: Mapping[str, Any]) -> dict[str, int]:
    """Derive the active sparsemem geometry from canonical LLVM and DWARF."""
    source = ir_path.read_text()
    match = re.search(
        r"^define [^\n]*@pfn_valid\([^\n]*\)[^{]*\{(?P<body>.*?)^\}",
        source, flags=re.MULTILINE | re.DOTALL)
    usage_size_match = re.search(
        r"^define [^\n]*@mem_section_usage_size\([^\n]*\)[^{]*\{\s*"
        r"ret i64 ([0-9]+),[^\n]*\n\}", source,
        flags=re.MULTILINE)
    section_bytes = mem_section_layout["bytes"]
    sections_per_root = PAGE_BYTES // section_bytes
    if (match is None or usage_size_match is None or
            section_bytes < 16 or PAGE_BYTES % section_bytes or
            sections_per_root & (sections_per_root - 1)):
        fail("compiled Linux sparsemem closure is incomplete")
    root_bits = sections_per_root.bit_length() - 1
    body = match.group("body")
    shifts = set(int(value) for value in re.findall(
        r"lshr i64 [^,\n]+, ([0-9]+)", body))
    masks = set(int(value) for value in re.findall(
        r"and i64 [^,\n]+, ([0-9]+)", body))
    candidates = sorted(
        value for value in shifts
        if value + root_bits in shifts and sections_per_root - 1 in masks)
    subsection = usage_layout["members"].get("subsection_map", {})
    pageblock = usage_layout["members"].get("pageblock_flags", {})
    subsection_words = subsection.get("array_count")
    usage_bytes = int(usage_size_match.group(1))
    if (len(candidates) != 1 or subsection_words is None or
            subsection_words < 1 or subsection_words & (subsection_words - 1) or
            pageblock.get("offset") is None or
            usage_bytes < pageblock["offset"] or usage_bytes & 7):
        fail("compiled Linux sparsemem geometry is ambiguous")
    subsection_count = subsection_words * 64
    if subsection_count & (subsection_count - 1):
        fail("compiled Linux sparsemem subsection geometry is invalid")
    pfn_section_shift = candidates[0]
    subsection_bits = subsection_count.bit_length() - 1
    if pfn_section_shift <= subsection_bits:
        fail("compiled Linux sparsemem subsection shift is invalid")
    return {
        "pfn_section_shift": pfn_section_shift,
        "sections_per_root": sections_per_root,
        "root_bits": root_bits,
        "usage_bytes": usage_bytes,
        "subsection_count": subsection_count,
        "subsection_pfn_shift": pfn_section_shift - subsection_bits,
    }


def zero_self_list_constructor(raw: bytes, address: int,
                               memset_address: int,
                               object_bytes: int) -> list[int] | None:
    """Recognize a compiled zero-fill constructor with one self-list head."""
    if len(raw) != 80 or len(raw) % 8:
        return None
    insns = [struct.unpack_from("<BBhi", raw, offset)
             for offset in range(0, len(raw), 8)]
    expected = (
        (0xbf, 0x16, 0, 0),
        (0xb7, 0x02, 0, 0),
        (0xb7, 0x03, 0, object_bytes),
        (0xb7, 0x04, 0, 0),
    )
    if tuple(insns[:4]) != expected or insns[4][0] != 0x85:
        return None
    call_target = address + 5 * 8 + insns[4][3] * 8
    if call_target != memset_address or insns[5] != (0xbf, 0x61, 0, 0) or \
            insns[6][0:3] != (0x07, 0x01, 0) or \
            insns[7][0:2] != (0x7b, 0x16) or \
            insns[8][0:2] != (0x7b, 0x16) or \
            insns[9] != (0x95, 0, 0, 0):
        return None
    list_offset = insns[6][3]
    if (list_offset < 0 or list_offset + 16 > object_bytes or
            insns[7][2] != list_offset or
            insns[8][2] != list_offset + 8 or
            insns[7][3] or insns[8][3]):
        return None
    return [list_offset]


def percpu_padding_slot(buffer: bytes | bytearray, template_offset: int,
                        template_bytes: int,
                        runtime_symbols: Sequence[Mapping[str, Any]],
                        relocation_offsets: Sequence[int], bytes_count: int,
                        alignment: int = 8) -> int:
    """Reserve typed dynamic-percpu backing in compiled alignment padding."""
    occupied = []
    template_end = template_offset + template_bytes
    for value in runtime_symbols:
        start = value["virtual_offset"]
        end = start + value["bytes"]
        if value["bytes"] and template_offset <= start < end <= template_end:
            occupied.append((start - template_offset, end - template_offset))
    occupied.extend((value, value + 8) for value in relocation_offsets)
    occupied.sort()
    cursor = 0
    for start, end in [*occupied, (template_bytes, template_bytes)]:
        candidate = align_up(cursor, alignment)
        if (candidate + bytes_count <= start and
                buffer[template_offset + candidate:
                       template_offset + candidate + bytes_count] ==
                b"\0" * bytes_count):
            return candidate
        cursor = max(cursor, end)
    fail("compiled per-CPU unit has no typed dynamic-state padding")


def write_generated_function_pointer(buffer: bytearray, offset: int,
        function: Mapping[str, Any], segment: Mapping[str, Any], virtual_base: int) -> dict[str, Any]:
    """Certify the exact generated field when writing an authenticated function."""
    if (function.get("implementation") != "canonical-bpf" or
            function.get("symbol_type") != whole_image.STT_FUNC or function.get("donor_resource") is not False or
            type(function.get("bytes")) is not int or function["bytes"] <= 0 or function["bytes"] % 8 or
            type(function.get("virtual_offset")) is not int or function["virtual_offset"] % 8 or
            function.get("virtual_address") != virtual_base + function["virtual_offset"] or
            not 0 <= function["virtual_offset"] <= len(buffer) - function["bytes"] or
            not 0 <= function["virtual_address"] < 1 << 64 or
            segment.get("permissions") != "rw" or segment.get("donor_resource") is not False or
            type(offset) is not int or offset % 8 or
            not segment["virtual_offset"] <= offset <= segment["virtual_offset"] + segment["bytes"] - 8):
        fail("generated function pointer field lacks exact owned identity")
    record = {"contract": "generated-function-pointer-field-v1", "field_offset": offset,
              "segment_id": segment["id"], "function_id": function["id"],
              "function_name": function["name"], "function_section_id": function["section_id"],
              "function_bytes": function["bytes"], "applied_value": function["virtual_address"],
              "native_fallback": 0}
    record["id"] = source_component.stable_id(
        "generated-function-pointer-field-v1", json.dumps(record, sort_keys=True, separators=(",", ":")))
    write_unsigned(buffer, offset, function["virtual_address"], 8, "generated function pointer")
    return record


def cache_percpu_extent(template_bytes: int, deltas: Sequence[int]) -> int:
    """Reserve the source per-CPU address translation without overlapping bands."""
    if (type(template_bytes) is not int or template_bytes <= 0 or not deltas or
            deltas[0] != 0 or any(type(d) is not int or d < 0 or d % 64 for d in deltas)):
        fail("cache per-CPU metadata layout is invalid")
    ordered = sorted(deltas)
    if any(left + template_bytes > right for left, right in zip(ordered, ordered[1:])):
        fail("cache per-CPU metadata instances overlap")
    return ordered[-1] + template_bytes


def cache_pool_geometry(object_bytes: int, requested: int, cpus: int,
                        constructor: bool = False) -> dict[str, int]:
    """Use complete Linux slabs, partitioned into equally sized CPU sheaves."""
    if any(type(x) is not int or x <= 0 for x in (object_bytes, requested, cpus)):
        fail("cache pool geometry is invalid")
    # Match SLUB calculate_sizes() for this cold, non-debug cache profile.
    # Constructor state must survive a trip through the slab freelist. Its
    # link is outside the payload, while ordinary caches use the middle word.
    inuse = align_up(object_bytes, 8)
    freepointer = inuse if constructor else (object_bytes // 2) & ~7
    stride = align_up(inuse + (8 if constructor else 0), 16)
    order = max(0, (stride - 1).bit_length() - 12)
    folio_bytes = PAGE_BYTES << order
    objects = folio_bytes // stride
    folios = ((requested + objects * cpus - 1) // (objects * cpus)) * cpus
    return {"object_stride": stride, "inuse": inuse,
            "freepointer_offset": freepointer, "folio_order": order,
            "folio_bytes": folio_bytes, "objects_per_folio": objects,
            "folio_count": folios, "capacity": folios * objects,
            "requested_capacity": requested, "object_arena_bytes": folios * folio_bytes}


def initialize_slab_folios(buffer: bytearray, plan: Mapping[str, Any],
        vmemmap_offset: int, virtual_base: int, cache_address: int,
        layouts: Mapping[str, int], mask_compound: bool, tail_mapping: int) -> None:
    """Seed Linux full-slab accounting and the matching compound page topology."""
    order = plan["folio_order"]
    nr_pages = 1 << order
    first_page = plan["object_arena_offset"] // PAGE_BYTES
    for folio in range(plan["folio_count"]):
        head = vmemmap_offset + (first_page + folio * nr_pages) * 64
        head_address = virtual_base + head
        for tail_index in range(1, nr_pages):
            tail = head + tail_index * 64
            info = (((1 << 64) - (64 << order)) | 1) if mask_compound else head_address | 1
            if mask_compound and head_address % (64 << order):
                fail("compound mask head is not naturally aligned")
            write_unsigned(buffer, tail + layouts["compound_info"], info, 8, "slab compound head")
            write_unsigned(buffer, tail + layouts["mapping"], tail_mapping, 8, "slab tail mapping")
        if order:
            write_unsigned(buffer, head + layouts["flags"], 1 << 6, 8, "slab PG_head")
            write_unsigned(buffer, head + layouts["_flags_1"], order, 8, "slab folio order")
            for name in ("_large_mapcount", "_entire_mapcount"):
                write_unsigned(buffer, head + layouts[name], 0xffffffff, 4, "slab folio " + name)
            if "_nr_pages" in layouts:
                write_unsigned(buffer, head + layouts["_nr_pages"], nr_pages, 4, "slab folio page count")
            if "_mm_id_mapcount" in layouts:
                write_unsigned(buffer, head + layouts["_mm_id_mapcount"], (1 << 64) - 1, 8, "slab folio mm ids")
            if order > 1:
                address = head_address + layouts["_deferred_list"]
                for delta in (0, 8):
                    write_unsigned(buffer, head + layouts["_deferred_list"] + delta, address, 8, "slab deferred list")
        write_unsigned(buffer, head + layouts["slab_cache"], cache_address, 8, "slab cache owner")
        write_unsigned(buffer, head + layouts["__page_type"], 0xf5000000, 4, "slab page type")
        write_unsigned(buffer, head + layouts["__page_refcount"], 0, 4, "slab head refcount")
        objects = plan["objects_per_folio"]
        # Objects parked in sheaves are allocated from the slab's perspective.
        write_unsigned(buffer, head + layouts["counters"], objects | (objects << 16), 8, "slab full counters")


def cache_object_offset(plan: Mapping[str, Any], index: int) -> int:
    if not 0 <= index < plan["capacity"]:
        fail("cache object index escapes pool")
    folio, slot = divmod(index, plan["objects_per_folio"])
    return folio * plan["folio_bytes"] + slot * plan["object_stride"]


def initialize_cache_cpu_sheaves(buffer: bytearray, plan: Mapping[str, Any],
        deltas: Sequence[int], state_offset: int, virtual_base: int,
        cache_address: int, object_base: int, pcs_layout: Mapping[str, Any],
        sheaf_layout: Mapping[str, Any]) -> list[dict[str, int]]:
    """Populate disjoint cold per-CPU object slices; retain total pool capacity."""
    total = plan["capacity"]
    if (type(total) is not int or total <= 0 or not deltas or total % len(deltas)):
        fail("cache object pool cannot be divided equally across CPUs")
    capacity = total // len(deltas)
    result = []
    for cpu, delta in enumerate(deltas):
        pcs = state_offset + plan["sheaves_offset"] + delta
        sheaf = state_offset + plan["sheaf_offset"] + delta
        first = cpu * capacity
        write_unsigned(buffer, pcs + pcs_layout["members"]["main"]["offset"],
                       virtual_base + sheaf, 8, "successor per-CPU cache main sheaf")
        # Regular main sheaves use cache.sheaf_capacity; the union capacity
        # belongs only to exported prefilled sheaves (otherwise barn_list/RCU).
        for member, value, width in (("cache", cache_address, 8),
                                      ("size", capacity, 4)):
            write_unsigned(buffer, sheaf + sheaf_layout["members"][member]["offset"],
                           value, width, "successor per-CPU sheaf " + member)
        objects = sheaf + sheaf_layout["members"]["objects"]["offset"]
        for index in range(capacity):
            write_unsigned(buffer, objects + index * 8,
                           object_base + cache_object_offset(plan, first + index), 8,
                           "successor per-CPU cache object")
        result.append({"cpu": cpu, "percpu_delta": delta,
                       "cpu_sheaves": virtual_base + pcs, "main_sheaf": virtual_base + sheaf,
                       "object_first": first, "capacity": capacity})
    return result


def cache_capacity(object_bytes: int) -> int:
    if object_bytes <= 512:
        return 256
    if object_bytes <= 2048:
        return 128
    if object_bytes <= 4096:
        return 64
    return 32


def successor_busybox_elf(raw: bytes, source: str) -> dict[str, Any]:
    """Validate the static BusyBox ELF consumed by successor exec."""
    if len(raw) < 64 or raw[:4] != b"\x7fELF":
        fail("successor BusyBox is not ELF64")
    header = struct.unpack_from("<16sHHIQQQIHHHHHH", raw, 0)
    if (raw[4:6] != b"\x02\x01" or header[1] != whole_image.ET_EXEC or
            header[2] != whole_image.EM_X86_64 or header[9] != 56 or
            not header[10]):
        fail("successor BusyBox is not one static x86_64 ET_EXEC")
    load_segments = []
    for index in range(header[10]):
        offset = header[5] + index * header[9]
        if offset < 0 or 56 > len(raw) - offset:
            fail("successor BusyBox program headers are truncated")
        kind, flags, file_offset, virtual, physical, file_bytes, memory_bytes, \
            alignment = struct.unpack_from("<IIQQQQQQ", raw, offset)
        if kind == 3:
            fail("successor BusyBox contains a dynamic interpreter")
        if kind != 1:
            continue
        if (not memory_bytes or file_bytes > memory_bytes or
                file_offset > len(raw) or file_bytes > len(raw) - file_offset or
                flags & 3 == 3 or alignment < PAGE_BYTES or
                alignment & (alignment - 1)):
            fail("successor BusyBox PT_LOAD authority is malformed")
        load_segments.append({
            "index": index, "file_offset": file_offset,
            "virtual_address": virtual, "physical_address": physical,
            "file_bytes": file_bytes, "memory_bytes": memory_bytes,
            "alignment": alignment,
            "permissions": ("r" + ("w" if flags & 2 else "") +
                            ("x" if flags & 1 else "")),
        })
    if (not load_segments or not any(
            value["virtual_address"] <= header[4] <
            value["virtual_address"] + value["memory_bytes"] and
            "x" in value["permissions"] for value in load_segments)):
        fail("successor BusyBox entry lacks an executable PT_LOAD")
    return {
        "path": "/bin/busybox", "source": source,
        "source_sha256": source_component.sha256_bytes(raw),
        "elf_bytes": len(raw), "elf_entry": header[4],
        "load_segments": load_segments,
    }


def newc_entry(name: str, mode: int, data: bytes, inode: int,
               links: int) -> bytes:
    name_raw = name.encode("utf-8") + b"\0"
    fields = (inode, mode, 0, 0, links, 0, len(data), 0, 0, 0, 0,
              len(name_raw), 0)
    record = b"070701" + b"".join(
        f"{value:08x}".encode("ascii") for value in fields) + name_raw
    record += b"\0" * (-len(record) & 3)
    record += data
    record += b"\0" * (-len(record) & 3)
    return record


def successor_busybox_initramfs(path: pathlib.Path) \
        -> tuple[bytes, dict[str, Any]]:
    """Build the legacy deterministic BusyBox-only newc archive."""
    if not path.is_file() or path.is_symlink():
        fail("successor BusyBox must be one regular static ELF")
    raw = path.read_bytes()
    lineage = successor_busybox_elf(raw, str(path))
    archive = (newc_entry(".", 0o040755, b"", 1, 2) +
               newc_entry("bin", 0o040755, b"", 2, 2) +
               newc_entry("bin/busybox", 0o100755, raw, 3, 1) +
               newc_entry("TRAILER!!!", 0, b"", 0, 1))
    lineage.update({
        "format_version": FORMAT_VERSION,
        "archive_sha256": source_component.sha256_bytes(archive),
        "archive_bytes": len(archive),
        "owner": "successor-initramfs", "donor_resource": False,
        "native_fallback": 0,
    })
    return archive, lineage


def successor_immutable_initramfs(directory: pathlib.Path) \
        -> tuple[bytes, dict[str, Any]]:
    """Validate an immutable ramfs artifact and serialize deterministic newc."""
    manifest, manifest_sha = authenticated_manifest(
        directory, "immutable-ramfs.manifest.json",
        "ebpfos-target-immutable-ramfs")
    if (set(manifest) != {
            "artifact_kind", "artifacts", "boundary", "counts", "files",
            "format_version", "inputs", "packing",
            "successor_ownership_complete"} or
            manifest.get("successor_ownership_complete") is not True or
            manifest.get("boundary") != {
                "directories": "explicit", "directory_mode": 0o555,
                "donor_resource": False, "immutable": True,
                "native_fallback": 0, "owner": "successor-immutable-ramfs",
                "path_lookup": "canonical-absolute-posix"} or
            manifest.get("packing") != {
                "alignment": target_immutable_ramfs.ALIGNMENT,
                "byte_order": "little"} or
            set(manifest.get("artifacts", {})) != {
                "immutable-ramfs.bin", "immutable-ramfs.ndjson"}):
        fail("immutable ramfs manifest boundary differs")
    image_path = artifact(directory, manifest, "immutable-ramfs.bin")
    image = image_path.read_bytes()
    table_path = artifact(
        directory, manifest, "immutable-ramfs.ndjson", records=True)
    table = target_component_graph.load_records(
        table_path,
        manifest["artifacts"]["immutable-ramfs.ndjson"]["records"])
    paths = [value.get("path") for value in table]
    if paths != sorted(paths) or len(paths) != len(set(paths)):
        fail("immutable ramfs record paths are not canonical and unique")

    directories = []
    regular = []
    # Hardlinked regular files share one amortized image extent.  Collect
    # each distinct extent, then require them to tile the image exactly.
    extents: dict[tuple[int, int], tuple[str, int]] = {}
    for value in table:
        path = value.get("path")
        if path != "/":
            target_immutable_ramfs.canonical_ramfs_path(path)
        path_identity = source_component.sha256_bytes(
            b"ebpfos-immutable-ramfs-path-v1\0" + path.encode("utf-8"))
        common = {
            "donor_resource": False, "immutable": True,
            "native_fallback": 0, "owner": "successor-immutable-ramfs",
            "path": path, "path_identity": path_identity,
        }
        if value.get("kind") == "directory":
            identity = source_component.sha256_bytes(source_component.canonical({
                "artifact_kind": "ebpfos-immutable-ramfs-directory",
                "format_version": FORMAT_VERSION, "mode": 0o555,
                "path_identity": path_identity,
            }))
            if value != {**common, "id": identity, "kind": "directory",
                         "mode": 0o555}:
                fail("immutable ramfs directory record differs")
            directories.append(value)
            continue
        if value.get("kind") != "regular":
            fail("immutable ramfs record kind differs")
        mode = value.get("mode")
        offset = value.get("image_offset")
        size = value.get("size")
        if (isinstance(offset, bool) or not isinstance(offset, int) or
                isinstance(size, bool) or not isinstance(size, int) or
                mode not in target_immutable_ramfs.IMMUTABLE_MODES or
                size < 0 or offset < 0 or offset > len(image) or
                size > len(image) - offset):
            fail("immutable ramfs regular-file extent differs")
        data = image[offset:offset + size]
        content_identity = source_component.sha256_bytes(data)
        # Hardlinked regular files alias one amortized image extent; every
        # path naming that extent must agree on its bytes and mode.
        key = (offset, size)
        alias = extents.get(key)
        if alias is not None:
            if alias != (content_identity, mode):
                fail("immutable ramfs hardlink alias differs")
        else:
            extents[key] = (content_identity, mode)
        identity = source_component.sha256_bytes(source_component.canonical({
            "artifact_kind": "ebpfos-immutable-ramfs-regular-file",
            "content_identity": content_identity,
            "format_version": FORMAT_VERSION, "mode": mode,
            "path_identity": path_identity,
        }))
        if value != {
                **common, "content_identity": content_identity, "id": identity,
                "image_offset": offset, "kind": "regular", "mode": mode,
                "size": size}:
            fail("immutable ramfs regular-file record differs")
        regular.append((value, data))
    cursor = 0
    for (offset, size), _ in sorted(extents.items()):
        if offset != align_up(cursor, target_immutable_ramfs.ALIGNMENT) or \
                any(image[cursor:offset]):
            fail("immutable ramfs extent tiling differs")
        cursor = offset + size
    if cursor != len(image):
        fail("immutable ramfs image has trailing unowned bytes")

    inferred_directories = {"/"}
    for value, _ in regular:
        parts = value["path"].split("/")[1:]
        for end in range(1, len(parts)):
            inferred_directories.add("/" + "/".join(parts[:end]))
    if {value["path"] for value in directories} != inferred_directories:
        fail("immutable ramfs directory closure differs")
    counts = manifest.get("counts")
    data_bytes = sum(size for _, size in extents)
    if counts != {
            "data_bytes": data_bytes,
            "directories": len(directories), "donor_resources": 0,
            "entries": len(table), "files": len(regular),
            "native_fallback": 0, "unknown": 0}:
        fail("immutable ramfs manifest counts differ")

    manifest_files = manifest.get("files")
    expected_files = []
    for value, _ in regular:
        matches = [item for item in manifest_files
                   if isinstance(item, dict) and item.get("path") == value["path"]]
        if len(matches) != 1:
            fail("immutable ramfs manifest file lineage differs")
        source = target_immutable_ramfs.canonical_source_path(
            matches[0].get("source"))
        expected = {
            "content_identity": value["content_identity"],
            "mode": value["mode"], "path": value["path"],
            "path_identity": value["path_identity"],
            "source": source.as_posix(),
        }
        if "link" in matches[0]:
            expected["link"] = target_immutable_ramfs.canonical_ramfs_path(
                matches[0]["link"])
        expected_files.append(expected)
    if manifest_files != expected_files:
        fail("immutable ramfs manifest file lineage differs")

    child_directories = collections.Counter()
    for value in directories:
        if value["path"] == "/":
            continue
        parent = value["path"].rsplit("/", 1)[0] or "/"
        child_directories[parent] += 1
    data_by_path = {value["path"]: data for value, data in regular}
    # Group table entries by amortized extent; table order is sorted by path,
    # so the first member of each group is the entry that carries the bytes.
    group_first: dict[tuple[int, int], int] = {}
    group_size: collections.Counter[tuple[int, int]] = collections.Counter()
    for inode, value in enumerate(table, 1):
        if value["kind"] != "regular":
            continue
        key = (value["image_offset"], value["size"])
        group_first.setdefault(key, inode)
        group_size[key] += 1
    archive = bytearray()
    for inode, value in enumerate(table, 1):
        path = value["path"]
        name = "." if path == "/" else path.removeprefix("/")
        if value["kind"] == "directory":
            mode = 0o040000 | value["mode"]
            data = b""
            links = 2 + child_directories[path]
            entry_inode = inode
        else:
            mode = 0o100000 | value["mode"]
            key = (value["image_offset"], value["size"])
            # Every member of a link group names the same inode and an
            # nlink>=2 count so the compiled initramfs maybe_link() resolves
            # it to a real hardlink; only the first member carries the bytes.
            entry_inode = group_first[key]
            links = group_size[key]
            data = data_by_path[path] if entry_inode == inode else b""
        archive.extend(newc_entry(name, mode, data, entry_inode, links))
    archive.extend(newc_entry("TRAILER!!!", 0, b"", 0, 1))
    archive_raw = bytes(archive)
    busybox = data_by_path.get("/bin/busybox")
    if busybox is None:
        fail("immutable ramfs lacks /bin/busybox")
    lineage = successor_busybox_elf(
        busybox, "immutable-ramfs:/bin/busybox")
    lineage.update({
        "format_version": FORMAT_VERSION,
        "archive_sha256": source_component.sha256_bytes(archive_raw),
        "archive_bytes": len(archive_raw),
        "ramfs_manifest_sha256": manifest_sha,
        "ramfs_image_sha256": source_component.sha256_file(image_path),
        "ramfs_table_sha256": source_component.sha256_file(table_path),
        "ramfs_entries": len(table), "ramfs_files": len(regular),
        "ramfs_paths": paths,
        "owner": "successor-immutable-ramfs", "donor_resource": False,
        "native_fallback": 0,
    })
    return archive_raw, lineage


def successor_workload_fixture(path: pathlib.Path, workload_id: str) \
        -> dict[str, Any]:
    value = target_source_closure.load_canonical(path)
    if (set(value) != {"artifact_kind", "format_version", "requirements",
                       "runtime_proof", "workloads"} or
            value.get("artifact_kind") != "ebpfos-successor-workload-fixtures" or
            value.get("format_version") != FORMAT_VERSION or
            value.get("runtime_proof") is not False):
        fail("successor workload fixture envelope differs")
    requirements = value.get("requirements")
    if (not isinstance(requirements, dict) or set(requirements) != {
            "busybox_applets", "busybox_shell_applet_resolution",
            "ramfs_paths"} or
            requirements.get("busybox_shell_applet_resolution") !=
            "PATH-applet-link" or
            not all(isinstance(item, list) and item and
                    all(isinstance(entry, str) and entry for entry in item)
                    for item in (requirements.get("busybox_applets"),
                                 requirements.get("ramfs_paths")))):
        fail("successor workload fixture requirements differ")
    # A BusyBox shell resolves an applet by executing PATH/<applet>, but only
    # for the script it runs via -c; an applet named directly as argv[0] is
    # dispatched by BusyBox itself and needs no separate ramfs path.  Require
    # a path for every applet a declared shell script invokes.  This does not
    # try to model which applets ash implements as builtins: the archive
    # exposes them as hardlinks to /bin/busybox, so satisfying the rule costs
    # a zero-length entry and keeps the contract simple and conservative.
    ramfs_paths = set(requirements["ramfs_paths"])
    applets = set(requirements["busybox_applets"])
    invoked: set[str] = set()
    for item in value.get("workloads", []):
        execution = item.get("exec") if isinstance(item, dict) else None
        argv = execution.get("argv") if isinstance(execution, dict) else None
        if not isinstance(argv, list) or "-c" not in argv:
            continue
        for token in argv[argv.index("-c") + 1:]:
            if isinstance(token, str):
                invoked.update(word for word in re.split(r"[^\w.-]+", token)
                               if word in applets)
    required = {"/bin/" + name for name in invoked}
    required.add("/bin/busybox")
    if not required.issubset(ramfs_paths):
        fail("successor workload applet paths are absent from the ramfs")
    selected = [item for item in value.get("workloads", [])
                if isinstance(item, dict) and item.get("id") == workload_id]
    if len(selected) != 1:
        fail("successor workload fixture selection differs")
    workload = selected[0]
    if set(workload) != {"exec", "id", "oracle"}:
        fail("successor workload fixture fields differ")
    execution = workload.get("exec")
    if (not isinstance(execution, dict) or
            set(execution) != {"argv", "env", "path"} or
            execution.get("path") not in requirements["ramfs_paths"] or
            not isinstance(execution.get("argv"), list) or
            not execution["argv"] or
            not all(isinstance(item, str) and item and "\0" not in item
                    for item in execution["argv"]) or
            not isinstance(execution.get("env"), list) or
            not all(isinstance(item, str) and "=" in item and
                    item.split("=", 1)[0] and "\0" not in item
                    for item in execution["env"])):
        fail("successor workload exec vector differs")
    target_immutable_ramfs.canonical_ramfs_path(execution["path"])
    oracle = workload["oracle"]
    exec_oracle = (isinstance(oracle, dict) and
                   set(oracle) == {"exit_status", "stderr", "stdout"} and
                   not isinstance(oracle.get("exit_status"), bool) and
                   isinstance(oracle.get("exit_status"), int) and
                   0 <= oracle["exit_status"] <= 255 and
                   isinstance(oracle.get("stdout"), str) and
                   isinstance(oracle.get("stderr"), str) and
                   "\0" not in oracle["stdout"] and
                   "\0" not in oracle["stderr"])
    marker_oracle = (isinstance(oracle, dict) and
                     set(oracle) == {"marker", "runtime_proof"} and
                     isinstance(oracle.get("marker"), str) and
                     bool(oracle["marker"]) and
                     "\0" not in oracle["marker"] and
                     oracle.get("runtime_proof") is False)
    if not exec_oracle and not marker_oracle:
        fail("successor workload oracle differs")
    return {
        "id": workload_id, "exec": execution, "oracle": oracle,
        "requirements": requirements, "runtime_proof": False,
        "fixture_sha256": source_component.sha256_file(path),
    }


def successor_launch_vector(workload: Mapping[str, Any],
                            virtual_address: int) \
        -> tuple[bytes, dict[str, Any]]:
    execution = workload.get("exec")
    if (not isinstance(execution, Mapping) or virtual_address < 0 or
            virtual_address >= 1 << 64):
        fail("successor workload launch vector input differs")
    raw = bytearray()
    offsets: dict[str, int] = {}

    def string(value: str) -> int:
        previous = offsets.get(value)
        if previous is not None:
            return previous
        encoded = value.encode("utf-8") + b"\0"
        offset = len(raw)
        raw.extend(encoded)
        offsets[value] = offset
        return offset

    path_offset = string(execution["path"])
    argv_offsets = [string(value) for value in execution["argv"]]
    env_offsets = [string(value) for value in execution["env"]]
    raw.extend(b"\0" * (-len(raw) & 7))
    argv_offset = len(raw)
    for offset in argv_offsets:
        raw.extend(struct.pack("<Q", virtual_address + offset))
    raw.extend(b"\0" * 8)
    envp_offset = len(raw)
    for offset in env_offsets:
        raw.extend(struct.pack("<Q", virtual_address + offset))
    raw.extend(b"\0" * 8)
    payload = bytes(raw)
    lineage = {
        "id": workload["id"], "fixture_sha256": workload["fixture_sha256"],
        "runtime_proof": False, "oracle": workload["oracle"],
        "path": execution["path"],
        "argv": execution["argv"], "env": execution["env"],
        "path_address": virtual_address + path_offset,
        "argv_address": virtual_address + argv_offset,
        "envp_address": virtual_address + envp_offset,
        "bytes": len(payload), "sha256": source_component.sha256_bytes(payload),
        "owner": "successor-workload-launch-state",
        "donor_resource": False, "native_fallback": 0,
    }
    return payload, lineage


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


def dwarf_enumerator(vmlinux: pathlib.Path, dwarfdump: pathlib.Path,
                     name: str) -> int:
    """Resolve one compiled C enumerator by name, requiring a single value.

    Linux expresses config- and topology-dependent states as enum constants.
    Binding a generated input to the compiled constant keeps the number out of
    this toolchain while still failing closed when the compiled headers and
    the generator disagree about it.
    """
    result = subprocess.run([
        str(dwarfdump), "--name=" + name, str(vmlinux),
    ], check=False, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
       text=True, timeout=120)
    if result.returncode:
        fail(f"failed to read compiled DWARF enumerator: {name}")
    pattern = re.compile(r'DW_AT_name\s+\("' + re.escape(name) + r'"\)')
    values = set()
    pending = False
    for line in result.stdout.splitlines():
        if pattern.search(line):
            pending = True
            continue
        if not pending:
            continue
        match = re.search(r"DW_AT_const_value\s+\((-?\d+)\)", line)
        if match is not None:
            values.add(int(match.group(1)))
        pending = False
    if len(values) != 1:
        fail(f"compiled DWARF enumerator is absent or ambiguous: {name}")
    return values.pop()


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
            if previous is not node and previous != node:
                fail("compiled DWARF DIE has conflicting definitions")
            for child in node["children"]:
                index(child)

        for candidate_root in roots:
            index(candidate_root)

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
                        structure_name: str, member_name: str,
                        referenced_types: Sequence[str] = ()) -> dict[str, Any]:
    result = subprocess.run([
        str(dwarfdump), "--name=" + structure_name,
        *("--name=" + name for name in referenced_types), "--show-children",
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


def static_call_runtime_target(
        buffer: bytes | bytearray, virtual_base: int,
        configuration_symbol: Mapping[str, Any],
        binding: Mapping[str, Any],
        canonical_functions: Mapping[int, Sequence[Mapping[str, Any]]]) \
        -> tuple[int, Sequence[Mapping[str, Any]]]:
    """Read one successor-configured static-call target after relocation."""
    configuration_address = configuration_symbol.get("virtual_address")
    configuration_bytes = configuration_symbol.get("bytes")
    field_offset = binding.get("configuration_offset")
    addressing = binding.get("configuration_addressing")
    if (type(configuration_address) is not int or
            type(configuration_bytes) is not int or
            type(field_offset) is not int or field_offset < 0 or
            configuration_bytes < 8 or addressing not in
            {"object-slot", "pointer-to-object"}):
        fail("static-call configuration symbol is malformed")
    configuration_place = configuration_address - virtual_base
    if (configuration_place < 0 or configuration_place + 8 > len(buffer) or
            (addressing == "object-slot" and
             field_offset > configuration_bytes - 8)):
        fail("static-call configuration address escapes successor runtime")
    if addressing == "object-slot":
        target_place = configuration_place + field_offset
    else:
        target_base = struct.unpack_from("<Q", buffer,
                                         configuration_place)[0]
        target_place = target_base + field_offset - virtual_base
    if target_place < 0 or target_place + 8 > len(buffer):
        fail("static-call configured target escapes successor runtime")
    target = struct.unpack_from("<Q", buffer, target_place)[0]
    functions = canonical_functions.get(target, ())
    if not functions:
        fail("static-call configured target is not canonical successor BPF")
    return target, functions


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


def successor_arena_aliases(
        segments: Sequence[Mapping[str, Any]], virtual_base: int,
        physical_base: int, permission_overrides: Mapping[int, str]) -> list[dict[str, Any]]:
    """Map arena pointers stored in BPF state to their physical backing."""
    return [{
        "virtual_address": RUNTIME_LAYOUT_ARENA_USER_BASE + offset,
        "physical_address": physical_base + offset,
        "permissions": value["permissions"],
        "owners": ["successor-runtime-layout-arena"],
    } for offset, value in sorted(mapped_pages(
        segments, virtual_base, permission_overrides).items())]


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


def apply_runtime_constants(
        buffer: bytearray, layout: Sequence[Mapping[str, Any]],
        runtime_symbols: Mapping[str, Mapping[str, Any]],
        virtual_base: int) -> list[dict[str, Any]]:
    """Materialize x86 runtime-const metadata into its native immediates.

    Linux records each fixup as a signed displacement from a four-byte
    metadata entry to the immediate field.  The value is the current value of
    the named canonical state object, matching runtime_const_init(), rather
    than the address of that object.
    """
    executable = [
        (value["virtual_offset"],
         value["virtual_offset"] + value["bytes"], value)
        for value in layout if value["permissions"] == "rx"]
    certificates = []
    prefixes = (("runtime_ptr_", 8, 0x0123456789ABCDEF),
                ("runtime_shift_", 1, 12))
    for section in layout:
        matches = [value for value in prefixes
                   if section["section"].startswith(value[0])]
        if not matches:
            continue
        if (len(matches) != 1 or section["permissions"] != "r" or
                section["bytes"] < 4 or section["bytes"] % 4):
            fail("x86 runtime-constant metadata section is malformed")
        prefix, field_bytes, sentinel = matches[0]
        symbol_name = section["section"][len(prefix):]
        symbol = runtime_symbols.get(symbol_name)
        if (symbol is None or symbol.get("implementation") != "canonical-bpf" or
                symbol.get("symbol_type") != whole_image.STT_OBJECT or
                symbol.get("donor_resource") is not False or
                symbol.get("bytes", 0) < field_bytes):
            fail(f"x86 runtime constant lacks canonical state: {symbol_name}")
        state_place = symbol["virtual_offset"]
        if state_place < 0 or field_bytes > len(buffer) - state_place:
            fail(f"x86 runtime constant state escapes image: {symbol_name}")
        value = int.from_bytes(
            buffer[state_place:state_place + field_bytes], "little")
        if field_bytes == 1 and value > 0xFF:
            fail(f"x86 runtime shift value overflows: {symbol_name}")
        for index in range(section["bytes"] // 4):
            metadata_place = section["virtual_offset"] + index * 4
            displacement = struct.unpack_from("<i", buffer, metadata_place)[0]
            patch_place = metadata_place + displacement
            owners = [owner for low, high, owner in executable
                      if low <= patch_place and
                      field_bytes <= high - patch_place]
            if len(owners) != 1 or owners[0]["origin"] not in {
                    "verified-koperation", "semantic-assembly"}:
                fail("x86 runtime constant target lacks one verified native owner")
            current = int.from_bytes(
                buffer[patch_place:patch_place + field_bytes], "little")
            if current != sentinel:
                fail("x86 runtime constant target sentinel differs")
            write_unsigned(
                buffer, patch_place, value, field_bytes,
                f"x86 runtime constant {symbol_name}")
            certificates.append({
                "id": source_component.stable_id(
                    "tinyconfig-successor-runtime-constant-fixup-v1",
                    section["load_section_id"], index, symbol["id"],
                    patch_place, field_bytes, value),
                "isa": "x86_64", "place": virtual_base + patch_place,
                "target": symbol["virtual_address"],
                "applied_value": value,
                "type": "RUNTIME_CONST_" +
                    ("PTR" if field_bytes == 8 else "SHIFT"),
                "resolution": "successor-canonical-state-value",
                "metadata_place": virtual_base + metadata_place,
                "metadata_section_id": section["load_section_id"],
                "state_symbol": symbol_name,
                "state_symbol_id": symbol["id"],
                "native_owner": owners[0]["origin"],
                "native_fallback": 0,
            })
    if not certificates:
        fail("x86 runtime-constant closure is absent")
    return certificates


def generate(args: argparse.Namespace) -> dict[str, Any]:
    image_dir = pathlib.Path(args.successor_image).resolve()
    portal_dir = pathlib.Path(args.portals).resolve()
    verifier_dir = pathlib.Path(args.verifier).resolve()
    executor_dir = pathlib.Path(args.executor).resolve()
    kernel_out = pathlib.Path(args.kernel_out).resolve()
    busybox_path = pathlib.Path(args.busybox).resolve()
    immutable_ramfs_arg = getattr(args, "immutable_ramfs", None)
    workload_fixtures_arg = getattr(args, "workload_fixtures", None)
    workload_id = getattr(args, "workload_id", None)
    optional_workload_inputs = (
        immutable_ramfs_arg, workload_fixtures_arg, workload_id)
    if any(optional_workload_inputs) and not all(optional_workload_inputs):
        fail("immutable ramfs workload inputs must be supplied together")
    immutable_ramfs_dir = (pathlib.Path(immutable_ramfs_arg).resolve()
                           if immutable_ramfs_arg else None)
    workload_fixtures_path = (pathlib.Path(workload_fixtures_arg).resolve()
                              if workload_fixtures_arg else None)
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
    upstream_binding = upstream_jit_binding_summary(
        getattr(args, "upstream_jit_binding", None), image_sha)
    entrypoint_programs = entrypoint_program_set(
        getattr(args, "entrypoint_program_set", None), image_sha)
    continuation = resolve_continuation_chain(args, entrypoint_programs)
    memset_accelerator_identity = executor.get("inputs", {}).get(
        "canonical_memset_accelerator_identity")
    memset_component_identity = executor.get("inputs", {}).get(
        "canonical_memset_component_identity")
    memcpy_accelerator_identity = executor.get("inputs", {}).get(
        "canonical_memcpy_accelerator_identity")
    memcpy_component_identity = executor.get("inputs", {}).get(
        "canonical_memcpy_component_identity")
    if (not isinstance(memset_accelerator_identity, str) or
            re.fullmatch(r"sha256:[0-9a-f]{64}",
                         memset_accelerator_identity) is None or
            not isinstance(memset_component_identity, str) or
            re.fullmatch(r"sha256:[0-9a-f]{64}",
                         memset_component_identity) is None or
            not isinstance(memcpy_accelerator_identity, str) or
            re.fullmatch(r"sha256:[0-9a-f]{64}",
                         memcpy_accelerator_identity) is None or
            not isinstance(memcpy_component_identity, str) or
            re.fullmatch(r"sha256:[0-9a-f]{64}",
                         memcpy_component_identity) is None):
        fail("runtime canonical memory accelerator identity is absent")
    memset_accelerator_identity_low = int(
        memset_accelerator_identity.removeprefix("sha256:")[:16], 16)
    memcpy_accelerator_identity_low = int(
        memcpy_accelerator_identity.removeprefix("sha256:")[:16], 16)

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
    static_bindings = records(image_dir, image, "static-call-bindings.ndjson")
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
    tlb_state_layout = dwarf_struct(vmlinux, dwarfdump, "tlb_state")
    task_struct_layout = dwarf_struct(vmlinux, dwarfdump, "task_struct")
    rq_curr_layout = dwarf_nested_member(
        vmlinux, dwarfdump, "rq", "curr")
    rq_idle_layout = dwarf_nested_member(
        vmlinux, dwarfdump, "rq", "idle")
    task_sched_class_layout = dwarf_nested_member(
        vmlinux, dwarfdump, "task_struct", "sched_class")
    files_struct_layout = dwarf_struct(vmlinux, dwarfdump, "files_struct")
    mm_struct_layout = dwarf_struct(vmlinux, dwarfdump, "mm_struct")
    kmem_cache_layout = dwarf_struct(vmlinux, dwarfdump, "kmem_cache")
    percpu_counter_layout = dwarf_struct(
        vmlinux, dwarfdump, "percpu_counter")
    percpu_sheaves_layout = dwarf_struct(
        vmlinux, dwarfdump, "slub_percpu_sheaves")
    slab_sheaf_layout = dwarf_struct(vmlinux, dwarfdump, "slab_sheaf")
    pcpu_alloc_info_layout = dwarf_struct(
        vmlinux, dwarfdump, "pcpu_alloc_info")
    pcpu_group_info_layout = dwarf_struct(
        vmlinux, dwarfdump, "pcpu_group_info")
    memblock_layout = dwarf_struct(vmlinux, dwarfdump, "memblock")
    memblock_type_layout = dwarf_struct(
        vmlinux, dwarfdump, "memblock_type")
    memblock_region_layout = dwarf_struct(
        vmlinux, dwarfdump, "memblock_region")
    pglist_data_layout = dwarf_struct(vmlinux, dwarfdump, "pglist_data")
    zoneref_layout = dwarf_struct(vmlinux, dwarfdump, "zoneref")
    per_cpu_pages_layout = dwarf_struct(
        vmlinux, dwarfdump, "per_cpu_pages")
    per_cpu_nodestat_layout = dwarf_struct(
        vmlinux, dwarfdump, "per_cpu_nodestat")
    per_cpu_zonestat_layout = dwarf_struct(
        vmlinux, dwarfdump, "per_cpu_zonestat")
    list_lru_layout = dwarf_struct(vmlinux, dwarfdump, "list_lru")
    list_lru_node_layout = dwarf_struct(vmlinux, dwarfdump, "list_lru_node")
    list_lru_one_layout = dwarf_struct(vmlinux, dwarfdump, "list_lru_one")
    mem_section_layout = dwarf_struct(vmlinux, dwarfdump, "mem_section")
    mem_section_usage_layout = dwarf_struct(
        vmlinux, dwarfdump, "mem_section_usage")
    slab_cache_layout = dwarf_nested_member(
        vmlinux, dwarfdump, "slab", "slab_cache")
    slab_page_type_layout = dwarf_nested_member(
        vmlinux, dwarfdump, "slab", "__page_type")
    slab_refcount_layout = dwarf_nested_member(
        vmlinux, dwarfdump, "slab", "__page_refcount")
    gfp_dump = subprocess.run([str(dwarfdump), "--name=___GFP_COMP_BIT", str(vmlinux)],
                              check=True, capture_output=True, text=True).stdout
    gfp_bits = {int(value, 0) for value in re.findall(r"DW_AT_const_value\s+\((0x[0-9a-fA-F]+|[0-9]+)\)", gfp_dump)}
    if len(gfp_bits) != 1 or not 0 <= next(iter(gfp_bits)) < 32:
        fail("compiled GFP compound flag is absent or ambiguous")
    gfp_comp = 1 << next(iter(gfp_bits))
    # The canonical AP bring-up path enters the idle loop with the compiled
    # cpuhp state, not with an uninitialized zero.  Resolve that state from the
    # same DWARF image the component was compiled against instead of naming a
    # subsystem constant here.
    cpu_entry_state = dwarf_enumerator(
        vmlinux, dwarfdump, "CPUHP_AP_ONLINE_IDLE")
    if not 0 < cpu_entry_state < (1 << 31):
        fail("compiled CPU online idle state is not a positive int")
    slab_geometry_layouts = {
        name: dwarf_nested_member(vmlinux, dwarfdump, "slab", name,
                                  ("freelist_counters",))["offset"]
        for name in ("slab_cache", "__page_type", "__page_refcount", "counters")}
    slab_geometry_layouts.update({name: dwarf_nested_member(
        vmlinux, dwarfdump, "page", name)["offset"]
        for name in ("flags", "compound_info", "mapping")})
    compiled_config = (kernel_out / ".config").read_text()
    def configured(name: str) -> bool:
        return name + "=y" in compiled_config.splitlines()
    folio_members = ["_flags_1", "_large_mapcount", "_entire_mapcount", "_deferred_list"]
    if configured("CONFIG_MEMCG") or configured("CONFIG_SLAB_OBJ_EXT"):
        folio_members.append("_nr_pages")
    if configured("CONFIG_MM_ID"):
        folio_members.append("_mm_id_mapcount")
    slab_geometry_layouts.update({name: dwarf_nested_member(
        vmlinux, dwarfdump, "folio", name)["offset"] for name in folio_members})
    poison = re.search(r"^CONFIG_ILLEGAL_POINTER_VALUE=(0x[0-9a-fA-F]+)$", compiled_config, re.M)
    if poison is None:
        fail("compiled tail mapping poison is absent")
    tail_mapping = int(poison.group(1), 16) + 0x400
    cache_node_layout = dwarf_struct(vmlinux, dwarfdump, "kmem_cache_node")
    cache_barn_layout = dwarf_struct(vmlinux, dwarfdump, "node_barn")
    cache_node_ptrs_layout = dwarf_struct(vmlinux, dwarfdump, "kmem_cache_per_node_ptrs")
    reciprocal_layout = dwarf_struct(vmlinux, dwarfdump, "reciprocal_value")
    page_flags_layout = dwarf_nested_member(
        vmlinux, dwarfdump, "page", "flags")
    page_buddy_list_layout = dwarf_nested_member(
        vmlinux, dwarfdump, "page", "buddy_list")
    page_private_layout = dwarf_nested_member(
        vmlinux, dwarfdump, "page", "private")
    page_type_layout = dwarf_nested_member(
        vmlinux, dwarfdump, "page", "page_type")
    page_refcount_layout = dwarf_nested_member(
        vmlinux, dwarfdump, "page", "_refcount")
    free_area_list_layout = dwarf_nested_member(
        vmlinux, dwarfdump, "free_area", "free_list")
    free_area_count_layout = dwarf_nested_member(
        vmlinux, dwarfdump, "free_area", "nr_free")
    zone_watermark_layout = dwarf_nested_member(
        vmlinux, dwarfdump, "zone", "_watermark")
    zone_reserve_layout = dwarf_nested_member(
        vmlinux, dwarfdump, "zone", "lowmem_reserve")
    zone_pgdat_layout = dwarf_nested_member(
        vmlinux, dwarfdump, "zone", "zone_pgdat")
    zone_pageset_layout = dwarf_nested_member(
        vmlinux, dwarfdump, "zone", "per_cpu_pageset")
    zone_zonestats_layout = dwarf_nested_member(
        vmlinux, dwarfdump, "zone", "per_cpu_zonestats")
    zone_start_pfn_layout = dwarf_nested_member(
        vmlinux, dwarfdump, "zone", "zone_start_pfn")
    zone_managed_pages_layout = dwarf_nested_member(
        vmlinux, dwarfdump, "zone", "managed_pages")
    zone_spanned_pages_layout = dwarf_nested_member(
        vmlinux, dwarfdump, "zone", "spanned_pages")
    zone_present_pages_layout = dwarf_nested_member(
        vmlinux, dwarfdump, "zone", "present_pages")
    zone_initialized_layout = dwarf_nested_member(
        vmlinux, dwarfdump, "zone", "initialized")
    zone_free_area_layout = dwarf_nested_member(
        vmlinux, dwarfdump, "zone", "free_area")
    zone_flags_layout = dwarf_nested_member(
        vmlinux, dwarfdump, "zone", "flags")
    zone_lock_layout = dwarf_nested_member(
        vmlinux, dwarfdump, "zone", "lock")
    zone_vm_stat_layout = dwarf_nested_member(
        vmlinux, dwarfdump, "zone", "vm_stat")
    pgdat_zones_layout = dwarf_nested_member(
        vmlinux, dwarfdump, "pglist_data", "node_zones")
    pgdat_zonelists_layout = dwarf_nested_member(
        vmlinux, dwarfdump, "pglist_data", "node_zonelists")
    pgdat_nr_zones_layout = dwarf_nested_member(
        vmlinux, dwarfdump, "pglist_data", "nr_zones")
    pgdat_start_pfn_layout = dwarf_nested_member(
        vmlinux, dwarfdump, "pglist_data", "node_start_pfn")
    pgdat_present_pages_layout = dwarf_nested_member(
        vmlinux, dwarfdump, "pglist_data", "node_present_pages")
    pgdat_spanned_pages_layout = dwarf_nested_member(
        vmlinux, dwarfdump, "pglist_data", "node_spanned_pages")
    pgdat_node_id_layout = dwarf_nested_member(
        vmlinux, dwarfdump, "pglist_data", "node_id")
    pgdat_nodestats_layout = dwarf_nested_member(
        vmlinux, dwarfdump, "pglist_data", "per_cpu_nodestats")
    zonelist_refs_layout = dwarf_nested_member(
        vmlinux, dwarfdump, "zonelist", "_zonerefs")
    zoneref_zone_layout = dwarf_nested_member(
        vmlinux, dwarfdump, "zoneref", "zone")
    zoneref_index_layout = dwarf_nested_member(
        vmlinux, dwarfdump, "zoneref", "zone_idx")
    pcp_batch_layout = dwarf_nested_member(
        vmlinux, dwarfdump, "per_cpu_pages", "batch")
    pcp_lists_layout = dwarf_nested_member(
        vmlinux, dwarfdump, "per_cpu_pages", "lists")
    mm_pgd_layout = dwarf_nested_member(
        vmlinux, dwarfdump, "mm_struct", "pgd")
    required_task_members = {"stack", "flags", "mm", "active_mm", "pid",
                             "tgid", "files"}
    if (not required_task_members.issubset(task_struct_layout["members"]) or
            mm_pgd_layout["structure_bytes"] != mm_struct_layout["bytes"]):
        fail("compiled boot task/MM DWARF layout is incomplete")
    required_cache_members = {
        "cpu_sheaves", "flags", "size", "object_size", "offset",
        "sheaf_capacity", "ctor", "inuse", "align"}
    if (not required_cache_members.issubset(kmem_cache_layout["members"]) or
            not {"lock", "main"}.issubset(
                percpu_sheaves_layout["members"]) or
            not {"cache", "size", "objects"}.issubset(
                slab_sheaf_layout["members"]) or
            not {"static_size", "reserved_size", "dyn_size", "unit_size",
                 "atom_size", "alloc_size", "__ai_size", "nr_groups",
                 "groups"}.issubset(pcpu_alloc_info_layout["members"]) or
            not {"nr_units", "base_offset", "cpu_map"}.issubset(
                pcpu_group_info_layout["members"]) or
            not {"bottom_up", "current_limit", "memory", "reserved"}.issubset(
                memblock_layout["members"]) or
            not {"cnt", "max", "total_size", "regions"}.issubset(
                memblock_type_layout["members"]) or
            not {"base", "size", "flags"}.issubset(
                memblock_region_layout["members"]) or
            "counters" not in percpu_counter_layout["members"] or
            percpu_counter_layout["members"]["counters"]["offset"] + 8 >
                percpu_counter_layout["bytes"] or
            slab_cache_layout["structure_bytes"] != 64 or
            slab_page_type_layout["structure_bytes"] != 64 or
            slab_refcount_layout["structure_bytes"] != 64 or
            page_type_layout["structure_bytes"] != 64 or
            free_area_count_layout["structure_bytes"] != 72 or
            zone_free_area_layout["structure_bytes"] != 1216 or
            pglist_data_layout["bytes"] != 4672 or
            zonelist_refs_layout["structure_bytes"] != 64 or
            zoneref_layout["bytes"] != 16 or
            per_cpu_pages_layout["bytes"] != 256 or
            per_cpu_nodestat_layout["bytes"] != 62 or
            per_cpu_zonestat_layout["bytes"] != 11 or
            per_cpu_nodestat_layout["members"].get(
                "stat_threshold", {}).get("offset") != 0 or
            per_cpu_zonestat_layout["members"].get(
                "stat_threshold", {}).get("offset") != 10 or
            list_lru_layout["bytes"] != 8 or
            list_lru_layout["members"].get("node", {}).get("offset") != 0 or
            list_lru_node_layout["bytes"] != 64 or
            list_lru_node_layout["members"].get("lru", {}).get("offset") != 0 or
            list_lru_node_layout["members"].get(
                "nr_items", {}).get("offset") != 32 or
            list_lru_one_layout["bytes"] != 32 or
            list_lru_one_layout["members"].get("list", {}).get("offset") != 0 or
            list_lru_one_layout["members"].get(
                "nr_items", {}).get("offset") != 16 or
            list_lru_one_layout["members"].get("lock", {}).get("offset") != 24 or
            mem_section_layout["members"].get(
                "section_mem_map", {}).get("offset") != 0 or
            mem_section_layout["members"].get(
                "usage", {}).get("offset") != 8 or
            mem_section_usage_layout["members"].get(
                "subsection_map", {}).get("offset") != 16 or
            free_area_count_layout["offset"] -
                free_area_list_layout["offset"] !=
                LINUX_MIGRATE_TYPES * 16 or
            zone_flags_layout["offset"] - zone_free_area_layout["offset"] !=
                (LINUX_MAX_PAGE_ORDER + 1) *
                free_area_count_layout["structure_bytes"] or
            pglist_data_layout["members"].get("node_zones", {}).get(
                "array_count") != 3 or
            pglist_data_layout["members"].get("node_zonelists", {}).get(
                "array_count") != 1 or
            zonelist_refs_layout["structure_bytes"] !=
                4 * zoneref_layout["bytes"] or
            per_cpu_pages_layout["members"].get("lists", {}).get(
                "array_count") != LINUX_PCP_LISTS):
        fail("compiled SLUB typed state DWARF layout is incomplete")
    cache_specs = compiled_cache_specs(artifact(
        image_dir, image, "successor.resolved.ll"))
    cold_initializers = cold_initializer.extract(
        artifact(image_dir, image, "successor.resolved.ll"), cache_specs)
    cold_recipes = {(r["constructor"], r["object_bytes"]): r
                    for r in cold_initializers["recipes"]}
    percpu_counter_specs = compiled_percpu_counter_specs(artifact(
        image_dir, image, "successor.resolved.ll"))
    list_lru_specs = compiled_list_lru_specs(artifact(
        image_dir, image, "successor.resolved.ll"))
    sparsemem_profile = compiled_sparsemem_profile(
        artifact(image_dir, image, "successor.resolved.ll"),
        mem_section_layout, mem_section_usage_layout)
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
    assembly_symbols_by_name = collections.defaultdict(list)
    for value in assembly_symbols:
        if value.get("name"):
            assembly_symbols_by_name[value["name"]].append(value)
    carried_symbols_by_name = collections.defaultdict(list)
    for value in (*bpf_symbols, *koperation_symbols, *assembly_symbols):
        if value.get("name"):
            carried_symbols_by_name[value["name"]].append(value)
    static_binding_by_symbol = {}
    for binding in static_bindings:
        trampoline_matches = assembly_symbols_by_name.get(
            binding.get("trampoline_symbol"), ())
        configuration_matches = carried_symbols_by_name.get(
            binding.get("configuration_symbol"), ())
        if len(trampoline_matches) != 1 or len(configuration_matches) != 1:
            fail("static-call carried symbol is not unique")
        trampoline = trampoline_matches[0]
        configuration = configuration_matches[0]
        if (trampoline is None or configuration is None or
                trampoline.get("name") != binding.get("trampoline_symbol") or
                configuration.get("name") != binding.get("configuration_symbol") or
                trampoline.get("section") != ".static_call.text" or
                configuration.get("symbol_type") != whole_image.STT_OBJECT or
                binding.get("donor_resource") is not False or
                binding.get("native_fallback") != 0):
            fail("static-call binding metadata is not authenticated")
        if trampoline["name"] in static_binding_by_symbol:
            fail("static-call trampoline has multiple bindings")
        static_binding_by_symbol[trampoline["name"]] = (
            binding, configuration, trampoline)
    static_template_symbols = {
        value["name"] for value in assembly_symbols
        if value.get("section") == ".static_call.text" and value.get("name")}
    static_bpf_relocations = [value for value in bpf_relocations
                              if value["symbol"] in static_template_symbols]
    if any(value["symbol"] not in static_binding_by_symbol
           for value in static_bpf_relocations):
        fail("reachable copied static-call trampoline has no successor binding")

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
    published_relocations = []
    published_certificates = []
    if any("published_role" in r for r in bpf_relocations):
        published_certificates = json.loads(artifact(
            image_dir, image, "llvm-pointer-provenance.json").read_text())["published_object_roots"]
    percpu_bpf_relocations = 0
    percpu_pointer_root_relocations = 0
    runtime_object_root_relocations = 0
    runtime_object_root_sites: list[tuple[Mapping[str, Any], int]] = []
    section_offset_relocations = 0
    upstream_compiler_relocations = 0
    mutable_arena_root_relocations = 0
    for value in bpf_relocations:
        place = section_place(value)
        portal = portal_by_relocation.get(value["id"])
        provider_record = bpf_symbol_record_by_id.get(value["provider_id"])
        static_binding = static_binding_by_symbol.get(value["symbol"])
        if static_binding is not None:
            binding, configuration, trampoline = static_binding
            if (value.get("addend") != 0 or
                    value.get("addend_kind") not in {"explicit", "implicit"} or
                    portal is None or portal.get("direction") != "bpf-to-native" or
                    provider_record is not None):
                fail("static-call trampoline relocation is not a direct portal call")
            if value["type"] == 10:
                # Keep calls routed through the typed portal to the mutable
                # trampoline.  Projecting the currently configured target
                # would freeze an upstream static-call slot and lose later
                # authenticated updates.
                pass
            elif value["type"] != 1 or buffer[place] != BPF_LDDW or \
                    place + 16 > len(buffer) or \
                    buffer[place + 8:place + 16] != bytes(8):
                fail("static-call trampoline address relocation is malformed")
            else:
                trampoline_runtime = runtime_symbol_by_name.get(
                    binding["trampoline_symbol"])
                target = symbol_by_id.get(trampoline["id"])
                if (target is None or trampoline_runtime is None or
                        trampoline_runtime.get("id") != trampoline["id"] or
                        trampoline_runtime.get("virtual_address") != target or
                        trampoline_runtime.get("implementation") !=
                        "generated-assembly-semantic" or
                        trampoline_runtime.get("section") !=
                        ".static_call.text"):
                    fail("static-call trampoline runtime address is absent")
                write_unsigned(buffer, place + 4, target, 4,
                               "static-call trampoline LDDW low")
                write_unsigned(buffer, place + 12, target >> 32, 4,
                               "static-call trampoline LDDW high")
                relocation_certificates.append({
                    "id": value["id"], "isa": "bpf",
                    "place": virtual_base + place, "target": target,
                    "applied_value": target, "type": value["relocation"],
                    "resolution": "successor-static-call-trampoline-address",
                    "trampoline_symbol": binding["trampoline_symbol"],
                    "percpu_translation": False, "native_fallback": 0,
                })
                continue
        deferred = deferred_upstream_kfunc_relocation(
            buffer, place, virtual_base, value, runtime_symbol_by_name)
        if deferred is not None:
            if portal is not None or provider_record is not None:
                fail("upstream BTF kfunc relocation has a runtime provider")
            relocation_certificates.append(deferred)
            if deferred["compiler_service_required"]:
                upstream_compiler_relocations += 1
            continue
        if "published_role" in value:
            matches = [r for r in published_certificates if r["identity"] == value["provider_id"]]
            if (len(matches) != 1 or portal is not None or provider_record is not None or
                    value["type"] != 1 or value["addend"] != 0 or
                    any(value.get(k) != matches[0].get(k) for k in
                        ("published_role", "published_object", "runtime_virtual_base", "runtime_arena_bytes")) or
                    value["symbol"] != matches[0]["arena_root_symbol"] or
                    buffer[place] != BPF_LDDW or buffer[place + 1] & 0xf0 or
                    buffer[place + 8:place + 16] != bytes(8)):
                fail("published root deferred relocation is not LLVM certified")
            published_relocations.append((value, place))
            mutable_arena_root_relocations += 1
            continue
        if value.get("percpu_source_symbol") is not None:
            if (portal is not None or provider_record is not None or
                    value["type"] != 1 or value["addend"] != 0 or
                    value["addend_kind"] != "implicit" or
                    value["provenance"] != "llvm-mutable-arena-root-provenance" or
                    value["application"] != "successor-runtime-map-value-relocation" or
                    value["relocation"] != "R_BPF_64_64" or
                    value["target_arena"] != "successor-code" or
                    value.get("donor_resource") is not False or
                    value.get("native_fallback") != 0 or
                    not isinstance(value.get("percpu_source_section"), str) or
                    not value["percpu_source_section"].startswith(".data..percpu") or
                    type(value.get("minimum_bytes")) is not int or value["minimum_bytes"] != 8 or
                    type(value.get("storage_alignment")) is not int or
                    value["storage_alignment"] < 8 or
                    value["storage_alignment"] & (value["storage_alignment"] - 1) or
                    value.get("object_lifetime") != "percpu-storage-instance" or
                    value.get("pointer_value_authority") != "unproved" or
                    buffer[place] != BPF_LDDW or buffer[place + 1] & 0xf0 or
                    buffer[place + 8:place + 16] != bytes(8)):
                fail("per-CPU pointer root relocation is not LLVM certified")
            # The LLVM sidecar names the per-CPU object; the template cell it
            # lives in is the operand the verifier and executor translate.  Emit
            # the template address with the per-CPU source register so the
            # executor's percpu_lddw yields each CPU's own instance cell.
            source_symbol = runtime_symbol_by_name.get(
                value["percpu_source_symbol"])
            template_start = virtual_base + percpu_template["virtual_offset"]
            if (source_symbol is None or
                    source_symbol.get("implementation") != "canonical-bpf" or
                    source_symbol.get("symbol_type") != whole_image.STT_OBJECT or
                    source_symbol.get("section") !=
                    value["percpu_source_section"] or
                    source_symbol.get("bytes") != value["minimum_bytes"] or
                    source_symbol.get("donor_resource") is not False or
                    source_symbol["virtual_address"] < template_start or
                    source_symbol["virtual_address"] - template_start >=
                    percpu_template["bytes"]):
                fail("per-CPU pointer root source is not canonical template state")
            applied = source_symbol["virtual_address"]
            buffer[place + 1] = ((
                target_successor_verifier.PERCPU_LDDW_SRC_REG << 4) |
                (buffer[place + 1] & 15))
            write_unsigned(buffer, place + 4, applied, 4,
                           "per-CPU pointer root LDDW low")
            write_unsigned(buffer, place + 12, applied >> 32, 4,
                           "per-CPU pointer root LDDW high")
            percpu_bpf_relocations += 1
            percpu_pointer_root_relocations += 1
            mutable_arena_root_relocations += 1
            relocation_certificates.append({
                "id": value["id"], "isa": "bpf",
                "place": virtual_base + place,
                "target": applied, "applied_value": applied,
                "type": value["relocation"],
                "resolution": "successor-percpu-pointer-root-lddw-translation",
                "percpu_translation": True,
                "percpu_source_symbol": value["percpu_source_symbol"],
                "native_fallback": 0,
            })
            continue
        if value.get("runtime_segment") is not None:
            if (portal is not None or provider_record is not None or
                    value["type"] != 1 or value["addend"] != 0 or
                    value["addend_kind"] != "implicit" or
                    value["provenance"] != "llvm-mutable-arena-root-provenance" or
                    value["application"] != "successor-runtime-map-value-relocation" or
                    value["relocation"] != "R_BPF_64_64" or
                    value["target_arena"] != "successor-code" or
                    value.get("donor_resource") is not False or
                    value.get("native_fallback") != 0 or
                    not isinstance(value.get("runtime_segment"), str) or
                    not value["runtime_segment"] or
                    type(value.get("minimum_bytes")) is not int or
                    value["minimum_bytes"] < 0 or
                    value.get("object_lifetime") != "runtime-segment" or
                    value.get("mutability") != "successor-owned-writable-arena" or
                    value["symbol"] != value.get("arena_root_symbol") or
                    value["provider_id"] !=
                    "llvm-runtime-object-root:" + value["symbol"] or
                    buffer[place] != BPF_LDDW or buffer[place + 1] & 0xf0 or
                    buffer[place + 8:place + 16] != bytes(8)):
                fail("runtime object root relocation is not LLVM certified")
            # The storage segment this root names is generated later in this
            # stage, so record the authenticated site and bind it once the
            # owned extent exists.
            runtime_object_root_sites.append((value, place))
            runtime_object_root_relocations += 1
            mutable_arena_root_relocations += 1
            continue
        mutable_arena_root = successor_mutable_arena_root_address(
            buffer, place, virtual_base, value)
        percpu_provider = (provider_record is not None and
                           provider_record["section_id"] in
                           percpu_template["section_ids"])
        if mutable_arena_root is not None:
            if portal is not None or provider_record is not None:
                fail("successor mutable arena root has a runtime provider")
            target = mutable_arena_root
            resolution = "successor-mutable-arena-root-address"
            mutable_arena_root_relocations += 1
        elif portal is not None:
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
    # The verifier-visible per-CPU LDDW set is the template-section
    # relocations plus the LLVM-certified per-CPU pointer roots; both are
    # emitted with PERCPU_LDDW_SRC_REG and the executor translates either.
    expected_percpu_bpf_relocations = sum(
        1 for value in bpf_relocations
        if value.get("percpu_source_symbol") is not None or (
            value["type"] == 1 and
            bpf_symbol_record_by_id.get(value["provider_id"], {}).get(
                "section_id") in percpu_template["section_ids"]))
    expected_percpu_pointer_root_relocations = sum(
        1 for value in bpf_relocations
        if value.get("percpu_source_symbol") is not None)
    expected_runtime_object_root_relocations = sum(
        1 for value in bpf_relocations
        if value.get("runtime_segment") is not None)
    if (percpu_bpf_relocations != expected_percpu_bpf_relocations or
            percpu_pointer_root_relocations !=
            expected_percpu_pointer_root_relocations or
            runtime_object_root_relocations !=
            expected_runtime_object_root_relocations):
        fail("BPF per-CPU relocation translation closure differs")
    cpu_entry_component = runtime_symbol_by_name.get("cpu_startup_entry")
    busybox_launch_component = runtime_symbol_by_name.get(BUSYBOX_LAUNCH_SYMBOL)
    if (cpu_entry_component is None or
            cpu_entry_component["implementation"] != "canonical-bpf" or
            busybox_launch_component is None or
            busybox_launch_component["implementation"] != "canonical-bpf" or
            busybox_launch_component.get("donor_resource") is not False):
        fail("successor canonical CPU/BusyBox launch component is absent")
    component_probe = component_probe_prefix(
        buffer, virtual_base, cpu_entry_component, bpf_portal_offset,
        len(bpf_portal_raw), portal_table, runtime_symbol_by_name)
    component_probe["entry_state"] = cpu_entry_state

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

    # This generator emits a four-level PML4/PDPT/PD/PT hierarchy.  Materialize
    # the matching Linux TASK_SIZE_MAX state before runtime-constant fixups so
    # every generated uaccess KOperation observes the successor address-space
    # limit instead of the uninitialized .bss value left by skipped native
    # CPU bring-up.
    user_ptr_max_symbol = runtime_symbol("USER_PTR_MAX", 8)
    if (user_ptr_max_symbol.get("implementation") != "canonical-bpf" or
            user_ptr_max_symbol.get("donor_resource") is not False):
        fail("compiled USER_PTR_MAX state is not canonical")
    successor_user_ptr_max = (1 << 47) - PAGE_BYTES
    write_unsigned(
        buffer, user_ptr_max_symbol["virtual_offset"],
        successor_user_ptr_max, 8,
        "successor four-level USER_PTR_MAX")
    user_pointer_limit_state = {
        "symbol": "USER_PTR_MAX",
        "identity": user_ptr_max_symbol["id"],
        "address": user_ptr_max_symbol["virtual_address"],
        "value": successor_user_ptr_max,
        "page_table_levels": 4,
        "source": "generated-successor-page-table-geometry",
        "owner": "successor-compiled-linux-state",
        "donor_resource": False,
        "native_fallback": 0,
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
    preempt_count_symbol = runtime_symbol("__preempt_count", 4)
    if (preempt_count_symbol.get("implementation") != "canonical-bpf" or
            preempt_count_symbol.get("donor_resource") is not False):
        fail("compiled preempt-count state is not canonical")
    preempt_count_relative = percpu_relative("__preempt_count", 4)
    runqueues_symbol = runtime_symbol(
        "runqueues", rq_curr_layout["structure_bytes"])
    boot_task_symbol = runtime_symbol("init_task")
    idle_sched_class_symbol = runtime_symbol("idle_sched_class")
    if (rq_idle_layout["structure_bytes"] !=
            rq_curr_layout["structure_bytes"] or
            task_sched_class_layout["structure_bytes"] !=
            task_struct_layout["bytes"] or
            runqueues_symbol.get("implementation") != "canonical-bpf" or
            runqueues_symbol.get("donor_resource") is not False or
            boot_task_symbol.get("implementation") != "canonical-bpf" or
            boot_task_symbol.get("donor_resource") is not False or
            idle_sched_class_symbol.get("implementation") != "canonical-bpf" or
            idle_sched_class_symbol.get("donor_resource") is not False or
            rq_curr_layout["offset"] + 8 > runqueues_symbol["bytes"] or
            rq_idle_layout["offset"] + 8 > runqueues_symbol["bytes"] or
            task_sched_class_layout["offset"] + 8 >
            boot_task_symbol["bytes"]):
        fail("compiled scheduler CPU-root state is malformed")
    write_unsigned(
        buffer, boot_task_symbol["virtual_offset"] +
        task_sched_class_layout["offset"],
        idle_sched_class_symbol["virtual_address"], 8,
        "successor boot task idle scheduling class")
    runqueues_relative = percpu_relative(
        "runqueues", rq_curr_layout["structure_bytes"])
    cpu_number_relative = percpu_relative("cpu_number", 4)
    cpu_stack_top_relative = percpu_relative("cpu_current_top_of_stack", 8)
    hardirq_stack_ptr_relative = percpu_relative("hardirq_stack_ptr", 8)
    irq_stack_relative = percpu_relative("irq_stack_backing_store")
    irq_stack_bytes = runtime_symbol("irq_stack_backing_store")["bytes"]
    gdt_relative = percpu_relative("gdt_page", PAGE_BYTES)
    tss_relative = percpu_relative("cpu_tss_rw")
    exception_stack_relative = percpu_relative("exception_stacks")
    current_task_relative = percpu_relative("current_task", 8)
    cpu_tlbstate_relative = percpu_relative("cpu_tlbstate")
    cpu_tlbstate_bytes = runtime_symbol("cpu_tlbstate")["bytes"]
    cr4_member = tlb_state_layout["members"].get("cr4")
    if (tlb_state_layout["bytes"] > cpu_tlbstate_bytes or
            not isinstance(cr4_member, dict) or
            cr4_member.get("array_count") is not None or
            cr4_member.get("offset", -1) < 0 or
            cr4_member["offset"] + 8 > tlb_state_layout["bytes"]):
        fail("compiled cpu_tlbstate CR4 shadow ABI differs")
    cr4_shadow_relative = cpu_tlbstate_relative + cr4_member["offset"]
    cr4_shadow_lineage = {
        "id": source_component.stable_id(
            "tinyconfig-successor-percpu-cr4-shadow-v1",
            source_component.sha256_file(vmlinux),
            source_component.sha256_file(dwarfdump),
            runtime_symbol("cpu_tlbstate")["id"], tlb_state_layout,
            cr4_member["offset"]),
        "symbol": "cpu_tlbstate", "symbol_identity":
            runtime_symbol("cpu_tlbstate")["id"],
        "structure": "tlb_state", "member": "cr4",
        "member_offset": cr4_member["offset"],
        "structure_bytes": tlb_state_layout["bytes"],
        "owner": "successor-typed-percpu-arena",
        "source": "compiled-tinyconfig-elf-dwarf-machine-state",
        "donor_resource": False, "native_fallback": 0,
    }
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
        # Match Linux's compiled bootstrap context until sched_init has built
        # the scheduler roots.  The canonical launch adapter performs the
        # generated transition to PREEMPT_ENABLED after sched_init returns.
        write_unsigned(
            buffer, instance_offset + preempt_count_relative, 1, 4,
            "successor bootstrap preempt count")
        write_unsigned(
            buffer, instance_offset + runqueues_relative +
            rq_curr_layout["offset"], boot_task_symbol["virtual_address"], 8,
            "successor runqueue current task")
        write_unsigned(
            buffer, instance_offset + runqueues_relative +
            rq_idle_layout["offset"], boot_task_symbol["virtual_address"], 8,
            "successor runqueue idle task")
        # The per-CPU current_task is read by canonical BPF as a slot-1
        # pointer word and immediately ADDR_SPACE_CAST to a PTR_TO_ARENA, so
        # it must hold the task_struct's arena user-base address (not the
        # donor kernel virtual address) for the task->cred deref to land in
        # the runtime-layout arena.
        write_unsigned(
            buffer, instance_offset + current_task_relative,
            RUNTIME_LAYOUT_ARENA_USER_BASE +
            boot_task_symbol["virtual_offset"], 8,
            "successor current task arena user-base pointer")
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
            "preempt_count_address":
                instance_address + preempt_count_relative,
            "preempt_count_value": 1,
            "runqueue_address": instance_address + runqueues_relative,
            "runqueue_current_address":
                instance_address + runqueues_relative +
                rq_curr_layout["offset"],
            "runqueue_idle_address":
                instance_address + runqueues_relative +
                rq_idle_layout["offset"],
            "runqueue_current_task": boot_task_symbol["virtual_address"],
            "runqueue_idle_task": boot_task_symbol["virtual_address"],
            "scheduler_task_class_address":
                boot_task_symbol["virtual_address"] +
                task_sched_class_layout["offset"],
            "scheduler_task_class":
                idle_sched_class_symbol["virtual_address"],
            "cpu_number_address": instance_address + cpu_number_relative,
            "current_task_address": instance_address + current_task_relative,
            "cr4_shadow_address": instance_address + cr4_shadow_relative,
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

    counter_slot_bytes = align_up(len(percpu_counter_specs) * 4, 8)
    counter_slot_relative = percpu_padding_slot(
        buffer, template_offset, template_bytes, runtime_symbols,
        internal_percpu_fixups, counter_slot_bytes)
    counter_roots = []
    counters_member_offset = percpu_counter_layout["members"][
        "counters"]["offset"]
    for index, spec in enumerate(percpu_counter_specs):
        root = runtime_symbol_by_name.get(spec["name"])
        pointer = template_address + counter_slot_relative + index * 4
        if (root is None or root["bytes"] != percpu_counter_layout["bytes"] or
                root["implementation"] != "canonical-bpf" or
                root.get("donor_resource") is not False):
            fail(f"compiled percpu-counter root is absent: {spec['name']}")
        write_unsigned(
            buffer, root["virtual_offset"] + counters_member_offset,
            pointer, 8, "successor percpu-counter backing pointer")
        for instance_offset in percpu_instance_offsets:
            write_unsigned(
                buffer, instance_offset + counter_slot_relative + index * 4,
                0, 4, "successor percpu-counter CPU value")
        counter_roots.append({
            "id": source_component.stable_id(
                "tinyconfig-successor-percpu-counter-instance-v1",
                spec["id"], root["id"], pointer, args.cpu_count),
            "name": spec["name"], "spec_identity": spec["id"],
            "root_identity": root["id"],
            "root_address": root["virtual_address"],
            "percpu_pointer": pointer, "value_bytes": 4,
            "cpu_values": [pointer + value for value in percpu_deltas],
            "implementation": "compiled-linux-percpu-counter-state",
            "owner": "successor-typed-percpu-arena",
            "donor_resource": False, "native_fallback": 0,
        })
    percpu_counter_state = {
        "id": source_component.stable_id(
            "tinyconfig-successor-percpu-counter-state-v1",
            counter_slot_relative, counter_slot_bytes,
            *(value["id"] for value in counter_roots)),
        "slot_relative": counter_slot_relative,
        "slot_bytes": counter_slot_bytes,
        "roots": counter_roots,
        "cpu_count": args.cpu_count,
        "source": "compiled-llvm-globals-and-dwarf-layout",
        "owner": "successor-typed-percpu-arena",
        "donor_resource": False, "native_fallback": 0,
    }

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
        descriptor = value.get("semantic_descriptor")
        gs_access = (target_successor_executor.dynamic_gs_access(descriptor)
                     if isinstance(descriptor, Mapping) else None)
        if abi in {target_successor_executor.PORTAL_ABI_DYNAMIC_GS_LOAD64,
                   target_successor_executor.PORTAL_ABI_DYNAMIC_GS_STORE}:
            if (gs_access is None or
                    (abi == target_successor_executor.
                     PORTAL_ABI_DYNAMIC_GS_LOAD64) !=
                    (gs_access[0] == "load")):
                fail("successor dynamic GS semantic binding is absent")
            semantic_targets[1] = gs_access[1]
        elif abi == target_successor_executor.PORTAL_ABI_IRQ_STACK_CALL:
            for slot, name in enumerate(("irq_enter_rcu", "irq_exit_rcu")):
                symbol = runtime_symbol_by_name.get(name)
                if (symbol is None or symbol.get("symbol_type") != 2 or
                        symbol.get("implementation") != "canonical-bpf" or
                        symbol.get("donor_resource") is not False):
                    fail(f"successor IRQ stack semantic target is absent: {name}")
                semantic_targets[slot] = symbol["virtual_address"]
        elif abi == \
                target_successor_executor.PORTAL_ABI_STACK_PASSTHROUGH_UNARY_CALL:
            binding = (target_successor_executor.stack_passthrough_unary_call(
                descriptor) if isinstance(descriptor, Mapping) else None)
            if binding is None:
                fail("successor stack-passthrough semantic binding is absent")
            name, result_bytes = binding
            symbol = runtime_symbol_by_name.get(name)
            if (symbol is None or symbol.get("symbol_type") != 2 or
                    symbol.get("implementation") !=
                    "generated-assembly-semantic" or
                    symbol.get("donor_resource") is not False):
                fail("successor stack-passthrough semantic target is absent: " +
                     name)
            semantic_targets[0] = symbol["virtual_address"]
            semantic_targets[1] = result_bytes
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

    context_header_bytes = 568
    context_bytes = (context_header_bytes +
                     executor["inputs"]["max_call_depth"] * 48)
    context_offset = append_segment(
        buffer, segments, "successor-executor-context",
        b"\0" * (args.cpu_count * executor_lanes * context_bytes), "rw",
        "successor-executor-state")
    kmalloc_sizes = compiled_kmalloc_sizes(artifact(
        image_dir, image, "successor.resolved.ll"))
    cache_plans = []
    cache_state_bytes = 0
    arena_cursor = 0
    for spec in [
            *cache_specs,
            *({"id": source_component.stable_id(
                    "tinyconfig-successor-kmalloc-cache-spec-v1", index, size),
                "name": f"kmalloc_caches[{index}]", "object_bytes": size,
                "kmalloc_index": index,
                "source": "authenticated-linked-llvm-kmalloc-info"}
              for index, size in sorted(kmalloc_sizes.items()))]:
        geometry = cache_pool_geometry(spec["object_bytes"],
                                       cache_capacity(spec["object_bytes"]), args.cpu_count,
                                       constructor=spec.get("constructor") is not None)
        capacity = geometry["capacity"]
        cache_offset = align_up(cache_state_bytes, 64)
        sheaves_offset = cache_offset + kmem_cache_layout["bytes"]
        sheaf_offset = align_up(
            sheaves_offset + percpu_sheaves_layout["bytes"], 16)
        end = (sheaf_offset + slab_sheaf_layout["bytes"] + capacity * 8)
        object_stride = geometry["object_stride"]
        arena_cursor = align_up(arena_cursor, geometry["folio_bytes"])
        object_arena_offset = arena_cursor
        object_arena_bytes = geometry["object_arena_bytes"]
        arena_cursor += object_arena_bytes
        cache_plans.append({
            **spec, **geometry, "cache_offset": cache_offset,
            "sheaves_offset": sheaves_offset, "sheaf_offset": sheaf_offset,
            "object_stride": object_stride,
            "object_arena_offset": object_arena_offset,
            "object_arena_bytes": object_arena_bytes,
        })
        node_offset = align_up(end, 8)
        barn_offset = node_offset + cache_node_layout["bytes"]
        cache_plans[-1].update(node_offset=node_offset, barn_offset=barn_offset)
        cache_state_bytes = barn_offset + cache_barn_layout["bytes"]
    cache_state_template_bytes = align_up(cache_state_bytes, PAGE_BYTES)
    cache_state_bytes = cache_percpu_extent(cache_state_template_bytes, percpu_deltas)
    cache_state_offset = append_segment(
        buffer, segments, "successor-compiled-slub-state",
        b"\0" * cache_state_bytes, "rw",
        "successor-compiled-linux-allocator-state")
    used_pages = arena_cursor // PAGE_BYTES
    total_allocator_pages = args.free_page_bytes // PAGE_BYTES
    application_allocator_start_page = used_pages
    application_allocator_pages = APPLICATION_ALLOCATOR_FREE_PAGES
    if (application_allocator_start_page + application_allocator_pages >=
            total_allocator_pages):
        fail("successor allocator has no disjoint Linux buddy interval")
    allocator_metadata_offset = align_up(len(buffer), PAGE_BYTES)
    slab_alignment = max(plan["folio_bytes"] for plan in cache_plans)
    if physical_base % slab_alignment:
        fail("allocator physical base lacks slab folio alignment")
    allocator_arena_offset = align_up(allocator_metadata_offset + PAGE_BYTES, slab_alignment)
    allocator_raw, allocator_state = allocator_metadata(
        virtual_base + allocator_arena_offset +
        application_allocator_start_page * PAGE_BYTES,
        physical_base + allocator_arena_offset +
        application_allocator_start_page * PAGE_BYTES,
        application_allocator_pages * PAGE_BYTES)
    actual_allocator_metadata_offset = append_segment(
        buffer, segments, "successor-allocator-metadata", allocator_raw, "rw",
        "successor-page-allocator-state")
    actual_allocator_arena_offset = append_segment(
        buffer, segments, "successor-free-page-arena",
        b"\0" * args.free_page_bytes, "rw",
        "successor-free-page-arena", alignment=slab_alignment)
    vmemmap_bytes = (total_allocator_pages *
                     page_type_layout["structure_bytes"])
    vmemmap_offset = append_segment(
        buffer, segments, "successor-allocator-vmemmap",
        b"\0" * vmemmap_bytes, "rw",
        "successor-compiled-linux-page-descriptors")
    publication_state_offset = append_segment(
        buffer, segments, "successor-root-publication-state",
        b"\0" * PUBLICATION_STATE_BYTES, "rw",
        "successor-root-graph-state")
    app_state_offset = append_segment(
        buffer, segments, "successor-application-migration-state",
        b"\0" * APP_STATE_BYTES, "rw",
        "successor-application-state")
    pcpu_unit_bytes = 32768
    pcpu_static_bytes = 4
    pcpu_dynamic_bytes = pcpu_unit_bytes - pcpu_static_bytes
    pcpu_arena_bytes = align_up(
        max(percpu_deltas) + pcpu_unit_bytes, PAGE_BYTES)
    pcpu_arena_offset = append_segment(
        buffer, segments, "successor-dynamic-percpu-arena",
        b"\0" * pcpu_arena_bytes, "rw",
        "successor-compiled-linux-percpu-allocator-state")
    pcpu_info_offset = append_segment(
        buffer, segments, "successor-pcpu-allocation-info",
        b"\0" * PAGE_BYTES, "rw",
        "successor-compiled-linux-percpu-allocator-state")
    pcpu_bootstrap_bytes = 65536
    pcpu_bootstrap_offset = append_segment(
        buffer, segments, "successor-pcpu-memblock-bootstrap",
        b"\0" * pcpu_bootstrap_bytes, "rw",
        "successor-compiled-linux-percpu-allocator-state")
    # The LLVM sidecar bound each runtime object root to one named owned
    # segment.  Now that those extents exist, resolve every authenticated
    # relocation site to the object's runtime-layout arena address, which is
    # the form the executor's resource table admits (and the form Linux
    # __pa() subtracts page_offset_base from).
    segment_by_name = {value["name"]: value for value in segments}
    if len(segment_by_name) != len(segments):
        fail("successor runtime segment name is ambiguous")
    for relocation, place in runtime_object_root_sites:
        segment = segment_by_name.get(relocation["runtime_segment"])
        if (segment is None or segment.get("permissions") != "rw" or
                segment.get("donor_resource") is not False or
                not isinstance(segment.get("bytes"), int) or
                segment["bytes"] < relocation["minimum_bytes"]):
            fail("runtime object root storage is not successor-owned state")
        applied = (RUNTIME_LAYOUT_ARENA_USER_BASE +
                   segment["virtual_offset"])
        write_unsigned(buffer, place + 4, applied & 0xffffffff, 4,
                       "runtime object root LDDW low")
        write_unsigned(buffer, place + 12, applied >> 32, 4,
                       "runtime object root LDDW high")
        relocation_certificates.append({
            "id": relocation["id"], "isa": "bpf",
            "place": virtual_base + place,
            "target": applied, "applied_value": applied,
            "type": relocation["relocation"],
            "resolution": "successor-runtime-object-root-arena-address",
            "runtime_segment": relocation["runtime_segment"],
            "runtime_segment_identity": segment.get("id"),
            "native_fallback": 0,
        })

    def info_member(name: str) -> int:
        return pcpu_info_offset + pcpu_alloc_info_layout["members"][name][
            "offset"]

    for name, value in (
            ("static_size", pcpu_static_bytes),
            ("reserved_size", 0),
            ("dyn_size", pcpu_dynamic_bytes),
            ("unit_size", pcpu_unit_bytes),
            ("atom_size", PAGE_BYTES),
            ("alloc_size", pcpu_unit_bytes),
            ("__ai_size", PAGE_BYTES)):
        write_unsigned(buffer, info_member(name), value, 8,
                       f"successor pcpu alloc_info {name}")
    write_unsigned(buffer, info_member("nr_groups"), args.cpu_count, 4,
                   "successor pcpu alloc_info group count")
    groups_offset = info_member("groups")
    cpu_maps_offset = align_up(
        groups_offset + args.cpu_count * pcpu_group_info_layout["bytes"], 4)
    if cpu_maps_offset + args.cpu_count * 4 > pcpu_info_offset + PAGE_BYTES:
        fail("successor pcpu alloc_info escapes its typed page")
    for cpu, delta in enumerate(percpu_deltas):
        group = groups_offset + cpu * pcpu_group_info_layout["bytes"]
        write_unsigned(
            buffer,
            group + pcpu_group_info_layout["members"]["nr_units"]["offset"],
            1, 4, "successor pcpu group unit count")
        write_unsigned(
            buffer,
            group + pcpu_group_info_layout["members"]["base_offset"]["offset"],
            delta, 8, "successor pcpu group base offset")
        cpu_map = cpu_maps_offset + cpu * 4
        write_unsigned(
            buffer,
            group + pcpu_group_info_layout["members"]["cpu_map"]["offset"],
            virtual_base + cpu_map, 8,
            "successor pcpu group CPU map pointer")
        write_unsigned(buffer, cpu_map, cpu, 4,
                       "successor pcpu group CPU identity")

    memblock = runtime_symbol("memblock", memblock_layout["bytes"])
    if memblock["implementation"] != "canonical-bpf":
        fail("compiled Linux memblock root is not canonical state")
    memory_regions_offset = pcpu_bootstrap_offset
    reserved_regions_offset = align_up(
        memory_regions_offset + 128 * memblock_region_layout["bytes"],
        PAGE_BYTES)
    bootstrap_pool_offset = align_up(
        reserved_regions_offset + 128 * memblock_region_layout["bytes"],
        PAGE_BYTES)
    bootstrap_pool_bytes = (pcpu_bootstrap_offset + pcpu_bootstrap_bytes -
                            bootstrap_pool_offset)
    if bootstrap_pool_bytes < 32768:
        fail("successor pcpu memblock bootstrap pool is too small")

    def memblock_member(name: str) -> int:
        return memblock["virtual_offset"] + memblock_layout["members"][name][
            "offset"]

    write_unsigned(buffer, memblock_member("bottom_up"), 0, 1,
                   "successor pcpu memblock direction")
    write_unsigned(buffer, memblock_member("current_limit"), (1 << 64) - 1,
                   8, "successor pcpu memblock physical limit")

    def materialize_memblock_type(offset: int, count: int, total: int,
                                  regions: int, what: str) -> None:
        for name, value in (("cnt", count), ("max", 128),
                            ("total_size", total),
                            ("regions", virtual_base + regions)):
            write_unsigned(
                buffer, offset + memblock_type_layout["members"][name]["offset"],
                value, 8, f"{what} {name}")

    materialize_memblock_type(
        memblock_member("memory"), 1, bootstrap_pool_bytes,
        memory_regions_offset, "successor pcpu memblock memory")
    materialize_memblock_type(
        memblock_member("reserved"), 0, 0, reserved_regions_offset,
        "successor pcpu memblock reserved")
    write_unsigned(
        buffer,
        memory_regions_offset + memblock_region_layout["members"]["base"][
            "offset"],
        physical_base + bootstrap_pool_offset, 8,
        "successor pcpu memblock pool physical base")
    write_unsigned(
        buffer,
        memory_regions_offset + memblock_region_layout["members"]["size"][
            "offset"],
        bootstrap_pool_bytes, 8, "successor pcpu memblock pool bytes")
    write_unsigned(
        buffer,
        memory_regions_offset + memblock_region_layout["members"]["flags"][
            "offset"],
        0, 4, "successor pcpu memblock pool flags")

    pcpu_info_input = runtime_symbol(PCPU_ALLOC_INFO_SYMBOL, 8)
    pcpu_base_input = runtime_symbol(PCPU_BASE_SYMBOL, 8)
    if any(value["implementation"] != "canonical-bpf" for value in (
            pcpu_info_input, pcpu_base_input)):
        fail("successor pcpu boot inputs are not canonical state")
    write_unsigned(buffer, pcpu_info_input["virtual_offset"],
                   virtual_base + pcpu_info_offset, 8,
                   "successor pcpu canonical alloc_info input")
    write_unsigned(buffer, pcpu_base_input["virtual_offset"],
                   virtual_base + pcpu_arena_offset, 8,
                   "successor pcpu canonical base input")
    if immutable_ramfs_dir is not None:
        successor_initramfs, busybox_lineage = successor_immutable_initramfs(
            immutable_ramfs_dir)
        if (not busybox_path.is_file() or busybox_path.is_symlink() or
                source_component.sha256_file(busybox_path) !=
                busybox_lineage["source_sha256"]):
            fail("immutable ramfs BusyBox identity differs from runtime input")
        assert workload_fixtures_path is not None and workload_id is not None
        successor_workload = successor_workload_fixture(
            workload_fixtures_path, workload_id)
        if not set(successor_workload["requirements"]["ramfs_paths"]).issubset(
                busybox_lineage["ramfs_paths"]):
            fail("successor workload requires absent immutable ramfs paths")
    else:
        successor_initramfs, busybox_lineage = successor_busybox_initramfs(
            busybox_path)
        successor_workload = {
            "id": "legacy-busybox-echo",
            "exec": {"path": "/bin/busybox",
                     "argv": ["/bin/busybox", "echo", "EBPFOS"],
                     "env": []},
            "oracle": {"stdout": "EBPFOS\n", "exit_status": 0,
                       "stderr": ""},
            "requirements": {"busybox_applets": ["echo"],
                             "busybox_shell_applet_resolution":
                                 "PATH-applet-link",
                             "ramfs_paths": ["/bin/busybox"]},
            "runtime_proof": False,
            "fixture_sha256": source_component.stable_id(
                "legacy-successor-busybox-echo-fixture-v1"),
        }
    initramfs_offset = append_segment(
        buffer, segments, "successor-initramfs", successor_initramfs, "r",
        "successor-initramfs-vfs-state")
    initramfs_data = runtime_symbol(INITRAMFS_DATA_SYMBOL, 8)
    initramfs_bytes = runtime_symbol(INITRAMFS_BYTES_SYMBOL, 8)
    if any(value["implementation"] != "canonical-bpf" for value in (
            initramfs_data, initramfs_bytes)):
        fail("successor initramfs boot inputs are not canonical state")
    write_unsigned(buffer, initramfs_data["virtual_offset"],
                   virtual_base + initramfs_offset, 8,
                   "successor initramfs canonical data input")
    write_unsigned(buffer, initramfs_bytes["virtual_offset"],
                   len(successor_initramfs), 8,
                   "successor initramfs canonical size input")
    launch_offset = align_up(len(buffer), PAGE_BYTES)
    launch_raw, launch_lineage = successor_launch_vector(
        successor_workload, virtual_base + launch_offset)
    actual_launch_offset = append_segment(
        buffer, segments, "successor-workload-launch-vector", launch_raw, "r",
        "successor-workload-launch-state")
    if actual_launch_offset != launch_offset:
        fail("successor workload launch segment placement differs")
    for symbol_name, address, description in (
            (LAUNCH_PATH_SYMBOL, launch_lineage["path_address"],
             "successor workload path input"),
            (LAUNCH_ARGV_SYMBOL, launch_lineage["argv_address"],
             "successor workload argv input"),
            (LAUNCH_ENVP_SYMBOL, launch_lineage["envp_address"],
             "successor workload envp input")):
        symbol = runtime_symbol(symbol_name, 8)
        if (symbol["implementation"] != "canonical-bpf" or
                symbol.get("donor_resource") is not False):
            fail("successor workload launch input is not canonical state")
        write_unsigned(buffer, symbol["virtual_offset"], address, 8,
                       description)

    # Materialize the alloc_large_system_hash() results consumed by the
    # compiled dcache, inode, and mount implementations.  These are ordinary
    # successor-owned Linux state roots; their only native consumers are the
    # hash-bound runtime-constant KOperation immediates patched below.
    vfs_hash_buckets = 1 << VFS_HASH_BITS

    def materialize_vfs_hash(name: str, pointer_name: str,
                             shift_name: str, mask_name: str | None,
                             runtime_shift: bool) -> Mapping[str, Any]:
        pointer = runtime_symbol(pointer_name, 8)
        shift = runtime_symbol(shift_name, 4)
        mask = (runtime_symbol(mask_name, 4)
                if mask_name is not None else None)
        roots = [pointer, shift, *([mask] if mask is not None else [])]
        if any(value["implementation"] != "canonical-bpf" or
               value["donor_resource"] is not False for value in roots):
            fail(f"compiled Linux {name} hash roots are not canonical state")
        table_bytes = vfs_hash_buckets * 8
        table_offset = append_segment(
            buffer, segments, f"successor-vfs-{name}-hash",
            b"\0" * table_bytes, "rw", "successor-compiled-linux-vfs-state",
            alignment=PAGE_BYTES)
        table_address = virtual_base + table_offset
        write_unsigned(buffer, pointer["virtual_offset"], table_address, 8,
                       f"successor {name} hash table pointer")
        shift_value = 32 - VFS_HASH_BITS if runtime_shift else VFS_HASH_BITS
        write_unsigned(buffer, shift["virtual_offset"], shift_value, 4,
                       f"successor {name} hash shift")
        if mask is not None:
            write_unsigned(buffer, mask["virtual_offset"],
                           vfs_hash_buckets - 1, 4,
                           f"successor {name} hash mask")
        return {
            "name": name, "table": table_address, "bytes": table_bytes,
            "buckets": vfs_hash_buckets, "shift": shift_value,
            "mask": vfs_hash_buckets - 1 if mask is not None else None,
            "pointer_identity": pointer["id"], "shift_identity": shift["id"],
            "mask_identity": mask["id"] if mask is not None else None,
            "owner": "successor-compiled-linux-vfs-state",
            "donor_resource": False, "native_fallback": 0,
        }

    vfs_hash_state = [
        materialize_vfs_hash(
            "dentry", "dentry_hashtable", "d_hash_shift", None, True),
        materialize_vfs_hash(
            "inode", "inode_hashtable", "i_hash_shift", "i_hash_mask",
            False),
        materialize_vfs_hash(
            "mount", "mount_hashtable", "m_hash_shift", "m_hash_mask",
            False),
        materialize_vfs_hash(
            "mountpoint", "mountpoint_hashtable", "mp_hash_shift",
            "mp_hash_mask", False),
    ]

    # Instantiate every global list_lru root selected by the compiled
    # tinyconfig initializers.  The one-node topology and all field offsets
    # come from the authenticated config-specific LLVM/DWARF closure; no
    # workload or native subsystem hook participates in this state creation.
    list_lru_raw = bytearray(
        len(list_lru_specs) * list_lru_node_layout["bytes"])
    list_lru_offset = append_segment(
        buffer, segments, "successor-compiled-list-lru-state",
        bytes(list_lru_raw), "rw", "successor-compiled-linux-vfs-state",
        alignment=64)
    list_lru_state = []
    for index, spec in enumerate(list_lru_specs):
        root = runtime_symbol(spec["name"], list_lru_layout["bytes"])
        if (root["implementation"] != "canonical-bpf" or
                root["donor_resource"] is not False):
            fail(f"compiled Linux list_lru root is not canonical: {spec['name']}")
        node_offset = (list_lru_offset +
                       index * list_lru_node_layout["bytes"])
        node_address = virtual_base + node_offset
        list_address = (node_address +
                        list_lru_node_layout["members"]["lru"]["offset"] +
                        list_lru_one_layout["members"]["list"]["offset"])
        write_unsigned(buffer, root["virtual_offset"], node_address, 8,
                       f"successor {spec['name']} list_lru node")
        write_unsigned(buffer, node_offset, list_address, 8,
                       f"successor {spec['name']} empty list next")
        write_unsigned(buffer, node_offset + 8, list_address, 8,
                       f"successor {spec['name']} empty list previous")
        list_lru_state.append({
            **spec, "root_identity": root["id"],
            "root": root["virtual_address"], "node": node_address,
            "nodes": 1, "node_bytes": list_lru_node_layout["bytes"],
            "owner": "successor-compiled-linux-vfs-state",
            "donor_resource": False, "native_fallback": 0,
        })
    if (actual_allocator_metadata_offset != allocator_metadata_offset or
            actual_allocator_arena_offset != allocator_arena_offset or
            arena_cursor > args.free_page_bytes):
        fail("successor allocator arena layout changed during materialization")

    def cache_member(plan: Mapping[str, Any], member: str) -> int:
        return (cache_state_offset + plan["cache_offset"] +
                kmem_cache_layout["members"][member]["offset"])

    cache_state_lineage = []
    kmalloc_caches = runtime_symbol_by_name.get("kmalloc_caches")
    slab_state = runtime_symbol_by_name.get("slab_state")
    vmemmap_base_symbol = runtime_symbol_by_name.get("vmemmap_base")
    page_offset_base_symbol = runtime_symbol_by_name.get("page_offset_base")
    contig_page_data = runtime_symbol_by_name.get("contig_page_data")
    boot_pageset = runtime_symbol_by_name.get("boot_pageset")
    boot_zonestats = runtime_symbol_by_name.get("boot_zonestats")
    boot_nodestats = runtime_symbol_by_name.get("boot_nodestats")
    totalram_pages_root = runtime_symbol_by_name.get("_totalram_pages")
    memory_extent_roots = {
        name: runtime_symbol_by_name.get(name)
        for name in ("min_low_pfn", "max_low_pfn", "max_pfn",
                     "max_possible_pfn", "max_mapnr",
                     "highest_memmap_pfn")
    }
    mobility_disabled = runtime_symbol_by_name.get(
        "page_group_by_mobility_disabled")
    if (kmalloc_caches is None or
            kmalloc_caches["bytes"] != (len(kmalloc_sizes) + 1) * 8 or
            slab_state is None or slab_state["bytes"] != 4 or
            vmemmap_base_symbol is None or vmemmap_base_symbol["bytes"] != 8 or
            page_offset_base_symbol is None or
            page_offset_base_symbol["bytes"] != 8):
        fail("compiled Linux allocator root state is absent")
    if (contig_page_data is None or
            contig_page_data["bytes"] != pglist_data_layout["bytes"] or
            boot_pageset is None or
            boot_pageset["bytes"] != per_cpu_pages_layout["bytes"] or
            boot_zonestats is None or
            boot_zonestats["bytes"] != per_cpu_zonestat_layout["bytes"] or
            boot_nodestats is None or
            boot_nodestats["bytes"] != per_cpu_nodestat_layout["bytes"] or
            mobility_disabled is None or mobility_disabled["bytes"] != 4 or
            any(value.get("implementation") != "canonical-bpf" or
                value.get("donor_resource") is not False
                for value in (contig_page_data, boot_pageset,
                              boot_zonestats, boot_nodestats,
                              mobility_disabled))):
        fail("compiled Linux buddy allocator root state is absent")
    if (totalram_pages_root is None or totalram_pages_root["bytes"] != 8 or
            totalram_pages_root.get("implementation") != "canonical-bpf" or
            totalram_pages_root.get("donor_resource") is not False):
        fail("compiled Linux total-RAM root state is absent")
    if any(value is None or value["bytes"] != 8 or
           value.get("implementation") != "canonical-bpf" or
           value.get("donor_resource") is not False
           for value in memory_extent_roots.values()):
        fail("compiled Linux PFN extent root state is absent")
    first_pfn = (physical_base + allocator_arena_offset) // PAGE_BYTES
    successor_vmemmap_base = virtual_base + vmemmap_offset - first_pfn * 64
    write_unsigned(buffer, vmemmap_base_symbol["virtual_offset"],
                   successor_vmemmap_base, 8, "successor vmemmap base")
    if physical_base > RUNTIME_LAYOUT_ARENA_USER_BASE:
        fail("successor physical base exceeds its arena user address")
    # Canonical pointers stored in the runtime image use the arena user VMA,
    # not the donor kernel's direct map.  Linux __pa() subtracts
    # page_offset_base on that address-space arm, so bind the compiled root to
    # the unique translation that maps every arena offset to the corresponding
    # successor physical offset.
    successor_page_offset_base = (
        RUNTIME_LAYOUT_ARENA_USER_BASE - physical_base)
    write_unsigned(buffer, page_offset_base_symbol["virtual_offset"],
                   successor_page_offset_base, 8,
                   "successor arena page offset base")

    # Materialize the CONFIG_SPARSEMEM_EXTREME topology for exactly the PFNs
    # owned by the successor allocator.  Section/root geometry and the
    # flexible usage size are taken from the compiled pfn_valid LLVM and
    # config-specific DWARF, so this is Linux state generation rather than an
    # allocator-call or workload hook.
    mem_section_root = runtime_symbol("mem_section", 8)
    if (mem_section_root["implementation"] != "canonical-bpf" or
            mem_section_root["donor_resource"] is not False):
        fail("compiled Linux sparsemem root is not canonical state")
    pfn_section_shift = sparsemem_profile["pfn_section_shift"]
    sections_per_root = sparsemem_profile["sections_per_root"]
    first_section = first_pfn >> pfn_section_shift
    last_section = ((first_pfn + total_allocator_pages - 1) >>
                    pfn_section_shift)
    populated_sections = list(range(first_section, last_section + 1))
    populated_roots = sorted(set(
        section // sections_per_root for section in populated_sections))
    root_table_entries = populated_roots[-1] + 1
    root_table_offset = append_segment(
        buffer, segments, "successor-compiled-sparsemem-root-table",
        b"\0" * (root_table_entries * 8), "rw",
        "successor-compiled-linux-sparsemem-state")
    section_roots_offset = append_segment(
        buffer, segments, "successor-compiled-sparsemem-sections",
        b"\0" * (len(populated_roots) * PAGE_BYTES), "rw",
        "successor-compiled-linux-sparsemem-state")
    usage_offset = append_segment(
        buffer, segments, "successor-compiled-sparsemem-usage",
        b"\0" * (len(populated_sections) *
                   sparsemem_profile["usage_bytes"]), "rw",
        "successor-compiled-linux-sparsemem-state", alignment=8)
    write_unsigned(buffer, mem_section_root["virtual_offset"],
                   virtual_base + root_table_offset, 8,
                   "successor sparsemem canonical root table")
    root_slot_by_number = {
        root: index for index, root in enumerate(populated_roots)}
    for root, index in root_slot_by_number.items():
        write_unsigned(buffer, root_table_offset + root * 8,
                       virtual_base + section_roots_offset + index * PAGE_BYTES,
                       8, "successor sparsemem section root")
    subsection_shift = sparsemem_profile["subsection_pfn_shift"]
    subsection_mask = sparsemem_profile["subsection_count"] - 1
    subsection_offset = mem_section_usage_layout["members"][
        "subsection_map"]["offset"]
    section_state = []
    for index, section in enumerate(populated_sections):
        root = section // sections_per_root
        slot = section & (sections_per_root - 1)
        descriptor = (section_roots_offset +
                      root_slot_by_number[root] * PAGE_BYTES +
                      slot * mem_section_layout["bytes"])
        usage = usage_offset + index * sparsemem_profile["usage_bytes"]
        # sparse_init_one_section() encodes mem_map - section_start_pfn;
        # vmemmap_base is already that config-specific struct-page base.
        write_unsigned(buffer, descriptor, successor_vmemmap_base | 7, 8,
                       "successor sparsemem section map")
        write_unsigned(buffer, descriptor + 8, virtual_base + usage, 8,
                       "successor sparsemem usage pointer")
        owned_first = max(first_pfn, section << pfn_section_shift)
        owned_last = min(first_pfn + total_allocator_pages,
                         (section + 1) << pfn_section_shift)
        first_subsection = ((owned_first >> subsection_shift) &
                            subsection_mask)
        last_subsection = (((owned_last - 1) >> subsection_shift) &
                           subsection_mask)
        for subsection_index in range(first_subsection,
                                      last_subsection + 1):
            word = subsection_index // 64
            bit = subsection_index & 63
            word_offset = usage + subsection_offset + word * 8
            value = int.from_bytes(buffer[word_offset:word_offset + 8],
                                   "little") | 1 << bit
            write_unsigned(buffer, word_offset, value, 8,
                           "successor sparsemem subsection bitmap")
        section_state.append({
            "section": section, "root": root, "slot": slot,
            "descriptor": virtual_base + descriptor,
            "usage": virtual_base + usage,
            "first_pfn": owned_first, "end_pfn": owned_last,
        })
    sparsemem_state = {
        "id": source_component.stable_id(
            "tinyconfig-successor-sparsemem-state-v1",
            mem_section_root["id"], sparsemem_profile, section_state,
            successor_vmemmap_base),
        "root_identity": mem_section_root["id"],
        "root_table": virtual_base + root_table_offset,
        "root_table_entries": root_table_entries,
        "section_roots": len(populated_roots),
        "sections": section_state,
        "profile": sparsemem_profile,
        "encoded_mem_map": successor_vmemmap_base | 7,
        "owner": "successor-compiled-linux-sparsemem-state",
        "donor_resource": False, "native_fallback": 0,
    }
    write_unsigned(buffer, slab_state["virtual_offset"], 2, 4,
                   "successor SLUB UP state")
    # The donor capture allocator is a generated contiguous sub-arena, not a
    # sparse view over the preceding compiled cache pools.  This preserves the
    # generic sequential donor allocator and keeps ordinary layout policy in
    # the parent generator rather than Linux runtime_root.c.
    allocator_state["application_start_page"] = \
        application_allocator_start_page
    allocator_state["reserved_pages"] = 0
    allocator_state["vmemmap_base"] = successor_vmemmap_base
    allocator_state["page_offset_base"] = successor_page_offset_base
    allocator_state["cache_pools"] = len(cache_plans)
    allocator_state["cache_objects"] = sum(
        value["capacity"] for value in cache_plans)
    allocator_state["sparsemem"] = sparsemem_state

    # The compiled cache pools, contiguous donor-capture sub-arena, and Linux
    # buddy allocator own disjoint PFN intervals in one typed successor arena.
    buddy_start_page = (application_allocator_start_page +
                        allocator_state["pages"])
    buddy_pages = total_allocator_pages - buddy_start_page
    buddy_blocks = linux_buddy_blocks(
        first_pfn, buddy_start_page, buddy_pages)
    buddy_by_order: dict[int, list[int]] = collections.defaultdict(list)
    for page, order in buddy_blocks:
        buddy_by_order[order].append(page)
    for page in range(total_allocator_pages):
        descriptor = (vmemmap_offset +
                      page * page_type_layout["structure_bytes"])
        write_unsigned(
            buffer, descriptor + page_type_layout["offset"], 0xffffffff, 4,
            "successor free page initial type")

    pgdat_offset = contig_page_data["virtual_offset"]
    pgdat_address = contig_page_data["virtual_address"]
    zone_offset = pgdat_offset + pgdat_zones_layout["offset"]
    zone_address = virtual_base + zone_offset
    buddy_start_pfn = first_pfn + buddy_start_page
    write_unsigned(buffer, mobility_disabled["virtual_offset"], 1, 4,
                   "successor single-zone mobility policy")
    for index in range(4):
        write_unsigned(
            buffer, zone_offset + zone_watermark_layout["offset"] + index * 8,
            0, 8, "successor zone watermark")
    for index in range(3):
        write_unsigned(
            buffer, zone_offset + zone_reserve_layout["offset"] + index * 8,
            0, 8, "successor zone lowmem reserve")
    write_unsigned(buffer, zone_offset + zone_pgdat_layout["offset"],
                   pgdat_address, 8, "successor zone pgdat")
    write_unsigned(buffer, zone_offset + zone_pageset_layout["offset"],
                   boot_pageset["virtual_address"], 8,
                   "successor zone per-CPU pageset")
    write_unsigned(buffer, zone_offset + zone_zonestats_layout["offset"],
                   boot_zonestats["virtual_address"], 8,
                   "successor zone per-CPU statistics")
    write_unsigned(buffer, zone_offset + zone_start_pfn_layout["offset"],
                   buddy_start_pfn, 8, "successor zone start PFN")
    for member, label in (
            (zone_managed_pages_layout, "managed"),
            (zone_spanned_pages_layout, "spanned"),
            (zone_present_pages_layout, "present")):
        write_unsigned(buffer, zone_offset + member["offset"], buddy_pages, 8,
                       f"successor zone {label} pages")
    write_unsigned(buffer, zone_offset + zone_initialized_layout["offset"],
                   1, 4, "successor zone initialized")
    write_unsigned(buffer, zone_offset + zone_flags_layout["offset"], 0, 8,
                   "successor zone flags")
    write_unsigned(buffer, zone_offset + zone_lock_layout["offset"], 0, 4,
                   "successor zone lock")
    write_unsigned(buffer, zone_offset + zone_vm_stat_layout["offset"],
                   buddy_pages, 8, "successor zone NR_FREE_PAGES")

    for order in range(LINUX_MAX_PAGE_ORDER + 1):
        area_offset = (zone_offset + zone_free_area_layout["offset"] +
                       order * free_area_count_layout["structure_bytes"])
        for migratetype in range(LINUX_MIGRATE_TYPES):
            head_offset = (area_offset + free_area_list_layout["offset"] +
                           migratetype * 16)
            head_address = virtual_base + head_offset
            write_unsigned(buffer, head_offset, head_address, 8,
                           "successor empty buddy list next")
            write_unsigned(buffer, head_offset + 8, head_address, 8,
                           "successor empty buddy list previous")
        nodes = [
            virtual_base + vmemmap_offset +
            page * page_type_layout["structure_bytes"] +
            page_buddy_list_layout["offset"]
            for page in buddy_by_order.get(order, [])
        ]
        head_offset = area_offset + free_area_list_layout["offset"]
        head_address = virtual_base + head_offset
        if nodes:
            write_unsigned(buffer, head_offset, nodes[0], 8,
                           "successor buddy list first")
            write_unsigned(buffer, head_offset + 8, nodes[-1], 8,
                           "successor buddy list last")
        for index, (page, node) in enumerate(zip(
                buddy_by_order.get(order, []), nodes)):
            descriptor = (vmemmap_offset +
                          page * page_type_layout["structure_bytes"])
            previous = head_address if index == 0 else nodes[index - 1]
            following = (head_address if index + 1 == len(nodes)
                         else nodes[index + 1])
            write_unsigned(buffer, descriptor + page_flags_layout["offset"],
                           0, 8, "successor buddy page flags")
            write_unsigned(buffer, descriptor + page_buddy_list_layout["offset"],
                           following, 8, "successor buddy list next")
            write_unsigned(
                buffer, descriptor + page_buddy_list_layout["offset"] + 8,
                previous, 8, "successor buddy list previous")
            write_unsigned(buffer, descriptor + page_private_layout["offset"],
                           order, 8, "successor buddy page order")
            write_unsigned(buffer, descriptor + page_type_layout["offset"],
                           0xf0000000, 4, "successor buddy page type")
            write_unsigned(buffer, descriptor + page_refcount_layout["offset"],
                           0, 4, "successor buddy page refcount")
        write_unsigned(buffer, area_offset + free_area_count_layout["offset"],
                       len(nodes), 8, "successor buddy free block count")

    zonelist_offset = pgdat_offset + pgdat_zonelists_layout["offset"]
    zoneref_offset = zonelist_offset + zonelist_refs_layout["offset"]
    write_unsigned(buffer, zoneref_offset + zoneref_zone_layout["offset"],
                   zone_address, 8, "successor zonelist zone")
    write_unsigned(buffer, zoneref_offset + zoneref_index_layout["offset"],
                   0, 4, "successor zonelist zone index")
    write_unsigned(buffer, pgdat_offset + pgdat_nr_zones_layout["offset"],
                   1, 4, "successor pgdat zone count")
    write_unsigned(buffer, pgdat_offset + pgdat_start_pfn_layout["offset"],
                   buddy_start_pfn, 8, "successor pgdat start PFN")
    write_unsigned(buffer, pgdat_offset + pgdat_present_pages_layout["offset"],
                   buddy_pages, 8, "successor pgdat present pages")
    write_unsigned(buffer, pgdat_offset + pgdat_spanned_pages_layout["offset"],
                   buddy_pages, 8, "successor pgdat spanned pages")
    write_unsigned(buffer, pgdat_offset + pgdat_node_id_layout["offset"],
                   0, 4, "successor pgdat node ID")
    write_unsigned(buffer, pgdat_offset + pgdat_nodestats_layout["offset"],
                   boot_nodestats["virtual_address"], 8,
                   "successor pgdat per-CPU node statistics")

    boot_pageset_relative = percpu_relative(
        "boot_pageset", per_cpu_pages_layout["bytes"])
    boot_nodestats_relative = percpu_relative(
        "boot_nodestats", per_cpu_nodestat_layout["bytes"])
    boot_zonestats_relative = percpu_relative(
        "boot_zonestats", per_cpu_zonestat_layout["bytes"])
    for instance_offset in percpu_instance_offsets:
        pageset_offset = instance_offset + boot_pageset_relative
        write_unsigned(buffer, pageset_offset + pcp_batch_layout["offset"],
                       1, 4, "successor PCP batch")
        for index in range(LINUX_PCP_LISTS):
            head_offset = pageset_offset + pcp_lists_layout["offset"] + index * 16
            head_address = virtual_base + head_offset
            write_unsigned(buffer, head_offset, head_address, 8,
                           "successor empty PCP list next")
            write_unsigned(buffer, head_offset + 8, head_address, 8,
                           "successor empty PCP list previous")
        write_unsigned(
            buffer, instance_offset + boot_nodestats_relative +
            per_cpu_nodestat_layout["members"]["stat_threshold"]["offset"],
            32, 1, "successor per-CPU node-stat threshold")
        write_unsigned(
            buffer, instance_offset + boot_zonestats_relative +
            per_cpu_zonestat_layout["members"]["stat_threshold"]["offset"],
            32, 1, "successor per-CPU zone-stat threshold")

    buddy_state = {
        "id": source_component.stable_id(
            "tinyconfig-successor-linux-buddy-state-v1",
            contig_page_data["id"], boot_pageset["id"],
            boot_zonestats["id"], boot_nodestats["id"],
            buddy_start_pfn, buddy_pages, buddy_blocks),
        "pgdat": pgdat_address, "zone": zone_address, "zone_index": 0,
        "percpu_pageset": boot_pageset["virtual_address"],
        "percpu_zonestats": boot_zonestats["virtual_address"],
        "percpu_nodestats": boot_nodestats["virtual_address"],
        "start_page": buddy_start_page, "start_pfn": buddy_start_pfn,
        "pages": buddy_pages, "blocks": len(buddy_blocks),
        "blocks_by_order": {
            str(order): len(buddy_by_order.get(order, []))
            for order in range(LINUX_MAX_PAGE_ORDER + 1)},
        "migratetype": 0, "pcp_instances": len(percpu_instance_offsets),
        "source": "compiled-tinyconfig-linux-buddy-zone-pcp-state",
        "owner": "successor-page-allocator", "donor_resource": False,
        "native_fallback": 0,
    }
    allocator_state["arena_pages"] = total_allocator_pages
    # Linux VM commit accounting is part of the compiled allocator state.
    # The successor owns this entire typed arena, including the reserved
    # application/cache interval and the disjoint buddy interval, so publish
    # that exact ownership as the canonical _totalram_pages root.
    write_unsigned(buffer, totalram_pages_root["virtual_offset"],
                   total_allocator_pages, 8,
                   "successor compiled Linux total RAM pages")
    end_pfn = first_pfn + total_allocator_pages
    memory_extent_values = {
        "min_low_pfn": first_pfn,
        "max_low_pfn": end_pfn,
        "max_pfn": end_pfn,
        "max_possible_pfn": end_pfn,
        "max_mapnr": total_allocator_pages,
        "highest_memmap_pfn": end_pfn - 1,
    }
    for name, value in memory_extent_values.items():
        write_unsigned(buffer, memory_extent_roots[name]["virtual_offset"],
                       value, 8, f"successor compiled Linux {name}")
    allocator_state["totalram_pages"] = {
        "root": totalram_pages_root["virtual_address"],
        "root_identity": totalram_pages_root["id"],
        "pages": total_allocator_pages,
        "owner": "successor-page-allocator",
        "donor_resource": False, "native_fallback": 0,
    }
    allocator_state["pfn_extent"] = {
        "first_pfn": first_pfn, "end_pfn": end_pfn,
        "max_mapnr": total_allocator_pages,
        "highest_memmap_pfn": end_pfn - 1,
        "roots": {
            name: {"address": memory_extent_roots[name]["virtual_address"],
                   "identity": memory_extent_roots[name]["id"],
                   "value": value}
            for name, value in memory_extent_values.items()
        },
        "owner": "successor-page-allocator",
        "donor_resource": False, "native_fallback": 0,
    }
    allocator_state["application_free_pages"] = \
        APPLICATION_ALLOCATOR_FREE_PAGES
    allocator_state["buddy"] = buddy_state
    memset_component = runtime_symbol(
        "__ebpfos_component_llvm_memset_p0_i64")
    if (memset_component["implementation"] != "canonical-bpf" or
            memset_component["symbol_type"] != whole_image.STT_FUNC or
            memset_component["id"] != memset_component_identity):
        fail("compiled cache constructor memset component is absent")
    memcpy_component = runtime_symbol(
        "__ebpfos_component_llvm_memcpy_p0_p0_i64")
    if (memcpy_component["implementation"] != "canonical-bpf" or
            memcpy_component["symbol_type"] != whole_image.STT_FUNC or
            memcpy_component["id"] != memcpy_component_identity):
        fail("compiled canonical memcpy component is absent")
    cache_constructor_state = []
    generated_function_pointer_fields = []
    for plan in cache_plans:
        cache_address = virtual_base + cache_state_offset + plan["cache_offset"]
        sheaves_address = (virtual_base + cache_state_offset +
                           plan["sheaves_offset"])
        sheaf_address = virtual_base + cache_state_offset + plan["sheaf_offset"]
        object_base = (RUNTIME_LAYOUT_ARENA_USER_BASE +
                       allocator_arena_offset + plan["object_arena_offset"])
        write_unsigned(buffer, cache_member(plan, "cpu_sheaves"),
                       sheaves_address, 8, "successor cache CPU sheaves")
        write_unsigned(buffer, cache_member(plan, "size"),
                       plan["object_stride"], 4, "successor cache size")
        write_unsigned(buffer, cache_member(plan, "object_size"),
                       plan["object_bytes"], 4,
                       "successor cache object size")
        write_unsigned(buffer, cache_member(plan, "offset"), plan["freepointer_offset"], 4,
                       "successor cache freelist offset")
        if plan["capacity"] % len(percpu_deltas):
            fail("cache object pool cannot be divided equally across CPUs")
        write_unsigned(buffer, cache_member(plan, "sheaf_capacity"),
                       plan["capacity"] // len(percpu_deltas), 4,
                       "successor cache sheaf capacity")
        write_unsigned(buffer, cache_member(plan, "inuse"),
                       plan["inuse"], 4,
                       "successor cache inuse bytes")
        write_unsigned(buffer, cache_member(plan, "align"), 16, 4,
                       "successor cache object alignment")
        write_unsigned(buffer, cache_member(plan, "allocflags"), gfp_comp, 4, "successor cache compound allocation")
        for member in ("oo", "min"):
            write_unsigned(buffer, cache_member(plan, member),
                           (plan["folio_order"] << 16) | plan["objects_per_folio"],
                           4, "successor cache " + member)
        write_unsigned(buffer, cache_member(plan, "refcount"), 1, 4, "successor cache refcount")
        shift = (plan["object_stride"] - 1).bit_length()
        reciprocal = (((1 << 32) * ((1 << shift) - plan["object_stride"])) // plan["object_stride"] + 1) & 0xffffffff
        for name, value, width in (("m", reciprocal, 4), ("sh1", min(shift, 1), 1), ("sh2", max(shift - 1, 0), 1)):
            write_unsigned(buffer, cache_member(plan, "reciprocal_size") + reciprocal_layout["members"][name]["offset"], value, width, "successor cache reciprocal " + name)
        for name, cache_object_layout, lists in (("node", cache_node_layout, ("partial",)),
                                    ("barn", cache_barn_layout, ("sheaves_full", "sheaves_empty"))):
            offset = cache_state_offset + plan[name + "_offset"]
            pointer = cache_member(plan, "per_node") + cache_node_ptrs_layout["members"][name]["offset"]
            write_unsigned(buffer, pointer, virtual_base + offset, 8, "successor cache " + name)
            for member in lists:
                list_offset = offset + cache_object_layout["members"][member]["offset"]
                for delta in (0, 8):
                    write_unsigned(buffer, list_offset + delta, virtual_base + list_offset, 8, "successor cache empty " + member)
        constructor = None
        constructor_recipe = None
        if plan.get("constructor") is not None:
            constructor = runtime_symbol(plan["constructor"])
            if (constructor["implementation"] != "canonical-bpf" or
                    constructor["symbol_type"] != whole_image.STT_FUNC or
                    constructor["bytes"] <= 0):
                fail(f"compiled cache constructor is absent: {plan['name']}")
            constructor_recipe = cold_recipes.get((plan["constructor"], plan["object_bytes"]))
            if constructor_recipe is None:
                fail(f"compiled cache constructor cold state is unsupported: {plan['name']}")
        if constructor_recipe is not None:
            constructor_functions = []
            for name, llvm_sha in constructor_recipe["functions"].items():
                function = runtime_symbol(name)
                if function["implementation"] != "canonical-bpf" or function["symbol_type"] != whole_image.STT_FUNC:
                    fail("cold initializer helper lacks canonical function identity")
                raw = bytes(buffer[function["virtual_offset"]:function["virtual_offset"] + function["bytes"]])
                constructor_functions.append({"name": name, "id": function["id"],
                                              "llvm_sha256": llvm_sha,
                                              "runtime_bytes_sha256": source_component.sha256_bytes(raw)})
            # Compatibility description only; pointer authority comes from LLVM writes.
            self_writes = {(w["offset"], w["target_offset"]) for w in constructor_recipe["writes"] if w["kind"] == "self"}
            constructor_lists = sorted(offset for offset, target in self_writes
                                       if offset == target and (offset + 8, target) in self_writes)
            field_certificate = write_generated_function_pointer(
                buffer, cache_member(plan, "ctor"), constructor,
                next(segment for segment in segments if segment["virtual_offset"] == cache_state_offset),
                virtual_base)
            generated_function_pointer_fields.append(field_certificate)
            for index in range(plan["capacity"]):
                object_offset = (allocator_arena_offset +
                                 plan["object_arena_offset"] +
                                 cache_object_offset(plan, index))
                object_address = object_base + cache_object_offset(plan, index)
                cold_initializer.apply(buffer, object_offset, object_address, constructor_recipe)
            cache_constructor_state.append({
                "cache": plan["name"], "cache_spec_identity": plan["id"],
                "constructor": constructor["name"],
                "constructor_identity": constructor["id"],
                "constructor_address": constructor["virtual_address"],
                "function_pointer_certificate_id": field_certificate["id"],
                "function_pointer_field_offset": field_certificate["field_offset"],
                "profile": "llvm-cold-object-initializer-v1",
                "recipe": constructor_recipe, "functions": constructor_functions,
                "list_offsets": constructor_lists,
                "objects": plan["capacity"],
                "owner": "successor-page-allocator",
                "donor_resource": False, "native_fallback": 0,
            })
        cpu_sheaves = initialize_cache_cpu_sheaves(
            buffer, plan, percpu_deltas, cache_state_offset, virtual_base,
            cache_address, object_base, percpu_sheaves_layout, slab_sheaf_layout)
        first_page = plan["object_arena_offset"] // PAGE_BYTES
        page_count = plan["object_arena_bytes"] // PAGE_BYTES
        initialize_slab_folios(buffer, plan, vmemmap_offset, virtual_base,
                               cache_address, slab_geometry_layouts,
                               configured("CONFIG_HUGETLB_PAGE_OPTIMIZE_VMEMMAP"), tail_mapping)
        global_symbol = runtime_symbol_by_name.get(plan["name"])
        if "kmalloc_index" in plan:
            write_unsigned(
                buffer, kmalloc_caches["virtual_offset"] +
                plan["kmalloc_index"] * 8,
                cache_address, 8, "successor kmalloc cache root")
            symbol_identity = kmalloc_caches["id"]
        else:
            if (global_symbol is None or global_symbol["bytes"] != 8 or
                    global_symbol["implementation"] != "canonical-bpf" or
                    global_symbol.get("donor_resource") is not False):
                fail(f"compiled cache root state is absent: {plan['name']}")
            write_unsigned(buffer, global_symbol["virtual_offset"],
                           cache_address, 8,
                           "successor compiled cache root")
            symbol_identity = global_symbol["id"]
        cache_state_lineage.append({
            "id": source_component.stable_id(
                "tinyconfig-successor-cache-pool-instance-v1", plan["id"],
                cache_address, object_base, plan["capacity"]),
            "spec_identity": plan["id"], "name": plan["name"],
            "descriptor_bytes": kmem_cache_layout["bytes"],
            "descriptor_placement_alignment": 64,
            "descriptor_source_binding": {
                "source_storage_symbol": "kmalloc_caches" if "kmalloc_index" in plan else plan["name"],
                "source_storage_offset": plan["kmalloc_index"] * 8 if "kmalloc_index" in plan else 0,
                "object_type": "struct.kmem_cache",
                "object_lifetime": "persistent-boot-metadata",
                "runtime_segment": "successor-compiled-slub-state",
                "binding_identity": plan["name"],
            },
            "root_symbol_identity": symbol_identity,
            "cache": cache_address, "cpu_sheaves": sheaves_address,
            "main_sheaf": sheaf_address, "object_base": object_base,
            "object_bytes": plan["object_bytes"],
            "object_stride": plan["object_stride"],
            "inuse": plan["inuse"], "freepointer_offset": plan["freepointer_offset"],
            "capacity": plan["capacity"], "pages": page_count,
            "requested_capacity": plan["requested_capacity"],
            "folio_order": plan["folio_order"], "folio_bytes": plan["folio_bytes"],
            "folio_count": plan["folio_count"], "objects_per_folio": plan["objects_per_folio"],
            "percpu_capacity": plan["capacity"] // len(percpu_deltas),
            "percpu_sheaves": cpu_sheaves,
            "constructor": (constructor["name"]
                            if constructor_recipe is not None else None),
            "constructor_initialized": constructor_recipe is not None,
            "implementation": "compiled-linux-slub-fast-path-state",
            "owner": "successor-page-allocator",
            "donor_resource": False, "native_fallback": 0,
        })

    try:
        published_bindings = published_roots.bind(
            published_certificates, cache_state_lineage, segments, runtime_symbols, buffer,
            virtual_base, image["inputs"].get("llvm_pointer_provenance_runtime_bytes", len(buffer)))
    except ValueError as error:
        fail(str(error))
    for relocation, place in published_relocations:
        binding = published_bindings[relocation["provider_id"]]
        address = binding["canonical_address"]
        write_unsigned(buffer, place + 4, address & 0xffffffff, 4, "published root low")
        write_unsigned(buffer, place + 12, address >> 32, 4, "published root high")
        relocation_certificates.append({
            "id": relocation["id"], "isa": "bpf", "place": virtual_base + place,
            "target": address, "applied_value": address, "type": "R_BPF_64_64",
            "resolution": "llvm-published-boot-object-" + binding["role"],
            "published_object": binding, "percpu_translation": False, "native_fallback": 0})

    # Native code and its translated instruction stream must exist before
    # page-table geometry and resource authority are planned.
    fault_sink = placed_fault_sink(buffer, runtime_symbol_by_name)
    upstream_jit_native = place_upstream_jit_native(
        args, buffer, segments, virtual_base, fault_sink is not None)
    publish_upstream_jit_programs(
        buffer, executor_names, entrypoint_programs, upstream_jit_native)
    jit_launch = direct_jit_launch(
        getattr(args, "upstream_jit_request", None),
        upstream_binding, upstream_jit_native, busybox_launch_component,
        entrypoint_programs)
    placed_fault_publication = None
    if upstream_jit_native is not None and fault_sink is not None:
        placed_members = upstream_jit_native.get("members",
                                                 [upstream_jit_native])
        if any(record.get("exception_table") for record in placed_members):
            region_layout = {
                name: dwarf_nested_member(
                    vmlinux, dwarfdump, "ebpfos_jit_fault_region", name)
                for name in ("node", "start", "end", "extable",
                             "num_exentries")}
            region_layout["region"] = region_layout["node"]
            placed_fault_publication = publish_placed_fault_regions(
                placed_members, buffer, segments, virtual_base,
                runtime_symbol_by_name, region_layout)
    continuation_chain_record = place_continuation_chain(
        continuation, buffer, segments)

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
    # Each owned range has three authority-preserving views of the same
    # physical backing: its own successor address, the Linux direct map, and
    # the runtime-layout arena user base the LLVM sidecar encodes writable
    # roots in.  All three have identical rights and never create W+X.
    planned_resource_count = primary_resource_count * 3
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
        planned_arena_aliases = successor_arena_aliases(
            planned_segments, virtual_base, physical_base,
            permission_overrides)
        required_pages = page_table_page_count(
            planned_segments, virtual_base, permission_overrides,
            [*planned_direct_aliases, *planned_arena_aliases])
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
              (name.startswith((
                  "successor-executor:", "successor-upstream-jit-native")) and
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
    for value in primary_authority_resources:
        add_resource(
            "arena:" + value["name"], value["virtual_offset"],
            value["bytes"], value["permissions"], value["kind"],
            value["owner"],
            RUNTIME_LAYOUT_ARENA_USER_BASE + value["virtual_offset"],
            value["virtual_address"])
    resource_count = len(authority_resources)
    if resource_count != planned_resource_count:
        fail("successor resource table cardinality is unstable")
    authority_resources.sort(key=lambda value: value["virtual_address"])
    for previous, current in zip(authority_resources, authority_resources[1:]):
        if previous["virtual_address"] + previous["bytes"] > \
                current["virtual_address"]:
            fail("successor authority resources overlap")
    for index in range(len(portals_by_index)):
        value = portals_by_index[index]
        target = virtual_base + value["target_virtual_offset"]
        target_kind = 2 if value["direction"] == "bpf-to-native" else 1
        matches = [
            resource_index for resource_index, resource in
            enumerate(authority_resources)
            if resource["kind"] == target_kind and
            resource["rights"] & PERMISSION_RIGHTS["rx"] ==
            PERMISSION_RIGHTS["rx"] and
            resource["virtual_address"] <= target and
            target - resource["virtual_address"] < resource["bytes"]
        ]
        if len(matches) != 1 or matches[0] >= 1 << 32:
            fail("successor portal target executable authority is not unique")
        write_unsigned(
            buffer, portal_table_offset + index * 48 + 44, matches[0], 4,
            "successor portal target resource index")
    probe_state_symbol = runtime_symbol_by_name.get("init_task")
    if (probe_state_symbol is None or
            probe_state_symbol.get("implementation") != "canonical-bpf"):
        fail("successor component probe state symbol is absent")
    # The canonical entry loads the per-CPU current_task word and dereferences
    # the task through it, so the probe's state access is an arena operand:
    # LLVM stored the task as RUNTIME_LAYOUT_ARENA_USER_BASE + image offset.
    probe_store_address = (RUNTIME_LAYOUT_ARENA_USER_BASE +
                           probe_state_symbol["virtual_offset"] +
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
    # The arena view's own host address must be the task cell the compiled
    # state places the store in, so the executor resolves the operand to the
    # same bytes the generator sized.
    expected_cell = (probe_state_symbol["virtual_address"] +
                     component_probe["store_offset"])
    if (probe_store_resource["host_address"] +
            (probe_store_address - probe_store_resource["virtual_address"]) !=
            expected_cell):
        fail("successor component probe store is not the task arena cell")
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
            "<9Q2I61Q",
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
            0, 0, 0, 0, 0, 0, (1 << 64) - 1,
            *([(1 << 64) - 1] * 32))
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
    executor_runtime_virtual_base = executor_names.get(
        "__ebpfos_successor_runtime_virtual_base")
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
    executor_cpu_entry_argument = executor_names.get(
        "__ebpfos_successor_cpu_entry_argument")
    executor_component_probe_data_loads = executor_names.get(
        "__ebpfos_successor_component_probe_data_loads")
    executor_component_probe_data_stores = executor_names.get(
        "__ebpfos_successor_component_probe_data_stores")
    executor_cpu_cr4_shadow_addresses = executor_names.get(
        "__ebpfos_successor_cpu_cr4_shadow_addresses")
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
    executor_memset_component = executor_names.get(
        "__ebpfos_successor_memset_component")
    executor_memset_component_identity = executor_names.get(
        "__ebpfos_successor_memset_component_identity_low")
    executor_memcpy_component = executor_names.get(
        "__ebpfos_successor_memcpy_component")
    executor_memcpy_component_identity = executor_names.get(
        "__ebpfos_successor_memcpy_component_identity_low")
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
    executor_launch_entry = executor_names.get(
        "__ebpfos_successor_launch_entry")
    executor_exec_pt_regs = executor_names.get(
        "__ebpfos_successor_exec_pt_regs")
    executor_exec_application_state_pointer = executor_names.get(
        "__ebpfos_successor_exec_application_state_pointer")
    executor_exec_application_state = executor_names.get(
        "__ebpfos_successor_exec_application_state")
    executor_launch_state = executor_names.get(
        "__ebpfos_successor_launch_state")
    executor_launch_result = executor_names.get(
        "__ebpfos_successor_launch_result")
    executor_first_error_pc = executor_names.get(
        "__ebpfos_successor_first_error_pc")
    executor_first_error_value = executor_names.get(
        "__ebpfos_successor_first_error_value")
    executor_first_error_registers = executor_names.get(
        "__ebpfos_successor_first_error_registers")
    executor_error_trace_count = executor_names.get(
        "__ebpfos_successor_error_trace_count")
    executor_error_trace_pcs = executor_names.get(
        "__ebpfos_successor_error_trace_pcs")
    executor_error_trace_depths = executor_names.get(
        "__ebpfos_successor_error_trace_depths")
    executor_error_trace_values = executor_names.get(
        "__ebpfos_successor_error_trace_values")
    executor_error_trace_portals = executor_names.get(
        "__ebpfos_successor_error_trace_portals")
    if (executor_context_pointer is None or
            executor_runtime_virtual_base is None or
            executor_ud_fallback_pointer is None or
            executor_cpu_entry_target is None or executor_cpu_contexts is None or
            executor_cpu_portal_contexts is None or
            executor_cpu_transaction_contexts is None or
            executor_cpu_entry_argument is None or
            executor_component_probe_data_loads is None or
            executor_component_probe_data_stores is None or
            executor_cpu_stack_lows is None or
            executor_cpu_stack_highs is None or
            executor_cpu_ist_stack_lows is None or
            executor_cpu_ist_stack_highs is None or
            executor_cpu_cr4_shadow_addresses is None or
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
            executor_memset_component is None or
            executor_memset_component_identity is None or
            executor_memcpy_component is None or
            executor_memcpy_component_identity is None or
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
            executor_launch_entry is None or
            executor_exec_pt_regs is None or
            executor_exec_application_state_pointer is None or
            executor_exec_application_state is None or
            executor_launch_state is None or
            executor_launch_result is None or
            executor_first_error_pc is None or
            executor_first_error_value is None or
            executor_first_error_registers is None or
            executor_error_trace_count is None or
            executor_error_trace_pcs is None or
            executor_error_trace_depths is None or
            executor_error_trace_values is None or
            executor_error_trace_portals is None or
            executor_publication_cpu_flags is None or
            cpu_entry_component is None):
        fail("successor executor root pointer symbols are absent")
    write_unsigned(
        buffer, executor_context_pointer, executor_contexts[0], 8,
        "successor executor context pointer")
    write_unsigned(
        buffer, executor_runtime_virtual_base, virtual_base, 8,
        "successor runtime virtual base")
    write_unsigned(
        buffer, executor_ud_fallback_pointer,
        vector_roots[6]["canonical_target"], 8,
        "successor invalid-op canonical fallback pointer")
    write_unsigned(
        buffer, executor_cpu_entry_target,
        cpu_entry_component["virtual_address"], 8,
        "successor canonical CPU entry target pointer")
    write_unsigned(
        buffer, executor_cpu_entry_argument, component_probe["entry_state"], 8,
        "successor compiled canonical CPU entry state")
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
        buffer, executor_component_probe_data_loads,
        component_probe["data_loads"], 8,
        "successor generated component probe data loads")
    write_unsigned(
        buffer, executor_component_probe_data_stores,
        component_probe["data_stores"], 8,
        "successor generated component probe data stores")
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
    write_unsigned(
        buffer, executor_memset_component,
        memset_component["virtual_address"], 8,
        "successor canonical memset accelerator target")
    write_unsigned(
        buffer, executor_memset_component_identity,
        memset_accelerator_identity_low, 8,
        "successor canonical memset accelerator identity")
    write_unsigned(
        buffer, executor_memcpy_component,
        memcpy_component["virtual_address"], 8,
        "successor canonical memcpy accelerator target")
    write_unsigned(
        buffer, executor_memcpy_component_identity,
        memcpy_accelerator_identity_low, 8,
        "successor canonical memcpy accelerator identity")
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
        buffer, executor_launch_entry,
        busybox_launch_component["virtual_address"], 8,
        "successor canonical BusyBox launch entry")
    if jit_launch is not None:
        write_unsigned(
            buffer, executor_names["__ebpfos_successor_launch_jit_entry"],
            jit_launch["entry"], 8, "successor direct JIT launch entry")
        write_unsigned(
            buffer, executor_names["__ebpfos_successor_launch_jit_insnsi"],
            jit_launch["insnsi"], 8, "successor direct JIT instructions")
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
        write_unsigned(
            buffer, executor_cpu_cr4_shadow_addresses + cpu * 8,
            percpu_instances[cpu]["cr4_shadow_address"], 8,
            "successor per-CPU CR4 shadow address")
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
    arena_aliases = successor_arena_aliases(
        segments, virtual_base, physical_base, permission_overrides)
    page_table_raw, page_mappings, successor_cr3 = instantiate_page_tables(
        segments, virtual_base, physical_base, page_table_offset,
        page_table_pages * PAGE_BYTES, permission_overrides,
        [*direct_map_aliases, *arena_aliases])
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
    # pgd_alloc() inherits the kernel half of every new userspace address
    # space from Linux's compiled init_top_pgt.  The generated successor CR3
    # is assembled after the source image, so materialize that same root into
    # the compiled template before canonical exec creates its first mm.  The
    # child entries remain the generated page-table physical addresses; no
    # workload mapping or policy is introduced here.
    pgd_root = bytes(buffer[page_table_offset:
                            page_table_offset + PAGE_BYTES])
    if (len(pgd_root) != PAGE_BYTES or
            not any(pgd_root[256 * 8:])):
        fail("generated successor kernel PGD root is empty")
    buffer[init_top_pgt["virtual_offset"]:
           init_top_pgt["virtual_offset"] + PAGE_BYTES] = pgd_root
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
    init_regs_instances = [
        value for value in linker_instances
        if value.get("symbol") == "__top_init_kernel_stack" and
        value.get("resolution", {}).get("kind") ==
        "successor-typed-resource-boundary"]
    if len(init_regs_instances) != 1:
        fail("compiled task_pt_regs typed boundary is ambiguous")
    init_regs_instance = init_regs_instances[0]
    init_regs_address = linker_by_id.get(init_regs_instance["id"])
    relative_regs = init_regs_instance["resolution"].get(
        "compiled_relative_offset")
    init_stack_bytes = image.get("runtime_layout", {}).get(
        "init_stack", {}).get("bytes")
    if (init_regs_address is None or not isinstance(relative_regs, int) or
            not isinstance(init_stack_bytes, int) or
            init_regs_address != init_stack_address + relative_regs or
            relative_regs <= 0 or relative_regs + 168 > init_stack_bytes):
        fail("compiled task_pt_regs boundary escapes successor init_stack")
    write_unsigned(
        buffer, executor_exec_pt_regs, init_regs_address, 8,
        "successor compiled exec pt_regs boundary")
    write_unsigned(
        buffer, executor_exec_application_state_pointer,
        virtual_base + executor_exec_application_state, 8,
        "successor exec iret state pointer")

    def state_pointer(symbol: Mapping[str, Any], member_offset: int,
                      what: str) -> int:
        offset = symbol["virtual_offset"] + member_offset
        if offset < 0 or 8 > len(buffer) - offset:
            fail(f"{what} escapes compiled successor state")
        return int.from_bytes(buffer[offset:offset + 8], "little")

    stack_pointer = state_pointer(
        init_task, task_struct_layout["members"]["stack"]["offset"],
        "compiled init_task.stack")
    task_flags_offset = task_struct_layout["members"]["flags"]["offset"]
    initial_task_flags = int.from_bytes(
        buffer[init_task["virtual_offset"] + task_flags_offset:
               init_task["virtual_offset"] + task_flags_offset + 4], "little")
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
    if (stack_pointer != init_stack_address or
            not initial_task_flags & 0x00200000 or task_mm_pointer != 0 or
            active_mm_pointer != init_mm["virtual_address"] or
            initial_pgd_pointer != init_top_pgt["virtual_address"] or
            current_task_pointers !=
            [RUNTIME_LAYOUT_ARENA_USER_BASE +
             init_task["virtual_offset"]] * args.cpu_count):
        fail("compiled boot task/MM relocation state differs from Linux ABI")

    # Linux creates its first userspace init as a user-mode thread: it starts
    # with mm == NULL and active_mm == init_mm, but it is not PF_KTHREAD.
    # Materialize that generic compiled-task transition before canonical
    # kernel_execve; no workload or executable semantics live here.
    successor_task_flags = initial_task_flags & ~0x00200000
    write_unsigned(
        buffer, init_task["virtual_offset"] + task_flags_offset,
        successor_task_flags, 4,
        "successor generated user-mode init task flags")
    user_task_flags_input = runtime_symbol(USER_TASK_FLAGS_SYMBOL, 8)
    user_task_flags_value_input = runtime_symbol(
        USER_TASK_FLAGS_VALUE_SYMBOL, 4)
    preempt_count_input = runtime_symbol(PREEMPT_COUNT_INPUT_SYMBOL, 8)
    preempt_enabled_value_input = runtime_symbol(
        PREEMPT_ENABLED_VALUE_SYMBOL, 4)
    if any(value["implementation"] != "canonical-bpf" for value in (
            user_task_flags_input, user_task_flags_value_input,
            preempt_count_input, preempt_enabled_value_input)):
        fail("successor task-context transition inputs are not canonical state")
    write_unsigned(
        buffer, user_task_flags_input["virtual_offset"],
        init_task["virtual_address"] + task_flags_offset, 8,
        "successor canonical user-mode task flags address")
    write_unsigned(
        buffer, user_task_flags_value_input["virtual_offset"],
        successor_task_flags, 4,
        "successor canonical user-mode task flags value")
    successor_preempt_enabled = 1 << 31
    write_unsigned(
        buffer, preempt_count_input["virtual_offset"],
        percpu_instances[0]["preempt_count_address"], 8,
        "successor canonical preempt-count address")
    write_unsigned(
        buffer, preempt_enabled_value_input["virtual_offset"],
        successor_preempt_enabled, 4,
        "successor canonical x86 preempt-enabled value")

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
            initial_task_flags, successor_task_flags,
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
            "kernel_pgd_template": init_top_pgt["virtual_address"],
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
        "compiled_task_flags": initial_task_flags,
        "successor_task_flags": successor_task_flags,
        "task_flags_member_offset": task_flags_offset,
        "runtime_task_transition": {
            "flags_address_input": user_task_flags_input["virtual_address"],
            "flags_address_input_identity": user_task_flags_input["id"],
            "flags_value_input":
                user_task_flags_value_input["virtual_address"],
            "flags_value_input_identity": user_task_flags_value_input["id"],
            "source_semantics": "linux-user_mode_thread-after-sched_init",
            "implementation": "canonical-bpf",
            "donor_resource": False,
            "native_fallback": 0,
        },
        "runtime_preempt_transition": {
            "count_address_input": preempt_count_input["virtual_address"],
            "count_address_input_identity": preempt_count_input["id"],
            "enabled_value_input":
                preempt_enabled_value_input["virtual_address"],
            "enabled_value_input_identity": preempt_enabled_value_input["id"],
            "count_address": percpu_instances[0]["preempt_count_address"],
            "bootstrap_value": 1,
            "enabled_value": successor_preempt_enabled,
            "source_semantics": "x86-sched-init-to-task-context",
            "implementation": "canonical-bpf",
            "donor_resource": False,
            "native_fallback": 0,
        },
        "task_profile": "generated-linux-user-mode-init",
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
    if upstream_jit_native is not None:
        placed_members = upstream_jit_native.get("members",
                                                 [upstream_jit_native])
        if any(record.get("exception_table") for record in placed_members):
            if fault_sink is None:
                fail("placed code faults but this image has no fixup sink")
            if placed_fault_publication is None:
                fail("placed fault fixups were not published into the image")
        upstream_jit_native["fault_sink"] = fault_sink
        upstream_jit_native["placed_fault_publication"] = \
            placed_fault_publication
    runtime_constant_certificates = apply_runtime_constants(
        buffer, layout, runtime_symbol_by_name, virtual_base)
    relocation_certificates.extend(runtime_constant_certificates)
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
        component_files = component_package_files(entrypoint_programs)
        for name, content in component_files.items():
            (stage / name).write_bytes(content)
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
        (stage / "cache-pools.ndjson").write_bytes(b"".join(
            source_component.canonical(value)
            for value in cache_state_lineage))
        (stage / "successor-initramfs.cpio").write_bytes(successor_initramfs)
        (stage / "successor-initramfs-lineage.json").write_bytes(
            source_component.canonical(busybox_lineage))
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
            # Advertised only when the placed native code has no unresolved
            # compiler-guest reference left, so the image never offers an entry
            # into code whose absolute operands do not resolve here.
            "upstream_jit_native_entry": (
                next((member["entry_image_address"] for member in placed_members
                      if member["entry_capable"]), None)
                if upstream_jit_native else None),
            "upstream_jit_native_functions": (
                [value["image_address"] for member in placed_members
                 for value in member["functions"]]
                if upstream_jit_native else []),
            "busybox_launch_component":
                busybox_launch_component["virtual_address"],
            "busybox_launch_component_identity":
                busybox_launch_component["id"],
            "busybox_launch_entry_pointer": virtual_base +
                executor_launch_entry,
            "busybox_exec_pt_regs": init_regs_address,
            "busybox_exec_application_state": virtual_base +
                executor_exec_application_state,
            "busybox_launch_state": virtual_base + executor_launch_state,
            "busybox_launch_state_physical": physical_base +
                executor_launch_state,
            "busybox_launch_result": virtual_base + executor_launch_result,
            "busybox_launch_result_physical": physical_base +
                executor_launch_result,
            "busybox_first_error_physical": physical_base +
                executor_first_error_pc,
            "busybox_first_error_value_physical": physical_base +
                executor_first_error_value,
            "busybox_first_error_registers_physical": physical_base +
                executor_first_error_registers,
            "busybox_error_trace_count_physical": physical_base +
                executor_error_trace_count,
            "busybox_error_trace_pcs_physical": physical_base +
                executor_error_trace_pcs,
            "busybox_error_trace_depths_physical": physical_base +
                executor_error_trace_depths,
            "busybox_error_trace_values_physical": physical_base +
                executor_error_trace_values,
            "busybox_error_trace_portals_physical": physical_base +
                executor_error_trace_portals,
            "executor_context_bytes": context_bytes,
            "executor_context_header_bytes": context_header_bytes,
            "executor_max_call_depth":
                executor["inputs"]["max_call_depth"],
            "successor_initramfs": virtual_base + initramfs_offset,
            "successor_initramfs_physical": physical_base + initramfs_offset,
            "successor_initramfs_bytes": len(successor_initramfs),
            "successor_busybox": busybox_lineage,
            "successor_workload": launch_lineage,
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
            "canonical_memset_accelerator":
                memset_component["virtual_address"],
            "canonical_memset_accelerator_identity":
                memset_accelerator_identity,
            "canonical_memset_accelerator_pointer": virtual_base +
                executor_memset_component,
            "canonical_memset_accelerator_identity_pointer": virtual_base +
                executor_memset_component_identity,
            "canonical_memcpy_accelerator":
                memcpy_component["virtual_address"],
            "canonical_memcpy_accelerator_identity":
                memcpy_accelerator_identity,
            "canonical_memcpy_accelerator_pointer": virtual_base +
                executor_memcpy_component,
            "canonical_memcpy_accelerator_identity_pointer": virtual_base +
                executor_memcpy_component_identity,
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
            "percpu_counter_state": percpu_counter_state,
            "cpu_topology": cpu_topology_state,
            "user_pointer_limit": user_pointer_limit_state,
            "gdt_limit": gdt_limit,
            "tss_selector": tss_selector,
            "cpu_descriptor_lineage": descriptor_lineage["id"],
            "cpu_cr4_shadow_addresses": [
                value["cr4_shadow_address"] for value in percpu_instances
            ],
            "cpu_cr4_shadow_lineage": cr4_shadow_lineage,
            "allocator_metadata": virtual_base + allocator_metadata_offset,
            "allocator_cache_state": virtual_base + cache_state_offset,
            "allocator_cache_state_bytes": cache_state_bytes,
            "allocator_vmemmap": virtual_base + vmemmap_offset,
            "allocator_vmemmap_base": successor_vmemmap_base,
            "allocator_vmemmap_bytes": vmemmap_bytes,
            "free_page_arena": virtual_base + allocator_arena_offset,
            "free_page_arena_physical": physical_base + allocator_arena_offset,
            "free_page_bytes": args.free_page_bytes,
            "linux_buddy_page_arena": (virtual_base + allocator_arena_offset +
                                       buddy_start_page * PAGE_BYTES),
            "linux_buddy_page_arena_physical": (
                physical_base + allocator_arena_offset +
                buddy_start_page * PAGE_BYTES),
            "linux_buddy_page_bytes": buddy_pages * PAGE_BYTES,
            "linux_buddy_pgdat": pgdat_address,
            "linux_buddy_zone": zone_address,
            "application_state": virtual_base + app_state_offset,
            "application_state_physical": physical_base + app_state_offset,
            "application_state_bytes": APP_STATE_BYTES,
            "application_page_capacity":
                (APP_STATE_BYTES - APP_STATE_HEADER_BYTES) //
                APP_PAGE_RECORD_BYTES,
            "application_page_arena": virtual_base + allocator_arena_offset +
                application_allocator_start_page * PAGE_BYTES,
            "application_page_arena_physical": physical_base +
                allocator_arena_offset +
                application_allocator_start_page * PAGE_BYTES,
            "application_page_arena_bytes": allocator_state["bytes"],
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
                    "tinyconfig-successor-cpu-root-v6", cpu,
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
                    percpu_instances[cpu]["cr4_shadow_address"],
                    cr4_shadow_lineage["id"],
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
                "cr4_shadow_address":
                    percpu_instances[cpu]["cr4_shadow_address"],
                "cr4_shadow_lineage_id": cr4_shadow_lineage["id"],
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
                "canonical_memory_accelerators": 2,
                "verified_halt_koperations": len(halt_koperations),
                "dynamic_gs_load64_portals": portal_abis.count(
                    target_successor_executor.PORTAL_ABI_DYNAMIC_GS_LOAD64),
                "dynamic_gs_store_portals": portal_abis.count(
                    target_successor_executor.PORTAL_ABI_DYNAMIC_GS_STORE),
                "unbound_dynamic_immediate_portals": portal_abis.count(
                    target_successor_executor.
                    PORTAL_ABI_UNBOUND_DYNAMIC_IMMEDIATE),
                "logical_stack_portals": sum(
                    portal_abis.count(value) for value in (
                        target_successor_executor.PORTAL_ABI_STACK_POINTER_READ,
                        target_successor_executor.PORTAL_ABI_STACK_POINTER_WRITE,
                        target_successor_executor.PORTAL_ABI_STACK_CALL,
                        target_successor_executor.PORTAL_ABI_IRQ_STACK_CALL,
                        target_successor_executor.
                        PORTAL_ABI_STACK_PASSTHROUGH_UNARY_CALL,
                        target_successor_executor.PORTAL_ABI_PAGE_CLEAR,
                        target_successor_executor.PORTAL_ABI_USER_CLEAR)),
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
                ("cache-pools.ndjson", len(cache_state_lineage)),
                ("successor-initramfs.cpio", None),
                ("successor-initramfs-lineage.json", None),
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
        for name in sorted(component_files):
            path = stage / name
            artifacts[name] = {
                "file": name,
                "bytes": path.stat().st_size,
                "sha256": source_component.sha256_file(path),
            }
        expected_relocations = (len(bpf_relocations) +
                                len(koperation_relocations) +
                                len(assembly_relocations) +
                                len(executor_relocations) +
                                len(runtime_constant_certificates))
        if len(relocation_certificates) != expected_relocations:
            fail("successor applied relocation cardinality differs: "
                 f"certificates={len(relocation_certificates)} "
                 f"expected={expected_relocations} "
                 f"bpf={len(bpf_relocations)} "
                 f"percpu_lddw={percpu_bpf_relocations} "
                 f"percpu_pointer_root={percpu_pointer_root_relocations} "
                 f"runtime_object_root={runtime_object_root_relocations}")
        manifest = {
            "artifact_kind": "ebpfos-target-successor-runtime-image",
            "format_version": FORMAT_VERSION,
            "inputs": {
                "generator_sha256": source_component.sha256_file(
                    pathlib.Path(__file__).resolve()),
                "successor_image_manifest_sha256": image_sha,
                "upstream_jit_binding": upstream_binding,
                "upstream_jit_native": upstream_jit_native,
                "component_continuation": continuation_chain_record,
                "portal_manifest_sha256": portal_sha,
                "verifier_manifest_sha256": verifier_sha,
                "executor_manifest_sha256": executor_sha,
                "compiled_idt_lineage": idt_lineage,
                "cpu_descriptor_lineage": descriptor_lineage,
                "process_layout_lineage": process_layout_lineage,
                "percpu_counter_state": percpu_counter_state,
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
                "executor_max_call_depth":
                    executor["inputs"]["max_call_depth"],
                "free_page_bytes": args.free_page_bytes,
                "busybox_sha256": busybox_lineage["source_sha256"],
                "successor_initramfs_lineage": busybox_lineage,
                "successor_workload_lineage": launch_lineage,
                "vfs_hash_state": vfs_hash_state,
                "list_lru_state": list_lru_state,
                "sparsemem_state": sparsemem_state,
                "cache_constructor_state": cache_constructor_state,
                "cold_initializers": cold_initializers,
                "published_object_bindings": published_bindings,
                "generated_function_pointer_fields": generated_function_pointer_fields,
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
                "runtime_constant_fixups":
                    len(runtime_constant_certificates),
                "relocation_certificates": len(relocation_certificates),
                "applied_relocations": (len(relocation_certificates) -
                                        upstream_compiler_relocations),
                "percpu_bpf_relocations": percpu_bpf_relocations,
                # Every LDDW the verifier and executor must read through the
                # per-CPU source register: the template-address form plus the
                # authenticated per-CPU pointer roots.  percpu_bpf_relocations
                # already includes the pointer roots, so it is the total.
                "percpu_translated_lddw_relocations": percpu_bpf_relocations,
                "percpu_pointer_root_relocations":
                    percpu_pointer_root_relocations,
                "portals": len(portal_table),
                "resources": resource_count,
                "runtime_symbols": len(runtime_symbols),
                "percpu_sections": percpu_template["sections"],
                "percpu_instances": len(percpu_instances),
                "task_context_preempt_roots": len(percpu_instances),
                "scheduler_cpu_roots": len(percpu_instances),
                "scheduler_task_roots": 1,
                "percpu_counter_roots": len(counter_roots),
                "cpu_topology_masks": len(cpu_topology_state["masks"]),
                "cpu_topology_counts": len(cpu_topology_state["counts"]),
                "runtime_object_root_relocations":
                    runtime_object_root_relocations,
                "section_offset_relocations": section_offset_relocations,
                "upstream_compiler_relocations":
                    upstream_compiler_relocations,
                "mutable_arena_root_relocations":
                    mutable_arena_root_relocations,
                "percpu_internal_pointer_fixups":
                    len(internal_percpu_fixups) * (args.cpu_count - 1),
                "cpu_descriptor_roots": len(percpu_instances),
                "component_probe_roots": len(percpu_instances),
                "component_probe_fuel": component_probe["fuel"],
                "component_probe_store_bytes":
                    component_probe["store_bytes"],
                "component_probe_idle_portals": 1,
                "canonical_memory_accelerators": 2,
                "boot_task_roots": 1,
                "boot_mm_roots": 1,
                "vfs_hash_roots": len(vfs_hash_state),
                "vfs_hash_buckets": sum(
                    value["buckets"] for value in vfs_hash_state),
                "list_lru_roots": len(list_lru_state),
                "allocator_sparsemem_roots":
                    sparsemem_state["section_roots"],
                "allocator_sparsemem_sections":
                    len(sparsemem_state["sections"]),
                "active_ist_roots": len(active_ist),
                "allocator_pages": allocator_state["pages"],
                "allocator_free_pages": allocator_state["free_pages"],
                "allocator_reserved_pages":
                    allocator_state["reserved_pages"],
                "allocator_cache_pools": len(cache_state_lineage),
                "allocator_cache_objects":
                    allocator_state["cache_objects"],
                "allocator_cache_constructors":
                    len(cache_constructor_state),
                "allocator_buddy_pages": buddy_pages,
                "allocator_buddy_blocks": len(buddy_blocks),
                "allocator_buddy_pcp_instances":
                    len(percpu_instance_offsets),
                "application_state_pages": APP_STATE_BYTES // PAGE_BYTES,
                "application_page_capacity":
                    (APP_STATE_BYTES - APP_STATE_HEADER_BYTES) //
                    APP_PAGE_RECORD_BYTES,
                "successor_initramfs_bytes": len(successor_initramfs),
                "successor_workload_launch_bytes": len(launch_raw),
                "successor_busybox_load_segments":
                    len(busybox_lineage["load_segments"]),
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
            "all_relocations_applied": upstream_compiler_relocations == 0,
            "upstream_compiler_relocations_deferred":
                upstream_compiler_relocations > 0,
            "all_runtime_constants_materialized": True,
            "wx_exclusive": True,
            "successor_verifier_packed": True,
            "policy_free_executor_packed": True,
            "canonical_memset_accelerator_hash_bound": True,
            "canonical_memcpy_accelerator_hash_bound": True,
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
            "per_cpu_task_context_materialized": True,
            "per_cpu_scheduler_roots_materialized": True,
            "boot_task_scheduler_class_materialized": True,
            "compiled_cpu_topology_state_materialized": True,
            "compiled_user_pointer_limit_materialized": True,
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
            "per_cpu_cr4_shadows_materialized": True,
            "per_cpu_descriptor_koperations_semantic_bound": True,
            "successor_free_page_arena_instantiated": True,
            "successor_compiled_slub_fast_path_state_instantiated": True,
            "successor_compiled_cache_constructor_state_instantiated": True,
            "successor_compiled_vmemmap_state_instantiated": True,
            "successor_compiled_sparsemem_state_instantiated": True,
            "successor_compiled_linux_buddy_state_instantiated": True,
            "successor_compiled_list_lru_state_instantiated": True,
            "successor_allocator_intervals_disjoint": True,
            "successor_compiled_percpu_counter_state_instantiated": True,
            "successor_application_migration_state_instantiated": True,
            "successor_application_page_arena_instantiated": True,
            "successor_initramfs_instantiated": True,
            "successor_busybox_static_elf_instantiated": True,
            "successor_workload_launch_vector_materialized": True,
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
                "relocations": ("all runtime-address relocations are "
                                "materialized; authenticated BTF kfunc calls "
                                "remain canonical until the upstream Linux "
                                "verifier/JIT compiler service" +
                                ("" if upstream_binding is None else
                                 "; that service's bound request contains %d "
                                 "real call sites and %d projected ones, so %d "
                                 "components are upstream-executable and %d are "
                                 "projection-divergent" % (
                                     upstream_binding["real_call_sites"],
                                     upstream_binding["projected_call_sites"],
                                     upstream_binding[
                                         "components_upstream_executable"],
                                     upstream_binding[
                                         "components_projection_divergent"]))),
                "native": ("the upstream verifier/JIT segment is absent"
                           if upstream_jit_native is None else
                           "the upstream verifier/JIT functions are placed "
                           "in %d independent segment(s), %d enterable" % (
                               len(placed_members),
                               sum(bool(member["entry_capable"])
                                   for member in placed_members))),
                "publication": "CPU roots and page tables are not yet switched",
                "allocator": "compiled SLUB cache/sheaf/vmemmap and Linux buddy/zone/zonelist/PCP state own disjoint successor page intervals",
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
    parser.add_argument("--busybox", required=True)
    parser.add_argument("--immutable-ramfs")
    parser.add_argument("--workload-fixtures")
    parser.add_argument("--workload-id")
    parser.add_argument("--output", required=True)
    parser.add_argument("--upstream-jit-binding")
    parser.add_argument("--upstream-jit-artifact")
    parser.add_argument("--upstream-jit-request")
    parser.add_argument("--upstream-jit-bindings")
    parser.add_argument("--upstream-jit-artifact-set")
    parser.add_argument("--entrypoint-program-set")
    parser.add_argument("--continuation-edges")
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
