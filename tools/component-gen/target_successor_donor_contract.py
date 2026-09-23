#!/usr/bin/env python3
"""Generate the fail-closed donor staging ABI contract for one runtime image."""

from __future__ import annotations

import argparse
import pathlib
import shutil
import struct
import sys
import tempfile
from typing import Any, Mapping, Sequence

import source_component
import target_component_graph
import target_source_closure
import target_successor_executor
import target_successor_runtime


class ContractError(ValueError):
    pass


PUBLICATION_MAGIC = b"EBPFOSRT"
PUBLICATION_VERSION = 1
PUBLICATION_EPOCH = 1
PUBLICATION_HEADER = struct.Struct("<8sIIIIQQ32s32s32s32s")
PUBLICATION_RECORD = struct.Struct("<IIQ32s32s32s32s16Q")
PUBLICATION_FLAGS = 0x1f
PUBLICATION_RECORD_FLAGS = 0x0f
ROOT_KIND_CPU = 1
ROOT_KIND_BOOT_TASK_MM = 2
ROOT_KIND_APIC_TIMER = 3
ROOT_KIND_UART_PIO = 4
ROOT_KIND_HANDOFF_BRIDGE = 5


# The probe's state portal is a per-CPU load and is required to be one; the
# idle portal is whatever KOperation the idle path actually reaches, which on
# the canonical image is an atomic exchange and therefore an ordinary direct
# KOperation. `invoke_portal` executes PORTAL_ABI_DIRECT on its fast path --
# it is the majority ABI by design, not a failure mode -- so demanding
# PORTAL_ABI_DYNAMIC_GS_LOAD64 of the idle portal asserted something that was
# never true of it. What the contract can honestly require is that the ABI is
# one the executor knows.
KNOWN_PORTAL_ABIS = frozenset(
    value for name, value in vars(target_successor_executor).items()
    if name.startswith("PORTAL_ABI_") and isinstance(value, int))


def fail(message: str) -> None:
    raise ContractError(message)


def c_u64_array(name: str, values: Sequence[int]) -> str:
    body = ", ".join(f"0x{value:016x}ULL" for value in values)
    return f"static const uint64_t {name}[4] = {{ {body} }};\n"


def digest_bytes(value: str, field: str) -> bytes:
    if not isinstance(value, str) or not value.startswith("sha256:"):
        fail(f"publication transaction {field} identity is malformed")
    try:
        raw = bytes.fromhex(value.removeprefix("sha256:"))
    except ValueError:
        fail(f"publication transaction {field} identity is malformed")
    if len(raw) != 32:
        fail(f"publication transaction {field} identity is malformed")
    return raw


def c_digest_array(name: str, value: bytes) -> str:
    body = ", ".join(f"0x{byte:02x}" for byte in value)
    return f"static const unsigned char {name}[32] = {{ {body} }};\n"


def c_digest_table(name: str, values: Sequence[bytes]) -> str:
    """One row per provider, so the stage indexes the set it was given."""
    rows = ",\n\t".join(
        "{ " + ", ".join(f"0x{byte:02x}" for byte in value) + " }"
        for value in values)
    return (f"static const unsigned char {name}[{len(values)}][32] = {{\n\t"
            f"{rows}\n}};\n")


def c_u64_table(name: str, values: Sequence[int]) -> str:
    body = ", ".join(f"0x{value:016x}ULL" for value in values)
    return f"static const uint64_t {name}[{len(values)}] = {{ {body} }};\n"


