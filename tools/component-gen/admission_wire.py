#!/usr/bin/env python3
"""Fixed Step-3 admission wire records and canonical ARRAY images.

This module deliberately has no signing or private-key support.  It produces
the exact byte strings an external signer covers and the exact map bytes a
loader must install before freezing a map.
"""

from __future__ import annotations

import hashlib
import os
import pathlib
import struct
from typing import Any, Mapping, Sequence


POLICY_RECORD_SIZE = 256
RESOURCE_DESC_SIZE = 96
COMPONENT_DESC_SIZE = 1024
STATE_ADAPTER_ROLE_SIZE = 96
STATE_ADAPTER_PROGRAM_SIZE = 56
STATE_ADAPTER_RECORD_SIZE = 640
MAX_RESOURCES = 1
MAX_SIGNATURE_SIZE = 16384

POLICY_MAGIC = b"EBPFPOL1"
COMPONENT_MAGIC = b"EBPFDES1"
STATE_ADAPTER_MAGIC = b"EBPFADP1"
FORMAT_VERSION = 1

POLICY_SIGNING_DOMAIN = b"eBPFOS-policy-v1\0"
ADMISSION_SIGNING_DOMAIN = b"eBPFOS-admission-v1\0"
CONTENT_DIGEST_DOMAIN = b"eBPFOS-content-v1\0"
NATIVE_FILE_DIGEST_DOMAIN = b"eBPFOS-native-file-v1\0"
STATE_ADAPTER_SIGNING_DOMAIN = b"eBPFOS-state-adapter-v1\0"
STATE_ADAPTER_CONTENT_DOMAIN = b"eBPFOS-state-adapter-content-v1\0"
STATE_ADAPTER_PROGRAM_DOMAIN = b"eBPFOS-adapter-program-v1\0"
STATE_ADAPTER_ROLE_DOMAIN = b"eBPFOS-adapter-target-role-v1\0"

POLICY_FLAG_ALLOW_NATIVE_BOOTSTRAP = 1 << 0
POLICY_FLAG_TEST_ONLY = 1 << 1
DESCRIPTOR_FLAG_TEST_ONLY = 1 << 0
STATE_ADAPTER_FLAG_TEST_ONLY = 1 << 0

DOMAIN_FILE = 1
DOMAIN_COMPONENT = 3
CODE_FORMAT_BPF_ELF = 1
VERIFIER_PROFILE_FILE_PROVIDER = 1
VERIFIER_PROFILE_COMPONENT_CALL = 3
RESOURCE_KIND_ARRAY_MAP = 1
STATE_ADAPTER_KIND_BOUNDED_COPY = 1
STATE_ADAPTER_ROLE_READER = 1
STATE_ADAPTER_ROLE_WRITER = 2
STATE_ADAPTER_PROGRAM_BOUNDED_COPY_V1 = 1
STATE_ADAPTER_OP_COPY_INPUT = 1
STATE_ADAPTER_REFINES_VISIBLE_BYTES = 1
STATE_ADAPTER_ALPHA_VISIBLE_BYTES_V1 = 1

USE_PRODUCTION_V1 = 1
USE_PRODUCTION_V2 = 2
USE_RECOVERY_E2 = 3
USE_RECOVERY_E3_FAULT = 4
USE_RECOVERY_E4 = 5
USE_SPLIT_READER = 6
USE_SPLIT_WRITER = 7
USE_SPLIT_V2_READER = 8
USE_SPLIT_V2_WRITER = 9

BPF_PROG_TYPE_SYSCALL = 31
BPF_F_SLEEPABLE = 1 << 4
EBPFOS_BPF_F_PROVIDER = 1 << 8
EBPFOS_BPF_F_COMPONENT = 1 << 10
FILE_PROVIDER_SEMANTIC_FLAGS = BPF_F_SLEEPABLE | EBPFOS_BPF_F_PROVIDER
COMPONENT_CALL_SEMANTIC_FLAGS = BPF_F_SLEEPABLE | EBPFOS_BPF_F_COMPONENT

RESOURCE_FLAG_FROZEN_BEFORE_LOAD = 1 << 0
RESOURCE_FLAG_EXCLUSIVE_PROGRAM_OWNER = 1 << 1
RESOURCE_FLAG_INITIAL_HASH_REQUIRED = 1 << 2


POLICY_OFFSETS = {
    "magic": 0,
    "format_version": 8,
    "header_size": 10,
    "total_size": 12,
    "flags": 16,
    "domain_mask": 20,
    "realm_id": 24,
    "generation": 40,
    "previous_record_digest": 48,
    "host_policy_sha256": 80,
    "verifier_profile_mask": 112,
    "capability_ceiling": 120,
    "effect_ceiling": 128,
    "max_static_insns": 136,
    "max_verified_insns": 140,
    "max_stack_depth": 144,
    "max_context_size": 148,
    "max_resources": 152,
    "reserved0": 156,
    "max_map_bytes": 160,
    "max_call_bytes": 168,
    "kernel_abi_sha256": 176,
    "native_bootstrap_sha256": 208,
    "reserved": 240,
}

RESOURCE_OFFSETS = {
    "kind": 0,
    "flags": 4,
    "map_type": 8,
    "key_size": 12,
    "value_size": 16,
    "max_entries": 20,
    "map_flags": 24,
    "reserved0": 28,
    "map_extra": 32,
    "logical_bytes": 40,
    "canonical_bytes": 48,
    "reserved": 56,
}

