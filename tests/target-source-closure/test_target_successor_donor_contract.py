#!/usr/bin/env python3
"""Unit coverage for the authenticated donor staging contract boundary."""

from __future__ import annotations

import importlib.util
import pathlib
import shutil
import sys
import tempfile
import unittest


ROOT = pathlib.Path(__file__).resolve().parents[2]
TOOLS = ROOT / "tools" / "component-gen"
sys.path.insert(0, str(TOOLS))
SPEC = importlib.util.spec_from_file_location(
    "target_successor_donor_contract",
    TOOLS / "target_successor_donor_contract.py")
assert SPEC is not None and SPEC.loader is not None
MODULE = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(MODULE)
import source_component  # noqa: E402


class DonorContractTest(unittest.TestCase):
    def setUp(self) -> None:
        self.temporary = pathlib.Path(tempfile.mkdtemp(
            prefix="ebpfos-successor-donor-contract-test-"))

    def tearDown(self) -> None:
        shutil.rmtree(self.temporary)

    def test_rejects_runtime_without_complete_prepublication_identity(self) -> None:
        runtime = self.temporary / "runtime"
        runtime.mkdir()
        (runtime / "runtime-image.manifest.json").write_bytes(
            source_component.canonical({
            "artifact_kind": "ebpfos-target-successor-runtime-image",
            "counts": {"unknown": 0, "native_fallback": 0},
            "all_idt_vectors_owned": True,
            "successor_page_tables_instantiated": True,
            "compiled_boot_task_mm_state_materialized": True,
            "compiled_boot_mm_bound_to_successor_cr3": True,
            "per_cpu_current_task_bound_to_successor_state": True,
            "per_cpu_successor_reverification_materialized": True,
            "per_cpu_typed_arenas_instantiated": True,
            "per_cpu_bpf_addressing_verifier_visible": True,
            "per_cpu_gs_roots_materialized": True,
            "per_cpu_gdt_tss_roots_materialized": True,
            "per_cpu_descriptor_koperations_semantic_bound": True,
            "successor_free_page_arena_instantiated": True,
            "successor_allocator_component_state_migration_required": True,
            "publication_ready": True,
            "execution_ready": False,
            "artifacts": {},
        }))
        with self.assertRaisesRegex(
                MODULE.ContractError, "pre-publication staging input"):
            MODULE.generate(runtime, self.temporary / "output")

    def test_rejects_runtime_artifact_identity_mismatch(self) -> None:
        runtime = self.temporary / "runtime"
        runtime.mkdir()
        artifact = runtime / "successor-runtime.bin"
        artifact.write_bytes(b"runtime")
        manifest = {
            "artifact_kind": "ebpfos-target-successor-runtime-image",
            "counts": {"unknown": 0, "native_fallback": 0},
            "all_idt_vectors_owned": True,
            "successor_page_tables_instantiated": True,
            "compiled_boot_task_mm_state_materialized": True,
            "compiled_boot_mm_bound_to_successor_cr3": True,
            "per_cpu_current_task_bound_to_successor_state": True,
            "per_cpu_successor_reverification_materialized": True,
            "per_cpu_typed_arenas_instantiated": True,
            "per_cpu_bpf_addressing_verifier_visible": True,
            "per_cpu_gs_roots_materialized": True,
            "per_cpu_gdt_tss_roots_materialized": True,
            "per_cpu_descriptor_koperations_semantic_bound": True,
            "successor_free_page_arena_instantiated": True,
            "successor_allocator_component_state_migration_required": True,
            "publication_ready": False,
            "execution_ready": False,
            "artifacts": {
                artifact.name: {
                    "file": artifact.name,
                    "bytes": artifact.stat().st_size,
                    "sha256": "sha256:" + "00" * 32,
                },
            },
        }
        (runtime / "runtime-image.manifest.json").write_bytes(
            source_component.canonical(manifest))
        with self.assertRaisesRegex(MODULE.ContractError, "identity differs"):
            MODULE.generate(runtime, self.temporary / "output")


if __name__ == "__main__":
    unittest.main()