def continuation_contract(manifest: Mapping[str, Any], image: bytes,
                          virtual_base: int) -> dict[str, Any] | None:
    """The image's own continuation record, or nothing usable.

    The stage has to locate the continuation manifest segment inside the image
    it already mapped and authenticate the provider set that segment describes.
    Both come from the image's record rather than a restatement, so there is
    one source of truth; a record that is absent, that points outside the
    image, that repeats a role, or that is not bound to this image's own
    contract digest is refused rather than narrowed to the part that parses.
    """
    inputs = manifest.get("inputs")
    if not isinstance(inputs, Mapping):
        fail("successor runtime manifest carries no inputs")
    record = inputs.get("component_continuation")
    contract_digest = inputs.get("entrypoint_continuation_contract_sha256")
    if record is None and contract_digest is None:
        return None
    if not isinstance(record, Mapping):
        fail("successor image declares no component continuation record")
    if not isinstance(contract_digest, str):
        fail("successor image declares no continuation contract digest")
    offset = record.get("segment_virtual_offset")
    segment_bytes = record.get("segment_bytes")
    for name, value in (("segment offset", offset),
                        ("segment size", segment_bytes)):
        if not isinstance(value, int) or isinstance(value, bool) or value < 0:
            fail(f"continuation {name} is malformed")
    if not segment_bytes:
        fail("continuation manifest segment is empty")
    image_bytes = len(image)
    if offset + segment_bytes > image_bytes:
        fail("continuation manifest segment lies outside the image")
    edges = record.get("edge_count")
    members = record.get("member_count")
    for name, value in (("edge count", edges), ("member count", members)):
        if not isinstance(value, int) or isinstance(value, bool) or value < 1:
            fail(f"continuation {name} is malformed")
    roles = record.get("roles")
    if not isinstance(roles, Sequence) or isinstance(roles, (str, bytes)):
        fail("continuation provider set is malformed")
    if len(roles) != members:
        fail("continuation provider set does not match its member count")
    seen_roles: set[int] = set()
    seen_calls: set[tuple[int, int]] = set()
    role_types: list[int] = []
    method_ids: list[int] = []
    components: list[bytes] = []
    contents: list[bytes] = []
    for role in roles:
        if not isinstance(role, Mapping):
            fail("continuation provider is not a record")
        role_type = role.get("role_type")
        method_id = role.get("method_id")
        for name, value in (("role type", role_type),
                            ("method id", method_id)):
            if (not isinstance(value, int) or isinstance(value, bool) or
                    value < 0):
                fail(f"continuation provider {name} is malformed")
        if role_type in seen_roles:
            fail("continuation provider set repeats a role")
        if (role_type, method_id) in seen_calls:
            fail("continuation provider set repeats a call")
        seen_roles.add(role_type)
        seen_calls.add((role_type, method_id))
        role_types.append(role_type)
        method_ids.append(method_id)
        components.append(digest_bytes(role.get("component_identity"),
                                       "continuation provider component"))
        contents.append(digest_bytes(role.get("content_digest"),
                                     "continuation provider content"))
    if role_types != sorted(role_types):
        fail("continuation provider set is not ordered by role")
    # Authenticate the record against the bytes the image actually carries,
    # not against itself.  The placed manifest embeds the session digest of
    # the program set it was built for, so a record copied from another image
    # -- or left behind by an earlier one -- names a session the segment does
    # not, and is refused here rather than at dispatch.
    session = digest_bytes(record.get("session_digest"),
                           "continuation session")
    header = target_successor_runtime.CONTINUATION_MANIFEST_HEADER
    if segment_bytes != target_successor_runtime.CONTINUATION_MANIFEST_BYTES:
        fail("continuation manifest segment is not the committed kernel size")
    placed = image[offset:offset + segment_bytes]
    version, placed_edges, _first, _second, placed_session = header.unpack_from(
        placed, 0)
    if version != target_successor_runtime.CONTINUATION_ABI_VERSION:
        fail("continuation manifest segment has an unknown ABI version")
    if placed_edges != edges:
        fail("continuation manifest segment disagrees on its edge count")
    if placed_session != session:
        fail("continuation manifest segment is from another program set")
    # Bind the provider set to the epoch this contract publishes.  The
    # continuation record carries no epoch of its own, so a set authenticated
    # for one epoch would otherwise be indistinguishable from the same set
    # authenticated for the next.  The binding is derived from the epoch and
    # from every field that names a provider, so changing the epoch, a role, a
    # method, a component or the session produces a different binding and the
    # stage refuses the pair.
    epoch_binding = source_component.stable_id(
        "ebpfos-successor-continuation-epoch-v1",
        PUBLICATION_EPOCH,
        record.get("session_digest"),
        contract_digest,
        *(part for index in range(len(role_types))
          for part in (role_types[index], method_ids[index],
                       components[index].hex(), contents[index].hex())))
    return {
        "epoch_binding": digest_bytes(epoch_binding,
                                      "continuation epoch binding"),
        "segment_offset": offset,
        "segment_address": virtual_base + offset,
        "segment_bytes": segment_bytes,
        "edge_count": edges,
        "member_count": members,
        "role_types": role_types,
        "method_ids": method_ids,
        "components": components,
        "contents": contents,
        "session_digest": session,
        "contract_digest": digest_bytes(contract_digest,
                                        "continuation contract"),
    }


