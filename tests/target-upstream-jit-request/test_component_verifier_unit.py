#!/usr/bin/env python3
"""Focused contracts for independent source-authenticated verifier units."""

import importlib.util
import pathlib
import struct
import sys
import unittest


ROOT = pathlib.Path(__file__).resolve().parents[2]
TOOLS = ROOT / "tools" / "component-gen"
sys.path.insert(0, str(TOOLS))
SPEC = importlib.util.spec_from_file_location(
    "target_upstream_jit_request", TOOLS / "target_upstream_jit_request.py")
request = importlib.util.module_from_spec(SPEC)
assert SPEC.loader is not None
SPEC.loader.exec_module(request)


def instruction(opcode, registers=0, offset=0, immediate=0):
    return struct.pack("<BBhi", opcode, registers, offset, immediate)


def contract(component="sha256:root", abi=None):
    value = {
        "format": request.COMPONENT_ENTRYPOINT_CONTRACT_KIND,
        "component_identity": component,
        "source_identity": component,
        "prototype_digest": "",
        "abi": abi if abi is not None else [
            {"index": 0, "kind": "integer", "bits": 32},
            {"index": 1, "kind": "koperation-handle", "bits": 64,
             "relation_identity": "kop:user-address"},
            {"index": 2, "kind": "arena-offset",
             "arena": "successor-runtime-layout", "extent": 256,
             "writable": True, "relation_identity": "arena:bprm"},
        ],
        "return": {"kind": "integer", "bits": 32},
        "authority_ceiling": ["arena:bprm", "kop:user-address"],
        "effect_ceiling": ["arena.write", "user.read"],
        "fail_closed_on_ambiguity": True,
        "native_fallback": 0,
    }
    value["prototype_digest"] = request.component_entrypoint_prototype_digest(
        value["abi"], value["return"])
    value["contract_digest"] = request.component_entrypoint_contract_digest(value)
    return value