DESCRIPTOR_OFFSETS = {
    "magic": 0,
    "format_version": 8,
    "header_size": 10,
    "total_size": 12,
    "flags": 16,
    "domain": 20,
    "use": 24,
    "code_format": 28,
    "verifier_profile": 32,
    "reserved0": 36,
    "realm_id": 40,
    "policy_generation": 56,
    "policy_record_digest": 64,
    "host_policy_sha256": 96,
    "component_id": 128,
    "component_version": 144,
    "provider_type_id": 152,
    "transition_id": 160,
    "predecessor_policy_generation": 168,
    "predecessor_policy_digest": 176,
    "predecessor_content_digest": 208,
    "contract_sha256": 240,
    "interface_sha256": 272,
    "authority_sha256": 304,
    "abstract_schema_sha256": 336,
    "concrete_schema_sha256": 368,
    "attested_elf_sha256": 400,
    "load_image_sha256": 432,
    "initial_map_sha256": 464,
    "abi_id": 496,
    "abi_version": 504,
    "context_size": 508,
    "runtime_schema_u64": 512,
    "capability_mask": 520,
    "effect_mask": 528,
    "prog_type": 536,
    "semantic_prog_flags": 540,
    "exact_insn_count": 544,
    "max_verified_insns": 548,
    "max_stack_depth": 552,
    "max_ctx_offset": 556,
    "max_tail_calls": 560,
    "resource_count": 564,
    "max_call_bytes": 568,
    "resource": 576,
    "reserved": 672,
}

STATE_ADAPTER_ROLE_OFFSETS = {
    "role": 0,
    "reserved0": 4,
    "provider_type_id": 8,
    "transition_id": 16,
    "runtime_schema_u64": 24,
    "capability_mask": 32,
    "role_digest": 40,
    "reserved": 72,
}

STATE_ADAPTER_PROGRAM_OFFSETS = {
    "format": 0,
    "operation_count": 4,
    "max_input_bytes": 8,
    "max_output_bytes": 16,
    "operation": 24,
    "reserved0": 28,
    "source_offset": 32,
    "target_offset": 40,
    "max_length": 48,
}

STATE_ADAPTER_OFFSETS = {
    "magic": 0,
    "format_version": 8,
    "header_size": 10,
    "total_size": 12,
    "flags": 16,
    "domain": 20,
    "adapter_kind": 24,
    "reserved0": 28,
    "realm_id": 32,
    "policy_generation": 48,
    "policy_record_digest": 56,
    "host_policy_sha256": 88,
    "adapter_id": 120,
    "adapter_version": 136,
    "source_runtime_schema_u64": 144,
    "source_reader_content_digest": 152,
    "source_writer_content_digest": 184,
    "target_runtime_schema_u64": 216,
    "target_reader": 224,
    "target_writer": 320,
    "capability_mask": 416,
    "effect_mask": 424,
    "program": 432,
    "program_sha256": 488,
    "refinement_rule": 520,
    "source_abstraction": 524,
    "target_abstraction": 528,
    "reserved1": 532,
    "reserved": 536,
}


class WireError(ValueError):
    """A fail-closed fixed-record or canonical-image error."""


def _fail(message: str) -> None:
    raise WireError(message)


def _unsigned(value: Any, bits: int, field: str) -> int:
    if isinstance(value, bool) or not isinstance(value, int):
        _fail(f"{field} must be an unsigned {bits}-bit integer")
    if value < 0 or value >= 1 << bits:
        _fail(f"{field} must fit an unsigned {bits}-bit integer")
    return value


def _fixed_bytes(value: Any, size: int, field: str) -> bytes:
    if not isinstance(value, (bytes, bytearray)):
        _fail(f"{field} must be {size} bytes")
    result = bytes(value)
    if len(result) != size:
        _fail(f"{field} must be exactly {size} bytes")
    return result


def digest_bytes(value: str, field: str = "sha256") -> bytes:
    if not isinstance(value, str) or len(value) != 71 or not value.startswith("sha256:"):
        _fail(f"{field} must be a canonical sha256 digest")
    try:
        result = bytes.fromhex(value[7:])
    except ValueError as exc:
        raise WireError(f"{field} must be a canonical sha256 digest") from exc
    if len(result) != 32 or value != "sha256:" + result.hex():
        _fail(f"{field} must be a canonical lowercase sha256 digest")
    return result


def hex_bytes(value: str, size: int, field: str) -> bytes:
    if not isinstance(value, str) or len(value) != size * 2:
        _fail(f"{field} must be exactly {size * 2} lowercase hex digits")
    try:
        result = bytes.fromhex(value)
    except ValueError as exc:
        raise WireError(f"{field} must be lowercase hexadecimal") from exc
    if value != result.hex():
        _fail(f"{field} must be lowercase hexadecimal")
    return result


def sha256(value: bytes) -> str:
    return "sha256:" + hashlib.sha256(value).hexdigest()


