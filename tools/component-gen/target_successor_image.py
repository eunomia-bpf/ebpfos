#!/usr/bin/env python3
"""Link the tinyconfig graph and canonical providers into a load-image closure.

The result contains exact successor-owned code/constant/state arena bytes,
symbol identities and every relocation.  Undefined edges are restricted to
the already classified KOperation, assembly-semantic, state and linker
providers.  This stage deliberately does not claim successor verification,
relocation application, root publication or execution.
"""

from __future__ import annotations

import argparse
import collections
import json
import pathlib
import re
import shutil
import subprocess
import sys
import tempfile
from typing import Any, Mapping, Sequence

import percpu_pointer_roots
import atomic_source_lowering
import elf_audit
import published_roots
import source_component
import target_component_graph
import target_component_providers
import target_koperation_closure
import target_source_closure
import whole_image


FORMAT_VERSION = 1
REPOSITORY_BPFTOOL = (pathlib.Path(__file__).resolve().parents[2] /
                      "kernel/tools/bpf/bpftool/bpftool")
RELOCATION_NAMES = {1: "R_BPF_64_64", 2: "R_BPF_64_ABS64",
                    3: "R_BPF_64_ABS32", 4: "R_BPF_64_NODYLD32",
                    10: "R_BPF_64_32"}
PROVIDER_RELOCATIONS = {
    "verified-koperation-leaf": {10},
    "generated-assembly-semantic-component": {1, 2, 3, 4, 10},
    "successor-owned-assembly-state": {1, 2, 3, 4},
    "generated-successor-linker-symbol": {1, 2, 3, 4},
    "generated-kbuild-symbol-alias": {10},
}
ARENAS = {
    "successor-code": {"permissions": "rx"},
    "successor-constant": {"permissions": "r"},
    "successor-state": {"permissions": "rw"},
}
KOPERATION_ARENAS = {
    "successor-koperation-code": {"permissions": "rx"},
    "successor-koperation-constant": {"permissions": "r"},
    "successor-koperation-state": {"permissions": "rw"},
}
ASSEMBLY_ARENAS = {
    "successor-assembly-code": {"permissions": "rx"},
    "successor-assembly-constant": {"permissions": "r"},
    "successor-assembly-state": {"permissions": "rw"},
}
X86_RELOCATION_NAMES = {
    1: "R_X86_64_64", 2: "R_X86_64_PC32", 4: "R_X86_64_PLT32",
    10: "R_X86_64_32", 11: "R_X86_64_32S",
}
SCHED_CLASS_SECTION_ORDER = (
    "__stop_sched_class", "__dl_sched_class", "__rt_sched_class",
    "__fair_sched_class", "__ext_sched_class", "__idle_sched_class",
)
RUNTIME_POINTER_LOAD_SYMBOL = "__ebpfos_generated_runtime_pointer_load"
RUNTIME_VOLATILE_POINTER_LOAD_SYMBOL = \
    "__ebpfos_generated_runtime_volatile_pointer_load"


class ImageError(ValueError):
    pass


def fail(message: str) -> None:
    raise ImageError(message)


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


GUARDED_POINTER_INTEGER_CONVERSION_REQUIRED = {
    "address_influencing_base_address_spaces",
    "address_influencing_gep_count",
    "address_taken", "call_site_count", "callers", "callers_complete",
    "conversion_bits", "conversion_instruction_ordinal",
    "fail_closed_on_ambiguity", "function",
    "guard_branch_instruction_ordinal", "guard_compare_instruction_ordinal",
    "guard_lower_bound", "guard_nonnull_successor_index", "guard_predicate",
    "guard_relation", "identity", "integer_derived_call_site_count",
    "integer_use_closure", "integer_use_instruction_count",
    "nonnull_callers_pass_object_pointers",
    "null_constant_call_site_count", "object_pointer_call_site_count",
    "parameter_index", "relation_kind", "transform",
    "unclassified_call_site_count",
}
GUARDED_POINTER_INTEGER_CALLER_REQUIRED = {
    "argument_class", "call_count", "function", "object_identity",
}
GUARDED_POINTER_INTEGER_ARGUMENT_CLASSES = {
    "null-constant", "object-pointer", "integer-derived-pointer",
    "unclassified",
}


def validate_guarded_pointer_integer_conversions(
        records: Any) -> list[dict[str, Any]]:
    """A sidecar written before this relation existed simply omits it."""
    if records is None:
        return []
    if (not isinstance(records, list) or
            any(not isinstance(record, dict) or
                set(record) != GUARDED_POINTER_INTEGER_CONVERSION_REQUIRED
                for record in records)):
        fail("LLVM guarded pointer/integer conversion sidecar is incomplete")
    keys = [(record["function"], record["parameter_index"],
             record["conversion_instruction_ordinal"]) for record in records]
    if (keys != sorted(keys) or len(keys) != len(set(keys)) or
            len({record["identity"] for record in records}) != len(records)):
        fail("LLVM guarded pointer/integer conversion identity is ambiguous")
    for record in records:
        if (not isinstance(record["function"], str) or
                not record["function"] or
                not isinstance(record["identity"], str) or
                record["identity"] !=
                "llvm-guarded-pointer-integer-conversion:"
                f"{record['function']}:{record['parameter_index']}:"
                f"{record['conversion_instruction_ordinal']}" or
                record["relation_kind"] !=
                "guarded-pointer-integer-conversion" or
                record["transform"] !=
                "authentication-only-no-ir-rewrite" or
                record["guard_relation"] !=
                "every-entry-path-to-conversion-crosses-nonnull-edge" or
                record["fail_closed_on_ambiguity"] is not True):
            fail("LLVM guarded pointer/integer conversion contract differs")
        # The conversion's integer may index a getelementptr, and that index
        # does reach a dereferenced address. The relation must say so: only a
        # conversion with no such use may claim no address influence, and the
        # consumer still owes the canonical-BPF proof that each influenced
        # access carries no verifier-checked, value-dependent bound.
        geps = record["address_influencing_gep_count"]
        spaces = record["address_influencing_base_address_spaces"]
        if (type(geps) is not int or geps < 0 or
                record["integer_use_closure"] != (
                    "scalar-only-getelementptr-index" if geps else
                    "scalar-only-no-address-influence")):
            fail("LLVM guarded pointer/integer conversion misreports its "
                 "address influence")
        if (not isinstance(spaces, list) or
                any(type(space) is not int or space < 0 for space in spaces) or
                spaces != sorted(set(spaces)) or bool(spaces) != bool(geps)):
            fail("LLVM guarded pointer/integer conversion address spaces "
                 "are invalid")
        ordinals = [record["guard_compare_instruction_ordinal"],
                    record["guard_branch_instruction_ordinal"],
                    record["conversion_instruction_ordinal"]]
        if (any(type(value) is not int or value <= 0 for value in ordinals) or
                ordinals != sorted(ordinals) or
                len(set(ordinals)) != len(ordinals)):
            fail("LLVM guarded pointer/integer conversion order differs")
        if (record["guard_predicate"] not in
                {"eq", "ne", "ugt", "uge", "ult", "ule"} or
                type(record["guard_lower_bound"]) is not int or
                record["guard_lower_bound"] < 1 or
                record["guard_nonnull_successor_index"] not in (0, 1)):
            fail("LLVM guarded pointer/integer conversion guard is not "
                 "an unsigned non-NULL bound")
        counts = [record["null_constant_call_site_count"],
                  record["object_pointer_call_site_count"],
                  record["integer_derived_call_site_count"],
                  record["unclassified_call_site_count"]]
        if (type(record["call_site_count"]) is not int or
                any(type(value) is not int or value < 0 for value in counts) or
                sum(counts) != record["call_site_count"] or
                type(record["conversion_bits"]) is not int or
                record["conversion_bits"] <= 0 or
                type(record["parameter_index"]) is not int or
                record["parameter_index"] < 0 or
                type(record["integer_use_instruction_count"]) is not int or
                record["integer_use_instruction_count"] < 0 or
                not isinstance(record["address_taken"], bool) or
                not isinstance(record["callers_complete"], bool) or
                not isinstance(
                    record["nonnull_callers_pass_object_pointers"], bool)):
            fail("LLVM guarded pointer/integer conversion census differs")
        callers = record["callers"]
        if (not isinstance(callers, list) or
                any(not isinstance(caller, dict) or
                    set(caller) != GUARDED_POINTER_INTEGER_CALLER_REQUIRED or
                    not isinstance(caller["function"], str) or
                    not caller["function"] or
                    not isinstance(caller["object_identity"], str) or
                    not caller["object_identity"] or
                    caller["argument_class"] not in
                    GUARDED_POINTER_INTEGER_ARGUMENT_CLASSES or
                    type(caller["call_count"]) is not int or
                    caller["call_count"] < 1 for caller in callers)):
            fail("LLVM guarded pointer/integer conversion caller is invalid")
        names = [caller["function"] for caller in callers]
        if names != sorted(names) or len(names) != len(set(names)):
            fail("LLVM guarded pointer/integer conversion callers are "
                 "unordered or duplicated")
        reported_calls = sum(caller["call_count"] for caller in callers)
        if (reported_calls > record["call_site_count"] or
                (record["callers_complete"] and
                 reported_calls != record["call_site_count"])):
            fail("LLVM guarded pointer/integer conversion caller census "
                 "does not close")
        # The aggregate may only claim every call site is a NULL constant or a
        # source object address when nothing was left unproved.
        if (record["nonnull_callers_pass_object_pointers"] !=
                (not record["address_taken"] and
                 record["callers_complete"] and
                 not record["integer_derived_call_site_count"] and
                 not record["unclassified_call_site_count"])):
            fail("LLVM guarded pointer/integer conversion aggregate "
                 "disagrees with its own call census")
    return records


def validate_bounded_scalar_address_offsets(
        records: Any, runtime_arena_bytes: int) -> list[dict[str, Any]]:
    if (not isinstance(records, list) or not records or
            any(not isinstance(record, dict) or
                set(record) != BOUNDED_SCALAR_ADDRESS_OFFSET_REQUIRED
                for record in records)):
        fail("LLVM bounded scalar address-offset sidecar is incomplete")
    keys = [
        (record["caller_function"],
         record["length_call_instruction_ordinal"],
         record["length_function"])
        for record in records]
    if (keys != sorted(keys) or len(keys) != len(set(keys)) or
            len({record["identity"] for record in records}) != len(records)):
        fail("LLVM bounded scalar address-offset identity is ambiguous")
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
                record["runtime_arena_bytes"] != runtime_arena_bytes or
                record["identity"] != expected_identity):
            fail("LLVM bounded scalar address-offset sidecar is not admissible")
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
        fail("LLVM exact aligned copy sidecar is incomplete")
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
        fail("LLVM exact aligned copy sidecar is not admissible")
    keys = [
        (record["caller_function"], record["call_instruction_ordinal"],
         record["callee_function"])
        for record in records]
    if (keys != sorted(keys) or len(keys) != len(set(keys)) or
            len({record["identity"] for record in records}) != len(records)):
        fail("LLVM exact aligned copy identity is ambiguous")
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
            fail("LLVM exact aligned copy sidecar is not admissible")
    return records


TYPED_AGGREGATE_COPY_REQUIRED = {
    "aggregate_type", "call_instruction_ordinal", "callee_function",
    "caller_function", "copy_length", "destination_alignment",
    "destination_dereferenceable_bytes", "fail_closed_on_ambiguity",
    "identity", "output_parameter_index", "pointer_fields", "relation_kind", "source_alignment",
    "source_dereferenceable_bytes", "transform", "write_effect",
}
TYPED_AGGREGATE_POINTER_FIELD_REQUIRED = {
    "address_space", "offset", "width",
}


def typed_aggregate_layout_identity(
        copy_length: int, fields: list[dict[str, Any]]) -> str:
    return (f"llvm-abi-aggregate-v1:size={copy_length};pointers=" +
            ",".join(f"{field['offset']}:{field['width']}:"
                     f"{field['address_space']}" for field in fields))


def validate_typed_aggregate_copies(
        records: Any, exact_copies: list[dict[str, Any]]) -> list[dict[str, Any]]:
    if (not isinstance(records, list) or
            any(not isinstance(record, dict) or
                set(record) != TYPED_AGGREGATE_COPY_REQUIRED
                for record in records)):
        fail("LLVM typed aggregate copy sidecar is incomplete")
    exact = {
        (record["caller_function"], record["call_instruction_ordinal"],
         record["callee_function"], record["copy_length"]): record
        for record in exact_copies
    }
    keys = []
    identities = set()
    for record in records:
        key = (record["caller_function"],
               record["call_instruction_ordinal"],
               record["callee_function"], record["copy_length"])
        fields = record["pointer_fields"]
        exact_record = exact.get(key)
        expected_identity = (
            f"llvm-typed-aggregate-copy:{record['caller_function']}:"
            f"{record['call_instruction_ordinal']}->"
            f"{record['callee_function']}:{record['copy_length']}")
        if (not isinstance(record["aggregate_type"], str) or
                not record["aggregate_type"] or
                record["callee_function"] not in {
                    "__ebpfos_component_llvm_memcpy_p0_p0_i64",
                    "llvm.memcpy.p0.p0.i64"} or
                record["identity"] != expected_identity or
                record["identity"] in identities or
                not isinstance(record["output_parameter_index"], int) or
                isinstance(record["output_parameter_index"], bool) or
                record["output_parameter_index"] < -1 or
                not isinstance(record["copy_length"], int) or
                isinstance(record["copy_length"], bool) or
                not 8 <= record["copy_length"] <= 512 or
                record["copy_length"] % 8 or
                any(not isinstance(record[field], int) or
                    isinstance(record[field], bool) or
                    record[field] < 8 or
                    record[field] & (record[field] - 1)
                    for field in ("destination_alignment",
                                  "source_alignment")) or
                any(not isinstance(record[field], int) or
                    isinstance(record[field], bool) or
                    record[field] < record["copy_length"]
                    for field in ("destination_dereferenceable_bytes",
                                  "source_dereferenceable_bytes")) or
                (exact_record is not None and (
                    record["destination_alignment"] !=
                        exact_record["destination_alignment"] or
                    record["destination_dereferenceable_bytes"] !=
                        exact_record["destination_dereferenceable_bytes"] or
                    record["source_alignment"] !=
                        exact_record["source_alignment"] or
                    record["source_dereferenceable_bytes"] !=
                        exact_record["source_dereferenceable_bytes"])) or
                not isinstance(fields, list) or not fields or
                any(not isinstance(field, dict) or
                    set(field) != TYPED_AGGREGATE_POINTER_FIELD_REQUIRED or
                    not isinstance(field["offset"], int) or
                    isinstance(field["offset"], bool) or
                    field["offset"] < 0 or
                    not isinstance(field["width"], int) or
                    isinstance(field["width"], bool) or
                    field["width"] <= 0 or
                    field["offset"] + field["width"] >
                        record["copy_length"] or
                    not isinstance(field["address_space"], int) or
                    isinstance(field["address_space"], bool) or
                    not 0 <= field["address_space"] <= 0xffffffff or
                    field["width"] & (field["width"] - 1)
                    for field in fields) or
                [(field["offset"], field["width"], field["address_space"])
                 for field in fields] != sorted({
                    (field["offset"], field["width"], field["address_space"])
                    for field in fields}) or
                record["aggregate_type"] != typed_aggregate_layout_identity(
                    record["copy_length"], fields) or
                record["relation_kind"] !=
                    "typed-aggregate-pointer-copy" or
                record["transform"] !=
                    "authentication-only-no-ir-rewrite" or
                record["write_effect"] !=
                    "exact-source-pointer-field-copy" or
                record["fail_closed_on_ambiguity"] is not True):
            fail("LLVM typed aggregate copy sidecar is not admissible")
        keys.append(key)
        identities.add(record["identity"])
    if keys != sorted(keys) or len(keys) != len(set(keys)):
        fail("LLVM typed aggregate copy identity is ambiguous")
    return records


TYPED_AGGREGATE_CALL_OUTPUT_REQUIRED = {
    "aggregate_type", "call_instruction_ordinal", "callee_function",
    "caller_function", "copy_length", "fail_closed_on_ambiguity",
    "identity", "output_parameter_index", "pointer_fields",
    "relation_kind", "source_copy_instruction_ordinal", "transform",
    "write_effect",
}


def validate_typed_aggregate_call_outputs(records: Any) -> list[dict[str, Any]]:
    if (not isinstance(records, list) or
            any(not isinstance(record, dict) or
                set(record) != TYPED_AGGREGATE_CALL_OUTPUT_REQUIRED
                for record in records)):
        fail("LLVM typed aggregate call-output sidecar is incomplete")
    keys = []
    for record in records:
        fields = record["pointer_fields"]
        key = (record["caller_function"],
               record["call_instruction_ordinal"],
               record["output_parameter_index"],
               record["source_copy_instruction_ordinal"])
        expected_identity = (
            f"llvm-typed-aggregate-call-output:{record['caller_function']}:"
            f"{record['call_instruction_ordinal']}->"
            f"{record['callee_function']}:"
            f"{record['output_parameter_index']}:"
            f"{record['source_copy_instruction_ordinal']}")
        if (any(not isinstance(record[field], str) or not record[field]
                for field in ("aggregate_type", "caller_function",
                              "callee_function")) or
                any(not isinstance(record[field], int) or
                    isinstance(record[field], bool) or record[field] <= 0
                    for field in ("call_instruction_ordinal",
                                  "source_copy_instruction_ordinal")) or
                not isinstance(record["output_parameter_index"], int) or
                isinstance(record["output_parameter_index"], bool) or
                record["output_parameter_index"] < 0 or
                not isinstance(record["copy_length"], int) or
                isinstance(record["copy_length"], bool) or
                not 8 <= record["copy_length"] <= 512 or
                record["copy_length"] % 8 or
                record["identity"] != expected_identity or
                not isinstance(fields, list) or not fields or
                any(not isinstance(field, dict) or
                    set(field) != TYPED_AGGREGATE_POINTER_FIELD_REQUIRED or
                    not isinstance(field["offset"], int) or
                    isinstance(field["offset"], bool) or
                    field["offset"] < 0 or
                    not isinstance(field["width"], int) or
                    isinstance(field["width"], bool) or
                    field["width"] <= 0 or
                    field["width"] & (field["width"] - 1) or
                    field["offset"] + field["width"] >
                        record["copy_length"] or
                    not isinstance(field["address_space"], int) or
                    isinstance(field["address_space"], bool) or
                    not 0 <= field["address_space"] <= 0xffffffff
                    for field in fields) or
                [(field["offset"], field["width"], field["address_space"])
                 for field in fields] != sorted({
                    (field["offset"], field["width"], field["address_space"])
                    for field in fields}) or
                record["aggregate_type"] != typed_aggregate_layout_identity(
                    record["copy_length"], fields) or
                record["relation_kind"] != "typed-aggregate-call-output" or
                record["transform"] !=
                    "authentication-only-no-ir-rewrite" or
                record["write_effect"] !=
                    "callee-source-exact-pointer-field-copy" or
                record["fail_closed_on_ambiguity"] is not True):
            fail("LLVM typed aggregate call-output sidecar is not admissible")
        keys.append(key)
    if keys != sorted(keys) or len(keys) != len(set(keys)):
        fail("LLVM typed aggregate call-output identity is ambiguous")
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
MAX_TERMINAL_EFFECT_CALLS = 32


def validate_terminal_effect_calls(records: Any) -> list[dict[str, Any]]:
    if (not isinstance(records, list) or
            len(records) > MAX_TERMINAL_EFFECT_CALLS or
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
    "retry_acquire_failure_effect",
    "retry_acquire_failure_successor_index",
    "retry_acquire_result_contract", "retry_acquire_success_effect",
    "retry_acquire_successor_index", "retry_condition",
    "retry_effect_block_count", "retry_effect_call_count",
    "retry_effect_instruction_count", "retry_effect_region",
    "retry_gate_instruction_ordinal", "retry_jump_sequence_budget",
    "retry_state_store_count", "retry_successor_index",
    "source_condition_call_instruction_ordinal",
    "source_condition_contract", "source_state_effect", "transform",
}
MAX_QUIESCENT_RETRY_CHUNKS = 32


def validate_quiescent_retry_chunks(records: Any) -> list[dict[str, Any]]:
    if (not isinstance(records, list) or
            len(records) > MAX_QUIESCENT_RETRY_CHUNKS or
            any(not isinstance(record, dict) or
                set(record) != QUIESCENT_RETRY_CHUNK_REQUIRED
                for record in records)):
        fail("LLVM quiescent retry sidecar is incomplete")
    if not records:
        return records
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
    if any(
            not isinstance(record["function"], str) or
            not record["function"] or
            not isinstance(record["identity"], str) or
            not record["identity"] or
            any(type(record[field]) is not int for field in integer_fields)
            for record in records):
        fail("LLVM quiescent retry sidecar is not admissible")
    keys = [(record["function"], record["backedge_instruction_ordinal"])
            for record in records]
    if (keys != sorted(keys) or len(set(keys)) != len(keys) or
            len({record["identity"] for record in records}) != len(records)):
        fail("LLVM quiescent retry sidecar is not admissible")
    for record in records:
        header = record["header_instruction_ordinal"]
        source_call = record["source_condition_call_instruction_ordinal"]
        gate = record["retry_gate_instruction_ordinal"]
        acquire_call = record["retry_acquire_call_instruction_ordinal"]
        acquire_branch = record["retry_acquire_branch_instruction_ordinal"]
        backedge = record["backedge_instruction_ordinal"]
        branches = record["loop_control_flow_branches"]
        retries = record["maximum_loop_retries"]
        expected_identity = (
            "llvm-quiescent-retry-chunk:" + record["function"] +
            f":{header}:{source_call}:{gate}:{acquire_call}:"
            f"{acquire_branch}:{backedge}:{retries}")
        if (not 0 < header <= source_call < gate < acquire_call <
                acquire_branch < backedge or
                not 0 < branches <= 4096 or
                retries != min(256, 4096 // branches) or
                record["retry_jump_sequence_budget"] != 4096 or
                record["retry_successor_index"] not in (0, 1) or
                record["exit_successor_index"] !=
                (record["retry_successor_index"] ^ 1) or
                record["retry_acquire_successor_index"] not in (0, 1) or
                record["retry_acquire_failure_successor_index"] !=
                (record["retry_acquire_successor_index"] ^ 1) or
                record["latch_state_store_count"] <= 0 or
                record["retry_state_store_count"] <
                record["latch_state_store_count"] or
                record["retry_effect_call_count"] <= 0 or
                record["retry_effect_block_count"] <= 0 or
                record["retry_effect_instruction_count"] !=
                record["retry_effect_call_count"] +
                record["retry_state_store_count"] or
                record["retry_effect_block_count"] >
                record["retry_effect_instruction_count"] or
                record["loop_metadata"] != "llvm.loop.mustprogress" or
                record["relation_kind"] !=
                "quiescent-source-retry-loop" or
                record["retry_condition"] !=
                "source-condition-and-remaining-budget" or
                record["exhaustion_effect"] !=
                "existing-source-exit-before-retry-effects" or
                record["quiescent_exit_proof"] !=
                "source-edge-avoids-retry-effect-region" or
                record["retry_effect_region"] !=
                "retry-successor-to-latch-call-store-closure" or
                record["retry_acquire_result_contract"] !=
                "direct-integer-call-zero-success" or
                record["retry_acquire_failure_effect"] !=
                "same-existing-source-exit" or
                record["retry_acquire_success_effect"] !=
                "state-stores-and-backedge-only" or
                record["source_condition_contract"] !=
                "direct-i1-call-single-branch-use" or
                record["source_state_effect"] !=
                "retained-for-later-retry" or
                record["transform"] !=
                "llvm-loop-carried-ssa-quiescent-exit" or
                record["identity"] != expected_identity or
                record["fail_closed_on_ambiguity"] is not True):
            fail("LLVM quiescent retry sidecar is not admissible")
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
MAX_POINTER_TRAVERSAL_LOOPS = 8192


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
MAX_CONSTANT_COUNTDOWN_LOOPS = 8192
MAX_TERMINAL_SINK_LOOPS = 8192


NUMERIC_ITERATOR_LOWERING_REQUIRED = {
    "backedge_instruction_ordinal", "effect_order", "exit_edge_count",
    "fail_closed_on_ambiguity", "function", "header_instruction_ordinal",
    "minimum_progress", "pointer_transport", "relation_kind",
    "scalar_bits", "transform",
}
MAX_NUMERIC_ITERATOR_LOWERINGS = 8192


def validate_numeric_iterator_lowerings(
        records: Any) -> list[dict[str, Any]]:
    if (not isinstance(records, list) or
            len(records) > MAX_NUMERIC_ITERATOR_LOWERINGS or
            any(not isinstance(record, dict) or
                set(record) != NUMERIC_ITERATOR_LOWERING_REQUIRED
                for record in records)):
        fail("LLVM numeric iterator sidecar is incomplete")
    keys = []
    integer_fields = {
        "backedge_instruction_ordinal", "exit_edge_count",
        "header_instruction_ordinal", "minimum_progress", "scalar_bits",
    }
    for record in records:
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
                record["transform"] != "llvm-upstream-numeric-iterator" or
                record["fail_closed_on_ambiguity"] is not True):
            fail("LLVM numeric iterator sidecar is not admissible")
        keys.append((record["function"],
                     record["header_instruction_ordinal"],
                     record["backedge_instruction_ordinal"]))
    if keys != sorted(keys) or len(keys) != len(set(keys)):
        fail("LLVM numeric iterator sidecar identity is ambiguous")
    return records


