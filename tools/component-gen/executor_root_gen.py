#!/usr/bin/env python3
"""Generate the signed finite-role executor-root BPF admission bundle."""

from __future__ import annotations

import argparse
import hashlib
import json
import pathlib
import re
import shutil
import struct
import subprocess
import sys
import tempfile
from typing import Any

import admission_wire
import elf_audit
import hardware_root_gen


MAX_ROLES = 64
MANIFEST_ROLE_SIZE = 96
MANIFEST_SIZE = 6200
IMPORT_MAX = 64
IMPORT_ENTRY_SIZE = 160
IMPORT_MANIFEST_SIZE = 10304
IMPORT_CALL_HEADER_SIZE = 56
FILE_CONTEXT_SIZE = 1152
COMPONENT_CONTEXT_SIZE = 304
IMPORT_TEST_CONTEXT_SIZE = 8 + IMPORT_CALL_HEADER_SIZE + FILE_CONTEXT_SIZE
COMPONENT_IMPORT_TEST_CONTEXT_SIZE = 8 + IMPORT_CALL_HEADER_SIZE + COMPONENT_CONTEXT_SIZE
ABI_ID = 0x4558524F4F540001
MANIFEST_SCHEMA = 0x4558524D414E0001
PUBLISHER_TYPE = 0x4558525055420001
IMPORT_ABI_ID = 0x4558494D504F0001
IMPORT_SCHEMA = 0x4558494D414E0001
IMPORT_CALL_ABI_ID = 0x4542504646494C45
IMPORT_CALLER_TYPE = 0x4558494D50430001
IMPORT_METHOD_READ = 0x52454144
DOMAIN = 2
USE = 10
CALLER_USE = 11
PROFILE = 2
PUBLISH_BIT = 1 << 63
META_FLAGS = admission_wire.BPF_F_SLEEPABLE | (1 << 9)
COMPONENT_ID = bytes.fromhex("01000000544f4f520000000000000000")
COMPONENT_CALL_ABI_ID = 0x454243414C4C0001
COMPONENT_CALL_SCHEMA = 0x4542435354410001
COMPONENT_CALL_USE = 12
COMPONENT_CALL_DOMAIN = 3
COMPONENT_CALL_PROFILE = 3
COMPONENT_CALL_FLAGS = admission_wire.COMPONENT_CALL_SEMANTIC_FLAGS
COMPONENT_CALL_METHOD = 0x5343414C
COMPONENT_CALL_ROLES = (
    0x434F4D5000000001,
    0x434F4D5000000002,
    0x4D4D55524F4F5401,
)
MMU_ROOT_STATE_METHOD = 0x4D4D5552
MMU_ROOT_STATE_PROVIDER_TYPE = 0x4D4D5550524F5601
MMU_ROOT_STATE_SCHEMA = 0x4D4D555354415401
MMU_ROOT_STATE_VALUE_SIZE = 104
STATE_READ_CAPABILITY = 1 << 4
STATE_READ_EFFECTS = (1 << 0) | (1 << 4)
MAP_FLAGS = (
    admission_wire.RESOURCE_FLAG_FROZEN_BEFORE_LOAD
    | admission_wire.RESOURCE_FLAG_EXCLUSIVE_PROGRAM_OWNER
    | admission_wire.RESOURCE_FLAG_INITIAL_HASH_REQUIRED
)
SHA256 = re.compile(r"sha256:[0-9a-f]{64}\Z")


class RootError(ValueError):
    pass


def fail(message: str) -> None:
    raise RootError(message)


def canonical(value: object) -> bytes:
    return (json.dumps(value, sort_keys=True, separators=(",", ":")) + "\n").encode()


def digest(data: bytes) -> str:
    return "sha256:" + hashlib.sha256(data).hexdigest()


def load(path: pathlib.Path) -> dict[str, Any]:
    value = json.loads(path.read_bytes())
    if not isinstance(value, dict):
        fail(f"{path} is not a JSON object")
    return value


def exact_keys(value: dict[str, Any], keys: set[str], label: str) -> None:
    if set(value) != keys:
        fail(f"{label} fields differ: {sorted(set(value) ^ keys)}")


def parse_u64(value: object, label: str) -> int:
    if not isinstance(value, str) or not re.fullmatch(r"0x[0-9a-f]{16}", value):
        fail(f"{label} must be a canonical u64")
    result = int(value, 16)
    if not result:
        fail(f"{label} must be nonzero")
    return result


def file_record(root: pathlib.Path, path: pathlib.Path) -> dict[str, Any]:
    data = path.read_bytes()
    return {"file": path.relative_to(root).as_posix(), "sha256": digest(data),
            "size": len(data)}


def checked_file(root: pathlib.Path, record: dict[str, Any]) -> bytes:
    exact_keys(record, {"file", "sha256", "size"}, "file record")
    relative = pathlib.PurePosixPath(record["file"])
    if relative.is_absolute() or any(part in ("", ".", "..") for part in relative.parts):
        fail("unsafe file record")
    path = root.joinpath(*relative.parts)
    data = path.read_bytes()
    if path.is_symlink() or len(data) != record["size"] or digest(data) != record["sha256"]:
        fail(f"file record mismatch: {relative}")
    return data


def contract(path: pathlib.Path, matrix: pathlib.Path) -> dict[str, Any]:
    value = load(path)
    exact_keys(value, {"artifact_kind", "format_version", "object_id",
                       "platform_matrix", "role_capacity", "roles", "scope",
                       "status"}, "contract")
    if value["artifact_kind"] != "ebpfos-executor-root-regression-contract" or value["format_version"] != 1:
        fail("executor-root contract identity mismatch")
    if value["platform_matrix"] != "contracts/platform/x86_64-kvm-virtio.mvp.json":
        fail("executor-root platform matrix path mismatch")
    matrix_wire = matrix.read_bytes()
    if canonical(json.loads(matrix_wire)) != matrix_wire:
        fail("platform matrix is not canonical JSON")
    roles = value["roles"]
    capacity = value["role_capacity"]
    if (not isinstance(roles, list) or not roles or
            not isinstance(capacity, int) or capacity < len(roles) or
            capacity > MAX_ROLES):
        fail("invalid finite role set")
    previous = 0
    for index, raw in enumerate(roles):
        if not isinstance(raw, dict):
            fail("role is not an object")
        exact_keys(raw, {"id", "role_type", "source_descriptor",
                         "target_descriptor"}, f"role {index}")
        role_type = parse_u64(raw["role_type"], f"role {index} type")
        if role_type <= previous or not all(isinstance(raw[name], str) and raw[name]
                                             for name in ("id", "source_descriptor", "target_descriptor")):
            fail("roles must have strictly ordered identities and names")
        previous = role_type
    value["object_id_u64"] = parse_u64(value["object_id"], "object_id")
    value["platform_sha256"] = digest(matrix_wire)
    return value


def generated_header(value: dict[str, Any]) -> bytes:
    count = len(value["roles"])
    capacity = value["role_capacity"]
    request_size = 40 + 16 * capacity
    snapshot_size = 72 + 104 * capacity
    context_size = 8 + request_size + snapshot_size
    return ("""/* Generated by executor_root_gen.py; do not edit. */
#ifndef EBPFOS_EXECUTOR_ROOT_GENERATED_H
#define EBPFOS_EXECUTOR_ROOT_GENERATED_H
#define EBPFOS_EXECUTOR_ROOT_ABI_VERSION 1U
#define EBPFOS_EXECUTOR_ROOT_MAX_ROLES 64U
#define EBPFOS_EXECUTOR_ROOT_ROLE_COUNT %dU
#define EBPFOS_EXECUTOR_ROOT_ROLE_CAPACITY %dU
#define EBPFOS_EXECUTOR_ROOT_REQUEST_SIZE %dU
#define EBPFOS_EXECUTOR_ROOT_SNAPSHOT_SIZE %dU
#define EBPFOS_EXECUTOR_ROOT_CONTEXT_SIZE %dU
#define EBPFOS_EXECUTOR_ROOT_OBJECT_ID %sULL
#define EBPFOS_EXECUTOR_ROOT_ACTION_PUBLISH 1U
#define EBPFOS_EXECUTOR_ROOT_ACTION_READ 2U
#define EBPFOS_EXECUTOR_ROOT_F_TEST_FAIL_AFTER_STAGE 1U
#define EBPFOS_EXECUTOR_IMPORT_MANIFEST_VERSION 1U
#define EBPFOS_EXECUTOR_IMPORT_MANIFEST_SIZE 10304U
#define EBPFOS_EXECUTOR_IMPORT_ACTION_CALL 1U
#define EBPFOS_EXECUTOR_IMPORT_ACTION_READ 2U
#define EBPFOS_EXECUTOR_IMPORT_ACTION_PUBLISH 3U
#define EBPFOS_EXECUTOR_IMPORT_ACTION_MUTATE_CALL 4U
#define EBPFOS_EXECUTOR_CALL_F_EXPECT_EPOCH 1U
#define EBPFOS_EXECUTOR_PORTAL_METHOD_READ 0x52454144U
#define EBPFOS_COMPONENT_CALL_TEST_METHOD 0x5343414cULL
#ifndef EBPFOS_COMPONENT_CALL_ABI_VERSION
#define EBPFOS_COMPONENT_CALL_ABI_VERSION 1U
#define EBPFOS_COMPONENT_CALL_INPUT_SIZE 128U
#define EBPFOS_COMPONENT_CALL_OUTPUT_SIZE 128U
#endif
#ifndef EBPFOS_BPF_H
struct ebpfos_component_call_frame {
	__u32 version; __u32 flags; __u64 method_id; __u64 object_id; __u64 epoch;
	__u32 input_size; __u32 output_capacity;
	__u8 input[EBPFOS_COMPONENT_CALL_INPUT_SIZE];
	__s32 status; __u32 output_size;
	__u8 output[EBPFOS_COMPONENT_CALL_OUTPUT_SIZE];
};
#endif
struct ebpfos_executor_root_manifest_role {
\t__u64 role_type; __u64 provider_type_id; __u64 schema; __u64 authority;
\t__u8 content_digest[32]; __u8 contract_digest[32];
};
struct ebpfos_executor_root_manifest {
\t__u32 version; __u32 role_count; __u64 object_id; __u64 authority_ceiling;
\tstruct ebpfos_executor_root_manifest_role roles[64];
\t__u8 platform_digest[32];
};
struct ebpfos_executor_root_role_request {
\t__s32 admission_fd; __u32 reserved; __u64 role_type;
};
struct ebpfos_executor_root_request {
\t__u32 version; __u32 flags; __u64 object_id; __u64 expected_epoch;
\t__u64 target_epoch; __u32 role_count; __u32 reserved;
\tstruct ebpfos_executor_root_role_request roles[%d];
};
struct ebpfos_executor_root_role_snapshot {
\t__u64 role_type; __u64 authority; __u64 provider_type_id; __u64 schema;
\t__u32 prog_id; __u32 map_id; __u8 content_digest[32]; __u8 contract_digest[32];
};
struct ebpfos_executor_root_snapshot {
\t__u32 version; __u32 flags; __u64 object_id; __u64 epoch; __u64 authority;
\t__u32 publisher_prog_id; __u32 role_count; __u8 publisher_digest[32];
\tstruct ebpfos_executor_root_role_snapshot roles[%d];
};
struct ebpfos_executor_import {
\t__u64 object_id; __u64 role_type; __u64 provider_type_id; __u64 runtime_schema;
\t__u64 authority_ceiling; __u64 effect_ceiling; __u64 call_abi_id;
\t__u32 context_size; __u32 flags; __u32 method_id;
\t__u32 discriminator_offset; __u32 discriminator_size; __u32 reserved;
\t__u64 discriminator_value; __u64 discriminator_mask;
\t__u8 contract_digest[32];
\t__u8 prototype_digest[32];
};
struct ebpfos_executor_import_manifest {
\t__u32 version; __u32 import_count; __u32 flags; __u32 reserved;
\t__u64 authority_ceiling; __u64 effect_ceiling; __u8 provenance_digest[32];
\tstruct ebpfos_executor_import imports[64];
};
struct ebpfos_executor_portal_call {
\t__u32 version; __u32 flags; __u64 object_id; __u64 role_type;
\t__u64 expected_epoch; __u64 observed_epoch; __u32 provider_prog_id;
\t__u32 provider_status; __u32 context_size; __u32 method_id;
\tstruct ebpfos_file_bpf_ctx context;
};
struct ebpfos_component_executor_portal_call {
	__u32 version; __u32 flags; __u64 object_id; __u64 role_type;
	__u64 expected_epoch; __u64 observed_epoch; __u32 provider_prog_id;
	__u32 provider_status; __u32 context_size; __u32 method_id;
	struct ebpfos_component_call_frame context;
};
struct ebpfos_component_import_test_ctx {
	__u32 action; __u32 reserved;
	struct ebpfos_component_executor_portal_call portal;
};
struct ebpfos_executor_import_test_ctx {
\t__u32 action; __u32 reserved;
\tunion {
\t\tstruct ebpfos_executor_portal_call portal;
\t\tstruct ebpfos_executor_root_snapshot snapshot;
\t\tstruct ebpfos_executor_root_request request;
\t};
};
struct ebpfos_executor_root_call {
\t__u32 action; __u32 reserved;
\tstruct ebpfos_executor_root_request request;
\tstruct ebpfos_executor_root_snapshot snapshot;
};
#endif
""" % (count, capacity, request_size, snapshot_size, context_size,
       value["object_id"], capacity, capacity)).encode("ascii")