def abi_descriptor() -> dict[str, Any]:
    """Return the canonical, hashable definition of the fixed v1 wire ABI."""
    return {
        "format_version": FORMAT_VERSION,
        "sizes": {
            "policy_record": POLICY_RECORD_SIZE,
            "resource_descriptor": RESOURCE_DESC_SIZE,
            "component_descriptor": COMPONENT_DESC_SIZE,
            "state_adapter_role": STATE_ADAPTER_ROLE_SIZE,
            "state_adapter_program": STATE_ADAPTER_PROGRAM_SIZE,
            "state_adapter_record": STATE_ADAPTER_RECORD_SIZE,
            "max_resources": MAX_RESOURCES,
            "max_signature": MAX_SIGNATURE_SIZE,
        },
        "magic_hex": {
            "policy": POLICY_MAGIC.hex(),
            "component": COMPONENT_MAGIC.hex(),
            "state_adapter": STATE_ADAPTER_MAGIC.hex(),
        },
        "domains_hex": {
            "policy_signing": POLICY_SIGNING_DOMAIN.hex(),
            "admission_signing": ADMISSION_SIGNING_DOMAIN.hex(),
            "content_digest": CONTENT_DIGEST_DOMAIN.hex(),
            "native_file_digest": NATIVE_FILE_DIGEST_DOMAIN.hex(),
            "state_adapter_signing": STATE_ADAPTER_SIGNING_DOMAIN.hex(),
            "state_adapter_content": STATE_ADAPTER_CONTENT_DOMAIN.hex(),
            "state_adapter_program": STATE_ADAPTER_PROGRAM_DOMAIN.hex(),
            "state_adapter_role": STATE_ADAPTER_ROLE_DOMAIN.hex(),
        },
        "offsets": {
            "policy": dict(POLICY_OFFSETS),
            "resource": dict(RESOURCE_OFFSETS),
            "component": dict(DESCRIPTOR_OFFSETS),
            "state_adapter_role": dict(STATE_ADAPTER_ROLE_OFFSETS),
            "state_adapter_program": dict(STATE_ADAPTER_PROGRAM_OFFSETS),
            "state_adapter": dict(STATE_ADAPTER_OFFSETS),
        },
        "flags": {
            "policy_allow_native_bootstrap": POLICY_FLAG_ALLOW_NATIVE_BOOTSTRAP,
            "policy_test_only": POLICY_FLAG_TEST_ONLY,
            "component_test_only": DESCRIPTOR_FLAG_TEST_ONLY,
            "state_adapter_test_only": STATE_ADAPTER_FLAG_TEST_ONLY,
            "resource_frozen_before_load": RESOURCE_FLAG_FROZEN_BEFORE_LOAD,
            "resource_exclusive_program_owner": RESOURCE_FLAG_EXCLUSIVE_PROGRAM_OWNER,
            "resource_initial_hash_required": RESOURCE_FLAG_INITIAL_HASH_REQUIRED,
        },
        "enums": {
            "domain_file": DOMAIN_FILE,
            "code_format_bpf_elf": CODE_FORMAT_BPF_ELF,
            "verifier_profile_file_provider": VERIFIER_PROFILE_FILE_PROVIDER,
            "resource_kind_array_map": RESOURCE_KIND_ARRAY_MAP,
            "use_production_v1": USE_PRODUCTION_V1,
            "use_production_v2": USE_PRODUCTION_V2,
            "use_recovery_e2": USE_RECOVERY_E2,
            "use_recovery_e3_fault": USE_RECOVERY_E3_FAULT,
            "use_recovery_e4": USE_RECOVERY_E4,
            "bpf_prog_type_syscall": BPF_PROG_TYPE_SYSCALL,
            "file_provider_semantic_flags": FILE_PROVIDER_SEMANTIC_FLAGS,
            "state_adapter_kind_bounded_copy": STATE_ADAPTER_KIND_BOUNDED_COPY,
            "state_adapter_role_reader": STATE_ADAPTER_ROLE_READER,
            "state_adapter_role_writer": STATE_ADAPTER_ROLE_WRITER,
            "state_adapter_program_bounded_copy_v1": STATE_ADAPTER_PROGRAM_BOUNDED_COPY_V1,
            "state_adapter_op_copy_input": STATE_ADAPTER_OP_COPY_INPUT,
            "state_adapter_refines_visible_bytes": STATE_ADAPTER_REFINES_VISIBLE_BYTES,
            "state_adapter_alpha_visible_bytes_v1": STATE_ADAPTER_ALPHA_VISIBLE_BYTES_V1,
        },
    }


def _pack_u16(buffer: bytearray, offset: int, value: Any, field: str) -> None:
    struct.pack_into("<H", buffer, offset, _unsigned(value, 16, field))


def _pack_u32(buffer: bytearray, offset: int, value: Any, field: str) -> None:
    struct.pack_into("<I", buffer, offset, _unsigned(value, 32, field))


def _pack_u64(buffer: bytearray, offset: int, value: Any, field: str) -> None:
    struct.pack_into("<Q", buffer, offset, _unsigned(value, 64, field))


def _require_exact_keys(
    fields: Mapping[str, Any], required: Sequence[str], context: str
) -> None:
    missing = sorted(set(required) - set(fields))
    unknown = sorted(set(fields) - set(required))
    if missing:
        _fail(f"{context} missing field(s): {', '.join(missing)}")
    if unknown:
        _fail(f"{context} unknown field(s): {', '.join(unknown)}")


POLICY_INPUT_FIELDS = (
    "flags",
    "domain_mask",
    "realm_id",
    "generation",
    "previous_record_digest",
    "host_policy_sha256",
    "verifier_profile_mask",
    "capability_ceiling",
    "effect_ceiling",
    "max_static_insns",
    "max_verified_insns",
    "max_stack_depth",
    "max_context_size",
    "max_resources",
    "max_map_bytes",
    "max_call_bytes",
    "kernel_abi_sha256",
    "native_bootstrap_sha256",
)