NUMERIC_ITERATOR_KFUNC_REQUIRED = {
    "fail_closed_on_ambiguity", "identity", "kfunc_btf_id",
    "kfunc_call_count", "kfunc_symbol", "relation_kind",
    "relocation_symbol",
}
NUMERIC_ITERATOR_KFUNC_SYMBOLS = (
    "bpf_iter_num_new", "bpf_iter_num_next", "bpf_iter_num_destroy")

# The canonical implementation of the three numeric-iterator kfuncs the
# upstream BTF provenance pass leaves as relocation-free canonical calls.
# Two copies are needed because a runtime redirect is an in-section direct
# call: one for the sites hosted by .text and one for those in .init.text.
# They are appended to the linked module after the provenance transform so
# those call sites keep their authenticated kfunc relocations, and they are
# compiled by the same clang/LLVM path as every other canonical component.
NUMERIC_ITERATOR_HELPER_IR = """
%struct.it = type { i32, i32 }

define dso_local i32 @__ebpfos_successor_iter_num_new(ptr noundef %0, i32 noundef %1, i32 noundef %2) {
  %4 = alloca i32, align 4
  %5 = alloca ptr, align 8
  %6 = alloca i32, align 4
  %7 = alloca i32, align 4
  store ptr %0, ptr %5, align 8
  store i32 %1, ptr %6, align 4
  store i32 %2, ptr %7, align 4
  %8 = load i32, ptr %6, align 4
  %9 = load i32, ptr %7, align 4
  %10 = icmp sgt i32 %8, %9
  br i1 %10, label %11, label %16

11:                                               ; preds = %3
  %12 = load ptr, ptr %5, align 8
  %13 = getelementptr inbounds %struct.it, ptr %12, i32 0, i32 0
  store i32 0, ptr %13, align 8
  %14 = load ptr, ptr %5, align 8
  %15 = getelementptr inbounds %struct.it, ptr %14, i32 0, i32 1
  store i32 0, ptr %15, align 4
  store i32 -22, ptr %4, align 4
  br label %36

16:                                               ; preds = %3
  %17 = load i32, ptr %7, align 4
  %18 = sext i32 %17 to i64
  %19 = load i32, ptr %6, align 4
  %20 = sext i32 %19 to i64
  %21 = sub nsw i64 %18, %20
  %22 = icmp sgt i64 %21, 8388608
  br i1 %22, label %23, label %28

23:                                               ; preds = %16
  %24 = load ptr, ptr %5, align 8
  %25 = getelementptr inbounds %struct.it, ptr %24, i32 0, i32 0
  store i32 0, ptr %25, align 8
  %26 = load ptr, ptr %5, align 8
  %27 = getelementptr inbounds %struct.it, ptr %26, i32 0, i32 1
  store i32 0, ptr %27, align 4
  store i32 -7, ptr %4, align 4
  br label %36

28:                                               ; preds = %16
  %29 = load i32, ptr %6, align 4
  %30 = sub nsw i32 %29, 1
  %31 = load ptr, ptr %5, align 8
  %32 = getelementptr inbounds %struct.it, ptr %31, i32 0, i32 0
  store i32 %30, ptr %32, align 8
  %33 = load i32, ptr %7, align 4
  %34 = load ptr, ptr %5, align 8
  %35 = getelementptr inbounds %struct.it, ptr %34, i32 0, i32 1
  store i32 %33, ptr %35, align 4
  store i32 0, ptr %4, align 4
  br label %36

36:                                               ; preds = %28, %23, %11
  %37 = load i32, ptr %4, align 4
  ret i32 %37
}

define dso_local i64 @__ebpfos_successor_iter_num_next(ptr noundef %0) {
  %2 = alloca i64, align 8
  %3 = alloca ptr, align 8
  %4 = alloca i32, align 4
  %5 = alloca i32, align 4
  store ptr %0, ptr %3, align 8
  %6 = load ptr, ptr %3, align 8
  %7 = getelementptr inbounds %struct.it, ptr %6, i32 0, i32 0
  %8 = load i32, ptr %7, align 8
  store i32 %8, ptr %4, align 4
  %9 = load i32, ptr %4, align 4
  %10 = add nsw i32 %9, 1
  store i32 %10, ptr %5, align 4
  %11 = load i32, ptr %5, align 4
  %12 = sext i32 %11 to i64
  %13 = load ptr, ptr %3, align 8
  %14 = getelementptr inbounds %struct.it, ptr %13, i32 0, i32 1
  %15 = load i32, ptr %14, align 4
  %16 = sext i32 %15 to i64
  %17 = icmp sge i64 %12, %16
  br i1 %17, label %18, label %23

18:                                               ; preds = %1
  %19 = load ptr, ptr %3, align 8
  %20 = getelementptr inbounds %struct.it, ptr %19, i32 0, i32 0
  store i32 0, ptr %20, align 8
  %21 = load ptr, ptr %3, align 8
  %22 = getelementptr inbounds %struct.it, ptr %21, i32 0, i32 1
  store i32 0, ptr %22, align 4
  store i64 0, ptr %2, align 8
  br label %27

23:                                               ; preds = %1
  %24 = load i32, ptr %5, align 4
  %25 = load ptr, ptr %3, align 8
  %26 = getelementptr inbounds %struct.it, ptr %25, i32 0, i32 0
  store i32 %24, ptr %26, align 8
  store i64 1, ptr %2, align 8
  br label %27

27:                                               ; preds = %23, %18
  %28 = load i64, ptr %2, align 8
  ret i64 %28
}

define dso_local void @__ebpfos_successor_iter_num_destroy(ptr noundef %0) {
  %2 = alloca ptr, align 8
  store ptr %0, ptr %2, align 8
  %3 = load ptr, ptr %2, align 8
  %4 = getelementptr inbounds %struct.it, ptr %3, i32 0, i32 0
  store i32 0, ptr %4, align 8
  %5 = load ptr, ptr %2, align 8
  %6 = getelementptr inbounds %struct.it, ptr %5, i32 0, i32 1
  store i32 0, ptr %6, align 4
  ret void
}

define dso_local i32 @__ebpfos_successor_iter_num_new.init(ptr noundef %0, i32 noundef %1, i32 noundef %2) section ".init.text" {
  %4 = alloca i32, align 4
  %5 = alloca ptr, align 8
  %6 = alloca i32, align 4
  %7 = alloca i32, align 4
  store ptr %0, ptr %5, align 8
  store i32 %1, ptr %6, align 4
  store i32 %2, ptr %7, align 4
  %8 = load i32, ptr %6, align 4
  %9 = load i32, ptr %7, align 4
  %10 = icmp sgt i32 %8, %9
  br i1 %10, label %11, label %16

11:                                               ; preds = %3
  %12 = load ptr, ptr %5, align 8
  %13 = getelementptr inbounds %struct.it, ptr %12, i32 0, i32 0
  store i32 0, ptr %13, align 8
  %14 = load ptr, ptr %5, align 8
  %15 = getelementptr inbounds %struct.it, ptr %14, i32 0, i32 1
  store i32 0, ptr %15, align 4
  store i32 -22, ptr %4, align 4
  br label %36

16:                                               ; preds = %3
  %17 = load i32, ptr %7, align 4
  %18 = sext i32 %17 to i64
  %19 = load i32, ptr %6, align 4
  %20 = sext i32 %19 to i64
  %21 = sub nsw i64 %18, %20
  %22 = icmp sgt i64 %21, 8388608
  br i1 %22, label %23, label %28

23:                                               ; preds = %16
  %24 = load ptr, ptr %5, align 8
  %25 = getelementptr inbounds %struct.it, ptr %24, i32 0, i32 0
  store i32 0, ptr %25, align 8
  %26 = load ptr, ptr %5, align 8
  %27 = getelementptr inbounds %struct.it, ptr %26, i32 0, i32 1
  store i32 0, ptr %27, align 4
  store i32 -7, ptr %4, align 4
  br label %36

28:                                               ; preds = %16
  %29 = load i32, ptr %6, align 4
  %30 = sub nsw i32 %29, 1
  %31 = load ptr, ptr %5, align 8
  %32 = getelementptr inbounds %struct.it, ptr %31, i32 0, i32 0
  store i32 %30, ptr %32, align 8
  %33 = load i32, ptr %7, align 4
  %34 = load ptr, ptr %5, align 8
  %35 = getelementptr inbounds %struct.it, ptr %34, i32 0, i32 1
  store i32 %33, ptr %35, align 4
  store i32 0, ptr %4, align 4
  br label %36

36:                                               ; preds = %28, %23, %11
  %37 = load i32, ptr %4, align 4
  ret i32 %37
}

define dso_local i64 @__ebpfos_successor_iter_num_next.init(ptr noundef %0) section ".init.text" {
  %2 = alloca i64, align 8
  %3 = alloca ptr, align 8
  %4 = alloca i32, align 4
  %5 = alloca i32, align 4
  store ptr %0, ptr %3, align 8
  %6 = load ptr, ptr %3, align 8
  %7 = getelementptr inbounds %struct.it, ptr %6, i32 0, i32 0
  %8 = load i32, ptr %7, align 8
  store i32 %8, ptr %4, align 4
  %9 = load i32, ptr %4, align 4
  %10 = add nsw i32 %9, 1
  store i32 %10, ptr %5, align 4
  %11 = load i32, ptr %5, align 4
  %12 = sext i32 %11 to i64
  %13 = load ptr, ptr %3, align 8
  %14 = getelementptr inbounds %struct.it, ptr %13, i32 0, i32 1
  %15 = load i32, ptr %14, align 4
  %16 = sext i32 %15 to i64
  %17 = icmp sge i64 %12, %16
  br i1 %17, label %18, label %23

18:                                               ; preds = %1
  %19 = load ptr, ptr %3, align 8
  %20 = getelementptr inbounds %struct.it, ptr %19, i32 0, i32 0
  store i32 0, ptr %20, align 8
  %21 = load ptr, ptr %3, align 8
  %22 = getelementptr inbounds %struct.it, ptr %21, i32 0, i32 1
  store i32 0, ptr %22, align 4
  store i64 0, ptr %2, align 8
  br label %27

23:                                               ; preds = %1
  %24 = load i32, ptr %5, align 4
  %25 = load ptr, ptr %3, align 8
  %26 = getelementptr inbounds %struct.it, ptr %25, i32 0, i32 0
  store i32 %24, ptr %26, align 8
  store i64 1, ptr %2, align 8
  br label %27

27:                                               ; preds = %23, %18
  %28 = load i64, ptr %2, align 8
  ret i64 %28
}

define dso_local void @__ebpfos_successor_iter_num_destroy.init(ptr noundef %0) section ".init.text" {
  %2 = alloca ptr, align 8
  store ptr %0, ptr %2, align 8
  %3 = load ptr, ptr %2, align 8
  %4 = getelementptr inbounds %struct.it, ptr %3, i32 0, i32 0
  store i32 0, ptr %4, align 8
  %5 = load ptr, ptr %2, align 8
  %6 = getelementptr inbounds %struct.it, ptr %5, i32 0, i32 1
  store i32 0, ptr %6, align 4
  ret void
}
"""


def validate_numeric_iterator_kfuncs(
        records: Any, lowerings: Sequence[Mapping[str, Any]])         -> list[dict[str, Any]]:
    if (not isinstance(records, list) or
            any(not isinstance(record, dict) or
                set(record) != NUMERIC_ITERATOR_KFUNC_REQUIRED
                for record in records)):
        fail("LLVM numeric iterator kfunc sidecar is incomplete")
    if not lowerings:
        if records:
            fail("LLVM numeric iterator kfunc sidecar is not admissible")
        return records
    if (len(records) != len(NUMERIC_ITERATOR_KFUNC_SYMBOLS) or
            tuple(record["kfunc_symbol"] for record in records) !=
            NUMERIC_ITERATOR_KFUNC_SYMBOLS):
        fail("LLVM numeric iterator kfunc sidecar is incomplete")
    expected_calls = (
        len(lowerings), len(lowerings),
        sum(record["exit_edge_count"] for record in lowerings))
    btf_ids = []
    for record, symbol, call_count in zip(
            records, NUMERIC_ITERATOR_KFUNC_SYMBOLS, expected_calls):
        if (type(record["kfunc_btf_id"]) is not int or
                record["kfunc_btf_id"] <= 0 or
                type(record["kfunc_call_count"]) is not int or
                record["kfunc_call_count"] != call_count or
                record["relocation_symbol"] != symbol or
                record["relation_kind"] !=
                "upstream-numeric-iterator-kfunc" or
                record["identity"] !=
                "llvm-upstream-numeric-iterator-kfunc:" + symbol + ":" +
                str(record["kfunc_btf_id"]) or
                record["fail_closed_on_ambiguity"] is not True):
            fail("LLVM numeric iterator kfunc sidecar is not admissible")
        btf_ids.append(record["kfunc_btf_id"])
    if len(set(btf_ids)) != len(btf_ids):
        fail("LLVM numeric iterator kfunc identity is ambiguous")
    return records


def validate_kfunc_relocation_count(record: Mapping[str, Any],
                                    count: int,
                                    numeric_iterator_lowerings: Sequence[
                                        Mapping[str, Any]]) -> None:
    expected = record.get("kfunc_call_count")
    if (record.get("relation_kind") ==
            "upstream-numeric-iterator-kfunc" and
            record.get("kfunc_symbol") == "bpf_iter_num_destroy"):
        # LLVM may remove source exit edges proven unreachable after this pass.
        # It may not create exits, and each retained iterator loop must still
        # have at least one reachable release.  The BPF verifier independently
        # checks release on every reachable path.
        if (type(expected) is not int or
                count < len(numeric_iterator_lowerings) or count > expected):
            fail("LLVM BTF kfunc relocation identity is incomplete")
        return
    if ((isinstance(expected, int) and count != expected) or
            (expected is None and count < record["source_call_count"])):
        fail("LLVM BTF kfunc relocation identity is incomplete")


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
            "word_phi_instruction_ordinal", "countdown_phi_instruction_ordinal",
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
MAX_READ_CONSISTENCY_RETRY_LOOPS = 8192


def validate_read_consistency_retry_loops(
        records: Any) -> list[dict[str, Any]]:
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
MAX_KOPERATION_INDUCTION_LOOPS = 8192


def validate_koperation_induction_loops(
        records: Any) -> list[dict[str, Any]]:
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
MAX_MASKED_POINTER_INDICES = 8192


def validate_masked_pointer_indices(records: Any) -> list[dict[str, Any]]:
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
    if (not isinstance(records, list) or
            len(records) > MAX_POINTER_TRAVERSAL_LOOPS or
            any(not isinstance(record, dict) or set(record) not in (
                POINTER_LOAD_TRAVERSAL_REQUIRED,
                POINTER_CALL_TRAVERSAL_REQUIRED)
                for record in records)):
        fail("LLVM pointer traversal sidecar is incomplete")
    integer_fields = (
        "backedge_instruction_ordinal", "backedge_successor_index",
        "induction_incoming_count", "induction_phi_instruction_ordinal",
    )
    keys = []
    for record in records:
        if (not isinstance(record["function"], str) or
                not record["function"] or
                not isinstance(record["identity"], str) or
                not record["identity"] or
                any(type(record[field]) is not int
                    for field in integer_fields)):
            fail("LLVM pointer traversal sidecar is not admissible")
        if (record["backedge_instruction_ordinal"] <= 0 or
                record["backedge_successor_index"] not in (0, 1) or
                record["induction_incoming_count"] != 2 or
                record["induction_phi_instruction_ordinal"] <= 0 or
                record["loop_metadata"] != "llvm.loop.mustprogress" or
                record["transform"] !=
                "authentication-only-no-ir-rewrite" or
                record["fail_closed_on_ambiguity"] is not True):
            fail("LLVM pointer traversal sidecar is not admissible")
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
                fail("LLVM pointer traversal sidecar is not admissible")
            keys.append((record["function"],
                         record["backedge_instruction_ordinal"]))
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
            fail("LLVM pointer traversal sidecar is not admissible")
        keys.append((record["function"],
                     record["backedge_instruction_ordinal"]))
    if (keys != sorted(keys) or len(set(keys)) != len(keys) or
            len({record["identity"] for record in records}) != len(records)):
        fail("LLVM pointer traversal sidecar is not admissible")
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


def expose_llvm_imports(text: str, importer: str) -> str:
    """Expose private definitions explicitly referenced by another LLVM unit.

    The former ELF merge linked these definitions by symbol name.  Preserve
    that source composition at LLVM link time without exporting other private
    definitions or altering their bodies, types, or object initializers.
    """
    identifier = r'(?:"(?:[^"\\]|\\.)*"|[-a-zA-Z$._0-9]+)'
    imports = set(re.findall(
        rf"^declare\s+[^@\n]*@({identifier})\(", importer, re.MULTILINE))
    imports.update(re.findall(
        rf"^@({identifier})\s*=\s*external\b", importer, re.MULTILINE))
    function = re.compile(
        rf"^(define\s+)(internal|private)(\s+[^@\n]*@({identifier})\()",
        re.MULTILINE)
    global_value = re.compile(
        rf"^(@({identifier})\s*=\s*)(internal|private)(\s+)", re.MULTILINE)
    text = function.sub(lambda match: (
        match[1] + "hidden" + match[3] if match[4] in imports else match[0]),
        text)
    return global_value.sub(lambda match: (
        match[1] + "hidden" + match[4] if match[2] in imports else match[0]),
        text)


def lower_direct_runtime_pointer_loads(text: str) -> tuple[str, list[dict[str, Any]]]:
    """Expose direct runtime pointer loads to the upstream verifier backend.

    Opaque LLVM pointers retain the source type, but the BPF instruction that
    loads one from ordinary global state is otherwise indistinguishable from
    a scalar load.  Keep the load in generated canonical BPF and give the
    admission packer an identity-bound function in the canonical call graph.
    The actual load must execute; a snapshot null or arena address is not
    proof that the slot is immutable or that its pointee remains live.
    """
    pattern = re.compile(
        r"^(?P<indent>\s*)(?P<result>%[-\w.]+)\s*=\s*load\s+"
        r"(?P<volatile>volatile\s+)?ptr,\s+ptr\s+"
        r"(?P<symbol>@[A-Za-z_.$][\w.$]*)(?P<tail>(?:,.*)?)$")
    output = []
    counts = collections.Counter()
    for line in text.splitlines():
        match = pattern.match(line)
        if match is None:
            output.append(line)
            continue
        volatile = match.group("volatile") is not None
        symbol = (RUNTIME_VOLATILE_POINTER_LOAD_SYMBOL if volatile else
                  RUNTIME_POINTER_LOAD_SYMBOL)
        alignments = re.findall(r",\s*align\s+([0-9]+)\b", match.group("tail"))
        alignment = int(alignments[0]) if alignments else None
        if (len(alignments) > 1 or
                (alignment is not None and
                 (alignment == 0 or alignment & (alignment - 1)))):
            fail("runtime pointer load has invalid source alignment")
        # Keep the LLVM load contract, including implicit ABI alignment.
        # Weakening an aligned volatile pointer read to align 1 can split it
        # into separate byte reads and observe a torn pointer.
        if alignment != 1:
            symbol += f"_align_{alignment}" if alignment is not None else "_abi"
        debug = re.search(r",\s*!dbg\s+![0-9]+", match.group("tail"))
        output.append(
            f"{match.group('indent')}{match.group('result')} = call ptr "
            f"@{symbol}(ptr {match.group('symbol')})" +
            (debug.group(0) if debug else ""))
        counts[(symbol, volatile, alignment)] += 1
    if not counts:
        return text, []
    definitions = []
    for (symbol, volatile, alignment), _ in sorted(counts.items()):
        definitions.extend((
            f"define internal ptr @{symbol}(ptr %slot) noinline {{",
            "entry:",
            f"  %value = load {'volatile ' if volatile else ''}ptr, "
            "ptr %slot" + (f", align {alignment}" if alignment is not None else ""),
            "  ret ptr %value",
            "}",
            "",
        ))
    insert = next((index for index, line in enumerate(output)
                   if line.startswith("attributes #") or line.startswith("!llvm.")
                   or re.match(r"^![0-9]+ =", line)), len(output))
    output[insert:insert] = ["", *definitions]
    records = [{"symbol": symbol, "volatile": volatile,
                "alignment": alignment, "loads": count}
               for (symbol, volatile, alignment), count in sorted(counts.items())]
    return "\n".join(output) + "\n", records