def runtime_header(value: dict[str, Any], program: dict[str, Any]) -> bytes:
    base = generated_header(value).decode("ascii")
    if not base.endswith("#endif\n"):
        fail("generated header terminator drift")
    lines = [
        "#define EBPFOS_EXECUTOR_ROOT_PUBLISH_KFUNC_BTF_ID %dU" %
        program["kfunc_btf_ids"]["bpf_ebpfos_executor_root_publish"],
        "#define EBPFOS_EXECUTOR_ROOT_READ_KFUNC_BTF_ID %dU" %
        program["kfunc_btf_ids"]["bpf_ebpfos_executor_root_read"],
        "#define EBPFOS_EXECUTOR_ROOT_CALL_KFUNC_BTF_ID %dU" %
        program["kfunc_btf_ids"]["bpf_ebpfos_executor_root_call"],
    ]
    for index, role in enumerate(value["roles"]):
        lines.append(
            f"#define EBPFOS_EXECUTOR_ROOT_ROLE_{index} {role['role_type']}ULL"
        )
        lines.append(
            '#define EBPFOS_EXECUTOR_PORTAL_ROLE_%d_ID "%s"' %
            (index, role["id"])
        )
    provider = program.get("portal_provider")
    if provider:
        lines.extend((
            '#define EBPFOS_EXECUTOR_PORTAL_PROVIDER_SECTION "%s"' %
            provider["section"],
            '#define EBPFOS_EXECUTOR_PORTAL_PROVIDER_MAP "%s"' %
            provider["map_symbol"],
            '#define EBPFOS_EXECUTOR_PORTAL_PROVIDER_VALUE_SIZE %dU' %
            provider["value_size"],
            '#define EBPFOS_EXECUTOR_PORTAL_PROVIDER_MAX_ENTRIES %dU' %
            provider["max_entries"],
            '#define EBPFOS_EXECUTOR_PORTAL_READ_DATA_SHA256 "%s"' %
            provider["maps"]["portal-v1"]["read_data_sha256"],
            '#define EBPFOS_EXECUTOR_PORTAL_HOLD_ITERATIONS %dU' %
            provider["bounded_hold_iterations"],
        ))
        for phase, suffix in (("portal-v1", "V1"), ("portal-v2", "V2")):
            image = provider["images"][phase]
            lines.extend((
                '#define EBPFOS_EXECUTOR_PORTAL_PROVIDER_%s_OBJECT "%s"' %
                (suffix, image["object"]),
                '#define EBPFOS_EXECUTOR_PORTAL_PROVIDER_%s_ELF_SHA256 "%s"' %
                (suffix, image["object_sha256"]),
                '#define EBPFOS_EXECUTOR_PORTAL_PROVIDER_%s_LOAD_IMAGE_SHA256 "%s"' %
                (suffix, image["load_image_sha256"]),
            ))
    rotation = program.get("rotation_policy")
    if rotation:
        lines.extend((
            '#define EBPFOS_EXECUTOR_ROTATION_POLICY_GENERATION %dULL' %
            rotation["generation"],
            '#define EBPFOS_EXECUTOR_ROTATION_POLICY_DIGEST "%s"' %
            rotation["record_digest"],
            '#define EBPFOS_EXECUTOR_ROTATION_PROVIDER_OBJECT "%s"' %
            provider["images"]["rotation"]["object"],
        ))
    component = program.get("component_call")
    if component:
        lines.extend((
            '#define EBPFOS_COMPONENT_CALL_PROVIDER_V1_OBJECT "%s"' %
            component["providers"][0]["object"],
            '#define EBPFOS_COMPONENT_CALL_PROVIDER_V2_OBJECT "%s"' %
            component["providers"][1]["object"],
            '#define EBPFOS_COMPONENT_CALL_PROVIDER_SECTION "%s"' %
            component["section"],
            '#define EBPFOS_COMPONENT_CALL_ROLE_0 0x%016xULL' %
            COMPONENT_CALL_ROLES[0],
            '#define EBPFOS_COMPONENT_CALL_ROLE_1 0x%016xULL' %
            COMPONENT_CALL_ROLES[1],
            '#define EBPFOS_COMPONENT_CALL_ROLE_2 0x%016xULL' %
            COMPONENT_CALL_ROLES[2],
            '#define EBPFOS_MMU_ROOT_STATE_PROVIDER_OBJECT "%s"' %
            component["root_state"]["object"],
            '#define EBPFOS_MMU_ROOT_STATE_PROVIDER_SECTION "%s"' %
            component["root_state"]["section"],
            '#define EBPFOS_MMU_ROOT_STATE_MAP_SYMBOL "%s"' %
            component["root_state"]["map_symbol"],
            '#define EBPFOS_MMU_ROOT_STATE_METHOD 0x%08xULL' %
            MMU_ROOT_STATE_METHOD,
            '#define EBPFOS_MMU_ROOT_STATE_VALUE_SIZE %uU' %
            MMU_ROOT_STATE_VALUE_SIZE,
            '#define EBPFOS_MMU_ROOT_STATE_SOURCE_ID 0x%016xULL' %
            component["root_state"]["source_id"],
            '#define EBPFOS_MMU_ROOT_STATE_TARGET_ID 0x%016xULL' %
            component["root_state"]["target_id"],
            '#define EBPFOS_MMU_ROOT_STATE_ALPHA_SHA256 "%s"' %
            component["root_state"]["alpha_sha256"],
        ))
    source = program.get("source_component")
    if source:
        lines.extend((
            '#define EBPFOS_EXECUTOR_ROOT_HAS_SOURCE_COMPONENT 1',
            '#define EBPFOS_SOURCE_COMPONENT_PROVIDER_OBJECT "%s"' %
            source["object"],
            '#define EBPFOS_SOURCE_COMPONENT_ROLE_TYPE 0x%016xULL' %
            source["role_type"],
            '#define EBPFOS_SOURCE_COMPONENT_LOAD_IMAGE_SHA256 "%s"' %
            source["program"]["load_image_sha256"],
            '#define EBPFOS_SOURCE_COMPONENT_ADMISSION_PROFILE "test-only-wrapper"',
        ))
    graph = program.get("source_graph")
    if graph:
        lines.extend((
            '#define EBPFOS_EXECUTOR_ROOT_HAS_SOURCE_GRAPH 1',
            '#define EBPFOS_EXECUTOR_SOURCE_GRAPH_PROVIDER_OBJECT "%s"' %
            graph["provider_object"],
            '#define EBPFOS_SOURCE_GRAPH_PROVIDER_SECTION "%s"' %
            graph["provider_section"],
            '#define EBPFOS_EXECUTOR_SOURCE_GRAPH_CALLER_OBJECT "%s"' %
            graph["caller_object"],
            '#define EBPFOS_SOURCE_GRAPH_CALLER_SECTION "%s"' %
            graph["caller_section"],
            '#define EBPFOS_SOURCE_GRAPH_ROLE_TYPE 0x%016xULL' %
            graph["role_type"],
            '#define EBPFOS_SOURCE_GRAPH_PROVIDER_LOAD_IMAGE_SHA256 "%s"' %
            graph["provider_program"]["load_image_sha256"],
            '#define EBPFOS_SOURCE_GRAPH_CALLER_LOAD_IMAGE_SHA256 "%s"' %
                graph["caller_program"]["load_image_sha256"],
        ))
    state = program.get("source_state")
    if state:
        lines.extend((
            '#define EBPFOS_EXECUTOR_ROOT_HAS_SOURCE_STATE 1',
            '#define EBPFOS_EXECUTOR_SOURCE_STATE_PROVIDER_OBJECT "%s"' %
            state["provider_object"],
            '#define EBPFOS_EXECUTOR_SOURCE_STATE_PROVIDER_SECTION "%s"' %
            state["provider_section"],
            '#define EBPFOS_EXECUTOR_SOURCE_STATE_MAP_SYMBOL "%s"' %
            state["provider_map"],
            '#define EBPFOS_EXECUTOR_SOURCE_STATE_CALLER_OBJECT "%s"' %
            state["caller_object"],
            '#define EBPFOS_EXECUTOR_SOURCE_STATE_CALLER_SECTION "%s"' %
            state["caller_section"],
            '#define EBPFOS_EXECUTOR_SOURCE_STATE_ROLE_TYPE 0x%016xULL' %
            state["role_type"],
            '#define EBPFOS_EXECUTOR_SOURCE_STATE_PROVIDER_LOAD_IMAGE_SHA256 "%s"' %
            state["provider_program"]["load_image_sha256"],
            '#define EBPFOS_EXECUTOR_SOURCE_STATE_CALLER_LOAD_IMAGE_SHA256 "%s"' %
            state["caller_program"]["load_image_sha256"],
        ))
    hardware = program.get("hardware_root")
    if hardware:
        lines.extend((
            '#define EBPFOS_HARDWARE_ROOT_PROVIDER_OBJECT "%s"' %
            hardware["object"],
            '#define EBPFOS_HARDWARE_ROOT_KOP_BTF_ID %uU' %
            hardware["kfunc_btf_id"],
            '#define EBPFOS_HARDWARE_ROOT_ROLE_COUNT %uU' %
            len(hardware["roles"]),
            'struct ebpfos_hardware_root_runtime_role {',
            '\tconst char *section;',
            '\tconst char *semantic_sha256;',
            '\tconst char *semantic_set_sha256;',
            '\tconst char *load_image_sha256;',
            '\t__u64 role_type;',
            '\t__u64 method_id;',
            '\t__u64 capability_mask;',
            '\t__u64 effect_mask;',
            '\t__u32 operation_id;',
            '\t__u32 control_register;',
            '\t__u32 expected_machine_reads;',
            '\t__u32 expected_machine_writes;',
            '};',
            'static const struct ebpfos_hardware_root_runtime_role',
            'ebpfos_hardware_root_runtime_roles[] = {',
        ))
        for role in hardware["roles"]:
            lines.extend((
                '\t{',
                '\t\t.section = "%s",' % role["section"],
                '\t\t.semantic_sha256 = "%s",' %
                role["semantic_sha256"].hex(),
                '\t\t.semantic_set_sha256 = "%s",' %
                role["semantic_set_sha256"].hex(),
                '\t\t.load_image_sha256 = "%s",' %
                role["load_image_sha256"],
                '\t\t.role_type = 0x%016xULL,' % role["role_type"],
                '\t\t.method_id = 0x%08xULL,' % role["method_id"],
                '\t\t.capability_mask = 0x%016xULL,' %
                role["capability_mask"],
                '\t\t.effect_mask = 0x%016xULL,' % role["effect_mask"],
                '\t\t.operation_id = %uU,' % role["operation_id"],
                '\t\t.control_register = %uU,' % role["control_register"],
                '\t\t.expected_machine_reads = %uU,' % role["expected_machine_reads"],
                '\t\t.expected_machine_writes = %uU,' % role["expected_machine_writes"],
                '\t},',
            ))
        lines.extend(('};',))
    return (base[:-7] + "\n".join(lines) + "\n#endif\n").encode("ascii")


def header(command: argparse.Namespace) -> None:
    value = contract(command.contract, command.matrix)
    output = generated_header(value)
    if command.output.exists():
        fail("header output already exists")
    command.output.write_bytes(output)


def descriptor_index(package: pathlib.Path) -> tuple[dict[str, Any], dict[str, Any]]:
    manifest = load(package / "package.manifest.json")
    policies = {item["generation"]: item for item in manifest["policies"]}
    descriptors = {item["id"]: item for item in manifest["descriptors"]}
    if len(descriptors) != len(manifest["descriptors"]):
        fail("duplicate package descriptor")
    return descriptors, policies


def successor_policy(package: pathlib.Path, predecessor: dict[str, Any],
                     stale_previous: bool = False) -> tuple[bytes, bytes, str]:
    record = bytearray(checked_file(package, predecessor["record"]))
    generation = predecessor["generation"] + 1
    if predecessor["generation"] != 2:
        fail("executor-root rotation requires the exact generation-2 predecessor")
    previous = bytearray.fromhex(predecessor["record_digest"][7:])
    if stale_previous:
        previous[0] ^= 1
    struct.pack_into("<Q", record, admission_wire.POLICY_OFFSETS["generation"],
                     generation)
    offset = admission_wire.POLICY_OFFSETS["previous_record_digest"]
    record[offset:offset + 32] = previous
    admission_wire.validate_policy_record(record)
    wire = bytes(record)
    payload = admission_wire.policy_signing_payload(wire)
    return wire, payload, digest(payload)


def descriptor_role(package: pathlib.Path, record: dict[str, Any]) -> dict[str, Any]:
    raw = checked_file(package, record["descriptor"])
    admission_wire.validate_component_descriptor(raw)
    declared = record["content_digest"]
    if declared != admission_wire.content_digest(raw):
        fail(f"descriptor content mismatch: {record['id']}")
    def u64(name: str) -> int:
        return struct.unpack_from("<Q", raw, admission_wire.DESCRIPTOR_OFFSETS[name])[0]
    return {
        "provider_type_id": u64("provider_type_id"),
        "schema": u64("runtime_schema_u64"),
        "authority": u64("capability_mask"),
        "effects": u64("effect_mask"),
        "call_abi_id": u64("abi_id"),
        "context_size": struct.unpack_from(
            "<I", raw, admission_wire.DESCRIPTOR_OFFSETS["context_size"]
        )[0],
        "content_digest": bytes.fromhex(declared[7:]),
        "contract_digest": raw[admission_wire.DESCRIPTOR_OFFSETS["contract_sha256"]:
                               admission_wire.DESCRIPTOR_OFFSETS["contract_sha256"] + 32],
        "prototype_digest": raw[
            admission_wire.DESCRIPTOR_OFFSETS["interface_sha256"]:
            admission_wire.DESCRIPTOR_OFFSETS["interface_sha256"] + 32
        ],
        "policy_generation": u64("policy_generation"),
        "policy_digest": raw[admission_wire.DESCRIPTOR_OFFSETS["policy_record_digest"]:
                             admission_wire.DESCRIPTOR_OFFSETS["policy_record_digest"] + 32],
        "host_policy_digest": raw[
            admission_wire.DESCRIPTOR_OFFSETS["host_policy_sha256"]:
            admission_wire.DESCRIPTOR_OFFSETS["host_policy_sha256"] + 32
        ],
    }


def descriptor_role_bytes(raw: bytes) -> dict[str, Any]:
    admission_wire.validate_component_descriptor(raw)
    def u64(name: str) -> int:
        return struct.unpack_from("<Q", raw, admission_wire.DESCRIPTOR_OFFSETS[name])[0]
    return {
        "provider_type_id": u64("provider_type_id"),
        "schema": u64("runtime_schema_u64"),
        "authority": u64("capability_mask"),
        "effects": u64("effect_mask"),
        "call_abi_id": u64("abi_id"),
        "context_size": struct.unpack_from(
            "<I", raw, admission_wire.DESCRIPTOR_OFFSETS["context_size"]
        )[0],
        "content_digest": bytes.fromhex(
            admission_wire.content_digest(raw)[7:]
        ),
        "contract_digest": raw[
            admission_wire.DESCRIPTOR_OFFSETS["contract_sha256"]:
            admission_wire.DESCRIPTOR_OFFSETS["contract_sha256"] + 32
        ],
        "prototype_digest": raw[
            admission_wire.DESCRIPTOR_OFFSETS["interface_sha256"]:
            admission_wire.DESCRIPTOR_OFFSETS["interface_sha256"] + 32
        ],
        "policy_generation": u64("policy_generation"),
        "policy_digest": raw[
            admission_wire.DESCRIPTOR_OFFSETS["policy_record_digest"]:
            admission_wire.DESCRIPTOR_OFFSETS["policy_record_digest"] + 32
        ],
        "host_policy_digest": raw[
            admission_wire.DESCRIPTOR_OFFSETS["host_policy_sha256"]:
            admission_wire.DESCRIPTOR_OFFSETS["host_policy_sha256"] + 32
        ],
    }


def btf_id(bpftool: pathlib.Path, vmlinux: pathlib.Path, name: str) -> int:
    text = subprocess.run([str(bpftool), "btf", "dump", "file", str(vmlinux),
                           "format", "raw"], check=True, text=True,
                          stdout=subprocess.PIPE).stdout
    matches = re.findall(r"^\[(\d+)\] FUNC '%s' " % re.escape(name), text, re.M)
    if len(matches) != 1:
        fail(f"cannot resolve unique kfunc BTF id for {name}")
    return int(matches[0])


def audit_program(obj: pathlib.Path, section_name: str, map_symbol: str,
                  kfuncs: dict[str, int]) -> dict[str, Any]:
    parsed = elf_audit.parse_elf(obj)
    section = parsed["section_by_name"].get(section_name)
    if not section or not section["size"] or section["size"] % 8:
        fail("missing executor-root BPF program section")
    image = bytearray(parsed["data"][section["offset"]:section["offset"] + section["size"]])
    relocations = [item for item in parsed["relocations"]
                   if item["target_index"] == section["index"]]
    seen: set[str] = set()
    for relocation in relocations:
        offset, kind, symbol = relocation["offset"], relocation["type"], relocation["symbol"]
        if offset % 8 or offset >= len(image) or symbol in seen:
            fail("invalid or duplicate executor-root relocation")
        seen.add(symbol)
        if symbol == map_symbol and kind == 1:
            if offset + 16 > len(image):
                fail("truncated map relocation")
            image[offset + 1] = (1 << 4) | (image[offset + 1] & 0xf)
            struct.pack_into("<i", image, offset + 4, 0)
            struct.pack_into("<i", image, offset + 12, 0)
        elif symbol in kfuncs and kind == 10:
            image[offset + 1] = (2 << 4) | (image[offset + 1] & 0xf)
            struct.pack_into("<i", image, offset + 4, kfuncs[symbol])
        else:
            fail(f"unsupported executor-root relocation {symbol}/{kind}")
    if seen != {map_symbol, *kfuncs}:
        fail("executor-root program relocation set is incomplete")
    return {"elf_sha256": digest(obj.read_bytes()), "instructions": len(image) // 8,
            "kfunc_btf_ids": kfuncs, "load_image_sha256": digest(image)}


def audit_mapless_program(obj: pathlib.Path, section_name: str) -> dict[str, Any]:
    parsed = elf_audit.parse_elf(obj)
    section = parsed["section_by_name"].get(section_name)
    if not section or not section["size"] or section["size"] % 8:
        fail("missing mapless component BPF program section")
    relocations = [item for item in parsed["relocations"]
                   if item["target_index"] == section["index"]]
    if relocations:
        fail("mapless component program carries an unresolved relocation")
    image = parsed["data"][section["offset"]:section["offset"] + section["size"]]
    return {"elf_sha256": digest(obj.read_bytes()), "instructions": len(image) // 8,
            "load_image_sha256": digest(image)}


def source_component_package(package: pathlib.Path,
                             vmlinux: pathlib.Path) -> dict[str, Any]:
    if (not package.is_dir() or package.is_symlink() or
            not vmlinux.is_file() or vmlinux.is_symlink()):
        fail("source component package and vmlinux must be regular inputs")
    manifest_path = package / "source-component.manifest.json"
    if not manifest_path.is_file() or manifest_path.is_symlink():
        fail("source component package manifest is absent")
    manifest = load(manifest_path)
    exact_keys(manifest, {"artifact_kind", "artifacts", "component_id",
                          "counts", "coverage", "format_version", "inputs",
                          "kbuild_context", "tools", "whole_image_reconciliation"},
               "source component manifest")
    if (manifest_path.read_bytes() != canonical(manifest) or
            manifest["artifact_kind"] != "ebpfos-source-component-package" or
            manifest["format_version"] != 1):
        fail("source component package identity mismatch")
    artifacts = manifest["artifacts"]
    if not isinstance(artifacts, dict) or not artifacts:
        fail("source component artifact set is empty")
    expected = {"source-component.manifest.json", *artifacts}
    entries = list(package.iterdir())
    actual = {path.name for path in entries}
    if (actual != expected or
            any(not path.is_file() or path.is_symlink() for path in entries)):
        fail("source component package file closure mismatch")
    artifact_bytes: dict[str, bytes] = {}
    for name, record in artifacts.items():
        if (not isinstance(name, str) or "/" in name or name in ("", ".", "..") or
                not isinstance(record, dict)):
            fail("source component artifact name is unsafe")
        exact_keys(record, {"bytes", "sha256"}, f"source artifact {name}")
        data = (package / name).read_bytes()
        if (not isinstance(record["bytes"], int) or record["bytes"] != len(data) or
                record["sha256"] != digest(data)):
            fail(f"source component artifact mismatch: {name}")
        artifact_bytes[name] = data
    required = {"contract.json", "provider.ll", "source-component.bpf.o",
                "source-component.generated.h"}
    if not required <= set(artifact_bytes):
        fail("source component runtime artifact closure is incomplete")
    inputs = manifest["inputs"]
    if (not isinstance(inputs, dict) or
            inputs.get("kernel_vmlinux_sha256") != digest(vmlinux.read_bytes())):
        fail("source component package/vmlinux identity mismatch")
    counts = manifest["counts"]
    coverage = manifest["coverage"]
    if (not isinstance(counts, dict) or not isinstance(coverage, dict) or
            counts.get("unknown") != 0 or counts.get("imports") != 0 or
            counts.get("globals") != 0 or
            coverage.get("classification_complete") is not True or
            coverage.get("native_fallback") != 0):
        fail("source component is not a closed mapless provider")
    contract_value = json.loads(artifact_bytes["contract.json"])
    if not isinstance(contract_value, dict):
        fail("source component contract is not an object")
    exact_keys(contract_value, {"artifact_kind", "authority", "capabilities",
                                "component_id", "dispatch", "effects", "exports",
                                "format_version", "implementation", "imports",
                                "state_schema"}, "source component contract")
    if (artifact_bytes["contract.json"] != canonical(contract_value) or
            contract_value["artifact_kind"] != "ebpfos-generated-component-contract" or
            contract_value["format_version"] != 1 or
            contract_value["component_id"] != manifest["component_id"] or
            contract_value["implementation"] != "canonical-bpf" or
            contract_value["imports"] or contract_value["state_schema"] or
            contract_value["capabilities"] != ["compute.scalar"] or
            contract_value["effects"] != ["compute.pure"]):
        fail("source component contract is not the supported bottom-lattice profile")
    dispatch = contract_value["dispatch"]
    call = dispatch.get("component_call") if isinstance(dispatch, dict) else None
    if not isinstance(call, dict):
        fail("source component call contract is absent")
    required_call = {"abi", "argument_encoding", "context_size", "interface_sha256",
                     "methods", "program", "provider_ir_sha256", "provider_type_id",
                     "publication", "result_encoding", "runtime_schema_u64",
                     "section", "subprogram_strategy"}
    if set(call) != required_call:
        fail("source component call contract fields differ")
    methods = call["methods"]
    if (call["abi"] != "ebpfos-component-call-frame-v1" or
            call["context_size"] != COMPONENT_CONTEXT_SIZE or
            call["argument_encoding"] != "little-endian-u64-slots" or
            call["result_encoding"] != "little-endian-u64" or
            call["publication"] != "executor-root-generated-binding-required" or
            call["provider_ir_sha256"] != digest(artifact_bytes["provider.ll"]) or
            not isinstance(call["provider_type_id"], int) or
            not call["provider_type_id"] or
            not isinstance(call["runtime_schema_u64"], int) or
            not call["runtime_schema_u64"] or
            not isinstance(methods, list) or not methods):
        fail("source component call contract is invalid")
    previous = 0
    for index, method in enumerate(methods):
        if not isinstance(method, dict):
            fail("source component method is not an object")
        exact_keys(method, {"input_bytes", "method_id", "output_bytes", "signature"},
                   f"source component method {index}")
        method_id = method["method_id"]
        if (not isinstance(method_id, int) or method_id <= previous or
                method_id > 0xffffffff or
                not isinstance(method["input_bytes"], int) or
                method["input_bytes"] < 0 or
                method["input_bytes"] > 128 or
                method["input_bytes"] % 8 or method["output_bytes"] != 8):
            fail("source component methods are not canonical portal methods")
        previous = method_id
    interface = {name: call[name] for name in
                 ("abi", "context_size", "argument_encoding",
                  "result_encoding", "methods")}
    if call["interface_sha256"] != digest(canonical(interface)):
        fail("source component interface digest mismatch")
    object_path = package / "source-component.bpf.o"
    program = audit_mapless_program(object_path, call["section"])
    if program["elf_sha256"] != artifacts["source-component.bpf.o"]["sha256"]:
        fail("source component ELF identity mismatch")
    role_seed = hashlib.sha256(
        b"eBPFOS-source-component-role-v1\0" +
        contract_value["component_id"].encode("utf-8") + b"\0" +
        bytes.fromhex(call["interface_sha256"][7:])
    ).digest()
    role_type = int.from_bytes(role_seed[:8], "little") or 1
    return {"manifest": manifest, "contract": contract_value, "call": call,
            "program": program, "role_type": role_type,
            "package": package, "object": object_path}