def pack_policy_record(fields: Mapping[str, Any]) -> bytes:
    _require_exact_keys(fields, POLICY_INPUT_FIELDS, "policy record")
    result = bytearray(POLICY_RECORD_SIZE)
    result[0:8] = POLICY_MAGIC
    _pack_u16(result, 8, FORMAT_VERSION, "format_version")
    _pack_u16(result, 10, POLICY_RECORD_SIZE, "header_size")
    _pack_u32(result, 12, POLICY_RECORD_SIZE, "total_size")
    for name in ("flags", "domain_mask"):
        _pack_u32(result, POLICY_OFFSETS[name], fields[name], name)
    result[24:40] = _fixed_bytes(fields["realm_id"], 16, "realm_id")
    _pack_u64(result, 40, fields["generation"], "generation")
    for name in (
        "previous_record_digest",
        "host_policy_sha256",
        "kernel_abi_sha256",
        "native_bootstrap_sha256",
    ):
        offset = POLICY_OFFSETS[name]
        result[offset : offset + 32] = _fixed_bytes(fields[name], 32, name)
    for name in (
        "verifier_profile_mask",
        "capability_ceiling",
        "effect_ceiling",
        "max_map_bytes",
        "max_call_bytes",
    ):
        _pack_u64(result, POLICY_OFFSETS[name], fields[name], name)
    for name in (
        "max_static_insns",
        "max_verified_insns",
        "max_stack_depth",
        "max_context_size",
        "max_resources",
    ):
        _pack_u32(result, POLICY_OFFSETS[name], fields[name], name)
    validate_policy_record(result)
    return bytes(result)


RESOURCE_INPUT_FIELDS = (
    "kind",
    "flags",
    "map_type",
    "key_size",
    "value_size",
    "max_entries",
    "map_flags",
    "map_extra",
    "logical_bytes",
    "canonical_bytes",
)


def pack_resource_desc(fields: Mapping[str, Any]) -> bytes:
    _require_exact_keys(fields, RESOURCE_INPUT_FIELDS, "resource descriptor")
    result = bytearray(RESOURCE_DESC_SIZE)
    for name in (
        "kind",
        "flags",
        "map_type",
        "key_size",
        "value_size",
        "max_entries",
        "map_flags",
    ):
        _pack_u32(result, RESOURCE_OFFSETS[name], fields[name], name)
    for name in ("map_extra", "logical_bytes", "canonical_bytes"):
        _pack_u64(result, RESOURCE_OFFSETS[name], fields[name], name)
    validate_resource_desc(result)
    return bytes(result)


DESCRIPTOR_INPUT_FIELDS = (
    "flags",
    "domain",
    "use",
    "code_format",
    "verifier_profile",
    "realm_id",
    "policy_generation",
    "policy_record_digest",
    "host_policy_sha256",
    "component_id",
    "component_version",
    "provider_type_id",
    "transition_id",
    "predecessor_policy_generation",
    "predecessor_policy_digest",
    "predecessor_content_digest",
    "contract_sha256",
    "interface_sha256",
    "authority_sha256",
    "abstract_schema_sha256",
    "concrete_schema_sha256",
    "attested_elf_sha256",
    "load_image_sha256",
    "initial_map_sha256",
    "abi_id",
    "abi_version",
    "context_size",
    "runtime_schema_u64",
    "capability_mask",
    "effect_mask",
    "prog_type",
    "semantic_prog_flags",
    "exact_insn_count",
    "max_verified_insns",
    "max_stack_depth",
    "max_ctx_offset",
    "max_tail_calls",
    "max_call_bytes",
    "resource",
)


def pack_component_descriptor(fields: Mapping[str, Any]) -> bytes:
    _require_exact_keys(fields, DESCRIPTOR_INPUT_FIELDS, "component descriptor")
    result = bytearray(COMPONENT_DESC_SIZE)
    result[0:8] = COMPONENT_MAGIC
    _pack_u16(result, 8, FORMAT_VERSION, "format_version")
    _pack_u16(result, 10, COMPONENT_DESC_SIZE, "header_size")
    _pack_u32(result, 12, COMPONENT_DESC_SIZE, "total_size")
    for name in (
        "flags",
        "domain",
        "use",
        "code_format",
        "verifier_profile",
    ):
        _pack_u32(result, DESCRIPTOR_OFFSETS[name], fields[name], name)
    result[40:56] = _fixed_bytes(fields["realm_id"], 16, "realm_id")
    for name in (
        "policy_generation",
        "component_version",
        "provider_type_id",
        "transition_id",
        "predecessor_policy_generation",
        "abi_id",
        "runtime_schema_u64",
        "capability_mask",
        "effect_mask",
        "max_call_bytes",
    ):
        _pack_u64(result, DESCRIPTOR_OFFSETS[name], fields[name], name)
    for name in (
        "policy_record_digest",
        "host_policy_sha256",
        "predecessor_policy_digest",
        "predecessor_content_digest",
        "contract_sha256",
        "interface_sha256",
        "authority_sha256",
        "abstract_schema_sha256",
        "concrete_schema_sha256",
        "attested_elf_sha256",
        "load_image_sha256",
        "initial_map_sha256",
    ):
        offset = DESCRIPTOR_OFFSETS[name]
        result[offset : offset + 32] = _fixed_bytes(fields[name], 32, name)
    result[128:144] = _fixed_bytes(fields["component_id"], 16, "component_id")
    for name in (
        "abi_version",
        "context_size",
        "prog_type",
        "semantic_prog_flags",
        "exact_insn_count",
        "max_verified_insns",
        "max_stack_depth",
        "max_ctx_offset",
        "max_tail_calls",
    ):
        _pack_u32(result, DESCRIPTOR_OFFSETS[name], fields[name], name)
    resource = pack_resource_desc(fields["resource"])
    _pack_u32(result, DESCRIPTOR_OFFSETS["resource_count"], 1, "resource_count")
    result[576:672] = resource
    validate_component_descriptor(result)
    return bytes(result)


def pack_stateless_component_descriptor(fields: Mapping[str, Any]) -> bytes:
    """Pack the v1 descriptor's explicit empty resource set.

    The fixed record already carries a resource count and one maximum-sized
    slot.  A stateless component binds count zero and the canonical all-zero
    slot; no fake map identity is introduced.
    """
    _require_exact_keys(fields, DESCRIPTOR_INPUT_FIELDS, "component descriptor")
    empty = dict(fields)
    empty["resource"] = {name: 0 for name in RESOURCE_INPUT_FIELDS}
    result = bytearray(pack_component_descriptor(empty))
    _pack_u32(result, DESCRIPTOR_OFFSETS["resource_count"], 0, "resource_count")
    validate_component_descriptor(result)
    return bytes(result)