def run(command: Sequence[str], cwd: pathlib.Path, what: str) -> None:
    try:
        result = subprocess.run(
            list(command), cwd=cwd, env=elf_audit.controlled_environment(),
            stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
    except OSError as error:
        fail(f"{what} failed: {error}")
    if result.returncode:
        detail = (result.stderr or result.stdout).strip()
        fail(f"{what} failed: {detail[:8192]}")


def authenticated_provider_closure(directory: pathlib.Path,
                                   graph_manifest_sha256: str) \
        -> tuple[dict[str, Any], list[dict[str, Any]]]:
    manifest_path = directory / "canonical-provider-closure.manifest.json"
    manifest = target_source_closure.load_canonical(manifest_path)
    counts = manifest.get("counts", {})
    artifacts = manifest.get("artifacts", {})
    if (manifest.get("artifact_kind") !=
            "ebpfos-target-canonical-provider-closure" or
            manifest.get("format_version") != FORMAT_VERSION or
            manifest.get("canonical_provider_instantiation_complete") is not True or
            manifest.get("canonical_provider_llvm_verified") is not True or
            manifest.get("canonical_provider_bpf_codegen_complete") is not True or
            counts.get("unknown") != 0 or counts.get("native_fallback") != 0 or
            manifest.get("inputs", {}).get(
                "component_graph_manifest_sha256") != graph_manifest_sha256):
        fail("canonical provider closure is not bound to the component graph")
    for name in ("canonical-providers.ll", "canonical-providers.bpf.o",
                 "canonical-provider-instances.ndjson"):
        path = directory / name
        artifact = artifacts.get(name)
        if (not isinstance(artifact, dict) or artifact.get("file") != name or
                artifact.get("sha256") != source_component.sha256_file(path) or
                artifact.get("bytes") != path.stat().st_size):
            fail(f"canonical provider artifact identity differs: {name}")
    records = target_component_graph.load_records(
        directory / "canonical-provider-instances.ndjson",
        artifacts["canonical-provider-instances.ndjson"]["records"])
    if len(records) != counts["canonical_providers"]:
        fail("canonical provider instance cardinality differs")
    return manifest, records


def align_up(value: int, alignment: int) -> int:
    if alignment < 1 or alignment & (alignment - 1):
        fail("ELF load section has a non-power-of-two alignment")
    return (value + alignment - 1) & -alignment


def merge_bpf_objects(primary: Mapping[str, Any],
                      extension: Mapping[str, Any]) -> dict[str, Any]:
    """Merge parsed BPF objects while resolving extension calls by identity."""
    section_base = len(primary["sections"])
    data_base = len(primary["data"])
    definitions: dict[str, list[Mapping[str, Any]]] = collections.defaultdict(list)
    for symbol in primary["symbols"]:
        if (symbol["name"] and symbol["section_index"] not in
                {whole_image.SHN_UNDEF, whole_image.SHN_ABS}):
            definitions[symbol["name"]].append(symbol)

    sections = [dict(value) for value in primary["sections"]]
    for value in extension["sections"]:
        copied = dict(value)
        copied["index"] += section_base
        copied["offset"] += data_base
        if copied.get("link", 0):
            copied["link"] += section_base
        if (copied["type"] in {whole_image.SHT_REL, whole_image.SHT_RELA} and
                copied.get("info", 0)):
            copied["info"] += section_base
        sections.append(copied)

    symbols = [dict(value) for value in primary["symbols"]]
    symbol_keys: dict[tuple[int, int], tuple[int, int]] = {}
    resolved_symbols: dict[tuple[int, int], Mapping[str, Any]] = {}
    for value in extension["symbols"]:
        old_key = (value["symbol_table_index"], value["index"])
        if value["section_index"] == whole_image.SHN_UNDEF and value["name"]:
            candidates = definitions.get(value["name"], [])
            if len(candidates) == 1:
                selected = candidates[0]
                symbol_keys[old_key] = (
                    selected["symbol_table_index"], selected["index"])
                resolved_symbols[old_key] = selected
                continue
        copied = dict(value)
        copied["symbol_table_index"] += section_base
        if 0 < copied["section_index"] < 0xff00:
            copied["section_index"] += section_base
        new_key = (copied["symbol_table_index"], copied["index"])
        symbol_keys[old_key] = new_key
        resolved_symbols[old_key] = copied
        symbols.append(copied)

    relocations = [dict(value) for value in primary["relocations"]]
    for value in extension["relocations"]:
        copied = dict(value)
        copied["target_index"] += section_base
        old_key = (value["symbol_table_index"], value["symbol_index"])
        new_key = symbol_keys.get(old_key)
        symbol = resolved_symbols.get(old_key)
        if new_key is None or symbol is None:
            fail("BPF extension relocation symbol identity is absent")
        copied["symbol_table_index"], copied["symbol_index"] = new_key
        copied["symbol_section_index"] = symbol["section_index"]
        copied["symbol_value"] = symbol["value"]
        copied["symbol_size"] = symbol["size"]
        copied["symbol_type"] = symbol["type"]
        copied["symbol_bind"] = symbol["bind"]
        relocations.append(copied)
    return {
        "data": primary["data"] + extension["data"],
        "sections": sections,
        "section_by_name": {value["name"]: value for value in sections},
        "symbols": symbols,
        "relocations": relocations,
    }


def arena_for(section: Mapping[str, Any]) -> str:
    writable = bool(section["flags"] & whole_image.SHF_WRITE)
    executable = bool(section["flags"] & whole_image.SHF_EXECINSTR)
    if writable and executable:
        fail(f"successor section is writable and executable: {section['name']}")
    if executable:
        return "successor-code"
    if writable:
        return "successor-state"
    return "successor-constant"


def executable_section_bytes(parsed: Mapping[str, Any],
                             section: Mapping[str, Any], data: bytes) -> bytes:
    # LLVM may align adjacent BPF functions with non-instruction filler.
    # Only symbol-free, unrelocated gaps are padding; the loaded and verified
    # image must contain valid BPF instructions even in unreachable slots.
    functions = sorted((symbol["value"], symbol["value"] + symbol["size"])
                       for symbol in parsed["symbols"]
                       if symbol["section_index"] == section["index"] and
                       symbol["type"] == whole_image.STT_FUNC and
                       symbol["size"] > 0)
    output = bytearray(data)
    for (_, end), (start, _) in zip(functions, functions[1:]):
        if start <= end:
            continue
        if end & 7 or start & 7 or start > len(output):
            fail("BPF function padding is not instruction-aligned")
        if any(symbol["section_index"] == section["index"] and
               end <= symbol["value"] < start
               for symbol in parsed["symbols"]) or any(
                   relocation["target_index"] == section["index"] and
                   end <= relocation["offset"] < start
                   for relocation in parsed["relocations"]):
            fail("BPF function gap contains a symbol or relocation")
        output[end:start] = b"\x95\0\0\0\0\0\0\0" * ((start - end) // 8)
    return bytes(output)


def pack_arenas(parsed: Mapping[str, Any], stage: pathlib.Path) \
        -> tuple[list[dict[str, Any]], dict[str, dict[str, Any]]]:
    buffers = {name: bytearray() for name in ARENAS}
    records = []
    for section in parsed["sections"]:
        if not section["size"] or not section["flags"] & elf_audit.SHF_ALLOC:
            continue
        arena = arena_for(section)
        alignment = max(1, section["align"])
        offset = align_up(len(buffers[arena]), alignment)
        buffers[arena].extend(b"\0" * (offset - len(buffers[arena])))
        if section["type"] == whole_image.SHT_NOBITS:
            data = b"\0" * section["size"]
        else:
            start = section["offset"]
            data = parsed["data"][start:start + section["size"]]
            if len(data) != section["size"]:
                fail(f"successor section bytes are truncated: {section['name']}")
            if section["flags"] & whole_image.SHF_EXECINSTR:
                data = executable_section_bytes(parsed, section, data)
        buffers[arena].extend(data)
        records.append({
            "id": source_component.stable_id(
                "tinyconfig-successor-load-section-v1", section["index"],
                section["name"], section["type"], section["flags"],
                section["size"], alignment, arena, offset,
                source_component.sha256_bytes(data)),
            "section_index": section["index"], "section": section["name"],
            "section_type": section["type"], "flags": section["flags"],
            "bytes": section["size"], "alignment": alignment,
            "arena": arena, "arena_offset": offset,
            "sha256": source_component.sha256_bytes(data),
            "owner": "successor-typed-arena", "donor_resource": False,
        })
    summaries = {}
    for name, specification in ARENAS.items():
        path = stage / (name + ".bin")
        path.write_bytes(buffers[name])
        summaries[name] = {
            "file": path.name, "bytes": len(buffers[name]),
            "sha256": source_component.sha256_file(path),
            "permissions": specification["permissions"],
            "owner": "successor-typed-arena", "donor_resource": False,
            "sections": sum(value["arena"] == name for value in records),
        }
    return records, summaries


def pack_koperation_arenas(parsed: Mapping[str, Any], stage: pathlib.Path) \
        -> tuple[list[dict[str, Any]], dict[str, dict[str, Any]]]:
    buffers = {name: bytearray() for name in KOPERATION_ARENAS}
    records = []
    for section in parsed["sections"]:
        if not section["size"] or not section["flags"] & elf_audit.SHF_ALLOC:
            continue
        base = arena_for(section).removeprefix("successor-")
        arena = "successor-koperation-" + base
        alignment = max(1, section["align"])
        offset = align_up(len(buffers[arena]), alignment)
        buffers[arena].extend(b"\0" * (offset - len(buffers[arena])))
        if section["type"] == whole_image.SHT_NOBITS:
            data = b"\0" * section["size"]
        else:
            start = section["offset"]
            data = parsed["data"][start:start + section["size"]]
            if len(data) != section["size"]:
                fail(f"KOperation section bytes are truncated: {section['name']}")
        buffers[arena].extend(data)
        records.append({
            "id": source_component.stable_id(
                "tinyconfig-successor-koperation-section-v1", section["index"],
                section["name"], section["type"], section["flags"],
                section["size"], alignment, arena, offset,
                source_component.sha256_bytes(data)),
            "section_index": section["index"], "section": section["name"],
            "section_type": section["type"], "flags": section["flags"],
            "bytes": section["size"], "alignment": alignment,
            "arena": arena, "arena_offset": offset,
            "sha256": source_component.sha256_bytes(data),
            "owner": "successor-koperation-typed-arena",
            "donor_resource": False,
        })
    summaries = {}
    for name, specification in KOPERATION_ARENAS.items():
        path = stage / (name + ".bin")
        path.write_bytes(buffers[name])
        summaries[name] = {
            "file": path.name, "bytes": len(buffers[name]),
            "sha256": source_component.sha256_file(path),
            "permissions": specification["permissions"],
            "owner": "successor-koperation-typed-arena",
            "donor_resource": False,
            "sections": sum(value["arena"] == name for value in records),
        }
    return records, summaries


def pack_assembly_arenas(parsed: Mapping[str, Any], stage: pathlib.Path) \
        -> tuple[list[dict[str, Any]], dict[str, dict[str, Any]]]:
    buffers = {name: bytearray() for name in ASSEMBLY_ARENAS}
    records = []
    for section in parsed["sections"]:
        if not section["size"] or not section["flags"] & elf_audit.SHF_ALLOC:
            continue
        base = arena_for(section).removeprefix("successor-")
        arena = "successor-assembly-" + base
        alignment = max(1, section["align"])
        offset = align_up(len(buffers[arena]), alignment)
        buffers[arena].extend(b"\0" * (offset - len(buffers[arena])))
        if section["type"] == whole_image.SHT_NOBITS:
            data = b"\0" * section["size"]
        else:
            start = section["offset"]
            data = parsed["data"][start:start + section["size"]]
            if len(data) != section["size"]:
                fail(f"assembly section bytes are truncated: {section['name']}")
        buffers[arena].extend(data)
        records.append({
            "id": source_component.stable_id(
                "tinyconfig-successor-assembly-section-v1", section["index"],
                section["name"], section["type"], section["flags"],
                section["size"], alignment, arena, offset,
                source_component.sha256_bytes(data)),
            "section_index": section["index"], "section": section["name"],
            "section_type": section["type"], "flags": section["flags"],
            "bytes": section["size"], "alignment": alignment,
            "arena": arena, "arena_offset": offset,
            "sha256": source_component.sha256_bytes(data),
            "owner": "successor-assembly-typed-arena", "donor_resource": False,
        })
    summaries = {}
    for name, specification in ASSEMBLY_ARENAS.items():
        path = stage / (name + ".bin")
        path.write_bytes(buffers[name])
        summaries[name] = {
            "file": path.name, "bytes": len(buffers[name]),
            "sha256": source_component.sha256_file(path),
            "permissions": specification["permissions"],
            "owner": "successor-assembly-typed-arena", "donor_resource": False,
            "sections": sum(value["arena"] == name for value in records),
        }
    return records, summaries


def load_symbols(parsed: Mapping[str, Any],
                 load_sections: Mapping[int, Mapping[str, Any]]) \
        -> tuple[list[dict[str, Any]], dict[tuple[int, int], dict[str, Any]]]:
    records = []
    by_index = {}
    for symbol in parsed["symbols"]:
        section = load_sections.get(symbol["section_index"])
        if section is None:
            continue
        if symbol["value"] > section["bytes"] or \
                symbol["size"] > section["bytes"] - symbol["value"]:
            fail(f"successor symbol escapes its load section: {symbol['name']}")
        key = (symbol["symbol_table_index"], symbol["index"])
        if key in by_index:
            fail("successor symbol table identity is duplicated")
        record = {
            "id": source_component.stable_id(
                "tinyconfig-successor-load-symbol-v1", *key, symbol["name"],
                symbol["bind"], symbol["type"], symbol["section_index"],
                symbol["value"], symbol["size"]),
            "symbol_table_index": key[0], "symbol_index": key[1],
            "name": symbol["name"], "bind": symbol["bind"],
            "symbol_type": symbol["type"],
            "section_index": symbol["section_index"],
            "section": section["section"], "section_id": section["id"],
            "section_offset": symbol["value"],
            "arena": section["arena"],
            "arena_offset": section["arena_offset"] + symbol["value"],
            "bytes": symbol["size"], "owner": "successor-load-image",
            "donor_resource": False,
        }
        records.append(record)
        by_index[key] = record
    records.sort(key=lambda value: (value["symbol_table_index"],
                                    value["symbol_index"]))
    return records, by_index


def static_call_bindings(parsed: Mapping[str, Any]) \
        -> list[dict[str, Any]]:
    """Extract authenticated static-call updates from x86 relocation metadata.

    The upstream static-call update sequence carries the configured target,
    key and trampoline as three independent relocations.  Keep that
    relationship intact instead of copying the donor-patched trampoline.
    """
    sections = {section["index"]: section for section in parsed["sections"]}
    records = []
    def append_binding(base: Mapping[str, Any], key: Mapping[str, Any],
                       trampoline: Mapping[str, Any], field_offset: int,
                       addressing: str) -> None:
        if addressing not in {"object-slot", "pointer-to-object"}:
            fail("static-call configuration addressing is invalid")
        if not all(value.get("symbol") for value in (base, key, trampoline)):
            fail("static-call update metadata symbol is absent")
        identity = (
            base["symbol_table_index"], base["symbol_index"], field_offset,
            addressing,
            key["symbol_table_index"], key["symbol_index"],
            trampoline["symbol_table_index"], trampoline["symbol_index"])
        records.append({
            "id": source_component.stable_id(
                "tinyconfig-successor-static-call-binding-v1", *identity),
            "configuration_symbol": base["symbol"],
            "configuration_symbol_table_index": base["symbol_table_index"],
            "configuration_symbol_index": base["symbol_index"],
            "configuration_offset": field_offset,
            "configuration_addressing": addressing,
            "key_symbol": key["symbol"],
            "key_symbol_table_index": key["symbol_table_index"],
            "key_symbol_index": key["symbol_index"],
            "trampoline_symbol": trampoline["symbol"],
            "trampoline_symbol_table_index": trampoline["symbol_table_index"],
            "trampoline_symbol_index": trampoline["symbol_index"],
            "owner": "successor-static-call-metadata",
            "donor_resource": False,
            "native_fallback": 0,
        })
    relocation_at = {}
    for relocation in parsed["relocations"]:
        key = (relocation["target_index"], relocation["offset"])
        if key in relocation_at:
            fail("static-call relocation site is ambiguous")
        relocation_at[key] = relocation
    for update in parsed["relocations"]:
        if update.get("symbol") != "__static_call_update":
            continue
        section = sections.get(update["target_index"])
        if update["type"] != 4:
            continue
        if section is None:
            fail("static-call update relocation is malformed")
        call_offset = update["offset"]
        if call_offset < 19 or call_offset > section["size"] - 4:
            fail("static-call update sequence escapes its section")
        start = section["offset"]
        data = parsed["data"][start:start + section["size"]]
        if data[call_offset - 1] not in {0xe8, 0xe9}:
            fail("static-call update is not an x86 call or tail jump")
        immediate_update = (
            data[call_offset - 22:call_offset - 19] == b"\x48\xc7\xc7" and
            data[call_offset - 15:call_offset - 12] == b"\x48\xc7\xc6" and
            data[call_offset - 8:call_offset - 5] == b"\x48\xc7\xc2")
        configured_update = (
            data[call_offset - 15:call_offset - 12] == b"\x48\xc7\xc7" and
            data[call_offset - 8:call_offset - 5] == b"\x48\xc7\xc6")
        # Updates may carry arguments through predecessor blocks.  They remain
        # assembly semantics, but do not authenticate a key/trampoline pair.
        if not immediate_update and not configured_update:
            continue
        if immediate_update:
            key = relocation_at.get((update["target_index"], call_offset - 19))
            trampoline = relocation_at.get((update["target_index"],
                                            call_offset - 12))
            selected = relocation_at.get((update["target_index"],
                                          call_offset - 5))
            if (key is None or trampoline is None or selected is None or
                    key["type"] != 11 or trampoline["type"] != 11 or
                    selected["type"] != 11):
                fail("immediate static-call update lacks authenticated metadata")
            base = key
            field_offset = 0
        else:
            key = relocation_at.get((update["target_index"], call_offset - 12))
            trampoline = relocation_at.get((update["target_index"],
                                            call_offset - 5))
        direct_base = relocation_at.get((update["target_index"],
                                         call_offset - 19))
        indirect_bases = [
            relocation_at[(update["target_index"], offset)]
            for offset in range(call_offset - 26, call_offset - 21)
            if (update["target_index"], offset) in relocation_at]
        direct = (direct_base is not None and
                  data[call_offset - 22:call_offset - 19] == b"\x48\x8b\x15")
        if not immediate_update:
            bases = [direct_base] if direct else indirect_bases
            if len(bases) != 1 or key is None or trampoline is None:
                fail("static-call update lacks authenticated metadata")
            base = bases[0]
            if (base["type"] != 2 or key["type"] != 11 or
                    trampoline["type"] != 11):
                fail("static-call update metadata relocation type differs")
            base_opcode = b"\x48\x8b\x15" if direct else b"\x48\x8b\x05"
            if data[base["offset"] - 3:base["offset"]] != base_opcode:
                fail("static-call update metadata instruction differs")
            field_start = base["offset"] + 4
            field_end = call_offset - 15
            if direct:
                if not isinstance(base.get("addend"), int):
                    fail("direct static-call configuration addend is absent")
                field_offset = base["addend"] + 4
                if field_offset < 0:
                    fail("direct static-call configuration offset is negative")
            elif data[field_start:field_end] == b"\x48\x8b\x10":
                field_offset = 0
            elif data[field_start:field_start + 3] == b"\x48\x8b\x50":
                field_offset = data[field_start + 3]
                field_end = field_start + 4
            elif data[field_start:field_start + 3] == b"\x48\x8b\x90":
                field_offset = int.from_bytes(
                    data[field_start + 3:field_start + 7], "little")
                field_end = field_start + 7
            else:
                fail("static-call update does not load a configured target")
            if not direct and field_end != call_offset - 15:
                fail("static-call update target load is not adjacent")
        append_binding(base, key, trampoline, field_offset,
                       "object-slot" if immediate_update or direct else
                       "pointer-to-object")
    updates_by_section = collections.defaultdict(list)
    for relocation in parsed["relocations"]:
        if (relocation.get("symbol") == "__static_call_update" and
                relocation.get("type") == 4):
            updates_by_section[relocation["target_index"]].append(
                relocation["offset"])
    functions_by_section = collections.defaultdict(list)
    for symbol in parsed.get("symbols", ()):
        if (symbol.get("type") == whole_image.STT_FUNC and
                symbol.get("size", 0) > 0 and
                isinstance(symbol.get("section_index"), int)):
            functions_by_section[symbol["section_index"]].append(symbol)
    already_bound = {
        (record["key_symbol_table_index"], record["key_symbol_index"],
         record["trampoline_symbol_table_index"],
         record["trampoline_symbol_index"])
        for record in records
    }
    for key in parsed["relocations"]:
        if (key.get("type") != 11 or key.get("symbol_type") not in
                {whole_image.STT_NOTYPE, whole_image.STT_OBJECT} or
                not key.get("symbol")):
            continue
        trampoline = relocation_at.get(
            (key["target_index"], key["offset"] + 7))
        if (trampoline is None or trampoline.get("type") != 11 or
                trampoline.get("symbol_type") not in
                {whole_image.STT_NOTYPE, whole_image.STT_FUNC} or
                not trampoline.get("symbol") or
                (trampoline.get("symbol_type") == whole_image.STT_FUNC and
                 trampoline.get("symbol_section") != ".static_call.text")):
            continue
        pair = (key["symbol_table_index"], key["symbol_index"],
                trampoline["symbol_table_index"],
                trampoline["symbol_index"])
        if pair in already_bound:
            continue
        section = sections[key["target_index"]]
        data = parsed["data"][section["offset"]:
                              section["offset"] + section["size"]]
        if (data[key["offset"] - 3:key["offset"]] != b"\x48\xc7\xc7" or
                data[trampoline["offset"] - 3:trampoline["offset"]] !=
                b"\x48\xc7\xc6"):
            continue
        owners = [symbol for symbol in functions_by_section[key["target_index"]]
                  if symbol["value"] <= key["offset"] <
                  symbol["value"] + symbol["size"]]
        if len(owners) != 1:
            fail("static-call argument pair has ambiguous function extent")
        owner = owners[0]
        if not any(owner["value"] <= offset < owner["value"] + owner["size"]
                   for offset in updates_by_section[key["target_index"]]):
            continue
        append_binding(key, key, trampoline, 0, "object-slot")
        already_bound.add(pair)
    seen = {}
    for record in records:
        pair = (record["key_symbol_table_index"], record["key_symbol_index"],
                record["trampoline_symbol_table_index"],
                record["trampoline_symbol_index"])
        previous = seen.setdefault(pair, record)
        if previous != record:
            fail("static-call key/trampoline metadata is ambiguous")
    return sorted(seen.values(), key=lambda value: value["id"])


def validate_relocation_site(parsed: Mapping[str, Any],
                             relocation: Mapping[str, Any]) -> None:
    section = parsed["sections"][relocation["target_index"]]
    offset = relocation["offset"]
    width = 4 if relocation["type"] in {3, 4} else 8
    if offset < 0 or offset + width > section["size"]:
        fail("successor relocation site escapes its section")
    start = section["offset"] + offset
    instruction = parsed["data"][start:start + 16]
    if relocation["type"] == 10 and (len(instruction) < 8 or
                                      instruction[0] != elf_audit.BPF_CALL):
        fail("R_BPF_64_32 does not target a BPF call instruction")
    if relocation["type"] == 1 and (len(instruction) < 16 or
                                     instruction[0] != 0x18):
        fail("R_BPF_64_64 does not target a BPF ldimm64 instruction")


def load_relocations(parsed: Mapping[str, Any],
                     load_sections: Mapping[int, Mapping[str, Any]],
                     symbols: Mapping[tuple[int, int], Mapping[str, Any]],
                     remaining: Mapping[str, Mapping[str, Any]],
                     provenance_kfuncs: Mapping[
                         str, Sequence[Mapping[str, Any]]],
                     provenance_roots: Mapping[
                         str, Mapping[str, Any]]) \
        -> list[dict[str, Any]]:
    records = []
    for relocation in parsed["relocations"]:
        target = load_sections.get(relocation["target_index"])
        if target is None:
            continue
        if relocation["type"] not in RELOCATION_NAMES:
            fail(f"successor load image has an unsupported relocation: "
                 f"{relocation['type']}")
        validate_relocation_site(parsed, relocation)
        key = (relocation["symbol_table_index"], relocation["symbol_index"])
        if relocation["symbol_section_index"] == whole_image.SHN_UNDEF:
            root = provenance_roots.get(relocation["symbol"])
            if root is not None:
                if relocation["type"] != 1:
                    fail("LLVM mutable arena root relocation is not canonical")
                records.append({
                    "id": source_component.stable_id(
                        "llvm-mutable-arena-root-relocation-v1",
                        relocation["target_index"], relocation["offset"],
                        root["identity"], root["runtime_virtual_base"],
                        root["runtime_arena_bytes"]),
                    "target_section_index": relocation["target_index"],
                    "target_section": relocation["target"],
                    "target_section_id": target["id"],
                    "target_arena": target["arena"],
                    "target_arena_offset":
                        target["arena_offset"] + relocation["offset"],
                    "offset": relocation["offset"], "type": relocation["type"],
                    "relocation": RELOCATION_NAMES[relocation["type"]],
                    "addend": relocation["addend"],
                    "addend_kind": relocation["addend_kind"],
                    "symbol_table_index": key[0], "symbol_index": key[1],
                    "symbol": relocation["symbol"],
                    "provider_id": root["identity"],
                    "provenance": "llvm-mutable-arena-root-provenance",
                    "runtime_virtual_base": root["runtime_virtual_base"],
                    "runtime_arena_bytes": root["runtime_arena_bytes"],
                    **({key: root[key] for key in (
                        "runtime_segment", "minimum_bytes", "object_lifetime",
                        "arena_root_symbol", "mutability")}
                       if "runtime_segment" in root else {}),
                    **({key: root[key] for key in ("published_role", "published_object")}
                       if "published_role" in root else {}),
                    **({key: root[key] for key in percpu_pointer_roots.FIELDS}
                       if "percpu_source_symbol" in root else {}),
                    "application": "successor-runtime-map-value-relocation",
                    "donor_resource": False, "native_fallback": 0,
                })
                continue
            kfunc_candidates = provenance_kfuncs.get(
                relocation["symbol"], ())
            if kfunc_candidates:
                if len(kfunc_candidates) != 1:
                    fail("LLVM BTF kfunc relocation identity is ambiguous")
                kfunc = kfunc_candidates[0]
                records.append({
                    "id": source_component.stable_id(
                        "llvm-btf-kfunc-provenance-relocation-v1",
                        relocation["target_index"], relocation["offset"],
                        kfunc["identity"], kfunc["kfunc_btf_id"],
                        kfunc["object_btf_id"]),
                    "target_section_index": relocation["target_index"],
                    "target_section": relocation["target"],
                    "target_section_id": target["id"],
                    "target_arena": target["arena"],
                    "target_arena_offset":
                        target["arena_offset"] + relocation["offset"],
                    "offset": relocation["offset"], "type": relocation["type"],
                    "relocation": RELOCATION_NAMES[relocation["type"]],
                    "addend": relocation["addend"],
                    "addend_kind": relocation["addend_kind"],
                    "symbol_table_index": key[0], "symbol_index": key[1],
                    "symbol": relocation["symbol"],
                    "provider_id": kfunc["identity"],
                    "provenance": "llvm-btf-kfunc-provenance",
                    "kfunc_btf_id": kfunc["kfunc_btf_id"],
                    "object_btf_id": kfunc["object_btf_id"],
                    "application": "compiler-service-required",
                    "native_fallback": 0,
                })
                continue
            provider = remaining.get(relocation["symbol"])
            if provider is None:
                fail(f"successor relocation has an unknown provider: "
                     f"{relocation['symbol']}")
            allowed = PROVIDER_RELOCATIONS.get(provider["provider_kind"])
            if allowed is None or relocation["type"] not in allowed:
                fail(f"successor provider relocation type disagrees: "
                     f"{relocation['symbol']}")
            provider_id = provider["id"]
            provenance = "classified-successor-provider"
        else:
            symbol = symbols.get(key)
            if symbol is None:
                fail("successor internal relocation symbol is absent")
            provider_id = symbol["id"]
            provenance = "successor-load-symbol"
        records.append({
            "id": source_component.stable_id(
                "tinyconfig-successor-load-relocation-v1",
                relocation["target_index"], relocation["offset"],
                relocation["type"], relocation["addend"],
                relocation["addend_kind"], *key, provider_id),
            "target_section_index": relocation["target_index"],
            "target_section": relocation["target"],
            "target_section_id": target["id"],
            "target_arena": target["arena"],
            "target_arena_offset": target["arena_offset"] + relocation["offset"],
            "offset": relocation["offset"], "type": relocation["type"],
            "relocation": RELOCATION_NAMES[relocation["type"]],
            "addend": relocation["addend"],
            "addend_kind": relocation["addend_kind"],
            "symbol_table_index": key[0], "symbol_index": key[1],
            "symbol": relocation["symbol"], "provider_id": provider_id,
            "provenance": provenance, "application": "required",
            "native_fallback": 0,
        })
    records.sort(key=lambda value: (value["target_section_index"],
                                    value["offset"], value["type"],
                                    value["symbol_table_index"],
                                    value["symbol_index"], value["id"]))
    return records


def authenticated_koperation_object(
        directory: pathlib.Path, graph_manifest: Mapping[str, Any],
        graph_providers: Sequence[Mapping[str, Any]]) \
        -> tuple[dict[str, Any], pathlib.Path, set[str], list[dict[str, Any]]]:
    manifest_path = directory / "closure.manifest.json"
    manifest = target_source_closure.load_canonical(manifest_path)
    counts = manifest.get("counts", {})
    if (manifest.get("artifact_kind") != "ebpfos-target-koperation-closure" or
            manifest.get("format_version") != FORMAT_VERSION or
            manifest.get("semantic_closure_complete") is not True or
            counts.get("unresolved_semantics") != 0 or
            counts.get("unknown") != 0 or counts.get("native_fallback") != 0 or
            graph_manifest.get("inputs", {}).get(
                "koperation_closure_manifest_sha256") !=
            source_component.sha256_file(manifest_path)):
        fail("generated KOperation closure is not bound to the component graph")
    artifact = manifest.get("artifacts", {}).get("koperation-units.ndjson")
    units_path = directory / "koperation-units.ndjson"
    if (not isinstance(artifact, dict) or
            artifact.get("file") != units_path.name or
            artifact.get("sha256") != source_component.sha256_file(units_path) or
            artifact.get("bytes") != units_path.stat().st_size):
        fail("generated KOperation unit artifact identity differs")
    records = target_component_graph.load_records(
        units_path, artifact.get("records"))
    generated = [record for record in records
                 if record.get("origin_kind") ==
                 "generated-inline-koperation-providers"]
    if len(generated) != 1:
        fail("generated KOperation object unit is absent")
    unit = generated[0]
    value = unit.get("generated_object")
    if not isinstance(value, dict):
        fail("generated KOperation object identity is absent")
    object_path = target_koperation_closure.regular_within(
        directory / value["file"], directory, "generated KOperation object")
    if (source_component.sha256_file(object_path) != value.get("sha256") or
            object_path.stat().st_size != value.get("bytes")):
        fail("generated KOperation object identity differs")
    expected = {provider["symbol"] for provider in graph_providers
                if provider["provider_kind"] == "verified-koperation-leaf"}
    descriptors = unit.get("generated_koperation_descriptors")
    actual = ({value.get("symbol") for value in descriptors}
              if isinstance(descriptors, list) else set())
    if actual != expected or len(expected) != counts.get(
            "generated_koperation_descriptors"):
        fail("generated KOperation provider set differs from component graph")
    return manifest, object_path, expected, records


def parse_x86_object(path: pathlib.Path) -> dict[str, Any]:
    with whole_image.ElfImage(
            path, "successor-koperation-object",
            allow_duplicate_section_names=True) as image:
        if image.machine != whole_image.EM_X86_64 or \
                image.elf_type != whole_image.ET_REL:
            fail("generated KOperation object is not relocatable x86_64")
        sections = [dict(value) for value in image.sections]
        symbols = [{
            **value,
            "symbol_table_index": value["table"],
            "value": value["address"],
        } for value in image.symbols]
        relocations = []
        for value in image.relocations:
            target_index = value.get("target_section_index")
            if (not isinstance(target_index, int) or target_index < 0 or
                    target_index >= len(sections) or
                    sections[target_index]["name"] != value["target_section"]):
                fail("generated KOperation relocation target is absent")
            relocations.append({
                **value,
                "target": value["target_section"],
                "target_index": target_index,
                "symbol_table_index": value["symbol_table"],
            })
    return {"data": path.read_bytes(), "sections": sections,
            "symbols": symbols, "relocations": relocations}


def semantic_assembly_objects(
        records: Sequence[Mapping[str, Any]], koperation_dir: pathlib.Path,
        kernel_out: pathlib.Path) -> list[tuple[dict[str, Any], pathlib.Path]]:
    result = []
    for record in records:
        origin = record.get("origin_kind")
        if origin == "generated-inline-koperation-providers":
            continue
        if origin == "kbuild-assembly-translation-unit":
            path = target_koperation_closure.regular_within(
                kernel_out / record["member"], kernel_out,
                "Kbuild semantic assembly object")
            metadata_path = path
        elif origin == "llvm-module-assembly":
            generated = record.get("generated_object")
            if not isinstance(generated, dict):
                fail("module-asm semantic object identity is absent")
            path = target_koperation_closure.regular_within(
                koperation_dir / generated["file"], koperation_dir,
                "module-asm semantic object")
            if (source_component.sha256_file(path) != generated.get("sha256") or
                    path.stat().st_size != generated.get("bytes")):
                fail("module-asm semantic object identity differs")
            source_path = target_koperation_closure.regular_within(
                kernel_out / record["member"].removeprefix("module-asm/"),
                kernel_out, "module-asm source object")
            if source_component.sha256_file(source_path) != \
                    record.get("source_object_sha256"):
                fail("module-asm source object identity differs")
            metadata_path = source_path
        else:
            continue
        if (record.get("classification") != "koperation-semantic-closure" or
                record.get("counts", {}).get("unresolved_semantics") != 0 or
                source_component.sha256_file(path) != record.get("object_sha256")):
            fail(f"semantic assembly object is incomplete: {record.get('member')}")
        result.append(({
            "id": record["id"], "member": record["member"],
            "origin_kind": origin, "object_sha256": record["object_sha256"],
            "metadata_object": (metadata_path if origin ==
                                "llvm-module-assembly" else path),
            "bytes": path.stat().st_size,
        }, path))
    result.sort(key=lambda value: (value[0]["origin_kind"], value[0]["member"],
                                   value[0]["id"]))
    if not result:
        fail("semantic assembly object set is empty")
    return result


def symbol_name_index(symbols: Sequence[Mapping[str, Any]]) \
        -> dict[str, Mapping[str, Any]]:
    grouped: dict[str, list[Mapping[str, Any]]] = collections.defaultdict(list)
    for symbol in symbols:
        if symbol["name"] and symbol["symbol_type"] in {
                whole_image.STT_FUNC, whole_image.STT_OBJECT}:
            grouped[symbol["name"]].append(symbol)
    result = {}
    for name, values in grouped.items():
        external = [value for value in values if value["bind"] in {
            whole_image.STB_GLOBAL, whole_image.STB_WEAK}]
        selected = external if external else values
        identities = {value["id"] for value in selected}
        if len(identities) == 1:
            result[name] = selected[0]
    return result


def canonical_bpf_native_resolution(
        provider: Mapping[str, Any], pi_alias: bool,
        relocation_type: int) -> tuple[str, str]:
    """Classify a native reference to a canonical BPF definition.

    Native calls need the generated cross-ISA executor portal.  Native loads
    and stores of component state instead bind directly to the successor-owned
    object in the typed state arena.  Treating an object reference as a call
    portal corrupts RIP-relative/per-CPU operands before handoff.
    """
    symbol_type = provider.get("symbol_type")
    if symbol_type == whole_image.STT_FUNC:
        provenance = ("generated-kbuild-pi-canonical-bpf-portal"
                      if pi_alias else
                      "generated-cross-isa-canonical-bpf-portal")
        return provenance, "generated-cross-isa-portal"
    if symbol_type == whole_image.STT_OBJECT:
        if relocation_type == 4:
            fail("canonical successor state uses a call-only relocation")
        return ("generated-successor-canonical-state-direct",
                "successor-x86-relocation")
    fail("native canonical BPF reference has no code/state symbol type")


def load_koperation_relocations(
        parsed: Mapping[str, Any],
        load_sections: Mapping[int, Mapping[str, Any]],
        symbols: Mapping[tuple[int, int], Mapping[str, Any]],
        bpf_symbols: Mapping[str, Mapping[str, Any]],
        graph_providers: Mapping[str, Mapping[str, Any]],
        closure_providers: Mapping[str, Mapping[str, Any]]) \
        -> list[dict[str, Any]]:
    records = []
    for relocation in parsed["relocations"]:
        target = load_sections.get(relocation["target_index"])
        if target is None:
            continue
        if relocation["type"] not in X86_RELOCATION_NAMES:
            fail(f"KOperation image has an unsupported x86 relocation: "
                 f"{relocation['type']}")
        width = 8 if relocation["type"] == 1 else 4
        if (relocation["offset"] < 0 or
                relocation["offset"] + width > target["bytes"]):
            fail("KOperation relocation site escapes its section")
        key = (relocation["symbol_table_index"], relocation["symbol_index"])
        application = "successor-x86-relocation"
        if relocation["symbol_section_index"] == whole_image.SHN_UNDEF:
            provider = bpf_symbols.get(relocation["symbol"])
            pi_alias = False
            if provider is None and relocation["symbol"].startswith("__pi_"):
                provider = bpf_symbols.get(
                    relocation["symbol"].removeprefix("__pi_"))
                pi_alias = provider is not None
            if provider is not None:
                provider_id = provider["id"]
                provenance, application = canonical_bpf_native_resolution(
                    provider, pi_alias, relocation["type"])
            else:
                classified = graph_providers.get(relocation["symbol"])
                if classified is None:
                    classified = closure_providers.get(relocation["symbol"])
                if classified is None:
                    fail(f"KOperation relocation has an unknown provider: "
                         f"{relocation['symbol']}")
                provider_id = classified["id"]
                provenance = "classified-successor-provider-portal"
                application = "generated-cross-isa-portal"
        else:
            provider = symbols.get(key)
            if provider is None:
                fail("KOperation internal relocation symbol is absent")
            provider_id = provider["id"]
            provenance = "successor-koperation-load-symbol"
        records.append({
            "id": source_component.stable_id(
                "tinyconfig-successor-koperation-relocation-v1",
                relocation["target_index"], relocation["offset"],
                relocation["type"], relocation["addend"], *key, provider_id),
            "target_section_index": relocation["target_index"],
            "target_section": relocation["target"],
            "target_section_id": target["id"],
            "target_arena": target["arena"],
            "target_arena_offset": target["arena_offset"] + relocation["offset"],
            "offset": relocation["offset"], "type": relocation["type"],
            "relocation": X86_RELOCATION_NAMES[relocation["type"]],
            "addend": relocation["addend"],
            "symbol_table_index": key[0], "symbol_index": key[1],
            "symbol": relocation["symbol"], "provider_id": provider_id,
            "provenance": provenance, "application": application,
            "native_fallback": 0,
        })
    records.sort(key=lambda value: (value["target_section_index"],
                                    value["offset"], value["type"],
                                    value["symbol_table_index"],
                                    value["symbol_index"], value["id"]))
    return records


def runtime_section_sort_key(value: Mapping[str, Any]) \
        -> tuple[int, int, str, str]:
    flags = value["flags"]
    bucket = (0 if flags & whole_image.SHF_EXECINSTR else
              2 if flags & whole_image.SHF_WRITE else 1)
    name = value["section"]
    initcall_order = {
        ".initcallearly.init": 0, ".initcall0.init": 1,
        ".initcall1.init": 2, ".initcall2.init": 3,
        ".initcall3.init": 4, ".initcall4.init": 5,
        ".initcall5.init": 6, ".initcallrootfs.init": 7,
        ".initcall6.init": 8, ".initcall7.init": 9,
        ".con_initcall.init": 10,
    }
    if name in SCHED_CLASS_SECTION_ORDER:
        # Match include/asm-generic/vmlinux.lds.h:SCHED_DATA.  The scheduler
        # compares these object addresses to order classes, so alphabetical
        # packing changes executable Linux semantics.
        semantic = 200 + SCHED_CLASS_SECTION_ORDER.index(name)
    elif name in initcall_order:
        semantic = 500 + initcall_order[name]
    elif name == "__ex_table":
        semantic = 300
    elif name == ".altinstructions":
        semantic = 310
    elif name == ".smp_locks":
        semantic = 320
    elif name.startswith("runtime_"):
        semantic = 330
    elif name.startswith(".init"):
        semantic = 400
    else:
        semantic = 100
    return bucket, semantic, name, value["id"]


def runtime_section_layout(
        groups: Sequence[tuple[str, Sequence[Mapping[str, Any]]]],
        stack_bytes: int, stage: pathlib.Path) \
        -> tuple[list[dict[str, Any]], dict[str, Any]]:
    values = []
    for origin, sections in groups:
        values.extend({**section, "origin": origin} for section in sections)
    values.sort(key=runtime_section_sort_key)
    records = []
    cursor = 0
    previous_permissions = None
    for section in values:
        permissions = ("rx" if section["flags"] & whole_image.SHF_EXECINSTR else
                       "rw" if section["flags"] & whole_image.SHF_WRITE else "r")
        if previous_permissions is not None and permissions != previous_permissions:
            cursor = align_up(
                cursor, 2 * 1024 * 1024
                if previous_permissions == "r" and permissions == "rw" else 4096)
        # Linux's per-CPU linker region has a page-aligned start even though
        # the first input fragment only advertises cache-line alignment.
        # Preserve that linker-script invariant in the generated successor;
        # pcpu_setup_first_chunk() rejects a non-page-aligned __per_cpu_start.
        if section["section"] == ".data..percpu":
            cursor = align_up(cursor, 4096)
        cursor = align_up(cursor, section["alignment"])
        records.append({
            "id": source_component.stable_id(
                "tinyconfig-successor-runtime-section-layout-v1",
                section["id"], section["origin"], cursor, permissions),
            "load_section_id": section["id"], "origin": section["origin"],
            "section": section["section"], "bytes": section["bytes"],
            "alignment": section["alignment"], "permissions": permissions,
            "source_arena": section["arena"],
            "source_arena_offset": section["arena_offset"],
            "virtual_offset": cursor, "owner": "successor-runtime-layout",
            "donor_resource": False,
        })
        cursor += section["bytes"]
        previous_permissions = permissions
    sched_classes = [value for value in records
                     if value["section"] in SCHED_CLASS_SECTION_ORDER]
    expected_sched_classes = [name for name in SCHED_CLASS_SECTION_ORDER
                              if any(value["section"] == name
                                     for value in sched_classes)]
    if ([value["section"] for value in sched_classes] !=
            expected_sched_classes or
            any(previous["virtual_offset"] + previous["bytes"] !=
                current["virtual_offset"]
                for previous, current in zip(
                    sched_classes, sched_classes[1:]))):
        fail("compiled scheduler-class linker order is not contiguous")
    cursor = align_up(cursor, 4096)
    stack_path = stage / "successor-init-stack.bin"
    stack_path.write_bytes(b"\0" * stack_bytes)
    stack = {
        "id": source_component.stable_id(
            "tinyconfig-successor-init-stack-v1", cursor, stack_bytes,
            source_component.sha256_file(stack_path)),
        "load_section_id": "generated-successor-init-stack",
        "origin": "generated-successor-resource", "section": ".init.stack",
        "bytes": stack_bytes, "alignment": 4096, "permissions": "rw",
        "source_arena": "successor-init-stack", "source_arena_offset": 0,
        "virtual_offset": cursor, "owner": "successor-runtime-layout",
        "donor_resource": False,
    }
    records.append(stack)
    cursor += stack_bytes
    summary = {
        "bytes": cursor, "base": "successor-loader-selected",
        "page_alignment": 4096, "writable_executable": False,
        "init_stack": {
            "file": stack_path.name, "bytes": stack_bytes,
            "sha256": source_component.sha256_file(stack_path),
            "permissions": "rw", "owner": "successor-runtime-layout",
            "donor_resource": False,
        },
    }
    return records, summary


def linker_provider_instances(
        providers: Sequence[Mapping[str, Any]],
        layout: Sequence[Mapping[str, Any]],
        symbol_groups: Sequence[Sequence[Mapping[str, Any]]]) \
        -> list[dict[str, Any]]:
    by_section: dict[str, list[Mapping[str, Any]]] = collections.defaultdict(list)
    layout_by_id = {}
    for value in layout:
        by_section[value["section"]].append(value)
        layout_by_id[value["load_section_id"]] = value
    symbols = symbol_name_index(
        [value for group in symbol_groups for value in group])
    provider_by_symbol = {value["symbol"]: value for value in providers}

    def region(values: Sequence[Mapping[str, Any]], anchor: str) \
            -> tuple[int, list[str]]:
        if not values:
            fail("successor linker region has no load fragments")
        start = min(value["virtual_offset"] for value in values)
        end = max(value["virtual_offset"] + value["bytes"] for value in values)
        return (start if anchor == "start" else end,
                sorted(value["id"] for value in values))

    def named_sections(names: Sequence[str]) -> list[Mapping[str, Any]]:
        return [value for name in names for value in by_section.get(name, [])]

    initcall_names = [
        ".initcallearly.init", ".initcall0.init", ".initcall1.init",
        ".initcall2.init", ".initcall3.init", ".initcall4.init",
        ".initcall5.init", ".initcallrootfs.init", ".initcall6.init",
        ".initcall7.init",
    ]
    exact_regions: dict[str, tuple[list[Mapping[str, Any]], str]] = {
        "__alt_instructions": (named_sections([".altinstructions"]), "start"),
        "__alt_instructions_end": (named_sections([".altinstructions"]), "end"),
        "__apicdrivers": (named_sections([".apicdrivers"]), "start"),
        "__apicdrivers_end": (named_sections([".apicdrivers"]), "end"),
        "__brk_base": (named_sections([".bss..brk"]), "start"),
        "__brk_limit": (named_sections([".bss..brk"]), "end"),
        "__con_initcall_start": (named_sections([".con_initcall.init"]), "start"),
        "__con_initcall_end": (named_sections([".con_initcall.init"]), "end"),
        "__cpuidle_text_start": (named_sections([".cpuidle.text"]), "start"),
        "__cpuidle_text_end": (named_sections([".cpuidle.text"]), "end"),
        "__earlycon_table_end": (named_sections(["__earlycon_table"]), "end"),
        "__lock_text_start": (named_sections([".spinlock.text"]), "start"),
        "__lock_text_end": (named_sections([".spinlock.text"]), "end"),
        "__per_cpu_start": ([value for value in layout
                              if value["section"].startswith(".data..percpu")],
                             "start"),
        "__per_cpu_end": ([value for value in layout
                            if value["section"].startswith(".data..percpu")],
                           "end"),
        "__sched_class_highest": ([value for value in layout
                                    if "sched_class" in value["section"]], "start"),
        "__sched_class_lowest": ([value for value in layout
                                   if "sched_class" in value["section"]], "end"),
        "__sched_text_start": (named_sections([".sched.text"]), "start"),
        "__sched_text_end": (named_sections([".sched.text"]), "end"),
        "__setup_start": (named_sections([".init.setup"]), "start"),
        "__setup_end": (named_sections([".init.setup"]), "end"),
        "__smp_locks": (named_sections([".smp_locks"]), "start"),
        "__smp_locks_end": (named_sections([".smp_locks"]), "end"),
        "__start___ex_table": (named_sections(["__ex_table"]), "start"),
        "__stop___ex_table": (named_sections(["__ex_table"]), "end"),
        "__start___param": (named_sections(["__param"]), "start"),
        "__stop___param": (named_sections(["__param"]), "end"),
        "__x86_cpu_dev_start": (named_sections([".x86_cpu_dev.init"]), "start"),
        "__x86_cpu_dev_end": (named_sections([".x86_cpu_dev.init"]), "end"),
    }
    for level in range(8):
        exact_regions[f"__initcall{level}_start"] = (
            named_sections([f".initcall{level}.init"]), "start")
    exact_regions["__initcall_start"] = (named_sections(initcall_names), "start")
    exact_regions["__initcall_end"] = (named_sections(initcall_names), "end")
    code = [value for value in layout if value["permissions"] == "rx"]
    constant = [value for value in layout if value["permissions"] == "r"]
    state = [value for value in layout if value["permissions"] == "rw"]
    bss = [value for value in state if value["section"].startswith(".bss") and
           value["section"] != ".bss..brk"]
    init = [value for value in layout
            if ".init" in value["section"] or "initcall" in value["section"]]
    init_text = named_sections([".init.text"])
    initialized_state = [value for value in state
                         if not value["section"].startswith(".bss") and
                         not value["section"].startswith(".init") and
                         not value["section"].startswith(".data..percpu") and
                         value["section"] != ".init.stack"]
    broad = {
        "_text": (code, "start"), "_stext": (code, "start"),
        "_etext": (code, "end"), "__start_rodata": (constant, "start"),
        "__end_rodata": (constant, "end"),
        "__end_rodata_hpage_align": (constant, "end"),
        "__bss_start": (bss, "start"), "__bss_stop": (bss, "end"),
        "__end_of_kernel_reserve": (bss, "end"),
        "__init_begin": (init, "start"), "__init_end": (init, "end"),
        "__initramfs_start": (named_sections([".init.ramfs"]), "start"),
        "_sinittext": (init_text, "start"), "_einittext": (init_text, "end"),
        "_sdata": (initialized_state, "start"),
        "_edata": (initialized_state, "end"), "_end": (state, "end"),
        "real_mode_blob_end": (named_sections([".init.data"]), "end"),
    }
    exact_regions.update(broad)
    records = []
    for provider in providers:
        symbol = provider["symbol"]
        resolution: dict[str, Any]
        direct_name = (symbol.removeprefix("__pi_")
                       if symbol.startswith("__pi_") else
                       "jiffies_64" if symbol == "jiffies" else symbol)
        direct = symbols.get(direct_name)
        if direct is not None:
            section = layout_by_id.get(direct["section_id"])
            if section is None:
                fail(f"linker symbol target lacks runtime layout: {symbol}")
            resolution = {
                "kind": "successor-load-symbol-alias",
                "target_symbol_id": direct["id"],
                "target_symbol": direct_name,
                "virtual_offset": section["virtual_offset"] +
                direct["section_offset"],
            }
        elif symbol in {"init_stack", "__top_init_kernel_stack"}:
            stack = by_section[".init.stack"]
            offset, fragments = region(stack, "start")
            if symbol == "__top_init_kernel_stack":
                # x86 defines this at task_pt_regs(&init_task), not at the
                # byte after init_stack.  Carry the compiled linker-relative
                # position so PTREGS_SIZE/config padding changes remain
                # source-derived instead of becoming a hand-written ABI.
                stack_provider = provider_by_symbol.get("init_stack")
                stack_native = (stack_provider or {}).get(
                    "native_lineage", {}).get("address")
                top_native = provider.get("native_lineage", {}).get("address")
                stack_bytes = sum(value["bytes"] for value in stack)
                if (not isinstance(stack_native, int) or
                        not isinstance(top_native, int)):
                    fail("compiled init task register boundary lacks native lineage")
                relative = top_native - stack_native
                if relative <= 0 or relative >= stack_bytes or relative % 8:
                    fail("compiled init task register boundary is outside init_stack")
                offset += relative
            resolution = {"kind": "successor-typed-resource-boundary",
                          "virtual_offset": offset, "fragment_ids": fragments}
            if symbol == "__top_init_kernel_stack":
                resolution["compiled_relative_offset"] = relative
        elif symbol == "__initramfs_size":
            values = named_sections([".init.ramfs"])
            resolution = {"kind": "successor-computed-constant",
                          "value": sum(value["bytes"] for value in values),
                          "fragment_ids": sorted(value["id"] for value in values)}
        elif symbol in {"__start_static_call_sites", "__stop_static_call_sites"}:
            offset, fragments = region(constant, "end")
            resolution = {"kind": "generated-empty-component-site-table",
                          "virtual_offset": offset, "fragment_ids": fragments}
        else:
            selected = exact_regions.get(symbol)
            if selected is None and symbol.startswith(("__start_runtime_",
                                                        "__stop_runtime_")):
                anchor = "start" if symbol.startswith("__start_") else "end"
                name = symbol.removeprefix("__start_").removeprefix("__stop_")
                selected = (named_sections([name]), anchor)
            if selected is None:
                fail(f"successor linker symbol has no generated rule: {symbol}")
            offset, fragments = region(*selected)
            if symbol == "__end_rodata_hpage_align":
                offset = align_up(offset, 2 * 1024 * 1024)
            resolution = {"kind": "successor-section-boundary",
                          "virtual_offset": offset, "fragment_ids": fragments}
        records.append({
            "id": source_component.stable_id(
                "tinyconfig-successor-linker-instance-v1", provider["id"],
                source_component.canonical(resolution).decode("ascii")),
            "provider_id": provider["id"], "symbol": symbol,
            "provider_kind": provider["provider_kind"],
            "resolution": resolution, "owner": "successor-runtime-layout",
            "donor_resource": False, "native_fallback": 0,
        })
    records.sort(key=lambda value: value["symbol"])
    return records


def compile_task_context(source: pathlib.Path, kernel_out: pathlib.Path,
                         stage: pathlib.Path, clang: pathlib.Path) -> pathlib.Path:
    kernel = (kernel_out / "source").resolve()
    command = kernel_out / "init/.init_task.o.cmd"
    flags, _ = source_component.parse_saved_command(
        command, kernel / "init/init_task.c", kernel_out)
    raw = stage / "task-context.source.ll"
    run([str(clang), "-target", "x86_64-linux-gnu", "-O2", "-g", *flags,
         "-S", "-emit-llvm", str(source), "-o", str(raw)], kernel_out,
        "source task-context LLVM compile")
    text = raw.read_text(encoding="utf-8")
    portable, *obligations = target_source_closure.portable_ir(
        text, "task-context.ll")
    # This source adapter only stores through compiled object identities. Any
    # privileged effect must enter the ordinary KOperation closure explicitly.
    if any(obligations) or any(line.startswith("module asm ")
                               for line in text.splitlines()):
        fail("task-context source introduces unbound KOperation effects")
    output = stage / "task-context.ll"
    output.write_text(portable, encoding="utf-8")
    return output


def compile_bpf_image(clang: pathlib.Path, source: pathlib.Path,
                      output: pathlib.Path, stack_bytes: int,
                      opt: pathlib.Path | None = None,
                      bpf_cpu: str = "generic") -> None:
    """Use upstream bitcode upgrading between source and backend LLVM versions."""
    bitcode = output.with_suffix(".input.bc")
    run([str(opt or source_component.tool("/usr/bin/opt")), str(source),
         "-o", str(bitcode)], output.parent, "successor LLVM bitcode serialization")
    run([str(clang), "-target", "bpf", f"-mcpu={bpf_cpu}", "-O2", "-g", "-Xclang",
         "-disable-llvm-passes", "-c", "-mllvm", f"-bpf-stack-size={stack_bytes}",
         str(bitcode), "-o", str(output)], output.parent,
        "successor resolved BPF code generation")


def validate_reused_bpf_compiler(inputs: Mapping[str, Any], clang: pathlib.Path,
                                 bpf_cpu: str = "generic") -> None:
    # Historical images used the frontend for BPF as well. Never relabel their
    # output as produced by a newly selected backend merely because IR matches.
    if inputs.get("bpf_cpu", "generic") != bpf_cpu:
        fail("reused resolved BPF object was produced for a different BPF CPU")
    recorded = inputs.get("clang_bpf_sha256", inputs.get("clang_sha256"))
    if recorded != source_component.sha256_file(clang):
        fail("reused resolved BPF object was produced by a different compiler")


def generate(args: argparse.Namespace) -> dict[str, Any]:
    graph_dir = pathlib.Path(args.component_graph).resolve()
    providers_dir = pathlib.Path(args.canonical_providers).resolve()
    koperation_dir = pathlib.Path(args.koperation_closure).resolve()
    kernel_out = pathlib.Path(args.kernel_out).resolve()
    output = pathlib.Path(args.output).resolve()
    reuse_dir = (pathlib.Path(args.reuse_resolved_load_image).resolve()
                 if args.reuse_resolved_load_image else None)
    if not output.parent.is_dir() or output.exists():
        fail("successor load-image output boundary is invalid")
    llvm_link = source_component.tool(args.llvm_link)
    opt = source_component.tool(args.opt)
    clang = source_component.tool(args.clang)
    clang_bpf = source_component.tool(getattr(args, "clang_bpf", None) or args.clang)
    ld_x86 = source_component.tool(args.ld_x86)
    bpftool = source_component.tool(args.bpftool)
    provenance_pass = (source_component.tool(
        args.llvm_pointer_provenance_pass)
        if args.llvm_pointer_provenance_pass else None)
    if ((args.llvm_pointer_provenance_vmlinux is None) !=
            (provenance_pass is None)):
        fail("LLVM pointer provenance BTF artifact selection is incomplete")
    provenance_vmlinux = (pathlib.Path(
        args.llvm_pointer_provenance_vmlinux).resolve()
        if args.llvm_pointer_provenance_vmlinux else None)
    if ((args.llvm_pointer_provenance_runtime_base is None) !=
            (provenance_pass is None) or
            (args.llvm_pointer_provenance_runtime_bytes is None) !=
            (provenance_pass is None)):
        fail("LLVM mutable arena provenance selection is incomplete")
    if provenance_vmlinux is not None and not provenance_vmlinux.is_file():
        fail("LLVM pointer provenance kernel BTF is absent")
    graph_manifest, graph_providers = target_component_providers.authenticated_graph(
        graph_dir)
    graph_manifest_sha = source_component.sha256_file(
        graph_dir / "component-graph.manifest.json")
    provider_manifest, provider_instances = authenticated_provider_closure(
        providers_dir, graph_manifest_sha)
    canonical = {value["symbol"]: value for value in graph_providers
                 if value["provider_kind"] ==
                 target_component_providers.CANONICAL_KIND}
    remaining = {value["symbol"]: value for value in graph_providers
                 if value["provider_kind"] !=
                 target_component_providers.CANONICAL_KIND}
    graph_provider_by_symbol = {value["symbol"]: value
                                for value in graph_providers}
    (koperation_manifest, koperation_object, koperation_symbols,
     koperation_records) = \
        authenticated_koperation_object(
            koperation_dir, graph_manifest, graph_providers)
    assembly_candidates = target_component_graph.assembly_candidates(
        koperation_records)
    closure_providers = {
        symbol: target_component_graph.select_assembly_provider(symbol, candidates)
        for symbol, candidates in assembly_candidates.items()
    }
    assembly_inputs = semantic_assembly_objects(
        koperation_records, koperation_dir, kernel_out)
    if ({value["symbol"] for value in provider_instances} != set(canonical) or
            len(remaining) != provider_manifest["counts"]["remaining_providers"]):
        fail("canonical/remaining provider partition differs")
    stage = pathlib.Path(tempfile.mkdtemp(prefix=".target-successor-image-",
                                          dir=output.parent))
    try:
        assembly_object = stage / "successor.assembly.x86_64.o"
        run([str(ld_x86), "-r", "-m", "elf_x86_64", "-o",
             str(assembly_object), *(str(path) for _, path in assembly_inputs)],
            stage, "successor semantic assembly link")
        assembly_parsed = parse_x86_object(assembly_object)
        # Launch and console code must share the same LLVM provenance and
        # code-generation path as the functions it calls.  A later ELF merge
        # hides its roots and argument flow from the authoritative sidecar.
        adapter_source = (pathlib.Path(__file__).resolve().parent /
                          "target-successor-linux-console-adapter.ll")
        task_context_source = adapter_source.with_name(
            "target-successor-linux-task-context.c")
        task_context_ir = compile_task_context(
            task_context_source, kernel_out, stage, clang)
        adapter_ir = (adapter_source.read_text(encoding="utf-8") + "\n" +
                      task_context_ir.read_text(encoding="utf-8"))
        link_inputs = []
        for source_path in (graph_dir / "successor.whole.ll",
                            providers_dir / "canonical-providers.ll"):
            link_input = stage / (source_path.stem + ".link-input.ll")
            link_input.write_text(expose_llvm_imports(
                source_path.read_text(encoding="utf-8"), adapter_ir),
                encoding="utf-8")
            link_inputs.append(str(link_input))
        linked_ir = stage / "successor.resolved.ll"
        run([str(llvm_link), "-S", *link_inputs, str(adapter_source), str(task_context_ir),
             "-o", str(linked_ir)],
            stage, "successor provider LLVM link")
        externalized_ir, externalized_variadic_frames = \
            target_source_closure.externalize_generated_variadic_frames(
                linked_ir.read_text(encoding="utf-8"))
        lowered_ir, runtime_pointer_loads = lower_direct_runtime_pointer_loads(
            externalized_ir)
        if provenance_pass is not None:
            try:
                lowered_ir = percpu_pointer_roots.annotate_accesses(lowered_ir, graph_providers)
                lowered_ir = atomic_source_lowering.annotate_accesses(lowered_ir, graph_providers)
            except ValueError as error:
                fail(str(error))
        linked_ir.write_text(lowered_ir, encoding="utf-8")
        published = []
        if getattr(args, "llvm_published_root_runtime", None):
            if provenance_pass is None:
                fail("published boot roots require the LLVM provenance sidecar")
            try:
                published = published_roots.transform(
                    linked_ir, pathlib.Path(args.llvm_published_root_runtime).resolve(), stage,
                    int(args.llvm_pointer_provenance_runtime_base, 0),
                    args.llvm_pointer_provenance_runtime_bytes, provenance_vmlinux, bpftool)
            except (ValueError, subprocess.CalledProcessError) as error:
                fail("published root transform failed: " + str(error) + " " + str(getattr(error, "stderr", "")))
        provenance_sidecar = None
        provenance_kfuncs = {}
        provenance_roots = {}
        if provenance_pass is not None:
            transformed_ir = stage / "successor.pointer-transformed.ll"
            provenance_sidecar = stage / "llvm-pointer-provenance.json"
            run([
                str(provenance_pass), str(linked_ir),
                str(provenance_vmlinux),
                str(bpftool),
                args.llvm_pointer_provenance_runtime_base,
                str(args.llvm_pointer_provenance_runtime_bytes),
                str(transformed_ir), str(provenance_sidecar),
            ], stage, "successor LLVM pointer provenance transform")
            transformed_ir.replace(linked_ir)
            provenance_payload = json.loads(
                provenance_sidecar.read_text(encoding="utf-8"))
            provenance_payload.setdefault("bounded_byte_scan_loops", [])
            provenance_payload.setdefault(
                "bounded_koperation_word_scan_loops", [])
            provenance_payload.setdefault("koperation_pointer_arguments", [])
            provenance_payload.setdefault("arena_pointer_arguments", [])
            records = provenance_payload.get("records")
            call_depth_reductions = provenance_payload.get(
                "call_depth_reductions")
            arena_pointer_identities = provenance_payload.get(
                "arena_pointer_identities")
            arena_member_pointers = provenance_payload.get(
                "arena_member_pointers")
            bounded_scalar_address_offsets = provenance_payload.get(
                "bounded_scalar_address_offsets")
            bounded_byte_scan_loops = provenance_payload.get(
                "bounded_byte_scan_loops")
            bounded_koperation_word_scan_loops = provenance_payload.get(
                "bounded_koperation_word_scan_loops")
            exact_aligned_copies = provenance_payload.get(
                "exact_aligned_copies")
            typed_aggregate_copies = provenance_payload.get(
                "typed_aggregate_copies")
            typed_aggregate_call_outputs = provenance_payload.get(
                "typed_aggregate_call_outputs")
            terminal_effect_calls = provenance_payload.get(
                "terminal_effect_calls")
            terminal_sink_loops = provenance_payload.get(
                "terminal_sink_loops")
            read_consistency_retry_loops = provenance_payload.get(
                "read_consistency_retry_loops")
            quiescent_retry_chunks = provenance_payload.get(
                "quiescent_retry_chunks")
            constant_countdown_loops = provenance_payload.get(
                "constant_countdown_loops")
            numeric_iterator_lowerings = provenance_payload.get(
                "numeric_iterator_lowerings")
            numeric_iterator_kfuncs = provenance_payload.get(
                "numeric_iterator_kfuncs")
            koperation_induction_loops = provenance_payload.get(
                "koperation_induction_loops")
            masked_pointer_indices = provenance_payload.get(
                "masked_pointer_indices")
            pointer_traversal_loops = provenance_payload.get(
                "pointer_traversal_loops")
            scalar_pointer_offsets = provenance_payload.get(
                "scalar_pointer_offsets")
            read_only_pointer_returns = provenance_payload.get(
                "read_only_pointer_returns")
            stack_local_initializers = provenance_payload.get(
                "stack_local_initializers")
            stack_local_copies = provenance_payload.get("stack_local_copies")
            stack_local_fills = provenance_payload.get("stack_local_fills")
            mutable_propagations = provenance_payload.get(
                "mutable_propagations")
            progress_induction = provenance_payload.get("progress_induction")
            pointer_links = provenance_payload.get("pointer_links")
            validate_guarded_pointer_integer_conversions(
                provenance_payload.get(
                    "guarded_pointer_integer_conversions"))
            validate_bounded_scalar_address_offsets(
                bounded_scalar_address_offsets,
                args.llvm_pointer_provenance_runtime_bytes)
            validate_exact_aligned_copies(exact_aligned_copies)
            validate_typed_aggregate_copies(
                typed_aggregate_copies, exact_aligned_copies)
            validate_typed_aggregate_call_outputs(
                typed_aggregate_call_outputs)
            validate_terminal_effect_calls(terminal_effect_calls)
            validate_terminal_sink_loops(terminal_sink_loops)
            validate_read_consistency_retry_loops(
                read_consistency_retry_loops)
            validate_quiescent_retry_chunks(quiescent_retry_chunks)
            validate_bounded_byte_scan_loops(bounded_byte_scan_loops)
            validate_bounded_koperation_word_scan_loops(
                bounded_koperation_word_scan_loops)
            validate_constant_countdown_loops(constant_countdown_loops)
            validate_numeric_iterator_lowerings(numeric_iterator_lowerings)
            validate_numeric_iterator_kfuncs(
                numeric_iterator_kfuncs, numeric_iterator_lowerings)
            validate_koperation_induction_loops(koperation_induction_loops)
            validate_masked_pointer_indices(masked_pointer_indices)
            validate_pointer_traversal_loops(pointer_traversal_loops)
            validate_scalar_pointer_offsets(scalar_pointer_offsets)
            progress_required = {
                "allocator_cache_global", "arena_root_binding_count",
                "arena_root_symbol",
                "control_flow_identity", "fail_closed_on_ambiguity",
                "function", "identity", "load_instruction_ordinal",
                "lowered_instance_count", "maximum_progress_iterations",
                "mutability", "object_type", "ownership_proof",
                "pointer_control", "progress_bound",
                "progress_bound_transform", "progress_control_flow_branches",
                "progress_jump_sequence_budget", "relation_kind",
                "relocation_symbol", "representation", "root_comparison",
                "runtime_arena_bytes", "runtime_virtual_base",
                "termination_transform", "verifier_object_span",
            }
            pointer_link_required = {
                "arena_root_binding_count", "arena_root_symbol",
                "call_instruction_ordinal", "control_flow_identity",
                "fail_closed_on_ambiguity", "function", "identity",
                "invalid_pointer_effect", "load_instruction_ordinal",
                "lowered_instance_count", "mutability", "object_type",
                "ownership_proof", "relation_kind", "relocation_symbol",
                "representation", "runtime_arena_bytes",
                "runtime_virtual_base", "source_object_type",
                "verifier_object_span", "write_effect",
            }
            mutable_propagation_required = {
                "arena_root_binding_count", "arena_root_symbol",
                "call_depth_effect", "consumer_functions",
                "consumer_inline_call_count", "consumer_inline_function",
                "consumer_inline_transform", "fail_closed_on_ambiguity",
                "function", "identity", "invalid_pointer_effect",
                "load_instruction_ordinal", "loop_control_flow_branches",
                "loop_progress_call_count",
                "loop_progress_functions", "loop_progress_transform",
                "loop_retry_bound", "loop_retry_bound_transform",
                "loop_retry_exhaustion", "maximum_loop_retries",
                "mutability", "object_type",
                "ownership_proof", "relation_kind", "relocation_symbol",
                "representation", "runtime_arena_bytes",
                "runtime_virtual_base", "retry_jump_sequence_budget",
                "source_object_type",
                "verifier_object_span", "write_effect",
            }
            call_depth_reduction_required = {
                "call_depth_effect", "call_instruction_ordinal",
                "callee_function", "caller_function",
                "fail_closed_on_ambiguity", "identity",
                "inline_instruction_budget", "relation_kind",
                "side_effect", "source_instruction_count",
                "tracked_parameter_index", "transform",
            }
            read_only_return_required = {
                "call_instruction_ordinal", "callee_function",
                "caller_function", "fail_closed_on_ambiguity", "identity",
                "kfunc_btf_id", "kfunc_symbol", "load_use_count",
                "lowering_count_policy", "mutability", "null_comparison_count",
                "object_btf_id", "object_type",
                "ownership_proof",
                "relation_kind", "relocation_symbol", "representation",
                "source_call_count", "transform", "use_effect",
                "verifier_object_span",
            }
            stack_local_required = {
                "alloca_object_span", "call_instruction_ordinal",
                "callee_function", "caller_function",
                "fail_closed_on_ambiguity", "identity",
                "inline_instruction_budget", "koperation_call_count",
                "relation_kind", "self_reference_store_count",
                "source_instruction_count", "tracked_parameter_index",
                "transform", "write_effect",
            }
            stack_local_fill_required = {
                "alloca_object_span", "call_instruction_ordinal",
                "callee_function", "caller_function",
                "emitted_stores_volatile", "fail_closed_on_ambiguity",
                "fill_value", "identity", "input_is_volatile",
                "relation_kind", "slice_alignment", "slice_length",
                "slice_offset", "store_count", "store_width_bytes",
                "transform", "write_effect",
            }
            stack_local_copy_required = {
                "alloca_object_span", "call_instruction_ordinal",
                "callee_function", "caller_function",
                "destination_alignment", "emitted_load_alignment",
                "emitted_loads_volatile", "emitted_store_alignment",
                "emitted_stores_volatile", "fail_closed_on_ambiguity",
                "identity", "input_is_volatile", "load_count",
                "load_width_bytes", "relation_kind", "slice_length",
                "slice_offset", "source_alignment", "store_count",
                "store_width_bytes", "transform", "write_effect",
            }
            arena_identity_required = {
                "arena_root_symbol", "call_instruction_ordinal",
                "callee_function",
                "caller_function", "canonical_address",
                "fail_closed_on_ambiguity", "identity",
                "identity_consumer_instruction_count",
                "lowering_count_policy", "mutability", "object_type",
                "ownership_proof", "pointer_integer_use", "relation_kind",
                "relocation_symbol", "representation", "runtime_arena_bytes",
                "runtime_virtual_base",
                "source_functions", "source_parameter_index", "transform",
            }
            arena_member_required = {
                "arena_root_symbol", "fail_closed_on_ambiguity",
                "failure_effect", "function", "identity",
                "invalid_pointer_effect", "load_instruction_ordinal",
                "lowering_count_policy", "member_pointer_depth",
                "mutability", "object_type",
                "ownership_proof", "relation_kind", "relocation_symbol",
                "representation", "runtime_arena_bytes",
                "runtime_virtual_base", "source_functions",
                "source_object_type", "source_parameter_index",
                "source_relation_identity", "transform",
                "typed_gep_use_count", "use_effect",
                "verifier_object_span",
            }
            if ((set(provenance_payload) - {
                    "runtime_object_roots", "percpu_pointer_roots",
                    "published_object_roots",
                    "guarded_pointer_integer_conversions",
                    "arena_owned_pointer_returns",
                    "closed_world_dispatch",
                    "typed_indirect_portals",
                    "guarded_devirtualizations",
                    "indirect_call_targets",
                    "source_call_closure"}) != {
                    "arena_member_pointers", "arena_pointer_identities",
                    "arena_pointer_arguments",
                    "artifact_kind",
                    "bounded_byte_scan_loops",
                    "bounded_koperation_word_scan_loops",
                    "continuation_boundaries",
                    "bounded_scalar_address_offsets",
                    "call_depth_reductions", "constant_countdown_loops",
                    "numeric_iterator_lowerings",
                    "numeric_iterator_kfuncs",
                    "module",
                    "exact_aligned_copies",
                    "typed_aggregate_copies",
                    "typed_aggregate_call_outputs",
                    "koperation_induction_loops",
                    "koperation_pointer_arguments",
                    "masked_pointer_indices",
                    "mutable_propagations", "progress_induction",
                    "pointer_links", "pointer_traversal_loops",
                    "read_consistency_retry_loops",
                    "scalar_pointer_offsets",
                    "slab_offset_guards",
                    "read_only_pointer_returns", "records",
                    "stack_local_copies", "stack_local_fills",
                    "stack_local_initializers", "terminal_effect_calls",
                    "terminal_sink_loops",
                    "quiescent_retry_chunks"} or
                    provenance_payload.get("artifact_kind") not in {
                        "ebpfos-llvm-pointer-provenance-v41",
                        "ebpfos-llvm-pointer-provenance-v42"} or
                    not isinstance(call_depth_reductions, list) or
                    not call_depth_reductions or
                    any(not isinstance(record, dict) or
                        set(record) != call_depth_reduction_required
                        for record in call_depth_reductions) or
                    not isinstance(read_only_pointer_returns, list) or
                    not read_only_pointer_returns or
                    any(not isinstance(record, dict) or
                        set(record) != read_only_return_required
                        for record in read_only_pointer_returns) or
                    not isinstance(stack_local_initializers, list) or
                    not stack_local_initializers or
                    any(not isinstance(record, dict) or
                        set(record) != stack_local_required
                        for record in stack_local_initializers) or
                    not isinstance(stack_local_fills, list) or
                    not stack_local_fills or
                    any(not isinstance(record, dict) or
                        set(record) != stack_local_fill_required
                        for record in stack_local_fills) or
                    not isinstance(stack_local_copies, list) or
                    not stack_local_copies or
                    any(not isinstance(record, dict) or
                        set(record) != stack_local_copy_required
                        for record in stack_local_copies) or
                    not isinstance(arena_pointer_identities, list) or
                    not arena_pointer_identities or
                    any(not isinstance(record, dict) or
                        set(record) != arena_identity_required
                        for record in arena_pointer_identities) or
                    not isinstance(arena_member_pointers, list) or
                    any(not isinstance(record, dict) or
                        set(record) != arena_member_required
                        for record in arena_member_pointers) or
                    not isinstance(mutable_propagations, list) or
                    len(mutable_propagations) != 1 or
                    not isinstance(mutable_propagations[0], dict) or
                    set(mutable_propagations[0]) !=
                    mutable_propagation_required or
                    not isinstance(progress_induction, dict) or
                    set(progress_induction) != progress_required or
                    not isinstance(pointer_links, list) or
                    len(pointer_links) != 1 or
                    not isinstance(pointer_links[0], dict) or
                    set(pointer_links[0]) != pointer_link_required or
                    not isinstance(records, list) or len(records) != 2):
                fail("LLVM pointer provenance sidecar is incomplete")
            # Indirect call target sets are optional -- a module with no
            # indirect calls emits none -- but when present they are what the
            # dispatch path narrows against, so their shape is checked here
            # rather than trusted. The coherence rules matter more than the
            # key set: a site that resolved no coordinate must not be read as
            # "no targets", and a site claiming precision must have nothing
            # escaped folded into it.
            indirect_call_targets = provenance_payload.get(
                "indirect_call_targets", [])
            indirect_target_required = {
                "call_instruction_ordinal", "caller",
                "closed_world_dispatched", "devirtualized",
                "escaped_targets",
                "fail_closed_on_ambiguity", "field", "field_resolved",
                "field_targets", "identity", "ordinal_module", "precise",
                "relation_kind",
                "signature_upper_bound", "target_rule", "transform",
            }
            if not isinstance(indirect_call_targets, list):
                fail("LLVM indirect call target sets are malformed")
            indirect_keys = [
                (record["caller"], record["call_instruction_ordinal"])
                for record in indirect_call_targets
                if isinstance(record, dict) and
                set(record) == indirect_target_required]
            if (
                    len(indirect_keys) != len(indirect_call_targets) or
                    indirect_keys != sorted(indirect_keys) or
                    len(set(indirect_keys)) != len(indirect_keys) or
                    len({record["identity"]
                         for record in indirect_call_targets}) !=
                    len(indirect_call_targets) or
                    any(record["relation_kind"] != "indirect-call-targets" or
                        record["transform"] !=
                        "authentication-only-no-ir-rewrite" or
                        record["target_rule"] !=
                        "field-stores-and-initializers-plus-escaped" or
                        record["fail_closed_on_ambiguity"] is not True or
                        # The pass rewrites certified sites before writing the
                        # module, so an ordinal that did not say which module
                        # it indexes would silently drift.
                        record["ordinal_module"] != "as-analysed" or
                        not isinstance(record["devirtualized"], bool) or
                        not isinstance(
                            record["closed_world_dispatched"], bool) or
                        # A site is either routed through a dispatcher or
                        # specialized in place, never both.
                        (record["closed_world_dispatched"] and
                         record["devirtualized"]) or
                        # Only a certified singleton can have been rewritten.
                        (record["devirtualized"] and
                         (not record["precise"] or
                          len(record["field_targets"]) != 1)) or
                        not isinstance(record["field"], str) or
                        not isinstance(record["field_resolved"], bool) or
                        not isinstance(record["precise"], bool) or
                        not isinstance(record["signature_upper_bound"], int) or
                        not isinstance(record["field_targets"], list) or
                        not isinstance(record["escaped_targets"], list) or
                        sorted(set(record["field_targets"])) !=
                        record["field_targets"] or
                        sorted(set(record["escaped_targets"])) !=
                        record["escaped_targets"] or
                        # An unresolved coordinate carries no target set at
                        # all; the signature bound stands.
                        (not record["field_resolved"] and
                         (record["field"] or record["field_targets"] or
                          record["escaped_targets"] or record["precise"])) or
                        # Precision means the field's own stores and nothing
                        # else, never a narrowing of an unresolved site.
                        (record["precise"] !=
                         (record["field_resolved"] and
                          not record["escaped_targets"]))
                        for record in indirect_call_targets)):
                fail("LLVM indirect call target sets are malformed")
            # Guarded devirtualizations are the one relation that names
            # positions in the written module as well as the analysed one, so
            # both coordinate systems are checked here.
            guarded_devirtualizations = provenance_payload.get(
                "guarded_devirtualizations", [])
            devirtualization_required = {
                "caller", "fail_closed_on_ambiguity", "guard", "identity",
                "indirect_edge_preserved", "relation_kind",
                "source_call_instruction_ordinal", "target", "transform",
                "transformed_direct_call_instruction_ordinal",
                "transformed_guard_instruction_ordinal",
                "transformed_indirect_call_instruction_ordinal",
            }
            if not isinstance(guarded_devirtualizations, list):
                fail("LLVM guarded devirtualizations are malformed")
            devirtualization_keys = [
                (record["caller"], record["source_call_instruction_ordinal"])
                for record in guarded_devirtualizations
                if isinstance(record, dict) and
                set(record) == devirtualization_required]
            devirtualized_sites = {
                (record["caller"], record["call_instruction_ordinal"])
                for record in indirect_call_targets
                if record["devirtualized"]}
            if (
                    len(devirtualization_keys) !=
                    len(guarded_devirtualizations) or
                    len(set(devirtualization_keys)) !=
                    len(devirtualization_keys) or
                    len({record["identity"]
                         for record in guarded_devirtualizations}) !=
                    len(guarded_devirtualizations) or
                    # Every rewrite must correspond to a site that reported
                    # itself rewritten, and vice versa.
                    set(devirtualization_keys) != devirtualized_sites or
                    any(record["relation_kind"] !=
                        "guarded-devirtualization" or
                        record["transform"] !=
                        "guarded-direct-call-specialization" or
                        record["guard"] != "callee-equals-target" or
                        record["indirect_edge_preserved"] is not True or
                        record["fail_closed_on_ambiguity"] is not True or
                        not isinstance(record["target"], str) or
                        not record["target"] or
                        any(not isinstance(record[key], int) or
                            record[key] < 1 for key in (
                                "source_call_instruction_ordinal",
                                "transformed_guard_instruction_ordinal",
                                "transformed_direct_call_instruction_ordinal",
                                "transformed_indirect_call_instruction_ordinal",
                            )) or
                        # The guard precedes both arms, and the appended
                        # direct arm precedes the appended indirect one.
                        not (record["transformed_guard_instruction_ordinal"] <
                             record[
                                 "transformed_direct_call_instruction_ordinal"]
                             < record[
                                 "transformed_indirect_call_instruction_ordinal"])
                        for record in guarded_devirtualizations)):
                fail("LLVM guarded devirtualizations are malformed")
            call_depth_keys = [
                (record["caller_function"],
                 record["call_instruction_ordinal"],
                 record["callee_function"])
                for record in call_depth_reductions]
            if (
                    call_depth_keys != sorted(call_depth_keys) or
                    len(set(call_depth_keys)) != len(call_depth_keys) or
                    len({record["identity"]
                         for record in call_depth_reductions}) !=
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
                        record["transform"] !=
                        "llvm-callsite-always-inline" or
                        record["call_depth_effect"] !=
                        "remove-one-source-call-frame" or
                        record["fail_closed_on_ambiguity"] is not True
                        for record in call_depth_reductions)):
                fail("LLVM call-depth reduction sidecar is not admissible")
            read_only_return_keys = [
                (record["caller_function"],
                 record["call_instruction_ordinal"],
                 record["callee_function"])
                for record in read_only_pointer_returns]
            if (
                    read_only_return_keys !=
                    sorted(read_only_return_keys) or
                    len(set(read_only_return_keys)) !=
                    len(read_only_return_keys) or
                    len({record["identity"] for record in
                         read_only_pointer_returns}) !=
                    len(read_only_pointer_returns) or
                    len({record["relocation_symbol"] for record in
                         read_only_pointer_returns}) !=
                    len(read_only_pointer_returns) or
                    any(
                        not isinstance(record["identity"], str) or
                        not record["identity"] or
                        not isinstance(record["caller_function"], str) or
                        not record["caller_function"] or
                        not isinstance(record["callee_function"], str) or
                        not record["callee_function"] or
                        not isinstance(
                            record["call_instruction_ordinal"], int) or
                        record["call_instruction_ordinal"] <= 0 or
                        not isinstance(record["load_use_count"], int) or
                        record["load_use_count"] <= 0 or
                        not isinstance(
                            record["null_comparison_count"], int) or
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
                        not isinstance(
                            record["verifier_object_span"], int) or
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
                        record["transform"] !=
                        "llvm-btf-readonly-cast" or
                        record["use_effect"] != "load-only" or
                        record["fail_closed_on_ambiguity"] is not True
                        for record in read_only_pointer_returns)):
                fail("LLVM read-only pointer-return sidecar is not admissible")
            stack_local_keys = [
                (record["caller_function"],
                 record["call_instruction_ordinal"],
                 record["callee_function"])
                for record in stack_local_initializers]
            if (
                    stack_local_keys != sorted(stack_local_keys) or
                    len(set(stack_local_keys)) != len(stack_local_keys) or
                    len({record["identity"] for record in
                         stack_local_initializers}) !=
                    len(stack_local_initializers) or
                    any(
                        not isinstance(record["identity"], str) or
                        not record["identity"] or
                        not isinstance(record["caller_function"], str) or
                        not record["caller_function"] or
                        not isinstance(record["callee_function"], str) or
                        not record["callee_function"] or
                        not isinstance(
                            record["call_instruction_ordinal"], int) or
                        record["call_instruction_ordinal"] <= 0 or
                        not isinstance(record["alloca_object_span"], int) or
                        not 8 <= record["alloca_object_span"] <= 512 or
                        record["inline_instruction_budget"] != 32 or
                        not isinstance(
                            record["source_instruction_count"], int) or
                        not 0 < record["source_instruction_count"] <=
                        record["inline_instruction_budget"] or
                        not isinstance(
                            record["koperation_call_count"], int) or
                        record["koperation_call_count"] < 0 or
                        not isinstance(
                            record["self_reference_store_count"], int) or
                        record["self_reference_store_count"] <= 0 or
                        record["tracked_parameter_index"] != 0 or
                        record["relation_kind"] !=
                        "stack-local-self-reference-initializer" or
                        record["transform"] !=
                        "llvm-callsite-always-inline" or
                        record["write_effect"] !=
                        "caller-stack-local-initialization" or
                        record["fail_closed_on_ambiguity"] is not True
                        for record in stack_local_initializers)):
                fail("LLVM stack-local initializer sidecar is not admissible")
            stack_local_fill_keys = [
                (record["caller_function"],
                 record["call_instruction_ordinal"],
                 record["callee_function"])
                for record in stack_local_fills]
            if (
                    stack_local_fill_keys !=
                    sorted(stack_local_fill_keys) or
                    len(set(stack_local_fill_keys)) !=
                    len(stack_local_fill_keys) or
                    len({record["identity"] for record in
                         stack_local_fills}) != len(stack_local_fills) or
                    any(
                        not isinstance(record["caller_function"], str) or
                        not record["caller_function"] or
                        record["callee_function"] !=
                        "__ebpfos_component_llvm_memset_p0_i64" or
                        not isinstance(
                            record["call_instruction_ordinal"], int) or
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
                         record["slice_length"] ==
                         record["alloca_object_span"]) or
                        not isinstance(record["fill_value"], int) or
                        not 0 <= record["fill_value"] <= 255 or
                        not isinstance(record["slice_alignment"], int) or
                        record["slice_alignment"] < 8 or
                        record["slice_alignment"] &
                        (record["slice_alignment"] - 1) != 0 or
                        record["store_width_bytes"] != 8 or
                        record["slice_length"] %
                        record["store_width_bytes"] != 0 or
                        record["store_count"] !=
                        record["slice_length"] //
                        record["store_width_bytes"] or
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
                        record["transform"] !=
                        "llvm-exact-stack-fill-stores" or
                        record["write_effect"] !=
                        "caller-stack-local-subobject-fill" or
                        record["fail_closed_on_ambiguity"] is not True
                        for record in stack_local_fills)):
                fail("LLVM stack-local fill sidecar is not admissible")
            if any(type(record[field]) is not int
                   for record in stack_local_copies
                   for field in ("call_instruction_ordinal", "alloca_object_span", "slice_offset",
                     "slice_length", "destination_alignment", "source_alignment",
                     "load_width_bytes", "store_width_bytes", "load_count", "store_count",
                     "emitted_load_alignment", "emitted_store_alignment")):
                fail("stack-local copy numeric field is invalid")
            stack_local_copy_keys = [
                (record["caller_function"],
                 record["call_instruction_ordinal"],
                 record["callee_function"])
                for record in stack_local_copies]
            if (
                    stack_local_copy_keys !=
                    sorted(stack_local_copy_keys) or
                    len(set(stack_local_copy_keys)) !=
                    len(stack_local_copy_keys) or
                    len({record["identity"] for record in
                         stack_local_copies}) != len(stack_local_copies) or
                    any(
                        not isinstance(record["caller_function"], str) or
                        not record["caller_function"] or
                        record["callee_function"] !=
                        "__ebpfos_component_llvm_memcpy_p0_p0_i64" or
                        not isinstance(
                            record["call_instruction_ordinal"], int) or
                        record["call_instruction_ordinal"] <= 0 or
                        not isinstance(record["alloca_object_span"], int) or
                        not 8 <= record["alloca_object_span"] <= 512 or
                        not isinstance(record["slice_offset"], int) or
                        record["slice_offset"] < 0 or
                        not isinstance(record["slice_length"], int) or
                        record["slice_length"] <= 0 or
                        record["slice_offset"] + record["slice_length"] >
                        record["alloca_object_span"] or
                        not isinstance(
                            record["destination_alignment"], int) or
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
                        f"{record['load_count']}:"
                        f"{record['store_count']}" or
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
                fail("LLVM stack-local copy sidecar is not admissible")
            arena_identity_keys = [
                (record["caller_function"],
                 record["call_instruction_ordinal"],
                 record["callee_function"])
                for record in arena_pointer_identities]
            if (
                    arena_identity_keys != sorted(arena_identity_keys) or
                    len(set(arena_identity_keys)) !=
                    len(arena_identity_keys) or
                    len({record["identity"] for record in
                         arena_pointer_identities}) !=
                    len(arena_pointer_identities) or
                    len({record["arena_root_symbol"] for record in
                         arena_pointer_identities}) !=
                    len(arena_pointer_identities) or
                    any(
                        not isinstance(record["identity"], str) or
                        not record["identity"] or
                        not isinstance(record["caller_function"], str) or
                        not record["caller_function"] or
                        not isinstance(record["callee_function"], str) or
                        not record["callee_function"] or
                        not isinstance(
                            record["call_instruction_ordinal"], int) or
                        record["call_instruction_ordinal"] <= 0 or
                        not isinstance(record[
                            "identity_consumer_instruction_count"], int) or
                        not 0 < record[
                            "identity_consumer_instruction_count"] <= 12 or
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
                        record["runtime_virtual_base"] !=
                        int(args.llvm_pointer_provenance_runtime_base, 0) or
                        record["runtime_arena_bytes"] !=
                        args.llvm_pointer_provenance_runtime_bytes or
                        not isinstance(record["source_functions"], list) or
                        not record["source_functions"] or
                        len(set(record["source_functions"])) !=
                        len(record["source_functions"]) or
                        record["source_functions"][-1] !=
                        record["caller_function"] or
                        any(not isinstance(value, str) or not value
                            for value in record["source_functions"]) or
                        not isinstance(
                            record["source_parameter_index"], int) or
                        record["source_parameter_index"] < 0 or
                        record["transform"] !=
                        "llvm-canonical-arena-address-token" or
                        record["fail_closed_on_ambiguity"] is not True
                        for record in arena_pointer_identities)):
                fail("LLVM arena pointer-identity sidecar is not admissible")
            arena_member_keys = [
                (record["member_pointer_depth"], record["function"],
                 record["load_instruction_ordinal"], record["object_type"])
                for record in arena_member_pointers]
            if (
                    arena_member_keys != sorted(arena_member_keys) or
                    len(set(arena_member_keys)) != len(arena_member_keys) or
                    len({record["identity"] for record in
                         arena_member_pointers}) !=
                    len(arena_member_pointers) or
                    len({record["arena_root_symbol"] for record in
                         arena_member_pointers}) !=
                    len(arena_member_pointers) or
                    any(
                        not isinstance(record["identity"], str) or
                        not record["identity"] or
                        not isinstance(record["function"], str) or
                        not record["function"] or
                        not isinstance(
                            record["load_instruction_ordinal"], int) or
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
                        not record["source_object_type"].startswith(
                            "struct.") or
                        not isinstance(record["object_type"], str) or
                        not record["object_type"].startswith("struct.") or
                        record["object_type"] ==
                        record["source_object_type"] or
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
                        record["runtime_virtual_base"] !=
                        int(args.llvm_pointer_provenance_runtime_base, 0) or
                        record["runtime_arena_bytes"] !=
                        args.llvm_pointer_provenance_runtime_bytes or
                        not isinstance(record["source_functions"], list) or
                        not record["source_functions"] or
                        len(set(record["source_functions"])) !=
                        len(record["source_functions"]) or
                        record["source_functions"][-1] !=
                        record["function"] or
                        any(not isinstance(value, str) or not value
                            for value in record["source_functions"]) or
                        not isinstance(
                            record["source_parameter_index"], int) or
                        record["source_parameter_index"] < 0 or
                        not isinstance(
                            record["source_relation_identity"], str) or
                        not record["source_relation_identity"] or
                        record["transform"] !=
                        "llvm-arena-member-pointer" or
                        not isinstance(record["typed_gep_use_count"], int) or
                        record["typed_gep_use_count"] <= 0 or
                        record["use_effect"] != "typed-gep-only" or
                        not isinstance(record["verifier_object_span"], int) or
                        not 8 <= record["verifier_object_span"] <=
                        args.llvm_pointer_provenance_runtime_bytes or
                        record["fail_closed_on_ambiguity"] is not True
                        for record in arena_member_pointers)):
                fail("LLVM arena member-pointer sidecar is not admissible")
            mutable = [record for record in records
                       if record.get("mutability") ==
                       "successor-owned-writable-arena"]
            readonly = [record for record in records
                        if record.get("mutability") == "read-only-kernel-btf"]
            if (len(mutable) != 1 or len(readonly) != 1 or
                    mutable[0].get("kfunc_symbol") is not None or
                    mutable[0].get("kfunc_call_count") != 0 or
                    mutable[0].get("initial_cast") !=
                    "successor-mutable-map-value" or
                    mutable[0].get("progress_cast") !=
                    "successor-mutable-map-value" or
                    mutable[0].get("ownership_proof") !=
                    "unique-successor-stack-alloca-store" or
                    mutable[0].get("write_effect") !=
                    "callee-mutates-embedded-object" or
                    mutable[0].get("runtime_virtual_base") !=
                    int(args.llvm_pointer_provenance_runtime_base, 0) or
                    mutable[0].get("runtime_arena_bytes") !=
                    args.llvm_pointer_provenance_runtime_bytes or
                    readonly[0].get("kfunc_symbol") != "bpf_rdonly_cast" or
                    readonly[0].get("kfunc_call_count") != 2 * readonly[0]["lowered_instance_count"] or
                    readonly[0].get("initial_cast") !=
                    "bpf-rdonly-cast-btf" or
                    readonly[0].get("progress_cast") !=
                    "bpf-rdonly-cast-btf" or
                    any(not isinstance(record, dict) or
                    record.get("emitted_access_offset") != 0 or
                    record.get("relation_kind") !=
                    "null-terminated-pointer-chain" or
                    record.get("chain_bound") !=
                    "successor-cache-and-upstream-jump-sequence-budget" or
                    record.get("chain_bound_transform") !=
                    "llvm-loop-carried-ssa" or
                    not isinstance(record.get(
                        "maximum_chain_iterations"), int) or
                    record["maximum_chain_iterations"] <= 0 or
                    not isinstance(record.get("object_btf_id"), int) or
                    record["object_btf_id"] <= 0
                    for record in records) or
                    any(
                        not isinstance(record.get("progress_callers"), list)
                        or not record["progress_callers"]
                        or record["progress_callers"]
                        != sorted(set(record["progress_callers"]))
                        or not isinstance(
                            record.get("terminating_condition_function"), str)
                        or record.get("terminating_condition_argument")
                        != "progress-result"
                        or record.get("terminating_condition_transform")
                        != "llvm-always-inline"
                        or record.get("terminating_condition_progress_edge_count")
                        != len(record["progress_callers"])
                        or not isinstance(
                            record.get("terminating_condition_call_count"), int)
                        for record in records) or
                    any(
                        record.get("progress_function_transform")
                        != "llvm-callsite-always-inline"
                        or record.get("lowered_instance_count")
                        != (1 if record.get("progress_function_call_count") == 1 else 2)
                        or record.get("progress_inline_caller")
                        not in record["progress_callers"]
                        or not isinstance(record.get("progress_function_call_count"), int)
                        or record["progress_function_call_count"] <= 0
                        for record in records) or
                    mutable[0].get("arena_root_binding_count")
                    != 2 * mutable[0]["lowered_instance_count"] or
                    readonly[0].get("arena_root_binding_count") != 0 or
                    len({record["control_flow_identity"] for record in records}) != 1 or
                    len({record["identity"] for record in records}) != 2 or
                    len({record["object_btf_id"] for record in records}) != 2 or
                    len({record["kfunc_btf_id"] for record in records}) != 1 or
                    mutable[0].get("arena_root_symbol") !=
                    "__ebpfos_successor_mutable_arena_root" or
                    mutable[0].get("relocation_symbol") !=
                    mutable[0].get("arena_root_symbol") or
                    not readonly[0].get("relocation_symbol", "").startswith(
                        "__ebpfos_bpf_rdonly_cast_")):
                fail("LLVM pointer provenance sidecar is not admissible")
            if (
                    not isinstance(progress_induction.get("identity"), str) or
                    not progress_induction["identity"] or
                    progress_induction["identity"] in
                    {record["identity"] for record in records} or
                    not isinstance(
                        progress_induction.get("load_instruction_ordinal"), int) or
                    progress_induction["load_instruction_ordinal"] <= 0 or
                    progress_induction.get("function") !=
                    mutable[0].get("function") or
                    progress_induction.get("control_flow_identity") !=
                    mutable[0].get("control_flow_identity") or
                    not isinstance(
                        progress_induction.get("lowered_instance_count"), int) or
                    progress_induction["lowered_instance_count"] <= 0 or
                    progress_induction["lowered_instance_count"] !=
                    mutable[0].get("lowered_instance_count") or
                    progress_induction.get("arena_root_binding_count") !=
                    progress_induction["lowered_instance_count"] or
                    progress_induction.get("mutability") !=
                    "successor-owned-writable-arena" or
                    progress_induction.get("object_type") !=
                    readonly[0].get("object_type") or
                    progress_induction.get("allocator_cache_global") !=
                    readonly[0].get("allocator_cache_global") or
                    progress_induction.get("ownership_proof") !=
                    "source-member-load-with-successor-arena-bound" or
                    progress_induction.get("pointer_control") !=
                    "progress-pointer-source-condition-and-arena-bound" or
                    progress_induction.get("progress_bound") !=
                    "successor-cache-and-upstream-jump-sequence-budget" or
                    progress_induction.get("progress_bound_transform") !=
                    "llvm-loop-carried-ssa" or
                    not isinstance(progress_induction.get(
                        "progress_control_flow_branches"), int) or
                    progress_induction["progress_control_flow_branches"] <= 0 or
                    progress_induction.get("progress_jump_sequence_budget") !=
                    4096 or
                    progress_induction.get("relation_kind") !=
                    "returned-progress-induction" or
                    progress_induction.get("representation") !=
                    "source-loaded-mutable-object" or
                    progress_induction.get("root_comparison") !=
                    "eq-current-object" or
                    progress_induction.get("termination_transform") !=
                    "llvm-visible-source-condition-pointer-and-ssa-arena-bound" or
                    progress_induction.get("fail_closed_on_ambiguity") is not True or
                    not isinstance(
                        progress_induction.get("verifier_object_span"), int) or
                    not 8 <= progress_induction["verifier_object_span"] <= \
                    args.llvm_pointer_provenance_runtime_bytes or
                    progress_induction.get("maximum_progress_iterations") !=
                    min(256, 4096 // progress_induction[
                        "progress_control_flow_branches"]) or
                    progress_induction.get("runtime_virtual_base") !=
                    int(args.llvm_pointer_provenance_runtime_base, 0) or
                    progress_induction.get("runtime_arena_bytes") !=
                    args.llvm_pointer_provenance_runtime_bytes or
                    not isinstance(
                        progress_induction.get("arena_root_symbol"), str) or
                    not progress_induction["arena_root_symbol"] or
                    progress_induction.get("relocation_symbol") !=
                    progress_induction["arena_root_symbol"] or
                    progress_induction["arena_root_symbol"] ==
                    mutable[0].get("arena_root_symbol") or
                    len({record["relocation_symbol"] for record in records} |
                        {progress_induction["relocation_symbol"]}) != 3):
                fail("LLVM returned-pointer induction identity is not admissible")
            expected_chain_iterations = max(
                1, progress_induction["progress_jump_sequence_budget"] //
                (progress_induction["progress_control_flow_branches"] *
                 progress_induction["maximum_progress_iterations"]))
            if any(record.get("maximum_chain_iterations") !=
                   expected_chain_iterations for record in records):
                fail("LLVM pointer-chain iteration bound is not admissible")
            pointer_link = pointer_links[0]
            if (
                    not isinstance(pointer_link.get("identity"), str) or
                    not pointer_link["identity"] or
                    pointer_link["identity"] in
                    ({record["identity"] for record in records} |
                     {progress_induction["identity"]}) or
                    not isinstance(
                        pointer_link.get("load_instruction_ordinal"), int) or
                    not isinstance(
                        pointer_link.get("call_instruction_ordinal"), int) or
                    pointer_link["load_instruction_ordinal"] <= 0 or
                    pointer_link["call_instruction_ordinal"] <=
                    pointer_link["load_instruction_ordinal"] or
                    pointer_link.get("function") != mutable[0].get("function") or
                    pointer_link.get("control_flow_identity") !=
                    mutable[0].get("control_flow_identity") or
                    not isinstance(
                        pointer_link.get("lowered_instance_count"), int) or
                    pointer_link["lowered_instance_count"] <= 0 or
                    pointer_link["lowered_instance_count"] !=
                    mutable[0].get("lowered_instance_count") or
                    pointer_link.get("arena_root_binding_count") !=
                    pointer_link["lowered_instance_count"] or
                    pointer_link.get("mutability") !=
                    "successor-owned-writable-arena" or
                    pointer_link.get("source_object_type") !=
                    progress_induction.get("object_type") or
                    not isinstance(pointer_link.get("object_type"), str) or
                    not pointer_link["object_type"].startswith("struct.") or
                    pointer_link["object_type"] ==
                    pointer_link["source_object_type"] or
                    pointer_link.get("ownership_proof") !=
                    "source-member-load-with-successor-arena-bound" or
                    pointer_link.get("relation_kind") !=
                    "source-mutable-object-link" or
                    pointer_link.get("representation") !=
                    "source-loaded-mutable-object" or
                    pointer_link.get("invalid_pointer_effect") !=
                    "skip-source-effect" or
                    pointer_link.get("write_effect") !=
                    "source-call-preserved-on-valid-object" or
                    pointer_link.get("fail_closed_on_ambiguity") is not True or
                    not isinstance(
                        pointer_link.get("verifier_object_span"), int) or
                    not 8 <= pointer_link["verifier_object_span"] <= \
                    args.llvm_pointer_provenance_runtime_bytes or
                    pointer_link.get("runtime_virtual_base") !=
                    int(args.llvm_pointer_provenance_runtime_base, 0) or
                    pointer_link.get("runtime_arena_bytes") !=
                    args.llvm_pointer_provenance_runtime_bytes or
                    not isinstance(pointer_link.get("arena_root_symbol"), str) or
                    not pointer_link["arena_root_symbol"] or
                    pointer_link.get("relocation_symbol") !=
                    pointer_link["arena_root_symbol"] or
                    pointer_link["arena_root_symbol"] in {
                        mutable[0]["arena_root_symbol"],
                        progress_induction["arena_root_symbol"]} or
                    len({record["relocation_symbol"] for record in records} |
                        {progress_induction["relocation_symbol"],
                         pointer_link["relocation_symbol"]}) != 4):
                fail("LLVM source mutable pointer-link identity is not admissible")
            mutable_propagation = mutable_propagations[0]
            if (
                    not isinstance(mutable_propagation.get("identity"), str) or
                    not mutable_propagation["identity"] or
                    mutable_propagation["identity"] in
                    ({record["identity"] for record in records} |
                     {progress_induction["identity"],
                      pointer_link["identity"]} |
                     {record["identity"]
                      for record in arena_member_pointers}) or
                    not isinstance(mutable_propagation.get(
                        "load_instruction_ordinal"), int) or
                    mutable_propagation["load_instruction_ordinal"] <= 0 or
                    not isinstance(mutable_propagation.get("function"), str) or
                    not mutable_propagation["function"] or
                    mutable_propagation.get("source_object_type") !=
                    progress_induction.get("object_type") or
                    not isinstance(mutable_propagation.get("object_type"), str) or
                    not mutable_propagation["object_type"].startswith("struct.") or
                    mutable_propagation["object_type"] ==
                    mutable_propagation["source_object_type"] or
                    not isinstance(mutable_propagation.get(
                        "consumer_functions"), list) or
                    not mutable_propagation["consumer_functions"] or
                    mutable_propagation["consumer_functions"] !=
                    sorted(set(mutable_propagation["consumer_functions"])) or
                    any(not isinstance(value, str) or not value
                        for value in
                        mutable_propagation["consumer_functions"]) or
                    mutable_propagation.get(
                        "consumer_inline_call_count") != 1 or
                    mutable_propagation.get("consumer_inline_function") not in
                    mutable_propagation["consumer_functions"] or
                    mutable_propagation.get("consumer_inline_transform") !=
                    "llvm-callsite-always-inline" or
                    mutable_propagation.get("call_depth_effect") !=
                    "remove-one-propagation-consumer-frame" or
                    not isinstance(mutable_propagation.get(
                        "loop_progress_functions"), list) or
                    not mutable_propagation["loop_progress_functions"] or
                    mutable_propagation["loop_progress_functions"] !=
                    sorted(set(
                        mutable_propagation["loop_progress_functions"])) or
                    any(not isinstance(value, str) or not value
                        for value in
                        mutable_propagation["loop_progress_functions"]) or
                    mutable_propagation.get("loop_progress_call_count") !=
                    len(mutable_propagation["loop_progress_functions"]) or
                    mutable_propagation.get("loop_progress_transform") !=
                    "llvm-always-inline-state-transition" or
                    not isinstance(mutable_propagation.get(
                        "loop_control_flow_branches"), int) or
                    mutable_propagation["loop_control_flow_branches"] <= 0 or
                    mutable_propagation.get(
                        "retry_jump_sequence_budget") != 4096 or
                    mutable_propagation["loop_control_flow_branches"] >
                    mutable_propagation["retry_jump_sequence_budget"] or
                    mutable_propagation.get("maximum_loop_retries") !=
                    min(256,
                        mutable_propagation["retry_jump_sequence_budget"] //
                        mutable_propagation[
                            "loop_control_flow_branches"]) or
                    mutable_propagation.get("loop_retry_bound") !=
                    "source-state-transition-and-upstream-jump-sequence-budget" or
                    mutable_propagation.get("loop_retry_bound_transform") !=
                    "llvm-loop-carried-ssa" or
                    mutable_propagation.get("loop_retry_exhaustion") !=
                    "return-with-successor-owned-object-retained" or
                    mutable_propagation.get("arena_root_binding_count") != 1 or
                    mutable_propagation.get("mutability") !=
                    "successor-owned-writable-arena" or
                    mutable_propagation.get("ownership_proof") !=
                    "source-member-load-with-successor-arena-bound" or
                    mutable_propagation.get("relation_kind") !=
                    "source-mutable-object-propagation" or
                    mutable_propagation.get("representation") !=
                    "source-loaded-mutable-object" or
                    mutable_propagation.get("invalid_pointer_effect") !=
                    "skip-source-function" or
                    mutable_propagation.get("write_effect") !=
                    "source-function-preserved-on-valid-object" or
                    mutable_propagation.get("fail_closed_on_ambiguity") is not
                    True or
                    not isinstance(mutable_propagation.get(
                        "verifier_object_span"), int) or
                    not 8 <= mutable_propagation["verifier_object_span"] <= \
                    args.llvm_pointer_provenance_runtime_bytes or
                    mutable_propagation.get("runtime_virtual_base") !=
                    int(args.llvm_pointer_provenance_runtime_base, 0) or
                    mutable_propagation.get("runtime_arena_bytes") !=
                    args.llvm_pointer_provenance_runtime_bytes or
                    not isinstance(mutable_propagation.get(
                        "arena_root_symbol"), str) or
                    not mutable_propagation["arena_root_symbol"] or
                    mutable_propagation.get("relocation_symbol") !=
                    mutable_propagation["arena_root_symbol"] or
                    mutable_propagation["arena_root_symbol"] in {
                        mutable[0]["arena_root_symbol"],
                        progress_induction["arena_root_symbol"],
                        pointer_link["arena_root_symbol"]} |
                        {record["arena_root_symbol"]
                         for record in arena_member_pointers} or
                    len({record["relocation_symbol"] for record in records} |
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
                fail("LLVM mutable object propagation is not admissible")
            arena_member_lineage = {}
            for record in arena_member_pointers:
                if record["member_pointer_depth"] == 1:
                    if (record["source_relation_identity"] !=
                            mutable_propagation["identity"] or
                        record["source_object_type"] !=
                            mutable_propagation["object_type"] or
                        record["source_functions"][0] not in
                            mutable_propagation["consumer_functions"]):
                        fail("LLVM arena member-pointer root lineage is invalid")
                else:
                    parent = arena_member_lineage.get(
                        record["source_relation_identity"])
                    if (not isinstance(parent, dict) or
                            record["member_pointer_depth"] !=
                            parent["member_pointer_depth"] + 1 or
                            record["source_object_type"] !=
                            parent["object_type"] or
                            record["function"] != parent["function"] or
                            record["source_functions"] !=
                            parent["source_functions"] or
                            record["source_parameter_index"] !=
                            parent["source_parameter_index"] or
                            record["failure_effect"] !=
                            parent["failure_effect"]):
                        fail("LLVM arena member-pointer parent lineage is invalid")
                arena_member_lineage[record["identity"]] = record
            if len(arena_member_lineage) != len(arena_member_pointers):
                fail("LLVM arena member-pointer lineage is ambiguous")
            provenance_kfuncs = {}
            for record in [*readonly, *read_only_pointer_returns]:
                provenance_kfuncs.setdefault(
                    record["relocation_symbol"], []).append(record)
            for record in numeric_iterator_kfuncs:
                normalized = dict(record)
                normalized["object_btf_id"] = 0
                normalized["source_call_count"] = record["kfunc_call_count"]
                provenance_kfuncs.setdefault(
                    record["relocation_symbol"], []).append(normalized)
            provenance_roots = {
                record["arena_root_symbol"]: record for record in mutable}
            provenance_roots[progress_induction["arena_root_symbol"]] = \
                progress_induction
            provenance_roots[pointer_link["arena_root_symbol"]] = pointer_link
            provenance_roots[mutable_propagation["arena_root_symbol"]] = \
                mutable_propagation
            for record in arena_pointer_identities:
                provenance_roots[record["arena_root_symbol"]] = record
            for record in arena_member_pointers:
                provenance_roots[record["arena_root_symbol"]] = record
            try:
                percpu_pointer_roots.validate(provenance_payload.get("percpu_pointer_roots", []))
            except ValueError as error:
                fail(str(error))
            for record in (provenance_payload.get("runtime_object_roots", []) +
                           provenance_payload.get("percpu_pointer_roots", [])):
                symbol = record["arena_root_symbol"]
                if symbol in provenance_roots:
                    fail("LLVM runtime object root identity is duplicated")
                provenance_roots[symbol] = record
        if published:
            provenance_payload["published_object_roots"] = published
            provenance_sidecar.write_bytes(source_component.canonical(provenance_payload))
            for record in published:
                if record["arena_root_symbol"] in provenance_roots:
                    fail("published boot root identity is duplicated")
                provenance_roots[record["arena_root_symbol"]] = record
            for record in published_roots.cast_records(published):
                provenance_kfuncs[record["relocation_symbol"]] = [record]
        with linked_ir.open("a", encoding="utf-8") as handle:
            handle.write(NUMERIC_ITERATOR_HELPER_IR)
        inlined_ir = linked_ir.with_suffix(".inlined.ll")
        # Materialize the identity-bound and mixed-pointer-context inlining
        # selected by the provenance pass. Each clone remains checked using
        # the pointer kind supplied by its actual caller.
        run(
            [str(opt), "--passes=always-inline,verify", "-S", str(linked_ir),
             "-o", str(inlined_ir)],
            stage, "successor resolved LLVM inlining")
        inlined_ir.replace(linked_ir)
        bpf = stage / "successor.resolved.bpf.o"
        reused_manifest_sha = None
        if reuse_dir is not None:
            reuse_manifest_path = \
                reuse_dir / "successor-load-image.manifest.json"
            reuse_manifest = target_source_closure.load_canonical(
                reuse_manifest_path)
            reuse_inputs = reuse_manifest.get("inputs", {})
            validate_reused_bpf_compiler(reuse_inputs, clang_bpf, args.bpf_cpu)
            reuse_artifacts = reuse_manifest.get("artifacts", {})
            reuse_ir = reuse_artifacts.get("successor.resolved.ll", {})
            reuse_bpf = reuse_artifacts.get("successor.resolved.bpf.o", {})
            reuse_bpf_path = reuse_dir / "successor.resolved.bpf.o"
            if (reuse_manifest.get("artifact_kind") !=
                    "ebpfos-target-successor-load-image" or
                    reuse_inputs.get("component_graph_manifest_sha256") !=
                    graph_manifest_sha or
                    reuse_inputs.get("canonical_provider_manifest_sha256") !=
                    source_component.sha256_file(
                        providers_dir /
                        "canonical-provider-closure.manifest.json") or
                    reuse_inputs.get("koperation_closure_manifest_sha256") !=
                    source_component.sha256_file(
                        koperation_dir / "closure.manifest.json") or
                    reuse_inputs.get("successor_stack_arena_bytes") !=
                    args.successor_stack_arena_bytes or
                    reuse_ir.get("sha256") !=
                    source_component.sha256_file(linked_ir) or
                    reuse_bpf.get("file") != reuse_bpf_path.name or
                    reuse_bpf.get("bytes") != reuse_bpf_path.stat().st_size or
                    reuse_bpf.get("sha256") !=
                    source_component.sha256_file(reuse_bpf_path)):
                fail("reused resolved BPF object is not bound to identical LLVM input")
            shutil.copyfile(reuse_bpf_path, bpf)
            reused_manifest_sha = source_component.sha256_file(
                reuse_manifest_path)
        else:
            compile_bpf_image(clang_bpf, linked_ir, bpf,
                              args.successor_stack_arena_bytes, opt, args.bpf_cpu)
        parsed = elf_audit.parse_elf(bpf, allow_duplicate_section_names=True)
        undefined = sorted({value["name"] for value in parsed["symbols"]
                            if value["section_index"] == whole_image.SHN_UNDEF and
                            value["name"]})
        try:
            lowered_atomic_providers = atomic_source_lowering.fully_lowered_providers(
                linked_ir.read_text(encoding="utf-8"), graph_providers)
        except ValueError as error:
            fail(str(error))
        for symbol in lowered_atomic_providers:
            remaining.pop(symbol, None)
        expected_undefined = (set(remaining) | set(provenance_kfuncs) |
                              set(provenance_roots))
        if set(undefined) != expected_undefined:
            fail("resolved successor undefined-provider closure differs: missing=" +
                 ",".join(sorted(expected_undefined - set(undefined))[:10]) +
                 " extra=" +
                 ",".join(sorted(set(undefined) - expected_undefined)[:10]))
        defined_functions = {
            value["name"] for value in parsed["symbols"]
            if value["type"] == whole_image.STT_FUNC and value["name"] and
            value["section_index"] != whole_image.SHN_UNDEF
        }
        if not set(canonical).issubset(defined_functions):
            fail("resolved successor lacks canonical provider functions")
        load_records, arena_summaries = pack_arenas(parsed, stage)
        canonical_code = (stage / "successor-code.bin").read_bytes()
        if len(canonical_code) % 8 or any(
                canonical_code[offset] == 0xbf and
                (canonical_code[offset + 2:offset + 4] != b"\0\0" or
                 canonical_code[offset + 4:offset + 8] != b"\0\0\0\0")
                for offset in range(0, len(canonical_code), 8)):
            fail("canonical BPF contains a MOV64_REG reserved-field marker")
        load_by_index = {value["section_index"]: value for value in load_records}
        symbols, symbols_by_index = load_symbols(parsed, load_by_index)
        for record in runtime_pointer_loads:
            matches = [value for value in symbols
                       if value.get("name") == record["symbol"] and
                       value.get("symbol_type") == whole_image.STT_FUNC and
                       value.get("arena") == "successor-code"]
            if len(matches) != 1:
                fail("generated runtime pointer load lacks one code identity")
            record["provider_id"] = matches[0]["id"]
        relocations = load_relocations(
            parsed, load_by_index, symbols_by_index, remaining,
            provenance_kfuncs, provenance_roots)
        root_relocations = [
            value for value in relocations
            if value.get("provenance") ==
            "llvm-mutable-arena-root-provenance"]
        if (len({(value["target_section_id"],
                 value["target_arena_offset"])
                for value in root_relocations}) !=
                len(root_relocations)):
            fail("LLVM mutable arena root relocation closure is incomplete")
        accounted_root_relocations = 0
        for root in provenance_roots.values():
            matches = [
                value for value in root_relocations
                if value.get("provider_id") == root["identity"] and
                value.get("symbol") == root["arena_root_symbol"]]
            expected = root.get("arena_root_binding_count")
            closure = root.get("lowering_count_policy") == \
                "canonical-bpf-relocation-closure"
            if ((isinstance(expected, int) and len(matches) != expected) or
                    (expected is None and
                     (not closure or not matches)) or
                    any(value.get("relocation") != "R_BPF_64_64" or
                        value.get("donor_resource") is not False or
                        value.get("native_fallback") != 0
                        for value in matches)):
                fail("LLVM mutable arena root identity is incomplete")
            accounted_root_relocations += len(matches)
        if accounted_root_relocations != len(root_relocations):
            fail("LLVM mutable arena root relocation closure is incomplete")
        kfunc_relocations = [
            value for value in relocations
            if value.get("provenance") == "llvm-btf-kfunc-provenance"]
        if (not kfunc_relocations or
                any(value.get("relocation") != "R_BPF_64_32" or
                    value.get("native_fallback") != 0
                    for value in kfunc_relocations)):
            fail("LLVM BTF kfunc relocation identity is incomplete")
        for values in provenance_kfuncs.values():
            for record in values:
                matches = [
                    value for value in kfunc_relocations
                    if value.get("provider_id") == record["identity"] and
                    value.get("symbol") == record["relocation_symbol"]]
                validate_kfunc_relocation_count(
                    record, len(matches), numeric_iterator_lowerings)
        koperation_object_copy = stage / "successor.koperations.x86_64.o"
        shutil.copyfile(koperation_object, koperation_object_copy)
        koperation_parsed = parse_x86_object(koperation_object_copy)
        koperation_load_records, koperation_arena_summaries = \
            pack_koperation_arenas(koperation_parsed, stage)
        koperation_load_by_index = {
            value["section_index"]: value for value in koperation_load_records}
        koperation_load_symbols, koperation_symbols_by_index = load_symbols(
            koperation_parsed, koperation_load_by_index)
        koperation_defined = {
            value["name"] for value in koperation_load_symbols
            if value["symbol_type"] == whole_image.STT_FUNC and value["name"]}
        if not koperation_symbols.issubset(koperation_defined):
            fail("KOperation load image lacks generated provider functions")
        koperation_relocations = load_koperation_relocations(
            koperation_parsed, koperation_load_by_index,
            koperation_symbols_by_index, symbol_name_index(symbols),
            graph_provider_by_symbol, closure_providers)
        assembly_load_records, assembly_arena_summaries = pack_assembly_arenas(
            assembly_parsed, stage)
        assembly_load_by_index = {
            value["section_index"]: value for value in assembly_load_records}
        assembly_load_symbols, assembly_symbols_by_index = load_symbols(
            assembly_parsed, assembly_load_by_index)
        assembly_defined = {value["name"] for value in assembly_load_symbols
                            if value["name"]}
        required_assembly = {
            value["symbol"] for value in graph_providers
            if value["provider_kind"] in {
                "generated-assembly-semantic-component",
                "successor-owned-assembly-state",
            }}
        if not required_assembly.issubset(assembly_defined):
            fail("assembly load image lacks classified code/state providers")
        assembly_relocations = load_koperation_relocations(
            assembly_parsed, assembly_load_by_index, assembly_symbols_by_index,
            symbol_name_index(symbols), graph_provider_by_symbol,
            closure_providers)
        static_bindings = []
        for assembly_record, assembly_input in assembly_inputs:
            static_bindings.extend(static_call_bindings(
                parse_x86_object(assembly_record["metadata_object"])))
        static_templates = {
            value["name"] for value in assembly_load_symbols
            if value.get("section") == ".static_call.text" and
            value.get("symbol_type") == whole_image.STT_FUNC and
            value.get("name")
        }
        static_bindings = [
            binding for binding in static_bindings
            if binding["trampoline_symbol"] in static_templates
        ]
        unique_static_bindings = {}
        for binding in static_bindings:
            previous = unique_static_bindings.setdefault(binding["id"], binding)
            if previous != binding:
                fail("static-call binding identity is ambiguous")
        static_bindings = sorted(unique_static_bindings.values(),
                                 key=lambda value: value["id"])
        runtime_layout, runtime_layout_summary = runtime_section_layout(
            (("canonical-bpf", load_records),
             ("verified-koperation", koperation_load_records),
             ("semantic-assembly", assembly_load_records)),
            args.successor_stack_arena_bytes, stage)
        linker_providers = [
            remaining[name] for name in sorted(remaining)
            if remaining[name]["provider_kind"] in {
                "generated-kbuild-symbol-alias",
                "generated-successor-linker-symbol",
            }]
        linker_instances = linker_provider_instances(
            linker_providers, runtime_layout,
            (symbols, koperation_load_symbols, assembly_load_symbols))
        (stage / "load-sections.ndjson").write_bytes(
            b"".join(source_component.canonical(value) for value in load_records))
        (stage / "load-symbols.ndjson").write_bytes(
            b"".join(source_component.canonical(value) for value in symbols))
        (stage / "load-relocations.ndjson").write_bytes(
            b"".join(source_component.canonical(value) for value in relocations))
        (stage / "koperation-load-sections.ndjson").write_bytes(
            b"".join(source_component.canonical(value)
                     for value in koperation_load_records))
        (stage / "koperation-load-symbols.ndjson").write_bytes(
            b"".join(source_component.canonical(value)
                     for value in koperation_load_symbols))
        (stage / "koperation-load-relocations.ndjson").write_bytes(
            b"".join(source_component.canonical(value)
                     for value in koperation_relocations))
        (stage / "assembly-load-sections.ndjson").write_bytes(
            b"".join(source_component.canonical(value)
                     for value in assembly_load_records))
        (stage / "assembly-load-symbols.ndjson").write_bytes(
            b"".join(source_component.canonical(value)
                     for value in assembly_load_symbols))
        (stage / "assembly-load-relocations.ndjson").write_bytes(
            b"".join(source_component.canonical(value)
                     for value in assembly_relocations))
        (stage / "static-call-bindings.ndjson").write_bytes(
            b"".join(source_component.canonical(value)
                     for value in static_bindings))
        (stage / "assembly-object-inputs.ndjson").write_bytes(
            b"".join(source_component.canonical({
                key: item for key, item in value.items()
                if key != "metadata_object"
            }) for value, _ in assembly_inputs))
        (stage / "runtime-section-layout.ndjson").write_bytes(
            b"".join(source_component.canonical(value)
                     for value in runtime_layout))
        (stage / "linker-provider-instances.ndjson").write_bytes(
            b"".join(source_component.canonical(value)
                     for value in linker_instances))
        remaining_records = [
            remaining[name] for name in sorted(remaining)
            if remaining[name]["provider_kind"] not in {
                "verified-koperation-leaf",
                "generated-assembly-semantic-component",
                "successor-owned-assembly-state",
                "generated-kbuild-symbol-alias",
                "generated-successor-linker-symbol",
            }]
        (stage / "remaining-providers.ndjson").write_bytes(
            b"".join(source_component.canonical(value)
                     for value in remaining_records))
        artifacts = {}
        artifact_names = [
            "successor.resolved.ll", "successor.resolved.bpf.o",
            "successor.koperations.x86_64.o",
            "successor.assembly.x86_64.o",
            "load-sections.ndjson", "load-symbols.ndjson",
            "load-relocations.ndjson", "remaining-providers.ndjson",
            *(name + ".bin" for name in ARENAS),
            "koperation-load-sections.ndjson",
            "koperation-load-symbols.ndjson",
            "koperation-load-relocations.ndjson",
            *(name + ".bin" for name in KOPERATION_ARENAS),
            "assembly-load-sections.ndjson", "assembly-load-symbols.ndjson",
            "assembly-load-relocations.ndjson", "static-call-bindings.ndjson",
            "assembly-object-inputs.ndjson",
            *(name + ".bin" for name in ASSEMBLY_ARENAS),
            "runtime-section-layout.ndjson",
            "linker-provider-instances.ndjson", "successor-init-stack.bin",
            *(["llvm-pointer-provenance.json"]
              if provenance_sidecar is not None else []),
        ]
        for name in artifact_names:
            path = stage / name
            artifacts[name] = {"file": name, "bytes": path.stat().st_size,
                               "sha256": source_component.sha256_file(path)}
        for name, count in (("load-sections.ndjson", len(load_records)),
                            ("load-symbols.ndjson", len(symbols)),
                            ("load-relocations.ndjson", len(relocations)),
                            ("remaining-providers.ndjson", len(remaining_records)),
                            ("koperation-load-sections.ndjson",
                             len(koperation_load_records)),
                            ("koperation-load-symbols.ndjson",
                             len(koperation_load_symbols)),
                            ("koperation-load-relocations.ndjson",
                             len(koperation_relocations)),
                            ("assembly-load-sections.ndjson",
                             len(assembly_load_records)),
                            ("assembly-load-symbols.ndjson",
                             len(assembly_load_symbols)),
                            ("assembly-load-relocations.ndjson",
                             len(assembly_relocations)),
                            ("static-call-bindings.ndjson", len(static_bindings)),
                            ("assembly-object-inputs.ndjson",
                             len(assembly_inputs)),
                            ("runtime-section-layout.ndjson",
                             len(runtime_layout)),
                            ("linker-provider-instances.ndjson",
                             len(linker_instances))):
            artifacts[name]["records"] = count
        relocation_counts = collections.Counter(
            value["relocation"] for value in relocations)
        provider_counts = collections.Counter(
            value["provider_kind"] for value in remaining_records)
        # Designated roles are checked against the symbols this image
        # actually contains, so a contract naming anything else is
        # refused before it can be recorded as part of the closure.  They are
        # additionally bounded to the components of the authenticated
        # entrypoint program this image publishes: the kernel binds one role
        # list per program, so a designation from another program could never
        # be bound in this epoch even though the image does contain it.
        entrypoint_program_components = entrypoint_program_scope(
            getattr(args, "entrypoint_program", None))
        # A designation is checked against every symbol set this image
        # publishes, not just the main one.  The producer of the contract
        # reads load, assembly and KOperation symbols together, so checking
        # against a narrower set here refuses components the image does
        # contain: on the coherent v1 closure that is 103 of 471 roles, all
        # of them assembly- or KOperation-defined.
        image_component_identities = frozenset(
            value["id"] for value in
            (*symbols, *assembly_load_symbols, *koperation_load_symbols))
        entrypoint_roles = entrypoint_role_contract(
            getattr(args, "entrypoint_role_contract", None),
            image_component_identities,
            graph_manifest_sha, entrypoint_program_components)
        entrypoint_continuation = continuation_edge_contract(
            getattr(args, "continuation_edge_contract", None),
            entrypoint_roles, image_component_identities)
        manifest = {
            "artifact_kind": "ebpfos-target-successor-load-image",
            "format_version": FORMAT_VERSION,
            "inputs": {
                "generator_sha256": source_component.sha256_file(
                    pathlib.Path(__file__).resolve()),
                "elf_audit_sha256": source_component.sha256_file(
                    pathlib.Path(elf_audit.__file__).resolve()),
                "source_component_sha256": source_component.sha256_file(
                    pathlib.Path(source_component.__file__).resolve()),
                "target_component_graph_sha256": source_component.sha256_file(
                    pathlib.Path(target_component_graph.__file__).resolve()),
                "target_component_providers_sha256": source_component.sha256_file(
                    pathlib.Path(target_component_providers.__file__).resolve()),
                "target_source_closure_sha256": source_component.sha256_file(
                    pathlib.Path(target_source_closure.__file__).resolve()),
                "component_graph_manifest_sha256": graph_manifest_sha,
                "entrypoint_role_contract": entrypoint_roles,
                "continuation_edge_contract": entrypoint_continuation,
                "canonical_provider_manifest_sha256": source_component.sha256_file(
                    providers_dir / "canonical-provider-closure.manifest.json"),
                "koperation_closure_manifest_sha256": source_component.sha256_file(
                    koperation_dir / "closure.manifest.json"),
                "koperation_object_sha256": source_component.sha256_file(
                    koperation_object),
                "semantic_assembly_linker_sha256": source_component.sha256_file(
                    ld_x86),
                "semantic_assembly_object_sha256": source_component.sha256_file(
                    assembly_object),
                "llvm_link_sha256": source_component.sha256_file(llvm_link),
                "opt_sha256": source_component.sha256_file(opt),
                "clang_sha256": source_component.sha256_file(clang),
                "clang_bpf_sha256": source_component.sha256_file(clang_bpf),
                "bpf_cpu": args.bpf_cpu,
                "bpftool_sha256": source_component.sha256_file(bpftool),
                "llvm_pointer_provenance_pass_sha256": (
                    source_component.sha256_file(provenance_pass)
                    if provenance_pass is not None else None),
                "llvm_pointer_provenance_vmlinux_sha256": (
                    source_component.sha256_file(provenance_vmlinux)
                    if provenance_pass is not None else None),
                "llvm_pointer_provenance_runtime_base": (
                    args.llvm_pointer_provenance_runtime_base
                    if provenance_pass is not None else None),
                "llvm_pointer_provenance_runtime_bytes": (
                    args.llvm_pointer_provenance_runtime_bytes
                    if provenance_pass is not None else None),
                "linux_task_context_source_sha256":
                    source_component.sha256_file(task_context_source),
                "linux_task_context_llvm_sha256":
                    source_component.sha256_file(task_context_ir),
                "linux_task_context_kbuild_sha256": source_component.sha256_file(
                    kernel_out / "init/.init_task.o.cmd"),
                "linux_console_adapter_sha256":
                    source_component.sha256_file(adapter_source),
                "successor_stack_arena_bytes": args.successor_stack_arena_bytes,
                "reused_resolved_load_image_manifest_sha256":
                    reused_manifest_sha,
            },
            "counts": {
                "canonical_provider_functions": len(canonical),
                "instantiated_koperation_providers": len(koperation_symbols),
                "instantiated_assembly_providers": len(required_assembly),
                "instantiated_linker_providers": len(linker_instances),
                "semantic_assembly_input_objects": len(assembly_inputs),
                "remaining_providers": len(remaining_records),
                "remaining_provider_kinds": dict(sorted(provider_counts.items())),
                "load_sections": len(load_records), "load_symbols": len(symbols),
                "load_relocations": len(relocations),
                "load_relocation_kinds": dict(sorted(relocation_counts.items())),
                "koperation_load_sections": len(koperation_load_records),
                "koperation_load_symbols": len(koperation_load_symbols),
                "koperation_load_relocations": len(koperation_relocations),
                "assembly_load_sections": len(assembly_load_records),
                "assembly_load_symbols": len(assembly_load_symbols),
                "assembly_load_relocations": len(assembly_relocations),
                "static_call_bindings": len(static_bindings),
                "runtime_layout_sections": len(runtime_layout),
                "direct_runtime_pointer_loads": sum(
                    value["loads"] for value in runtime_pointer_loads),
                "externalized_variadic_call_frames":
                    externalized_variadic_frames,
                "unknown": 0, "native_fallback": 0,
            },
            "generated_runtime_pointer_loads": runtime_pointer_loads,
            "arenas": {**arena_summaries, **koperation_arena_summaries,
                       **assembly_arena_summaries},
            "runtime_layout": runtime_layout_summary,
            "artifacts": artifacts,
            "llvm_link_complete": True,
            "llvm_verification_complete": True,
            "bpf_codegen_complete": True,
            "llvm_fully_lowered_atomic_providers": sorted(lowered_atomic_providers),
            "bpf_codegen_reused_identical_llvm_input":
                reused_manifest_sha is not None,
            "load_image_pack_complete": True,
            "symbol_identity_complete": True,
            "relocation_plan_complete": True,
            "koperation_instantiation_complete": True,
            "koperation_symbol_identity_complete": True,
            "koperation_relocation_plan_complete": True,
            "assembly_instantiation_complete": True,
            "assembly_symbol_identity_complete": True,
            "assembly_relocation_plan_complete": True,
            "runtime_section_layout_complete": True,
            "linker_provider_instantiation_complete": True,
            "loader_ready": False,
            "publication_ready": False,
            "execution_ready": False,
            "boundary": {
                "remaining_provider_instantiation": "complete",
                "linker_application": "loader-selected base and relocation application required",
                "koperation_portals": "generated cross-ISA portals and relocation application required",
                "relocation_application": "successor-owned loader required",
                "verification": "successor verifier required",
                "root_publication": "generated root table required",
                "native_fallback": "forbidden",
            },
        }
        # The contract is written as its own artifact so the runtime
        # consumes the handles and contract digests this image
        # derived, rather than a descriptor restating them.  A
        # restatement could differ, and the difference would only
        # surface at dispatch; reading the image's own bytes removes
        # that second source of truth entirely.  It is written inside
        # the staging directory, so a later failure discards it with
        # the rest of the image instead of leaving a contract behind
        # for an image that was never published.
        if entrypoint_continuation is not None:
            contract_bytes = source_component.canonical({
                "artifact_kind": "ebpfos-entrypoint-continuation-contract",
                "format_version": FORMAT_VERSION,
                "component_graph_manifest_sha256": graph_manifest_sha,
                "roles": entrypoint_roles,
                "edges": entrypoint_continuation["edges"],
                "unreached_roles":
                    entrypoint_continuation["unreached_roles"],
                "contract_digest":
                    entrypoint_continuation["contract_digest"],
            })
            (stage / "entrypoint-continuation-contract.json"
             ).write_bytes(contract_bytes)
            manifest["inputs"]["entrypoint_continuation_contract_sha256"] = \
                source_component.sha256_bytes(contract_bytes)
        (stage / "successor-load-image.manifest.json").write_bytes(
            source_component.canonical(manifest))
        stage.rename(output)
        return manifest
    except BaseException:
        shutil.rmtree(stage, ignore_errors=True)
        raise


def parse_args(argv: Sequence[str]) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--component-graph", required=True)
    parser.add_argument("--canonical-providers", required=True)
    parser.add_argument("--koperation-closure", required=True)
    parser.add_argument("--kernel-out", required=True)
    parser.add_argument("--output", required=True)
    parser.add_argument("--reuse-resolved-load-image")
    parser.add_argument("--llvm-link", default="/usr/bin/llvm-link-18")
    parser.add_argument("--opt", default="/usr/bin/opt-18")
    parser.add_argument("--clang", default="/usr/bin/clang")
    parser.add_argument("--bpf-cpu", choices=("generic", "v1", "v2", "v3", "v4"),
                        default="v3", help="canonical BPF ISA target (v3 enables fetch atomics)")
    parser.add_argument("--clang-bpf", help="BPF backend; defaults to --clang")
    parser.add_argument("--ld-x86", default="/usr/bin/ld")
    parser.add_argument("--bpftool", default=str(REPOSITORY_BPFTOOL))
    parser.add_argument("--llvm-pointer-provenance-pass")
    parser.add_argument("--llvm-published-root-runtime")
    parser.add_argument("--llvm-pointer-provenance-vmlinux")
    parser.add_argument("--llvm-pointer-provenance-runtime-base")
    parser.add_argument("--llvm-pointer-provenance-runtime-bytes", type=int)
    parser.add_argument("--entrypoint-role-contract")
    parser.add_argument("--entrypoint-program")
    parser.add_argument("--continuation-edge-contract")
    parser.add_argument("--successor-stack-arena-bytes", type=int, required=True)
    return parser.parse_args(argv)


# Mirrors EBPFOS_PACKAGE_MAX_ENTRIES in cmd/ebpfos-package.h: one published
# role occupies one package entry.
PACKAGE_MAX_ROLE_ENTRIES = 16

ENTRYPOINT_ROLE_REQUIRED = {"component_identity", "method_id", "role_type"}


def entrypoint_role_contract_digest(component_identity: str, role_type: int,
                                    method_id: int, closure_sha: str) -> str:
    """Name a role binding for exactly this closure.

    The digest covers the closure it was declared against, so a role contract
    carried over from another load image names a different value and every
    later stage that compares it refuses.  That is what makes a stale or
    cross-image role detectable without any stage having to re-derive the
    closure it came from.
    """
    return source_component.stable_id(
        "ebpfos-entrypoint-role-contract-v1", closure_sha, component_identity,
        role_type, method_id)


def entrypoint_program_scope(path: str | None) -> frozenset[str] | None:
    """Read the components one authenticated entrypoint program contains.

    An independently verified component verifier unit is what makes a
    continuation program closed: it is one entrypoint plus the exact component
    closure the pinned verifier admitted for it.  Its `component_identities`
    and `component_layout` are the authenticated evidence for which components
    that program may publish as roles, so a role set is bounded by a property
    of the program rather than by a count chosen here.

    The two records are required to agree: a unit whose identity list and
    layout name different components does not describe one program, and
    accepting either half would let a designation name a component the
    verified closure never contained.
    """
    if not path:
        return None
    manifest = json.loads(pathlib.Path(path).read_bytes())
    if manifest.get("artifact_kind") != \
            "ebpfos-independent-component-verifier-unit-v1":
        fail("entrypoint program manifest is not an authenticated unit")
    identities = manifest.get("component_identities")
    layout = manifest.get("component_layout")
    if (not isinstance(identities, list) or not identities or
            not isinstance(layout, list) or not layout):
        fail("entrypoint program component evidence is absent")
    layout_identities = [record.get("component_identity")
                         for record in layout if isinstance(record, Mapping)]
    if (any(not isinstance(value, str) or not value.startswith("sha256:") or
            len(value) != 71 for value in identities) or
            len(layout_identities) != len(layout) or
            any(not isinstance(value, str) for value in layout_identities)):
        fail("entrypoint program component evidence is malformed")
    if (len(set(identities)) != len(identities) or
            len(set(layout_identities)) != len(layout_identities) or
            set(identities) != set(layout_identities)):
        fail("entrypoint program components disagree with their layout")
    return frozenset(identities)


def entrypoint_role_contract(path: str | None, symbol_identities: frozenset,
                             closure_sha: str,
                             program_scope: frozenset[str] | None = None) \
        -> list[dict[str, Any]] | None:
    """Designate closure components as independently verified entrypoints.

    This stage does not build the role programs; it declares which components
    of *this* closure are allowed to become them and under which handle.  A
    designation naming a component the image does not contain is refused here
    rather than surfacing later as an artifact that cannot be bound to
    anything, and each role's contract digest is derived from the closure so a
    designation cannot be replayed against a different image.

    `program_scope` is the component set of the authenticated entrypoint
    program these roles belong to.  When it is supplied, a designation outside
    that program is refused: the kernel's role list is published per program,
    so a role the program does not contain could never be bound in its epoch.
    The bound is therefore the program's authenticated component set -- an
    identity test against evidence -- rather than a count, and a role contract
    that would exceed the kernel's slot count is refused by the per-program
    construction that produced it rather than truncated here.
    """
    if not path:
        return None
    # One definition of a component id: the runtime already decodes the
    # descriptor's 16-byte identity for the kernel's continuation edges, and a
    # second, differently-strict decoder here could designate a role the
    # manifest could not then name.
    sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
    import target_successor_runtime

    records = json.loads(pathlib.Path(path).read_bytes())
    if not isinstance(records, list) or not records:
        fail("entrypoint role contract designates no component")
    roles: list[dict[str, Any]] = []
    seen_roles: set[int] = set()
    seen_identities: set[str] = set()
    for record in records:
        if not isinstance(record, Mapping) or \
                set(record) != ENTRYPOINT_ROLE_REQUIRED:
            fail("entrypoint role designation is incomplete")
        identity = record["component_identity"]
        role_type = record["role_type"]
        method_id = record["method_id"]
        if (type(role_type) is not int or not 0 < role_type < (1 << 64) or
                type(method_id) is not int or not 0 <= method_id < (1 << 32)):
            fail("entrypoint role handle is out of range")
        target_successor_runtime.continuation_component_id(
            identity, "entrypoint role identity")
        if identity not in symbol_identities:
            fail("entrypoint role names a component outside this load image")
        if program_scope is not None and identity not in program_scope:
            fail("entrypoint role names a component outside this program")
        if identity in seen_identities:
            fail("entrypoint role contract designates one component twice")
        if role_type in seen_roles:
            fail("entrypoint role contract binds one handle twice")
        seen_identities.add(identity)
        seen_roles.add(role_type)
        roles.append({
            "component_identity": identity,
            "role_type": role_type,
            "method_id": method_id,
            "contract_digest": entrypoint_role_contract_digest(
                identity, role_type, method_id, closure_sha),
        })
    # The kernel publishes one role list per epoch, and that list is bounded by
    # the ABI's slot count. A contract assembled from a whole image can exceed
    # it while every individual program stays well inside, so the overflow is
    # refused here -- where the reason is still the program it was built from
    # -- instead of being truncated to fit.
    #
    # The bound is the package's, not the continuation manifest's: a role is
    # published as one `struct ebpfos_package_entry`, of which a package holds
    # EBPFOS_PACKAGE_MAX_ENTRIES, while the 64-entry limit belongs to the
    # manifest's edges.  Using the edge bound here accepted four times as many
    # roles as any package can carry, so a contract could pass this stage and
    # then be unpublishable with nothing left to say why.
    if len(roles) > PACKAGE_MAX_ROLE_ENTRIES:
        fail("entrypoint role contract exceeds the package role bound")
    return roles


CONTINUATION_EDGE_CONTRACT_REQUIRED = {
    "boundary_digest", "destination_component_identity", "disposition",
    "scalar_limits", "source_component_identity", "transport_kind",
}


def continuation_edge_contract(path: str | None,
                               roles: Sequence[Mapping[str, Any]] | None,
                               symbol_identities: frozenset) \
        -> dict[str, Any] | None:
    """Authenticate the crossings this closure allows into its roles.

    The image cannot know an artifact's content digest -- the role programs do
    not exist yet -- so it authenticates everything that is a property of the
    closure: that both endpoints are components it contains, that the
    destination is a designated role, and that the handle and contract the
    edge claims are the ones this image declared.  The runtime later completes
    each edge with the content of the artifact actually bound.

    Because the contract digest is closure-bound, an edge carried over from
    another image fails that comparison here instead of being serialised into
    a manifest the kernel would refuse with no indication of which stage
    introduced the mismatch.
    """
    if not path:
        return None
    if not roles:
        fail("continuation edges need this image's designated roles")
    sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
    import target_successor_runtime

    records = json.loads(pathlib.Path(path).read_bytes())
    if not isinstance(records, list) or not records:
        fail("continuation edge contract authenticates no crossing")
    if len(records) > target_successor_runtime.CONTINUATION_EDGE_MAX_ENTRIES:
        fail("continuation edge contract exceeds the kernel edge bound")
    by_identity = {role["component_identity"]: role for role in roles}
    edges: list[dict[str, Any]] = []
    seen: set[tuple] = set()
    for record in records:
        if not isinstance(record, Mapping) or \
                set(record) != CONTINUATION_EDGE_CONTRACT_REQUIRED:
            fail("continuation edge contract record is incomplete")
        if record["transport_kind"] != \
                target_successor_runtime.CONTINUATION_TRANSPORT_SCALAR:
            fail("continuation edge transport is not the kernel's scalar "
                 "transport")
        if record["disposition"] not in \
                target_successor_runtime.CONTINUATION_DISPOSITIONS:
            fail("continuation edge disposition is not a kernel disposition")
        source = record["source_component_identity"]
        destination = record["destination_component_identity"]
        target_successor_runtime.continuation_component_id(
            source, "continuation source identity")
        target_successor_runtime.continuation_digest(
            record["boundary_digest"], "continuation boundary digest")
        if source not in symbol_identities:
            fail("continuation edge leaves a component outside this load image")
        role = by_identity.get(destination)
        if role is None:
            fail("continuation edge enters a component this image did not "
                 "designate")
        if source == destination:
            fail("continuation edge crosses from a component to itself")
        limits = record["scalar_limits"]
        if (not isinstance(limits, Sequence) or
                isinstance(limits, (str, bytes)) or
                len(limits) !=
                target_successor_runtime.CONTINUATION_SCALAR_SLOTS or
                any(type(value) is not int or not 0 <= value < (1 << 64)
                    for value in limits)):
            fail("continuation edge scalar limits are not the kernel's slot set")
        key = (source, destination, role["method_id"])
        if key in seen:
            fail("continuation edge contract repeats one crossing")
        seen.add(key)
        edges.append({
            "source_component_identity": source,
            "destination_component_identity": destination,
            "destination_role_type": role["role_type"],
            "destination_method_id": role["method_id"],
            "destination_contract_digest": role["contract_digest"],
            "disposition": record["disposition"],
            "transport_kind": record["transport_kind"],
            "scalar_limits": list(limits),
            "boundary_digest": record["boundary_digest"],
        })
    unreached = sorted(role["component_identity"] for role in roles
                       if role["component_identity"] not in
                       {edge["destination_component_identity"]
                        for edge in edges})
    return {
        "edges": edges,
        # A designated role no crossing enters is recorded, not dropped: the
        # image published it and saying nothing reaches it keeps that visible.
        "unreached_roles": unreached,
        "contract_digest": source_component.stable_id(
            "ebpfos-continuation-edge-contract-v1",
            *(part for edge in edges
              for part in (edge["source_component_identity"],
                           edge["destination_component_identity"],
                           edge["destination_role_type"],
                           edge["destination_method_id"],
                           edge["destination_contract_digest"],
                           edge["disposition"],
                           edge["boundary_digest"]))),
    }


def main(argv: Sequence[str] | None = None) -> int:
    try:
        args = parse_args(sys.argv[1:] if argv is None else argv)
        if (args.successor_stack_arena_bytes < 512 or
                args.successor_stack_arena_bytes > 32768 or
                args.successor_stack_arena_bytes &
                (args.successor_stack_arena_bytes - 1)):
            fail("successor stack arena size is invalid")
        manifest = generate(args)
    except (ImageError, target_component_graph.ComponentGraphError,
            target_component_providers.ProviderError,
            target_koperation_closure.KOperationClosureError,
            target_source_closure.ClosureError,
            source_component.SourceComponentError, elf_audit.ElfAuditError,
            whole_image.WholeImageError,
            OSError, UnicodeError, json.JSONDecodeError) as error:
        print(f"target-successor-image: {error}", file=sys.stderr)
        return 2
    counts = manifest["counts"]
    print("TARGET_SUCCESSOR_IMAGE_PASS canonical=%d remaining=%d sections=%d "
          "symbols=%d relocations=%d unknown=0 native_fallback=0 "
          "loader_ready=0 publication_ready=0 execution_ready=0" % (
              counts["canonical_provider_functions"],
              counts["remaining_providers"], counts["load_sections"],
              counts["load_symbols"], counts["load_relocations"]))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
