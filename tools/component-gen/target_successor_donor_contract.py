#!/usr/bin/env python3
"""Generate the fail-closed donor staging ABI contract for one runtime image."""

from __future__ import annotations

import argparse
import pathlib
import shutil
import sys
import tempfile
from typing import Any, Sequence

import source_component
import target_component_graph
import target_source_closure


class ContractError(ValueError):
    pass


def fail(message: str) -> None:
    raise ContractError(message)


def c_u64_array(name: str, values: Sequence[int]) -> str:
    body = ", ".join(f"0x{value:016x}ULL" for value in values)
    return f"static const uint64_t {name}[4] = {{ {body} }};\n"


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
            manifest.get("per_cpu_typed_arenas_instantiated") is not True or
            manifest.get("per_cpu_bpf_addressing_verifier_visible") is not True or
            manifest.get("per_cpu_gs_roots_materialized") is not True or
            manifest.get("per_cpu_gdt_tss_roots_materialized") is not True or
            manifest.get("per_cpu_descriptor_koperations_semantic_bound")
            is not True or
            manifest.get("successor_free_page_arena_instantiated") is not True or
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
    cpu_roots = sorted(
        (value for value in roots if value.get("kind") == "cpu-context"),
        key=lambda value: value["cpu"])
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
                                  value.get("descriptor_lineage_id") !=
                                  entries["cpu_descriptor_lineage"]
                                  for value in cpu_roots)):
        fail("successor donor contract lacks four unpublished CPU roots")
    boot_state = target_source_closure.load_canonical(
        runtime / "boot-task-mm-state.json")
    boot_roots = [value for value in roots
                  if value.get("kind") == "boot-task-single-mm"]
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
            boot_state.get("native_fallback") != 0):
        fail("successor donor contract lacks compiled boot task/MM state")
    runtime_image = runtime / "successor-runtime.bin"
    image_digest = source_component.sha256_file(runtime_image)
    digest_bytes = bytes.fromhex(image_digest.removeprefix("sha256:"))
    header = """\
/* Generated from one authenticated self-host successor runtime image. */
#ifndef EBPFOS_SUCCESSOR_DONOR_CONTRACT_H
#define EBPFOS_SUCCESSOR_DONOR_CONTRACT_H
#include <stdint.h>
#define EBPFOS_SUCCESSOR_IMAGE_PATH "/opt/ebpfos/successor-runtime.bin"
"""
    header += f"#define EBPFOS_SUCCESSOR_IMAGE_BYTES {runtime_image.stat().st_size}ULL\n"
    for name in ("physical_load_base", "virtual_base", "cr3", "idt", "lstar",
                 "cpu_root_entry", "allocator_metadata", "free_page_arena",
                 "free_page_arena_physical", "free_page_bytes", "gdt_limit",
                 "tss_selector", "boot_task", "boot_mm", "boot_stack",
                 "boot_mm_pgd"):
        header += f"#define EBPFOS_SUCCESSOR_{name.upper()} 0x{entries[name]:016x}ULL\n"
    header += f"#define EBPFOS_SUCCESSOR_MAPPED_PAGES {manifest['counts']['mapped_pages']}ULL\n"
    header += c_u64_array(
        "ebpfos_successor_cpu_stacks",
        [value["sp"] for value in cpu_roots])
    header += c_u64_array(
        "ebpfos_successor_cpu_contexts",
        [value["executor_context"] for value in cpu_roots])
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
    header += "static const unsigned char ebpfos_successor_image_sha256[32] = { "
    header += ", ".join(f"0x{value:02x}" for value in digest_bytes)
    header += " };\n#endif\n"
    stage = pathlib.Path(tempfile.mkdtemp(
        prefix=".target-successor-donor-contract-", dir=output.parent))
    try:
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
            },
            "counts": {
                "image_bytes": runtime_image.stat().st_size,
                "mapped_pages": manifest["counts"]["mapped_pages"],
                "cpus": 4, "percpu_instances": 4, "idt_vectors": 256,
                "cpu_descriptor_roots":
                    manifest["counts"]["cpu_descriptor_roots"],
                "boot_task_roots": manifest["counts"]["boot_task_roots"],
                "boot_mm_roots": manifest["counts"]["boot_mm_roots"],
                "allocator_pages": manifest["counts"]["allocator_pages"],
                "unknown": 0, "native_fallback": 0,
            },
            "artifacts": {
                header_path.name: {
                    "file": header_path.name,
                    "bytes": header_path.stat().st_size,
                    "sha256": source_component.sha256_file(header_path),
                },
            },
            "physical_staging_required": True,
            "per_cpu_state_staging_required": True,
            "cpu_descriptor_state_staging_required": True,
            "boot_task_mm_state_staging_required": True,
            "allocator_state_migration_required": True,
            "root_publication_required": True,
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
          "root_publication_required=1 execution_ready=0" % (
              result["counts"]["image_bytes"],
              result["counts"]["mapped_pages"]))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