def source_graph_package(package: pathlib.Path,
                         vmlinux: pathlib.Path) -> dict[str, Any]:
    """Validate one exact generated multi-TU provider/import package."""
    if (not package.is_dir() or package.is_symlink() or
            not vmlinux.is_file() or vmlinux.is_symlink()):
        fail("source graph package and vmlinux must be regular inputs")
    manifest_path = package / "source-graph.manifest.json"
    manifest = load(manifest_path)
    exact_keys(manifest, {"artifact_kind", "artifacts", "boundary", "caller",
                          "counts", "edge", "format_version", "graph_id",
                          "import", "inputs", "provider", "runtime_vectors",
                          "whole_image_reconciliation"},
               "source graph package manifest")
    if (manifest_path.read_bytes() != canonical(manifest) or
            manifest["artifact_kind"] != "ebpfos-source-component-graph-package" or
            manifest["format_version"] != 1):
        fail("source graph package identity mismatch")
    artifacts = manifest["artifacts"]
    if not isinstance(artifacts, dict) or not artifacts:
        fail("source graph package artifact set is empty")
    entries = list(package.iterdir())
    if ({item.name for item in entries} != {"source-graph.manifest.json", *artifacts} or
            any(not item.is_file() or item.is_symlink() for item in entries)):
        fail("source graph package file closure mismatch")
    artifact_bytes: dict[str, bytes] = {}
    for name, record in artifacts.items():
        if (not isinstance(name, str) or not name or "/" in name or
                not isinstance(record, dict)):
            fail("source graph artifact name is unsafe")
        exact_keys(record, {"bytes", "sha256"}, f"source graph artifact {name}")
        data = (package / name).read_bytes()
        if (record["bytes"] != len(data) or record["sha256"] != digest(data)):
            fail(f"source graph artifact mismatch: {name}")
        artifact_bytes[name] = data
    required = {"provider.bpf.o", "caller.bpf.o", "provider.contract.json",
                "caller.contract.json", "source-graph.generated.h"}
    if not required <= set(artifact_bytes):
        fail("source graph runtime artifact closure is incomplete")
    inputs = manifest["inputs"]
    counts = manifest["counts"]
    boundary = manifest["boundary"]
    test_oracle = boundary.get("test_oracle") \
        if isinstance(boundary, dict) else None
    if (not isinstance(inputs, dict) or
            inputs.get("kernel_vmlinux_sha256") != digest(vmlinux.read_bytes()) or
            not isinstance(counts, dict) or counts != {
                "translation_units": 2, "selected_functions": 2,
                "canonical_bpf": 2, "generated_imports": 1,
                "koperation": 0, "unknown": 0,
                "remaining_tu_entities_closed": False,
            } or not isinstance(boundary, dict) or
            boundary.get("native_fallback") != 0 or
            boundary.get("x86_instruction_lifter") != "audit-only-not-used" or
            boundary.get("whole_tu_claim") is not False or
            boundary.get("hot_replacement_claim") is not False or
            not isinstance(test_oracle, dict) or
            set(test_oracle) != {"iterations", "kind"} or
            test_oracle.get("kind") != "canonical-bpf-bounded-pacing" or
            not isinstance(test_oracle.get("iterations"), int) or
            not 1 <= test_oracle["iterations"] <= 65536):
        fail("source graph runtime boundary is invalid")
    contracts = {
        name: json.loads(artifact_bytes[f"{name}.contract.json"])
        for name in ("provider", "caller")
    }
    for name, value in contracts.items():
        if (artifact_bytes[f"{name}.contract.json"] != canonical(value) or
                not isinstance(value, dict)):
            fail(f"source graph {name} contract is not canonical")
        exact_keys(value, {"artifact_kind", "authority", "capabilities",
                           "component_id", "dispatch", "effects", "exports",
                           "format_version", "implementation", "imports",
                           "state_schema"}, f"source graph {name} contract")
        call = value.get("dispatch", {}).get("component_call") \
            if isinstance(value.get("dispatch"), dict) else None
        if (value["artifact_kind"] != "ebpfos-generated-component-contract" or
                value["format_version"] != 1 or
                value["implementation"] != "canonical-bpf" or
                value["state_schema"] or
                value["capabilities"] != ["compute.scalar"] or
                value["effects"] != ["compute.pure"] or
                not isinstance(call, dict) or
                call.get("abi") != "ebpfos-component-call-frame-v1" or
                call.get("context_size") != COMPONENT_CONTEXT_SIZE or
                not isinstance(call.get("methods"), list) or
                len(call["methods"]) != 1):
            fail(f"source graph {name} contract is outside the scalar profile")
    provider_contract = contracts["provider"]
    caller_contract = contracts["caller"]
    provider_call = provider_contract["dispatch"]["component_call"]
    caller_call = caller_contract["dispatch"]["component_call"]
    binding = manifest["import"]
    if (provider_contract["imports"] or len(caller_contract["imports"]) != 1 or
            caller_contract["imports"][0] != binding or
            binding.get("contract_sha256") != artifacts["provider.contract.json"]["sha256"] or
            binding.get("interface_sha256") != provider_call.get("interface_sha256") or
            binding.get("provider_type_id") != provider_call.get("provider_type_id") or
            binding.get("runtime_schema_u64") != provider_call.get("runtime_schema_u64") or
            binding.get("method_id") != provider_call["methods"][0].get("method_id") or
            manifest["provider"].get("role_type") != binding.get("role_type")):
        fail("source graph import/provider binding differs")
    provider_object = package / "provider.bpf.o"
    provider_program = audit_mapless_program(provider_object, provider_call["section"])
    recorded_program = manifest["provider"].get("program")
    if (not isinstance(recorded_program, dict) or
            any(recorded_program.get(field) != provider_program[field]
                for field in ("elf_sha256", "instructions", "load_image_sha256")) or
            recorded_program.get("section") != provider_call["section"] or
            recorded_program.get("relocations") != []):
        fail("source graph provider program identity differs")
    vectors = manifest["runtime_vectors"]
    if (not isinstance(vectors, list) or not vectors or
            any(not isinstance(item, dict) or set(item) != {
                    "args", "caller_method_id", "expected", "provider_method_id"
                } or item["caller_method_id"] !=
                    caller_call["methods"][0]["method_id"] or
                item["provider_method_id"] != provider_call["methods"][0]["method_id"]
                for item in vectors)):
        fail("source graph runtime vectors are malformed")
    provider_source = {
        "manifest": {"artifacts": {"contract.json":
            artifacts["provider.contract.json"]}},
        "contract": provider_contract, "call": provider_call,
        "program": provider_program, "role_type": binding["role_type"],
        "package": package, "object": provider_object,
    }
    return {"manifest": manifest, "package": package,
            "provider": provider_source, "caller_contract": caller_contract,
            "caller_call": caller_call, "caller_object": package / "caller.bpf.o",
            "binding": binding, "vectors": vectors,
            "test_hold_iterations": test_oracle["iterations"]}


def source_state_package(package: pathlib.Path,
                         vmlinux: pathlib.Path) -> dict[str, Any]:
    """Validate one exact source/LLVM typed read-only arena package."""
    if (not package.is_dir() or package.is_symlink() or
            not vmlinux.is_file() or vmlinux.is_symlink()):
        fail("source state package and vmlinux must be regular inputs")
    manifest_path = package / "source-state.manifest.json"
    manifest = load(manifest_path)
    exact_keys(manifest, {"artifact_kind", "artifacts", "boundary", "caller",
                          "component_id", "counts", "format_version", "import",
                          "inputs", "interface", "kbuild_context", "program",
                          "role_type", "runtime_vectors", "state_schema"},
               "source state package manifest")
    if (manifest_path.read_bytes() != canonical(manifest) or
            manifest["artifact_kind"] != "ebpfos-source-state-component-package" or
            manifest["format_version"] != 2):
        fail("source state package identity mismatch")
    artifacts = manifest["artifacts"]
    entries = list(package.iterdir())
    if (not isinstance(artifacts, dict) or not artifacts or
            {item.name for item in entries} != {"source-state.manifest.json", *artifacts} or
            any(not item.is_file() or item.is_symlink() for item in entries)):
        fail("source state package file closure mismatch")
    artifact_bytes: dict[str, bytes] = {}
    for name, record in artifacts.items():
        if (not isinstance(name, str) or not name or "/" in name or
                not isinstance(record, dict)):
            fail("source state artifact name is unsafe")
        exact_keys(record, {"bytes", "sha256"}, f"source state artifact {name}")
        data = (package / name).read_bytes()
        if record["bytes"] != len(data) or record["sha256"] != digest(data):
            fail(f"source state artifact mismatch: {name}")
        artifact_bytes[name] = data
    required = {"caller.bpf.o", "caller.contract.json", "contract.json",
                "source-state.bpf.o", "source-state.generated.h", "state-arena.bin"}
    if not required <= set(artifact_bytes):
        fail("source state runtime artifact closure is incomplete")
    if manifest["inputs"].get("kernel_vmlinux_sha256") != digest(vmlinux.read_bytes()):
        fail("source state package/vmlinux identity mismatch")
    if (manifest["counts"] != {"canonical_bpf_programs": 2,
            "generated_imports": 1, "selected_globals": 1,
            "state_arenas": 1, "unknown": 0} or
            manifest["boundary"].get("native_fallback") != 0 or
            manifest["boundary"].get("x86_instruction_lifter") !=
                "audit-only-not-used" or
            manifest["boundary"].get("hot_replacement_claim") is not False):
        fail("source state runtime boundary is invalid")
    contract = json.loads(artifact_bytes["contract.json"])
    caller_contract = json.loads(artifact_bytes["caller.contract.json"])
    if (artifact_bytes["contract.json"] != canonical(contract) or
            artifact_bytes["caller.contract.json"] != canonical(caller_contract)):
        fail("source state contracts are not canonical")
    for label, value in (("provider", contract), ("caller", caller_contract)):
        exact_keys(value, {"artifact_kind", "authority", "capabilities",
                           "component_id", "dispatch", "effects", "exports",
                           "format_version", "implementation", "imports",
                           "state_schema"}, f"source state {label} contract")
        if (value["artifact_kind"] != "ebpfos-generated-component-contract" or
                value["format_version"] != 1 or
                value["implementation"] != "canonical-bpf"):
            fail(f"source state {label} contract identity differs")
    call = contract["dispatch"].get("component_call")
    caller_call = caller_contract["dispatch"].get("component_call")
    state = manifest["state_schema"]
    map_record = state.get("map") if isinstance(state, dict) else None
    if (contract["imports"] or contract["state_schema"] != [state] or
            contract["capabilities"] != ["state.read"] or
            contract["effects"] != ["map.lookup", "state.read"] or
            not isinstance(call, dict) or
            {name: value for name, value in call.items()
             if name not in {"program", "section"}} != manifest["interface"] or
            not isinstance(map_record, dict) or
            map_record.get("flags") != ["frozen-before-load", "readonly-program",
                                         "exclusive-program-owner"] or
            map_record.get("type") != "array" or map_record.get("key_bytes") != 4 or
            map_record.get("max_entries") != 1 or
            map_record.get("symbol") != "ebpfos_source_state_arena" or
            map_record.get("value_bytes") != len(artifact_bytes["state-arena.bin"]) or
            state.get("initializer_sha256") != digest(artifact_bytes["state-arena.bin"])):
        fail("source state provider resource contract differs")
    binding = manifest["import"]
    if (caller_contract["state_schema"] or caller_contract["imports"] != [binding] or
            caller_contract["capabilities"] != ["state.read"] or
            caller_contract["effects"] != ["map.lookup", "state.read"] or
            not isinstance(caller_call, dict) or
            {name: value for name, value in caller_call.items()
             if name not in {"program", "section"}} !=
                manifest["caller"].get("interface") or
            binding.get("contract_sha256") != artifacts["contract.json"]["sha256"] or
            binding.get("interface_sha256") != call.get("interface_sha256") or
            binding.get("provider_type_id") != call.get("provider_type_id") or
            binding.get("runtime_schema_u64") != call.get("runtime_schema_u64") or
            binding.get("method_id") != call["methods"][0].get("method_id") or
            binding.get("role_type") != manifest["role_type"]):
        fail("source state caller/import binding differs")
    provider_object = package / "source-state.bpf.o"
    program = audit_stateful_program(provider_object, call["section"],
                                     map_record["symbol"])
    if (manifest["program"].get("elf_sha256") != program["elf_sha256"] or
            manifest["program"].get("load_image_sha256") !=
                program["load_image_sha256"] or
            manifest["program"].get("program", {}).get("instructions") !=
                program["instructions"]):
        fail("source state provider program identity differs")
    vectors = manifest["runtime_vectors"]
    if (not isinstance(vectors, list) or not vectors or
            any(not isinstance(item, dict) or set(item) != {"expected", "index"}
                for item in vectors)):
        fail("source state runtime vectors are malformed")
    return {"manifest": manifest, "package": package, "contract": contract,
            "call": call, "program": program, "role_type": manifest["role_type"],
            "object": provider_object, "caller_contract": caller_contract,
            "caller_call": caller_call, "caller_object": package / "caller.bpf.o",
            "binding": binding, "vectors": vectors,
            "state_resource": {"image": artifact_bytes["state-arena.bin"],
                               "map": map_record}}


def audit_stateful_program(obj: pathlib.Path, section_name: str,
                           map_symbol: str) -> dict[str, Any]:
    parsed = elf_audit.parse_elf(obj)
    section = parsed["section_by_name"].get(section_name)
    if not section or not section["size"] or section["size"] % 8:
        fail("missing stateful component BPF program section")
    image = bytearray(parsed["data"][section["offset"]:
                                     section["offset"] + section["size"]])
    relocations = [item for item in parsed["relocations"]
                   if item["target_index"] == section["index"]]
    if len(relocations) != 1:
        fail("stateful component must have one exact map relocation")
    relocation = relocations[0]
    offset = relocation["offset"]
    if (relocation["type"] != 1 or relocation["symbol"] != map_symbol or
            offset % 8 or offset + 16 > len(image)):
        fail("stateful component map relocation identity mismatch")
    image[offset + 1] = (1 << 4) | (image[offset + 1] & 0xf)
    struct.pack_into("<i", image, offset + 4, 0)
    struct.pack_into("<i", image, offset + 12, 0)
    return {
        "elf_sha256": digest(obj.read_bytes()),
        "instructions": len(image) // 8,
        "load_image_sha256": digest(image),
        "section": section_name,
        "map_symbol": map_symbol,
    }


def audit_kprog_component(obj: pathlib.Path, section_name: str,
                          symbol: str, btf_id_value: int,
                          expected_payload: int,
                          expected_proof: bytes) -> dict[str, Any]:
    parsed = elf_audit.parse_elf(obj)
    section = parsed["section_by_name"].get(section_name)
    if not section or not section["size"] or section["size"] % 8:
        fail("missing hardware-root component program section")
    image = bytearray(parsed["data"][section["offset"]:
                                           section["offset"] + section["size"]])
    relocations = [item for item in parsed["relocations"]
                   if item["target_index"] == section["index"]]
    if len(relocations) != 1:
        fail("hardware-root component must have one KOperation relocation")
    relocation = relocations[0]
    offset = relocation["offset"]
    if (relocation["type"] != 10 or relocation["symbol"] != symbol or
            offset < 8 or offset % 8 or offset + 8 > len(image)):
        fail("hardware-root KOperation relocation identity mismatch")
    sidecar = image[offset - 8:offset]
    code, registers, sidecar_offset, immediate = struct.unpack("<BBhi", sidecar)
    payload_value = ((immediate & 0xffffffff) << 20) | \
        ((sidecar_offset & 0xffff) << 4) | (registers & 0xf)
    call = image[offset:offset + 8]
    if (code != 0xb7 or registers >> 4 != 3 or
            payload_value != expected_payload or call[0] != 0x85 or
            call[1] >> 4 != 1 or any(call[2:4]) or
            struct.unpack_from("<i", call, 4)[0] != -1):
        fail("hardware-root KOperation pair is not canonical")
    if not expected_proof or len(expected_proof) % 8:
        fail("hardware-root proof expansion is malformed")
    verifier_image = image[:offset - 8] + expected_proof + image[offset + 8:]
    return {"elf_sha256": digest(obj.read_bytes()),
            "instructions": len(image) // 8,
            "kfunc_btf_ids": {symbol: btf_id_value},
            "load_image_sha256": digest(verifier_image),
            "payload": f"0x{expected_payload:016x}"}