def publication_transaction(
        roots: Sequence[dict[str, Any]], entries: dict[str, Any],
        image_digest: str, root_table_digest: str,
        entry_points_digest: str, boot_state_digest: str) \
        -> tuple[bytes, dict[str, int]]:
    """Encode one all-root transaction without policy-specific selectors."""
    cpu_roots = sorted(
        (value for value in roots if value.get("kind") == "cpu-context"),
        key=lambda value: value.get("cpu", -1))
    boot_roots = [value for value in roots
                  if value.get("kind") == "boot-task-single-mm"]
    apic_roots = [value for value in roots
                  if value.get("kind") == "apic-timer-vector"]
    uart_roots = [value for value in roots
                  if value.get("kind") == "uart-pio-component"]
    handoff_roots = [value for value in roots
                     if value.get("kind") == "handoff-bridge"]
    if (len(roots) != 8 or len(cpu_roots) != 4 or
            [value.get("cpu") for value in cpu_roots] != list(range(4)) or
            len(boot_roots) != 1 or len(apic_roots) != 1 or
            len(uart_roots) != 1 or len(handoff_roots) != 1):
        fail("publication transaction does not cover the complete root table")
    if len({value.get("id") for value in roots}) != len(roots):
        fail("publication transaction root identity is duplicated")
    if any(value.get("published") is not False or
           value.get("donor_resource") is not False or
           value.get("native_fallback") != 0 for value in roots):
        fail("publication transaction root precondition differs")

    zero_digest = bytes(32)

    def identity(value: dict[str, Any], name: str) -> bytes:
        raw = value.get(name)
        return zero_digest if raw is None else digest_bytes(raw, name)

    def record(kind: int, cpu: int, value: dict[str, Any],
               operands: Sequence[int]) -> bytes:
        if len(operands) > 16 or any(not isinstance(item, int) or item < 0
                                     for item in operands):
            fail("publication transaction operand is invalid")
        padded = [*operands, *([0] * (16 - len(operands)))]
        descriptor_name = ("descriptor_lineage_id"
                           if kind == ROOT_KIND_CPU else
                           "descriptor_identity"
                           if kind == ROOT_KIND_HANDOFF_BRIDGE else
                           "layout_lineage_id")
        return PUBLICATION_RECORD.pack(
            kind, cpu, PUBLICATION_RECORD_FLAGS,
            identity(value, "id"), identity(value, "component_identity"),
            identity(value, descriptor_name),
            identity(value, "state_identity"), *padded)

    records = []
    for value in cpu_roots:
        records.append(record(ROOT_KIND_CPU, value["cpu"], value, [
            value["pc"], value["sp"], value["lstar"],
            value["idtr_address"], value["idtr_limit"], value["cr3"],
            value["executor_context"], value["executor_stack"],
            value["component_target"], value["percpu_instance"],
            value["gs_base"], value["gdt_address"], value["gdt_limit"],
            value["tss_address"], value["tss_selector"],
            value["component_probe"],
        ]))
    boot = boot_roots[0]
    current_tasks = boot.get("current_task_addresses")
    if not isinstance(current_tasks, list) or len(current_tasks) != 4:
        fail("publication transaction lacks per-CPU current task roots")
    records.append(record(ROOT_KIND_BOOT_TASK_MM, 0xffffffff, boot, [
        boot["task_address"], boot["mm_address"], boot["stack_address"],
        boot["pgd"], boot["cr3"], *current_tasks,
    ]))
    records.append(record(ROOT_KIND_APIC_TIMER, 0xffffffff, apic_roots[0], [
        apic_roots[0]["target"],
    ]))
    records.append(record(ROOT_KIND_UART_PIO, 0xffffffff, uart_roots[0], [
        uart_roots[0]["target"],
    ]))
    handoff = handoff_roots[0]
    records.append(record(ROOT_KIND_HANDOFF_BRIDGE, 0xffffffff, handoff, [
        handoff["target"], handoff["alias"], handoff["physical"],
        handoff["bytes"], handoff["magic"], handoff["publish_target"],
        handoff["publish_alias"], handoff["publish_physical"],
        handoff["publish_bytes"], handoff["publication_cpu_flags"],
        handoff["publication_cpu_flags_bytes"],
    ]))
    if (any(value["pc"] != entries["cpu_root_entry"] or
            value["lstar"] != entries["lstar"] or
            value["idtr_address"] != entries["idt"] or
            value["cr3"] != entries["cr3"] for value in cpu_roots) or
            any(value["component_probe"] != entries["component_probe"]
                for value in cpu_roots) or
            boot["task_address"] != entries["boot_task"] or
            boot["mm_address"] != entries["boot_mm"] or
            boot["stack_address"] != entries["boot_stack"] or
            boot["pgd"] != entries["boot_mm_pgd"] or
            boot["cr3"] != entries["cr3"] or
            handoff["target"] != entries["handoff_preflight"] or
            handoff["alias"] != entries["handoff_alias"] or
            handoff["physical"] != entries["handoff_physical"] or
            handoff["bytes"] != entries["handoff_bytes"] or
            handoff["magic"] != entries["handoff_magic"] or
            handoff["code_sha256"] != entries["handoff_sha256"] or
            handoff["publish_target"] != entries["handoff_publish"] or
            handoff["publish_alias"] != entries["handoff_publish_alias"] or
            handoff["publish_physical"] !=
            entries["handoff_publish_physical"] or
            handoff["publish_bytes"] != entries["handoff_publish_bytes"] or
            handoff["publish_code_sha256"] !=
            entries["handoff_publish_sha256"] or
            handoff["publication_cpu_flags"] !=
            entries["publication_cpu_flags"] or
            handoff["publication_cpu_flags_bytes"] !=
            entries["publication_cpu_flags_bytes"] or
            handoff["descriptor_identity"] !=
            entries["handoff_descriptor_identity"]):
        fail("publication transaction entries differ from the root table")
    header = PUBLICATION_HEADER.pack(
        PUBLICATION_MAGIC, PUBLICATION_VERSION, PUBLICATION_HEADER.size,
        PUBLICATION_RECORD.size, len(records), PUBLICATION_EPOCH,
        PUBLICATION_FLAGS, digest_bytes(image_digest, "runtime image"),
        digest_bytes(root_table_digest, "root table"),
        digest_bytes(entry_points_digest, "entry points"),
        digest_bytes(boot_state_digest, "boot state"))
    return header + b"".join(records), {
        "roots": len(records), "cpu_roots": len(cpu_roots),
        "boot_task_mm_roots": len(boot_roots),
        "apic_timer_roots": len(apic_roots),
        "uart_pio_roots": len(uart_roots),
        "handoff_bridge_roots": len(handoff_roots),
    }