STATE_ADAPTER_ROLE_INPUT_FIELDS = (
    "role",
    "provider_type_id",
    "transition_id",
    "runtime_schema_u64",
    "capability_mask",
)


def pack_state_adapter_role(fields: Mapping[str, Any]) -> bytes:
    _require_exact_keys(fields, STATE_ADAPTER_ROLE_INPUT_FIELDS, "state adapter role")
    result = bytearray(STATE_ADAPTER_ROLE_SIZE)
    _pack_u32(result, STATE_ADAPTER_ROLE_OFFSETS["role"], fields["role"], "role")
    for name in (
        "provider_type_id",
        "transition_id",
        "runtime_schema_u64",
        "capability_mask",
    ):
        _pack_u64(result, STATE_ADAPTER_ROLE_OFFSETS[name], fields[name], name)
    digest = hashlib.sha256(STATE_ADAPTER_ROLE_DOMAIN + result).digest()
    result[40:72] = digest
    validate_state_adapter_role(result)
    return bytes(result)


STATE_ADAPTER_PROGRAM_INPUT_FIELDS = (
    "format",
    "operation_count",
    "max_input_bytes",
    "max_output_bytes",
    "operation",
    "source_offset",
    "target_offset",
    "max_length",
)


def pack_state_adapter_program(fields: Mapping[str, Any]) -> bytes:
    _require_exact_keys(
        fields, STATE_ADAPTER_PROGRAM_INPUT_FIELDS, "state adapter program"
    )
    result = bytearray(STATE_ADAPTER_PROGRAM_SIZE)
    for name in ("format", "operation_count", "operation"):
        _pack_u32(result, STATE_ADAPTER_PROGRAM_OFFSETS[name], fields[name], name)
    for name in (
        "max_input_bytes",
        "max_output_bytes",
        "source_offset",
        "target_offset",
        "max_length",
    ):
        _pack_u64(result, STATE_ADAPTER_PROGRAM_OFFSETS[name], fields[name], name)
    validate_state_adapter_program(result)
    return bytes(result)


STATE_ADAPTER_RECORD_INPUT_FIELDS = (
    "flags",
    "domain",
    "adapter_kind",
    "realm_id",
    "policy_generation",
    "policy_record_digest",
    "host_policy_sha256",
    "adapter_id",
    "adapter_version",
    "source_runtime_schema_u64",
    "source_reader_content_digest",
    "source_writer_content_digest",
    "target_runtime_schema_u64",
    "target_reader",
    "target_writer",
    "capability_mask",
    "effect_mask",
    "program",
    "program_sha256",
    "refinement_rule",
    "source_abstraction",
    "target_abstraction",
)


def pack_state_adapter_record(fields: Mapping[str, Any]) -> bytes:
    _require_exact_keys(
        fields, STATE_ADAPTER_RECORD_INPUT_FIELDS, "state adapter record"
    )
    result = bytearray(STATE_ADAPTER_RECORD_SIZE)
    result[0:8] = STATE_ADAPTER_MAGIC
    _pack_u16(result, 8, FORMAT_VERSION, "format_version")
    _pack_u16(result, 10, STATE_ADAPTER_RECORD_SIZE, "header_size")
    _pack_u32(result, 12, STATE_ADAPTER_RECORD_SIZE, "total_size")
    for name in ("flags", "domain", "adapter_kind"):
        _pack_u32(result, STATE_ADAPTER_OFFSETS[name], fields[name], name)
    result[32:48] = _fixed_bytes(fields["realm_id"], 16, "realm_id")
    for name in (
        "policy_generation",
        "adapter_version",
        "source_runtime_schema_u64",
        "target_runtime_schema_u64",
        "capability_mask",
        "effect_mask",
    ):
        _pack_u64(result, STATE_ADAPTER_OFFSETS[name], fields[name], name)
    for name in (
        "policy_record_digest",
        "host_policy_sha256",
        "source_reader_content_digest",
        "source_writer_content_digest",
        "program_sha256",
    ):
        offset = STATE_ADAPTER_OFFSETS[name]
        result[offset : offset + 32] = _fixed_bytes(fields[name], 32, name)
    result[120:136] = _fixed_bytes(fields["adapter_id"], 16, "adapter_id")
    result[224:320] = _fixed_bytes(
        fields["target_reader"], STATE_ADAPTER_ROLE_SIZE, "target_reader"
    )
    result[320:416] = _fixed_bytes(
        fields["target_writer"], STATE_ADAPTER_ROLE_SIZE, "target_writer"
    )
    result[432:488] = _fixed_bytes(
        fields["program"], STATE_ADAPTER_PROGRAM_SIZE, "program"
    )
    for name in (
        "refinement_rule",
        "source_abstraction",
        "target_abstraction",
    ):
        _pack_u32(result, STATE_ADAPTER_OFFSETS[name], fields[name], name)
    validate_state_adapter_record(result)
    return bytes(result)


def policy_signing_payload(record: bytes) -> bytes:
    validate_policy_record(record)
    return POLICY_SIGNING_DOMAIN + bytes(record)


def policy_record_digest(record: bytes) -> str:
    return sha256(policy_signing_payload(record))


def admission_signing_payload(descriptor: bytes) -> bytes:
    validate_component_descriptor(descriptor)
    return ADMISSION_SIGNING_DOMAIN + bytes(descriptor)