def hardware_component_descriptor(host_digest: bytes, program: dict[str, Any],
                                  predecessor: dict[str, Any],
                                  role: dict[str, Any],
                                  contract_wire: bytes) -> bytes:
    capability = int(role["capability_mask"], 16)
    effect = int(role["effect_mask"], 16)
    role_contract = {
        name: value for name, value in role.items()
        if name not in {"index", "semantic_operation", "semantic_sha256"}
    }
    result = bytearray(make_component_call_descriptor(
        host_digest, program, predecessor, 1, contract_wire,
    ))

    def put_u64(name: str, value: int) -> None:
        struct.pack_into("<Q", result, admission_wire.DESCRIPTOR_OFFSETS[name], value)

    component_id = hashlib.sha256(
        b"eBPFOS-hardware-root-component-v1\0" +
        role["semantic_sha256"]
    ).digest()[:16]
    result[admission_wire.DESCRIPTOR_OFFSETS["component_id"]:
           admission_wire.DESCRIPTOR_OFFSETS["component_id"] + 16] = component_id
    put_u64("provider_type_id", int(role["provider_type_id"], 16))
    put_u64("transition_id", int.from_bytes(component_id[:8], "little") or 1)
    put_u64("runtime_schema_u64", int(role["runtime_schema"], 16))
    put_u64("capability_mask", capability)
    put_u64("effect_mask", effect)
    bindings = {
        "contract_sha256": hashlib.sha256(
            b"eBPFOS-hardware-root-contract-v1\0" + canonical(role_contract)
        ).digest(),
        "interface_sha256": hashlib.sha256(
            b"eBPFOS-component-call-frame-v1\0"
        ).digest(),
        "authority_sha256": hardware_root_gen.semantic_set_sha256(
            role, capability, effect
        ),
        "abstract_schema_sha256": hashlib.sha256(
            b"eBPFOS-hardware-root-abstract-v1\0" + role["id"].encode()
        ).digest(),
        "concrete_schema_sha256": hashlib.sha256(
            b"eBPFOS-component-call-frame-v1\0"
        ).digest(),
    }
    for name, value in bindings.items():
        offset = admission_wire.DESCRIPTOR_OFFSETS[name]
        result[offset:offset + 32] = value
    wire = bytes(result)
    admission_wire.validate_component_descriptor(wire)
    return wire


def audit_portal_provider(command: argparse.Namespace, obj: pathlib.Path,
                          baseline: dict[str, Any]) -> dict[str, Any]:
    provider = {
        "name": "executor-portal-bounded-test-provider",
        "program": {
            "section": "syscall/ebpfos_executor_portal_test_provider",
            "symbol": "ebpfos_executor_portal_test_provider",
        },
        "maps": [{
            **baseline["maps"][0],
            "symbol": "ebpfos_executor_portal_test_state",
        }],
        "allowed_helpers": baseline["helpers"],
        "derived_effects": baseline["derived_effects"],
        "max_static_instructions": baseline["policy_static_instruction_limit"],
    }
    return elf_audit.audit_bpf_object(
        obj, provider, baseline["btf_context"],
        command.bpftool, pathlib.Path("/"),
    )


def manifest_bytes(value: dict[str, Any], roles: list[dict[str, Any]]) -> bytes:
    result = bytearray(MANIFEST_SIZE)
    authority = 0
    struct.pack_into("<IIQQ", result, 0, 1, len(roles), value["object_id_u64"], 0)
    for index, role in enumerate(roles):
        authority |= role["authority"]
        offset = 24 + index * MANIFEST_ROLE_SIZE
        struct.pack_into("<QQQQ", result, offset, role["role_type"],
                         role["provider_type_id"], role["schema"], role["authority"])
        result[offset + 32:offset + 64] = role["content_digest"]
        result[offset + 64:offset + 96] = role["contract_digest"]
    struct.pack_into("<Q", result, 16, authority)
    result[-32:] = bytes.fromhex(value["platform_sha256"][7:])
    return bytes(result)


def portal_provider_map(variant: int) -> tuple[bytes, bytes, str]:
    value_size = 1056
    max_entries = 32770
    visible = 1024
    if variant not in (1, 2):
        fail("portal provider variant is unsupported")
    data = bytes(index & 0xff for index in range(visible))
    checksum = 0xcbf29ce484222325
    for byte in data:
        checksum = ((checksum ^ byte) * 0x100000001b3) & ((1 << 64) - 1)
    metadata = bytearray(value_size)
    struct.pack_into(
        "<QQQQQQQQ", metadata, 0, 0x32564F5346504245,
        0xEEE4A07CB179AEE4, variant, variant, 2,
        visible, visible, visible,
    )
    extent = bytearray(value_size)
    struct.pack_into("<QQQII", extent, 0, 0, checksum, 1, visible, 1)
    extent[32:32 + visible] = data
    image_hash = hashlib.sha256()
    image_hash.update(metadata)
    image_hash.update(extent)
    zero = bytes(value_size)
    for _ in range(max_entries - 2):
        image_hash.update(zero)
    return bytes(metadata + extent), image_hash.digest(), digest(data)


def provider_successor_descriptor(base: bytes, predecessor: dict[str, Any],
                                  map_digest: bytes, version: int,
                                  program: dict[str, Any],
                                  policy_generation: int | None = None,
                                  policy_digest: bytes | None = None) -> bytes:
    descriptor = bytearray(base)
    struct.pack_into("<Q", descriptor,
                     admission_wire.DESCRIPTOR_OFFSETS["component_version"],
                     version)
    struct.pack_into(
        "<Q", descriptor,
        admission_wire.DESCRIPTOR_OFFSETS["predecessor_policy_generation"],
        predecessor["policy_generation"],
    )
    offset = admission_wire.DESCRIPTOR_OFFSETS["predecessor_policy_digest"]
    descriptor[offset:offset + 32] = predecessor["policy_digest"]
    offset = admission_wire.DESCRIPTOR_OFFSETS["predecessor_content_digest"]
    descriptor[offset:offset + 32] = predecessor["content_digest"]
    if (policy_generation is None) != (policy_digest is None):
        fail("provider successor policy identity is partial")
    if policy_generation is not None:
        struct.pack_into(
            "<Q", descriptor,
            admission_wire.DESCRIPTOR_OFFSETS["policy_generation"],
            policy_generation,
        )
        offset = admission_wire.DESCRIPTOR_OFFSETS["policy_record_digest"]
        descriptor[offset:offset + 32] = policy_digest
    offset = admission_wire.DESCRIPTOR_OFFSETS["initial_map_sha256"]
    descriptor[offset:offset + 32] = map_digest
    offset = admission_wire.DESCRIPTOR_OFFSETS["attested_elf_sha256"]
    descriptor[offset:offset + 32] = bytes.fromhex(program["elf_sha256"][7:])
    offset = admission_wire.DESCRIPTOR_OFFSETS["load_image_sha256"]
    descriptor[offset:offset + 32] = bytes.fromhex(
        program["load_image_sha256"][7:]
    )
    struct.pack_into(
        "<I", descriptor,
        admission_wire.DESCRIPTOR_OFFSETS["exact_insn_count"],
        program["program"]["instructions"],
    )
    result = bytes(descriptor)
    admission_wire.validate_component_descriptor(result)
    return result


def make_descriptor(host_digest: bytes, program: dict[str, Any],
                    map_bytes: bytes, predecessor: dict[str, Any], request_size: int,
                    contract_wire: bytes, *, policy_generation: int | None = None,
                    policy_digest: bytes | None = None) -> bytes:
    map_digest = hashlib.sha256(map_bytes).digest()
    identity = hashlib.sha256(contract_wire).digest()
    resource = {"kind": admission_wire.RESOURCE_KIND_ARRAY_MAP, "flags": MAP_FLAGS,
                "map_type": 2, "key_size": 4, "value_size": MANIFEST_SIZE,
                "max_entries": 1, "map_flags": 0, "map_extra": 0,
                "logical_bytes": 4 + MANIFEST_SIZE, "canonical_bytes": MANIFEST_SIZE}
    if (policy_generation is None) != (policy_digest is None):
        fail("publisher policy identity is partial")
    fields = {
        "flags": admission_wire.DESCRIPTOR_FLAG_TEST_ONLY, "domain": DOMAIN,
        "use": USE, "code_format": admission_wire.CODE_FORMAT_BPF_ELF,
        "verifier_profile": PROFILE, "realm_id": bytes.fromhex("44306f2b7acc4442b4ea2e690c9e18d5"),
        "policy_generation": (predecessor["policy_generation"]
                              if policy_generation is None else policy_generation),
        "policy_record_digest": (predecessor["policy_digest"]
                                 if policy_digest is None else policy_digest),
        "host_policy_sha256": host_digest, "component_id": COMPONENT_ID,
        "component_version": 1, "provider_type_id": PUBLISHER_TYPE, "transition_id": 1,
        "predecessor_policy_generation": predecessor["policy_generation"],
        "predecessor_policy_digest": predecessor["policy_digest"],
        "predecessor_content_digest": predecessor["content_digest"],
        "contract_sha256": identity, "interface_sha256": hashlib.sha256(b"executor-root-interface-v1").digest(),
        "authority_sha256": hashlib.sha256(b"executor-root-authority-v1").digest(),
        "abstract_schema_sha256": hashlib.sha256(b"executor-root-abstract-v1").digest(),
        "concrete_schema_sha256": hashlib.sha256(b"executor-root-manifest-v1").digest(),
        "attested_elf_sha256": bytes.fromhex(program["elf_sha256"][7:]),
        "load_image_sha256": bytes.fromhex(program["load_image_sha256"][7:]),
        "initial_map_sha256": map_digest, "abi_id": ABI_ID, "abi_version": 1,
        "context_size": request_size, "runtime_schema_u64": MANIFEST_SCHEMA,
        "capability_mask": PUBLISH_BIT, "effect_mask": PUBLISH_BIT,
        "prog_type": admission_wire.BPF_PROG_TYPE_SYSCALL, "semantic_prog_flags": META_FLAGS,
        "exact_insn_count": program["instructions"], "max_verified_insns": 1_000_000,
        "max_stack_depth": 512, "max_ctx_offset": request_size, "max_tail_calls": 0,
        "max_call_bytes": request_size, "resource": resource,
    }
    return admission_wire.pack_component_descriptor(fields)


def import_manifest_bytes(value: dict[str, Any], role: dict[str, Any],
                          mutation: str | None = None, *,
                          method_id: int = IMPORT_METHOD_READ,
                          discriminator_offset: int = 0,
                          discriminator_size: int = 4,
                          discriminator_value: int = 1,
                          discriminator_mask: int = 0xffffffff) -> bytes:
    return import_manifest_set_bytes(value, [{
        "role": role,
        "method_id": method_id,
        "discriminator_offset": discriminator_offset,
        "discriminator_size": discriminator_size,
        "discriminator_value": discriminator_value,
        "discriminator_mask": discriminator_mask,
    }], mutation)


def import_manifest_set_bytes(value: dict[str, Any],
                              bindings: list[dict[str, Any]],
                              mutation: str | None = None) -> bytes:
    if not bindings or len(bindings) > IMPORT_MAX:
        fail("import manifest has invalid cardinality")
    entries = []
    for binding in bindings:
        exact_keys(binding, {"role", "method_id", "discriminator_offset",
                             "discriminator_size", "discriminator_value",
                             "discriminator_mask"}, "import binding")
        entry = dict(binding["role"])
        entry.update({name: binding[name] for name in binding if name != "role"})
        entries.append(entry)
    entries.sort(key=lambda item: (item["role_type"], item["method_id"]))
    if len({(item["role_type"], item["method_id"]) for item in entries}) != len(entries):
        fail("import manifest has duplicate role/method binding")
    entry = entries[0]
    if mutation == "abi":
        entry["call_abi_id"] ^= 1
    elif mutation == "context":
        entry["context_size"] -= 8
    elif mutation == "schema":
        entry["schema"] ^= 1
    elif mutation == "contract":
        entry["contract_digest"] = bytes([entry["contract_digest"][0] ^ 1]) + \
            entry["contract_digest"][1:]
    elif mutation is not None:
        fail(f"unknown import-manifest mutation: {mutation}")
    result = bytearray(IMPORT_MANIFEST_SIZE)
    provenance = hashlib.sha256(
        b"eBPFOS-executor-import-manifest-v1\0" +
        bytes.fromhex(value["platform_sha256"][7:])
    ).digest()
    authority = 0
    effects = 0
    for item in entries:
        authority |= item["authority"]
        effects |= item["effects"]
    struct.pack_into("<IIIIQQ", result, 0, 1, len(entries), 0, 0,
                     authority, effects)
    result[32:64] = provenance
    for index, item in enumerate(entries):
        offset = 64 + index * IMPORT_ENTRY_SIZE
        struct.pack_into(
            "<QQQQQQQII", result, offset, value["object_id_u64"],
            item["role_type"], item["provider_type_id"], item["schema"],
            item["authority"], item["effects"], item["call_abi_id"],
            item["context_size"], 0,
        )
        struct.pack_into(
            "<IIIIQQ", result, offset + 64, item["method_id"],
            item["discriminator_offset"], item["discriminator_size"], 0,
            item["discriminator_value"], item["discriminator_mask"])
        result[offset + 96:offset + 128] = item["contract_digest"]
        result[offset + 128:offset + 160] = item["prototype_digest"]
    return bytes(result)


def make_caller_descriptor(host_digest: bytes, program: dict[str, Any],
                           map_bytes: bytes, predecessor: dict[str, Any],
                           context_size: int, contract_wire: bytes, *,
                           policy_generation: int | None = None,
                           policy_digest: bytes | None = None) -> bytes:
    map_digest = hashlib.sha256(map_bytes).digest()
    import_authority, import_effects = struct.unpack_from("<QQ", map_bytes, 16)
    contract_digest = hashlib.sha256(
        b"eBPFOS-executor-import-contract-v1\0" + contract_wire
    ).digest()
    resource = {
        "kind": admission_wire.RESOURCE_KIND_ARRAY_MAP, "flags": MAP_FLAGS,
        "map_type": 2, "key_size": 4, "value_size": IMPORT_MANIFEST_SIZE,
        "max_entries": 1, "map_flags": 0, "map_extra": 0,
        "logical_bytes": 4 + IMPORT_MANIFEST_SIZE,
        "canonical_bytes": IMPORT_MANIFEST_SIZE,
    }
    if (policy_generation is None) != (policy_digest is None):
        fail("caller policy identity is partial")
    fields = {
        "flags": admission_wire.DESCRIPTOR_FLAG_TEST_ONLY, "domain": DOMAIN,
        "use": CALLER_USE, "code_format": admission_wire.CODE_FORMAT_BPF_ELF,
        "verifier_profile": PROFILE,
        "realm_id": bytes.fromhex("44306f2b7acc4442b4ea2e690c9e18d5"),
        "policy_generation": (predecessor["policy_generation"]
                              if policy_generation is None else policy_generation),
        "policy_record_digest": (predecessor["policy_digest"]
                                 if policy_digest is None else policy_digest),
        "host_policy_sha256": host_digest,
        "component_id": hashlib.sha256(
            b"eBPFOS-executor-import-caller-v1\0" + contract_wire
        ).digest()[:16],
        "component_version": 1, "provider_type_id": IMPORT_CALLER_TYPE,
        "transition_id": 1,
        "predecessor_policy_generation": predecessor["policy_generation"],
        "predecessor_policy_digest": predecessor["policy_digest"],
        "predecessor_content_digest": predecessor["content_digest"],
        "contract_sha256": contract_digest,
        "interface_sha256": hashlib.sha256(
            b"executor-import-test-context-v1"
        ).digest(),
        "authority_sha256": hashlib.sha256(
            b"executor-import-authority-v1"
        ).digest(),
        "abstract_schema_sha256": hashlib.sha256(
            b"executor-import-abstract-v1"
        ).digest(),
        "concrete_schema_sha256": hashlib.sha256(
            b"executor-import-manifest-v1"
        ).digest(),
        "attested_elf_sha256": bytes.fromhex(program["elf_sha256"][7:]),
        "load_image_sha256": bytes.fromhex(program["load_image_sha256"][7:]),
        "initial_map_sha256": map_digest, "abi_id": IMPORT_ABI_ID,
        "abi_version": 1, "context_size": context_size,
        "runtime_schema_u64": IMPORT_SCHEMA,
        "capability_mask": import_authority,
        "effect_mask": import_effects,
        "prog_type": admission_wire.BPF_PROG_TYPE_SYSCALL,
        "semantic_prog_flags": META_FLAGS,
        "exact_insn_count": program["instructions"],
        "max_verified_insns": 1_000_000, "max_stack_depth": 512,
        "max_ctx_offset": context_size, "max_tail_calls": 0,
        "max_call_bytes": context_size, "resource": resource,
    }
    return admission_wire.pack_component_descriptor(fields)