def generate(runtime: pathlib.Path, output: pathlib.Path) -> dict[str, Any]:
    manifest_path = runtime / "runtime-image.manifest.json"
    manifest = target_source_closure.load_canonical(manifest_path)
    if (manifest.get("artifact_kind") != "ebpfos-target-successor-runtime-image" or
            manifest.get("counts", {}).get("unknown") != 0 or
            manifest.get("counts", {}).get("native_fallback") != 0 or
            manifest.get("all_idt_vectors_owned") is not True or
            manifest.get("successor_page_tables_instantiated") is not True or
            manifest.get("compiled_boot_task_mm_state_materialized") is not True or
            manifest.get("compiled_boot_mm_bound_to_successor_cr3") is not True or
            manifest.get("per_cpu_current_task_bound_to_successor_state") is not True or
            manifest.get("per_cpu_successor_reverification_materialized") is not True or
            manifest.get("per_cpu_canonical_component_probe_materialized")
            is not True or
            manifest.get("component_probe_runs_successor_reverification")
            is not True or
            manifest.get("component_probe_runs_generated_verified_koperation")
            is not True or
            manifest.get("component_probe_switches_successor_gs") is not True or
            manifest.get("component_probe_uses_dynamic_koperation_abi")
            is not True or
            manifest.get("component_probe_runs_successor_state_store")
            is not True or
            manifest.get("component_probe_enters_compiled_cpu_idle")
            is not True or
            manifest.get("per_cpu_typed_arenas_instantiated") is not True or
            manifest.get("per_cpu_bpf_addressing_verifier_visible") is not True or
            manifest.get("per_cpu_gs_roots_materialized") is not True or
            manifest.get("per_cpu_gdt_tss_roots_materialized") is not True or
            manifest.get("per_cpu_descriptor_koperations_semantic_bound")
            is not True or
            manifest.get("successor_free_page_arena_instantiated") is not True or
            manifest.get("successor_application_migration_state_instantiated")
            is not True or
            manifest.get("successor_application_page_arena_instantiated")
            is not True or
            manifest.get("successor_root_publication_state_instantiated")
            is not True or
            manifest.get("successor_replacement_transaction_state_instantiated")
            is not True or
            manifest.get("successor_different_digest_replacement_materialized")
            is not True or
            manifest.get("successor_handoff_bridge_semantic_bound") is not True or
            manifest.get("successor_handoff_publish_semantic_bound") is not True or
            manifest.get("successor_handoff_alias_instantiated") is not True or
            manifest.get("successor_publication_cpu_flags_instantiated")
            is not True or
            manifest.get("successor_allocator_component_state_migration_required")
            is not True or
            manifest.get("publication_ready") is not False or
            manifest.get("execution_ready") is not False):
        fail("successor runtime is not a complete pre-publication staging input")
    for name, descriptor in manifest.get("artifacts", {}).items():
        path = runtime / name
        if (not path.is_file() or descriptor.get("file") != name or
                descriptor.get("bytes") != path.stat().st_size or
                descriptor.get("sha256") != source_component.sha256_file(path)):
            fail(f"successor runtime artifact identity differs: {name}")
    entries = target_source_closure.load_canonical(
        runtime / "runtime-entry-points.json")
    roots = target_component_graph.load_records(
        runtime / "machine-root-table.ndjson",
        manifest["artifacts"]["machine-root-table.ndjson"]["records"])
    runtime_symbols = target_component_graph.load_records(
        runtime / "runtime-symbols.ndjson",
        manifest["artifacts"]["runtime-symbols.ndjson"]["records"])
    resources = target_component_graph.load_records(
        runtime / "runtime-resources.ndjson",
        manifest["artifacts"]["runtime-resources.ndjson"]["records"])
    runtime_symbol_by_name = {
        value["name"]: value for value in runtime_symbols if value.get("name")
    }
    cpu_roots = sorted(
        (value for value in roots if value.get("kind") == "cpu-context"),
        key=lambda value: value["cpu"])
    component_probe = target_source_closure.load_canonical(
        runtime / "component-probe-lineage.json")
    idle_lineage = component_probe.get("idle_component_lineage")
    expected_idle_names = ["arch_cpu_idle_prepare", "cpuhp_online_idle"]
    idle_call_steps = [
        value for value in component_probe.get("steps", [])
        if value.get("target_symbol") in expected_idle_names
    ]
    if (component_probe != manifest.get("inputs", {}).get(
            "component_probe_lineage") or
            component_probe.get("source_symbol") != "cpu_startup_entry" or
            component_probe.get("provider_kind") !=
            "verified-koperation-leaf" or
            component_probe.get("fuel", 0) < 2 or
            component_probe.get("portal_index", -1) < 0 or
            component_probe.get("store_step", 0) >=
            component_probe.get("fuel", 0) or
            component_probe.get("portal_count") != 2 or
            component_probe.get("idle_portal_index", -1) < 0 or
            component_probe.get("idle_portal_abi") not in
            KNOWN_PORTAL_ABIS or
            component_probe.get("store_bytes") not in {1, 2, 4, 8} or
            component_probe.get("store_or_mask", 0) <= 0 or
            component_probe.get("store_address", 0) <= 0 or
            component_probe.get("store_resource_index", -1) < 0 or
            component_probe.get("portal_abi") !=
            target_successor_executor.PORTAL_ABI_DYNAMIC_GS_LOAD64 or
            component_probe.get("store_resource_kind") != 3 or
            not isinstance(component_probe.get("store_resource_identity"),
                           str) or
            not component_probe.get("steps") or
            component_probe["steps"][-1].get("transition") !=
            "verified-koperation-portal" or
            sum(value.get("transition") == "verified-koperation-portal"
                for value in component_probe["steps"]) != 2 or
            not isinstance(idle_lineage, list) or
            [value.get("name") for value in idle_lineage] !=
            expected_idle_names or len(idle_call_steps) != 2 or
            any(runtime_symbol_by_name.get(name, {}).get("id") !=
                idle_lineage[index].get("identity") or
                runtime_symbol_by_name.get(name, {}).get("virtual_address") !=
                idle_lineage[index].get("virtual_address") or
                runtime_symbol_by_name.get(name, {}).get("implementation") !=
                "canonical-bpf" or
                idle_call_steps[index].get("target_identity") !=
                idle_lineage[index].get("identity") or
                idle_call_steps[index].get("step") !=
                idle_lineage[index].get("call_step")
                for index, name in enumerate(expected_idle_names)) or
            component_probe.get("donor_resource") is not False or
            component_probe.get("native_fallback") != 0):
        fail("successor donor contract lacks generated component probe lineage")
    if (len(cpu_roots) != 4 or [value["cpu"] for value in cpu_roots] !=
            list(range(4)) or any(value.get("published") is not False or
                                  value.get("native_fallback") != 0 or
                                  value.get("percpu_instance") !=
                                  entries["percpu_instances"][value["cpu"]] or
                                  value.get("gs_base") !=
                                  entries["percpu_deltas"][value["cpu"]] or
                                  value.get("gdt_limit") !=
                                  entries["gdt_limit"] or
                                  value.get("tss_selector") !=
                                  entries["tss_selector"] or
                                  value.get("component_probe") !=
                                  entries["component_probe"] or
                                  value.get("component_probe_lineage_id") !=
                                  component_probe["id"] or
                                  value.get("component_probe_fuel") !=
                                  component_probe["fuel"] or
                                  value.get("component_probe_portal_index") !=
                                  component_probe["portal_index"] or
                                  value.get("component_probe_portal_abi") !=
                                  component_probe["portal_abi"] or
                                  value.get(
                                      "component_probe_descriptor_identity") !=
                                  component_probe["descriptor_identity"] or
                                  value.get(
                                      "component_probe_idle_portal_index") !=
                                  component_probe["idle_portal_index"] or
                                  value.get(
                                      "component_probe_idle_portal_abi") !=
                                  component_probe["idle_portal_abi"] or
                                  value.get(
                                      "component_probe_idle_descriptor_identity") !=
                                  component_probe["idle_descriptor_identity"] or
                                  value.get("component_probe_store_address") !=
                                  component_probe["store_address"] or
                                  value.get(
                                      "component_probe_store_resource_index") !=
                                  component_probe["store_resource_index"] or
                                  value.get(
                                      "component_probe_store_resource_identity") !=
                                  component_probe["store_resource_identity"] or
                                  value.get("component_probe_store_bytes") !=
                                  component_probe["store_bytes"] or
                                  value.get("component_probe_store_or_mask") !=
                                  component_probe["store_or_mask"] or
                                  value.get("descriptor_lineage_id") !=
                                  entries["cpu_descriptor_lineage"]
                                  for value in cpu_roots)):
        fail("successor donor contract lacks four unpublished CPU roots")
    boot_state = target_source_closure.load_canonical(
        runtime / "boot-task-mm-state.json")
    boot_roots = [value for value in roots
                  if value.get("kind") == "boot-task-single-mm"]
    apic_roots = [value for value in roots
                  if value.get("kind") == "apic-timer-vector"]
    uart_roots = [value for value in roots
                  if value.get("kind") == "uart-pio-component"]
    handoff_roots = [value for value in roots
                     if value.get("kind") == "handoff-bridge"]
    if len(handoff_roots) != 1:
        fail("successor donor contract lacks generated handoff bridge")
    handoff = handoff_roots[0]
    if (len(boot_roots) != 1 or
            boot_roots[0].get("state_identity") != boot_state.get("id") or
            boot_roots[0].get("task_address") != entries.get("boot_task") or
            boot_roots[0].get("mm_address") != entries.get("boot_mm") or
            boot_roots[0].get("stack_address") != entries.get("boot_stack") or
            boot_roots[0].get("pgd") != entries.get("boot_mm_pgd") or
            boot_roots[0].get("cr3") != entries.get("cr3") or
            boot_roots[0].get("published") is not False or
            boot_roots[0].get("donor_resource") is not False or
            boot_roots[0].get("native_fallback") != 0 or
            boot_state.get("published") is not False or
            boot_state.get("donor_resource") is not False or
            boot_state.get("native_fallback") != 0 or
            # The canonical entry loads the per-CPU current_task word and
            # dereferences the task through it, so the probe's state access is
            # an arena operand: LLVM stores the task as
            # RUNTIME_LAYOUT_ARENA_USER_BASE + its image offset.
            component_probe["store_address"] !=
            target_successor_runtime.RUNTIME_LAYOUT_ARENA_USER_BASE +
            boot_state["task"]["address"] - entries["virtual_base"] +
            component_probe["store_offset"] or
            component_probe["store_resource_identity"] not in {
                value["id"] for value in resources}):
        fail("successor donor contract lacks compiled boot task/MM state")
    store_resources = [
        value for value in resources
        if value["id"] == component_probe["store_resource_identity"]]
    if (len(store_resources) != 1 or
            store_resources[0]["kind"] != 3 or
            store_resources[0]["rights"] != 3 or
            store_resources[0]["donor_resource"] is not False or
            store_resources[0]["virtual_address"] >
            component_probe["store_address"] or
            component_probe["store_bytes"] >
            store_resources[0]["bytes"] -
            (component_probe["store_address"] -
             store_resources[0]["virtual_address"]) or
            # The arena view maps the same physical range as the task's own
            # successor resource, which is the state the compiled image owns.
            store_resources[0]["host_address"] +
            (component_probe["store_address"] -
             store_resources[0]["virtual_address"]) !=
            boot_state["task"]["address"] +
            component_probe["store_offset"]):
        fail("successor donor contract lacks compiled boot task/MM state")
    runtime_image = runtime / "successor-runtime.bin"
    image_digest = source_component.sha256_file(runtime_image)
    image_digest_bytes = bytes.fromhex(image_digest.removeprefix("sha256:"))
    root_table_path = runtime / "machine-root-table.ndjson"
    entry_points_path = runtime / "runtime-entry-points.json"
    boot_state_path = runtime / "boot-task-mm-state.json"
    transaction, transaction_counts = publication_transaction(
        roots, entries, image_digest,
        source_component.sha256_file(root_table_path),
        source_component.sha256_file(entry_points_path),
        source_component.sha256_file(boot_state_path))
    if (len(transaction) > entries["publication_capacity"] or
            entries["replacement_transaction_state"] <
            entries["publication_state"] + entries["publication_capacity"] or
            entries["replacement_transaction_state_bytes"] <= 0):
        fail("publication transaction overlaps successor replacement state")
    # Derived before a byte of the contract is written: an image whose
    # continuation record is absent, stale, duplicated or outside its own
    # bounds yields no contract at all, rather than one describing the part
    # that happened to parse.
    continuation = continuation_contract(
        manifest, runtime_image.read_bytes(), entries["virtual_base"])
    header = """\
/* Generated from one authenticated self-host successor runtime image. */
#ifndef EBPFOS_SUCCESSOR_DONOR_CONTRACT_H
#define EBPFOS_SUCCESSOR_DONOR_CONTRACT_H
#include <stdint.h>
#define EBPFOS_SUCCESSOR_IMAGE_PATH "/opt/ebpfos/successor-runtime.bin"
#define EBPFOS_SUCCESSOR_PUBLICATION_PATH "/opt/ebpfos/root-publication-transaction.bin"
"""
    header += f"#define EBPFOS_SUCCESSOR_IMAGE_BYTES {runtime_image.stat().st_size}ULL\n"
    for name in ("physical_load_base", "virtual_base", "cr3", "idt", "lstar",
                 "cpu_root_entry", "allocator_metadata", "free_page_arena",
                 "free_page_arena_physical", "free_page_bytes", "gdt_limit",
                 "application_state", "application_state_physical",
                 "application_state_bytes", "application_page_capacity",
                 "application_page_arena",
                 "application_page_arena_physical",
                 "application_page_arena_bytes",
                 "tss_selector", "boot_task", "boot_mm", "boot_stack",
                 "boot_mm_pgd", "cpu_entry_component"):
        header += f"#define EBPFOS_SUCCESSOR_{name.upper()} 0x{entries[name]:016x}ULL\n"
    header += (f"#define EBPFOS_SUCCESSOR_COMPONENT_PROBE "
               f"0x{entries['component_probe']:016x}ULL\n")
    header += (f"#define EBPFOS_SUCCESSOR_COMPONENT_PROBE_FUEL "
               f"{component_probe['fuel']}ULL\n")
    header += (f"#define EBPFOS_SUCCESSOR_COMPONENT_PROBE_PORTAL "
               f"{component_probe['portal_index']}ULL\n")
    header += (f"#define EBPFOS_SUCCESSOR_COMPONENT_PROBE_PORTAL_ABI "
               f"{component_probe['portal_abi']}ULL\n")
    header += (f"#define EBPFOS_SUCCESSOR_COMPONENT_PROBE_IDLE_PORTAL "
               f"{component_probe['idle_portal_index']}ULL\n")
    header += (f"#define EBPFOS_SUCCESSOR_COMPONENT_PROBE_IDLE_PORTAL_ABI "
               f"{component_probe['idle_portal_abi']}ULL\n")
    header += (f"#define EBPFOS_SUCCESSOR_COMPONENT_PROBE_STORE_ADDRESS "
               f"0x{component_probe['store_address']:016x}ULL\n")
    header += (f"#define EBPFOS_SUCCESSOR_COMPONENT_PROBE_STORE_RESOURCE "
               f"{component_probe['store_resource_index']}ULL\n")
    header += (f"#define EBPFOS_SUCCESSOR_COMPONENT_PROBE_STORE_BYTES "
               f"{component_probe['store_bytes']}ULL\n")
    header += (f"#define EBPFOS_SUCCESSOR_COMPONENT_PROBE_STORE_OR_MASK "
               f"0x{component_probe['store_or_mask']:x}ULL\n")
    header += (f"#define EBPFOS_SUCCESSOR_APIC_TIMER_TARGET "
               f"0x{apic_roots[0]['target']:016x}ULL\n")
    header += (f"#define EBPFOS_SUCCESSOR_UART_PIO_TARGET "
               f"0x{uart_roots[0]['target']:016x}ULL\n")
    for name in ("handoff_preflight", "handoff_alias", "handoff_physical",
                 "handoff_bytes", "handoff_magic", "handoff_publish",
                 "handoff_publish_alias", "handoff_publish_physical",
                 "handoff_publish_bytes", "publication_cpu_flags",
                 "publication_cpu_flags_bytes"):
        header += (f"#define EBPFOS_SUCCESSOR_{name.upper()} "
                   f"0x{entries[name]:016x}ULL\n")
    header += f"#define EBPFOS_SUCCESSOR_MAPPED_PAGES {manifest['counts']['mapped_pages']}ULL\n"
    header += f"#define EBPFOS_SUCCESSOR_PUBLICATION_BYTES {len(transaction)}ULL\n"
    header += f"#define EBPFOS_SUCCESSOR_PUBLICATION_HEADER_BYTES {PUBLICATION_HEADER.size}U\n"
    header += f"#define EBPFOS_SUCCESSOR_PUBLICATION_RECORD_BYTES {PUBLICATION_RECORD.size}U\n"
    header += f"#define EBPFOS_SUCCESSOR_PUBLICATION_ROOTS {transaction_counts['roots']}U\n"
    header += f"#define EBPFOS_SUCCESSOR_PUBLICATION_EPOCH {PUBLICATION_EPOCH}ULL\n"
    header += (f"#define EBPFOS_SUCCESSOR_PUBLICATION_STATE "
               f"0x{entries['publication_state']:016x}ULL\n")
    header += (f"#define EBPFOS_SUCCESSOR_PUBLICATION_CAPACITY "
               f"{entries['publication_capacity']}ULL\n")
    header += c_u64_array(
        "ebpfos_successor_cpu_stacks",
        [value["sp"] for value in cpu_roots])
    header += c_u64_array(
        "ebpfos_successor_cpu_contexts",
        [value["executor_context"] for value in cpu_roots])
    header += c_u64_array(
        "ebpfos_successor_executor_stacks",
        [value["executor_stack"] for value in cpu_roots])
    header += c_u64_array(
        "ebpfos_successor_percpu_instances",
        [value["percpu_instance"] for value in cpu_roots])
    header += c_u64_array(
        "ebpfos_successor_percpu_gs_bases",
        [value["gs_base"] for value in cpu_roots])
    header += c_u64_array(
        "ebpfos_successor_percpu_gdt",
        [value["gdt_address"] for value in cpu_roots])
    header += c_u64_array(
        "ebpfos_successor_percpu_tss",
        [value["tss_address"] for value in cpu_roots])
    header += c_u64_array(
        "ebpfos_successor_current_task_roots",
        boot_roots[0]["current_task_addresses"])
    header += "static const unsigned char ebpfos_successor_image_sha256[32] = { "
    header += ", ".join(f"0x{value:02x}" for value in image_digest_bytes)
    header += " };\n"
    stage = pathlib.Path(tempfile.mkdtemp(
        prefix=".target-successor-donor-contract-", dir=output.parent))
    try:
        transaction_path = stage / "root-publication-transaction.bin"
        transaction_path.write_bytes(transaction)
        header += c_digest_array(
            "ebpfos_successor_publication_sha256",
            bytes.fromhex(source_component.sha256_file(
                transaction_path).removeprefix("sha256:")))
        header += c_digest_array(
            "ebpfos_successor_root_table_sha256",
            bytes.fromhex(source_component.sha256_file(
                root_table_path).removeprefix("sha256:")))
        header += c_digest_array(
            "ebpfos_successor_entry_points_sha256",
            bytes.fromhex(source_component.sha256_file(
                entry_points_path).removeprefix("sha256:")))
        header += c_digest_array(
            "ebpfos_successor_boot_state_sha256",
            bytes.fromhex(source_component.sha256_file(
                boot_state_path).removeprefix("sha256:")))
        header += c_digest_array(
            "ebpfos_successor_handoff_sha256",
            digest_bytes(entries["handoff_sha256"], "handoff code"))
        header += c_digest_array(
            "ebpfos_successor_handoff_publish_sha256",
            digest_bytes(entries["handoff_publish_sha256"],
                         "handoff publish code"))
        header += c_digest_array(
            "ebpfos_successor_handoff_descriptor_identity",
            digest_bytes(entries["handoff_descriptor_identity"],
                         "handoff descriptor"))
        if continuation is None:
            header += "#define EBPFOS_SUCCESSOR_CONTINUATION_SEGMENT_OFFSET 0ULL\n"
            header += "#define EBPFOS_SUCCESSOR_CONTINUATION_SEGMENT_ADDRESS 0ULL\n"
            header += "#define EBPFOS_SUCCESSOR_CONTINUATION_SEGMENT_BYTES 0ULL\n"
            header += "#define EBPFOS_SUCCESSOR_CONTINUATION_EDGES 0U\n"
            header += "#define EBPFOS_SUCCESSOR_CONTINUATION_PROVIDERS 0U\n"
            header += "static const uint64_t ebpfos_successor_continuation_role_types[1] = { 0 };\n"
            header += "static const uint64_t ebpfos_successor_continuation_method_ids[1] = { 0 };\n"
            for name in ("components", "contents"):
                header += ("static const unsigned char "
                           f"ebpfos_successor_continuation_{name}[1][32] = {{ {{ 0 }} }};\n")
            for name in ("session_digest", "contract_sha256",
                         "epoch_binding"):
                header += ("static const unsigned char "
                           f"ebpfos_successor_continuation_{name}[32] = {{ 0 }};\n")
        else:
            # The optional program set is authenticated only when the image
            # actually carries one.  A base successor has no second package
            # to publish and therefore needs no synthetic empty contract.
            header += (f"#define EBPFOS_SUCCESSOR_CONTINUATION_SEGMENT_OFFSET "
                       f"0x{continuation['segment_offset']:016x}ULL\n")
            header += (f"#define EBPFOS_SUCCESSOR_CONTINUATION_SEGMENT_ADDRESS "
                       f"0x{continuation['segment_address']:016x}ULL\n")
            header += (f"#define EBPFOS_SUCCESSOR_CONTINUATION_SEGMENT_BYTES "
                       f"{continuation['segment_bytes']}ULL\n")
            header += (f"#define EBPFOS_SUCCESSOR_CONTINUATION_EDGES "
                       f"{continuation['edge_count']}U\n")
            header += (f"#define EBPFOS_SUCCESSOR_CONTINUATION_PROVIDERS "
                       f"{continuation['member_count']}U\n")
            header += c_u64_table("ebpfos_successor_continuation_role_types",
                                  continuation["role_types"])
            header += c_u64_table("ebpfos_successor_continuation_method_ids",
                                  continuation["method_ids"])
            header += c_digest_table(
                "ebpfos_successor_continuation_components",
                continuation["components"])
            header += c_digest_table(
                "ebpfos_successor_continuation_contents",
                continuation["contents"])
            header += c_digest_array(
                "ebpfos_successor_continuation_session_digest",
                continuation["session_digest"])
            header += c_digest_array(
                "ebpfos_successor_continuation_contract_sha256",
                continuation["contract_digest"])
            header += c_digest_array(
                "ebpfos_successor_continuation_epoch_binding",
                continuation["epoch_binding"])
        header += "#endif\n"
        header_path = stage / "successor-donor-contract.h"
        header_path.write_text(header, encoding="ascii")
        result = {
            "artifact_kind": "ebpfos-target-successor-donor-contract",
            "format_version": 1,
            "inputs": {
                "generator_sha256": source_component.sha256_file(
                    pathlib.Path(__file__).resolve()),
                "runtime_manifest_sha256":
                    source_component.sha256_file(manifest_path),
                "runtime_image_sha256": image_digest,
                "component_probe_lineage_id": component_probe["id"],
                "component_probe_descriptor_identity":
                    component_probe["descriptor_identity"],
                "component_probe_portal_abi":
                    component_probe["portal_abi"],
                "component_probe_idle_descriptor_identity":
                    component_probe["idle_descriptor_identity"],
                "component_probe_store_resource_identity":
                    component_probe["store_resource_identity"],
            },
            "counts": {
                "image_bytes": runtime_image.stat().st_size,
                "mapped_pages": manifest["counts"]["mapped_pages"],
                "cpus": 4, "percpu_instances": 4, "idt_vectors": 256,
                "cpu_descriptor_roots":
                    manifest["counts"]["cpu_descriptor_roots"],
                "component_probe_roots":
                    manifest["counts"]["component_probe_roots"],
                "component_probe_fuel": component_probe["fuel"],
                "component_probe_portal_abi":
                    component_probe["portal_abi"],
                "component_probe_idle_portals": 1,
                "component_probe_store_bytes":
                    component_probe["store_bytes"],
                "boot_task_roots": manifest["counts"]["boot_task_roots"],
                "boot_mm_roots": manifest["counts"]["boot_mm_roots"],
                "publication_roots": transaction_counts["roots"],
                "handoff_bridge_roots":
                    transaction_counts["handoff_bridge_roots"],
                "publication_state_pages":
                    manifest["counts"]["publication_state_pages"],
                "allocator_pages": manifest["counts"]["allocator_pages"],
                "application_state_pages":
                    manifest["counts"]["application_state_pages"],
                "application_page_capacity":
                    manifest["counts"]["application_page_capacity"],
                "unknown": 0, "native_fallback": 0,
            },
            "artifacts": {
                header_path.name: {
                    "file": header_path.name,
                    "bytes": header_path.stat().st_size,
                    "sha256": source_component.sha256_file(header_path),
                },
                transaction_path.name: {
                    "file": transaction_path.name,
                    "bytes": transaction_path.stat().st_size,
                    "sha256": source_component.sha256_file(transaction_path),
                },
            },
            "physical_staging_required": True,
            "per_cpu_state_staging_required": True,
            "cpu_descriptor_state_staging_required": True,
            "boot_task_mm_state_staging_required": True,
            "allocator_state_migration_required": True,
            "application_state_migration_required": True,
            "root_publication_required": True,
            "root_publication_transaction_materialized": True,
            "root_publication_transaction_atomic": True,
            "root_publication_transaction_policy_selectors": 0,
            "root_publication_transaction_successor_storage": True,
            "handoff_bridge_descriptor_bound": True,
            "handoff_bridge_preflight_required": True,
            "handoff_bridge_publish_required": True,
            "component_probe_verified_koperation_required": True,
            "component_probe_successor_gs_required": True,
            "component_probe_dynamic_koperation_abi_required": True,
            "component_probe_successor_state_store_required": True,
            "component_probe_compiled_cpu_idle_required": True,
            "publication_ready": False,
            "execution_ready": False,
        }
        (stage / "donor-contract.manifest.json").write_bytes(
            source_component.canonical(result))
        stage.rename(output)
        return result
    except BaseException:
        shutil.rmtree(stage, ignore_errors=True)
        raise


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--runtime", required=True)
    parser.add_argument("--output", required=True)
    args = parser.parse_args(sys.argv[1:] if argv is None else argv)
    runtime = pathlib.Path(args.runtime).resolve()
    output = pathlib.Path(args.output).resolve()
    try:
        if not output.parent.is_dir() or output.exists():
            fail("donor contract output boundary is invalid")
        result = generate(runtime, output)
    except (ContractError, OSError, ValueError, KeyError) as error:
        print(f"target-successor-donor-contract: {error}", file=sys.stderr)
        return 2
    print("TARGET_SUCCESSOR_DONOR_CONTRACT_INCOMPLETE bytes=%d mapped_pages=%d "
          "cpus=4 idt_vectors=256 physical_staging_required=1 "
          "component_probe_roots=4 root_publication_required=1 "
          "execution_ready=0" % (
              result["counts"]["image_bytes"],
              result["counts"]["mapped_pages"]))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
