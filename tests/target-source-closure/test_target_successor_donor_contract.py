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

    @staticmethod
    def publication_fixture() -> tuple[list[dict[str, object]],
                                       dict[str, int]]:
        def identity(value: int) -> str:
            return "sha256:" + f"{value:064x}"

        entries = {
            "cpu_root_entry": 0x1000, "lstar": 0x2000,
            "idt": 0x3000, "cr3": 0x4000,
            "component_probe": 0x4500,
            "boot_task": 0x5000, "boot_mm": 0x6000,
            "boot_stack": 0x7000, "boot_mm_pgd": 0x8000,
            "handoff_preflight": 0x29008,
            "handoff_alias": 0xffff888002029008,
            "handoff_physical": 0x2029008,
            "handoff_bytes": 14,
            "handoff_magic": 0x45425046484f4631,
            "handoff_sha256": identity(51),
            "handoff_publish": 0x29020,
            "handoff_publish_alias": 0xffff888002029020,
            "handoff_publish_physical": 0x2029020,
            "handoff_publish_bytes": 32,
            "handoff_publish_sha256": identity(53),
            "publication_cpu_flags": 0x2a000,
            "publication_cpu_flags_bytes": 32,
            "handoff_descriptor_identity": identity(52),
        }
        roots: list[dict[str, object]] = []
        for cpu in range(4):
            roots.append({
                "kind": "cpu-context", "cpu": cpu,
                "id": identity(cpu + 1), "component_identity": identity(10),
                "descriptor_lineage_id": identity(11),
                "published": False, "donor_resource": False,
                "native_fallback": 0, "pc": entries["cpu_root_entry"],
                "sp": 0x9000 + cpu * 0x1000, "lstar": entries["lstar"],
                "idtr_address": entries["idt"], "idtr_limit": 4095,
                "cr3": entries["cr3"],
                "executor_context": 0xd000 + cpu * 0x1000,
                "executor_stack": 0x11000 + cpu * 0x1000,
                "component_target": 0x15000,
                "percpu_instance": 0x16000 + cpu * 0x1000,
                "gs_base": cpu * 0x1000, "gdt_address": 0x1a000,
                "gdt_limit": 127, "tss_address": 0x1b000 + cpu * 0x1000,
                "tss_selector": 64, "tss_sp0": 0x1f000 + cpu * 0x1000,
                "component_probe": entries["component_probe"],
            })
        roots.extend([{
            "kind": "boot-task-single-mm", "id": identity(20),
            "layout_lineage_id": identity(21), "state_identity": identity(22),
            "published": False, "donor_resource": False,
            "native_fallback": 0, "task_address": entries["boot_task"],
            "mm_address": entries["boot_mm"],
            "stack_address": entries["boot_stack"],
            "pgd": entries["boot_mm_pgd"], "cr3": entries["cr3"],
            "current_task_addresses": [0x23000, 0x24000, 0x25000, 0x26000],
        }, {
            "kind": "apic-timer-vector", "id": identity(30),
            "component_identity": identity(31), "published": False,
            "donor_resource": False, "native_fallback": 0,
            "target": 0x27000,
        }, {
            "kind": "uart-pio-component", "id": identity(40),
            "component_identity": identity(41), "published": False,
            "donor_resource": False, "native_fallback": 0,
            "target": 0x28000,
        }, {
            "kind": "handoff-bridge", "id": identity(50),
            "descriptor_identity": entries["handoff_descriptor_identity"],
            "published": False, "donor_resource": False,
            "native_fallback": 0,
            "target": entries["handoff_preflight"],
            "alias": entries["handoff_alias"],
            "physical": entries["handoff_physical"],
            "bytes": entries["handoff_bytes"],
            "magic": entries["handoff_magic"],
            "code_sha256": entries["handoff_sha256"],
            "publish_target": entries["handoff_publish"],
            "publish_alias": entries["handoff_publish_alias"],
            "publish_physical": entries["handoff_publish_physical"],
            "publish_bytes": entries["handoff_publish_bytes"],
            "publish_code_sha256": entries["handoff_publish_sha256"],
            "publication_cpu_flags": entries["publication_cpu_flags"],
            "publication_cpu_flags_bytes":
                entries["publication_cpu_flags_bytes"],
        }])
        return roots, entries

    def test_idle_probe_portal_accepts_any_abi_the_executor_knows(self) -> None:
        """The idle portal is whatever KOperation the idle path reaches.

        On the canonical image it is an atomic exchange -- `xchgl $0, $1`,
        `i32(ptr,i32,ptr)` -- which classifies as PORTAL_ABI_DIRECT, and
        `invoke_portal` executes DIRECT on its fast path. Requiring
        PORTAL_ABI_DYNAMIC_GS_LOAD64 of it asserted something that was never
        true of that portal and rejected every runtime built, including ones
        with no portal transform in them at all.
        """
        executor = MODULE.target_successor_executor
        self.assertIn(executor.PORTAL_ABI_DIRECT, MODULE.KNOWN_PORTAL_ABIS)
        self.assertIn(executor.PORTAL_ABI_DYNAMIC_GS_LOAD64,
                      MODULE.KNOWN_PORTAL_ABIS)

    def test_idle_probe_portal_still_rejects_an_unknown_abi(self) -> None:
        # Relaxing the clause must not turn it into no check at all.
        self.assertNotIn(-1, MODULE.KNOWN_PORTAL_ABIS)
        self.assertNotIn(9999, MODULE.KNOWN_PORTAL_ABIS)

    def test_known_abis_are_exactly_the_executor_constants(self) -> None:
        executor = MODULE.target_successor_executor
        expected = {
            value for name, value in vars(executor).items()
            if name.startswith("PORTAL_ABI_") and isinstance(value, int)
        }
        self.assertEqual(set(MODULE.KNOWN_PORTAL_ABIS), expected)
        self.assertTrue(expected)

    def test_the_state_portal_is_still_required_to_be_a_percpu_load(
            self) -> None:
        # Only the idle clause was wrong. The probe's first portal genuinely
        # is a per-CPU load64 and must stay pinned to it, so the repair is
        # asymmetric on purpose.
        source = (ROOT / "tools" / "component-gen" /
                  "target_successor_donor_contract.py").read_text()
        self.assertIn(
            'component_probe.get("portal_abi") !=\n'
            '            target_successor_executor.'
            'PORTAL_ABI_DYNAMIC_GS_LOAD64',
            source)

    def test_materializes_one_complete_policy_free_root_transaction(self) -> None:
        roots, entries = self.publication_fixture()
        identity = "sha256:" + "a5" * 32
        raw, counts = MODULE.publication_transaction(
            roots, entries, identity, identity, identity, identity)
        header = MODULE.PUBLICATION_HEADER.unpack_from(raw)
        self.assertEqual(header[:7], (
            b"EBPFOSRT", 1, MODULE.PUBLICATION_HEADER.size,
            MODULE.PUBLICATION_RECORD.size, 8, 1, 0x1f))
        kinds = [MODULE.PUBLICATION_RECORD.unpack_from(
            raw, MODULE.PUBLICATION_HEADER.size +
            index * MODULE.PUBLICATION_RECORD.size)[0]
                 for index in range(8)]
        self.assertEqual(kinds, [1, 1, 1, 1, 2, 3, 4, 5])
        self.assertEqual(counts, {
            "roots": 8, "cpu_roots": 4, "boot_task_mm_roots": 1,
            "apic_timer_roots": 1, "uart_pio_roots": 1,
            "handoff_bridge_roots": 1,
        })
        self.assertEqual(len(raw), MODULE.PUBLICATION_HEADER.size +
                         8 * MODULE.PUBLICATION_RECORD.size)

    def test_rejects_partial_root_transaction(self) -> None:
        roots, entries = self.publication_fixture()
        identity = "sha256:" + "a5" * 32
        with self.assertRaisesRegex(
                MODULE.ContractError, "complete root table"):
            MODULE.publication_transaction(
                roots[:-1], entries, identity, identity, identity, identity)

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
            "per_cpu_canonical_component_probe_materialized": True,
            "component_probe_runs_successor_reverification": True,
            "component_probe_runs_generated_verified_koperation": True,
            "component_probe_switches_successor_gs": True,
            "component_probe_uses_dynamic_koperation_abi": True,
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
            "per_cpu_canonical_component_probe_materialized": True,
            "component_probe_runs_successor_reverification": True,
            "component_probe_runs_generated_verified_koperation": True,
            "component_probe_switches_successor_gs": True,
            "component_probe_uses_dynamic_koperation_abi": True,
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


