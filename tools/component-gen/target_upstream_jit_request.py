#!/usr/bin/env python3
"""Pack manifest-reachable canonical BPF for the upstream Linux verifier/JIT."""

from __future__ import annotations

import percpu_pointer_roots
import published_roots
import runtime_object_roots
import percpu_read_lowering

import argparse
import hashlib
import bisect
import collections
import json
import pathlib
import re
import shutil
import struct
import sys
import tempfile
from typing import Any, Collection, Mapping, Sequence

import source_component
import whole_image
import target_successor_runtime
import target_successor_image


FORMAT_VERSION = 8
BTF_FORMAT_VERSION = 9
MAGIC = b"EBPFJIT1"
BPF_JMP = 0x05
BPF_JMP32 = 0x06
# One repair per boundary; the unit has finitely many, and a pass that
# stopped making progress must say so rather than spin.
EBPFOS_MAX_FALL_THROUGH_REPAIRS = 256
BPF_CALL = 0x85
BPF_JA = 0x05
BPF_JA32 = 0x06
BPF_JMP32_JEQ = 0x16
BPF_LDDW = 0x18
BPF_EXIT = 0x95
BPF_ADD64_IMM = 0x07
BPF_ADD64_REG = 0x0f
BPF_SUB64_REG = 0x1f
BPF_LDX_W = 0x61
BPF_LDX_B = 0x71
BPF_REG_0 = 0
BPF_ADDR_SPACE_CAST = 1
BPF_LDX_DW = 0x79
BPF_LDX_H = 0x69
BPF_LSH64_IMM = 0x67
BPF_RSH64_IMM = 0x77
BPF_MUL64_IMM = 0x27
BPF_MUL64_REG = 0x2f
BPF_OR64_IMM = 0x47
BPF_OR64_REG = 0x4f
BPF_XOR64_IMM = 0xa7
BPF_MOV64_IMM = 0xb7
BPF_MOV32_IMM = 0xb4
BPF_MOV32_REG = 0xbc
BPF_MOV64_REG = 0xbf
BPF_REG_FP = 10
BPF_AND64_IMM = 0x57
# The `code & 0xf0` operand field of BPF_OR/BPF_AND/BPF_XOR. A pointer-class
# <<destination>> of one of these ops is verifier-illegal for every pointer
# type except PTR_TO_ARENA (verifier.c adjust_reg_min_max_vals), so it needs
# the same addr_space_cast normalization the pointer-word dereferences get.
BPF_BITWISE_ALU_OPS = (0x40, 0x50, 0xa0)
# The shift op group (BPF_LSH/BPF_RSH/BPF_ARSH, the 64-bit shift classes
# `code & 0xf0` in `0x60`/`0x70`/`0x80`).  A pointer-class destination of a
# shift is verifier-illegal for every pointer type but PTR_TO_ARENA: all three
# reduce to ``adjust_ptr_min_max_vals`` ``default:`` (EACCES, "pointer
# arithmetic with <<= operator prohibited").  It needs the same addr_space_cast
# normalization the bitwise and pointer-add destinations get.  MUL
# (class `0x20`) is deliberately excluded: an arbitrary pointer*scalar is not
# a valid arena offset, whereas a power-of-two shift is.
BPF_SHIFT_ALU_OPS = (0x60, 0x70, 0x80)
BPF_ST_MEM_W = 0x62
BPF_STX_W = 0x63
BPF_STX_B = 0x73
BPF_STX_H = 0x6b
BPF_ST_MEM_DW = 0x7a
BPF_STX_DW = 0x7b
# Store classes narrower than a register whose stack slot holds a word.  A
# pointer-class source there is rejected (check_stack_write_fixed_off), so a
# word produced from an arena pointer must be scalarized first.
BPF_NARROW_STORES = frozenset(
    (BPF_STX_B, BPF_STX_H, BPF_STX_W, BPF_ST_MEM_W, 0x6a, 0x72))
BPF_JEQ_IMM = 0x15
BPF_JGT_IMM = 0x25
BPF_JGT_REG = 0x2d
BPF_JGE_IMM = 0x35
BPF_JNE_IMM = 0x55
BPF_JLT_IMM = 0xa5
BPF_JGE_REG = 0x3d
BPF_PSEUDO_CALL = 1
BPF_PSEUDO_KFUNC_CALL = 2
BPF_PSEUDO_MAP_VALUE = 2
BPF_PSEUDO_MAP_FD = 1
BPF_PSEUDO_KOP_SIDECAR = 3
BPF_PSEUDO_KOP_CALL = 4
BPF_FUNC_KTIME_GET_NS = 5
STT_FUNC = 2
HEADER = struct.Struct("<8sIIIIQ8QIIII512I2IQ32IIIQIIQI512II")
BTF_MAGIC = 0xeb9f
BTF_KIND_INT = 1
BTF_KIND_FUNC = 12
BTF_KIND_FUNC_PROTO = 13
BTF_FUNC_STATIC = 0
BTF_FUNC_GLOBAL = 1
MAX_ARENAS = 8
MAX_KFUNC_RELOCATIONS = 512
MAX_TERMINAL_KOP_PAIRS = 32
MAX_COMPILER_BARRIER_KOP_SITES = 512
MEMSET_COMPONENT = "__ebpfos_component_llvm_memset_p0_i64"
MAX_QUIESCENT_RETRY_CHUNKS = 32
MAX_POINTER_TRAVERSAL_LOOPS = 8192
MAX_KOPERATION_INDUCTION_LOOPS = 8192
MAX_CONSTANT_COUNTDOWN_LOOPS = 8192
MAX_TERMINAL_SINK_LOOPS = 8192
MAX_READ_CONSISTENCY_RETRY_LOOPS = 8192
MAX_MASKED_POINTER_INDICES = 8192
TERMINAL_SOURCE_TEMPLATE = "pause"
TERMINAL_SOURCE_TEMPLATE_SHA256 = source_component.sha256_bytes(
    TERMINAL_SOURCE_TEMPLATE.encode())
TERMINAL_EFFECT_EQUIVALENCE_CONTRACT = (
    "authenticated-source-pause-plus-self-loop-equals-"
    "terminal-pause-plus-verified-native-backedge-v2")
VERIFIER_IMMUTABLE_RESOURCE_BYTES = 4096
UPSTREAM_MAX_CALL_FRAMES = 8
VERIFIER_POINTER_RESULT_CALL_FRAMES = 1
VERIFIER_BOUNDED_SCALAR_CALL_FRAMES = 1
MAX_COMPONENT_CALL_DEPTH = (UPSTREAM_MAX_CALL_FRAMES - 1 -
                            max(VERIFIER_POINTER_RESULT_CALL_FRAMES,
                                VERIFIER_BOUNDED_SCALAR_CALL_FRAMES))
COMPONENT_ENTRYPOINT_CONTRACT_KIND = \
    "ebpfos-source-authenticated-component-entrypoint-v1"


class RequestError(ValueError):
    pass


def fail(message: str) -> None:
    raise RequestError(message)


def component_entrypoint_contract_digest(
        contract: Mapping[str, Any]) -> str:
    """Digest the authority-bearing part of an entrypoint contract."""
    unsigned = dict(contract)
    unsigned.pop("contract_digest", None)
    return source_component.sha256_bytes(source_component.canonical(unsigned))


def component_entrypoint_prototype_digest(
        abi: Sequence[Mapping[str, Any]], result: Mapping[str, Any]) -> str:
    return source_component.sha256_bytes(source_component.canonical({
        "abi": list(abi), "return": dict(result)}))


def derive_component_entrypoint_contract(
        component_identity: str, function_aliases: Sequence[str],
        abi_profile: Mapping[str, Any], pointer_provenance: Mapping[str, Any],
        authority_ceiling: Sequence[str]
        ) -> tuple[dict[str, Any], list[dict[str, Any]]]:
    """Join LLVM-owned argument facts into one typed entrypoint contract.

    This is intentionally a join, not pointer inference.  A writable arena
    argument needs both a parameter-indexed arena identity and an independent
    object-span/effect relation for the same source type.  An opaque pointer
    without that pair is refused even when its LLVM spelling is ``ptr``.
    """
    aliases = set(function_aliases)
    if (not isinstance(component_identity, str) or
            not component_identity.startswith("sha256:") or not aliases or
            any(not isinstance(value, str) or not value for value in aliases) or
            abi_profile.get("function") not in aliases):
        fail("component entrypoint source identity is ambiguous")
    arguments = abi_profile.get("arguments")
    if (not isinstance(arguments, list) or len(arguments) > 5 or
            any(not isinstance(value, Mapping) for value in arguments)):
        fail("component entrypoint LLVM ABI is malformed")
    arena_identities = pointer_provenance.get("arena_pointer_identities", [])
    arena_arguments = pointer_provenance.get("arena_pointer_arguments", [])
    koperation_arguments = pointer_provenance.get(
        "koperation_pointer_arguments", [])
    span_families = [pointer_provenance.get(key, []) for key in (
        "records", "mutable_propagations", "pointer_links")]
    if (any(not isinstance(value, list)
            for value in [arena_identities, arena_arguments,
                          koperation_arguments,
                          *span_families])):
        fail("component entrypoint provenance families are malformed")
    abi = []
    effects = set()
    used_relations = []
    for index, source_argument in enumerate(arguments):
        if source_argument.get("kind") == "integer":
            bits = source_argument.get("bits")
            if type(bits) is not int or not 1 <= bits <= 64:
                fail("component entrypoint scalar ABI is malformed")
            abi.append({"index": index, "kind": "integer", "bits": bits})
            continue
        if source_argument.get("kind") != "pointer":
            fail("component entrypoint LLVM ABI is unsupported")
        koperation = [record for record in koperation_arguments
                      if isinstance(record, Mapping) and
                      record.get("function") in aliases and
                      record.get("parameter_index") == index]
        if len(koperation) == 1:
            source_relation = koperation[0]
            relation_identity = source_component.stable_id(
                "llvm-entrypoint-koperation-handle-v1", component_identity,
                index, source_relation["identity"],
                *source_relation["descriptor_identities"])
            abi.append({
                "index": index, "kind": "koperation-handle", "bits": 64,
                "relation_identity": relation_identity,
            })
            effects.add(source_relation["effect_ceiling"])
            used_relations.append({
                "identity": relation_identity,
                "source_koperation_argument_identity":
                    source_relation["identity"],
                "descriptor_identities":
                    source_relation["descriptor_identities"],
            })
            continue
        if len(koperation) > 1:
            fail("component entrypoint KOperation handle is ambiguous")
        direct_arena = [record for record in arena_arguments
                        if isinstance(record, Mapping) and
                        record.get("function") in aliases and
                        record.get("parameter_index") == index]
        if len(direct_arena) == 1:
            source_relation = direct_arena[0]
            relation_identity = source_component.stable_id(
                "llvm-entrypoint-arena-argument-v2", component_identity,
                index, source_relation["identity"],
                source_relation["verifier_object_span"],
                source_relation["mutability"])
            writable = source_relation["mutability"] == \
                "successor-owned-writable-arena"
            abi.append({
                "index": index, "kind": "arena-offset",
                "arena": "successor-runtime-layout",
                "extent": source_relation["verifier_object_span"],
                "writable": writable,
                "relation_identity": relation_identity,
            })
            effects.add(source_relation["effect_ceiling"])
            used_relations.append({
                "identity": relation_identity,
                "source_arena_argument_identity": source_relation["identity"],
            })
            continue
        if len(direct_arena) > 1:
            fail("component entrypoint arena argument is ambiguous")
        identities = [record for record in arena_identities
                      if isinstance(record, Mapping) and
                      record.get("source_parameter_index") == index and
                      aliases.intersection(record.get("source_functions", [])) and
                      record.get("mutability") ==
                      "successor-owned-writable-arena" and
                      record.get("ownership_proof") ==
                      "source-mutable-object-propagation-call-chain" and
                      record.get("fail_closed_on_ambiguity") is True]
        if len(identities) != 1:
            fail("component entrypoint opaque pointer lacks arena identity")
        identity = identities[0]
        spans = [record for family in span_families for record in family
                 if isinstance(record, Mapping) and
                 record.get("object_type") == identity.get("object_type") and
                 record.get("mutability") ==
                 "successor-owned-writable-arena" and
                 type(record.get("verifier_object_span")) is int and
                 record["verifier_object_span"] > 0 and
                 record.get("runtime_virtual_base") ==
                 identity.get("runtime_virtual_base") and
                 record.get("runtime_arena_bytes") ==
                 identity.get("runtime_arena_bytes") and
                 record.get("fail_closed_on_ambiguity") is True]
        extents = {record["verifier_object_span"] for record in spans}
        if len(extents) != 1:
            fail("component entrypoint arena extent is ambiguous")
        writes = {record.get("write_effect") for record in spans
                  if isinstance(record.get("write_effect"), str)}
        if not writes:
            fail("component entrypoint arena effect is unproved")
        relation_identity = source_component.stable_id(
            "llvm-entrypoint-arena-argument-v1", component_identity, index,
            identity["identity"], *sorted(record["identity"] for record in spans))
        abi.append({
            "index": index, "kind": "arena-offset",
            "arena": "successor-runtime-layout", "extent": next(iter(extents)),
            "writable": True, "relation_identity": relation_identity,
        })
        effects.update(writes)
        used_relations.append({
            "identity": relation_identity,
            "source_arena_identity": identity["identity"],
            "source_span_identities": sorted(
                record["identity"] for record in spans),
        })
    if abi_profile.get("returns_void") is True:
        result = {"kind": "void", "bits": 0}
    else:
        return_bits = abi_profile.get("return_bits")
        if type(return_bits) is not int or not 1 <= return_bits <= 64:
            fail("component entrypoint return ABI is unsupported")
        result = {"kind": "integer", "bits": return_bits}
    contract = {
        "format": COMPONENT_ENTRYPOINT_CONTRACT_KIND,
        "component_identity": component_identity,
        "source_identity": component_identity,
        "prototype_digest": component_entrypoint_prototype_digest(abi, result),
        "abi": abi, "return": result,
        "authority_ceiling": sorted(set(authority_ceiling)),
        "effect_ceiling": sorted(effects),
        "fail_closed_on_ambiguity": True, "native_fallback": 0,
    }
    contract["contract_digest"] = component_entrypoint_contract_digest(contract)
    return contract, used_relations


def validate_component_entrypoint_contract(
        contract: Mapping[str, Any], component_identities: set[str],
        authenticated_relation_identities: set[str]) \
        -> dict[str, Any]:
    """Validate a typed, source-authenticated independent-program boundary.

    The generator deliberately consumes this contract rather than deriving a
    pointer ABI from opaque LLVM ``ptr`` values.  Pointer-shaped arguments are
    admitted only as bounded successor-arena offsets or handles whose effects
    are confined to authenticated KOperation relations.
    """
    required = {
        "abi", "authority_ceiling", "component_identity", "contract_digest",
        "effect_ceiling", "fail_closed_on_ambiguity", "format",
        "native_fallback", "prototype_digest", "return", "source_identity",
    }
    if not isinstance(contract, Mapping) or set(contract) != required:
        fail("component entrypoint contract schema changed")
    component = contract["component_identity"]
    source_identity = contract["source_identity"]
    prototype_digest = contract["prototype_digest"]
    if (component not in component_identities or
            source_identity != component or
            not isinstance(prototype_digest, str) or
            not prototype_digest.startswith("sha256:") or
            contract["format"] != COMPONENT_ENTRYPOINT_CONTRACT_KIND or
            contract["fail_closed_on_ambiguity"] is not True or
            contract["native_fallback"] != 0):
        fail("component entrypoint identity is not authenticated")
    for field in ("authority_ceiling", "effect_ceiling"):
        values = contract[field]
        if (not isinstance(values, list) or values != sorted(set(values)) or
                any(not isinstance(value, str) or not value
                    for value in values)):
            fail("component entrypoint authority/effect ceiling is malformed")
    abi = contract["abi"]
    result = contract["return"]
    if (not isinstance(abi, list) or len(abi) > 5 or
            not isinstance(result, Mapping) or
            set(result) != {"bits", "kind"} or
            result["kind"] not in {"integer", "void"} or
            (result["kind"] == "void") != (result["bits"] == 0) or
            result["kind"] == "integer" and
            (type(result["bits"]) is not int or
             not 1 <= result["bits"] <= 64)):
        fail("component entrypoint return ABI is unsafe")
    relation_ids = set()
    for index, argument in enumerate(abi):
        if not isinstance(argument, Mapping) or argument.get("index") != index:
            fail("component entrypoint argument ABI is malformed")
        kind = argument.get("kind")
        if kind == "integer":
            if (set(argument) != {"bits", "index", "kind"} or
                    type(argument.get("bits")) is not int or
                    not 1 <= argument["bits"] <= 64):
                fail("component entrypoint scalar ABI is malformed")
        elif kind == "arena-offset":
            if (set(argument) != {"arena", "extent", "index", "kind",
                                  "relation_identity", "writable"} or
                    argument["arena"] != "successor-runtime-layout" or
                    type(argument["extent"]) is not int or
                    not 1 <= argument["extent"] <= 0x7fffffff or
                    not isinstance(argument["writable"], bool) or
                    not isinstance(argument["relation_identity"], str) or
                    not argument["relation_identity"]):
                fail("component entrypoint arena ABI is malformed")
            relation_ids.add(argument["relation_identity"])
        elif kind == "koperation-handle":
            if (set(argument) != {"bits", "index", "kind",
                                  "relation_identity"} or
                    argument["bits"] != 64 or
                    not isinstance(argument["relation_identity"], str) or
                    not argument["relation_identity"]):
                fail("component entrypoint handle ABI is malformed")
            relation_ids.add(argument["relation_identity"])
        else:
            fail("component entrypoint pointer ABI lacks source authority")
    if len(relation_ids) != sum(
            argument["kind"] != "integer" for argument in abi):
        fail("component entrypoint pointer relation is ambiguous")
    if not relation_ids <= authenticated_relation_identities:
        fail("component entrypoint pointer relation is not authenticated")
    if prototype_digest != component_entrypoint_prototype_digest(abi, result):
        fail("component entrypoint prototype digest differs")
    if contract["contract_digest"] != \
            component_entrypoint_contract_digest(contract):
        fail("component entrypoint contract digest differs")
    return dict(contract)


# The kernel enters an admitted component with bpf_prog_run(provider,
# call->context), so an independent entry program's r1 is its 304-byte
# ebpfos_component_call_frame and r2..r5 are undefined.  An entry component
# whose LLVM ABI takes arguments therefore cannot be its own program entry:
# its first body instruction reads a caller register the kernel never set.
# Build the typed adapter from the authenticated contract alone -- the same
# frame->input slots the generated component caller writes -- and fail closed
# when the contract names an ABI this adapter cannot materialize.
COMPONENT_FRAME_INPUT_OFFSET = 40   # offsetof(ebpfos_component_call_frame, input)
COMPONENT_FRAME_INPUT_SLOT_BYTES = 8
COMPONENT_FRAME_ARGUMENT_REGISTERS = 5
COMPONENT_FRAME_ARGUMENT_WIDTHS = {
    "koperation-handle": BPF_LDX_DW,   # a handle is a full 64-bit word
    "arena-offset": BPF_LDX_DW,        # a runtime-layout pointer word
}


def component_entrypoint_adapter(contract: Mapping[str, Any],
                                 arena_slot: int | None = None) -> bytes:
    """Materialize an entry component's typed arguments from its call frame.

    Each declared argument becomes one load from the frame's ``input`` array at
    the slot its contract index names, into the register that argument's LLVM
    position selects.  A scalar no wider than 32 bits is loaded as a 32-bit
    unsigned word: that is the width LLVM gives an ``i32`` argument and the
    width the authenticated component caller stores.  Loads are emitted in
    descending register order so that every one consumes the frame pointer in
    r1 before argument 0 overwrites it.

    ``arena_slot`` names the request arena this unit's code casts into.  The
    pinned verifier associates an arena with a program only through a map
    reference in the instruction stream, so a unit that reaches an
    ``ADDR_SPACE_CAST`` needs one exactly as the aggregate prologue has; the
    binder is emitted first and its result is overwritten by the argument
    loads, which is why it needs no reachable consumer of its own.
    """
    abi = contract.get("abi")
    if not isinstance(abi, list):
        fail("component entrypoint adapter lacks a typed ABI")
    arena_arguments = {
        index for index, argument in enumerate(abi)
        if isinstance(argument, Mapping) and
        argument.get("kind") == "arena-offset"
    }
    if arena_arguments and arena_slot is None:
        fail("component entrypoint adapter arena argument lacks arena slot")
    widths = []
    for position, argument in enumerate(abi):
        if (not isinstance(argument, Mapping) or
                argument.get("index") != position):
            fail("component entrypoint adapter ABI is not positional")
        kind = argument.get("kind")
        if kind == "integer":
            bits = argument.get("bits")
            if type(bits) is not int or not 1 <= bits <= 64:
                fail("component entrypoint adapter scalar ABI is malformed")
            widths.append(BPF_LDX_W if bits <= 32 else BPF_LDX_DW)
        elif kind in COMPONENT_FRAME_ARGUMENT_WIDTHS:
            # A handle or arena offset is one full runtime word.  Its authority
            # is the authenticated relation the contract bound to this index,
            # never a width this adapter could invent.
            if not isinstance(argument.get("relation_identity"), str):
                fail("component entrypoint adapter handle ABI is unbound")
            widths.append(COMPONENT_FRAME_ARGUMENT_WIDTHS[kind])
        else:
            fail("component entrypoint adapter ABI kind is unsupported")
    if len(widths) > COMPONENT_FRAME_ARGUMENT_REGISTERS:
        fail("component entrypoint adapter exceeds the argument registers")
    output = bytearray()
    if arena_slot is not None:
        if type(arena_slot) is not int or not 1 <= arena_slot <= MAX_ARENAS:
            fail("component entrypoint adapter arena slot is invalid")
        output.extend(struct.pack(
            "<BBhi", BPF_LDDW, BPF_PSEUDO_MAP_FD << 4, 0, arena_slot))
        output.extend(bytes(8))
    for position in range(len(widths) - 1, -1, -1):
        register = position + 1
        output.extend(struct.pack(
            "<BBhi", widths[position], register | (1 << 4),
            COMPONENT_FRAME_INPUT_OFFSET +
            position * COMPONENT_FRAME_INPUT_SLOT_BYTES, 0))
        if position in arena_arguments:
            output.extend(struct.pack(
                "<BBhi", BPF_MOV64_REG, register | (register << 4),
                BPF_ADDR_SPACE_CAST, 1))
    return bytes(output)

# Projection families whose presence proves an iteration shape for a component.
# Each is an LLVM-authenticated relation the packer already lowers to a finite
# verifier form; a loop no such relation names has no discharged proof.
BOUNDED_LOOP_PROJECTION_KEYS = (
    "verifier_bounded_byte_scan_projections",
    "verifier_bounded_koperation_word_scan_projections",
    "verifier_mutable_retry_specializations",
    "verifier_quiescent_retry_chunks",
    "verifier_pointer_traversal_projections",
    "immutable_sentinel_loop_specializations",
    "terminal_effect_koperation_pairs",
    "verifier_noreturn_termination_stubs",
    "verifier_constant_countdown_projections",
    "verifier_koperation_induction_projections",
    "verifier_enclosing_countdown_cycle_projections",
    "verifier_nested_countdown_call_inlinings",
)
BOUNDED_LOOP_COMPONENT_FIELDS = (
    "component_identity", "caller_component_identity",
    "callee_component_identity", "source_component_identity")


def bounded_loop_covered_components(metadata: Mapping[str, Any]) -> set[str]:
    """Component identities an authenticated bounded-loop relation covers."""
    covered: set[str] = set()
    for key in BOUNDED_LOOP_PROJECTION_KEYS:
        for record in metadata.get(key) or ():
            if not isinstance(record, Mapping):
                continue
            for field in BOUNDED_LOOP_COMPONENT_FIELDS:
                value = record.get(field)
                if isinstance(value, str):
                    covered.add(value)
    return covered


def component_unit_unproven_loops(
        unit: bytes, unit_layout: Sequence[Mapping[str, Any]],
        restoration: Sequence[int], adapter_instructions: int,
        metadata: Mapping[str, Any]) -> list[dict[str, Any]]:
    """Backward edges in one unit that no bounded-loop projection proves.

    The verifier bounds a loop itself unless a projection has already lowered it
    to a finite form, and its budget is ``BPF_COMPLEXITY_LIMIT_JMP_SEQ``.  A loop
    whose owning component no relation covers therefore discharges no proof, and
    the request is refused at load with a jump-complexity error that names no
    cause.  Return each such edge with its component and source instruction, so
    the missing proof is reported where it originates.
    """
    covered = bounded_loop_covered_components(metadata)
    unit_to_source = {
        adapter_instructions + index: source
        for index, source in enumerate(restoration)}
    unproven = []
    for instruction in range(len(unit) // 8):
        opcode, _, offset, _ = struct.unpack_from("<BBhi", unit, instruction * 8)
        if (opcode & 0x07 != BPF_JMP or opcode == BPF_EXIT or
                opcode & 0xf0 not in (0x00, 0x10, 0x20, 0x30, 0x50, 0x60,
                                      0xa0, 0xb0, 0xc0, 0xd0)):
            continue
        target = instruction + 1 + offset
        if not 0 <= target <= instruction:
            continue
        owner = next((
            record["component_identity"] for record in unit_layout
            if record["unit_entry_instruction"] <= instruction <
            record["unit_entry_instruction"] + record["packed_instructions"]),
            None)
        if owner is not None and owner in covered:
            continue
        unproven.append({
            "unit_instruction": instruction,
            "unit_target_instruction": target,
            "component_identity": owner,
            "source_instruction": unit_to_source.get(instruction),
            "source_target_instruction": unit_to_source.get(target),
            "missing_proof": "authenticated-bounded-loop-iteration-shape",
        })
    return unproven



def component_falls_through(program: bytes,
                            record: Mapping[str, Any]) -> bool:
    """Whether a component's last instruction continues past its own end."""
    last = record["body_instruction"] + record["verifier_instructions"] - 1
    opcode, _, _, _ = struct.unpack_from("<BBhi", program, last * 8)
    if opcode == BPF_EXIT:
        return False
    return not (opcode & 0x07 in {0x05, 0x06} and opcode & 0xf0 == 0)


def fall_through_successor(program: bytes,
                           by_identity: Mapping[str, Mapping[str, Any]],
                           by_entry: Mapping[int, str],
                           identity: str) -> str | None:
    """The component control reaches by falling out of this one.

    Two fifths of the aggregate's components end without a terminating
    instruction: the compiler laid them out so control continues into the
    next one, and that successor is part of the same subprogram rather than
    a separate call target.  Naming the successor is what lets such a
    component be admitted at all; refusing every one of them would keep the
    majority of authenticated component calls permanently discarded.
    """
    record = by_identity.get(identity)
    if record is None or not component_falls_through(program, record):
        return None
    after = record["body_instruction"] + record["verifier_instructions"]
    return by_entry.get(after)


def component_chain(program: bytes,
                    by_identity: Mapping[str, Mapping[str, Any]],
                    by_entry: Mapping[int, str], identity: str) \
        -> list[str] | None:
    """The whole subprogram this component starts, or None if it runs out.

    A chain ends at the first component that terminates.  If one falls
    through and nothing follows it, the subprogram has no end and cannot be
    placed, so the caller is told rather than being handed a partial chain.
    """
    chain = [identity]
    seen = {identity}
    while True:
        successor = fall_through_successor(
            program, by_identity, by_entry, chain[-1])
        if successor is None:
            return chain if not component_falls_through(
                program, by_identity[chain[-1]]) else None
        if successor in seen:
            return None
        seen.add(successor)
        chain.append(successor)


def kernel_subprogram_entries(program: bytes,
                              kfunc_instructions: Collection[int] = ()) \
        -> list[int]:
    """The partition the kernel derives once the request has been applied.

    `bpf_check()` enumerates subprograms from every `BPF_PSEUDO_CALL` target
    plus instruction 0.  A site this generator records as an upstream kfunc
    relocation still carries the unresolved `(call, pseudo, 0, -1)` encoding
    here, but the compiler guest rewrites it to `BPF_PSEUDO_KFUNC_CALL` before
    `bpf_prog_load` (cmd/ebpfos-upstream-jit-compiler.c:726-739), so the kernel
    never sees a call there.  Counting those sites would describe a program
    nobody loads.
    """
    excluded = set(kfunc_instructions)
    entries = {0}
    for instruction in range(len(program) // 8):
        opcode, registers, _, immediate = struct.unpack_from(
            "<BBhi", program, instruction * 8)
        if (opcode == BPF_CALL and registers >> 4 == BPF_PSEUDO_CALL and
                instruction not in excluded):
            entries.add(instruction + 1 + immediate)
    return sorted(entries)


def subprogram_falls_through(program: bytes, last_instruction: int) -> bool:
    """Whether control leaves a subprogram's last instruction into the next.

    `check_subprogs()` accepts an exit, an unconditional jump, or a no-return
    kfunc call there (kernel/kernel/bpf/verifier.c:3752-3763).  A kfunc call is
    the one ending this cannot decide from the bytes, so it is left alone.
    """
    opcode = program[last_instruction * 8]
    if opcode in (BPF_EXIT, BPF_JA, BPF_JA32):
        return False
    registers = program[last_instruction * 8 + 1]
    return not (opcode == BPF_CALL and registers >> 4 == BPF_PSEUDO_KFUNC_CALL)


def fall_through_clone_extent(program: bytes, entries: Sequence[int],
                              boundary: int) -> int:
    """How much of what follows a boundary the predecessor has to carry.

    Enough that the copy ends the way a subprogram must.  One successor is
    usually enough; where that successor itself runs on into the next, the
    copy has to reach the first instruction that actually terminates.
    """
    count = len(program) // 8
    index = bisect.bisect_right(entries, boundary)
    stop = boundary
    while True:
        stop = entries[index] if index < len(entries) else count
        if not subprogram_falls_through(program, stop - 1):
            return stop
        if stop >= count:
            fail("component verifier unit runs off the end of its program")
        index += 1


def clone_fall_through_successors(
        program: bytearray, restoration: list[int], adapter_instructions: int,
        layout: list[dict[str, Any]], call_sites: list[int],
        kfunc_instructions: Collection[int]) \
        -> tuple[bytearray, list[int], list[dict[str, Any]], list[int],
                 dict[str, int]]:
    """Give a component that runs into its neighbour a copy of that neighbour.

    The compiler laid components out so control runs from one into the next.
    A unit turns some of those successors into call targets, and the kernel
    will not let one subprogram flow into another.  It will not accept a jump
    across the boundary either: `check_subprogs()` rejects any jump whose
    target leaves the current subprogram *before* it checks the last
    instruction, so `goto +0` at a boundary is `jump out of range`, not a
    terminator.

    What is left is what the compiler itself would have done: carry the
    continuation.  The predecessor gets its own copy of the code it falls into,
    up to and including that code's own terminator, and the successor keeps the
    independent copy its callers name.  Every relative jump inside the copy
    spans the same distance it did before, because the copy is contiguous and
    no boundary is inserted inside it; only calls, which are absolute after
    packing, have to be rebound.
    """
    inserted = 0
    carried_calls = 0
    for _ in range(EBPFOS_MAX_FALL_THROUGH_REPAIRS):
        count = len(program) // 8
        if len(restoration) + adapter_instructions != count:
            fail("component verifier unit restoration map is incomplete")
        entries = kernel_subprogram_entries(bytes(program), kfunc_instructions)
        if entries[-1] >= count:
            fail("component verifier unit call target leaves the program")
        boundary = next(
            (value for value in entries[1:]
             if subprogram_falls_through(bytes(program), value - 1)), None)
        if boundary is None:
            if subprogram_falls_through(bytes(program), count - 1):
                fail("component verifier unit final subprogram falls through")
            return (program, restoration, layout, call_sites,
                    {"continuations": inserted, "carried_calls": carried_calls})
        if boundary - 1 < adapter_instructions:
            fail("component verifier unit adapter cannot fall through")
        stop = fall_through_clone_extent(bytes(program), entries, boundary)
        copy = bytes(program[boundary * 8:stop * 8])
        copied = stop - boundary
        moved = {value: value for value in range(boundary)}
        moved.update({value: value + copied
                      for value in range(boundary, count + 1)})
        output = bytearray(program[:boundary * 8]) + copy + \
            bytearray(program[boundary * 8:])
        restoration = (
            restoration[:boundary - adapter_instructions] +
            restoration[boundary - adapter_instructions:
                        stop - adapter_instructions] +
            restoration[boundary - adapter_instructions:])
        # Rebind every call, in the copy and around it, to the instruction it
        # already named.  A call inside the copy names the same callee the
        # original does; only its own address moved.
        for instruction in range(count):
            opcode, registers, _, immediate = struct.unpack_from(
                "<BBhi", program, instruction * 8)
            if opcode != BPF_CALL or registers >> 4 != BPF_PSEUDO_CALL:
                continue
            # An instruction inside the cloned range now exists twice: at its
            # moved address, and at the copy's own.
            places = {moved[instruction]}
            if boundary <= instruction < stop:
                places.add(instruction)
            for place in sorted(places):
                displacement = moved[instruction + 1 + immediate] - place - 1
                if not -0x80000000 <= displacement <= 0x7fffffff:
                    fail("component verifier unit call displacement overflows")
                struct.pack_into("<i", output, place * 8 + 4, displacement)
        layout = [
            {**record,
             "unit_entry_instruction": moved[record["unit_entry_instruction"]],
             "packed_instructions":
                 moved[record["unit_entry_instruction"] +
                       record["packed_instructions"]] -
                 moved[record["unit_entry_instruction"]]}
            for record in layout]
        call_sites = [moved[site] for site in call_sites]
        # The copy makes explicit the calls the fall-through already reached.
        # They are not new behaviour, but they are new edges in the unit's
        # call graph, so the count is carried out rather than left implicit.
        carried_calls += sum(
            1 for value in range(boundary, stop)
            if struct.unpack_from("<BBhi", program, value * 8)[0] == BPF_CALL
            and struct.unpack_from("<BBhi", program, value * 8)[1] >> 4 ==
            BPF_PSEUDO_CALL and value not in kfunc_instructions)
        kfunc_instructions = {
            moved[value] for value in kfunc_instructions} | {
            value for value in kfunc_instructions if boundary <= value < stop}
        program = output
        inserted += 1
    fail("component verifier unit fall-through repair did not converge")


def prune_unreachable_unit_members(
        program: bytearray, restoration: list[int],
        adapter_instructions: int, layout: list[dict[str, Any]],
        call_sites: list[int], kfunc_instructions: Collection[int]
        ) -> tuple[bytearray, list[int], list[dict[str, Any]], list[int]]:
    """Remove whole members the final emitted BPF control flow never enters."""
    count = len(program) // 8
    if len(restoration) + adapter_instructions != count:
        fail("component verifier unit restoration map is incomplete")
    kfuncs = set(kfunc_instructions)
    reachable: set[int] = set()
    pending = [0]
    while pending:
        instruction = pending.pop()
        if instruction in reachable:
            continue
        if not 0 <= instruction < count:
            fail("component verifier unit control flow leaves program")
        reachable.add(instruction)
        opcode, registers, offset, immediate = struct.unpack_from(
            "<BBhi", program, instruction * 8)
        if opcode == BPF_LDDW:
            if instruction + 1 >= count or program[(instruction + 1) * 8]:
                fail("component verifier unit has truncated wide immediate")
            reachable.add(instruction + 1)
            pending.append(instruction + 2)
        elif opcode == BPF_EXIT:
            continue
        elif opcode & 0x07 in (BPF_JMP, BPF_JMP32):
            operation = opcode & 0xf0
            if operation == 0x80:
                pending.append(instruction + 1)
                if (opcode == BPF_CALL and
                        registers >> 4 == BPF_PSEUDO_CALL and
                        instruction not in kfuncs):
                    pending.append(instruction + 1 + immediate)
            elif operation == 0x90:
                continue
            else:
                pending.append(instruction + 1 +
                               (immediate if opcode == BPF_JA32 else offset))
                if operation:
                    pending.append(instruction + 1)
        else:
            pending.append(instruction + 1)
    if len(reachable) == count:
        return program, restoration, layout, call_sites
    if any(value not in reachable for value in range(adapter_instructions)):
        fail("component verifier unit adapter is not fully reachable")
    ordered_layout = sorted(layout, key=lambda value: value[
        "unit_entry_instruction"])
    kept = list(range(adapter_instructions))
    cursor = adapter_instructions
    remaining_layout = []
    for record in ordered_layout:
        start = record["unit_entry_instruction"]
        end = start + record["packed_instructions"]
        if start != cursor or end > count:
            fail("component verifier unit layout does not partition program")
        cursor = end
        live = sum(value in reachable for value in range(start, end))
        if not live:
            continue
        if live != end - start:
            fail("component verifier unit has partially unreachable member")
        remaining_layout.append(record)
        kept.extend(range(start, end))
    if cursor != count:
        fail("component verifier unit layout does not partition program")
    moved = {old: new for new, old in enumerate(kept)}
    output = bytearray(b"".join(
        program[old * 8:(old + 1) * 8] for old in kept))
    for old, new in moved.items():
        opcode, registers, offset, immediate = struct.unpack_from(
            "<BBhi", program, old * 8)
        if (opcode == BPF_CALL and
                registers >> 4 == BPF_PSEUDO_CALL and old not in kfuncs):
            target = old + 1 + immediate
            if target not in moved:
                fail("component verifier unit pruned a live call target")
            struct.pack_into("<i", output, new * 8 + 4,
                             moved[target] - new - 1)
        elif (opcode & 0x07 in (BPF_JMP, BPF_JMP32) and
              opcode & 0xf0 not in (0x80, 0x90)):
            target = old + 1 + (immediate if opcode == BPF_JA32 else offset)
            if target not in moved:
                fail("component verifier unit pruned a live jump target")
            displacement = moved[target] - new - 1
            if opcode == BPF_JA32:
                struct.pack_into("<i", output, new * 8 + 4, displacement)
            else:
                if not -0x8000 <= displacement <= 0x7fff:
                    fail("component verifier unit jump displacement overflows")
                struct.pack_into("<h", output, new * 8 + 2, displacement)
    return (output,
            [restoration[old - adapter_instructions]
             for old in kept if old >= adapter_instructions],
            [{**record, "unit_entry_instruction":
              moved[record["unit_entry_instruction"]]}
             for record in remaining_layout],
            [moved[site] for site in call_sites if site in moved])


def unit_admissible_closure(program: bytes,
                            by_identity: Mapping[str, Mapping[str, Any]],
                            by_entry: Mapping[int, str],
                            kfuncs: Any, root: str) -> bool:
    """Whether a component and all it reaches could be unit members.

    A unit member must be an independently placeable subprogram, so every
    component in the closure has to end in a terminating instruction rather
    than falling into whatever the aggregate happened to place after it.  The
    walk follows the calls that already exist; a call still carrying a discard
    marker is not followed, because restoring that one is a separate question
    answered the same way.
    """
    pending = [root]
    seen: set[str] = set()
    while pending:
        identity = pending.pop()
        if identity in seen:
            continue
        seen.add(identity)
        record = by_identity.get(identity)
        if record is None:
            return False
        chain = component_chain(program, by_identity, by_entry, identity)
        if chain is None:
            return False
        pending.extend(chain[1:])
        start = record["body_instruction"]
        end = start + record["verifier_instructions"]
        for instruction in range(start, end):
            opcode, registers, _, immediate = struct.unpack_from(
                "<BBhi", program, instruction * 8)
            if (opcode != BPF_CALL or registers >> 4 != BPF_PSEUDO_CALL or
                    instruction in kfuncs):
                continue
            callee = by_entry.get(instruction + 1 + immediate)
            if callee is None:
                return False
            pending.append(callee)
    return True


def component_unit_call_graph(sites: Sequence[tuple[int, int]]) \
        -> tuple[list[int], dict[int, set[int]]]:
    """The subprogram call graph the kernel will build for assembled calls.

    The kernel enumerates a subprogram from the entry function and from every
    real pseudo-call target, and attributes a call site to the last of those
    that starts at or before it.  A unit's call sites therefore already name
    the whole graph; no separate node model is needed.
    """
    entries = {0}
    for _, target in sites:
        entries.add(target)
    order = sorted(entries)
    edges: dict[int, set[int]] = collections.defaultdict(set)
    for site, target in sites:
        edges[order[bisect.bisect_right(order, site) - 1]].add(target)
    return order, edges


def component_unit_call_frames(order: Sequence[int],
                               edges: Mapping[int, set[int]]) \
        -> tuple[bool, int, list[int]]:
    """Whether a unit call graph is acyclic, and its longest subprogram chain.

    A cycle is what the kernel rejects as a recursive call; the chain length is
    the frame count it accumulates, which ``MAX_CALL_FRAMES`` bounds.  Both are
    decided here rather than left to the load, because the kernel's message for
    either names no cause.  Return whether the graph is acyclic, the longest
    chain, and the order the nodes were settled in, which is topological when
    the graph has no cycle.
    """
    nodes = set(order)
    indegree = collections.Counter({value: 0 for value in nodes})
    for targets in edges.values():
        for target in targets:
            indegree[target] += 1
    pending = collections.deque(
        value for value in order if indegree[value] == 0)
    depth = {value: 1 for value in nodes}
    settled: list[int] = []
    while pending:
        caller = pending.popleft()
        settled.append(caller)
        for target in edges.get(caller, ()):
            depth[target] = max(depth[target], depth[caller] + 1)
            indegree[target] -= 1
            if indegree[target] == 0:
                pending.append(target)
    if len(settled) != len(nodes):
        return False, 0, settled
    return True, max(depth.values()), settled


def component_unit_call_restores(
        fixed: Sequence[tuple[int, int]],
        candidates: Sequence[tuple[int, int, int]]) \
        -> tuple[set[int], set[int]]:
    """Which discarded component calls the assembled unit can still afford.

    Restoring a discarded call adds an edge the aggregate never carried, so the
    unit's call graph is not the aggregate's and its recursion and frame budget
    have to be re-decided from the calls the unit will really emit.  ``fixed``
    is the graph the packing loop already produced; each candidate is one
    discarded call that could join it, named by the unit instruction it sits at
    and the unit entry it would call.  Take candidates in increasing order of
    the chain they already sit under, so the cheapest restores are spent first,
    and drop any that would make the graph recursive or push its longest chain
    past ``MAX_CALL_FRAMES``.  Return the kept and skipped unit instructions,
    so a skipped restore can keep its discard marker instead of becoming the
    load-time failure the guard exists to prevent.
    """
    order, edges = component_unit_call_graph(fixed)
    _, _, settled = component_unit_call_frames(order, edges)
    below = {value: 1 for value in order}
    for caller in reversed(settled):
        below[caller] = 1 + max(
            (below[target] for target in edges.get(caller, ())), default=0)
    kept: set[int] = set()
    skipped: set[int] = set()
    graph = list(fixed)
    entries = set(order)
    for site, target, _ in sorted(
            candidates, key=lambda item: (below.get(item[1], 1), item[0])):
        graph.append((site, target))
        existing_entry = target in entries
        if existing_entry:
            caller = order[bisect.bisect_right(order, site) - 1]
            prior_edge = target in edges.get(caller, ())
            edges.setdefault(caller, set()).add(target)
            candidate_order, candidate_edges = order, edges
        else:
            candidate_order, candidate_edges = component_unit_call_graph(graph)
        admitted, depth, _ = component_unit_call_frames(
            candidate_order, candidate_edges)
        if admitted and depth <= UPSTREAM_MAX_CALL_FRAMES:
            kept.add(site)
            if not existing_entry:
                order, edges = candidate_order, candidate_edges
                entries.add(target)
        else:
            graph.pop()
            if existing_entry and not prior_edge:
                edges[caller].remove(target)
            skipped.add(site)
    return kept, skipped


def component_verifier_unit(
        program: bytes, metadata: Mapping[str, Any],
        contract: Mapping[str, Any]) -> tuple[bytes, dict[str, Any]]:
    return _component_verifier_unit(program, metadata, contract, None)


def _component_verifier_unit(
        program: bytes, metadata: Mapping[str, Any],
        contract: Mapping[str, Any],
        allowed_discarded_calls: set[int] | None) -> tuple[bytes, dict[str, Any]]:
    """Extract one entrypoint and its exact reachable component closure.

    Components remain byte-for-byte intact except for relative pseudo-call
    displacements, which are rebased after deterministic closure packing.  A
    call that does not land on an authenticated component entry is rejected.
    The returned restoration map binds every emitted instruction to its exact
    instruction in the already authenticated aggregate program.
    """
    if len(program) % 8:
        fail("component verifier unit program is not instruction aligned")
    layout = metadata.get("component_layout")
    if not isinstance(layout, list) or not layout:
        fail("component verifier unit lacks authenticated layout")
    by_identity = {}
    by_entry = {}
    ranges_by_entry = {}
    for record in layout:
        if (not isinstance(record, Mapping) or
                set(record) != {"body_instruction", "canonical_instructions",
                                "component_identity", "entry_instruction",
                                "packed_instructions"}):
            fail("component verifier unit layout is malformed")
        identity = record["component_identity"]
        aggregate_entry = record["entry_instruction"]
        count = record["packed_instructions"]
        body = record["body_instruction"]
        if (not isinstance(identity, str) or identity in by_identity or
                type(aggregate_entry) is not int or type(count) is not int or
                type(body) is not int or count <= 0 or
                aggregate_entry < 0 or
                aggregate_entry >= len(program) // 8 or body < 0 or
                body + count > len(program) // 8):
            fail("component verifier unit layout is ambiguous")
        item = dict(record)
        by_identity[identity] = item
        signature = (body, count)
        prior = ranges_by_entry.get(body)
        if prior is not None and prior != signature:
            fail("component verifier unit layout is ambiguous")
        ranges_by_entry[body] = signature
        by_entry.setdefault(body, identity)
    intervals = sorted({(body, body + count)
                        for body, count in ranges_by_entry.values()})
    if any(left[1] > right[0] for left, right in zip(intervals, intervals[1:])):
        fail("component verifier unit layout overlaps")
    subprogram_entries = metadata.get("btf_subprogram_instructions")
    if (not isinstance(subprogram_entries, list) or
            subprogram_entries != sorted(set(subprogram_entries)) or
            any(type(value) is not int or
                not 0 <= value < len(program) // 8
                for value in subprogram_entries)):
        fail("component verifier unit subprogram closure is malformed")
    # `packed_instructions` is the transformed source body. Verifier lowering
    # may append a return/address-cast epilogue before the next authenticated
    # BTF subprogram. The independent unit must retain that entire extent; a
    # source body ending in CALL is not permission to omit its fallthrough.
    for record in by_identity.values():
        body = record["body_instruction"]
        boundary = bisect.bisect_right(subprogram_entries, body)
        verifier_end = (subprogram_entries[boundary]
                        if boundary < len(subprogram_entries)
                        else len(program) // 8)
        source_end = body + record["packed_instructions"]
        if verifier_end < source_end:
            fail("component verifier unit BTF extent truncates source body")
        record["verifier_instructions"] = verifier_end - body
    ranges_by_entry = {}
    by_entry = {}
    for identity, record in by_identity.items():
        body = record["body_instruction"]
        signature = (body, record["verifier_instructions"])
        prior = ranges_by_entry.get(body)
        if prior is not None and prior != signature:
            fail("component verifier unit layout is ambiguous")
        ranges_by_entry[body] = signature
        by_entry.setdefault(body, identity)
    intervals = sorted({(body, body + count)
                        for body, count in ranges_by_entry.values()})
    if any(left[1] > right[0] for left, right in zip(intervals, intervals[1:])):
        fail("component verifier unit verifier extents overlap")
    kfuncs = {value.get("instruction") for value in
              metadata.get("upstream_kfunc_relocations", [])
              if isinstance(value, Mapping)}
    call_targets = set()
    for instruction in range(len(program) // 8):
        opcode, registers, _, immediate = struct.unpack_from(
            "<BBhi", program, instruction * 8)
        if (opcode == BPF_CALL and registers >> 4 == BPF_PSEUDO_CALL and
                instruction not in kfuncs):
            call_targets.add(instruction + 1 + immediate)
    program_identity = source_component.sha256_bytes(program)
    subprogram_boundaries = sorted(
        set(subprogram_entries) |
        {value for interval in intervals for value in interval} |
        {len(program) // 8})
    for start in sorted(call_targets - set(by_entry)):
        if start not in subprogram_entries:
            fail("component verifier unit call target lacks BTF entry")
        boundary_index = bisect.bisect_right(subprogram_boundaries, start)
        if boundary_index >= len(subprogram_boundaries):
            fail("component verifier unit auxiliary extent is unterminated")
        if start in by_entry:
            continue
        end = subprogram_boundaries[boundary_index]
        if end <= start or any(start < right and left < end
                               for left, right in intervals):
            fail("component verifier unit auxiliary subprogram overlaps")
        body = program[start * 8:end * 8]
        identity = source_component.stable_id(
            "upstream-verifier-generated-subprogram-v1", program_identity,
            start, source_component.sha256_bytes(body))
        if identity in by_identity:
            fail("component verifier unit auxiliary identity is ambiguous")
        by_identity[identity] = {
            "component_identity": identity,
            "entry_instruction": start,
            "body_instruction": start,
            "canonical_instructions": end - start,
            "packed_instructions": end - start,
            "verifier_instructions": end - start,
        }
        by_entry[start] = identity
        ranges_by_entry[start] = (start, end - start)
        intervals.append((start, end))
    relation_identities = set()
    pending_values = [metadata]
    while pending_values:
        value = pending_values.pop()
        if isinstance(value, Mapping):
            for key, child in value.items():
                if (key in {"identity", "relation_identity",
                            "source_relation_identity"} and
                        isinstance(child, str)):
                    relation_identities.add(child)
                else:
                    pending_values.append(child)
        elif isinstance(value, (list, tuple)):
            pending_values.extend(value)
    validated = validate_component_entrypoint_contract(
        contract, set(by_identity), relation_identities)
    # A component call the aggregate could not lower was replaced by a discard
    # marker, so it carries no pseudo-call and the closure walk below cannot
    # see it.  The relocation that recorded the substitution still names the
    # callee, and that name is authenticated, so the edge is taken from there
    # instead of the callee being dropped from the unit and its call left as a
    # marker the unit can never emit.
    discarded_component_calls: dict[int, str] = {}
    relocation_by_instruction: dict[int, Mapping[str, Any]] = {
        value["instruction"]: value
        for value in metadata.get("compiler_call_relocations", []) or ()
        if isinstance(value.get("instruction"), int)}
    for value in metadata.get("compiler_call_relocations", []) or ():
        instruction = value.get("instruction")
        callee = value.get("target_component_identity")
        if not isinstance(instruction, int) or not isinstance(callee, str):
            continue
        if (allowed_discarded_calls is not None and
                instruction not in allowed_discarded_calls):
            continue
        if callee not in by_identity or instruction in kfuncs:
            continue
        # Restoring the call admits the callee and everything the callee
        # itself reaches, and a unit member has to be a subprogram: the unit
        # already refuses one whose extent can fall through.  So the whole
        # closure is checked, not just the callee -- admitting a terminating
        # callee that reaches a falling-through one would only move the
        # obstruction from the discarded call to the closure check.
        if not unit_admissible_closure(program, by_identity, by_entry,
                                       kfuncs, callee):
            continue
        opcode, registers, _, immediate = struct.unpack_from(
            "<BBhi", program, instruction * 8)
        if (opcode == BPF_CALL and registers >> 4 == 0 and
                immediate == BPF_FUNC_KTIME_GET_NS):
            discarded_component_calls[instruction] = callee
    edges: dict[str, set[str]] = collections.defaultdict(set)
    for identity, record in by_identity.items():
        start = record["body_instruction"]
        end = start + record["verifier_instructions"]
        for instruction in range(start, end):
            opcode, registers, _, immediate = struct.unpack_from(
                "<BBhi", program, instruction * 8)
            if (opcode != BPF_CALL or registers >> 4 != BPF_PSEUDO_CALL or
                    instruction in kfuncs):
                recorded = discarded_component_calls.get(instruction)
                if recorded is not None:
                    edges[identity].add(recorded)
                continue
            target = instruction + 1 + immediate
            callee = by_entry.get(target)
            if callee is None:
                fail("component verifier unit call target is not an entry")
            if ranges_by_entry[target] == (start,
                                           record["verifier_instructions"]):
                callee = identity
            edges[identity].add(callee)
    root = validated["component_identity"]
    reached = set()
    pending = [root]
    while pending:
        identity = pending.pop()
        if identity in reached:
            continue
        reached.add(identity)
        pending.extend(sorted(edges[identity] - reached, reverse=True))
        # A component that falls through is only half a subprogram; the rest
        # of its chain has to come with it or the unit would end a member in
        # the middle of the control flow the compiler laid out.
        successor = fall_through_successor(
            program, by_identity, by_entry, identity)
        if successor is not None and successor not in reached:
            pending.append(successor)
    for identity in reached:
        record = by_identity[identity]
        start = record["body_instruction"]
        chain = component_chain(program, by_identity, by_entry, identity)
        if chain is None or any(value not in reached for value in chain):
            fail("component verifier unit subprogram chain is incomplete")
        tail = by_identity[chain[-1]]
        # The subprogram is the whole chain, so a jump may cross a component
        # boundary inside it and only the chain's own end may not fall out.
        end = tail["body_instruction"] + tail["verifier_instructions"]
        for instruction in range(start,
                                 start + record["verifier_instructions"]):
            opcode, _, offset, _ = struct.unpack_from(
                "<BBhi", program, instruction * 8)
            if opcode == BPF_EXIT:
                continue
            jump = opcode & 0x07 in {0x05, 0x06}
            call = opcode == BPF_CALL
            unconditional = jump and opcode & 0xf0 == 0
            if jump and not call:
                target = instruction + 1 + offset
                if not start <= target < end:
                    fail("component verifier unit jump leaves subprogram")
            if not unconditional and instruction + 1 >= end:
                fail("component verifier unit subprogram extent can fall through")
    entry_identities = {root} | {
        callee for caller in reached for callee in edges[caller]}
    ordered = [root] + sorted(entry_identities - {root},
                              key=lambda value: by_identity[value][
                                  "body_instruction"])
    # The kernel enters an admitted component with the 304-byte call frame in
    # r1 and r2..r5 undefined, so the entry component's own body cannot be the
    # program entry when its contract declares arguments: its first instruction
    # would read a register the kernel never set.  Prepend the typed adapter so
    # the body starts with exactly the arguments its authenticated contract
    # promises, and keep it out of the restoration map: it is generated
    # dispatch, not restored source bytes.
    # A unit whose closure reaches an ADDR_SPACE_CAST needs the same arena
    # association the aggregate prologue carries; one with no cast must not
    # claim an arena it never uses.
    closure_casts = any(
        struct.unpack_from("<BBhi", program, instruction * 8)[0] ==
        BPF_MOV64_REG and
        struct.unpack_from("<BBhi", program, instruction * 8)[2] ==
        BPF_ADDR_SPACE_CAST
        for record in reached
        for instruction in range(
            by_identity[record]["body_instruction"],
            by_identity[record]["body_instruction"] +
            by_identity[record]["verifier_instructions"]))
    adapter_needs_arena = closure_casts or any(
        argument.get("kind") == "arena-offset"
        for argument in validated["abi"])
    adapter_arena_slot = (metadata.get("slot1_arena_pointer_arena_slot")
                          if adapter_needs_arena else None)
    adapter = component_entrypoint_adapter(validated, adapter_arena_slot)
    output = bytearray(adapter)
    unit_layout = []
    restoration = []
    adapter_instructions = len(adapter) // 8
    entry_new = {}
    for identity in ordered:
        entry_new[identity] = len(output) // 8
        cloned_suffix = False
        for member in component_chain(program, by_identity, by_entry, identity):
            record = by_identity[member]
            old_start = record["body_instruction"]
            count = record["verifier_instructions"]
            new_start = len(output) // 8
            output.extend(program[old_start * 8:(old_start + count) * 8])
            restoration.extend(range(old_start, old_start + count))
            # A directly called fall-through successor must have its own
            # subprogram. Its copy here keeps shared-register fall-through
            # semantics; only its own fragment is an independent call target.
            if member in entry_identities and member != identity:
                cloned_suffix = True
            if cloned_suffix:
                unit_layout[-1]["packed_instructions"] += count
            else:
                unit_layout.append({
                    "component_identity": member,
                    "source_entry_instruction": record["entry_instruction"],
                    "source_body_instruction": old_start,
                    "unit_entry_instruction": new_start,
                    "packed_instructions": count,
                    "source_packed_instructions": record["packed_instructions"],
                })
    # Restoring a discarded call adds an edge the aggregate had already given
    # up, so the unit's call graph is not the aggregate's and its recursion and
    # frame budget have to be decided from the calls the unit will really emit.
    # The kernel checks both before it retires a single instruction, and its
    # message for either names no cause, so an edge the unit cannot afford
    # stays the discard marker it already is instead of becoming that failure.
    fixed_calls: list[tuple[int, int]] = []
    restore_candidates: list[tuple[int, int, int]] = []
    for offset, old_instruction in enumerate(restoration):
        new_instruction = adapter_instructions + offset
        opcode, registers, _, immediate = struct.unpack_from(
            "<BBhi", program, old_instruction * 8)
        if (opcode == BPF_CALL and registers >> 4 == BPF_PSEUDO_CALL and
                old_instruction not in kfuncs):
            target = entry_new.get(by_entry.get(
                old_instruction + 1 + immediate))
            if target is None:
                fail("component verifier unit closure is incomplete")
            fixed_calls.append((new_instruction, target))
            continue
        recorded = discarded_component_calls.get(old_instruction)
        if recorded is None:
            continue
        target = entry_new.get(recorded)
        if target is None:
            fail("component verifier unit closure is incomplete")
        restore_candidates.append((new_instruction, target, old_instruction))
    restore_kept, restore_skipped = component_unit_call_restores(
        fixed_calls, restore_candidates)
    restored_component_calls: list[int] = []
    for offset, old_instruction in enumerate(restoration):
        new_instruction = adapter_instructions + offset
        opcode, registers, _, immediate = struct.unpack_from(
            "<BBhi", program, old_instruction * 8)
        if (opcode != BPF_CALL or registers >> 4 != BPF_PSEUDO_CALL or
                old_instruction in kfuncs):
            recorded = discarded_component_calls.get(old_instruction)
            if recorded is None:
                continue
            if new_instruction not in restore_kept:
                continue
            target = entry_new[recorded]
            displacement = target - new_instruction - 1
            if not -0x80000000 <= displacement <= 0x7fffffff:
                fail("component verifier unit call displacement overflows")
            struct.pack_into("<BBhi", output, new_instruction * 8,
                             BPF_CALL, BPF_PSEUDO_CALL << 4, 0, displacement)
            restored_component_calls.append(new_instruction)
            continue
        callee = by_entry.get(old_instruction + 1 + immediate)
        target = entry_new.get(callee)
        if target is None:
            fail("component verifier unit closure is incomplete")
        displacement = target - new_instruction - 1
        if not -0x80000000 <= displacement <= 0x7fffffff:
            fail("component verifier unit call displacement overflows")
        struct.pack_into("<i", output, new_instruction * 8 + 4, displacement)
    # Every direct component call whose callee could be a unit member is now
    # a real call, so none may be left as a marker.  The closure walk is what
    # guarantees that, and a change to it would otherwise regress silently --
    # which is exactly how these markers accumulated before.  What remains
    # unlowered is classified rather than counted, so the artifact states the
    # obligation instead of leaving it to be rediscovered by disassembly.
    remaining: dict[str, int] = {}
    for offset, old_instruction in enumerate(restoration):
        new_instruction = adapter_instructions + offset
        opcode, registers, _, immediate = struct.unpack_from(
            "<BBhi", output, new_instruction * 8)
        if not (opcode == BPF_CALL and registers >> 4 == 0 and
                immediate == BPF_FUNC_KTIME_GET_NS):
            continue
        record = relocation_by_instruction.get(old_instruction) or {}
        kind = record.get("binding_kind", "unrecorded")
        remaining[kind] = remaining.get(kind, 0) + 1
        callee = record.get("target_component_identity")
        if (callee is not None and
                old_instruction in discarded_component_calls and
                new_instruction not in restore_skipped and
                unit_admissible_closure(program, by_identity, by_entry,
                                       kfuncs, callee)):
            fail("component verifier unit left an admissible component call "
                 "discarded")
    # The tentative closure above includes callees of calls that could be
    # restored. A call rejected by the real BPF subprogram graph must not leave
    # its callee's independent body in the unit: the kernel would attribute
    # that dead body's calls to the preceding subprogram and invent recursion.
    active_calls = set(discarded_component_calls).intersection(restoration)
    restored_sources = {
        restoration[site - adapter_instructions]
        for site in restored_component_calls}
    if restored_sources != active_calls:
        if not restored_sources < active_calls:
            fail("component verifier unit call closure does not converge")
        return _component_verifier_unit(
            program, metadata, contract, restored_sources)
    # The closure is settled, so the unit's real call targets are settled too.
    # Only now can the boundaries the kernel will derive be known, and a
    # fall-through across one of them made explicit.
    # A site recorded as an upstream kfunc relocation is still encoded as an
    # unresolved pseudo call here; the compiler guest rewrites it before load,
    # so it is not a boundary and must not be treated as one.
    unit_kfunc_instructions = {
        adapter_instructions + offset
        for offset, old_instruction in enumerate(restoration)
        if old_instruction in kfuncs}
    (output, restoration, unit_layout, restored_component_calls,
     fall_through_repair) = clone_fall_through_successors(
        output, restoration, adapter_instructions, unit_layout,
        restored_component_calls, unit_kfunc_instructions)
    unit_kfunc_instructions = {
        adapter_instructions + offset
        for offset, old_instruction in enumerate(restoration)
        if old_instruction in kfuncs}
    (output, restoration, unit_layout,
     restored_component_calls) = prune_unreachable_unit_members(
        output, restoration, adapter_instructions, unit_layout,
        restored_component_calls, unit_kfunc_instructions)
    unit_kfunc_instructions = {
        adapter_instructions + offset
        for offset, old_instruction in enumerate(restoration)
        if old_instruction in kfuncs}
    remaining = {}
    for offset, old_instruction in enumerate(restoration):
        opcode, registers, _, immediate = struct.unpack_from(
            "<BBhi", output, (adapter_instructions + offset) * 8)
        if (opcode == BPF_CALL and registers >> 4 == 0 and
                immediate == BPF_FUNC_KTIME_GET_NS):
            record = relocation_by_instruction.get(old_instruction) or {}
            kind = record.get("binding_kind", "unrecorded")
            remaining[kind] = remaining.get(kind, 0) + 1
    final_entries = kernel_subprogram_entries(
        bytes(output), unit_kfunc_instructions)
    for end in final_entries[1:] + [len(output) // 8]:
        if subprogram_falls_through(bytes(output), end - 1):
            fail("component verifier unit subprogram still falls through")
    unit_metadata = {
        "artifact_kind": "ebpfos-independent-component-verifier-unit-v1",
        "component_entrypoint_contract": validated,
        # Every call the aggregate had to discard and this unit restored as a
        # real BPF-to-BPF call, so the difference between the two programs is
        # stated rather than having to be rediscovered by disassembly.
        "restored_component_calls": sorted(restored_component_calls),
        "unlowered_call_relocations": dict(sorted(remaining.items())),
        "component_identities": [root] + sorted(
            {value["component_identity"] for value in unit_layout} - {root},
            key=lambda value: by_identity[value]["body_instruction"]),
        "component_layout": unit_layout,
        "instructions": len(output) // 8,
        "source_program_sha256": source_component.sha256_bytes(program),
        "unit_program_sha256": source_component.sha256_bytes(bytes(output)),
        "restoration_instruction_map": restoration,
        # Continuations copied so a compiler fall-through survives a
        # boundary the unit introduced.  Reported rather than left to
        # disassembly.
        "fall_through_repair": fall_through_repair,
        "entry_adapter_instructions": adapter_instructions,
        "entry_adapter_bpf_hex": adapter.hex(),
        "entry_adapter_sha256": source_component.sha256_bytes(adapter),
        "entry_adapter_abi": validated["abi"],
        "entry_adapter_arena_slot": adapter_arena_slot,
        "publication_requires_exact_native_restoration": True,
        "publication_requires_typed_dispatch": True,
        "native_fallback": 0,
    }
    return bytes(output), unit_metadata

def lower_component_verifier_unit_arena_pointer_words(
        unit: bytes, unit_metadata: Mapping[str, Any], arena_slot: int
        ) -> tuple[bytes, dict[str, Any]]:
    """Apply the aggregate's pointer-word lowering to an admitted unit.

    Its typed entry adapter can establish an arena pointer that the aggregate
    scanner could not see. Keep every unit-coordinate record on the emitted
    instruction axis, including instructions with no aggregate source.
    """
    program = bytearray(unit)
    casts = dedupe_arena_pointer_casts(
        program, arena_pointer_load_casts(program))
    if not casts:
        return unit, dict(unit_metadata)
    word_scalarizations = arena_pointer_word_scalarizations(program, casts)
    old_total = len(program) // 8
    old_adapter = unit_metadata["entry_adapter_instructions"]
    sources = unit_metadata["restoration_instruction_map"]
    if len(sources) + old_adapter != old_total:
        fail("component verifier unit restoration map is incomplete")
    count, old_to_new, landing = apply_arena_pointer_lowering(
        program, arena_slot, casts,
        bind_arena=unit_metadata["entry_adapter_arena_slot"] is None,
        word_scalarizations=word_scalarizations)
    new_total = len(program) // 8
    new_adapter = landing[old_adapter]
    restoration = [None] * (new_total - new_adapter)
    for offset, source in enumerate(sources):
        restoration[old_to_new[old_adapter + offset] - new_adapter] = source
    layout = []
    for record in unit_metadata["component_layout"]:
        start = record["unit_entry_instruction"]
        end = start + record["packed_instructions"]
        new_start = landing[start]
        new_end = landing[end] if end < old_total else new_total
        layout.append({**record, "unit_entry_instruction": new_start,
                       "packed_instructions": new_end - new_start})
    if (layout[0]["unit_entry_instruction"] != new_adapter or
            sum(value["packed_instructions"] for value in layout) !=
            new_total - new_adapter):
        fail("component verifier unit arena lowering lost its layout")
    adapter = bytes(program[:new_adapter * 8])
    lowered = dict(unit_metadata)
    lowered.update({
        "component_layout": layout,
        "instructions": new_total,
        "unit_program_sha256": source_component.sha256_bytes(bytes(program)),
        "restoration_instruction_map": restoration,
        "restored_component_calls": [
            old_to_new[value]
            for value in unit_metadata["restored_component_calls"]],
        "entry_adapter_instructions": new_adapter,
        "entry_adapter_bpf_hex": adapter.hex(),
        "entry_adapter_sha256": source_component.sha256_bytes(adapter),
        "entry_adapter_arena_slot": arena_slot,
        "unit_arena_pointer_casts": count,
    })
    return bytes(program), lowered


def component_verifier_request_root(
        metadata: Mapping[str, Any], unit_metadata: Mapping[str, Any],
        source_to_units: Mapping[int, Sequence[int]]) -> dict[str, Any]:
    """Describe the independently loaded program on its own instruction axis.

    The aggregate metadata remains useful source evidence, but it cannot be the
    ``root`` of a request whose payload is one verifier unit: consumers would
    classify aggregate call sites against a much shorter program.  Keep only
    the unit's own layout and the aggregate call records whose instructions
    were restored into it, remapped to unit coordinates.
    """
    instructions = unit_metadata.get("instructions")
    if type(instructions) is not int or instructions <= 0:
        fail("component verifier request instruction count is invalid")
    layout = []
    for record in unit_metadata.get("component_layout", []):
        entry = record.get("unit_entry_instruction")
        extent = record.get("packed_instructions")
        identity = record.get("component_identity")
        if (not isinstance(identity, str) or type(entry) is not int or
                type(extent) is not int or entry < 0 or extent <= 0 or
                entry + extent > instructions):
            fail("component verifier request layout is invalid")
        layout.append({
            "component_identity": identity,
            "body_instruction": entry,
            "packed_instructions": extent,
        })
    if not layout:
        fail("component verifier request layout is empty")
    relocations = [
        {**record, "instruction": unit}
        for record in metadata.get("compiler_call_relocations", [])
        for unit in source_to_units.get(record.get("instruction"), ())
    ]
    if any(not 0 <= record["instruction"] < instructions
           for record in relocations):
        fail("component verifier request call relocation is outside the unit")
    return {
        "instructions": instructions,
        "component_identities": unit_metadata["component_identities"],
        "component_layout": layout,
        "compiler_call_relocations": relocations,
        "native_fallback": 0,
    }


def component_unit_bounded_memory_koperation(
        record: Mapping[str, Any] | None, source_to_unit: Mapping[int, int],
        compiler_call_relocations: Sequence[Mapping[str, Any]]) \
        -> dict[str, Any] | None:
    """Project the optional bounded-memory call into one independent unit."""
    if record is None:
        return None
    call = record.get("call_instruction")
    source = record.get("source_component_identity")
    if type(call) is not int or not isinstance(source, str):
        fail("bounded-memory KOperation metadata is malformed")
    if call not in source_to_unit:
        return None
    return {
        **record,
        "call_instruction": source_to_unit[call],
        "call_site_count": sum(
            relocation.get("instruction") in source_to_unit and
            relocation.get("target_component_identity") == source
            for relocation in compiler_call_relocations),
    }


def llvm_function_abi_profiles(
        paths: Sequence[pathlib.Path]) -> dict[str, dict[str, Any]]:
    """Read the verifier-visible scalar ABI from authenticated LLVM defs.

    Opaque pointers deliberately remain ineligible here: a global BPF
    prototype has to state a concrete accessible extent (or an arena tag),
    neither of which can be invented from ``ptr``.  Such boundaries keep the
    existing verifier projection until an LLVM sidecar supplies that contract.
    """
    name = r"[A-Za-z$._][A-Za-z0-9$._-]*"
    definition = re.compile(
        rf"^define\s+(?P<prefix>[^@\n]*)@(?P<name>{name})\((?P<args>[^)]*)\)")
    integer = re.compile(r"^i(?P<bits>[1-9][0-9]*)$")
    profiles: dict[str, dict[str, Any]] = {}
    for path in paths:
        source_identity = source_component.sha256_file(path)
        with path.open(encoding="utf-8") as source:
            for raw_line in source:
                line = raw_line.rstrip("\n")
                match = definition.match(line)
                if match is None:
                    continue
                function = match.group("name")
                if function in profiles:
                    fail("LLVM function ABI identity is ambiguous")
                prefix_tokens = match.group("prefix").split()
                return_token = next(
                    (token for token in reversed(prefix_tokens)
                     if token == "void" or token == "ptr" or
                     integer.match(token)), None)
                args = []
                eligible = return_token == "void" or bool(
                    return_token and integer.match(return_token))
                argument_text = match.group("args").strip()
                if argument_text:
                    for argument in argument_text.split(","):
                        token = argument.strip().split()[0]
                        bits = integer.match(token)
                        args.append({"kind": "integer" if bits else "pointer"
                                     if token == "ptr" else "unsupported",
                                     "bits": int(bits.group("bits")) if bits else None})
                        eligible = eligible and bits is not None
                profiles[function] = {
                    "function": function,
                    "returns_void": return_token == "void",
                    "return_bits": (int(integer.match(return_token).group("bits"))
                                    if return_token and integer.match(return_token)
                                    else None),
                    "arguments": args,
                    "global_scalar_abi_eligible": eligible and len(args) <= 5,
                    "source_artifact_sha256": source_identity,
                    "definition_line_sha256": source_component.sha256_bytes(
                        line.encode()),
                }
    return profiles


def program_btf(global_functions: Sequence[Mapping[str, Any]],
                subprogram_entries: Sequence[int] | None = None
                ) -> tuple[bytes, bytes]:
    """Build minimal BTF and func_info for scalar-only global subprograms."""
    strings = bytearray(b"\0")
    string_offsets: dict[str, int] = {"": 0}
    types = bytearray()
    type_count = 0

    def string_offset(value: str) -> int:
        if value not in string_offsets:
            string_offsets[value] = len(strings)
            strings.extend(value.encode() + b"\0")
        return string_offsets[value]

    def add_type(name: str, kind: int, vlen: int, size_type: int,
                 extra: bytes = b"") -> int:
        nonlocal type_count
        type_count += 1
        types.extend(struct.pack("<III", string_offset(name),
                                 kind << 24 | vlen, size_type))
        types.extend(extra)
        return type_count

    u64 = add_type("u64", BTF_KIND_INT, 0, 8,
                   struct.pack("<I", 64))
    globals_by_instruction = {value["instruction"]: value
                              for value in global_functions}
    if len(globals_by_instruction) != len(global_functions):
        fail("global BTF subprogram instruction is duplicated")
    entries = sorted(set(subprogram_entries or
                         ([0] + list(globals_by_instruction))))
    if not entries or entries[0] != 0:
        fail("BTF func_info lacks the main program entry")
    missing_globals = set(globals_by_instruction) - set(entries)
    if missing_globals:
        fail("global BTF subprogram is absent from func_info")
    records = []
    for index, instruction in enumerate(entries):
        value = globals_by_instruction.get(instruction)
        arguments = value["arguments"] if value is not None else []
        params = b"".join(struct.pack("<II", string_offset(f"arg{slot}"), u64)
                          for slot, _ in enumerate(arguments))
        proto = add_type("", BTF_KIND_FUNC_PROTO, len(arguments),
                         0 if value is not None and value["returns_void"]
                         else u64, params)
        linkage = BTF_FUNC_GLOBAL if value is not None else BTF_FUNC_STATIC
        func = add_type(f"ebpfos_{'global' if value is not None else 'static'}_{index}",
                        BTF_KIND_FUNC, linkage, proto)
        records.append((instruction, func))
    header = struct.pack("<HBBIIIII", BTF_MAGIC, 1, 0, 24, 0, len(types),
                         len(types), len(strings))
    func_info = b"".join(struct.pack("<II", *record) for record in records)
    return header + types + strings, func_info


def projected_global_btf_functions(
        component_ids: Iterable[str],
        scalar_abi_by_component: Mapping[str, Mapping[str, Any]],
        body_offsets: Mapping[str, int],
        subprogram_entries: set[int]) -> list[dict[str, Any]]:
    """Bind source-authenticated ABIs to final packed subprogram entries."""
    return [{
        **scalar_abi_by_component[identity],
        "component_identity": identity,
        "instruction": body_offsets[identity] // 8,
        "linkage": "BTF_FUNC_GLOBAL",
    } for identity in sorted(component_ids,
                             key=lambda value: body_offsets[value])
      if body_offsets[identity] // 8 in subprogram_entries]


def indirect_call_register(instruction: bytes) -> int:
    """Decode LLVM's old immediate and newer destination-register callx forms."""
    if len(instruction) != 8:
        fail("canonical indirect component call is malformed")
    opcode, registers, offset, immediate = struct.unpack("<BBhi", instruction)
    if (opcode != 0x8d or offset or registers > 9 or
            not 0 <= immediate <= 9 or (registers and immediate)):
        fail("canonical indirect component call is malformed")
    return registers or immediate


def load_ndjson(path: pathlib.Path) -> list[dict[str, Any]]:
    return [json.loads(line) for line in path.read_text(
        encoding="utf-8").splitlines() if line]


def authenticated_artifact(directory: pathlib.Path, manifest: Mapping[str, Any],
                           name: str) -> pathlib.Path:
    record = manifest.get("artifacts", {}).get(name)
    path = directory / name
    if (not isinstance(record, Mapping) or not path.is_file() or
            record.get("bytes") != path.stat().st_size or
            record.get("sha256") != source_component.sha256_file(path)):
        fail(f"upstream JIT input {name} is not authenticated")
    return path


def authenticated_pointer_provenance(
        directory: pathlib.Path, manifest: Mapping[str, Any],
        provided: pathlib.Path) -> pathlib.Path:
    authenticated = authenticated_artifact(
        directory, manifest, "llvm-pointer-provenance.json")
    try:
        resolved = provided.resolve(strict=True)
    except (FileNotFoundError, OSError):
        fail("provided LLVM pointer provenance is absent")
    if (not resolved.is_file() or
            resolved.stat().st_size != authenticated.stat().st_size or
            source_component.sha256_file(resolved) !=
            source_component.sha256_file(authenticated)):
        fail("provided LLVM pointer provenance differs from the load image")
    return authenticated


def canonical_functions(symbols: Sequence[Mapping[str, Any]]) -> tuple[
        list[dict[str, Any]], dict[str, dict[str, Any]]]:
    aliases: dict[tuple[int, int], list[dict[str, Any]]] = collections.defaultdict(list)
    for value in symbols:
        if (value.get("arena") == "successor-code" and
                value.get("symbol_type") == STT_FUNC and
                isinstance(value.get("arena_offset"), int) and
                isinstance(value.get("bytes"), int) and value["bytes"] > 0 and
                value.get("donor_resource") is False):
            aliases[(value["arena_offset"], value["bytes"])].append(dict(value))
    functions = []
    by_identity: dict[str, dict[str, Any]] = {}
    for (offset, size), values in aliases.items():
        values.sort(key=lambda value: (value.get("bind", 0) == 0,
                                       value.get("name", ""), value["id"]))
        representative = dict(values[0])
        representative["aliases"] = sorted(
            {value.get("name", "") for value in values if value.get("name")})
        representative["identities"] = sorted(value["id"] for value in values)
        functions.append(representative)
        for value in values:
            if value["id"] in by_identity:
                fail("canonical BPF function identity is duplicated")
            by_identity[value["id"]] = representative
    functions.sort(key=lambda value: (value["arena_offset"], value["bytes"],
                                      value["id"]))
    return functions, by_identity


def containing_function(functions: Sequence[Mapping[str, Any]], starts: Sequence[int],
                        place: int) -> Mapping[str, Any] | None:
    index = bisect.bisect_right(starts, place) - 1
    while index >= 0 and functions[index]["arena_offset"] == starts[index]:
        value = functions[index]
        if place < value["arena_offset"] + value["bytes"]:
            return value
        index -= 1
    return None


def root_function(functions: Sequence[Mapping[str, Any]], root: str) -> Mapping[str, Any]:
    matches = [value for value in functions
               if root == value["id"] or root in value.get("aliases", [])]
    if len(matches) != 1:
        fail(f"upstream JIT root {root} is not one canonical function")
    return matches[0]


def maximum_verifier_call_frames(program: bytes,
                                 subprogram_entries: Sequence[int],
                                 kfunc_instructions: set[int],
                                 global_entries: set[int] | None = None) -> int:
    if not program or len(program) & 7:
        fail("upstream verifier call graph is not aligned canonical BPF")
    instruction_count = len(program) // 8
    entries = sorted(set(subprogram_entries))
    if (not entries or entries[0] != 0 or
            any(not isinstance(entry, int) or
                not 0 <= entry < instruction_count for entry in entries)):
        fail("upstream verifier subprogram entries are invalid")
    entry_set = set(entries)
    edges: dict[int, set[int]] = collections.defaultdict(set)
    for instruction in range(instruction_count):
        opcode, registers, _, immediate = struct.unpack_from(
            "<BBhi", program, instruction * 8)
        if (opcode != BPF_CALL or registers >> 4 != BPF_PSEUDO_CALL or
                instruction in kfunc_instructions):
            continue
        target = instruction + 1 + immediate
        if target not in entry_set:
            fail("upstream verifier call target is not a subprogram entry")
        owner_index = bisect.bisect_right(entries, instruction) - 1
        if owner_index < 0:
            fail("upstream verifier call lacks an owning subprogram")
        edges[entries[owner_index]].add(target)

    visiting: set[int] = set()
    depths: dict[int, int] = {}

    globals_set = global_entries or set()

    def depth(entry: int) -> int:
        if entry in visiting:
            fail("upstream verifier call graph is recursive")
        if entry in depths:
            return depths[entry]
        visiting.add(entry)
        value = 1
        for target in edges[entry]:
            # Upstream resets its consecutive static-frame count at a global
            # subprogram boundary; mirror that frozen verifier ABI here.
            value = max(value, (1 if target in globals_set else 1 +
                                depth(target)))
        visiting.remove(entry)
        depths[entry] = value
        return value

    return max(depth(entry) for entry in entries)


def append_verifier_noreturn_stub(program: bytearray) -> int:
    if len(program) & 7:
        fail("verifier noreturn stub is not instruction aligned")
    place = len(program)
    program.extend(struct.pack("<BBhi", BPF_MOV64_IMM, 0, 0, 0))
    program.extend(struct.pack("<BBhi", BPF_EXIT, 0, 0, 0))
    return place


def append_verifier_void_return_stub(program: bytearray) -> int:
    if len(program) & 7:
        fail("verifier void-return stub is not instruction aligned")
    place = len(program)
    program.extend(struct.pack("<BBhi", BPF_MOV64_IMM, 0, 0, 0))
    program.extend(struct.pack("<BBhi", BPF_EXIT, 0, 0, 0))
    return place

def arena_pointer_load_casts(
        program: bytearray,
        scalar_arena_roots: frozenset[int] = frozenset()):
    """Find where slot-1/slot-2 arena pointer words must be cast before use.

    A slot-1 or slot-2 ``PSEUDO_MAP_VALUE`` load dereferences the successor
    runtime layout or its immutable-resource view through a
    ``BPF_MAP_TYPE_ARRAY`` map value (a legal ``PTR_TO_MAP_VALUE``). Every
    64-bit word loaded *through* such a layout, and every word loaded through
    an already-cast arena pointer, is a scalar user-space arena address (the
    runtime stores pointers as ``RUNTIME_LAYOUT_ARENA_USER_BASE + object
    offset``). Using such a word as a memory base is rejected with "invalid
    mem access 'scalar'" unless it is first turned into a ``PTR_TO_ARENA`` by
    ``BPF_ADDR_SPACE_CAST`` (verifier.c:15916-15923). This is recursive: the
    current-task word yields the task pointer, whose ``->cred`` field is
    itself such a word.

    Both pointer-word arenas are classified ``MPV``: the slot-1 runtime layout
    and the slot-2 immutable-resource view, whose words are the runtime mirror
    of the same arena user addresses (the packer's
    ``upstream-bounded-immutable-resource-relocation`` bindings set
    ``runtime_arena`` slot 1 for the slot-2 view). Slot 2 holds the word that
    reaches ``strcmp``'s second argument on the exec path, so a slot-2 load
    dereferenced without a cast is rejected; classifying it ``MPV`` records
    that cast. The other map-value slots (slot 3 pcpu allocation info, slot 4
    dynamic percpu arena) carry pcpu metadata that the canonical program only
    compares, never dereferences, and have no such binding.

    The scan is a forward dataflow pass that classifies registers as
    ``MAP_VALUE`` (a slot-1/slot-2 map value), ``ARENA`` (already cast) or
    ``WORD`` (an arena address held as a scalar, needing a cast before use as
    a base). A cast is inserted immediately BEFORE each such use and the
    register becomes ``ARENA`` from there on, so arithmetic, null comparisons
    and stores of the word itself stay scalar while the dereference is legal.
    Word registers spilled to and reloaded from the BPF stack keep their
    class. ``BPF_CALL`` clobbers r1-r5 and sets r0 from the callee's own R0 at
    its exit (verifier.c ``prepare_func_exit``); the R0 class of every
    in-program callee is therefore estimated to a fixpoint before the main
    pass, so a callee that returns a slot-1 map value keeps its register
    addressable at the call site. Returns ascending ``(instruction, register)``
    pairs: one ``ADDR_SPACE_CAST`` of that register must be inserted before
    that instruction.
    """
    total = len(program) // 8
    instructions = [struct.unpack_from("<BBhi", program, index * 8)
                    for index in range(total)]
    #   MPV   - a slot-1/slot-2 PSEUDO_MAP_VALUE base (the runtime layout
    #           image or its immutable-resource view, a legal
    #           PTR_TO_MAP_VALUE); 64-bit loads through it reach words
    #   ARENA - a base produced by ADDR_SPACE_CAST (PTR_TO_ARENA); 64-bit loads
    #           through it reach further words
    #   WORD  - an arena address held as a scalar. It must be cast to
    #           PTR_TO_ARENA before it is used as a memory base, otherwise the
    #           dereference is rejected with "invalid mem access 'scalar'".
    #   ZERO  - a register that is provably the literal 0.  Linux deliberately
    #           dereferences a null pointer here: ma_pivots() returns NULL for
    #           a maple_dense node (lib/maple_tree.c:582-583) and
    #           -fno-delete-null-pointer-checks (kernel/Makefile:925) keeps the
    #           pivots[0] load (lib/maple_tree.c:2032); the verifier rejects
    #           that base as "invalid mem access 'scalar'"
    #           (verifier.c:7189-7192).  Casting it is faithful: the pinned x86
    #           JIT (bpf_jit_comp.c insn_is_cast_user) returns exactly zero
    #           when the lower 32 bits are zero, so the dereference still
    #           faults on NULL exactly as native Linux does.  ZERO is the
    #           identity of pointer addition, so X + 0 keeps X's class.
    #
    # A WORD is cast lazily, immediately before the instruction that
    PLAIN, MPV, ARENA, WORD, MIXED, ZERO = 0, 1, 2, 3, 4, 5
    addressable = (MPV, ARENA, WORD, MIXED, ZERO)
    FRAME_UNKNOWN = 1 << 60
    STATE_LEN = 11
    # Stack facts carry a frame depth.  A pseudo-callee can legally receive a
    # pointer into its caller's frame, and Linux preserves the spilled pointer
    # type reached through that argument.
    EMPTY = (tuple([PLAIN] * STATE_LEN), (), ())
    RANKS = {PLAIN: 0, ZERO: 1, WORD: 2, MPV: 3, ARENA: 4, MIXED: 5}

    def merge_class(left: int, right: int) -> int:
        """Join address classes without hiding a verifier-visible mismatch.

        Linux records one pointer class for each memory instruction.  A load
        reached with two different addressable classes therefore needs an
        explicit address-space cast even though either class is independently
        dereferenceable.  Keep that fact as MIXED instead of selecting the
        stronger class and losing the required normalization.  ZERO joins with
        any other non-plain class to that class, and every non-plain class
        needs a cast at a dereference, so no join loses a required cast.
        """
        if left == right:
            return left
        if left == PLAIN:
            return right
        if right == PLAIN:
            return left
        if left == ZERO:
            return right
        if right == ZERO:
            return left
        return MIXED

    def successors(index: int) -> list[int]:
        code, ops, off, immediate = instructions[index]
        cls = code & 0x07
        if code == BPF_LDDW:
            return [index + 2]
        if code == BPF_EXIT:
            return []
        if code == 0x00:
            return [index + 1]
        if cls in (BPF_JMP, BPF_JMP32):
            if code == BPF_CALL:
                if not is_pseudo_call(index):
                    return [index + 1]
                return [index + 1, index + 1 + immediate]
            if code in (BPF_JA, BPF_JA32):
                if (code & 0x08) != 0:
                    return [index + 1]
                step = immediate if code == BPF_JA32 else off
                return [index + 1 + step]
            return [index + 1, index + 1 + off]
        # A body bounded by pseudo-call *targets* is a subprogram: when a
        # conditional jump leaves the region, Linux joins the region end with
        # the fall-through (verifier.c CFG check), so a callee's fallthrough
        # continues at the next body, never inside another body.
        step = 2 if code == BPF_LDDW else 1
        next_entry = bisect.bisect_right(entry_order, index)
        following = (entry_order[next_entry]
                     if next_entry < len(entry_order) else None)
        if following is not None and index + step >= following:
            return [index + step, following]
        return [index + step]

    def is_pseudo_call(index: int) -> bool:
        code, ops, off, immediate = instructions[index]
        return (code == BPF_CALL and ops >> 4 == BPF_PSEUDO_CALL
                and immediate != -1)

    def call_target(index: int) -> int | None:
        if not is_pseudo_call(index):
            return None
        return index + 1 + instructions[index][3]

    # Subprogram bodies are contiguous and begin at the pseudo-call *target*:
    # a body runs to the next greater target (or the program end). Call sites
    # are not boundaries - a call instruction usually sits inside the body of
    # the caller that contains it.
    call_sites = [index for index in range(total) if is_pseudo_call(index)]
    entry_order = sorted({0} | {call_target(index) for index in call_sites})
    entry_indexes = set(entry_order)

    def memory_base(index: int) -> int | None:
        code, ops, off, immediate = instructions[index]
        if code in (BPF_LDX_B, BPF_LDX_H, BPF_LDX_W, BPF_LDX_DW):
            return ops >> 4
        if code in (BPF_STX_B, BPF_STX_H, BPF_STX_W, BPF_STX_DW,
                    BPF_ST_MEM_W, BPF_ST_MEM_DW, 0x6a, 0x72):
            return ops & 0xf
        return None

    def bitwise_operand(index: int) -> int | None:
        # A pointer-class destination of BPF_AND/BPF_OR/BPF_XOR is rejected by
        # the verifier ("R%d bitwise operator %s on pointer prohibited",
        # verifier.c adjust_reg_min_max_vals) for every pointer type but
        # PTR_TO_ARENA, whose class admits any ALU op. Slot-1/slot-2 pointers
        # (MPV) reach such a mask as an offset_in_page() test; the cast widens
        # the operand's class so the mask the source computes stays executed.
        code, ops, _off, _immediate = instructions[index]
        if code & 0x07 not in (0x04, 0x07):
            return None
        if code & 0xf0 not in BPF_BITWISE_ALU_OPS:
            return None
        return ops & 0xf

    def subtract_destination(index: int) -> tuple[int, int] | None:
        # A ``dst -= src`` whose destination is a slot-1/slot-2 map value and
        # whose source is an arena address held as a scalar.  The verifier's
        # pointer arithmetic admits the source only when its minimum is
        # bounded (``check_reg_sane_offset_scalar`` rejects ``smin == S64_MIN``
        # with "math between map_value pointer and register with unbounded min
        # value is not allowed"), and a runtime arena offset read through the
        # layout has no provable bound.  Casting the *destination* turns it
        # into ``PTR_TO_ARENA``, whose class admits any ALU operation with no
        # bound check at all (``adjust_reg_min_max_vals``), and the pinned x86
        # JIT lowers the ``imm == 1`` cast to a 32-bit zero-extending self mov
        # (``fixups.c``), so the executed value is the source's own arithmetic.
        code, ops, _off, _immediate = instructions[index]
        if code != BPF_SUB64_REG:
            return None
        return ops & 0xf, ops >> 4


    def add_destination(index: int) -> tuple[int, int] | None:
        # A ``dst += src`` whose destination is a slot-1/slot-2 map value,
        # arena word, or mixed pointer held as such, and whose source is an
        # unbounded-min scalar.  The verifier's pointer arithmetic admits the
        # source only when its minimum is bounded (``check_reg_sane_offset_scalar``
        # rejects ``smin == S64_MIN`` with "math between map_value pointer and
        # register with unbounded min value is not allowed"); the packed
        # memcpy byte-copy loop hits exactly this on its counter add,
        # ``r0 = src(MPV); r0 += counter``, on the loop's second iteration.
        # The existing LDX-side cast sits *after* the add and so cannot
        # rescue it -- the add needs its own cast.  Casting the destination
        # before the add turns it into ``PTR_TO_ARENA``, whose class admits any
        # ALU operation with no bound check (``adjust_reg_min_max_vals``).  The
        # pinned x86 JIT leaves the ``imm == 1`` cast a no-op: the MOV falls
        # through to ``emit_movsx_reg(num_bits=1)``, which emits nothing, so
        # the executed value is the destination's own arithmetic.
        code, ops, _off, _immediate = instructions[index]
        if code != BPF_ADD64_REG:
            return None
        return ops & 0xf, ops >> 4

    def alu_pointer_source(index: int) -> tuple[int, int] | None:
        # A ``dst += src`` / ``dst -= src`` whose destination is an ordinary
        # scalar and whose source is a slot-1/slot-2 map value, arena word, or
        # mixed pointer.  The verifier's ``pointer op scalar`` / ``scalar op
        # pointer`` paths reduce to a bound check on the *scalar* operand
        # (``check_reg_sane_offset_scalar`` rejects ``smin == S64_MIN`` with
        # "math between map_value pointer and register with unbounded min
        # value is not allowed"), and a scalar reloaded through the stack
        # carries no provable minimum.  The destination's class cannot rescue
        # it: casting it would join two pointer classes, which the pinned
        # verifier rejects outright.  Instead the *source* is cast to
        # ``PTR_TO_ARENA`` before the ALU op; either operand being arena is
        # the early exit that admits any ALU with no bound check
        # (``adjust_reg_min_max_vals``, verifier.c:15774-15791).  The pinned
        # x86 JIT leaves the ``imm == 1`` self-cast a no-op
        # (``fixups.c`` ``emit_movsx_reg(num_bits=1)`` emits nothing), so the
        # executed value is the source's own address.
        code, ops, _off, _immediate = instructions[index]
        if code not in (BPF_ADD64_REG, BPF_SUB64_REG):
            return None
        return ops & 0xf, ops >> 4


    def shift_destination(index: int) -> int | None:
        # A pointer-class destination of BPF_LSH/BPF_RSH/BPF_ARSH is rejected
        # by the verifier (``adjust_ptr_min_max_vals`` ``default:``, EACCES,
        # "R%d pointer arithmetic with <<= operator prohibited") for every
        # pointer type but PTR_TO_ARENA, whose class admits any ALU op
        # (verifier.c:15774-15791).  The packed busybox-echo launcher strides
        # a slot-1/slot-2 map value (MPV) by a power of two as an arena
        # offset; the addr_space_cast widens the destination's class so the
        # shift stays executed.  MUL (class 0x20) is deliberately excluded:
        # an arbitrary pointer*scalar is not a valid arena offset, whereas a
        # power-of-two shift is.  The ``code & 0x07 in (0x04, 0x07)`` guard
        # keeps ordinary stores (BPF_ST_W=0x62, BPF_ST_DW=0x7c) out of the
        # shift op-field match.
        code, ops, _off, _immediate = instructions[index]
        if code & 0x07 not in (0x04, 0x07):
            return None
        if code & 0xf0 not in BPF_SHIFT_ALU_OPS:
            return None
        return ops & 0xf


    def transfer(index: int, state):
        code, ops, off, immediate = instructions[index]
        destination = ops & 0xf
        source = ops >> 4
        cls = code & 0x07
        # Control flow, exits, and the second half of LDDW do not mutate any
        # register, spill, or frame fact. Preserve the state object itself.
        if code in (0x00, BPF_EXIT) or (
                cls in (BPF_JMP, BPF_JMP32) and code != BPF_CALL):
            return state
        registers = list(state[0])
        slots = dict(state[1])
        frames = dict(state[2])
        if code == BPF_LDDW:
            registers[destination] = (
                WORD if index in scalar_arena_roots else
                MPV if source == BPF_PSEUDO_MAP_VALUE and immediate in (1, 2)
                else PLAIN)
            frames.pop(destination, None)
        elif code == 0x00:
            pass
        elif code in (BPF_LDX_B, BPF_LDX_H, BPF_LDX_W, BPF_LDX_DW):
            frame = ((0, 0) if source == BPF_REG_FP else frames.get(source))
            if frame is not None:
                exact = (frame[0], (FRAME_UNKNOWN if frame[1] == FRAME_UNKNOWN
                                    else frame[1] + off))
                base = slots.get(
                    exact, slots.get((frame[0], FRAME_UNKNOWN), PLAIN))
            else:
                base = registers[source]
            # A 64-bit or 32-bit load of a stored pointer word yields the
            # value the addr_space_cast rebuilds into a user-arena address:
            # the pinned x86 JIT (bpf_jit_comp.c insn_is_cast_user) emits
            # user_vm_start | lower32, zeroing on null, so both widths read
            # the arena offset. Byte/half loads truncate further than the
            # offset and must stay plain.
            registers[destination] = (
                WORD if code in (BPF_LDX_DW, BPF_LDX_W)
                and base in addressable else PLAIN)
            frames.pop(destination, None)
        elif code in (BPF_STX_B, BPF_STX_H, BPF_STX_W, BPF_STX_DW):
            frame = ((0, 0) if destination == BPF_REG_FP
                     else frames.get(destination))
            if frame is not None:
                slot_offset = (FRAME_UNKNOWN if frame[1] == FRAME_UNKNOWN
                               else frame[1] + off)
                key = (frame[0], slot_offset)
                previous = slots.get(key, PLAIN)
                slots[key] = merge_class(previous, registers[source])
        elif code in (BPF_ST_MEM_W, BPF_ST_MEM_DW, 0x6a, 0x72):
            pass
        elif code == BPF_CALL:
            # r1-r5 are clobbered; r0 carries the callee's own exit R0. A
            # branch target or an unknown/kfunc call can return anything, so
            # only an estimated in-program pseudo-call keeps a class.
            for register in range(1, 6):
                registers[register] = PLAIN
                frames.pop(register, None)
            target = call_target(index)
            registers[0] = (callee_returns.get(index, PLAIN)
                            if target is not None else PLAIN)
        elif code == BPF_MOV64_IMM and source == BPF_PSEUDO_KOP_SIDECAR:
            # Metadata for the following KOperation call is not a register
            # write, even when its escaped payload uses R10 as the marker.
            pass
        elif cls in (0x04, 0x07):
            if code == BPF_MOV64_REG:
                existing_cast = (destination == source and off == 1
                                 and immediate == 1)
                registers[destination] = (
                    ARENA if existing_cast else
                    PLAIN if source == BPF_REG_FP else registers[source])
                if existing_cast:
                    frames.pop(destination, None)
                elif source == BPF_REG_FP:
                    frames[destination] = (0, 0)
                elif source in frames:
                    frames[destination] = frames[source]
                else:
                    frames.pop(destination, None)
            elif code in (BPF_MOV64_IMM, BPF_MOV32_IMM):
                # A literal zero is how the C front end writes the null
                # pointer Linux still dereferences (see ZERO above).
                registers[destination] = ZERO if immediate == 0 else PLAIN
                frames.pop(destination, None)
            elif (code & 0xf0) in (0x00, 0x10, 0x40, 0x50, 0xa0):
                # ADD/SUB/OR/AND/XOR preserve the address meaning of their
                # inputs, so propagate the strongest operand class (implicit).
                # A provable literal zero is the identity of that arithmetic,
                # so it must not promote the result: "scalar + 0" and
                # "frame-pointer + 0" stay scalars.  Without this, the ADD
                # below would turn the caller-frame pointer in
                # test_dynamic_callee_store_marks_caller_frame_pointer_word
                # into a WORD, and the cast inserted for it would truncate the
                # stack frame pointer to 32 bits.
                operands = (registers[source], registers[destination])
                best = PLAIN
                for candidate in operands:
                    if candidate == MIXED:
                        best = MIXED
                    elif candidate in (MPV, ARENA) and best != MIXED:
                        best = candidate
                    elif candidate == WORD and best == PLAIN:
                        best = WORD
                if code & 0x08:
                    zero_result = operands[0] == ZERO and operands[1] == ZERO
                else:
                    zero_result = immediate == 0 and operands[1] == ZERO
                registers[destination] = ZERO if zero_result else best
                if destination in frames:
                    if not (code & 0x08) and (code & 0xf0) in (0x00, 0x10):
                        depth, displacement = frames[destination]
                        delta = (immediate if (code & 0xf0) == 0x00
                                 else -immediate)
                        frames[destination] = (
                            depth,
                            FRAME_UNKNOWN if displacement == FRAME_UNKNOWN
                            else displacement + delta)
                    elif ((code & 0xf0) == 0x00 and code & 0x08 and
                          source not in frames):
                        # A verifier-refined scalar index preserves the stack
                        # frame but not one statically exact displacement.
                        # Stores through it feed the frame wildcard slot; a
                        # later load inherits that class only if it is used as
                        # a memory base and therefore needs normalization.
                        depth, _ = frames[destination]
                        frames[destination] = (depth, FRAME_UNKNOWN)
                    else:
                        frames.pop(destination, None)
            else:
                registers[destination] = PLAIN
                frames.pop(destination, None)
        return (tuple(registers), tuple(sorted(slots.items())),
                tuple(sorted(frames.items())))

    def merge(left, right):
        # Retain mixed pointer classes: Linux requires a single pointer class
        # at each memory instruction, so choosing either side would suppress
        # an address-space cast required at the eventual dereference.
        registers = tuple(merge_class(a, b)
                          for a, b in zip(left[0], right[0]))
        slots = {}
        right_slots = dict(right[1])
        for offset, value in dict(left[1]).items():
            other = right_slots.get(offset, PLAIN)
            slots[offset] = merge_class(value, other)
        for offset, value in right_slots.items():
            if offset not in slots:
                slots[offset] = value
        left_frames = dict(left[2])
        right_frames = dict(right[2])
        frames = {register: pointer for register, pointer in left_frames.items()
                  if right_frames.get(register, pointer) == pointer}
        for register, pointer in right_frames.items():
            if register not in left_frames:
                frames[register] = pointer
        return (registers, tuple(sorted(slots.items())),
                tuple(sorted(frames.items())))

    def run(entries: list[int]) -> tuple[list[Any], list[tuple[int, int]]]:
        # Forward propagation from every body entry. Callee bodies are seeded
        # with plain arguments: a stronger argument class only makes the
        # callee's own loads stronger, so this is a conservative seed. A cast
        # site is recorded while the *owning* state is being transferred, so a
        # site is never reported from a state the transfer did not observe.
        incoming: list[Any] = [None] * total
        # A conflict is unknown, not a fact that a later single edge may
        # reintroduce. Keep it per program point so loops converge.
        frame_conflicts: dict[int, set[int]] = collections.defaultdict(set)
        found: list[tuple[int, int]] = []
        seen: set[tuple[int, int]] = set()
        worklist: list[int] = []
        for entry in entries:
            if 0 <= entry < total and incoming[entry] is None:
                incoming[entry] = EMPTY
                worklist.append(entry)
        while worklist:
            index = worklist.pop()
            state = incoming[index]
            if state is None:
                continue
            register = memory_base(index)
            if register is not None and register != BPF_REG_FP:
                frame = ((0, 0) if register == BPF_REG_FP
                         else dict(state[2]).get(register))
                # A symbolic frame pointer is already a verifier-valid memory
                # base.  Its addressed slot class describes the loaded value,
                # not the base itself, and is consumed by transfer().
                base = PLAIN if frame is not None else state[0][register]
                if base in (WORD, MIXED, ZERO) and (index, register) not in seen:
                    seen.add((index, register))
                    found.append((index, register))
            masked = bitwise_operand(index)
            if (masked is not None and state[0][masked] in (MPV, MIXED)
                    and (index, masked) not in seen):
                seen.add((index, masked))
                found.append((index, masked))
            subtracted = subtract_destination(index)
            if (subtracted is not None and state[0][subtracted[0]] == MPV
                    and state[0][subtracted[1]] in (WORD, MIXED)
                    and (index, subtracted[0]) not in seen):
                seen.add((index, subtracted[0]))
                found.append((index, subtracted[0]))
            added = add_destination(index)
            if (added is not None and state[0][added[0]] in (MPV, WORD, MIXED)
                    and (index, added[0]) not in seen):
                seen.add((index, added[0]))
                found.append((index, added[0]))
            source_cast = alu_pointer_source(index)
            if (source_cast is not None
                    and state[0][source_cast[0]] in (PLAIN, WORD)
                    and state[0][source_cast[1]] in (MPV, MIXED)
                    and (index, source_cast[1]) not in seen):
                seen.add((index, source_cast[1]))
                found.append((index, source_cast[1]))
            shifted = shift_destination(index)
            if (shifted is not None and state[0][shifted] in (MPV, MIXED)
                    and (index, shifted) not in seen):
                seen.add((index, shifted))
                found.append((index, shifted))
            outgoing = transfer(index, state)
            # A pseudo-call edge hands the callee the caller's live registers
            # as its arguments and a fresh stack frame (verifier.c
            # check_func_call copies r1-r5 and the callee-saved r6-r9 into the
            # callee entry state, whose fp-relative slots are its own). The
            # fallthrough state is the one that must have r1-r5 clobbered, so
            # sending it to the callee too would erase the slot-1 map value
            # that seeds the callee's arena pointer walk.
            call_edge = call_target(index)
            for target in successors(index):
                if not 0 <= target < total:
                    continue
                if target == call_edge:
                    edge = (
                        state[0],
                        tuple(sorted(((depth + 1, offset), value)
                                     for (depth, offset), value
                                     in dict(state[1]).items()
                                     if depth + 1 < UPSTREAM_MAX_CALL_FRAMES)),
                        tuple(sorted((register, (depth + 1, offset))
                                     for register, (depth, offset)
                                     in dict(state[2]).items()
                                     if depth + 1 < UPSTREAM_MAX_CALL_FRAMES)))
                else:
                    edge = outgoing
                if incoming[target] is None:
                    incoming[target] = edge
                    worklist.append(target)
                    continue
                left_frames = dict(incoming[target][2])
                right_frames = dict(edge[2])
                blocked = frame_conflicts[target]
                blocked.update(
                    register for register in left_frames.keys() & right_frames.keys()
                    if left_frames[register] != right_frames[register])
                merged = merge(incoming[target], edge)
                if blocked:
                    merged = (merged[0], merged[1], tuple(
                        (register, pointer) for register, pointer in merged[2]
                        if register not in blocked))
                if merged != incoming[target]:
                    incoming[target] = merged
                    worklist.append(target)
        return incoming, found

    # Estimate the R0 class each pseudo-call returns (verifier.c
    # prepare_func_exit copies the callee's R0 to the caller) to a fixpoint.
    # transfer reads the estimate, so this must converge before the main pass.
    # The estimate is per call site: a callee inherits callee-saved registers
    # from whichever caller reaches it, so different call sites can see
    # different exit classes.
    callee_returns: dict[int, int] = {index: PLAIN for index in call_sites}
    callers_by_target: dict[int, list[int]] = collections.defaultdict(list)
    for index in call_sites:
        callers_by_target[call_target(index)].append(index)
    exit_instructions = [
        index for index, instruction in enumerate(instructions)
        if instruction[0] == BPF_EXIT]

    # A return estimate can change only when a pseudo-call reached by that
    # entry changes its own return estimate. Keep the actual reached call sites
    # from each run so unchanged entries need not be reanalyzed every round.
    return_cache: dict[int, tuple[int, tuple[int, ...], int]] = {}
    call_revision: dict[int, int] = {index: 0 for index in call_sites}
    revision = 0

    for _ in range(len(call_sites) + 1):
        changed = False
        for entry in entry_order:
            callers = callers_by_target.get(entry, ())
            if not callers:
                continue
            cached = return_cache.get(entry)
            if cached is not None and not any(
                    call_revision[site] > cached[2] for site in cached[1]):
                exit_class = cached[0]
            else:
                callee_incoming, _ = run([entry])
                exit_class = PLAIN
                for index in exit_instructions:
                    state = callee_incoming[index]
                    if state is None:
                        continue
                    exit_class = max(exit_class, state[0][0], key=RANKS.__getitem__)
                reached_calls = tuple(
                    site for site in call_sites if callee_incoming[site] is not None)
                return_cache[entry] = (exit_class, reached_calls, revision)
            for caller in callers:
                if callee_returns[caller] != exit_class:
                    callee_returns[caller] = exit_class
                    revision += 1
                    call_revision[caller] = revision
                    changed = True
        if not changed:
            break

    _, casts = run(entry_order)

    def returned_state(callee_state, caller_state):
        """Apply a callee's writes through caller-frame pointers on return."""
        registers = list(caller_state[0])
        registers[0] = callee_state[0][0]
        for register in range(1, 6):
            registers[register] = PLAIN
        slots = dict(caller_state[1])
        for (depth, offset), value in dict(callee_state[1]).items():
            if depth:
                slots[(depth - 1, offset)] = value
        return (tuple(registers), tuple(sorted(slots.items())),
                caller_state[2])

    # The context-insensitive pass above is enough for register returns and
    # direct spills.  A source aggregate out-parameter is different: a callee
    # may write pointer words through a pointer into an ancestor BPF frame, and
    # the caller reloads them after return.  Follow real pseudo-call/return
    # edges once, retaining the existing verifier frame limit, so those writes
    # reach the caller without assigning pointer meaning from a symbol name or
    # numeric value.  Classes still originate only at authenticated arena/map
    # roots and are transported by the actual load/store instructions.
    contextual_incoming = {(0, ()): EMPTY}
    contextual_worklist = [(0, ())]
    saved_callers = {}
    contextual_found = set(casts)
    while contextual_worklist:
        index, context = contextual_worklist.pop()
        state = contextual_incoming[(index, context)]
        register = memory_base(index)
        if register is not None and register != BPF_REG_FP:
            frame = dict(state[2]).get(register)
            base = PLAIN if frame is not None else state[0][register]
            if base in (WORD, MIXED, ZERO):
                contextual_found.add((index, register))
        masked = bitwise_operand(index)
        if masked is not None and state[0][masked] in (MPV, MIXED):
            contextual_found.add((index, masked))
        subtracted = subtract_destination(index)
        if (subtracted is not None and state[0][subtracted[0]] == MPV
                and state[0][subtracted[1]] in (WORD, MIXED)):
            contextual_found.add((index, subtracted[0]))
        added = add_destination(index)
        if (added is not None and state[0][added[0]] in (MPV, WORD, MIXED)):
            contextual_found.add((index, added[0]))
        source_cast = alu_pointer_source(index)
        if (source_cast is not None
                and state[0][source_cast[0]] in (PLAIN, WORD)
                and state[0][source_cast[1]] in (MPV, MIXED)):
            contextual_found.add((index, source_cast[1]))
        shifted = shift_destination(index)
        if shifted is not None and state[0][shifted] in (MPV, MIXED):
            contextual_found.add((index, shifted))

        if instructions[index][0] == BPF_EXIT and context:
            call_site = context[-1]
            caller_key = (call_site, context[:-1])
            caller_state = saved_callers.get(caller_key)
            if caller_state is None:
                continue
            edges = [(call_site + 1, context[:-1],
                      returned_state(state, caller_state))]
        else:
            call_edge = call_target(index)
            if call_edge is not None and len(context) + 1 < UPSTREAM_MAX_CALL_FRAMES:
                caller_key = (index, context)
                previous = saved_callers.get(caller_key)
                saved_callers[caller_key] = (state if previous is None
                                              else merge(previous, state))
                callee_state = (
                    state[0],
                    tuple(sorted(((depth + 1, offset), value)
                                 for (depth, offset), value
                                 in dict(state[1]).items()
                                 if depth + 1 < UPSTREAM_MAX_CALL_FRAMES)),
                    tuple(sorted((reg, (depth + 1, offset))
                                 for reg, (depth, offset)
                                 in dict(state[2]).items()
                                 if depth + 1 < UPSTREAM_MAX_CALL_FRAMES)))
                edges = [(call_edge, context + (index,), callee_state)]
            else:
                outgoing = transfer(index, state)
                edges = [(target, context, outgoing)
                         for target in successors(index)
                         if 0 <= target < total]

        for target, target_context, edge in edges:
            key = (target, target_context)
            previous = contextual_incoming.get(key)
            merged = edge if previous is None else merge(previous, edge)
            if merged != previous:
                contextual_incoming[key] = merged
                contextual_worklist.append(key)
    return sorted(contextual_found)


def dedupe_arena_pointer_casts(
        program: bytearray,
        casts: Sequence[tuple[int, int]]) -> list[tuple[int, int]]:
    """Drop a cast the previous one already made redundant.

    ``arena_pointer_load_casts`` reports one site per dereference, and its
    contract says the register "becomes ARENA from there on". The scan cannot
    model that -- it runs on a program with no casts yet -- so a register
    dereferenced N times in a row is reported N times and the lowering emits
    N casts. The byte-copy components pay 32 of them per iteration, which the
    verifier then walks on every explored state.

    A later cast is redundant when the earlier one provably still holds: same
    register, no branch target in between (so no path reaches the second use
    without the first cast) and no write to that register in between. An
    ``ADDR_SPACE_CAST`` result stays ``PTR_TO_ARENA`` through the pointer
    arithmetic the verifier allows on it (verifier.c:15710), so the surviving
    cast covers the rest of the run. Anything unproved keeps its own cast, so
    this only removes instructions that change no register class.
    """
    total = len(program) // 8
    instructions = [struct.unpack_from("<BBhi", program, index * 8)
                    for index in range(total)]
    targets: set[int] = {0}
    index = 0
    while index < total:
        opcode, _registers, offset, immediate = instructions[index]
        if opcode == BPF_LDDW:
            index += 2
            continue
        if (opcode & 0x07 in (5, 6) and
                opcode not in (BPF_CALL, 0x8d, BPF_EXIT)):
            targets.add(index + 1 + (immediate if opcode == BPF_JA32
                                     else offset))
        index += 1

    def writes(position: int, register: int) -> bool:
        opcode, registers, _offset, _immediate = instructions[position]
        if opcode in (BPF_CALL, 0x8d):
            return register <= 5
        if opcode & 0x07 in (2, 3, 5, 6):        # stores and jumps
            return False
        return registers & 15 == register

    kept: list[tuple[int, int]] = []
    previous: dict[int, int] = {}
    for position, register in sorted(casts):
        earlier = previous.get(register)
        redundant = earlier is not None and not any(
            step in targets for step in range(earlier + 1, position + 1)
        ) and not any(writes(step, register)
                      for step in range(earlier, position))
        if not redundant:
            kept.append((position, register))
            previous[register] = position
    return kept


def arena_pointer_word_scalarizations(
        program: bytearray,
        casts: Sequence[tuple[int, int]]) -> set[tuple[int, int]]:
    """Casts whose masked word must be scalarized before a narrow store.

    ``arena_pointer_load_casts`` casts the operand of a bitwise ALU op so a
    pointer-class mask stays legal. The verifier keeps ``PTR_TO_ARENA`` as the
    result of arithmetic on an arena operand (``verifier.c``
    ``adjust_reg_min_max_vals``), so a following 8/16/32-bit stack spill of
    that register is rejected by ``check_stack_write_fixed_off`` ("invalid
    size of register spill"): only a full 8-byte spill may carry a pointer
    word. The tier's own arithmetic produces such words the legal way -- a
    32-bit ``BPF_MOV`` from an arena register is a scalar (``verifier.c``
    ``check_alu_op``: ``mark_reg_unknown`` then ``zext_32_to_64``) and can be
    masked and spilled freely -- so the cast stays and a 32-bit scalarizing
    move of the masked register follows it.

    The site is proved safe from the instruction stream alone: after the mask
    the register reaches exactly one narrow stack store and is then dead until
    it is written again. Anything else -- an intervening write, a pointer use
    after the store, or any control flow the scan cannot walk -- keeps the
    cast alone, so this only ever removes a pointer class from a word that is
    stored as a word.
    """
    total = len(program) // 8
    instructions = [struct.unpack_from("<BBhi", program, index * 8)
                    for index in range(total)]
    sites: set[tuple[int, int]] = set()
    for position, register in casts:
        if 1 <= position < total:
            opcode, registers, _offset, _immediate = instructions[position]
            if (opcode & 0x07 in (0x04, 0x07) and
                    opcode & 0xf0 in BPF_BITWISE_ALU_OPS and
                    registers & 0xf == register):
                if _masked_word_stored(instructions, total, position, register):
                    sites.add((position, register))
    return sites


def _masked_word_stored(instructions, total: int, position: int,
                        register: int) -> bool:
    """True when ``register`` is masked, stored to one narrow frame slot, dead.

    The masked word is the register's live value until its first read, so a
    mask the program recomputes after that read reaches a different slot.  A
    call reads r1-r5 as scalar arguments; any later write, or a second narrow
    store, ends the proof.
    """
    index = position + 1
    stored = False
    while index < total:
        opcode, registers, _offset, _immediate = instructions[index]
        if opcode == BPF_LDDW:
            index += 2
            continue
        if opcode in (BPF_CALL, 0x8d):
            if register <= 5:                    # a call reads r1-r5, then clobbers them
                return stored
            index += 1
            continue
        if opcode & 0x07 in (BPF_JMP, BPF_JMP32):    # jumps and exit
            return False
        if opcode & 0x07 == 3:                   # STX: base=registers&0xf, src=registers>>4
            if registers >> 4 == register:
                if (registers & 0xf != BPF_REG_FP or
                        opcode not in BPF_NARROW_STORES):
                    return False                 # not the proved narrow frame slot
                stored = True
            index += 1
            continue
        if opcode & 0x07 == 4:                   # ALU: dst=registers&0xf, src=registers>>4
            if opcode & 0xf0 == 0xb0 and registers >> 4 == register:
                return False                     # a move reads it as source
            if registers & 0xf != register:
                index += 1
                continue
            if opcode & 0xf0 == 0xb0 and registers >> 4 == register:
                index += 1                       # a self-move keeps the value
                continue
            return stored                        # any other write ends the value
        index += 1
    return False


def apply_arena_pointer_lowering(
        program: bytearray, arena_slot: int,
        casts: Sequence[tuple[int, int]] | None = None,
        bind_arena: bool = True,
        word_scalarizations: Sequence[tuple[int, int]] | None = None
        ) -> tuple[int, list[int], list[int]]:
    """Bind the address-space-cast arena and lower every pointer-word deref.

    Three kinds of instruction are inserted, and the relative displacements of
    every jump and pseudo call are recomputed so each keeps its original
    target:

    * unless the entry adapter already binds it, one reachable ``LDDW r0 =
      PSEUDO_MAP_FD(arena_slot)`` binder at the head. The verifier attaches
      the arena only when the map is loaded (``verifier.c`` ``check_map_prog_compatibility``
      requires it), and ``BPF_ADDR_SPACE_CAST`` is rejected without it
      ("addr_space_cast insn can only be used in a program that has an
      associated arena"). The binder must be reachable because unreachable
      instructions are rejected (``kernel/kernel/bpf/cfg.c:632``); the existing
      entry instruction overwrites ``r0`` immediately afterwards.
    * one ``BPF_ALU64|BPF_MOV|BPF_X r<dst> <- r<dst>`` with ``off =
      BPF_ADDR_SPACE_CAST`` and ``imm = 1`` immediately after each slot-1 or
      slot-2 pointer-word self-load, which turns the loaded scalar user-arena
      into a ``PTR_TO_ARENA`` so the following field access is legal
      (probe-validated: tests/arena-pointer-storage/probe_cast_from_mapvalue.c
      mode 0 loads, mode 2 reproduces "invalid mem access 'scalar'").
    * for each site in ``word_scalarizations``, one 32-bit ``BPF_ALU|BPF_MOV|BPF_X
      w<dst> <- w<dst>`` after the masked bitwise op, which turns its
      ``PTR_TO_ARENA`` result into the ``SCALAR_VALUE`` a narrow stack spill
      requires (``check_stack_write_fixed_off``). A 32-bit move from an arena
      source is itself a scalar (``check_alu_op`` marks it unknown and zero
      extends it), so the word reaches the store as the program's own
      arithmetic computed it.

    Returns ``(cast_count, old_to_new, landing)``. ``old_to_new`` maps every
    original instruction to that instruction's final index, while ``landing``
    maps it to the first inserted instruction that a branch or pseudo-call
    targeting it must execute.
    """
    total = len(program) // 8
    casts = arena_pointer_load_casts(program) if casts is None else list(casts)
    if not casts:
        return 0, [], []
    if any(not 1 <= index < total for index, _register in casts):
        fail("arena pointer cast insertion index is outside the program")
    sites = {} if word_scalarizations is None else dict(word_scalarizations)
    if not set(sites) <= {index for index, _register in casts}:
        fail("arena pointer word scalarization is not an arena pointer cast")
    instructions = [struct.unpack_from("<BBhi", program, index * 8)
                    for index in range(total)]
    insertions: dict[int, list[tuple[int, int, int, int]]] = {}
    if bind_arena:
        insertions[0] = [
            (BPF_LDDW, (BPF_PSEUDO_MAP_FD << 4) | BPF_REG_0, 0, arena_slot),
            (0, 0, 0, 0)]
    for index, destination in casts:
        if not 0 <= destination <= 10:
            fail("arena pointer cast register is not a general register")
        insertions.setdefault(index, []).append(
            (BPF_MOV64_REG, (destination << 4) | destination,
             BPF_ADDR_SPACE_CAST, 1))
    appended: dict[int, tuple[int, int, int, int]] = {
        index: (BPF_MOV32_REG, (register << 4) | register, 0, 0)
        for index, register in sites.items()}

    rebuilt: list[tuple[int, int, int, int]] = []
    old_to_new = [0] * total
    landing = [0] * total
    # A word scalarization is appended after its own mask, so a branch that
    # targets any instruction still lands on that instruction unchanged.
    for old in range(total):
        if insertions.get(old):
            # A branch targeting this instruction must execute the inserted
            # cast first, so its landing index is the first inserted value.
            landing[old] = len(rebuilt)
        for value in insertions.get(old, ()):
            rebuilt.append(value)
        old_to_new[old] = len(rebuilt)
        if not insertions.get(old):
            landing[old] = len(rebuilt)
        rebuilt.append(instructions[old])
        if old in appended:
            rebuilt.append(appended[old])

    for old in range(total):
        code, registers, off, immediate = instructions[old]
        cls = code & 0x07
        if code == BPF_CALL:
            if registers >> 4 != BPF_PSEUDO_CALL or immediate == -1:
                continue
            index, local = 3, immediate
        elif cls in (BPF_JMP, BPF_JMP32) and code != BPF_EXIT:
            if code in (BPF_JA, BPF_JA32) and (code & 0x08) != 0:
                continue  # BPF_JA|BPF_X computed goto has no static target
            if code == BPF_JA32:
                index, local = 3, immediate
            else:
                index, local = 2, off
        else:
            continue
        target = old + 1 + local
        if not 0 <= target < total:
            fail("arena pointer lowering found an out-of-range jump target")
        replaced = list(rebuilt[old_to_new[old]])
        replaced[index] = landing[target] - old_to_new[old] - 1
        if index == 2 and not -1 << 15 <= replaced[2] < 1 << 15:
            fail("arena pointer lowering overflowed a jump displacement")
        if index == 3 and not -1 << 31 <= replaced[3] < 1 << 31:
            fail("arena pointer lowering overflowed a jump displacement")
        rebuilt[old_to_new[old]] = tuple(replaced)

    program[:] = b"".join(struct.pack("<BBhi", *value) for value in rebuilt)
    return len(casts), old_to_new, landing


# Recorded instruction indices that address the packed program and therefore
# move when the arena lowering inserts instructions. Every other recorded
# index is either a source/canonical index, a byte offset (`*_place`), or a
# count, and must NOT be shifted. ``canonical_backedge_instruction`` and
# ``canonical_loop_header_instruction`` are packed despite their name: they are
# computed as ``component_start // 8 + <local index>``.
_PACKED_INDEX_FIELDS = frozenset({
    "instruction", "entry_instruction", "body_instruction",
    "packed_instruction", "stub_instruction", "call_instruction",
    "component_body_instruction", "sidecar_instruction",
    "native_backedge_instruction", "native_backedge_target_instruction",
    "terminal_bridge_instruction", "terminal_sidecar_instruction",
    "terminal_call_instruction", "terminal_native_backedge_instruction",
    "terminal_native_backedge_target_instruction",
    "canonical_backedge_instruction", "canonical_loop_header_instruction",
    "verifier_termination_stub_instruction",
})
_PACKED_INDEX_LISTS = frozenset({
    "call_instructions", "backedge_instructions",
    "counter_increment_instructions", "btf_subprogram_instructions",
    "compiler_barrier_kop_instruction_indices",
})


def remap_arena_pointer_indexes(
        metadata: Mapping[str, Any], old_to_new: Sequence[int]) -> int:
    """Advance every packed-program instruction index after the lowering.

    ``old_to_new`` maps an original 0-based instruction index to its final one.
    Only the fields named in ``_PACKED_INDEX_FIELDS``/``_PACKED_INDEX_LISTS``
    are touched, so source/canonical indices, byte offsets and counts keep
    their meaning. A field outside the program extent fails closed rather than
    silently recording a wrong binding. Returns the number of values changed.
    """
    if not old_to_new:
        return 0
    limit = len(old_to_new)
    changed = 0

    def advance(value: Any, label: str) -> Any:
        nonlocal changed
        if not isinstance(value, int) or isinstance(value, bool):
            return value
        if not 0 <= value < limit:
            fail(f"recorded instruction index {label} escapes the program")
        changed += 1
        return old_to_new[value]

    # ``metadata`` shares record objects between keys (for example a relocation
    # record can be reachable from two top-level lists), so every container is
    # advanced at most once: a record advanced twice would be encoded past the
    # end of the program.
    visited: set[int] = set()

    def visit(node: Any) -> None:
        if isinstance(node, (Mapping, list, tuple)):
            identity = id(node)
            if identity in visited:
                return
            visited.add(identity)
        if isinstance(node, Mapping):
            for key, value in node.items():
                if isinstance(value, list):
                    if key in _PACKED_INDEX_LISTS:
                        for position, item in enumerate(value):
                            if (isinstance(item, int) and
                                    not isinstance(item, bool)):
                                # func_info record zero describes the whole
                                # program and must stay at instruction zero
                                # when a reachable arena binder is prepended.
                                if (key == "btf_subprogram_instructions" and
                                        position == 0 and item == 0):
                                    continue
                                value[position] = advance(
                                    item, f"{key}[{position}]")
                            else:
                                visit(item)
                    else:
                        visit(value)
                elif isinstance(value, (Mapping, tuple)):
                    visit(value)
                elif key in _PACKED_INDEX_FIELDS:
                    node[key] = advance(value, key)
        elif isinstance(node, (list, tuple)):
            for item in node:
                visit(item)

    visit(metadata)
    return changed


def bind_verifier_void_return_stub(
        program: bytearray, place: int, stub: int,
        component_start: int, component_end: int) -> int:
    if (place & 7 or stub & 7 or component_start & 7 or component_end & 7 or
            not 0 <= component_start <= place < stub or
            stub + 16 > component_end or component_end > len(program) or
            place + 8 > component_end):
        fail("verifier void-return stub escapes its component")
    opcode, registers, offset, immediate = struct.unpack_from(
        "<BBhi", program, place)
    if (opcode != BPF_EXIT or registers or offset or immediate):
        fail("verifier void-return source exit is not canonical")
    displacement = (stub - place) // 8 - 1
    if not 0 <= displacement < 1 << 15:
        fail("verifier void-return stub exceeds BPF jump range")
    struct.pack_into("<BBhi", program, place, BPF_JA, 0, displacement, 0)
    return displacement


def verifier_void_return_exit_places(
        program: bytearray, component_start: int,
        component_scan_end: int) -> list[int]:
    """Return real canonical EXITs after validating local BPF structure."""
    if (component_start & 7 or component_scan_end & 7 or
            component_start < 0 or
            not component_start < component_scan_end <= len(program)):
        fail("verifier void-return component extent is malformed")
    instruction_starts: set[int] = set()
    branch_targets: list[int] = []
    exits: list[int] = []
    place = component_start
    while place < component_scan_end:
        instruction_starts.add(place)
        opcode, registers, offset, immediate = struct.unpack_from(
            "<BBhi", program, place)
        if opcode == BPF_LDDW:
            if (place + 16 > component_scan_end or
                    program[place + 8] != 0):
                fail("verifier void-return component has malformed LDDW")
            place += 16
            continue
        if opcode == BPF_EXIT:
            if registers or offset or immediate:
                fail("verifier void-return source exit is not canonical")
            exits.append(place)
        elif opcode not in (BPF_CALL, 0x8d) and opcode & 0x07 in (0x05, 0x06):
            branch_targets.append(place + 8 + offset * 8)
        place += 8
    if any(target not in instruction_starts for target in branch_targets):
        fail("verifier void-return branch escapes its component")
    return exits


def append_verifier_bounded_scalar_stub(
        program: bytearray, upper_bound_exclusive: int) -> int:
    if (len(program) & 7 or
            not isinstance(upper_bound_exclusive, int) or
            isinstance(upper_bound_exclusive, bool) or
            not 1 <= upper_bound_exclusive <= 0x7fffffff):
        fail("verifier bounded scalar stub is malformed")
    place = len(program)
    # Make the pinned upstream verifier, rather than the request generator's
    # local pointer lattice, authenticate the exact projected strlen argument.
    # The two boundary reads intersect only at offset zero in the successor
    # arena and prove that R1 spans the complete admitted arena.  These bytes
    # are verifier-only and publication keeps them non-executable.
    program.extend(struct.pack("<BBhi", BPF_LDX_B, 1 << 4, 0, 0))
    program.extend(struct.pack(
        "<BBhi", BPF_ADD64_IMM, 1, 0, upper_bound_exclusive - 1))
    program.extend(struct.pack("<BBhi", BPF_LDX_B, 1 << 4, 0, 0))
    program.extend(struct.pack(
        "<BBhi", BPF_CALL, 0, 0, BPF_FUNC_KTIME_GET_NS))
    program.extend(struct.pack(
        "<BBhi", BPF_JLT_IMM, 0, 1, upper_bound_exclusive))
    program.extend(struct.pack("<BBhi", BPF_MOV64_IMM, 0, 0, 0))
    program.extend(struct.pack("<BBhi", BPF_EXIT, 0, 0, 0))
    return place


def bind_verifier_noreturn_stub(program: bytearray, place: int, stub: int,
                                component_start: int,
                                component_end: int) -> int:
    if (place & 7 or stub & 7 or component_start & 7 or component_end & 7 or
            not 0 <= component_start <= place < stub or
            stub + 16 > component_end or component_end > len(program) or
            place + 8 > component_end):
        fail("verifier noreturn stub escapes its component")
    opcode, registers, offset, immediate = struct.unpack_from(
        "<BBhi", program, place)
    if (opcode != BPF_CALL or registers != BPF_PSEUDO_CALL << 4 or
            offset != 0 or immediate != -1):
        fail("verifier noreturn source call is not canonical")
    displacement = (stub - place) // 8 - 1
    if not 0 <= displacement < 1 << 15:
        fail("verifier noreturn stub exceeds BPF jump range")
    struct.pack_into("<BBhi", program, place, BPF_JA, 0, displacement, 0)
    return displacement


# The one payload value that names an operation with no operands, matching
# EBPFOS_KPROG_COMPILER_BARRIER_PAYLOAD in kernel/ebpfos/koperation.c.
COMPILER_BARRIER_PAYLOAD = 1


def compiler_barrier_portal(portal: Mapping[str, Any] | None) -> bool:
    """Whether this portal's provider is Linux's compiler barrier.

    `barrier()` is an empty asm with a memory clobber, no operands and no
    result.  That shape is what the operation *is*, so it is recognised by it
    rather than by the generated `__ebpfos_koperation_<hash>` symbol, which
    names one build.  `barrier_data()` carries the same empty template but
    takes a pointer, and its argument profile keeps it out.
    """
    if portal is None:
        return False
    descriptor = portal.get("semantic_descriptor") or {}
    return (descriptor.get("template") == "" and
            "~{memory}" in (descriptor.get("constraints") or "") and
            descriptor.get("argument_profile") == [] and
            descriptor.get("signature") == "void()")


def terminal_koperation_sidecar(payload: int) -> bytes:
    if (not isinstance(payload, int) or isinstance(payload, bool) or
            not 0 < payload <= 0xffffffff):
        fail("terminal KOperation payload is malformed")
    encoded = payload
    low = payload & 0xf
    if BPF_REG_FP < low <= 0xf:
        encoded = ((payload >> 4) << 8) | (low << 4) | BPF_REG_FP
    offset = (encoded >> 4) & 0xffff
    if offset >= 1 << 15:
        offset -= 1 << 16
    return struct.pack(
        "<BBhi", BPF_MOV64_IMM,
        (encoded & 0xf) | BPF_PSEUDO_KOP_SIDECAR << 4,
        offset, encoded >> 20)


def terminal_koperation_sequence(
        sidecar_instruction: int, target_instruction: int,
        kfunc_btf_id: int, payload: int) -> bytes:
    if (not isinstance(sidecar_instruction, int) or
            isinstance(sidecar_instruction, bool) or
            not isinstance(target_instruction, int) or
            isinstance(target_instruction, bool) or
            not 0 <= target_instruction <= sidecar_instruction or
            not isinstance(kfunc_btf_id, int) or
            isinstance(kfunc_btf_id, bool) or
            not 0 < kfunc_btf_id <= 0xffffffff or payload != kfunc_btf_id):
        fail("terminal KOperation sequence identity is malformed")
    signed_btf_id = (kfunc_btf_id if kfunc_btf_id < 1 << 31 else
                     kfunc_btf_id - (1 << 32))
    backedge_instruction = sidecar_instruction + 2
    displacement = target_instruction - backedge_instruction - 1
    if not -(1 << 15) <= displacement <= -3:
        fail("terminal KOperation native backedge exceeds BPF jump range")
    return (terminal_koperation_sidecar(payload) +
            struct.pack("<BBhi", BPF_CALL,
                        BPF_PSEUDO_KOP_CALL << 4, 0, signed_btf_id) +
            struct.pack("<BBhi", BPF_JA, 0, displacement, 0))


def compiler_barrier_koperation_sequence(
        sidecar_instruction: int, target_instruction: int,
        kfunc_btf_id: int, payload: int) -> bytes:
    """Compiler-barrier bridge slot: sidecar + KOP_CALL + backedge-JA.

    Identical to `terminal_koperation_sequence` except that the barrier's
    payload is a fixed discriminator (`COMPILER_BARRIER_PAYLOAD`) that does
    NOT equal the leaf KOperation's BTF id; the backedge returns to the
    instruction after the compiler-barrier call site (`target_instruction`,
    the resume point the original PSEUDO_CALL would have fallen into), not
    to the site itself (which would re-enter the forward jump) nor to EXIT.
    """
    if (not isinstance(sidecar_instruction, int) or
            isinstance(sidecar_instruction, bool) or
            not isinstance(target_instruction, int) or
            isinstance(target_instruction, bool) or
            not 0 <= target_instruction <= sidecar_instruction or
            not isinstance(kfunc_btf_id, int) or
            isinstance(kfunc_btf_id, bool) or
            not 0 < kfunc_btf_id <= 0xffffffff):
        fail("compiler-barrier KOperation sequence identity is malformed")
    signed_btf_id = (kfunc_btf_id if kfunc_btf_id < 1 << 31 else
                     kfunc_btf_id - (1 << 32))
    backedge_instruction = sidecar_instruction + 2
    displacement = target_instruction - backedge_instruction - 1
    if not -(1 << 15) <= displacement <= -3:
        fail("compiler-barrier KOperation native backedge exceeds BPF jump range")
    return (terminal_koperation_sidecar(payload) +
            struct.pack("<BBhi", BPF_CALL,
                        BPF_PSEUDO_KOP_CALL << 4, 0, signed_btf_id) +
            struct.pack("<BBhi", BPF_JA, 0, displacement, 0))


def bind_terminal_effect_koperation_pair(
        program: bytearray, place: int, component_start: int,
        component_end: int, kfunc_btf_id: int, payload: int) -> bytes:
    if (place & 7 or component_start & 7 or component_end & 7 or
            not 0 <= component_start == place or
            place + 24 != component_end or component_end > len(program) or
            not isinstance(kfunc_btf_id, int) or
            isinstance(kfunc_btf_id, bool) or
            not 0 < kfunc_btf_id <= 0xffffffff or payload != kfunc_btf_id):
        fail("terminal KOperation sequence escapes its canonical component")
    canonical = (
        struct.pack("<BBhi", BPF_CALL, BPF_PSEUDO_CALL << 4, 0, -1) +
        struct.pack("<BBhi", BPF_JA, 0, -2, 0))
    if (bytes(program[place:place + 16]) != canonical or
            bytes(program[place + 16:place + 24]) != bytes(8)):
        fail("terminal KOperation source pair is not canonical")
    sequence = terminal_koperation_sequence(
        place // 8, place // 8, kfunc_btf_id, payload)
    program[place:place + 24] = sequence
    return sequence


def bpf_terminal_sink_backedges(body: bytes) -> list[dict[str, int]]:
    """Find unique-backedge sink SCCs in one canonical BPF component."""
    if not body or len(body) & 7:
        fail("canonical BPF terminal sink is not instruction aligned")
    count = len(body) // 8
    starts: set[int] = set()
    index = 0
    while index < count:
        starts.add(index)
        if body[index * 8] == BPF_LDDW:
            if index + 1 >= count:
                fail("canonical BPF terminal sink LDDW is truncated")
            index += 2
        else:
            index += 1

    successors: dict[int, list[int]] = {}
    predecessors: dict[int, list[int]] = collections.defaultdict(list)
    for index in sorted(starts):
        opcode, _, offset, immediate = struct.unpack_from(
            "<BBhi", body, index * 8)
        if opcode == BPF_EXIT:
            edges: list[int] = []
        elif opcode == BPF_LDDW:
            edges = [index + 2]
        elif opcode in (BPF_CALL, 0x8d):
            edges = [index + 1]
        elif opcode & 0x07 in (5, 6):
            displacement = immediate if opcode == 0x06 else offset
            edges = [index + 1 + displacement]
            if opcode & 0xf0:
                edges.append(index + 1)
        else:
            edges = [index + 1]
        if any(edge != count and edge not in starts for edge in edges):
            fail("canonical BPF terminal sink edge is not an instruction")
        successors[index] = edges
        for edge in edges:
            if edge != count:
                predecessors[edge].append(index)

    reachable: set[int] = set()
    pending = [0]
    while pending:
        index = pending.pop()
        if index == count or index in reachable:
            continue
        if index not in starts:
            fail("canonical BPF terminal sink reachability is malformed")
        reachable.add(index)
        pending.extend(successors[index])

    candidates = []
    for backedge in sorted(reachable):
        opcode, registers, offset, immediate = struct.unpack_from(
            "<BBhi", body, backedge * 8)
        target = backedge + 1 + offset
        if (opcode != BPF_JA or registers or immediate or offset >= 0 or
                target not in starts):
            continue

        forward: set[int] = set()
        pending = [target]
        while pending:
            index = pending.pop()
            if index == count or index in forward:
                continue
            forward.add(index)
            pending.extend(successors[index])
        reverse: set[int] = set()
        pending = [target]
        while pending:
            index = pending.pop()
            if index in reverse:
                continue
            reverse.add(index)
            pending.extend(predecessors[index])
        members = forward & reverse
        if backedge not in members or len(members) < 2 or any(
                edge not in members
                for member in members for edge in successors[member]):
            continue
        entry_edges = sum(
            predecessor in reachable and predecessor not in members
            for member in members for predecessor in predecessors[member])
        sink_backedges = []
        for member in members:
            member_opcode, member_registers, member_offset, member_immediate = \
                struct.unpack_from("<BBhi", body, member * 8)
            member_target = member + 1 + member_offset
            if (member_opcode == BPF_JA and not member_registers and
                    not member_immediate and member_offset < 0 and
                    member_target in members):
                member_forward = set()
                member_pending = [member_target]
                while member_pending:
                    candidate = member_pending.pop()
                    if candidate == count or candidate in member_forward:
                        continue
                    member_forward.add(candidate)
                    member_pending.extend(successors[candidate])
                member_reverse = set()
                member_pending = [member_target]
                while member_pending:
                    candidate = member_pending.pop()
                    if candidate in member_reverse:
                        continue
                    member_reverse.add(candidate)
                    member_pending.extend(predecessors[candidate])
                if (member_forward & member_reverse) == members:
                    sink_backedges.append(member)
        if entry_edges and sink_backedges == [backedge]:
            candidates.append({
                "backedge": backedge,
                "target": target,
                "entry_edge_count": entry_edges,
                "loop_instruction_count": len(members),
            })
    return candidates


def bind_terminal_sink_koperation_sequences(
        program: bytearray, canonical_body: bytes, component_start: int,
        component_end: int, reservations: Sequence[int],
        relations: Sequence[Mapping[str, Any]]) -> list[dict[str, Any]]:
    if (component_start & 7 or component_end & 7 or
            component_start + len(canonical_body) > component_end or
            component_end > len(program) or len(reservations) != len(relations)
            or any(reservation & 7 for reservation in reservations)):
        fail("terminal sink KOperation reservation is malformed")
    candidates = bpf_terminal_sink_backedges(canonical_body)
    ordered_relations = sorted(
        relations, key=lambda value: value["backedge_instruction_ordinal"])
    if len(candidates) != 1 or len(ordered_relations) != 1:
        fail("LLVM terminal sink BPF mapping is ambiguous")
    bindings = []
    component_instruction = component_start // 8
    for relation, candidate, reservation in zip(
            ordered_relations, candidates, reservations):
        if (reservation < component_start + len(canonical_body) or
                reservation + 24 > component_end or
                bytes(program[reservation:reservation + 24]) != bytes(24)):
            fail("terminal sink KOperation reservation differs")
        backedge = component_instruction + candidate["backedge"]
        target = component_instruction + candidate["target"]
        place = component_start + candidate["backedge"] * 8
        original = canonical_body[
            candidate["backedge"] * 8:(candidate["backedge"] + 1) * 8]
        if bytes(program[place:place + 8]) != original:
            fail("terminal sink canonical backedge changed before binding")
        sidecar = reservation // 8
        bridge_displacement = sidecar - backedge - 1
        if not 0 <= bridge_displacement < 1 << 15:
            fail("terminal sink bridge exceeds BPF jump range")
        bridge = struct.pack(
            "<BBhi", BPF_JA, 0, bridge_displacement, 0)
        sequence = terminal_koperation_sequence(
            sidecar, target, relation["kfunc_btf_id"], relation["payload"])
        program[place:place + 8] = bridge
        program[reservation:reservation + 24] = sequence
        bindings.append({
            "relation": dict(relation),
            "canonical_backedge_instruction": backedge,
            "canonical_loop_header_instruction": target,
            "terminal_bridge_instruction": backedge,
            "terminal_sidecar_instruction": sidecar,
            "terminal_call_instruction": sidecar + 1,
            "terminal_native_backedge_instruction": sidecar + 2,
            "terminal_native_backedge_target_instruction": target,
            "bpf_sink_entry_edge_count": candidate["entry_edge_count"],
            "bpf_sink_instruction_count":
                candidate["loop_instruction_count"],
            "original_canonical_backedge_bpf_hex": original.hex(),
            "terminal_bridge_bpf_hex": bridge.hex(),
            "terminal_koperation_sequence_bpf_hex": sequence.hex(),
        })
    return bindings


def bpf_read_consistency_retry_backedges(
        body: bytes) -> list[dict[str, int]]:
    """Find conditional retry edges to unique-entry cyclic BPF regions."""
    if not body or len(body) & 7:
        fail("canonical BPF read-consistency retry is not instruction aligned")
    count = len(body) // 8
    starts: set[int] = set()
    index = 0
    while index < count:
        starts.add(index)
        if body[index * 8] == BPF_LDDW:
            if index + 1 >= count:
                fail("canonical BPF read-consistency retry LDDW is truncated")
            index += 2
        else:
            index += 1

    successors: dict[int, list[int]] = {}
    predecessors: dict[int, list[int]] = collections.defaultdict(list)
    for index in sorted(starts):
        opcode, _, offset, immediate = struct.unpack_from(
            "<BBhi", body, index * 8)
        if opcode == BPF_EXIT:
            edges: list[int] = []
        elif opcode == BPF_LDDW:
            edges = [index + 2]
        elif opcode in (BPF_CALL, 0x8d):
            edges = [index + 1]
        elif opcode & 0x07 in (5, 6):
            displacement = immediate if opcode == 0x06 else offset
            edges = [index + 1 + displacement]
            if opcode & 0xf0:
                edges.append(index + 1)
        else:
            edges = [index + 1]
        if any(edge != count and edge not in starts for edge in edges):
            fail("canonical BPF read-consistency edge is not an instruction")
        successors[index] = edges
        for edge in edges:
            if edge != count:
                predecessors[edge].append(index)

    reachable: set[int] = set()
    pending = [0]
    while pending:
        index = pending.pop()
        if index == count or index in reachable:
            continue
        if index not in starts:
            fail("canonical BPF read-consistency reachability is malformed")
        reachable.add(index)
        pending.extend(successors[index])

    candidates = []
    for gate in sorted(reachable):
        opcode, registers, offset, immediate = struct.unpack_from(
            "<BBhi", body, gate * 8)
        if (opcode in (BPF_CALL, 0x8d) or
                opcode & 0x07 not in (5, 6) or not opcode & 0xf0):
            continue
        target = gate + 1 + (immediate if opcode == 0x06 else offset)
        fallthrough = gate + 1
        if target not in starts or fallthrough not in starts or \
                target == fallthrough:
            continue

        forward: set[int] = set()
        pending = [target]
        while pending:
            instruction = pending.pop()
            if instruction == count or instruction in forward:
                continue
            forward.add(instruction)
            pending.extend(successors[instruction])
        reverse: set[int] = set()
        pending = [target]
        while pending:
            instruction = pending.pop()
            if instruction in reverse:
                continue
            reverse.add(instruction)
            pending.extend(predecessors[instruction])
        members = forward & reverse & reachable
        if gate not in members or len(members) < 2 or \
                fallthrough in members:
            continue
        entry_edges = [
            (predecessor, member)
            for member in members
            for predecessor in predecessors[member]
            if predecessor in reachable and predecessor not in members]
        exit_edges = [
            (member, successor)
            for member in members
            for successor in successors[member]
            if successor not in members]
        retry_edges = [
            predecessor for predecessor in predecessors[target]
            if predecessor in members]
        if (not entry_edges or
                {member for _, member in entry_edges} != {target} or
                retry_edges != [gate] or not exit_edges):
            continue
        candidates.append({
            "gate": gate,
            "target": target,
            "entry_edge_count": len(entry_edges),
            "exit_edge_count": len(exit_edges),
            "loop_instruction_count": len(members),
        })
    return candidates


def bind_read_consistency_retry_koperation_sequences(
        program: bytearray, canonical_body: bytes, component_start: int,
        component_end: int, reservations: Sequence[int],
        relations: Sequence[Mapping[str, Any]]) -> list[dict[str, Any]]:
    if (component_start & 7 or component_end & 7 or
            component_start + len(canonical_body) > component_end or
            component_end > len(program) or len(reservations) != len(relations)
            or any(reservation & 7 for reservation in reservations)):
        fail("read-consistency KOperation reservation is malformed")
    candidates = bpf_read_consistency_retry_backedges(canonical_body)
    ordered_relations = sorted(
        relations, key=lambda value: value["backedge_instruction_ordinal"])
    if len(candidates) != 1 or len(ordered_relations) != 1:
        fail("LLVM read-consistency retry BPF mapping is ambiguous")
    relation = ordered_relations[0]
    candidate = candidates[0]
    reservation = reservations[0]
    if (candidate["entry_edge_count"] != relation["entry_edge_count"] or
            candidate["exit_edge_count"] != relation["exit_edge_count"] or
            reservation < component_start + len(canonical_body) or
            reservation + 24 > component_end or
            bytes(program[reservation:reservation + 24]) != bytes(24)):
        fail("read-consistency KOperation reservation differs")
    component_instruction = component_start // 8
    gate = component_instruction + candidate["gate"]
    target = component_instruction + candidate["target"]
    place = component_start + candidate["gate"] * 8
    original = canonical_body[
        candidate["gate"] * 8:(candidate["gate"] + 1) * 8]
    if bytes(program[place:place + 8]) != original:
        fail("read-consistency canonical retry edge changed before binding")
    opcode, registers, _, immediate = struct.unpack("<BBhi", original)
    if opcode & 0x07 == 0x06:
        fail("read-consistency retry uses unsupported JMP32 JA encoding")
    sidecar = reservation // 8
    bridge_displacement = sidecar - gate - 1
    if not 0 <= bridge_displacement < 1 << 15:
        fail("read-consistency retry bridge exceeds BPF jump range")
    bridge = struct.pack(
        "<BBhi", opcode, registers, bridge_displacement, immediate)
    sequence = terminal_koperation_sequence(
        sidecar, target, relation["kfunc_btf_id"], relation["payload"])
    program[place:place + 8] = bridge
    program[reservation:reservation + 24] = sequence
    return [{
        "relation": dict(relation),
        "canonical_retry_gate_instruction": gate,
        "canonical_loop_header_instruction": target,
        "terminal_sidecar_instruction": sidecar,
        "terminal_call_instruction": sidecar + 1,
        "terminal_native_backedge_instruction": sidecar + 2,
        "terminal_native_backedge_target_instruction": target,
        "bpf_loop_entry_edge_count": candidate["entry_edge_count"],
        "bpf_loop_exit_edge_count": candidate["exit_edge_count"],
        "bpf_loop_instruction_count": candidate["loop_instruction_count"],
        "original_canonical_retry_gate_bpf_hex": original.hex(),
        "terminal_retry_bridge_bpf_hex": bridge.hex(),
        "terminal_koperation_sequence_bpf_hex": sequence.hex(),
    }]


def validate_terminal_koperation_pairs(
        program: bytes, records: Sequence[Mapping[str, Any]],
        kfunc_instruction_indices: Sequence[int],
        bounded_memory_calls: Sequence[int] = (),
        compiler_barrier_calls: Sequence[int] = ()) -> tuple[
            int, int, list[int]]:
    if (not isinstance(records, Sequence) or isinstance(records, (str, bytes)) or
            len(records) > MAX_TERMINAL_KOP_PAIRS or
            any(not isinstance(record, Mapping) for record in records) or
            len(program) & 7):
        fail("terminal KOperation sequence closure is incomplete")
    instruction_count = len(program) // 8
    instruction_starts: set[int] = set()
    instruction = 0
    while instruction < instruction_count:
        instruction_starts.add(instruction)
        if program[instruction * 8] == BPF_LDDW:
            if instruction + 1 >= instruction_count:
                fail("terminal KOperation program LDDW is truncated")
            instruction += 2
        else:
            instruction += 1
    pointer_kfunc_indices = set(kfunc_instruction_indices)
    if (len(pointer_kfunc_indices) != len(kfunc_instruction_indices) or
            any(not isinstance(index, int) or isinstance(index, bool) or
                index not in instruction_starts
                for index in pointer_kfunc_indices)):
            fail("upstream kfunc relocation indices are ambiguous")
    bounded_memory_indices = set(bounded_memory_calls)
    if (len(bounded_memory_indices) != len(bounded_memory_calls) or
            any(not isinstance(index, int) or isinstance(index, bool) or
                index not in instruction_starts or index <= 0
                for index in bounded_memory_indices)):
        fail("bounded-memory KOperation indices are ambiguous")
    compiler_barrier_indices = set(compiler_barrier_calls)
    if (len(compiler_barrier_indices) != len(compiler_barrier_calls) or
            any(not isinstance(index, int) or isinstance(index, bool) or
                index not in instruction_starts
                for index in compiler_barrier_indices)):
        fail("compiler-barrier KOperation indices are ambiguous")
    if not records:
        for index in sorted(instruction_starts):
            opcode, registers = struct.unpack_from("<BB", program, index * 8)
            source = registers >> 4
            if ((opcode == BPF_MOV64_IMM and
                 source == BPF_PSEUDO_KOP_SIDECAR) or
                    (opcode == BPF_CALL and
                     source == BPF_PSEUDO_KOP_CALL)) and \
                    index not in bounded_memory_indices and \
                    index + 1 not in bounded_memory_indices and \
                    index not in compiler_barrier_indices and \
                    index + 1 not in compiler_barrier_indices:
                fail("unlisted terminal KOperation pseudo-instruction")
        return 0, 0, []
    btf_ids = {record.get("terminal_kfunc_btf_id") for record in records}
    payloads = {record.get("terminal_payload") for record in records}
    if len(btf_ids) != 1 or len(payloads) != 1:
        fail("terminal KOperation identity is ambiguous")
    kfunc_btf_id = next(iter(btf_ids))
    payload = next(iter(payloads))
    if (not isinstance(kfunc_btf_id, int) or
            isinstance(kfunc_btf_id, bool) or
            not 0 < kfunc_btf_id <= 0xffffffff or payload != kfunc_btf_id):
        fail("terminal KOperation identity is malformed")
    call_indices: list[int] = []
    occupied: set[int] = set()
    signed_btf_id = (kfunc_btf_id if kfunc_btf_id < 1 << 31 else
                     kfunc_btf_id - (1 << 32))
    expected_prefix = terminal_koperation_sidecar(payload) + struct.pack(
        "<BBhi", BPF_CALL, BPF_PSEUDO_KOP_CALL << 4, 0, signed_btf_id)
    for record in records:
        call = record.get("call_instruction")
        sidecar = record.get("sidecar_instruction")
        backedge = record.get("native_backedge_instruction")
        target = record.get("native_backedge_target_instruction")
        if (not isinstance(call, int) or isinstance(call, bool) or
                not isinstance(sidecar, int) or isinstance(sidecar, bool) or
                not isinstance(backedge, int) or isinstance(backedge, bool) or
                not isinstance(target, int) or isinstance(target, bool) or
                sidecar + 1 != call or call + 1 != backedge or
                not 0 <= target <= sidecar < call < backedge <
                instruction_count or
                not {target, sidecar, call, backedge} <=
                instruction_starts or
                record.get("semantics_preserving") is not True or
                record.get("projected_bytes_executable") is not True or
                record.get("publication_retains_terminal_sequence") is not
                True or record.get("native_fallback") != 0 or
                any("restor" in key or "stub" in key for key in record)):
            fail("terminal KOperation sequence metadata is malformed")
        sequence_indices = {sidecar, call, backedge}
        if (occupied & sequence_indices or
                pointer_kfunc_indices & sequence_indices):
            fail("terminal KOperation sequence indices overlap")
        sequence = program[sidecar * 8:(backedge + 1) * 8]
        opcode, registers, offset, immediate = struct.unpack_from(
            "<BBhi", sequence, 16)
        if (sequence[:16] != expected_prefix or opcode != BPF_JA or
                registers or immediate or offset > -3 or
                backedge + 1 + offset != target or
                record.get("terminal_koperation_sequence_bpf_hex") !=
                sequence.hex() or
                record.get("terminal_koperation_sequence_sha256") !=
                source_component.sha256_bytes(sequence)):
            fail("terminal KOperation sequence bytes differ at call " +
                 str(call) + ": expected " +
                 str(record.get("terminal_koperation_sequence_bpf_hex")) +
                 " actual " + sequence.hex())
        occupied.update(sequence_indices)
        call_indices.append(call)
    if len(set(call_indices)) != len(call_indices):
        fail("terminal KOperation call indices are ambiguous")
    listed_sidecars = {index - 1 for index in call_indices}
    listed_calls = set(call_indices)
    listed_backedges = {index + 1 for index in call_indices}
    for index in sorted(instruction_starts):
        opcode, registers, offset, immediate = struct.unpack_from(
            "<BBhi", program, index * 8)
        source = registers >> 4
        if (opcode == BPF_MOV64_IMM and
                source == BPF_PSEUDO_KOP_SIDECAR and
                index not in listed_sidecars and
                index + 1 not in bounded_memory_indices and
                index not in compiler_barrier_indices and
                index + 1 not in compiler_barrier_indices):
            fail("unlisted terminal KOperation pseudo-instruction")
        if (opcode == BPF_CALL and source == BPF_PSEUDO_KOP_CALL and
                index not in listed_calls and
                index not in bounded_memory_indices and
                index not in compiler_barrier_indices):
            fail("unlisted terminal KOperation pseudo-instruction")
        if index in listed_backedges:
            continue
        if opcode & 0x07 not in (5, 6) or opcode in (BPF_CALL, 0x8d):
            continue
        branch_target = index + 1 + (immediate if opcode == 0x06 else offset)
        if branch_target != instruction_count and \
                branch_target not in instruction_starts:
            fail("terminal KOperation branch target is malformed")
        if branch_target in listed_backedges:
            fail("terminal KOperation continuation is bypassed")
    return kfunc_btf_id, payload, call_indices


def verified_void_sideeffect_koperation(
        portal: Mapping[str, Any],
        provider_semantics: Mapping[str, Mapping[str, Any]]) \
        -> Mapping[str, Any] | None:
    provider_id = portal.get("provider_id")
    portal_identity = portal.get("id")
    portal_sha256 = portal.get("sha256")
    portal_index = portal.get("index")
    identities = portal.get("descriptor_identities")
    semantics = provider_semantics.get(provider_id)
    if (portal.get("provider_kind") != "verified-koperation-leaf" or
            portal.get("native_fallback") != 0 or
            not isinstance(portal_identity, str) or
            not portal_identity.startswith("sha256:") or
            not isinstance(portal_sha256, str) or
            not portal_sha256.startswith("sha256:") or
            not isinstance(portal_index, int) or
            isinstance(portal_index, bool) or portal_index < 0 or
            not isinstance(provider_id, str) or
            not provider_id.startswith("sha256:") or
            not isinstance(identities, list) or len(identities) != 1 or
            not isinstance(identities[0], str) or
            not identities[0].startswith("sha256:") or
            not isinstance(semantics, Mapping) or
            semantics.get("descriptor_identity") != identities[0] or
            portal.get("semantic_descriptor") != semantics or
            semantics.get("abi") != "direct" or
            semantics.get("signature") != "void()" or
            semantics.get("qualifiers") != "sideeffect"):
        return None
    template = semantics.get("template")
    template_sha256 = semantics.get("template_sha256")
    if (not isinstance(template, str) or not template.strip() or
            not isinstance(template_sha256, str) or
            template_sha256 != source_component.sha256_bytes(
                template.encode())):
        return None
    return semantics


def verified_koperation_retry_result(
        binding: Mapping[str, Any],
        provider_semantics: Mapping[str, Mapping[str, Any]]) \
        -> tuple[str, int, str] | None:
    provider_id = binding.get("provider_id")
    if (binding.get("binding_kind") !=
            "generated-compiler-call-relocation" or
            binding.get("provider_kind") != "verified-koperation-leaf" or
            binding.get("native_fallback") != 0 or
            not isinstance(binding.get("relocation_id"), str) or
            not binding.get("relocation_id") or
            not isinstance(binding.get("portal_identity"), str) or
            not binding.get("portal_identity") or
            not isinstance(provider_id, str) or not provider_id):
        return None
    semantics = provider_semantics.get(provider_id)
    identities = binding.get("descriptor_identities", [])
    if (not isinstance(semantics, Mapping) or
            not isinstance(identities, list) or len(identities) != 1 or
            not isinstance(identities[0], str) or not identities[0] or
            semantics.get("descriptor_identity") != identities[0] or
            semantics.get("abi") != "direct" or
            semantics.get("qualifiers") != "sideeffect"):
        return None
    signature = semantics.get("signature")
    if not isinstance(signature, str) or "(" not in signature:
        return None
    result = signature.split("(", 1)[0]
    if result != "i8":
        return None
    return result, 0xff, identities[0]


def verified_koperation_sret_retry_result(
        binding: Mapping[str, Any],
        provider_semantics: Mapping[str, Mapping[str, Any]]) \
        -> tuple[str, int, str] | None:
    """Authenticate an aggregate KOperation whose first result is i8 status."""
    provider_id = binding.get("provider_id")
    if (binding.get("binding_kind") !=
            "generated-compiler-call-relocation" or
            binding.get("provider_kind") != "verified-koperation-leaf" or
            binding.get("native_fallback") != 0 or
            not isinstance(binding.get("relocation_id"), str) or
            not binding.get("relocation_id") or
            not isinstance(binding.get("portal_identity"), str) or
            not binding.get("portal_identity") or
            not isinstance(provider_id, str) or not provider_id):
        return None
    semantics = provider_semantics.get(provider_id)
    identities = binding.get("descriptor_identities", [])
    if (not isinstance(semantics, Mapping) or
            not isinstance(identities, list) or len(identities) != 1 or
            not isinstance(identities[0], str) or not identities[0] or
            semantics.get("descriptor_identity") != identities[0] or
            semantics.get("abi") != "direct" or
            semantics.get("qualifiers") != "sideeffect"):
        return None
    signature = semantics.get("signature")
    if (not isinstance(signature, str) or
            re.fullmatch(
                r"sret:\{\s*i8\s*,\s*i32\s*\}\([^()\r\n]*\)",
                signature) is None):
        return None
    return signature.split("(", 1)[0], 0xff, identities[0]


def verified_koperation_result_retry_latch(
        body: bytes, backedge: int, instruction_base: int,
        scalar_retry_calls: Mapping[
            int, tuple[Mapping[str, Any], str, int, str]]) \
        -> tuple[Mapping[str, Any], str, int, str] | None:
    if len(body) & 7 or not 2 <= backedge < len(body) // 8:
        return None
    call = struct.unpack_from("<BBhi", body, (backedge - 2) * 8)
    mask = struct.unpack_from("<BBhi", body, (backedge - 1) * 8)
    branch = struct.unpack_from("<BBhi", body, backedge * 8)
    binding = scalar_retry_calls.get(instruction_base + backedge - 2)
    if (binding is None or
            call != (BPF_CALL, 0, 0, BPF_FUNC_KTIME_GET_NS) or
            mask != (BPF_AND64_IMM, 0, 0, binding[2]) or
            branch[0] != BPF_JNE_IMM or branch[1] != 0 or
            branch[2] >= 0 or branch[3] != 0 or
            not 0 <= backedge + 1 + branch[2] < backedge):
        return None
    return binding


def verified_koperation_sret_result_retry_latch(
        body: bytes, backedge: int, instruction_base: int,
        sret_retry_calls: Mapping[
            int, tuple[Mapping[str, Any], str, int, str]]) \
        -> tuple[Mapping[str, Any], str, int, str, int, int, int] | None:
    """Recognize call, exact frame status load, and retry backedge."""
    if len(body) & 7 or not 4 <= backedge < len(body) // 8:
        return None
    call_index = backedge - 2
    call = struct.unpack_from("<BBhi", body, call_index * 8)
    load = struct.unpack_from("<BBhi", body, (backedge - 1) * 8)
    branch = struct.unpack_from("<BBhi", body, backedge * 8)
    binding = sret_retry_calls.get(instruction_base + call_index)
    condition = load[1] & 15
    frame_offset = load[2]
    loop_start = backedge + 1 + branch[2]
    if (binding is None or
            call != (BPF_CALL, 0, 0, BPF_FUNC_KTIME_GET_NS) or
            load[0] != BPF_LDX_B or load[1] >> 4 != 10 or
            condition > 9 or not -512 <= frame_offset <= -8 or
            frame_offset & 3 or load[3] or
            branch != (BPF_JNE_IMM, condition, branch[2], 0) or
            branch[2] >= 0 or not 0 <= loop_start < call_index or
            loop_start > 0 and
            body[(loop_start - 1) * 8] == BPF_LDDW):
        return None

    frame_pointer = None
    for index in range(call_index - 1, loop_start - 1, -1):
        instruction = struct.unpack_from("<BBhi", body, index * 8)
        instruction_class = instruction[0] & 0x07
        writes_argument = (
            instruction[0] == BPF_LDDW and instruction[1] & 15 == 1 or
            instruction[0] == BPF_CALL or
            instruction_class in (0, 1, 4, 7) and
            instruction[1] & 15 == 1 or
            instruction_class == 3 and instruction[0] & 0xe0 == 0xc0 and
            instruction[1] >> 4 == 1)
        if not writes_argument:
            continue
        previous = (struct.unpack_from("<BBhi", body, (index - 1) * 8)
                    if index > loop_start else None)
        if (instruction == (BPF_ADD64_IMM, 1, 0, frame_offset) and
                previous == (BPF_MOV64_REG, 1 | 10 << 4, 0, 0) and
                instruction_dominates_in_body(
                    body, index - 1, call_index) and
                instruction_dominates_in_body(body, index, call_index)):
            frame_pointer = index - 1
        break
    if frame_pointer is None:
        return None
    return (*binding, frame_pointer, frame_offset, loop_start)


def bpf_arena_owned_return_call_places(
        selected: Sequence[Mapping[str, Any]],
        direct_sites: Mapping[str, Mapping[int, Mapping[str, Any]]],
        pointer_result_places: set[int],
        relations: Sequence[Mapping[str, Any]],
        runtime_pointer_load_provider_ids: AbstractSet[str] = frozenset()
        ) -> tuple[set[int], set[str]]:
    """Dropped call places whose callee's return is certified arena-owned.

    The LLVM `arena-owned-pointer-return` relation certifies, per function,
    that every value it returns is an object the successor owns. A packed
    component can stand for several LLVM functions, so a place qualifies only
    when *every* name it carries is certified: one unanalysed or refused alias
    means the component can return something whose representation the
    certificate does not describe, and the site keeps the default model.
    """
    certified = {relation["function"]: relation for relation in relations
                 if isinstance(relation, Mapping) and relation.get(
                     "arena_owned") is True}
    places: set[int] = set()
    identities: set[str] = set()
    for owner in selected:
        for place, provider in direct_sites.get(owner["id"], {}).items():
            if place not in pointer_result_places:
                continue
            if provider.get("id") in runtime_pointer_load_provider_ids:
                places.add(place)
                identities.add("runtime-pointer-load:" + provider["id"])
                continue
            names = list(provider.get("aliases") or [])
            matched = [certified[name] for name in names
                       if name in certified]
            if not names or len(matched) != len(names):
                continue
            places.add(place)
            identities.update(relation["identity"] for relation in matched)
    return places, identities


def bpf_projected_constant_is_unobservable(
        code: bytes, owner: Mapping[str, Any], place: int, register: int,
        arena_cast_sites: frozenset[tuple[int, int]] = frozenset(),
        packed_body_index: int = 0) -> bool:
    """Prove a verifier-only constant projection changes no verifier conclusion.

    A pointer-copy scalarization hands the upstream verifier
    ``MOV64_IMM dst, 0`` and restores the original register copy at native
    emit, so every conclusion the verifier draws about that value is drawn
    about zero while the machine holds an arbitrary address. This walk proves
    the difference is invisible to the verifier.

    Taint flows from both ALU operands, which the surrounding
    ``bpf_register_result_is_dereferenced`` deliberately does not do: that
    predicate answers "is this pointer dereferenced", while this one answers
    "can this value change what the verifier proved".  A tainted value may
    only be consumed by arithmetic and by memory accesses through
    ``PTR_TO_ARENA``, where the verifier checks no bound at all and the x86
    JIT confines the address to the arena region by construction.  Every other
    consumer refuses the candidate, because each is a place where the
    verifier's proof would rest on the projected constant rather than on the
    restored value:

    * a branch condition -- the verifier would explore only the arm the
      constant selects and never check the arm the restored value can take;
    * any store -- a spill records the constant in the verifier's stack state
      and a later reload hands it back;
    * a call argument or a returned value -- the callee's argument and range
      checks would be made against the constant;
    * a load or store base that is not an arena pointer -- the offset bound
      would be proved for the constant.

    ``arena_cast_sites`` is the packer's own ``arena_pointer_load_casts``
    result, in packed instruction coordinates, offset by
    ``packed_body_index``. The canonical body holds no
    ``BPF_ADDR_SPACE_CAST`` at all -- the packer inserts them later -- so
    without it a base the emitted program casts would be read here as a bare
    map value. This is the packer's own lowering decision, not a second
    opinion about it.

    There is deliberately no escape for "the verifier already lost track of
    this value". Deciding that requires reproducing the verifier's own range
    and tnum reasoning, and any divergence is a silent hole: an earlier
    version of this walk modelled ``r3 *= 0`` as leaving ``r3`` unknown, which
    let a projected constant reach a folded branch. The walk therefore tracks
    only where the value flows, never what the verifier believes about it.

    The walk fails closed: an unrecognised opcode or an index outside the
    component refuses.
    """
    start, size = owner["arena_offset"], owner["bytes"]
    if (not isinstance(start, int) or not isinstance(size, int) or
            start < 0 or size <= 0 or size & 7 or start + size > len(code) or
            not isinstance(register, int) or isinstance(register, bool) or
            not 0 <= register <= 10 or
            not isinstance(place, int) or isinstance(place, bool) or
            not start <= place < start + size or (place - start) & 7):
        return False
    body = code[start:start + size]
    count = size // 8
    pending = [((place - start) // 8 + 1, 1 << register, 0)]
    seen: set[tuple[int, int, int]] = set()
    while pending:
        index, taint, arena = pending.pop()
        if not taint:
            continue
        state = (index, taint, arena)
        if state in seen:
            continue
        seen.add(state)
        if not 0 <= index < count:
            return False
        opcode, registers, offset, immediate = struct.unpack_from(
            "<BBhi", body, index * 8)
        destination, source = registers & 15, registers >> 4
        instruction_class = opcode & 0x07
        def cast_to_arena(base: int) -> bool:
            return (packed_body_index + index, base) in arena_cast_sites

        if instruction_class == 1:                      # LDX: base is source
            if (taint & (1 << source) and not arena & (1 << source) and
                    not cast_to_arena(source)):
                return False
            pending.append((index + 1, taint & ~(1 << destination),
                            arena & ~(1 << destination)))
        elif instruction_class in (2, 3):               # ST / STX
            if (taint & (1 << destination) and
                    not arena & (1 << destination) and
                    not cast_to_arena(destination)):
                return False
            if instruction_class == 3 and taint & (1 << source):
                return False
            pending.append((index + 1, taint, arena))
        elif opcode == BPF_LDDW:
            pending.append((index + 2, taint & ~(1 << destination),
                            arena & ~(1 << destination)))
        elif instruction_class in (4, 7):
            register_source = bool(opcode & 0x08)
            operation = opcode & 0xf0
            tainted_source = register_source and bool(taint & (1 << source))
            arena_source = register_source and bool(arena & (1 << source))
            if (opcode == BPF_MOV64_REG and offset == BPF_ADDR_SPACE_CAST and
                    immediate):
                updated_taint = tainted_source
                updated_arena = immediate == 1
            elif operation == 0xb0:                     # MOV
                updated_taint = tainted_source
                updated_arena = arena_source and instruction_class == 7
            else:
                updated_taint = bool(taint & (1 << destination)) or \
                    tainted_source
                updated_arena = bool(arena & (1 << destination)) or arena_source
            pending.append((
                index + 1,
                taint | 1 << destination if updated_taint
                else taint & ~(1 << destination),
                arena | 1 << destination if updated_arena
                else arena & ~(1 << destination)))
        elif opcode in (BPF_CALL, 0x8d):
            if taint & 0x3e:                            # r1..r5 arguments
                return False
            pending.append((index + 1, taint & ~0x3f, arena & ~0x3f))
        elif opcode == BPF_EXIT:
            if taint & 1:                               # r0 result
                return False
        elif instruction_class in (5, 6):
            if opcode == BPF_JA:
                pending.append((index + 1 + offset, taint, arena))
            elif opcode == BPF_JA32:
                return False
            else:
                if taint & (1 << destination) or (
                        opcode & 0x08 and taint & (1 << source)):
                    return False
                pending.append((index + 1 + offset, taint, arena))
                pending.append((index + 1, taint, arena))
        else:
            return False
    return True


# The canonical-BPF twin of an LLVM non-NULL guard: the immediate forms whose
# named edge proves the compared register is not zero, paired with the edge
# that reaches the conversion.  Signed comparisons are absent on purpose -- a
# kernel virtual address is negative read as a signed integer.
# Each entry is (non-NULL edge, lower bound minus the immediate), where the
# edge is 0 for the taken branch and 1 for the fall-through.
BPF_NONNULL_GUARDS: dict[int, tuple[int, int]] = {
    BPF_JLT_IMM: (1, 0),      # r <u imm  ; fall-through proves r >=u imm
    0xb5:        (1, 1),      # r <=u imm ; fall-through proves r >=u imm + 1
    BPF_JGT_IMM: (0, 1),      # r >u imm  ; branch proves r >=u imm + 1
    BPF_JGE_IMM: (0, 0),      # r >=u imm ; branch proves r >=u imm
    BPF_JEQ_IMM: (1, 1),      # r == 0    ; fall-through proves r != 0
    BPF_JNE_IMM: (0, 1),      # r != 0    ; branch proves r != 0
}


def bpf_nonnull_guard_reaches(body: bytes, lineage: Mapping[int, int],
                              body_start: int, target: int,
                              lower_bound: int) -> int | None:
    """Find the packed guard whose non-NULL edge every path to target crosses.

    ``lineage`` maps a place to the registers that still carry the guarded
    entry argument there, so the guard may test a copy of the argument -- the
    packed body copies it out of r1 before testing it.  The proof is the same
    one the source relation carries: delete the non-NULL edge and the
    conversion must become unreachable from the component entry.
    """
    count = len(body) // 8
    for index in range(count):
        opcode, registers, offset, immediate = struct.unpack_from(
            "<BBhi", body, index * 8)
        guard = BPF_NONNULL_GUARDS.get(opcode)
        if guard is None or index == target:
            continue
        nonnull_successor, bound_delta = guard
        if opcode in (BPF_JEQ_IMM, BPF_JNE_IMM):
            if immediate or lower_bound != 1:
                continue
        elif immediate < 0 or immediate + bound_delta != lower_bound:
            continue
        register = registers & 15
        if not lineage.get(body_start + index * 8, 0) & (1 << register):
            continue
        if bpf_body_reaches_without_edge(body, target, index,
                                         nonnull_successor):
            continue
        return index
    return None


def bpf_body_reaches_without_edge(body: bytes, target: int, branch: int,
                                  successor: int) -> bool:
    """Is target still reachable from the entry once one edge is deleted?"""
    count = len(body) // 8
    pending, seen = [0], set()
    while pending:
        index = pending.pop()
        if index == target:
            return True
        if index in seen or not 0 <= index < count:
            continue
        seen.add(index)
        opcode, _, offset, immediate = struct.unpack_from(
            "<BBhi", body, index * 8)
        taken, fallthrough = index + 1 + offset, index + 1
        if opcode == BPF_LDDW:
            pending.append(index + 2)
        elif opcode == BPF_EXIT:
            continue
        elif opcode & 0x07 in (5, 6):
            if opcode == BPF_JA:
                pending.append(taken)
            elif opcode == BPF_JA32:
                # A 32-bit gotol displaces by its immediate; reaching both
                # keeps this over-approximate, so the guard fails closed.
                pending.extend((index + 1 + immediate, fallthrough))
            elif opcode in (BPF_CALL, 0x8d):
                pending.append(fallthrough)
            else:
                if not (index == branch and successor == 0):
                    pending.append(taken)
                if not (index == branch and successor == 1):
                    pending.append(fallthrough)
        else:
            pending.append(fallthrough)
    return False


def instruction_dominates_in_body(body: bytes, first: int,
                                  second: int, *, entry: int = 0) -> bool:
    count = len(body) // 8
    if not 0 <= entry < count:
        fail("canonical BPF dominance entry escapes its component")
    pending = [entry]
    seen = set()
    while pending:
        index = pending.pop()
        if index == second:
            return False
        if index in seen or index == first or index == count:
            continue
        seen.add(index)
        if not 0 <= index < count:
            fail("canonical BPF dominance edge escapes its component")
        opcode = body[index * 8]
        if opcode == BPF_EXIT:
            continue
        if opcode == BPF_LDDW:
            pending.append(index + 2)
        elif opcode & 0x07 in (5, 6):
            branch = index + 1 + struct.unpack_from(
                "<h", body, index * 8 + 2)[0]
            pending.append(branch)
            if opcode & 0xf0:
                pending.append(index + 1)
        else:
            pending.append(index + 1)
    return True


def register_survives_in_body(body: bytes, first: int, second: int,
                              register: int, *,
                              definition_at_first: bool = False) -> bool:
    """Prove that one register value reaches an instruction on every path."""
    if (not body or len(body) & 7 or
            not isinstance(first, int) or isinstance(first, bool) or
            not isinstance(second, int) or isinstance(second, bool) or
            not isinstance(register, int) or isinstance(register, bool) or
            not 0 <= register <= 10 or
            not isinstance(definition_at_first, bool)):
        fail("canonical BPF register-survival query is malformed")
    count = len(body) // 8
    instruction_starts = set()
    index = 0
    while index < count:
        instruction_starts.add(index)
        if body[index * 8] == BPF_LDDW:
            if index + 1 >= count:
                fail("canonical BPF register-survival LDDW is truncated")
            index += 2
        else:
            index += 1
    if (first not in instruction_starts or second not in instruction_starts or
            first >= second):
        fail("canonical BPF register-survival extent is malformed")

    def successors(instruction: int) -> list[int]:
        opcode, _, offset, _ = struct.unpack_from(
            "<BBhi", body, instruction * 8)
        if opcode == BPF_EXIT:
            return []
        if opcode == BPF_LDDW:
            return [instruction + 2]
        if opcode & 0x07 in (5, 6) and opcode not in (BPF_CALL, 0x8d):
            result = [instruction + 1 + offset]
            if opcode & 0xf0:
                result.append(instruction + 1)
            return result
        return [instruction + 1]

    pending = [(successor, False) for successor in successors(first)]
    seen = set()
    reached = False
    while pending:
        index, clobbered = pending.pop()
        state = (index, clobbered)
        if state in seen:
            continue
        seen.add(state)
        if index == second:
            if clobbered:
                return False
            reached = True
            continue
        if index == count:
            continue
        if index not in instruction_starts:
            fail("canonical BPF register-survival edge is not an instruction")
        opcode, registers, _, _ = struct.unpack_from(
            "<BBhi", body, index * 8)
        destination = registers & 15
        source = registers >> 4
        instruction_class = opcode & 0x07
        writes_register = (
            opcode in (BPF_CALL, 0x8d) and register <= 5 or
            instruction_class in (0, 1, 4, 7) and
            destination == register or
            instruction_class == 3 and opcode & 0xe0 == 0xc0 and
            (source == register or register == 0))
        next_clobbered = (False if definition_at_first and index == first
                          else clobbered or writes_register)
        pending.extend((successor, next_clobbered)
                       for successor in successors(index))
    return reached


def bpf_caller_stack_self_pointer_stores(
        code: bytes, owner: Mapping[str, Any],
        entry_stack_pointer_registers: int,
        relocation_places: set[int] | frozenset[int] = frozenset()
        ) -> list[dict[str, Any]]:
    """Find self-relative pointer stores into an ancestor stack object.

    Linux rejects a callee spilling ``PTR_TO_STACK`` into its caller's frame.
    LLVM legitimately emits that shape when an aggregate constructor receives
    a caller alloca and initializes one field to another field of that same
    object.  Authenticate only the exact canonical sequence ``tmp = base;
    tmp += constant; *(base + constant) = tmp`` where ``base`` is an unchanged
    copy of an entry argument proven to be a stack pointer on every retained
    incoming edge.  No function name, address, or inferred object identity is
    involved.
    """
    start = owner.get("arena_offset")
    size = owner.get("bytes")
    if (not isinstance(start, int) or not isinstance(size, int) or
            start < 0 or size <= 0 or size & 7 or start + size > len(code) or
            not isinstance(entry_stack_pointer_registers, int) or
            isinstance(entry_stack_pointer_registers, bool) or
            entry_stack_pointer_registers & ~0x3e):
        fail("canonical BPF caller-stack self-pointer extent is malformed")
    body = code[start:start + size]
    count = len(body) // 8
    branch_targets: set[int] = set()
    index = 0
    while index < count:
        opcode, _, offset, immediate = struct.unpack_from(
            "<BBhi", body, index * 8)
        if opcode == BPF_LDDW:
            index += 2
            continue
        if opcode & 0x07 in (BPF_JMP, BPF_JMP32) and \
                opcode not in (BPF_CALL, BPF_EXIT):
            displacement = immediate if opcode == BPF_JA32 else offset
            branch_targets.add(index + 1 + displacement)
        index += 1

    def writes_register(instruction: tuple[int, int, int, int],
                        register: int) -> bool:
        opcode, registers, _, _ = instruction
        instruction_class = opcode & 0x07
        return ((opcode in (BPF_CALL, 0x8d) and register <= 5) or
                instruction_class in (0, 1, 4, 7) and
                registers & 15 == register or
                instruction_class == 3 and opcode & 0xe0 == 0xc0 and
                (register == registers >> 4 or register == 0))

    found = []
    for index in range(count - 2):
        copy = struct.unpack_from("<BBhi", body, index * 8)
        add = struct.unpack_from("<BBhi", body, (index + 1) * 8)
        store = struct.unpack_from("<BBhi", body, (index + 2) * 8)
        temporary = copy[1] & 15
        base = copy[1] >> 4
        if (copy[0] != BPF_MOV64_REG or copy[2:] != (0, 0) or
                temporary == base or add[0] != BPF_ADD64_IMM or
                add[1] != temporary or add[2] or
                store[0] != BPF_STX_DW or store[1] & 15 != base or
                store[1] >> 4 != temporary or
                index + 1 in branch_targets or index + 2 in branch_targets):
            continue
        origin = None
        for previous in range(index - 1, -1, -1):
            instruction = struct.unpack_from(
                "<BBhi", body, previous * 8)
            if writes_register(instruction, base):
                origin = (previous, instruction)
                break
        if origin is None:
            argument = base
            origin_index = 0
        else:
            origin_index, instruction = origin
            argument = instruction[1] >> 4
            if (instruction[0] != BPF_MOV64_REG or
                    instruction[1] & 15 != base or
                    instruction[2:] != (0, 0)):
                continue
        if (argument not in range(1, 6) or
                not entry_stack_pointer_registers & (1 << argument) or
                not instruction_dominates_in_body(
                    body, origin_index, index) or
                (origin is not None and not register_survives_in_body(
                    body, origin_index, index, base,
                    definition_at_first=True))):
            continue
        places = {start + current * 8
                  for current in range(index, index + 3)}
        if places & relocation_places:
            continue
        found.append({
            "place": start + index * 8,
            "argument_register": argument,
            "base_register": base,
            "temporary_register": temporary,
            "pointee_offset": add[3],
            "destination_offset": store[2],
            "original_sequence": bytes(
                body[index * 8:(index + 3) * 8]),
        })
    return found


def bpf_inlined_constant_countdown_candidates(
        body: bytes) -> list[dict[str, int]]:
    """Find exact variable-body lowerings of an inlined countdown call."""
    if not body or len(body) & 7:
        fail("canonical BPF inlined countdown is not instruction aligned")
    count = len(body) // 8
    starts: set[int] = set()
    index = 0
    while index < count:
        starts.add(index)
        if body[index * 8] == BPF_LDDW:
            if index + 1 >= count:
                fail("canonical BPF inlined countdown LDDW is truncated")
            index += 2
        else:
            index += 1

    successors: dict[int, list[int]] = {}
    for index in sorted(starts):
        opcode, _, offset, immediate = struct.unpack_from(
            "<BBhi", body, index * 8)
        if opcode == BPF_EXIT:
            edges: list[int] = []
        elif opcode == BPF_LDDW:
            edges = [index + 2]
        elif opcode in (BPF_CALL, 0x8d):
            edges = [index + 1]
        elif opcode & 0x07 in (5, 6):
            displacement = immediate if opcode == 0x06 else offset
            edges = [index + 1 + displacement]
            if opcode & 0xf0:
                edges.append(index + 1)
        else:
            edges = [index + 1]
        if any(edge != count and edge not in starts for edge in edges):
            fail("canonical BPF inlined countdown edge is not an instruction")
        successors[index] = edges

    candidates = []
    for backedge in sorted(starts):
        if backedge < 5:
            continue
        opcode, registers, offset, immediate = struct.unpack_from(
            "<BBhi", body, backedge * 8)
        predicate_register = registers & 15
        loop_start = backedge + 1 + offset
        initialization = loop_start - 1
        increment = backedge - 4
        if (opcode != BPF_JNE_IMM or registers >> 4 or offset >= 0 or
                immediate != 1 or not 0 <= predicate_register <= 9 or
                initialization not in starts or increment <= loop_start or
                not {increment, backedge - 3, backedge - 2, backedge - 1,
                     backedge} <= starts):
            continue
        initialization_instruction = struct.unpack_from(
            "<BBhi", body, initialization * 8)
        counter_register = initialization_instruction[1] & 15
        if (initialization_instruction[0] != BPF_MOV64_IMM or
                initialization_instruction[1] >> 4 or
                initialization_instruction[2] or
                not 6 <= counter_register <= 9 or
                not -4096 <= initialization_instruction[3] <= -1 or
                counter_register == predicate_register or
                struct.unpack_from(
                    "<BBhi", body, increment * 8) != (
                        BPF_ADD64_IMM, counter_register, 0, 1) or
                struct.unpack_from(
                    "<BBhi", body, (backedge - 3) * 8) != (
                        BPF_MOV64_IMM, predicate_register, 0, 1) or
                struct.unpack_from(
                    "<BBhi", body, (backedge - 2) * 8) != (
                        BPF_JEQ_IMM, counter_register, 1, 0) or
                struct.unpack_from(
                    "<BBhi", body, (backedge - 1) * 8) != (
                        BPF_MOV64_IMM, predicate_register, 0, 0)):
            continue

        members = {member for member in starts
                   if loop_start <= member <= backedge}
        if (successors[initialization] != [loop_start] or
                set(successors[backedge]) != {loop_start, backedge + 1} or
                any(edge <= member or edge not in members
                    for member in members if member != backedge
                    for edge in successors[member]) or
                [(source, target)
                 for source in sorted(starts - members)
                 for target in successors[source] if target in members] !=
                [(initialization, loop_start)] or
                not register_survives_in_body(
                    body, initialization, increment, counter_register)):
            continue
        reached = set()
        pending = [loop_start]
        while pending:
            member = pending.pop()
            if member in reached:
                continue
            if member not in members:
                continue
            reached.add(member)
            pending.extend(edge for edge in successors[member]
                           if edge in members)
        if reached != members:
            continue
        candidates.append({
            "initialization": initialization,
            "body_start": loop_start,
            "body_end": increment,
            "body_instruction_count": sum(
                loop_start <= member < increment for member in starts),
            "increment": increment,
            "backedge": backedge,
            "predicate_register": predicate_register,
            "initial_value": -initialization_instruction[3],
        })
    return candidates


def project_inlined_constant_countdown_loops(
        program: bytearray, owners: Sequence[Mapping[str, Any]],
        entry_offsets: Mapping[str, int], body_offsets: Mapping[str, int],
        relations: Sequence[Mapping[str, Any]], excluded_backedges: set[int],
        sidecar_sha256: str, llvm_sha256: str) -> list[dict[str, Any]]:
    """Project exact source-authenticated countdowns after call inlining."""
    owners_by_alias: dict[str, dict[str, Mapping[str, Any]]] = \
        collections.defaultdict(dict)
    for owner in owners:
        for alias in owner.get("aliases", []):
            owners_by_alias[alias][owner["id"]] = owner
    relations_by_owner: dict[
        str, list[tuple[Mapping[str, Any], str]]] = \
        collections.defaultdict(list)
    for relation in relations:
        if not relation["body_call_inlined"]:
            continue
        matches = list(owners_by_alias.get(relation["function"], {}).values())
        if not matches:
            continue
        callees = list(owners_by_alias.get(
            relation["body_call_function"], {}).values())
        if len(matches) != 1 or len(callees) != 1:
            fail("LLVM inlined countdown component identity is not unique")
        relations_by_owner[matches[0]["id"]].append(
            (relation, callees[0]["id"]))

    projections = []
    projected_backedges: set[int] = set()
    for owner in owners:
        owner_relations = relations_by_owner.get(owner["id"], [])
        if not owner_relations:
            continue
        output_start = body_offsets[owner["id"]]
        instruction_base = output_start // 8
        body = bytes(program[output_start:output_start + owner["bytes"]])
        candidates_by_initial: dict[int, list[dict[str, int]]] = \
            collections.defaultdict(list)
        for candidate in bpf_inlined_constant_countdown_candidates(body):
            candidates_by_initial[candidate["initial_value"]].append(candidate)
        relations_by_initial: dict[
            int, list[tuple[Mapping[str, Any], str]]] = \
            collections.defaultdict(list)
        for relation, callee_identity in owner_relations:
            relations_by_initial[relation["initial_value"]].append(
                (relation, callee_identity))
        for initial_value, grouped_relations in relations_by_initial.items():
            grouped_relations.sort(
                key=lambda value: value[0]["backedge_instruction_ordinal"])
            candidates = sorted(candidates_by_initial.get(initial_value, []),
                                key=lambda value: value["backedge"])
            if len(candidates) != len(grouped_relations):
                if candidates:
                    fail(
                        "LLVM inlined countdown BPF mapping is ambiguous: "
                        f"component={owner['id']} initial={initial_value} "
                        f"relations={len(grouped_relations)} "
                        f"candidates={len(candidates)}")
                continue
            for (relation, callee_identity), candidate in zip(
                    grouped_relations, candidates):
                global_backedge = instruction_base + candidate["backedge"]
                if (global_backedge in excluded_backedges or
                        global_backedge in projected_backedges):
                    fail("LLVM inlined countdown BPF backedge is duplicated")
                original = body[
                    candidate["backedge"] * 8:
                    (candidate["backedge"] + 1) * 8]
                predicate_register = candidate["predicate_register"]
                specialized = struct.pack(
                    "<BBhi", BPF_MOV64_REG,
                    predicate_register | predicate_register << 4, 0, 0)
                place = output_start + candidate["backedge"] * 8
                program[place:place + 8] = specialized
                projected_backedges.add(global_backedge)
                inline_identity = source_component.stable_id(
                    "upstream-verifier-llvm-nested-countdown-callsite-inline-v1",
                    relation["identity"], owner["id"], callee_identity,
                    sidecar_sha256, llvm_sha256)
                projections.append({
                    "identity": source_component.stable_id(
                        "upstream-verifier-llvm-inlined-constant-countdown-v1",
                        relation["identity"], owner["id"], callee_identity,
                        inline_identity, sidecar_sha256, llvm_sha256, original,
                        specialized),
                    "source_relation_identity": relation["identity"],
                    "source_relation": dict(relation),
                    "source_sidecar_sha256": sidecar_sha256,
                    "resolved_llvm_sha256": llvm_sha256,
                    "component_identity": owner["id"],
                    "body_call_component_identity": callee_identity,
                    "body_call_binding_identity": inline_identity,
                    "body_call_binding_kind":
                        "llvm-callsite-always-inline",
                    "body_call_target_instruction":
                        entry_offsets[callee_identity] // 8,
                    "inlined_body_start_instruction":
                        instruction_base + candidate["body_start"],
                    "inlined_body_end_instruction":
                        instruction_base + candidate["body_end"],
                    "inlined_body_instruction_count":
                        candidate["body_instruction_count"],
                    "countdown_initialization_instruction":
                        instruction_base + candidate["initialization"],
                    "countdown_increment_instruction":
                        instruction_base + candidate["increment"],
                    "backedge_instruction": global_backedge,
                    "loop_start_instruction":
                        instruction_base + candidate["body_start"],
                    "initial_value": relation["initial_value"],
                    "body_call_argument": relation["body_call_argument"],
                    "verifier_backedge_executions": 0,
                    "original_canonical_backedge_bpf_hex": original.hex(),
                    "verifier_projected_backedge_bpf_hex": specialized.hex(),
                    "verifier_projection":
                        "single-pass-llvm-authenticated-inlined-countdown",
                    "runtime_semantics": "exact-inlined-callee-body",
                    "publication_requires_exact_native_control_flow_restoration":
                        True,
                    "native_fallback": 0,
                })
    return projections


def bpf_conditional_cycle_backedges(body: bytes) -> list[dict[str, Any]]:
    """Find reachable single-backedge conditional BPF cycle regions."""
    if not body or len(body) & 7:
        fail("canonical BPF conditional cycle is not instruction aligned")
    count = len(body) // 8
    starts: set[int] = set()
    index = 0
    while index < count:
        starts.add(index)
        if body[index * 8] == BPF_LDDW:
            if index + 1 >= count:
                fail("canonical BPF conditional cycle LDDW is truncated")
            index += 2
        else:
            index += 1

    successors: dict[int, list[int]] = {}
    predecessors: dict[int, list[int]] = collections.defaultdict(list)
    for index in sorted(starts):
        opcode, _, offset, immediate = struct.unpack_from(
            "<BBhi", body, index * 8)
        if opcode == BPF_EXIT:
            edges: list[int] = []
        elif opcode == BPF_LDDW:
            edges = [index + 2]
        elif opcode in (BPF_CALL, 0x8d):
            edges = [index + 1]
        elif opcode & 0x07 in (5, 6):
            displacement = immediate if opcode == 0x06 else offset
            edges = [index + 1 + displacement]
            if opcode & 0xf0:
                edges.append(index + 1)
        else:
            edges = [index + 1]
        if any(edge != count and edge not in starts for edge in edges):
            fail("canonical BPF conditional cycle edge is not an instruction")
        successors[index] = edges
        for edge in edges:
            if edge != count:
                predecessors[edge].append(index)

    reachable: set[int] = set()
    pending = [0]
    while pending:
        index = pending.pop()
        if index == count or index in reachable:
            continue
        if index not in starts:
            fail("canonical BPF conditional cycle reachability is malformed")
        reachable.add(index)
        pending.extend(successors[index])

    candidates = []
    for backedge in sorted(reachable):
        opcode, registers, offset, immediate = struct.unpack_from(
            "<BBhi", body, backedge * 8)
        displacement = immediate if opcode == 0x06 else offset
        target = backedge + 1 + displacement
        if (opcode in (BPF_CALL, 0x8d) or opcode & 0x07 not in (5, 6) or
                not opcode & 0xf0 or displacement >= 0 or
                target not in starts or backedge + 1 not in starts or
                registers & 15 > 9):
            continue
        forward: set[int] = set()
        pending = [target]
        while pending:
            index = pending.pop()
            if index == count or index in forward:
                continue
            forward.add(index)
            pending.extend(successors[index])
        reverse: set[int] = set()
        pending = [target]
        while pending:
            index = pending.pop()
            if index in reverse:
                continue
            reverse.add(index)
            pending.extend(predecessors[index])
        members = forward & reverse
        if (backedge not in members or backedge + 1 in members or
                target not in members):
            continue
        backward_edges = [
            (source, destination)
            for source in sorted(members)
            for destination in successors[source]
            if destination in members and destination <= source]
        if backward_edges != [(backedge, target)]:
            continue
        entry_edge_count = sum(
            source in reachable and source not in members
            for member in members for source in predecessors[member])
        exit_edge_count = sum(
            destination == count or destination not in members
            for member in members for destination in successors[member])
        if not entry_edge_count or not exit_edge_count:
            continue
        candidates.append({
            "backedge": backedge,
            "target": target,
            "member_instructions": sorted(members),
            "loop_instruction_count": len(members),
            "entry_edge_count": entry_edge_count,
            "exit_edge_count": exit_edge_count,
            "condition_register": registers & 15,
        })
    return candidates


def project_enclosing_countdown_cycles(
        program: bytearray, owners: Sequence[Mapping[str, Any]],
        body_offsets: Mapping[str, int], relations: Sequence[Mapping[str, Any]],
        countdown_projections: Sequence[Mapping[str, Any]],
        excluded_backedges: set[int], sidecar_sha256: str,
        llvm_sha256: str) -> list[dict[str, Any]]:
    """Project conditional cycles enclosing authenticated countdown loops."""
    owners_by_alias: dict[str, dict[str, Mapping[str, Any]]] = \
        collections.defaultdict(dict)
    for owner in owners:
        for alias in owner.get("aliases", []):
            owners_by_alias[alias][owner["id"]] = owner
    projections_by_relation: dict[str, Mapping[str, Any]] = {}
    for projection in countdown_projections:
        identity = projection["source_relation_identity"]
        if identity in projections_by_relation:
            fail("LLVM countdown projection relation is duplicated")
        projections_by_relation[identity] = projection

    groups: dict[
        tuple[str, str], list[tuple[Mapping[str, Any], Mapping[str, Any]]]] = \
        collections.defaultdict(list)
    for relation in relations:
        if (not relation["enclosing_cycle"] or
                relation["enclosing_backedge_kind"] != "conditional" or
                relation["identity"] not in projections_by_relation):
            continue
        matches = list(owners_by_alias.get(relation["function"], {}).values())
        if not matches:
            continue
        if len(matches) != 1:
            fail("LLVM enclosing countdown component identity is not unique")
        groups[(matches[0]["id"], relation["enclosing_relation_identity"])] \
            .append((relation, projections_by_relation[relation["identity"]]))

    projected_backedges: set[int] = set()
    projections = []
    for (owner_identity, enclosing_identity), grouped_relations in \
            sorted(groups.items()):
        owner = next(value for value in owners
                     if value["id"] == owner_identity)
        signature = {
            (relation["enclosing_header_instruction_ordinal"],
             relation["enclosing_backedge_instruction_ordinal"],
             relation["enclosing_backedge_successor_index"],
             relation["enclosing_loop_block_count"],
             relation["enclosing_loop_entry_edge_count"],
             relation["enclosing_loop_exit_edge_count"])
            for relation, _ in grouped_relations}
        if len(signature) != 1:
            fail("LLVM enclosing countdown relation identity is ambiguous")
        source_signature = next(iter(signature))
        output_start = body_offsets[owner_identity]
        instruction_base = output_start // 8
        body = bytes(program[output_start:output_start + owner["bytes"]])
        anchors = {
            projection["countdown_initialization_instruction"] -
            instruction_base
            for _, projection in grouped_relations}
        candidates = [
            candidate for candidate in bpf_conditional_cycle_backedges(body)
            if anchors <= set(candidate["member_instructions"]) and
            candidate["entry_edge_count"] == source_signature[4] and
            candidate["exit_edge_count"] == source_signature[5]]
        if not candidates:
            continue
        if len(candidates) != 1:
            fail("LLVM enclosing countdown BPF mapping is ambiguous")
        candidate = candidates[0]
        global_backedge = instruction_base + candidate["backedge"]
        if (global_backedge in excluded_backedges or
                global_backedge in projected_backedges):
            fail("LLVM enclosing countdown BPF backedge is duplicated")
        original = body[
            candidate["backedge"] * 8:(candidate["backedge"] + 1) * 8]
        condition_register = candidate["condition_register"]
        specialized = struct.pack(
            "<BBhi", BPF_MOV64_REG,
            condition_register | condition_register << 4, 0, 0)
        place = output_start + candidate["backedge"] * 8
        program[place:place + 8] = specialized
        projected_backedges.add(global_backedge)
        source_relation_identities = sorted(
            relation["identity"] for relation, _ in grouped_relations)
        nested_projection_identities = sorted(
            projection["identity"] for _, projection in grouped_relations)
        projections.append({
            "identity": source_component.stable_id(
                "upstream-verifier-llvm-enclosing-countdown-cycle-v1",
                enclosing_identity, owner_identity, source_relation_identities,
                nested_projection_identities, sidecar_sha256, llvm_sha256,
                original, specialized),
            "source_enclosing_relation_identity": enclosing_identity,
            "source_relation_identities": source_relation_identities,
            "nested_countdown_projection_identities":
                nested_projection_identities,
            "source_sidecar_sha256": sidecar_sha256,
            "resolved_llvm_sha256": llvm_sha256,
            "component_identity": owner_identity,
            "source_enclosing_header_instruction_ordinal":
                source_signature[0],
            "source_enclosing_backedge_instruction_ordinal":
                source_signature[1],
            "source_enclosing_backedge_successor_index": source_signature[2],
            "source_enclosing_loop_block_count": source_signature[3],
            "bpf_loop_instruction_count":
                candidate["loop_instruction_count"],
            "bpf_loop_entry_edge_count": candidate["entry_edge_count"],
            "bpf_loop_exit_edge_count": candidate["exit_edge_count"],
            "loop_start_instruction":
                instruction_base + candidate["target"],
            "backedge_instruction": global_backedge,
            "verifier_backedge_executions": 0,
            "original_canonical_backedge_bpf_hex": original.hex(),
            "verifier_projected_backedge_bpf_hex": specialized.hex(),
            "verifier_projection":
                "single-pass-llvm-authenticated-enclosing-countdown-cycle",
            "publication_requires_exact_native_control_flow_restoration":
                True,
            "native_fallback": 0,
        })
    return projections


def project_constant_countdown_loops(
        program: bytearray, owners: Sequence[Mapping[str, Any]],
        entry_offsets: Mapping[str, int], body_offsets: Mapping[str, int],
        calls: Sequence[Mapping[str, Any]],
        relations: Sequence[Mapping[str, Any]],
        excluded_backedges: set[int], sidecar_sha256: str,
        llvm_sha256: str) -> list[dict[str, Any]]:
    """Suppress exact LLVM-authenticated finite countdown backedges.

    The pinned BPF backend lowers the five-instruction LLVM loop to a negative
    counter, one constant-argument call, and an i1-materialized backedge. The
    upstream verifier may enumerate every iteration when the loop is nested in
    a larger control-flow path. Project only that exact lowering to one pass
    and retain the original backedge as a publication obligation.
    """
    owners_by_alias: dict[str, dict[str, Mapping[str, Any]]] = \
        collections.defaultdict(dict)
    for owner in owners:
        for alias in owner.get("aliases", []):
            owners_by_alias[alias][owner["id"]] = owner
    owners_by_entry: dict[int, list[Mapping[str, Any]]] = \
        collections.defaultdict(list)
    for owner in owners:
        owners_by_entry[entry_offsets[owner["id"]] // 8].append(owner)
    relations_by_owner: dict[
        str, list[tuple[Mapping[str, Any], str]]] = \
        collections.defaultdict(list)
    for relation in relations:
        if relation["body_call_inlined"]:
            continue
        matches = list(owners_by_alias.get(relation["function"], {}).values())
        if not matches:
            continue
        if len(matches) != 1:
            fail("LLVM constant countdown component is not unique")
        callees = list(owners_by_alias.get(
            relation["body_call_function"], {}).values())
        if not callees:
            continue
        if len(callees) != 1:
            fail("LLVM constant countdown callee component is not unique")
        relations_by_owner[matches[0]["id"]].append(
            (relation, callees[0]["id"]))

    calls_by_instruction: dict[int, list[Mapping[str, Any]]] = \
        collections.defaultdict(list)
    for binding in calls:
        instruction = binding.get("instruction")
        if isinstance(instruction, int) and not isinstance(instruction, bool):
            calls_by_instruction[instruction].append(binding)

    projections = []
    projected_backedges: set[int] = set()
    for owner in owners:
        owner_relations = relations_by_owner.get(owner["id"], [])
        if not owner_relations:
            continue
        output_start = body_offsets[owner["id"]]
        instruction_base = output_start // 8
        body = bytes(program[output_start:output_start + owner["bytes"]])
        instruction_count = len(body) // 8
        candidates_by_key: dict[
            tuple[int, int, str], list[dict[str, Any]]] = \
            collections.defaultdict(list)
        for initial in range(max(0, instruction_count - 7)):
            instructions = [
                struct.unpack_from("<BBhi", body, (initial + offset) * 8)
                for offset in range(8)]
            initialization, argument, call, increment, true_value, condition, \
                false_value, backedge = instructions
            counter_register = initialization[1] & 15
            predicate_register = true_value[1] & 15
            if (initialization[0] != BPF_MOV64_IMM or
                    initialization[1] >> 4 or initialization[2] or
                    not 6 <= counter_register <= 9 or
                    not -4096 <= initialization[3] <= -1 or
                    argument[0] != BPF_MOV64_IMM or argument[1] != 1 or
                    argument[2] or not 0 <= argument[3] <= 0x7fffffff or
                    call[0] != BPF_CALL or call[1] & 15 or
                    call[1] >> 4 not in (0, BPF_PSEUDO_CALL) or call[2] or
                    increment != (
                        BPF_ADD64_IMM, counter_register, 0, 1) or
                    true_value != (
                        BPF_MOV64_IMM, predicate_register, 0, 1) or
                    not 0 <= predicate_register <= 9 or
                    predicate_register == counter_register or
                    condition != (
                        BPF_JEQ_IMM, counter_register, 1, 0) or
                    false_value != (
                        BPF_MOV64_IMM, predicate_register, 0, 0) or
                    backedge != (
                        BPF_JNE_IMM, predicate_register, -7, 1)):
                continue
            global_call = instruction_base + initial + 2
            call_bindings = calls_by_instruction.get(global_call, [])
            call_bytes = body[(initial + 2) * 8:(initial + 3) * 8]
            if call[1] >> 4 == BPF_PSEUDO_CALL:
                if call_bindings:
                    fail("LLVM constant countdown direct call is ambiguous")
                target_instruction = global_call + 1 + call[3]
                target_owners = owners_by_entry.get(target_instruction, [])
                if len(target_owners) > 1:
                    fail("LLVM constant countdown direct target is ambiguous")
                if not target_owners:
                    continue
                target_identity = target_owners[0]["id"]
                binding_kind = "packed-bpf-pseudo-component-call"
                relocation_id = None
                binding_identity = source_component.stable_id(
                    "upstream-verifier-packed-component-call-v1",
                    owner["id"], global_call, target_identity,
                    target_instruction, call_bytes)
            else:
                if call != (BPF_CALL, 0, 0, BPF_FUNC_KTIME_GET_NS):
                    continue
                if len(call_bindings) > 1:
                    fail("LLVM constant countdown call binding is ambiguous")
                if (not call_bindings or
                        call_bindings[0].get("binding_kind") !=
                        "generated-component-call-relocation" or
                        not isinstance(call_bindings[0].get(
                            "target_component_identity"), str) or
                        not call_bindings[0]["target_component_identity"] or
                        call_bindings[0]["target_component_identity"] not in
                        entry_offsets or
                        not isinstance(call_bindings[0].get("relocation_id"),
                                       str) or
                        not call_bindings[0]["relocation_id"]):
                    continue
                call_binding = call_bindings[0]
                target_identity = call_binding["target_component_identity"]
                binding_kind = call_binding["binding_kind"]
                relocation_id = call_binding["relocation_id"]
                binding_identity = relocation_id
                target_instruction = entry_offsets[target_identity] // 8
            candidates_by_key[
                (-initialization[3], argument[3],
                 target_identity)].append({
                    "initialization": initial,
                    "call": initial + 2,
                    "increment": initial + 3,
                    "backedge": initial + 7,
                    "predicate_register": predicate_register,
                    "call_binding_identity": binding_identity,
                    "call_binding_kind": binding_kind,
                    "call_relocation_id": relocation_id,
                    "call_target_instruction": target_instruction,
                    "original_call_bpf_hex": call_bytes.hex(),
                })

        relations_by_key: dict[
            tuple[int, int, str], list[Mapping[str, Any]]] = \
            collections.defaultdict(list)
        for relation, callee_identity in owner_relations:
            relations_by_key[(relation["initial_value"],
                              relation["body_call_argument"],
                              callee_identity)].append(relation)
        for key, grouped_relations in relations_by_key.items():
            grouped_relations.sort(
                key=lambda value: value["backedge_instruction_ordinal"])
            candidates = sorted(
                candidates_by_key.get(key, []),
                key=lambda value: value["backedge"])
            if len(candidates) != len(grouped_relations):
                if candidates:
                    fail(
                        "LLVM constant countdown BPF mapping is ambiguous: "
                        f"component={owner['id']} initial={key[0]} "
                        f"argument={key[1]} callee={key[2]} "
                        f"relations={len(grouped_relations)} "
                        f"candidates={len(candidates)}")
                continue
            for relation, candidate in zip(grouped_relations, candidates):
                callee_identity = key[2]
                global_backedge = instruction_base + candidate["backedge"]
                if (global_backedge in excluded_backedges or
                        global_backedge in projected_backedges):
                    fail("LLVM constant countdown BPF backedge is duplicated")
                original = body[
                    candidate["backedge"] * 8:
                    (candidate["backedge"] + 1) * 8]
                predicate_register = candidate["predicate_register"]
                specialized = struct.pack(
                    "<BBhi", BPF_MOV64_REG,
                    predicate_register | predicate_register << 4, 0, 0)
                place = output_start + candidate["backedge"] * 8
                program[place:place + 8] = specialized
                projected_backedges.add(global_backedge)
                projections.append({
                    "identity": source_component.stable_id(
                        "upstream-verifier-llvm-constant-countdown-v1",
                        relation["identity"], owner["id"], callee_identity,
                        candidate["call_binding_identity"], sidecar_sha256,
                        llvm_sha256, original, specialized),
                    "source_relation_identity": relation["identity"],
                    "source_relation": dict(relation),
                    "source_sidecar_sha256": sidecar_sha256,
                    "resolved_llvm_sha256": llvm_sha256,
                    "component_identity": owner["id"],
                    "body_call_component_identity": callee_identity,
                    "body_call_binding_identity":
                        candidate["call_binding_identity"],
                    "body_call_binding_kind":
                        candidate["call_binding_kind"],
                    "body_call_relocation_id":
                        candidate["call_relocation_id"],
                    "body_call_target_instruction":
                        candidate["call_target_instruction"],
                    "original_body_call_bpf_hex":
                        candidate["original_call_bpf_hex"],
                    "countdown_initialization_instruction":
                        instruction_base + candidate["initialization"],
                    "body_call_instruction":
                        instruction_base + candidate["call"],
                    "countdown_increment_instruction":
                        instruction_base + candidate["increment"],
                    "backedge_instruction": global_backedge,
                    "loop_start_instruction":
                        instruction_base + candidate["initialization"] + 1,
                    "initial_value": relation["initial_value"],
                    "body_call_argument": relation["body_call_argument"],
                    "verifier_backedge_executions": 0,
                    "original_canonical_backedge_bpf_hex": original.hex(),
                    "verifier_projected_backedge_bpf_hex":
                        specialized.hex(),
                    "verifier_projection":
                        "single-pass-llvm-authenticated-constant-countdown",
                    "publication_requires_exact_native_control_flow_restoration":
                        True,
                    "native_fallback": 0,
                })
    return projections


def authenticate_nested_countdown_call_inlinings(
        program: bytes, owners: Sequence[Mapping[str, Any]],
        entry_offsets: Mapping[str, int], body_offsets: Mapping[str, int],
        calls: Sequence[Mapping[str, Any]],
        relations: Sequence[Mapping[str, Any]], sidecar_sha256: str,
        llvm_sha256: str) -> list[dict[str, Any]]:
    """Bind LLVM-inlined nested countdown calls to an absent BPF call edge."""
    owners_by_alias: dict[str, dict[str, Mapping[str, Any]]] = \
        collections.defaultdict(dict)
    for owner in owners:
        for alias in owner.get("aliases", []):
            owners_by_alias[alias][owner["id"]] = owner
    calls_by_instruction: dict[int, list[Mapping[str, Any]]] = \
        collections.defaultdict(list)
    for binding in calls:
        instruction = binding.get("instruction")
        if isinstance(instruction, int) and not isinstance(instruction, bool):
            calls_by_instruction[instruction].append(binding)

    records = []
    for relation in relations:
        if not relation["body_call_inlined"]:
            continue
        caller_matches = list(
            owners_by_alias.get(relation["function"], {}).values())
        callee_matches = list(owners_by_alias.get(
            relation["body_call_function"], {}).values())
        if not caller_matches:
            continue
        if len(caller_matches) != 1 or len(callee_matches) != 1:
            fail("LLVM nested countdown inline binding is not unique")
        caller = caller_matches[0]
        callee = callee_matches[0]
        output_start = body_offsets[caller["id"]]
        instruction_base = output_start // 8
        body = bytes(program[output_start:output_start + caller["bytes"]])
        remaining_calls = []
        index = 0
        while index < len(body) // 8:
            opcode, registers, offset, immediate = struct.unpack_from(
                "<BBhi", body, index * 8)
            if opcode == BPF_LDDW:
                index += 2
                continue
            if opcode == BPF_CALL:
                global_instruction = instruction_base + index
                target_identity = None
                if registers >> 4 == BPF_PSEUDO_CALL:
                    target = global_instruction + 1 + immediate
                    if target == entry_offsets[callee["id"]] // 8:
                        target_identity = callee["id"]
                for binding in calls_by_instruction.get(
                        global_instruction, []):
                    if binding.get("target_component_identity") == \
                            callee["id"]:
                        if target_identity is not None:
                            fail("LLVM nested countdown inline call is ambiguous")
                        target_identity = callee["id"]
                if target_identity is not None:
                    remaining_calls.append(global_instruction)
            index += 1
        if remaining_calls:
            fail("LLVM nested countdown callsite was not inlined")
        records.append({
            "identity": source_component.stable_id(
                "upstream-verifier-llvm-nested-countdown-callsite-inline-v1",
                relation["identity"], caller["id"], callee["id"],
                sidecar_sha256, llvm_sha256),
            "source_relation_identity": relation["identity"],
            "source_relation": dict(relation),
            "source_sidecar_sha256": sidecar_sha256,
            "resolved_llvm_sha256": llvm_sha256,
            "caller_component_identity": caller["id"],
            "inlined_callee_component_identity": callee["id"],
            "source_caller_callee_call_count":
                relation["caller_callee_call_count"],
            "canonical_remaining_direct_call_count": 0,
            "verifier_transform": "llvm-callsite-always-inline",
            "runtime_semantics": "exact-inlined-callee-body",
            "native_fallback": 0,
        })
    return records


def project_koperation_induction_loops(
        program: bytearray, owners: Sequence[Mapping[str, Any]],
        body_offsets: Mapping[str, int],
        calls: Sequence[Mapping[str, Any]],
        relations: Sequence[Mapping[str, Any]],
        provider_semantics: Mapping[str, Mapping[str, Any]],
        sidecar_sha256: str, llvm_sha256: str) -> list[dict[str, Any]]:
    """Suppress only exact source-authenticated KOperation loop backedges.

    The scalar verifier placeholder for a hash-bound native KOperation cannot
    expose its progress semantics to the upstream verifier.  This recognizes
    the exact canonical BPF lowering of a bounded u32 induction relation,
    projects its remaining backedge to one pass, and records the exact native
    restoration obligation.  No KOperation result or pointer identity is
    inferred here.
    """
    expected_template = "tzcnt $1,$0"
    expected_constraints = "=r,r,~{dirflag},~{fpsr},~{flags}"
    expected_template_sha256 = source_component.sha256_bytes(
        expected_template.encode())

    owners_by_alias: dict[str, dict[str, Mapping[str, Any]]] = \
        collections.defaultdict(dict)
    for owner in owners:
        for alias in owner.get("aliases", []):
            owners_by_alias[alias][owner["id"]] = owner
    relations_by_owner: dict[str, list[Mapping[str, Any]]] = \
        collections.defaultdict(list)
    for relation in relations:
        matches = list(owners_by_alias.get(relation["function"], {}).values())
        if not matches:
            continue
        if len(matches) != 1:
            fail("LLVM KOperation induction component is not unique")
        relations_by_owner[matches[0]["id"]].append(relation)

    projections = []
    projected_backedges: set[int] = set()
    for owner in owners:
        owner_relations = sorted(
            relations_by_owner.get(owner["id"], []),
            key=lambda value: value["progress_call_instruction_ordinal"])
        if not owner_relations:
            continue
        output_start = body_offsets[owner["id"]]
        instruction_base = output_start // 8
        instruction_count = owner["bytes"] // 8
        owner_bindings = sorted((
            binding for binding in calls
            if binding.get("verifier_result_classification") ==
            "scalar-address-offset" and
            instruction_base <= binding.get("instruction", -1) <
            instruction_base + instruction_count and
            binding.get("publication_requires_hash_bound_native_emit") is True
        ), key=lambda value: value["instruction"])
        if len(owner_bindings) != len(owner_relations):
            continue
        pairs = list(zip(owner_relations, owner_bindings))
        if any(
                binding.get("descriptor_identities") !=
                [relation["descriptor_identity"]] or
                not isinstance(provider_semantics.get(
                    binding.get("provider_id")), Mapping) or
                provider_semantics[binding["provider_id"]].get(
                    "descriptor_identity") != relation["descriptor_identity"] or
                provider_semantics[binding["provider_id"]].get("abi") !=
                "direct" or
                provider_semantics[binding["provider_id"]].get("signature") !=
                "i64(i64)" or
                provider_semantics[binding["provider_id"]].get("symbol") !=
                relation["callee_function"] or
                provider_semantics[binding["provider_id"]].get("template") !=
                expected_template or
                provider_semantics[binding["provider_id"]].get(
                    "template_sha256") != expected_template_sha256 or
                provider_semantics[binding["provider_id"]].get("constraints") !=
                expected_constraints or
                provider_semantics[binding["provider_id"]].get(
                    "qualifiers") != ""
                for relation, binding in pairs):
            continue

        for relation, binding in pairs:
            body = bytes(program[
                output_start:output_start + owner["bytes"]])
            call = binding["instruction"] - instruction_base
            if not 0 <= call + 5 < instruction_count:
                continue
            call_instruction = struct.unpack_from("<BBhi", body, call * 8)
            result_move = struct.unpack_from(
                "<BBhi", body, (call + 1) * 8)
            induction_register = result_move[1] & 15
            if (call_instruction != (BPF_MOV64_IMM, 0, 0, 0) or
                    result_move != (
                        BPF_MOV64_REG, induction_register, 0, 0) or
                    not 1 <= induction_register <= 9):
                continue
            compare_move = struct.unpack_from(
                "<BBhi", body, (call + 2) * 8)
            compare_register = compare_move[1] & 15
            if (compare_move != (
                    BPF_MOV64_REG,
                    compare_register | induction_register << 4, 0, 0) or
                    not 0 <= compare_register <= 9 or
                    struct.unpack_from("<BBhi", body, (call + 3) * 8) != (
                        BPF_LSH64_IMM, compare_register, 0, 32) or
                    struct.unpack_from("<BBhi", body, (call + 4) * 8) != (
                        BPF_RSH64_IMM, compare_register, 0, 32)):
                continue
            bound_check = struct.unpack_from(
                "<BBhi", body, (call + 5) * 8)
            if (bound_check[0] != BPF_JGT_IMM or
                    bound_check[1] != compare_register or
                    bound_check[2] <= 0 or
                    bound_check[3] != relation["inclusive_upper_bound"]):
                continue
            exit_instruction = call + 6 + bound_check[2]
            if not call + 6 < exit_instruction <= instruction_count:
                continue
            candidates = []
            for backedge in range(call + 6, exit_instruction):
                opcode, registers, offset, immediate = struct.unpack_from(
                    "<BBhi", body, backedge * 8)
                if (opcode != BPF_JGT_REG or offset >= 0 or immediate or
                        registers >> 4 != induction_register or
                        backedge + 1 != exit_instruction or
                        backedge < 3):
                    continue
                loop_start = backedge + 1 + offset
                if (not 0 <= loop_start <= call or
                        struct.unpack_from(
                            "<BBhi", body, (backedge - 3) * 8) != (
                            BPF_ADD64_IMM, induction_register, 0,
                            relation["progress_increment"]) or
                        struct.unpack_from(
                            "<BBhi", body, (backedge - 2) * 8) != (
                            BPF_LSH64_IMM, induction_register, 0, 32) or
                        struct.unpack_from(
                            "<BBhi", body, (backedge - 1) * 8) != (
                            BPF_RSH64_IMM, induction_register, 0, 32)):
                    continue
                candidates.append((backedge, loop_start))
            if len(candidates) != 1:
                continue
            backedge, loop_start = candidates[0]
            global_backedge = instruction_base + backedge
            if global_backedge in projected_backedges:
                fail("LLVM KOperation induction BPF backedge is duplicated")
            original = body[backedge * 8:(backedge + 1) * 8]
            specialized = struct.pack(
                "<BBhi", BPF_MOV64_REG,
                induction_register | induction_register << 4, 0, 0)
            place = output_start + backedge * 8
            program[place:place + 8] = specialized
            projected_backedges.add(global_backedge)
            semantics = provider_semantics[binding["provider_id"]]
            projections.append({
                "identity": source_component.stable_id(
                    "upstream-verifier-llvm-koperation-induction-v1",
                    relation["identity"], owner["id"], binding["portal_identity"],
                    sidecar_sha256, llvm_sha256, original, specialized),
                "source_relation_identity": relation["identity"],
                "source_relation": dict(relation),
                "source_sidecar_sha256": sidecar_sha256,
                "resolved_llvm_sha256": llvm_sha256,
                "component_identity": owner["id"],
                "compiler_call_instruction": binding["instruction"],
                "portal_identity": binding["portal_identity"],
                "provider_identity": binding["provider_id"],
                "descriptor_identity": relation["descriptor_identity"],
                "native_template_sha256": semantics["template_sha256"],
                "backedge_instruction": global_backedge,
                "loop_start_instruction": instruction_base + loop_start,
                "inclusive_upper_bound": relation["inclusive_upper_bound"],
                "verifier_backedge_executions": 0,
                "original_canonical_backedge_bpf_hex": original.hex(),
                "verifier_projected_backedge_bpf_hex": specialized.hex(),
                "verifier_projection":
                    "single-pass-llvm-authenticated-koperation-induction",
                "publication_requires_hash_bound_native_emit": True,
                "publication_requires_exact_native_control_flow_restoration":
                    True,
                "native_fallback": 0,
            })
    return projections


def project_bounded_byte_scan_loops(
        program: bytearray, owners: Sequence[Mapping[str, Any]],
        body_offsets: Mapping[str, int], relations: Sequence[Mapping[str, Any]],
        excluded_backedges: set[int], sidecar_sha256: str,
        llvm_sha256: str) -> list[dict[str, Any]]:
    """Project an exact LLVM-authenticated bounded byte scan to one pass."""
    owners_by_alias: dict[str, dict[str, Mapping[str, Any]]] = \
        collections.defaultdict(dict)
    for owner in owners:
        for alias in owner.get("aliases", []):
            owners_by_alias[alias][owner["id"]] = owner
    by_owner: dict[str, list[Mapping[str, Any]]] = collections.defaultdict(list)
    for relation in relations:
        matches = list(owners_by_alias.get(relation["function"], {}).values())
        if not matches:
            continue
        if len(matches) != 1:
            fail("LLVM bounded byte scan component is not unique")
        by_owner[matches[0]["id"]].append(relation)

    projections = []
    projected: set[int] = set()
    for owner in owners:
        owner_relations = sorted(by_owner.get(owner["id"], []),
                                 key=lambda value:
                                 value["backedge_instruction_ordinal"])
        if not owner_relations:
            continue
        output_start = body_offsets[owner["id"]]
        base = output_start // 8
        body = bytes(program[output_start:output_start + owner["bytes"]])
        candidates = []
        for initial in range(max(0, len(body) // 8 - 13)):
            insn = [struct.unpack_from("<BBhi", body, (initial + i) * 8)
                    for i in range(14)]
            pointer = insn[0][1] >> 4
            result = insn[0][1] & 15
            bound = insn[1][1] & 15
            end = insn[2][1] & 15
            work = insn[4][1] & 15
            byte = insn[6][1] & 15
            if (insn[0] != (BPF_MOV64_REG, result | pointer << 4, 0, 0) or
                    insn[1] != (BPF_JEQ_IMM, bound, 11, 0) or
                    insn[2] != (BPF_MOV64_REG, end | pointer << 4, 0, 0) or
                    insn[3] != (BPF_ADD64_REG, end | bound << 4, 0, 0) or
                    insn[4] != (BPF_MOV64_REG, work | pointer << 4, 0, 0) or
                    insn[5] != (BPF_MOV64_REG, work | work << 4,
                                BPF_ADDR_SPACE_CAST, 1) or
                    insn[6] != (BPF_LDX_B, byte | work << 4, 0, 0) or
                    insn[7] != (BPF_MOV64_REG, result | work << 4, 0, 0) or
                    insn[8] != (BPF_JMP32_JEQ, byte, 4, 0) or
                    insn[9] != (BPF_ADD64_IMM, work, 0, 1) or
                    insn[10] != (BPF_ADD64_IMM, bound, 0, -1) or
                    insn[11] != (BPF_MOV64_REG, result | end << 4, 0, 0) or
                    insn[12] != (BPF_JNE_IMM, bound, -8, 0) or
                    insn[13] != (BPF_SUB64_REG, result | pointer << 4, 0, 0) or
                    len({pointer, result, bound, end, work, byte}) != 6 or
                    pointer != 1 or bound != 2 or result != 0):
                continue
            candidates.append(initial)
        if len(candidates) != len(owner_relations):
            if candidates:
                fail("LLVM bounded byte scan BPF mapping is ambiguous")
            continue
        for relation, initial in zip(owner_relations, candidates):
            local_backedge = initial + 12
            global_backedge = base + local_backedge
            if global_backedge in excluded_backedges or global_backedge in projected:
                fail("LLVM bounded byte scan BPF backedge is duplicated")
            original = body[local_backedge * 8:(local_backedge + 1) * 8]
            bound = struct.unpack_from("<BBhi", original)[1] & 15
            specialized = struct.pack(
                "<BBhi", BPF_MOV64_REG, bound | bound << 4, 0, 0)
            place = output_start + local_backedge * 8
            program[place:place + 8] = specialized
            projected.add(global_backedge)
            projections.append({
                "identity": source_component.stable_id(
                    "upstream-verifier-llvm-bounded-byte-scan-v1",
                    relation["identity"], owner["id"], sidecar_sha256,
                    llvm_sha256, original, specialized),
                "source_relation_identity": relation["identity"],
                "source_relation": dict(relation),
                "source_sidecar_sha256": sidecar_sha256,
                "resolved_llvm_sha256": llvm_sha256,
                "component_identity": owner["id"],
                "loop_start_instruction": base + initial + 4,
                "byte_load_instruction": base + initial + 6,
                "backedge_instruction": global_backedge,
                "original_canonical_backedge_bpf_hex": original.hex(),
                "verifier_projected_backedge_bpf_hex": specialized.hex(),
                "verifier_projection":
                    "single-pass-llvm-authenticated-bounded-byte-scan",
                "publication_requires_exact_native_control_flow_restoration":
                    True,
                "native_fallback": 0,
            })
    return projections


def project_bounded_koperation_word_scan_loops(
        program: bytearray, owners: Sequence[Mapping[str, Any]],
        body_offsets: Mapping[str, int], relations: Sequence[Mapping[str, Any]],
        compiler_calls: Sequence[Mapping[str, Any]], sidecar_sha256: str,
        llvm_sha256: str) -> list[dict[str, Any]]:
    """Project an LLVM-authenticated, KOperation-backed word scan once."""
    owners_by_alias: dict[str, dict[str, Mapping[str, Any]]] = \
        collections.defaultdict(dict)
    for owner in owners:
        for alias in owner.get("aliases", []):
            owners_by_alias[alias][owner["id"]] = owner
    calls = {record["instruction"]: record for record in compiler_calls}
    by_owner: dict[str, list[Mapping[str, Any]]] = collections.defaultdict(list)
    for relation in relations:
        matches = list(owners_by_alias.get(relation["function"], {}).values())
        if not matches:
            continue
        if len(matches) != 1:
            fail("LLVM bounded KOperation word scan component is not unique")
        by_owner[matches[0]["id"]].append(relation)

    projections = []
    for owner in owners:
        owner_relations = sorted(
            by_owner.get(owner["id"], []),
            key=lambda value: value["backedge_instruction_ordinal"])
        if not owner_relations:
            continue
        output_start = body_offsets[owner["id"]]
        base = output_start // 8
        body = bytes(program[output_start:output_start + owner["bytes"]])
        candidates = []
        for initial in range(max(0, len(body) // 8 - 20)):
            insn = [struct.unpack_from("<BBhi", body, (initial + i) * 8)
                    for i in range(20)]
            remaining = insn[1][1] & 15
            offset = insn[7][1] & 15
            word = insn[9][1] & 15
            status = insn[10][1] & 15
            combined = insn[12][1] & 15
            constant = insn[13][1] & 15
            mask = insn[18][1] >> 4
            call = calls.get(base + initial + 6)
            if (insn[0] != (BPF_JA, 0, 11, 0) or
                    insn[1] != (BPF_JLT_IMM, remaining, 28, 9) or
                    insn[6][0] != BPF_CALL or call is None or
                    call.get("descriptor_identities") != [
                        owner_relations[0]["koperation_descriptor_identity"]] or
                    call.get("provider_kind") != "verified-koperation-leaf" or
                    call.get("native_fallback") != 0 or
                    insn[7] != (BPF_ADD64_IMM, offset, 0, 8) or
                    insn[8] != (BPF_ADD64_IMM, remaining, 0, -8) or
                    insn[9] != (BPF_LDX_DW, word | BPF_REG_FP << 4, -32, 0) or
                    insn[10] != (BPF_LDX_W, status | BPF_REG_FP << 4, -24, 0) or
                    insn[11] != (BPF_JMP32_JEQ, status, 14, 1) or
                    insn[12] != (BPF_MOV64_REG, combined | word << 4, 0, 0) or
                    insn[13] != (BPF_LDDW, constant, 0, -16843009) or
                    insn[14] != (0, 0, 0, -16843010) or
                    insn[15] != (BPF_ADD64_REG,
                                 combined | constant << 4, 0, 0) or
                    insn[16] != (BPF_XOR64_IMM, word, 0, -1) or
                    insn[17] != (0x5f, word | combined << 4, 0, 0) or
                    insn[18][0] != 0x5f or (insn[18][1] & 15) != word or
                    insn[19] != (BPF_JEQ_IMM, word, -19, 0) or
                    status != combined or
                    len({remaining, offset, word, status,
                         constant, mask}) != 6):
                continue
            candidates.append(initial)
        if len(candidates) != len(owner_relations):
            if candidates:
                fail("LLVM bounded KOperation word scan BPF mapping is ambiguous")
            continue
        for relation, initial in zip(owner_relations, candidates):
            entry_skip = base + initial
            backedge = base + initial + 19
            original_skip = bytes(program[entry_skip * 8:(entry_skip + 1) * 8])
            original_backedge = bytes(program[backedge * 8:(backedge + 1) * 8])
            word = struct.unpack_from("<BBhi", original_backedge)[1] & 15
            projected_skip = struct.pack("<BBhi", BPF_JA, 0, 0, 0)
            projected_backedge = struct.pack(
                "<BBhi", BPF_MOV64_REG, word | word << 4, 0, 0)
            program[entry_skip * 8:(entry_skip + 1) * 8] = projected_skip
            program[backedge * 8:(backedge + 1) * 8] = projected_backedge
            projections.append({
                "identity": source_component.stable_id(
                    "upstream-verifier-llvm-bounded-koperation-word-scan-v1",
                    relation["identity"], owner["id"], sidecar_sha256,
                    llvm_sha256, original_skip, original_backedge,
                    projected_skip, projected_backedge),
                "source_relation_identity": relation["identity"],
                "source_relation": dict(relation),
                "source_sidecar_sha256": sidecar_sha256,
                "resolved_llvm_sha256": llvm_sha256,
                "component_identity": owner["id"],
                "entry_skip_instruction": entry_skip,
                "koperation_call_instruction": base + initial + 6,
                "backedge_instruction": backedge,
                "original_entry_skip_bpf_hex": original_skip.hex(),
                "original_backedge_bpf_hex": original_backedge.hex(),
                "verifier_projected_entry_skip_bpf_hex":
                    projected_skip.hex(),
                "verifier_projected_backedge_bpf_hex":
                    projected_backedge.hex(),
                "verifier_projection":
                    "single-pass-llvm-authenticated-koperation-word-scan",
                "publication_requires_exact_native_control_flow_restoration":
                    True,
                "native_fallback": 0,
            })
    return projections


def project_pointer_traversal_loops(
        program: bytearray, owners: Sequence[Mapping[str, Any]],
        body_offsets: Mapping[str, int],
        pointer_loads: Sequence[Mapping[str, Any]],
        calls: Sequence[Mapping[str, Any]],
        relations: Sequence[Mapping[str, Any]],
        excluded_backedges: set[int], sidecar_sha256: str,
        llvm_sha256: str) -> list[dict[str, Any]]:
    """Make LLVM-authenticated pointer traversals finite for verification.

    Typed pointer loads are projected to register copies for the upstream
    verifier.  A loop carried by such a load would otherwise have no visible
    progress.  The reachable canonical BPF CFG is partitioned into strongly
    connected components, and only the DFS feedback edges of a component that
    carries an LLVM-authenticated progress load are removed, so an
    unauthenticated cycle is never specialized.  Every removed or retargeted
    edge is pure control flow: it never writes a register, so a loop-carried or
    spilled pointer can never be retagged to a scalar.  Edges are retargeted,
    never deleted, to keep every component instruction reachable and verified,
    and a landing block may only read registers the original CFG already
    initializes at the jump.  The exact native-restoration obligation is
    recorded over every modified word.  Pointer identity is never inferred.
    """
    def reachable_instructions(body: bytes) -> set[int]:
        count = len(body) // 8
        starts = set(range(count)) - {
            index + 1 for index in range(count - 1)
            if body[index * 8] == BPF_LDDW}
        pending = [0]
        reached = set()
        while pending:
            index = pending.pop()
            if index in reached or index == count:
                continue
            if index not in starts:
                return set()
            reached.add(index)
            opcode, _, offset, _ = struct.unpack_from(
                "<BBhi", body, index * 8)
            if opcode == BPF_EXIT:
                successors = []
            elif opcode == BPF_LDDW:
                successors = [index + 2]
            elif opcode & 0x07 in (5, 6) and opcode not in (BPF_CALL, 0x8d):
                successors = [index + 1 + offset]
                if opcode & 0xf0:
                    successors.append(index + 1)
            else:
                successors = [index + 1]
            if any(not 0 <= successor <= count for successor in successors):
                return set()
            pending.extend(successors)
        return reached

    def must_initialized_registers(body: bytes) -> dict[int, set[int]]:
        """Return registers defined on every original CFG path to each insn."""
        count = len(body) // 8
        starts = set(range(count)) - {
            index + 1 for index in range(count - 1)
            if body[index * 8] == BPF_LDDW}

        def successors(index: int) -> list[int]:
            opcode, _, offset, _ = struct.unpack_from(
                "<BBhi", body, index * 8)
            if opcode == BPF_EXIT:
                return []
            if opcode == BPF_LDDW:
                return [index + 2]
            if opcode & 0x07 in (5, 6) and opcode not in (BPF_CALL, 0x8d):
                result = [index + 1 + offset]
                if opcode & 0xf0:
                    result.append(index + 1)
                return result
            return [index + 1]

        before = {0: {1, 2, 3, 4, 5, 10}}
        pending = [0]
        while pending:
            index = pending.pop()
            if index not in starts:
                fail("canonical BPF defined-register edge is malformed")
            opcode, registers, _, _ = struct.unpack_from(
                "<BBhi", body, index * 8)
            destination = registers & 15
            instruction_class = opcode & 0x07
            after = set(before[index])
            if opcode in (BPF_CALL, 0x8d):
                after.difference_update(range(1, 6))
                after.add(0)
            elif opcode == BPF_LDDW or instruction_class in (1, 4, 7):
                if destination <= 9:
                    after.add(destination)
            for successor in successors(index):
                if successor == count:
                    continue
                if successor not in starts:
                    fail("canonical BPF defined-register edge escapes component")
                state = (after if successor not in before else
                         before[successor] & after)
                if successor not in before or state != before[successor]:
                    before[successor] = set(state)
                    pending.append(successor)
        return before

    def cfg_edges(body: bytes) -> tuple[
            set[int], dict[int, list[tuple[int, str]]],
            dict[int, set[int]], set[int]]:
        """Return starts, typed CFG edges, predecessors, and reachable nodes."""
        count = len(body) // 8
        starts = set(range(count)) - {
            index + 1 for index in range(count - 1)
            if body[index * 8] == BPF_LDDW}

        successors: dict[int, list[tuple[int, str]]] = {}
        predecessors: dict[int, set[int]] = collections.defaultdict(set)
        for index in sorted(starts):
            opcode, _, offset, immediate = struct.unpack_from(
                "<BBhi", body, index * 8)
            if opcode == BPF_EXIT:
                edges: list[tuple[int, str]] = []
            elif opcode == BPF_LDDW:
                edges = [(index + 2, "fallthrough")]
            elif opcode in (BPF_CALL, 0x8d):
                edges = [(index + 1, "fallthrough")]
            elif opcode & 0x07 in (5, 6):
                displacement = immediate if opcode == 0x06 else offset
                edges = [(index + 1 + displacement, "branch")]
                if opcode & 0xf0:
                    edges.append((index + 1, "fallthrough"))
            else:
                edges = [(index + 1, "fallthrough")]
            if any(target != count and target not in starts
                   for target, _ in edges):
                fail("canonical BPF pointer-traversal edge is malformed")
            successors[index] = edges
            for target, _ in edges:
                if target != count:
                    predecessors[target].add(index)

        reachable: set[int] = set()
        pending = [0]
        while pending:
            index = pending.pop()
            if index == count or index in reachable:
                continue
            if index not in starts:
                fail("canonical BPF pointer-traversal reachability is malformed")
            reachable.add(index)
            pending.extend(target for target, _ in successors[index])
        return starts, successors, predecessors, reachable

    def strongly_connected(
            count: int, successors: Mapping[int, Sequence[tuple[int, str]]],
            reachable: set[int]) -> list[set[int]]:
        """Partition reachable CFG nodes into strongly connected components."""
        reverse: dict[int, list[int]] = collections.defaultdict(list)
        for index in sorted(reachable):
            for target, _ in successors[index]:
                if target != count:
                    reverse[target].append(index)
        order: list[int] = []
        seen: set[int] = set()
        for root in sorted(reachable):
            if root in seen:
                continue
            seen.add(root)
            stack: list[tuple[int, Any]] = [(root, iter(successors[root]))]
            while stack:
                index, pending = stack[-1]
                for target, _ in pending:
                    if target == count or target in seen:
                        continue
                    seen.add(target)
                    stack.append((target, iter(successors[target])))
                    break
                else:
                    order.append(index)
                    stack.pop()
        groups: list[set[int]] = []
        assigned: set[int] = set()
        for root in reversed(order):
            if root in assigned:
                continue
            group = {root}
            assigned.add(root)
            pending = [root]
            while pending:
                index = pending.pop()
                for predecessor in reverse[index]:
                    if predecessor in assigned:
                        continue
                    assigned.add(predecessor)
                    group.add(predecessor)
                    pending.append(predecessor)
            groups.append(group)
        return groups

    def is_cyclic(group: set[int],
                  successors: Mapping[int, Sequence[tuple[int, str]]]) -> bool:
        if len(group) > 1:
            return True
        only = next(iter(group))
        return any(target == only for target, _ in successors[only])

    def feedback_edges(
            group: set[int], successors:
            Mapping[int, Sequence[tuple[int, str]]],
            predecessors: Mapping[int, set[int]], count: int):
        """Yield CFG edges inside a component in deterministic DFS order."""
        entries = sorted(
            index for index in group
            if any(node not in group for node in predecessors[index]))
        if not entries:
            entries = [min(group)]
        colors: dict[int, int] = {}
        for root in entries:
            if colors.get(root):
                continue
            colors[root] = 1
            stack: list[tuple[int, Any]] = [(root, iter(successors[root]))]
            while stack:
                index, pending = stack[-1]
                for target, kind in pending:
                    if target == count or target not in group:
                        continue
                    color = colors.get(target, 0)
                    if color == 1:
                        yield index, target, kind
                    if color:
                        continue
                    colors[target] = 1
                    stack.append((target, iter(successors[target])))
                    break
                else:
                    colors[index] = 2
                    stack.pop()

    def neutralized_edge(body: bytes, index: int, kind: str, count: int) -> bytes:
        """Return the control-flow word that removes one authenticated edge."""
        opcode, _, offset, immediate = struct.unpack_from(
            "<BBhi", body, index * 8)
        jump = (opcode & 0x07 in (5, 6) and opcode not in (BPF_CALL, 0x8d))
        if jump and kind == "fallthrough":
            displacement = immediate if opcode == 0x06 else offset
            if not -32768 <= displacement <= 32767:
                fail("canonical BPF pointer-traversal exit escapes BPF_JA")
            return struct.pack("<BBhi", BPF_JA, 0, displacement, 0)
        if jump and index + 1 < count:
            return struct.pack("<BBhi", BPF_JA, 0, 0, 0)
        return struct.pack("<BBhi", BPF_EXIT, 0, 0, 0)

    def instruction_reads(opcode: int, registers: int) -> set[int]:
        """Return the registers an instruction reads before it is entered."""
        destination = registers & 15
        source = registers >> 4
        instruction_class = opcode & 0x07
        if opcode in (BPF_CALL, 0x8d):
            return {0, 1, 2, 3, 4, 5}
        if opcode in (BPF_EXIT, BPF_LDDW) or opcode == BPF_JA or opcode == 0x06:
            return set()
        if instruction_class in (0, 1):
            return {source}
        if instruction_class == 2:
            return {destination}
        if instruction_class == 3:
            if (opcode & 0xe0) == 0x80:
                return {source}
            return {source, destination}
        if instruction_class in (4, 7):
            if opcode & 0x08:
                return {destination, source}
            return {destination}
        if instruction_class in (5, 6):
            if opcode & 0x08:
                return {destination, source}
            return {destination}
        return {destination, source}

    owners_by_alias: dict[str, dict[str, Mapping[str, Any]]] = \
        collections.defaultdict(dict)
    for owner in owners:
        for alias in owner.get("aliases", []):
            owners_by_alias[alias][owner["id"]] = owner
    relations_by_owner: dict[str, list[Mapping[str, Any]]] = \
        collections.defaultdict(list)
    for relation in relations:
        matches = list(owners_by_alias.get(relation["function"], {}).values())
        if not matches:
            continue
        if len(matches) != 1:
            fail("LLVM pointer-traversal component is not unique")
        relations_by_owner[matches[0]["id"]].append(relation)

    loads_by_owner: dict[str, list[Mapping[str, Any]]] = \
        collections.defaultdict(list)
    for load in pointer_loads:
        loads_by_owner[load["owner_component_identity"]].append(load)

    projections = []
    for owner in owners:
        owner_relations = sorted(
            relations_by_owner.get(owner["id"], []),
            key=lambda value: value.get(
                "progress_load_instruction_ordinal",
                value.get("progress_call_instruction_ordinal", 0)))
        if not owner_relations:
            continue
        output_start = body_offsets[owner["id"]]
        instruction_base = output_start // 8
        instruction_count = owner["bytes"] // 8
        body = bytes(program[output_start:output_start + owner["bytes"]])
        defined_registers = must_initialized_registers(body)
        instruction_starts = set(range(instruction_count)) - {
            index + 1 for index in range(instruction_count - 1)
            if body[index * 8] == BPF_LDDW}
        _, original_successors, _, original_reachable = cfg_edges(body)
        authenticated_groups = [
            group for group in strongly_connected(
                instruction_count, original_successors, original_reachable)
            if is_cyclic(group, original_successors)]

        load_relations = [relation for relation in owner_relations
                          if relation["progress_kind"] == "pointer-load"]
        call_relations = [relation for relation in owner_relations
                          if relation["progress_kind"] ==
                          "state-mutating-arena-pointer-call"]
        progress_loads = []
        relation_offsets = {
            relation["progress_load_offset_bytes"]
            for relation in load_relations}
        for load in sorted(loads_by_owner.get(owner["id"], []),
                           key=lambda value: value["instruction"]):
            local_instruction = load["instruction"] - instruction_base
            original = bytes.fromhex(load["original_bpf_instruction"])
            if len(original) != 8:
                fail("LLVM pointer-traversal load identity is malformed")
            opcode, registers, offset, immediate = struct.unpack(
                "<BBhi", original)
            destination = registers & 15
            source = registers >> 4
            placeholder = struct.pack(
                "<BBhi", BPF_MOV64_REG,
                destination | source << 4, 0, 0)
            if (opcode != BPF_LDX_DW or
                    (offset == 0 and destination != source) or
                    offset not in relation_offsets or immediate or
                    bytes(program[load["instruction"] * 8:
                                  load["instruction"] * 8 + 8]) !=
                    placeholder or
                    not any(local_instruction in group
                            for group in authenticated_groups)):
                continue
            progress_loads.append((local_instruction, load, offset))
        if (len(progress_loads) != len(load_relations) or
                any(offset != relation["progress_load_offset_bytes"]
                    for relation, (_, _, offset) in
                    zip(load_relations, progress_loads))):
            continue

        call_progress = []
        for relation in call_relations:
            target_matches = [candidate for candidate in owners
                              if relation["progress_callee_function"] in
                              candidate.get("aliases", [])]
            if len(target_matches) != 1:
                fail("LLVM pointer-traversal call target is not unique")
            matches = [binding for binding in calls
                       if binding.get("binding_kind") ==
                       "generated-pointer-result-component-call-relocation" and
                       binding.get("arena_owned_return_model") is True and
                       binding.get("target_component_identity") ==
                       target_matches[0]["id"] and
                       instruction_base <= binding.get("instruction", -1) <
                       instruction_base + instruction_count]
            if len(matches) != 1:
                call_progress = []
                break
            call_progress.append((
                matches[0]["instruction"] - instruction_base,
                matches[0], relation))
        if len(call_progress) != len(call_relations):
            continue
        progress_points = [
            (instruction, load, relation)
            for relation, (instruction, load, _) in
            zip(load_relations, progress_loads)] + call_progress

        trial = bytearray(body)
        killed: list[tuple[int, int, str]] = []
        bridges: list[int] = []
        unprojectable = False
        while True:
            _, successors, predecessors, reachable = cfg_edges(bytes(trial))
            cyclic = [
                group for group in strongly_connected(
                    instruction_count, successors, reachable)
                if is_cyclic(group, successors) and any(
                    instruction in group
                    for instruction, _, _ in progress_points)]
            if not cyclic:
                break
            kill = None
            for group in sorted(cyclic, key=min):
                for source, target, kind in feedback_edges(
                        group, successors, predecessors, instruction_count):
                    if instruction_base + source in excluded_backedges:
                        continue
                    kill = (source, target, kind)
                    break
                if kill is not None:
                    break
            if kill is None or len(killed) >= instruction_count:
                unprojectable = True
                break
            source, target, kind = kill
            trial[source * 8:(source + 1) * 8] = neutralized_edge(
                bytes(trial), source, kind, instruction_count)
            killed.append(kill)

        attempts: set[tuple[int, int]] = set()
        while (not unprojectable and
               reachable_instructions(bytes(trial)) != instruction_starts):
            reached = reachable_instructions(bytes(trial))
            if not reached or len(bridges) > instruction_count:
                unprojectable = True
                break
            missing = min(instruction_starts - reached)
            retarget = None
            for source in sorted(reached):
                if (source, missing) in attempts:
                    continue
                opcode, registers, offset, immediate = struct.unpack_from(
                    "<BBhi", trial, source * 8)
                if (opcode & 0x07 not in (5, 6) or
                        opcode in (BPF_CALL, 0x8d)):
                    continue
                displacement = immediate if opcode == 0x06 else offset
                if not source < missing < source + 1 + displacement:
                    continue
                landing = struct.unpack_from("<BBhi", trial, missing * 8)
                if (instruction_reads(landing[0], landing[1]) - {10} -
                        defined_registers.get(source, set())):
                    continue
                moved = missing - source - 1
                if opcode != 0x06 and not -32768 <= moved <= 32767:
                    continue
                attempts.add((source, missing))
                retarget = (source, opcode, registers, offset, immediate, moved)
                break
            if retarget is None:
                unprojectable = True
                break
            source, opcode, registers, offset, immediate, moved = retarget
            trial[source * 8:(source + 1) * 8] = struct.pack(
                "<BBhi", opcode, registers,
                offset if opcode == 0x06 else moved,
                moved if opcode == 0x06 else immediate)
            bridges.append(source)
        if (unprojectable or
                reachable_instructions(bytes(trial)) != instruction_starts):
            continue

        for progress_instruction, source_binding, relation in progress_points:
            group = next((candidate for candidate in authenticated_groups
                          if progress_instruction in candidate), None)
            if group is None:
                continue
            relation_edges = [
                (source, target) for source, target, _ in killed
                if source in group]
            backedge_indices = [source for source, _ in relation_edges]
            if not backedge_indices:
                continue
            modified_indices = sorted(set(backedge_indices) | set(bridges))
            original_bytes = b"".join(
                body[index * 8:(index + 1) * 8]
                for index in modified_indices)
            specialized_bytes = b"".join(
                trial[index * 8:(index + 1) * 8]
                for index in modified_indices)
            for index in modified_indices:
                place = output_start + index * 8
                program[place:place + 8] = trial[
                    index * 8:(index + 1) * 8]
            global_backedges = [
                instruction_base + backedge for backedge in backedge_indices]
            global_loop_starts = [
                instruction_base + target for _, target in relation_edges]
            global_bridges = [
                instruction_base + index for index in bridges]
            global_bridge_initializations: list[dict[str, Any]] = []
            source_identity = source_binding.get("identity") or \
                source_binding.get("relocation_id") or source_component.stable_id(
                    "upstream-verifier-pointer-traversal-source-v1",
                    source_binding.get("binding_kind", "pointer-load"),
                    source_binding.get("instruction", progress_instruction))
            projection = {
                "identity": source_component.stable_id(
                    "upstream-verifier-llvm-pointer-traversal-v1",
                    relation["identity"], owner["id"], source_identity,
                    sidecar_sha256, llvm_sha256, original_bytes,
                    specialized_bytes, *global_backedges),
                "source_relation_identity": relation["identity"],
                "source_relation": dict(relation),
                "source_sidecar_sha256": sidecar_sha256,
                "resolved_llvm_sha256": llvm_sha256,
                "component_identity": owner["id"],
                "progress_source_identity": source_identity,
                "pointer_progress_instruction":
                    instruction_base + progress_instruction,
                "backedge_instructions": global_backedges,
                "loop_start_instructions": global_loop_starts,
                "forward_bridge_instructions": global_bridges,
                "forward_bridge_scalar_initializations":
                    global_bridge_initializations,
                "verifier_backedge_executions": 0,
                "original_canonical_control_flow_sha256":
                    source_component.sha256_bytes(original_bytes),
                "verifier_projected_control_flow_sha256":
                    source_component.sha256_bytes(specialized_bytes),
                "verifier_projection":
                    "single-pass-llvm-authenticated-pointer-traversal",
                "publication_requires_identity_bound_native_traversal_restoration":
                    True,
                "native_fallback": 0,
            }
            if relation["progress_kind"] == "pointer-load":
                projection["pointer_load_identity"] = source_identity
                projection["pointer_progress_load_offset_bytes"] = \
                    relation["progress_load_offset_bytes"]
            else:
                projection["pointer_progress_callee_function"] = \
                    relation["progress_callee_function"]
                projection["pointer_progress_state_argument_index"] = \
                    relation["progress_state_argument_index"]
            projections.append(projection)
    return projections


def project_scalar_pointer_offsets(
        program: bytearray, owners: Sequence[Mapping[str, Any]],
        body_offsets: Mapping[str, int],
        candidates: Sequence[Mapping[str, Any]],
        relations: Sequence[Mapping[str, Any]], sidecar_sha256: str,
        llvm_sha256: str) -> list[dict[str, Any]]:
    """Project only LLVM-authenticated loaded address offsets to scalar zero.

    A loaded scalar offset addresses a global whose lowering base is an
    admitted arena or map root; a frame-pointer load is a spill/reload slot
    whose pointer lineage the sidecar proves separately, so it is never a
    scalar-offset candidate and retagging one fails closed.
    """
    owners_by_alias: dict[str, dict[str, Mapping[str, Any]]] = \
        collections.defaultdict(dict)
    for owner in owners:
        for alias in owner.get("aliases", []):
            owners_by_alias[alias][owner["id"]] = owner
    relations_by_owner: dict[str, list[Mapping[str, Any]]] = \
        collections.defaultdict(list)
    for relation in relations:
        matches = list(owners_by_alias.get(relation["function"], {}).values())
        if not matches:
            continue
        if len(matches) != 1:
            fail("LLVM scalar pointer-offset component is not unique")
        relations_by_owner[matches[0]["id"]].append(relation)
    candidates_by_owner: dict[str, list[Mapping[str, Any]]] = \
        collections.defaultdict(list)
    for candidate in candidates:
        candidates_by_owner[candidate["owner_component_identity"]].append(
            candidate)

    projections = []
    for owner in owners:
        owner_relations = sorted(
            relations_by_owner.get(owner["id"], []),
            key=lambda value: value["load_instruction_ordinal"])
        if not owner_relations:
            continue
        owner_candidates = sorted(
            candidates_by_owner.get(owner["id"], []),
            key=lambda value: value["place"])
        if len(owner_candidates) != len(owner_relations):
            continue
        for relation, candidate in zip(owner_relations, owner_candidates):
            output_place = (body_offsets[owner["id"]] + candidate["place"] -
                            owner["arena_offset"])
            original = candidate["original_instruction"]
            if (len(original) != 8 or
                    program[output_place:output_place + 8] != original):
                fail("LLVM scalar pointer-offset load changed before projection")
            opcode, registers, offset, immediate = struct.unpack(
                "<BBhi", original)
            destination = registers & 15
            if (opcode != BPF_LDX_DW or immediate or
                    destination != candidate["destination_register"] or
                    registers >> 4 != candidate["source_register"]):
                fail("LLVM scalar pointer-offset BPF load is malformed")
            if registers >> 4 == 10:
                fail("LLVM scalar pointer-offset BPF load addresses the frame "
                     "pointer instead of an admitted arena or map root")
            specialized = struct.pack(
                "<BBhi", BPF_MOV64_IMM, destination, 0,
                relation["projection_value"])
            program[output_place:output_place + 8] = specialized
            projections.append({
                "identity": source_component.stable_id(
                    "upstream-verifier-llvm-scalar-pointer-offset-v1",
                    relation["identity"], owner["id"], sidecar_sha256,
                    llvm_sha256, original, specialized),
                "source_relation_identity": relation["identity"],
                "source_relation": dict(relation),
                "source_sidecar_sha256": sidecar_sha256,
                "resolved_llvm_sha256": llvm_sha256,
                "component_identity": owner["id"],
                "instruction": output_place // 8,
                "destination_register": destination,
                "original_canonical_bpf_sha256":
                    source_component.sha256_bytes(original),
                "verifier_projected_bpf_sha256":
                    source_component.sha256_bytes(specialized),
                "verifier_projection":
                    "llvm-authenticated-loaded-scalar-zero",
                "publication_requires_identity_bound_native_scalar_load_restoration":
                    True,
                "native_fallback": 0,
            })
    return projections


def project_runtime_constants(
        program: bytearray, owners: Sequence[Mapping[str, Any]],
        body_offsets: Mapping[str, int], addresses: Sequence[Mapping[str, Any]],
        runtime_symbols: Sequence[Mapping[str, Any]], runtime_image: bytes,
        relations: Sequence[Mapping[str, Any]]) -> list[dict[str, Any]]:
    """Project source-authenticated post-init scalar loads for verification."""
    symbols_by_id = {value.get("id"): value for value in runtime_symbols}
    owners_by_alias: dict[str, list[Mapping[str, Any]]] = \
        collections.defaultdict(list)
    for owner in owners:
        for alias in owner.get("aliases", []):
            owners_by_alias[alias].append(owner)
    grouped: dict[tuple[str, str], list[Mapping[str, Any]]] = \
        collections.defaultdict(list)
    for relation in relations:
        matches = owners_by_alias.get(relation["function"], [])
        if not matches:
            continue
        if len(matches) != 1:
            fail("LLVM runtime-constant component identity is not unique")
        grouped[(matches[0]["id"], relation["source_global"])].append(
            relation)

    candidates: dict[tuple[str, str], list[tuple[int, Mapping[str, Any]]]] = \
        collections.defaultdict(list)
    for address in addresses:
        symbol = symbols_by_id.get(address.get("provider_id"))
        if (not isinstance(symbol, Mapping) or
                symbol.get("section") != ".data..ro_after_init" or
                symbol.get("implementation") != "canonical-bpf" or
                symbol.get("donor_resource") is not False):
            continue
        instruction = address["instruction"] + 2
        place = instruction * 8
        if place + 8 > len(program):
            continue
        opcode, registers, offset, immediate = struct.unpack_from(
            "<BBhi", program, place)
        address_register = program[address["instruction"] * 8 + 1] & 15
        if (opcode not in (BPF_LDX_B, BPF_LDX_H, BPF_LDX_W, BPF_LDX_DW) or
                registers >> 4 != address_register or offset != 0 or immediate):
            continue
        owner_matches = [owner for owner in owners
                         if body_offsets[owner["id"]] // 8 <= instruction <
                         (body_offsets[owner["id"]] + owner["bytes"]) // 8]
        if len(owner_matches) != 1:
            continue
        candidates[(owner_matches[0]["id"], symbol["name"])].append(
            (instruction, symbol))

    projections = []
    widths = {BPF_LDX_B: 1, BPF_LDX_H: 2, BPF_LDX_W: 4, BPF_LDX_DW: 8}
    for key, source_relations in sorted(grouped.items()):
        source_relations = sorted(
            source_relations, key=lambda value: value["load_instruction_ordinal"])
        source_candidates = sorted(candidates.get(key, []))
        if not source_candidates:
            continue
        if len(source_candidates) != len(source_relations):
            continue
        for relation, (instruction, symbol) in zip(
                source_relations, source_candidates):
            place = instruction * 8
            original = bytes(program[place:place + 8])
            opcode, registers, _, _ = struct.unpack("<BBhi", original)
            width = widths[opcode]
            offset = symbol.get("virtual_offset")
            if (symbol.get("bytes") != width or
                    relation["scalar_bits"] != width * 8 or
                    not isinstance(offset, int) or offset < 0 or
                    offset + width > len(runtime_image)):
                fail("authenticated runtime constant binding differs")
            value = int.from_bytes(runtime_image[offset:offset + width],
                                   "little")
            projection_value = value
            projection_kind = relation["projection_kind"]
            if projection_kind == "zero-derived-offset":
                projection_value = relation["projection_value"]
                if place + 24 > len(program):
                    continue
                move = struct.unpack_from("<BBhi", program, place + 8)
                subtract = struct.unpack_from("<BBhi", program, place + 16)
                destination = registers & 15
                minuend = move[1] & 15
                if (move != (BPF_MOV64_IMM, minuend, 0, projection_value) or
                        subtract != (BPF_SUB64_REG,
                                     minuend | destination << 4, 0, 0)):
                    continue
            if not -(1 << 31) <= projection_value < (1 << 31):
                continue
            destination = registers & 15
            move_opcode = BPF_MOV32_IMM if width < 8 else BPF_MOV64_IMM
            specialized = struct.pack(
                "<BBhi", move_opcode, destination, 0, projection_value)
            program[place:place + 8] = specialized
            projections.append({
                "identity": source_component.stable_id(
                    "upstream-verifier-runtime-constant-v1",
                    relation["identity"], symbol["id"], offset, value,
                    original, specialized),
                "source_relation": dict(relation),
                "source_relation_identity": relation["identity"],
                "component_identity": key[0],
                "runtime_symbol_identity": symbol["id"],
                "runtime_symbol_section": symbol["section"],
                "runtime_offset": offset,
                "runtime_value": value,
                "scalar_bits": width * 8,
                "instruction": instruction,
                "projection_kind": projection_kind,
                "projection_value": projection_value,
                "original_canonical_bpf_sha256":
                    source_component.sha256_bytes(original),
                "verifier_projected_bpf_sha256":
                    source_component.sha256_bytes(specialized),
                "publication_requires_identity_bound_native_scalar_load_restoration":
                    True,
                "native_fallback": 0,
            })
    return projections


def bpf_tagged_pointer_lineage_before(
        body: bytes,
        pointer_definitions: Mapping[int, Sequence[str]],
        pointer_result_definitions: Mapping[int, Sequence[str]],
        sentinel_definitions: Mapping[int, Sequence[str]],
        tag_definitions: Mapping[int, Sequence[str]],
        initial_definitions: Mapping[int, Sequence[str]] | None = None) \
        -> dict[int, tuple[frozenset[str], ...]]:
    """Prove a pointer/sentinel/tag lineage on every path to each instruction."""
    if not body or len(body) & 7:
        fail("canonical BPF tagged-pointer body is malformed")
    count = len(body) // 8
    instruction_starts = set()
    index = 0
    while index < count:
        instruction_starts.add(index)
        if body[index * 8] == BPF_LDDW:
            if index + 1 >= count:
                fail("canonical BPF tagged-pointer LDDW is truncated")
            index += 2
        else:
            index += 1

    def checked_definitions(
            name: str, values: Mapping[int, Sequence[str]], *,
            registers: bool = False) -> dict[int, frozenset[str]]:
        result = {}
        for place, identities in values.items():
            valid_place = 0 <= place <= 10 if registers else \
                place in instruction_starts
            if (not isinstance(place, int) or isinstance(place, bool) or
                    not valid_place or not isinstance(identities, Sequence) or
                    isinstance(identities, (str, bytes)) or not identities or
                    any(not isinstance(identity, str) or not identity
                        for identity in identities)):
                fail(f"canonical BPF tagged-pointer {name} is malformed")
            result[place] = frozenset(identities)
        return result

    pointer_sources = checked_definitions(
        "pointer definition", pointer_definitions)
    pointer_results = checked_definitions(
        "pointer-result definition", pointer_result_definitions)
    sentinels = checked_definitions(
        "sentinel definition", sentinel_definitions)
    tags = checked_definitions("tag definition", tag_definitions)
    initial = checked_definitions(
        "entry definition", initial_definitions or {}, registers=True)

    def successors(instruction: int) -> list[int]:
        opcode, _, offset, _ = struct.unpack_from(
            "<BBhi", body, instruction * 8)
        if opcode == BPF_EXIT:
            return []
        if opcode == BPF_LDDW:
            return [instruction + 2]
        if opcode & 0x07 in (5, 6) and opcode not in (BPF_CALL, 0x8d):
            result = [instruction + 1 + offset]
            if opcode & 0xf0:
                result.append(instruction + 1)
            return result
        return [instruction + 1]

    empty = frozenset()
    entry = [empty] * 11
    for register, identities in initial.items():
        entry[register] = identities
    before = {0: tuple(entry)}
    pending = collections.deque([0])

    def merge(successor: int, state: tuple[frozenset[str], ...]) -> None:
        if successor == count:
            return
        if successor not in instruction_starts:
            fail("canonical BPF tagged-pointer edge is not an instruction")
        previous = before.get(successor)
        if previous is None:
            joined = state
        else:
            joined = tuple(
                left | right if left and right else empty
                for left, right in zip(previous, state))
        if joined != previous:
            before[successor] = joined
            pending.append(successor)

    while pending:
        index = pending.popleft()
        state = list(before[index])
        opcode, registers, _, _ = struct.unpack_from(
            "<BBhi", body, index * 8)
        destination = registers & 15
        source = registers >> 4
        instruction_class = opcode & 0x07
        if index in pointer_sources:
            state[destination] = pointer_sources[index]
        elif index in sentinels:
            if opcode != BPF_MOV64_IMM:
                fail("tagged-pointer sentinel is not an immediate definition")
            state[destination] = sentinels[index]
        elif opcode == BPF_MOV64_REG:
            state[destination] = state[source]
        elif index in tags:
            if opcode != BPF_OR64_IMM or not state[destination]:
                fail("tagged-pointer merge lacks an authenticated pointer")
            state[destination] = state[destination] | tags[index]
        elif opcode in (BPF_CALL, 0x8d):
            for register in range(6):
                state[register] = empty
            if index in pointer_results:
                state[0] = pointer_results[index]
        elif opcode == BPF_LDDW:
            state[destination] = empty
        elif instruction_class in (0, 1, 4, 7):
            state[destination] = empty
        elif instruction_class == 3 and opcode & 0xe0 == 0xc0:
            state[source] = empty
            state[0] = empty
        for successor in successors(index):
            merge(successor, tuple(state))
    return before


def project_masked_pointer_indices(
        program: bytearray, owners: Sequence[Mapping[str, Any]],
        body_offsets: Mapping[str, int],
        pointer_loads: Sequence[Mapping[str, Any]],
        relations: Sequence[Mapping[str, Any]], sidecar_sha256: str,
        llvm_sha256: str) -> list[dict[str, Any]]:
    """Project exact LLVM-authenticated masked array indices to element zero."""
    owners_by_alias: dict[str, dict[str, Mapping[str, Any]]] = \
        collections.defaultdict(dict)
    for owner in owners:
        for alias in owner.get("aliases", []):
            owners_by_alias[alias][owner["id"]] = owner
    relations_by_owner: dict[str, list[Mapping[str, Any]]] = \
        collections.defaultdict(list)
    for relation in relations:
        matches = list(owners_by_alias.get(relation["function"], {}).values())
        if not matches:
            continue
        if len(matches) != 1:
            fail("LLVM masked pointer-index component is not unique")
        relations_by_owner[matches[0]["id"]].append(relation)
    loads_by_owner: dict[str, list[Mapping[str, Any]]] = \
        collections.defaultdict(list)
    for load in pointer_loads:
        loads_by_owner[load["owner_component_identity"]].append(load)

    projections = []
    projected_instructions: set[int] = set()
    for owner in owners:
        owner_relations = relations_by_owner.get(owner["id"], [])
        if not owner_relations:
            continue
        output_start = body_offsets[owner["id"]]
        instruction_base = output_start // 8
        body = bytes(program[output_start:output_start + owner["bytes"]])
        count = len(body) // 8
        root_parameter_indices = {
            relation["root_parameter_index"] for relation in owner_relations}
        if (len(root_parameter_indices) != 1 or
                next(iter(root_parameter_indices)) >= 5):
            continue
        root_parameter_index = next(iter(root_parameter_indices))
        root_register = root_parameter_index + 1
        root_identity = source_component.stable_id(
            "llvm-masked-pointer-index-root-parameter-v1", owner["id"],
            root_parameter_index, sidecar_sha256, llvm_sha256)
        root_lineage = bpf_tagged_pointer_lineage_before(
            body, {}, {}, {}, {}, {root_register: [root_identity]})

        pointer_definitions: dict[int, list[str]] = {}
        load_offsets: dict[str, int] = {}
        for load in loads_by_owner.get(owner["id"], []):
            local = load["instruction"] - instruction_base
            if not 0 <= local < count:
                fail("masked pointer-index load escapes its component")
            original = bytes.fromhex(load["original_bpf_instruction"])
            if len(original) != 8:
                fail("masked pointer-index load identity is malformed")
            opcode, registers, offset, immediate = struct.unpack(
                "<BBhi", original)
            destination = registers & 15
            source = registers >> 4
            before = root_lineage.get(local)
            if (opcode != BPF_LDX_DW or immediate or before is None or
                    root_identity not in before[source]):
                continue
            pointer_definitions[local] = [load["identity"]]
            load_offsets[load["identity"]] = offset
        if not pointer_definitions:
            continue
        pointer_lineage = bpf_tagged_pointer_lineage_before(
            body, pointer_definitions, {}, {}, {})

        candidates_by_key: dict[
            tuple[int, int], list[dict[str, Any]]] = \
            collections.defaultdict(list)
        element_sizes = {relation["element_bytes"]
                         for relation in owner_relations}
        for add in range(count):
            opcode, registers, offset, immediate = struct.unpack_from(
                "<BBhi", body, add * 8)
            if opcode != BPF_ADD64_REG or offset or immediate:
                continue
            pointer_register = registers & 15
            index_register = registers >> 4
            before = pointer_lineage.get(add)
            if before is None or len(before[pointer_register]) != 1:
                continue
            pointer_load_identity = next(iter(before[pointer_register]))
            pointer_field_offset = load_offsets.get(pointer_load_identity)
            if pointer_field_offset is None:
                continue
            multiplications = []
            for multiply in range(add):
                instruction = struct.unpack_from(
                    "<BBhi", body, multiply * 8)
                if (instruction[0] == BPF_MUL64_IMM and
                        instruction[1] == index_register and
                        instruction[2] == 0 and
                        instruction[3] in element_sizes and
                        instruction_dominates_in_body(body, multiply, add) and
                        register_survives_in_body(
                            body, multiply, add, index_register,
                            definition_at_first=True)):
                    multiplications.append((multiply, instruction[3]))
            if len(multiplications) != 1:
                continue
            multiply, element_bytes = multiplications[0]
            candidates_by_key[(pointer_field_offset, element_bytes)].append({
                "add": add,
                "multiply": multiply,
                "index_register": index_register,
                "pointer_load_identity": pointer_load_identity,
            })

        relations_by_key: dict[
            tuple[int, int], list[Mapping[str, Any]]] = \
            collections.defaultdict(list)
        for relation in owner_relations:
            relations_by_key[(
                relation["base_pointer_field_offset_bytes"],
                relation["element_bytes"])].append(relation)
        for key, grouped_relations in relations_by_key.items():
            grouped_relations.sort(
                key=lambda value: value["gep_instruction_ordinal"])
            candidates = sorted(
                candidates_by_key.get(key, []),
                key=lambda value: value["multiply"])
            if len(candidates) != len(grouped_relations):
                continue
            for relation, candidate in zip(grouped_relations, candidates):
                multiply = candidate["multiply"]
                global_multiply = instruction_base + multiply
                if global_multiply in projected_instructions:
                    fail("LLVM masked pointer-index BPF projection is duplicated")
                original = body[multiply * 8:(multiply + 1) * 8]
                specialized = struct.pack(
                    "<BBhi", BPF_MOV64_IMM,
                    candidate["index_register"], 0, 0)
                place = output_start + multiply * 8
                program[place:place + 8] = specialized
                projected_instructions.add(global_multiply)
                projections.append({
                    "identity": source_component.stable_id(
                        "upstream-verifier-llvm-masked-pointer-index-v1",
                        relation["identity"], owner["id"],
                        candidate["pointer_load_identity"], sidecar_sha256,
                        llvm_sha256, original, specialized),
                    "source_relation_identity": relation["identity"],
                    "source_relation": dict(relation),
                    "source_sidecar_sha256": sidecar_sha256,
                    "resolved_llvm_sha256": llvm_sha256,
                    "component_identity": owner["id"],
                    "pointer_load_identity":
                        candidate["pointer_load_identity"],
                    "pointer_add_instruction":
                        instruction_base + candidate["add"],
                    "scaled_index_instruction": global_multiply,
                    "element_bytes": relation["element_bytes"],
                    "verifier_index_value": 0,
                    "original_canonical_scaled_index_bpf_hex": original.hex(),
                    "verifier_projected_scaled_index_bpf_hex":
                        specialized.hex(),
                    "verifier_projection":
                        "llvm-authenticated-masked-pointer-element-zero",
                    "publication_requires_identity_bound_native_pointer_load":
                        True,
                    "publication_requires_exact_native_index_restoration": True,
                    "native_fallback": 0,
                })
    return projections


def bpf_mutable_retry_countdown(
        body: bytes, backedge: int,
        maximum_retries: int) -> tuple[int, int, int] | None:
    """Recognize the BPF lowering of the LLVM mutable-retry budget latch.

    Return the counter register, initialization instruction, and loop start.
    The exact select-lowered countdown is identity-bound at publication before
    the original retry budget is restored.
    """
    if (len(body) & 7 or not isinstance(maximum_retries, int) or
            isinstance(maximum_retries, bool) or not 0 < maximum_retries <= 0x7fffffff or
            not 8 <= backedge < len(body) // 8):
        return None
    branch = struct.unpack_from("<BBhi", body, backedge * 8)
    compact = branch[0] == 0x56  # JMP32 JNE immediate
    if compact:
        tail_start = backedge - 4
        tail = [struct.unpack_from("<BBhi", body, index * 8)
                for index in range(tail_start, backedge + 1)]
        counter = branch[1] & 15
        temporary = tail[0][1] & 15
        loop_start = backedge + 1 + branch[2]
        if (branch[2] >= 0 or not 0 <= loop_start < tail_start or
                not 6 <= counter <= 9 or not 0 <= temporary <= 9 or
                temporary == counter or tail != [
                    (0xbc, temporary | counter << 4, 0, 0),
                    (0x04, temporary, 0, -1),
                    (0x56, counter, 1, 0),
                    (0xb4, temporary, 0, 0),
                    (0x56, counter, branch[2], 0)] or
                struct.unpack_from("<BBhi", body, loop_start * 8) !=
                    (0xbc, counter | temporary << 4, 0, 0) or
                not instruction_dominates_in_body(body, loop_start, tail_start)):
            return None
        # Only the authenticated select branch may enter the middle of the latch.
        for index in range(len(body) // 8):
            op, _regs, offset, immediate = struct.unpack_from("<BBhi", body, index * 8)
            displacement = immediate if op == 0x06 else offset
            if (op & 7 in (5, 6) and op not in (BPF_CALL, 0x8d, BPF_EXIT) and
                    tail_start < index + 1 + displacement <= backedge and index != backedge - 2):
                return None
        initialization_register = temporary
        initialization_opcode = 0xb4
    else:
        tail_start = backedge - 8
        tail = [struct.unpack_from("<BBhi", body, index * 8)
                for index in range(backedge - 8, backedge + 1)]
        branch = tail[8]
        if (branch[0] != BPF_JNE_IMM or branch[2] >= 0 or branch[3] != 0):
            return None
        condition = branch[1] & 15
        counter = tail[2][1] & 15
        temporary = tail[0][1] & 15
        loop_start = backedge + 1 + branch[2]
        if (not 0 <= loop_start <= backedge - 8 or
                not 6 <= counter <= 9 or
                len({condition, counter, temporary}) != 3 or
                tail != [
                    (BPF_MOV64_REG, temporary | counter << 4, 0, 0),
                    (BPF_ADD64_IMM, temporary, 0, -1),
                    (BPF_LSH64_IMM, counter, 0, 32),
                    (BPF_MOV64_REG, condition | counter << 4, 0, 0),
                    (BPF_RSH64_IMM, condition, 0, 32),
                    (BPF_JNE_IMM, condition, 1, 0),
                    (BPF_MOV64_IMM, temporary, 0, 0),
                    (BPF_MOV64_REG, counter | temporary << 4, 0, 0),
                    (BPF_JNE_IMM, condition, branch[2], 0),
                ]):
            return None
        initialization_register = counter
        initialization_opcode = BPF_MOV64_IMM

    def writes_register(instruction: tuple[int, int, int, int],
                        register: int) -> bool:
        instruction_class = instruction[0] & 0x07
        return bool(
            instruction[0] == BPF_LDDW and instruction[1] & 15 == register or
            instruction_class in (0, 1, 4, 7) and
            instruction[1] & 15 == register or
            instruction_class == 3 and instruction[0] & 0xe0 == 0xc0 and
            instruction[1] >> 4 == register)

    def mentions_register(instruction: tuple[int, int, int, int],
                          register: int) -> bool:
        opcode, registers, _offset, _immediate = instruction
        instruction_class = opcode & 0x07
        destination = registers & 15
        source = registers >> 4
        if opcode in (BPF_CALL, BPF_EXIT, BPF_JA):
            return False
        if destination == register:
            return True
        return bool(
            instruction_class in (1, 3) and source == register or
            instruction_class in (4, 7) and opcode & 0x08 and
            source == register or
            instruction_class in (5, 6) and opcode & 0x08 and
            source == register)

    initialization = None
    for index in range(loop_start - 1, -1, -1):
        current = struct.unpack_from("<BBhi", body, index * 8)
        if not writes_register(current, initialization_register):
            continue
        if current == (initialization_opcode, initialization_register, 0, maximum_retries):
            initialization = index
        break
    counter_mentioned = False
    index = initialization + 1 if initialization is not None else 0
    while initialization is not None and index < tail_start:
        current = struct.unpack_from("<BBhi", body, index * 8)
        if mentions_register(current, counter) and not (compact and index == loop_start):
            counter_mentioned = True
            break
        index += 2 if current[0] == BPF_LDDW else 1
    if (initialization is None or counter_mentioned or
            compact and not register_survives_in_body(
                body, initialization, loop_start, initialization_register,
                definition_at_first=True) or
            not instruction_dominates_in_body(
                body, initialization, loop_start) or
            not instruction_dominates_in_body(
                body, initialization, backedge)):
        return None
    return counter, initialization, loop_start


def bpf_quiescent_retry_chunk(
        body: bytes, maximum_retries: int) -> dict[str, Any] | None:
    """Bind one LLVM quiescent retry relation to unchanged bounded BPF.

    This is deliberately an exact lowering recognizer, not a loop verifier.
    It accepts the two forms emitted by LLVM's BPF backend for an i32
    loop-carried counter (ALU64/JMP64 or ALU32/JMP32): a callee-saved
    register, or that same incoming value spilled across calls in the BPF stack.  The upstream verifier remains the
    authority that admits the retained program.
    """
    if (not body or len(body) & 7 or type(maximum_retries) is not int or
            not 2 <= maximum_retries <= 0xffffffff):
        return None
    count = len(body) // 8
    instructions = [struct.unpack_from("<BBhi", body, index * 8)
                    for index in range(count)]

    def writes_register(index: int, register: int) -> bool:
        opcode, registers, _offset, _immediate = instructions[index]
        instruction_class = opcode & 0x07
        destination = registers & 15
        source = registers >> 4
        return bool(
            opcode in (BPF_CALL, 0x8d) and register <= 5 or
            opcode == BPF_LDDW and destination == register or
            instruction_class in (0, 1, 4, 7) and
            destination == register or
            instruction_class == 3 and opcode & 0xe0 == 0xc0 and
            (source == register or register == 0))

    def compare_source(
            gate: int, skipped_before_gate: int = 0) \
            -> tuple[str, int, int | None, int] | None:
        tail = gate - 1 - skipped_before_gate
        if tail < 0:
            return None
        compare_register = instructions[gate][1] & 15
        source_index = tail
        if (tail >= 2 and
                instructions[tail - 1] ==
                (BPF_LSH64_IMM, compare_register, 0, 32) and
                instructions[tail] ==
                (BPF_RSH64_IMM, compare_register, 0, 32)):
            source_index = tail - 2
        source = instructions[source_index]
        move = 0xbc if instructions[gate][0] & 7 == 6 else BPF_MOV64_REG
        if (source[0] == move and
                source[1] & 15 == compare_register and source[2:] == (0, 0)):
            return "register", source[1] >> 4, None, source_index
        if (source[0] in (BPF_LDX_W, BPF_LDX_DW) and
                source[1] & 15 == compare_register and
                source[1] >> 4 == 10 and source[3] == 0 and
                -512 <= source[2] <= -4 and
                source[2] % (8 if source[0] == BPF_LDX_DW else 4) == 0):
            return "stack-spill", compare_register, source[2], source_index
        if source_index == tail:
            return "register", compare_register, None, gate
        return None

    def materialized_retry_exit(gate: int) -> int | None:
        """Recognize LLVM's exact i1 materialization of the retry budget."""
        if gate < 4 or gate + 5 >= count or instructions[gate][2] != 1:
            return None
        alu_class = 4 if instructions[gate][0] & 7 == 6 else 7
        jump_class = 6 if alu_class == 4 else 5
        def alu(opcode: int) -> int:
            return (opcode & ~7) | alu_class
        compare_register = instructions[gate][1] & 15
        one = instructions[gate - 1]
        boolean_register = one[1] & 15
        zero = instructions[gate + 1]
        invert = instructions[gate + 2]
        condition_register = invert[1] & 15
        merge = instructions[gate + 3]
        mask = instructions[gate + 4]
        branch = instructions[gate + 5]
        if (not 0 <= compare_register <= 9 or
                not 0 <= boolean_register <= 9 or
                not 0 <= condition_register <= 9 or
                len({boolean_register, condition_register}) != 2 or
                one != (alu(BPF_MOV64_IMM), boolean_register, 0, 1) or
                zero != (alu(BPF_MOV64_IMM), boolean_register, 0, 0) or
                invert != (alu(BPF_XOR64_IMM), condition_register, 0, -1) or
                merge != (alu(BPF_OR64_REG),
                          condition_register | boolean_register << 4, 0, 0) or
                mask != (alu(BPF_AND64_IMM), condition_register, 0, 1) or
                branch[0] != ((BPF_JNE_IMM & ~7) | jump_class) or
                branch[1] != condition_register or branch[2] <= 0 or
                branch[3] != 0):
            return None
        target = gate + 6 + branch[2]
        return target if gate + 5 < target <= count else None

    matches = []
    for gate, instruction in enumerate(instructions):
        opcode, _registers, exit_offset, immediate = instruction
        if not (
                opcode in (BPF_JGT_IMM, 0x26) and
                immediate == maximum_retries - 2 or
                opcode in (BPF_JGE_IMM, 0x36) and
                immediate == maximum_retries - 1):
            continue
        add_opcode = 0x04 if opcode & 7 == 6 else BPF_ADD64_IMM
        zero_opcode = 0xb4 if opcode & 7 == 6 else BPF_MOV64_IMM
        exit_target = gate + 1 + exit_offset
        if exit_offset <= 0 or not gate < exit_target <= count:
            continue
        gate_form = "direct-exit"
        materialized_exit = materialized_retry_exit(gate)
        if materialized_exit is not None:
            exit_target = materialized_exit
            gate_form = "materialized-boolean-exit"
        source = compare_source(
            gate, 1 if materialized_exit is not None else 0)
        if source is None:
            continue
        counter_kind, source_counter, spill_offset, source_index = source
        if not 0 <= source_counter <= 9:
            continue
        candidate_backedges = []
        if materialized_exit is not None:
            negative_edges = []
            for backedge in range(gate + 1, exit_target):
                branch = instructions[backedge]
                if (branch[0] & 0x07 not in (5, 6) or
                        branch[0] in (BPF_CALL, BPF_EXIT) or
                        branch[2] >= 0 or
                        branch[0] == BPF_JA and branch[3]):
                    continue
                header = backedge + 1 + branch[2]
                if 0 <= header <= source_index:
                    negative_edges.append((header, backedge))
            headers = {value[0] for value in negative_edges}
            if (counter_kind != "register" or
                    not 6 <= source_counter <= 9 or len(headers) != 1):
                continue
            header = next(iter(headers))
            increments = [
                index for index in range(header, gate)
                if instructions[index] ==
                (add_opcode, source_counter, 0, 1) and
                instruction_dominates_in_body(
                    body, index, gate, entry=header) and
                all(instruction_dominates_in_body(
                    body, index, backedge, entry=header)
                    for _target, backedge in negative_edges) and
                register_survives_in_body(
                    body, index, source_index, source_counter,
                    definition_at_first=True)]
            if len(increments) != 1:
                continue
            candidate_backedges = [
                (header, increments[0], backedge, source_counter)
                for _target, backedge in negative_edges]
        else:
            for backedge in range(gate + 1, exit_target):
                branch = instructions[backedge]
                if (branch[0] & 0x07 not in (5, 6) or
                        branch[0] in (BPF_CALL, BPF_EXIT) or
                        branch[2] >= 0 or
                        branch[0] == BPF_JA and branch[3]):
                    continue
                header = backedge + 1 + branch[2]
                if not 0 <= header <= source_index:
                    continue
                increment = backedge - 1
                if increment < 0:
                    continue
                increment_instruction = instructions[increment]
                counter = increment_instruction[1] & 15
                if (increment_instruction !=
                        (add_opcode, counter, 0, 1) or
                        counter_kind == "register" and
                        counter != source_counter):
                    continue
                if (not instruction_dominates_in_body(
                            body, gate, increment) or
                        not instruction_dominates_in_body(
                            body, increment, backedge)):
                    continue
                candidate_backedges.append(
                    (header, increment, backedge, counter))
        if (not candidate_backedges or
                len({value[0] for value in candidate_backedges}) != 1 or
                len({value[3] for value in candidate_backedges}) != 1):
            continue
        header = candidate_backedges[0][0]
        counter = candidate_backedges[0][3]
        increments = sorted({value[1] for value in candidate_backedges})
        all_negative_edges = []
        for index in range(header, exit_target):
            branch = instructions[index]
            if (branch[0] & 0x07 not in (5, 6) or
                    branch[0] in (BPF_CALL, BPF_EXIT) or
                    branch[2] >= 0):
                continue
            target = index + 1 + branch[2]
            all_negative_edges.append((index, target))
        if (not all_negative_edges or any(target != header
                    for _index, target in all_negative_edges)):
            continue
        backedges = sorted(index for index, _target in all_negative_edges)
        if any(not any(instruction_dominates_in_body(
                           body, increment, backedge,
                           entry=(header if materialized_exit is not None
                                  else 0))
                       for increment in increments)
               for backedge in backedges):
            continue
        initialization = None
        for index in range(header - 1, -1, -1):
            if not writes_register(index, counter):
                continue
            if instructions[index] == (zero_opcode, counter, 0, 0):
                initialization = index
            break
        if (initialization is None or
                not instruction_dominates_in_body(
                    body, initialization, header) or
                any(not instruction_dominates_in_body(body, gate, backedge)
                    for backedge in backedges)):
            continue
        spill_store = None
        spill_reload = None
        if counter_kind == "register":
            if not 6 <= counter <= 9:
                continue
            writes = [index for index in range(header, increments[-1] + 1)
                      if writes_register(index, counter)]
            if writes != increments:
                continue
        else:
            spill_load_opcode = instructions[source_index][0]
            spill_store_opcode = (
                BPF_STX_DW if spill_load_opcode == BPF_LDX_DW else BPF_STX_W)
            if (spill_offset is None or any(
                    increment == 0 or
                    instructions[increment - 1][0] != spill_load_opcode or
                    instructions[increment - 1][1] != counter | 10 << 4 or
                    instructions[increment - 1][2] != spill_offset or
                    instructions[increment - 1][3] != 0
                    for increment in increments)):
                continue
            spill_reloads = [increment - 1 for increment in increments]
            spill_reload = spill_reloads[0]
            stores = [
                index for index in range(header, source_index)
                if instructions[index][0] == spill_store_opcode and
                instructions[index][1] == 10 | counter << 4 and
                instructions[index][2] == spill_offset and
                instructions[index][3] == 0 and
                instruction_dominates_in_body(body, index, source_index) and
                all(instruction_dominates_in_body(body, index, reload)
                    for reload in spill_reloads)]
            if len(stores) != 1:
                continue
            spill_store = stores[0]
            if any(writes_register(index, counter)
                   for index in range(header, spill_store)):
                continue
        if any(not any(
                instruction_dominates_in_body(
                    body, increment, backedge,
                    entry=(header if materialized_exit is not None else 0)) and
                register_survives_in_body(
                    body, increment, backedge, counter,
                    definition_at_first=True)
                for increment in increments if increment < backedge)
                for backedge in backedges):
            continue
        matches.append({
            "loop_start_instruction": header,
            "retry_gate_instruction": gate,
            "retry_gate_form": gate_form,
            "backedge_instructions": backedges,
            "counter_initialization_instruction": initialization,
            "counter_increment_instruction": increments[0],
            "counter_increment_instructions": increments,
            "counter_register": counter,
            "counter_storage": counter_kind,
            "counter_spill_offset": spill_offset,
            "counter_spill_store_instruction": spill_store,
            "counter_spill_reload_instruction": spill_reload,
            "authenticated_maximum_loop_retries": maximum_retries,
            "canonical_component_bpf_sha256":
                source_component.sha256_bytes(body),
        })
    return matches[0] if len(matches) == 1 else None


def llvm_quiescent_retry_chunk(
        body: bytes, component: Mapping[str, Any],
        relation: Mapping[str, Any], source_sidecar_sha256: str,
        resolved_llvm_sha256: str) -> dict[str, Any]:
    """Authenticate one sidecar relation against one canonical BPF body."""
    aliases = component.get("aliases")
    identity = component.get("id")
    if (not isinstance(aliases, list) or
            relation.get("function") not in aliases or
            not isinstance(identity, str) or not identity or
            component.get("bytes") != len(body) or
            re.fullmatch(r"sha256:[0-9a-f]{64}",
                         source_sidecar_sha256) is None or
            re.fullmatch(r"sha256:[0-9a-f]{64}",
                         resolved_llvm_sha256) is None):
        fail("LLVM quiescent-retry component binding is incomplete")
    bounded = bpf_quiescent_retry_chunk(
        body, relation["maximum_loop_retries"])
    if bounded is None:
        fail("LLVM quiescent-retry bounded BPF is not unique")
    return {
        "identity": source_component.stable_id(
            "upstream-verifier-llvm-quiescent-retry-chunk-v1",
            json.dumps(relation, sort_keys=True, separators=(",", ":")),
            source_sidecar_sha256, resolved_llvm_sha256, identity,
            bounded["canonical_component_bpf_sha256"],
            *bounded["counter_increment_instructions"],
            *bounded["backedge_instructions"]),
        "source_relation_identity": relation["identity"],
        "source_relation": dict(relation),
        "source_sidecar_sha256": source_sidecar_sha256,
        "resolved_llvm_sha256": resolved_llvm_sha256,
        "source_function": relation["function"],
        "component_identity": identity,
        **bounded,
        "maximum_retry_backedges":
            relation["maximum_loop_retries"] - 1,
        "maximum_chunk_body_executions":
            relation["maximum_loop_retries"],
        "retry_condition": relation["retry_condition"],
        "quiescent_exhaustion": relation["exhaustion_effect"],
        "source_state_effect": relation["source_state_effect"],
        "verifier_projection": "retained-canonical-bounded-retry",
        "executable": True,
        "publication_retains_canonical_bounded_bpf": True,
        "publication_requires_native_restoration": False,
        "native_fallback": 0,
    }


def bpf_must_pointer_registers_before(
        code: bytes, owner: Mapping[str, Any],
        pointer_result_call_places: set[int],
        pointer_address_places: set[int] | None = None,
        initial_pointer_registers: int = 0) -> dict[int, int]:
    """Return authenticated pointer-result registers at each reachable place.

    The lattice is deliberately a must property: joins retain a register only
    when every reachable predecessor proves that it carries a pointer result.
    This is type provenance, not scalar range inference, so unsupported writes
    fail closed by killing the destination.
    """
    start = owner["arena_offset"]
    size = owner["bytes"]
    if (not isinstance(start, int) or not isinstance(size, int) or
            start < 0 or size <= 0 or size & 7 or start + size > len(code)):
        fail("canonical BPF pointer provenance extent is malformed")
    if (not isinstance(initial_pointer_registers, int) or
            isinstance(initial_pointer_registers, bool) or
            initial_pointer_registers & ~0x3e):
        fail("canonical BPF pointer argument provenance is malformed")
    body = code[start:start + size]
    address_places = pointer_address_places or set()
    count = len(body) // 8
    instruction_starts: set[int] = set()
    index = 0
    while index < count:
        instruction_starts.add(index)
        if body[index * 8] == BPF_LDDW:
            if index + 1 >= count:
                fail("canonical BPF pointer provenance LDDW escapes component")
            index += 2
        else:
            index += 1

    before: dict[int, int] = {0: initial_pointer_registers}
    pending = collections.deque([0])

    def merge(successor: int, pointers: int) -> None:
        if successor == count:
            return
        if successor not in instruction_starts:
            fail("canonical BPF pointer provenance targets a non-instruction")
        previous = before.get(successor)
        updated = pointers if previous is None else previous & pointers
        if previous is None or updated != previous:
            before[successor] = updated
            pending.append(successor)

    while pending:
        index = pending.popleft()
        pointers = before[index]
        offset = index * 8
        place = start + offset
        opcode, registers, branch_offset, _ = struct.unpack_from(
            "<BBhi", body, offset)
        destination = registers & 15
        source = registers >> 4
        instruction_class = opcode & 0x07
        next_index = index + 1

        if opcode == BPF_LDDW:
            pointers = (pointers & ~(1 << destination)) | (
                (1 << destination) if place in address_places else 0)
            next_index = index + 2
        elif opcode in (BPF_CALL, 0x8d):
            pointers &= ~0x3f
            if place in pointer_result_call_places:
                pointers |= 1
        elif instruction_class == 0:
            pointers &= ~1
        elif instruction_class == 1:
            pointers &= ~(1 << destination)
        elif instruction_class == 3 and opcode & 0xe0 == 0xc0:
            # Atomic fetch/xchg/cmpxchg forms may overwrite their source or R0.
            pointers &= ~((1 << source) | 1)
        elif instruction_class in (4, 7):
            operation = opcode & 0xf0
            register_source = bool(opcode & 0x08)
            if opcode == BPF_MOV64_REG:
                pointers = (pointers & ~(1 << destination)) | (
                    (1 << destination)
                    if pointers & (1 << source) else 0)
            elif (instruction_class == 7 and not register_source and
                  operation in (0x00, 0x10)):
                # A constant byte offset preserves pointer provenance.
                pass
            else:
                pointers &= ~(1 << destination)

        if opcode == BPF_EXIT:
            continue
        if instruction_class in (5, 6) and opcode not in (BPF_CALL, 0x8d):
            target = index + 1 + branch_offset
            merge(target, pointers)
            if opcode & 0xf0:
                merge(next_index, pointers)
        else:
            merge(next_index, pointers)

    return {start + index * 8: pointers
            for index, pointers in before.items()}


def bpf_call_forest_must_pointer_registers(
        code: bytes, owners: Sequence[Mapping[str, Any]],
        direct_sites: Mapping[str, Mapping[int, Mapping[str, Any]]],
        retained_call_places: set[int], forest_roots: set[str],
        pointer_result_call_places: set[int],
        pointer_address_places: set[int]) -> tuple[
            dict[int, int], dict[str, int],
            list[tuple[str, str, int, int]]]:
    """Propagate must-pointer arguments through the retained call graph.

    A component's entry mask is the intersection of the must-pointer argument
    masks that every retained incoming edge proves at the callee register
    set, so each interior proof holds on every entry path.  The retained
    edges are acyclic (call-graph back-edges are never retained), so the
    masks are fixed in one topological pass.  Components with no retained
    incoming edge begin with no pointer arguments because the synthetic
    registration prologue does not authenticate any component ABI
    parameters.
    """
    owners_by_id: dict[str, Mapping[str, Any]] = {}
    for owner in owners:
        identity = owner.get("id")
        if not isinstance(identity, str) or not identity or \
                identity in owners_by_id:
            fail("canonical BPF call forest component identity is malformed")
        owners_by_id[identity] = owner
    if (not forest_roots or
            any(identity not in owners_by_id for identity in forest_roots)):
        fail("canonical BPF call forest entry is malformed")

    retained_edges: dict[str, dict[int, str]] = {}
    in_count: dict[str, int] = {identity: 0 for identity in owners_by_id}
    for owner in owners:
        owner_id = owner["id"]
        for place, provider in sorted(direct_sites.get(owner_id, {}).items()):
            if place not in retained_call_places:
                continue
            provider_id = provider.get("id")
            if provider_id not in owners_by_id:
                fail("retained canonical BPF call leaves the selected forest")
            retained_edges.setdefault(owner_id, {})[place] = provider_id
            in_count[provider_id] += 1

    entry_pointers: dict[str, int] = {identity: 0 for identity in forest_roots}
    pending = collections.deque(
        sorted(identity for identity in owners_by_id
               if in_count[identity] == 0))
    before: dict[int, int] = {}
    pointer_edges: list[tuple[str, str, int, int]] = []
    processed: set[str] = set()
    while pending:
        owner_id = pending.popleft()
        if owner_id in processed:
            continue
        processed.add(owner_id)
        owner = owners_by_id[owner_id]
        states = bpf_must_pointer_registers_before(
            code, owner, pointer_result_call_places,
            pointer_address_places, entry_pointers.get(owner_id, 0))
        overlap = set(before) & set(states)
        if overlap:
            fail("canonical BPF call forest component extents overlap")
        before.update(states)
        for place, provider_id in \
                sorted(retained_edges.get(owner_id, {}).items()):
            arguments = states.get(place)
            if arguments is None:
                fail("retained canonical BPF call is unreachable")
            arguments &= 0x3e
            pointer_edges.append((owner_id, provider_id, place, arguments))
            previous = entry_pointers.get(provider_id)
            entry_pointers[provider_id] = (
                arguments if previous is None else previous & arguments)
            in_count[provider_id] -= 1
            if in_count[provider_id] == 0:
                pending.append(provider_id)
    if processed != set(owners_by_id):
        fail("canonical BPF component is absent from the retained call forest")
    if set(retained_call_places) != {place for _, _, place, _ in pointer_edges}:
        fail("retained canonical BPF call is absent from pointer provenance")
    return before, entry_pointers, pointer_edges


def bpf_must_stack_pointer_registers_before(
        code: bytes, owner: Mapping[str, Any],
        initial_stack_pointer_registers: int = 0) -> dict[int, int]:
    """Return registers that must carry a verifier stack pointer.

    This is intentionally separate from object-pointer provenance.  It exists
    to preserve canonical full-width stack fills, which the upstream verifier
    can type from an exact spilled register.  Unsupported writes and ambiguous
    joins drop the classification rather than projecting another object over
    the stack address.
    """
    start = owner["arena_offset"]
    size = owner["bytes"]
    if (not isinstance(start, int) or not isinstance(size, int) or
            start < 0 or size <= 0 or size & 7 or start + size > len(code)):
        fail("canonical BPF stack provenance extent is malformed")
    if (not isinstance(initial_stack_pointer_registers, int) or
            isinstance(initial_stack_pointer_registers, bool) or
            initial_stack_pointer_registers & ~0x3e):
        fail("canonical BPF stack argument provenance is malformed")
    body = code[start:start + size]
    count = len(body) // 8
    instruction_starts: set[int] = set()
    index = 0
    while index < count:
        instruction_starts.add(index)
        if body[index * 8] == BPF_LDDW:
            if index + 1 >= count:
                fail("canonical BPF stack provenance LDDW escapes component")
            index += 2
        else:
            index += 1

    before: dict[int, int] = {
        0: initial_stack_pointer_registers | 1 << 10}
    pending = collections.deque([0])

    def merge(successor: int, pointers: int) -> None:
        if successor == count:
            return
        if successor not in instruction_starts:
            fail("canonical BPF stack provenance targets a non-instruction")
        previous = before.get(successor)
        updated = pointers if previous is None else previous & pointers
        if previous is None or updated != previous:
            before[successor] = updated
            pending.append(successor)

    while pending:
        index = pending.popleft()
        pointers = before[index]
        offset = index * 8
        opcode, registers, branch_offset, _ = struct.unpack_from(
            "<BBhi", body, offset)
        destination = registers & 15
        source = registers >> 4
        instruction_class = opcode & 0x07
        next_index = index + 1

        if opcode == BPF_LDDW:
            pointers &= ~(1 << destination)
            next_index = index + 2
        elif opcode in (BPF_CALL, 0x8d):
            pointers &= ~0x3f
        elif instruction_class == 0:
            pointers &= ~1
        elif instruction_class == 1:
            pointers &= ~(1 << destination)
        elif instruction_class == 3 and opcode & 0xe0 == 0xc0:
            pointers &= ~((1 << source) | 1)
        elif instruction_class in (4, 7):
            operation = opcode & 0xf0
            register_source = bool(opcode & 0x08)
            if opcode == BPF_MOV64_REG:
                pointers = (pointers & ~(1 << destination)) | (
                    (1 << destination)
                    if pointers & (1 << source) else 0)
            elif (instruction_class == 7 and not register_source and
                  operation in (0x00, 0x10)):
                # A constant displacement preserves the stack object class.
                pass
            else:
                pointers &= ~(1 << destination)

        if opcode == BPF_EXIT:
            continue
        if instruction_class in (5, 6) and opcode not in (BPF_CALL, 0x8d):
            target = index + 1 + branch_offset
            merge(target, pointers)
            if opcode & 0xf0:
                merge(next_index, pointers)
        else:
            merge(next_index, pointers)

    return {start + index * 8: pointers
            for index, pointers in before.items()}


def bpf_call_forest_must_stack_pointer_registers(
        code: bytes, owners: Sequence[Mapping[str, Any]],
        direct_sites: Mapping[str, Mapping[int, Mapping[str, Any]]],
        retained_call_places: set[int], forest_roots: set[str]) -> tuple[
            dict[int, int], dict[str, int],
            list[tuple[str, str, int, int]]]:
    """Propagate exact stack-pointer arguments through the retained call
    graph.

    A component's entry mask is the intersection of the must-stack-pointer
    masks that every retained incoming edge proves, so each interior proof
    holds on every entry path.  The retained edges are acyclic, so the masks
    are fixed in one topological pass.  Components with no retained incoming
    edge begin with no stack-pointer arguments.
    """
    owners_by_id: dict[str, Mapping[str, Any]] = {}
    for owner in owners:
        identity = owner.get("id")
        if not isinstance(identity, str) or not identity or \
                identity in owners_by_id:
            fail("canonical BPF stack forest component identity is malformed")
        owners_by_id[identity] = owner
    if (not forest_roots or
            any(identity not in owners_by_id for identity in forest_roots)):
        fail("canonical BPF stack forest entry is malformed")

    retained_edges: dict[str, dict[int, str]] = {}
    in_count: dict[str, int] = {identity: 0 for identity in owners_by_id}
    for owner in owners:
        owner_id = owner["id"]
        for place, provider in sorted(direct_sites.get(owner_id, {}).items()):
            if place not in retained_call_places:
                continue
            provider_id = provider.get("id")
            if provider_id not in owners_by_id:
                fail("retained canonical BPF stack call leaves the selected forest")
            retained_edges.setdefault(owner_id, {})[place] = provider_id
            in_count[provider_id] += 1

    entry_pointers: dict[str, int] = {identity: 0 for identity in forest_roots}
    pending = collections.deque(
        sorted(identity for identity in owners_by_id
               if in_count[identity] == 0))
    before: dict[int, int] = {}
    pointer_edges: list[tuple[str, str, int, int]] = []
    processed: set[str] = set()
    while pending:
        owner_id = pending.popleft()
        if owner_id in processed:
            continue
        processed.add(owner_id)
        owner = owners_by_id[owner_id]
        states = bpf_must_stack_pointer_registers_before(
            code, owner, entry_pointers.get(owner_id, 0))
        overlap = set(before) & set(states)
        if overlap:
            fail("canonical BPF call forest component extents overlap")
        before.update(states)
        for place, provider_id in \
                sorted(retained_edges.get(owner_id, {}).items()):
            arguments = states.get(place)
            if arguments is None:
                fail("retained canonical BPF stack call is unreachable")
            arguments &= 0x3e
            pointer_edges.append((owner_id, provider_id, place, arguments))
            previous = entry_pointers.get(provider_id)
            entry_pointers[provider_id] = (
                arguments if previous is None else previous & arguments)
            in_count[provider_id] -= 1
            if in_count[provider_id] == 0:
                pending.append(provider_id)
    if processed != set(owners_by_id):
        fail("canonical BPF component is absent from the retained stack forest")
    if set(retained_call_places) != {place for _, _, place, _ in pointer_edges}:
        fail("retained canonical BPF call is absent from stack provenance")
    return before, entry_pointers, pointer_edges


def bpf_register_result_is_dereferenced(
        code: bytes, selected_by_id: Mapping[str, Mapping[str, Any]],
        direct_sites: Mapping[str, Mapping[int, Mapping[str, Any]]],
        owner: Mapping[str, Any], place: int, result_register: int,
        pointer_add_must: Mapping[int, int] | None = None,
        body_cache: dict[str, bytes] | None = None) -> bool:
    stack_slot_count = 64
    stack_unknown = 1 << 30

    def memory_width(opcode: int) -> int:
        return {0x00: 4, 0x08: 2, 0x10: 1, 0x18: 8}[opcode & 0x18]

    def overlapping_stack_slots(offset: int, width: int) -> int:
        if offset < -512 or offset + width > 0:
            return (1 << stack_slot_count) - 1
        result = 0
        for slot in range(stack_slot_count):
            start = -8 * (slot + 1)
            if max(start, offset) < min(start + 8, offset + width):
                result |= 1 << slot
        return result

    def exact_stack_slot(offset: int) -> int | None:
        if -512 <= offset <= -8 and offset & 7 == 0:
            return -offset // 8 - 1
        return None

    initial = (place - owner["arena_offset"]) // 8 + 1
    stack_offsets: list[int | None] = [None] * 11
    stack_offsets[10] = 0
    pending = [(owner["id"], initial, 1 << result_register, 0,
                tuple(stack_offsets))]
    seen = set()
    bodies = {} if body_cache is None else body_cache
    while pending:
        owner_id, index, aliases, stack_aliases, stack_offsets_value = \
            pending.pop()
        state = (owner_id, index, aliases, stack_aliases,
                 stack_offsets_value)
        if state in seen or not aliases and not stack_aliases:
            continue
        seen.add(state)
        current = selected_by_id.get(owner_id)
        if current is None:
            fail("canonical BPF result use enters an unselected component")
        start = current["arena_offset"]
        body = bodies.get(owner_id)
        if body is None:
            body = code[start:start + current["bytes"]]
            bodies[owner_id] = body
        count = len(body) // 8
        if index == count:
            continue
        if not 0 <= index < count:
            fail("canonical BPF result use escapes its component")
        offset = index * 8
        opcode, registers, memory_offset, immediate = struct.unpack_from(
            "<BBhi", body, offset)
        destination = registers & 15
        source = registers >> 4
        instruction_class = opcode & 0x07
        stack_offsets = list(stack_offsets_value)
        successors: list[tuple[str, int, int, int,
                               tuple[int | None, ...]]] = []
        if instruction_class == 1:
            if aliases & (1 << source):
                return pointer_add_must is None
            aliases &= ~(1 << destination)
            stack_offsets[destination] = None
            base = stack_offsets_value[source]
            if (opcode == BPF_LDX_DW and base is not None and
                    base != stack_unknown):
                slot = exact_stack_slot(base + memory_offset)
                if slot is not None and stack_aliases & (1 << slot):
                    aliases |= 1 << destination
            successors.append((owner_id, index + 1, aliases,
                               stack_aliases, tuple(stack_offsets)))
        elif instruction_class in (2, 3):
            if aliases & (1 << destination):
                return pointer_add_must is None
            base = stack_offsets_value[destination]
            if base is not None:
                if base == stack_unknown:
                    stack_aliases = 0
                else:
                    address = base + memory_offset
                    stack_aliases &= ~overlapping_stack_slots(
                        address, memory_width(opcode))
                    if (instruction_class == 3 and
                            opcode == BPF_STX_DW and
                            aliases & (1 << source)):
                        slot = exact_stack_slot(address)
                        if slot is not None:
                            stack_aliases |= 1 << slot
            successors.append((owner_id, index + 1, aliases,
                               stack_aliases, tuple(stack_offsets)))
        elif opcode == BPF_LDDW:
            aliases &= ~(1 << destination)
            stack_offsets[destination] = None
            successors.append((owner_id, index + 2, aliases,
                               stack_aliases, tuple(stack_offsets)))
        elif instruction_class in (4, 7):
            if pointer_add_must is not None and opcode == BPF_ADD64_REG:
                destination_is_scalar = bool(aliases & (1 << destination))
                source_is_scalar = bool(aliases & (1 << source))
                pointers = pointer_add_must.get(start + offset, 0)
                joined = destination != source and (
                    (source_is_scalar and not destination_is_scalar and
                     pointers & (1 << destination)) or
                    (destination_is_scalar and not source_is_scalar and
                     pointers & (1 << source)))
                if joined and bpf_register_result_is_dereferenced(
                        code, selected_by_id, direct_sites, current,
                        start + offset, destination, body_cache=bodies):
                    return True
            updated = aliases & ~(1 << destination)
            operation = opcode & 0xf0
            register_source = bool(opcode & 0x08)
            if operation == 0xb0:
                if register_source and aliases & (1 << source):
                    updated |= 1 << destination
                stack_offsets[destination] = (
                    stack_offsets_value[source]
                    if instruction_class == 7 and register_source else None)
            else:
                if aliases & (1 << destination):
                    updated |= 1 << destination
                if instruction_class == 4:
                    stack_offsets[destination] = None
                elif (not register_source and operation in (0x00, 0x10) and
                      stack_offsets_value[destination] is not None):
                    base = stack_offsets_value[destination]
                    if base != stack_unknown:
                        adjusted = (
                            base + immediate if operation == 0x00 else
                            base - immediate)
                        stack_offsets[destination] = (
                            adjusted if -512 <= adjusted <= 0 else
                            stack_unknown)
                elif stack_offsets_value[destination] is not None:
                    stack_offsets[destination] = stack_unknown
            successors.append((owner_id, index + 1, updated,
                               stack_aliases, tuple(stack_offsets)))
        elif opcode in (BPF_CALL, 0x8d):
            arguments = aliases & 0x3e
            provider = direct_sites[current["id"]].get(start + offset)
            exact_stack_arguments = {
                register: stack_offsets_value[register]
                for register in range(1, 6)
                if (stack_offsets_value[register] is not None and
                    stack_offsets_value[register] != stack_unknown)}
            if provider is not None and arguments:
                callee_stack_offsets: list[int | None] = [None] * 11
                callee_stack_offsets[10] = 0
                successors.append((provider["id"], 0, arguments, 0,
                                   tuple(callee_stack_offsets)))
            if (provider is not None and stack_aliases and
                    exact_stack_arguments):
                callee_stack_offsets: list[int | None] = [None] * 11
                for register, stack_offset in exact_stack_arguments.items():
                    callee_stack_offsets[register] = stack_offset
                successors.append((provider["id"], 0, arguments,
                                   stack_aliases,
                                   tuple(callee_stack_offsets)))
            # A called component may overwrite any caller-stack object that
            # it receives.  Explore its exact argument view above, but do not
            # retain caller-side slot facts after the call returns.
            if any(stack_offsets_value[register] is not None
                   for register in range(1, 6)):
                stack_aliases = 0
            for register in range(6):
                stack_offsets[register] = None
            successors.append((owner_id, index + 1, aliases & ~0x3f,
                               stack_aliases, tuple(stack_offsets)))
        elif instruction_class in (5, 6):
            if opcode != BPF_EXIT:
                branch = index + 1 + memory_offset
                successors.append((owner_id, branch, aliases,
                                   stack_aliases, tuple(stack_offsets)))
                if opcode & 0xf0:
                    successors.append((owner_id, index + 1, aliases,
                                       stack_aliases,
                                       tuple(stack_offsets)))
        else:
            successors.append((owner_id, index + 1, aliases,
                               stack_aliases, tuple(stack_offsets)))
        pending.extend(successors)
    return False


def bpf_register_result_is_unused(code: bytes, owner: Mapping[str, Any],
                                  place: int) -> bool:
    """Prove that a call's r0 result is killed before any observable use."""
    start = owner["arena_offset"]
    size = owner["bytes"]
    if (not isinstance(start, int) or not isinstance(size, int) or
            start < 0 or size <= 0 or size & 7 or start + size > len(code) or
            not start <= place < start + size or place & 7):
        fail("canonical BPF result-use extent is malformed")
    body = code[start:start + size]
    count = len(body) // 8
    pending = [(place - start) // 8 + 1]
    seen: set[int] = set()
    while pending:
        index = pending.pop()
        if index in seen:
            continue
        seen.add(index)
        if index == count:
            return False
        opcode, registers, offset, _ = struct.unpack_from(
            "<BBhi", body, index * 8)
        destination = registers & 15
        source = registers >> 4
        instruction_class = opcode & 0x07
        if opcode == BPF_LDDW:
            if destination == 0:
                continue
            pending.append(index + 2)
        elif opcode in (BPF_CALL, 0x8d):
            continue
        elif instruction_class in (4, 7):
            if opcode & 0x08 and source == 0:
                return False
            if destination == 0:
                continue
            pending.append(index + 1)
        elif instruction_class == 1:
            if source == 0:
                return False
            if destination == 0:
                continue
            pending.append(index + 1)
        elif instruction_class in (2, 3):
            if destination == 0 or instruction_class == 3 and source == 0:
                return False
            pending.append(index + 1)
        elif instruction_class in (5, 6):
            if opcode == BPF_EXIT:
                return False
            if destination == 0 or opcode & 0x08 and source == 0:
                return False
            pending.append(index + 1 + offset)
            if opcode & 0xf0:
                pending.append(index + 1)
        else:
            pending.append(index + 1)
    return True


def llvm_pointer_globals(paths: Sequence[pathlib.Path]) -> set[str]:
    pattern = re.compile(
        r'^@(?P<name>[A-Za-z$._][A-Za-z0-9$._-]*)\s*=.*\bglobal\s+ptr\b')
    names = set()
    for path in paths:
        with path.open(encoding="utf-8") as source:
            for line in source:
                match = pattern.match(line)
                if match:
                    names.add(match.group("name"))
    return names


def llvm_direct_call_map(paths: Sequence[pathlib.Path]) -> dict[str, set[str]]:
    """Return direct source call edges from authenticated LLVM definitions."""
    header = re.compile(r'^define\b.*@(?P<name>[A-Za-z$._][A-Za-z0-9$._-]*)\(')
    call = re.compile(r'\bcall\b[^@\n]*@(?P<name>[A-Za-z$._][A-Za-z0-9$._-]*)\(')
    result: dict[str, set[str]] = collections.defaultdict(set)
    for path in paths:
        current = None
        with path.open(encoding="utf-8") as source:
            for line in source:
                match = header.match(line)
                if match:
                    current = match.group("name")
                    continue
                if current is None:
                    continue
                if line.startswith("}"):
                    current = None
                    continue
                result[current].update(value.group("name")
                                       for value in call.finditer(line))
    return dict(result)


def llvm_external_declarations(paths: Sequence[pathlib.Path]) -> set[str]:
    """Return functions declared but not defined in authenticated LLVM IR."""
    name = r"[A-Za-z$._][A-Za-z0-9$._-]*"
    declaration = re.compile(rf"^declare\b[^@\n]*@(?P<name>{name})\(")
    defined = set(llvm_function_abi_profiles(paths))
    declared = set()
    for path in paths:
        with path.open(encoding="utf-8") as source:
            for line in source:
                match = declaration.match(line)
                if match:
                    declared.add(match.group("name"))
    return declared - defined


def llvm_pointer_functions(paths: Sequence[pathlib.Path]) -> set[str]:
    pattern = re.compile(
        r'^define\s+[^@\n]*\bptr\s+@(?P<name>[A-Za-z$._][A-Za-z0-9$._-]*)\(')
    names = set()
    for path in paths:
        with path.open(encoding="utf-8") as source:
            for line in source:
                match = pattern.match(line)
                if match:
                    names.add(match.group("name"))
    return names


def llvm_function_return_profiles(
        paths: Sequence[pathlib.Path]) -> dict[str, dict[str, Any]]:
    """Authenticate exact LLVM definitions whose BPF ABI needs an R0 type."""
    function_name = r"[A-Za-z$._][A-Za-z0-9$._-]*"
    definition = re.compile(
        rf"^define\s+[^@\n]*@(?P<name>{function_name})\(")
    void_definition = re.compile(
        rf"^define\s+[^@\n]*\bvoid\s+@(?P<name>{function_name})\(")
    alias_definition = re.compile(
        rf"^@(?P<name>{function_name})\s*=\s*[^\n]*\balias\b[^@\n]*"
        rf"\bptr\s+@(?P<target>{function_name})(?:\s|,|$)")
    attribute_definition = re.compile(
        r"^attributes\s+#(?P<group>[0-9]+)\s*=\s*\{(?P<body>.*)\}\s*$")
    attribute_reference = re.compile(r"(?:^|\s)#(?P<group>[0-9]+)(?=\s|$)")
    quoted_string = re.compile(r'"(?:\\.|[^"\\])*"')
    definitions: dict[str, dict[str, Any]] = {}
    aliases: dict[str, dict[str, Any]] = {}
    for path in paths:
        source_identity = source_component.sha256_file(path)
        attribute_groups: dict[int, dict[str, Any]] = {}
        with path.open(encoding="utf-8") as source:
            for raw_line in source:
                line = raw_line.rstrip("\n")
                semantic_line = quoted_string.sub(
                    '""', line).split(";", 1)[0]
                match = attribute_definition.match(semantic_line)
                if match is None:
                    continue
                group = int(match.group("group"))
                if group in attribute_groups:
                    fail("LLVM function attribute identity is ambiguous")
                attribute_groups[group] = {
                    "line_sha256": source_component.sha256_bytes(
                        line.encode()),
                    "does_not_return": re.search(
                        r"(?:^|\s)noreturn(?:\s|$)",
                        match.group("body")) is not None,
                }
        with path.open(encoding="utf-8") as source:
            for raw_line in source:
                line = raw_line.rstrip("\n")
                semantic_line = quoted_string.sub(
                    '""', line).split(";", 1)[0]
                match = definition.match(semantic_line)
                alias_match = alias_definition.match(semantic_line)
                if match is None and alias_match is None:
                    continue
                name = (match if match is not None else alias_match).group(
                    "name")
                if name in definitions or name in aliases:
                    fail("LLVM function return identity is ambiguous")
                record = {
                    "source_artifact_sha256": source_identity,
                    "line_sha256": source_component.sha256_bytes(
                        line.encode()),
                }
                if match is not None:
                    references = [int(value) for value in
                                  attribute_reference.findall(semantic_line)]
                    if len(references) > 1:
                        fail("LLVM function attribute identity is ambiguous")
                    group = references[0] if references else None
                    group_record = (attribute_groups.get(group)
                                    if group is not None else None)
                    if group is not None and group_record is None:
                        fail("LLVM function attribute identity is incomplete")
                    definitions[name] = {
                        **record,
                        "returns_void": void_definition.match(
                            semantic_line) is not None,
                        "does_not_return": bool(
                            group_record is not None and
                            group_record["does_not_return"]),
                        "function_attribute_group": group,
                        "function_attribute_group_sha256": (
                            group_record["line_sha256"]
                            if group_record is not None else None),
                        "noreturn_proof": (
                            "function-attribute-group"
                            if group_record is not None and
                            group_record["does_not_return"] else None),
                    }
                else:
                    aliases[name] = {
                        **record,
                        "target": alias_match.group("target"),
                    }

    profiles: dict[str, dict[str, Any]] = {}
    for name, record in definitions.items():
        profiles[name] = {
            "function": name,
            "definition_function": name,
            "returns_void": record["returns_void"],
            "does_not_return": record["does_not_return"],
            "function_attribute_group": record["function_attribute_group"],
            "function_attribute_group_sha256":
                record["function_attribute_group_sha256"],
            "noreturn_proof": record["noreturn_proof"],
            "source_artifact_sha256s": [
                record["source_artifact_sha256"]],
            "definition_sha256": record["line_sha256"],
            "alias_chain": [],
            "alias_definition_sha256s": [],
        }
    for name in sorted(aliases):
        chain: list[str] = []
        alias_hashes: list[str] = []
        source_hashes: set[str] = set()
        target = name
        seen: set[str] = set()
        while target in aliases:
            if target in seen:
                fail("LLVM function return alias cycle is ambiguous")
            seen.add(target)
            chain.append(target)
            alias_hashes.append(aliases[target]["line_sha256"])
            source_hashes.add(aliases[target]["source_artifact_sha256"])
            target = aliases[target]["target"]
        definition_record = definitions.get(target)
        if definition_record is None:
            continue
        source_hashes.add(definition_record["source_artifact_sha256"])
        profiles[name] = {
            "function": name,
            "definition_function": target,
            "returns_void": definition_record["returns_void"],
            "does_not_return": definition_record["does_not_return"],
            "function_attribute_group":
                definition_record["function_attribute_group"],
            "function_attribute_group_sha256":
                definition_record["function_attribute_group_sha256"],
            "noreturn_proof": definition_record["noreturn_proof"],
            "source_artifact_sha256s": sorted(source_hashes),
            "definition_sha256": definition_record["line_sha256"],
            "alias_chain": chain,
            "alias_definition_sha256s": alias_hashes,
        }
    return profiles


def llvm_void_component_profiles(
        component: Mapping[str, Any],
        profiles: Mapping[str, Mapping[str, Any]]) -> list[Mapping[str, Any]]:
    aliases = component.get("aliases")
    if not isinstance(aliases, list) or any(
            not isinstance(alias, str) or not alias for alias in aliases):
        fail("canonical BPF component aliases are malformed")
    matches = [profiles[alias] for alias in aliases if alias in profiles]
    if not matches or not any(record["returns_void"] for record in matches):
        return []
    if (len(matches) != len(aliases) or
            any(not record["returns_void"] for record in matches)):
        fail("canonical BPF component has an ambiguous LLVM void ABI")
    return sorted(matches, key=lambda record: record["function"])


def llvm_terminal_effect_koperation_pair(
        code: bytes, component: Mapping[str, Any],
        relocations: Sequence[Mapping[str, Any]],
        portal_by_relocation: Mapping[str, Mapping[str, Any]],
        provider_semantics: Mapping[str, Mapping[str, Any]],
        relation: Mapping[str, Any]) -> dict[str, Any]:
    """Bind one LLVM-authenticated terminal relation to canonical BPF.

    The sidecar, not textual LLVM inspection here, is the sole authority that
    the source call and self-loop form one terminal effect.  The original
    fall-through pause descriptor remains shared and is authenticated only as
    the source effect whose native bytes the distinct terminal KOperation
    replaces.
    """
    aliases = component.get("aliases")
    start = component.get("arena_offset")
    size = component.get("bytes")
    if (not isinstance(aliases, list) or
            relation.get("caller_function") not in aliases or
            not isinstance(start, int) or isinstance(start, bool) or
            not isinstance(size, int) or isinstance(size, bool) or
            start < 0 or size != 16 or start + size > len(code)):
        fail("LLVM terminal-effect component extent is malformed")
    canonical_body = bytes(code[start:start + size])
    expected_body = (
        struct.pack("<BBhi", BPF_CALL, BPF_PSEUDO_CALL << 4, 0, -1) +
        struct.pack("<BBhi", BPF_JA, 0, -2, 0))
    if canonical_body != expected_body:
        fail("LLVM terminal-effect canonical BPF pair differs")
    if len(relocations) != 1:
        fail("LLVM terminal-effect KOperation binding is ambiguous")
    relocation = relocations[0]
    relocation_identity = relocation.get("id")
    portal = portal_by_relocation.get(relocation_identity)
    relocation_identities = (portal.get("relocation_ids")
                             if isinstance(portal, Mapping) else None)
    if (relocation.get("relocation") != "R_BPF_64_32" or
            relocation.get("target_arena") != "successor-code" or
            relocation.get("target_arena_offset") != start or
            relocation.get("native_fallback") != 0 or
            not isinstance(relocation_identity, str) or
            not relocation_identity.startswith("sha256:") or
            not isinstance(portal, Mapping) or
            not isinstance(relocation_identities, list) or
            relocation_identity not in relocation_identities or
            relocation.get("provider_id") != portal.get("provider_id") or
            relocation.get("symbol") != relation.get("callee_function") or
            relocation.get("symbol") != portal.get("target_symbol") or
            portal.get("descriptor_identities") !=
            [relation.get("descriptor_identity")]):
        fail("LLVM terminal-effect KOperation binding is incomplete")
    semantics = verified_void_sideeffect_koperation(
        portal, provider_semantics)
    if (semantics is None or
            semantics.get("symbol") != relation.get("callee_function") or
            semantics.get("descriptor_identity") !=
            relation.get("descriptor_identity") or
            not isinstance(portal.get("target_symbol_id"), str) or
            not portal["target_symbol_id"].startswith("sha256:")):
        fail("LLVM terminal-effect source semantics are not verified")
    if (semantics.get("template") != TERMINAL_SOURCE_TEMPLATE or
            semantics.get("template_sha256") !=
            TERMINAL_SOURCE_TEMPLATE_SHA256):
        fail("LLVM terminal-effect semantic equivalence is not proved")
    return {
        "component_identity": component.get("id"),
        "canonical_body": canonical_body,
        "semantic_equivalence_contract":
            TERMINAL_EFFECT_EQUIVALENCE_CONTRACT,
        "relation": dict(relation),
        "relocation": dict(relocation),
        "portal": dict(portal),
        "semantics": dict(semantics),
    }


def llvm_ptrtoint_functions(paths: Sequence[pathlib.Path]) -> set[str]:
    definition = re.compile(
        r'^define\s+[^@\n]*@(?P<name>[A-Za-z$._][A-Za-z0-9$._-]*)\(')
    names = set()
    current = None
    for path in paths:
        with path.open(encoding="utf-8") as source:
            for line in source:
                match = definition.match(line)
                if match:
                    current = match.group("name")
                if current is not None and "ptrtoint ptr " in line:
                    names.add(current)
                if current is not None and line.startswith("}"):
                    current = None
    return names


def llvm_pointer_integer_relations(
        paths: Sequence[pathlib.Path]) -> list[dict[str, Any]]:
    """Authenticate pointer masks, immediate tags, and phi sentinels."""
    local = r"%[-A-Za-z$._0-9]+"
    function_name = r"[A-Za-z$._][A-Za-z0-9$._-]*"
    definition = re.compile(
        rf"^define\s+[^@\n]*@(?P<name>{function_name})\(")
    assignment = re.compile(rf"^\s*(?P<result>{local})\s*=\s*(?P<body>.+)$")
    ptrtoint = re.compile(
        rf"^ptrtoint\s+ptr\s+(?P<pointer>{local})\s+to\s+"
        rf"i(?P<bits>[0-9]+)(?:\s|,|$)")
    integer_operation = re.compile(
        rf"^(?P<operation>and|or)(?:\s+disjoint)?\s+"
        rf"i(?P<bits>[0-9]+)\s+(?P<left>{local}|-?[0-9]+),\s+"
        rf"(?P<right>{local}|-?[0-9]+)(?:\s|,|$)")
    inttoptr = re.compile(
        rf"^inttoptr\s+i(?P<bits>[0-9]+)\s+(?P<value>{local})\s+"
        rf"to\s+ptr(?:\s|,|$)")
    constant_pointer = re.compile(
        r"inttoptr\s*\(i(?P<bits>[0-9]+)\s+(?P<value>-?[0-9]+)\s+"
        r"to\s+ptr\)")
    value_name = re.compile(local)
    relations: list[dict[str, Any]] = []

    def analyze(name: str, body: list[str], source_identity: str) -> None:
        definitions: dict[str, dict[str, Any]] = {}
        uses: collections.Counter[str] = collections.Counter()
        for ordinal, line in enumerate(body, 1):
            match = assignment.match(line)
            result = match.group("result") if match else None
            for value in value_name.findall(line):
                if value != result:
                    uses[value] += 1
            if match:
                definitions[result] = {
                    "ordinal": ordinal,
                    "instruction": line.strip(),
                    "body": match.group("body"),
                }

        pointer_integers: dict[str, dict[str, Any]] = {}
        integer_tags: dict[str, dict[str, Any]] = {}
        for value, record in definitions.items():
            match = ptrtoint.match(record["body"])
            if match:
                pointer_integers[value] = {
                    **record,
                    "pointer_value": match.group("pointer"),
                    "bits": int(match.group("bits")),
                }
                continue
            match = integer_operation.match(record["body"])
            if match is None:
                continue
            left = match.group("left")
            right = match.group("right")
            pointer_value = left if left in pointer_integers else right
            constant_value = right if pointer_value == left else left
            source = pointer_integers.get(pointer_value)
            if source is None or not re.fullmatch(r"-?[0-9]+", constant_value):
                continue
            constant = int(constant_value)
            if (constant <= 0 or int(match.group("bits")) != source["bits"] or
                    match.group("operation") not in {"and", "or"}):
                continue
            relation = {
                "function": name,
                "source_artifact_sha256": source_identity,
                "relation_kind": ("llvm-pointer-low-mask" if
                    match.group("operation") == "and" else
                    "llvm-immediate-pointer-tag"),
                "pointer_value": source["pointer_value"],
                "pointer_integer_value": pointer_value,
                "integer_result_value": value,
                "bits": source["bits"],
                "constant": constant,
                "pointer_source_ordinal": source["ordinal"],
                "integer_source_ordinal": record["ordinal"],
                "pointer_instruction": source["instruction"],
                "integer_instruction": record["instruction"],
                "fail_closed_on_ambiguity": True,
            }
            if match.group("operation") == "and":
                relation["identity"] = source_component.stable_id(
                    "llvm-pointer-low-mask-v1", source_identity, name,
                    source["ordinal"], record["ordinal"], constant,
                    source["instruction"], record["instruction"])
                relations.append(relation)
            else:
                integer_tags[value] = relation

        for value, record in definitions.items():
            match = inttoptr.match(record["body"])
            if match is None:
                continue
            tag = integer_tags.get(match.group("value"))
            if (tag is None or int(match.group("bits")) != tag["bits"] or
                    uses[match.group("value")] != 1):
                continue
            tag = {**tag,
                   "pointer_result_value": value,
                   "pointer_result_ordinal": record["ordinal"],
                   "pointer_result_instruction": record["instruction"]}
            tag["identity"] = source_component.stable_id(
                "llvm-immediate-pointer-tag-v1", source_identity, name,
                tag["pointer_source_ordinal"],
                tag["integer_source_ordinal"], record["ordinal"],
                tag["constant"], tag["pointer_instruction"],
                tag["integer_instruction"], record["instruction"])
            relations.append(tag)

        for ordinal, line in enumerate(body, 1):
            stripped = line.strip()
            if " = phi ptr " not in stripped and " = select " not in stripped:
                continue
            for occurrence, match in enumerate(
                    constant_pointer.finditer(line), 1):
                relation = {
                    "function": name,
                    "source_artifact_sha256": source_identity,
                    "relation_kind": "llvm-pointer-phi-sentinel",
                    "bits": int(match.group("bits")),
                    "constant": int(match.group("value")),
                    "source_ordinal": ordinal,
                    "source_occurrence": occurrence,
                    "source_instruction": stripped,
                    "fail_closed_on_ambiguity": True,
                }
                relation["identity"] = source_component.stable_id(
                    "llvm-pointer-phi-sentinel-v1", source_identity,
                    name, ordinal, occurrence,
                    relation["bits"], relation["constant"], stripped)
                relations.append(relation)

    for path in paths:
        source_identity = source_component.sha256_file(path)
        current_name = None
        body: list[str] = []
        with path.open(encoding="utf-8") as source:
            for line in source:
                match = definition.match(line)
                if match:
                    if current_name is not None:
                        fail("LLVM pointer-integer definition is nested")
                    current_name = match.group("name")
                    body = []
                elif current_name is not None and line.startswith("}"):
                    analyze(current_name, body, source_identity)
                    current_name = None
                    body = []
                elif current_name is not None:
                    body.append(line)
        if current_name is not None:
            fail("LLVM pointer-integer definition is unterminated")
    relations.sort(key=lambda value: (
        value["function"], value.get("integer_source_ordinal",
                                      value.get("source_ordinal", 0)),
        value["relation_kind"], value["identity"]))
    if len(relations) != len({value["identity"] for value in relations}):
        fail("LLVM pointer-integer relation is ambiguous")
    return relations


def llvm_runtime_constant_relations(
        paths: Sequence[pathlib.Path]) -> list[dict[str, Any]]:
    """Authenticate integer loads from the kernel's post-init constants.

    The relation deliberately comes from resolved LLVM, not a BPF symbol or
    address heuristic.  Runtime binding later requires the same global's
    authenticated symbol, section, width, and frozen image bytes.
    """
    name = r"[A-Za-z$._][A-Za-z0-9$._-]*"
    local = r"%[-A-Za-z$._0-9]+"
    global_definition = re.compile(
        rf'^@(?P<name>{name})\s*=.*\bglobal\s+i(?P<bits>8|16|32|64)\b.*'
        r'section\s+"\.data\.\.ro_after_init"')
    function_definition = re.compile(
        rf'^define\s+[^@\n]*@(?P<name>{name})\(')
    assignment = re.compile(rf'^\s*(?P<result>{local})\s*=\s*(?P<body>.+)$')
    load = re.compile(
        rf'^load\s+i(?P<bits>8|16|32|64),\s+ptr\s+@(?P<global>{name})'
        r'(?:,|$)')
    subtraction = re.compile(
        rf'^sub(?:\s+\w+)*\s+i(?P<bits>8|16|32|64)\s+'
        rf'(?P<constant>-?[0-9]+),\s+(?P<value>{local})(?:,|$)')
    relations: list[dict[str, Any]] = []
    for path in paths:
        source_identity = source_component.sha256_file(path)
        globals_by_name: dict[str, int] = {}
        lines = path.read_text(encoding="utf-8").splitlines()
        for line in lines:
            match = global_definition.match(line)
            if match:
                globals_by_name[match.group("name")] = int(match.group("bits"))
        current = None
        body: list[str] = []

        def analyze(function: str, function_body: Sequence[str]) -> None:
            definitions: dict[str, tuple[int, str]] = {}
            uses: collections.Counter[str] = collections.Counter()
            for ordinal, line in enumerate(function_body, 1):
                match = assignment.match(line)
                result = match.group("result") if match else None
                for value in re.findall(local, line):
                    if value != result:
                        uses[value] += 1
                if match:
                    definitions[result] = (ordinal, match.group("body"))
            operands = {
                value: tuple(re.findall(local, expression))
                for value, (_, expression) in definitions.items()}
            pointer_integers = {
                value for value, (_, expression) in definitions.items()
                if expression.startswith("ptrtoint ptr ")}

            def depends(value: str, targets: AbstractSet[str],
                        seen: set[str] | None = None) -> bool:
                if value in targets:
                    return True
                visited = set() if seen is None else seen
                if value in visited:
                    return False
                visited.add(value)
                return any(depends(operand, targets, visited)
                           for operand in operands.get(value, ()))

            for value, (ordinal, expression) in definitions.items():
                match = load.match(expression)
                if (match is None or
                        globals_by_name.get(match.group("global")) !=
                        int(match.group("bits"))):
                    continue
                projection_kind = "exact-frozen-value"
                projection_value = None
                derived_ordinal = None
                for candidate, (candidate_ordinal, candidate_expression) in \
                        definitions.items():
                    sub = subtraction.match(candidate_expression)
                    if (sub is not None and sub.group("value") == value and
                            int(sub.group("bits")) == int(match.group("bits")) and
                            uses[value] == 1):
                        pointer_add = any(
                            add_expression.startswith("add ") and
                            any(depends(operand, {candidate})
                                for operand in operands.get(add_value, ())) and
                            any(depends(operand, pointer_integers)
                                for operand in operands.get(add_value, ()))
                            for add_value, (_, add_expression) in
                            definitions.items())
                        if not pointer_add:
                            continue
                        projection_kind = "zero-derived-offset"
                        projection_value = int(sub.group("constant"))
                        derived_ordinal = candidate_ordinal
                        break
                relation = {
                    "function": function,
                    "source_artifact_sha256": source_identity,
                    "source_global": match.group("global"),
                    "scalar_bits": int(match.group("bits")),
                    "load_instruction_ordinal": ordinal,
                    "load_result": value,
                    "load_use_count": uses[value],
                    "projection_kind": projection_kind,
                    "projection_value": projection_value,
                    "derived_instruction_ordinal": derived_ordinal,
                    "relation_kind": "post-init-runtime-constant-load",
                    "transform": "authentication-only-no-ir-rewrite",
                    "fail_closed_on_ambiguity": True,
                }
                relation["identity"] = source_component.stable_id(
                    "llvm-post-init-runtime-constant-v1", source_identity,
                    function, ordinal, match.group("global"),
                    relation["scalar_bits"], projection_kind,
                    projection_value, derived_ordinal)
                relations.append(relation)

        for line in lines:
            match = function_definition.match(line)
            if match:
                if current is not None:
                    fail("LLVM runtime-constant definition is nested")
                current = match.group("name")
                body = []
            elif current is not None and line.startswith("}"):
                analyze(current, body)
                current, body = None, []
            elif current is not None:
                body.append(line)
        if current is not None:
            fail("LLVM runtime-constant definition is unterminated")
    relations.sort(key=lambda value: (
        value["function"], value["load_instruction_ordinal"],
        value["source_global"], value["identity"]))
    if len(relations) != len({value["identity"] for value in relations}):
        fail("LLVM runtime-constant relation is ambiguous")
    return relations


def _llvm_parameter_list(definition: str, opening: int) -> list[str] | None:
    depth = 0
    closing = None
    for index in range(opening, len(definition)):
        value = definition[index]
        if value == "(":
            depth += 1
        elif value == ")":
            depth -= 1
            if depth == 0:
                closing = index
                break
        if depth < 0:
            return None
    if closing is None:
        return None
    parameters = []
    start = opening + 1
    depths = {"(": 0, "[": 0, "{": 0, "<": 0}
    closing_for = {")": "(", "]": "[", "}": "{", ">": "<"}
    for index in range(start, closing):
        value = definition[index]
        if value in depths:
            depths[value] += 1
        elif value in closing_for:
            key = closing_for[value]
            depths[key] -= 1
            if depths[key] < 0:
                return None
        elif value == "," and not any(depths.values()):
            parameters.append(definition[start:index].strip())
            start = index + 1
    parameters.append(definition[start:closing].strip())
    return parameters


def llvm_nonnull_select_pointer_calls(
        paths: Sequence[pathlib.Path]) -> list[dict[str, Any]]:
    """Authenticate direct pointer flow through a null-select call edge.

    The verifier request may prove a caller parameter to be a non-null pointer
    even when canonical LLVM retains a tagged sentinel for its null case.  Bind
    only the exact SSA shape `icmp {eq,ne} param,null -> select -> direct call`;
    the caller-side pointer binding makes the sentinel arm unreachable in the
    verifier projection without misclassifying a backend spill as a must slot.
    """
    local = r"%[-A-Za-z$._0-9]+"
    function_name = r"[A-Za-z$._][A-Za-z0-9$._-]*"
    definition = re.compile(
        rf"^define\s+[^@\n]*@(?P<name>{function_name})\(")
    comparison = re.compile(
        rf"^\s*(?P<result>{local})\s*=\s*icmp\s+"
        rf"(?P<predicate>eq|ne)\s+ptr\s+(?P<value>{local}),\s+null(?:\s|,)")
    selection = re.compile(
        rf"^\s*(?P<result>{local})\s*=\s*select\s+i1\s+"
        rf"(?P<condition>{local}),\s+ptr\s+(?P<true>[^,]+),\s+"
        rf"ptr\s+(?P<false>{local})(?:\s|,)")
    reversed_selection = re.compile(
        rf"^\s*(?P<result>{local})\s*=\s*select\s+i1\s+"
        rf"(?P<condition>{local}),\s+ptr\s+(?P<true>{local}),\s+"
        rf"ptr\s+(?P<false>inttoptr\s*\([^\n]+\))(?:\s|,)")
    sentinel = re.compile(
        r"^inttoptr\s*\(i64\s+(?P<value>-?[0-9]+)\s+to\s+ptr\)$")
    direct_call = re.compile(
        rf"\bcall\b[^@\n]*@(?P<callee>{function_name})\(")
    value_name = re.compile(local)
    relations: list[dict[str, Any]] = []

    def analyze(name: str, header: str, body: list[str]) -> None:
        opening = header.find("(", header.find("@"))
        parameters = _llvm_parameter_list(header, opening)
        if parameters is None or not 0 < len(parameters) <= 5 or \
                any(value == "..." for value in parameters):
            return
        pointer_parameters: dict[str, int] = {}
        for index, parameter in enumerate(parameters):
            values = value_name.findall(parameter)
            if parameter.startswith("ptr ") and values:
                pointer_parameters[values[-1]] = index

        comparisons: dict[str, dict[str, Any]] = {}
        selections: dict[str, dict[str, Any]] = {}
        for ordinal, line in enumerate(body, 1):
            match = comparison.match(line)
            if match and match.group("value") in pointer_parameters:
                comparisons[match.group("result")] = {
                    "parameter": match.group("value"),
                    "predicate": match.group("predicate"),
                    "ordinal": ordinal,
                    "instruction": line.strip(),
                }
                continue
            match = selection.match(line)
            reversed_match = reversed_selection.match(line)
            if match:
                condition = comparisons.get(match.group("condition"))
                sentinel_match = sentinel.match(match.group("true").strip())
                if (condition is not None and sentinel_match and
                        condition["predicate"] == "eq" and
                        match.group("false") == condition["parameter"]):
                    selections[match.group("result")] = {
                        **condition,
                        "sentinel": int(sentinel_match.group("value")),
                        "select_ordinal": ordinal,
                        "select_instruction": line.strip(),
                    }
            elif reversed_match:
                condition = comparisons.get(
                    reversed_match.group("condition"))
                sentinel_match = sentinel.match(
                    reversed_match.group("false").strip())
                if (condition is not None and sentinel_match and
                        condition["predicate"] == "ne" and
                        reversed_match.group("true") ==
                        condition["parameter"]):
                    selections[reversed_match.group("result")] = {
                        **condition,
                        "sentinel": int(sentinel_match.group("value")),
                        "select_ordinal": ordinal,
                        "select_instruction": line.strip(),
                    }

        uses: dict[str, int] = {value: 0 for value in selections}
        matches: list[dict[str, Any]] = []
        for ordinal, line in enumerate(body, 1):
            for value in uses:
                occurrences = len(re.findall(
                    rf"(?<![-A-Za-z$._0-9]){re.escape(value)}"
                    rf"(?![-A-Za-z$._0-9])", line))
                if line.lstrip().startswith(value + " ="):
                    occurrences -= 1
                uses[value] += occurrences
            call = direct_call.search(line)
            if call is None:
                continue
            opening = line.find("(", call.start("callee"))
            arguments = _llvm_parameter_list(line, opening)
            if arguments is None or len(arguments) > 5:
                continue
            for parameter_index, argument in enumerate(arguments):
                values = value_name.findall(argument)
                if (not argument.startswith("ptr ") or
                        " nonnull " not in " " + argument + " " or
                        not values or values[-1] not in selections):
                    continue
                selected = selections[values[-1]]
                matches.append({
                    "caller_function": name,
                    "callee_function": call.group("callee"),
                    "source_parameter_index": pointer_parameters[
                        selected["parameter"]],
                    "callee_parameter_index": parameter_index,
                    "comparison_predicate": selected["predicate"] +
                        "-null",
                    "comparison_source_ordinal": selected["ordinal"],
                    "select_source_ordinal": selected["select_ordinal"],
                    "call_source_ordinal": ordinal,
                    "null_sentinel": selected["sentinel"],
                    "comparison_instruction": selected["instruction"],
                    "select_instruction": selected["select_instruction"],
                    "call_instruction": line.strip(),
                    "selected_value": values[-1],
                })
        for match in matches:
            if uses.get(match["selected_value"]) != 1:
                continue
            match.pop("selected_value")
            match["identity"] = source_component.stable_id(
                "llvm-nonnull-select-pointer-call-v1",
                match["caller_function"], match["callee_function"],
                match["source_parameter_index"],
                match["callee_parameter_index"],
                match["comparison_source_ordinal"],
                match["select_source_ordinal"],
                match["call_source_ordinal"], match["null_sentinel"],
                match["comparison_instruction"],
                match["select_instruction"], match["call_instruction"])
            match["relation_kind"] = \
                "llvm-nonnull-select-pointer-call"
            match["fail_closed_on_ambiguity"] = True
            relations.append(match)

    for path in paths:
        current_name = None
        current_header = None
        body: list[str] = []
        with path.open(encoding="utf-8") as source:
            for line in source:
                match = definition.match(line)
                if match:
                    if current_name is not None:
                        fail("LLVM pointer-call definition is nested")
                    current_name = match.group("name")
                    current_header = line
                    body = []
                elif current_name is not None and line.startswith("}"):
                    analyze(current_name, current_header, body)
                    current_name = None
                    current_header = None
                    body = []
                elif current_name is not None:
                    body.append(line)
        if current_name is not None:
            fail("LLVM pointer-call definition is unterminated")
    relations.sort(key=lambda value: (
        value["caller_function"], value["call_source_ordinal"],
        value["callee_function"], value["callee_parameter_index"]))
    keys = [(value["caller_function"], value["call_source_ordinal"],
             value["callee_function"], value["callee_parameter_index"])
            for value in relations]
    if (len(keys) != len(set(keys)) or
            len(relations) != len({value["identity"] for value in relations})):
        fail("LLVM non-null pointer-call relation is ambiguous")
    return relations


def bpf_nonnull_select_pointer_call_sites(
        owners: Sequence[Mapping[str, Any]],
        direct_sites: Mapping[str, Mapping[int, Mapping[str, Any]]],
        retained_call_places: set[int],
        relations: Sequence[Mapping[str, Any]]) -> list[dict[str, Any]]:
    """Bind exact LLVM null-select relations to retained canonical calls."""
    owners_by_alias: dict[str, list[Mapping[str, Any]]] = \
        collections.defaultdict(list)
    owner_ids = set()
    for owner in owners:
        identity = owner.get("id")
        aliases = owner.get("aliases")
        if (not isinstance(identity, str) or not identity or
                identity in owner_ids or not isinstance(aliases, list) or
                any(not isinstance(alias, str) or not alias
                    for alias in aliases)):
            fail("LLVM non-null pointer-call owner is malformed")
        owner_ids.add(identity)
        for alias in aliases:
            owners_by_alias[alias].append(owner)

    mapped: list[dict[str, Any]] = []
    keys = set()
    for relation in relations:
        caller_name = relation.get("caller_function")
        callee_name = relation.get("callee_function")
        source_index = relation.get("source_parameter_index")
        callee_index = relation.get("callee_parameter_index")
        identity = relation.get("identity")
        if (not isinstance(caller_name, str) or not caller_name or
                not isinstance(callee_name, str) or not callee_name or
                not isinstance(source_index, int) or
                isinstance(source_index, bool) or
                not isinstance(callee_index, int) or
                isinstance(callee_index, bool) or
                not 0 <= source_index < 5 or
                not 0 <= callee_index < 5 or
                not isinstance(identity, str) or not identity or
                relation.get("relation_kind") !=
                "llvm-nonnull-select-pointer-call" or
                relation.get("fail_closed_on_ambiguity") is not True):
            fail("LLVM non-null pointer-call relation is malformed")
        callers = owners_by_alias.get(caller_name, [])
        if not callers:
            continue
        callees = owners_by_alias.get(callee_name, [])
        if len(callers) != 1 or len(callees) != 1:
            fail("LLVM non-null pointer-call owner is ambiguous")
        caller = callers[0]
        callee = callees[0]
        call_sites = [
            place for place, provider in
            direct_sites.get(caller["id"], {}).items()
            if provider.get("id") == callee["id"]]
        if len(call_sites) != 1:
            fail("LLVM non-null pointer relation does not bind one BPF call")
        place = call_sites[0]
        if place not in retained_call_places:
            continue
        key = (caller["id"], callee["id"], place, callee_index)
        if key in keys:
            fail("LLVM non-null pointer BPF call binding is ambiguous")
        keys.add(key)
        mapped.append({
            **relation,
            "caller_component_identity": caller["id"],
            "callee_component_identity": callee["id"],
            "call_place": place,
            "source_argument_register": source_index + 1,
            "argument_register": callee_index + 1,
        })
    mapped.sort(key=lambda value: (
        value["caller_component_identity"], value["call_place"],
        value["callee_component_identity"], value["argument_register"]))
    return mapped


def bpf_bounded_scalar_address_offset_call_sites(
        owners: Sequence[Mapping[str, Any]],
        direct_sites: Mapping[str, Mapping[int, Mapping[str, Any]]],
        retained_call_places: set[int],
        relations: Sequence[Mapping[str, Any]],
        runtime_arena_bytes: int) -> list[dict[str, Any]]:
    """Bind authenticated LLVM scalar bounds to exact canonical BPF calls."""
    owners_by_alias: dict[str, list[Mapping[str, Any]]] = \
        collections.defaultdict(list)
    owner_ids = set()
    for owner in owners:
        identity = owner.get("id")
        aliases = owner.get("aliases")
        if (not isinstance(identity, str) or not identity or
                identity in owner_ids or not isinstance(aliases, list) or
                any(not isinstance(alias, str) or not alias
                    for alias in aliases)):
            fail("bounded scalar BPF owner is malformed")
        owner_ids.add(identity)
        for alias in aliases:
            owners_by_alias[alias].append(owner)

    mapped = []
    keys = set()
    for relation in relations:
        caller_name = relation["caller_function"]
        length_name = relation["length_function"]
        allocation_name = relation["allocation_function"]
        copy_name = relation["copy_function"]
        callers = owners_by_alias.get(caller_name, [])
        if not callers:
            continue
        length_providers = owners_by_alias.get(length_name, [])
        allocation_providers = owners_by_alias.get(allocation_name, [])
        copy_providers = owners_by_alias.get(copy_name, [])
        if (len(callers) != 1 or len(length_providers) != 1 or
                len(allocation_providers) != 1 or
                len(copy_providers) != 1):
            fail("bounded scalar BPF provider identity is ambiguous")
        caller = callers[0]
        length_provider = length_providers[0]
        allocation_provider = allocation_providers[0]
        copy_provider = copy_providers[0]

        def one_call(provider: Mapping[str, Any], role: str) -> int:
            places = [
                place for place, candidate in
                direct_sites.get(caller["id"], {}).items()
                if candidate.get("id") == provider["id"]]
            if len(places) != 1:
                fail(f"bounded scalar {role} does not bind one BPF call")
            return places[0]

        length_place = one_call(length_provider, "length provider")
        allocation_place = one_call(
            allocation_provider, "allocation provider")
        copy_place = one_call(copy_provider, "copy provider")
        if (not length_place < allocation_place < copy_place or
                length_place in retained_call_places or
                relation["runtime_arena_bytes"] != runtime_arena_bytes):
            fail("bounded scalar BPF call relation is not admissible")
        key = (caller["id"], length_place, allocation_place, copy_place)
        if key in keys:
            fail("bounded scalar BPF call binding is ambiguous")
        keys.add(key)
        mapped.append({
            **relation,
            "caller_component_identity": caller["id"],
            "length_component_identity": length_provider["id"],
            "allocation_component_identity": allocation_provider["id"],
            "copy_component_identity": copy_provider["id"],
            "length_call_place": length_place,
            "allocation_call_place": allocation_place,
            "copy_call_place": copy_place,
        })
    mapped.sort(key=lambda value: (
        value["caller_component_identity"], value["length_call_place"],
        value["allocation_call_place"], value["copy_call_place"]))
    return mapped


BOUNDED_SCALAR_ADDRESS_OFFSET_REQUIRED = {
    "allocation_call_instruction_ordinal", "allocation_contract",
    "allocation_function", "allocation_null_branch_instruction_ordinal",
    "allocation_null_compare_instruction_ordinal",
    "allocation_result_noalias", "allocation_result_use_closure",
    "allocation_result_use_count", "allocation_size_argument_index",
    "allocation_size_relation",
    "allocation_success_phi_instruction_ordinal",
    "allocation_success_return_instruction_ordinal", "caller_function",
    "copy_call_instruction_ordinal", "copy_function",
    "copy_input_is_volatile", "copy_length_relation",
    "copy_source_relation", "destination_relation",
    "fail_closed_on_ambiguity", "identity",
    "length_call_instruction_ordinal", "length_contract",
    "length_function", "length_increment",
    "length_increment_instruction_ordinal", "length_result_bits",
    "length_result_use_count", "nonnull_allocation_span",
    "nonnull_successor_relation", "nonwrapping_premise", "relation_kind",
    "runtime_arena_bytes", "successful_path_length_upper_bound",
    "terminator_gep_instruction_ordinal",
    "terminator_store_instruction_ordinal", "terminator_store_volatile",
    "terminator_value", "terminator_width_bytes", "transform",
}


def validate_bounded_scalar_address_offsets(
        records: Any, runtime_arena_bytes: int | None = None) \
        -> list[dict[str, Any]]:
    if (not isinstance(records, list) or not records or
            any(not isinstance(record, dict) or
                set(record) != BOUNDED_SCALAR_ADDRESS_OFFSET_REQUIRED
                for record in records)):
        fail("bounded scalar address-offset schema changed")
    keys = [
        (record["caller_function"],
         record["length_call_instruction_ordinal"],
         record["length_function"])
        for record in records]
    if (keys != sorted(keys) or len(keys) != len(set(keys)) or
            len({record["identity"] for record in records}) != len(records)):
        fail("bounded scalar address-offset identity is ambiguous")
    for record in records:
        ordinals = [
            record["length_call_instruction_ordinal"],
            record["length_increment_instruction_ordinal"],
            record["allocation_call_instruction_ordinal"],
            record["allocation_null_compare_instruction_ordinal"],
            record["allocation_null_branch_instruction_ordinal"],
            record["copy_call_instruction_ordinal"],
            record["terminator_gep_instruction_ordinal"],
            record["terminator_store_instruction_ordinal"],
            record["allocation_success_phi_instruction_ordinal"],
            record["allocation_success_return_instruction_ordinal"],
        ]
        expected_identity = (
            "llvm-bounded-scalar-address-offset:"
            f"{record['caller_function']}:"
            f"{record['length_call_instruction_ordinal']}->"
            f"{record['length_function']}:"
            f"{record['length_increment_instruction_ordinal']}:"
            f"{record['allocation_call_instruction_ordinal']}->"
            f"{record['allocation_function']}["
            f"{record['allocation_size_argument_index']}]:"
            f"{record['allocation_null_compare_instruction_ordinal']}:"
            f"{record['allocation_null_branch_instruction_ordinal']}:"
            f"{record['copy_call_instruction_ordinal']}->"
            f"{record['copy_function']}:"
            f"{record['terminator_gep_instruction_ordinal']}:"
            f"{record['terminator_store_instruction_ordinal']}:"
            f"{record['allocation_success_phi_instruction_ordinal']}:"
            f"{record['allocation_success_return_instruction_ordinal']}:"
            f"{record['runtime_arena_bytes']}")
        if (not isinstance(record["caller_function"], str) or
                not record["caller_function"] or
                record["length_function"] != "strlen" or
                record["length_contract"] !=
                "pinned-linux-strlen-valid-nul-object-byte-distance-v1" or
                not isinstance(record["allocation_function"], str) or
                not record["allocation_function"] or
                not isinstance(record["allocation_size_argument_index"], int) or
                isinstance(record["allocation_size_argument_index"], bool) or
                not 0 <= record["allocation_size_argument_index"] < 0xffffffff or
                not (record["allocation_contract"] ==
                     "llvm-allocsize-noalias-return-v1" or
                     (record["allocation_contract"] ==
                      "pinned-linux-alloc-size-1-nonnull-span-v1" and
                      record["allocation_function"] ==
                      "__kmalloc_node_track_caller_noprof" and
                      record["allocation_size_argument_index"] == 0)) or
                record["copy_function"] !=
                "__ebpfos_component_llvm_memcpy_p0_p0_i64" or
                any(not isinstance(value, int) or isinstance(value, bool) or
                    value <= 0 for value in ordinals) or
                ordinals != sorted(ordinals) or
                len(set(ordinals)) != len(ordinals) or
                record["allocation_result_noalias"] is not True or
                record["allocation_result_use_count"] != 4 or
                record["allocation_result_use_closure"] !=
                "null-check-copy-gep-success-phi-return" or
                record["allocation_size_relation"] !=
                "exact-length-plus-one" or
                record["length_increment"] != 1 or
                record["length_result_bits"] != 64 or
                record["length_result_use_count"] != 3 or
                record["copy_input_is_volatile"] is not False or
                record["copy_length_relation"] != "exact-length-result" or
                record["copy_source_relation"] !=
                "same-ssa-source-as-length" or
                record["destination_relation"] !=
                "same-noalias-allocation-result" or
                record["nonnull_allocation_span"] !=
                "length-plus-one-within-successor-runtime-arena" or
                record["nonnull_successor_relation"] !=
                "direct-false-edge-unique-predecessor" or
                record["nonwrapping_premise"] !=
                "valid-nul-terminated-object-plus-successful-successor-sized-allocation" or
                record["terminator_store_volatile"] is not False or
                record["terminator_value"] != 0 or
                record["terminator_width_bytes"] != 1 or
                record["relation_kind"] !=
                "bounded-scalar-address-offset" or
                record["transform"] !=
                "authentication-only-no-ir-rewrite" or
                record["fail_closed_on_ambiguity"] is not True or
                not isinstance(record["runtime_arena_bytes"], int) or
                isinstance(record["runtime_arena_bytes"], bool) or
                not 8 <= record["runtime_arena_bytes"] <= 0x7fffffff or
                record["successful_path_length_upper_bound"] !=
                record["runtime_arena_bytes"] - 1 or
                runtime_arena_bytes is not None and
                record["runtime_arena_bytes"] != runtime_arena_bytes or
                record["identity"] != expected_identity):
            fail("bounded scalar address-offset identity is invalid")
    return records


EXACT_ALIGNED_COPY_REQUIRED = {
    "call_instruction_ordinal", "callee_function", "caller_function",
    "copy_length", "destination_alignment",
    "destination_dereferenceable_bytes", "emitted_load_alignment",
    "emitted_loads_volatile", "emitted_store_alignment",
    "emitted_stores_volatile", "fail_closed_on_ambiguity", "identity",
    "input_is_volatile", "load_count", "load_width_bytes",
    "relation_kind", "source_alignment", "source_dereferenceable_bytes",
    "store_count", "store_width_bytes", "transform", "write_effect",
}


def validate_exact_aligned_copies(records: Any) -> list[dict[str, Any]]:
    if (not isinstance(records, list) or not records or
            any(not isinstance(record, dict) or
                set(record) != EXACT_ALIGNED_COPY_REQUIRED
                for record in records)):
        fail("exact aligned copy schema changed")
    integer_fields = (
        "call_instruction_ordinal", "copy_length", "destination_alignment",
        "destination_dereferenceable_bytes", "emitted_load_alignment",
        "emitted_store_alignment", "load_count", "load_width_bytes",
        "source_alignment", "source_dereferenceable_bytes", "store_count",
        "store_width_bytes",
    )
    if any(
            not isinstance(record["caller_function"], str) or
            not record["caller_function"] or
            not isinstance(record["callee_function"], str) or
            not record["callee_function"] or
            not isinstance(record["identity"], str) or
            not record["identity"] or
            any(not isinstance(record[field], int) or
                isinstance(record[field], bool) for field in integer_fields)
            for record in records):
        fail("exact aligned copy identity is invalid")
    keys = [
        (record["caller_function"], record["call_instruction_ordinal"],
         record["callee_function"])
        for record in records]
    if (keys != sorted(keys) or len(keys) != len(set(keys)) or
            len({record["identity"] for record in records}) != len(records)):
        fail("exact aligned copy identity is ambiguous")
    for record in records:
        copy_length = record["copy_length"]
        destination_alignment = record["destination_alignment"]
        source_alignment = record["source_alignment"]
        destination_bytes = record["destination_dereferenceable_bytes"]
        source_bytes = record["source_dereferenceable_bytes"]
        intrinsic = record["transform"] == "llvm-exact-aligned-copy-intrinsic"
        width = 0 if intrinsic else 8
        count = 0 if intrinsic else copy_length // 8
        volatile = not intrinsic
        expected_identity = (
            "llvm-exact-aligned-copy:"
            f"{record['caller_function']}:"
            f"{record['call_instruction_ordinal']}->"
            f"{record['callee_function']}:"
            f"{copy_length}:{destination_alignment}:"
            f"{destination_bytes}:{source_alignment}:{source_bytes}:{width}:"
            f"{record['load_count']}:{record['store_count']}")
        if (not isinstance(record["caller_function"], str) or
                not record["caller_function"] or
                not isinstance(record["identity"], str) or
                not record["identity"] or
                record["callee_function"] not in {
                    "__ebpfos_component_llvm_memcpy_p0_p0_i64",
                    "llvm.memcpy.p0.p0.i64"} or
                not isinstance(record["call_instruction_ordinal"], int) or
                isinstance(record["call_instruction_ordinal"], bool) or
                record["call_instruction_ordinal"] <= 0 or
                not isinstance(copy_length, int) or
                isinstance(copy_length, bool) or
                not 8 <= copy_length <= 512 or copy_length % 8 or
                not isinstance(destination_alignment, int) or
                isinstance(destination_alignment, bool) or
                not 8 <= destination_alignment <= 0xffffffff or
                destination_alignment & (destination_alignment - 1) or
                not isinstance(source_alignment, int) or
                isinstance(source_alignment, bool) or
                not 8 <= source_alignment <= 0xffffffff or
                source_alignment & (source_alignment - 1) or
                not isinstance(destination_bytes, int) or
                isinstance(destination_bytes, bool) or
                not copy_length <= destination_bytes <= 0xffffffffffffffff or
                not isinstance(source_bytes, int) or
                isinstance(source_bytes, bool) or
                not copy_length <= source_bytes <= 0xffffffffffffffff or
                not isinstance(record["load_count"], int) or
                isinstance(record["load_count"], bool) or
                not isinstance(record["store_count"], int) or
                isinstance(record["store_count"], bool) or
                record["load_width_bytes"] != width or
                record["store_width_bytes"] != width or
                record["emitted_load_alignment"] != width or
                record["emitted_store_alignment"] != width or
                record["load_count"] != count or
                record["store_count"] != count or
                record["input_is_volatile"] is not False or
                record["emitted_loads_volatile"] is not volatile or
                record["emitted_stores_volatile"] is not volatile or
                record["identity"] != expected_identity or
                record["relation_kind"] != "bounded-exact-aligned-copy" or
                record["transform"] not in (
                    "llvm-exact-aligned-copy-load-stores",
                    "llvm-exact-aligned-copy-intrinsic") or
                record["write_effect"] != "exact-aligned-object-copy" or
                record["fail_closed_on_ambiguity"] is not True):
            fail("exact aligned copy identity is invalid")
    return records


TERMINAL_EFFECT_CALL_REQUIRED = {
    "backedge_instruction_ordinal", "backedge_relation",
    "call_instruction_ordinal", "callee_function", "callee_signature",
    "caller_function", "caller_noreturn", "caller_parameter_count",
    "caller_return_type", "canonical_pair_instruction_count",
    "descriptor_identity", "direct_call", "entry_block_instruction_count",
    "entry_branch_instruction_ordinal", "fail_closed_on_ambiguity",
    "identity", "kfunc_btf_id", "kfunc_symbol",
    "loop_block_instruction_count", "payload", "payload_encoding",
    "relation_kind", "source_call_count", "source_pair", "transform",
}


def validate_terminal_effect_calls(records: Any) -> list[dict[str, Any]]:
    if (not isinstance(records, list) or
            len(records) > MAX_TERMINAL_KOP_PAIRS or
            any(not isinstance(record, dict) or
                set(record) != TERMINAL_EFFECT_CALL_REQUIRED
                for record in records)):
        fail("LLVM terminal-effect sidecar is incomplete")
    if not records:
        return records
    integer_fields = (
        "backedge_instruction_ordinal", "call_instruction_ordinal",
        "caller_parameter_count", "canonical_pair_instruction_count",
        "entry_block_instruction_count", "entry_branch_instruction_ordinal",
        "kfunc_btf_id", "loop_block_instruction_count", "payload",
        "source_call_count",
    )
    if any(
            not isinstance(record["caller_function"], str) or
            not record["caller_function"] or
            not isinstance(record["callee_function"], str) or
            not isinstance(record["descriptor_identity"], str) or
            not isinstance(record["identity"], str) or
            any(type(record[field]) is not int for field in integer_fields)
            for record in records):
        fail("LLVM terminal-effect sidecar is not admissible")
    keys = [
        (record["caller_function"], record["call_instruction_ordinal"],
         record["callee_function"])
        for record in records]
    if (keys != sorted(keys) or len(set(keys)) != len(keys) or
            len({record["identity"] for record in records}) != len(records) or
            len({record["kfunc_btf_id"] for record in records}) != 1 or
            len({record["payload"] for record in records}) != 1):
        fail("LLVM terminal-effect sidecar is not admissible")
    for record in records:
        callee_match = re.fullmatch(
            r"__ebpfos_koperation_([0-9a-f]{64})",
            record["callee_function"])
        expected_identity = (
            "llvm-terminal-effect-call:" + record["caller_function"] +
            f":{record['entry_branch_instruction_ordinal']}:" +
            f"{record['call_instruction_ordinal']}->" +
            record["callee_function"] +
            f":{record['backedge_instruction_ordinal']}:" +
            record["descriptor_identity"])
        if (callee_match is None or
                record["descriptor_identity"] !=
                "sha256:" + callee_match.group(1) or
                record["entry_branch_instruction_ordinal"] != 1 or
                record["call_instruction_ordinal"] != 2 or
                record["backedge_instruction_ordinal"] != 3 or
                record["entry_block_instruction_count"] != 1 or
                record["loop_block_instruction_count"] != 2 or
                record["canonical_pair_instruction_count"] != 2 or
                record["caller_parameter_count"] < 0 or
                record["caller_noreturn"] is not True or
                record["caller_return_type"] != "void" or
                record["callee_signature"] != "void()" or
                record["direct_call"] is not True or
                record["source_call_count"] != 1 or
                record["backedge_relation"] !=
                "unconditional-self-loop-to-call-block" or
                record["source_pair"] !=
                "direct-koperation-call-plus-unconditional-self-loop" or
                not 0 < record["kfunc_btf_id"] <= 0xffffffff or
                record["kfunc_symbol"] !=
                "bpf_ebpfos_kprog_terminal_effect" or
                record["payload"] != record["kfunc_btf_id"] or
                record["payload_encoding"] !=
                "terminal-kop-btf-id-v1" or
                record["relation_kind"] !=
                "noreturn-void-direct-koperation-self-loop" or
                record["transform"] !=
                "authentication-only-no-ir-rewrite" or
                record["identity"] != expected_identity or
                record["fail_closed_on_ambiguity"] is not True):
            fail("LLVM terminal-effect sidecar is not admissible")
    return records


QUIESCENT_RETRY_CHUNK_REQUIRED = {
    "backedge_instruction_ordinal", "exhaustion_effect",
    "exit_successor_index", "fail_closed_on_ambiguity", "function",
    "header_instruction_ordinal", "identity", "latch_state_store_count",
    "loop_control_flow_branches", "loop_metadata", "maximum_loop_retries",
    "quiescent_exit_proof", "relation_kind",
    "retry_acquire_branch_instruction_ordinal",
    "retry_acquire_call_instruction_ordinal",
    "retry_acquire_failure_effect", "retry_acquire_failure_successor_index",
    "retry_acquire_result_contract", "retry_acquire_success_effect",
    "retry_acquire_successor_index", "retry_condition",
    "retry_effect_block_count", "retry_effect_call_count",
    "retry_effect_instruction_count", "retry_effect_region",
    "retry_gate_instruction_ordinal",
    "retry_jump_sequence_budget", "retry_successor_index",
    "retry_state_store_count", "source_condition_call_instruction_ordinal",
    "source_condition_contract", "source_state_effect", "transform",
}


def validate_quiescent_retry_chunks(
        records: Any) -> list[dict[str, Any]]:
    """Validate LLVM-authenticated cooperative retry-loop relations.

    The record is only an LLVM authority.  Binding it to the exact bounded BPF
    loop happens later, after the retained canonical component is selected.
    """
    if (not isinstance(records, list) or
            len(records) > MAX_QUIESCENT_RETRY_CHUNKS or
            any(not isinstance(record, dict) or
                set(record) != QUIESCENT_RETRY_CHUNK_REQUIRED
                for record in records)):
        fail("LLVM quiescent-retry sidecar is incomplete")
    integer_fields = (
        "backedge_instruction_ordinal", "exit_successor_index",
        "header_instruction_ordinal", "latch_state_store_count",
        "loop_control_flow_branches", "maximum_loop_retries",
        "retry_acquire_branch_instruction_ordinal",
        "retry_acquire_call_instruction_ordinal",
        "retry_acquire_failure_successor_index",
        "retry_acquire_successor_index", "retry_effect_block_count",
        "retry_effect_call_count", "retry_effect_instruction_count",
        "retry_gate_instruction_ordinal", "retry_jump_sequence_budget",
        "retry_state_store_count", "retry_successor_index",
        "source_condition_call_instruction_ordinal",
    )
    positive_integer_fields = (
        "backedge_instruction_ordinal", "header_instruction_ordinal",
        "latch_state_store_count", "loop_control_flow_branches",
        "maximum_loop_retries",
        "retry_acquire_branch_instruction_ordinal",
        "retry_acquire_call_instruction_ordinal", "retry_effect_block_count",
        "retry_effect_call_count", "retry_effect_instruction_count",
        "retry_gate_instruction_ordinal", "retry_jump_sequence_budget",
        "retry_state_store_count",
        "source_condition_call_instruction_ordinal",
    )
    if any(
            not isinstance(record["function"], str) or
            not record["function"] or
            not isinstance(record["identity"], str) or
            not record["identity"] or
            any(type(record[field]) is not int for field in integer_fields) or
            any(not 0 < record[field] <= 0xffffffff
                for field in positive_integer_fields)
            for record in records):
        fail("LLVM quiescent-retry sidecar is not admissible")
    keys = [
        (record["function"], record["backedge_instruction_ordinal"])
        for record in records]
    if (keys != sorted(keys) or len(set(keys)) != len(keys) or
            len({record["identity"] for record in records}) != len(records)):
        fail("LLVM quiescent-retry sidecar is not admissible")
    for record in records:
        branches = record["loop_control_flow_branches"]
        expected_identity = (
            "llvm-quiescent-retry-chunk:" + record["function"] +
            f":{record['header_instruction_ordinal']}:" +
            f"{record['source_condition_call_instruction_ordinal']}:" +
            f"{record['retry_gate_instruction_ordinal']}:" +
            f"{record['retry_acquire_call_instruction_ordinal']}:" +
            f"{record['retry_acquire_branch_instruction_ordinal']}:" +
            f"{record['backedge_instruction_ordinal']}:" +
            f"{record['maximum_loop_retries']}")
        if (not 0 < record["header_instruction_ordinal"] <=
                record["source_condition_call_instruction_ordinal"] <
                record["retry_gate_instruction_ordinal"] <
                record["retry_acquire_call_instruction_ordinal"] <
                record["retry_acquire_branch_instruction_ordinal"] <
                record["backedge_instruction_ordinal"] or
                not 0 < branches <= record["retry_jump_sequence_budget"] or
                not 0 < record["retry_effect_block_count"] <=
                record["retry_effect_instruction_count"] or
                record["retry_effect_instruction_count"] !=
                record["retry_effect_call_count"] +
                record["retry_state_store_count"] or
                not 0 < record["retry_effect_call_count"] or
                not 0 < record["latch_state_store_count"] <=
                record["retry_state_store_count"] or
                record["retry_jump_sequence_budget"] != 4096 or
                record["maximum_loop_retries"] !=
                min(256, 4096 // branches) or
                record["exit_successor_index"] not in (0, 1) or
                record["retry_successor_index"] not in (0, 1) or
                record["exit_successor_index"] ==
                record["retry_successor_index"] or
                record["retry_acquire_successor_index"] not in (0, 1) or
                record["retry_acquire_failure_successor_index"] not in
                (0, 1) or
                record["retry_acquire_successor_index"] ==
                record["retry_acquire_failure_successor_index"] or
                record["exhaustion_effect"] !=
                "existing-source-exit-before-retry-effects" or
                record["loop_metadata"] != "llvm.loop.mustprogress" or
                record["quiescent_exit_proof"] !=
                "source-edge-avoids-retry-effect-region" or
                record["relation_kind"] !=
                "quiescent-source-retry-loop" or
                record["retry_acquire_failure_effect"] !=
                "same-existing-source-exit" or
                record["retry_acquire_result_contract"] !=
                "direct-integer-call-zero-success" or
                record["retry_acquire_success_effect"] !=
                "state-stores-and-backedge-only" or
                record["retry_condition"] !=
                "source-condition-and-remaining-budget" or
                record["retry_effect_region"] !=
                "retry-successor-to-latch-call-store-closure" or
                record["source_condition_contract"] !=
                "direct-i1-call-single-branch-use" or
                record["source_state_effect"] !=
                "retained-for-later-retry" or
                record["transform"] !=
                "llvm-loop-carried-ssa-quiescent-exit" or
                record["identity"] != expected_identity or
                record["fail_closed_on_ambiguity"] is not True):
            fail("LLVM quiescent-retry sidecar is not admissible")
    return records


POINTER_TRAVERSAL_LOOP_REQUIRED = {
    "backedge_instruction_ordinal", "backedge_successor_index",
    "fail_closed_on_ambiguity", "function", "identity",
    "induction_incoming_count", "induction_phi_instruction_ordinal",
    "loop_metadata", "progress_kind", "relation_kind", "transform",
}
POINTER_LOAD_TRAVERSAL_REQUIRED = POINTER_TRAVERSAL_LOOP_REQUIRED | {
    "progress_access_bytes",
    "progress_address_instruction_ordinal",
    "progress_load_instruction_ordinal", "progress_load_offset_bytes",
    "progress_load_source", "progress_load_volatile",
    "progress_object_span_bytes",
}
POINTER_CALL_TRAVERSAL_REQUIRED = POINTER_TRAVERSAL_LOOP_REQUIRED | {
    "caller_state_parameter_index", "progress_call_instruction_ordinal",
    "progress_callee_arena_owned_return", "progress_callee_function",
    "progress_callee_writes_state_argument", "progress_state_argument_index",
}


CONSTANT_COUNTDOWN_LOOP_REQUIRED = {
    "backedge_instruction_ordinal", "backedge_predicate",
    "backedge_successor_index", "body_call_argument",
    "body_call_argument_bits", "body_call_function",
    "body_call_inline_instruction_budget", "body_call_inlined",
    "body_call_instruction_ordinal", "body_call_signature",
    "body_call_source_instruction_count", "caller_callee_call_count",
    "countdown_decrement", "countdown_decrement_instruction_ordinal",
    "countdown_incoming_count", "countdown_phi_instruction_ordinal",
    "enclosing_backedge_instruction_ordinal", "enclosing_backedge_kind",
    "enclosing_backedge_successor_index", "enclosing_cycle",
    "enclosing_header_instruction_ordinal", "enclosing_loop_block_count",
    "enclosing_loop_entry_edge_count", "enclosing_loop_exit_edge_count",
    "enclosing_loop_metadata", "enclosing_relation_identity",
    "exit_compare_instruction_ordinal",
    "fail_closed_on_ambiguity",
    "function", "identity", "initial_value", "loop_instruction_count",
    "loop_metadata", "relation_kind", "transform",
}

BOUNDED_BYTE_SCAN_LOOP_REQUIRED = {
    "access_bytes", "backedge_instruction_ordinal",
    "backedge_successor_index", "bound_compare_instruction_ordinal",
    "bound_parameter_index", "byte_load_instruction_ordinal",
    "countdown_decrement", "countdown_decrement_instruction_ordinal",
    "countdown_phi_instruction_ordinal", "fail_closed_on_ambiguity",
    "function", "identity", "loop_metadata", "pointer_increment",
    "pointer_increment_instruction_ordinal", "pointer_parameter_index",
    "pointer_phi_instruction_ordinal", "relation_kind", "return_semantics",
    "sentinel_compare_instruction_ordinal", "sentinel_value", "transform",
}


def validate_bounded_byte_scan_loops(records: Any) -> list[dict[str, Any]]:
    if (not isinstance(records, list) or len(records) > 8192 or
            any(not isinstance(record, dict) or
                set(record) != BOUNDED_BYTE_SCAN_LOOP_REQUIRED
                for record in records)):
        fail("LLVM bounded byte scan sidecar is incomplete")
    keys = []
    integer_fields = BOUNDED_BYTE_SCAN_LOOP_REQUIRED - {
        "fail_closed_on_ambiguity", "function", "identity", "loop_metadata",
        "relation_kind", "return_semantics", "transform"}
    for record in records:
        ordinals = tuple(record[field] for field in (
            "pointer_phi_instruction_ordinal",
            "countdown_phi_instruction_ordinal",
            "byte_load_instruction_ordinal",
            "sentinel_compare_instruction_ordinal",
            "pointer_increment_instruction_ordinal",
            "countdown_decrement_instruction_ordinal",
            "bound_compare_instruction_ordinal",
            "backedge_instruction_ordinal"))
        expected = (
            "llvm-bounded-byte-sentinel-scan:" + record["function"] +
            f":ptrarg={record['pointer_parameter_index']}" +
            f":boundarg={record['bound_parameter_index']}:" +
            ":".join(str(value) for value in ordinals))
        if (not record["function"] or
                any(type(record[field]) is not int for field in integer_fields) or
                any(value <= 0 for value in ordinals) or
                len(set(ordinals)) != len(ordinals) or
                record["pointer_parameter_index"] ==
                record["bound_parameter_index"] or
                record["access_bytes"] != 1 or
                record["pointer_increment"] != 1 or
                record["countdown_decrement"] != 1 or
                record["sentinel_value"] != 0 or
                record["backedge_successor_index"] not in {0, 1} or
                record["loop_metadata"] != "llvm.loop.mustprogress" or
                record["relation_kind"] !=
                "bounded-byte-sentinel-countdown-loop" or
                record["return_semantics"] != "pointer-distance-from-entry" or
                record["transform"] !=
                "authentication-only-no-ir-rewrite" or
                record["fail_closed_on_ambiguity"] is not True or
                record["identity"] != expected):
            fail("LLVM bounded byte scan sidecar is not admissible")
        keys.append((record["function"], record["backedge_instruction_ordinal"]))
    if keys != sorted(keys) or len(keys) != len(set(keys)):
        fail("LLVM bounded byte scan sidecar identity is ambiguous")
    return records

# A continuation boundary authenticates what a decomposition would have to
# transport across a loop cut.  It is emphatically *not* a bounded-loop proof:
# it appears in no projection key, discharges no back edge, and changing the
# emitted program is forbidden.  Its contract is narrower -- every record must
# be internally consistent and every claim it makes about a crossing value must
# be one of the three transportable kinds.  A boundary that carries live page
# or mapping state reports that as unresolved rather than asserting it moves.
CONTINUATION_BOUNDARY_REQUIRED = {
    "backedge_instruction_ordinal", "backedge_successor_index",
    "decomposition_candidate", "early_exit_count",
    "early_exit_destinations", "early_exit_terminators",
    "enclosing_backedge_kind", "enclosing_cycle", "entry_edge_count",
    "fail_closed_on_ambiguity", "function", "header_instruction_ordinal",
    "identity", "latch_instruction_ordinal", "loop_block_count",
    "loop_instruction_count", "loop_metadata", "ordered_effects",
    "relation_kind", "resource_ownership", "transform", "transition_values",
}

CONTINUATION_CROSSING_VALUE_REQUIRED = {
    "arena_relative", "definition_instruction_ordinal", "incoming_index",
    "pointer_typed", "provenance", "relations", "role", "scalar_bits",
    "scalar_recurrence", "sealed_linear_token", "unresolved", "value_kind",
}

CONTINUATION_ORDERED_EFFECT_REQUIRED = {
    "callee", "effect_kind", "first_instruction_ordinal",
    "mapping_ownership", "resource_release", "site_count", "unresolved",
}


def continuation_boundary_candidates(records: Any) -> list[dict[str, Any]]:
    """Return the decomposition candidates an authenticated cut admits.

    A candidate exists only when every crossing value is a scalar, an
    arena-relative offset, or a sealed linear token, and no ordered effect is
    unresolved.  The live page and local mapping of the current source loop fail
    that test, so they yield no candidate and stay named obligations.
    """
    candidates = []
    for record in validate_continuation_boundaries(records):
        if not record["decomposition_candidate"]:
            continue
        candidates.append({
            "identity": record["identity"],
            "function": record["function"],
            "header_instruction_ordinal": record["header_instruction_ordinal"],
            "backedge_instruction_ordinal":
                record["backedge_instruction_ordinal"],
            "loop_block_count": record["loop_block_count"],
            "loop_instruction_count": record["loop_instruction_count"],
            "early_exit_count": record["early_exit_count"],
            "early_exit_destinations": list(record["early_exit_destinations"]),
            "crossing_value_count": len(record["transition_values"]),
            "ordered_effect_count": len(record["ordered_effects"]),
            "resource_ownership": record["resource_ownership"],
            "relation_kind": "continuation-boundary-decomposition-candidate",
            "discharges_bounded_loop": False,
            "native_fallback": 0,
        })
    return candidates


def validate_continuation_boundaries(records: Any) -> list[dict[str, Any]]:
    if not isinstance(records, list) or len(records) > 8192:
        fail("LLVM continuation boundary sidecar is incomplete")
    keys = []
    for record in records:
        if (not isinstance(record, dict) or
                set(record) != CONTINUATION_BOUNDARY_REQUIRED):
            fail("LLVM continuation boundary sidecar is incomplete")
        ordinals = (record["header_instruction_ordinal"],
                    record["latch_instruction_ordinal"],
                    record["backedge_instruction_ordinal"])
        expected = (
            "llvm-continuation-boundary:" + record["function"] + ":" +
            f"{record['header_instruction_ordinal']}:" +
            f"{record['backedge_instruction_ordinal']}")
        values = record["transition_values"]
        effects = record["ordered_effects"]
        if (not isinstance(record["function"], str) or
                not record["function"] or
                any(type(value) is not int or value <= 0 for value in ordinals) or
                # A single-instruction latch block makes its first instruction
                # and its terminator the same ordinal, so only the header must
                # differ from the back edge: that pair is what identifies the
                # cut, and it must stay unique within the function.
                record["header_instruction_ordinal"] ==
                record["backedge_instruction_ordinal"] or
                type(record["loop_block_count"]) is not int or
                record["loop_block_count"] <= 0 or
                type(record["loop_instruction_count"]) is not int or
                record["loop_instruction_count"] <= 0 or
                type(record["entry_edge_count"]) is not int or
                record["entry_edge_count"] <= 0 or
                type(record["early_exit_count"]) is not int or
                record["early_exit_count"] < 0 or
                record["backedge_successor_index"] not in {0, 1} or
                record["loop_metadata"] != "llvm.loop.mustprogress" or
                record["enclosing_cycle"] not in {True, False} or
                record["enclosing_backedge_kind"] not in
                {"none", "conditional", "unconditional"} or
                record["relation_kind"] != "continuation-boundary" or
                record["transform"] != "authentication-only-no-ir-rewrite" or
                record["fail_closed_on_ambiguity"] is not True or
                record["decomposition_candidate"] not in {True, False} or
                record["resource_ownership"] not in
                {"sealed-linear-token", "unresolved-live-resource"} or
                record["identity"] != expected or
                not isinstance(values, list) or
                not isinstance(effects, list)):
            fail("LLVM continuation boundary sidecar is not admissible")
        destinations = record["early_exit_destinations"]
        terminators = record["early_exit_terminators"]
        if (not isinstance(destinations, list) or
                not isinstance(terminators, list) or
                len(destinations) != record["early_exit_count"] or
                len(terminators) != record["early_exit_count"] or
                any(type(value) is not int or value <= 0
                    for value in destinations + terminators)):
            # One terminator may own several leaving edges, so terminators
            # repeat; each edge is still counted exactly once.
            fail("LLVM continuation boundary early exits are inconsistent")
        for value in values:
            if (not isinstance(value, dict) or
                    set(value) != CONTINUATION_CROSSING_VALUE_REQUIRED or
                    type(value["definition_instruction_ordinal"]) is not int or
                    value["definition_instruction_ordinal"] < 0 or
                    value["incoming_index"] not in {0, 1} or
                    any(value[field] not in {True, False} for field in (
                        "arena_relative", "pointer_typed",
                        "scalar_recurrence", "sealed_linear_token",
                        "unresolved")) or
                    # Any integer width is a legitimate scalar recurrence,
                    # including i1 flags; the field is evidence of width, not a
                    # whitelist of sizes.
                    type(value["scalar_bits"]) is not int or
                    not 0 <= value["scalar_bits"] <= 64 or
                    value["role"] not in
                    {"cursor", "resource-or-mapping-ownership"} or
                    value["value_kind"] not in
                    {"scalar", "arena-relative", "sealed-linear-token",
                     "live-pointer", "aggregate"} or
                    not isinstance(value["provenance"], str) or
                    not value["provenance"] or
                    not isinstance(value["relations"], list) or
                    any(not isinstance(item, str) or not item
                        for item in value["relations"])):
                fail("LLVM continuation crossing value is malformed")
            # Exactly one transportable classification, or explicitly
            # unresolved. A record may never claim both.
            transportable = [
                value["scalar_recurrence"], value["arena_relative"],
                value["sealed_linear_token"]]
            if value["unresolved"]:
                if any(transportable) or value["value_kind"] not in {
                        "live-pointer", "aggregate"}:
                    fail("LLVM continuation crossing value is inconsistent")
            elif sum(1 for flag in transportable if flag) != 1:
                fail("LLVM continuation crossing value is ambiguous")
            # A pointer-typed recurrence is never a scalar: a scalar
            # classification is the claim that the value can cross a boundary
            # as plain data, which is exactly what a pointer may not do.
            if (value["value_kind"] == "scalar" and
                    (not value["scalar_recurrence"] or value["scalar_bits"] <= 0
                     or value["pointer_typed"])):
                fail("LLVM continuation crossing scalar is inconsistent")
            if (value["value_kind"] == "arena-relative" and (
                    not value["arena_relative"] or not value["pointer_typed"])):
                fail("LLVM continuation crossing arena value is inconsistent")
        for effect in effects:
            if (not isinstance(effect, dict) or
                    set(effect) != CONTINUATION_ORDERED_EFFECT_REQUIRED or
                    not isinstance(effect["callee"], str) or
                    effect["effect_kind"] not in
                    {"direct-call", "indirect-call", "memory-store"} or
                    # A memory access has no callee and an indirect call has no
                    # static name, so only a direct call must name one; the
                    # kind carries the distinction.
                    (effect["effect_kind"] == "direct-call" and
                     not effect["callee"]) or
                    type(effect["first_instruction_ordinal"]) is not int or
                    effect["first_instruction_ordinal"] <= 0 or
                    type(effect["site_count"]) is not int or
                    effect["site_count"] <= 0 or
                    any(effect[field] not in {True, False} for field in (
                        "mapping_ownership", "resource_release",
                        "unresolved"))):
                fail("LLVM continuation ordered effect is malformed")
        effect_ordinals = [effect["first_instruction_ordinal"]
                           for effect in effects]
        if effect_ordinals != sorted(effect_ordinals) or len(
                set(effect_ordinals)) != len(effect_ordinals):
            fail("LLVM continuation ordered effect order is ambiguous")
        # The candidate flag is derived, never asserted: it must agree with the
        # values and effects the same record carries.
        derived = bool(values) and not any(
            value["unresolved"] for value in values) and not any(
            effect["unresolved"] for effect in effects)
        if record["decomposition_candidate"] is not derived:
            fail("LLVM continuation decomposition claim is unproven")
        expected_ownership = ("sealed-linear-token" if derived
                              else "unresolved-live-resource")
        if record["resource_ownership"] != expected_ownership:
            fail("LLVM continuation resource ownership claim is unproven")
        keys.append((record["function"],
                     record["header_instruction_ordinal"],
                     record["backedge_instruction_ordinal"]))
    # Two loops in one function may share a back edge block while differing in
    # header, so the cut is identified by the whole (function, header, back
    # edge) triple -- the same triple the record's identity string encodes.
    if (keys != sorted(keys) or
            len({(record["function"],
                  record["header_instruction_ordinal"],
                  record["backedge_instruction_ordinal"])
                 for record in records}) != len(records)):
        fail("LLVM continuation boundary identity is ambiguous")
    return records


# The four scalar slots the kernel ABI fixes.  A record that carries more
# crossing values than this cannot be represented at all, so it is refused
# rather than silently truncated.
CONTINUATION_SCALAR_SLOTS = 4

# The kernel refuses a scalar limit of U64_MAX because such a limit would be
# vacuous -- every value would satisfy it, so the bound would prove nothing.
# A 64-bit crossing value therefore has no representable limit, which is why it
# is refused here instead of being given a limit the kernel would reject.
CONTINUATION_MAX_SCALAR_BITS = 32

CONTINUATION_TRANSPORT_SCALAR = 1
CONTINUATION_DISPOSITION_CONTINUE = 1
CONTINUATION_DISPOSITION_COMPLETE = 2


def continuation_transport_candidates(records: Any) -> list[dict[str, Any]]:
    """Turn an authenticated mapping-free cut into a P2 transition.

    This is a *filter*, not an inference.  A record qualifies only when every
    crossing value is already authenticated as a bounded scalar recurrence that
    the kernel's scalar transport can carry:

      * every value is resolved (an unresolved live page or mapping is exactly
        what P2 must not carry),
      * every value is a scalar recurrence -- an arena-relative offset is not
        admissible yet, because an offset is only an offset once an
        authenticated arena identity and extent bound it, and carrying the name
        before the proof would claim more than the ABI can enforce,
      * every scalar is at most 32 bits, so its inclusive limit is
        representable without reaching the vacuous U64_MAX the kernel refuses,
      * the count fits the kernel's four fixed slots.

    Nothing here names a function, an address or a bound: the qualification is
    a property of the authenticated record.
    """
    candidates = []
    for record in validate_continuation_boundaries(records):
        values = record["transition_values"]
        if (not record["decomposition_candidate"] or not values or
                len(values) > CONTINUATION_SCALAR_SLOTS):
            continue
        admissible = True
        limits = []
        for value in values:
            if (value["unresolved"] or value["value_kind"] != "scalar" or
                    not value["scalar_recurrence"] or
                    value["arena_relative"] or
                    value["sealed_linear_token"] or
                    type(value["scalar_bits"]) is not int or
                    not 0 < value["scalar_bits"] <=
                    CONTINUATION_MAX_SCALAR_BITS):
                admissible = False
                break
            limits.append((1 << value["scalar_bits"]) - 1)
        if not admissible:
            continue
        candidates.append({
            "identity": record["identity"],
            "function": record["function"],
            "ordinal": record["header_instruction_ordinal"],
            # The boundary digest is the cut's own authenticated identity,
            # digested.  It is derived rather than chosen so that two cuts can
            # never claim the same boundary, and so a chain assembled from two
            # different cuts fails the kernel's boundary comparison.
            "boundary_digest": source_component.stable_id(
                "llvm-continuation-boundary-digest-v1", record["identity"]),
            "header_instruction_ordinal": record["header_instruction_ordinal"],
            "backedge_instruction_ordinal":
                record["backedge_instruction_ordinal"],
            "scalar_bits": [value["scalar_bits"] for value in values],
            "scalar_limit": limits,
            "transport_kind": CONTINUATION_TRANSPORT_SCALAR,
            "disposition": CONTINUATION_DISPOSITION_CONTINUE,
            "loop_block_count": record["loop_block_count"],
            "loop_instruction_count": record["loop_instruction_count"],
            "early_exit_count": record["early_exit_count"],
            "relation_kind": "continuation-transport-candidate",
            "discharges_bounded_loop": False,
            "native_fallback": 0,
        })
    return candidates


def continuation_transport_refusals(records: Any) -> list[dict[str, Any]]:
    """Name why each authenticated cut cannot yet cross, one reason per record.

    A refused record is not a failure of this build: it is an obligation this
    build reports instead of hiding.  Returning the reason keeps the gap in the
    artifact, so a boundary that is mapping-free but carries a value P2 cannot
    transport is distinguishable from one that still holds a live mapping.
    """
    refusals = []
    for record in validate_continuation_boundaries(records):
        values = record["transition_values"]
        if record["decomposition_candidate"] and values and \
                len(values) <= CONTINUATION_SCALAR_SLOTS and \
                continuation_transport_candidates([record]):
            continue
        # The reason is chosen from the most specific fact first, so a cut is
        # never explained by a coarser one than the evidence supports: a cut
        # with no crossings is not "an unresolved resource", and a 64-bit
        # scalar is not "non-scalar".
        if not values:
            reason = "no-crossing-values"
        elif not record["decomposition_candidate"]:
            # P1's own authenticated verdict is the authoritative reason: a
            # record it refuses is refused for what it says it holds, not for
            # a coarser guess this function could make from the same fields.
            reason = record["resource_ownership"]
        elif len(values) > CONTINUATION_SCALAR_SLOTS:
            reason = "too-many-crossing-values"
        elif any(value["value_kind"] != "scalar" for value in values):
            reason = "non-scalar-transport-unauthenticated"
        elif any(type(value["scalar_bits"]) is not int or
                 not 0 < value["scalar_bits"] <= CONTINUATION_MAX_SCALAR_BITS
                 for value in values):
            reason = "scalar-limit-unrepresentable"
        else:
            reason = "not-transportable"
        refusals.append({
            "identity": record["identity"],
            "function": record["function"],
            "header_instruction_ordinal": record["header_instruction_ordinal"],
            "backedge_instruction_ordinal":
                record["backedge_instruction_ordinal"],
            "resource_ownership": record["resource_ownership"],
            "missing_proof": reason,
            "relation_kind": "continuation-transport-refusal",
            "native_fallback": 0,
        })
    return refusals


# ---------------------------------------------------------------------------
# The P2 continuation wire encoding.
#
# These offsets and sizes are the kernel ABI, not a convention this generator
# chooses: `struct ebpfos_continuation_edge` is 192 bytes, the manifest header
# is 48 and the table starts there, the request is 56 and the transition record
# 80.  They are written as explicit little-endian packers rather than a struct
# format so the encoding is readable field by field, and a test pins each
# offset against the kernel's own layout.  A silent drift here would produce a
# manifest the kernel refuses, or worse one it misreads.
# ---------------------------------------------------------------------------
CONTINUATION_EDGE_SIZE = 192
CONTINUATION_EDGE_MAX_ENTRIES = 64
CONTINUATION_MANIFEST_HEADER_SIZE = 48
CONTINUATION_MANIFEST_SIZE = (CONTINUATION_MANIFEST_HEADER_SIZE +
    CONTINUATION_EDGE_MAX_ENTRIES * CONTINUATION_EDGE_SIZE)
CONTINUATION_ABI_VERSION = 1


def continuation_manifest_bytes(edges: Sequence[Mapping[str, Any]],
                                session_digest: bytes) -> bytes:
    """Encode authenticated edges as the kernel's continuation manifest.

    `edges` must already carry the exact identities and limits the transport
    derivation authenticated; this function formats them and refuses anything
    that would not encode exactly, so a caller cannot smuggle a value the
    derivation did not admit.
    """
    if len(edges) > CONTINUATION_EDGE_MAX_ENTRIES:
        fail("continuation manifest exceeds the kernel edge table")
    if not edges:
        fail("continuation manifest carries no authenticated edge")
    if not isinstance(session_digest, bytes) or \
            len(session_digest) != 32 or not any(session_digest):
        fail("continuation manifest session digest is not an identity")
    output = bytearray(CONTINUATION_MANIFEST_SIZE)
    struct.pack_into("<IIII", output, 0, CONTINUATION_ABI_VERSION,
                     len(edges), 0, 0)
    output[16:48] = session_digest
    prior_ordinal = 0
    for index, edge in enumerate(edges):
        at = CONTINUATION_MANIFEST_HEADER_SIZE + index * CONTINUATION_EDGE_SIZE
        ordinal = edge["ordinal"]
        limits = list(edge["scalar_limit"])
        if (type(ordinal) is not int or not 0 < ordinal < (1 << 64) - 1 or
                (index and ordinal <= prior_ordinal)):
            fail("continuation edge ordinal is not strictly increasing")
        if not 1 <= len(limits) <= CONTINUATION_SCALAR_SLOTS:
            fail("continuation edge scalar count is outside the ABI")
        if any(type(value) is not int or not 0 < value < (1 << 64) - 1
               for value in limits):
            fail("continuation edge scalar limit is not representable")
        for name in ("source_component_id", "destination_component_id",
                     "boundary_digest", "destination_content_digest",
                     "destination_contract_digest"):
            value = edge[name]
            if not isinstance(value, bytes) or not any(value):
                fail("continuation edge %s is not an identity" % name)
        struct.pack_into("<Q", output, at + 0, ordinal)
        output[at + 8:at + 24] = edge["source_component_id"]
        output[at + 24:at + 40] = edge["destination_component_id"]
        struct.pack_into("<Q", output, at + 40, edge["destination_role_type"])
        struct.pack_into("<I", output, at + 48, edge["destination_method_id"])
        struct.pack_into("<I", output, at + 52, edge["disposition"])
        struct.pack_into("<I", output, at + 56, edge["transport_kind"])
        struct.pack_into("<I", output, at + 60, 0)
        for slot, limit in enumerate(limits):
            struct.pack_into("<Q", output, at + 64 + slot * 8, limit)
        output[at + 96:at + 128] = edge["boundary_digest"]
        output[at + 128:at + 160] = edge["destination_content_digest"]
        output[at + 160:at + 192] = edge["destination_contract_digest"]
        prior_ordinal = ordinal
    return bytes(output)


def continuation_request_bytes(component_id: bytes, boundary_digest: bytes,
                               disposition: int) -> bytes:
    """Encode the untrusted request a continuation call presents.

    The kernel range-checks every field, so this only guarantees the layout:
    the nonzero identities and the in-vocabulary disposition are what the
    kernel will verify, not what this function asserts.
    """
    if not isinstance(component_id, bytes) or len(component_id) != 16 or \
            not isinstance(boundary_digest, bytes) or \
            len(boundary_digest) != 32:
        fail("continuation request identity is malformed")
    output = bytearray(56)
    output[0:16] = component_id
    struct.pack_into("<II", output, 16, disposition, 0)
    output[24:56] = boundary_digest
    return bytes(output)


# The schema the image stage validates a continuation edge contract against.
# Its field set is the consumer's exact set, so the producer must not add or
# omit one. The destination role, method and contract digest are deliberately
# absent: only the image knows which components it designated as roles and what
# contract each one implements, so it resolves those itself. What is a property
# of the authenticated cut -- the two endpoint identities, the boundary, the
# disposition, the transport and the scalar limits -- is supplied here.
def authenticated_continuation_destinations(
        records: Any, component_aliases: Mapping[str, Sequence[str]],
        scope: Sequence[str] | None = None,
        call_graph: Mapping[str, AbstractSet[str]] | None = None,
        external_declarations: AbstractSet[str] | None = None,
        unresolved_indirect_portals: AbstractSet[str] | None = None,
        destination_scope: Sequence[str] | None = None) \
        -> dict[str, list[str]]:
    """Map a cut's identity to the component it enters, from its own effects.

    A P1 cut is a loop back edge, so the back edge itself names no destination.
    What it *does* authenticate is the ordered effects its body performs: each
    direct call names a callee, and a callee resolves to a component identity
    through the same alias table the closure was built from.  That call is the
    evidence the destination rests on -- it is not inferred from a name pattern,
    and a cut whose body calls only into itself therefore names no destination
    and is omitted rather than given a plausible one.

    Calls to declarations without a definition in the authenticated IR are
    external operations, not independently loadable component entrypoints.
    Their classification comes from the IR, never from a function-name list.

    `scope` restricts destinations to the components this program actually
    contains, so an edge can never name a component the image has no role for.

    A cut that calls several components yields several edges, one per distinct
    callee: each is a separate authenticated crossing, and collapsing them into
    one would drop evidence. Ordering is by component identity so the result is
    deterministic regardless of the order the effects were recorded in.
    """
    by_alias: dict[str, str] = {}
    for identity, aliases in component_aliases.items():
        if not isinstance(identity, str) or not identity:
            fail("continuation component identity is malformed")
        for alias in aliases or ():
            if not isinstance(alias, str) or not alias:
                fail("continuation component alias is malformed")
            prior = by_alias.setdefault(alias, identity)
            if prior != identity:
                fail("continuation component alias is ambiguous")
    allowed = set(scope) if scope is not None else None
    allowed_destinations = (set(destination_scope)
                            if destination_scope is not None else None)
    transportable = {candidate["identity"] for candidate in
                     continuation_transport_candidates(records)}
    resolved: dict[str, list[str]] = {}
    for record in validate_continuation_boundaries(records):
        if record["identity"] not in transportable:
            continue
        source = by_alias.get(record["function"])
        if source is None:
            fail("continuation source identity is missing")
        # An independently verified unit is a closed program, not a view over
        # every loop in the source image. Once a caller supplies that unit's
        # authenticated component identity set, records owned by components
        # outside it are not candidate edges of this program. Filter at the
        # source before inspecting effects: otherwise an unrelated image-wide
        # loop can make a valid unit fail merely because its destination is
        # (correctly) absent from the unit.
        if allowed is not None and source not in allowed:
            continue
        destinations = set()
        for effect in record["ordered_effects"]:
            if effect["effect_kind"] != "direct-call" or not effect["callee"]:
                continue
            if (call_graph is not None and effect["callee"] not in
                    call_graph.get(record["function"], set())):
                # The provenance pass observed the source effect, but the
                # authenticated resolved IR eliminated it. It is not an edge
                # in the executable closure and cannot designate a provider.
                continue
            if (unresolved_indirect_portals is not None and
                    effect["callee"] in unresolved_indirect_portals):
                continue
            destination = by_alias.get(effect["callee"])
            if destination is None:
                # LLVM intrinsics are operations in the authenticated IR, not
                # independently addressable components or continuation roles.
                # The namespace is LLVM's ABI classification, not a workload
                # function allowlist; ordinary unresolved callees still fail.
                if effect["callee"].startswith("llvm."):
                    continue
                if (external_declarations is not None and
                        effect["callee"] in external_declarations):
                    continue
                fail("continuation destination identity is missing: " +
                     effect["callee"])
            if destination == source:
                continue
            if allowed is not None and destination not in allowed:
                fail("continuation destination is outside the closure")
            if (allowed_destinations is not None and
                    destination not in allowed_destinations):
                continue
            destinations.add(destination)
        if destinations:
            resolved[record["identity"]] = sorted(destinations)
    return resolved


def entrypoint_role_designation(
        candidates: Any, destinations: Mapping[str, Sequence[str]],
        component_aliases: Mapping[str, Sequence[str]]) -> list[dict[str, Any]]:
    """Designate the components a continuation actually enters as roles.

    The role handle and method are *derived* from the authenticated component
    identity, never written as constants.  Since the ABI carries a narrower
    handle than the full identity, collisions are detected and refused rather
    than treated as equivalent components.

    Only components a transportable cut enters are designated.  A component no
    crossing reaches is not a role this contract may claim, and designating one
    would publish a role nothing routes to.

    Returns records in the schema the image stage validates: component identity,
    role handle, method, and nothing else, because the contract digest is the
    image's to derive from its own closure.
    """
    authenticated = set(component_aliases)
    designations: dict[str, dict[str, Any]] = {}
    role_owners: dict[int, str] = {}
    for candidate in continuation_transport_candidates(candidates):
        for destination in destinations.get(candidate["identity"], ()):
            if destination in designations:
                continue
            if destination not in authenticated:
                fail("continuation destination identity is missing")
            ident = destination.removeprefix("sha256:")
            if len(ident) != 64:
                fail("continuation destination is not a closure identity")
            # The handle is the identity's leading word and the method its next
            # word, so both are functions of the authenticated identity rather
            # than chosen numbers: the same component always designates the
            # same role. A truncation collision is rejected below.
            # The top bit is set so the handle stays a nonzero u64.
            try:
                role_type = int(ident[:16], 16) | (1 << 60)
                method_id = int(ident[16:24], 16) or 1
            except ValueError:
                fail("continuation destination is not a closure identity")
            prior = role_owners.setdefault(role_type, destination)
            if prior != destination:
                fail("continuation destination role is ambiguous")
            designations[destination] = {
                "component_identity": destination,
                "role_type": role_type,
                "method_id": method_id,
            }
    return [designations[key] for key in sorted(designations)]


CONTINUATION_EDGE_CONTRACT_REQUIRED = {
    "boundary_digest", "destination_component_identity", "disposition",
    "scalar_limits", "source_component_identity", "transport_kind",
}


def continuation_edge_contract(
        candidates: Any,
        component_identities: Mapping[str, Sequence[str]],
        destinations: Mapping[str, Sequence[str]]) -> list[dict[str, Any]]:
    """Emit the continuation edge contract the image stage consumes.

    `component_identities` maps a component identity to the function aliases it
    owns, and `destinations` maps a cut's authenticated identity to the
    component identity that cut enters. Both come from the same closure the
    image was built from, so a cut can only name endpoints that closure
    contains -- an identity test, never a name test.

    A cut whose endpoints are the same component is omitted rather than emitted:
    the image refuses a self-crossing, so producing one would fail a later stage
    for a reason this stage can state now. A cut with no authenticated
    destination is likewise omitted and stays visible in the refusal list.
    """
    by_alias: dict[str, str] = {}
    for identity, aliases in component_identities.items():
        for alias in aliases or ():
            prior = by_alias.setdefault(alias, identity)
            if prior != identity:
                fail("continuation component alias is ambiguous")
    records = []
    for candidate in continuation_transport_candidates(candidates):
        source = by_alias.get(candidate["function"])
        if source is None:
            fail("continuation source identity is missing")
        limits = list(candidate["scalar_limit"])
        # The consumer validates exactly the kernel's slot set, so a cut with
        # fewer crossings is padded with the ABI's "unused slot" value rather
        # than truncated.
        limits.extend([0] * (CONTINUATION_SCALAR_SLOTS - len(limits)))
        for destination in destinations.get(candidate["identity"], ()):
            if destination == source:
                continue
            records.append({
                "source_component_identity": source,
                "destination_component_identity": destination,
                "boundary_digest": candidate["boundary_digest"],
                "disposition": candidate["disposition"],
                "transport_kind": candidate["transport_kind"],
                "scalar_limits": limits,
            })
    return records


def verifier_unit_component_scope(manifest_name: str) -> list[str]:
    """Read the exact component set authenticated by one verifier unit."""
    manifest = json.loads(pathlib.Path(manifest_name).read_bytes())
    if manifest.get("artifact_kind") != \
            "ebpfos-independent-component-verifier-unit-v1":
        fail("entrypoint verifier unit identity is invalid")
    identities = manifest.get("component_identities")
    layout = manifest.get("component_layout")
    if (not isinstance(identities, list) or not identities or
            not isinstance(layout, list) or not layout or
            any(not isinstance(identity, str) or
                not identity.startswith("sha256:") or len(identity) != 71
                for identity in identities) or
            any(not isinstance(record, dict) or
                not isinstance(record.get("component_identity"), str)
                for record in layout)):
        fail("entrypoint verifier unit component scope is malformed")
    layout_identities = [record["component_identity"] for record in layout]
    if (len(set(identities)) != len(identities) or
            len(set(layout_identities)) != len(layout_identities) or
            set(identities) != set(layout_identities)):
        fail("entrypoint verifier unit component scope disagrees with layout")
    return sorted(identities)


def unresolved_typed_indirect_portals(records: Any) -> set[str]:
    """Return authenticated trampolines whose dynamic targets remain unknown."""
    if not isinstance(records, list):
        fail("typed indirect portal sidecar is malformed")
    names = set()
    for record in records:
        if (not isinstance(record, Mapping) or
                record.get("relation_kind") != "typed-indirect-portal" or
                record.get("indirect_call_preserved") is not True or
                record.get("fail_closed_on_ambiguity") is not True or
                not isinstance(record.get("portal"), str) or
                not record["portal"] or
                record.get("identity") !=
                "llvm-typed-indirect-portal:" + record["portal"] or
                type(record.get("rewritten_sites")) is not int or
                record["rewritten_sites"] <= 0):
            fail("typed indirect portal sidecar is malformed")
        if record["portal"] in names:
            fail("typed indirect portal sidecar is ambiguous")
        names.add(record["portal"])
    return names


def emit_entrypoint_continuation_contracts(
        image_name: str, output_name: str,
        verifier_unit_manifest: str | None = None) -> dict[str, int]:
    """Emit the role and edge pair from one authenticated load image.

    This is the bootstrap-safe producer used before the same image is rebuilt
    with its declarations attached.  It reads only manifest-bound symbols and
    LLVM continuation records; it neither needs nor invents verifier output.
    """
    image = pathlib.Path(image_name).resolve()
    output = pathlib.Path(output_name).resolve()
    if output.exists() or output.is_symlink():
        fail("entrypoint continuation contract output already exists")
    manifest_path = image / "successor-load-image.manifest.json"
    manifest = json.loads(manifest_path.read_bytes())
    if manifest.get("artifact_kind") != "ebpfos-target-successor-load-image":
        fail("entrypoint continuation source image identity is invalid")
    symbols = []
    for name in ("load-symbols.ndjson", "assembly-load-symbols.ndjson",
                 "koperation-load-symbols.ndjson"):
        symbols.extend(load_ndjson(authenticated_artifact(
            image, manifest, name)))
    provenance_path = authenticated_artifact(
        image, manifest, "llvm-pointer-provenance.json")
    resolved_path = authenticated_artifact(
        image, manifest, "successor.resolved.ll")
    provenance = json.loads(provenance_path.read_bytes())
    records = provenance.get("continuation_boundaries")
    aliases: dict[str, list[str]] = collections.defaultdict(list)
    image_identities: set[str] = set()
    for symbol in symbols:
        identity = symbol.get("id")
        alias = symbol.get("name")
        if isinstance(identity, str):
            image_identities.add(identity)
        if isinstance(identity, str) and isinstance(alias, str) and alias:
            aliases[identity].append(alias)
    destination_scope = None
    if verifier_unit_manifest is not None:
        unit_scope = verifier_unit_component_scope(verifier_unit_manifest)
        # Generated adapter/helper subprograms can be components of the unit
        # without being source-image symbols. They own no source continuation
        # record and therefore cannot be a role. The full image authenticates
        # callers while this exact intersection selects independently verified
        # destination programs.
        destination_scope = sorted(set(unit_scope) & image_identities)
        if not destination_scope:
            fail("entrypoint verifier unit has no source-image role")
    destinations = authenticated_continuation_destinations(
        records, aliases, None, llvm_direct_call_map((resolved_path,)),
        llvm_external_declarations((resolved_path,)),
        unresolved_typed_indirect_portals(
            provenance.get("typed_indirect_portals", [])), destination_scope)
    roles = entrypoint_role_designation(records, destinations, aliases)
    edges = continuation_edge_contract(records, aliases, destinations)
    if not roles or not edges:
        fail("authenticated entrypoint continuation contract is empty")
    stage = pathlib.Path(tempfile.mkdtemp(
        prefix=output.name + ".tmp-", dir=output.parent))
    try:
        (stage / "entrypoint-role-contract.json").write_bytes(
            source_component.canonical(roles))
        (stage / "continuation-edge-contract.json").write_bytes(
            source_component.canonical(edges))
        stage.rename(output)
    except BaseException:
        shutil.rmtree(stage, ignore_errors=True)
        raise
    return {"roles": len(roles), "edges": len(edges)}


BOUNDED_KOPERATION_WORD_SCAN_REQUIRED = {
    "access_bytes", "backedge_instruction_ordinal",
    "backedge_successor_index", "bound_compare_instruction_ordinal",

    "bound_parameter_index", "countdown_decrement",
    "countdown_decrement_instruction_ordinal",

    "countdown_phi_instruction_ordinal", "fail_closed_on_ambiguity",
    "function", "identity", "koperation_descriptor_identity",
    "koperation_call_instruction_ordinal", "offset_increment",
    "offset_increment_instruction_ordinal", "offset_phi_instruction_ordinal",
    "progress_load_instruction_ordinal", "relation_kind",
    "sentinel_compare_instruction_ordinal", "sentinel_value", "transform",
    "word_phi_instruction_ordinal",
}


def validate_bounded_koperation_word_scan_loops(
        records: Any) -> list[dict[str, Any]]:
    if (not isinstance(records, list) or len(records) > 8192 or
            any(not isinstance(record, dict) or
                set(record) != BOUNDED_KOPERATION_WORD_SCAN_REQUIRED
                for record in records)):
        fail("LLVM bounded KOperation word scan sidecar is incomplete")
    strings = {"function", "identity", "koperation_descriptor_identity",
               "relation_kind", "transform"}
    integers = BOUNDED_KOPERATION_WORD_SCAN_REQUIRED - strings - {
        "fail_closed_on_ambiguity"}
    keys = []
    for record in records:
        ordinals = tuple(record[field] for field in (
            "word_phi_instruction_ordinal",
            "countdown_phi_instruction_ordinal",
            "offset_phi_instruction_ordinal",
            "sentinel_compare_instruction_ordinal",
            "countdown_decrement_instruction_ordinal",
            "offset_increment_instruction_ordinal",
            "bound_compare_instruction_ordinal",
            "koperation_call_instruction_ordinal",
            "progress_load_instruction_ordinal",
            "backedge_instruction_ordinal"))
        expected = (
            "llvm-bounded-koperation-word-scan:" + record["function"] +
            f":boundarg={record['bound_parameter_index']}:descriptor=" +
            record["koperation_descriptor_identity"] + ":" +
            ":".join(str(value) for value in ordinals))
        if (any(type(record[field]) is not int for field in integers) or
                any(not isinstance(record[field], str) or not record[field]
                    for field in strings) or
                any(value <= 0 for value in ordinals) or
                len(set(ordinals)) != len(ordinals) or
                not re.fullmatch(r"sha256:[0-9a-f]{64}",
                                 record["koperation_descriptor_identity"]) or
                record["access_bytes"] != 8 or
                record["countdown_decrement"] != 8 or
                record["offset_increment"] != 8 or
                record["sentinel_value"] != 0 or
                record["backedge_successor_index"] not in {0, 1} or
                record["relation_kind"] !=
                "bounded-koperation-word-sentinel-scan" or
                record["transform"] !=
                "authentication-only-no-ir-rewrite" or
                record["fail_closed_on_ambiguity"] is not True or
                record["identity"] != expected):
            fail("LLVM bounded KOperation word scan sidecar is not admissible")
        keys.append((record["function"],
                     record["backedge_instruction_ordinal"]))
    if keys != sorted(keys) or len(keys) != len(set(keys)):
        fail("LLVM bounded KOperation word scan sidecar identity is ambiguous")
    return records


def validate_constant_countdown_loops(
        records: Any) -> list[dict[str, Any]]:
    """Validate source-authenticated finite constant countdown loops."""
    if (not isinstance(records, list) or
            len(records) > MAX_CONSTANT_COUNTDOWN_LOOPS or
            any(not isinstance(record, dict) or
                set(record) != CONSTANT_COUNTDOWN_LOOP_REQUIRED
                for record in records)):
        fail("LLVM constant countdown sidecar is incomplete")
    integer_fields = (
        "backedge_instruction_ordinal", "backedge_successor_index",
        "body_call_argument", "body_call_argument_bits",
        "body_call_inline_instruction_budget",
        "body_call_instruction_ordinal", "body_call_source_instruction_count",
        "caller_callee_call_count", "countdown_decrement",
        "countdown_decrement_instruction_ordinal",
        "countdown_incoming_count", "countdown_phi_instruction_ordinal",
        "enclosing_backedge_instruction_ordinal",
        "enclosing_backedge_successor_index",
        "enclosing_header_instruction_ordinal", "enclosing_loop_block_count",
        "enclosing_loop_entry_edge_count", "enclosing_loop_exit_edge_count",
        "exit_compare_instruction_ordinal", "initial_value",
        "loop_instruction_count",
    )
    if any(not isinstance(record["function"], str) or
           not record["function"] or
           not isinstance(record["body_call_function"], str) or
           not record["body_call_function"] or
           not isinstance(record["identity"], str) or
           not record["identity"] or
           any(type(record[field]) is not int for field in integer_fields)
           for record in records):
        fail("LLVM constant countdown sidecar is not admissible")
    groups: dict[tuple[str, str], list[dict[str, Any]]] = \
        collections.defaultdict(list)
    for record in records:
        groups[(record["function"], record["body_call_function"])].append(
            record)
    keys = []
    for record in records:
        ordinals = (
            record["countdown_phi_instruction_ordinal"],
            record["countdown_decrement_instruction_ordinal"],
            record["body_call_instruction_ordinal"],
            record["exit_compare_instruction_ordinal"],
            record["backedge_instruction_ordinal"],
        )
        expected_identity = (
            "llvm-constant-countdown-call-loop:" + record["function"] +
            f":{ordinals[0]}:{record['initial_value']}-" +
            f"{record['countdown_decrement']}:{ordinals[1]}:" +
            f"{ordinals[2]}->{record['body_call_function']}(" +
            f"{record['body_call_argument']}):{ordinals[3]}:{ordinals[4]}")
        group = groups[(record["function"], record["body_call_function"])]
        expected_inline = (
            len(group) == record["caller_callee_call_count"] and
            all(candidate["enclosing_cycle"] is True and
                0 < candidate["body_call_source_instruction_count"] <= 32
                for candidate in group))
        if record["enclosing_cycle"] is True:
            expected_enclosing_identity = (
                "llvm-enclosing-cycle:" + record["function"] + ":" +
                f"{record['enclosing_header_instruction_ordinal']}:" +
                f"{record['enclosing_backedge_instruction_ordinal']}:" +
                f"{record['enclosing_backedge_successor_index']}:" +
                record["enclosing_backedge_kind"] + ":blocks=" +
                f"{record['enclosing_loop_block_count']}:entries=" +
                f"{record['enclosing_loop_entry_edge_count']}:exits=" +
                f"{record['enclosing_loop_exit_edge_count']}")
            enclosing_admissible = (
                0 < record["enclosing_header_instruction_ordinal"] <
                ordinals[0] and
                record["enclosing_backedge_instruction_ordinal"] >
                ordinals[4] and
                record["enclosing_backedge_kind"] in
                {"conditional", "unconditional"} and
                record["enclosing_backedge_successor_index"] in
                ({0, 1} if record["enclosing_backedge_kind"] ==
                 "conditional" else {0}) and
                2 <= record["enclosing_loop_block_count"] <= 8192 and
                1 <= record["enclosing_loop_entry_edge_count"] <= 8192 and
                0 <= record["enclosing_loop_exit_edge_count"] <= 8192 and
                (record["enclosing_backedge_kind"] != "conditional" or
                 record["enclosing_loop_exit_edge_count"] > 0) and
                record["enclosing_loop_metadata"] == "llvm.loop" and
                record["enclosing_relation_identity"] ==
                expected_enclosing_identity)
        else:
            enclosing_admissible = (
                record["enclosing_backedge_instruction_ordinal"] == 0 and
                record["enclosing_backedge_kind"] == "none" and
                record["enclosing_backedge_successor_index"] == 0 and
                record["enclosing_header_instruction_ordinal"] == 0 and
                record["enclosing_loop_block_count"] == 0 and
                record["enclosing_loop_entry_edge_count"] == 0 and
                record["enclosing_loop_exit_edge_count"] == 0 and
                record["enclosing_loop_metadata"] == "none" and
                record["enclosing_relation_identity"] == "none")
        if (any(value <= 0 for value in ordinals) or
                not ordinals[0] < ordinals[1] < ordinals[2] < \
                ordinals[3] < ordinals[4] or
                record["backedge_successor_index"] != 1 or
                record["backedge_predicate"] !=
                "decrement-equals-zero-exits" or
                not 0 <= record["body_call_argument"] <= 0xffffffffffffffff or
                record["body_call_argument_bits"] != 64 or
                record["body_call_inline_instruction_budget"] != 32 or
                record["body_call_inlined"] is not expected_inline or
                record["body_call_signature"] != "void(i64)" or
                not 0 <= record["body_call_source_instruction_count"] <= 32 or
                record["caller_callee_call_count"] < 1 or
                record["countdown_decrement"] != 1 or
                record["countdown_incoming_count"] != 2 or
                not 1 <= record["initial_value"] <= 4096 or
                record["loop_instruction_count"] != 5 or
                record["loop_metadata"] != "llvm.loop.mustprogress" or
                record["relation_kind"] !=
                "finite-constant-countdown-call-loop" or
                record["transform"] != (
                    "llvm-callsite-always-inline" if expected_inline else
                    "authentication-only-no-ir-rewrite") or
                type(record["body_call_inlined"]) is not bool or
                type(record["enclosing_cycle"]) is not bool or
                not enclosing_admissible or
                record["identity"] != expected_identity or
                record["fail_closed_on_ambiguity"] is not True):
            fail("LLVM constant countdown sidecar is not admissible")
        keys.append((record["function"],
                     record["backedge_instruction_ordinal"]))
    if (keys != sorted(keys) or len(set(keys)) != len(keys) or
            len({record["identity"] for record in records}) != len(records) or
            any(record["body_call_inlined"] and
                len(groups[(record["function"],
                            record["body_call_function"])]) !=
                record["caller_callee_call_count"]
                for record in records)):
        fail("LLVM constant countdown sidecar is not admissible")
    return records


TERMINAL_SINK_LOOP_REQUIRED = {
    "backedge_instruction_ordinal", "backedge_relation",
    "backedge_successor_index", "entry_edge_count",
    "fail_closed_on_ambiguity", "function", "function_noreturn",
    "function_return_type", "header_instruction_ordinal", "identity",
    "kfunc_btf_id", "kfunc_symbol", "loop_block_count",
    "loop_instruction_count", "loop_metadata", "loop_mustprogress",
    "native_continuation", "nested_mustprogress_backedge_count", "payload",
    "payload_encoding", "relation_kind", "sink_exit_edge_count", "transform",
}


def validate_terminal_sink_loops(records: Any) -> list[dict[str, Any]]:
    """Validate source-authenticated no-exit, no-return sink backedges."""
    if (not isinstance(records, list) or
            len(records) > MAX_TERMINAL_SINK_LOOPS or
            any(not isinstance(record, dict) or
                set(record) != TERMINAL_SINK_LOOP_REQUIRED
                for record in records)):
        fail("LLVM terminal sink sidecar is incomplete")
    integer_fields = (
        "backedge_instruction_ordinal", "backedge_successor_index",
        "entry_edge_count", "header_instruction_ordinal", "kfunc_btf_id",
        "loop_block_count", "loop_instruction_count",
        "nested_mustprogress_backedge_count", "payload",
        "sink_exit_edge_count",
    )
    keys = []
    for record in records:
        if (not isinstance(record["function"], str) or
                not record["function"] or
                not isinstance(record["identity"], str) or
                not record["identity"] or
                any(type(record[field]) is not int
                    for field in integer_fields)):
            fail("LLVM terminal sink sidecar is not admissible")
        expected_identity = (
            "llvm-terminal-sink-loop:" + record["function"] + ":" +
            f"{record['header_instruction_ordinal']}<-" +
            f"{record['backedge_instruction_ordinal']}:" +
            f"{record['loop_block_count']}:" +
            f"{record['loop_instruction_count']}")
        if (not 0 < record["header_instruction_ordinal"] <
                record["backedge_instruction_ordinal"] or
                record["backedge_successor_index"] != 0 or
                record["backedge_relation"] !=
                "unconditional-to-terminal-sink-header" or
                record["entry_edge_count"] <= 0 or
                record["function_noreturn"] is not True or
                record["function_return_type"] != "void" or
                not 0 < record["kfunc_btf_id"] <= 0xffffffff or
                record["payload"] != record["kfunc_btf_id"] or
                record["kfunc_symbol"] !=
                "bpf_ebpfos_kprog_terminal_effect" or
                record["loop_block_count"] < 2 or
                record["loop_instruction_count"] <
                record["loop_block_count"] or
                record["loop_metadata"] != "llvm.loop" or
                record["loop_mustprogress"] is not False or
                record["native_continuation"] !=
                "exact-unconditional-backedge" or
                record["nested_mustprogress_backedge_count"] < 0 or
                record["payload_encoding"] != "terminal-kop-btf-id-v1" or
                record["relation_kind"] !=
                "noreturn-void-terminal-sink-backedge" or
                record["sink_exit_edge_count"] != 0 or
                record["transform"] !=
                "authentication-only-no-ir-rewrite" or
                record["identity"] != expected_identity or
                record["fail_closed_on_ambiguity"] is not True):
            fail("LLVM terminal sink sidecar is not admissible")
        keys.append((record["function"],
                     record["backedge_instruction_ordinal"]))
    if (keys != sorted(keys) or len(set(keys)) != len(keys) or
            len({record["identity"] for record in records}) != len(records)):
        fail("LLVM terminal sink sidecar is not admissible")
    return records


READ_CONSISTENCY_RETRY_LOOP_REQUIRED = {
    "backedge_instruction_ordinal", "backedge_relation",
    "backedge_successor_index", "entry_edge_count", "exit_edge_count",
    "exit_successor_index", "fail_closed_on_ambiguity", "function",
    "function_return_bits", "guard_compare_instruction_ordinal",
    "guard_compare_predicate", "guard_load_bits",
    "guard_load_instruction_ordinal", "guard_load_ordering",
    "guard_load_volatile", "header_instruction_ordinal", "identity",
    "kfunc_btf_id", "kfunc_symbol", "koperation_call_count",
    "loop_block_count", "loop_instruction_count", "loop_metadata",
    "loop_mustprogress", "native_continuation",
    "non_koperation_call_count", "non_stack_store_count", "payload",
    "payload_encoding", "relation_kind", "retry_effect",
    "stack_store_count", "transform", "volatile_load_count",
}


def validate_read_consistency_retry_loops(
        records: Any) -> list[dict[str, Any]]:
    """Validate source-authenticated volatile read-only retry backedges."""
    if (not isinstance(records, list) or
            len(records) > MAX_READ_CONSISTENCY_RETRY_LOOPS or
            any(not isinstance(record, dict) or
                set(record) != READ_CONSISTENCY_RETRY_LOOP_REQUIRED
                for record in records)):
        fail("LLVM read-consistency retry sidecar is incomplete")
    integer_fields = (
        "backedge_instruction_ordinal", "backedge_successor_index",
        "entry_edge_count", "exit_edge_count", "exit_successor_index",
        "function_return_bits", "guard_compare_instruction_ordinal",
        "guard_load_bits", "guard_load_instruction_ordinal",
        "header_instruction_ordinal", "kfunc_btf_id",
        "koperation_call_count", "loop_block_count",
        "loop_instruction_count", "non_koperation_call_count",
        "non_stack_store_count", "payload", "stack_store_count",
        "volatile_load_count",
    )
    keys = []
    for record in records:
        if (not isinstance(record["function"], str) or
                not record["function"] or
                not isinstance(record["identity"], str) or
                not record["identity"] or
                any(type(record[field]) is not int
                    for field in integer_fields)):
            fail("LLVM read-consistency retry sidecar is not admissible")
        ordinals = (
            record["header_instruction_ordinal"],
            record["guard_load_instruction_ordinal"],
            record["guard_compare_instruction_ordinal"],
            record["backedge_instruction_ordinal"],
        )
        expected_identity = (
            "llvm-read-consistency-retry-loop:" + record["function"] +
            f":{ordinals[0]}:{ordinals[1]}:{ordinals[2]}:{ordinals[3]}:" +
            f"{record['loop_block_count']}:" +
            f"{record['loop_instruction_count']}")
        expected_retry_successor = (
            1 if record["guard_compare_predicate"] == "eq-zero" else 0)
        if (ordinals[0] != ordinals[1] or
                not 0 < ordinals[0] < ordinals[2] < ordinals[3] or
                record["backedge_successor_index"] !=
                expected_retry_successor or
                record["exit_successor_index"] !=
                (expected_retry_successor ^ 1) or
                record["backedge_relation"] !=
                "volatile-nonzero-guard-to-loop-header" or
                record["entry_edge_count"] != 1 or
                record["exit_edge_count"] < 1 or
                not 0 < record["function_return_bits"] <= 64 or
                record["guard_compare_predicate"] not in
                ("eq-zero", "ne-zero") or
                not 0 < record["guard_load_bits"] <= 64 or
                record["guard_load_ordering"] != "not-atomic" or
                record["guard_load_volatile"] is not True or
                not 0 < record["kfunc_btf_id"] <= 0xffffffff or
                record["payload"] != record["kfunc_btf_id"] or
                record["kfunc_symbol"] !=
                "bpf_ebpfos_kprog_terminal_effect" or
                record["koperation_call_count"] < 1 or
                record["loop_block_count"] < 2 or
                record["loop_instruction_count"] <
                record["loop_block_count"] or
                record["loop_metadata"] not in ("absent", "llvm.loop") or
                record["loop_mustprogress"] is not False or
                record["native_continuation"] !=
                "conditional-retry-plus-exact-native-backedge" or
                record["non_koperation_call_count"] != 0 or
                record["non_stack_store_count"] != 0 or
                record["payload_encoding"] != "terminal-kop-btf-id-v1" or
                record["relation_kind"] !=
                "volatile-read-consistency-conditional-retry" or
                record["retry_effect"] !=
                "pause-then-repeat-complete-snapshot" or
                record["stack_store_count"] < 1 or
                record["transform"] !=
                "authentication-only-no-ir-rewrite" or
                record["volatile_load_count"] < 1 or
                record["identity"] != expected_identity or
                record["fail_closed_on_ambiguity"] is not True):
            fail("LLVM read-consistency retry sidecar is not admissible")
        keys.append((record["function"],
                     record["backedge_instruction_ordinal"]))
    if (keys != sorted(keys) or len(set(keys)) != len(keys) or
            len({record["identity"] for record in records}) != len(records)):
        fail("LLVM read-consistency retry sidecar is not admissible")
    return records


KOPERATION_INDUCTION_LOOP_REQUIRED = {
    "backedge_instruction_ordinal", "backedge_predicate",
    "backedge_successor_index", "bound_compare_instruction_ordinal",
    "callee_function", "callee_signature", "descriptor_identity",
    "fail_closed_on_ambiguity", "function", "identity",
    "inclusive_upper_bound", "induction_incoming_count",
    "induction_phi_instruction_ordinal", "initial_value", "loop_metadata",
    "progress_call_argument_relation", "progress_call_instruction_ordinal",
    "progress_increment", "progress_increment_instruction_ordinal",
    "progress_normalization_instruction_ordinal",
    "progress_normalization_mask", "relation_kind", "transform",
}


def validate_koperation_induction_loops(
        records: Any) -> list[dict[str, Any]]:
    """Validate source-authenticated bounded KOperation induction loops."""
    if (not isinstance(records, list) or
            len(records) > MAX_KOPERATION_INDUCTION_LOOPS or
            any(not isinstance(record, dict) or
                set(record) != KOPERATION_INDUCTION_LOOP_REQUIRED
                for record in records)):
        fail("LLVM KOperation induction sidecar is incomplete")
    integer_fields = (
        "backedge_instruction_ordinal", "backedge_successor_index",
        "bound_compare_instruction_ordinal", "inclusive_upper_bound",
        "induction_incoming_count", "induction_phi_instruction_ordinal",
        "initial_value", "progress_call_instruction_ordinal",
        "progress_increment", "progress_increment_instruction_ordinal",
        "progress_normalization_instruction_ordinal",
        "progress_normalization_mask",
    )
    keys = []
    for record in records:
        if (not isinstance(record["function"], str) or
                not record["function"] or
                not isinstance(record["callee_function"], str) or
                not isinstance(record["descriptor_identity"], str) or
                not isinstance(record["identity"], str) or
                not record["identity"] or
                any(type(record[field]) is not int
                    for field in integer_fields)):
            fail("LLVM KOperation induction sidecar is not admissible")
        callee = re.fullmatch(
            r"__ebpfos_koperation_([0-9a-f]{64})",
            record["callee_function"])
        ordinals = (
            record["induction_phi_instruction_ordinal"],
            record["progress_call_instruction_ordinal"],
            record["progress_increment_instruction_ordinal"],
            record["progress_normalization_instruction_ordinal"],
            record["bound_compare_instruction_ordinal"],
            record["backedge_instruction_ordinal"],
        )
        expected_identity = (
            "llvm-bounded-koperation-induction-loop:" +
            record["function"] + f":{ordinals[0]}:{ordinals[1]}->" +
            record["callee_function"] +
            f":{ordinals[2]}:{ordinals[3]}:{ordinals[4]}:{ordinals[5]}:" +
            record["descriptor_identity"] +
            f":{record['initial_value']}+{record['progress_increment']}&" +
            f"{record['progress_normalization_mask']}<=" +
            f"{record['inclusive_upper_bound']}")
        if (callee is None or
                record["descriptor_identity"] !=
                "sha256:" + callee.group(1) or
                any(value <= 0 for value in ordinals) or
                len(set(ordinals)) != len(ordinals) or
                not ordinals[2] < ordinals[3] < ordinals[4] < ordinals[5] or
                record["backedge_successor_index"] != 1 or
                record["backedge_predicate"] !=
                "unsigned-greater-than-bound-exits" or
                record["callee_signature"] != "i64(i64)" or
                record["induction_incoming_count"] != 2 or
                record["initial_value"] != 0 or
                record["progress_increment"] != 1 or
                record["progress_normalization_mask"] != 0xffffffff or
                not 0 <= record["inclusive_upper_bound"] < 0xffffffff or
                record["loop_metadata"] != "llvm.loop.mustprogress" or
                record["progress_call_argument_relation"] !=
                "ssa-depends-on-loop-induction" or
                record["relation_kind"] !=
                "bounded-u32-koperation-induction-loop" or
                record["transform"] !=
                "authentication-only-no-ir-rewrite" or
                record["identity"] != expected_identity or
                record["fail_closed_on_ambiguity"] is not True):
            fail("LLVM KOperation induction sidecar is not admissible")
        keys.append((record["function"],
                     record["progress_call_instruction_ordinal"]))
    if (keys != sorted(keys) or len(set(keys)) != len(keys) or
            len({record["identity"] for record in records}) != len(records)):
        fail("LLVM KOperation induction sidecar is not admissible")
    return records


def validate_koperation_pointer_arguments(
        records: Any) -> list[dict[str, Any]]:
    required = {
        "descriptor_identities", "effect_ceiling",
        "fail_closed_on_ambiguity", "function", "identity",
        "parameter_index", "pointer_use_count", "relation_kind", "transform",
    }
    if (not isinstance(records, list) or len(records) > 8192 or
            any(not isinstance(record, dict) or set(record) != required
                for record in records)):
        fail("LLVM KOperation pointer-argument sidecar is incomplete")
    keys = []
    for record in records:
        descriptors = record["descriptor_identities"]
        expected = ("llvm-koperation-pointer-argument:" +
                    str(record["function"]) + ":" +
                    str(record["parameter_index"]))
        if (not isinstance(record["function"], str) or
                not record["function"] or
                type(record["parameter_index"]) is not int or
                record["parameter_index"] < 0 or
                type(record["pointer_use_count"]) is not int or
                record["pointer_use_count"] <= 0 or
                not isinstance(descriptors, list) or not descriptors or
                descriptors != sorted(set(descriptors)) or
                any(re.fullmatch(r"sha256:[0-9a-f]{64}", value) is None
                    for value in descriptors) or
                record["effect_ceiling"] !=
                "authenticated-koperation-memory-access" or
                record["identity"] != expected or
                record["relation_kind"] !=
                "koperation-confined-pointer-argument" or
                record["transform"] !=
                "authentication-only-no-ir-rewrite" or
                record["fail_closed_on_ambiguity"] is not True):
            fail("LLVM KOperation pointer-argument sidecar is not admissible")
        keys.append((record["function"], record["parameter_index"]))
    if keys != sorted(keys) or len(keys) != len(set(keys)):
        fail("LLVM KOperation pointer-argument sidecar is ambiguous")
    return records


def validate_arena_pointer_arguments(records: Any) -> list[dict[str, Any]]:
    required = {
        "effect_ceiling", "fail_closed_on_ambiguity", "function", "identity",
        "mutability", "object_type", "parameter_index", "relation_kind",
        "runtime_arena_bytes", "runtime_virtual_base", "transform",
        "verifier_object_span",
    }
    if (not isinstance(records, list) or len(records) > 65536 or
            any(not isinstance(record, dict) or set(record) != required
                for record in records)):
        fail("LLVM arena pointer-argument sidecar is incomplete")
    keys = []
    for record in records:
        writable = record["mutability"] == \
            "successor-owned-writable-arena"
        if (not isinstance(record["function"], str) or
                not record["function"] or
                type(record["parameter_index"]) is not int or
                record["parameter_index"] < 0 or
                type(record["verifier_object_span"]) is not int or
                not 0 < record["verifier_object_span"] <=
                record["runtime_arena_bytes"] or
                type(record["runtime_virtual_base"]) is not int or
                type(record["runtime_arena_bytes"]) is not int or
                record["runtime_arena_bytes"] <= 0 or
                not isinstance(record["object_type"], str) or
                not record["object_type"] or
                record["mutability"] not in {
                    "successor-owned-writable-arena",
                    "successor-owned-read-only-arena"} or
                record["effect_ceiling"] !=
                ("bounded-arena-read-write" if writable else
                 "bounded-arena-read-only") or
                record["identity"] !=
                "llvm-arena-pointer-argument:" + record["function"] + ":" +
                str(record["parameter_index"]) or
                record["relation_kind"] !=
                "bounded-arena-pointer-argument" or
                record["transform"] !=
                "authentication-only-no-ir-rewrite" or
                record["fail_closed_on_ambiguity"] is not True):
            fail("LLVM arena pointer-argument sidecar is not admissible")
        keys.append((record["function"], record["parameter_index"]))
    if keys != sorted(keys) or len(keys) != len(set(keys)):
        fail("LLVM arena pointer-argument sidecar is ambiguous")
    return records


MASKED_POINTER_INDEX_REQUIRED = {
    "base_pointer_field_offset_bytes",
    "base_pointer_load_instruction_ordinal", "count_bits",
    "count_field_offset_bytes", "count_load_instruction_ordinal",
    "element_bytes", "fail_closed_on_ambiguity", "function",
    "gep_instruction_ordinal", "identity", "mask_expression",
    "mask_invert_instruction_ordinal", "mask_shift_instruction_ordinal",
    "masked_index_instruction_ordinal", "relation_kind",
    "root_parameter_index", "transform",
}


def validate_masked_pointer_indices(records: Any) -> list[dict[str, Any]]:
    """Validate same-object, power-of-two masked pointer indices."""
    if (not isinstance(records, list) or
            len(records) > MAX_MASKED_POINTER_INDICES or
            any(not isinstance(record, dict) or
                set(record) != MASKED_POINTER_INDEX_REQUIRED
                for record in records)):
        fail("LLVM masked pointer-index sidecar is incomplete")
    integer_fields = (
        "base_pointer_field_offset_bytes",
        "base_pointer_load_instruction_ordinal", "count_bits",
        "count_field_offset_bytes", "count_load_instruction_ordinal",
        "element_bytes", "gep_instruction_ordinal",
        "mask_invert_instruction_ordinal",
        "mask_shift_instruction_ordinal",
        "masked_index_instruction_ordinal", "root_parameter_index",
    )
    keys = []
    for record in records:
        if (not isinstance(record["function"], str) or
                not record["function"] or
                not isinstance(record["identity"], str) or
                not record["identity"] or
                any(type(record[field]) is not int
                    for field in integer_fields)):
            fail("LLVM masked pointer-index sidecar is not admissible")
        ordinals = (
            record["count_load_instruction_ordinal"],
            record["base_pointer_load_instruction_ordinal"],
            record["mask_shift_instruction_ordinal"],
            record["mask_invert_instruction_ordinal"],
            record["masked_index_instruction_ordinal"],
            record["gep_instruction_ordinal"],
        )
        expected_identity = (
            "llvm-masked-pointer-index:" + record["function"] +
            f":arg{record['root_parameter_index']}:" +
            f"{ordinals[0]}@{record['count_field_offset_bytes']}:" +
            f"{ordinals[1]}@{record['base_pointer_field_offset_bytes']}:" +
            f"{ordinals[2]}:{ordinals[3]}:{ordinals[4]}:{ordinals[5]}:" +
            f"{record['element_bytes']}")
        if (any(value <= 0 for value in ordinals) or
                len(set(ordinals)) != len(ordinals) or
                not ordinals[2] < ordinals[3] < ordinals[4] or
                not ordinals[4] < ordinals[5] or
                record["base_pointer_field_offset_bytes"] < 0 or
                record["count_field_offset_bytes"] < 0 or
                record["base_pointer_field_offset_bytes"] ==
                record["count_field_offset_bytes"] or
                record["count_bits"] != 32 or
                not 0 < record["element_bytes"] <= 4096 or
                not 0 <= record["root_parameter_index"] <= 0xffffffff or
                record["mask_expression"] !=
                "dynamic-index-and-not-all-ones-shift-count" or
                record["relation_kind"] !=
                "same-object-power-of-two-masked-pointer-index" or
                record["transform"] !=
                "authentication-only-no-ir-rewrite" or
                record["identity"] != expected_identity or
                record["fail_closed_on_ambiguity"] is not True):
            fail("LLVM masked pointer-index sidecar is not admissible")
        keys.append((record["function"], record["gep_instruction_ordinal"]))
    if (keys != sorted(keys) or len(set(keys)) != len(keys) or
            len({record["identity"] for record in records}) != len(records)):
        fail("LLVM masked pointer-index sidecar is not admissible")
    return records


def validate_pointer_traversal_loops(records: Any) -> list[dict[str, Any]]:
    """Validate LLVM-authenticated loop-carried pointer loads."""
    if (not isinstance(records, list) or
            len(records) > MAX_POINTER_TRAVERSAL_LOOPS or
            any(not isinstance(record, dict) or set(record) not in (
                POINTER_LOAD_TRAVERSAL_REQUIRED,
                POINTER_CALL_TRAVERSAL_REQUIRED)
                for record in records)):
        fail("LLVM pointer-traversal sidecar is incomplete")
    integer_fields = (
        "backedge_instruction_ordinal", "backedge_successor_index",
        "induction_incoming_count", "induction_phi_instruction_ordinal",
    )
    if any(
            not isinstance(record["function"], str) or
            not record["function"] or
            not isinstance(record["identity"], str) or
            not record["identity"] or
            any(type(record[field]) is not int for field in integer_fields)
            for record in records):
        fail("LLVM pointer-traversal sidecar is not admissible")
    keys = [
        (record["function"], record["backedge_instruction_ordinal"])
        for record in records]
    if (keys != sorted(keys) or len(set(keys)) != len(keys) or
            len({record["identity"] for record in records}) != len(records)):
        fail("LLVM pointer-traversal sidecar is not admissible")
    for record in records:
        if (record["backedge_instruction_ordinal"] <= 0 or
                record["backedge_successor_index"] not in (0, 1) or
                record["induction_incoming_count"] != 2 or
                record["induction_phi_instruction_ordinal"] <= 0 or
                record["loop_metadata"] != "llvm.loop.mustprogress" or
                record["transform"] !=
                "authentication-only-no-ir-rewrite" or
                record["fail_closed_on_ambiguity"] is not True):
            fail("LLVM pointer-traversal sidecar is not admissible")
        if record["progress_kind"] == "state-mutating-arena-pointer-call":
            call_integer_fields = (
                "caller_state_parameter_index",
                "progress_call_instruction_ordinal",
                "progress_state_argument_index",
            )
            expected_identity = (
                "llvm-pointer-traversal-loop:" + record["function"] +
                f":{record['induction_phi_instruction_ordinal']}:call:" +
                f"{record['progress_call_instruction_ordinal']}->" +
                record["progress_callee_function"] +
                f":arg{record['progress_state_argument_index']}=caller-arg" +
                f"{record['caller_state_parameter_index']}:" +
                f"{record['backedge_instruction_ordinal']}")
            if (set(record) != POINTER_CALL_TRAVERSAL_REQUIRED or
                    any(type(record[field]) is not int
                        for field in call_integer_fields) or
                    any(record[field] < 0 for field in call_integer_fields) or
                    record["progress_call_instruction_ordinal"] <= 0 or
                    not isinstance(record["progress_callee_function"], str) or
                    not record["progress_callee_function"] or
                    record["progress_callee_arena_owned_return"] is not True or
                    record["progress_callee_writes_state_argument"] is not True or
                    record["relation_kind"] !=
                    "state-mutating-call-result-pointer-induction-loop" or
                    record["identity"] != expected_identity or
                    record["caller_state_parameter_index"] > 0xffffffff or
                    record["progress_state_argument_index"] > 0xffffffff):
                fail("LLVM pointer-traversal sidecar is not admissible")
            continue
        expected_identity = (
            "llvm-pointer-traversal-loop:" + record["function"] +
            f":{record['induction_phi_instruction_ordinal']}:" +
            f"{record['progress_address_instruction_ordinal']}:" +
            f"{record['progress_load_instruction_ordinal']}:" +
            f"{record['backedge_instruction_ordinal']}:" +
            f"{record['progress_load_offset_bytes']}+" +
            f"{record['progress_access_bytes']}/" +
            f"{record['progress_object_span_bytes']}")
        direct = (
            record["progress_load_source"] == "loop-carried-pointer-phi" and
            record["progress_load_volatile"] is True and
            record["relation_kind"] == "volatile-pointer-induction-loop" and
            record["progress_address_instruction_ordinal"] ==
            record["induction_phi_instruction_ordinal"] and
            record["progress_load_offset_bytes"] == 0 and
            record["progress_object_span_bytes"] ==
            record["progress_access_bytes"])
        bounded_field = (
            record["progress_load_source"] ==
            "loop-carried-pointer-constant-gep" and
            type(record["progress_load_volatile"]) is bool and
                record["relation_kind"] ==
                "bounded-field-pointer-induction-loop" and
            record["progress_address_instruction_ordinal"] !=
            record["induction_phi_instruction_ordinal"] and
            record["progress_address_instruction_ordinal"] <
            record["progress_load_instruction_ordinal"] and
            record["progress_load_offset_bytes"] > 0)
        load_integer_fields = (
            "progress_access_bytes", "progress_address_instruction_ordinal",
            "progress_load_instruction_ordinal", "progress_load_offset_bytes",
            "progress_object_span_bytes",
        )
        if (set(record) != POINTER_LOAD_TRAVERSAL_REQUIRED or
                any(type(record[field]) is not int
                    for field in load_integer_fields) or
                record["progress_load_instruction_ordinal"] <= 0 or
                record["progress_access_bytes"] != 8 or
                record["progress_load_offset_bytes"] < 0 or
                record["progress_object_span_bytes"] <
                record["progress_access_bytes"] or
                record["progress_load_offset_bytes"] >
                record["progress_object_span_bytes"] -
                record["progress_access_bytes"] or
                record["progress_kind"] != "pointer-load" or
                not (direct or bounded_field) or
                record["identity"] != expected_identity):
            fail("LLVM pointer-traversal sidecar is not admissible")
    return records


SCALAR_POINTER_OFFSET_REQUIRED = {
    "address_add_instruction_ordinal", "fail_closed_on_ambiguity",
    "function", "identity", "load_instruction_ordinal", "load_ordering",
    "load_use_count", "load_volatile", "pointer_base_global",
    "pointer_cast_instruction_ordinal", "pointer_operand_index",
    "projection_value", "relation_kind", "scalar_bits",
    "scalar_source_global", "transform",
}
MAX_SCALAR_POINTER_OFFSETS = 8192
SLAB_OFFSET_GUARD_REQUIRED = {
    "branch_instruction_ordinal", "bound_field",
    "fail_closed_on_ambiguity", "function", "identity", "maximum_offset",
    "offset_field", "relation_kind",
}
MAX_SLAB_OFFSET_GUARDS = 256


def validate_slab_offset_guards(records: Any) -> list[dict[str, Any]]:
    if (not isinstance(records, list) or
            len(records) > MAX_SLAB_OFFSET_GUARDS):
        fail("LLVM slab offset-guard sidecar is malformed")
    keys = []
    for record in records:
        if (not isinstance(record, dict) or
                set(record) != SLAB_OFFSET_GUARD_REQUIRED or
                not isinstance(record["function"], str) or
                not record["function"] or
                not isinstance(record["identity"], str) or
                not record["identity"] or
                type(record["branch_instruction_ordinal"]) is not int or
                record["branch_instruction_ordinal"] <= 0 or
                type(record["offset_field"]) is not int or
                record["offset_field"] < 0 or
                type(record["bound_field"]) is not int or
                record["bound_field"] < 0 or
                record["offset_field"] == record["bound_field"] or
                record["maximum_offset"] != 8192 or
                record["relation_kind"] != "slub-freepointer-offset-bound" or
                record["fail_closed_on_ambiguity"] is not True):
            fail("LLVM slab offset-guard sidecar is not admissible")
        expected_identity = (
            "llvm-slab-freepointer-offset-bound:" + record["function"] +
            f":{record['branch_instruction_ordinal']}")
        if record["identity"] != expected_identity:
            fail("LLVM slab offset-guard sidecar is not admissible")
        keys.append((record["function"], record["branch_instruction_ordinal"]))
    if (keys != sorted(keys) or len(set(keys)) != len(keys)):
        fail("LLVM slab offset-guard sidecar is not admissible")
    return records


def validate_scalar_pointer_offsets(records: Any) -> list[dict[str, Any]]:
    if (not isinstance(records, list) or
            len(records) > MAX_SCALAR_POINTER_OFFSETS or
            any(not isinstance(record, dict) or
                set(record) != SCALAR_POINTER_OFFSET_REQUIRED
                for record in records)):
        fail("LLVM scalar pointer-offset sidecar is incomplete")
    integer_fields = (
        "address_add_instruction_ordinal", "load_instruction_ordinal",
        "load_use_count", "pointer_cast_instruction_ordinal",
        "pointer_operand_index", "projection_value", "scalar_bits",
    )
    keys = []
    for record in records:
        if (not isinstance(record["function"], str) or
                not record["function"] or
                not isinstance(record["identity"], str) or
                not record["identity"] or
                not isinstance(record["scalar_source_global"], str) or
                not record["scalar_source_global"] or
                not isinstance(record["pointer_base_global"], str) or
                not record["pointer_base_global"] or
                any(type(record[field]) is not int
                    for field in integer_fields)):
            fail("LLVM scalar pointer-offset sidecar is not admissible")
        ordinals = (
            record["load_instruction_ordinal"],
            record["address_add_instruction_ordinal"],
            record["pointer_cast_instruction_ordinal"],
        )
        expected_identity = (
            "llvm-loaded-scalar-pointer-offset:" + record["function"] +
            f":{ordinals[0]}:{ordinals[1]}:{ordinals[2]}:" +
            record["scalar_source_global"] + "->" +
            record["pointer_base_global"])
        if (any(value <= 0 for value in ordinals) or
                ordinals != tuple(sorted(ordinals)) or
                len(set(ordinals)) != len(ordinals) or
                record["load_ordering"] != "not-atomic" or
                record["load_use_count"] != 1 or
                record["load_volatile"] is not False or
                record["pointer_operand_index"] not in (0, 1) or
                record["projection_value"] != 0 or
                record["relation_kind"] !=
                "loaded-scalar-pointer-offset" or
                record["scalar_bits"] != 64 or
                record["transform"] !=
                "authentication-only-no-ir-rewrite" or
                record["identity"] != expected_identity or
                record["fail_closed_on_ambiguity"] is not True):
            fail("LLVM scalar pointer-offset sidecar is not admissible")
        keys.append((record["function"], ordinals[0]))
    if (keys != sorted(keys) or len(set(keys)) != len(keys) or
            len({record["identity"] for record in records}) != len(records)):
        fail("LLVM scalar pointer-offset sidecar is not admissible")
    return records


NUMERIC_ITERATOR_LOWERING_REQUIRED = {
    "backedge_instruction_ordinal", "effect_order", "exit_edge_count",
    "fail_closed_on_ambiguity", "function", "header_instruction_ordinal",
    "minimum_progress", "pointer_transport", "relation_kind",
    "scalar_bits", "transform",
}


def validate_numeric_iterator_lowerings(records: Any) -> list[dict[str, Any]]:
    if (not isinstance(records, list) or len(records) > 8192 or
            any(not isinstance(record, dict) or
                set(record) != NUMERIC_ITERATOR_LOWERING_REQUIRED
                for record in records)):
        fail("LLVM numeric iterator sidecar is incomplete")
    keys = []
    for record in records:
        integer_fields = (
            "backedge_instruction_ordinal", "exit_edge_count",
            "header_instruction_ordinal", "minimum_progress", "scalar_bits")
        if (not isinstance(record["function"], str) or
                not record["function"] or
                any(type(record[field]) is not int or record[field] <= 0
                    for field in integer_fields) or
                record["header_instruction_ordinal"] ==
                    record["backedge_instruction_ordinal"] or
                record["scalar_bits"] not in {8, 16, 32, 64} or
                record["minimum_progress"] != 1 or
                record["effect_order"] != "source-cfg-preserved" or
                record["pointer_transport"] != "none-same-frame" or
                record["relation_kind"] !=
                    "upstream-numeric-iterator-countdown" or
                record["transform"] !=
                    "llvm-upstream-numeric-iterator" or
                record["fail_closed_on_ambiguity"] is not True):
            fail("LLVM numeric iterator sidecar is not admissible")
        keys.append((record["function"],
                     record["header_instruction_ordinal"],
                     record["backedge_instruction_ordinal"]))
    if keys != sorted(keys) or len(keys) != len(set(keys)):
        fail("LLVM numeric iterator sidecar identity is ambiguous")
    return records


def validate_numeric_iterator_kfuncs(
        records: Any, lowerings: Any) -> list[dict[str, Any]]:
    required = {
        "fail_closed_on_ambiguity", "identity", "kfunc_btf_id",
        "kfunc_call_count", "kfunc_symbol", "relation_kind",
        "relocation_symbol",
    }
    if (not isinstance(records, list) or
            bool(records) != bool(lowerings) or
            any(not isinstance(record, dict) or set(record) != required or
                record["fail_closed_on_ambiguity"] is not True or
                record["relation_kind"] !=
                    "upstream-numeric-iterator-kfunc" or
                record["kfunc_symbol"] != record["relocation_symbol"] or
                type(record["kfunc_btf_id"]) is not int or
                record["kfunc_btf_id"] <= 0 or
                type(record["kfunc_call_count"]) is not int or
                record["kfunc_call_count"] <= 0 or
                record["identity"] !=
                    "llvm-upstream-numeric-iterator-kfunc:" +
                    record["kfunc_symbol"] + ":" +
                    str(record["kfunc_btf_id"])
                for record in records) or
            (records and {record["kfunc_symbol"] for record in records} != {
                "bpf_iter_num_new", "bpf_iter_num_next",
                "bpf_iter_num_destroy"}) or
            len({record["identity"] for record in records}) != len(records)):
        fail("numeric iterator kfunc sidecar is not admissible")
    return records


def bind_numeric_iterator_kfunc_call(
        program: bytearray, place: int, record: Mapping[str, Any]) -> None:
    """Bind one authenticated iterator relocation as an upstream kfunc call."""
    if (place < 0 or place + 8 > len(program) or place & 7 or
            program[place] != BPF_CALL or
            program[place + 1] >> 4 != BPF_PSEUDO_CALL or
            program[place + 2:place + 4] != b"\0\0" or
            struct.unpack_from("<i", program, place + 4)[0] != -1 or
            record.get("relation_kind") !=
                "upstream-numeric-iterator-kfunc" or
            type(record.get("kfunc_btf_id")) is not int or
            not 0 < record["kfunc_btf_id"] <= 0xffffffff):
        fail("numeric iterator kfunc relocation is not canonical")
    program[place + 1] = BPF_PSEUDO_KFUNC_CALL << 4
    signed_btf_id = (record["kfunc_btf_id"]
                     if record["kfunc_btf_id"] < 1 << 31
                     else record["kfunc_btf_id"] - (1 << 32))
    struct.pack_into("<i", program, place + 4, signed_btf_id)


def load_pointer_provenance(
        path: Path, llvm_path: Path) -> dict[str, Any]:
    payload = json.loads(path.read_text())
    payload.setdefault("bounded_byte_scan_loops", [])
    payload.setdefault("bounded_koperation_word_scan_loops", [])
    payload.setdefault("koperation_pointer_arguments", [])
    payload.setdefault("continuation_boundaries", [])
    payload.setdefault("numeric_iterator_lowerings", [])
    payload.setdefault("numeric_iterator_kfuncs", [])
    payload.setdefault("arena_pointer_arguments", [])
    if (set(payload) - {
            "runtime_object_roots", "percpu_pointer_roots",
            "published_object_roots",
            "guarded_pointer_integer_conversions",
            "arena_owned_pointer_returns",
            "closed_world_dispatch",
            "typed_indirect_portals",
            "guarded_devirtualizations",
            "indirect_call_targets",
            "source_call_closure"}) != {
            "arena_member_pointers", "arena_pointer_identities", "artifact_kind",
            "arena_pointer_arguments",
            "bounded_byte_scan_loops", "bounded_koperation_word_scan_loops",
            "continuation_boundaries",
            "bounded_scalar_address_offsets",
            "call_depth_reductions", "constant_countdown_loops", "module",
            "numeric_iterator_kfuncs", "numeric_iterator_lowerings",
            "exact_aligned_copies", "typed_aggregate_copies",
            "typed_aggregate_call_outputs",
            "koperation_induction_loops",
            "koperation_pointer_arguments",
            "masked_pointer_indices",
            "mutable_propagations", "pointer_links", "progress_induction",
            "pointer_traversal_loops", "quiescent_retry_chunks",
            "read_consistency_retry_loops",
            "scalar_pointer_offsets",
            "slab_offset_guards",
            "read_only_pointer_returns", "records",
            "stack_local_copies", "stack_local_fills",
            "stack_local_initializers", "terminal_effect_calls",
            "terminal_sink_loops"}:
        fail("pointer provenance sidecar schema changed")
    if payload["artifact_kind"] not in {
            "ebpfos-llvm-pointer-provenance-v41",
            "ebpfos-llvm-pointer-provenance-v42"}:
        fail("pointer provenance sidecar kind changed")
    if not isinstance(payload["module"], str):
        fail("pointer provenance module identity is invalid")
    if not isinstance(payload["records"], list) or len(payload["records"]) != 2:
        fail("pointer provenance records are invalid")
    # One validator for one sidecar family; translate its error type so a
    # malformed relation fails the request cleanly.
    try:
        target_successor_image.validate_guarded_pointer_integer_conversions(
            payload.get("guarded_pointer_integer_conversions"))
    except target_successor_image.ImageError as error:
        fail(str(error))
    validate_bounded_scalar_address_offsets(
        payload["bounded_scalar_address_offsets"])
    validate_exact_aligned_copies(payload["exact_aligned_copies"])
    try:
        target_successor_image.validate_typed_aggregate_copies(
            payload["typed_aggregate_copies"],
            payload["exact_aligned_copies"])
        target_successor_image.validate_typed_aggregate_call_outputs(
            payload["typed_aggregate_call_outputs"])
    except target_successor_image.ImageError as error:
        fail(str(error))
    validate_terminal_effect_calls(payload["terminal_effect_calls"])
    validate_terminal_sink_loops(payload["terminal_sink_loops"])
    validate_read_consistency_retry_loops(
        payload["read_consistency_retry_loops"])
    validate_quiescent_retry_chunks(payload["quiescent_retry_chunks"])
    validate_bounded_byte_scan_loops(payload["bounded_byte_scan_loops"])
    validate_bounded_koperation_word_scan_loops(
        payload["bounded_koperation_word_scan_loops"])
    validate_continuation_boundaries(payload["continuation_boundaries"])
    validate_constant_countdown_loops(payload["constant_countdown_loops"])
    validate_numeric_iterator_lowerings(payload["numeric_iterator_lowerings"])
    validate_numeric_iterator_kfuncs(
        payload["numeric_iterator_kfuncs"],
        payload["numeric_iterator_lowerings"])
    validate_koperation_induction_loops(
        payload["koperation_induction_loops"])
    validate_koperation_pointer_arguments(
        payload["koperation_pointer_arguments"])
    validate_arena_pointer_arguments(payload["arena_pointer_arguments"])
    validate_masked_pointer_indices(payload["masked_pointer_indices"])
    validate_pointer_traversal_loops(payload["pointer_traversal_loops"])
    validate_scalar_pointer_offsets(payload["scalar_pointer_offsets"])
    validate_slab_offset_guards(payload["slab_offset_guards"])
    call_depth_required = {
        "call_depth_effect", "call_instruction_ordinal", "callee_function",
        "caller_function", "fail_closed_on_ambiguity", "identity",
        "inline_instruction_budget", "relation_kind", "side_effect",
        "source_instruction_count", "tracked_parameter_index", "transform",
    }
    call_depth_reductions = payload["call_depth_reductions"]
    if (not isinstance(call_depth_reductions, list) or
            not call_depth_reductions or
            any(not isinstance(record, dict) or
                set(record) != call_depth_required
                for record in call_depth_reductions)):
        fail("call-depth reduction schema changed")
    call_depth_keys = [
        (record["caller_function"], record["call_instruction_ordinal"],
         record["callee_function"])
        for record in call_depth_reductions]
    if (
            call_depth_keys != sorted(call_depth_keys) or
            len(set(call_depth_keys)) != len(call_depth_keys) or
            len({record["identity"] for record in call_depth_reductions}) !=
            len(call_depth_reductions) or
            any(not isinstance(record["identity"], str) or
                not record["identity"] or
                not isinstance(record["caller_function"], str) or
                not record["caller_function"] or
                not isinstance(record["callee_function"], str) or
                not record["callee_function"] or
                not isinstance(record["call_instruction_ordinal"], int) or
                record["call_instruction_ordinal"] <= 0 or
                not isinstance(record["tracked_parameter_index"], int) or
                record["tracked_parameter_index"] < 0 or
                record["inline_instruction_budget"] != 16 or
                not isinstance(record["source_instruction_count"], int) or
                not 0 < record["source_instruction_count"] <=
                record["inline_instruction_budget"] or
                record["relation_kind"] !=
                "identity-bound-read-only-pointer-projection" or
                record["side_effect"] != "read-only" or
                record["transform"] != "llvm-callsite-always-inline" or
                record["call_depth_effect"] !=
                "remove-one-source-call-frame" or
                record["fail_closed_on_ambiguity"] is not True
                for record in call_depth_reductions)):
        fail("call-depth reduction identity is invalid")
    read_only_return_required = {
        "call_instruction_ordinal", "callee_function", "caller_function",
        "fail_closed_on_ambiguity", "identity", "kfunc_btf_id",
        "kfunc_symbol", "load_use_count", "lowering_count_policy",
        "mutability", "null_comparison_count", "object_btf_id", "object_type",
        "ownership_proof", "relation_kind", "relocation_symbol",
        "representation", "source_call_count", "transform", "use_effect",
        "verifier_object_span",
    }
    read_only_pointer_returns = payload["read_only_pointer_returns"]
    if (not isinstance(read_only_pointer_returns, list) or
            not read_only_pointer_returns or
            any(not isinstance(record, dict) or
                set(record) != read_only_return_required
                for record in read_only_pointer_returns)):
        fail("read-only pointer-return schema changed")
    read_only_return_keys = [
        (record["caller_function"], record["call_instruction_ordinal"],
         record["callee_function"])
        for record in read_only_pointer_returns]
    if (
            read_only_return_keys != sorted(read_only_return_keys) or
            len(set(read_only_return_keys)) != len(read_only_return_keys) or
            len({record["identity"] for record in
                 read_only_pointer_returns}) !=
            len(read_only_pointer_returns) or
            len({record["relocation_symbol"] for record in
                 read_only_pointer_returns}) !=
            len(read_only_pointer_returns) or
            any(not isinstance(record["identity"], str) or
                not record["identity"] or
                not isinstance(record["caller_function"], str) or
                not record["caller_function"] or
                not isinstance(record["callee_function"], str) or
                not record["callee_function"] or
                not isinstance(record["call_instruction_ordinal"], int) or
                record["call_instruction_ordinal"] <= 0 or
                not isinstance(record["load_use_count"], int) or
                record["load_use_count"] <= 0 or
                not isinstance(record["null_comparison_count"], int) or
                record["null_comparison_count"] < 0 or
                record["kfunc_symbol"] != "bpf_rdonly_cast" or
                record["source_call_count"] != 1 or
                record["lowering_count_policy"] !=
                "canonical-bpf-relocation-closure" or
                not isinstance(record["kfunc_btf_id"], int) or
                record["kfunc_btf_id"] <= 0 or
                not isinstance(record["object_btf_id"], int) or
                record["object_btf_id"] <= 0 or
                not isinstance(record["object_type"], str) or
                not record["object_type"].startswith("struct.") or
                not isinstance(record["verifier_object_span"], int) or
                record["verifier_object_span"] < 8 or
                record["mutability"] != "read-only-kernel-btf" or
                record["ownership_proof"] !=
                "direct-call-return-with-unique-typed-load-use" or
                record["relation_kind"] !=
                "identity-bound-read-only-pointer-return" or
                not record["relocation_symbol"].startswith(
                    "__ebpfos_bpf_rdonly_cast_return_") or
                record["representation"] !=
                "btf-typed-read-only-return" or
                record["transform"] != "llvm-btf-readonly-cast" or
                record["use_effect"] != "load-only" or
                record["fail_closed_on_ambiguity"] is not True
                for record in read_only_pointer_returns)):
        fail("read-only pointer-return identity is invalid")
    stack_local_required = {
        "alloca_object_span", "call_instruction_ordinal", "callee_function",
        "caller_function", "fail_closed_on_ambiguity", "identity",
        "inline_instruction_budget", "koperation_call_count",
        "relation_kind", "self_reference_store_count",
        "source_instruction_count", "tracked_parameter_index", "transform",
        "write_effect",
    }
    stack_local_initializers = payload["stack_local_initializers"]
    if (not isinstance(stack_local_initializers, list) or
            not stack_local_initializers or
            any(not isinstance(record, dict) or
                set(record) != stack_local_required
                for record in stack_local_initializers)):
        fail("stack-local initializer schema changed")
    stack_local_keys = [
        (record["caller_function"], record["call_instruction_ordinal"],
         record["callee_function"])
        for record in stack_local_initializers]
    if (
            stack_local_keys != sorted(stack_local_keys) or
            len(set(stack_local_keys)) != len(stack_local_keys) or
            len({record["identity"] for record in stack_local_initializers}) !=
            len(stack_local_initializers) or
            any(not isinstance(record["identity"], str) or
                not record["identity"] or
                not isinstance(record["caller_function"], str) or
                not record["caller_function"] or
                not isinstance(record["callee_function"], str) or
                not record["callee_function"] or
                not isinstance(record["call_instruction_ordinal"], int) or
                record["call_instruction_ordinal"] <= 0 or
                not isinstance(record["alloca_object_span"], int) or
                not 8 <= record["alloca_object_span"] <= 512 or
                record["inline_instruction_budget"] != 32 or
                not isinstance(record["source_instruction_count"], int) or
                not 0 < record["source_instruction_count"] <=
                record["inline_instruction_budget"] or
                not isinstance(record["koperation_call_count"], int) or
                record["koperation_call_count"] < 0 or
                not isinstance(record["self_reference_store_count"], int) or
                record["self_reference_store_count"] <= 0 or
                record["tracked_parameter_index"] != 0 or
                record["relation_kind"] !=
                "stack-local-self-reference-initializer" or
                record["transform"] != "llvm-callsite-always-inline" or
                record["write_effect"] !=
                "caller-stack-local-initialization" or
                record["fail_closed_on_ambiguity"] is not True
                for record in stack_local_initializers)):
        fail("stack-local initializer identity is invalid")
    stack_local_fill_required = {
        "alloca_object_span", "call_instruction_ordinal", "callee_function",
        "caller_function", "emitted_stores_volatile",
        "fail_closed_on_ambiguity", "fill_value", "identity",
        "input_is_volatile", "relation_kind", "slice_alignment",
        "slice_length", "slice_offset", "store_count",
        "store_width_bytes", "transform", "write_effect",
    }
    stack_local_fills = payload["stack_local_fills"]
    if (not isinstance(stack_local_fills, list) or
            not stack_local_fills or
            any(not isinstance(record, dict) or
                set(record) != stack_local_fill_required
                for record in stack_local_fills)):
        fail("stack-local fill schema changed")
    stack_local_fill_keys = [
        (record["caller_function"], record["call_instruction_ordinal"],
         record["callee_function"])
        for record in stack_local_fills]
    if (
            stack_local_fill_keys != sorted(stack_local_fill_keys) or
            len(set(stack_local_fill_keys)) != len(stack_local_fill_keys) or
            len({record["identity"] for record in stack_local_fills}) !=
            len(stack_local_fills) or
            any(not isinstance(record["caller_function"], str) or
                not record["caller_function"] or
                record["callee_function"] !=
                "__ebpfos_component_llvm_memset_p0_i64" or
                not isinstance(record["call_instruction_ordinal"], int) or
                record["call_instruction_ordinal"] <= 0 or
                not isinstance(record["alloca_object_span"], int) or
                not 8 <= record["alloca_object_span"] <= 512 or
                not isinstance(record["slice_offset"], int) or
                record["slice_offset"] < 0 or
                not isinstance(record["slice_length"], int) or
                record["slice_length"] <= 0 or
                record["slice_offset"] + record["slice_length"] >
                record["alloca_object_span"] or
                (record["slice_offset"] == 0 and
                 record["slice_length"] == record["alloca_object_span"]) or
                not isinstance(record["fill_value"], int) or
                not 0 <= record["fill_value"] <= 255 or
                not isinstance(record["slice_alignment"], int) or
                record["slice_alignment"] < 8 or
                record["slice_alignment"] &
                (record["slice_alignment"] - 1) != 0 or
                record["store_width_bytes"] != 8 or
                record["slice_length"] % record["store_width_bytes"] != 0 or
                record["store_count"] !=
                record["slice_length"] // record["store_width_bytes"] or
                record["input_is_volatile"] is not False or
                record["emitted_stores_volatile"] is not True or
                record["identity"] !=
                f"llvm-exact-stack-local-fill:"
                f"{record['caller_function']}:"
                f"{record['call_instruction_ordinal']}->"
                f"{record['callee_function']}:"
                f"{record['slice_offset']}:"
                f"{record['slice_length']}:{record['fill_value']}" or
                record["relation_kind"] !=
                "bounded-stack-local-subobject-fill" or
                record["transform"] != "llvm-exact-stack-fill-stores" or
                record["write_effect"] !=
                "caller-stack-local-subobject-fill" or
                record["fail_closed_on_ambiguity"] is not True
                for record in stack_local_fills)):
        fail("stack-local fill identity is invalid")
    stack_local_copy_required = {
        "alloca_object_span", "call_instruction_ordinal", "callee_function",
        "caller_function", "destination_alignment",
        "emitted_load_alignment", "emitted_loads_volatile",
        "emitted_store_alignment", "emitted_stores_volatile",
        "fail_closed_on_ambiguity", "identity", "input_is_volatile",
        "load_count", "load_width_bytes", "relation_kind", "slice_length",
        "slice_offset", "source_alignment", "store_count",
        "store_width_bytes", "transform", "write_effect",
    }
    stack_local_copies = payload["stack_local_copies"]
    if (not isinstance(stack_local_copies, list) or
            not stack_local_copies or
            any(not isinstance(record, dict) or
                set(record) != stack_local_copy_required
                for record in stack_local_copies)):
        fail("stack-local copy schema changed")
    if any(type(record[field]) is not int
                   for record in stack_local_copies
                   for field in ("call_instruction_ordinal", "alloca_object_span", "slice_offset",
                     "slice_length", "destination_alignment", "source_alignment",
                     "load_width_bytes", "store_width_bytes", "load_count", "store_count",
                     "emitted_load_alignment", "emitted_store_alignment")):
        fail("stack-local copy numeric field is invalid")
    stack_local_copy_keys = [
        (record["caller_function"], record["call_instruction_ordinal"],
         record["callee_function"])
        for record in stack_local_copies]
    if (
            stack_local_copy_keys != sorted(stack_local_copy_keys) or
            len(set(stack_local_copy_keys)) != len(stack_local_copy_keys) or
            len({record["identity"] for record in stack_local_copies}) !=
            len(stack_local_copies) or
            any(not isinstance(record["caller_function"], str) or
                not record["caller_function"] or
                record["callee_function"] !=
                "__ebpfos_component_llvm_memcpy_p0_p0_i64" or
                not isinstance(record["call_instruction_ordinal"], int) or
                record["call_instruction_ordinal"] <= 0 or
                not isinstance(record["alloca_object_span"], int) or
                not 8 <= record["alloca_object_span"] <= 512 or
                not isinstance(record["slice_offset"], int) or
                record["slice_offset"] < 0 or
                not isinstance(record["slice_length"], int) or
                record["slice_length"] <= 0 or
                record["slice_offset"] + record["slice_length"] >
                record["alloca_object_span"] or
                not isinstance(record["destination_alignment"], int) or
                record["destination_alignment"] < 8 or
                record["destination_alignment"] &
                (record["destination_alignment"] - 1) != 0 or
                not isinstance(record["source_alignment"], int) or
                record["source_alignment"] < 8 or
                record["source_alignment"] &
                (record["source_alignment"] - 1) != 0 or
                record["load_width_bytes"] != width or
                record["store_width_bytes"] != width or
                record["emitted_load_alignment"] != width or
                record["emitted_store_alignment"] != width or
                record["slice_length"] % 8 != 0 or
                record["load_count"] != count or
                record["store_count"] != count or
                record["input_is_volatile"] is not False or
                record["emitted_loads_volatile"] is not volatile or
                record["emitted_stores_volatile"] is not volatile or
                record["identity"] !=
                f"llvm-exact-aligned-stack-local-copy:"
                f"{record['caller_function']}:"
                f"{record['call_instruction_ordinal']}->"
                f"{record['callee_function']}:"
                f"{record['alloca_object_span']}:"
                f"{record['slice_offset']}:"
                f"{record['slice_length']}:"
                f"{record['destination_alignment']}:"
                f"{record['source_alignment']}:{width}:"
                f"{record['load_count']}:{record['store_count']}" or
                record["relation_kind"] !=
                "bounded-stack-local-subobject-copy" or
                record["transform"] not in (
                    "llvm-exact-stack-copy-load-stores",
                    "llvm-stack-local-copy-intrinsic") or
                record["write_effect"] !=
                "caller-stack-local-subobject-copy" or
                record["fail_closed_on_ambiguity"] is not True
                for record in stack_local_copies
                for intrinsic in (record["transform"] ==
                                  "llvm-stack-local-copy-intrinsic",)
                for width, count, volatile in (
                    (0, 0, False) if intrinsic else
                    (8, record["slice_length"] // 8, True),))):
        fail("stack-local copy identity is invalid")
    arena_identity_required = {
        "arena_root_symbol", "call_instruction_ordinal", "callee_function",
        "caller_function",
        "canonical_address", "fail_closed_on_ambiguity", "identity",
        "identity_consumer_instruction_count", "lowering_count_policy",
        "mutability", "object_type", "ownership_proof",
        "pointer_integer_use", "relation_kind", "relocation_symbol",
        "representation", "runtime_arena_bytes", "runtime_virtual_base",
        "source_functions", "source_parameter_index", "transform",
    }
    arena_pointer_identities = payload["arena_pointer_identities"]
    arena_identity_keys = [
        (record.get("caller_function"),
         record.get("call_instruction_ordinal"),
         record.get("callee_function"))
        for record in arena_pointer_identities
    ] if isinstance(arena_pointer_identities, list) else []
    if (
            not isinstance(arena_pointer_identities, list) or
            not arena_pointer_identities or
            any(not isinstance(record, dict) or
                set(record) != arena_identity_required
                for record in arena_pointer_identities) or
            arena_identity_keys != sorted(arena_identity_keys) or
            len(set(arena_identity_keys)) != len(arena_identity_keys) or
            len({record["identity"] for record in arena_pointer_identities}) !=
            len(arena_pointer_identities) or
            len({record["arena_root_symbol"]
                 for record in arena_pointer_identities}) !=
            len(arena_pointer_identities) or
            any(
                not isinstance(record["identity"], str) or
                not record["identity"] or
                not isinstance(record["caller_function"], str) or
                not record["caller_function"] or
                not isinstance(record["callee_function"], str) or
                not record["callee_function"] or
                not isinstance(record["call_instruction_ordinal"], int) or
                record["call_instruction_ordinal"] <= 0 or
                not isinstance(
                    record["identity_consumer_instruction_count"], int) or
                not 0 < record["identity_consumer_instruction_count"] <= 12 or
                not isinstance(record["arena_root_symbol"], str) or
                not record["arena_root_symbol"].startswith(
                    "__ebpfos_successor_pointer_identity_arena_root_") or
                record["relocation_symbol"] !=
                record["arena_root_symbol"] or
                record["canonical_address"] !=
                "runtime-base-plus-map-value-offset" or
                record["lowering_count_policy"] !=
                "canonical-bpf-relocation-closure" or
                record["mutability"] !=
                "successor-owned-writable-arena" or
                not isinstance(record["object_type"], str) or
                not record["object_type"].startswith("struct.") or
                record["ownership_proof"] !=
                "source-mutable-object-propagation-call-chain" or
                record["pointer_integer_use"] !=
                "pure-returned-global-bucket-index" or
                record["relation_kind"] !=
                "source-arena-pointer-identity" or
                record["representation"] !=
                "canonical-successor-virtual-address" or
                not isinstance(record["runtime_arena_bytes"], int) or
                record["runtime_arena_bytes"] <= 0 or
                not isinstance(record["runtime_virtual_base"], int) or
                not isinstance(record["source_functions"], list) or
                not record["source_functions"] or
                len(set(record["source_functions"])) !=
                len(record["source_functions"]) or
                record["source_functions"][-1] !=
                record["caller_function"] or
                any(not isinstance(value, str) or not value
                    for value in record["source_functions"]) or
                not isinstance(record["source_parameter_index"], int) or
                record["source_parameter_index"] < 0 or
                record["transform"] !=
                "llvm-canonical-arena-address-token" or
                record["fail_closed_on_ambiguity"] is not True
                for record in arena_pointer_identities)):
        fail("arena pointer-identity relation is invalid")
    arena_member_required = {
        "arena_root_symbol", "fail_closed_on_ambiguity", "failure_effect",
        "function", "identity", "invalid_pointer_effect",
        "load_instruction_ordinal", "lowering_count_policy",
        "member_pointer_depth", "mutability",
        "object_type", "ownership_proof", "relation_kind",
        "relocation_symbol", "representation", "runtime_arena_bytes",
        "runtime_virtual_base", "source_functions", "source_object_type",
        "source_parameter_index", "source_relation_identity", "transform",
        "typed_gep_use_count", "use_effect", "verifier_object_span",
    }
    arena_member_pointers = payload["arena_member_pointers"]
    arena_member_keys = [
        (record.get("member_pointer_depth"), record.get("function"),
         record.get("load_instruction_ordinal"), record.get("object_type"))
        for record in arena_member_pointers
    ] if isinstance(arena_member_pointers, list) else []
    if (
            not isinstance(arena_member_pointers, list) or
            any(not isinstance(record, dict) or
                set(record) != arena_member_required
                for record in arena_member_pointers) or
            arena_member_keys != sorted(arena_member_keys) or
            len(set(arena_member_keys)) != len(arena_member_keys) or
            len({record["identity"] for record in arena_member_pointers}) !=
            len(arena_member_pointers) or
            len({record["arena_root_symbol"]
                 for record in arena_member_pointers}) !=
            len(arena_member_pointers) or
            any(
                not isinstance(record["identity"], str) or
                not record["identity"] or
                not isinstance(record["function"], str) or
                not record["function"] or
                not isinstance(record["load_instruction_ordinal"], int) or
                record["load_instruction_ordinal"] <= 0 or
                not isinstance(record["member_pointer_depth"], int) or
                not 1 <= record["member_pointer_depth"] <= 32 or
                not isinstance(record["arena_root_symbol"], str) or
                not record["arena_root_symbol"].startswith(
                    "__ebpfos_successor_member_pointer_arena_root_") or
                record["relocation_symbol"] !=
                record["arena_root_symbol"] or
                record["lowering_count_policy"] !=
                "canonical-bpf-relocation-closure" or
                record["mutability"] !=
                "successor-owned-writable-arena" or
                not isinstance(record["source_object_type"], str) or
                not record["source_object_type"].startswith("struct.") or
                not isinstance(record["object_type"], str) or
                not record["object_type"].startswith("struct.") or
                record["object_type"] == record["source_object_type"] or
                 record["ownership_proof"] !=
                     "source-mutable-object-call-chain-and-runtime-arena-bound" or
                record["relation_kind"] !=
                "source-arena-member-pointer" or
                record["representation"] !=
                "source-loaded-mutable-object" or
                 record["invalid_pointer_effect"] !=
                     "source-invariant-failure-effect" or
                not isinstance(record["failure_effect"], str) or
                 not record["failure_effect"].startswith(
                     "__ebpfos_koperation_") or
                not isinstance(record["runtime_arena_bytes"], int) or
                record["runtime_arena_bytes"] <= 0 or
                not isinstance(record["runtime_virtual_base"], int) or
                not isinstance(record["source_functions"], list) or
                not record["source_functions"] or
                len(set(record["source_functions"])) !=
                len(record["source_functions"]) or
                record["source_functions"][-1] != record["function"] or
                any(not isinstance(value, str) or not value
                    for value in record["source_functions"]) or
                not isinstance(record["source_parameter_index"], int) or
                record["source_parameter_index"] < 0 or
                not isinstance(record["source_relation_identity"], str) or
                not record["source_relation_identity"] or
                record["transform"] != "llvm-arena-member-pointer" or
                not isinstance(record["typed_gep_use_count"], int) or
                record["typed_gep_use_count"] <= 0 or
                record["use_effect"] != "typed-gep-only" or
                not isinstance(record["verifier_object_span"], int) or
                not 8 <= record["verifier_object_span"] <=
                record["runtime_arena_bytes"] or
                record["fail_closed_on_ambiguity"] is not True
                for record in arena_member_pointers)):
        fail("arena member-pointer relation is invalid")
    progress_required = {
        "allocator_cache_global", "arena_root_binding_count",
        "arena_root_symbol",
        "control_flow_identity", "fail_closed_on_ambiguity", "function",
        "identity", "load_instruction_ordinal", "lowered_instance_count",
        "maximum_progress_iterations", "mutability", "object_type",
        "ownership_proof", "pointer_control", "progress_bound",
        "progress_bound_transform", "progress_control_flow_branches",
        "progress_jump_sequence_budget", "relation_kind", "relocation_symbol",
        "representation",
        "root_comparison", "runtime_arena_bytes", "runtime_virtual_base",
        "termination_transform", "verifier_object_span",
    }
    progress_induction = payload["progress_induction"]
    if (not isinstance(progress_induction, dict) or
            set(progress_induction) != progress_required):
        fail("returned-pointer induction schema changed")
    pointer_link_required = {
        "arena_root_binding_count", "arena_root_symbol",
        "call_instruction_ordinal", "control_flow_identity",
        "fail_closed_on_ambiguity", "function", "identity",
        "invalid_pointer_effect", "load_instruction_ordinal",
        "lowered_instance_count", "mutability", "object_type",
        "ownership_proof", "relation_kind", "relocation_symbol",
        "representation", "runtime_arena_bytes", "runtime_virtual_base",
        "source_object_type", "verifier_object_span", "write_effect",
    }
    pointer_links = payload["pointer_links"]
    if (not isinstance(pointer_links, list) or len(pointer_links) != 1 or
            not isinstance(pointer_links[0], dict) or
            set(pointer_links[0]) != pointer_link_required):
        fail("source mutable pointer-link schema changed")
    mutable_propagation_required = {
        "arena_root_binding_count", "arena_root_symbol", "call_depth_effect",
        "consumer_functions", "consumer_inline_call_count",
        "consumer_inline_function", "consumer_inline_transform",
        "fail_closed_on_ambiguity", "function",
        "identity", "invalid_pointer_effect", "load_instruction_ordinal",
        "loop_control_flow_branches",
        "loop_progress_call_count", "loop_progress_functions",
        "loop_progress_transform", "loop_retry_bound",
        "loop_retry_bound_transform", "loop_retry_exhaustion",
        "maximum_loop_retries",
        "mutability", "object_type", "ownership_proof", "relation_kind",
        "relocation_symbol", "representation", "runtime_arena_bytes",
        "runtime_virtual_base", "retry_jump_sequence_budget",
        "source_object_type",
        "verifier_object_span", "write_effect",
    }
    mutable_propagations = payload["mutable_propagations"]
    if (not isinstance(mutable_propagations, list) or
            len(mutable_propagations) != 1 or
            not isinstance(mutable_propagations[0], dict) or
            set(mutable_propagations[0]) != mutable_propagation_required):
        fail("mutable object propagation schema changed")
    required = {
        "arena_root_symbol", "allocator_cache_global",
        "backedge_instruction_ordinal",
        "backedge_on_nonnull",
        "chain_bound", "chain_bound_transform",
        "canonical_access_offset", "comparison_instruction_ordinal",
        "comparison_predicate", "debug_column", "debug_line",
        "control_flow_identity", "progress_callers",
        "arena_root_binding_count", "lowered_instance_count",
        "progress_function_transform",
        "progress_function_call_count", "progress_inline_caller",
        "terminating_condition_progress_edge_count",
        "terminating_condition_argument", "terminating_condition_call_count",
        "terminating_condition_function", "terminating_condition_transform",
        "emitted_access_offset", "function",
        "identity", "initial_cast", "initial_load_instruction_ordinal",
        "instruction_ordinal", "kfunc_btf_id", "kfunc_call_count",
        "kfunc_symbol", "maximum_chain_iterations", "mutability",
        "object_btf_id", "object_type",
        "origin_kind", "ownership_proof",
        "progress_cast", "progress_load_instruction_ordinal",
        "progress_source_offset", "projection_offset", "relocation_symbol",
        "relation_kind", "representation", "runtime_arena_bytes",
        "runtime_virtual_base", "verifier_object_span", "write_effect",
    }
    for record in payload["records"]:
        if not isinstance(record, dict) or set(record) != required:
            fail("pointer provenance record schema changed")
        if not isinstance(record["function"], str) or not record["function"]:
            fail("pointer provenance function is invalid")
        if record["origin_kind"] != "phi":
            fail("pointer provenance origin is invalid")
        if (not isinstance(record["object_type"], str) or
                not record["object_type"].startswith("struct.")):
            fail("pointer provenance object identity is invalid")
        offsets = (
            record["canonical_access_offset"], record["projection_offset"])
        if any(not isinstance(value, int) for value in offsets):
            fail("pointer provenance displacement is invalid")
        if sum(offsets) != 0:
            fail("pointer provenance identity equation is invalid")
        if (record["relation_kind"] != "null-terminated-pointer-chain" or
                record["comparison_predicate"] != "eq-null" or
                record["backedge_on_nonnull"] is not True or
                record["chain_bound"] !=
                "successor-cache-and-upstream-jump-sequence-budget" or
                record["chain_bound_transform"] !=
                "llvm-loop-carried-ssa" or
                not isinstance(record["maximum_chain_iterations"], int) or
                record["maximum_chain_iterations"] <= 0 or
                record["emitted_access_offset"] != 0 or
                record["progress_source_offset"] !=
                record["projection_offset"] or
                record["representation"] not in
                {"embedded-node-to-object-base", "typed-object-chain"} or
                not isinstance(record["relocation_symbol"], str) or
                any(not isinstance(record[name], int) or record[name] <= 0
                    for name in ("kfunc_btf_id", "object_btf_id"))
):
            fail("pointer provenance progress relation is invalid")
        expected_control_identity = (
            f'{record["function"]}->['
            f'{",".join(record["progress_callers"])}]->'
            f'{record["terminating_condition_function"]}=>inline['
            f'{record["progress_inline_caller"]}]'
        )
        if (
            not isinstance(record["progress_callers"], list)
            or not record["progress_callers"]
            or any(
                not isinstance(caller, str) or not caller
                for caller in record["progress_callers"])
            or record["progress_callers"] != sorted(set(record["progress_callers"]))
            or not isinstance(record["terminating_condition_function"], str)
            or not record["terminating_condition_function"]
            or not isinstance(record["terminating_condition_call_count"], int)
            or record["terminating_condition_call_count"]
            < len(record["progress_callers"])
            or record["terminating_condition_call_count"]
            > 2 * len(record["progress_callers"])
            or record["terminating_condition_progress_edge_count"]
            != len(record["progress_callers"])
            or record["terminating_condition_argument"] != "progress-result"
            or record["terminating_condition_transform"] != "llvm-always-inline"
            or record["control_flow_identity"] != expected_control_identity
            or record["progress_function_transform"] != "llvm-callsite-always-inline"
            or not isinstance(record["progress_inline_caller"], str)
            or record["progress_inline_caller"] not in record["progress_callers"]
            or not isinstance(record["progress_function_call_count"], int)
            or record["progress_function_call_count"] <= 0
            or record["lowered_instance_count"] != (1 if record["progress_function_call_count"] == 1 else 2)
        ):
            fail("pointer provenance control-flow identity is invalid")
        projected = record["representation"] == \
            "embedded-node-to-object-base"
        if (projected and
                (not isinstance(record["allocator_cache_global"], str) or
                 not record["allocator_cache_global"].startswith("__") or
                 record["projection_offset"] <= 0 or
                record["verifier_object_span"]
                != record["projection_offset"] + 8
                or
                 record["mutability"] != "read-only-kernel-btf" or
                 record["initial_cast"] != "bpf-rdonly-cast-btf" or
                 record["progress_cast"] != "bpf-rdonly-cast-btf" or
                 record["kfunc_symbol"] != "bpf_rdonly_cast" or
                 record["kfunc_call_count"] != 2 * record["lowered_instance_count"] or
                record["arena_root_binding_count"] != 0 or
                 not record["relocation_symbol"].startswith(
                     "__ebpfos_bpf_rdonly_cast_") or
                 record["arena_root_symbol"] is not None or
                 record["runtime_virtual_base"] is not None or
                 record["runtime_arena_bytes"] is not None or
                 record["write_effect"] != "read-only")):
            fail("projected pointer provenance identity is invalid")
        if (not projected and
                (record["allocator_cache_global"] is not None or
                 record["projection_offset"] != 0 or
                 record["mutability"] !=
                 "successor-owned-writable-arena" or
                 record["initial_cast"] != "successor-mutable-map-value" or
                 record["progress_cast"] != "successor-mutable-map-value" or
                 record["kfunc_symbol"] is not None or
                 record["kfunc_call_count"] != 0 or
                record["arena_root_binding_count"]
                != 2 * record["lowered_instance_count"] or
                 record["arena_root_symbol"] !=
                 "__ebpfos_successor_mutable_arena_root" or
                 record["relocation_symbol"] != record["arena_root_symbol"] or
                 not isinstance(record["runtime_virtual_base"], int) or
                 not isinstance(record["runtime_arena_bytes"], int) or
                 record["runtime_arena_bytes"] <= 0 or
                record["verifier_object_span"] < 8
                or record["verifier_object_span"]
                > record["runtime_arena_bytes"]
                or
                 record["ownership_proof"] !=
                 "unique-successor-stack-alloca-store" or
                 record["write_effect"] !=
                 "callee-mutates-embedded-object")):
            fail("direct pointer provenance identity is invalid")
    if ({record["representation"] for record in payload["records"]} !=
            {"embedded-node-to-object-base", "typed-object-chain"} or
            len({record["control_flow_identity"] for record in payload["records"]}) != 1 or
            len({record["identity"] for record in payload["records"]}) != 2 or
            len({record["object_btf_id"] for record in payload["records"]}) != 2 or
            len({record["kfunc_btf_id"] for record in payload["records"]}) != 1 or
            len({record["relocation_symbol"]
                 for record in payload["records"]}) != 2):
        fail("pointer provenance relation closure is invalid")
    mutable = next(
        record for record in payload["records"]
        if record["representation"] == "typed-object-chain")
    projected = next(
        record for record in payload["records"]
        if record["representation"] == "embedded-node-to-object-base")
    if (
            not isinstance(progress_induction["identity"], str) or
            not progress_induction["identity"] or
            progress_induction["identity"] in
            {record["identity"] for record in payload["records"]} or
            not isinstance(progress_induction["load_instruction_ordinal"], int) or
            progress_induction["load_instruction_ordinal"] <= 0 or
            progress_induction["function"] != mutable["function"] or
            progress_induction["control_flow_identity"] !=
            mutable["control_flow_identity"] or
            not isinstance(progress_induction["lowered_instance_count"], int) or
            progress_induction["lowered_instance_count"] <= 0 or
            progress_induction["lowered_instance_count"] !=
            mutable["lowered_instance_count"] or
            progress_induction["arena_root_binding_count"] !=
            progress_induction["lowered_instance_count"] or
            progress_induction["mutability"] !=
            "successor-owned-writable-arena" or
            progress_induction["object_type"] != projected["object_type"] or
            progress_induction["allocator_cache_global"] !=
            projected["allocator_cache_global"] or
            progress_induction["ownership_proof"] !=
            "source-member-load-with-successor-arena-bound" or
            progress_induction["pointer_control"] !=
            "progress-pointer-source-condition-and-arena-bound" or
            progress_induction["progress_bound"] !=
            "successor-cache-and-upstream-jump-sequence-budget" or
            progress_induction["progress_bound_transform"] !=
            "llvm-loop-carried-ssa" or
            not isinstance(
                progress_induction["progress_control_flow_branches"], int) or
            progress_induction["progress_control_flow_branches"] <= 0 or
            progress_induction["progress_jump_sequence_budget"] != 4096 or
            progress_induction["relation_kind"] !=
            "returned-progress-induction" or
            progress_induction["representation"] !=
            "source-loaded-mutable-object" or
            progress_induction["root_comparison"] != "eq-current-object" or
            progress_induction["termination_transform"] !=
            "llvm-visible-source-condition-pointer-and-ssa-arena-bound" or
            progress_induction["fail_closed_on_ambiguity"] is not True or
            not isinstance(progress_induction["verifier_object_span"], int) or
            not 8 <= progress_induction["verifier_object_span"] <=
            mutable["runtime_arena_bytes"] or
            progress_induction["maximum_progress_iterations"] !=
            min(256, 4096 // progress_induction[
                "progress_control_flow_branches"]) or
            progress_induction["runtime_virtual_base"] !=
            mutable["runtime_virtual_base"] or
            progress_induction["runtime_arena_bytes"] !=
            mutable["runtime_arena_bytes"] or
            not isinstance(progress_induction["arena_root_symbol"], str) or
            not progress_induction["arena_root_symbol"] or
            progress_induction["relocation_symbol"] !=
            progress_induction["arena_root_symbol"] or
            progress_induction["arena_root_symbol"] ==
            mutable["arena_root_symbol"] or
            len({record["relocation_symbol"] for record in payload["records"]} |
                {progress_induction["relocation_symbol"]}) != 3):
        fail("returned-pointer induction identity is invalid")
    expected_chain_iterations = max(
        1, progress_induction["progress_jump_sequence_budget"] //
        (progress_induction["progress_control_flow_branches"] *
         progress_induction["maximum_progress_iterations"]))
    if any(record["maximum_chain_iterations"] != expected_chain_iterations
           for record in payload["records"]):
        fail("pointer-chain iteration bound is invalid")
    pointer_link = pointer_links[0]
    if (
            not isinstance(pointer_link["identity"], str) or
            not pointer_link["identity"] or
            pointer_link["identity"] in
            ({record["identity"] for record in payload["records"]} |
             {progress_induction["identity"]}) or
            not isinstance(pointer_link["load_instruction_ordinal"], int) or
            not isinstance(pointer_link["call_instruction_ordinal"], int) or
            pointer_link["load_instruction_ordinal"] <= 0 or
            pointer_link["call_instruction_ordinal"] <=
            pointer_link["load_instruction_ordinal"] or
            pointer_link["function"] != mutable["function"] or
            pointer_link["control_flow_identity"] !=
            mutable["control_flow_identity"] or
            not isinstance(pointer_link["lowered_instance_count"], int) or
            pointer_link["lowered_instance_count"] <= 0 or
            pointer_link["lowered_instance_count"] !=
            mutable["lowered_instance_count"] or
            pointer_link["arena_root_binding_count"] !=
            pointer_link["lowered_instance_count"] or
            pointer_link["mutability"] !=
            "successor-owned-writable-arena" or
            pointer_link["source_object_type"] !=
            progress_induction["object_type"] or
            not isinstance(pointer_link["object_type"], str) or
            not pointer_link["object_type"].startswith("struct.") or
            pointer_link["object_type"] == pointer_link["source_object_type"] or
            pointer_link["ownership_proof"] !=
            "source-member-load-with-successor-arena-bound" or
            pointer_link["relation_kind"] != "source-mutable-object-link" or
            pointer_link["representation"] !=
            "source-loaded-mutable-object" or
            pointer_link["invalid_pointer_effect"] != "skip-source-effect" or
            pointer_link["write_effect"] !=
            "source-call-preserved-on-valid-object" or
            pointer_link["fail_closed_on_ambiguity"] is not True or
            not isinstance(pointer_link["verifier_object_span"], int) or
            not 8 <= pointer_link["verifier_object_span"] <=
            mutable["runtime_arena_bytes"] or
            pointer_link["runtime_virtual_base"] !=
            mutable["runtime_virtual_base"] or
            pointer_link["runtime_arena_bytes"] !=
            mutable["runtime_arena_bytes"] or
            not isinstance(pointer_link["arena_root_symbol"], str) or
            not pointer_link["arena_root_symbol"] or
            pointer_link["relocation_symbol"] !=
            pointer_link["arena_root_symbol"] or
            pointer_link["arena_root_symbol"] in {
                mutable["arena_root_symbol"],
                progress_induction["arena_root_symbol"]} or
            len({record["relocation_symbol"] for record in payload["records"]} |
                {progress_induction["relocation_symbol"],
                 pointer_link["relocation_symbol"]}) != 4):
        fail("source mutable pointer-link identity is invalid")
    mutable_propagation = mutable_propagations[0]
    if (
            not isinstance(mutable_propagation["identity"], str) or
            not mutable_propagation["identity"] or
            mutable_propagation["identity"] in
            ({record["identity"] for record in payload["records"]} |
             {progress_induction["identity"], pointer_link["identity"]} |
             {record["identity"] for record in arena_member_pointers}) or
            not isinstance(
                mutable_propagation["load_instruction_ordinal"], int) or
            mutable_propagation["load_instruction_ordinal"] <= 0 or
            not isinstance(mutable_propagation["function"], str) or
            not mutable_propagation["function"] or
            mutable_propagation["source_object_type"] !=
            progress_induction["object_type"] or
            not isinstance(mutable_propagation["object_type"], str) or
            not mutable_propagation["object_type"].startswith("struct.") or
            mutable_propagation["object_type"] ==
            mutable_propagation["source_object_type"] or
            not isinstance(mutable_propagation["consumer_functions"], list) or
            not mutable_propagation["consumer_functions"] or
            mutable_propagation["consumer_functions"] !=
            sorted(set(mutable_propagation["consumer_functions"])) or
            any(not isinstance(value, str) or not value
                for value in mutable_propagation["consumer_functions"]) or
            mutable_propagation["consumer_inline_call_count"] != 1 or
            mutable_propagation["consumer_inline_function"] not in
            mutable_propagation["consumer_functions"] or
            mutable_propagation["consumer_inline_transform"] !=
            "llvm-callsite-always-inline" or
            mutable_propagation["call_depth_effect"] !=
            "remove-one-propagation-consumer-frame" or
            not isinstance(
                mutable_propagation["loop_progress_functions"], list) or
            not mutable_propagation["loop_progress_functions"] or
            mutable_propagation["loop_progress_functions"] !=
            sorted(set(mutable_propagation["loop_progress_functions"])) or
            any(not isinstance(value, str) or not value
                for value in
                mutable_propagation["loop_progress_functions"]) or
            mutable_propagation["loop_progress_call_count"] !=
            len(mutable_propagation["loop_progress_functions"]) or
            mutable_propagation["loop_progress_transform"] !=
            "llvm-always-inline-state-transition" or
            not isinstance(
                mutable_propagation["loop_control_flow_branches"], int) or
            mutable_propagation["loop_control_flow_branches"] <= 0 or
            mutable_propagation["retry_jump_sequence_budget"] != 4096 or
            mutable_propagation["loop_control_flow_branches"] >
            mutable_propagation["retry_jump_sequence_budget"] or
            mutable_propagation["maximum_loop_retries"] !=
            min(256, mutable_propagation["retry_jump_sequence_budget"] //
                mutable_propagation["loop_control_flow_branches"]) or
            mutable_propagation["loop_retry_bound"] !=
            "source-state-transition-and-upstream-jump-sequence-budget" or
            mutable_propagation["loop_retry_bound_transform"] !=
            "llvm-loop-carried-ssa" or
            mutable_propagation["loop_retry_exhaustion"] !=
            "return-with-successor-owned-object-retained" or
            mutable_propagation["arena_root_binding_count"] != 1 or
            mutable_propagation["mutability"] !=
            "successor-owned-writable-arena" or
            mutable_propagation["ownership_proof"] !=
            "source-member-load-with-successor-arena-bound" or
            mutable_propagation["relation_kind"] !=
            "source-mutable-object-propagation" or
            mutable_propagation["representation"] !=
            "source-loaded-mutable-object" or
            mutable_propagation["invalid_pointer_effect"] !=
            "skip-source-function" or
            mutable_propagation["write_effect"] !=
            "source-function-preserved-on-valid-object" or
            mutable_propagation["fail_closed_on_ambiguity"] is not True or
            not isinstance(
                mutable_propagation["verifier_object_span"], int) or
            not 8 <= mutable_propagation["verifier_object_span"] <=
            mutable["runtime_arena_bytes"] or
            mutable_propagation["runtime_virtual_base"] !=
            mutable["runtime_virtual_base"] or
            mutable_propagation["runtime_arena_bytes"] !=
            mutable["runtime_arena_bytes"] or
            not isinstance(mutable_propagation["arena_root_symbol"], str) or
            not mutable_propagation["arena_root_symbol"] or
            mutable_propagation["relocation_symbol"] !=
            mutable_propagation["arena_root_symbol"] or
            mutable_propagation["arena_root_symbol"] in {
                mutable["arena_root_symbol"],
                progress_induction["arena_root_symbol"],
                pointer_link["arena_root_symbol"]} |
                {record["arena_root_symbol"]
                 for record in arena_member_pointers} or
            len({record["relocation_symbol"]
                 for record in payload["records"]} |
                {progress_induction["relocation_symbol"],
                 pointer_link["relocation_symbol"],
                 mutable_propagation["relocation_symbol"]} |
                {record["relocation_symbol"]
                 for record in arena_pointer_identities} |
                {record["relocation_symbol"]
                 for record in arena_member_pointers}) !=
            5 + len(arena_pointer_identities) +
            len(arena_member_pointers) or
            any(record["object_type"] !=
                    mutable_propagation["object_type"] or
                record["runtime_virtual_base"] !=
                    mutable_propagation["runtime_virtual_base"] or
                record["runtime_arena_bytes"] !=
                    mutable_propagation["runtime_arena_bytes"]
                for record in arena_pointer_identities) or
            any(record["runtime_virtual_base"] !=
                    mutable_propagation["runtime_virtual_base"] or
                record["runtime_arena_bytes"] !=
                    mutable_propagation["runtime_arena_bytes"]
                for record in arena_member_pointers)):
        fail("mutable object propagation identity is invalid")
    arena_member_lineage = {}
    for record in arena_member_pointers:
        if record["member_pointer_depth"] == 1:
            if (record["source_relation_identity"] !=
                    mutable_propagation["identity"] or
                record["source_object_type"] !=
                    mutable_propagation["object_type"] or
                record["source_functions"][0] not in
                    mutable_propagation["consumer_functions"]):
                fail("arena member-pointer root lineage is invalid")
        else:
            parent = arena_member_lineage.get(
                record["source_relation_identity"])
            if (not isinstance(parent, dict) or
                    record["member_pointer_depth"] !=
                    parent["member_pointer_depth"] + 1 or
                    record["source_object_type"] != parent["object_type"] or
                    record["function"] != parent["function"] or
                    record["source_functions"] !=
                    parent["source_functions"] or
                    record["source_parameter_index"] !=
                    parent["source_parameter_index"] or
                    record["failure_effect"] != parent["failure_effect"]):
                fail("arena member-pointer parent lineage is invalid")
        arena_member_lineage[record["identity"]] = record
    if len(arena_member_lineage) != len(arena_member_pointers):
        fail("arena member-pointer lineage is ambiguous")
    payload["sidecar_sha256"] = (
        "sha256:" + hashlib.sha256(path.read_bytes()).hexdigest())
    payload["llvm_sha256"] = (
        "sha256:" + hashlib.sha256(llvm_path.read_bytes()).hexdigest())
    payload["published_readonly_casts"] = published_roots.cast_records(payload.get("published_object_roots", []))
    payload["mutable_root_relations"] = [
        mutable, progress_induction, pointer_link, mutable_propagation,
        *arena_pointer_identities, *arena_member_pointers,
        *payload.get("runtime_object_roots", []),
        *payload.get("percpu_pointer_roots", []),
        *payload.get("published_object_roots", [])]
    try:
        percpu_pointer_roots.validate(payload.get("percpu_pointer_roots", []))
    except ValueError as error:
        fail(str(error))
    return payload

# The canonical immutable-sentinel table lookup is a bounded walk over
# ``max_entries`` 16-byte records whose final record key is the NULL
# terminator.  The canonical body tests each loaded key for zero and loops
# until it finds one, which the verifier cannot bound: it proves every
# non-NULL key unequal to zero and unrolls the loop to the end of the map
# value, rejecting the read past the arena with "invalid access to map value".
# ``immutable_sentinel_loop_bound`` rewrites the body to count the walk down
# from a constant instead, so exactly ``max_entries - 1`` keys are read and
# the terminator slot is never loaded.  It returns the rewritten body and the
# slots it changed, or ``None`` when ``body`` is not the canonical 16-insn
# body.  The rewrite is semantic, not admission-only: the specialized bytes
# are the bytes the guest executes.
SENTINEL_LOOP_BODY_INSN = 16
SENTINEL_LOOP_SPECIALIZED_SLOTS = (4, 7, 10, 11, 12)
SENTINEL_LOOP_SIGNATURE = (
    (BPF_MOV32_REG, 6 | 3 << 4, 0, 0),
    (BPF_MOV64_REG, 8 | 2 << 4, 0, 0),
    (BPF_MOV64_REG, 7 | 1 << 4, 0, 0),
    (BPF_LDX_DW, 2 | 7 << 4, 0, 0),
    (BPF_JEQ_IMM, 2, 9, 0),
    (BPF_MOV64_REG, 1 | 8 << 4, 0, 0),
    None,
    (BPF_JMP32_JEQ, 0, 4, 0),
    (BPF_LDX_DW, 2 | 7 << 4, 16, 0),
    (BPF_ADD64_IMM, 7, 0, 16),
    (BPF_JEQ_IMM, 2, 3, 0),
    (BPF_JA, 0, -7, 0),
    (BPF_JEQ_IMM, 7, 1, 0),
    (BPF_LDX_W, 6 | 7 << 4, 8, 0),
    (BPF_MOV32_REG, 0 | 6 << 4, 0, 0),
    (BPF_EXIT, 0, 0, 0),
)


def immutable_sentinel_loop_bound(body: bytes, max_entries: int) -> (
        tuple[bytes, tuple[int, ...]] | None):
    """Rewrite the canonical immutable-sentinel table walk to a counted walk.

    The two call sites bind the immutable resource through r1 (the slot-2 map
    value), the name pointer through r2 and the miss value through the third
    argument, which reaches the body as ``w6``.  The body's call target is the
    name comparison, whose 32-bit result selects the record's value at
    ``[13]``; the canonical body returns the keyed value on a hit and the
    miss value when it reaches the terminator.  The counted form keeps that
    contract and makes the walk provably finite:

    ``[4]``  ``r9 = max_entries - 1``  the number of keys still to compare
    ``[7]``  a hit jumps straight to ``[13]`` (``7 + 1 + 5``)
    ``[10]`` ``r9 -= 1``
    ``[11]`` ``if r9 != 0 goto [5]`` (``11 + 1 - 7``)
    ``[12]`` ``goto [14]``  exhausted: return the miss value

    Every read is then inside the map value: the five records of a six-entry
    table are read at ``[3]`` and ``[8]``, and the terminator at offset 4096
    is never loaded.  The countdown lives in ``r9`` because ``r6``-``r9``
    survive the ``BPF_CALL`` (the callee-saved set) and because the verifier
    rejects a pointer-versus-immediate comparison, so the bound cannot live on
    ``r7``.  The table must have no interior NULL key, otherwise the canonical
    walk would stop early while the counted walk continues; the caller
    enforces that on the runtime image.
    """
    if len(body) != SENTINEL_LOOP_BODY_INSN * 8:
        return None
    instructions = [struct.unpack_from("<BBhi", body, index * 8)
                    for index in range(SENTINEL_LOOP_BODY_INSN)]
    for index, expected in enumerate(SENTINEL_LOOP_SIGNATURE):
        actual = instructions[index]
        if expected is None:
            if actual[0] != BPF_CALL or actual[1] >> 4 != BPF_PSEUDO_CALL:
                return None
        elif actual != expected:
            return None
    if max_entries < 2:
        return None
    bound = max_entries - 1
    if bound > 0x7fffffff:
        fail("immutable sentinel table bound does not fit BPF immediate")
    specialized = bytearray(body)
    for slot, instruction in (
            (4, (BPF_MOV64_IMM, 9, 0, bound)),
            (7, (BPF_JMP32_JEQ, 0, 5, 0)),
            (10, (BPF_ADD64_IMM, 9, 0, -1)),
            (11, (BPF_JNE_IMM, 9, -7, 0)),
            (12, (BPF_JA, 0, 1, 0))):
        struct.pack_into("<BBhi", specialized, slot * 8, *instruction)
    return bytes(specialized), SENTINEL_LOOP_SPECIALIZED_SLOTS


def pack_program(code: bytes, symbols: Sequence[Mapping[str, Any]],
                 relocations: Sequence[Mapping[str, Any]],
                 portals: Sequence[Mapping[str, Any]],
                 provider_semantics: Mapping[str, Mapping[str, Any]],
                 pointer_load_providers: Mapping[str, Mapping[str, Any]],
                 sections: Sequence[Mapping[str, Any]],
                 linker_instances: Sequence[Mapping[str, Any]],
                 runtime_symbols: Sequence[Mapping[str, Any]],
                 applied_relocations: Sequence[Mapping[str, Any]],
                 runtime_layout: Sequence[Mapping[str, Any]],
                 runtime_image: bytes, runtime_virtual_base: int,
                 runtime_arena_bytes: int,
                 pointer_symbol_ids: set[str],
                 pointer_function_names: set[str],
                 llvm_return_profiles: Mapping[str, Mapping[str, Any]],
                 ptrtoint_function_names: set[str],
                 llvm_call_map: Mapping[str, AbstractSet[str]],
                 pointer_integer_relations: Sequence[Mapping[str, Any]],
                 nonnull_select_pointer_calls: Sequence[Mapping[str, Any]],
                 pointer_provenance: Mapping[str, Any], cpu: int,
                 percpu_delta: int, root: str,
                 runtime_constant_relations: Sequence[Mapping[str, Any]] = (),
                 bounded_memset_kfunc_btf_id: int = 0,
                 compiler_barrier_kfunc_btf_id: int = 0,
                 llvm_abi_profiles: Mapping[str, Mapping[str, Any]] | None = None,
                 llvm_external_function_declarations:
                     AbstractSet[str] = frozenset(),
                 independent_unit_requested: bool = False
                 ) -> tuple[
                     bytes, dict[str, Any]]:
    llvm_abi_profiles = llvm_abi_profiles or {}
    functions, by_identity = canonical_functions(symbols)
    starts = [value["arena_offset"] for value in functions]
    raw_symbols = {value["id"]: value for value in symbols
                   if isinstance(value.get("id"), str)}

    def call_provider(relocation: Mapping[str, Any]) -> Mapping[str, Any] | None:
        provider = by_identity.get(relocation.get("provider_id"))
        if provider is not None:
            return provider
        section = raw_symbols.get(relocation.get("provider_id"))
        place = relocation.get("target_arena_offset")
        if (relocation.get("relocation") != "R_BPF_64_32" or
                section is None or section.get("arena") != "successor-code" or
                section.get("symbol_type") != 3 or not isinstance(place, int) or
                place < 0 or place + 8 > len(code)):
            return None
        addend = struct.unpack_from("<i", code, place + 4)[0]
        # LLVM encodes an STT_SECTION call as target / 8 - 1.  The
        # instruction-after-call bias applies even though this addend is
        # section-relative, not relative to the call site.  Omitting it
        # silently selects the preceding function's final instruction.
        target = section["arena_offset"] + (addend + 1) * 8
        provider = containing_function(functions, starts, target)
        if (provider is None or provider["arena_offset"] != target or
                provider.get("section_id") != section.get("section_id")):
            fail("canonical BPF section call lacks an exact function entry")
        return provider

    owner_relocations: dict[str, list[dict[str, Any]]] = collections.defaultdict(list)
    edges: dict[str, set[str]] = collections.defaultdict(set)
    direct_sites: dict[str, dict[int, Mapping[str, Any]]] = \
        collections.defaultdict(dict)
    call_relocation_places = {
        value.get("target_arena_offset") for value in relocations
        if value.get("target_arena") == "successor-code" and
        value.get("relocation") == "R_BPF_64_32"}
    linked_calls: dict[str, dict[int, Mapping[str, Any]]] = \
        collections.defaultdict(dict)
    for owner in functions:
        for place in range(owner["arena_offset"],
                           owner["arena_offset"] + owner["bytes"], 8):
            if (place in call_relocation_places or code[place] != BPF_CALL or
                    code[place + 1] >> 4 != BPF_PSEUDO_CALL):
                continue
            immediate = struct.unpack_from("<i", code, place + 4)[0]
            target_place = place + 8 + immediate * 8
            provider = containing_function(functions, starts, target_place)
            if provider is None or provider["arena_offset"] != target_place:
                fail("linked canonical BPF call lacks a function entry")
            linked_calls[owner["id"]][place] = provider
            direct_sites[owner["id"]][place] = provider
            edges[owner["id"]].add(provider["id"])
    for relocation in relocations:
        if relocation.get("target_arena") != "successor-code":
            continue
        place = relocation.get("target_arena_offset")
        if not isinstance(place, int):
            fail("successor-code relocation lacks an integer place")
        owner = containing_function(functions, starts, place)
        if owner is None:
            continue
        owner_relocations[owner["id"]].append(dict(relocation))
        provider = call_provider(relocation)
        if relocation.get("relocation") == "R_BPF_64_32" and provider:
            if place in direct_sites[owner["id"]]:
                fail("canonical BPF call site has duplicate providers")
            direct_sites[owner["id"]][place] = provider
            edges[owner["id"]].add(provider["id"])

    entry = root_function(functions, root)
    reached = {entry["id"]}
    frontier = [entry["id"]]
    while frontier:
        identity = frontier.pop()
        for provider in sorted(edges[identity]):
            if provider not in reached:
                reached.add(provider)
                frontier.append(provider)
    selected = [entry] + [value for value in functions
                          if value["id"] in reached and value is not entry]
    scalar_abi_by_component: dict[str, Mapping[str, Any]] = {}
    for owner in selected:
        profiles = [llvm_abi_profiles[alias]
                    for alias in owner.get("aliases", [])
                    if alias in llvm_abi_profiles and
                    llvm_abi_profiles[alias]["global_scalar_abi_eligible"]]
        identities = {
            (profile["returns_void"], profile["return_bits"],
             tuple((argument["kind"], argument["bits"])
                   for argument in profile["arguments"]))
            for profile in profiles}
        if len(identities) == 1:
            scalar_abi_by_component[owner["id"]] = profiles[0]
    memset_components = [
        value for value in selected
        if MEMSET_COMPONENT in value.get("aliases", [])]
    if (not isinstance(bounded_memset_kfunc_btf_id, int) or
            isinstance(bounded_memset_kfunc_btf_id, bool) or
            not 0 <= bounded_memset_kfunc_btf_id <= 0xffffffff):
        fail("bounded memset KOperation BTF identity is invalid")
    memset_component = None
    bounded_memset_places: set[int] = set()
    if bounded_memset_kfunc_btf_id:
        if len(memset_components) != 1:
            fail("canonical bounded memset component is not unique")
        memset_component = memset_components[0]
        bounded_memset_places = {
            place for owner in selected
            for place, provider in direct_sites[owner["id"]].items()
            if provider["id"] == memset_component["id"]}
        if not bounded_memset_places:
            fail("canonical bounded memset has no reachable call sites")
    selected_by_id = {identity: value for value in selected
                      for identity in value["identities"]}
    portal_by_relocation: dict[str, Mapping[str, Any]] = {}
    for portal in portals:
        for identity in portal.get("relocation_ids", []):
            if identity in portal_by_relocation:
                fail("one relocation is bound to multiple portals")
            portal_by_relocation[identity] = portal
    terminal_effect_candidates: dict[str, dict[str, Any]] = {}
    for relation in pointer_provenance["terminal_effect_calls"]:
        owners = [
            owner for owner in functions
            if relation["caller_function"] in owner.get("aliases", [])]
        if len(owners) != 1:
            fail("LLVM terminal-effect sidecar does not bind one component")
        owner = owners[0]
        if owner["id"] in terminal_effect_candidates:
            fail("LLVM terminal-effect component is duplicated")
        terminal_effect_candidates[owner["id"]] = \
            llvm_terminal_effect_koperation_pair(
                code, owner, owner_relocations[owner["id"]],
                portal_by_relocation, provider_semantics, relation)
    selected_terminal_effects = {
        identity: candidate
        for identity, candidate in terminal_effect_candidates.items()
        if identity in reached}
    selected_terminal_sinks: dict[str, list[Mapping[str, Any]]] = \
        collections.defaultdict(list)
    for relation in pointer_provenance["terminal_sink_loops"]:
        owners = [
            owner for owner in selected
            if relation["function"] in owner.get("aliases", [])]
        if not owners:
            continue
        if len(owners) != 1:
            fail("LLVM terminal sink sidecar does not bind one component")
        selected_terminal_sinks[owners[0]["id"]].append(relation)
    for relations in selected_terminal_sinks.values():
        relations.sort(
            key=lambda value: value["backedge_instruction_ordinal"])
        if len(relations) != 1:
            fail("LLVM terminal sink component is ambiguous")
    selected_read_consistency_retries: dict[
        str, list[Mapping[str, Any]]] = collections.defaultdict(list)
    for relation in pointer_provenance["read_consistency_retry_loops"]:
        owners = [
            owner for owner in selected
            if relation["function"] in owner.get("aliases", [])]
        if not owners:
            continue
        if len(owners) != 1:
            fail("LLVM read-consistency retry sidecar does not bind one component")
        selected_read_consistency_retries[owners[0]["id"]].append(relation)
    for relations in selected_read_consistency_retries.values():
        relations.sort(
            key=lambda value: value["backedge_instruction_ordinal"])
        if len(relations) != 1:
            fail("LLVM read-consistency retry component is ambiguous")
    if (len(selected_terminal_effects) +
            sum(len(relations)
                for relations in selected_terminal_sinks.values()) +
            sum(len(relations)
                for relations in
                selected_read_consistency_retries.values()) >
            MAX_TERMINAL_KOP_PAIRS):
        fail("selected terminal KOperation sequence closure is too large")
    if (set(selected_terminal_effects) & set(selected_terminal_sinks) or
            set(selected_terminal_effects) &
            set(selected_read_consistency_retries)):
        fail("terminal effect and sink relations overlap one component")
    terminal_effect_source_places = {
        candidate["relocation"]["target_arena_offset"]
        for candidate in selected_terminal_effects.values()}

    def pointer_return_provider(provider: Mapping[str, Any]) -> bool:
        return bool(set(provider.get("aliases", [])) & pointer_function_names)

    def strict_pointer_koperation_result(portal: Mapping[str, Any]) -> bool:
        semantics = provider_semantics.get(portal.get("provider_id"))
        identities = portal.get("descriptor_identities", [])
        signature = semantics.get("signature") if isinstance(
            semantics, Mapping) else None
        return bool(
            portal.get("provider_kind") == "verified-koperation-leaf" and
            portal.get("native_fallback") == 0 and
            isinstance(identities, list) and len(identities) == 1 and
            isinstance(identities[0], str) and identities[0] and
            isinstance(semantics, Mapping) and
            semantics.get("descriptor_identity") == identities[0] and
            semantics.get("abi") == "direct" and
            isinstance(signature, str) and
            re.fullmatch(r"ptr\([^()]*\)", signature))

    all_symbols = {value["id"]: value for value in symbols
                   if isinstance(value.get("id"), str)}
    symbols_by_name: dict[str, list[Mapping[str, Any]]] = \
        collections.defaultdict(list)
    for value in symbols:
        if isinstance(value.get("name"), str) and value["name"]:
            symbols_by_name[value["name"]].append(value)
    data_symbols_by_section: dict[str, list[Mapping[str, Any]]] = \
        collections.defaultdict(list)
    for value in symbols:
        if (value.get("arena") != "successor-code" and
                value.get("symbol_type") != 3 and
                isinstance(value.get("section_id"), str) and
                isinstance(value.get("section_offset"), int) and
                isinstance(value.get("bytes"), int) and value["bytes"] > 0):
            data_symbols_by_section[value["section_id"]].append(value)
    for values in data_symbols_by_section.values():
        values.sort(key=lambda value: (value["section_offset"],
                                       value["bytes"], value["id"]))
    linker_resolutions = {}
    for instance in linker_instances:
        resolution = instance.get("resolution")
        if (not isinstance(instance.get("provider_id"), str) or
                not isinstance(resolution, Mapping)):
            fail("generated linker provider instance is not canonical")
        if instance["provider_id"] in linker_resolutions:
            fail("generated linker provider identity is duplicated")
        linker_resolutions[instance["provider_id"]] = resolution
    section_layout = {}
    for extent in runtime_layout:
        identity = extent.get("load_section_id")
        if not isinstance(identity, str) or identity in section_layout:
            fail("runtime section layout identity is not unique")
        section_layout[identity] = extent
    runtime_image_bytes = len(runtime_image)
    runtime_bytes = runtime_arena_bytes
    if (runtime_image_bytes <= 0 or runtime_bytes < runtime_image_bytes or
            runtime_bytes > 0x7fffffff):
        fail("successor runtime layout does not fit one upstream map value")

    def symbol_runtime_offset(target: Mapping[str, Any], addend: int) -> int:
        extent = section_layout.get(target.get("section_id"))
        if extent is None:
            fail("canonical data symbol lacks runtime layout")
        value = extent["virtual_offset"] + target.get("section_offset", 0) + addend
        if value < 0 or value >= runtime_image_bytes:
            fail("canonical data symbol runtime relocation is out of bounds")
        return value

    def implicit_bpf_imm64(place: int) -> int:
        if (place < 0 or place + 16 > len(code) or
                code[place] != BPF_LDDW or code[place + 8] != 0):
            fail("implicit BPF 64-bit addend is not one LDDW")
        value = (struct.unpack_from("<I", code, place + 4)[0] |
                 struct.unpack_from("<I", code, place + 12)[0] << 32)
        return value - (1 << 64) if value >= 1 << 63 else value

    def resolve_data_target(target: Mapping[str, Any], addend: int) \
            -> tuple[Mapping[str, Any], int]:
        if target.get("symbol_type") != 3:
            return target, addend
        position = target.get("section_offset", 0) + addend
        matches = [value for value in data_symbols_by_section.get(
            target.get("section_id"), [])
                   if value["section_offset"] <= position <
                   value["section_offset"] + value["bytes"]]
        extents = {(value["section_offset"], value["bytes"])
                   for value in matches}
        if len(extents) != 1:
            return target, addend
        extent = next(iter(extents))
        resolved = min(
            (value for value in matches
             if (value["section_offset"], value["bytes"]) == extent),
            key=lambda value: (value.get("bind", 0) == 0,
                               value.get("name", ""), value["id"]))
        return resolved, position - resolved["section_offset"]

    def resolve_address_relocation(
            relocation: Mapping[str, Any]) -> tuple[
                Mapping[str, Any] | None, Mapping[str, Any] | None, int]:
        place = relocation.get("target_arena_offset")
        if relocation.get("addend_kind") == "implicit":
            if not isinstance(place, int):
                fail("canonical BPF address relocation lacks a place")
            addend = implicit_bpf_imm64(place)
        else:
            addend = relocation.get("addend")
            if not isinstance(addend, int) or isinstance(addend, bool):
                fail("canonical BPF address relocation addend is malformed")
        target = all_symbols.get(relocation.get("provider_id"))
        linker = linker_resolutions.get(relocation.get("provider_id"))
        if (target is None and linker is not None and
                linker.get("kind") == "successor-load-symbol-alias"):
            target = all_symbols.get(linker.get("target_symbol_id"))
            if target is None:
                fail("linker symbol alias lacks its canonical target")
        if target is None:
            matches = symbols_by_name.get(relocation.get("symbol"), [])
            unique = {(value.get("arena"), value.get("arena_offset"),
                       value.get("bytes")): value for value in matches}
            if len(unique) == 1:
                target = next(iter(unique.values()))
        if target is not None and target.get("arena") != "successor-code":
            target, addend = resolve_data_target(target, addend)
        return target, linker, addend

    def nonreturning_koperation(portal: Mapping[str, Any]) \
            -> Mapping[str, Any] | None:
        semantics = verified_void_sideeffect_koperation(
            portal, provider_semantics)
        if (semantics is None or
                semantics.get("template", "").strip() != "ud2"):
            return None
        return semantics

    def compiler_only_barrier(portal: Mapping[str, Any]) -> bool:
        semantics = provider_semantics.get(portal.get("provider_id"))
        return (portal.get("provider_kind") == "verified-koperation-leaf" and
                portal.get("native_fallback") == 0 and
                isinstance(semantics, Mapping) and
                portal.get("semantic_descriptor") == semantics and
                portal.get("descriptor_identities") ==
                [semantics.get("descriptor_identity")] and
                semantics.get("abi") == "direct" and
                semantics.get("signature") == "void()" and
                semantics.get("qualifiers") == "sideeffect" and
                semantics.get("template") == "" and
                semantics.get("arguments") == [] and
                semantics.get("constraints") in (
                    "~{memory},~{dirflag},~{fpsr},~{flags}",
                    "~{memory},~{cc},~{dirflag},~{fpsr},~{flags}"))

    def cfg_reachable_with_terminations(
            owner: Mapping[str, Any], terminations: set[int]) -> bool:
        start = owner["arena_offset"]
        body = bytearray(code[start:start + owner["bytes"]])
        if body[-8] not in (BPF_EXIT, BPF_JA, 0x06):
            body.extend(bytes([BPF_EXIT]) + bytes(7))
        count = len(body) // 8
        instruction_starts = set()
        index = 0
        while index < count:
            instruction_starts.add(index)
            if body[index * 8] == BPF_LDDW:
                if index + 1 >= count:
                    fail("canonical BPF LDDW escapes its component")
                index += 2
            else:
                index += 1
        reachable = set()
        pending = [0]
        while pending:
            index = pending.pop()
            if index in reachable or index == count:
                continue
            if index not in instruction_starts:
                fail("canonical BPF control flow targets a non-instruction")
            reachable.add(index)
            place = (start + index * 8
                     if index * 8 < owner["bytes"] else -1)
            opcode = body[index * 8]
            successors: list[int] = []
            if place in terminations or opcode == BPF_EXIT:
                pass
            elif opcode == BPF_LDDW:
                successors.append(index + 2)
            elif opcode in (BPF_CALL, 0x8d):
                successors.append(index + 1)
            elif opcode & 0x07 in (0x05, 0x06):
                offset = struct.unpack_from("<h", body, index * 8 + 2)[0]
                target = index + 1 + offset
                successors.append(target)
                if opcode & 0xf0:
                    successors.append(index + 1)
            else:
                successors.append(index + 1)
            for successor in successors:
                if not 0 <= successor <= count:
                    fail("canonical BPF control flow escapes its component")
                if successor not in reachable:
                    pending.append(successor)
        return reachable == instruction_starts

    termination_candidates: dict[str, list[int]] = \
        collections.defaultdict(list)
    for owner in selected:
        for relocation in owner_relocations[owner["id"]]:
            portal = portal_by_relocation.get(relocation.get("id"))
            if (relocation.get("relocation") == "R_BPF_64_32" and
                    portal is not None and
                    nonreturning_koperation(portal) is not None):
                termination_candidates[owner["id"]].append(
                    relocation["target_arena_offset"])
    verifier_termination_places: set[int] = set()
    for owner in selected:
        accepted: set[int] = set()
        for place in sorted(termination_candidates[owner["id"]]):
            candidate = accepted | {place}
            if cfg_reachable_with_terminations(owner, candidate):
                accepted = candidate
        verifier_termination_places.update(accepted)

    def koperation_result_can_be_pointer(portal: Mapping[str, Any]) -> bool:
        if portal.get("provider_kind") != "verified-koperation-leaf":
            return True
        semantics = provider_semantics.get(portal.get("provider_id"))
        identities = portal.get("descriptor_identities", [])
        if (not isinstance(semantics, Mapping) or
                semantics.get("descriptor_identity") not in identities):
            fail("KOperation portal lacks its verified semantic descriptor")
        signature = semantics.get("signature")
        if isinstance(signature, str) and "(" in signature:
            result = signature.split("(", 1)[0]
        elif (semantics.get("operation") == "read" and
              isinstance(semantics.get("value_type"), str)):
            result = semantics["value_type"]
        elif semantics.get("operation") == "write":
            result = "void"
        else:
            fail("KOperation portal signature is malformed")
        if result.startswith("branch:"):
            result = result.removeprefix("branch:")
        if result in {"ptr", "i64"}:
            return True
        if result == "void" or re.fullmatch(r"i(?:1|8|16|32)", result):
            return False
        structure = re.fullmatch(r"sret:\{ (?P<fields>[^{}]+) \}", result)
        if structure is not None:
            fields = {value.strip()
                      for value in structure.group("fields").split(",")}
            if not fields <= {"ptr", "i1", "i8", "i16", "i32", "i64"}:
                fail("KOperation portal has an unsupported aggregate result ABI")
            return bool(fields & {"ptr", "i64"})
        fail("KOperation portal has an unsupported result ABI")

    bodies: dict[str, bytes] = {}
    def register_result_is_dereferenced(
            owner: Mapping[str, Any], place: int, result_register: int,
            pointer_add_must: Mapping[int, int] | None = None) -> bool:
        return bpf_register_result_is_dereferenced(
            code, selected_by_id, direct_sites, owner, place,
            result_register, pointer_add_must, body_cache=bodies)
    # Keep the verifier-visible call chains within upstream MAX_CALL_FRAMES.
    # A canonical PSEUDO_CALL edge is retained while the deepest verifier
    # frame that can execute through it fits the frame budget, so the
    # verifier derives every callee's result range from the callee's actual
    # body.  Frames are accounted over every execution path: a retained
    # edge, a dropped pointer-result edge, and a dropped bounded-scalar
    # edge each push one verifier frame, while a dropped ordinary-scalar
    # edge degrades to a helper call that pushes none.  Call-graph
    # back-edges (intra-SCC) are never retained, and bounded-scalar length
    # sites keep their sidecar-proven stub.  Dropping an edge can only
    # lower the frames reachable below it, so this budget closure is
    # monotone and fails closed.
    max_frame = UPSTREAM_MAX_CALL_FRAMES - 1
    component_ids = sorted({value["id"] for value in selected})
    call_succ: dict[str, set[str]] = collections.defaultdict(set)
    call_pred: dict[str, set[str]] = collections.defaultdict(set)
    for owner in selected:
        for provider in direct_sites[owner["id"]].values():
            call_succ[owner["id"]].add(provider["id"])
            call_pred[provider["id"]].add(owner["id"])
    scan_state = {value: -1 for value in component_ids}
    finish_order: list[str] = []
    for start in component_ids:
        if scan_state[start] != -1:
            continue
        scan_state[start] = 0
        scan_stack = [(start, iter(sorted(call_succ.get(start, ()))))]
        while scan_stack:
            node, children = scan_stack[-1]
            descended = False
            for child in children:
                if scan_state[child] == -1:
                    scan_state[child] = 0
                    scan_stack.append(
                        (child, iter(sorted(call_succ.get(child, ())))))
                    descended = True
                    break
            if not descended:
                scan_stack.pop()
                scan_state[node] = 1
                finish_order.append(node)
    scc_id = {value: -1 for value in component_ids}
    scc_count = 0
    for start in reversed(finish_order):
        if scc_id[start] != -1:
            continue
        scc_id[start] = scc_count
        scc_stack = [iter(sorted(call_pred.get(start, ())))]
        while scc_stack:
            descended = False
            for child in scc_stack[-1]:
                if scc_id[child] == -1:
                    scc_id[child] = scc_count
                    scc_stack.append(iter(sorted(call_pred.get(child, ()))))
                    descended = True
                    break
            if not descended:
                scc_stack.pop()
        scc_count += 1
    owners_by_call_alias: dict[str, list[Mapping[str, Any]]] = \
        collections.defaultdict(list)
    for owner in selected:
        for alias in owner.get("aliases", []):
            owners_by_call_alias[alias].append(owner)
    bounded_length_places: set[int] = set()
    for relation in pointer_provenance["bounded_scalar_address_offsets"]:
        callers = owners_by_call_alias.get(
            relation["caller_function"], [])
        lengths = owners_by_call_alias.get(
            relation["length_function"], [])
        if len(callers) != 1 or len(lengths) != 1:
            continue
        places = [
            place for place, candidate in
            direct_sites.get(callers[0]["id"], {}).items()
            if candidate.get("id") == lengths[0]["id"]]
        if len(places) == 1:
            bounded_length_places.add(places[0])
    edge_owners: dict[int, tuple[str, str]] = {}
    for owner in selected:
        for place, provider in direct_sites[owner["id"]].items():
            edge_owners[place] = (owner["id"], provider["id"])
    inter_scc_places = {
        place for place, (owner_id, provider_id) in edge_owners.items()
        if scc_id[owner_id] != scc_id[provider_id]}
    typed_write_aliases = {
        relation["caller_function"]
        for relation in pointer_provenance["typed_aggregate_copies"]}
    output_producer_aliases = {
        relation["callee_function"] for relation in
        pointer_provenance["typed_aggregate_call_outputs"]}
    prerequisite_aliases: set[str] = set()
    pending_write_aliases = list(output_producer_aliases)
    while pending_write_aliases:
        caller = pending_write_aliases.pop()
        for callee in llvm_call_map.get(caller, ()):
            if callee not in typed_write_aliases or callee in prerequisite_aliases:
                continue
            prerequisite_aliases.add(callee)
            pending_write_aliases.append(callee)
    prerequisite_write_components: set[str] = set()
    prerequisite_write_components.update(
        owner["id"] for owner in selected
        if prerequisite_aliases.intersection(owner.get("aliases", [])))
    source_write_places = {
        place for place, (_owner_id, provider_id) in edge_owners.items()
        if provider_id in prerequisite_write_components}
    in_edges: dict[str, list[tuple[str, int]]] = \
        collections.defaultdict(list)
    out_edges: dict[str, list[tuple[str, int]]] = \
        collections.defaultdict(list)
    for place, (owner_id, provider_id) in edge_owners.items():
        if place not in inter_scc_places:
            continue
        out_edges[owner_id].append((provider_id, place))
        in_edges[provider_id].append((owner_id, place))

    portal_stub_candidates = {
        owner["id"]: {
            relocation["target_arena_offset"]
            for relocation in owner_relocations[owner["id"]]
            if relocation.get("relocation") == "R_BPF_64_32" and
            relocation.get("id") in portal_by_relocation and
            koperation_result_can_be_pointer(
                portal_by_relocation[relocation["id"]]) and
            nonreturning_koperation(
                portal_by_relocation[relocation["id"]]) is None}
        for owner in selected}

    fixed_pseudo_stub_out = {
        owner["id"]: bool(portal_stub_candidates[owner["id"]]) or any(
            place in bounded_memset_places or place in bounded_length_places
            for place in direct_sites.get(owner["id"], ()))
        for owner in selected}
    pointer_result_out_places = {
        owner["id"]: tuple(
            place for place, provider in direct_sites.get(owner["id"], {}).items()
            if pointer_return_provider(selected_by_id[provider["id"]]))
        for owner in selected}

    pointer_result_place_owner = {
        place: owner_id
        for owner_id, places in pointer_result_out_places.items()
        for place in places}

    def execution_frames(kept: set[int]) -> tuple[dict[str, int],
                                                  dict[str, int]]:
        frame: dict[str, int] = {entry["id"]: 0}
        for node in reversed(finish_order):
            if node == entry["id"]:
                continue
            frame[node] = max(
                (frame[parent] + 1 for parent, place
                 in in_edges.get(node, []) if place in kept),
                default=1)
        below: dict[str, int] = {}
        for node in finish_order:
            below[node] = max(
                [1 + below[child] for child, place
                 in out_edges.get(node, []) if place in kept] +
                ([1] if active_pseudo_stub_out[node] else []),
                default=0)
        return frame, below

    projected_memset_out_places = (
        set(direct_sites[memset_component["id"]])
        if memset_component is not None else set())
    preserved_places = set(
        inter_scc_places - bounded_length_places - bounded_memset_places -
        projected_memset_out_places)
    # Kept calls only shrink, so a newly dropped pointer result makes its
    # owner's pseudo stub active for every later frame calculation.
    active_pseudo_stub_out = {
        owner_id: fixed_pseudo_stub_out[owner_id] or
        any(place not in preserved_places for place in places)
        for owner_id, places in pointer_result_out_places.items()}

    def discard_preserved(place: int) -> None:
        preserved_places.discard(place)
        owner_id = pointer_result_place_owner.get(place)
        if owner_id is not None:
            active_pseudo_stub_out[owner_id] = True
    # Preserve real pointer producers and consumers in the same verifier unit.
    # Only a concrete call-frame overflow may cut an edge below; a verifier
    # projection must not stand in for the executed pointer-producing body.
    edge_count = len(preserved_places)

    for _ in range(2 * edge_count + 2):
        frame, below = execution_frames(preserved_places)
        resolved = False
        # Repair the deepest overflow first. Cutting shallow incoming edges
        # first can discard the workload's entry calls merely because a much
        # deeper descendant exceeds the budget, leaving only placeholders on
        # the reachable path even when the entry calls themselves fit.
        for owner_id in sorted(component_ids,
                               key=lambda value: (-frame[value], value)):
            retained_out = [
                (child, place) for child, place
                in out_edges.get(owner_id, [])
                if place in preserved_places]
            if retained_out:
                max_below = max(below[child] for child, _ in retained_out)
            elif active_pseudo_stub_out[owner_id]:
                max_below = 0
            else:
                continue
            required = max_frame - 1 - max_below
            if frame[owner_id] <= required:
                continue
            # The owner is too deep for its retained callees (or for a
            # PSEUDO_CALL stub, which pushes one verifier frame).  Lower the
            # owner's frame by dropping every retained incoming edge whose
            # source is too deep; each degraded call site still verifies.
            shreds = [
                (source, source_place)
                for source, source_place in in_edges.get(owner_id, [])
                if source_place in preserved_places and
                source_place not in source_write_places and
                frame[source] > required - 1]
            if shreds:
                for _, source_place in shreds:
                    discard_preserved(source_place)
                resolved = True
                break
            # The owner cannot be lowered (its frame comes from the
            # registration prologue); drop the retained outgoing edge whose
            # callee chain is too deep for the frame budget.
            for child, place in retained_out:
                if (place not in source_write_places and
                        frame[owner_id] + 1 + below[child] > max_frame):
                    discard_preserved(place)
                    resolved = True
            if resolved:
                break
        if not resolved:
            break
    else:
        frame, below = execution_frames(preserved_places)
        fail("canonical BPF call chain frame budget did not converge")
    frame, below = execution_frames(preserved_places)
    missing = sorted(value["id"] for value in selected
                     if value["id"] not in frame)
    if missing:
        fail("reachable canonical BPF component is absent from call forest")
    forest_roots = sorted(
        value["id"] for value in selected
        if value["id"] != entry["id"] and
        not any(place in preserved_places
                for _, place in in_edges.get(value["id"], [])))
    global_component_ids = {
        provider_id for place, (_owner_id, provider_id) in edge_owners.items()
        if place in preserved_places and provider_id in scalar_abi_by_component and
        provider_id != entry["id"]}
    if len(forest_roots) > 0x7fff:
        fail("upstream verifier registration forest exceeds BPF jump range")

    prologue_bytes = (2 + len(forest_roots)) * 8
    body_offsets: dict[str, int] = {}
    entry_offsets: dict[str, int] = {}
    packed_sizes: dict[str, int] = {}
    noreturn_termination_stubs: dict[str, dict[str, Any]] = {}
    void_return_normalizations: dict[str, dict[str, Any]] = {}
    pending_void_return_bindings: list[dict[str, Any]] = []
    terminal_sink_reservations: dict[str, list[int]] = \
        collections.defaultdict(list)
    read_consistency_retry_reservations: dict[str, list[int]] = \
        collections.defaultdict(list)
    compiler_barrier_slot_reservations: dict[str, list[int]] = \
        collections.defaultdict(list)
    compiler_barrier_slot_cursor: dict[str, int] = \
        collections.defaultdict(int)
    verifier_terminations = 0
    program = bytearray(prologue_bytes)
    for value in selected:
        if len(program) & 7 or value["arena_offset"] + value["bytes"] > len(code):
            fail("canonical BPF function extent is malformed")
        for identity in value["identities"]:
            body_offsets[identity] = len(program)
            entry_offsets[identity] = (0 if value is entry else len(program))
        component_start = len(program)
        canonical_end = component_start + value["bytes"]
        if memset_component is not None and value["id"] == memset_component["id"]:
            # The verifier sees the KOperation proof at the shared call stub,
            # not the source loop. Keep this component as a valid, inert
            # registration-forest leaf; published callers retain the exact
            # KOperation sequence and can never enter these verifier-only
            # bytes.
            projected = bytearray()
            for _ in range(value["bytes"] // 8 - 1):
                projected.extend(struct.pack(
                    "<BBhi", BPF_MOV64_REG, 0, 0, 0))
            projected.extend(struct.pack("<BBhi", BPF_EXIT, 0, 0, 0))
            program.extend(projected)
        else:
            program.extend(code[value["arena_offset"]:
                                value["arena_offset"] + value["bytes"]])
        last_opcode = program[-8]
        if last_opcode not in (BPF_EXIT, BPF_JA, 0x06):
            program.extend(bytes([BPF_EXIT]) + bytes(7))
            verifier_terminations += 1
        component_scan_end = len(program)
        void_profiles = llvm_void_component_profiles(
            value, llvm_return_profiles)
        exit_places: list[int] = []
        original_exits: dict[int, bytes] = {}
        if void_profiles:
            exit_places = verifier_void_return_exit_places(
                program, component_start, component_scan_end)
            original_exits = {
                place: bytes(program[place:place + 8])
                for place in exit_places}
        accepted_terminations = sorted(
            place for place in termination_candidates[value["id"]]
            if place in verifier_termination_places)
        if accepted_terminations:
            stub = append_verifier_noreturn_stub(program)
            stub_bytes = bytes(program[stub:stub + 16])
            noreturn_termination_stubs[value["id"]] = {
                "identity": source_component.stable_id(
                    "upstream-verifier-noreturn-zero-result-stub-v1",
                    value["id"], *accepted_terminations, stub_bytes.hex()),
                "component_identity": value["id"],
                "instruction": stub // 8,
                "source_call_instructions": [
                    place // 8 for place in accepted_terminations],
                "verifier_result_register": 0,
                "verifier_result_value": 0,
                "verifier_instructions": 2,
                "publication_requires_hash_bound_noreturn_restoration": True,
                "native_fallback": 0,
            }
            verifier_terminations += 1
        if exit_places:
            # Keep the older noreturn target immediately after the canonical
            # extent.  Several pre-pack provenance analyses intentionally
            # slice only that extent; the void EXIT rewrites are deferred
            # until those analyses have completed.
            stub = append_verifier_void_return_stub(program)
            exit_normalizations = []
            for place in exit_places:
                displacement = (stub - place) // 8 - 1
                if not 0 <= displacement < 1 << 15:
                    fail("verifier void-return stub exceeds BPF jump range")
                normalized = struct.pack(
                    "<BBhi", BPF_JA, 0, displacement, 0)
                pending_void_return_bindings.append({
                    "component_identity": value["id"],
                    "place": place,
                    "stub": stub,
                    "original": original_exits[place],
                    "normalized": normalized,
                })
                exit_normalizations.append({
                    "instruction": place // 8,
                    "source_kind": (
                        "canonical-bpf-exit"
                        if place < canonical_end else
                        "synthesized-fallthrough-exit"),
                    "original_exit_bpf_hex": original_exits[place].hex(),
                    "original_exit_sha256":
                        source_component.sha256_bytes(original_exits[place]),
                    "normalized_jump_bpf_hex": normalized.hex(),
                    "normalized_jump_sha256":
                        source_component.sha256_bytes(normalized),
                    "jump_displacement": displacement,
                })
            profile_bindings = [dict(profile)
                                for profile in void_profiles]
            stub_bytes = bytes(program[stub:stub + 16])
            identity_payload = {
                "component_identity": value["id"],
                "resolved_llvm_sha256": pointer_provenance["llvm_sha256"],
                "llvm_function_profiles": profile_bindings,
                "exit_normalizations": exit_normalizations,
                "stub_instruction": stub // 8,
                "stub_bpf_hex": stub_bytes.hex(),
            }
            void_return_normalizations[value["id"]] = {
                "identity": source_component.stable_id(
                    "upstream-verifier-llvm-void-r0-zero-normalization-v1",
                    json.dumps(identity_payload, sort_keys=True,
                               separators=(",", ":"))),
                **identity_payload,
                "llvm_function_aliases": [
                    profile["function"] for profile in void_profiles],
                "component_body_instruction": component_start // 8,
                "component_scan_end_instruction":
                    component_scan_end // 8,
                "stub_instructions": 2,
                "stub_sha256": source_component.sha256_bytes(stub_bytes),
                "canonical_semantics": "llvm-void-r0-zero-v1",
                "verifier_result_register": 0,
                "verifier_result_value": 0,
                "executable": True,
                "semantics_preserving": True,
                "publication_retains_normalized_bytes": True,
                "publication_requires_native_restoration": False,
                "native_fallback": 0,
            }
            verifier_terminations += 1
        if value["id"] in selected_terminal_effects:
            # The source pair occupies the sidecar/call slots.  Reserve the
            # immediately following verifier-hidden native continuation.
            program.extend(bytes(8))
        for _ in selected_terminal_sinks.get(value["id"], []):
            terminal_sink_reservations[value["id"]].append(len(program))
            program.extend(bytes(24))
        for _ in selected_read_consistency_retries.get(value["id"], []):
            read_consistency_retry_reservations[value["id"]].append(
                len(program))
            program.extend(bytes(24))
        if (compiler_barrier_kfunc_btf_id and
                # Bridge a site at edge-count >= UPSTREAM_MAX_CALL_FRAMES - 1:
                # an un-bridged PSEUDO_CALL hop to the KOP leaf adds one
                # measured frame on top of the owner's edge count (the leaf's
                # own KOP_CALL is a PSEUDO_KOP_CALL, not a counted
                # PSEUDO_CALL), so a site at edge-count 7 measures 9 frames
                # and trips the limit.
                frame.get(value["id"], 0) >=
                UPSTREAM_MAX_CALL_FRAMES - 1):
            cb_sites = [
                rel for rel in owner_relocations[value["id"]]
                if rel.get("relocation") == "R_BPF_64_32" and
                rel.get("id") in portal_by_relocation and
                compiler_barrier_portal(portal_by_relocation[rel["id"]])]
            for _ in cb_sites:
                compiler_barrier_slot_reservations[value["id"]].append(
                    len(program))
                program.extend(bytes(24))
        for identity in value["identities"]:
            packed_sizes[identity] = len(program) - body_offsets[identity]

    bounded_memset_stub = None
    bounded_memset_call_instruction = None
    if bounded_memset_kfunc_btf_id:
        bounded_memset_stub = len(program)
        bounded_memset_payload = runtime_bytes
        program.extend(terminal_koperation_sidecar(bounded_memset_payload))
        signed_memset_btf_id = (
            bounded_memset_kfunc_btf_id
            if bounded_memset_kfunc_btf_id < 1 << 31 else
            bounded_memset_kfunc_btf_id - (1 << 32))
        program.extend(struct.pack(
            "<BBhi", BPF_CALL, BPF_PSEUDO_KOP_CALL << 4, 0,
            signed_memset_btf_id))
        program.extend(struct.pack("<BBhi", BPF_EXIT, 0, 0, 0))
        bounded_memset_call_instruction = bounded_memset_stub // 8 + 1

    # The barrier's own KOperation stub.  A portal site is one instruction and
    # the sequence needs two, so the site calls this subprogram exactly as a
    # pointer-result site calls its own: the operation happens in the callee
    # and the call site keeps its place.
    compiler_barrier_kop_instruction_indices: list[int] = []

    compiler_barrier_stub = None
    compiler_barrier_entry = None
    if compiler_barrier_kfunc_btf_id:
        compiler_barrier_stub = len(program)
        program.extend(terminal_koperation_sidecar(COMPILER_BARRIER_PAYLOAD))
        signed_barrier_btf_id = (
            compiler_barrier_kfunc_btf_id
            if compiler_barrier_kfunc_btf_id < 1 << 31 else
            compiler_barrier_kfunc_btf_id - (1 << 32))
        program.extend(struct.pack(
            "<BBhi", BPF_CALL, BPF_PSEUDO_KOP_CALL << 4, 0,
            signed_barrier_btf_id))
        program.extend(struct.pack("<BBhi", BPF_EXIT, 0, 0, 0))
        compiler_barrier_entry = compiler_barrier_stub // 8
        compiler_barrier_kop_instruction_indices.append(
            compiler_barrier_entry + 1)

    component_pointer_result_places = {
        place for owner in selected
        for place, provider in direct_sites[owner["id"]].items()
        if pointer_return_provider(provider)}
    pointer_result_places = component_pointer_result_places - preserved_places
    strict_pointer_koperation_places = {
        relocation["target_arena_offset"]
        for owner in selected
        for relocation in owner_relocations[owner["id"]]
        if relocation.get("relocation") == "R_BPF_64_32" and
        relocation.get("id") in portal_by_relocation and
        strict_pointer_koperation_result(
            portal_by_relocation[relocation["id"]])}
    verified_pointer_address_places: set[int] = set()
    for owner in selected:
        for relocation in owner_relocations[owner["id"]]:
            if relocation.get("relocation") != "R_BPF_64_64":
                continue
            target, linker, _ = resolve_address_relocation(relocation)
            if (relocation.get("provenance") ==
                    "llvm-mutable-arena-root-provenance" or
                    target is not None and
                    target.get("arena") != "successor-code" or
                    target is None and linker is not None and
                    linker.get("kind") != "successor-computed-constant"):
                verified_pointer_address_places.add(
                    relocation["target_arena_offset"])
    authenticated_pointer_calls = (
        component_pointer_result_places | strict_pointer_koperation_places)
    pointer_add_must, _pointer_entry_must, pointer_call_edges = \
        bpf_call_forest_must_pointer_registers(
            code, selected, direct_sites, preserved_places,
            set(forest_roots) | {entry["id"]}, authenticated_pointer_calls,
            verified_pointer_address_places)
    stack_pointer_must, _stack_pointer_entry_must, _stack_pointer_edges = \
        bpf_call_forest_must_stack_pointer_registers(
            code, selected, direct_sites, preserved_places,
            set(forest_roots) | {entry["id"]})
    caller_stack_self_pointer_candidates = []
    for owner in selected:
        relocation_places = {
            relocation["target_arena_offset"]
            for relocation in owner_relocations[owner["id"]]
        }
        for candidate in bpf_caller_stack_self_pointer_stores(
                code, owner,
                _stack_pointer_entry_must.get(owner["id"], 0),
                relocation_places):
            caller_stack_self_pointer_candidates.append({
                **candidate,
                "owner_component_identity": owner["id"],
            })
    bounded_scalar_address_offsets = \
        bpf_bounded_scalar_address_offset_call_sites(
            selected, direct_sites, preserved_places,
            pointer_provenance["bounded_scalar_address_offsets"],
            runtime_bytes)
    bounded_scalar_by_place = {}
    for relation in bounded_scalar_address_offsets:
        owner = selected_by_id[relation["caller_component_identity"]]
        length_place = relation["length_call_place"]
        length_provider = selected_by_id[
            relation["length_component_identity"]]
        if length_place in component_pointer_result_places:
            fail("bounded scalar BPF length result is pointer-classified")
        if pointer_return_provider(length_provider):
            fail("bounded scalar BPF length provider returns a pointer")
        if not register_result_is_dereferenced(
                owner, length_place, 0, pointer_add_must):
            fail("bounded scalar BPF result lacks pointer-add dereference proof")
        for role in ("length", "allocation", "copy"):
            place = relation[f"{role}_call_place"]
            opcode, registers, offset, _ = struct.unpack_from(
                "<BBhi", code, place)
            if (opcode != BPF_CALL or
                    registers != BPF_PSEUDO_CALL << 4 or offset):
                fail(f"bounded scalar {role} BPF call is not canonical")
        if length_place in bounded_scalar_by_place:
            fail("bounded scalar BPF source call is duplicated")
        bounded_scalar_by_place[length_place] = relation
    pointer_argument_bindings = []
    pointer_argument_bindings_by_callee: dict[
        str, list[Mapping[str, Any]]] = collections.defaultdict(list)
    for caller_id, callee_id, place, arguments in pointer_call_edges:
        caller = selected_by_id[caller_id]
        output_place = (body_offsets[caller_id] + place -
                        caller["arena_offset"])
        original = bytes(code[place:place + 8])
        for register in range(1, 6):
            if not (arguments & _pointer_entry_must[callee_id]) & (1 << register):
                continue
            binding = {
                "identity": source_component.stable_id(
                    "upstream-verifier-pointer-argument-binding-v1",
                    caller_id, callee_id, place, register, original),
                "caller_component_identity": caller_id,
                "callee_component_identity": callee_id,
                "call_instruction": output_place // 8,
                "argument_register": register,
                "original_canonical_bpf_sha256":
                    source_component.sha256_bytes(original),
                "verifier_projection":
                    "retained-call-forest-must-pointer-argument",
                "publication_requires_identity_bound_native_argument": True,
                "native_fallback": 0,
            }
            pointer_argument_bindings.append(binding)
            pointer_argument_bindings_by_callee[callee_id].append(binding)
    mapped_nonnull_pointer_calls = bpf_nonnull_select_pointer_call_sites(
        selected, direct_sites, preserved_places,
        nonnull_select_pointer_calls)
    pending_nonnull_pointer_calls = list(mapped_nonnull_pointer_calls)
    while pending_nonnull_pointer_calls:
        unresolved = []
        progress = False
        for relation in pending_nonnull_pointer_calls:
            caller_id = relation["caller_component_identity"]
            callee_id = relation["callee_component_identity"]
            place = relation["call_place"]
            source_register = relation["source_argument_register"]
            register = relation["argument_register"]
            source_bindings = sorted(
                (binding for binding in
                 pointer_argument_bindings_by_callee[caller_id]
                 if binding["argument_register"] == source_register),
                key=lambda binding: binding["identity"])
            if len(source_bindings) != 1:
                unresolved.append(relation)
                continue
            destination_bindings = [
                binding for binding in
                pointer_argument_bindings_by_callee[callee_id]
                if binding["argument_register"] == register]
            if destination_bindings:
                continue
            original = bytes(code[place:place + 8])
            opcode, registers, offset, _ = struct.unpack(
                "<BBhi", original)
            if (opcode != BPF_CALL or registers !=
                    BPF_PSEUDO_CALL << 4 or offset):
                fail("LLVM non-null pointer BPF call is not canonical")
            caller = selected_by_id[caller_id]
            output_place = (body_offsets[caller_id] + place -
                            caller["arena_offset"])
            source_binding = source_bindings[0]
            binding = {
                "identity": source_component.stable_id(
                    "upstream-verifier-llvm-nonnull-select-pointer-argument-v1",
                    relation["identity"], source_binding["identity"],
                    caller_id, callee_id, place, source_register, register,
                    original),
                "caller_component_identity": caller_id,
                "callee_component_identity": callee_id,
                "call_instruction": output_place // 8,
                "argument_register": register,
                "source_argument_register": source_register,
                "source_pointer_argument_binding_identity":
                    source_binding["identity"],
                "source_relation_identity": relation["identity"],
                "source_function": relation["caller_function"],
                "callee_function": relation["callee_function"],
                "source_parameter_index":
                    relation["source_parameter_index"],
                "callee_parameter_index":
                    relation["callee_parameter_index"],
                "null_sentinel": relation["null_sentinel"],
                "original_canonical_bpf_sha256":
                    source_component.sha256_bytes(original),
                "verifier_projection":
                    "llvm-nonnull-select-retained-call-pointer-argument",
                "publication_requires_identity_bound_native_argument": True,
                "native_fallback": 0,
            }
            pointer_argument_bindings.append(binding)
            pointer_argument_bindings_by_callee[callee_id].append(binding)
            progress = True
        if not progress:
            break
        pending_nonnull_pointer_calls = unresolved
    pointer_argument_lineage: dict[
        str, dict[int, Mapping[int, int]]] = collections.defaultdict(dict)
    for callee_id, bindings in pointer_argument_bindings_by_callee.items():
        callee = selected_by_id[callee_id]
        for binding in bindings:
            register = binding["argument_register"]
            if register in pointer_argument_lineage[callee_id]:
                continue
            pointer_argument_lineage[callee_id][register] = \
                bpf_must_pointer_registers_before(
                    code, callee, set(), set(), 1 << register)

    def koperation_integer_result_builds_pointer(
            owner: Mapping[str, Any], place: int,
            portal: Mapping[str, Any]) -> bool:
        semantics = provider_semantics.get(portal.get("provider_id"))
        identities = portal.get("descriptor_identities", [])
        signature = semantics.get("signature") if isinstance(
            semantics, Mapping) else None
        if (portal.get("provider_kind") != "verified-koperation-leaf" or
                portal.get("native_fallback") != 0 or
                not isinstance(identities, list) or len(identities) != 1 or
                not isinstance(identities[0], str) or not identities[0] or
                not isinstance(semantics, Mapping) or
                semantics.get("descriptor_identity") != identities[0] or
                semantics.get("abi") != "direct" or
                not isinstance(signature, str) or
                not re.fullmatch(r"i(?:1|8|16|32|64)\([^()]*\)", signature)):
            return False
        # An offset projection requires an independently authenticated pointer
        # operand at the exact add.  The derived-use walk ignores direct memory
        # uses, so an ordinary pointer result cannot satisfy this predicate.
        if register_result_is_dereferenced(
                owner, place, 0, pointer_add_must):
            return True
        return False

    scalar_address_offset_portal_places = {
        relocation["target_arena_offset"]
        for owner in selected
        for relocation in owner_relocations[owner["id"]]
        if relocation.get("relocation") == "R_BPF_64_32" and
        relocation.get("id") in portal_by_relocation and
        koperation_integer_result_builds_pointer(
            owner, relocation["target_arena_offset"],
            portal_by_relocation[relocation["id"]])}
    pointer_result_portal_places = {
        relocation["target_arena_offset"]
        for owner in selected
        for relocation in owner_relocations[owner["id"]]
        if relocation.get("relocation") == "R_BPF_64_32" and
        relocation.get("id") in portal_by_relocation and
        relocation["target_arena_offset"] not in
        scalar_address_offset_portal_places and
        koperation_result_can_be_pointer(
            portal_by_relocation[relocation["id"]]) and
        nonreturning_koperation(
            portal_by_relocation[relocation["id"]]) is None and
        register_result_is_dereferenced(
            owner, relocation["target_arena_offset"], 0)}
    pointer_load_candidates = []
    scalar_pointer_offset_candidates = []
    for owner in selected:
        start = owner["arena_offset"]
        for place in range(start, start + owner["bytes"], 8):
            instruction = code[place:place + 8]
            opcode = instruction[0]
            if (opcode & 0x07) != 1 or (opcode & 0x18) != 0x18:
                continue
            destination = instruction[1] & 15
            source = instruction[1] >> 4
            if (stack_pointer_must.get(place, 0) & (1 << source) or
                    not register_result_is_dereferenced(
                        owner, place, destination)):
                continue
            candidate = {
                "place": place,
                "owner_component_identity": owner["id"],
                "destination_register": destination,
                "source_register": source,
                "original_instruction": bytes(instruction),
            }
            if register_result_is_dereferenced(
                    owner, place, destination, pointer_add_must):
                if opcode == BPF_LDX_DW:
                    scalar_pointer_offset_candidates.append(candidate)
                continue
            pointer_load_candidates.append(candidate)
    arena_owned_return_places, arena_owned_return_identities = \
        bpf_arena_owned_return_call_places(
            selected, direct_sites, pointer_result_places,
            pointer_provenance.get("arena_owned_pointer_returns", []),
            set(pointer_load_providers))

    pointer_result_entry = None
    pointer_result_identity = None
    pointer_result_word_entry = None
    pointer_result_word_identity = None
    bounded_scalar_entry = None
    bounded_scalar_identity = None
    bounded_scalar_stub = None
    if bounded_scalar_address_offsets:
        bounded_scalar_entry = append_verifier_bounded_scalar_stub(
            program, runtime_bytes)
        bounded_scalar_stub = bytes(program[bounded_scalar_entry:])
        bounded_scalar_identity = source_component.stable_id(
            "upstream-verifier-bounded-scalar-address-offset-v2",
            "successor-runtime-layout", 1, runtime_bytes,
            *(relation["identity"]
              for relation in bounded_scalar_address_offsets),
            bounded_scalar_stub)
        verifier_terminations += 1
    if pointer_result_places or pointer_result_portal_places:
        pointer_result_entry = len(program)
        # Default model for a dropped pointer-returning call: the slot-1 map
        # value. It is a host ARRAY address, not the arena user address the
        # successor stores and passes, so a call site only keeps it when the
        # callee's return is not certified below.
        placeholder = bytearray(24)
        placeholder[0] = BPF_LDDW
        placeholder[1] = BPF_PSEUDO_MAP_VALUE << 4
        struct.pack_into("<i", placeholder, 4, 1)
        placeholder[16] = BPF_EXIT
        program.extend(placeholder)
        verifier_terminations += 1
        pointer_result_identity = source_component.stable_id(
            "upstream-verifier-pointer-result-component-v1",
            "successor-runtime-layout", 1, 0, bytes(placeholder))
        if arena_owned_return_places:
            # Certified model: the callee's LLVM return provenance is
            # `arena-owned-pointer-return`, so the value it hands back is an
            # object the successor owns, and the successor holds those as
            # RUNTIME_LAYOUT_ARENA_USER_BASE + offset -- a stored word. A
            # loaded word is authenticated as an arena-owned pointer by this
            # relation. Rebuild that verifier type at the shared return
            # boundary so it survives stack copies and helper components;
            # the as(1)-to-as(0) cast is a runtime no-op for the stored full
            # address. Only sites named by the relation reach this stub.
            pointer_result_word_entry = len(program)
            word_placeholder = bytearray(40)
            word_placeholder[0] = BPF_LDDW
            word_placeholder[1] = BPF_PSEUDO_MAP_VALUE << 4
            struct.pack_into("<i", word_placeholder, 4, 1)
            word_placeholder[16] = BPF_LDX_DW
            struct.pack_into(
                "<BBhi", word_placeholder, 24, BPF_MOV64_REG,
                BPF_REG_0 | BPF_REG_0 << 4, BPF_ADDR_SPACE_CAST, 1)
            word_placeholder[32] = BPF_EXIT
            program.extend(word_placeholder)
            verifier_terminations += 1
            pointer_result_word_identity = source_component.stable_id(
                "upstream-verifier-arena-owned-pointer-result-component-v2",
                "successor-runtime-layout", 1, 0, bytes(word_placeholder),
                *sorted(arena_owned_return_identities))

    program[0] = BPF_MOV64_IMM
    program[8] = BPF_JEQ_IMM
    struct.pack_into("<h", program, 10, len(forest_roots))
    for index, identity in enumerate(forest_roots, 2):
        output_place = index * 8
        target = entry_offsets[identity]
        displacement = (target - output_place) // 8 - 1
        program[output_place] = BPF_CALL
        program[output_place + 1] = BPF_PSEUDO_CALL << 4
        struct.pack_into("<i", program, output_place + 4, displacement)

    calls = []
    kfunc_calls = []
    numeric_iterator_calls = []

    def bounded_scalar_binding(
            relation: Mapping[str, Any], owner: Mapping[str, Any],
            output_start: int, output_place: int) -> dict[str, Any]:
        original = code[relation["length_call_place"]:
                        relation["length_call_place"] + 8]
        specialized = bytes(program[output_place:output_place + 8])
        return {
            "source_relation_identity": relation["identity"],
            "caller_component_identity":
                relation["caller_component_identity"],
            "length_component_identity":
                relation["length_component_identity"],
            "allocation_component_identity":
                relation["allocation_component_identity"],
            "copy_component_identity": relation["copy_component_identity"],
            "allocation_call_instruction": (
                output_start + relation["allocation_call_place"] -
                owner["arena_offset"]) // 8,
            "copy_call_instruction": (
                output_start + relation["copy_call_place"] -
                owner["arena_offset"]) // 8,
            "allocation_contract": relation["allocation_contract"],
            "allocation_size_argument_index":
                relation["allocation_size_argument_index"],
            "length_contract": relation["length_contract"],
            "resolved_llvm_sha256": pointer_provenance["llvm_sha256"],
            "verifier_placeholder_identity": bounded_scalar_identity,
            "verifier_result_classification":
                "llvm-authenticated-bounded-scalar-address-offset",
            "verifier_witness_classification":
                "unique-ordered-sites-full-llvm-closure-and-must-pointer-add-dereference",
            "verifier_argument_register": 1,
            "verifier_argument_projection":
                "upstream-verifier-successor-arena-boundary-reads",
            "verifier_argument_read_offsets": [0, runtime_bytes - 1],
            "verifier_argument_read_width_bytes": 1,
            "verifier_argument_span_bytes": runtime_bytes,
            "verifier_bound_exclusive": runtime_bytes,
            "verifier_arena": "successor-runtime-layout",
            "verifier_arena_slot": 1,
            "original_canonical_bpf_sha256":
                source_component.sha256_bytes(original),
            "verifier_specialized_bpf_sha256":
                source_component.sha256_bytes(specialized),
            "publication_requires_identity_bound_native_call": True,
            "publication_requires_identity_bound_native_argument": True,
            "publication_requires_native_source_arena_member_nul_relation":
                True,
        }

    for owner in selected:
        output_start = body_offsets[owner["id"]]
        for source_place in range(owner["arena_offset"],
                                  owner["arena_offset"] + owner["bytes"], 8):
            output_place = output_start + source_place - owner["arena_offset"]
            if program[output_place] != 0x8d:
                continue
            target_register = indirect_call_register(
                program[output_place:output_place + 8])
            program[output_place] = BPF_CALL
            program[output_place + 1] = 0
            struct.pack_into("<i", program, output_place + 4,
                             BPF_FUNC_KTIME_GET_NS)
            calls.append({
                "instruction": output_place // 8,
                "binding_kind":
                    "generated-indirect-component-call-relocation",
                "caller_component_identity": owner["id"],
                "target_register": target_register,
                "original_call_site": source_place // 8,
                "admission_target_set":
                    "manifest-reachable-canonical-components",
                "native_fallback": 0,
            })
        for source_place, provider in linked_calls[owner["id"]].items():
            output_place = output_start + source_place - owner["arena_offset"]
            if source_place in preserved_places:
                target = entry_offsets[provider["id"]]
                displacement = (target - output_place) // 8 - 1
                if not -(1 << 31) <= displacement < (1 << 31):
                    fail("linked canonical BPF call displacement does not fit")
                struct.pack_into("<i", program, output_place + 4, displacement)
            else:
                bounded_scalar = bounded_scalar_by_place.get(source_place)
                pointer_result = source_place in pointer_result_places
                bounded_memset = source_place in bounded_memset_places
                if bounded_memset:
                    displacement = (
                        bounded_memset_stub - output_place) // 8 - 1
                    program[output_place] = BPF_CALL
                    program[output_place + 1] = BPF_PSEUDO_CALL << 4
                    struct.pack_into("<h", program, output_place + 2, 0)
                    struct.pack_into("<i", program, output_place + 4,
                                     displacement)
                elif bounded_scalar is not None:
                    displacement = (
                        bounded_scalar_entry - output_place) // 8 - 1
                    program[output_place] = BPF_CALL
                    program[output_place + 1] = BPF_PSEUDO_CALL << 4
                    struct.pack_into("<h", program, output_place + 2, 0)
                    struct.pack_into("<i", program, output_place + 4,
                                     displacement)
                elif pointer_result:
                    pointer_result_target = (
                        pointer_result_word_entry
                        if source_place in arena_owned_return_places
                        else pointer_result_entry)
                    displacement = (
                        pointer_result_target - output_place) // 8 - 1
                    program[output_place + 1] = BPF_PSEUDO_CALL << 4
                    struct.pack_into("<i", program, output_place + 4,
                                     displacement)
                else:
                    program[output_place + 1] = 0
                    struct.pack_into("<i", program, output_place + 4,
                                     BPF_FUNC_KTIME_GET_NS)
                binding = {
                    "instruction": output_place // 8,
                    "binding_kind": (
                        "generated-bounded-memset-koperation-call-relocation"
                        if bounded_memset else
                        "generated-bounded-scalar-component-call-relocation"
                        if bounded_scalar is not None else
                        "generated-pointer-result-component-call-relocation"
                        if pointer_result else
                        "generated-component-call-relocation"),
                    "target_component_identity": provider["id"],
                    "original_call_site": source_place // 8,
                    "publication_requires_identity_bound_native_call": True,
                    "native_fallback": 0,
                }
                if bounded_memset:
                    binding.update({
                        "bounded_memory_kfunc_btf_id":
                            bounded_memset_kfunc_btf_id,
                        "bounded_memory_payload": bounded_memset_payload,
                        "bounded_memory_call_instruction":
                            bounded_memset_call_instruction,
                        "publication_retains_hash_bound_koperation": True,
                    })
                elif bounded_scalar is not None:
                    binding.update(bounded_scalar_binding(
                        bounded_scalar, owner, output_start, output_place))
                elif pointer_result:
                    binding.update({
                        "verifier_placeholder_identity":
                            pointer_result_word_identity
                            if source_place in arena_owned_return_places
                            else pointer_result_identity,
                        "arena_owned_return_model":
                            source_place in arena_owned_return_places,
                        "publication_requires_identity_bound_native_call": True,
                    })
                calls.append(binding)

    addresses = []
    object_views = {}
    scalar_arena_roots = set()
    bounded_immutable_resources = []
    percpu_specializations = []
    for owner in selected:
        output_start = body_offsets[owner["id"]]
        for relocation in owner_relocations[owner["id"]]:
            source_place = relocation["target_arena_offset"]
            relative = source_place - owner["arena_offset"]
            if relative < 0 or relative + 8 > owner["bytes"] or relative & 7:
                fail("canonical BPF relocation escapes its function")
            output_place = output_start + relative
            kind = relocation.get("relocation")
            provider = (selected_by_id.get(relocation.get("provider_id")) or
                        call_provider(relocation))
            portal = portal_by_relocation.get(relocation.get("id"))
            if (kind == "R_BPF_64_64" and
                    relocation.get("provenance") ==
                    "llvm-mutable-arena-root-provenance"):
                records = pointer_provenance.get("mutable_root_relations", [])
                matches = [record for record in records
                           if record.get("identity") ==
                           relocation.get("provider_id") and
                           record.get("mutability") ==
                           "successor-owned-writable-arena"]
                record = matches[0] if len(matches) == 1 else None
                if (not isinstance(record, Mapping) or
                        relocation.get("symbol") !=
                        record.get("arena_root_symbol") or
                        relocation.get("runtime_virtual_base") !=
                        runtime_virtual_base or
                        relocation.get("runtime_arena_bytes") !=
                        runtime_bytes or
                        record.get("runtime_virtual_base") !=
                        runtime_virtual_base or
                        record.get("runtime_arena_bytes") != runtime_bytes or
                        relocation.get("donor_resource") is not False or
                        relocation.get("native_fallback") != 0 or
                        program[output_place] != BPF_LDDW or
                        program[output_place + 1] & 0xf0 or
                        program[output_place + 8:output_place + 16] !=
                        bytes(8)):
                    fail("LLVM mutable arena root relocation is not canonical")
                root_offset = 0
                if "percpu_source_symbol" in record:
                    if any(relocation.get(key) != record.get(key)
                           for key in percpu_pointer_roots.FIELDS):
                        fail("LLVM per-CPU storage relocation differs from its source")
                    try:
                        root_offset = percpu_pointer_roots.storage_offset(
                            record, symbols, symbol_runtime_offset, percpu_delta,
                            runtime_bytes)
                    except ValueError as error:
                        fail(str(error))
                if "published_role" in record:
                    if any(relocation.get(k) != record[k] for k in ("published_role", "published_object")):
                        fail("published object relocation differs from LLVM certificate")
                    binding = pointer_provenance.get("published_object_bindings", {}).get(record["identity"])
                    if binding is None:
                        fail("published object relocation lacks persistent boot binding")
                    if record["published_role"] == "canonical":
                        identity = binding["canonical_address"]
                        struct.pack_into("<I", program, output_place + 4, identity & 0xffffffff)
                        struct.pack_into("<I", program, output_place + 12, identity >> 32)
                        addresses.append({"instruction": output_place // 8,
                            "relocation_id": relocation["id"], "provider_id": record["identity"],
                            "binding_kind": "llvm-published-canonical-identity",
                            "canonical_identity": identity, "published_object": binding,
                            "donor_resource": False, "native_fallback": 0})
                        continue
                    root_offset = binding["offset"]
                object_view = None
                if "runtime_segment" in record:
                    object_view = pointer_provenance.get(
                        "runtime_object_bindings", {}).get(record["identity"])
                    if object_view is None or any(
                            relocation.get(key) != record.get(key) for key in
                            ("runtime_segment", "minimum_bytes", "object_lifetime")):
                        fail("LLVM runtime object root lacks its storage binding")
                    root_offset = object_view["offset"]
                try:
                    address = runtime_object_roots.arena_user_offset_address(
                        root_offset, runtime_bytes,
                        target_successor_runtime.RUNTIME_LAYOUT_ARENA_USER_BASE)
                except ValueError as error:
                    fail(str(error))
                # Every record in this arm is an LLVM-authenticated,
                # successor-owned writable arena root. Preserve its canonical
                # successor address; an ARRAY map-value is a host address and
                # is not an equivalent representation across calls or ptrtoint.
                program[output_place + 1] &= 15
                struct.pack_into("<I", program, output_place + 4,
                                 address & 0xffffffff)
                struct.pack_into("<I", program, output_place + 12,
                                 address >> 32)
                scalar_arena_roots.add(output_place // 8)
                addresses.append({
                    "instruction": output_place // 8,
                    "relocation_id": relocation["id"],
                    "binding_kind":
                    "llvm-successor-mutable-arena-address",
                    "arena": "successor-runtime-layout",
                    "arena_offset": root_offset, "provider_id": record["identity"],
                    **({"percpu_source_symbol": record["percpu_source_symbol"],
                        "cpu": cpu}
                       if "percpu_source_symbol" in record else {}),
                    **({"runtime_object": object_view} if object_view else {}),
                    "runtime_virtual_base": runtime_virtual_base,
                    "runtime_arena_bytes": runtime_bytes,
                    "donor_resource": False, "native_fallback": 0,
                })
            elif (kind == "R_BPF_64_32" and
                    relocation.get("provenance") ==
                    "llvm-btf-kfunc-provenance"):
                records = (pointer_provenance.get("records", []) +
                           pointer_provenance.get(
                               "read_only_pointer_returns", []) +
                           pointer_provenance.get("published_readonly_casts", []) +
                           pointer_provenance.get(
                               "numeric_iterator_kfuncs", []))
                matches = [record for record in records
                           if record.get("identity") ==
                           relocation.get("provider_id")]
                record = matches[0] if len(matches) == 1 else None
                numeric_iterator = isinstance(record, Mapping) and \
                    record.get("relation_kind") == \
                    "upstream-numeric-iterator-kfunc"
                if (not isinstance(record, Mapping) or
                        relocation.get("symbol") !=
                        record.get("relocation_symbol") or
                        relocation.get("kfunc_btf_id") !=
                        record.get("kfunc_btf_id") or
                        (not numeric_iterator and
                         relocation.get("object_btf_id") !=
                         record.get("object_btf_id")) or
                        program[output_place] != BPF_CALL or
                        program[output_place + 1] >> 4 != BPF_PSEUDO_CALL or
                        program[output_place + 2:output_place + 4] != b"\0\0" or
                        struct.unpack_from("<i", program,
                                           output_place + 4)[0] != -1):
                    fail("LLVM BTF kfunc relocation is not canonical")
                if numeric_iterator:
                    bind_numeric_iterator_kfunc_call(
                        program, output_place, record)
                    numeric_iterator_calls.append({
                        "instruction": output_place // 8,
                        "relocation_id": relocation["id"],
                        "identity": record["identity"],
                        "symbol": record["kfunc_symbol"],
                        "kfunc_btf_id": record["kfunc_btf_id"],
                        "binding_kind":
                            "llvm-upstream-numeric-iterator-kfunc",
                        "native_fallback": 0,
                    })
                    continue
                kfunc_calls.append({
                    "instruction": output_place // 8,
                    "relocation_id": relocation["id"],
                    "identity": record["identity"],
                    "symbol": record["kfunc_symbol"],
                    "relocation_symbol": record["relocation_symbol"],
                    "kfunc_btf_id": record["kfunc_btf_id"],
                    "object_btf_id": record["object_btf_id"],
                    "native_fallback": 0,
                })
            elif kind == "R_BPF_64_32" and provider is not None:
                program[output_place] = BPF_CALL
                if source_place in preserved_places:
                    target = entry_offsets[provider["id"]]
                    displacement = (target - output_place) // 8 - 1
                    if not -(1 << 31) <= displacement < (1 << 31):
                        fail("canonical BPF call displacement does not fit")
                    program[output_place + 1] = BPF_PSEUDO_CALL << 4
                    struct.pack_into("<i", program, output_place + 4,
                                     displacement)
                else:
                    bounded_scalar = bounded_scalar_by_place.get(source_place)
                    pointer_result = source_place in pointer_result_places
                    bounded_memset = source_place in bounded_memset_places
                    if bounded_memset:
                        displacement = (
                            bounded_memset_stub - output_place) // 8 - 1
                        program[output_place + 1] = BPF_PSEUDO_CALL << 4
                        struct.pack_into("<h", program, output_place + 2, 0)
                        struct.pack_into("<i", program, output_place + 4,
                                         displacement)
                    elif bounded_scalar is not None:
                        displacement = (
                            bounded_scalar_entry - output_place) // 8 - 1
                        program[output_place + 1] = BPF_PSEUDO_CALL << 4
                        struct.pack_into("<h", program, output_place + 2, 0)
                        struct.pack_into("<i", program, output_place + 4,
                                         displacement)
                    elif pointer_result:
                        pointer_result_target = (
                            pointer_result_word_entry
                            if source_place in arena_owned_return_places
                            else pointer_result_entry)
                        displacement = (
                            pointer_result_target - output_place) // 8 - 1
                        program[output_place + 1] = BPF_PSEUDO_CALL << 4
                        struct.pack_into("<i", program, output_place + 4,
                                         displacement)
                    else:
                        program[output_place + 1] = 0
                        struct.pack_into("<i", program, output_place + 4,
                                         BPF_FUNC_KTIME_GET_NS)
                    binding = {
                        "instruction": output_place // 8,
                        "relocation_id": relocation["id"],
                        "binding_kind": (
                            "generated-bounded-memset-koperation-call-relocation"
                            if bounded_memset else
                            "generated-bounded-scalar-component-call-relocation"
                            if bounded_scalar is not None else
                            "generated-pointer-result-component-call-relocation"
                            if pointer_result else
                            "generated-component-call-relocation"),
                        "target_component_identity": provider["id"],
                        "original_call_site": source_place // 8,
                        "publication_requires_identity_bound_native_call": True,
                        "native_fallback": 0,
                    }
                    if bounded_memset:
                        binding.update({
                            "bounded_memory_kfunc_btf_id":
                                bounded_memset_kfunc_btf_id,
                            "bounded_memory_payload": bounded_memset_payload,
                            "bounded_memory_call_instruction":
                                bounded_memset_call_instruction,
                            "publication_retains_hash_bound_koperation": True,
                        })
                    elif bounded_scalar is not None:
                        binding.update(bounded_scalar_binding(
                            bounded_scalar, owner, output_start, output_place))
                    elif pointer_result:
                        binding.update({
                            "verifier_placeholder_identity":
                                pointer_result_word_identity
                                if source_place in arena_owned_return_places
                                else pointer_result_identity,
                            "arena_owned_return_model":
                                source_place in arena_owned_return_places,
                            "publication_requires_identity_bound_native_call": True,
                        })
                    calls.append(binding)
            elif kind == "R_BPF_64_32" and portal is not None:
                termination = nonreturning_koperation(portal)
                pointer_result = source_place in pointer_result_portal_places
                binding = {
                    "instruction": output_place // 8,
                    "relocation_id": relocation["id"],
                    "binding_kind": "generated-compiler-call-relocation",
                    "portal_index": portal["index"],
                    "portal_identity": portal["id"],
                    "provider_id": portal["provider_id"],
                    "provider_kind": portal["provider_kind"],
                    "descriptor_identities": portal["descriptor_identities"],
                    "native_fallback": 0,
                }
                if (compiler_barrier_entry is not None and
                        compiler_barrier_portal(portal)):
                    if (frame[owner["id"]] >=
                            UPSTREAM_MAX_CALL_FRAMES - 1):
                        cursor = compiler_barrier_slot_cursor[owner["id"]]
                        slot = compiler_barrier_slot_reservations[
                            owner["id"]][cursor]
                        compiler_barrier_slot_cursor[owner["id"]] = \
                            cursor + 1
                        site_insn = output_place // 8
                        slot_insn = slot // 8
                        forward = slot_insn - site_insn - 1
                        if not 0 <= forward < 1 << 15:
                            fail(
                                "compiler-barrier bridge exceeds BPF "
                                "jump range")
                        program[output_place:output_place + 8] = \
                            struct.pack("<BBhi", BPF_JA, 0, forward, 0)
                        program[slot:slot + 24] = \
                            compiler_barrier_koperation_sequence(
                                slot_insn, site_insn + 1,
                                compiler_barrier_kfunc_btf_id,
                                COMPILER_BARRIER_PAYLOAD)
                        compiler_barrier_kop_instruction_indices.append(
                            slot_insn + 1)
                        binding["binding_kind"] = \
                            ("generated-compiler-barrier-koperation-bridge"
                             "-relocation")
                        binding["koperation_payload"] = \
                            COMPILER_BARRIER_PAYLOAD
                        binding["compiler_barrier_bridge_slot_instruction"] = \
                            slot_insn
                    else:
                        displacement = (
                            compiler_barrier_entry - output_place // 8 - 1)
                        program[output_place] = BPF_CALL
                        program[output_place + 1] = BPF_PSEUDO_CALL << 4
                        struct.pack_into("<i", program, output_place + 4,
                                         displacement)
                        binding["binding_kind"] = \
                            "generated-compiler-barrier-koperation-call-" \
                            "relocation"
                        binding["koperation_payload"] = \
                            COMPILER_BARRIER_PAYLOAD
                elif source_place in terminal_effect_source_places:
                    binding["binding_kind"] = \
                        "generated-terminal-effect-koperation-call-relocation"
                    binding["source_relation_identity"] = \
                        selected_terminal_effects[owner["id"]][
                            "relation"]["identity"]
                elif compiler_only_barrier(portal):
                    # Empty inline asm constrains the source compiler only.
                    # The ordered BPF instruction stream has no runtime effect.
                    program[output_place:output_place + 8] = \
                        struct.pack("<BBhi", BPF_JA, 0, 0, 0)
                    continue
                elif pointer_result:
                    arena_result = source_place in strict_pointer_koperation_places
                    pointer_target = (pointer_result_word_entry
                                      if arena_result else pointer_result_entry)
                    displacement = (pointer_target - output_place) // 8 - 1
                    program[output_place] = BPF_CALL
                    program[output_place + 1] = BPF_PSEUDO_CALL << 4
                    struct.pack_into("<i", program, output_place + 4,
                                     displacement)
                    binding["binding_kind"] = \
                        "generated-pointer-result-koperation-call-relocation"
                    binding["verifier_placeholder_identity"] = \
                        (pointer_result_word_identity
                         if arena_result else pointer_result_identity)
                    binding["arena_owned_return_model"] = arena_result
                    binding["publication_requires_hash_bound_native_emit"] = True
                elif source_place in scalar_address_offset_portal_places:
                    program[output_place:output_place + 8] = bytes(
                        [BPF_MOV64_IMM]) + bytes(7)
                    binding["verifier_result_classification"] = \
                        "scalar-address-offset"
                    binding["verifier_placeholder"] = \
                        "BPF_MOV64_IMM"
                    binding["publication_requires_hash_bound_native_emit"] = True
                elif termination is None or source_place not in \
                        verifier_termination_places:
                    program[output_place] = BPF_CALL
                    program[output_place + 1] = 0
                    struct.pack_into("<i", program, output_place + 4,
                                     BPF_FUNC_KTIME_GET_NS)
                    if termination is not None:
                        binding["nonreturning_semantics"] = True
                        binding["verifier_placeholder"] = \
                            "BPF_FUNC_ktime_get_ns"
                        binding["native_emit_template"] = \
                            termination["template"]
                        binding["publication_requires_hash_bound_native_emit"] = \
                            True
                else:
                    stub = noreturn_termination_stubs.get(owner["id"])
                    if stub is None:
                        fail("verifier noreturn termination lacks a local stub")
                    displacement = bind_verifier_noreturn_stub(
                        program, output_place, stub["instruction"] * 8,
                        output_start,
                        output_start + packed_sizes[owner["id"]])
                    binding["binding_kind"] = \
                        "generated-noreturn-koperation-termination"
                    binding["verifier_placeholder"] = \
                        "BPF_JA-to-local-zero-result-exit"
                    binding["verifier_placeholder_identity"] = stub["identity"]
                    binding["verifier_termination_stub_instruction"] = \
                        stub["instruction"]
                    binding["verifier_termination_jump_displacement"] = \
                        displacement
                    binding["native_emit_template"] = termination["template"]
                    binding["publication_requires_hash_bound_native_emit"] = True
                    binding["publication_requires_stub_unreachable_after_emit"] = \
                        True
                calls.append(binding)
            elif kind == "R_BPF_64_64":
                if output_place + 16 > len(program) or program[output_place] != BPF_LDDW:
                    fail("canonical BPF address relocation is not LDDW")
                target, linker, addend = resolve_address_relocation(relocation)
                if target is not None and target.get("arena") != "successor-code":
                    address = symbol_runtime_offset(target, addend)
                    bounded_resource = (
                        target.get("arena") == "successor-constant" and
                        isinstance(target.get("bytes"), int) and
                        0 < target["bytes"] <=
                        VERIFIER_IMMUTABLE_RESOURCE_BYTES and
                        0 <= addend < target["bytes"])
                    slot = 2 if bounded_resource else 1
                    verifier_offset = addend if bounded_resource else address
                    program[output_place + 1] = (BPF_PSEUDO_MAP_VALUE << 4) | (
                        program[output_place + 1] & 15)
                    struct.pack_into("<i", program, output_place + 4, slot)
                    struct.pack_into("<i", program, output_place + 12,
                                     verifier_offset)
                    binding = {
                        "instruction": output_place // 8,
                        "relocation_id": relocation["id"],
                        "binding_kind": (
                            "upstream-bounded-immutable-resource-relocation"
                            if bounded_resource else
                            "upstream-map-value-relocation"),
                        "arena": ("upstream-verifier-immutable-resource-view"
                                  if bounded_resource else
                                  "successor-runtime-layout"),
                        "arena_slot": slot,
                        "arena_offset": verifier_offset,
                        "provider_id": target["id"],
                        "provider_addend": addend,
                    }
                    if bounded_resource:
                        binding.update({
                            "resource_identity": source_component.stable_id(
                                "upstream-verifier-immutable-resource-view-v1",
                                target["id"], target["bytes"], address),
                            "resource_bytes": target["bytes"],
                            "runtime_arena": "successor-runtime-layout",
                            "runtime_arena_slot": 1,
                            "runtime_arena_offset": address,
                            "publication_requires_identity_bound_native_address":
                                True,
                            "native_fallback": 0,
                        })
                        bounded_immutable_resources.append(binding)
                    addresses.append(binding)
                    if (target.get("section", "").startswith(".data..percpu") and
                            output_place >= 24 and
                            program[output_place - 8] == BPF_CALL):
                        call_instruction = output_place // 8 - 1
                        bindings = [value for value in calls
                                    if value["instruction"] == call_instruction]
                        binding = bindings[0] if len(bindings) == 1 else None
                        semantics = provider_semantics.get(
                            binding.get("provider_id")) if binding else None
                        arguments = (semantics.get("arguments")
                                     if isinstance(semantics, Mapping) else None)
                        input_instruction = call_instruction - 2
                        inputs = [value for value in addresses
                                  if value["instruction"] == input_instruction]
                        input_address = inputs[0] if len(inputs) == 1 else None
                        input_symbol = (all_symbols.get(
                            input_address.get("provider_id"))
                            if input_address else None)
                        input_offset = (input_address.get("arena_offset")
                                        if input_address else None)
                        frozen_result = None
                        if (isinstance(input_offset, int) and
                                input_offset + percpu_delta >= 0 and
                                input_offset + percpu_delta + 8 <=
                                len(runtime_image)):
                            frozen_result = struct.unpack_from(
                                "<Q", runtime_image,
                                input_offset + percpu_delta)[0]
                        if (binding is not None and
                                binding.get("provider_kind") ==
                                "verified-koperation-leaf" and
                                isinstance(semantics, Mapping) and
                                semantics.get("template") ==
                                "movq %gs:$1, $0" and
                                semantics.get("signature") == "i64(ptr)" and
                                isinstance(arguments, list) and
                                len(arguments) == 1 and
                                arguments[0].get("type") == "ptr" and
                                arguments[0].get("value_kind") == "dynamic" and
                                input_address is not None and
                                input_address.get("binding_kind") ==
                                "upstream-map-value-relocation" and
                                isinstance(input_symbol, Mapping) and
                                input_symbol.get("section", "").startswith(
                                    ".data..percpu") and
                                frozen_result == percpu_delta and
                                frozen_result <= 0x7fffffff):
                            program[output_place - 8:output_place] = bytes(
                                [BPF_MOV64_IMM, 0, 0, 0]) + struct.pack(
                                    "<i", frozen_result)
                            binding["binding_kind"] = \
                                "upstream-percpu-koperation-specialization"
                            binding["cpu"] = cpu
                            binding["verified_result"] = frozen_result
                            percpu_specializations.append({
                                "instruction": call_instruction,
                                "cpu": cpu,
                                "verified_result": frozen_result,
                                "portal_identity": binding["portal_identity"],
                                "provider_id": binding["provider_id"],
                                "descriptor_identity":
                                    semantics["descriptor_identity"],
                                "input_percpu_symbol_id": input_symbol["id"],
                                "output_percpu_symbol_id": target["id"],
                                "admission":
                                    "cpu-bound-frozen-gs-load-koperation-result",
                            })
                elif target is not None:
                    token = target["arena_offset"] // 8 + 1
                    program[output_place + 1] &= 15
                    struct.pack_into("<I", program, output_place + 4,
                                     token & 0xffffffff)
                    struct.pack_into("<I", program, output_place + 12,
                                     token >> 32)
                    addresses.append({
                        "instruction": output_place // 8,
                        "relocation_id": relocation["id"],
                        "binding_kind": "component-address-token",
                        "target_identity": target["id"],
                    })
                elif linker is not None and linker.get("kind") != \
                        "successor-computed-constant":
                    address = linker.get("virtual_offset")
                    if (not isinstance(address, int) or
                            not 0 <= address < runtime_image_bytes):
                        fail("generated linker pointer is outside runtime layout")
                    program[output_place + 1] = (BPF_PSEUDO_MAP_VALUE << 4) | (
                        program[output_place + 1] & 15)
                    struct.pack_into("<i", program, output_place + 4, 1)
                    struct.pack_into("<i", program, output_place + 12, address)
                    addresses.append({
                        "instruction": output_place // 8,
                        "relocation_id": relocation["id"],
                        "binding_kind": "generated-linker-map-value-relocation",
                        "arena": "successor-runtime-layout", "arena_slot": 1,
                        "arena_offset": address,
                        "provider_id": relocation.get("provider_id"),
                        "linker_kind": linker.get("kind"),
                    })
                elif linker is not None:
                    token = linker.get("value")
                    if not isinstance(token, int) or not 0 <= token < 1 << 64:
                        fail("generated linker constant is malformed")
                    program[output_place + 1] &= 15
                    struct.pack_into("<I", program, output_place + 4,
                                     token & 0xffffffff)
                    struct.pack_into("<I", program, output_place + 12,
                                     token >> 32)
                    addresses.append({
                        "instruction": output_place // 8,
                        "relocation_id": relocation["id"],
                        "binding_kind": "generated-linker-constant",
                        "value": token,
                        "provider_id": relocation.get("provider_id"),
                    })
                elif provider is not None or portal is not None:
                    token = (portal["index"] + 1 if portal is not None else
                             entry_offsets[provider["id"]] // 8 + 1)
                    program[output_place + 1] &= 15
                    struct.pack_into("<I", program, output_place + 4,
                                     token & 0xffffffff)
                    struct.pack_into("<I", program, output_place + 12,
                                     token >> 32)
                    addresses.append({
                        "instruction": output_place // 8,
                        "relocation_id": relocation["id"],
                        "binding_kind": ("portal-address-token" if portal
                                         else "component-address-token"),
                        "target_identity": (portal["id"] if portal else
                                            provider["id"]),
                    })
                else:
                    fail("canonical BPF address relocation has no admitted target: "
                         f"id={relocation.get('id')} symbol={relocation.get('symbol')} "
                         f"provider={relocation.get('provider_id')} "
                         f"provenance={relocation.get('provenance')}")
            else:
                fail("canonical BPF relocation is not upstream-JIT packable: "
                     f"kind={kind} id={relocation.get('id')} "
                     f"symbol={relocation.get('symbol')} "
                     f"provider={relocation.get('provider_id')} "
                     f"provenance={relocation.get('provenance')}")
    runtime_constant_projections = project_runtime_constants(
        program, selected, body_offsets, addresses, runtime_symbols,
        runtime_image, runtime_constant_relations)
    percpu_memory_reads = percpu_read_lowering.lower(
        program, calls, addresses, all_symbols, provider_semantics,
        cpu, percpu_delta, runtime_image_bytes)
    percpu_memory_writes = percpu_read_lowering.lower_stores(
        program, calls, addresses, all_symbols, provider_semantics,
        cpu, percpu_delta, runtime_image_bytes)
    percpu_atomic_updates = percpu_read_lowering.lower_increments(
        program, calls, addresses, all_symbols, provider_semantics,
        cpu, percpu_delta, runtime_image_bytes)
    lowered_percpu_instructions = {v["instruction"] for v in
        percpu_memory_reads + percpu_memory_writes + percpu_atomic_updates}
    for owner in selected:
        for relocation in owner_relocations[owner["id"]]:
            place = relocation["target_arena_offset"]
            output_instruction = (body_offsets[owner["id"]] + place -
                                  owner["arena_offset"]) // 8
            if output_instruction in lowered_percpu_instructions:
                pointer_result_portal_places.discard(place)

    def nearest_register_write_in_body(
            body: bytes, start: int, minimum: int,
            register: int) -> tuple[int, tuple[int, int, int, int]] | None:
        for index in range(start, minimum - 1, -1):
            instruction = struct.unpack_from("<BBhi", body, index * 8)
            instruction_class = instruction[0] & 0x07
            if ((instruction[0] in (BPF_CALL, 0x8d) and register <= 5) or
                    (instruction_class in (0, 1, 4, 7) and
                     instruction[1] & 15 == register)):
                return index, instruction
        return None

    def pointer_copy_is_integerized(body: bytes, initial: int,
                                    register: int) -> bool:
        count = len(body) // 8
        pending = [(initial + 1, 1 << register)]
        seen = set()
        integer_operations = {0x20, 0x30, 0x40, 0x50, 0x60,
                              0x70, 0x80, 0x90, 0xa0, 0xc0, 0xd0}
        while pending:
            index, aliases = pending.pop()
            state = (index, aliases)
            if state in seen or index == count or not aliases:
                continue
            seen.add(state)
            if not 0 <= index < count:
                fail("canonical BPF pointer copy escapes its component")
            offset = index * 8
            opcode = body[offset]
            registers = body[offset + 1]
            destination = registers & 15
            source = registers >> 4
            instruction_class = opcode & 0x07
            successors: list[tuple[int, int]] = []
            if instruction_class == 1:
                successors.append((index + 1,
                                   aliases & ~(1 << destination)))
            elif instruction_class in (2, 3):
                successors.append((index + 1, aliases))
            elif opcode == BPF_LDDW:
                successors.append((index + 2,
                                   aliases & ~(1 << destination)))
            elif instruction_class in (4, 7):
                operation = opcode & 0xf0
                if (operation in integer_operations and
                        (aliases & (1 << destination) or
                         opcode & 0x08 and aliases & (1 << source))):
                    return True
                updated = aliases & ~(1 << destination)
                if operation == 0xb0:
                    if opcode & 0x08 and aliases & (1 << source):
                        updated |= 1 << destination
                elif aliases & (1 << destination):
                    updated |= 1 << destination
                successors.append((index + 1, updated))
            elif opcode in (BPF_CALL, 0x8d):
                successors.append((index + 1, aliases & ~0x3f))
            elif instruction_class in (5, 6):
                if opcode != BPF_EXIT:
                    branch = index + 1 + struct.unpack_from(
                        "<h", body, offset + 2)[0]
                    successors.append((branch, aliases))
                    if opcode & 0xf0:
                        successors.append((index + 1, aliases))
            else:
                successors.append((index + 1, aliases))
            pending.extend(successors)
        return False

    guarded_conversions_by_alias: dict[str, list[Mapping[str, Any]]] = \
        collections.defaultdict(list)
    for relation in pointer_provenance.get(
            "guarded_pointer_integer_conversions", []):
        guarded_conversions_by_alias[relation["function"]].append(relation)

    def guarded_pointer_integer_candidate(
            owner: Mapping[str, Any], body: bytes, index: int,
            source: int) -> dict[str, Any] | None:
        """Match a packed pointer copy to its authenticated source conversion.

        The sidecar relation proves, in the source, that the converted
        parameter is non-NULL on every path that reaches the conversion. That
        is what makes the copied register a must-pointer here despite a NULL
        caller, which the call-forest lattice correctly refuses to conclude on
        its own. It is not what makes the projection safe: the packed guard is
        re-proved below against the canonical bytes, and
        ``bpf_projected_constant_is_unobservable`` carries the safety
        argument separately.
        """
        relations = [relation
                     for alias in owner.get("aliases", [])
                     for relation in guarded_conversions_by_alias.get(alias, [])]
        if len(relations) != 1:
            return None
        relation = relations[0]
        entry_register = relation["parameter_index"] + 1
        if not 1 <= entry_register <= 5:
            return None
        lineage = bpf_must_pointer_registers_before(
            code, owner, set(), set(), 1 << entry_register)
        place = owner["arena_offset"] + index * 8
        if not lineage.get(place, 0) & (1 << source):
            return None
        guard_index = bpf_nonnull_guard_reaches(
            body, lineage, owner["arena_offset"], index,
            relation["guard_lower_bound"])
        if guard_index is None:
            return None
        return {
            "place": place,
            "owner_component_identity": owner["id"],
            "source_pointer_load_place": None,
            "source_pointer_register": source,
            "source_pointer_provenance":
                "llvm-authenticated-guarded-pointer-integer",
            "source_pointer_argument_binding_identities": [],
            "source_relation_identity": relation["identity"],
            "source_relation": relation,
            "guard_instruction_offset": guard_index,
            "destination_register": body[index * 8 + 1] & 15,
            "original_instruction": bytes(body[index * 8:index * 8 + 8]),
        }

    owners_by_alias: dict[str, dict[str, Mapping[str, Any]]] = \
        collections.defaultdict(dict)
    for owner in selected:
        for alias in owner.get("aliases", []):
            owners_by_alias[alias][owner["id"]] = owner
    pointer_integer_relations_by_owner: dict[
        str, list[Mapping[str, Any]]] = collections.defaultdict(list)
    for relation in pointer_integer_relations:
        kind = relation.get("relation_kind")
        function = relation.get("function")
        identity = relation.get("identity")
        source_identity = relation.get("source_artifact_sha256")
        bits = relation.get("bits")
        constant = relation.get("constant")
        if (kind not in {"llvm-pointer-low-mask",
                         "llvm-immediate-pointer-tag",
                         "llvm-pointer-phi-sentinel"} or
                not isinstance(function, str) or not function or
                not isinstance(identity, str) or not identity or
                not isinstance(source_identity, str) or
                not source_identity.startswith("sha256:") or
                not isinstance(bits, int) or isinstance(bits, bool) or
                bits <= 0 or
                not isinstance(constant, int) or
                isinstance(constant, bool) or
                relation.get("fail_closed_on_ambiguity") is not True):
            fail("LLVM pointer-integer relation is malformed")
        owners = list(owners_by_alias.get(function, {}).values())
        if not owners:
            continue
        if len(owners) != 1:
            fail("LLVM pointer-integer relation owner is ambiguous")
        pointer_integer_relations_by_owner[owners[0]["id"]].append(
            relation)

    tagged_pointer_lineage_by_owner: dict[
        str, dict[int, tuple[frozenset[str], ...]]] = {}
    pointer_low_masks_by_owner: dict[
        str, dict[int, list[Mapping[str, Any]]]] = {}
    pointer_immediate_tag_candidates = []
    pointer_result_seed_places = (
        component_pointer_result_places | pointer_result_portal_places |
        strict_pointer_koperation_places)
    for owner in selected:
        relations = pointer_integer_relations_by_owner.get(owner["id"], [])
        if not relations:
            continue
        start = owner["arena_offset"]
        body = code[start:start + owner["bytes"]]
        low_masks: dict[int, list[Mapping[str, Any]]] = \
            collections.defaultdict(list)
        sentinels: dict[int, list[Mapping[str, Any]]] = \
            collections.defaultdict(list)
        immediate_tags: dict[int, list[Mapping[str, Any]]] = \
            collections.defaultdict(list)
        for relation in relations:
            constant = relation["constant"]
            if relation["bits"] != 64 or not -(1 << 31) <= constant < 1 << 31:
                continue
            if relation["relation_kind"] == "llvm-pointer-low-mask" and \
                    constant > 0:
                low_masks[constant].append(relation)
            elif relation["relation_kind"] == \
                    "llvm-pointer-phi-sentinel":
                sentinels[constant].append(relation)
            elif relation["relation_kind"] == \
                    "llvm-immediate-pointer-tag" and constant > 0:
                immediate_tags[constant].append(relation)
        if not low_masks and not immediate_tags:
            continue

        pointer_definitions: dict[int, list[str]] = {}
        for candidate in pointer_load_candidates:
            if candidate["owner_component_identity"] != owner["id"]:
                continue
            index = (candidate["place"] - start) // 8
            if index in pointer_definitions:
                fail("tagged-pointer load definition is duplicated")
            pointer_definitions[index] = [source_component.stable_id(
                "upstream-verifier-typed-pointer-load-v1", owner["id"],
                candidate["place"], candidate["original_instruction"])]

        pointer_result_definitions: dict[int, list[str]] = {}
        for place in sorted(pointer_result_seed_places):
            if not start <= place < start + owner["bytes"]:
                continue
            index = (place - start) // 8
            if body[index * 8] not in (BPF_CALL, 0x8d):
                fail("tagged-pointer result definition is not a call")
            pointer_result_definitions[index] = [source_component.stable_id(
                "upstream-verifier-tagged-pointer-call-result-v1",
                owner["id"], place, bytes(body[index * 8:index * 8 + 8]))]

        initial_definitions: dict[int, list[str]] = {}
        for binding in pointer_argument_bindings_by_callee[owner["id"]]:
            register = binding["argument_register"]
            initial_definitions.setdefault(register, []).append(
                binding["identity"])

        sentinel_definitions: dict[int, list[str]] = {}
        for index in range(owner["bytes"] // 8):
            opcode, _, offset, immediate = struct.unpack_from(
                "<BBhi", body, index * 8)
            matches = sentinels.get(immediate, [])
            if opcode == BPF_MOV64_IMM and not offset and matches:
                sentinel_definitions[index] = sorted(
                    relation["identity"] for relation in matches)

        tag_definitions: dict[int, list[str]] = {}
        while True:
            lineage = bpf_tagged_pointer_lineage_before(
                body, pointer_definitions, pointer_result_definitions,
                sentinel_definitions, tag_definitions,
                initial_definitions)
            added = False
            for index in range(owner["bytes"] // 8):
                opcode, registers, offset, immediate = struct.unpack_from(
                    "<BBhi", body, index * 8)
                matches = immediate_tags.get(immediate, [])
                before = lineage.get(index)
                destination = registers & 15
                if (index in tag_definitions or opcode != BPF_OR64_IMM or
                        offset or not matches or before is None or
                        not before[destination]):
                    continue
                tag_definitions[index] = sorted(
                    relation["identity"] for relation in matches)
                added = True
            if not added:
                break
        tagged_pointer_lineage_by_owner[owner["id"]] = lineage
        pointer_low_masks_by_owner[owner["id"]] = low_masks
        for index, relation_identities in tag_definitions.items():
            opcode, registers, _, immediate = struct.unpack_from(
                "<BBhi", body, index * 8)
            if opcode != BPF_OR64_IMM:
                fail("authenticated immediate pointer tag changed")
            destination = registers & 15
            pointer_immediate_tag_candidates.append({
                "place": start + index * 8,
                "owner_component_identity": owner["id"],
                "destination_register": destination,
                "tag": immediate,
                "source_relation_identities": relation_identities,
                "source_pointer_lineage_identities":
                    sorted(lineage[index][destination]),
                "original_instruction": bytes(body[index * 8:
                                                   index * 8 + 8]),
            })

    pointer_copy_scalarization_candidates = []
    pointer_alignment_mask_candidates = []
    pointer_tag_mask_candidates = []
    pointer_tag_merge_candidates = []
    loads_by_owner: dict[str, list[Mapping[str, Any]]] = \
        collections.defaultdict(list)
    for candidate in pointer_load_candidates:
        loads_by_owner[candidate["owner_component_identity"]].append(candidate)
    for owner in selected:
        start = owner["arena_offset"]
        body = code[start:start + owner["bytes"]]
        load_sources = {load["destination_register"]
                        for load in loads_by_owner[owner["id"]]}
        guarded_alias = any(guarded_conversions_by_alias.get(alias)
                            for alias in owner.get("aliases", []))
        for index in range(owner["bytes"] // 8):
            place = start + index * 8
            opcode, registers, offset, immediate = struct.unpack_from(
                "<BBhi", body, index * 8)
            if opcode != BPF_MOV64_REG or offset or immediate:
                continue
            destination = registers & 15
            source = registers >> 4
            tagged_lineage = tagged_pointer_lineage_by_owner.get(
                owner["id"], {}).get(index)
            if (source not in load_sources and not guarded_alias and
                    not (tagged_lineage and tagged_lineage[source]) and
                    not any(
                        pointer_argument_lineage[owner["id"]][
                            binding["argument_register"]].get(place, 0) &
                        (1 << source)
                        for binding in pointer_argument_bindings_by_callee[
                            owner["id"]])):
                continue
            if (not pointer_copy_is_integerized(body, index, destination) or
                    register_result_is_dereferenced(
                        owner, place, destination)):
                continue
            candidate = None
            for load in reversed(loads_by_owner[owner["id"]]):
                load_index = (load["place"] - start) // 8
                if (load_index >= index or
                        load["destination_register"] != source or
                        not instruction_dominates_in_body(
                            body, load_index, index) or
                        not register_survives_in_body(
                            body, load_index, index, source,
                            definition_at_first=True)):
                    continue
                candidate = {
                    "place": place,
                    "owner_component_identity": owner["id"],
                    "source_pointer_load_place": load["place"],
                    "source_pointer_register": source,
                    "source_pointer_provenance": "typed-pointer-load",
                    "source_pointer_argument_binding_identities": [],
                    "destination_register": destination,
                    "original_instruction": bytes(body[index * 8:
                                                       index * 8 + 8]),
                }
                break
            if candidate is None:
                if index + 1 >= owner["bytes"] // 8:
                    continue
                next_opcode, next_registers, next_offset, next_immediate = \
                    struct.unpack_from(
                    "<BBhi", body, (index + 1) * 8)
                if (next_opcode & 0x07 not in (4, 7) or
                        next_opcode & 0xf0 not in {
                            0x20, 0x30, 0x40, 0x50, 0x60,
                            0x70, 0x80, 0x90, 0xa0, 0xc0, 0xd0} or
                        next_registers & 15 != destination):
                    # An address conversion reaches its integer use through
                    # `add`, which this gate excludes because ordinary pointer
                    # arithmetic uses it too. The source relation names the
                    # conversion instead.
                    guarded = guarded_pointer_integer_candidate(
                        owner, body, index, source)
                    if guarded is None:
                        continue
                    pointer_copy_scalarization_candidates.append(guarded)
                    continue
                tagged_lineage = tagged_pointer_lineage_by_owner.get(
                    owner["id"], {}).get(index)
                low_mask_relations = pointer_low_masks_by_owner.get(
                    owner["id"], {}).get(next_immediate, [])
                if (next_opcode == BPF_AND64_IMM and not next_offset and
                        tagged_lineage is not None and
                        tagged_lineage[source] and low_mask_relations):
                    candidate = {
                        "place": place,
                        "owner_component_identity": owner["id"],
                        "source_pointer_load_place": None,
                        "source_pointer_register": source,
                        "source_pointer_provenance":
                            "llvm-authenticated-tagged-pointer",
                        "source_pointer_argument_binding_identities": [],
                        "source_pointer_lineage_identities":
                            sorted(tagged_lineage[source]),
                        "source_relation_identities": sorted(
                            relation["identity"]
                            for relation in low_mask_relations),
                        "pointer_mask": next_immediate,
                        "destination_register": destination,
                        "original_instruction": bytes(body[index * 8:
                                                           index * 8 + 8]),
                    }
                if candidate is not None:
                    pointer_copy_scalarization_candidates.append(candidate)
                    continue
                binding_identities = []
                source_pointer_entry_mask = 0
                for binding in pointer_argument_bindings_by_callee[
                        owner["id"]]:
                    register = binding["argument_register"]
                    lineage = pointer_argument_lineage[owner["id"]][register]
                    if lineage.get(place, 0) & (1 << source):
                        binding_identities.append(binding["identity"])
                        source_pointer_entry_mask |= 1 << register
                if not binding_identities:
                    guarded = guarded_pointer_integer_candidate(
                        owner, body, index, source)
                    if guarded is None:
                        continue
                    pointer_copy_scalarization_candidates.append(guarded)
                    continue
                candidate = {
                    "place": place,
                    "owner_component_identity": owner["id"],
                    "source_pointer_load_place": None,
                    "source_pointer_register": source,
                    "source_pointer_provenance":
                        "retained-call-forest-must-pointer",
                    "source_pointer_entry_mask":
                        source_pointer_entry_mask,
                    "source_pointer_argument_binding_identities":
                        sorted(binding_identities),
                    "destination_register": destination,
                    "original_instruction": bytes(body[index * 8:
                                                       index * 8 + 8]),
                }
            pointer_copy_scalarization_candidates.append(candidate)
        for index in range(1, owner["bytes"] // 8):
            place = start + index * 8
            opcode, registers, offset, immediate = struct.unpack_from(
                "<BBhi", body, index * 8)
            previous = struct.unpack_from("<BBhi", body, (index - 1) * 8)
            destination = registers & 15
            alignment = -immediate
            if (opcode != BPF_AND64_IMM or offset or
                    alignment < 2 or alignment & (alignment - 1) or
                    previous[0] != BPF_MOV64_REG or
                    previous[1] & 15 != destination or
                    previous[2:] != (0, 0) or
                    not register_result_is_dereferenced(
                        owner, place - 8, destination)):
                continue
            pointer_alignment_mask_candidates.append({
                "place": place,
                "owner_component_identity": owner["id"],
                "pointer_copy_place": place - 8,
                "destination_register": destination,
                "alignment": alignment,
                "original_instruction": bytes(body[index * 8:
                                                   index * 8 + 8]),
            })
        typed_pointer_loads = {
            (candidate["place"], candidate["destination_register"],
             candidate["source_register"])
            for candidate in loads_by_owner[owner["id"]]}
        for index in range(4, owner["bytes"] // 8):
            place = start + index * 8
            pointer_copy, dereference_copy, load, mask, merge = [
                struct.unpack_from("<BBhi", body, current * 8)
                for current in range(index - 4, index + 1)]
            pointer = pointer_copy[1] & 15
            base = pointer_copy[1] >> 4
            dereference = dereference_copy[1] & 15
            tag = load[1] & 15
            pointer_place = place - 32
            dereference_place = place - 24
            projected_pointer_pair = (
                pointer_copy ==
                (BPF_MOV64_REG, pointer | base << 4, 0, 0) and
                dereference_copy ==
                (BPF_MOV64_REG, dereference | base << 4, 0, 0))
            typed_pointer_pair = (
                pointer_copy[0] == BPF_LDX_DW and
                pointer_copy[1] == pointer | base << 4 and
                pointer_copy[3] == 0 and
                dereference_copy[0] == BPF_LDX_DW and
                dereference_copy[1] == dereference | base << 4 and
                dereference_copy[3] == 0 and
                (pointer_place, pointer, base) in typed_pointer_loads and
                (dereference_place, dereference, base) in typed_pointer_loads)
            if (not projected_pointer_pair and not typed_pointer_pair or
                    load[0] != BPF_LDX_DW or
                    load[1] != tag | dereference << 4 or
                    load[2] & 7 or load[3] or
                    mask[0] != BPF_AND64_IMM or
                    mask[1] & 15 != tag or mask[2] or
                    not 0 < mask[3] < 8 or
                    merge != (BPF_OR64_REG, tag | pointer << 4, 0, 0) or
                    len({pointer, base, dereference, tag}) != 4):
                continue
            pointer_tag_merge_candidates.append({
                "place": place,
                "owner_component_identity": owner["id"],
                "pointer_copy_place": place - 32,
                "pointer_load_place": place - 16,
                "destination_register": tag,
                "pointer_register": pointer,
                "alignment": 8,
                "mask": mask[3],
                "original_sequence": bytes(body[(index - 4) * 8:
                                                (index + 1) * 8]),
                "original_instruction": bytes(body[index * 8:
                                                   index * 8 + 8]),
            })

    seen_pointer_tag_masks = set()
    for candidate in pointer_alignment_mask_candidates:
        owner = selected_by_id[candidate["owner_component_identity"]]
        start = owner["arena_offset"]
        body = code[start:start + owner["bytes"]]
        copy_index = (candidate["pointer_copy_place"] - start) // 8
        _, copy_registers, _, _ = struct.unpack_from(
            "<BBhi", body, copy_index * 8)
        source = copy_registers >> 4
        alignment = candidate["alignment"]
        for index in range(copy_index + 2, owner["bytes"] // 8):
            opcode, registers, offset, immediate = struct.unpack_from(
                "<BBhi", body, index * 8)
            destination = registers & 15
            if (opcode != BPF_AND64_IMM or destination != source or offset or
                    immediate <= 0 or immediate & ~(alignment - 1) or
                    not instruction_dominates_in_body(
                        body, copy_index, index) or
                    not register_survives_in_body(
                        body, copy_index, index, source)):
                continue
            place = start + index * 8
            key = (owner["id"], place)
            if key in seen_pointer_tag_masks:
                continue
            seen_pointer_tag_masks.add(key)
            pointer_tag_mask_candidates.append({
                "place": place,
                "owner_component_identity": owner["id"],
                "aligned_pointer_copy_place": candidate["pointer_copy_place"],
                "destination_register": destination,
                "alignment": alignment,
                "mask": immediate,
                "original_instruction": bytes(body[index * 8:
                                                   index * 8 + 8]),
            })

    quiescent_retry_chunks = []
    quiescent_retry_backedges: set[int] = set()
    quiescent_retry_components: set[str] = set()
    for relation in pointer_provenance["quiescent_retry_chunks"]:
        owners = [owner for owner in selected
                  if relation["function"] in owner.get("aliases", [])]
        if not owners:
            continue
        if len(owners) != 1:
            fail("LLVM quiescent-retry component is not unique")
        owner = owners[0]
        if owner["id"] in quiescent_retry_components:
            fail("LLVM quiescent-retry component is duplicated")
        output_start = body_offsets[owner["id"]]
        body = bytes(program[output_start:
                             output_start + owner["bytes"]])
        authenticated = llvm_quiescent_retry_chunk(
            body, owner, relation, pointer_provenance["sidecar_sha256"],
            pointer_provenance["llvm_sha256"])
        local_backedges = authenticated.pop("backedge_instructions")
        global_backedges = [output_start // 8 + value
                            for value in local_backedges]
        if quiescent_retry_backedges & set(global_backedges):
            fail("LLVM quiescent-retry backedge is duplicated")
        quiescent_retry_backedges.update(global_backedges)
        quiescent_retry_components.add(owner["id"])
        local_instruction_fields = (
            "loop_start_instruction", "retry_gate_instruction",
            "counter_initialization_instruction",
            "counter_increment_instruction",
            "counter_spill_store_instruction",
            "counter_spill_reload_instruction",
        )
        for field in local_instruction_fields:
            if authenticated[field] is not None:
                authenticated[field] += output_start // 8
        authenticated["counter_increment_instructions"] = [
            output_start // 8 + value
            for value in authenticated["counter_increment_instructions"]]
        quiescent_retry_chunks.append({
            **authenticated,
            "backedge_instructions": global_backedges,
        })

    nested_countdown_call_inlinings = \
        authenticate_nested_countdown_call_inlinings(
            bytes(program), selected, entry_offsets, body_offsets, calls,
            pointer_provenance["constant_countdown_loops"],
            pointer_provenance["sidecar_sha256"],
            pointer_provenance["llvm_sha256"])
    inlined_constant_countdown_projections = \
        project_inlined_constant_countdown_loops(
            program, selected, entry_offsets, body_offsets,
            pointer_provenance["constant_countdown_loops"],
            quiescent_retry_backedges, pointer_provenance["sidecar_sha256"],
            pointer_provenance["llvm_sha256"])
    inlined_constant_countdown_backedges = {
        projection["backedge_instruction"]
        for projection in inlined_constant_countdown_projections}
    constant_countdown_projections = project_constant_countdown_loops(
        program, selected, entry_offsets, body_offsets, calls,
        pointer_provenance["constant_countdown_loops"],
        quiescent_retry_backedges | inlined_constant_countdown_backedges,
        pointer_provenance["sidecar_sha256"],
        pointer_provenance["llvm_sha256"])
    constant_countdown_projections.extend(
        inlined_constant_countdown_projections)
    constant_countdown_projections.sort(
        key=lambda value: value["backedge_instruction"])
    enclosing_countdown_cycle_projections = \
        project_enclosing_countdown_cycles(
            program, selected, body_offsets,
            pointer_provenance["constant_countdown_loops"],
            constant_countdown_projections,
            quiescent_retry_backedges | {
                projection["backedge_instruction"]
                for projection in constant_countdown_projections},
            pointer_provenance["sidecar_sha256"],
            pointer_provenance["llvm_sha256"])
    constant_countdown_backedges = {
        projection["backedge_instruction"]
        for projection in constant_countdown_projections} | {
            projection["backedge_instruction"]
            for projection in enclosing_countdown_cycle_projections}

    mutable_retry_specializations = []
    mutable_retry_backedges: set[int] = set()
    mutable_retry_relations = [
        record for record in pointer_provenance.get(
            "mutable_propagations", [])
        if record.get("relation_kind") ==
        "source-mutable-object-propagation"]
    for relation in mutable_retry_relations:
        owners = [owner for owner in selected
                  if relation["function"] in owner.get("aliases", [])]
        if not owners:
            continue
        if len(owners) != 1:
            fail("authenticated mutable retry component is not unique")
        matches = []
        for owner in owners:
            output_start = body_offsets[owner["id"]]
            body = bytes(program[output_start:
                                 output_start + owner["bytes"]])
            for backedge in range(8, len(body) // 8):
                if output_start // 8 + backedge in \
                        (quiescent_retry_backedges |
                         constant_countdown_backedges):
                    continue
                countdown = bpf_mutable_retry_countdown(
                    body, backedge, relation["maximum_loop_retries"])
                if countdown is not None:
                    matches.append((owner, body, backedge, *countdown))
        if len(matches) != 1:
            fail("authenticated mutable retry countdown is not unique")
        owner, body, backedge, counter, initialization, loop_start = matches[0]
        output_start = body_offsets[owner["id"]]
        initialization_place = output_start + initialization * 8
        tail_length = 5 if body[backedge * 8] == 0x56 else 9
        tail_place = output_start + (backedge + 1 - tail_length) * 8
        original_initialization = bytes(
            program[initialization_place:initialization_place + 8])
        original_tail = bytes(program[tail_place:tail_place + tail_length * 8])
        init_opcode, init_registers, init_offset, _budget = struct.unpack(
            "<BBhi", original_initialization)
        specialized_initialization = struct.pack(
            "<BBhi", init_opcode, init_registers, init_offset, 0)
        program[initialization_place:initialization_place + 8] = \
            specialized_initialization
        global_backedge = output_start // 8 + backedge
        if global_backedge in mutable_retry_backedges:
            fail("authenticated mutable retry backedge is duplicated")
        mutable_retry_backedges.add(global_backedge)
        original = original_initialization + original_tail
        specialized = specialized_initialization + original_tail
        mutable_retry_specializations.append({
            "identity": source_component.stable_id(
                "upstream-verifier-source-mutable-retry-countdown-v1",
                relation["identity"], owner["id"], backedge,
                original, specialized),
            "source_relation_identity": relation["identity"],
            "source_function": relation["function"],
            "component_identity": owner["id"],
            "instruction": tail_place // 8,
            "loop_start_instruction": output_start // 8 + loop_start,
            "backedge_instruction": global_backedge,
            "counter_initialization_instruction":
                initialization_place // 8,
            "counter_register": counter,
            "authenticated_maximum_loop_retries":
                relation["maximum_loop_retries"],
            "verifier_retry_iterations": 0,
            "verifier_body_executions": 1,
            "original_canonical_bpf_sha256":
                source_component.sha256_bytes(original),
            "verifier_specialized_bpf_sha256":
                source_component.sha256_bytes(specialized),
            "verifier_projection":
                "single-pass-authenticated-mutable-retry-countdown",
            "publication_requires_identity_bound_native_retry_restoration":
                True,
            "native_fallback": 0,
        })

    retry_loop_specializations = []
    for owner in selected:
        output_start = body_offsets[owner["id"]]
        body = bytes(program[output_start:
                             output_start + owner["bytes"]])
        count = len(body) // 8
        candidates = []
        for backedge in range(1, count):
            opcode, _, offset, immediate = struct.unpack_from(
                "<BBhi", body, backedge * 8)
            if opcode != BPF_JA or immediate or offset >= 0:
                continue
            if output_start // 8 + backedge in (
                    quiescent_retry_backedges |
                    constant_countdown_backedges):
                continue
            previous = struct.unpack_from(
                "<BBhi", body, (backedge - 1) * 8)
            conditional_exit = (
                previous[0] & 0x07 in (5, 6) and
                previous[0] not in (BPF_CALL, BPF_EXIT, BPF_JA) and
                previous[0] & 0xf0 != 0 and previous[2:] == (1, 0))
            replaceable_reload = (
                previous[0] != BPF_LDDW and
                previous[0] & 0x07 in (0, 1, 4, 7))
            if not conditional_exit and not replaceable_reload:
                continue
            loop_start = backedge + 1 + offset
            if not 0 <= loop_start < backedge:
                fail("canonical BPF retry backedge escapes its component")
            counter = None
            counter_initialization = None
            patch_initialization = False
            for index in range(loop_start - 1, -1, -1):
                instruction = struct.unpack_from("<BBhi", body, index * 8)
                register = instruction[1] & 15
                expected = 1 if conditional_exit else 0
                if (instruction !=
                        (BPF_MOV64_IMM, register, 0, expected) or
                        not 6 <= register <= 9 or
                        not instruction_dominates_in_body(
                            body, index, backedge)):
                    continue
                unavailable = False
                end = backedge if conditional_exit else backedge - 1
                for place in range(index + 1, end):
                    current = struct.unpack_from(
                        "<BBhi", body, place * 8)
                    if conditional_exit:
                        instruction_class = current[0] & 0x07
                        used = (instruction_class in (0, 1, 4, 7) and
                                current[1] & 15 == register)
                    else:
                        used = (current[1] & 15 == register or
                                current[1] >> 4 == register)
                    if used:
                        unavailable = True
                        break
                if not unavailable:
                    counter = register
                    counter_initialization = index
                    patch_initialization = not conditional_exit
                    break
            if counter is not None:
                candidates.append((backedge, counter,
                                   counter_initialization,
                                   patch_initialization))
        for backedge, counter, initialization, patch_initialization in \
                candidates:
            place = output_start + (backedge - 1) * 8
            initialization_place = output_start + initialization * 8
            original_initialization = bytes(
                program[initialization_place:initialization_place + 8])
            original_tail = bytes(program[place:place + 16])
            branch_offset = struct.unpack_from("<h", original_tail, 10)[0]
            if patch_initialization:
                struct.pack_into("<BBhi", program, initialization_place,
                                 BPF_MOV64_IMM, counter, 0, 1)
            struct.pack_into("<BBhi", program, place,
                             BPF_ADD64_IMM, counter, 0, -1)
            struct.pack_into("<BBhi", program, place + 8,
                             BPF_JNE_IMM, counter, branch_offset, 0)
            specialized_initialization = bytes(
                program[initialization_place:initialization_place + 8])
            specialized_tail = bytes(program[place:place + 16])
            original = original_initialization + original_tail
            specialized = specialized_initialization + specialized_tail
            retry_loop_specializations.append({
                "identity": source_component.stable_id(
                    "upstream-verifier-single-retry-loop-v1", owner["id"],
                    backedge, original, specialized),
                "component_identity": owner["id"],
                "instruction": place // 8,
                "counter_initialization_instruction":
                    initialization_place // 8,
                "counter_register": counter,
                "verifier_retry_iterations": 1,
                "original_canonical_bpf_sha256":
                    source_component.sha256_bytes(original),
                "verifier_specialized_bpf_sha256":
                    source_component.sha256_bytes(specialized),
                "verifier_projection": (
                    "zero-preserving-single-retry-or-failure"
                    if patch_initialization else
                    "single-retry-or-failure"),
                "publication_requires_identity_bound_native_retry_restoration":
                    True,
                "native_fallback": 0,
            })

    scalar_retry_calls: dict[
        int, tuple[Mapping[str, Any], str, int, str]] = {}
    sret_retry_calls: dict[
        int, tuple[Mapping[str, Any], str, int, str]] = {}
    for binding in calls:
        result = verified_koperation_retry_result(binding, provider_semantics)
        instruction = binding.get("instruction")
        if result is not None:
            if (not isinstance(instruction, int) or
                    instruction in scalar_retry_calls):
                fail("verified KOperation retry result binding is ambiguous")
            scalar_retry_calls[instruction] = (binding, *result)
        result = verified_koperation_sret_retry_result(
            binding, provider_semantics)
        if result is not None:
            if (not isinstance(instruction, int) or
                    instruction in sret_retry_calls):
                fail("verified KOperation sret retry binding is ambiguous")
            sret_retry_calls[instruction] = (binding, *result)

    conditional_retry_specializations = []
    def cfg_reachable_without_conditional_backedges(
            body: bytes, suppressed: set[int]) -> bool:
        count = len(body) // 8
        instruction_starts = set(range(count))
        instruction_starts -= {
            index + 1 for index in range(count)
            if body[index * 8] == BPF_LDDW and index + 1 < count}
        pending = [0]
        reachable = set()
        while pending:
            index = pending.pop()
            if index in reachable or index == count:
                continue
            if index not in instruction_starts:
                return False
            reachable.add(index)
            opcode = body[index * 8]
            if index in suppressed:
                successors = [index + 1]
            elif opcode == BPF_EXIT:
                successors = []
            elif opcode == BPF_LDDW:
                successors = [index + 2]
            elif opcode & 0x07 in (5, 6) and opcode != BPF_CALL:
                branch = index + 1 + struct.unpack_from(
                    "<h", body, index * 8 + 2)[0]
                successors = [branch]
                if opcode & 0xf0:
                    successors.append(index + 1)
            else:
                successors = [index + 1]
            if any(not 0 <= successor <= count for successor in successors):
                return False
            pending.extend(successors)
        return reachable == instruction_starts

    for owner in selected:
        output_start = body_offsets[owner["id"]]
        body = bytes(program[output_start:
                             output_start + owner["bytes"]])
        count = len(body) // 8
        candidates = []
        for backedge in range(1, count):
            opcode, registers, offset, immediate = struct.unpack_from(
                "<BBhi", body, backedge * 8)
            if (opcode & 0x07 not in (5, 6) or
                    opcode in (BPF_CALL, BPF_EXIT, BPF_JA) or
                    offset >= 0):
                continue
            if output_start // 8 + backedge in (
                    mutable_retry_backedges | quiescent_retry_backedges |
                    constant_countdown_backedges):
                continue
            register_condition = bool(opcode & 0x08)
            if (register_condition and
                    (opcode != BPF_JGE_REG or registers >> 4 != 0)):
                continue
            loop_start = backedge + 1 + offset
            previous = struct.unpack_from(
                "<BBhi", body, (backedge - 1) * 8)
            condition = registers & 15
            state_reload = None
            copied_state_reload = False
            normalized_state_reload = False
            interleaved_state_reload = False
            call_result_retry = verified_koperation_result_retry_latch(
                body, backedge, output_start // 8, scalar_retry_calls)
            sret_result_retry = verified_koperation_sret_result_retry_latch(
                body, backedge, output_start // 8, sret_retry_calls)
            if call_result_retry is not None:
                state_reload = backedge - 2
            elif sret_result_retry is not None:
                state_reload = backedge - 1
            elif (previous[0] in (BPF_LDX_W, BPF_LDX_DW) and
                    previous[1] & 15 == condition):
                state_reload = backedge - 1
            elif (backedge >= 2 and previous[0] == BPF_AND64_IMM and
                  previous[1] & 15 == condition):
                reload = struct.unpack_from(
                    "<BBhi", body, (backedge - 2) * 8)
                if (reload[0] in (BPF_LDX_W, BPF_LDX_DW) and
                        reload[1] & 15 == condition and
                        reload[1] >> 4 != 10):
                    state_reload = backedge - 2
                elif backedge >= 3:
                    copy = reload
                    reload = struct.unpack_from(
                        "<BBhi", body, (backedge - 3) * 8)
                    source = copy[1] >> 4
                    if (copy == (BPF_MOV64_REG,
                                 condition | source << 4, 0, 0) and
                            source != condition and
                            reload[0] in (BPF_LDX_W, BPF_LDX_DW) and
                            reload[1] & 15 == source):
                        state_reload = backedge - 3
                        copied_state_reload = True
            elif (backedge >= 4 and
                  previous == (BPF_RSH64_IMM, condition, 0, 32)):
                shift = struct.unpack_from(
                    "<BBhi", body, (backedge - 2) * 8)
                copy = struct.unpack_from(
                    "<BBhi", body, (backedge - 3) * 8)
                source = copy[1] >> 4
                if (shift == (BPF_LSH64_IMM, condition, 0, 32) and
                        copy == (BPF_MOV64_REG,
                                 condition | source << 4, 0, 0) and
                        source != condition):
                    for index in range(backedge - 4, loop_start - 1, -1):
                        current = struct.unpack_from(
                            "<BBhi", body, index * 8)
                        instruction_class = current[0] & 0x07
                        writes_source = (
                            (current[0] in (BPF_CALL, 0x8d) and source <= 5) or
                            (instruction_class in (0, 1, 4, 7) and
                             current[1] & 15 == source))
                        if not writes_source:
                            continue
                        if (current[0] in (BPF_LDX_W, BPF_LDX_DW) and
                                current[1] & 15 == source):
                            state_reload = index
                            normalized_state_reload = True
                        break
            if state_reload is None and not register_condition:
                mask_write = nearest_register_write_in_body(
                    body, backedge - 1, loop_start, condition)
                if (mask_write is not None and
                        mask_write[0] < backedge - 1 and
                        mask_write[1][0] == BPF_AND64_IMM):
                    copy_write = nearest_register_write_in_body(
                        body, mask_write[0] - 1, loop_start, condition)
                    if copy_write is not None:
                        source = copy_write[1][1] >> 4
                        if (copy_write[1] ==
                                (BPF_MOV64_REG,
                                 condition | source << 4, 0, 0) and
                                source != condition):
                            reload_write = nearest_register_write_in_body(
                                body, copy_write[0] - 1,
                                loop_start, source)
                            if (reload_write is not None and
                                    reload_write[1][0] in
                                    (BPF_LDX_W, BPF_LDX_DW)):
                                state_reload = reload_write[0]
                                interleaved_state_reload = True
            if (not 0 <= loop_start < backedge or
                    state_reload is None or
                    not any(body[index * 8] == BPF_CALL
                            for index in range(loop_start, backedge))):
                continue
            if register_condition:
                reload = struct.unpack_from(
                    "<BBhi", body, state_reload * 8)
                timer_call = (struct.unpack_from(
                    "<BBhi", body, (backedge - 2) * 8)
                    if backedge >= 2 else None)
                if (state_reload != backedge - 1 or
                        reload[1] >> 4 != 10 or
                        timer_call != (BPF_CALL, 0, 0,
                                       BPF_FUNC_KTIME_GET_NS)):
                    continue
            companion = None
            if backedge + 1 < count:
                following = struct.unpack_from(
                    "<BBhi", body, (backedge + 1) * 8)
                if following[0] == BPF_JA and following[2] < 0:
                    companion = backedge + 1
            if copied_state_reload and companion is None:
                continue
            if register_condition and companion is not None:
                continue
            if interleaved_state_reload and companion is not None:
                continue
            if ((call_result_retry is not None or
                 sret_result_retry is not None) and companion is not None):
                continue
            candidates.append((backedge, condition, companion, offset,
                               state_reload, copied_state_reload,
                               register_condition, normalized_state_reload,
                               interleaved_state_reload, call_result_retry,
                               sret_result_retry))
        accepted: set[int] = set()
        for (backedge, condition, companion, inner_offset, state_reload,
             copied_state_reload, register_condition,
             normalized_state_reload, interleaved_state_reload,
             call_result_retry, sret_result_retry) in candidates:
            if companion is not None and not copied_state_reload:
                frame_counter = (state_reload == backedge - 1 and
                                 body[state_reload * 8 + 1] >> 4 == 10)
                if frame_counter:
                    state_offset = struct.unpack_from(
                        "<h", body, state_reload * 8 + 2)[0]
                    stores = range(backedge - 2, 0, -1)
                elif backedge >= 4:
                    state_offset = struct.unpack_from(
                        "<h", body, (backedge - 4) * 8 + 2)[0]
                    stores = (backedge - 4,)
                else:
                    continue
                initialization = None
                counter_register = None
                for store in stores:
                    current = struct.unpack_from(
                        "<BBhi", body, store * 8)
                    if (current[0] in (BPF_STX_DW,) and
                            current[1] & 15 == 10 and
                            current[2] == state_offset):
                        source = current[1] >> 4
                        initializer = struct.unpack_from(
                            "<BBhi", body, (store - 1) * 8)
                        if ((6 <= source <= 9 if frame_counter else
                             1 <= source <= 9) and
                                initializer[1] & 15 == source and
                                initializer[0] & 0x07 in (4, 7) and
                                (not frame_counter or
                                 instruction_dominates_in_body(
                                     body, store - 1, backedge))):
                            initialization = store - 1
                            counter_register = source
                        break
                tail_start = backedge - 3
                if initialization is None or tail_start < 0:
                    continue
                original_initialization = bytes(
                    body[initialization * 8:(initialization + 1) * 8])
                original_tail = bytes(
                    body[tail_start * 8:(companion + 1) * 8])
                specialized_initialization = struct.pack(
                    "<BBhi", BPF_MOV64_IMM, counter_register, 0, 2)
                specialized_tail = b"".join((
                    struct.pack("<BBhi", BPF_LDX_DW,
                                condition | 10 << 4, state_offset, 0),
                    struct.pack("<BBhi", BPF_ADD64_IMM,
                                condition, 0, -1),
                    struct.pack("<BBhi", BPF_STX_DW,
                                10 | condition << 4, state_offset, 0),
                    struct.pack("<BBhi", BPF_JEQ_IMM, condition,
                                inner_offset, 1),
                    struct.pack("<BBhi", BPF_JEQ_IMM, condition,
                                struct.unpack_from(
                                    "<h", body, companion * 8 + 2)[0], 0),
                ))
                trial = bytearray(body)
                trial[initialization * 8:(initialization + 1) * 8] = \
                    specialized_initialization
                trial[tail_start * 8:(companion + 1) * 8] = specialized_tail
                if not cfg_reachable_without_conditional_backedges(
                        bytes(trial), set()):
                    continue
                initialization_place = output_start + initialization * 8
                tail_place = output_start + tail_start * 8
                program[initialization_place:initialization_place + 8] = \
                    specialized_initialization
                program[tail_place:tail_place + len(specialized_tail)] = \
                    specialized_tail
                original = original_initialization + original_tail
                specialized = specialized_initialization + specialized_tail
                conditional_retry_specializations.append({
                    "identity": source_component.stable_id(
                        "upstream-verifier-paired-retry-loop-v1",
                        owner["id"], backedge, original, specialized),
                    "component_identity": owner["id"],
                    "instruction": tail_place // 8,
                    "conditional_backedge_instruction":
                        output_start // 8 + backedge,
                    "companion_backedge_instruction":
                        output_start // 8 + companion,
                    "counter_initialization_instruction":
                        initialization_place // 8,
                    "counter_register": counter_register,
                    "state_offset": state_offset,
                    "verifier_retry_iterations": 2,
                    "original_canonical_bpf_sha256":
                        source_component.sha256_bytes(original),
                    "verifier_specialized_bpf_sha256":
                        source_component.sha256_bytes(specialized),
                    "verifier_projection": "paired-bounded-retry",
                    "publication_requires_identity_bound_native_retry_restoration":
                        True,
                    "native_fallback": 0,
                })
                continue
            suppressed = {backedge}
            if not cfg_reachable_without_conditional_backedges(
                    body, accepted | suppressed):
                continue
            accepted.update(suppressed)
            place = output_start + backedge * 8
            size = 8
            original = bytes(program[place:place + size])
            specialized = bytes([
                BPF_MOV64_REG, condition | condition << 4,
                0, 0, 0, 0, 0, 0])
            program[place:place + size] = specialized
            retry_sequence_metadata = {}
            if call_result_retry is not None:
                binding, result_abi, result_mask, descriptor_identity = \
                    call_result_retry
                sequence_start = output_start + state_reload * 8
                original_sequence = bytes(
                    body[state_reload * 8:(backedge + 1) * 8])
                specialized_sequence = bytes(
                    program[sequence_start:place + size])
                identity = source_component.stable_id(
                    "upstream-verifier-koperation-result-retry-loop-v1",
                    owner["id"], backedge, state_reload,
                    binding["relocation_id"], binding["portal_identity"],
                    binding["provider_id"], descriptor_identity,
                    result_abi, result_mask, original_sequence,
                    specialized_sequence)
                retry_sequence_metadata = {
                    "condition_call_instruction":
                        output_start // 8 + state_reload,
                    "condition_mask_instruction":
                        output_start // 8 + backedge - 1,
                    "condition_portal_identity": binding["portal_identity"],
                    "condition_provider_id": binding["provider_id"],
                    "condition_relocation_id": binding["relocation_id"],
                    "condition_descriptor_identity": descriptor_identity,
                    "condition_result_abi": result_abi,
                    "condition_result_mask": result_mask,
                    "verifier_condition_sequence_before_sha256":
                        source_component.sha256_bytes(original_sequence),
                    "verifier_condition_sequence_after_sha256":
                        source_component.sha256_bytes(specialized_sequence),
                }
            elif sret_result_retry is not None:
                (binding, result_abi, result_mask, descriptor_identity,
                 frame_pointer, frame_offset, loop_start) = sret_result_retry
                sequence_start = output_start + loop_start * 8
                original_sequence = bytes(
                    body[loop_start * 8:(backedge + 1) * 8])
                specialized_sequence = bytes(
                    program[sequence_start:place + size])
                identity = source_component.stable_id(
                    "upstream-verifier-koperation-sret-result-retry-loop-v1",
                    owner["id"], backedge, loop_start,
                    frame_pointer, frame_offset,
                    binding["relocation_id"], binding["portal_identity"],
                    binding["provider_id"], descriptor_identity,
                    result_abi, result_mask, original_sequence,
                    specialized_sequence)
                retry_sequence_metadata = {
                    "condition_call_instruction":
                        output_start // 8 + backedge - 2,
                    "condition_result_load_instruction":
                        output_start // 8 + backedge - 1,
                    "condition_retry_target_instruction":
                        output_start // 8 + loop_start,
                    "condition_frame_pointer_instruction":
                        output_start // 8 + frame_pointer,
                    "condition_frame_base_offset": frame_offset,
                    "condition_frame_bytes": 8,
                    "condition_result_field_offset": 0,
                    "condition_result_field_bytes": 1,
                    "condition_portal_identity": binding["portal_identity"],
                    "condition_provider_id": binding["provider_id"],
                    "condition_relocation_id": binding["relocation_id"],
                    "condition_descriptor_identity": descriptor_identity,
                    "condition_result_abi": result_abi,
                    "condition_result_mask": result_mask,
                    "verifier_condition_sequence_before_sha256":
                        source_component.sha256_bytes(original_sequence),
                    "verifier_condition_sequence_after_sha256":
                        source_component.sha256_bytes(specialized_sequence),
                }
            else:
                identity = source_component.stable_id(
                    "upstream-verifier-conditional-retry-loop-v1",
                    owner["id"], backedge, original, specialized)
            conditional_retry_specializations.append({
                "identity": identity,
                "component_identity": owner["id"],
                "instruction": place // 8,
                "companion_backedge_instruction": (
                    output_start // 8 + companion
                    if companion is not None else None),
                "state_reload_instruction":
                    output_start // 8 + state_reload,
                "condition_register": condition,
                **({"condition_source_register":
                    body[backedge * 8 + 1] >> 4}
                   if register_condition else {}),
                **retry_sequence_metadata,
                "original_canonical_bpf_sha256":
                    source_component.sha256_bytes(original),
                "verifier_specialized_bpf_sha256":
                    source_component.sha256_bytes(specialized),
                "verifier_projection": (
                    "single-verified-koperation-result-retry"
                    if call_result_retry is not None else
                    "single-verified-koperation-sret-status-retry"
                    if sret_result_retry is not None else
                    "single-register-conditional-retry"
                    if register_condition else
                    "single-normalized-conditional-retry"
                    if normalized_state_reload else
                    "single-interleaved-conditional-retry"
                    if interleaved_state_reload else
                    "single-conditional-retry"),
                "publication_requires_identity_bound_native_retry_restoration":
                    True,
                "native_fallback": 0,
            })

    nested_retry_specializations = []
    existing_retry_backedges = {
        value["instruction"] + 1 for value in retry_loop_specializations} | {
        value["backedge_instruction"]
        for value in mutable_retry_specializations} | \
        quiescent_retry_backedges | constant_countdown_backedges
    for owner in selected:
        paired = [value for value in conditional_retry_specializations
                  if value["component_identity"] == owner["id"] and
                  value["verifier_projection"] == "paired-bounded-retry"]
        if not paired:
            continue
        output_start = body_offsets[owner["id"]]
        body = bytes(program[output_start:
                             output_start + owner["bytes"]])
        count = len(body) // 8
        for backedge in range(4, count):
            opcode, _, offset, immediate = struct.unpack_from(
                "<BBhi", body, backedge * 8)
            if (opcode != BPF_JA or immediate or offset >= 0 or
                    output_start // 8 + backedge in
                    existing_retry_backedges):
                continue
            loop_start = backedge + 1 + offset
            previous = struct.unpack_from(
                "<BBhi", body, (backedge - 1) * 8)
            if (not 0 <= loop_start < backedge or
                    previous[0] not in (BPF_LDX_W, BPF_LDX_DW) or
                    previous[1] >> 4 != 10 or
                    not any(body[index * 8] == BPF_CALL
                            for index in range(loop_start, backedge))):
                continue
            candidates = [value for value in paired
                          if value["counter_initialization_instruction"] <
                          output_start // 8 + loop_start]
            if not candidates:
                continue
            counter = max(
                candidates,
                key=lambda value: value["counter_initialization_instruction"])
            state_offset = counter["state_offset"]
            condition = previous[1] & 15
            tail_start = backedge - 4
            branch_offset = loop_start - (backedge - 1) - 1
            original = bytes(body[tail_start * 8:(backedge + 1) * 8])
            specialized = b"".join((
                struct.pack("<BBhi", BPF_LDX_DW,
                            condition | 10 << 4, state_offset, 0),
                struct.pack("<BBhi", BPF_ADD64_IMM, condition, 0, -1),
                struct.pack("<BBhi", BPF_STX_DW,
                            10 | condition << 4, state_offset, 0),
                struct.pack("<BBhi", BPF_JNE_IMM, condition,
                            branch_offset, 0),
                struct.pack("<BBhi", BPF_MOV64_REG,
                            condition | condition << 4, 0, 0),
            ))
            trial = bytearray(body)
            trial[tail_start * 8:(backedge + 1) * 8] = specialized
            if not cfg_reachable_without_conditional_backedges(
                    bytes(trial), set()):
                continue
            place = output_start + tail_start * 8
            program[place:place + len(specialized)] = specialized
            nested_retry_specializations.append({
                "identity": source_component.stable_id(
                    "upstream-verifier-nested-retry-loop-v1",
                    owner["id"], backedge, original, specialized),
                "component_identity": owner["id"],
                "instruction": place // 8,
                "backedge_instruction": output_start // 8 + backedge,
                "counter_initialization_instruction":
                    counter["counter_initialization_instruction"],
                "state_offset": state_offset,
                "verifier_retry_iterations": 2,
                "original_canonical_bpf_sha256":
                    source_component.sha256_bytes(original),
                "verifier_specialized_bpf_sha256":
                    source_component.sha256_bytes(specialized),
                "verifier_projection": "nested-bounded-retry",
                "publication_requires_identity_bound_native_retry_restoration":
                    True,
                "native_fallback": 0,
            })

    restoration_retry_backedges = {
        value["backedge_instruction"]
        for value in mutable_retry_specializations
    } | {
        value["instruction"] + 1
        for value in retry_loop_specializations
    } | {
        value["backedge_instruction"]
        for value in nested_retry_specializations
    } | constant_countdown_backedges
    for value in conditional_retry_specializations:
        if value["verifier_projection"] == "paired-bounded-retry":
            restoration_retry_backedges.add(
                value["conditional_backedge_instruction"])
        else:
            restoration_retry_backedges.add(value["instruction"])
        companion = value.get("companion_backedge_instruction")
        if companion is not None:
            restoration_retry_backedges.add(companion)
    if restoration_retry_backedges & quiescent_retry_backedges:
        fail("LLVM quiescent-retry backedge entered a restoration path")

    incoming_by_provider: dict[str, list[tuple[Mapping[str, Any], int]]] = \
        collections.defaultdict(list)
    for owner in selected:
        for place, target in direct_sites[owner["id"]].items():
            incoming_by_provider[target["id"]].append((owner, place))
    resource_addresses_by_instruction: dict[int, list[Mapping[str, Any]]] = \
        collections.defaultdict(list)
    for value in addresses:
        if value.get("binding_kind") == \
                "upstream-bounded-immutable-resource-relocation":
            resource_addresses_by_instruction[value["instruction"]].append(value)
    sentinel_loop_specializations = []
    for provider in selected:
        output_start = body_offsets[provider["id"]]
        packed_bytes = packed_sizes[provider["id"]]
        if packed_bytes != provider["bytes"]:
            continue
        incoming = incoming_by_provider[provider["id"]]
        if not incoming:
            continue
        resources = []
        defaults = set()
        call_instructions = []
        for owner, source_place in incoming:
            call_place = (body_offsets[owner["id"]] + source_place -
                          owner["arena_offset"])
            call_instruction = call_place // 8
            table_input = (struct.unpack_from("<BBhi", program,
                                              call_place - 32)
                           if call_instruction >= 4 else None)
            name_input = (struct.unpack_from("<BBhi", program,
                                             call_place - 16)
                          if call_instruction >= 4 else None)
            default_input = (struct.unpack_from("<BBhi", program,
                                                call_place - 8)
                             if call_instruction >= 4 else None)
            if (call_instruction < 4 or program[call_place] != BPF_CALL or
                    table_input is None or
                    table_input[:3] !=
                    (BPF_LDDW, 1 | BPF_PSEUDO_MAP_VALUE << 4, 0) or
                    name_input is None or name_input[0] != BPF_MOV64_REG or
                    name_input[1] & 15 != 2 or name_input[2:] != (0, 0) or
                    default_input is None or
                    default_input[0] not in (BPF_MOV64_IMM, BPF_MOV32_IMM) or
                    default_input[1:3] != (3, 0)):
                resources = []
                break
            default = struct.unpack_from("<i", program, call_place - 4)[0]
            matches = resource_addresses_by_instruction[call_instruction - 4]
            if len(matches) != 1:
                resources = []
                break
            resource = matches[0]
            size = resource["resource_bytes"]
            runtime_offset = resource["runtime_arena_offset"]
            records = size // 16
            if (size < 16 or size % 16 or
                    runtime_offset + size > len(runtime_image) or
                    any(runtime_image[runtime_offset + index * 16:
                                      runtime_offset + index * 16 + 8] ==
                        bytes(8) for index in range(records - 1)) or
                    runtime_image[runtime_offset + size - 16:
                                  runtime_offset + size - 8] != bytes(8)):
                resources = []
                break
            resources.append(resource)
            defaults.add(default)
            call_instructions.append(call_instruction)
        if not resources or len(defaults) != 1:
            continue
        max_entries = max(value["resource_bytes"] // 16
                          for value in resources)
        default = next(iter(defaults))
        original = bytes(program[output_start:output_start + packed_bytes])
        rewritten = immutable_sentinel_loop_bound(original, max_entries)
        if rewritten is None:
            continue
        specialized, specialized_slots = rewritten
        program[output_start:output_start + packed_bytes] = specialized
        resource_identities = sorted({value["resource_identity"]
                                      for value in resources})
        sentinel_loop_specializations.append({
            "identity": source_component.stable_id(
                "upstream-verifier-immutable-sentinel-loop-v1",
                provider["id"], source_component.sha256_bytes(original),
                source_component.sha256_bytes(specialized), max_entries,
                default, *resource_identities),
            "component_identity": provider["id"],
            "countdown_register": 9,
            "specialized_slots": list(specialized_slots),
            "instruction": output_start // 8,
            "call_instructions": sorted(call_instructions),
            "resource_identities": resource_identities,
            "max_entries": max_entries,
            "default_value": default,
            "original_canonical_bpf_sha256":
                source_component.sha256_bytes(original),
            "verifier_specialized_bpf_sha256":
                source_component.sha256_bytes(specialized),
            "admission": "exact-immutable-sentinel-table-bound",
            "native_fallback": 0,
        })

    pointer_scalarizations = []
    for owner in selected:
        if not set(owner.get("aliases", [])) & ptrtoint_function_names:
            continue
        output_start = body_offsets[owner["id"]]
        if owner["bytes"] < 9 * 8:
            continue
        body = bytes(program[output_start:output_start + 9 * 8])
        instructions = [struct.unpack_from("<BBhi", body, index * 8)
                        for index in range(9)]
        if not (
                instructions[0] == (BPF_MOV64_IMM, 2, 0, 0) and
                instructions[1] == (0x7b, 10 | 2 << 4, -8, 0) and
                instructions[2] == (BPF_LDDW, 2, 0, -1) and
                instructions[3] == (0, 0, 0, 0) and
                instructions[4] == (0x63, 10 | 2 << 4, -16, 0) and
                instructions[5] == (0x7b, 10 | 1 << 4, -24, 0) and
                instructions[6][0:3] == (BPF_LDDW, 2, 0) and
                instructions[7][0:3] == (0, 0, 0) and
                instructions[8] == (BPF_MUL64_REG, 1 | 2 << 4, 0, 0)):
            continue
        owner_start = owner["arena_offset"]
        if any(owner_start <= relocation["target_arena_offset"] <
               owner_start + 9 * 8
               for relocation in owner_relocations[owner["id"]]):
            continue
        original = bytes(program[output_start:output_start + 9 * 8])
        struct.pack_into("<BBhi", program, output_start,
                         BPF_ST_MEM_DW, 10, -8, 0)
        struct.pack_into("<BBhi", program, output_start + 8,
                         BPF_ST_MEM_W, 10, -16, -1)
        program[output_start + 2 * 8:output_start + 3 * 8] = \
            original[5 * 8:6 * 8]
        struct.pack_into("<BBhi", program, output_start + 3 * 8,
                         BPF_CALL, 0, 0, BPF_FUNC_KTIME_GET_NS)
        struct.pack_into("<BBhi", program, output_start + 4 * 8,
                         BPF_MOV64_REG, 1, 0, 0)
        program[output_start + 5 * 8:output_start + 7 * 8] = \
            original[6 * 8:8 * 8]
        program[output_start + 7 * 8:output_start + 8 * 8] = \
            original[8 * 8:9 * 8]
        struct.pack_into("<BBhi", program, output_start + 8 * 8,
                         BPF_MOV64_REG, 1 | 1 << 4, 0, 0)
        specialized = bytes(program[output_start:output_start + 9 * 8])
        pointer_scalarizations.append({
            "identity": source_component.stable_id(
                "upstream-verifier-pointer-scalarization-v1", owner["id"],
                source_component.sha256_bytes(original),
                source_component.sha256_bytes(specialized)),
            "component_identity": owner["id"],
            "instruction": output_start // 8 + 3,
            "llvm_functions": sorted(
                set(owner.get("aliases", [])) & ptrtoint_function_names),
            "original_canonical_bpf_sha256":
                source_component.sha256_bytes(original),
            "verifier_specialized_bpf_sha256":
                source_component.sha256_bytes(specialized),
            "verifier_placeholder": "BPF_FUNC_ktime_get_ns",
            "canonical_semantics": "ptrtoint-then-integer-alu",
            "publication_requires_identity_bound_native_pointer_scalarization":
                True,
            "native_fallback": 0,
        })

    # Mutable runtime snapshots do not prove immutable pointer slots.  Keep
    # the actual loads, including generated load functions and volatile reads,
    # in the ordinary canonical call graph instead of substituting a helper
    # or a frozen null/map pointer.
    frozen_pointer_loads = []
    frozen_pointers = []

    scalar_pointer_offset_projections = project_scalar_pointer_offsets(
        program, selected, body_offsets, scalar_pointer_offset_candidates,
        pointer_provenance["scalar_pointer_offsets"],
        pointer_provenance["sidecar_sha256"],
        pointer_provenance["llvm_sha256"])

    # A load's result is not its source/container address.  Preserve the real
    # load so upstream verification sees the actual pointee representation.
    # Use-based Python candidates do not establish allocation identity or
    # authority, and verifying a MOV then restoring a native load cannot do
    # so either.  LLVM must express any required admitted-root conversion.
    pointer_loads = []

    pointer_traversal_projections = project_pointer_traversal_loops(
        program, selected, body_offsets, pointer_loads, calls,
        pointer_provenance["pointer_traversal_loops"],
        restoration_retry_backedges | quiescent_retry_backedges,
        pointer_provenance["sidecar_sha256"],
        pointer_provenance["llvm_sha256"])

    koperation_induction_projections = project_koperation_induction_loops(
        program, selected, body_offsets, calls,
        pointer_provenance["koperation_induction_loops"],
        provider_semantics, pointer_provenance["sidecar_sha256"],
        pointer_provenance["llvm_sha256"])

    masked_pointer_index_projections = project_masked_pointer_indices(
        program, selected, body_offsets, pointer_loads,
        pointer_provenance["masked_pointer_indices"],
        pointer_provenance["sidecar_sha256"],
        pointer_provenance["llvm_sha256"])

    pointer_projection_accesses = []

    caller_stack_self_pointer_projections = []
    for candidate in caller_stack_self_pointer_candidates:
        owner = selected_by_id[candidate["owner_component_identity"]]
        output_place = (body_offsets[owner["id"]] + candidate["place"] -
                        owner["arena_offset"])
        original = candidate["original_sequence"]
        if program[output_place:output_place + len(original)] != original:
            fail("caller-stack self-pointer sequence changed before projection")
        temporary = candidate["temporary_register"]
        specialized = b"".join((
            struct.pack("<BBhi", BPF_LDDW,
                        temporary | BPF_PSEUDO_MAP_VALUE << 4, 0, 1),
            bytes(8),
            original[16:24],
        ))
        program[output_place:output_place + len(original)] = specialized
        caller_stack_self_pointer_projections.append({
            "identity": source_component.stable_id(
                "upstream-verifier-caller-stack-self-pointer-projection-v1",
                owner["id"], candidate["place"],
                candidate["argument_register"],
                candidate["base_register"], temporary,
                candidate["pointee_offset"],
                candidate["destination_offset"], original, specialized),
            "component_identity": owner["id"],
            "instruction": output_place // 8,
            "argument_register": candidate["argument_register"],
            "base_register": candidate["base_register"],
            "temporary_register": temporary,
            "pointee_offset": candidate["pointee_offset"],
            "destination_offset": candidate["destination_offset"],
            "original_canonical_bpf_sha256":
                source_component.sha256_bytes(original),
            "verifier_projected_bpf_sha256":
                source_component.sha256_bytes(specialized),
            "verifier_projection":
                "caller-stack-self-pointer-map-value-placeholder",
            "publication_requires_identity_bound_native_self_pointer_store":
                True,
            "native_fallback": 0,
        })

    pointer_copy_scalarizations = []
    refused_pointer_copy_scalarizations = []
    # The arena casts this program will carry. Computed before the
    # projections are written and re-checked after, so the admission cannot
    # rest on a cast set the emitted program does not have.
    arena_cast_sites = frozenset(arena_pointer_load_casts(
        program, scalar_arena_roots=frozenset(scalar_arena_roots)))
    for candidate in pointer_copy_scalarization_candidates:
        owner = selected_by_id[candidate["owner_component_identity"]]
        # The projection hands the verifier a constant and the successor
        # image keeps the register copy, so admit it only where the verifier
        # cannot have used the constant.
        if not bpf_projected_constant_is_unobservable(
                code, owner, candidate["place"],
                candidate["destination_register"], arena_cast_sites,
                body_offsets[owner["id"]] // 8):
            refused_pointer_copy_scalarizations.append({
                "component_identity": owner["id"],
                "instruction": (body_offsets[owner["id"]] +
                                candidate["place"] -
                                owner["arena_offset"]) // 8,
                "source_pointer_provenance":
                    candidate["source_pointer_provenance"],
                "refusal":
                    "projected-constant-observable-to-upstream-verifier",
            })
            continue
        output_place = (body_offsets[owner["id"]] + candidate["place"] -
                        owner["arena_offset"])
        original = candidate["original_instruction"]
        if program[output_place:output_place + 8] != original:
            fail("pointer scalar copy changed before verifier projection")
        destination = candidate["destination_register"]
        specialized = bytes([BPF_MOV64_IMM, destination, 0, 0,
                             0, 0, 0, 0])
        program[output_place:output_place + 8] = specialized
        source_pointer_load_place = candidate["source_pointer_load_place"]
        if source_pointer_load_place is not None:
            identity = source_component.stable_id(
                "upstream-verifier-pointer-copy-scalarization-v1",
                owner["id"], candidate["place"], original,
                source_pointer_load_place, specialized)
            source_metadata = {
                "source_pointer_load_instruction": (
                    body_offsets[owner["id"]] +
                    source_pointer_load_place -
                    owner["arena_offset"]) // 8,
            }
        elif candidate["source_pointer_provenance"] == \
                "llvm-authenticated-guarded-pointer-integer":
            relation = candidate["source_relation"]
            identity = source_component.stable_id(
                "upstream-verifier-guarded-pointer-integer-scalarization-v1",
                owner["id"], candidate["place"], original,
                candidate["source_pointer_register"],
                candidate["guard_instruction_offset"],
                candidate["source_relation_identity"], specialized)
            source_metadata = {
                "source_pointer_register":
                    candidate["source_pointer_register"],
                "source_relation_identity":
                    candidate["source_relation_identity"],
                "source_relation": relation,
                # Canonical body indices, the same frame the source
                # relation's ordinals use, so the pair can be re-checked
                # against the component bytes without the packing map.
                "guard_canonical_body_index":
                    candidate["guard_instruction_offset"],
                "conversion_canonical_body_index": (
                    candidate["place"] - owner["arena_offset"]) // 8,
                "guard_lower_bound": relation["guard_lower_bound"],
                "projection_safety":
                    "arena-or-unobservable-projected-constant",
            }
        elif candidate["source_pointer_provenance"] == \
                "llvm-authenticated-tagged-pointer":
            lineage_identities = candidate[
                "source_pointer_lineage_identities"]
            relation_identities = candidate["source_relation_identities"]
            identity = source_component.stable_id(
                "upstream-verifier-tagged-pointer-scalarization-v1",
                owner["id"], candidate["place"], original,
                candidate["source_pointer_register"],
                candidate["pointer_mask"], *lineage_identities,
                *relation_identities, specialized)
            source_metadata = {
                "source_pointer_register":
                    candidate["source_pointer_register"],
                "source_pointer_lineage_identities": lineage_identities,
                "source_relation_identities": relation_identities,
                "pointer_mask": candidate["pointer_mask"],
            }
        else:
            binding_identities = candidate[
                "source_pointer_argument_binding_identities"]
            identity = source_component.stable_id(
                "upstream-verifier-pointer-argument-scalarization-v1",
                owner["id"], candidate["place"], original,
                candidate["source_pointer_register"],
                candidate["source_pointer_entry_mask"],
                *binding_identities, specialized)
            source_metadata = {
                "source_pointer_register":
                    candidate["source_pointer_register"],
                "source_pointer_entry_mask":
                    candidate["source_pointer_entry_mask"],
                "source_pointer_argument_binding_identities":
                    binding_identities,
            }
        pointer_copy_scalarizations.append({
            "identity": identity,
            "component_identity": owner["id"],
            "instruction": output_place // 8,
            "source_pointer_provenance":
                candidate["source_pointer_provenance"],
            **source_metadata,
            "original_canonical_bpf_sha256":
                source_component.sha256_bytes(original),
            "verifier_specialized_bpf_sha256":
                source_component.sha256_bytes(specialized),
            "verifier_projection": "pointer-copy-scalar-only-use",
            "publication_requires_identity_bound_native_pointer_copy": True,
            "native_fallback": 0,
        })

    # The admission above rested on the casts this program will carry. Writing
    # the projections must not change them, or a base admitted as arena could
    # ship uncast. Without any admitted projection, the program is unchanged.
    if pointer_copy_scalarizations and frozenset(arena_pointer_load_casts(
            program,
            scalar_arena_roots=frozenset(scalar_arena_roots))) != arena_cast_sites:
        fail("arena pointer casts changed under the verifier projections")

    pointer_alignment_masks = []
    for candidate in pointer_alignment_mask_candidates:
        owner = selected_by_id[candidate["owner_component_identity"]]
        output_place = (body_offsets[owner["id"]] + candidate["place"] -
                        owner["arena_offset"])
        original = candidate["original_instruction"]
        if program[output_place:output_place + 8] != original:
            fail("pointer alignment mask changed before verifier projection")
        destination = candidate["destination_register"]
        specialized = bytes([BPF_MOV64_REG,
                             destination | destination << 4,
                             0, 0, 0, 0, 0, 0])
        program[output_place:output_place + 8] = specialized
        pointer_alignment_masks.append({
            "identity": source_component.stable_id(
                "upstream-verifier-pointer-alignment-mask-v1",
                owner["id"], candidate["place"], original,
                candidate["pointer_copy_place"], specialized),
            "component_identity": owner["id"],
            "instruction": output_place // 8,
            "pointer_copy_instruction": output_place // 8 - 1,
            "alignment": candidate["alignment"],
            "original_canonical_bpf_sha256":
                source_component.sha256_bytes(original),
            "verifier_specialized_bpf_sha256":
                source_component.sha256_bytes(specialized),
            "verifier_projection": "identity-preserving-pointer-alignment",
            "publication_requires_identity_bound_native_alignment_mask": True,
            "native_fallback": 0,
        })

    pointer_tag_masks = []
    for candidate in pointer_tag_mask_candidates:
        owner = selected_by_id[candidate["owner_component_identity"]]
        output_place = (body_offsets[owner["id"]] + candidate["place"] -
                        owner["arena_offset"])
        original = candidate["original_instruction"]
        if program[output_place:output_place + 8] != original:
            fail("pointer tag mask changed before verifier projection")
        destination = candidate["destination_register"]
        specialized = bytes([BPF_MOV64_IMM, destination, 0, 0,
                             0, 0, 0, 0])
        program[output_place:output_place + 8] = specialized
        pointer_tag_masks.append({
            "identity": source_component.stable_id(
                "upstream-verifier-pointer-tag-mask-v1", owner["id"],
                candidate["place"], original,
                candidate["aligned_pointer_copy_place"], specialized),
            "component_identity": owner["id"],
            "instruction": output_place // 8,
            "aligned_pointer_copy_instruction": (
                body_offsets[owner["id"]] +
                candidate["aligned_pointer_copy_place"] -
                owner["arena_offset"]) // 8,
            "alignment": candidate["alignment"],
            "mask": candidate["mask"],
            "original_canonical_bpf_sha256":
                source_component.sha256_bytes(original),
            "verifier_specialized_bpf_sha256":
                source_component.sha256_bytes(specialized),
            "verifier_projection": "aligned-pointer-tag-scalar-use",
            "publication_requires_identity_bound_native_pointer_tag_mask": True,
            "native_fallback": 0,
        })

    pointer_tag_merges = []
    for candidate in pointer_immediate_tag_candidates:
        owner = selected_by_id[candidate["owner_component_identity"]]
        output_place = (body_offsets[owner["id"]] + candidate["place"] -
                        owner["arena_offset"])
        original = candidate["original_instruction"]
        if program[output_place:output_place + 8] != original:
            fail("immediate pointer tag changed before verifier projection")
        destination = candidate["destination_register"]
        specialized = bytes([BPF_MOV64_REG,
                             destination | destination << 4,
                             0, 0, 0, 0, 0, 0])
        program[output_place:output_place + 8] = specialized
        lineage_identities = candidate[
            "source_pointer_lineage_identities"]
        relation_identities = candidate["source_relation_identities"]
        pointer_tag_merges.append({
            "identity": source_component.stable_id(
                "upstream-verifier-immediate-pointer-tag-v1",
                owner["id"], candidate["place"], original,
                candidate["tag"], *lineage_identities,
                *relation_identities, specialized),
            "component_identity": owner["id"],
            "instruction": output_place // 8,
            "tag": candidate["tag"],
            "source_pointer_lineage_identities": lineage_identities,
            "source_relation_identities": relation_identities,
            "original_canonical_bpf_sha256":
                source_component.sha256_bytes(original),
            "verifier_specialized_bpf_sha256":
                source_component.sha256_bytes(specialized),
            "verifier_projection": "authenticated-immediate-pointer-tag",
            "publication_requires_identity_bound_native_pointer_tag_merge":
                True,
            "native_fallback": 0,
        })
    for candidate in pointer_tag_merge_candidates:
        owner = selected_by_id[candidate["owner_component_identity"]]
        output_place = (body_offsets[owner["id"]] + candidate["place"] -
                        owner["arena_offset"])
        original = candidate["original_instruction"]
        if program[output_place:output_place + 8] != original:
            fail("pointer tag merge changed before verifier projection")
        destination = candidate["destination_register"]
        pointer = candidate["pointer_register"]
        specialized = bytes([BPF_MOV64_REG,
                             destination | pointer << 4,
                             0, 0, 0, 0, 0, 0])
        program[output_place:output_place + 8] = specialized
        pointer_tag_merges.append({
            "identity": source_component.stable_id(
                "upstream-verifier-pointer-tag-merge-v1", owner["id"],
                candidate["place"], candidate["original_sequence"],
                specialized),
            "component_identity": owner["id"],
            "instruction": output_place // 8,
            "pointer_copy_instruction": output_place // 8 - 4,
            "pointer_load_instruction": output_place // 8 - 2,
            "alignment": candidate["alignment"],
            "mask": candidate["mask"],
            "original_canonical_bpf_sha256":
                source_component.sha256_bytes(
                    candidate["original_sequence"]),
            "verifier_specialized_bpf_sha256":
                source_component.sha256_bytes(specialized),
            "verifier_projection": "aligned-pointer-tag-merge",
            "publication_requires_identity_bound_native_pointer_tag_merge":
                True,
            "native_fallback": 0,
        })

    terminal_effect_pairs = []
    for owner in selected:
        candidate = selected_terminal_effects.get(owner["id"])
        if candidate is None:
            continue
        component_start = body_offsets[owner["id"]]
        component_end = component_start + packed_sizes[owner["id"]]
        relocation = candidate["relocation"]
        portal = candidate["portal"]
        semantics = candidate["semantics"]
        relation = candidate["relation"]
        call_bindings = [
            binding for binding in calls
            if binding.get("instruction") == component_start // 8 and
            binding.get("relocation_id") == relocation["id"]]
        if len(call_bindings) != 1:
            fail("LLVM terminal-effect call binding is ambiguous")
        call_binding = call_bindings[0]
        if (call_binding.get("binding_kind") !=
                "generated-terminal-effect-koperation-call-relocation" or
                call_binding.get("source_relation_identity") !=
                relation["identity"] or
                call_binding.get("portal_index") != portal["index"] or
                call_binding.get("portal_identity") != portal["id"] or
                call_binding.get("provider_id") != portal["provider_id"] or
                call_binding.get("provider_kind") !=
                "verified-koperation-leaf" or
                call_binding.get("descriptor_identities") !=
                portal["descriptor_identities"] or
                call_binding.get("native_fallback") != 0):
            fail("LLVM terminal-effect call identity differs")
        original_canonical_body = candidate["canonical_body"]
        if original_canonical_body != bytes(
                program[component_start:
                        component_start + len(original_canonical_body)]):
            fail("LLVM terminal-effect canonical identity differs")
        terminal_sequence = bind_terminal_effect_koperation_pair(
            program, component_start, component_start, component_end,
            relation["kfunc_btf_id"], relation["payload"])
        record = {
            "terminal_binding_kind": "llvm-terminal-effect-call-pair",
            "source_relation_identity": relation["identity"],
            "source_sidecar_sha256": pointer_provenance["sidecar_sha256"],
            "resolved_llvm_sha256": pointer_provenance["llvm_sha256"],
            "component_identity": owner["id"],
            "component_body_instruction": component_start // 8,
            "sidecar_instruction": component_start // 8,
            "call_instruction": component_start // 8 + 1,
            "native_backedge_instruction": component_start // 8 + 2,
            "native_backedge_target_instruction": component_start // 8,
            "relocation_id": relocation["id"],
            "portal_index": portal["index"],
            "portal_identity": portal["id"],
            "portal_sha256": portal["sha256"],
            "source_provider_id": portal["provider_id"],
            "source_provider_kind": portal["provider_kind"],
            "source_descriptor_identity":
                portal["descriptor_identities"][0],
            "source_target_symbol_id": portal["target_symbol_id"],
            "source_native_template": semantics["template"],
            "source_native_template_sha256": semantics["template_sha256"],
            "semantic_equivalence_contract":
                candidate["semantic_equivalence_contract"],
            "source_control_relation": relation["source_pair"],
            "terminal_effect_semantics":
                "pause-plus-verified-native-backedge-without-fallthrough",
            "terminal_kfunc_btf_id": relation["kfunc_btf_id"],
            "terminal_kfunc_symbol": relation["kfunc_symbol"],
            "terminal_payload": relation["payload"],
            "terminal_payload_encoding": relation["payload_encoding"],
            "original_canonical_pair_bpf_hex":
                original_canonical_body.hex(),
            "original_canonical_pair_sha256":
                source_component.sha256_bytes(original_canonical_body),
            "terminal_koperation_sequence_bpf_hex":
                terminal_sequence.hex(),
            "terminal_koperation_sequence_sha256":
                source_component.sha256_bytes(terminal_sequence),
            "semantics_preserving": True,
            "projected_bytes_executable": True,
            "publication_retains_terminal_sequence": True,
            "native_fallback": 0,
        }
        call_binding.update({
            "terminal_kfunc_btf_id": relation["kfunc_btf_id"],
            "terminal_payload": relation["payload"],
            "terminal_pair_call_instruction": component_start // 8 + 1,
            "terminal_sequence_sha256":
                source_component.sha256_bytes(terminal_sequence),
            "publication_retains_terminal_sequence": True,
        })
        terminal_effect_pairs.append(record)

    for owner in selected:
        relations = selected_terminal_sinks.get(owner["id"], [])
        if not relations:
            continue
        component_start = body_offsets[owner["id"]]
        component_end = component_start + packed_sizes[owner["id"]]
        canonical_body = bytes(code[
            owner["arena_offset"]:owner["arena_offset"] + owner["bytes"]])
        bindings = bind_terminal_sink_koperation_sequences(
            program, canonical_body, component_start, component_end,
            terminal_sink_reservations[owner["id"]], relations)
        for binding in bindings:
            relation = binding["relation"]
            sequence = bytes.fromhex(
                binding["terminal_koperation_sequence_bpf_hex"])
            original = bytes.fromhex(
                binding["original_canonical_backedge_bpf_hex"])
            bridge = bytes.fromhex(binding["terminal_bridge_bpf_hex"])
            terminal_effect_pairs.append({
                "terminal_binding_kind": "llvm-terminal-sink-backedge",
                "source_relation_identity": relation["identity"],
                "source_relation": relation,
                "source_sidecar_sha256":
                    pointer_provenance["sidecar_sha256"],
                "resolved_llvm_sha256": pointer_provenance["llvm_sha256"],
                "component_identity": owner["id"],
                "component_body_instruction": component_start // 8,
                "canonical_backedge_instruction":
                    binding["canonical_backedge_instruction"],
                "canonical_loop_header_instruction":
                    binding["canonical_loop_header_instruction"],
                "sidecar_instruction":
                    binding["terminal_sidecar_instruction"],
                "call_instruction": binding["terminal_call_instruction"],
                "native_backedge_instruction":
                    binding["terminal_native_backedge_instruction"],
                "native_backedge_target_instruction":
                    binding[
                        "terminal_native_backedge_target_instruction"],
                "bpf_sink_entry_edge_count":
                    binding["bpf_sink_entry_edge_count"],
                "bpf_sink_instruction_count":
                    binding["bpf_sink_instruction_count"],
                "source_control_relation": relation["backedge_relation"],
                "terminal_effect_semantics":
                    "source-sink-iteration-plus-pause-and-exact-native-"
                    "backedge-without-verifier-fallthrough",
                "terminal_kfunc_btf_id": relation["kfunc_btf_id"],
                "terminal_kfunc_symbol": relation["kfunc_symbol"],
                "terminal_payload": relation["payload"],
                "terminal_payload_encoding": relation["payload_encoding"],
                "original_canonical_backedge_bpf_hex": original.hex(),
                "original_canonical_backedge_sha256":
                    source_component.sha256_bytes(original),
                "terminal_bridge_bpf_hex": bridge.hex(),
                "terminal_bridge_sha256":
                    source_component.sha256_bytes(bridge),
                "terminal_koperation_sequence_bpf_hex": sequence.hex(),
                "terminal_koperation_sequence_sha256":
                    source_component.sha256_bytes(sequence),
                "semantics_preserving": True,
                "projected_bytes_executable": True,
                "publication_retains_terminal_sequence": True,
                "native_fallback": 0,
            })

    for owner in selected:
        relations = selected_read_consistency_retries.get(owner["id"], [])
        if not relations:
            continue
        component_start = body_offsets[owner["id"]]
        component_end = component_start + packed_sizes[owner["id"]]
        canonical_body = bytes(code[
            owner["arena_offset"]:owner["arena_offset"] + owner["bytes"]])
        bindings = bind_read_consistency_retry_koperation_sequences(
            program, canonical_body, component_start, component_end,
            read_consistency_retry_reservations[owner["id"]], relations)
        for binding in bindings:
            relation = binding["relation"]
            sequence = bytes.fromhex(
                binding["terminal_koperation_sequence_bpf_hex"])
            original = bytes.fromhex(
                binding["original_canonical_retry_gate_bpf_hex"])
            bridge = bytes.fromhex(
                binding["terminal_retry_bridge_bpf_hex"])
            terminal_effect_pairs.append({
                "terminal_binding_kind":
                    "llvm-read-consistency-retry-backedge",
                "source_relation_identity": relation["identity"],
                "source_relation": relation,
                "source_sidecar_sha256":
                    pointer_provenance["sidecar_sha256"],
                "resolved_llvm_sha256": pointer_provenance["llvm_sha256"],
                "component_identity": owner["id"],
                "component_body_instruction": component_start // 8,
                "canonical_retry_gate_instruction":
                    binding["canonical_retry_gate_instruction"],
                "canonical_loop_header_instruction":
                    binding["canonical_loop_header_instruction"],
                "sidecar_instruction":
                    binding["terminal_sidecar_instruction"],
                "call_instruction": binding["terminal_call_instruction"],
                "native_backedge_instruction":
                    binding["terminal_native_backedge_instruction"],
                "native_backedge_target_instruction":
                    binding[
                        "terminal_native_backedge_target_instruction"],
                "bpf_loop_entry_edge_count":
                    binding["bpf_loop_entry_edge_count"],
                "bpf_loop_exit_edge_count":
                    binding["bpf_loop_exit_edge_count"],
                "bpf_loop_instruction_count":
                    binding["bpf_loop_instruction_count"],
                "source_control_relation": relation["backedge_relation"],
                "terminal_effect_semantics":
                    "failed-read-snapshot-pause-and-exact-native-retry-"
                    "without-verifier-fallthrough",
                "terminal_kfunc_btf_id": relation["kfunc_btf_id"],
                "terminal_kfunc_symbol": relation["kfunc_symbol"],
                "terminal_payload": relation["payload"],
                "terminal_payload_encoding": relation["payload_encoding"],
                "original_canonical_retry_gate_bpf_hex": original.hex(),
                "original_canonical_retry_gate_sha256":
                    source_component.sha256_bytes(original),
                "terminal_retry_bridge_bpf_hex": bridge.hex(),
                "terminal_retry_bridge_sha256":
                    source_component.sha256_bytes(bridge),
                "terminal_koperation_sequence_bpf_hex": sequence.hex(),
                "terminal_koperation_sequence_sha256":
                    source_component.sha256_bytes(sequence),
                "semantics_preserving": True,
                "projected_bytes_executable": True,
                "publication_retains_terminal_sequence": True,
                "native_fallback": 0,
            })

    for binding in pending_void_return_bindings:
        component_identity = binding["component_identity"]
        component_start = body_offsets[component_identity]
        component_end = component_start + packed_sizes[component_identity]
        place = binding["place"]
        if bytes(program[place:place + 8]) != binding["original"]:
            fail("LLVM void return changed before ABI normalization")
        bind_verifier_void_return_stub(
            program, place, binding["stub"], component_start, component_end)
        if bytes(program[place:place + 8]) != binding["normalized"]:
            fail("LLVM void return ABI normalization identity differs")

    bounded_byte_scan_projections: list[dict[str, Any]] = []
    bounded_koperation_word_scan_projections: list[dict[str, Any]] = []

    if not program or len(program) & 7:
        fail("upstream JIT program is not aligned canonical BPF")
    program_bytes = bytes(program)
    program_sha256 = source_component.sha256_bytes(program_bytes)
    request_identity = source_component.stable_id(
        "upstream-linux-bpf-verifier-x86-jit-request-v2",
        program_sha256, entry["id"], *sorted(reached))
    for index, existing in enumerate(quiescent_retry_chunks):
        owner = selected_by_id[existing["component_identity"]]
        output_start = body_offsets[owner["id"]]
        retained_bytes = packed_sizes[owner["id"]]
        final_body = program_bytes[
            output_start:output_start + retained_bytes]
        retained_owner = dict(owner, bytes=retained_bytes)
        rebound = llvm_quiescent_retry_chunk(
            final_body, retained_owner, existing["source_relation"],
            existing["source_sidecar_sha256"],
            existing["resolved_llvm_sha256"])
        local_backedges = rebound.pop("backedge_instructions")
        rebound["backedge_instructions"] = [
            output_start // 8 + value for value in local_backedges]
        for field in (
                "loop_start_instruction", "retry_gate_instruction",
                "counter_initialization_instruction",
                "counter_increment_instruction",
                "counter_spill_store_instruction",
                "counter_spill_reload_instruction"):
            if rebound[field] is not None:
                rebound[field] += output_start // 8
        rebound["counter_increment_instructions"] = [
            output_start // 8 + value
            for value in rebound["counter_increment_instructions"]]
        structural_fields = set(existing) - {
            "identity", "canonical_component_bpf_sha256"}
        if (set(rebound) - {
                "identity", "canonical_component_bpf_sha256"} !=
                structural_fields or
                any(rebound[field] != existing[field]
                    for field in structural_fields)):
            fail("LLVM quiescent-retry retained BPF identity differs")
        rebound["program_canonical_bpf_sha256"] = program_sha256
        rebound["source_binding_identity"] = source_component.stable_id(
            "upstream-verifier-llvm-quiescent-retry-chunk-v2",
            json.dumps(rebound["source_relation"], sort_keys=True,
                       separators=(",", ":")),
            rebound["source_sidecar_sha256"],
            rebound["resolved_llvm_sha256"], request_identity,
            program_sha256, rebound["component_identity"],
            rebound["canonical_component_bpf_sha256"],
            *rebound["counter_increment_instructions"],
            *rebound["backedge_instructions"])
        rebound["identity"] = rebound["source_binding_identity"]
        quiescent_retry_chunks[index] = rebound
    for record in terminal_effect_pairs:
        record["program_canonical_bpf_sha256"] = program_sha256
        binding_kind = record["terminal_binding_kind"]
        if binding_kind == "llvm-terminal-effect-call-pair":
            record["source_binding_identity"] = source_component.stable_id(
                "upstream-verifier-llvm-terminal-source-binding-v2",
                record["source_relation_identity"],
                record["source_sidecar_sha256"],
                record["resolved_llvm_sha256"],
                record["component_identity"], record["relocation_id"],
                record["portal_index"], record["portal_identity"],
                record["portal_sha256"], record["source_provider_id"],
                record["source_provider_kind"],
                record["source_descriptor_identity"],
                record["source_target_symbol_id"],
                record["source_native_template"],
                record["source_native_template_sha256"],
                record["semantic_equivalence_contract"],
                record["source_control_relation"],
                record["terminal_kfunc_symbol"],
                record["terminal_kfunc_btf_id"],
                record["terminal_payload"],
                record["terminal_payload_encoding"],
                record["original_canonical_pair_sha256"],
                record["terminal_koperation_sequence_sha256"],
                record["sidecar_instruction"],
                record["call_instruction"],
                record["native_backedge_instruction"],
                record["native_backedge_target_instruction"])
            identity_domain = \
                "upstream-verifier-llvm-terminal-koperation-sequence-v2"
        elif binding_kind == "llvm-terminal-sink-backedge":
            record["source_binding_identity"] = source_component.stable_id(
                "upstream-verifier-llvm-terminal-sink-source-binding-v1",
                json.dumps(record["source_relation"], sort_keys=True,
                           separators=(",", ":")),
                record["source_sidecar_sha256"],
                record["resolved_llvm_sha256"],
                record["component_identity"],
                record["canonical_backedge_instruction"],
                record["canonical_loop_header_instruction"],
                record["bpf_sink_entry_edge_count"],
                record["bpf_sink_instruction_count"],
                record["source_control_relation"],
                record["terminal_kfunc_symbol"],
                record["terminal_kfunc_btf_id"],
                record["terminal_payload"],
                record["terminal_payload_encoding"],
                record["original_canonical_backedge_sha256"],
                record["terminal_bridge_sha256"],
                record["terminal_koperation_sequence_sha256"],
                record["sidecar_instruction"],
                record["call_instruction"],
                record["native_backedge_instruction"],
                record["native_backedge_target_instruction"])
            identity_domain = \
                "upstream-verifier-llvm-terminal-sink-koperation-sequence-v1"
        elif binding_kind == "llvm-read-consistency-retry-backedge":
            record["source_binding_identity"] = source_component.stable_id(
                "upstream-verifier-llvm-read-consistency-retry-source-"
                "binding-v1",
                json.dumps(record["source_relation"], sort_keys=True,
                           separators=(",", ":")),
                record["source_sidecar_sha256"],
                record["resolved_llvm_sha256"],
                record["component_identity"],
                record["canonical_retry_gate_instruction"],
                record["canonical_loop_header_instruction"],
                record["bpf_loop_entry_edge_count"],
                record["bpf_loop_exit_edge_count"],
                record["bpf_loop_instruction_count"],
                record["source_control_relation"],
                record["terminal_kfunc_symbol"],
                record["terminal_kfunc_btf_id"],
                record["terminal_payload"],
                record["terminal_payload_encoding"],
                record["original_canonical_retry_gate_sha256"],
                record["terminal_retry_bridge_sha256"],
                record["terminal_koperation_sequence_sha256"],
                record["sidecar_instruction"],
                record["call_instruction"],
                record["native_backedge_instruction"],
                record["native_backedge_target_instruction"])
            identity_domain = (
                "upstream-verifier-llvm-read-consistency-retry-"
                "koperation-sequence-v1")
        else:
            fail("terminal KOperation binding kind is invalid")
        record["identity"] = source_component.stable_id(
            identity_domain, record["source_binding_identity"],
            program_sha256, record["component_identity"],
            record["sidecar_instruction"], record["call_instruction"],
            record["native_backedge_instruction"],
            record["native_backedge_target_instruction"],
            record["terminal_koperation_sequence_sha256"])
    bounded_scalar_publication_groups = []
    for relation in bounded_scalar_address_offsets:
        owner = selected_by_id[relation["caller_component_identity"]]
        target_calls = []
        identity_parts: list[object] = []
        for role in ("length", "allocation", "copy"):
            source_place = relation[f"{role}_call_place"]
            output_place = (body_offsets[owner["id"]] + source_place -
                            owner["arena_offset"])
            original_sha256 = source_component.sha256_bytes(
                bytes(code[source_place:source_place + 8]))
            projected_sha256 = source_component.sha256_bytes(
                bytes(program[output_place:output_place + 8]))
            target_component_identity = relation[
                f"{role}_component_identity"]
            target_calls.append({
                "role": role,
                "target_component_identity": target_component_identity,
                "packed_instruction": output_place // 8,
                "original_canonical_bpf_sha256": original_sha256,
                "verifier_projected_bpf_sha256": projected_sha256,
            })
            identity_parts.extend((
                role, target_component_identity, output_place // 8,
                original_sha256, projected_sha256))
        group_identity = source_component.stable_id(
            "upstream-bounded-scalar-atomic-publication-group-v2",
            relation["identity"], request_identity, program_sha256,
            bounded_scalar_identity, pointer_provenance["llvm_sha256"],
            *identity_parts)
        bounded_scalar_publication_groups.append({
            "identity": group_identity,
            "source_relation_identity": relation["identity"],
            "request_identity": request_identity,
            "program_canonical_bpf_sha256": program_sha256,
            "verifier_placeholder_identity": bounded_scalar_identity,
            "resolved_llvm_sha256": pointer_provenance["llvm_sha256"],
            "target_calls": target_calls,
            "atomic_restoration_required": True,
            "projected_bytes_executable": False,
            "native_source_arena_member_nul_relation_present": False,
            "publication_requires_native_source_arena_member_nul_relation":
                True,
            "publication_requires_coherent_identity_bound_native_calls":
                True,
            "native_fallback": 0,
        })
    # BTF func_info must enumerate exactly the subprograms the verifier
    # discovers from the final instruction stream.  Transformations above can
    # add or remove shared stubs after component layout is assigned, so derive
    # the authoritative set from real pseudo-call targets rather than layout
    # declarations.
    subprogram_entries = {0}
    kfunc_instruction_set = {record["instruction"] for record in kfunc_calls}
    for instruction in range(len(program) // 8):
        opcode, registers, _, immediate = struct.unpack_from(
            "<BBhi", program, instruction * 8)
        if (opcode == BPF_CALL and registers >> 4 == BPF_PSEUDO_CALL and
                instruction not in kfunc_instruction_set):
            subprogram_entries.add(instruction + 1 + immediate)
    global_functions = projected_global_btf_functions(
        global_component_ids, scalar_abi_by_component, body_offsets,
        subprogram_entries)
    global_entries = {value["instruction"] for value in global_functions}
    verifier_call_frames = maximum_verifier_call_frames(
        bytes(program), sorted(subprogram_entries),
        kfunc_instruction_set, global_entries)
    if (verifier_call_frames > UPSTREAM_MAX_CALL_FRAMES and
            not independent_unit_requested):
        fail("upstream verifier call-frame limit is exceeded")
    metadata = {
        "root_component_identity": entry["id"],
        "root_symbol": root,
        "component_identities": sorted(reached),
        "components": len(selected),
        "canonical_bpf_bytes": sum(value["bytes"] for value in selected),
        "instructions": len(program) // 8,
        "upstream_call_forest_roots": forest_roots,
        "upstream_call_forest_root_count": len(forest_roots),
        "upstream_call_depth_max": max(frame.values()),
        "upstream_call_frames_max": verifier_call_frames,
        "upstream_call_frames_limit": UPSTREAM_MAX_CALL_FRAMES,
        "btf_global_functions": global_functions,
        "btf_subprogram_instructions": sorted(subprogram_entries),
        "upstream_pointer_result_call_frames_reserved":
            VERIFIER_POINTER_RESULT_CALL_FRAMES,
        "upstream_bounded_scalar_call_frames_reserved":
            VERIFIER_BOUNDED_SCALAR_CALL_FRAMES,
        "component_call_relocations": sum(
            value.get("binding_kind") in {
                "generated-component-call-relocation",
                "generated-bounded-memset-koperation-call-relocation",
                "generated-bounded-scalar-component-call-relocation",
                "generated-pointer-result-component-call-relocation",
                "generated-indirect-component-call-relocation"}
            for value in calls),
        "component_layout": [{
            "component_identity": value["id"],
            "entry_instruction": entry_offsets[value["id"]] // 8,
            "body_instruction": body_offsets[value["id"]] // 8,
            "canonical_instructions": value["bytes"] // 8,
            "packed_instructions": packed_sizes[value["id"]] // 8,
        } for value in selected],
        "verifier_termination_instructions": verifier_terminations,
        "verifier_noreturn_termination_stubs": sorted(
            noreturn_termination_stubs.values(),
            key=lambda value: value["instruction"]),
        "terminal_effect_koperation_pairs": sorted(
            terminal_effect_pairs,
            key=lambda value: value["call_instruction"]),
        "bounded_memory_koperation": ({
            "operation": "memset",
            "source_component_identity": memset_component["id"],
            "source_component_alias": MEMSET_COMPONENT,
            "source_component_sha256": source_component.sha256_bytes(
                code[memset_component["arena_offset"]:
                     memset_component["arena_offset"] +
                     memset_component["bytes"]]),
            "verifier_stub_instruction": bounded_memset_stub // 8,
            "call_instruction": bounded_memset_call_instruction,
            "kfunc_btf_id": bounded_memset_kfunc_btf_id,
            "payload": bounded_memset_payload,
            "arena_bound_exclusive": runtime_bytes,
            "payload_semantics":
                "successor-runtime-arena-bound-shift4-plus-operation-marker",
            "call_site_count": len(bounded_memset_places),
            "verifier_proof": "dynamic-final-byte-write-with-zero-length-path",
            "publication_retains_hash_bound_koperation": True,
            "native_fallback": 0,
        } if memset_component is not None else None),
        "verifier_void_return_abi_normalizations": sorted(
            void_return_normalizations.values(),
            key=lambda value: value["component_body_instruction"]),
        "verifier_pointer_result_placeholder": ({
            "identity": pointer_result_identity,
            "entry_instruction": pointer_result_entry // 8,
            "arena": "successor-runtime-layout", "arena_slot": 1,
            "arena_offset": 0, "native_fallback": 0,
        } if pointer_result_entry is not None else None),
        "verifier_arena_owned_pointer_result_placeholder": ({
            "identity": pointer_result_word_identity,
            "entry_instruction": pointer_result_word_entry // 8,
            "arena": "successor-runtime-layout", "arena_slot": 1,
            "arena_offset": 0, "native_fallback": 0,
            "returned_value": "successor-arena-user-address-word",
            "source_relation_identities": sorted(
                arena_owned_return_identities),
            "bound_call_sites": len(arena_owned_return_places),
        } if pointer_result_word_entry is not None else None),
        "verifier_bounded_scalar_placeholder": ({
            "identity": bounded_scalar_identity,
            "entry_instruction": bounded_scalar_entry // 8,
            "arena": "successor-runtime-layout", "arena_slot": 1,
            "bound_exclusive": runtime_bytes,
            "result_unsigned_minimum": 0,
            "result_unsigned_maximum": runtime_bytes - 1,
            "argument_register": 1,
            "argument_projection":
                "upstream-verifier-successor-arena-boundary-reads",
            "argument_read_offsets": [0, runtime_bytes - 1],
            "argument_read_width_bytes": 1,
            "argument_span_bytes": runtime_bytes,
            "verifier_instructions": len(bounded_scalar_stub) // 8,
            "canonical_bpf_sha256":
                source_component.sha256_bytes(bounded_scalar_stub),
            "source_relation_identities": [
                relation["identity"]
                for relation in bounded_scalar_address_offsets],
            "resolved_llvm_sha256": pointer_provenance["llvm_sha256"],
            "native_source_arena_member_nul_relation_required_for_publication":
                True,
            "native_fallback": 0,
        } if bounded_scalar_entry is not None else None),
        "bounded_scalar_publication_groups":
            bounded_scalar_publication_groups,
        "verifier_scalar_pointer_offset_projections":
            scalar_pointer_offset_projections,
        "verifier_runtime_constant_projections":
            runtime_constant_projections,
        "verifier_pointer_load_relocations": pointer_loads,
        "verifier_pointer_traversal_projections":
            pointer_traversal_projections,
        "verifier_bounded_byte_scan_projections":
            bounded_byte_scan_projections,
        "verifier_bounded_koperation_word_scan_projections":
            bounded_koperation_word_scan_projections,
        "verifier_koperation_induction_projections":
            koperation_induction_projections,
        "verifier_constant_countdown_projections":
            constant_countdown_projections,
        "verifier_enclosing_countdown_cycle_projections":
            enclosing_countdown_cycle_projections,
        "verifier_nested_countdown_call_inlinings":
            nested_countdown_call_inlinings,
        "verifier_masked_pointer_index_projections":
            masked_pointer_index_projections,
        "verifier_pointer_projection_accesses":
            pointer_projection_accesses,
        "verifier_caller_stack_self_pointer_projections":
            caller_stack_self_pointer_projections,
        "compiler_call_relocations": calls,
        "upstream_kfunc_relocations": kfunc_calls,
        "numeric_iterator_kfunc_relocations": numeric_iterator_calls,
        "address_relocations": addresses,
        "frozen_runtime_pointer_relocations": frozen_pointers,
        "frozen_runtime_pointer_loads": frozen_pointer_loads,
        "percpu_koperation_specializations": percpu_specializations,
        "canonical_percpu_memory_reads": percpu_memory_reads,
        "canonical_percpu_memory_writes": percpu_memory_writes,
        "canonical_percpu_atomic_updates": percpu_atomic_updates,
        "immutable_sentinel_loop_specializations":
            sentinel_loop_specializations,
        "verifier_mutable_retry_specializations":
            mutable_retry_specializations,
        "verifier_quiescent_retry_chunks": quiescent_retry_chunks,
        "verifier_retry_loop_specializations": retry_loop_specializations,
        "verifier_conditional_retry_specializations":
            conditional_retry_specializations,
        "verifier_nested_retry_specializations":
            nested_retry_specializations,
        "verifier_pointer_scalarizations": pointer_scalarizations,
        "verifier_pointer_argument_bindings": pointer_argument_bindings,
        "verifier_pointer_copy_scalarizations":
            pointer_copy_scalarizations,
        "refused_pointer_copy_scalarizations":
            refused_pointer_copy_scalarizations,
        "verifier_pointer_alignment_masks": pointer_alignment_masks,
        "verifier_pointer_tag_masks": pointer_tag_masks,
        "verifier_pointer_tag_merges": pointer_tag_merges,
        "arenas": ([{"name": "successor-runtime-layout",
                     "slot": 1,
                     "bytes": runtime_bytes}] +
                   ([{"name": "upstream-verifier-immutable-resource-view",
                      "slot": 2,
                      "bytes": VERIFIER_IMMUTABLE_RESOURCE_BYTES}]
                    if bounded_immutable_resources or object_views else []) +
                   list(object_views.values())),
        "bounded_immutable_resource_relocations":
            bounded_immutable_resources,
    }
    metadata["compiler_barrier_kop_instruction_indices"] = \
        compiler_barrier_kop_instruction_indices
    metadata["compiler_barrier_kfunc_btf_id"] = \
        compiler_barrier_kfunc_btf_id
    # The address-space-cast arena is a dedicated map appended as the LAST
    # request entry; the in-guest compiler creates exactly that entry as
    # BPF_MAP_TYPE_ARENA at the successor runtime-layout user base, and every
    # other entry stays a BPF_MAP_TYPE_ARRAY (their canonical access is
    # PSEUDO_MAP_VALUE, which an arena map would turn into a scalar).
    arena_slot = len(metadata["arenas"]) + 1
    cast_arena = {"name": "successor-arena-address-space-cast",
                  "slot": arena_slot, "bytes": runtime_bytes}
    cast_count = 0
    lowered = arena_pointer_load_casts(
        program, scalar_arena_roots=frozenset(scalar_arena_roots))
    if lowered:
        casts = dedupe_arena_pointer_casts(program, lowered)
        word_scalarizations = arena_pointer_word_scalarizations(program, casts)
        metadata["arenas"].append(cast_arena)
        cast_count, old_to_new, landing = apply_arena_pointer_lowering(
            program, arena_slot, casts, word_scalarizations=word_scalarizations)
        remap_arena_pointer_indexes(metadata, old_to_new)
        landing_by_instruction = {
            old_to_new[index]: landing[index]
            for index in range(len(old_to_new))
            if old_to_new[index] != landing[index]
        }
        for record in metadata["btf_global_functions"]:
            record["instruction"] = landing_by_instruction.get(
                record["instruction"], record["instruction"])
        remapped_kfuncs = {
            record["instruction"]
            for record in metadata["upstream_kfunc_relocations"]
        }
        final_subprograms = {0}
        for instruction in range(len(program) // 8):
            opcode, registers, _, immediate = struct.unpack_from(
                "<BBhi", program, instruction * 8)
            if (opcode == BPF_CALL and
                    registers >> 4 == BPF_PSEUDO_CALL and
                    instruction not in remapped_kfuncs):
                final_subprograms.add(instruction + 1 + immediate)
        metadata["btf_subprogram_instructions"] = sorted(final_subprograms)
    if cast_count:
        metadata["slot1_arena_pointer_casts"] = cast_count
        metadata["slot1_arena_pointer_arena_slot"] = arena_slot
        metadata["instructions"] = len(program) // 8
    final_layout = {
        record["component_identity"]: record
        for record in metadata["component_layout"]}
    final_owners = [
        dict(owner, bytes=final_layout[owner["id"]]["packed_instructions"] * 8)
        for owner in selected]
    final_body_offsets = {
        identity: record["body_instruction"] * 8
        for identity, record in final_layout.items()}
    bounded_byte_scan_projections = project_bounded_byte_scan_loops(
        program, final_owners, final_body_offsets,
        pointer_provenance.get("bounded_byte_scan_loops", []), set(),
        pointer_provenance["sidecar_sha256"],
        pointer_provenance["llvm_sha256"])
    metadata["verifier_bounded_byte_scan_projections"] = \
        bounded_byte_scan_projections
    bounded_koperation_word_scan_projections = \
        project_bounded_koperation_word_scan_loops(
            program, final_owners, final_body_offsets,
            pointer_provenance.get("bounded_koperation_word_scan_loops", []),
            metadata["compiler_call_relocations"],
            pointer_provenance["sidecar_sha256"],
            pointer_provenance["llvm_sha256"])
    metadata["verifier_bounded_koperation_word_scan_projections"] = \
        bounded_koperation_word_scan_projections
    # Continuation-boundary authentication is carried into the metadata as
    # evidence, and only its proven subset becomes a decomposition candidate.
    # It is deliberately absent from BOUNDED_LOOP_PROJECTION_KEYS: a cut
    # authenticates what a decomposition would transport, it never discharges
    # a back edge, so it must not silence a real proof obligation.
    metadata["continuation_boundaries"] = validate_continuation_boundaries(
        pointer_provenance.get("continuation_boundaries", []))
    metadata["continuation_boundary_candidates"] = \
        continuation_boundary_candidates(metadata["continuation_boundaries"])
    # The subset of authenticated cuts that P2 can actually carry, and the
    # reason each remaining cut cannot yet cross.  Both are emitted: a refused
    # cut is an obligation this build reports, not a silent omission, so a
    # mapping-free boundary carrying a value P2 cannot transport stays
    # distinguishable from one that still holds a live mapping.
    metadata["continuation_transport_candidates"] = \
        continuation_transport_candidates(metadata["continuation_boundaries"])
    metadata["continuation_transport_refusals"] = \
        continuation_transport_refusals(metadata["continuation_boundaries"])
    # The edge contract joins each transportable cut to the component it enters.
    # A loop cut's back edge targets its own header, so a cut names a
    # cross-component destination only once a decomposition has established
    # which entrypoint each step reaches; until such a mapping is authenticated
    # this is empty, which is the truthful state rather than a fabricated edge.
    # A P1 cut is a loop back edge, and a back edge targets its own function's
    # header, so a cut carries no authenticated cross-component destination: its
    # crossing values reference no relation and name no component. The
    # destination becomes authenticated only once a decomposition establishes
    # which entrypoint each step reaches, which is exactly the artifact this
    # stage does not yet have. The contract is therefore emitted from the
    # destinations that *are* authenticated -- none -- and its emptiness is
    # recorded rather than filled with a fabricated edge, because an invented
    # destination would be an unauthenticated claim about where control goes.
    # One destination map, derived from the cuts' own authenticated ordered
    # effects, feeds both artifacts.  Deriving them from one source is what
    # makes them agree by construction: the edge contract can only name a
    # destination the role designation published, because both read the same
    # mapping, and a destination outside the program's closure was already
    # excluded when the mapping was built.
    # Resolve source ownership against the complete authenticated image before
    # applying the selected-program scope. Otherwise a valid image-wide record
    # owned by an unselected component looks malformed merely because its alias
    # is absent from the unit, rather than being excluded by the scope below.
    continuation_aliases = {
        owner["id"]: list(owner.get("aliases") or ()) for owner in functions}
    continuation_destinations = authenticated_continuation_destinations(
        metadata["continuation_boundaries"], continuation_aliases,
        [owner["id"] for owner in selected], llvm_call_map,
        llvm_external_function_declarations)
    metadata["continuation_destinations"] = continuation_destinations
    metadata["continuation_edge_contract"] = continuation_edge_contract(
        metadata["continuation_boundaries"], continuation_aliases,
        continuation_destinations)
    metadata["entrypoint_role_designation"] = entrypoint_role_designation(
        metadata["continuation_boundaries"], continuation_destinations,
        continuation_aliases)
    return bytes(program), metadata



def migrate_frozen_runtime_state(
        source: bytes, old_symbols: Sequence[Mapping[str, Any]],
        symbols: Sequence[Mapping[str, Any]],
        layout: Sequence[Mapping[str, Any]],
        relocations: Sequence[Mapping[str, Any]],
        certificates: Sequence[Mapping[str, Any]],
        pristine_state: bytes, virtual_base: int) -> tuple[bytes, int, list[dict[str, Any]]]:
    """Rebind unchanged ELF initializer fields in a frozen, never-live image.

    Old applied certificates authenticate the field, not a guessed pointer value.
    New compiler relocations and their original addends determine the new value.
    Runtime-initialized fields that differ from their certificate remain untouched.
    This deliberately does not migrate generated runtime pointers or per-CPU clones.
    """
    image = bytearray(source)
    written = bytearray(len(source))
    old_by_name: dict[str, list[Mapping[str, Any]]] = collections.defaultdict(list)
    for value in old_symbols:
        if value.get("name") and isinstance(value.get("virtual_offset"), int):
            old_by_name[value["name"]].append(value)
    layout_by_id = {value["load_section_id"]: value for value in layout}
    if len(layout_by_id) != len(layout):
        fail("frozen migration has duplicate runtime sections")
    migrated: dict[str, list[dict[str, Any]]] = collections.defaultdict(list)
    count = 0
    for value in symbols:
        if value.get("arena") == "successor-code" or not value.get("name") or not value.get("bytes"):
            continue
        extent = layout_by_id.get(value.get("section_id"))
        old = [candidate for candidate in old_by_name[value["name"]]
               if candidate.get("bytes") == value["bytes"]]
        if extent is None or len(old) != 1:
            continue
        source_offset = old[0]["virtual_offset"]
        target_offset = extent["virtual_offset"] + value["section_offset"]
        size = value["bytes"]
        if (not 0 <= value["section_offset"] <= extent["bytes"] - size or
                source_offset < 0 or source_offset + size > len(source) or target_offset < 0):
            fail("stable runtime symbol migration escapes its source or target section")
        if target_offset + size > len(image):
            written.extend(bytes(target_offset + size - len(image)))
            image.extend(bytes(target_offset + size - len(image)))
        copied = source[source_offset:source_offset + size]
        if written.find(b'\x01', target_offset, target_offset + size) >= 0:
            if any(written[target_offset + i] and image[target_offset + i] != byte
                   for i, byte in enumerate(copied)):
                fail("conflicting stable runtime symbol copies overlap")
        image[target_offset:target_offset + size] = copied
        written[target_offset:target_offset + size] = b'\x01' * size
        migrated[value["section_id"]].append({
            "symbol": value["name"], "section_offset": value["section_offset"],
            "source_offset": source_offset, "target_offset": target_offset, "bytes": size})
        count += 1
    by_id = {value["id"]: value for value in symbols}
    if len(by_id) != len(symbols):
        fail("frozen migration has duplicate load symbols")
    by_place: dict[int, list[Mapping[str, Any]]] = collections.defaultdict(list)
    for certificate in certificates:
        by_place[certificate.get("place")].append(certificate)
    functions: dict[tuple[str, int], list[Mapping[str, Any]]] = collections.defaultdict(list)
    for value in symbols:
        if value.get("arena") == "successor-code" and value.get("symbol_type") == STT_FUNC:
            section = layout_by_id.get(value.get("section_id"))
            offset, size = value.get("section_offset"), value.get("bytes")
            if (section is None or section.get("source_arena") != "successor-code" or
                    section.get("permissions") != "rx" or
                    type(offset) is not int or type(size) is not int or size <= 0 or
                    offset % 8 or size % 8 or not 0 <= offset <= section["bytes"] - size):
                fail("frozen initializer function escapes its canonical code section")
            functions[(value["section_id"], offset)].append(value)
    records = []
    patched: set[int] = set()
    for relocation in relocations:
        if relocation.get("target_arena") != "successor-state" or relocation.get("type") != 2:
            continue
        provider = by_id.get(relocation.get("provider_id"))
        # Only exact compiler state/code providers participate; generated and
        # linker addresses still require their own runtime lineage.
        if provider is None or provider.get("arena") not in {"successor-state", "successor-code"}:
            continue
        code_target = provider["arena"] == "successor-code"
        section = layout_by_id.get(relocation.get("target_section_id"))
        target_section = layout_by_id.get(provider.get("section_id"))
        offset = relocation.get("offset")
        if (relocation.get("relocation") != "R_BPF_64_ABS64" or
                section is None or target_section is None or
                not isinstance(offset, int) or isinstance(offset, bool) or
                not 0 <= offset <= section["bytes"] - 8 or
                section.get("source_arena") != "successor-state" or
                target_section.get("source_arena") != provider["arena"] or
                (code_target and target_section.get("permissions") != "rx")):
            fail("frozen initializer relocation section or width is invalid")
        owners = [owner for owner in migrated[relocation["target_section_id"]]
                  if owner["section_offset"] <= offset and
                  offset + 8 <= owner["section_offset"] + owner["bytes"]]
        if not owners:
            continue
        if len(owners) != 1:
            fail(f"frozen initializer relocation has ambiguous migrated owner: {relocation['id']}")
        owner = owners[0]
        relative = offset - owner["section_offset"]
        old_place = owner["source_offset"] + relative
        new_place = owner["target_offset"] + relative
        candidates = by_place[virtual_base + old_place]
        if len(candidates) != 1:
            fail(f"frozen initializer relocation lacks one old certificate: {owner['symbol']}+{relative}")
        certificate = candidates[0]
        applied = certificate.get("applied_value")
        if (certificate.get("isa") != "bpf" or
                certificate.get("type") != "R_BPF_64_ABS64" or
                certificate.get("native_fallback") != 0 or
                not isinstance(applied, int) or isinstance(applied, bool) or
                not 0 <= applied < 1 << 64):
            fail(f"frozen initializer certificate is invalid: {owner['symbol']}+{relative}")
        record = {"relocation_id": relocation["id"],
                  "source_certificate_id": certificate["id"],
                  "owner_symbol": owner["symbol"], "owner_offset": relative,
                  "source_offset": old_place, "target_offset": new_place}
        expected = struct.pack("<Q", applied)
        if source[old_place:old_place + 8] != expected:
            records.append({**record, "status": "preserved-runtime-initialized-field"})
            continue
        if image[new_place:new_place + 8] != expected:
            fail("frozen initializer field was overwritten by overlapping migration")
        if any(place in patched for place in range(new_place, new_place + 8)):
            fail("frozen initializer relocation fields overlap")
        pristine_place = section["source_arena_offset"] + offset
        if not 0 <= pristine_place <= len(pristine_state) - 8:
            fail("frozen initializer source field escapes authenticated state")
        addend = relocation.get("addend")
        if not isinstance(addend, int) or isinstance(addend, bool):
            fail("frozen initializer relocation addend is malformed")
        if relocation.get("addend_kind") not in {"implicit", "explicit"}:
            fail("frozen initializer relocation lacks addend provenance")
        address = virtual_base + target_section["virtual_offset"] + provider["section_offset"]
        try:
            if provider.get("symbol_type") == whole_image.STT_SECTION:
                if relocation["addend_kind"] == "implicit":
                    address, _, _ = target_successor_runtime.bpf_section_relocation_target(
                        pristine_state, pristine_place, address, 2, addend, provider, target_section, functions)
                else:
                    if not 0 <= provider["section_offset"] + addend < target_section["bytes"]:
                        fail("frozen initializer target escapes its owned section")
                    entry = provider["section_offset"] + addend
                    if code_target and (entry % 8 or not functions.get((provider["section_id"], entry))):
                        fail("frozen initializer code target lacks canonical function identity")
                    address += addend
            else:
                if relocation["addend_kind"] == "implicit":
                    addend += target_successor_runtime.bpf_implicit_data_addend(pristine_state, pristine_place, 2)
                # Data permits a one-past pointer. Code must name the exact
                # canonical function entry, never an interior instruction.
                if code_target and (provider.get("symbol_type") != STT_FUNC or addend != 0):
                    fail("frozen initializer code target is not a canonical function entry")
                if (provider.get("symbol_type") != (STT_FUNC if code_target else 1) or not isinstance(provider.get("bytes"), int) or
                        not 0 <= addend <= provider["bytes"] or
                        not 0 <= provider["section_offset"] <= target_section["bytes"] - provider["bytes"]):
                    fail("frozen initializer target escapes its compiler object")
                address += addend
        except target_successor_runtime.RuntimeError as error:
            fail(str(error))
        if not 0 <= address < 1 << 64:
            fail("frozen initializer target does not fit ABS64")
        struct.pack_into("<Q", image, new_place, address)
        patched.update(range(new_place, new_place + 8))
        records.append({**record, "status": "rebound-unchanged-compiler-initializer",
                        "previous_value": applied, "value": address})
    return bytes(image), count, records


def rebind_generated_function_fields(source, image, certificates, old_symbols,
                                      symbols, layout, segments, virtual_base):
    """Rebind unchanged generated fields from explicit write-time certificates."""
    result = bytearray(image)
    records, seen = [], set()
    for certificate in certificates:
        payload = {k: v for k, v in certificate.items() if k != "id"}
        if (certificate.get("contract") != "generated-function-pointer-field-v1" or
                certificate.get("id") != source_component.stable_id(
                    "generated-function-pointer-field-v1", json.dumps(payload, sort_keys=True, separators=(",", ":"))) or
                certificate.get("native_fallback") != 0):
            fail("generated function field certificate is invalid")
        offset = certificate.get("field_offset")
        if type(offset) is not int or offset % 8 or not 0 <= offset <= min(len(source), len(image)) - 8 or offset in seen:
            fail("generated function field overlaps or escapes frozen image")
        seen.add(offset)
        owners = [v for v in segments if v.get("id") == certificate.get("segment_id")]
        if (len(owners) != 1 or owners[0].get("permissions") != "rw" or
                owners[0].get("donor_resource") is not False or
                not owners[0]["virtual_offset"] <= offset <= owners[0]["virtual_offset"] + owners[0]["bytes"] - 8):
            fail("generated function field lacks owned segment")
        old = [v for v in old_symbols if v.get("id") == certificate.get("function_id")]
        if (len(old) != 1 or old[0].get("symbol_type") != STT_FUNC or
                old[0].get("implementation") != "canonical-bpf" or old[0].get("donor_resource") is not False or
                old[0].get("name") != certificate.get("function_name") or
                old[0].get("section_id") != certificate.get("function_section_id") or
                old[0].get("bytes") != certificate.get("function_bytes") or
                old[0].get("virtual_address") != certificate.get("applied_value") or
                type(old[0].get("virtual_offset")) is not int or old[0]["virtual_offset"] % 8 or
                old[0]["virtual_address"] != virtual_base + old[0]["virtual_offset"] or
                type(old[0].get("bytes")) is not int or old[0]["bytes"] <= 0 or old[0]["bytes"] % 8 or
                not 0 <= old[0]["virtual_offset"] <= len(source) - old[0]["bytes"]):
            fail("generated function field old compiler identity differs")
        targets = [v for v in symbols if v.get("name") == certificate["function_name"]]
        if len(targets) != 1:
            fail("generated function field target is missing or ambiguous")
        target = targets[0]
        sections = [v for v in layout if v.get("load_section_id") == target.get("section_id")]
        if (target.get("arena") != "successor-code" or target.get("symbol_type") != STT_FUNC or
                target.get("donor_resource") is not False or len(sections) != 1 or sections[0].get("source_arena") != "successor-code" or
                sections[0].get("permissions") != "rx" or
                type(target.get("section_offset")) is not int or target["section_offset"] % 8 or
                type(target.get("bytes")) is not int or target["bytes"] <= 0 or target["bytes"] % 8 or
                not 0 <= target["section_offset"] <= sections[0]["bytes"] - target["bytes"]):
            fail("generated function field target is not an exact canonical function")
        applied = certificate["applied_value"]
        record = {"certificate_id": certificate["id"], "field_offset": offset,
                  "source_function_id": old[0]["id"], "target_function_id": target["id"]}
        if struct.unpack_from("<Q", source, offset)[0] != applied:
            if result[offset:offset + 8] != source[offset:offset + 8]:
                fail("generated runtime override was overwritten by migration")
            records.append({**record, "status": "preserved-runtime-initialized-field"})
            continue
        if result[offset:offset + 8] != source[offset:offset + 8]:
            fail("generated function field was overwritten by migration")
        address = virtual_base + sections[0]["virtual_offset"] + target["section_offset"]
        if not 0 <= address < 1 << 64:
            fail("generated function address exceeds ABS64")
        struct.pack_into("<Q", result, offset, address)
        records.append({**record, "status": "rebound-unchanged-generated-function-field",
                        "previous_value": applied, "value": address})
    return bytes(result), records


def rebind_frozen_percpu_initializers(source, image, records, instances,
                                      symbols, layout, relocations, virtual_base):
    """Replay certified template fields in frozen CPU copies.

    Only LLVM/ELF relocation identity determines which fields are pointers and
    whether a target belongs to the same per-CPU instance. Changed generated
    fields remain untouched. No runtime scalar is discovered or retagged.
    """
    try:
        template = target_successor_runtime.percpu_template_layout(layout)
    except target_successor_runtime.RuntimeError as error:
        fail(str(error))
    start, size = template["virtual_offset"], template["bytes"]
    by_relocation = {v["id"]: v for v in relocations}
    by_symbol = {v["id"]: v for v in symbols}
    if len(by_relocation) != len(relocations) or len(by_symbol) != len(symbols):
        fail("per-CPU replay has ambiguous compiler identity")
    cpus, intervals = set(), []
    for instance in instances:
        cpu, delta = instance.get("cpu"), instance.get("percpu_delta")
        if (not isinstance(cpu, int) or isinstance(cpu, bool) or cpu < 0 or cpu in cpus or
                not isinstance(delta, int) or isinstance(delta, bool) or not 0 <= delta <= 0x7fffffff or
                instance.get("owner") != "successor-typed-percpu-arena" or
                instance.get("native_fallback") != 0 or instance.get("donor_resource") is not False or
                instance.get("template_virtual_address") != virtual_base + start or
                instance.get("bytes") != size or instance.get("virtual_offset") != start + delta or
                instance.get("virtual_address") != virtual_base + start + delta or
                not 0 <= start + delta <= min(len(source), len(image)) - size):
            fail("per-CPU replay instance differs from frozen template")
        if delta and any(start + delta < section["virtual_offset"] + section["bytes"] and
                         section["virtual_offset"] < start + delta + size for section in layout):
            fail("per-CPU replay clone overlaps current canonical section")
        if any((section["virtual_offset"] + delta) % section["alignment"]
               for section in layout if section["load_section_id"] in template["section_ids"]):
            fail("per-CPU replay clone lost section alignment")
        if any(start + delta < end and begin < start + delta + size for begin, end in intervals):
            fail("per-CPU replay instances overlap")
        cpus.add(cpu); intervals.append((start + delta, start + delta + size))
    if not instances or sum(v["percpu_delta"] == 0 for v in instances) != 1:
        fail("per-CPU replay lacks one template instance")
    result, output, patched = bytearray(image), [], set()
    for record in records:
        relocation = by_relocation.get(record["relocation_id"])
        if relocation is None:
            fail("per-CPU replay relocation identity is missing")
        if relocation.get("target_section_id") not in template["section_ids"]:
            continue
        old_place, new_place = record["source_offset"], record["target_offset"]
        if (old_place != new_place or not start <= new_place <= start + size - 8):
            fail("per-CPU replay field layout changed")
        if record["status"] != "rebound-unchanged-compiler-initializer":
            continue
        provider = by_symbol.get(relocation.get("provider_id"))
        if provider is None:
            fail("per-CPU replay target identity is missing")
        internal = provider.get("section_id") in template["section_ids"]
        old_value, new_value = record["previous_value"], record["value"]
        if internal and old_value != new_value:
            fail("per-CPU replay internal target layout changed")
        if internal and not all(virtual_base + start <= value <= virtual_base + start + size
                                for value in (old_value, new_value)):
            fail("per-CPU replay internal target escapes template")
        for instance in instances:
            delta = instance["percpu_delta"]
            if not delta:
                continue  # The authenticated template migration already wrote CPU0.
            place = new_place + delta
            if any(i in patched for i in range(place, place + 8)):
                fail("per-CPU replay fields overlap")
            patched.update(range(place, place + 8))
            expected = old_value + (delta if internal else 0)
            replacement = new_value + (delta if internal else 0)
            if not 0 <= expected < 1 << 64 or not 0 <= replacement < 1 << 64:
                fail("per-CPU replay target exceeds ABS64")
            entry = {"cpu": instance["cpu"], "source_instance_identity": instance["id"],
                     "source_certificate_id": record["source_certificate_id"],
                     "relocation_id": record["relocation_id"], "place": virtual_base + place,
                     "owner_symbol": record["owner_symbol"], "owner_offset": record["owner_offset"],
                     "internal_target": internal}
            if struct.unpack_from("<Q", source, place)[0] != expected:
                output.append({**entry, "status": "preserved-runtime-initialized-field"})
                continue
            if struct.unpack_from("<Q", result, place)[0] != expected:
                fail("per-CPU replay destination was overwritten")
            struct.pack_into("<Q", result, place, replacement)
            output.append({**entry, "status": "rebound-unchanged-compiler-initializer",
                           "previous_value": expected, "value": replacement})
    return bytes(result), output


def rebind_frozen_scheduler_fields(source, image, old_symbols, symbols, layout,
                                   instances, virtual_base, *, old_layout_identity, new_layout_identity):
    """Replay explicit generated pointer fields, never discover pointers in bytes.

    The authenticated per-CPU manifest names each field and its generated value.
    Resolve those identities through unique, equal-sized old/new compiler objects.
    This is frozen construction replay, not a live task/lifetime inference.
    """
    if (not isinstance(old_layout_identity, str) or
            not re.fullmatch(r"sha256:[0-9a-f]{64}", old_layout_identity) or
            old_layout_identity != new_layout_identity):
        fail("generated scheduler compiler layout identity changed")
    sections = {v["load_section_id"]: v for v in layout}
    new_by_name = collections.defaultdict(list)
    for symbol in symbols:
        if symbol.get("arena") in {"successor-state", "successor-constant"} and symbol.get("bytes", 0) > 0:
            new_by_name[symbol.get("name")].append(symbol)
    old = [v for v in old_symbols if v.get("bytes", 0) > 0 and
           isinstance(v.get("virtual_offset"), int)]

    def resolve(address, width, writable=False, percpu=False):
        offset = address - virtual_base
        candidates = [v for v in old if v["virtual_offset"] <= offset and
                      offset + width <= v["virtual_offset"] + v["bytes"]]
        # Section aliases are not object identity certificates.
        candidates = [v for v in candidates if len(new_by_name[v.get("name")]) == 1]
        if len(candidates) != 1:
            fail("generated scheduler field lacks one stable compiler object")
        previous = candidates[0]
        target = new_by_name[previous["name"]][0]
        if percpu and not previous.get("section", "").startswith(".data..percpu"):
            fail("generated scheduler field lacks per-CPU source identity")
        extent = sections.get(target.get("section_id"))
        if writable and target.get("arena") != "successor-state":
            fail("generated scheduler field is not writable source state")
        if (target["bytes"] != previous["bytes"] or extent is None or
                not 0 <= target["section_offset"] <= extent["bytes"] - target["bytes"]):
            fail("generated scheduler field compiler object bounds changed")
        relative = offset - previous["virtual_offset"]
        return (extent["virtual_offset"] + target["section_offset"] + relative,
                previous["name"], relative)

    result = bytearray(image)
    records, patched = [], {}
    for instance in instances:
        delta = instance.get("percpu_delta")
        if (instance.get("owner") != "successor-typed-percpu-arena" or
                instance.get("native_fallback") != 0 or instance.get("donor_resource") is not False or
                not isinstance(delta, int) or not 0 <= delta <= 0x7fffffff):
            fail("generated scheduler per-CPU identity is invalid")
        for field, value_key, field_delta in (
                ("runqueue_current_address", "runqueue_current_task", delta),
                ("runqueue_idle_address", "runqueue_idle_task", delta),
                ("scheduler_task_class_address", "scheduler_task_class", 0)):
            place, value = instance.get(field), instance.get(value_key)
            if not all(isinstance(v, int) and not isinstance(v, bool) for v in (place, value)):
                fail("generated scheduler pointer certificate is malformed")
            is_percpu = field != "scheduler_task_class_address"
            if is_percpu and not (instance.get("virtual_address", -1) <= place and
                    place + 8 <= instance.get("virtual_address", -1) + instance.get("bytes", 0)):
                fail("generated scheduler field escapes its per-CPU instance")
            new_place, owner, relative = resolve(
                place - field_delta, 8, writable=True, percpu=is_percpu)
            new_place += field_delta
            if is_percpu and not (instance["virtual_address"] <= virtual_base + new_place and
                    virtual_base + new_place + 8 <= instance["virtual_address"] + instance["bytes"]):
                fail("generated scheduler destination escapes its per-CPU instance")
            new_value, pointee, pointee_relative = resolve(value, 1)
            new_value += virtual_base
            old_place = place - virtual_base
            if (not 0 <= old_place <= len(source) - 8 or
                    not 0 <= new_place <= len(result) - 8):
                fail("generated scheduler field escapes frozen runtime")
            if struct.unpack_from("<Q", source, old_place)[0] != value:
                fail("generated scheduler field differs from frozen certificate")
            if (new_place not in patched and
                    struct.unpack_from("<Q", result, new_place)[0] != value):
                fail("generated scheduler destination differs from preserved field")
            encoded = struct.pack("<Q", new_value)
            for index, byte in enumerate(encoded):
                if new_place + index in patched and patched[new_place + index] != byte:
                    fail("generated scheduler pointer fields overlap")
                patched[new_place + index] = byte
            result[new_place:new_place + 8] = encoded
            records.append({"cpu": instance["cpu"], "field": field,
                            "owner_symbol": owner, "owner_offset": relative,
                            "target_symbol": pointee, "target_offset": pointee_relative,
                            "source_place": place, "place": virtual_base + new_place,
                            "previous_value": value, "value": new_value,
                            "source_instance_identity": instance["id"]})
    return bytes(result), records


def generate(args: argparse.Namespace) -> dict[str, Any]:
    graph_dir = pathlib.Path(args.component_graph).resolve()
    image_dir = pathlib.Path(args.successor_image).resolve()
    portal_dir = pathlib.Path(args.portals).resolve()
    runtime_dir = pathlib.Path(args.runtime_image).resolve()
    output = pathlib.Path(args.output).resolve()
    if output.exists() or output.is_symlink():
        fail("upstream JIT request output already exists")
    graph_manifest_path = graph_dir / "component-graph.manifest.json"
    image_manifest_path = image_dir / "successor-load-image.manifest.json"
    portal_manifest_path = portal_dir / "portal-closure.manifest.json"
    runtime_manifest_path = runtime_dir / "runtime-image.manifest.json"
    graph_manifest = json.loads(graph_manifest_path.read_text(encoding="utf-8"))
    image_manifest = json.loads(image_manifest_path.read_text(encoding="utf-8"))
    portal_manifest = json.loads(portal_manifest_path.read_text(encoding="utf-8"))
    runtime_manifest = json.loads(runtime_manifest_path.read_text(encoding="utf-8"))
    if graph_manifest.get("artifact_kind") != \
            "ebpfos-target-component-graph":
        fail("upstream JIT component graph identity is invalid")
    graph_manifest_sha = source_component.sha256_file(graph_manifest_path)
    if portal_manifest.get("inputs", {}).get(
            "component_graph_manifest_sha256") != graph_manifest_sha:
        fail("portal closure differs from the component graph")
    if runtime_manifest.get("artifact_kind") != \
            "ebpfos-target-successor-runtime-image":
        fail("frozen successor runtime identity is invalid")
    if runtime_manifest.get("canonical_memset_accelerator_hash_bound") is not True:
        fail("frozen successor runtime lacks its hash-bound memset contract")
    image_manifest_sha = source_component.sha256_file(image_manifest_path)
    runtime_source_image_sha = runtime_manifest.get("inputs", {}).get(
        "successor_image_manifest_sha256")
    if not isinstance(runtime_source_image_sha, str):
        fail("frozen successor runtime lacks source image identity")
    code_path = authenticated_artifact(image_dir, image_manifest,
                                       "successor-code.bin")
    providers_path = authenticated_artifact(
        graph_dir, graph_manifest, "providers.ndjson")
    symbols_path = authenticated_artifact(image_dir, image_manifest,
                                          "load-symbols.ndjson")
    assembly_symbols_path = authenticated_artifact(
        image_dir, image_manifest, "assembly-load-symbols.ndjson")
    koperation_symbols_path = authenticated_artifact(
        image_dir, image_manifest, "koperation-load-symbols.ndjson")
    relocations_path = authenticated_artifact(image_dir, image_manifest,
                                              "load-relocations.ndjson")
    sections_path = authenticated_artifact(image_dir, image_manifest,
                                           "load-sections.ndjson")
    linker_path = authenticated_artifact(
        image_dir, image_manifest, "linker-provider-instances.ndjson")
    runtime_layout_path = authenticated_artifact(
        image_dir, image_manifest, "runtime-section-layout.ndjson")
    resolved_llvm_path = authenticated_artifact(
        image_dir, image_manifest, "successor.resolved.ll")
    pointer_provenance_path = authenticated_pointer_provenance(
        image_dir, image_manifest, pathlib.Path(args.pointer_provenance))
    portals_path = authenticated_artifact(portal_dir, portal_manifest,
                                          "portal-table.ndjson")
    runtime_path = authenticated_artifact(
        runtime_dir, runtime_manifest, "successor-runtime.bin")
    runtime_segments_path = authenticated_artifact(
        runtime_dir, runtime_manifest, "runtime-segments.ndjson")
    runtime_symbols_path = authenticated_artifact(
        runtime_dir, runtime_manifest, "runtime-symbols.ndjson")
    applied_relocations_path = authenticated_artifact(
        runtime_dir, runtime_manifest, "applied-relocations.ndjson")
    percpu_instances_path = authenticated_artifact(
        runtime_dir, runtime_manifest, "percpu-instances.ndjson")
    adapter_llvm_path = pathlib.Path(__file__).with_name(
        "target-successor-linux-console-adapter.ll").resolve()
    if image_manifest.get("inputs", {}).get(
            "linux_console_adapter_sha256") != \
            source_component.sha256_file(adapter_llvm_path):
        fail("successor adapter LLVM identity differs from the load image")
    symbols = (load_ndjson(symbols_path) +
               load_ndjson(assembly_symbols_path) +
               load_ndjson(koperation_symbols_path))
    entrypoint_contract_path = getattr(args, "component_entrypoint_contract", None)
    entrypoint_identity = getattr(args, "component_entrypoint_identity", None)
    if entrypoint_contract_path is not None and entrypoint_identity is not None:
        fail("component entrypoint contract and derivation are mutually exclusive")
    entrypoint_aliases = None
    if entrypoint_identity is not None:
        entrypoint_aliases = sorted({value.get("name") for value in symbols
                                     if value.get("id") == entrypoint_identity and
                                     isinstance(value.get("name"), str)})
        if not entrypoint_aliases:
            fail("component entrypoint LLVM ABI is ambiguous")
    pointer_load_providers: dict[str, Mapping[str, Any]] = {}
    for record in image_manifest.get("generated_runtime_pointer_loads", []):
        identity = record.get("provider_id")
        if (not isinstance(identity, str) or identity in pointer_load_providers or
                not isinstance(record.get("volatile"), bool) or
                not isinstance(record.get("loads"), int) or
                record["loads"] <= 0 or
                not any(value.get("id") == identity and
                        value.get("symbol_type") == STT_FUNC and
                        value.get("arena") == "successor-code"
                        for value in symbols)):
            fail("generated runtime pointer load identity is malformed")
        pointer_load_providers[identity] = record
    provider_semantics: dict[str, Mapping[str, Any]] = {}
    for provider in load_ndjson(providers_path):
        identity = provider.get("id")
        semantics = provider.get("semantic_descriptor")
        if not isinstance(identity, str):
            fail("component graph provider lacks an identity")
        if identity in provider_semantics:
            fail("component graph provider identity is duplicated")
        if isinstance(semantics, Mapping):
            provider_semantics[identity] = semantics
    # New images compile the adapter inside the authenticated resolved IR.
    # Historical images carry a separate adapter object and need its source
    # too; reading it twice for a linked image duplicates function identities.
    llvm_paths = ((resolved_llvm_path, adapter_llvm_path)
                  if "successor.linux-console-adapter.bpf.o" in
                  image_manifest["artifacts"] else (resolved_llvm_path,))
    pointer_names = llvm_pointer_globals(llvm_paths)
    pointer_function_names = llvm_pointer_functions(llvm_paths)
    llvm_return_profiles = llvm_function_return_profiles(llvm_paths)
    llvm_abi_profiles = llvm_function_abi_profiles(llvm_paths)
    ptrtoint_function_names = llvm_ptrtoint_functions(llvm_paths)
    pointer_integer_relations = llvm_pointer_integer_relations(llvm_paths)
    nonnull_select_pointer_calls = llvm_nonnull_select_pointer_calls(llvm_paths)
    pointer_provenance = load_pointer_provenance(
        pointer_provenance_path, resolved_llvm_path)
    pointer_symbol_ids = {
        value["id"] for value in symbols
        if value.get("name") in pointer_names and
        value.get("arena") != "successor-code"}
    runtime_segments = load_ndjson(runtime_segments_path)
    runtime_bases = {
        value.get("virtual_address") for value in runtime_segments
        if value.get("virtual_offset") == 0}
    if len(runtime_bases) != 1 or not isinstance(next(iter(runtime_bases)), int):
        fail("frozen successor runtime lacks one virtual base")
    runtime_virtual_base = next(iter(runtime_bases))
    try:
        pointer_provenance["runtime_object_bindings"] = runtime_object_roots.bind_roots(
            pointer_provenance.get("runtime_object_roots", []), runtime_segments,
            runtime_virtual_base,
            image_manifest["inputs"]["llvm_pointer_provenance_runtime_bytes"])
    except ValueError as error:
        fail(str(error))
    try:
        pointer_provenance["published_object_bindings"] = published_roots.bind(
            pointer_provenance.get("published_object_roots", []),
            load_ndjson(authenticated_artifact(runtime_dir, runtime_manifest, "cache-pools.ndjson")),
            runtime_segments, load_ndjson(runtime_symbols_path), runtime_path.read_bytes(),
            runtime_virtual_base, image_manifest["inputs"]["llvm_pointer_provenance_runtime_bytes"])
    except ValueError as error:
        fail(str(error))
    percpu_records = load_ndjson(percpu_instances_path)
    percpu_instances = {value.get("cpu"): value for value in percpu_records}
    if len(percpu_instances) != len(percpu_records):
        fail("frozen per-CPU instance identity is duplicated")
    percpu = percpu_instances.get(args.cpu)
    if (not isinstance(percpu, Mapping) or
            not isinstance(percpu.get("percpu_delta"), int) or
            not 0 <= percpu["percpu_delta"] <= 0x7fffffff):
        fail("requested CPU lacks one frozen per-CPU instance")
    runtime_source = runtime_path.read_bytes()
    runtime_image = runtime_source
    migrated_symbols = 0
    frozen_initializer_relocations = []
    generated_scheduler_relocations = []
    percpu_initializer_relocations = []
    generated_function_relocations = []
    generated_fields = runtime_manifest.get("inputs", {}).get("generated_function_pointer_fields", [])
    fields_by_id = {v.get("id"): v for v in generated_fields}
    if len(fields_by_id) != len(generated_fields):
        fail("generated function field certificate identity is duplicated")
    legacy_generated_fields = []
    for constructor in runtime_manifest.get("inputs", {}).get("cache_constructor_state", []):
        certificate_id = constructor.get("function_pointer_certificate_id")
        if certificate_id is None:
            legacy_generated_fields.append({"function_id": constructor.get("constructor_identity"),
                                            "status": "legacy-generated-field-lacks-write-certificate"})
        else:
            field = fields_by_id.get(certificate_id)
            if (field is None or field.get("function_id") != constructor.get("constructor_identity") or
                    field.get("applied_value") != constructor.get("constructor_address") or
                    field.get("field_offset") != constructor.get("function_pointer_field_offset")):
                fail("generated cache constructor lacks its exact write certificate")
    if runtime_source_image_sha != image_manifest_sha:
        state_path = authenticated_artifact(image_dir, image_manifest, "successor-state.bin")
        runtime_image, migrated_symbols, frozen_initializer_relocations = migrate_frozen_runtime_state(
            runtime_source, load_ndjson(runtime_symbols_path), symbols,
            load_ndjson(runtime_layout_path), load_ndjson(relocations_path),
            load_ndjson(applied_relocations_path), state_path.read_bytes(), runtime_virtual_base)
        runtime_image, generated_scheduler_relocations = rebind_frozen_scheduler_fields(
            runtime_source, runtime_image, load_ndjson(runtime_symbols_path), symbols,
            load_ndjson(runtime_layout_path), list(percpu_instances.values()), runtime_virtual_base,
            old_layout_identity=runtime_manifest.get("inputs", {}).get(
                "process_layout_lineage", {}).get("vmlinux_sha256"),
            new_layout_identity=graph_manifest.get("inputs", {}).get("vmlinux_sha256"))
        runtime_image, percpu_initializer_relocations = rebind_frozen_percpu_initializers(
            runtime_source, runtime_image, frozen_initializer_relocations,
            list(percpu_instances.values()), symbols, load_ndjson(runtime_layout_path),
            load_ndjson(relocations_path), runtime_virtual_base)
        runtime_image, generated_function_relocations = rebind_generated_function_fields(
            runtime_source, runtime_image, generated_fields,
            load_ndjson(runtime_symbols_path), symbols, load_ndjson(runtime_layout_path),
            runtime_segments, runtime_virtual_base)
    provenance_base = image_manifest.get("inputs", {}).get(
        "llvm_pointer_provenance_runtime_base")
    provenance_arena_bytes = image_manifest.get("inputs", {}).get(
        "llvm_pointer_provenance_runtime_bytes")
    try:
        parsed_provenance_base = (int(provenance_base, 0)
                                  if isinstance(provenance_base, str)
                                  else None)
    except ValueError:
        parsed_provenance_base = None
    if (parsed_provenance_base != runtime_virtual_base or
            not isinstance(provenance_arena_bytes, int) or
            isinstance(provenance_arena_bytes, bool) or
            not len(runtime_image) <= provenance_arena_bytes <= 0x7fffffff):
        fail("LLVM pointer provenance arena differs from the runtime layout")
    program, metadata = pack_program(
        code_path.read_bytes(), symbols,
        load_ndjson(relocations_path), load_ndjson(portals_path),
        provider_semantics, pointer_load_providers,
        load_ndjson(sections_path), load_ndjson(linker_path),
        load_ndjson(runtime_symbols_path), load_ndjson(applied_relocations_path),
        load_ndjson(runtime_layout_path),
        bytes(runtime_image), runtime_virtual_base,
        provenance_arena_bytes,
        pointer_symbol_ids, pointer_function_names,
        llvm_return_profiles,
        ptrtoint_function_names,
        llvm_direct_call_map(llvm_paths),
        pointer_integer_relations,
        nonnull_select_pointer_calls,
        pointer_provenance,
        args.cpu, percpu["percpu_delta"], args.root,
        runtime_constant_relations=llvm_runtime_constant_relations(llvm_paths),
        bounded_memset_kfunc_btf_id=args.bounded_memset_kfunc_btf_id,
        compiler_barrier_kfunc_btf_id=args.compiler_barrier_kfunc_btf_id or 0,
        llvm_abi_profiles=llvm_abi_profiles,
        llvm_external_function_declarations=
            llvm_external_declarations(llvm_paths),
        independent_unit_requested=(entrypoint_contract_path is not None or
                                    entrypoint_identity is not None))
    entrypoint_unit = None
    entrypoint_unit_metadata = None
    derived_entrypoint_contract = None
    if entrypoint_contract_path is not None:
        contract_path = pathlib.Path(entrypoint_contract_path).resolve()
        contract_bytes = contract_path.read_bytes()
        contract = json.loads(contract_bytes)
        if source_component.canonical(contract) != contract_bytes:
            fail("component entrypoint contract is not canonical")
        entrypoint_unit, entrypoint_unit_metadata = component_verifier_unit(
            bytes(program), metadata, contract)
    elif entrypoint_identity is not None:
        profiles = [llvm_abi_profiles[alias] for alias in entrypoint_aliases
                    if alias in llvm_abi_profiles]
        profile_shapes = {source_component.canonical({
            "arguments": value["arguments"],
            "return_bits": value["return_bits"],
            "returns_void": value["returns_void"],
        }) for value in profiles}
        if len(profiles) != 1 or len(profile_shapes) != 1:
            fail("component entrypoint LLVM ABI is ambiguous")
        derived_entrypoint_contract, relations = \
            derive_component_entrypoint_contract(
                entrypoint_identity, entrypoint_aliases, profiles[0], pointer_provenance,
                ["arena:successor-runtime-layout"])
        metadata["authenticated_entrypoint_relations"] = relations
        entrypoint_unit, entrypoint_unit_metadata = component_verifier_unit(
            bytes(program), metadata, derived_entrypoint_contract)
    if entrypoint_unit is not None:
        arena_slot = metadata.get(
            "slot1_arena_pointer_arena_slot", len(metadata["arenas"]) + 1)
        entrypoint_unit, entrypoint_unit_metadata = \
            lower_component_verifier_unit_arena_pointer_words(
                entrypoint_unit, entrypoint_unit_metadata, arena_slot)
        if entrypoint_unit_metadata.get("unit_arena_pointer_casts") and \
                arena_slot > len(metadata["arenas"]):
            if arena_slot > MAX_ARENAS:
                fail("component verifier unit exceeds the arena map limit")
            metadata["arenas"].append({
                "name": "successor-arena-address-space-cast",
                "slot": arena_slot, "bytes": provenance_arena_bytes})
        source_kfuncs = {record["instruction"] for record in
                         metadata["upstream_kfunc_relocations"]}
        adapter_instructions = entrypoint_unit_metadata[
            "entry_adapter_instructions"]
        unit_kfuncs = {adapter_instructions + offset
                       for offset, source in enumerate(entrypoint_unit_metadata[
                           "restoration_instruction_map"])
                       if source in source_kfuncs}
        if maximum_verifier_call_frames(
                entrypoint_unit, kernel_subprogram_entries(
                    entrypoint_unit, unit_kfuncs), unit_kfuncs
                ) > UPSTREAM_MAX_CALL_FRAMES:
            fail("upstream verifier call-frame limit is exceeded")
    arena_sizes = [0] * MAX_ARENAS
    for arena in metadata["arenas"]:
        arena_sizes[arena["slot"] - 1] = arena["bytes"]
    kfunc_relocations = metadata["upstream_kfunc_relocations"]
    provenance_records = (
        pointer_provenance["records"] +
        pointer_provenance["read_only_pointer_returns"] +
        pointer_provenance.get("published_readonly_casts", []))
    kfunc_instruction_indices = [
        value["instruction"] for value in kfunc_relocations]
    terminal_records = metadata["terminal_effect_koperation_pairs"]
    bounded_memory = metadata["bounded_memory_koperation"]
    quiescent_records = metadata["verifier_quiescent_retry_chunks"]
    # Call-forest projection can move a terminal sequence's native loop
    # target after the sequence was first reserved.  Its final JA displacement
    # is already checked structurally below; bind the metadata digest to those
    # final emitted bytes rather than the pre-projection displacement.
    terminal_sequence_sha_by_call = {}
    for record in terminal_records:
        sidecar = record["sidecar_instruction"]
        backedge = record["native_backedge_instruction"]
        sequence = program[sidecar * 8:(backedge + 1) * 8]
        _, _, backedge_offset, _ = struct.unpack_from("<BBhi", sequence, 16)
        record["native_backedge_target_instruction"] = \
            backedge + 1 + backedge_offset
        record["terminal_koperation_sequence_bpf_hex"] = sequence.hex()
        record["terminal_koperation_sequence_sha256"] = \
            source_component.sha256_bytes(sequence)
        terminal_sequence_sha_by_call[record["call_instruction"]] = \
            record["terminal_koperation_sequence_sha256"]
    for binding in metadata["compiler_call_relocations"]:
        call = binding.get("terminal_pair_call_instruction")
        if call in terminal_sequence_sha_by_call:
            binding["terminal_sequence_sha256"] = \
                terminal_sequence_sha_by_call[call]
    terminal_kfunc_btf_id, terminal_payload, terminal_instruction_indices = \
        validate_terminal_koperation_pairs(
            program, terminal_records, kfunc_instruction_indices,
            ([bounded_memory["call_instruction"]]
             if bounded_memory is not None else []),
            list(metadata.get("compiler_barrier_kop_instruction_indices", [])))
    aggregate_program = program
    request_kfunc_relocations = kfunc_relocations
    request_terminal_records = terminal_records
    request_bounded_memory = bounded_memory
    request_btf_globals = metadata["btf_global_functions"]
    request_subprogram_entries = metadata["btf_subprogram_instructions"]
    request_cb_indices = list(
        metadata["compiler_barrier_kop_instruction_indices"])
    unsatisfied_loops: list[dict[str, Any]] = []
    if entrypoint_unit is not None:
        restoration = entrypoint_unit_metadata["restoration_instruction_map"]
        # The unit is the entry adapter followed by the restored closure, so a
        # restored instruction's unit index is its restoration position plus
        # the adapter.  Every projected record must use the unit's own axis.
        adapter_instructions = entrypoint_unit_metadata["entry_adapter_instructions"]
        if (len(restoration) + adapter_instructions !=
                len(entrypoint_unit) // 8):
            fail("component verifier unit restoration map is incomplete")
        source_to_units: dict[int, list[int]] = collections.defaultdict(list)
        for unit, source in enumerate(restoration):
            source_to_units[source].append(adapter_instructions + unit)
        source_to_unit = {
            source: units[0] for source, units in source_to_units.items()}
        request_kfunc_relocations = [
            {**record, "instruction": unit}
            for record in kfunc_relocations
            for unit in source_to_units.get(record["instruction"], ())]
        request_terminal_records = []
        for record in terminal_records:
            indices = (record["sidecar_instruction"],
                       record["call_instruction"],
                       record["native_backedge_instruction"])
            copies = [source_to_units.get(value, ()) for value in indices]
            if any(copies) and (not all(copies) or
                                len({len(value) for value in copies}) != 1):
                fail("component verifier unit splits terminal KOperation")
            for sidecar, call, backedge in zip(*copies):
                if (call - sidecar != indices[1] - indices[0] or
                        backedge - call != indices[2] - indices[1]):
                    fail("component verifier unit splits terminal KOperation")
                request_terminal_records.append({
                    **record,
                    "sidecar_instruction": sidecar,
                    "call_instruction": call,
                    "native_backedge_instruction": backedge,
                })
        # A unit executes its closure from instruction 0, so every backward edge
        # in it is a loop the verifier must bound by itself.  The aggregate
        # carries the same bytes, but a loop the aggregate never entered is
        # entered here, which is why an unbounded loop surfaces as the unit's
        # frontier rather than the aggregate's.  Record the exact obligation for
        # each backward edge no authenticated bounded-loop relation covers, so
        # the missing proof is named at compilation time instead of appearing as
        # a load-time jump-complexity failure that names no cause.
        unsatisfied_loops = component_unit_unproven_loops(
            entrypoint_unit, entrypoint_unit_metadata["component_layout"],
            restoration, adapter_instructions, metadata)
        if (bounded_memory is not None and
                len(source_to_units.get(
                    bounded_memory.get("call_instruction"), ())) > 1):
            fail("component verifier unit duplicates bounded-memory KOperation")
        request_bounded_memory = component_unit_bounded_memory_koperation(
            bounded_memory, source_to_unit,
            metadata["compiler_call_relocations"])
        request_cb_indices = [
            unit
            for index in metadata["compiler_barrier_kop_instruction_indices"]
            for unit in source_to_units.get(index, ())]
        request_btf_globals = [
            {**record, "instruction": unit}
            for record in metadata["btf_global_functions"]
            for unit in source_to_units.get(record["instruction"], ())]
        # The kernel enumerates subprograms from real pseudo-call targets, so
        # func_info must name exactly those plus the main program entry at 0.
        # The entry adapter is the main program and the root component body
        # falls through into it, so the root body is *not* a separate
        # subprogram however many component bodies the closure holds.
        program = entrypoint_unit
        request_subprogram_entries = sorted(
            {0} | {instruction + 1 + immediate
                   for instruction in range(len(entrypoint_unit) // 8)
                   for opcode, registers, _, immediate in
                   [struct.unpack_from("<BBhi",
                                       entrypoint_unit, instruction * 8)]
                   if (opcode == BPF_CALL and
                       registers >> 4 == BPF_PSEUDO_CALL and
                       instruction not in {
                           record["instruction"]
                           for record in request_kfunc_relocations})})
        kfunc_instruction_indices = [
            record["instruction"] for record in request_kfunc_relocations]
        if request_terminal_records:
            terminal_kfunc_btf_id = request_terminal_records[0][
                "terminal_kfunc_btf_id"]
            terminal_payload = request_terminal_records[0]["terminal_payload"]
            terminal_instruction_indices = [record["call_instruction"]
                                             for record in
                                             request_terminal_records]
        else:
            terminal_kfunc_btf_id = 0
            terminal_payload = 0
            terminal_instruction_indices = []
    # The authenticated provenance describes the whole image; a verifier unit
    # only owes closure for the components and relocations it actually emits.
    selected_ids = set(
        (entrypoint_unit_metadata or metadata)["component_identities"])
    selected_names = {
        value["name"] for value in symbols
        if value.get("id") in selected_ids and
        isinstance(value.get("name"), str)}
    provenance_by_identity = {
        value["identity"]: value for value in provenance_records}
    exact_provenance_records = [
        value for value in pointer_provenance["records"]
        if value.get("function") in selected_names]
    derived_provenance_records = [
        value for value in (
            pointer_provenance["read_only_pointer_returns"] +
            pointer_provenance.get("published_readonly_casts", []))
        if value.get("caller_function", value.get("function")) in
        selected_names]
    if (len(request_kfunc_relocations) > MAX_KFUNC_RELOCATIONS or
            len(provenance_by_identity) != len(provenance_records) or
            any(value["identity"] not in provenance_by_identity or
                value["kfunc_btf_id"] !=
                provenance_by_identity[value["identity"]]["kfunc_btf_id"] or
                value["object_btf_id"] !=
                provenance_by_identity[value["identity"]]["object_btf_id"]
                for value in request_kfunc_relocations) or
            any(sum(value["identity"] == record["identity"]
                    for value in request_kfunc_relocations) !=
                record["kfunc_call_count"]
                for record in exact_provenance_records) or
            (derived_provenance_records and
             not any(sum(value["identity"] == record["identity"]
                         for value in request_kfunc_relocations) >=
                     record["source_call_count"]
                     for record in derived_provenance_records))):
        fail("upstream kfunc relocation closure is incomplete")
    # A kfunc relocation is the only thing that resolves a canonical
    # PSEUDO_CALL marker (src_reg PSEUDO_CALL, imm -1).  Advertising none is
    # therefore coherent exactly when the emitted program carries none: a
    # marker left behind would reach the verifier unresolved, and a kfunc
    # BTF identity advertised without a relocation would claim a callee the
    # request never calls.  Fail closed on the first and zero the identity
    # pair for the second, so the header never states more than the program.
    unresolved_markers = [
        instruction for instruction in range(len(program) // 8)
        if struct.unpack_from("<BBhi", program, instruction * 8)[:2] ==
        (BPF_CALL, BPF_PSEUDO_CALL << 4) and
        struct.unpack_from("<BBhi", program, instruction * 8)[2:] == (0, -1)]
    if unresolved_markers and not request_kfunc_relocations:
        fail("upstream JIT request has unresolved canonical kfunc calls")
    if request_kfunc_relocations:
        request_kfunc_btf_id = provenance_records[0]["kfunc_btf_id"]
        request_object_btf_id = provenance_records[0]["object_btf_id"]
    else:
        request_kfunc_btf_id = 0
        request_object_btf_id = 0
    kfunc_instruction_indices.extend(
        [0] * (MAX_KFUNC_RELOCATIONS - len(kfunc_instruction_indices)))
    terminal_instruction_indices.extend(
        [0] * (MAX_TERMINAL_KOP_PAIRS -
               len(terminal_instruction_indices)))
    emit_btf = bool(getattr(args, "btf_global_functions", False))
    if emit_btf:
        btf, func_info = program_btf(request_btf_globals,
                                     request_subprogram_entries)
    else:
        btf, func_info = b"", b""
    request_version = BTF_FORMAT_VERSION if emit_btf else FORMAT_VERSION
    bounded_count = int(request_bounded_memory is not None)
    bounded_btf_id = (request_bounded_memory["kfunc_btf_id"]
                      if request_bounded_memory is not None else 0)
    bounded_payload = (request_bounded_memory["payload"]
                       if request_bounded_memory is not None else 0)
    bounded_call = (request_bounded_memory["call_instruction"]
                    if request_bounded_memory is not None else 0)
    cb_indices = list(request_cb_indices)
    cb_btf_id = int(metadata.get("compiler_barrier_kfunc_btf_id", 0))
    cb_payload = COMPILER_BARRIER_PAYLOAD if cb_btf_id else 0
    cb_count = len(cb_indices)
    if cb_count > MAX_COMPILER_BARRIER_KOP_SITES:
        fail("compiler-barrier KOperation site count exceeds the ABI limit")
    if cb_indices:
        cb_indices = cb_indices + [0] * (
            MAX_COMPILER_BARRIER_KOP_SITES - len(cb_indices))
    else:
        cb_indices = [0] * MAX_COMPILER_BARRIER_KOP_SITES
    header = HEADER.pack(MAGIC, request_version, HEADER.size,
                         len(program) // 8, len(metadata["arenas"]),
                         HEADER.size, *arena_sizes,
                         len(request_kfunc_relocations),
                         request_kfunc_btf_id,
                         request_object_btf_id, 0,
                         *kfunc_instruction_indices,
                         len(request_terminal_records), terminal_kfunc_btf_id,
                         terminal_payload, *terminal_instruction_indices,
                         bounded_count, bounded_btf_id, bounded_payload,
                         bounded_call,
                         cb_count, cb_payload, cb_btf_id,
                         *cb_indices,
                         len(btf))
    request = header + program + btf + func_info
    stage = pathlib.Path(tempfile.mkdtemp(
        prefix=".target-upstream-jit-request-", dir=output.parent))
    try:
        (stage / "upstream-jit-request.bin").write_bytes(request)
        (stage / "program.bpf.bin").write_bytes(program)
        if entrypoint_unit is not None:
            (stage / "aggregate-program.bpf.bin").write_bytes(
                aggregate_program)
            (stage / "component-verifier-unit.bpf.bin").write_bytes(
                entrypoint_unit)
            (stage / "component-verifier-unit.manifest.json").write_bytes(
                source_component.canonical(entrypoint_unit_metadata))
        if derived_entrypoint_contract is not None:
            (stage / "component-entrypoint-contract.json").write_bytes(
                source_component.canonical(derived_entrypoint_contract))
        # The edge contract is what the image stage consumes to authenticate
        # the crossings into its designated roles.  It is emitted even when no
        # crossing can be named yet, so the artifact's absence of edges is
        # recorded rather than left to be inferred from a missing file.
        (stage / "continuation-edge-contract.json").write_bytes(
            source_component.canonical(metadata[
                "continuation_edge_contract"]))
        (stage / "entrypoint-role-contract.json").write_bytes(
            source_component.canonical(metadata[
                "entrypoint_role_designation"]))
        if emit_btf:
            (stage / "program.btf.bin").write_bytes(btf)
            (stage / "program.func-info.bin").write_bytes(func_info)
        request_sha256 = source_component.sha256_bytes(request)
        request_identity = source_component.stable_id(
            "upstream-linux-bpf-verifier-x86-jit-request-v4",
            request_sha256, metadata["root_component_identity"],
            *metadata["component_identities"],
            *(record["source_relation_identity"]
              for record in terminal_records),
            *(record["source_binding_identity"]
              for record in terminal_records),
            *(record["source_relation_identity"]
              for record in quiescent_records),
            *(record["source_binding_identity"]
              for record in quiescent_records))
        for record in metadata["terminal_effect_koperation_pairs"]:
            record["request_identity"] = request_identity
            binding_kind = record["terminal_binding_kind"]
            if binding_kind == "llvm-terminal-effect-call-pair":
                identity_domain = \
                    "upstream-verifier-llvm-terminal-koperation-sequence-v3"
            elif binding_kind == "llvm-terminal-sink-backedge":
                identity_domain = (
                    "upstream-verifier-llvm-terminal-sink-koperation-"
                    "sequence-v2")
            elif binding_kind == "llvm-read-consistency-retry-backedge":
                identity_domain = (
                    "upstream-verifier-llvm-read-consistency-retry-"
                    "koperation-sequence-v1")
            else:
                fail("terminal KOperation binding kind is invalid")
            record["identity"] = source_component.stable_id(
                identity_domain,
                request_identity, record["source_binding_identity"],
                record["source_relation_identity"],
                record["program_canonical_bpf_sha256"],
                record["component_identity"],
                record["terminal_kfunc_symbol"],
                record["terminal_kfunc_btf_id"],
                record["terminal_payload"],
                record["terminal_koperation_sequence_sha256"],
                record["sidecar_instruction"],
                record["call_instruction"],
                record["native_backedge_instruction"],
                record["native_backedge_target_instruction"])
        for record in quiescent_records:
            record["request_identity"] = request_identity
            record["identity"] = source_component.stable_id(
                "upstream-verifier-llvm-quiescent-retry-chunk-v3",
                request_identity, record["source_binding_identity"],
                json.dumps(record["source_relation"], sort_keys=True,
                           separators=(",", ":")),
                record["source_sidecar_sha256"],
                record["resolved_llvm_sha256"],
                record["program_canonical_bpf_sha256"],
                record["component_identity"],
                record["canonical_component_bpf_sha256"],
                *record["counter_increment_instructions"],
                *record["backedge_instructions"])
        for group in metadata["bounded_scalar_publication_groups"]:
            identity_parts: list[object] = []
            for target in group["target_calls"]:
                identity_parts.extend((
                    target["role"], target["target_component_identity"],
                    target["packed_instruction"],
                    target["original_canonical_bpf_sha256"],
                    target["verifier_projected_bpf_sha256"]))
            group["request_identity"] = request_identity
            group["identity"] = source_component.stable_id(
                "upstream-bounded-scalar-atomic-publication-group-v2",
                group["source_relation_identity"], request_identity,
                group["program_canonical_bpf_sha256"],
                group["verifier_placeholder_identity"],
                group["resolved_llvm_sha256"], *identity_parts)
        request_root = metadata
        aggregate_root = None
        if entrypoint_unit is not None:
            request_root = component_verifier_request_root(
                metadata, entrypoint_unit_metadata, source_to_units)
            aggregate_root = metadata
        manifest = {
            "artifact_kind": "ebpfos-upstream-linux-bpf-jit-request",
            "format_version": FORMAT_VERSION,
            "request_identity": request_identity,
            "request_sha256": request_sha256,
            "inputs": {
                "component_graph_manifest_sha256": graph_manifest_sha,
                "successor_image_manifest_sha256":
                    source_component.sha256_file(image_manifest_path),
                "portal_manifest_sha256":
                    source_component.sha256_file(portal_manifest_path),
                "runtime_manifest_sha256":
                    source_component.sha256_file(runtime_manifest_path),
                "runtime_source_image_manifest_sha256":
                    runtime_source_image_sha,
                "resolved_llvm_sha256":
                    source_component.sha256_file(resolved_llvm_path),
                "llvm_pointer_provenance_sha256":
                    source_component.sha256_file(pointer_provenance_path),
                # The kfunc BTF ids in the sidecar name types in one specific
                # vmlinux. A gate that boots a different kernel resolves them
                # to different functions and rejects the program at load with
                # "kfunc btf_id N is not registered as a KOperation", after a
                # full boot. Carry the identity so the runner can refuse
                # before spending one.
                "llvm_pointer_provenance_vmlinux_sha256":
                    image_manifest.get("inputs", {}).get(
                        "llvm_pointer_provenance_vmlinux_sha256"),
                "adapter_llvm_sha256":
                    source_component.sha256_file(adapter_llvm_path),
                "generator_sha256": source_component.sha256_file(
                    pathlib.Path(__file__).resolve()),
                **({"component_entrypoint_contract_sha256":
                    source_component.sha256_file(
                        pathlib.Path(entrypoint_contract_path).resolve())}
                   if entrypoint_contract_path is not None else {}),
                **({"derived_component_entrypoint_identity": entrypoint_identity}
                   if entrypoint_identity is not None else {}),
            },
            "root": request_root,
            **({"aggregate_root": aggregate_root}
               if aggregate_root is not None else {}),
            **({"component_verifier_unit": entrypoint_unit_metadata}
               if entrypoint_unit_metadata is not None else {}),
            # A unit runs its closure from instruction 0, so a backward edge no
            # authenticated relation bounds is a proof obligation this build has
            # not discharged.  Naming it here keeps the gap in the artifact
            # instead of only in a load-time jump-complexity failure.
            "unproven_bounded_loops":
                unsatisfied_loops if entrypoint_unit is not None else [],
            # Authenticated continuation cuts, and the subset whose every
            # crossing value is transportable.  Recording both keeps the
            # unresolved live page/mapping obligation visible in the artifact
            # rather than implied by an absent candidate.  These are evidence
            # for a later decomposition; they discharge no back edge, which is
            # why both entries above survive alongside them.
            "continuation_boundaries":
                metadata["continuation_boundaries"],
            "continuation_boundary_candidates":
                metadata["continuation_boundary_candidates"],
            # The cuts P2 can actually transport, and why the rest cannot yet.
            "continuation_transport_candidates":
                metadata["continuation_transport_candidates"],
            "continuation_transport_refusals":
                metadata["continuation_transport_refusals"],
            "runtime_state_migration": {
                "generated_scheduler_relocations": generated_scheduler_relocations,
                "generated_function_relocations": generated_function_relocations,
                "legacy_uncertified_generated_function_fields": legacy_generated_fields,
                "percpu_initializer_relocations": percpu_initializer_relocations,
                "required": runtime_source_image_sha != image_manifest_sha,
                "stable_symbols_migrated": migrated_symbols,
                "frozen_initializer_relocations": frozen_initializer_relocations,
                "source_image_manifest_sha256": runtime_source_image_sha,
                "target_image_manifest_sha256": image_manifest_sha,
            },
            "cpu_specialization": {
                "cpu": args.cpu,
                "percpu_delta": percpu["percpu_delta"],
                "percpu_instance_identity": percpu["id"],
            },
            "terminal_koperation_request": {
                "pair_count": len(terminal_records),
                "kfunc_btf_id": terminal_kfunc_btf_id,
                "payload": terminal_payload,
                "call_instruction_indices": terminal_instruction_indices[
                    :len(terminal_records)],
                "maximum_pairs": MAX_TERMINAL_KOP_PAIRS,
            },
            "bounded_memory_koperation_request": request_bounded_memory,
            "compiler_service": {
                "kind": "isolated-upstream-linux-bpf-verifier-x86-jit",
                "business_semantics": 0,
                "compiler_portal": "generated-generic-metered",
                "requests": 1,
            },
            "admission_requirements": [
                "component-digest", "abi-import-export-root-portal",
                "cpu-features", "linux-verifier-jit-build-identity",
                "canonical-bpf-bytes", "emitted-native-bytes"],
            "artifacts": {},
            "donor_assisted": True, "zero_donor": False,
            "business_data_path_donor_entries_required": 0,
            "upstream_verification_complete": False,
            "upstream_jit_complete": False,
            "publication_ready": False, "execution_ready": False,
            "unknown": 0, "native_fallback": 0,
        }
        names = ["upstream-jit-request.bin", "program.bpf.bin"]
        if entrypoint_unit is not None:
            names.extend(["aggregate-program.bpf.bin",
                          "component-verifier-unit.bpf.bin",
                          "component-verifier-unit.manifest.json"])
        if derived_entrypoint_contract is not None:
            names.append("component-entrypoint-contract.json")
        if emit_btf:
            names.extend(["program.btf.bin", "program.func-info.bin"])
        for name in names:
            path = stage / name
            manifest["artifacts"][name] = {
                "file": name, "bytes": path.stat().st_size,
                "sha256": source_component.sha256_file(path),
            }
        (stage / "upstream-jit-request.manifest.json").write_bytes(
            source_component.canonical(manifest))
        stage.rename(output)
        return manifest
    except BaseException:
        shutil.rmtree(stage, ignore_errors=True)
        raise


def parse_args(argv: Sequence[str]) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--component-graph")
    parser.add_argument("--successor-image")
    parser.add_argument("--portals")
    parser.add_argument("--runtime-image")
    parser.add_argument("--cpu", type=int)
    parser.add_argument("--root")
    parser.add_argument("--pointer-provenance")
    parser.add_argument("--bounded-memset-kfunc-btf-id",
                        type=int)
    parser.add_argument("--compiler-barrier-kfunc-btf-id", type=int,
                        help="BTF id of bpf_ebpfos_kprog_compiler_barrier, so "
                             "portal calls to Linux's barrier() lower to it")
    parser.add_argument("--btf-global-functions", action="store_true",
                        help="experimentally attach scalar global FUNC BTF")
    parser.add_argument(
        "--component-entrypoint-contract",
        help="canonical source-authenticated typed independent-unit contract")
    parser.add_argument(
        "--component-entrypoint-identity",
        help="derive a typed independent-unit contract for this component id")
    parser.add_argument("--entrypoint-continuation-contract-source-image",
                        help="emit paired contracts from this authenticated image")
    parser.add_argument(
        "--entrypoint-verifier-unit-manifest",
        help="scope paired contracts to this authenticated verifier unit")
    parser.add_argument("--output", required=True)
    args = parser.parse_args(argv)
    if args.entrypoint_continuation_contract_source_image is None:
        required = ("component_graph", "successor_image", "portals",
                    "runtime_image", "cpu", "root", "pointer_provenance",
                    "bounded_memset_kfunc_btf_id")
        if any(getattr(args, name) is None for name in required):
            parser.error("full request generation arguments are required")
    return args


def main(argv: Sequence[str] | None = None) -> int:
    try:
        args = parse_args(sys.argv[1:] if argv is None else argv)
        if args.entrypoint_continuation_contract_source_image is not None:
            counts = emit_entrypoint_continuation_contracts(
                args.entrypoint_continuation_contract_source_image,
                args.output, args.entrypoint_verifier_unit_manifest)
            print("TARGET_UPSTREAM_ENTRYPOINT_CONTRACT_PASS roles=%d edges=%d" %
                  (counts["roles"], counts["edges"]))
            return 0
        manifest = generate(args)
    except (RequestError, OSError, UnicodeError, json.JSONDecodeError,
            whole_image.WholeImageError) as error:
        print(f"target-upstream-jit-request: {error}", file=sys.stderr)
        return 2
    root = manifest["root"]
    print("TARGET_UPSTREAM_JIT_REQUEST_PASS components=%d instructions=%d "
          "compiler_calls=%d donor_assisted=1 zero_donor=0 "
          "business_data_path_donor_entries_required=0" % (
              len(root["component_identities"]), root["instructions"],
              len(root["compiler_call_relocations"])))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