class ComponentVerifierUnitTest(unittest.TestCase):
    def test_derives_writable_arena_argument_from_two_source_relations(self):
        profile = {
            "function": "source_entry", "returns_void": False,
            "return_bits": 32,
            "arguments": [{"kind": "integer", "bits": 32},
                          {"kind": "pointer", "bits": None}],
        }
        identity = {
            "identity": "llvm:arena-arg", "source_parameter_index": 1,
            "source_functions": ["source_entry"],
            "object_type": "struct.object",
            "mutability": "successor-owned-writable-arena",
            "ownership_proof": "source-mutable-object-propagation-call-chain",
            "runtime_virtual_base": 0x100000000,
            "runtime_arena_bytes": 4096,
            "fail_closed_on_ambiguity": True,
        }
        span = {
            "identity": "llvm:object-span", "function": "consumer",
            "object_type": "struct.object", "verifier_object_span": 96,
            "mutability": "successor-owned-writable-arena",
            "write_effect": "bounded-object-write",
            "runtime_virtual_base": 0x100000000,
            "runtime_arena_bytes": 4096,
            "fail_closed_on_ambiguity": True,
        }
        derived, relations = request.derive_component_entrypoint_contract(
            "sha256:root", ["source_entry"], profile,
            {"arena_pointer_identities": [identity], "records": [span],
             "mutable_propagations": [], "pointer_links": []},
            ["arena:successor-runtime-layout"])
        self.assertEqual(derived["abi"][1]["kind"], "arena-offset")
        self.assertEqual(derived["abi"][1]["extent"], 96)
        self.assertEqual(derived["effect_ceiling"], ["bounded-object-write"])
        request.validate_component_entrypoint_contract(
            derived, {"sha256:root"}, {relations[0]["identity"]})

    def test_derivation_rejects_opaque_pointer_without_source_identity(self):
        profile = {
            "function": "source_entry", "returns_void": False,
            "return_bits": 32,
            "arguments": [{"kind": "pointer", "bits": None}],
        }
        with self.assertRaisesRegex(request.RequestError,
                                    "lacks arena identity"):
            request.derive_component_entrypoint_contract(
                "sha256:root", ["source_entry"], profile,
                {"arena_pointer_identities": [], "records": [],
                 "mutable_propagations": [], "pointer_links": []}, [])

    def test_derives_handle_only_from_llvm_koperation_use_closure(self):
        profile = {
            "function": "source_entry", "returns_void": True,
            "return_bits": None,
            "arguments": [{"kind": "pointer", "bits": None}],
        }
        source_relation = {
            "identity": "llvm-koperation-pointer-argument:source_entry:0",
            "function": "source_entry", "parameter_index": 0,
            "descriptor_identities": ["sha256:" + "a" * 64],
            "effect_ceiling": "authenticated-koperation-memory-access",
        }
        derived, relations = request.derive_component_entrypoint_contract(
            "sha256:root", ["source_entry"], profile,
            {"koperation_pointer_arguments": [source_relation],
             "arena_pointer_identities": [], "records": [],
             "mutable_propagations": [], "pointer_links": []}, [])
        self.assertEqual(derived["abi"][0]["kind"], "koperation-handle")
        self.assertEqual(derived["effect_ceiling"],
                         ["authenticated-koperation-memory-access"])
        request.validate_component_entrypoint_contract(
            derived, {"sha256:root"}, {relations[0]["identity"]})

    def test_derives_arena_argument_from_complete_llvm_call_closure(self):
        profile = {
            "function": "source_entry", "returns_void": True,
            "return_bits": None,
            "arguments": [{"kind": "pointer", "bits": None}],
        }
        source_relation = {
            "identity": "llvm-arena-pointer-argument:source_entry:0",
            "function": "source_entry", "parameter_index": 0,
            "verifier_object_span": 408,
            "mutability": "successor-owned-writable-arena",
            "effect_ceiling": "bounded-arena-read-write",
        }
        derived, relations = request.derive_component_entrypoint_contract(
            "sha256:root", ["source_entry"], profile,
            {"arena_pointer_arguments": [source_relation],
             "koperation_pointer_arguments": [],
             "arena_pointer_identities": [], "records": [],
             "mutable_propagations": [], "pointer_links": []}, [])
        self.assertEqual(derived["abi"][0]["extent"], 408)
        self.assertTrue(derived["abi"][0]["writable"])
        request.validate_component_entrypoint_contract(
            derived, {"sha256:root"}, {relations[0]["identity"]})

    def test_derivation_rejects_conflicting_object_extents(self):
        profile = {
            "function": "source_entry", "returns_void": True,
            "return_bits": None,
            "arguments": [{"kind": "pointer", "bits": None}],
        }
        identity = {
            "identity": "llvm:arena-arg", "source_parameter_index": 0,
            "source_functions": ["source_entry"],
            "object_type": "struct.object",
            "mutability": "successor-owned-writable-arena",
            "ownership_proof": "source-mutable-object-propagation-call-chain",
            "runtime_virtual_base": 1, "runtime_arena_bytes": 4096,
            "fail_closed_on_ambiguity": True,
        }
        spans = [{
            "identity": f"llvm:span-{extent}",
            "object_type": "struct.object", "verifier_object_span": extent,
            "mutability": "successor-owned-writable-arena",
            "write_effect": "bounded-object-write",
            "runtime_virtual_base": 1, "runtime_arena_bytes": 4096,
            "fail_closed_on_ambiguity": True,
        } for extent in (64, 96)]
        with self.assertRaisesRegex(request.RequestError,
                                    "extent is ambiguous"):
            request.derive_component_entrypoint_contract(
                "sha256:root", ["source_entry"], profile,
                {"arena_pointer_identities": [identity], "records": spans,
                 "mutable_propagations": [], "pointer_links": []}, [])

    def fixture(self):
        # Aggregate order is helper, unrelated, root.  The root calls helper;
        # extraction must put root at instruction zero and rebase that call.
        helper = instruction(request.BPF_MOV64_IMM, 0, 0, 7) + instruction(
            request.BPF_EXIT)
        unrelated = instruction(request.BPF_MOV64_IMM, 0, 0, 9) + instruction(
            request.BPF_EXIT)
        root_call_instruction = 4
        helper_target = 0
        root = instruction(
            request.BPF_CALL, request.BPF_PSEUDO_CALL << 4, 0,
            helper_target - root_call_instruction - 1) + instruction(
                request.BPF_EXIT)
        metadata = {
            "component_layout": [
                {"component_identity": "sha256:helper",
                 "entry_instruction": 0, "body_instruction": 0,
                 "canonical_instructions": 2, "packed_instructions": 2},
                {"component_identity": "sha256:unrelated",
                 "entry_instruction": 2, "body_instruction": 2,
                 "canonical_instructions": 2, "packed_instructions": 2},
                {"component_identity": "sha256:root",
                 "entry_instruction": 4, "body_instruction": 4,
                 "canonical_instructions": 2, "packed_instructions": 2},
            ],
            "btf_subprogram_instructions": [0, 2, 4],
            "upstream_kfunc_relocations": [],
            "authenticated_relations": [
                {"identity": "kop:user-address"},
                {"identity": "arena:bprm"},
            ],
        }
        return helper + unrelated + root, metadata

    def test_extracts_exact_reachable_closure_and_restoration_map(self):
        program, metadata = self.fixture()
        unit, manifest = request.component_verifier_unit(
            program, metadata, contract())
        self.assertEqual(manifest["component_identities"],
                         ["sha256:root", "sha256:helper"])
        self.assertEqual(manifest["restoration_instruction_map"], [4, 5, 0, 1])
        self.assertEqual(len(unit), 4 * 8)
        call = struct.unpack_from("<BBhi", unit, 0)
        self.assertEqual(call, (request.BPF_CALL,
                                request.BPF_PSEUDO_CALL << 4, 0, 1))
        self.assertTrue(manifest["publication_requires_exact_native_restoration"])
        self.assertTrue(manifest["publication_requires_typed_dispatch"])
        self.assertEqual(manifest["native_fallback"], 0)

    def test_rejects_opaque_pointer_without_source_relation(self):
        program, metadata = self.fixture()
        unsafe = contract(abi=[{"index": 0, "kind": "pointer", "bits": 64}])
        with self.assertRaisesRegex(
                request.RequestError,
                "pointer ABI lacks source authority"):
            request.component_verifier_unit(program, metadata, unsafe)

    def test_rejects_call_into_middle_of_component(self):
        program, metadata = self.fixture()
        damaged = bytearray(program)
        # Root now targets helper instruction 1 rather than its authenticated
        # entry at instruction 0.
        struct.pack_into("<i", damaged, 4 * 8 + 4, 1 - 4 - 1)
        with self.assertRaisesRegex(request.RequestError,
                                    "call target lacks BTF entry"):
            request.component_verifier_unit(bytes(damaged), metadata, contract())

    def test_rejects_component_extent_that_falls_through(self):
        program, metadata = self.fixture()
        damaged = bytearray(program)
        damaged[1 * 8:2 * 8] = instruction(
            request.BPF_MOV64_IMM, 0, 0, 0)
        with self.assertRaisesRegex(request.RequestError,
                                    "extent can fall through"):
            request.component_verifier_unit(bytes(damaged), metadata, contract())

    def test_accepts_closed_extent_with_terminal_backward_jump(self):
        # The final physical instruction need not be EXIT.  This bounded CFG
        # reaches an earlier EXIT through either edge, and its final JA has no
        # fall-through edge beyond the authenticated subprogram extent.
        program = (
            instruction(0x05, offset=1) +
            instruction(request.BPF_EXIT) +
            instruction(0x15, offset=-2) +
            instruction(0x05, offset=-3))
        metadata = {
            "component_layout": [{
                "component_identity": "sha256:root",
                "entry_instruction": 0, "body_instruction": 0,
                "canonical_instructions": 4, "packed_instructions": 4,
            }],
            "btf_subprogram_instructions": [0],
            "upstream_kfunc_relocations": [],
            "authenticated_relations": [
                {"identity": "kop:user-address"},
                {"identity": "arena:bprm"},
            ],
        }
        unit, manifest = request.component_verifier_unit(
            program, metadata, contract())
        self.assertEqual(unit, program)
        self.assertEqual(manifest["restoration_instruction_map"],
                         [0, 1, 2, 3])

    def test_rejects_terminal_jump_outside_authenticated_extent(self):
        program, metadata = self.fixture()
        damaged = bytearray(program)
        damaged[1 * 8:2 * 8] = instruction(0x05, offset=0)
        with self.assertRaisesRegex(request.RequestError,
                                    "jump leaves subprogram"):
            request.component_verifier_unit(bytes(damaged), metadata, contract())

    def test_accepts_multiple_authenticated_identities_for_exact_body(self):
        program, metadata = self.fixture()
        alias = dict(metadata["component_layout"][0])
        alias["component_identity"] = "sha256:helper-alias"
        metadata["component_layout"].append(alias)
        unit, manifest = request.component_verifier_unit(
            program, metadata, contract())
        self.assertEqual(len(unit), 4 * 8)
        self.assertEqual(manifest["component_identities"],
                         ["sha256:root", "sha256:helper"])

    def test_rejects_alias_with_conflicting_packed_extent(self):
        program, metadata = self.fixture()
        alias = dict(metadata["component_layout"][0])
        alias.update(component_identity="sha256:helper-alias",
                     packed_instructions=1)
        metadata["component_layout"].append(alias)
        with self.assertRaisesRegex(request.RequestError,
                                    "layout is ambiguous"):
            request.component_verifier_unit(program, metadata, contract())

    def test_rejects_effect_or_digest_amplification(self):
        program, metadata = self.fixture()
        unsafe = contract()
        unsafe["effect_ceiling"].append("write.everything")
        # An authority mutation without a matching authenticated digest cannot
        # become a wider dispatcher contract.
        with self.assertRaisesRegex(request.RequestError,
                                    "contract digest differs"):
            request.component_verifier_unit(program, metadata, unsafe)

    def test_rejects_unknown_pointer_relation_even_with_valid_digest(self):
        program, metadata = self.fixture()
        unsafe = contract(abi=[
            {"index": 0, "kind": "arena-offset",
             "arena": "successor-runtime-layout", "extent": 8,
             "writable": True, "relation_identity": "arena:invented"}])
        with self.assertRaisesRegex(request.RequestError,
                                    "relation is not authenticated"):
            request.component_verifier_unit(program, metadata, unsafe)


if __name__ == "__main__":
    unittest.main()