import target_successor_runtime as _runtime  # noqa: E402

MANIFEST_BYTES = _runtime.CONTINUATION_MANIFEST_BYTES


def digest(seed: int) -> str:
    return "sha256:" + f"{seed:02x}" * 32


def continuation_manifest(providers: int = 2, **overrides: object) -> dict:
    """A runtime manifest carrying one well-formed continuation record."""
    roles = [{
        "role_type": 0x100 + index,
        "method_id": index,
        "component_identity": digest(0x10 + index),
        "content_digest": digest(0x40 + index),
        "reached_by_edge": index,
    } for index in range(providers)]
    record = {
        "segment_virtual_offset": 0x1000,
        "segment_bytes": MANIFEST_BYTES,
        "edge_count": max(providers - 1, 1),
        "member_count": providers,
        "roles": roles,
        "session_digest": digest(0x77),
    }
    record.update(overrides)
    return {"inputs": {
        "component_continuation": record,
        "entrypoint_continuation_contract_sha256": digest(0x99),
    }}


class ContinuationContractTest(unittest.TestCase):
    """The stage locates and authenticates the image's own provider set."""

    IMAGE_BYTES = 0x8000
    VIRTUAL_BASE = 0xffffffff90000000

    def image_for(self, manifest: dict) -> bytearray:
        """An image carrying the manifest segment the record describes."""
        import target_successor_runtime as runtime
        record = manifest.get("inputs", {}).get("component_continuation")
        image = bytearray(self.IMAGE_BYTES)
        if not isinstance(record, dict):
            return image
        offset = record.get("segment_virtual_offset")
        session = record.get("session_digest")
        if not isinstance(offset, int) or isinstance(offset, bool):
            return image
        if not isinstance(session, str) or len(session) != 71:
            return image
        placed = bytearray(runtime.CONTINUATION_MANIFEST_HEADER.pack(
            runtime.CONTINUATION_ABI_VERSION,
            record.get("edge_count") if isinstance(
                record.get("edge_count"), int) else 0,
            0, 0, bytes.fromhex(session.removeprefix("sha256:"))))
        placed.extend(bytes(runtime.CONTINUATION_MANIFEST_BYTES - len(placed)))
        if 0 <= offset and offset + len(placed) <= len(image):
            image[offset:offset + len(placed)] = placed
        return image

    def derive(self, manifest: dict, image: bytes | None = None) -> dict:
        return MODULE.continuation_contract(
            manifest,
            bytes(self.image_for(manifest) if image is None else image),
            self.VIRTUAL_BASE)

    def refused(self, manifest: dict, needle: str,
                image: bytes | None = None) -> None:
        with self.assertRaisesRegex(MODULE.ContractError, needle):
            self.derive(manifest, image)

    def test_binds_the_segment_and_the_provider_set(self) -> None:
        contract = self.derive(continuation_manifest(3))
        self.assertEqual(contract["segment_offset"], 0x1000)
        self.assertEqual(contract["segment_address"],
                         self.VIRTUAL_BASE + 0x1000)
        self.assertEqual(contract["segment_bytes"], MANIFEST_BYTES)
        self.assertEqual(contract["member_count"], 3)
        self.assertEqual(contract["role_types"], [0x100, 0x101, 0x102])
        self.assertEqual(contract["method_ids"], [0, 1, 2])
        self.assertEqual(len(contract["components"]), 3)
        self.assertEqual(len(contract["contents"]), 3)
        for value in contract["components"] + contract["contents"]:
            self.assertEqual(len(value), 32)
        self.assertEqual(len(contract["session_digest"]), 32)
        self.assertEqual(len(contract["contract_digest"]), 32)

    def test_base_image_needs_no_continuation_contract(self) -> None:
        self.assertIsNone(self.derive({"inputs": {}}))
        self.refused({}, "carries no inputs")

    def test_dangling_contract_digest_is_refused(self) -> None:
        self.refused({"inputs": {
            "entrypoint_continuation_contract_sha256": digest(9),
        }}, "declares no component continuation")

    def test_absent_contract_digest_yields_no_contract(self) -> None:
        manifest = continuation_manifest()
        del manifest["inputs"]["entrypoint_continuation_contract_sha256"]
        self.refused(manifest, "no continuation contract digest")

    def test_segment_outside_the_image_is_refused(self) -> None:
        self.refused(
            continuation_manifest(segment_virtual_offset=self.IMAGE_BYTES - 8),
            "outside the image")
        self.refused(continuation_manifest(segment_bytes=0), "segment is empty")

    def test_malformed_extents_are_refused(self) -> None:
        for override, needle in (
                ({"segment_virtual_offset": -1}, "segment offset"),
                ({"segment_bytes": "512"}, "segment size"),
                ({"edge_count": 0}, "edge count"),
                ({"member_count": True}, "member count")):
            self.refused(continuation_manifest(**override), needle)

    def test_a_repeated_role_is_refused(self) -> None:
        manifest = continuation_manifest(2)
        roles = manifest["inputs"]["component_continuation"]["roles"]
        roles[1]["role_type"] = roles[0]["role_type"]
        self.refused(manifest, "repeats a role")

    def test_a_provider_set_that_disagrees_with_its_count_is_refused(
            self) -> None:
        manifest = continuation_manifest(2)
        manifest["inputs"]["component_continuation"]["member_count"] = 3
        self.refused(manifest, "does not match its member count")

    def test_an_unordered_provider_set_is_refused(self) -> None:
        manifest = continuation_manifest(2)
        roles = manifest["inputs"]["component_continuation"]["roles"]
        roles[0]["role_type"], roles[1]["role_type"] = (
            roles[1]["role_type"], roles[0]["role_type"])
        self.refused(manifest, "not ordered by role")

    def test_malformed_provider_identities_are_refused(self) -> None:
        for field, needle in (("component_identity", "provider component"),
                              ("content_digest", "provider content"),
                              ("role_type", "role type"),
                              ("method_id", "method id")):
            manifest = continuation_manifest(2)
            roles = manifest["inputs"]["component_continuation"]["roles"]
            roles[1][field] = "not-a-value"
            self.refused(manifest, needle)

    def test_a_stale_session_digest_is_refused(self) -> None:
        self.refused(continuation_manifest(session_digest="sha256:short"),
                     "continuation session")

    def test_a_segment_from_another_program_set_is_refused(self) -> None:
        manifest = continuation_manifest(2)
        image = self.image_for(manifest)
        # One byte of the placed session digest differs: the record names a
        # session these bytes were not built for.
        offset = manifest["inputs"]["component_continuation"][
            "segment_virtual_offset"]
        image[offset + 16] ^= 0xff
        self.refused(manifest, "from another program set", bytes(image))

    def test_a_segment_disagreeing_on_its_edge_count_is_refused(self) -> None:
        manifest = continuation_manifest(2)
        image = self.image_for(manifest)
        offset = manifest["inputs"]["component_continuation"][
            "segment_virtual_offset"]
        image[offset + 4] ^= 0x7f
        self.refused(manifest, "edge count", bytes(image))

    def test_an_unknown_segment_abi_is_refused(self) -> None:
        manifest = continuation_manifest(2)
        image = self.image_for(manifest)
        offset = manifest["inputs"]["component_continuation"][
            "segment_virtual_offset"]
        image[offset] = 0xfe
        self.refused(manifest, "ABI version", bytes(image))

    def test_a_segment_of_the_wrong_size_is_refused(self) -> None:
        self.refused(continuation_manifest(segment_bytes=MANIFEST_BYTES - 8),
                     "committed kernel size")

    def test_the_epoch_binding_covers_every_provider_field(self) -> None:
        base = self.derive(continuation_manifest(2))
        self.assertEqual(len(base["epoch_binding"]), 32)

        # Each field that names a provider must change the binding.
        for field, value in (("role_type", 0x999),
                             ("method_id", 0x77),
                             ("component_identity", digest(0xab)),
                             ("content_digest", digest(0xcd))):
            manifest = continuation_manifest(2)
            manifest["inputs"]["component_continuation"]["roles"][1][field] = \
                value
            self.assertNotEqual(
                self.derive(manifest)["epoch_binding"], base["epoch_binding"],
                f"{field} does not change the epoch binding")

        # So must the session and the contract the set was derived under.
        manifest = continuation_manifest(2, session_digest=digest(0x5a))
        self.assertNotEqual(self.derive(manifest)["epoch_binding"],
                            base["epoch_binding"])
        manifest = continuation_manifest(2)
        manifest["inputs"]["entrypoint_continuation_contract_sha256"] = \
            digest(0x5b)
        self.assertNotEqual(self.derive(manifest)["epoch_binding"],
                            base["epoch_binding"])

    def test_the_epoch_binding_actually_covers_the_epoch(self) -> None:
        """The epoch is a module constant, so vary it to cover it.

        Without this the binding could omit the epoch entirely and every other
        test would still pass, because they all derive under one epoch.
        """
        manifest = continuation_manifest(2)
        first = self.derive(manifest)["epoch_binding"]
        original = MODULE.PUBLICATION_EPOCH
        try:
            MODULE.PUBLICATION_EPOCH = original + 1
            second = self.derive(manifest)["epoch_binding"]
        finally:
            MODULE.PUBLICATION_EPOCH = original
        self.assertNotEqual(first, second,
                            "the binding does not depend on the epoch")

    def test_the_epoch_binding_is_stable_for_one_set(self) -> None:
        first = self.derive(continuation_manifest(3))
        second = self.derive(continuation_manifest(3))
        self.assertEqual(first["epoch_binding"], second["epoch_binding"])

if __name__ == "__main__":
    unittest.main()
