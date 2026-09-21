#!/usr/bin/env python3
"""Map a relocated runtime image and execute its real successor executor."""

from __future__ import annotations

import argparse
import json
import pathlib
import re
import struct
import subprocess
import sys
import tempfile


ROOT = pathlib.Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools/component-gen"))

import source_component  # noqa: E402
import target_component_graph  # noqa: E402
import target_source_closure  # noqa: E402
import target_successor_executor  # noqa: E402
import target_successor_runtime  # noqa: E402
import target_successor_verifier  # noqa: E402


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("runtime")
    args = parser.parse_args()
    directory = pathlib.Path(args.runtime).resolve()
    manifest_path = directory / "runtime-image.manifest.json"
    manifest = target_source_closure.load_canonical(manifest_path)
    if (manifest.get("artifact_kind") != "ebpfos-target-successor-runtime-image" or
            not (manifest.get("all_relocations_applied") is True or
                 manifest.get("upstream_compiler_relocations_deferred")
                 is True) or
            manifest.get("wx_exclusive") is not True or
            manifest.get("compiled_tinyconfig_idt_instantiated") is not True or
            manifest.get("all_idt_vectors_owned") is not True or
            manifest.get("successor_page_tables_instantiated") is not True or
            manifest.get("successor_cr3_materialized") is not True or
            manifest.get("canonical_memset_accelerator_hash_bound") is not True or
            manifest.get("canonical_memcpy_accelerator_hash_bound") is not True or
            manifest.get("compiled_boot_task_mm_state_materialized") is not True or
            manifest.get("compiled_boot_mm_bound_to_successor_cr3") is not True or
            manifest.get("per_cpu_current_task_bound_to_successor_state") is not True or
            manifest.get("per_cpu_task_context_materialized") is not True or
            manifest.get("per_cpu_scheduler_roots_materialized") is not True or
            manifest.get("compiled_user_pointer_limit_materialized") is not True or
            manifest.get("machine_root_values_materialized") is not True or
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
            manifest.get("per_cpu_cr4_shadows_materialized") is not True or
            manifest.get("per_cpu_descriptor_koperations_semantic_bound")
            is not True or
            manifest.get("successor_free_page_arena_instantiated") is not True or
            manifest.get("successor_compiled_linux_buddy_state_instantiated")
            is not True or
            manifest.get("successor_allocator_intervals_disjoint") is not True or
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
            manifest.get("successor_handoff_alias_instantiated") is not True or
            manifest.get("successor_allocator_component_state_migration_required")
            is not True):
        raise ValueError("runtime probe input is incomplete")
    for name in ("successor-runtime.bin", "runtime-resources.ndjson",
                 "runtime-entry-points.json", "vector-root-table.ndjson",
                 "compiled-idt-lineage.json", "page-mappings.ndjson",
                 "cpu-descriptor-lineage.json",
                 "process-layout-lineage.json", "boot-task-mm-state.json",
                 "component-probe-lineage.json",
                 "replacement-transaction-lineage.json",
                 "machine-root-table.ndjson", "verifier-jobs.ndjson",
                 "percpu-instances.ndjson", "runtime-symbols.ndjson",
                 "applied-relocations.ndjson", "allocator-state.json"):
        path = directory / name
        if manifest["artifacts"][name]["sha256"] != \
                source_component.sha256_file(path):
            raise ValueError(f"runtime artifact identity differs: {name}")
    authoritative = (directory / "successor-runtime.bin").read_bytes()
    authoritative_entries = target_source_closure.load_canonical(
        directory / "runtime-entry-points.json")
    vector_roots_path = directory / "vector-root-table.ndjson"
    vector_roots = target_component_graph.load_records(
        vector_roots_path,
        manifest["artifacts"][vector_roots_path.name]["records"])
    resources_path = directory / "runtime-resources.ndjson"
    resources = target_component_graph.load_records(
        resources_path, manifest["artifacts"][resources_path.name]["records"])
    mappings_path = directory / "page-mappings.ndjson"
    mappings = target_component_graph.load_records(
        mappings_path, manifest["artifacts"][mappings_path.name]["records"])
    roots_path = directory / "machine-root-table.ndjson"
    roots = target_component_graph.load_records(
        roots_path, manifest["artifacts"][roots_path.name]["records"])
    verifier_jobs_path = directory / "verifier-jobs.ndjson"
    verifier_jobs = target_component_graph.load_records(
        verifier_jobs_path,
        manifest["artifacts"][verifier_jobs_path.name]["records"])
    percpu_path = directory / "percpu-instances.ndjson"
    percpu_instances = target_component_graph.load_records(
        percpu_path, manifest["artifacts"][percpu_path.name]["records"])
    symbols_path = directory / "runtime-symbols.ndjson"
    runtime_symbols = target_component_graph.load_records(
        symbols_path, manifest["artifacts"][symbols_path.name]["records"])
    relocations_path = directory / "applied-relocations.ndjson"
    applied_relocations = target_component_graph.load_records(
        relocations_path,
        manifest["artifacts"][relocations_path.name]["records"])
    allocator_state = target_source_closure.load_canonical(
        directory / "allocator-state.json")
    buddy_state = allocator_state.get("buddy")
    descriptor_lineage = target_source_closure.load_canonical(
        directory / "cpu-descriptor-lineage.json")
    process_layout_lineage = target_source_closure.load_canonical(
        directory / "process-layout-lineage.json")
    boot_state = target_source_closure.load_canonical(
        directory / "boot-task-mm-state.json")
    component_probe = target_source_closure.load_canonical(
        directory / "component-probe-lineage.json")
    replacement = target_source_closure.load_canonical(
        directory / "replacement-transaction-lineage.json")
    runtime_symbol_by_name = {
        value["name"]: value for value in runtime_symbols if value.get("name")
    }
    user_pointer_limit = authoritative_entries.get("user_pointer_limit", {})
    user_ptr_max_symbol = runtime_symbol_by_name.get("USER_PTR_MAX")
    expected_user_ptr_max = (1 << 47) - 4096
    user_ptr_fixups = [
        value for value in applied_relocations
        if value.get("state_symbol") == "USER_PTR_MAX"
    ]
    if (user_ptr_max_symbol is None or
            user_pointer_limit.get("identity") != user_ptr_max_symbol["id"] or
            user_pointer_limit.get("address") !=
            user_ptr_max_symbol["virtual_address"] or
            user_pointer_limit.get("value") != expected_user_ptr_max or
            user_pointer_limit.get("page_table_levels") != 4 or
            user_pointer_limit.get("owner") !=
            "successor-compiled-linux-state" or
            user_pointer_limit.get("donor_resource") is not False or
            user_pointer_limit.get("native_fallback") != 0 or
            struct.unpack_from(
                "<Q", authoritative,
                user_ptr_max_symbol["virtual_offset"])[0] !=
            expected_user_ptr_max or
            not user_ptr_fixups or
            any(value.get("applied_value") != expected_user_ptr_max or
                value.get("native_fallback") != 0
                for value in user_ptr_fixups)):
        raise ValueError("successor generated USER_PTR_MAX state differs")
    idle_lineage = component_probe.get("idle_component_lineage")
    expected_idle_names = ["arch_cpu_idle_prepare", "cpuhp_online_idle"]
    idle_call_steps = [
        value for value in component_probe.get("steps", [])
        if value.get("target_symbol") in expected_idle_names
    ]
    base = manifest["inputs"]["virtual_base"]
    deferred_compiler_relocations = [
        value for value in applied_relocations
        if value.get("resolution") ==
        "upstream-linux-verifier-jit-kfunc-deferred"
    ]
    deferred_compiler_count = manifest["counts"].get(
        "upstream_compiler_relocations")
    if not (isinstance(deferred_compiler_count, int) and
            deferred_compiler_count >= 0 and
            deferred_compiler_count ==
            len(deferred_compiler_relocations) and
            all(value.get("isa") == "bpf" and
                value.get("compiler_service_required") is True and
                value.get("applied_value") == -1 and
                value.get("type") == "R_BPF_64_32" and
                value.get("percpu_translation") is False and
                value.get("native_fallback") == 0 and
                isinstance(value.get("kfunc_btf_id"), int) and
                value["kfunc_btf_id"] > 0 and
                isinstance(value.get("object_btf_id"), int) and
                value["object_btf_id"] > 0 and
                isinstance(value.get("symbol"), str) and
                value["symbol"] and
                isinstance(value.get("place"), int) and
                base <= value["place"] and
                value["place"] + 8 <= base + len(authoritative)
                for value in deferred_compiler_relocations) and
            (manifest.get("all_relocations_applied") is True) ==
            (deferred_compiler_count == 0) and
            (manifest.get("upstream_compiler_relocations_deferred")
             is True) == (deferred_compiler_count > 0)):
        raise ValueError(
            "successor upstream compiler relocation is not an "
            "authenticated deferred BTF kfunc")
    memset_component = runtime_symbol_by_name.get(
        "__ebpfos_component_llvm_memset_p0_i64")
    memset_identity = authoritative_entries.get(
        "canonical_memset_accelerator_identity")
    memcpy_component = runtime_symbol_by_name.get(
        "__ebpfos_component_llvm_memcpy_p0_p0_i64")
    memcpy_identity = authoritative_entries.get(
        "canonical_memcpy_accelerator_identity")
    if (manifest["counts"].get("canonical_memory_accelerators") != 2 or
            memset_component is None or
            memset_component.get("implementation") != "canonical-bpf" or
            authoritative_entries.get("canonical_memset_accelerator") !=
            memset_component.get("virtual_address") or
            not isinstance(memset_identity, str) or
            re.fullmatch(r"sha256:[0-9a-f]{64}", memset_identity) is None or
            struct.unpack_from(
                "<Q", authoritative,
                authoritative_entries["canonical_memset_accelerator_pointer"] -
                base)[0] != memset_component["virtual_address"] or
            struct.unpack_from(
                "<Q", authoritative,
                authoritative_entries[
                    "canonical_memset_accelerator_identity_pointer"] -
                base)[0] != int(
                    memset_identity.removeprefix("sha256:")[:16], 16) or
            memcpy_component is None or
            memcpy_component.get("implementation") != "canonical-bpf" or
            authoritative_entries.get("canonical_memcpy_accelerator") !=
            memcpy_component.get("virtual_address") or
            not isinstance(memcpy_identity, str) or
            re.fullmatch(r"sha256:[0-9a-f]{64}", memcpy_identity) is None or
            struct.unpack_from(
                "<Q", authoritative,
                authoritative_entries["canonical_memcpy_accelerator_pointer"] -
                base)[0] != memcpy_component["virtual_address"] or
            struct.unpack_from(
                "<Q", authoritative,
                authoritative_entries[
                    "canonical_memcpy_accelerator_identity_pointer"] -
                base)[0] != int(
                    memcpy_identity.removeprefix("sha256:")[:16], 16)):
        raise ValueError("successor canonical memory accelerator differs")
    if (component_probe != manifest["inputs"].get("component_probe_lineage") or
            component_probe.get("source_symbol") != "cpu_startup_entry" or
            component_probe.get("provider_kind") !=
            "verified-koperation-leaf" or
            component_probe.get("fuel", 0) < 2 or
            component_probe.get("portal_index", -1) < 0 or
            component_probe.get("portal_abi") !=
            target_successor_executor.PORTAL_ABI_DYNAMIC_GS_LOAD64 or
            component_probe.get("portal_count") != 2 or
            component_probe.get("idle_portal_index", -1) < 0 or
            component_probe.get("idle_portal_index") ==
            component_probe.get("portal_index") or
            # The idle portal reaches a verified KOperation leaf (an atomic
            # exchange) whose descriptor is a direct template call, so its
            # ABI is direct rather than the dynamic gs load64 the state portal
            # uses.  Assert the relation that actually holds instead of
            # pinning a literal the descriptor no longer produces; the leaf
            # identity and the step-by-step transitions below stay pinned.
            component_probe.get("idle_provider_kind") !=
            "verified-koperation-leaf" or
            component_probe.get("idle_portal_abi") !=
            target_successor_executor.PORTAL_ABI_DIRECT or
            component_probe.get("store_step", 0) >=
            component_probe.get("fuel", 0) or
            component_probe.get("store_bytes") not in {1, 2, 4, 8} or
            component_probe.get("store_or_mask", 0) <= 0 or
            component_probe.get("store_address", 0) <= 0 or
            component_probe.get("store_resource_index", -1) < 0 or
            component_probe.get("store_resource_kind") != 3 or
            component_probe.get("donor_resource") is not False or
            component_probe.get("native_fallback") != 0 or
            len(component_probe.get("steps", [])) !=
            component_probe.get("fuel") or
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
                for index, name in enumerate(expected_idle_names))):
        raise ValueError("successor generated component KOperation probe differs")
    store_resource_index = component_probe["store_resource_index"]
    # The canonical entry reads the per-CPU current_task word and dereferences
    # the task through it, so the probe's state access is an arena operand:
    # the task word holds RUNTIME_LAYOUT_ARENA_USER_BASE + its image offset.
    expected_store_address = (
        target_successor_runtime.RUNTIME_LAYOUT_ARENA_USER_BASE +
        boot_state["task"]["address"] - base +
        component_probe["store_offset"])
    store_arena_resources = [
        value for value in resources
        if value["kind"] == 3 and value["rights"] == 3 and
        value["virtual_address"] <= expected_store_address and
        component_probe["store_bytes"] <=
        value["bytes"] - (expected_store_address - value["virtual_address"]) and
        value["virtual_address"] >=
        target_successor_runtime.RUNTIME_LAYOUT_ARENA_USER_BASE]
    if (store_resource_index >= len(resources) or
            resources[store_resource_index]["id"] !=
            component_probe.get("store_resource_identity") or
            resources[store_resource_index]["kind"] != 3 or
            resources[store_resource_index]["rights"] != 3 or
            resources[store_resource_index]["donor_resource"] is not False or
            resources[store_resource_index]["virtual_address"] >
            component_probe["store_address"] or
            component_probe["store_bytes"] >
            resources[store_resource_index]["bytes"] -
            (component_probe["store_address"] -
             resources[store_resource_index]["virtual_address"]) or
            component_probe["store_address"] != expected_store_address or
            len(store_arena_resources) != 1 or
            store_arena_resources[0]["id"] !=
            component_probe["store_resource_identity"]):
        raise ValueError("successor component state-store authority differs")
    idt_offset = authoritative_entries["idt"] - base
    if len(vector_roots) != 256 or idt_offset < 0 or \
            4096 > len(authoritative) - idt_offset:
        raise ValueError("compiled IDT extent differs")
    descriptor_ids = set()
    for index, value in enumerate(vector_roots):
        if (value.get("vector") != index or value.get("native_fallback") != 0 or
                value.get("donor_resource") is not False or
                value.get("descriptor_id") in descriptor_ids):
            raise ValueError("compiled IDT vector identity differs")
        descriptor_ids.add(value["descriptor_id"])
        low, segment, bits, middle, high, reserved = struct.unpack_from(
            "<HHHHII", authoritative, idt_offset + index * 16)
        target = low | middle << 16 | high << 32
        if (target != value["target"] or segment != value["segment"] or
                bits != value["bits"] or reserved):
            raise ValueError("compiled IDT descriptor bytes differ")
        executable = [resource for resource in resources
                      if resource["kind"] == 2 and resource["rights"] == 5 and
                      resource["virtual_address"] <= target <
                      resource["virtual_address"] + resource["bytes"]]
        if len(executable) != 1:
            raise ValueError("compiled IDT target lacks exact KOperation authority")
    invalid_op = vector_roots[6]
    fallback_offset = authoritative_entries["ud_fallback_pointer"] - base
    fallback = struct.unpack_from("<Q", authoritative, fallback_offset)[0]
    if (invalid_op.get("canonical_target_name") != "asm_exc_invalid_op" or
            invalid_op.get("canonical_target") != fallback):
        raise ValueError("invalid-op portal fallback identity differs")
    physical_base = authoritative_entries["physical_load_base"]
    page_table_offset = authoritative_entries["page_tables"] - base
    if authoritative_entries["cr3"] != physical_base + page_table_offset:
        raise ValueError("successor CR3 does not identify its page-table arena")
    physical_mask = 0x000ffffffffff000

    def physical_u64(physical: int, index: int) -> int:
        offset = physical - physical_base + index * 8
        if offset < 0 or 8 > len(authoritative) - offset:
            raise ValueError("successor page-table link escapes physical image")
        return struct.unpack_from("<Q", authoritative, offset)[0]

    for mapping in mappings:
        address = mapping["virtual_address"]
        pml4e = physical_u64(authoritative_entries["cr3"],
                             (address >> 39) & 0x1ff)
        pdpte = physical_u64(pml4e & physical_mask,
                            (address >> 30) & 0x1ff)
        pde = physical_u64(pdpte & physical_mask,
                          (address >> 21) & 0x1ff)
        pte = physical_u64(pde & physical_mask, (address >> 12) & 0x1ff)
        expected_write = "w" in mapping["permissions"]
        expected_nx = "x" not in mapping["permissions"]
        if (not pml4e & 1 or not pdpte & 1 or not pde & 1 or not pte & 1 or
                pte & physical_mask != mapping["physical_address"] or
                bool(pte & 2) != expected_write or
                bool(pte & (1 << 63)) != expected_nx or pte & 4):
            raise ValueError("successor page-table walk differs from W^X mapping")
    handoff_target = authoritative_entries["handoff_preflight"]
    handoff_alias = authoritative_entries["handoff_alias"]
    handoff_physical = authoritative_entries["handoff_physical"]
    handoff_bytes = authoritative_entries["handoff_bytes"]
    handoff_target_page = handoff_target & ~4095
    handoff_alias_page = handoff_alias & ~4095
    handoff_physical_page = handoff_physical & ~4095
    publication_flags = authoritative_entries["publication_cpu_flags"]
    publication_flags_alias = authoritative_entries[
        "publication_cpu_flags_alias"]
    publication_flags_physical = authoritative_entries[
        "publication_cpu_flags_physical"]
    publication_flags_alias_page = publication_flags_alias & ~4095
    publication_flags_physical_page = publication_flags_physical & ~4095
    handoff_primary_mappings = [
        value for value in mappings
        if value["virtual_address"] == handoff_target_page]
    handoff_alias_mappings = [
        value for value in mappings
        if value["virtual_address"] == handoff_alias_page]
    publication_flags_alias_mappings = [
        value for value in mappings
        if value["virtual_address"] == publication_flags_alias_page]
    handoff_offset = handoff_target - base
    if (manifest["counts"].get("mapped_pages") != len(mappings) or
            manifest["counts"].get("handoff_alias_mappings") != 2 or
            manifest["counts"].get("handoff_bridge_roots") != 1 or
            manifest["counts"].get("machine_roots") != 8 or
            len(handoff_primary_mappings) != 1 or
            len(handoff_alias_mappings) != 1 or
            len(publication_flags_alias_mappings) != 1 or
            handoff_alias != 0xffff888000000000 + handoff_physical or
            handoff_target != base + handoff_physical - physical_base or
            handoff_target & 4095 != handoff_alias & 4095 or
            handoff_target & 4095 != handoff_physical & 4095 or
            handoff_bytes < 1 or handoff_bytes >
            4096 - (handoff_target & 4095) or
            handoff_primary_mappings[0]["physical_address"] !=
            handoff_physical_page or
            handoff_alias_mappings[0]["physical_address"] !=
            handoff_physical_page or
            publication_flags != base + publication_flags_physical -
            physical_base or
            publication_flags_alias != 0xffff888000000000 +
            publication_flags_physical or
            authoritative_entries["publication_cpu_flags_bytes"] != 32 or
            publication_flags_alias_mappings[0]["physical_address"] !=
            publication_flags_physical_page or
            handoff_primary_mappings[0]["permissions"] != "rx" or
            handoff_alias_mappings[0]["permissions"] != "rx" or
            publication_flags_alias_mappings[0]["permissions"] != "rw" or
            source_component.sha256_bytes(authoritative[
                handoff_offset:handoff_offset + handoff_bytes]) !=
            authoritative_entries["handoff_sha256"]):
        raise ValueError("successor generated handoff alias differs")
    idt_resources = [value for value in resources
                     if value["virtual_address"] == authoritative_entries["idt"] and
                     value["bytes"] == 4096 and value["permissions"] == "r"]
    page_table_resources = [value for value in resources
                            if value["kind"] == 7 and
                            value["virtual_address"] ==
                            authoritative_entries["page_tables"]]
    idt_mappings = [value for value in mappings
                    if value["virtual_address"] == authoritative_entries["idt"] and
                    value["permissions"] == "r"]
    if (len(idt_resources) != 1 or len(page_table_resources) != 1 or
            len(idt_mappings) != 1):
        raise ValueError("successor IDT/page-table typed ownership differs")
    allocator_metadata_resources = [
        value for value in resources
        if value["kind"] == 8 and value["virtual_address"] ==
        authoritative_entries["allocator_metadata"] and value["bytes"] == 4096]
    allocator_page_resources = [
        value for value in resources
        if value["kind"] == 9 and value["virtual_address"] ==
        authoritative_entries["free_page_arena"] and value["bytes"] ==
        authoritative_entries["free_page_bytes"]]
    metadata_offset = authoritative_entries["allocator_metadata"] - base
    metadata = authoritative[metadata_offset:metadata_offset + 4096]
    (magic, version, page_bytes, epoch, arena_virtual, arena_physical,
     pages, bitmap_bytes, reserved) = struct.unpack_from(
         "<8sIIQQQQII", metadata)
    bitmap_offset = struct.calcsize("<8sIIQQQQII")
    bitmap = metadata[bitmap_offset:bitmap_offset + bitmap_bytes]
    if (len(allocator_metadata_resources) != 1 or
            len(allocator_page_resources) != 1 or
            magic != b"EBPFOSPA" or version != 1 or page_bytes != 4096 or
            epoch != 1 or reserved or
            arena_virtual != authoritative_entries[
                "application_page_arena"] or
            arena_physical != authoritative_entries[
                "application_page_arena_physical"] or
            pages != manifest["counts"]["allocator_pages"] or
            allocator_state["arena_pages"] !=
            authoritative_entries["free_page_bytes"] // 4096 or
            allocator_state["free_pages"] !=
            manifest["counts"]["allocator_free_pages"] or
            allocator_state["reserved_pages"] !=
            manifest["counts"]["allocator_reserved_pages"] or
            allocator_state["free_pages"] +
            allocator_state["reserved_pages"] != pages or
            sum(value.bit_count() for value in bitmap) !=
            allocator_state["free_pages"] or
            not isinstance(buddy_state, dict) or
            buddy_state.get("start_page") !=
            allocator_state["application_start_page"] + pages or
            buddy_state.get("pages") + buddy_state.get("start_page") !=
            allocator_state["arena_pages"] or
            buddy_state.get("pages") !=
            manifest["counts"]["allocator_buddy_pages"] or
            buddy_state.get("blocks") !=
            manifest["counts"]["allocator_buddy_blocks"] or
            buddy_state.get("pcp_instances") != 4 or
            buddy_state.get("donor_resource") is not False or
            buddy_state.get("native_fallback") != 0 or
            authoritative_entries["linux_buddy_page_arena"] !=
            authoritative_entries["free_page_arena"] +
            buddy_state["start_page"] * 4096 or
            authoritative_entries["linux_buddy_page_arena_physical"] !=
            authoritative_entries["free_page_arena_physical"] +
            buddy_state["start_page"] * 4096 or
            authoritative_entries["linux_buddy_page_bytes"] !=
            buddy_state["pages"] * 4096 or
            authoritative_entries["linux_buddy_pgdat"] !=
            buddy_state["pgdat"] or
            authoritative_entries["linux_buddy_zone"] !=
            buddy_state["zone"]):
        raise ValueError("successor typed free-page allocator arena differs")
    app_state_offset = authoritative_entries["application_state"] - base
    app_state = authoritative[
        app_state_offset:app_state_offset +
        authoritative_entries["application_state_bytes"]]
    app_state_resources = [
        value for value in resources
        if value["virtual_address"] ==
        authoritative_entries["application_state"] and
        value["bytes"] == authoritative_entries["application_state_bytes"] and
        value["rights"] == 3 and value["donor_resource"] is False]
    if (len(app_state_resources) != 1 or any(app_state) or
            authoritative_entries["application_state_physical"] !=
            authoritative_entries["physical_load_base"] + app_state_offset or
            authoritative_entries["application_page_arena"] !=
            authoritative_entries["free_page_arena"] +
            allocator_state["application_start_page"] * 4096 or
            authoritative_entries["application_page_arena_physical"] !=
            authoritative_entries["free_page_arena_physical"] +
            allocator_state["application_start_page"] * 4096 or
            authoritative_entries["application_page_arena_bytes"] !=
            allocator_state["bytes"] or
            manifest["counts"]["application_state_pages"] !=
            target_successor_runtime.APP_STATE_BYTES // 4096 or
            authoritative_entries["application_page_capacity"] !=
            (target_successor_runtime.APP_STATE_BYTES -
             target_successor_runtime.APP_STATE_HEADER_BYTES) //
            target_successor_runtime.APP_PAGE_RECORD_BYTES):
        raise ValueError("successor application migration arena differs")
    publication_resources = [
        value for value in resources
        if value["kind"] == 10 and value["rights"] == 3 and
        value["virtual_address"] == authoritative_entries["publication_state"] and
        value["bytes"] == target_successor_runtime.PUBLICATION_STATE_BYTES and
        value["donor_resource"] is False]
    publication_offset = authoritative_entries["publication_state"] - base
    publication_state = authoritative[
        publication_offset:publication_offset +
        target_successor_runtime.PUBLICATION_STATE_BYTES]
    if (len(publication_resources) != 1 or
            manifest["counts"]["publication_state_pages"] != 1 or
            authoritative_entries["publication_capacity"] !=
            target_successor_runtime.PUBLICATION_TRANSACTION_BYTES or
            authoritative_entries["replacement_transaction_state"] !=
            authoritative_entries["publication_state"] +
            target_successor_runtime.PUBLICATION_TRANSACTION_BYTES or
            authoritative_entries["replacement_transaction_state_bytes"] !=
            target_successor_runtime.REPLACEMENT_TRANSACTION_STATE_BYTES or
            len(publication_state) != 4096 or any(publication_state)):
        raise ValueError("successor root publication state differs")
    cpu_roots = [value for value in roots if value["kind"] == "cpu-context"]
    if (len(cpu_roots) != 4 or {value["cpu"] for value in cpu_roots} !=
            {0, 1, 2, 3} or
            any(value["pc"] != authoritative_entries["cpu_root_entry"] or
                value["lstar"] != authoritative_entries["lstar"] or
                value["idtr_address"] != authoritative_entries["idt"] or
                value["cr3"] != authoritative_entries["cr3"] or
                value["component_probe"] !=
                authoritative_entries["component_probe"] or
                value.get("component_probe_lineage_id") !=
                component_probe["id"] or
                value.get("component_probe_fuel") != component_probe["fuel"] or
                value.get("component_probe_portal_index") !=
                component_probe["portal_index"] or
                value.get("component_probe_portal_abi") !=
                component_probe["portal_abi"] or
                value.get("component_probe_descriptor_identity") !=
                component_probe["descriptor_identity"] or
                value.get("component_probe_idle_portal_index") !=
                component_probe["idle_portal_index"] or
                value.get("component_probe_idle_portal_abi") !=
                component_probe["idle_portal_abi"] or
                value.get("component_probe_idle_descriptor_identity") !=
                component_probe["idle_descriptor_identity"] or
                value.get("component_probe_store_address") !=
                component_probe["store_address"] or
                value.get("component_probe_store_resource_index") !=
                component_probe["store_resource_index"] or
                value.get("component_probe_store_resource_identity") !=
                component_probe["store_resource_identity"] or
                value.get("component_probe_store_bytes") !=
                component_probe["store_bytes"] or
                value.get("component_probe_store_or_mask") !=
                component_probe["store_or_mask"] or
                value["executor_context"] !=
                authoritative_entries["executor_contexts"][value["cpu"]] or
                value["executor_stack"] !=
                authoritative_entries["executor_stacks"][value["cpu"]] or
                value["transaction_context"] !=
                authoritative_entries["transaction_contexts"][value["cpu"]] or
                value["transaction_stack"] !=
                authoritative_entries["transaction_stacks"][value["cpu"]] or
                value["percpu_instance"] !=
                authoritative_entries["percpu_instances"][value["cpu"]] or
                value["percpu_bytes"] != authoritative_entries["percpu_bytes"] or
                value["gs_base"] !=
                authoritative_entries["percpu_deltas"][value["cpu"]] or
                value.get("cr4_shadow_address") !=
                authoritative_entries["cpu_cr4_shadow_addresses"][
                    value["cpu"]] or
                value.get("cr4_shadow_lineage_id") !=
                authoritative_entries["cpu_cr4_shadow_lineage"]["id"] or
                value["gdt_limit"] != authoritative_entries["gdt_limit"] or
                value["tss_selector"] !=
                authoritative_entries["tss_selector"] or
                value["descriptor_lineage_id"] !=
                authoritative_entries["cpu_descriptor_lineage"] or
                value["published"] is not False or
                value["native_fallback"] != 0 for value in cpu_roots)):
        raise ValueError("successor four-CPU root values differ")
    if (len(set(authoritative_entries["executor_contexts"])) != 4 or
            len(set(authoritative_entries["executor_stacks"])) != 4 or
            len(set(authoritative_entries["portal_contexts"])) != 4 or
            len(set(authoritative_entries["transaction_contexts"])) != 4 or
            len(set(authoritative_entries["transaction_stacks"])) != 4 or
            len(set(authoritative_entries["percpu_instances"])) != 4 or
            manifest["counts"].get("component_probe_roots") != 4 or
            manifest["counts"].get("task_context_preempt_roots") != 4 or
            manifest["counts"].get("scheduler_cpu_roots") != 4 or
            manifest["counts"].get("scheduler_task_roots") != 1 or
            manifest.get("boot_task_scheduler_class_materialized") is not True):
        raise ValueError("successor executor state is shared across CPUs")

    percpu_instances.sort(key=lambda value: value["cpu"])
    cr4_lineage = authoritative_entries["cpu_cr4_shadow_lineage"]
    if (len(percpu_instances) != 4 or
            [value["cpu"] for value in percpu_instances] != list(range(4)) or
            [value["virtual_address"] for value in percpu_instances] !=
            authoritative_entries["percpu_instances"] or
            [value["percpu_delta"] for value in percpu_instances] !=
            authoritative_entries["percpu_deltas"] or
            [value["cr4_shadow_address"] for value in percpu_instances] !=
            authoritative_entries["cpu_cr4_shadow_addresses"] or
            cr4_lineage.get("symbol") != "cpu_tlbstate" or
            cr4_lineage.get("structure") != "tlb_state" or
            cr4_lineage.get("member") != "cr4" or
            cr4_lineage.get("owner") != "successor-typed-percpu-arena" or
            cr4_lineage.get("donor_resource") is not False or
            cr4_lineage.get("native_fallback") != 0 or
            any(value["bytes"] != authoritative_entries["percpu_bytes"] or
                value["template_virtual_address"] !=
                authoritative_entries["percpu_template"] or
                value["gdt_address"] & 4095 or value["tss_address"] & 4095 or
                value["gdt_limit"] != authoritative_entries["gdt_limit"] or
                value["tss_selector"] !=
                authoritative_entries["tss_selector"] or
                value["descriptor_lineage_id"] != descriptor_lineage["id"] or
                value["donor_resource"] is not False or
                value["native_fallback"] != 0 for value in percpu_instances)):
        raise ValueError("successor generated per-CPU typed arenas differ")
    for value in percpu_instances:
        preempt_offset = value["preempt_count_address"] - base
        runqueue_current_offset = value["runqueue_current_address"] - base
        runqueue_idle_offset = value["runqueue_idle_address"] - base
        scheduler_task_class_offset = \
            value["scheduler_task_class_address"] - base
        shadow_offset = value["cr4_shadow_address"] - base
        if (value.get("preempt_count_value") != 1 or
                preempt_offset < value["virtual_offset"] or
                preempt_offset + 4 >
                value["virtual_offset"] + value["bytes"] or
                struct.unpack_from("<I", authoritative, preempt_offset)[0] != 1 or
                value["runqueue_current_task"] !=
                boot_state["task"]["address"] or
                value["runqueue_idle_task"] !=
                boot_state["task"]["address"] or
                struct.unpack_from(
                    "<Q", authoritative, runqueue_current_offset)[0] !=
                value["runqueue_current_task"] or
                struct.unpack_from(
                    "<Q", authoritative, runqueue_idle_offset)[0] !=
                value["runqueue_idle_task"] or
                value["scheduler_task_class_address"] !=
                boot_state["task"]["address"] +
                process_layout_lineage["task_struct"]["members"]
                ["sched_class"]["offset"] or
                struct.unpack_from(
                    "<Q", authoritative, scheduler_task_class_offset)[0] !=
                value["scheduler_task_class"] or
                shadow_offset < value["virtual_offset"] or
                shadow_offset + 8 >
                value["virtual_offset"] + value["bytes"] or
                struct.unpack_from("<Q", authoritative, shadow_offset)[0] !=
                (1 << 64) - 1):
            raise ValueError("successor pre-publication CR4 shadow differs")
    def symbol_offset(name: str) -> int:
        values = [value for value in runtime_symbols if value["name"] == name]
        offsets = {value["virtual_offset"] for value in values}
        if len(offsets) != 1:
            raise ValueError(f"successor runtime symbol is ambiguous: {name}")
        return values[0]["virtual_offset"]

    per_cpu_offset = symbol_offset("__per_cpu_offset")
    pcpu_base = symbol_offset("pcpu_base_addr")
    if (list(struct.unpack_from("<QQQQ", authoritative, per_cpu_offset)) !=
            authoritative_entries["percpu_deltas"] or
            struct.unpack_from("<Q", authoritative, pcpu_base)[0] !=
            authoritative_entries["percpu_template"]):
        raise ValueError("successor Linux per-CPU offset table differs")
    for value in percpu_instances:
        number_offset = value["cpu_number_address"] - base
        top_offset = value["cpu_stack_top_address"] - base
        irq_offset = value["hardirq_stack_pointer_address"] - base
        if (struct.unpack_from("<I", authoritative, number_offset)[0] !=
                value["cpu"] or
                struct.unpack_from("<Q", authoritative, top_offset)[0] !=
                value["cpu_stack_top"] or
                struct.unpack_from("<Q", authoritative, irq_offset)[0] !=
                value["hardirq_stack_top"]):
            raise ValueError("successor per-CPU generated state differs")
        selector = value["tss_selector"]
        descriptor_offset = value["gdt_address"] - base + selector
        descriptor = authoritative[descriptor_offset:descriptor_offset + 16]
        if (len(descriptor) != 16 or
                source_component.sha256_bytes(descriptor) !=
                value["tss_descriptor_sha256"] or descriptor[5] != 0x89):
            raise ValueError("successor generated TSS descriptor identity differs")
        limit = int.from_bytes(descriptor[0:2], "little") | \
            (descriptor[6] & 0x0f) << 16
        descriptor_base = (int.from_bytes(descriptor[2:4], "little") |
                           descriptor[4] << 16 | descriptor[7] << 24 |
                           int.from_bytes(descriptor[8:12], "little") << 32)
        tss_members = descriptor_lineage["x86_hw_tss"]["members"]
        tss_offset = value["tss_address"] - base
        if (descriptor_base != value["tss_address"] or
                limit != value["tss_limit"] or
                struct.unpack_from(
                    "<Q", authoritative,
                    tss_offset + tss_members["sp0"]["offset"])[0] !=
                value["tss_sp0"]):
            raise ValueError("successor generated TSS state differs")
        for ist, top in value["tss_ist"].items():
            actual = struct.unpack_from(
                "<Q", authoritative,
                tss_offset + tss_members["ist"]["offset"] +
                (int(ist) - 1) * 8)[0]
            if actual != top:
                raise ValueError("successor generated TSS IST root differs")
        context_offset = value["cpu"]
        context_address = authoritative_entries["executor_contexts"][context_offset]
        context_values = struct.unpack_from(
            "<QQQQ", authoritative, context_address - base + 112)
        if context_values != (
                value["gdt_address"], value["tss_address"],
                value["gdt_limit"], value["tss_selector"]):
            raise ValueError("successor descriptor root context differs")
    if (process_layout_lineage.get("source") !=
            "compiled-tinyconfig-elf-dwarf-anonymous-member-closure" or
            process_layout_lineage.get("native_fallback") != 0 or
            process_layout_lineage.get("donor_resource") is not False or
            process_layout_lineage !=
            manifest["inputs"]["process_layout_lineage"] or
            boot_state.get("layout_lineage_id") !=
            process_layout_lineage.get("id") or
            boot_state.get("owner") != "successor-compiled-linux-state" or
            boot_state.get("donor_resource") is not False or
            boot_state.get("native_fallback") != 0 or
            boot_state.get("published") is not False or
            boot_state.get("cpu_count") != 4):
        raise ValueError("successor compiled process/MM lineage differs")
    task_members = process_layout_lineage["task_struct"]["members"]
    mm_pgd = process_layout_lineage["mm_pgd"]
    if (not {"stack", "mm", "active_mm"}.issubset(task_members) or
            mm_pgd.get("member") != "pgd" or
            mm_pgd.get("anonymous_depth", 0) < 1 or
            mm_pgd.get("offset") >=
            process_layout_lineage["mm_struct"]["bytes"]):
        raise ValueError("successor compiled process/MM member layout differs")

    def one_symbol(name: str) -> dict:
        values = [value for value in runtime_symbols if value["name"] == name]
        identities = {(value["id"], value["virtual_address"],
                       value["virtual_offset"], value["bytes"],
                       value["implementation"]) for value in values}
        if len(identities) != 1:
            raise ValueError(f"successor runtime symbol differs: {name}")
        value = values[0]
        return value

    init_task = one_symbol("init_task")
    init_mm = one_symbol("init_mm")
    init_top_pgt = one_symbol("init_top_pgt")
    if (init_task["implementation"] != "canonical-bpf" or
            init_task["bytes"] !=
            process_layout_lineage["task_struct"]["bytes"] or
            init_mm["implementation"] != "canonical-bpf" or
            init_mm["bytes"] < process_layout_lineage["mm_struct"]["bytes"] or
            init_top_pgt["implementation"] !=
            "generated-assembly-semantic" or init_top_pgt["bytes"] != 4096 or
            boot_state["task"]["identity"] != init_task["id"] or
            boot_state["task"]["address"] != init_task["virtual_address"] or
            boot_state["mm"]["identity"] != init_mm["id"] or
            boot_state["mm"]["address"] != init_mm["virtual_address"] or
            boot_state["mm"]["compiled_initial_pgd"] !=
            init_top_pgt["virtual_address"] or
            boot_state["mm"]["compiled_initial_pgd_identity"] !=
            init_top_pgt["id"] or
            boot_state["mm"]["kernel_pgd_template"] !=
            init_top_pgt["virtual_address"] or
            boot_state["mm"]["successor_pgd"] !=
            authoritative_entries["page_tables"] or
            boot_state["mm"]["successor_pgd"] !=
            authoritative_entries["boot_mm_pgd"] or
            boot_state["mm"]["cr3"] != authoritative_entries["cr3"] or
            authoritative_entries["boot_task"] != init_task["virtual_address"] or
            authoritative_entries["boot_mm"] != init_mm["virtual_address"] or
            authoritative_entries["boot_stack"] !=
            boot_state["stack"]["address"] or
            authoritative_entries["boot_state_identity"] != boot_state["id"] or
            authoritative_entries["process_layout_lineage"] !=
            process_layout_lineage["id"]):
        raise ValueError("successor compiled boot task/MM identities differ")

    pgd_template = authoritative[
        init_top_pgt["virtual_offset"]:
        init_top_pgt["virtual_offset"] + 4096]
    successor_pgd = authoritative[
        authoritative_entries["boot_mm_pgd"] - base:
        authoritative_entries["boot_mm_pgd"] - base + 4096]
    if (pgd_template != successor_pgd or
            not any(pgd_template[256 * 8:])):
        raise ValueError(
            "successor userspace PGD template lacks generated kernel roots")

    def state_u64(address: int) -> int:
        offset = address - base
        if offset < 0 or 8 > len(authoritative) - offset:
            raise ValueError("successor boot state pointer escapes image")
        return struct.unpack_from("<Q", authoritative, offset)[0]

    if (state_u64(init_task["virtual_address"] +
                  task_members["stack"]["offset"]) !=
            boot_state["stack"]["address"] or
            state_u64(init_task["virtual_address"] +
                      task_members["mm"]["offset"]) != 0 or
            state_u64(init_task["virtual_address"] +
                      task_members["active_mm"]["offset"]) !=
            init_mm["virtual_address"] or
            state_u64(init_mm["virtual_address"] + mm_pgd["offset"]) !=
            authoritative_entries["page_tables"] or
            boot_state["compiled_task_mm"] != 0 or
            boot_state["compiled_task_active_mm"] != init_mm["virtual_address"] or
            boot_state["current_task_addresses"] !=
            [value["current_task_address"] for value in percpu_instances] or
            # The per-CPU current_task words hold the successor arena alias of
            # init_task (RUNTIME_LAYOUT_ARENA_USER_BASE + its image offset),
            # not the kernel virtual address: the arena alias is what the
            # compiled percpu roots resolve through.  Read the constant from
            # the generator so this expectation cannot drift from the emitter
            # that produced the bytes.
            boot_state["current_task_pointers"] !=
            [target_successor_runtime.RUNTIME_LAYOUT_ARENA_USER_BASE +
             init_task["virtual_address"] - authoritative_entries["virtual_base"]]
            * len(percpu_instances) or
            # Each per-CPU current_task word must hold that same arena alias;
            # the compiled percpu roots resolve the task through the arena,
            # not through the kernel virtual address.
            any(state_u64(address) != pointer
                for address, pointer in zip(
                    boot_state["current_task_addresses"],
                    boot_state["current_task_pointers"]))):
        raise ValueError("successor compiled boot task/MM state bytes differ")
    resources_by_id = {value["id"]: value for value in resources}
    if len(resources_by_id) != len(resources):
        raise ValueError("successor authority resource identity is duplicated")
    expected_boot_resources = (
        (boot_state["task"]["resource_identity"], 3,
         init_task["virtual_address"], init_task["bytes"]),
        (boot_state["mm"]["resource_identity"], 3,
         init_mm["virtual_address"], init_mm["bytes"]),
        (boot_state["stack"]["resource_identity"], 4,
         boot_state["stack"]["address"], boot_state["stack"]["bytes"]),
        (boot_state["mm"]["page_table_resource_identity"], 7,
         authoritative_entries["page_tables"],
         manifest["counts"]["page_table_pages"] * 4096),
    )
    for identity, kind, address, bytes_count in expected_boot_resources:
        resource = resources_by_id.get(identity)
        if (resource is None or resource["kind"] != kind or
                resource["rights"] != 3 or
                resource["virtual_address"] > address or
                bytes_count > resource["bytes"] -
                (address - resource["virtual_address"]) or
                resource["donor_resource"] is not False):
            raise ValueError("successor compiled boot state authority differs")
    boot_roots = [value for value in roots
                  if value["kind"] == "boot-task-single-mm"]
    if (len(boot_roots) != 1 or
            boot_roots[0]["task_identity"] != init_task["id"] or
            boot_roots[0]["mm_identity"] != init_mm["id"] or
            boot_roots[0]["stack_identity"] != boot_state["stack"]["identity"] or
            boot_roots[0]["pgd"] != authoritative_entries["page_tables"] or
            boot_roots[0]["cr3"] != authoritative_entries["cr3"] or
            boot_roots[0]["current_task_addresses"] !=
            boot_state["current_task_addresses"] or
            boot_roots[0]["layout_lineage_id"] !=
            process_layout_lineage["id"] or
            boot_roots[0]["state_identity"] != boot_state["id"] or
            boot_roots[0]["published"] is not False or
            boot_roots[0]["donor_resource"] is not False or
            boot_roots[0]["native_fallback"] != 0):
        raise ValueError("successor compiled boot task/MM root differs")
    active_ist = sorted({value["bits"] & 7 for value in vector_roots
                         if value["bits"] & 7})
    if (descriptor_lineage.get("source") !=
            "compiled-tinyconfig-elf-dwarf-koperation-semantics" or
            descriptor_lineage.get("native_fallback") != 0 or
            descriptor_lineage.get("donor_resource") is not False or
            descriptor_lineage.get("active_ist_indices") != active_ist or
            descriptor_lineage.get("gdt_limit") !=
            authoritative_entries["gdt_limit"] or
            descriptor_lineage.get("tss_selector") !=
            authoritative_entries["tss_selector"] or
            descriptor_lineage.get("lgdt_koperation_identity") ==
            descriptor_lineage.get("ltr_koperation_identity")):
        raise ValueError("successor compiled CPU descriptor lineage differs")
    # Every LDDW the verifier/executor must read through the per-CPU source
    # register, in both its template-address and per-CPU pointer-root forms.
    translated = [value for value in applied_relocations
                  if value.get("percpu_translation") is True]
    if (len(translated) !=
            manifest["counts"]["percpu_translated_lddw_relocations"] or
            not translated):
        raise ValueError("successor per-CPU relocation certificate count differs")
    for value in translated:
        offset = value["place"] - base
        immediate = (struct.unpack_from("<I", authoritative, offset + 4)[0] |
                     struct.unpack_from("<I", authoritative, offset + 12)[0] << 32)
        if (authoritative[offset] != 0x18 or
                authoritative[offset + 1] >> 4 !=
                target_successor_verifier.PERCPU_LDDW_SRC_REG or
                immediate < authoritative_entries["percpu_template"] or
                immediate - authoritative_entries["percpu_template"] >=
                authoritative_entries["percpu_bytes"]):
            raise ValueError("successor verifier-visible per-CPU LDDW differs")
    for name, expected in (
            ("cpu_context_table", authoritative_entries["executor_contexts"]),
            ("cpu_transaction_context_table",
             authoritative_entries["transaction_contexts"]),
            ("cpu_stack_low_table", [
                value["sp"] - manifest["inputs"]["cpu_stack_bytes"]
                                     for value in cpu_roots]),
            ("cpu_stack_high_table", [value["sp"] for value in cpu_roots])):
        offset = authoritative_entries[name] - base
        actual = list(struct.unpack_from("<QQQQ", authoritative, offset))
        if actual != expected:
            raise ValueError("successor generated per-CPU root table differs")
    if ({value["kind"] for value in roots} !=
            {"cpu-context", "boot-task-single-mm", "apic-timer-vector",
             "uart-pio-component", "handoff-bridge"}):
        raise ValueError("successor machine-root kinds differ")
    handoff_roots = [value for value in roots
                     if value["kind"] == "handoff-bridge"]
    if (len(roots) != 8 or len(handoff_roots) != 1 or
            handoff_roots[0].get("target") != handoff_target or
            handoff_roots[0].get("alias") != handoff_alias or
            handoff_roots[0].get("physical") != handoff_physical or
            handoff_roots[0].get("bytes") != handoff_bytes or
            handoff_roots[0].get("magic") !=
            authoritative_entries["handoff_magic"] or
            handoff_roots[0].get("code_sha256") !=
            authoritative_entries["handoff_sha256"] or
            handoff_roots[0].get("descriptor_identity") !=
            authoritative_entries["handoff_descriptor_identity"] or
            handoff_roots[0].get("implementation") !=
            "generated-verified-koperation-bridge" or
            handoff_roots[0].get("published") is not False or
            handoff_roots[0].get("donor_resource") is not False or
            handoff_roots[0].get("native_fallback") != 0):
        raise ValueError("successor generated handoff root differs")
    if (len(verifier_jobs) !=
            manifest["counts"]["verifier_jobs"] or
            any(value["native_fallback"] != 0 or
                value["program_bytes"] % 8 or
                value["percpu_template_start"] !=
                authoritative_entries["percpu_template"] or
                value["percpu_bytes"] != authoritative_entries["percpu_bytes"]
                for value in verifier_jobs)):
        raise ValueError("successor verifier job closure differs")
    replacement_symbol = one_symbol(
        target_successor_runtime.REPLACEMENT_SYMBOL)
    source_symbol = one_symbol(replacement["source_symbol"])
    replacement_job_values = [
        value for value in verifier_jobs
        if value["program"] == replacement["replacement_address"]]
    if (replacement !=
            manifest["inputs"].get("replacement_transaction_lineage") or
            replacement["source_identity"] != source_symbol["id"] or
            replacement["source_address"] != source_symbol["virtual_address"] or
            replacement["replacement_address"] !=
            replacement_symbol["virtual_address"] or
            replacement["source_digest"] == replacement["replacement_digest"] or
            replacement["compiler_transform"] !=
            "canonical-register-self-move-prefix-v1" or
            replacement["donor_resource"] is not False or
            replacement["native_fallback"] != 0 or
            len(replacement_job_values) != 1):
        raise ValueError("successor different-digest replacement differs")
    for job in verifier_jobs:
        executable = [resource for resource in resources
                      if resource["kind"] == 1 and resource["rights"] == 5 and
                      resource["virtual_address"] <= job["program"] and
                      job["program_bytes"] <= resource["bytes"] -
                      (job["program"] - resource["virtual_address"])]
        if len(executable) != 1:
            raise ValueError("successor verifier job lacks canonical BPF authority")
    for pointer_name, expected in (
            ("verifier_entry_pointer",
             authoritative_entries["verifier_component"]),
            ("verifier_jobs_pointer", authoritative_entries["verifier_jobs"]),
            ("verifier_job_count_pointer", len(verifier_jobs))):
        offset = authoritative_entries[pointer_name] - base
        if struct.unpack_from("<Q", authoritative, offset)[0] != expected:
            raise ValueError("successor verifier bootstrap pointer differs")
    for pointer_name, expected in (
            ("component_probe_fuel_pointer", component_probe["fuel"]),
            ("component_probe_portal_pointer",
             component_probe["portal_index"]),
            ("component_probe_descriptor_pointer",
             component_probe["descriptor_identity_low"]),
            ("component_probe_idle_portal_pointer",
             component_probe["idle_portal_index"]),
            ("component_probe_idle_descriptor_pointer",
             component_probe["idle_descriptor_identity_low"]),
            ("component_probe_store_address_pointer",
             component_probe["store_address"]),
            ("component_probe_store_resource_pointer",
             component_probe["store_resource_index"]),
            ("component_probe_store_bytes_pointer",
             component_probe["store_bytes"]),
            ("component_probe_store_or_mask_pointer",
             component_probe["store_or_mask"])):
        offset = authoritative_entries[pointer_name] - base
        if struct.unpack_from("<Q", authoritative, offset)[0] != expected:
            raise ValueError("successor component probe parameter differs")
    portal_offset = (authoritative_entries["portal_table"] - base +
                     component_probe["portal_index"] * 48)
    portal_value = struct.unpack_from("<QQQQIIII", authoritative, portal_offset)
    portal_target_resources = [
        index for index, resource in enumerate(resources)
        if resource["kind"] == 2 and resource["rights"] == 5 and
        resource["virtual_address"] <= portal_value[0] and
        portal_value[0] - resource["virtual_address"] < resource["bytes"]]
    if (portal_value[1] != component_probe["descriptor_identity_low"] or
            portal_value[2] != 0 or portal_value[3] != 8 or
            portal_value[4] != component_probe["portal_index"] or
            portal_value[5] != 1 or
            portal_value[6] != component_probe["portal_abi"] or
            portal_target_resources != [portal_value[7]]):
        raise ValueError("successor component probe portal ABI differs")
    idle_portal_offset = (authoritative_entries["portal_table"] - base +
                          component_probe["idle_portal_index"] * 48)
    idle_portal_value = struct.unpack_from(
        "<QQQQIIII", authoritative, idle_portal_offset)
    idle_portal_target_resources = [
        index for index, resource in enumerate(resources)
        if resource["kind"] == 2 and resource["rights"] == 5 and
        resource["virtual_address"] <= idle_portal_value[0] and
        idle_portal_value[0] - resource["virtual_address"] <
        resource["bytes"]]
    # Field 3 is the portal's semantic result width: the generator sets it to
    # the gs access width only for the dynamic-gs ABIs, and leaves it 0 for a
    # direct leaf such as the idle portal's atomic exchange.  Assert the
    # relation that holds (the width is the gs width for gs ABIs and 0
    # otherwise) rather than pinning 8 for every portal.
    expected_idle_semantic_width = (
        8 if component_probe["idle_portal_abi"] ==
        target_successor_executor.PORTAL_ABI_DYNAMIC_GS_LOAD64 else 0)
    if (idle_portal_value[1] !=
            component_probe["idle_descriptor_identity_low"] or
            idle_portal_value[2] != 0 or
            idle_portal_value[3] != expected_idle_semantic_width or
            idle_portal_value[4] != component_probe["idle_portal_index"] or
            idle_portal_value[5] != 1 or
            idle_portal_value[6] != component_probe["idle_portal_abi"] or
            idle_portal_target_resources != [idle_portal_value[7]]):
        raise ValueError("successor component idle portal ABI differs")
    runtime_path = directory / "successor-executor-probe.bin"
    runtime_artifact = manifest["artifacts"][runtime_path.name]
    if runtime_artifact["sha256"] != source_component.sha256_file(runtime_path):
        raise ValueError("runtime executor probe identity differs")
    segments_path = directory / "executor-probe-segments.ndjson"
    segments = target_component_graph.load_records(
        segments_path, manifest["artifacts"][segments_path.name]["records"])
    entries = target_source_closure.load_canonical(
        directory / "executor-probe-entry-points.json")
    tag = int(manifest["inputs"]["runtime_authority_profile"].removeprefix(
        "sha256:")[:16], 16)
    rows = ",\n".join(
        "        {0x%xULL, 0x%xULL, 0x%xULL, %d}" % (
            value["virtual_address"], value["virtual_offset"], value["bytes"],
            {"r": 1, "rw": 3, "rx": 5}[value["permissions"]])
        for value in segments)
    authority_rows = "\n".join(
        "    resources[%d] = (struct resource){0x%xULL, 0x%xULL, "
        "authority_image + 0x%xULL, 1, %d, %d};" % (
            index, value["virtual_address"], value["bytes"],
            value["virtual_offset"], value["rights"], value["kind"])
        for index, value in enumerate(resources))
    authority_count = len(resources)
    source = f"""\
#include <errno.h>
#include <fcntl.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/mman.h>
#include <sys/stat.h>
#include <unistd.h>

#ifndef MAP_FIXED_NOREPLACE
#define MAP_FIXED_NOREPLACE 0x100000
#endif
typedef uint8_t u8; typedef uint32_t u32; typedef uint64_t u64;
struct resource {{ u64 start, bytes; u8 *host; u64 epoch; u32 rights, kind; }};
struct portal {{ u64 target, tag, semantic_target0, semantic_target1;
    u32 index, direction, abi, reserved; }};
struct call_frame {{ u64 return_pc, r6, r7, r8, r9, r10; }};
struct verifier_job {{
    u64 program, program_bytes, portal_count, stack_bytes, max_steps;
    u32 max_call_depth, reserved;
    u64 runtime_authority_profile, percpu_template_start, percpu_bytes;
}};
struct context {{
    struct resource *resources; struct portal *portals;
    u64 resource_count, portal_count, epoch, authority, stack_start,
        stack_bytes, fuel;
    u32 depth, active;
    u64 percpu_template_start, percpu_instance_start, percpu_bytes,
        percpu_delta;
    u64 gdt_address, tss_address, gdt_limit, tss_selector;
    u64 executed_steps, portal_invocations, last_portal,
        last_portal_identity_low;
    u64 data_loads, data_stores, last_load_address,
        last_load_resource_index, last_load_bytes, last_store_address,
        last_store_resource_index, last_store_before, last_store_after,
        last_store_bytes;
    u64 fault_pc, fault_address, fault_bytes, native_entry_portal;
    u64 fetch_resource_index, stack_resource_index,
        portal_trampoline_resource_index;
    u64 load_resource_cache[16], store_resource_cache[16];
    struct call_frame calls[{manifest["inputs"]["executor_max_call_depth"]}];
}};
struct invocation {{ u64 arguments[5], value; }};
struct segment {{ u64 address, offset, bytes; int protection; }};
typedef int (*root_fn)(struct context *, u64, struct invocation *);

static int compare_resource_start(const void *left, const void *right)
{{
    const struct resource *a = left, *b = right;
    return a->start < b->start ? -1 : a->start > b->start;
}}

int main(int argc, char **argv)
{{
    static const struct segment segments[] = {{
{rows}
    }};
    static u8 program[] = {{
        0xb7,0x01,0,0,9,0,0,0,
        0x7b,0x1a,0xf8,0xff,0,0,0,0,
        0x79,0xa0,0xf8,0xff,0,0,0,0,
        0x95,0,0,0,0,0,0,0}};
    static u8 stack[2048 * 16];
    struct resource resources[{authority_count + 2}];
    struct portal portals[1] = {{{{0}}}};
    struct context context = {{0}}; struct invocation invocation = {{0}};
    struct stat status, authority_status;
    u8 *image, *authority_image; int fd, authority_fd, bootstrap_status; size_t i;
    if (argc != 3 || (fd = open(argv[1], O_RDONLY)) < 0 || fstat(fd, &status))
        return 10;
    image = malloc((size_t)status.st_size);
    if (!image || read(fd, image, (size_t)status.st_size) != status.st_size)
        return 11;
    close(fd);
    for (i = 0; i < sizeof(segments) / sizeof(segments[0]); ++i) {{
        const struct segment *s = &segments[i];
        u64 start = s->address & ~4095ULL;
        u64 end = (s->address + s->bytes + 4095) & ~4095ULL;
        void *mapped = mmap((void *)(uintptr_t)start, end - start,
                            PROT_READ | PROT_WRITE,
                            MAP_PRIVATE | MAP_ANONYMOUS | MAP_FIXED_NOREPLACE,
                            -1, 0);
        if (mapped == MAP_FAILED) return 20 + (int)i;
        memcpy((void *)(uintptr_t)s->address, image + s->offset, s->bytes);
        if (mprotect((void *)(uintptr_t)start, end - start, s->protection))
            return 40 + (int)i;
    }}
    resources[0] = (struct resource){{
        (u64)(uintptr_t)program, sizeof(program), program, 1, 5, 1}};
    resources[1] = (struct resource){{
        (u64)(uintptr_t)stack, sizeof(stack), stack, 1, 3, 4}};
    context.resources = resources; context.portals = portals;
    context.resource_count = 2; context.portal_count = 0; context.epoch = 1;
    context.authority = 0x{tag:016x}ULL;
    context.stack_start = (u64)(uintptr_t)stack;
    context.stack_bytes = sizeof(stack); context.fuel = 1000;
    context.percpu_template_start =
        0x{authoritative_entries['percpu_template']:x}ULL;
    context.percpu_instance_start =
        0x{authoritative_entries['percpu_instances'][0]:x}ULL;
    context.percpu_bytes = 0x{authoritative_entries['percpu_bytes']:x}ULL;
    context.percpu_delta =
        0x{authoritative_entries['percpu_deltas'][0]:x}ULL;
    if (((root_fn)(uintptr_t)0x{entries['root_executor']:x}ULL)(
            &context, (u64)(uintptr_t)program, &invocation) ||
        invocation.value != 9) return 80;
    resources[0].kind = 2; context.fuel = 1000; invocation.value = 0;
    if (((root_fn)(uintptr_t)0x{entries['root_executor']:x}ULL)(
            &context, (u64)(uintptr_t)program, &invocation) != -2) return 81;
    authority_fd = open(argv[2], O_RDONLY);
    if (authority_fd < 0 || fstat(authority_fd, &authority_status)) return 82;
    authority_image = malloc((size_t)authority_status.st_size);
    if (!authority_image ||
        read(authority_fd, authority_image, (size_t)authority_status.st_size) !=
            authority_status.st_size) return 83;
    close(authority_fd);
{authority_rows}
    resources[{authority_count}] = (struct resource){{
        (u64)(uintptr_t)program, sizeof(program), program, 1, 5, 1}};
    resources[{authority_count + 1}] = (struct resource){{
        (u64)(uintptr_t)stack, sizeof(stack), stack, 1, 3, 4}};
    qsort(resources, {authority_count + 2}, sizeof(resources[0]),
          compare_resource_start);
    context.resources = resources;
    context.resource_count = {authority_count + 2};
    context.stack_start = (u64)(uintptr_t)stack;
    context.stack_bytes = sizeof(stack);
    context.fuel = {manifest['inputs']['executor_max_steps']}ULL;
    context.depth = 0; context.active = 0; invocation.value = 0;
    *(u64 *)(uintptr_t)0x{entries['verifier_entry_pointer']:x}ULL =
        0x{authoritative_entries['verifier_component']:x}ULL;
    *(u64 *)(uintptr_t)0x{entries['verifier_jobs_pointer']:x}ULL =
        0x{authoritative_entries['verifier_jobs']:x}ULL;
    *(u64 *)(uintptr_t)0x{entries['verifier_job_count_pointer']:x}ULL =
        {len(verifier_jobs)};
    bootstrap_status = ((root_fn)(uintptr_t)0x{entries['cpu_bootstrap']:x}ULL)(
        &context, (u64)(uintptr_t)program, &invocation);
    if (bootstrap_status || invocation.value != 9) {{
        dprintf(2, "bootstrap status=%d value=%llu fuel=%llu depth=%u active=%u "
                "pc=%llx address=%llx detail=%lld\\n",
                bootstrap_status, (unsigned long long)invocation.value,
                (unsigned long long)context.fuel, context.depth, context.active,
                (unsigned long long)context.fault_pc,
                (unsigned long long)context.fault_address,
                (long long)context.fault_bytes);
        return 84;
    }}
    return 0;
}}
"""
    with tempfile.TemporaryDirectory(prefix="ebpfos-runtime-probe-") as temporary:
        temporary_path = pathlib.Path(temporary)
        source_path = temporary_path / "runtime-probe.c"
        binary_path = temporary_path / "runtime-probe"
        source_path.write_text(source, encoding="ascii")
        build = subprocess.run(
            ["/usr/bin/clang", "-O2", str(source_path), "-o", str(binary_path)],
            text=True, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
        if build.returncode:
            raise RuntimeError(build.stderr)
        run = subprocess.run(
            [str(binary_path), str(runtime_path),
             str(directory / "successor-runtime.bin")], check=False)
        if run.returncode:
            raise RuntimeError(f"relocated runtime probe exited {run.returncode}")
    print("TARGET_SUCCESSOR_RUNTIME_EXECUTION_PASS relocated_executor=PASS "
          "compiled_idt_vectors=256 descriptor_identity=PASS "
          "cr3_page_walk=PASS immutable_idt=PASS bpf_stack_memory=PASS "
          "cpu_roots=4 apic_uart_roots=PASS isa_authority_negative=PASS "
          "handoff_bridge=GENERATED_RX_ALIAS root_publication=NOT_PERFORMED "
          "percpu_instances=4 percpu_lddw=%d percpu_gs_roots=PASS "
          "cpu_descriptor_roots=4 gdt_tss_koperation_identity=PASS "
          "boot_task_mm_root=PASS current_task_cpus=4 "
          "allocator_pages=%d allocator_ownership=PASS "
          "application_state=EMPTY_SUCCESSOR_OWNED "
          "publication_state=EMPTY_SUCCESSOR_OWNED "
          "successor_reverification_jobs=%d successor_reverification_execution=PASS "
          "different_digest_replacement=GENERATED_CANONICAL_BPF "
          "canonical_component_probe=GENERATED_REVERIFY_THEN_KOPERATION "
          "component_probe_fuel=%d component_probe_portal=%d "
          "component_probe_entry_state=%d "
          "component_probe_data_loads=%d component_probe_data_stores=%d "
          "component_probe_portal_abi=%d "
          "component_probe_idle_portal=%d component_probe_idle_portal_abi=%d "
          "component_probe_descriptor=%s component_probe_store=%016x "
          "component_probe_store_resource=%s component_probe_store_bytes=%d "
          "upstream_compiler_relocations_deferred=%d "
          "native_fallback=0" % (
              len(translated), pages, len(verifier_jobs),
              component_probe["fuel"],
              component_probe["portal_index"],
              component_probe["entry_state"],
              component_probe["data_loads"],
              component_probe["data_stores"],
              component_probe["portal_abi"],
              component_probe["idle_portal_index"],
              component_probe["idle_portal_abi"],
              component_probe["descriptor_identity"],
              component_probe["store_address"],
              component_probe["store_resource_identity"],
               component_probe["store_bytes"],
               deferred_compiler_count
               if manifest.get("upstream_compiler_relocations_deferred")
               is True else 0))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
