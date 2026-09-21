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
                                    "call target is not an entry"):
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