def content_digest(descriptor: bytes) -> str:
    validate_component_descriptor(descriptor)
    return sha256(CONTENT_DIGEST_DOMAIN + bytes(descriptor))


def state_adapter_program_digest(program: bytes) -> str:
    validate_state_adapter_program(program)
    return sha256(STATE_ADAPTER_PROGRAM_DOMAIN + bytes(program))


def state_adapter_role_digest(role: bytes) -> str:
    validate_state_adapter_role(role)
    canonical = bytearray(role)
    canonical[40:72] = bytes(32)
    return sha256(STATE_ADAPTER_ROLE_DOMAIN + canonical)


def state_adapter_signing_payload(record: bytes) -> bytes:
    validate_state_adapter_record(record)
    return STATE_ADAPTER_SIGNING_DOMAIN + bytes(record)


def state_adapter_content_digest(record: bytes) -> str:
    validate_state_adapter_record(record)
    return sha256(STATE_ADAPTER_CONTENT_DOMAIN + bytes(record))


def native_file_digest(
    realm_id: bytes,
    host_policy_sha256: bytes,
    kernel_abi_sha256: bytes,
    native_contract_sha256: bytes,
    native_interface_sha256: bytes,
    native_schema_sha256: bytes,
    native_authority_sha256: bytes,
) -> str:
    values = (
        _fixed_bytes(realm_id, 16, "realm_id"),
        _fixed_bytes(host_policy_sha256, 32, "host_policy_sha256"),
        _fixed_bytes(kernel_abi_sha256, 32, "kernel_abi_sha256"),
        _fixed_bytes(native_contract_sha256, 32, "native_contract_sha256"),
        _fixed_bytes(native_interface_sha256, 32, "native_interface_sha256"),
        _fixed_bytes(native_schema_sha256, 32, "native_schema_sha256"),
        _fixed_bytes(native_authority_sha256, 32, "native_authority_sha256"),
    )
    return sha256(NATIVE_FILE_DIGEST_DOMAIN + b"".join(values))


def _reserved_zero(data: bytes, offset: int, size: int, context: str) -> None:
    if any(data[offset : offset + size]):
        _fail(f"{context} reserved bytes must be zero")


def validate_policy_record(record: bytes | bytearray) -> None:
    data = bytes(record)
    if len(data) != POLICY_RECORD_SIZE:
        _fail(f"policy record must be exactly {POLICY_RECORD_SIZE} bytes")
    if data[:8] != POLICY_MAGIC:
        _fail("policy record magic mismatch")
    if struct.unpack_from("<HHI", data, 8) != (
        FORMAT_VERSION,
        POLICY_RECORD_SIZE,
        POLICY_RECORD_SIZE,
    ):
        _fail("policy record version/size mismatch")
    _reserved_zero(data, 156, 4, "policy record")
    _reserved_zero(data, 240, 16, "policy record")


def validate_resource_desc(resource: bytes | bytearray) -> None:
    data = bytes(resource)
    if len(data) != RESOURCE_DESC_SIZE:
        _fail(f"resource descriptor must be exactly {RESOURCE_DESC_SIZE} bytes")
    _reserved_zero(data, 28, 4, "resource descriptor")
    _reserved_zero(data, 56, 40, "resource descriptor")


def validate_component_descriptor(descriptor: bytes | bytearray) -> None:
    data = bytes(descriptor)
    if len(data) != COMPONENT_DESC_SIZE:
        _fail(f"component descriptor must be exactly {COMPONENT_DESC_SIZE} bytes")
    if data[:8] != COMPONENT_MAGIC:
        _fail("component descriptor magic mismatch")
    if struct.unpack_from("<HHI", data, 8) != (
        FORMAT_VERSION,
        COMPONENT_DESC_SIZE,
        COMPONENT_DESC_SIZE,
    ):
        _fail("component descriptor version/size mismatch")
    _reserved_zero(data, 36, 4, "component descriptor")
    resource_count = struct.unpack_from("<I", data, 564)[0]
    if resource_count == 0:
        if any(data[576:672]):
            _fail("stateless component descriptor resource slot must be zero")
    elif resource_count == 1:
        validate_resource_desc(data[576:672])
    else:
        _fail("component descriptor v1 exceeds its one-resource bound")
    _reserved_zero(data, 672, 352, "component descriptor")


def validate_state_adapter_role(role: bytes | bytearray) -> None:
    data = bytes(role)
    if len(data) != STATE_ADAPTER_ROLE_SIZE:
        _fail(f"state adapter role must be exactly {STATE_ADAPTER_ROLE_SIZE} bytes")
    _reserved_zero(data, 4, 4, "state adapter role")
    _reserved_zero(data, 72, 24, "state adapter role")
    canonical = bytearray(data)
    declared = bytes(canonical[40:72])
    canonical[40:72] = bytes(32)
    expected = hashlib.sha256(STATE_ADAPTER_ROLE_DOMAIN + canonical).digest()
    if declared != expected:
        _fail("state adapter role digest mismatch")


def validate_state_adapter_program(program: bytes | bytearray) -> None:
    data = bytes(program)
    if len(data) != STATE_ADAPTER_PROGRAM_SIZE:
        _fail(
            f"state adapter program must be exactly {STATE_ADAPTER_PROGRAM_SIZE} bytes"
        )
    _reserved_zero(data, 28, 4, "state adapter program")