def make_component_call_descriptor(host_digest: bytes, program: dict[str, Any],
                                   predecessor: dict[str, Any], variant: int,
                                   contract_wire: bytes) -> bytes:
    if variant not in (1, 2):
        fail("component provider variant is outside the generated role set")
    contract_digest = hashlib.sha256(
        b"eBPFOS-component-call-contract-v1\0" + bytes([variant]) + contract_wire
    ).digest()
    interface_digest = hashlib.sha256(
        b"eBPFOS-component-call-frame-v1\0"
    ).digest()
    fields = {
        "flags": admission_wire.DESCRIPTOR_FLAG_TEST_ONLY,
        "domain": COMPONENT_CALL_DOMAIN,
        "use": COMPONENT_CALL_USE,
        "code_format": admission_wire.CODE_FORMAT_BPF_ELF,
        "verifier_profile": COMPONENT_CALL_PROFILE,
        "realm_id": bytes.fromhex("44306f2b7acc4442b4ea2e690c9e18d5"),
        "policy_generation": predecessor["policy_generation"],
        "policy_record_digest": predecessor["policy_digest"],
        "host_policy_sha256": host_digest,
        "component_id": hashlib.sha256(
            b"eBPFOS-component-call-provider-v1\0" + bytes([variant])
        ).digest()[:16],
        "component_version": 1,
        "provider_type_id": 0x434F4D50524F0000 + variant,
        "transition_id": 0x434F4D5054520000 + variant,
        "predecessor_policy_generation": predecessor["policy_generation"],
        "predecessor_policy_digest": predecessor["policy_digest"],
        "predecessor_content_digest": predecessor["content_digest"],
        "contract_sha256": contract_digest,
        "interface_sha256": interface_digest,
        "authority_sha256": hashlib.sha256(b"eBPFOS-bottom-authority-v1\0").digest(),
        "abstract_schema_sha256": hashlib.sha256(
            b"eBPFOS-component-call-abstract-v1\0" + bytes([variant])
        ).digest(),
        "concrete_schema_sha256": hashlib.sha256(
            b"eBPFOS-component-call-frame-v1\0"
        ).digest(),
        "attested_elf_sha256": bytes.fromhex(program["elf_sha256"][7:]),
        "load_image_sha256": bytes.fromhex(program["load_image_sha256"][7:]),
        "initial_map_sha256": hashlib.sha256(b"").digest(),
        "abi_id": COMPONENT_CALL_ABI_ID,
        "abi_version": 1,
        "context_size": COMPONENT_CONTEXT_SIZE,
        "runtime_schema_u64": COMPONENT_CALL_SCHEMA,
        "capability_mask": 0,
        "effect_mask": 0,
        "prog_type": admission_wire.BPF_PROG_TYPE_SYSCALL,
        "semantic_prog_flags": COMPONENT_CALL_FLAGS,
        "exact_insn_count": program["instructions"],
        "max_verified_insns": 1_000_000,
        "max_stack_depth": 512,
        "max_ctx_offset": COMPONENT_CONTEXT_SIZE,
        "max_tail_calls": 0,
        "max_call_bytes": COMPONENT_CONTEXT_SIZE,
        "resource": {name: 0 for name in admission_wire.RESOURCE_INPUT_FIELDS},
    }
    return admission_wire.pack_stateless_component_descriptor(fields)


def make_source_component_descriptor(host_digest: bytes,
                                     source: dict[str, Any],
                                     predecessor: dict[str, Any]) -> bytes:
    contract_value = source["contract"]
    call = source["call"]
    program = source["program"]
    component_id = hashlib.sha256(
        b"eBPFOS-source-component-id-v1\0" +
        contract_value["component_id"].encode("utf-8")
    ).digest()[:16]
    transition = int.from_bytes(hashlib.sha256(
        b"eBPFOS-source-component-transition-v1\0" + component_id
    ).digest()[:8], "little") or 1
    contract_digest = bytes.fromhex(
        source["manifest"]["artifacts"]["contract.json"]["sha256"][7:]
    )
    interface_digest = bytes.fromhex(call["interface_sha256"][7:])
    state_resource = source.get("state_resource")
    if state_resource is None:
        initial_map = hashlib.sha256(b"").digest()
        capability_mask = effect_mask = 0
        resource = {name: 0 for name in admission_wire.RESOURCE_INPUT_FIELDS}
    else:
        image = state_resource["image"]
        definition = state_resource["map"]
        initial_map = hashlib.sha256(image).digest()
        capability_mask = STATE_READ_CAPABILITY
        effect_mask = STATE_READ_EFFECTS
        resource = {
            "kind": admission_wire.RESOURCE_KIND_ARRAY_MAP, "flags": MAP_FLAGS,
            "map_type": 2, "key_size": definition["key_bytes"],
            "value_size": definition["value_bytes"],
            "max_entries": definition["max_entries"], "map_flags": 1 << 7,
            "map_extra": 0,
            "logical_bytes": definition["key_bytes"] + len(image),
            "canonical_bytes": len(image),
        }
    fields = {
        "flags": admission_wire.DESCRIPTOR_FLAG_TEST_ONLY,
        "domain": COMPONENT_CALL_DOMAIN,
        "use": COMPONENT_CALL_USE,
        "code_format": admission_wire.CODE_FORMAT_BPF_ELF,
        "verifier_profile": COMPONENT_CALL_PROFILE,
        "realm_id": bytes.fromhex("44306f2b7acc4442b4ea2e690c9e18d5"),
        "policy_generation": predecessor["policy_generation"],
        "policy_record_digest": predecessor["policy_digest"],
        "host_policy_sha256": host_digest,
        "component_id": component_id,
        "component_version": 1,
        "provider_type_id": call["provider_type_id"],
        "transition_id": transition,
        "predecessor_policy_generation": predecessor["policy_generation"],
        "predecessor_policy_digest": predecessor["policy_digest"],
        "predecessor_content_digest": predecessor["content_digest"],
        "contract_sha256": contract_digest,
        "interface_sha256": interface_digest,
        "authority_sha256": hashlib.sha256(
            b"eBPFOS-bottom-authority-v1\0"
        ).digest(),
        "abstract_schema_sha256": hashlib.sha256(
            b"eBPFOS-source-component-state-v1\0" +
            canonical(contract_value["state_schema"])
        ).digest(),
        "concrete_schema_sha256": hashlib.sha256(
            b"eBPFOS-component-call-frame-v1\0" + interface_digest
        ).digest(),
        "attested_elf_sha256": bytes.fromhex(program["elf_sha256"][7:]),
        "load_image_sha256": bytes.fromhex(program["load_image_sha256"][7:]),
        "initial_map_sha256": initial_map,
        "abi_id": COMPONENT_CALL_ABI_ID,
        "abi_version": 1,
        "context_size": COMPONENT_CONTEXT_SIZE,
        "runtime_schema_u64": call["runtime_schema_u64"],
        "capability_mask": capability_mask,
        "effect_mask": effect_mask,
        "prog_type": admission_wire.BPF_PROG_TYPE_SYSCALL,
        "semantic_prog_flags": COMPONENT_CALL_FLAGS,
        "exact_insn_count": program["instructions"],
        "max_verified_insns": 1_000_000,
        "max_stack_depth": 512,
        "max_ctx_offset": COMPONENT_CONTEXT_SIZE,
        "max_tail_calls": 0,
        "max_call_bytes": COMPONENT_CONTEXT_SIZE,
        "resource": resource,
    }
    return (admission_wire.pack_stateless_component_descriptor(fields)
            if state_resource is None else admission_wire.pack_component_descriptor(fields))


def mmu_root_state_image(platform_digest: str, root_state_id: int,
                         generation: int) -> tuple[bytes, bytes, bytes]:
    if not root_state_id or not generation:
        fail("MMU root-state identity and generation must be nonzero")
    platform = bytes.fromhex(platform_digest[7:])
    mapping_set = hashlib.sha256(
        b"eBPFOS-mmu-root-state-test-mappings-v1\0" + platform
    ).digest()
    alpha = hashlib.sha256(
        b"eBPFOS-mmu-root-state-alpha-v1\0" +
        struct.pack("<QQ", 4, 12) + mapping_set
    ).digest()
    image = struct.pack(
        "<IIQQQQ32s32s", 1, 0, root_state_id, generation, 4, 12,
        mapping_set, alpha,
    )
    if len(image) != MMU_ROOT_STATE_VALUE_SIZE:
        fail("MMU root-state wire size drift")
    return image, mapping_set, alpha


def make_mmu_root_state_descriptor(
        host_digest: bytes, program: dict[str, Any],
        predecessor: dict[str, Any], version: int, map_image: bytes,
        contract_wire: bytes) -> bytes:
    map_digest = hashlib.sha256(map_image).digest()
    component_id = hashlib.sha256(
        b"eBPFOS-mmu-root-state-component-v1\0"
    ).digest()[:16]
    resource = {
        "kind": admission_wire.RESOURCE_KIND_ARRAY_MAP,
        "flags": MAP_FLAGS,
        "map_type": 2,
        "key_size": 4,
        "value_size": MMU_ROOT_STATE_VALUE_SIZE,
        "max_entries": 1,
        "map_flags": 1 << 7,
        "map_extra": 0,
        "logical_bytes": 4 + MMU_ROOT_STATE_VALUE_SIZE,
        "canonical_bytes": MMU_ROOT_STATE_VALUE_SIZE,
    }
    fields = {
        "flags": admission_wire.DESCRIPTOR_FLAG_TEST_ONLY,
        "domain": COMPONENT_CALL_DOMAIN,
        "use": COMPONENT_CALL_USE,
        "code_format": admission_wire.CODE_FORMAT_BPF_ELF,
        "verifier_profile": COMPONENT_CALL_PROFILE,
        "realm_id": bytes.fromhex("44306f2b7acc4442b4ea2e690c9e18d5"),
        "policy_generation": predecessor["policy_generation"],
        "policy_record_digest": predecessor["policy_digest"],
        "host_policy_sha256": host_digest,
        "component_id": component_id,
        "component_version": version,
        "provider_type_id": MMU_ROOT_STATE_PROVIDER_TYPE,
        "transition_id": int.from_bytes(component_id[:8], "little") or 1,
        "predecessor_policy_generation": predecessor["policy_generation"],
        "predecessor_policy_digest": predecessor["policy_digest"],
        "predecessor_content_digest": predecessor["content_digest"],
        "contract_sha256": hashlib.sha256(
            b"eBPFOS-mmu-root-state-contract-v1\0" + contract_wire
        ).digest(),
        "interface_sha256": hashlib.sha256(
            b"eBPFOS-component-call-frame-v1\0"
        ).digest(),
        "authority_sha256": hashlib.sha256(
            b"eBPFOS-mmu-root-state-read-authority-v1\0"
        ).digest(),
        "abstract_schema_sha256": hashlib.sha256(
            b"eBPFOS-mmu-root-state-alpha-v1\0"
        ).digest(),
        "concrete_schema_sha256": hashlib.sha256(
            b"eBPFOS-mmu-root-state-wire-v1\0" +
            struct.pack("<I", MMU_ROOT_STATE_VALUE_SIZE)
        ).digest(),
        "attested_elf_sha256": bytes.fromhex(program["elf_sha256"][7:]),
        "load_image_sha256": bytes.fromhex(program["load_image_sha256"][7:]),
        "initial_map_sha256": map_digest,
        "abi_id": COMPONENT_CALL_ABI_ID,
        "abi_version": 1,
        "context_size": COMPONENT_CONTEXT_SIZE,
        "runtime_schema_u64": MMU_ROOT_STATE_SCHEMA,
        "capability_mask": STATE_READ_CAPABILITY,
        "effect_mask": STATE_READ_EFFECTS,
        "prog_type": admission_wire.BPF_PROG_TYPE_SYSCALL,
        "semantic_prog_flags": COMPONENT_CALL_FLAGS,
        "exact_insn_count": program["instructions"],
        "max_verified_insns": 1_000_000,
        "max_stack_depth": 512,
        "max_ctx_offset": COMPONENT_CONTEXT_SIZE,
        "max_tail_calls": 0,
        "max_call_bytes": COMPONENT_CONTEXT_SIZE,
        "resource": resource,
    }
    return admission_wire.pack_component_descriptor(fields)


def component_successor_descriptor(base: bytes) -> bytes:
    descriptor = bytearray(base)
    predecessor = descriptor_role_bytes(base)
    version = struct.unpack_from(
        "<Q", base, admission_wire.DESCRIPTOR_OFFSETS["component_version"]
    )[0]
    if version == (1 << 64) - 1:
        fail("component provider version cannot advance")
    struct.pack_into(
        "<Q", descriptor,
        admission_wire.DESCRIPTOR_OFFSETS["component_version"], version + 1,
    )
    struct.pack_into(
        "<Q", descriptor,
        admission_wire.DESCRIPTOR_OFFSETS["predecessor_policy_generation"],
        predecessor["policy_generation"],
    )
    offset = admission_wire.DESCRIPTOR_OFFSETS["predecessor_policy_digest"]
    descriptor[offset:offset + 32] = predecessor["policy_digest"]
    offset = admission_wire.DESCRIPTOR_OFFSETS["predecessor_content_digest"]
    descriptor[offset:offset + 32] = predecessor["content_digest"]
    wire = bytes(descriptor)
    admission_wire.validate_component_descriptor(wire)
    return wire


def require_policy_covers_descriptor(package: pathlib.Path,
                                      policy: dict[str, Any],
                                      descriptor: bytes) -> None:
    record = checked_file(package, policy["record"])
    admission_wire.validate_policy_record(record)
    policy_u32 = lambda name: struct.unpack_from(
        "<I", record, admission_wire.POLICY_OFFSETS[name]
    )[0]
    policy_u64 = lambda name: struct.unpack_from(
        "<Q", record, admission_wire.POLICY_OFFSETS[name]
    )[0]
    descriptor_u32 = lambda name: struct.unpack_from(
        "<I", descriptor, admission_wire.DESCRIPTOR_OFFSETS[name]
    )[0]
    descriptor_u64 = lambda name: struct.unpack_from(
        "<Q", descriptor, admission_wire.DESCRIPTOR_OFFSETS[name]
    )[0]
    checks = (
        (descriptor_u32("context_size"), policy_u32("max_context_size"),
         "context_size"),
        (descriptor_u32("max_verified_insns"),
         policy_u32("max_verified_insns"), "max_verified_insns"),
        (descriptor_u32("max_stack_depth"), policy_u32("max_stack_depth"),
         "max_stack_depth"),
        (descriptor_u64("max_call_bytes"), policy_u64("max_call_bytes"),
         "max_call_bytes"),
    )
    for requested, ceiling, label in checks:
        if requested > ceiling:
            fail(f"caller descriptor {label} {requested} exceeds active policy {ceiling}")