def validate_state_adapter_record(record: bytes | bytearray) -> None:
    data = bytes(record)
    if len(data) != STATE_ADAPTER_RECORD_SIZE:
        _fail(
            f"state adapter record must be exactly {STATE_ADAPTER_RECORD_SIZE} bytes"
        )
    if data[:8] != STATE_ADAPTER_MAGIC:
        _fail("state adapter record magic mismatch")
    if struct.unpack_from("<HHI", data, 8) != (
        FORMAT_VERSION,
        STATE_ADAPTER_RECORD_SIZE,
        STATE_ADAPTER_RECORD_SIZE,
    ):
        _fail("state adapter record version/size mismatch")
    _reserved_zero(data, 28, 4, "state adapter record")
    validate_state_adapter_role(data[224:320])
    validate_state_adapter_role(data[320:416])
    validate_state_adapter_program(data[432:488])
    expected_program = hashlib.sha256(
        STATE_ADAPTER_PROGRAM_DOMAIN + data[432:488]
    ).digest()
    if data[488:520] != expected_program:
        _fail("state adapter program digest mismatch")
    _reserved_zero(data, 532, 4, "state adapter record")
    _reserved_zero(data, 536, 104, "state adapter record")


def array_element_size(value_size: int) -> int:
    value_size = _unsigned(value_size, 32, "value_size")
    if value_size == 0:
        _fail("value_size must be positive")
    return (value_size + 7) & ~7


def array_canonical_bytes(value_size: int, max_entries: int) -> int:
    entries = _unsigned(max_entries, 32, "max_entries")
    if entries == 0:
        _fail("max_entries must be positive")
    result = array_element_size(value_size) * entries
    if result >= 1 << 64:
        _fail("canonical ARRAY image size exceeds u64")
    return result


def write_array_image(
    path: os.PathLike[str] | str,
    value_size: int,
    max_entries: int,
    writes: Sequence[Mapping[str, Any]],
) -> dict[str, Any]:
    """Create the complete raw ARRAY image using an explicit zero default.

    The file is sparse when possible, but its logical contents are the exact
    ``array_map_get_hash`` serialization: padded element slots in ascending
    key order.  Every non-zero byte must come from a bounded, non-overlapping
    write in the signed initialization specification.
    """
    element_size = array_element_size(value_size)
    total_size = array_canonical_bytes(value_size, max_entries)
    intervals: list[tuple[int, int]] = []
    normalized: list[tuple[int, int, bytes]] = []
    for index, raw in enumerate(writes):
        if set(raw) != {"key", "offset", "data"}:
            _fail(f"array write {index} must contain exactly key, offset, and data")
        key = _unsigned(raw["key"], 32, f"array write {index} key")
        offset = _unsigned(raw["offset"], 32, f"array write {index} offset")
        data = raw["data"]
        if not isinstance(data, (bytes, bytearray)) or not data:
            _fail(f"array write {index} data must be non-empty bytes")
        data = bytes(data)
        if key >= max_entries:
            _fail(f"array write {index} key is outside max_entries")
        if offset > value_size or len(data) > value_size - offset:
            _fail(f"array write {index} escapes the declared value bytes")
        start = key * element_size + offset
        end = start + len(data)
        intervals.append((start, end))
        normalized.append((start, index, data))
    intervals.sort()
    for first, second in zip(intervals, intervals[1:]):
        if second[0] < first[1]:
            _fail("canonical ARRAY writes overlap")
    destination = pathlib.Path(path)
    try:
        with destination.open("xb") as output:
            output.truncate(total_size)
            for start, _index, data in sorted(normalized):
                output.seek(start)
                output.write(data)
    except FileExistsError as exc:
        raise WireError(f"ARRAY image already exists: {destination}") from exc
    digest = hashlib.sha256()
    with destination.open("rb") as source:
        for chunk in iter(lambda: source.read(1024 * 1024), b""):
            digest.update(chunk)
    if destination.stat().st_size != total_size:
        _fail("canonical ARRAY image size changed after creation")
    return {
        "sha256": "sha256:" + digest.hexdigest(),
        "canonical_bytes": total_size,
        "element_size": element_size,
    }


def render_c_header() -> str:
    """Render a standalone C11 header with exhaustive wire offset checks."""
    lines = [
        "/* Deterministic output of component-gen; do not edit. */",
        "/* Every multi-byte field is encoded little-endian on the wire. */",
        "#ifndef EBPFOS_ADMISSION_WIRE_V1_H",
        "#define EBPFOS_ADMISSION_WIRE_V1_H",
        "#include <stddef.h>",
        "#include <stdint.h>",
        "#define EBPFOS_POLICY_RECORD_V1_SIZE 256U",
        "#define EBPFOS_RESOURCE_DESC_V1_SIZE 96U",
        "#define EBPFOS_COMPONENT_DESC_V1_SIZE 1024U",
        "#define EBPFOS_STATE_ADAPTER_ROLE_V1_SIZE 96U",
        "#define EBPFOS_STATE_ADAPTER_PROGRAM_V1_SIZE 56U",
        "#define EBPFOS_STATE_ADAPTER_RECORD_V1_SIZE 640U",
        "#define EBPFOS_ADMISSION_MAX_RESOURCES 1U",
        "#define EBPFOS_ADMISSION_MAX_SIGNATURE 16384U",
        "struct ebpfos_policy_record_v1 {",
        "  uint8_t magic[8]; uint16_t format_version; uint16_t header_size;",
        "  uint32_t total_size; uint32_t flags; uint32_t domain_mask;",
        "  uint8_t realm_id[16]; uint64_t generation;",
        "  uint8_t previous_record_digest[32]; uint8_t host_policy_sha256[32];",
        "  uint64_t verifier_profile_mask; uint64_t capability_ceiling;",
        "  uint64_t effect_ceiling; uint32_t max_static_insns;",
        "  uint32_t max_verified_insns; uint32_t max_stack_depth;",
        "  uint32_t max_context_size; uint32_t max_resources; uint32_t reserved0;",
        "  uint64_t max_map_bytes; uint64_t max_call_bytes;",
        "  uint8_t kernel_abi_sha256[32]; uint8_t native_bootstrap_sha256[32];",
        "  uint8_t reserved[16];",
        "};",
        "struct ebpfos_resource_desc_v1 {",
        "  uint32_t kind; uint32_t flags; uint32_t map_type; uint32_t key_size;",
        "  uint32_t value_size; uint32_t max_entries; uint32_t map_flags;",
        "  uint32_t reserved0; uint64_t map_extra; uint64_t logical_bytes;",
        "  uint64_t canonical_bytes; uint8_t reserved[40];",
        "};",
        "struct ebpfos_component_desc_v1 {",
        "  uint8_t magic[8]; uint16_t format_version; uint16_t header_size;",
        "  uint32_t total_size; uint32_t flags; uint32_t domain; uint32_t use;",
        "  uint32_t code_format; uint32_t verifier_profile; uint32_t reserved0;",
        "  uint8_t realm_id[16]; uint64_t policy_generation;",
        "  uint8_t policy_record_digest[32]; uint8_t host_policy_sha256[32];",
        "  uint8_t component_id[16]; uint64_t component_version;",
        "  uint64_t provider_type_id; uint64_t transition_id;",
        "  uint64_t predecessor_policy_generation;",
        "  uint8_t predecessor_policy_digest[32];",
        "  uint8_t predecessor_content_digest[32]; uint8_t contract_sha256[32];",
        "  uint8_t interface_sha256[32]; uint8_t authority_sha256[32];",
        "  uint8_t abstract_schema_sha256[32]; uint8_t concrete_schema_sha256[32];",
        "  uint8_t attested_elf_sha256[32]; uint8_t load_image_sha256[32];",
        "  uint8_t initial_map_sha256[32]; uint64_t abi_id; uint32_t abi_version;",
        "  uint32_t context_size; uint64_t runtime_schema_u64;",
        "  uint64_t capability_mask; uint64_t effect_mask; uint32_t prog_type;",
        "  uint32_t semantic_prog_flags; uint32_t exact_insn_count;",
        "  uint32_t max_verified_insns; uint32_t max_stack_depth;",
        "  uint32_t max_ctx_offset; uint32_t max_tail_calls;",
        "  uint32_t resource_count; uint64_t max_call_bytes;",
        "  struct ebpfos_resource_desc_v1 resource; uint8_t reserved[352];",
        "};",
        "struct ebpfos_state_adapter_role_v1 {",
        "  uint32_t role; uint32_t reserved0; uint64_t provider_type_id;",
        "  uint64_t transition_id; uint64_t runtime_schema_u64;",
        "  uint64_t capability_mask; uint8_t role_digest[32];",
        "  uint8_t reserved[24];",
        "};",
        "struct ebpfos_state_adapter_program_v1 {",
        "  uint32_t format; uint32_t operation_count; uint64_t max_input_bytes;",
        "  uint64_t max_output_bytes; uint32_t operation; uint32_t reserved0;",
        "  uint64_t source_offset; uint64_t target_offset; uint64_t max_length;",
        "};",
        "struct ebpfos_state_adapter_record_v1 {",
        "  uint8_t magic[8]; uint16_t format_version; uint16_t header_size;",
        "  uint32_t total_size; uint32_t flags; uint32_t domain;",
        "  uint32_t adapter_kind; uint32_t reserved0; uint8_t realm_id[16];",
        "  uint64_t policy_generation; uint8_t policy_record_digest[32];",
        "  uint8_t host_policy_sha256[32]; uint8_t adapter_id[16];",
        "  uint64_t adapter_version; uint64_t source_runtime_schema_u64;",
        "  uint8_t source_reader_content_digest[32];",
        "  uint8_t source_writer_content_digest[32];",
        "  uint64_t target_runtime_schema_u64;",
        "  struct ebpfos_state_adapter_role_v1 target_reader;",
        "  struct ebpfos_state_adapter_role_v1 target_writer;",
        "  uint64_t capability_mask; uint64_t effect_mask;",
        "  struct ebpfos_state_adapter_program_v1 program;",
        "  uint8_t program_sha256[32]; uint32_t refinement_rule;",
        "  uint32_t source_abstraction; uint32_t target_abstraction;",
        "  uint32_t reserved1; uint8_t reserved[104];",
        "};",
    ]
    for name, offsets, size in (
        ("ebpfos_policy_record_v1", POLICY_OFFSETS, POLICY_RECORD_SIZE),
        ("ebpfos_resource_desc_v1", RESOURCE_OFFSETS, RESOURCE_DESC_SIZE),
        ("ebpfos_component_desc_v1", DESCRIPTOR_OFFSETS, COMPONENT_DESC_SIZE),
        (
            "ebpfos_state_adapter_role_v1",
            STATE_ADAPTER_ROLE_OFFSETS,
            STATE_ADAPTER_ROLE_SIZE,
        ),
        (
            "ebpfos_state_adapter_program_v1",
            STATE_ADAPTER_PROGRAM_OFFSETS,
            STATE_ADAPTER_PROGRAM_SIZE,
        ),
        (
            "ebpfos_state_adapter_record_v1",
            STATE_ADAPTER_OFFSETS,
            STATE_ADAPTER_RECORD_SIZE,
        ),
    ):
        lines.append(
            f'_Static_assert(sizeof(struct {name}) == {size}U, "{name} size drift");'
        )
        for field, offset in offsets.items():
            lines.append(
                f'_Static_assert(offsetof(struct {name}, {field}) == {offset}U, '
                f'"{name}.{field} offset drift");'
            )
    lines.extend(["#endif", ""])
    return "\n".join(lines)