def bundle(command: argparse.Namespace) -> None:
    value = contract(command.contract, command.matrix)
    if command.output.exists() or not command.output.parent.is_dir():
        fail("bundle output exists or has no parent")
    package_manifest = load(command.package / "package.manifest.json")
    descriptors, policies = descriptor_index(command.package)
    role_sets: dict[str, list[dict[str, Any]]] = {"source": [], "target": []}
    for spec in value["roles"]:
        for phase in role_sets:
            record = descriptors.get(spec[f"{phase}_descriptor"])
            if record is None:
                fail(f"missing {phase} descriptor for {spec['id']}")
            role = descriptor_role(command.package, record)
            role["role_type"] = parse_u64(spec["role_type"], spec["id"])
            role_sets[phase].append(role)
    if len(value["roles"]) < 2:
        fail("authority-amplification mutant requires two typed roles")
    role_sets["amplification"] = []
    for index, spec in enumerate(value["roles"]):
        other = value["roles"][(index + 1) % len(value["roles"])]
        role = descriptor_role(
            command.package, descriptors[other["target_descriptor"]]
        )
        role["role_type"] = parse_u64(spec["role_type"], spec["id"])
        role_sets["amplification"].append(role)
    source_record = descriptors[value["roles"][0]["source_descriptor"]]
    source_artifact = next((item for item in package_manifest["artifacts"]
                            if item["id"] == source_record["artifact"]), None)
    if source_artifact is None:
        fail("portal provider source artifact is absent")
    baseline_audit = source_artifact["elf_audit"]
    provider_audits = {
        "portal-v1": audit_portal_provider(
            command, command.portal_provider_v1_object, baseline_audit),
        "portal-v2": audit_portal_provider(
            command, command.portal_provider_v2_object, baseline_audit),
    }
    for phase, audit in provider_audits.items():
        if (audit["maps"][0]["value_size"] != 1056 or
                audit["maps"][0]["max_entries"] != 32770):
            fail(f"{phase} provider has an incompatible typed state arena")
    if (provider_audits["portal-v1"]["load_image_sha256"] ==
            provider_audits["portal-v2"]["load_image_sha256"]):
        fail("portal provider load images must be distinct")
    portal_maps: dict[str, tuple[bytes, bytes, str]] = {
        phase: portal_provider_map(variant)
        for phase, variant in (("portal-v1", 1), ("portal-v2", 2))
    }
    portal_descriptors: dict[str, bytes] = {}
    for phase, version in (("portal-v1", 2), ("portal-v2", 3)):
        _, portal_map_digest, _ = portal_maps[phase]
        role_sets[phase] = []
        for index, spec in enumerate(value["roles"]):
            base_record = descriptors[spec["source_descriptor"]]
            base_raw = checked_file(command.package, base_record["descriptor"])
            predecessor = (role_sets["source"][index] if phase == "portal-v1"
                           else role_sets["portal-v1"][index])
            descriptor = provider_successor_descriptor(
                base_raw, predecessor, portal_map_digest, version,
                provider_audits[phase],
            )
            name = f"{phase}-{spec['id']}"
            portal_descriptors[name] = descriptor
            role = descriptor_role_bytes(descriptor)
            role["role_type"] = parse_u64(spec["role_type"], spec["id"])
            role_sets[phase].append(role)
    compatibility_fields = {
        "role_type", "provider_type_id", "schema", "authority", "effects",
        "call_abi_id", "context_size", "contract_digest", "prototype_digest",
        "policy_generation", "policy_digest", "host_policy_digest",
    }
    for index in range(len(value["roles"])):
        if any(role_sets["portal-v1"][index][field] !=
               role_sets["portal-v2"][index][field]
               for field in compatibility_fields):
            fail("portal provider versions violate typed replacement compatibility")
    generations = {role["policy_generation"] for roles in role_sets.values() for role in roles}
    policy_digests = {role["policy_digest"] for roles in role_sets.values() for role in roles}
    if len(generations) != 1 or len(policy_digests) != 1:
        fail("root roles must share one active policy identity")
    generation = generations.pop()
    policy = policies.get(generation)
    if policy is None or bytes.fromhex(policy["record_digest"][7:]) != policy_digests.pop():
        fail("root role policy is absent from package")
    rotation_record, rotation_payload, rotation_digest = successor_policy(
        command.package, policy
    )
    stale_rotation_record, stale_rotation_payload, _ = successor_policy(
        command.package, policy, stale_previous=True
    )
    rotation_generation = generation + 1
    rotation_policy_digest = bytes.fromhex(rotation_digest[7:])
    portal_maps["rotation"] = portal_maps["portal-v2"]
    role_sets["rotation"] = []
    for index, spec in enumerate(value["roles"]):
        name = f"rotation-{spec['id']}"
        descriptor = provider_successor_descriptor(
            portal_descriptors[f"portal-v2-{spec['id']}"],
            role_sets["portal-v2"][index], portal_maps["rotation"][1], 4,
            provider_audits["portal-v2"], rotation_generation,
            rotation_policy_digest,
        )
        portal_descriptors[name] = descriptor
        role = descriptor_role_bytes(descriptor)
        role["role_type"] = parse_u64(spec["role_type"], spec["id"])
        role_sets["rotation"].append(role)
    replacement_fields = compatibility_fields - {
        "policy_generation", "policy_digest"
    }
    for index in range(len(value["roles"])):
        if any(role_sets["portal-v2"][index][field] !=
               role_sets["rotation"][index][field]
               for field in replacement_fields):
            fail("policy rotation changed the typed provider contract")
        if (role_sets["rotation"][index]["policy_generation"] !=
                rotation_generation or
                role_sets["rotation"][index]["policy_digest"] !=
                rotation_policy_digest):
            fail("rotated provider is not bound to the successor policy")
    metadata = load(command.package / "metadata/runtime-policy.json")
    runtime_policy_digest = digest(canonical(metadata))
    if runtime_policy_digest != command.runtime_policy_sha256:
        fail("runtime policy digest differs from the pinned root input")
    host_digest = bytes.fromhex(runtime_policy_digest[7:])
    source_component = (source_component_package(
        command.source_component_package, command.vmlinux
    ) if command.source_component_package is not None else None)
    source_graph = (source_graph_package(
        command.source_graph_package, command.vmlinux
    ) if command.source_graph_package is not None else None)
    source_state = (source_state_package(
        command.source_state_package, command.vmlinux
    ) if command.source_state_package is not None else None)
    v1_audit = provider_audits["portal-v1"]
    portal_provider = {
        "section": v1_audit["program"]["section"],
        "map_symbol": v1_audit["maps"][0]["symbol"],
        "value_size": v1_audit["maps"][0]["value_size"],
        "max_entries": v1_audit["maps"][0]["max_entries"],
        "bounded_hold_iterations": 40960,
        "test_only_workload": True,
        "images": {
            phase: {
                "implementation": ("forward-index-copy" if phase == "portal-v1"
                                   else "reverse-index-copy"),
                "object": f"portal-provider-{phase[-2:]}.bpf.o",
                "object_sha256": audit["elf_sha256"],
                "load_image_sha256": audit["load_image_sha256"],
                "instructions": audit["program"]["instructions"],
            }
            for phase, audit in provider_audits.items()
        },
        "maps": {
            phase: {
                "prefix_file": f"maps/{phase}-provider.prefix.bin",
                "stored_entries": 2,
                "implicit_zero_entries": 32768,
                "logical_canonical_bytes":
                    v1_audit["maps"][0]["value_size"] *
                    v1_audit["maps"][0]["max_entries"],
                "map_sha256": "sha256:" + map_digest.hex(),
                "read_data_sha256": data_digest,
            }
            for phase, (_, map_digest, data_digest) in portal_maps.items()
        },
    }
    portal_provider["images"]["rotation"] = {
        **portal_provider["images"]["portal-v2"],
        "object": portal_provider["images"]["portal-v2"]["object"],
        "policy_generation": rotation_generation,
    }
    if (portal_provider["maps"]["portal-v1"]["read_data_sha256"] !=
            portal_provider["maps"]["portal-v2"]["read_data_sha256"]):
        fail("portal provider logical READ state must be preserved")
    if any(audit["program"]["section"] != portal_provider["section"] or
           audit["maps"][0]["symbol"] != portal_provider["map_symbol"] or
           audit["maps"][0]["value_size"] != portal_provider["value_size"] or
           audit["maps"][0]["max_entries"] != portal_provider["max_entries"]
           for audit in provider_audits.values()):
        fail("portal provider implementations differ in their typed ABI")
    kfunc_ids = {name: btf_id(command.bpftool, command.vmlinux, name) for name in (
        "bpf_ebpfos_executor_root_publish", "bpf_ebpfos_executor_root_read",
        "bpf_ebpfos_executor_root_call",
        "bpf_ebpfos_kprog_control_register",
    )}
    if source_graph is not None:
        parsed_caller = elf_audit.parse_elf(source_graph["caller_object"])
        caller_section = parsed_caller["section_by_name"].get(
            source_graph["caller_call"]["section"]
        )
        if not caller_section:
            fail("source graph caller section is absent")
        raw_caller = parsed_caller["data"][
            caller_section["offset"]:caller_section["offset"] + caller_section["size"]
        ]
        source_graph["caller_program"] = audit_program(
            source_graph["caller_object"],
            source_graph["caller_call"]["section"],
            "ebpfos_executor_import_manifest", {
                "bpf_ebpfos_executor_root_call":
                    kfunc_ids["bpf_ebpfos_executor_root_call"],
            },
        )
        recorded = source_graph["manifest"]["caller"].get("program")
        if (not isinstance(recorded, dict) or
                any(recorded.get(field) != source_graph["caller_program"][field]
                    for field in ("elf_sha256", "instructions")) or
                recorded.get("unrelocated_image_sha256") != digest(raw_caller) or
                recorded.get("section") != source_graph["caller_call"]["section"] or
                recorded.get("relocations") != [
                    "bpf_ebpfos_executor_root_call",
                    "ebpfos_executor_import_manifest",
                ]):
            fail("source graph caller program identity differs")
    if source_state is not None:
        parsed_caller = elf_audit.parse_elf(source_state["caller_object"])
        caller_section = parsed_caller["section_by_name"].get(
            source_state["caller_call"]["section"]
        )
        if not caller_section:
            fail("source state caller section is absent")
        raw_caller = parsed_caller["data"][
            caller_section["offset"]:caller_section["offset"] + caller_section["size"]
        ]
        source_state["caller_program"] = audit_program(
            source_state["caller_object"], source_state["caller_call"]["section"],
            "ebpfos_executor_import_manifest", {
                "bpf_ebpfos_executor_root_call":
                    kfunc_ids["bpf_ebpfos_executor_root_call"],
            },
        )
        recorded = source_state["manifest"]["caller"].get("program")
        if (not isinstance(recorded, dict) or
                any(recorded.get(field) != source_state["caller_program"][field]
                    for field in ("elf_sha256", "instructions")) or
                recorded.get("unrelocated_image_sha256") != digest(raw_caller) or
                recorded.get("section") != source_state["caller_call"]["section"] or
                recorded.get("relocations") != [
                    "bpf_ebpfos_executor_root_call",
                    "ebpfos_executor_import_manifest",
                ]):
            fail("source state caller program identity differs")
    publisher_program = audit_program(
        command.object, "syscall/ebpfos_executor_root_publish",
        "ebpfos_executor_root_manifest",
        {name: kfunc_ids[name] for name in (
            "bpf_ebpfos_executor_root_publish",
            "bpf_ebpfos_executor_root_read",
        )},
    )
    caller_program = audit_program(
        command.object, "syscall/ebpfos_executor_import_call",
        "ebpfos_executor_import_manifest", {
            name: kfunc_ids[name] for name in (
                "bpf_ebpfos_executor_root_publish",
                "bpf_ebpfos_executor_root_read",
                "bpf_ebpfos_executor_root_call",
            )
        },
    )
    request_size = 40 + 16 * value["role_capacity"]
    snapshot_size = 72 + 104 * value["role_capacity"]
    context_size = 8 + request_size + snapshot_size
    component_caller_program = audit_program(
        command.object, "syscall/ebpfos_component_import_call",
        "ebpfos_executor_import_manifest", {
            "bpf_ebpfos_executor_root_call":
                kfunc_ids["bpf_ebpfos_executor_root_call"],
        },
    )
    component_programs = [
        audit_mapless_program(obj, "syscall/ebpfos_component_call_test_provider")
        for obj in command.component_provider_objects
    ]
    if len(component_programs) != 2:
        fail("component call profile requires two generated role providers")
    root_state_program = audit_stateful_program(
        command.root_state_provider_object,
        "syscall/ebpfos_mmu_root_state",
        "ebpfos_mmu_root_state_arena",
    )

    hardware = hardware_root_gen.definition(
        command.hardware_roots, command.koperation_spec
    )
    hardware_symbol = "bpf_ebpfos_kprog_control_register"
    hardware_programs = [
        audit_kprog_component(
            command.hardware_provider_object, role["program_section"],
            hardware_symbol, kfunc_ids[hardware_symbol],
            hardware_root_gen.payload(role),
            hardware_root_gen.proof_bytes(role),
        )
        for role in hardware["executable_roles"]
    ]
    hardware_descriptors = [
        hardware_component_descriptor(
            host_digest, program,
            role_sets["source"][index % len(role_sets["source"])], role,
            command.contract.read_bytes(),
        )
        for index, (role, program) in enumerate(
            zip(hardware["executable_roles"], hardware_programs, strict=True)
        )
    ]
    hardware_successor_descriptors = [
        component_successor_descriptor(descriptor)
        for descriptor in hardware_descriptors
    ]
    for descriptor in hardware_descriptors + hardware_successor_descriptors:
        require_policy_covers_descriptor(command.package, policy, descriptor)
    hardware_roles = []
    hardware_successor_roles = []
    for definition, descriptor, successor in zip(
            hardware["executable_roles"], hardware_descriptors,
            hardware_successor_descriptors, strict=True):
        role = descriptor_role_bytes(descriptor)
        role["role_type"] = int(definition["role_type"], 16)
        hardware_roles.append(role)
        successor_role = descriptor_role_bytes(successor)
        successor_role["role_type"] = role["role_type"]
        hardware_successor_roles.append(successor_role)
    hardware_manifest = manifest_bytes(value, hardware_roles)
    hardware_successor_manifest = manifest_bytes(value, hardware_successor_roles)
    hardware_publisher_descriptor = make_descriptor(
        host_digest, publisher_program, hardware_manifest, hardware_roles[0],
        context_size, command.contract.read_bytes(),
    )
    hardware_successor_publisher_descriptor = make_descriptor(
        host_digest, publisher_program, hardware_successor_manifest,
        hardware_successor_roles[0], context_size, command.contract.read_bytes(),
    )
    hardware_import_manifest = import_manifest_set_bytes(
        value, [{
            "role": role,
            "method_id": int(definition["method_id"], 16),
            "discriminator_offset": 8,
            "discriminator_size": 8,
            "discriminator_value": int(definition["method_id"], 16),
            "discriminator_mask": (1 << 64) - 1,
        } for definition, role in zip(
            hardware["executable_roles"], hardware_roles, strict=True
        )],
    )
    hardware_caller_descriptor = make_caller_descriptor(
        host_digest, component_caller_program, hardware_import_manifest,
        hardware_roles[0], COMPONENT_IMPORT_TEST_CONTEXT_SIZE,
        command.contract.read_bytes(),
    )
    require_policy_covers_descriptor(command.package, policy,
                                      hardware_caller_descriptor)
    root_state_source_id = 0x535243524F4F5401
    root_state_target_id = 0x544754524F4F5402
    root_state_source_image, root_state_mapping, root_state_alpha = \
        mmu_root_state_image(value["platform_sha256"], root_state_source_id, 1)
    root_state_target_image, target_mapping, target_alpha = \
        mmu_root_state_image(value["platform_sha256"], root_state_target_id, 2)
    if (root_state_mapping != target_mapping or root_state_alpha != target_alpha):
        fail("MMU root-state successor does not refine the same Alpha")
    component_descriptors = [
        make_component_call_descriptor(
            host_digest, program, role_sets["source"][index], index + 1,
            command.contract.read_bytes(),
        )
        for index, program in enumerate(component_programs)
    ]
    root_state_source_descriptor = make_mmu_root_state_descriptor(
        host_digest, root_state_program, role_sets["source"][0], 1,
        root_state_source_image, command.contract.read_bytes(),
    )
    component_descriptors.append(root_state_source_descriptor)
    component_successor_descriptors = [
        component_successor_descriptor(descriptor)
        for descriptor in component_descriptors[:2]
    ]
    root_state_predecessor = descriptor_role_bytes(root_state_source_descriptor)
    root_state_target_descriptor = make_mmu_root_state_descriptor(
        host_digest, root_state_program, root_state_predecessor, 2,
        root_state_target_image, command.contract.read_bytes(),
    )
    component_successor_descriptors.append(root_state_target_descriptor)
    role_sets["component"] = []
    for index, descriptor in enumerate(component_descriptors):
        require_policy_covers_descriptor(command.package, policy, descriptor)
        role = descriptor_role_bytes(descriptor)
        role["role_type"] = COMPONENT_CALL_ROLES[index]
        role_sets["component"].append(role)
    role_sets["component-successor"] = []
    for index, descriptor in enumerate(component_successor_descriptors):
        require_policy_covers_descriptor(command.package, policy, descriptor)
        role = descriptor_role_bytes(descriptor)
        role["role_type"] = COMPONENT_CALL_ROLES[index]
        role_sets["component-successor"].append(role)
    component_manifest = manifest_bytes(value, role_sets["component"])
    component_successor_manifest = manifest_bytes(
        value, role_sets["component-successor"]
    )
    component_publisher_descriptor = make_descriptor(
        host_digest, publisher_program, component_manifest,
        role_sets["component"][0], context_size,
        command.contract.read_bytes(),
    )
    component_successor_publisher_descriptor = make_descriptor(
        host_digest, publisher_program, component_successor_manifest,
        role_sets["component-successor"][0], context_size,
        command.contract.read_bytes(),
    )
    component_import_manifest = import_manifest_set_bytes(value, [{
        "role": role_sets["component"][0],
        "method_id": COMPONENT_CALL_METHOD,
        "discriminator_offset": 8,
        "discriminator_size": 8,
        "discriminator_value": COMPONENT_CALL_METHOD,
        "discriminator_mask": (1 << 64) - 1,
    }, {
        "role": role_sets["component"][2],
        "method_id": MMU_ROOT_STATE_METHOD,
        "discriminator_offset": 8,
        "discriminator_size": 8,
        "discriminator_value": MMU_ROOT_STATE_METHOD,
        "discriminator_mask": (1 << 64) - 1,
    }])
    component_caller_descriptor = make_caller_descriptor(
        host_digest, component_caller_program, component_import_manifest,
        role_sets["component"][0], COMPONENT_IMPORT_TEST_CONTEXT_SIZE,
        command.contract.read_bytes(),
    )
    require_policy_covers_descriptor(
        command.package, policy, component_caller_descriptor
    )
    source_component_bundle = None
    if source_component is not None:
        source_descriptor = make_source_component_descriptor(
            host_digest, source_component, role_sets["source"][0]
        )
        source_successor = component_successor_descriptor(source_descriptor)
        for descriptor in (source_descriptor, source_successor):
            require_policy_covers_descriptor(command.package, policy, descriptor)
        source_role = descriptor_role_bytes(source_descriptor)
        source_role["role_type"] = source_component["role_type"]
        source_successor_role = descriptor_role_bytes(source_successor)
        source_successor_role["role_type"] = source_component["role_type"]
        source_manifest = manifest_bytes(value, [source_role])
        source_successor_manifest = manifest_bytes(value, [source_successor_role])
        source_publisher = make_descriptor(
            host_digest, publisher_program, source_manifest, source_role,
            context_size, command.contract.read_bytes(),
        )
        source_successor_publisher = make_descriptor(
            host_digest, publisher_program, source_successor_manifest,
            source_successor_role, context_size, command.contract.read_bytes(),
        )
        source_import_manifest = import_manifest_set_bytes(
            value, [{
                "role": source_role,
                "method_id": method["method_id"],
                "discriminator_offset": 8,
                "discriminator_size": 8,
                "discriminator_value": method["method_id"],
                "discriminator_mask": (1 << 64) - 1,
            } for method in source_component["call"]["methods"]],
        )
        source_caller = make_caller_descriptor(
            host_digest, component_caller_program, source_import_manifest,
            source_role, COMPONENT_IMPORT_TEST_CONTEXT_SIZE,
            canonical(source_component["contract"]),
        )
        for descriptor in (source_publisher, source_successor_publisher,
                           source_caller):
            require_policy_covers_descriptor(command.package, policy, descriptor)
        source_component_bundle = {
            "provider": source_descriptor,
            "successor": source_successor,
            "publisher": source_publisher,
            "successor_publisher": source_successor_publisher,
            "caller": source_caller,
            "manifest": source_manifest,
            "successor_manifest": source_successor_manifest,
            "import_manifest": source_import_manifest,
            "role": source_role,
            "successor_role": source_successor_role,
        }
    source_graph_bundle = None
    if source_graph is not None:
        graph_provider = source_graph["provider"]
        graph_descriptor = make_source_component_descriptor(
            host_digest, graph_provider, role_sets["source"][0]
        )
        graph_successor = component_successor_descriptor(graph_descriptor)
        for descriptor in (graph_descriptor, graph_successor):
            require_policy_covers_descriptor(command.package, policy, descriptor)
        graph_role = descriptor_role_bytes(graph_descriptor)
        graph_role["role_type"] = graph_provider["role_type"]
        graph_successor_role = descriptor_role_bytes(graph_successor)
        graph_successor_role["role_type"] = graph_provider["role_type"]
        graph_manifest = manifest_bytes(value, [graph_role])
        graph_successor_manifest = manifest_bytes(value, [graph_successor_role])
        graph_publisher = make_descriptor(
            host_digest, publisher_program, graph_manifest, graph_role,
            context_size, command.contract.read_bytes(),
        )
        graph_successor_publisher = make_descriptor(
            host_digest, publisher_program, graph_successor_manifest,
            graph_successor_role, context_size, command.contract.read_bytes(),
        )
        method = source_graph["binding"]["method_id"]
        graph_import_manifest = import_manifest_set_bytes(value, [{
            "role": graph_role, "method_id": method,
            "discriminator_offset": 8, "discriminator_size": 8,
            "discriminator_value": method,
            "discriminator_mask": (1 << 64) - 1,
        }])
        graph_caller = make_caller_descriptor(
            host_digest, source_graph["caller_program"], graph_import_manifest,
            graph_role, COMPONENT_CONTEXT_SIZE,
            canonical(source_graph["caller_contract"]),
        )
        for descriptor in (graph_publisher, graph_successor_publisher,
                           graph_caller):
            require_policy_covers_descriptor(command.package, policy, descriptor)
        source_graph_bundle = {
            "provider": graph_descriptor, "successor": graph_successor,
            "publisher": graph_publisher,
            "successor_publisher": graph_successor_publisher,
            "caller": graph_caller, "manifest": graph_manifest,
            "successor_manifest": graph_successor_manifest,
            "import_manifest": graph_import_manifest,
        }
    source_state_bundle = None
    if source_state is not None:
        state_descriptor = make_source_component_descriptor(
            host_digest, source_state, role_sets["source"][0]
        )
        state_successor = component_successor_descriptor(state_descriptor)
        for descriptor in (state_descriptor, state_successor):
            require_policy_covers_descriptor(command.package, policy, descriptor)
        state_role = descriptor_role_bytes(state_descriptor)
        state_role["role_type"] = source_state["role_type"]
        state_successor_role = descriptor_role_bytes(state_successor)
        state_successor_role["role_type"] = source_state["role_type"]
        state_manifest = manifest_bytes(value, [state_role])
        state_successor_manifest = manifest_bytes(value, [state_successor_role])
        state_publisher = make_descriptor(
            host_digest, publisher_program, state_manifest, state_role,
            context_size, command.contract.read_bytes(),
        )
        state_successor_publisher = make_descriptor(
            host_digest, publisher_program, state_successor_manifest,
            state_successor_role, context_size, command.contract.read_bytes(),
        )
        method = source_state["binding"]["method_id"]
        state_import_manifest = import_manifest_set_bytes(value, [{
            "role": state_role, "method_id": method,
            "discriminator_offset": 8, "discriminator_size": 8,
            "discriminator_value": method,
            "discriminator_mask": (1 << 64) - 1,
        }])
        state_caller = make_caller_descriptor(
            host_digest, source_state["caller_program"], state_import_manifest,
            state_role, COMPONENT_CONTEXT_SIZE,
            canonical(source_state["caller_contract"]),
        )
        for descriptor in (state_publisher, state_successor_publisher, state_caller):
            require_policy_covers_descriptor(command.package, policy, descriptor)
        source_state_bundle = {
            "provider": state_descriptor, "successor": state_successor,
            "publisher": state_publisher,
            "successor_publisher": state_successor_publisher,
            "caller": state_caller, "manifest": state_manifest,
            "successor_manifest": state_successor_manifest,
            "import_manifest": state_import_manifest,
            "state_image": source_state["state_resource"]["image"],
        }
    stage = pathlib.Path(tempfile.mkdtemp(prefix=".executor-root.", dir=command.output.parent))
    try:
        (stage / "descriptors").mkdir()
        (stage / "maps").mkdir()
        (stage / "policies").mkdir()
        (stage / "signatures").mkdir()
        shutil.copyfile(command.object, stage / "executor-root.bpf.o")
        shutil.copyfile(command.portal_provider_v1_object,
                        stage / "portal-provider-v1.bpf.o")
        shutil.copyfile(command.portal_provider_v2_object,
                        stage / "portal-provider-v2.bpf.o")
        shutil.copyfile(command.hardware_provider_object,
                        stage / "hardware-root-component.bpf.o")
        shutil.copyfile(command.hardware_roots, stage / "hardware-roots.json")
        shutil.copyfile(command.koperation_spec,
                        stage / "koperation-operations.json")
        shutil.copyfile(command.root_state_provider_object,
                        stage / "mmu-root-state.bpf.o")
        for index, obj in enumerate(command.component_provider_objects, 1):
            shutil.copyfile(obj, stage / f"component-provider-v{index}.bpf.o")
        if source_component is not None:
            shutil.copyfile(source_component["object"],
                            stage / "source-component.bpf.o")
            shutil.copyfile(
                source_component["package"] / "source-component.generated.h",
                stage / "source-component.generated.h",
            )
            shutil.copyfile(source_component["package"] / "contract.json",
                            stage / "source-component.contract.json")
            shutil.copyfile(
                source_component["package"] / "source-component.manifest.json",
                stage / "source-component.package.json",
            )
        if source_graph is not None:
            shutil.copyfile(source_graph["provider"]["object"],
                            stage / "source-graph-provider.bpf.o")
            shutil.copyfile(source_graph["caller_object"],
                            stage / "source-graph-caller.bpf.o")
            shutil.copyfile(source_graph["package"] / "source-graph.generated.h",
                            stage / "source-graph.generated.h")
            shutil.copyfile(source_graph["package"] / "provider.contract.json",
                            stage / "source-graph-provider.contract.json")
            shutil.copyfile(source_graph["package"] / "caller.contract.json",
                            stage / "source-graph-caller.contract.json")
            shutil.copyfile(source_graph["package"] / "source-graph.manifest.json",
                            stage / "source-graph.package.json")
        if source_state is not None:
            shutil.copyfile(source_state["object"], stage / "source-state-provider.bpf.o")
            shutil.copyfile(source_state["caller_object"], stage / "source-state-caller.bpf.o")
            shutil.copyfile(source_state["package"] / "source-state.generated.h",
                            stage / "source-state.generated.h")
            shutil.copyfile(source_state["package"] / "contract.json",
                            stage / "source-state-provider.contract.json")
            shutil.copyfile(source_state["package"] / "caller.contract.json",
                            stage / "source-state-caller.contract.json")
            shutil.copyfile(source_state["package"] / "source-state.manifest.json",
                            stage / "source-state.package.json")
        (stage / "executor-root.generated.h").write_bytes(
            runtime_header(value, {"kfunc_btf_ids": kfunc_ids,
                                   "portal_provider": portal_provider,
                                   "component_call": {
                                       "section": "syscall/ebpfos_component_call_test_provider",
                                       "providers": [
                                           {"object": f"component-provider-v{index}.bpf.o"}
                                           for index in (1, 2)
                                       ],
                                       "root_state": {
                                           "object": "mmu-root-state.bpf.o",
                                           "section": root_state_program["section"],
                                           "map_symbol": root_state_program["map_symbol"],
                                           "source_id": root_state_source_id,
                                           "target_id": root_state_target_id,
                                           "alpha_sha256": root_state_alpha.hex(),
                                       },
                                   },
                                   "hardware_root": {
                                       "object": "hardware-root-component.bpf.o",
                                       "kfunc_btf_id": kfunc_ids[hardware_symbol],
                                       "roles": [{
                                           "section": definition["program_section"],
                                           "role_type": role["role_type"],
                                           "method_id": int(definition["method_id"], 16),
                                           "capability_mask": role["authority"],
                                           "effect_mask": role["effects"],
                                           "semantic_sha256": definition["semantic_sha256"],
                                           "semantic_set_sha256":
                                               hardware_root_gen.semantic_set_sha256(
                                                   definition, role["authority"],
                                                   role["effects"],
                                               ),
                                           "load_image_sha256": program["load_image_sha256"],
                                           "operation_id": definition["semantic_operation"]["id"],
                                           "control_register": {
                                               "cr3": 3, "cr4": 4,
                                           }[definition["operation"]["control_register"]],
                                           "expected_machine_reads": (
                                               2 if definition["operation"]["action"] == "reload" else 1
                                           ),
                                           "expected_machine_writes": (
                                               1 if definition["operation"]["action"] == "reload" else 0
                                           ),
                                       } for definition, role, program in zip(
                                           hardware["executable_roles"], hardware_roles,
                                           hardware_programs, strict=True
                                       )],
                                   },
                                   "rotation_policy": {
                                       "generation": rotation_generation,
                                       "record_digest": rotation_digest,
                                   },
                                   **({"source_component": {
                                       "object": "source-component.bpf.o",
                                       "role_type": source_component["role_type"],
                                       "program": source_component["program"],
                                   }} if source_component is not None else {}),
                                   **({"source_graph": {
                                       "provider_object": "source-graph-provider.bpf.o",
                                       "provider_section": source_graph["provider"]["call"]["section"],
                                       "caller_object": "source-graph-caller.bpf.o",
                                       "caller_section": source_graph["caller_call"]["section"],
                                       "role_type": source_graph["provider"]["role_type"],
                                       "provider_program": source_graph["provider"]["program"],
                                       "caller_program": source_graph["caller_program"],
                                   }} if source_graph is not None else {}),
                                   **({"source_state": {
                                       "provider_object": "source-state-provider.bpf.o",
                                       "provider_section": source_state["call"]["section"],
                                       "provider_map": source_state["state_resource"]["map"]["symbol"],
                                       "caller_object": "source-state-caller.bpf.o",
                                       "caller_section": source_state["caller_call"]["section"],
                                       "role_type": source_state["role_type"],
                                       "provider_program": source_state["program"],
                                       "caller_program": source_state["caller_program"],
                                   }} if source_state is not None else {})})
        )
        for phase, (prefix, _, _) in portal_maps.items():
            (stage / "maps" / f"{phase}-provider.prefix.bin").write_bytes(prefix)
        rotation_record_path = stage / "policies/g3.record.bin"
        rotation_payload_path = stage / "policies/g3.signing-payload.bin"
        stale_rotation_record_path = stage / "policies/g3-stale.record.bin"
        stale_rotation_payload_path = stage / "policies/g3-stale.signing-payload.bin"
        rotation_record_path.write_bytes(rotation_record)
        rotation_payload_path.write_bytes(rotation_payload)
        stale_rotation_record_path.write_bytes(stale_rotation_record)
        stale_rotation_payload_path.write_bytes(stale_rotation_payload)
        records = []
        requests = [{
            "id": "policy-g3",
            "payload": "policies/g3.signing-payload.bin",
            "signature": "signatures/policy-g3.p7s",
            "max_signature_bytes": 16384,
        }, {
            "id": "policy-g3-stale",
            "payload": "policies/g3-stale.signing-payload.bin",
            "signature": "signatures/policy-g3-stale.p7s",
            "max_signature_bytes": 16384,
        }]
        for phase in ("source", "target", "amplification", "portal-v1",
                      "portal-v2", "rotation"):
            image = manifest_bytes(value, role_sets[phase])
            image_path = stage / "maps" / f"{phase}.manifest.bin"
            image_path.write_bytes(image)
            descriptor = make_descriptor(host_digest, publisher_program, image,
                                         role_sets[phase][0], context_size,
                                         command.contract.read_bytes(),
                                         policy_generation=(
                                             rotation_generation
                                             if phase == "rotation" else None
                                         ),
                                         policy_digest=(
                                             rotation_policy_digest
                                             if phase == "rotation" else None
                                         ))
            descriptor_path = stage / "descriptors" / f"{phase}.descriptor.bin"
            payload_path = stage / "descriptors" / f"{phase}.signing-payload.bin"
            descriptor_path.write_bytes(descriptor)
            payload_path.write_bytes(admission_wire.admission_signing_payload(descriptor))
            records.append({"id": phase, "content_digest": admission_wire.content_digest(descriptor),
                            "descriptor": file_record(stage, descriptor_path),
                            "map_image": file_record(stage, image_path),
                            "signing_payload": file_record(stage, payload_path)})
            requests.append({"id": phase, "payload": payload_path.relative_to(stage).as_posix(),
                             "signature": f"signatures/{phase}.p7s", "max_signature_bytes": 16384})
        for generation, descriptors in (
            ("component-provider", component_descriptors[:2]),
            ("component-successor", component_successor_descriptors[:2]),
        ):
            for index, descriptor in enumerate(descriptors, 1):
                name = f"{generation}-v{index}"
                descriptor_path = stage / "descriptors" / f"{name}.descriptor.bin"
                payload_path = stage / "descriptors" / f"{name}.signing-payload.bin"
                descriptor_path.write_bytes(descriptor)
                payload_path.write_bytes(
                    admission_wire.admission_signing_payload(descriptor)
                )
                records.append({
                    "id": name,
                    "content_digest": admission_wire.content_digest(descriptor),
                    "descriptor": file_record(stage, descriptor_path),
                    "resources": [],
                    "signing_payload": file_record(stage, payload_path),
                })
                requests.append({
                    "id": name,
                    "payload": payload_path.relative_to(stage).as_posix(),
                    "signature": f"signatures/{name}.p7s",
                    "max_signature_bytes": 16384,
                })
        for name, descriptor, image in (
            ("mmu-root-state-source", root_state_source_descriptor,
             root_state_source_image),
            ("mmu-root-state-target", root_state_target_descriptor,
             root_state_target_image),
        ):
            image_path = stage / "maps" / f"{name}.bin"
            descriptor_path = stage / "descriptors" / f"{name}.descriptor.bin"
            payload_path = stage / "descriptors" / f"{name}.signing-payload.bin"
            image_path.write_bytes(image)
            descriptor_path.write_bytes(descriptor)
            payload_path.write_bytes(
                admission_wire.admission_signing_payload(descriptor)
            )
            records.append({
                "id": name,
                "content_digest": admission_wire.content_digest(descriptor),
                "descriptor": file_record(stage, descriptor_path),
                "resources": [file_record(stage, image_path)],
                "signing_payload": file_record(stage, payload_path),
            })
            requests.append({
                "id": name,
                "payload": payload_path.relative_to(stage).as_posix(),
                "signature": f"signatures/{name}.p7s",
                "max_signature_bytes": 16384,
            })
        for index, (descriptor, successor) in enumerate(zip(
                hardware_descriptors, hardware_successor_descriptors,
                strict=True)):
            for name, wire in (
                (f"hardware-root-provider-{index}", descriptor),
                (f"hardware-root-successor-provider-{index}", successor),
            ):
                descriptor_path = stage / "descriptors" / f"{name}.descriptor.bin"
                payload_path = (
                    stage / "descriptors" / f"{name}.signing-payload.bin"
                )
                descriptor_path.write_bytes(wire)
                payload_path.write_bytes(
                    admission_wire.admission_signing_payload(wire)
                )
                records.append({
                    "id": name,
                    "content_digest": admission_wire.content_digest(wire),
                    "descriptor": file_record(stage, descriptor_path),
                    "resources": [],
                    "signing_payload": file_record(stage, payload_path),
                })
                requests.append({
                    "id": name,
                    "payload": payload_path.relative_to(stage).as_posix(),
                    "signature": f"signatures/{name}.p7s",
                    "max_signature_bytes": 16384,
                })
        for name, descriptor, image in (
            ("component-publisher", component_publisher_descriptor,
             component_manifest),
            ("component-successor-publisher",
             component_successor_publisher_descriptor,
             component_successor_manifest),
            ("component-caller", component_caller_descriptor,
             component_import_manifest),
            ("hardware-root-publisher", hardware_publisher_descriptor,
             hardware_manifest),
            ("hardware-root-successor-publisher",
             hardware_successor_publisher_descriptor,
             hardware_successor_manifest),
            ("hardware-root-caller", hardware_caller_descriptor,
             hardware_import_manifest),
        ):
            image_path = stage / "maps" / f"{name}.manifest.bin"
            descriptor_path = stage / "descriptors" / f"{name}.descriptor.bin"
            payload_path = stage / "descriptors" / f"{name}.signing-payload.bin"
            image_path.write_bytes(image)
            descriptor_path.write_bytes(descriptor)
            payload_path.write_bytes(
                admission_wire.admission_signing_payload(descriptor)
            )
            records.append({
                "id": name,
                "content_digest": admission_wire.content_digest(descriptor),
                "descriptor": file_record(stage, descriptor_path),
                "map_image": file_record(stage, image_path),
                "signing_payload": file_record(stage, payload_path),
            })
            requests.append({
                "id": name,
                "payload": payload_path.relative_to(stage).as_posix(),
                "signature": f"signatures/{name}.p7s",
                "max_signature_bytes": 16384,
            })
        source_state_resource = None
        if source_state_bundle is not None:
            source_state_resource = stage / "maps/source-state-arena.bin"
            source_state_resource.write_bytes(source_state_bundle["state_image"])
        for prefix, optional_bundle, resource_path in (
            ("source-component", source_component_bundle, None),
            ("source-graph", source_graph_bundle, None),
            ("source-state", source_state_bundle, source_state_resource),
        ):
            if optional_bundle is None:
                continue
            for name, descriptor in (
                (f"{prefix}-provider", optional_bundle["provider"]),
                (f"{prefix}-successor", optional_bundle["successor"]),
            ):
                descriptor_path = stage / "descriptors" / f"{name}.descriptor.bin"
                payload_path = stage / "descriptors" / f"{name}.signing-payload.bin"
                descriptor_path.write_bytes(descriptor)
                payload_path.write_bytes(
                    admission_wire.admission_signing_payload(descriptor)
                )
                record = {
                    "id": name,
                    "content_digest": admission_wire.content_digest(descriptor),
                    "descriptor": file_record(stage, descriptor_path),
                    "signing_payload": file_record(stage, payload_path),
                }
                record["resources"] = ([] if resource_path is None else
                                       [file_record(stage, resource_path)])
                records.append(record)
                requests.append({
                    "id": name,
                    "payload": payload_path.relative_to(stage).as_posix(),
                    "signature": f"signatures/{name}.p7s",
                    "max_signature_bytes": 16384,
                })
            for name, descriptor, image in (
                (f"{prefix}-publisher", optional_bundle["publisher"],
                 optional_bundle["manifest"]),
                (f"{prefix}-successor-publisher",
                 optional_bundle["successor_publisher"],
                 optional_bundle["successor_manifest"]),
                (f"{prefix}-caller", optional_bundle["caller"],
                 optional_bundle["import_manifest"]),
            ):
                image_path = stage / "maps" / f"{name}.manifest.bin"
                descriptor_path = stage / "descriptors" / f"{name}.descriptor.bin"
                payload_path = stage / "descriptors" / f"{name}.signing-payload.bin"
                image_path.write_bytes(image)
                descriptor_path.write_bytes(descriptor)
                payload_path.write_bytes(
                    admission_wire.admission_signing_payload(descriptor)
                )
                records.append({
                    "id": name,
                    "content_digest": admission_wire.content_digest(descriptor),
                    "descriptor": file_record(stage, descriptor_path),
                    "map_image": file_record(stage, image_path),
                    "signing_payload": file_record(stage, payload_path),
                })
                requests.append({
                    "id": name,
                    "payload": payload_path.relative_to(stage).as_posix(),
                    "signature": f"signatures/{name}.p7s",
                    "max_signature_bytes": 16384,
                })
        for name, descriptor in portal_descriptors.items():
            descriptor_path = stage / "descriptors" / f"{name}.descriptor.bin"
            payload_path = stage / "descriptors" / f"{name}.signing-payload.bin"
            descriptor_path.write_bytes(descriptor)
            payload_path.write_bytes(
                admission_wire.admission_signing_payload(descriptor)
            )
            records.append({
                "id": name,
                "content_digest": admission_wire.content_digest(descriptor),
                "descriptor": file_record(stage, descriptor_path),
                "map_prefix": file_record(
                    stage, stage / "maps" / f"{name.rsplit('-', 1)[0]}-provider.prefix.bin"
                ),
                "signing_payload": file_record(stage, payload_path),
            })
            requests.append({
                "id": name,
                "payload": payload_path.relative_to(stage).as_posix(),
                "signature": f"signatures/{name}.p7s",
                "max_signature_bytes": 16384,
            })
        caller_records = []
        import_role = role_sets["portal-v1"][0]
        for phase, mutation in (("caller", None), ("caller-wrong-abi", "abi"),
                                ("caller-wrong-context", "context"),
                                ("caller-wrong-schema", "schema"),
                                ("caller-wrong-contract", "contract"),
                                ("caller-rotation", None)):
            selected_role = (role_sets["rotation"][0]
                             if phase == "caller-rotation" else import_role)
            image = import_manifest_bytes(value, selected_role, mutation)
            image_path = stage / "maps" / f"{phase}.manifest.bin"
            image_path.write_bytes(image)
            descriptor = make_caller_descriptor(
                host_digest, caller_program, image, selected_role,
                IMPORT_TEST_CONTEXT_SIZE, command.contract.read_bytes(),
                policy_generation=(rotation_generation
                                   if phase == "caller-rotation" else None),
                policy_digest=(rotation_policy_digest
                               if phase == "caller-rotation" else None),
            )
            require_policy_covers_descriptor(command.package, policy, descriptor)
            descriptor_path = stage / "descriptors" / f"{phase}.descriptor.bin"
            payload_path = stage / "descriptors" / f"{phase}.signing-payload.bin"
            descriptor_path.write_bytes(descriptor)
            payload_path.write_bytes(
                admission_wire.admission_signing_payload(descriptor)
            )
            record = {
                "id": phase,
                "content_digest": admission_wire.content_digest(descriptor),
                "descriptor": file_record(stage, descriptor_path),
                "map_image": file_record(stage, image_path),
                "signing_payload": file_record(stage, payload_path),
            }
            records.append(record)
            caller_records.append(phase)
            requests.append({
                "id": phase,
                "payload": payload_path.relative_to(stage).as_posix(),
                "signature": f"signatures/{phase}.p7s",
                "max_signature_bytes": 16384,
            })
        rotation_policy = {
            "generation": rotation_generation,
            "previous_record_digest": policy["record_digest"],
            "record_digest": rotation_digest,
            "record": file_record(stage, rotation_record_path),
            "signing_payload": file_record(stage, rotation_payload_path),
            "stale_previous_mutant": {
                "record": file_record(stage, stale_rotation_record_path),
                "signing_payload": file_record(stage, stale_rotation_payload_path),
            },
        }
        manifest = {"artifact_kind": "ebpfos-signed-executor-root-bundle", "format_version": 1,
                    "scope": value["scope"], "status": value["status"],
                    "contract_sha256": digest(command.contract.read_bytes()),
                    "platform_sha256": value["platform_sha256"], "object_id": value["object_id"],
                    "role_count": len(value["roles"]),
                    "program": publisher_program,
                    "caller_program": caller_program,
                    "component_call": {
                        "context": "sleepable",
                        "state_resources": "at-most-one-frozen-readonly-array",
                        "providers": [
                            {"object": file_record(
                                stage, stage / f"component-provider-v{index}.bpf.o"
                             ), "program": component_programs[index - 1]}
                            for index in (1, 2)
                        ],
                        "root_state_provider": {
                            "object": file_record(
                                stage, stage / "mmu-root-state.bpf.o"
                            ),
                            "program": root_state_program,
                            "source_image": file_record(
                                stage,
                                stage / "maps/mmu-root-state-source.bin",
                            ),
                            "target_image": file_record(
                                stage,
                                stage / "maps/mmu-root-state-target.bin",
                            ),
                            "mapping_set_sha256": "sha256:" +
                                root_state_mapping.hex(),
                            "alpha_sha256": "sha256:" + root_state_alpha.hex(),
                            "activation": "not-ready",
                            "retirement": "not-claimed",
                        },
                        "caller_program": component_caller_program,
                        "roles": [
                            {"role_type": f"0x{COMPONENT_CALL_ROLES[index]:016x}",
                             "content_digest": "sha256:" +
                                role_sets["component"][index]["content_digest"].hex()}
                            for index in range(3)
                        ],
                        "successor_roles": [
                            {"role_type": f"0x{COMPONENT_CALL_ROLES[index]:016x}",
                             "content_digest": "sha256:" +
                                role_sets["component-successor"][index]["content_digest"].hex()}
                            for index in range(3)
                        ],
                    },
                    "hardware_root": {
                        "boundary": hardware["runtime_boundary"],
                        "declarative_table": file_record(
                            stage, stage / "hardware-roots.json"
                        ),
                        "koperation_spec": file_record(
                            stage, stage / "koperation-operations.json"
                        ),
                        "provider_object": file_record(
                            stage, stage / "hardware-root-component.bpf.o"
                        ),
                        "providers": [{
                            "program": program,
                            "role_type": f"0x{role['role_type']:016x}",
                            "capability_mask":
                                f"0x{role['authority']:016x}",
                            "effect_mask": f"0x{role['effects']:016x}",
                            "semantic_sha256": "sha256:" +
                                definition["semantic_sha256"].hex(),
                            "semantic_set_sha256": "sha256:" +
                                hardware_root_gen.semantic_set_sha256(
                                    definition, role["authority"],
                                    role["effects"],
                                ).hex(),
                        } for definition, role, program in zip(
                            hardware["executable_roles"], hardware_roles,
                            hardware_programs, strict=True
                        )],
                        "successor_content_digests": [
                            "sha256:" + role["content_digest"].hex()
                            for role in hardware_successor_roles
                        ],
                        "unimplemented_roles": [
                            role["id"] for role in hardware["roles"]
                            if role["status"] == "required-unimplemented"
                        ],
                    },
                    "import_callers": caller_records,
                    "portal_provider": portal_provider,
                    "portal_provider_objects": {
                        phase: file_record(
                            stage, stage / portal_provider["images"][phase]["object"]
                        )
                        for phase in ("portal-v1", "portal-v2")
                    },
                    "object": file_record(stage, stage / "executor-root.bpf.o"),
                    "generated_header": file_record(
                        stage, stage / "executor-root.generated.h"
                    ),
                    "rotation_policy": rotation_policy,
                    "descriptors": records, "signing_requests": requests,
                    "negative_evidence": {
                        "amplification": "signed-role-authority-swap"
                    },
                    "runtime_claim": "generic-root-mechanism-only-no-platform-role-closure"}
        if source_component_bundle is not None:
            manifest["source_component"] = {
                "boundary": "canonical-bpf-provider-via-test-meta-caller",
                "component_id": source_component["contract"]["component_id"],
                "source_package_manifest_sha256": digest(
                    (source_component["package"] /
                     "source-component.manifest.json").read_bytes()
                ),
                "object": file_record(stage, stage / "source-component.bpf.o"),
                "generated_header": file_record(
                    stage, stage / "source-component.generated.h"
                ),
                "contract": file_record(
                    stage, stage / "source-component.contract.json"
                ),
                "package_manifest": file_record(
                    stage, stage / "source-component.package.json"
                ),
                "program": source_component["program"],
                "role_type": f"0x{source_component['role_type']:016x}",
                "methods": source_component["call"]["methods"],
                "instance_replacement": "same-load-image",
                "code_hot_swap_claim": "not-made",
                "roles_closed": 0,
            }
        if source_graph_bundle is not None:
            manifest["source_graph"] = {
                "boundary": "generated-multi-tu-import-via-sleepable-root-portal",
                "graph_id": source_graph["manifest"]["graph_id"],
                "source_package_manifest_sha256": digest(
                    (source_graph["package"] /
                     "source-graph.manifest.json").read_bytes()
                ),
                "provider_object": file_record(
                    stage, stage / "source-graph-provider.bpf.o"
                ),
                "caller_object": file_record(
                    stage, stage / "source-graph-caller.bpf.o"
                ),
                "generated_header": file_record(
                    stage, stage / "source-graph.generated.h"
                ),
                "provider_contract": file_record(
                    stage, stage / "source-graph-provider.contract.json"
                ),
                "caller_contract": file_record(
                    stage, stage / "source-graph-caller.contract.json"
                ),
                "package_manifest": file_record(
                    stage, stage / "source-graph.package.json"
                ),
                "provider_program": source_graph["provider"]["program"],
                "caller_program": source_graph["caller_program"],
                "role_type": f"0x{source_graph['provider']['role_type']:016x}",
                "provider_method": source_graph["binding"]["method_id"],
                "caller_method": source_graph["caller_call"]["methods"][0]["method_id"],
                "vectors": len(source_graph["vectors"]),
                "instance_replacement": "same-load-image",
                "test_oracle_hold_iterations":
                    source_graph["test_hold_iterations"],
                "concurrent_calls": "runtime-gate-required",
                "roles_closed": 0,
            }
        if source_state_bundle is not None:
            manifest["source_state"] = {
                "boundary": "source-llvm-readonly-arena-via-sleepable-root-portal",
                "component_id": source_state["contract"]["component_id"],
                "source_package_manifest_sha256": digest(
                    (source_state["package"] / "source-state.manifest.json").read_bytes()
                ),
                "provider_object": file_record(
                    stage, stage / "source-state-provider.bpf.o"
                ),
                "caller_object": file_record(
                    stage, stage / "source-state-caller.bpf.o"
                ),
                "generated_header": file_record(
                    stage, stage / "source-state.generated.h"
                ),
                "provider_contract": file_record(
                    stage, stage / "source-state-provider.contract.json"
                ),
                "caller_contract": file_record(
                    stage, stage / "source-state-caller.contract.json"
                ),
                "package_manifest": file_record(
                    stage, stage / "source-state.package.json"
                ),
                "state_image": file_record(stage, source_state_resource),
                "provider_program": source_state["program"],
                "caller_program": source_state["caller_program"],
                "role_type": f"0x{source_state['role_type']:016x}",
                "provider_method": source_state["binding"]["method_id"],
                "caller_method": source_state["caller_call"]["methods"][0]["method_id"],
                "vectors": len(source_state["vectors"]),
                "state_alpha_sha256": source_state["manifest"]["state_schema"]
                    ["initializer_sha256"],
                "instance_replacement": "same-load-image-and-state",
                "concurrent_calls": "not-tested",
                "roles_closed": 0,
            }
        (stage / "manifest.json").write_bytes(canonical(manifest))
        stage.rename(command.output)
    except BaseException:
        shutil.rmtree(stage, ignore_errors=True)
        raise


def verify(command: argparse.Namespace) -> None:
    temporary = pathlib.Path(tempfile.mkdtemp(
        prefix=".executor-root-verify.", dir=command.output.parent
    ))
    try:
        expected = temporary / "expected"
        regenerated = argparse.Namespace(**vars(command))
        regenerated.output = expected
        bundle(regenerated)
        expected_files = {
            path.relative_to(expected).as_posix(): path
            for path in expected.rglob("*") if path.is_file()
        }
        actual_files = {
            path.relative_to(command.output).as_posix(): path
            for path in command.output.rglob("*") if path.is_file()
        }
        manifest = load(expected / "manifest.json")
        signatures = {
            item["signature"] for item in manifest["signing_requests"]
        }
        if set(actual_files) - set(expected_files) - signatures:
            fail("executor-root bundle has unexpected files")
        if set(expected_files) - set(actual_files):
            fail("executor-root bundle is incomplete")
        for name, path in expected_files.items():
            if path.read_bytes() != actual_files[name].read_bytes():
                fail(f"executor-root bundle drift: {name}")
        present_signatures = set(actual_files) & signatures
        if present_signatures and present_signatures != signatures:
            fail("executor-root signature set is partial")
        for name in present_signatures:
            data = actual_files[name].read_bytes()
            if not data or len(data) > admission_wire.MAX_SIGNATURE_SIZE or data[0] != 0x30:
                fail(f"invalid detached signature envelope: {name}")
        manifest = load(command.output / "manifest.json")
        checked_file(command.output, manifest["object"])
        if set(manifest["portal_provider_objects"]) != {"portal-v1", "portal-v2"}:
            fail("portal provider object set is incomplete")
        for record in manifest["portal_provider_objects"].values():
            checked_file(command.output, record)
        root_state = manifest["component_call"]["root_state_provider"]
        for name in ("object", "source_image", "target_image"):
            checked_file(command.output, root_state[name])
        if (root_state["activation"] != "not-ready" or
                root_state["retirement"] != "not-claimed" or
                not SHA256.fullmatch(root_state["mapping_set_sha256"]) or
                not SHA256.fullmatch(root_state["alpha_sha256"])):
            fail("MMU root-state boundary is invalid")
        source = manifest.get("source_component")
        if source is not None:
            if (command.source_component_package is None or
                    source.get("boundary") !=
                    "canonical-bpf-provider-via-test-meta-caller" or
                    source.get("instance_replacement") != "same-load-image" or
                    source.get("code_hot_swap_claim") != "not-made" or
                    source.get("roles_closed") != 0 or
                    not re.fullmatch(r"0x[0-9a-f]{16}",
                                     source.get("role_type", ""))):
                fail("source component runtime boundary is invalid")
            for name in ("object", "generated_header", "contract",
                         "package_manifest"):
                checked_file(command.output, source[name])
        graph = manifest.get("source_graph")
        if graph is not None:
            if (command.source_graph_package is None or
                    graph.get("boundary") !=
                    "generated-multi-tu-import-via-sleepable-root-portal" or
                    graph.get("instance_replacement") != "same-load-image" or
                    graph.get("concurrent_calls") != "runtime-gate-required" or
                    not isinstance(graph.get("test_oracle_hold_iterations"), int) or
                    graph["test_oracle_hold_iterations"] < 1 or
                    graph["test_oracle_hold_iterations"] > 65536 or
                    graph.get("roles_closed") != 0 or
                    not re.fullmatch(r"0x[0-9a-f]{16}",
                                     graph.get("role_type", "")) or
                    not isinstance(graph.get("vectors"), int) or
                    graph["vectors"] <= 0):
                fail("source graph runtime boundary is invalid")
            for name in ("provider_object", "caller_object", "generated_header",
                         "provider_contract", "caller_contract",
                         "package_manifest"):
                checked_file(command.output, graph[name])
        state = manifest.get("source_state")
        if state is not None:
            if (command.source_state_package is None or
                    state.get("boundary") !=
                    "source-llvm-readonly-arena-via-sleepable-root-portal" or
                    state.get("instance_replacement") != "same-load-image-and-state" or
                    state.get("concurrent_calls") != "not-tested" or
                    state.get("roles_closed") != 0 or
                    not SHA256.fullmatch(state.get("state_alpha_sha256", "")) or
                    not re.fullmatch(r"0x[0-9a-f]{16}", state.get("role_type", "")) or
                    not isinstance(state.get("vectors"), int) or state["vectors"] <= 0):
                fail("source state runtime boundary is invalid")
            for name in ("provider_object", "caller_object", "generated_header",
                         "provider_contract", "caller_contract", "package_manifest",
                         "state_image"):
                checked_file(command.output, state[name])
        checked_file(command.output, manifest["generated_header"])
        rotation = manifest["rotation_policy"]
        if (rotation["generation"] != 3 or
                not SHA256.fullmatch(rotation["record_digest"])):
            fail("rotation policy identity is invalid")
        checked_file(command.output, rotation["record"])
        checked_file(command.output, rotation["signing_payload"])
        checked_file(command.output,
                     rotation["stale_previous_mutant"]["record"])
        checked_file(command.output,
                     rotation["stale_previous_mutant"]["signing_payload"])
        for descriptor in manifest["descriptors"]:
            checked_file(command.output, descriptor["descriptor"])
            map_keys = set(descriptor) & {"map_image", "map_prefix"}
            if "resources" in descriptor:
                resources = descriptor["resources"]
                if map_keys or not isinstance(resources, list) or len(resources) > 1:
                    fail("component descriptor resource closure is invalid")
                for resource in resources:
                    checked_file(command.output, resource)
            elif len(map_keys) == 1:
                checked_file(command.output, descriptor[map_keys.pop()])
            else:
                fail("descriptor resource closure is incomplete")
            checked_file(command.output, descriptor["signing_payload"])
    finally:
        shutil.rmtree(temporary, ignore_errors=True)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)
    head = sub.add_parser("header")
    for item in (head,):
        item.add_argument("--contract", type=pathlib.Path, required=True)
        item.add_argument("--matrix", type=pathlib.Path, required=True)
    head.add_argument("--output", type=pathlib.Path, required=True)
    for name in ("bundle", "verify"):
        build = sub.add_parser(name)
        build.add_argument("--contract", type=pathlib.Path, required=True)
        build.add_argument("--matrix", type=pathlib.Path, required=True)
        build.add_argument("--package", type=pathlib.Path, required=True)
        build.add_argument("--object", type=pathlib.Path, required=True)
        build.add_argument("--portal-provider-v1-object", type=pathlib.Path,
                           required=True)
        build.add_argument("--portal-provider-v2-object", type=pathlib.Path,
                           required=True)
        build.add_argument("--component-provider-object", dest="component_provider_objects",
                           type=pathlib.Path, action="append", required=True)
        build.add_argument("--source-component-package", type=pathlib.Path)
        build.add_argument("--source-graph-package", type=pathlib.Path)
        build.add_argument("--source-state-package", type=pathlib.Path)
        build.add_argument("--root-state-provider-object", type=pathlib.Path,
                           required=True)
        build.add_argument("--hardware-provider-object", type=pathlib.Path,
                           required=True)
        build.add_argument("--hardware-roots", type=pathlib.Path,
                           required=True)
        build.add_argument("--koperation-spec", type=pathlib.Path,
                           required=True)
        build.add_argument("--vmlinux", type=pathlib.Path, required=True)
        build.add_argument("--bpftool", type=pathlib.Path, required=True)
        build.add_argument("--runtime-policy-sha256", required=True)
        build.add_argument("--output", type=pathlib.Path, required=True)
    args = parser.parse_args()
    try:
        {"header": header, "bundle": bundle, "verify": verify}[args.command](args)
    except (OSError, ValueError, subprocess.SubprocessError,
            admission_wire.WireError, elf_audit.ElfAuditError) as error:
        print(f"executor-root-gen: {error}", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
