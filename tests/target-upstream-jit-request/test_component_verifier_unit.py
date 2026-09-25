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
    def test_unit_casts_loaded_arena_words_and_remaps_source_indexes(self):
        adapter = b"".join((
            instruction(request.BPF_LDDW, 0x10, immediate=2),
            instruction(0),
            instruction(request.BPF_LDX_DW, 0x11, offset=40),
            instruction(request.BPF_MOV64_REG, 0x11, offset=1, immediate=1),
        ))
        body = b"".join((
            instruction(request.BPF_MOV64_REG, 0x16),
            instruction(request.BPF_LDX_DW, 0x61, offset=40),
            instruction(request.BPF_LDX_DW, 0x12, offset=56),
            instruction(request.BPF_EXIT),
        ))
        unit = adapter + body
        metadata = {
            "component_layout": [{
                "component_identity": "sha256:root",
                "unit_entry_instruction": 4, "packed_instructions": 4}],
            "entry_adapter_instructions": 4,
            "entry_adapter_arena_slot": 2,
            "restoration_instruction_map": [10, 11, 12, 13],
            "restored_component_calls": [],
        }
        lowered, record = \
            request.lower_component_verifier_unit_arena_pointer_words(
                unit, metadata, 2)
        self.assertEqual(len(lowered) // 8, 9)
        self.assertEqual(lowered[:len(adapter)], adapter)
        self.assertEqual(record["unit_arena_pointer_casts"], 1)
        self.assertEqual(record["entry_adapter_instructions"], 4)
        self.assertEqual(record["component_layout"][0]["packed_instructions"], 5)
        self.assertEqual(record["restoration_instruction_map"],
                         [10, 11, None, 12, 13])
        self.assertEqual(request.arena_pointer_load_casts(bytearray(lowered)),
                         [])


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

    def test_derivation_rejects_unsupported_pointer_return(self):
        profile = {
            "function": "source_entry", "returns_void": False,
            "return_bits": None, "arguments": [],
        }
        with self.assertRaisesRegex(request.RequestError,
                                    "return ABI is unsupported"):
            request.derive_component_entrypoint_contract(
                "sha256:root", ["source_entry"], profile,
                {"arena_pointer_identities": [], "records": [],
                 "mutable_propagations": [], "pointer_links": []}, [])

    def test_absent_bounded_memory_koperation_is_optional(self):
        self.assertIsNone(
            request.component_unit_bounded_memory_koperation(
                None, {}, []))

    def test_scopes_bounded_memory_koperation_only_when_unit_calls_it(self):
        record = {
            "call_instruction": 41,
            "source_component_identity": "sha256:memset",
            "call_site_count": 2,
            "kfunc_btf_id": 9,
            "payload": 4096,
        }
        relocations = [
            {"instruction": 41,
             "target_component_identity": "sha256:memset"},
            {"instruction": 55,
             "target_component_identity": "sha256:memset"},
        ]
        self.assertIsNone(
            request.component_unit_bounded_memory_koperation(
                record, {55: 3}, relocations))
        scoped = request.component_unit_bounded_memory_koperation(
            record, {41: 7, 55: 3}, relocations)
        self.assertEqual(scoped["call_instruction"], 7)
        self.assertEqual(scoped["call_site_count"], 2)

    def test_scoped_bounded_memory_koperation_rejects_bad_metadata(self):
        with self.assertRaisesRegex(request.RequestError,
                                    "metadata is malformed"):
            request.component_unit_bounded_memory_koperation(
                {"call_instruction": None,
                 "source_component_identity": "sha256:memset"}, {}, [])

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
            "slot1_arena_pointer_arena_slot": 1,
        }
        return helper + unrelated + root, metadata

    def discarded_fixture(self, target):
        """A root whose only component call was replaced by a discard marker."""
        root = instruction(request.BPF_CALL, 0, 0,
                           request.BPF_FUNC_KTIME_GET_NS) + \
            instruction(request.BPF_EXIT)
        good = instruction(0xb7) + instruction(request.BPF_EXIT)
        # This one ends without terminating, so it can never be a unit member.
        falls_through = instruction(0xb7) + instruction(0xb7)
        metadata = {
            "component_layout": [
                {"component_identity": "sha256:root", "entry_instruction": 0,
                 "body_instruction": 0, "canonical_instructions": 2,
                 "packed_instructions": 2},
                {"component_identity": "sha256:good", "entry_instruction": 2,
                 "body_instruction": 2, "canonical_instructions": 2,
                 "packed_instructions": 2},
                {"component_identity": "sha256:falls", "entry_instruction": 4,
                 "body_instruction": 4, "canonical_instructions": 2,
                 "packed_instructions": 2},
            ],
            "btf_subprogram_instructions": [0, 2, 4],
            "upstream_kfunc_relocations": [],
            "authenticated_relations": [
                {"identity": "kop:user-address"}, {"identity": "arena:bprm"}],
            "slot1_arena_pointer_arena_slot": 1,
            "compiler_call_relocations": [
                {"instruction": 0,
                 "binding_kind": "generated-component-call-relocation",
                 "target_component_identity": target}],
        }
        return root + good + falls_through, metadata

    def test_a_discarded_component_call_is_restored_to_a_real_call(self):
        program, metadata = self.discarded_fixture("sha256:good")
        unit, manifest = request.component_verifier_unit(
            program, metadata, contract())
        # The callee is pulled into the closure and the marker becomes the
        # BPF-to-BPF call the source made.
        self.assertEqual(manifest["component_identities"],
                         ["sha256:root", "sha256:good"])
        restored = manifest["restored_component_calls"]
        self.assertEqual(len(restored), 1)
        opcode, registers, _, immediate = struct.unpack_from(
            "<BBhi", unit, restored[0] * 8)
        self.assertEqual(opcode, request.BPF_CALL)
        self.assertEqual(registers >> 4, request.BPF_PSEUDO_CALL)
        # It lands on the callee's own entry in the packed unit.
        entry = {record["component_identity"]:
                 record["unit_entry_instruction"]
                 for record in manifest["component_layout"]}
        self.assertEqual(restored[0] + 1 + immediate, entry["sha256:good"])

    def test_a_callee_that_falls_through_is_left_discarded(self):
        program, metadata = self.discarded_fixture("sha256:falls")
        unit, manifest = request.component_verifier_unit(
            program, metadata, contract())
        # Admitting it would only move the obstruction into the closure
        # check, so the call stays a marker and stays an obligation.
        self.assertEqual(manifest["component_identities"], ["sha256:root"])
        self.assertEqual(manifest["restored_component_calls"], [])
        body = manifest["entry_adapter_instructions"]
        self.assertEqual(struct.unpack_from("<BBhi", unit, body * 8)[3],
                         request.BPF_FUNC_KTIME_GET_NS)
        # What stays unlowered is classified in the artifact, so the
        # obligation is stated rather than left to be counted by disassembly.
        self.assertEqual(manifest["unlowered_call_relocations"],
                         {"generated-component-call-relocation": 1})

    def test_final_cfg_prunes_uncalled_members_and_rebases_calls(self):
        # A dead member following EXIT is not a subprogram call target.
        program = bytearray(b"".join((
            instruction(request.BPF_CALL, request.BPF_PSEUDO_CALL << 4,
                        immediate=3),
            instruction(request.BPF_EXIT),
            instruction(request.BPF_MOV64_IMM, immediate=7),
            instruction(request.BPF_EXIT),
            instruction(request.BPF_EXIT),
        )))
        layout = [
            {"component_identity": "sha256:root",
             "unit_entry_instruction": 0, "packed_instructions": 2},
            {"component_identity": "sha256:dead",
             "unit_entry_instruction": 2, "packed_instructions": 2},
            {"component_identity": "sha256:callee",
             "unit_entry_instruction": 4, "packed_instructions": 1},
        ]
        unit, restoration, kept, calls = \
            request.prune_unreachable_unit_members(
                program, list(range(5)), 0, layout, [], set())
        self.assertEqual(restoration, [0, 1, 4])
        self.assertEqual([entry["component_identity"] for entry in kept],
                         ["sha256:root", "sha256:callee"])
        self.assertEqual(kept[1]["unit_entry_instruction"], 2)
        self.assertEqual(calls, [])
        self.assertEqual(
            unit, instruction(request.BPF_CALL,
                              request.BPF_PSEUDO_CALL << 4, immediate=1) +
                  instruction(request.BPF_EXIT) +
                  instruction(request.BPF_EXIT))

    def test_rejected_call_does_not_leave_orphan_subprogram_body(self):
        # Restoring root -> callee would close a real cycle with callee ->
        # root. The callee is not reachable after that restore is rejected;
        # retaining its body would make the kernel assign its call to root.
        program = (
            instruction(request.BPF_CALL,
                        immediate=request.BPF_FUNC_KTIME_GET_NS) +
            instruction(request.BPF_EXIT) +
            instruction(request.BPF_CALL, request.BPF_PSEUDO_CALL << 4,
                        immediate=-3) +
            instruction(request.BPF_EXIT))
        metadata = {
            "component_layout": [
                {"component_identity": "sha256:root",
                 "entry_instruction": 0, "body_instruction": 0,
                 "canonical_instructions": 2, "packed_instructions": 2},
                {"component_identity": "sha256:callee",
                 "entry_instruction": 2, "body_instruction": 2,
                 "canonical_instructions": 2, "packed_instructions": 2},
            ],
            "btf_subprogram_instructions": [0, 2],
            "upstream_kfunc_relocations": [],
            "authenticated_relations": [
                {"identity": "kop:user-address"}, {"identity": "arena:bprm"}],
            "slot1_arena_pointer_arena_slot": 1,
            "compiler_call_relocations": [{
                "instruction": 0,
                "binding_kind": "generated-component-call-relocation",
                "target_component_identity": "sha256:callee"}],
        }
        unit, manifest = request.component_verifier_unit(
            program, metadata, contract())
        self.assertEqual(manifest["component_identities"], ["sha256:root"])
        self.assertEqual(len(unit) // 8,
                         manifest["entry_adapter_instructions"] + 2)
        self.assertEqual(manifest["restored_component_calls"], [])

    def test_a_restored_closure_reports_nothing_unlowered(self):
        program, metadata = self.discarded_fixture("sha256:good")
        _, manifest = request.component_verifier_unit(
            program, metadata, contract())
        self.assertEqual(manifest["unlowered_call_relocations"], {})

    def test_extracts_exact_reachable_closure_and_restoration_map(self):
        program, metadata = self.fixture()
        unit, manifest = request.component_verifier_unit(
            program, metadata, contract())
        self.assertEqual(manifest["component_identities"],
                         ["sha256:root", "sha256:helper"])
        self.assertEqual(manifest["restoration_instruction_map"], [4, 5, 0, 1])
        # The kernel enters a component with its call frame in r1, so the unit
        # is the typed adapter followed by the restored closure.  The adapter is
        # generated dispatch and stays out of the restoration map.
        adapter = request.component_entrypoint_adapter(
            manifest["component_entrypoint_contract"],
            manifest["entry_adapter_arena_slot"])
        self.assertEqual(manifest["entry_adapter_bpf_hex"], adapter.hex())
        self.assertEqual(len(unit), len(adapter) + 4 * 8)
        self.assertEqual(unit[:len(adapter)], adapter)
        call = struct.unpack_from("<BBhi", unit, len(adapter))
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

    def test_a_component_that_falls_through_carries_its_successor(self):
        # Falling out of a component's own extent is how the aggregate lays
        # out a subprogram spanning several components: 525 of the 543 such
        # components in the real aggregate are themselves live pseudo-call
        # targets.  The subprogram is the whole chain, so the successor is
        # admitted with it rather than the callee being refused.
        program, metadata = self.fixture()
        damaged = bytearray(program)
        damaged[1 * 8:2 * 8] = instruction(
            request.BPF_MOV64_IMM, 0, 0, 0)
        unit, manifest = request.component_verifier_unit(
            bytes(damaged), metadata, contract())
        self.assertIn("sha256:unrelated", manifest["component_identities"])
        entries = {record["component_identity"]:
                   record["unit_entry_instruction"]
                   for record in manifest["component_layout"]}
        # The chain stays contiguous, so control still reaches the successor.
        self.assertEqual(entries["sha256:unrelated"],
                         entries["sha256:helper"] + 2)

    def test_shared_fallthrough_tail_is_not_a_second_subprogram_entry(self):
        # The first callee falls into the second, while the root also calls
        # the second directly.  Packing each component once makes the first
        # callee end before another BPF-to-BPF entry; upstream rejects it.
        first = instruction(request.BPF_MOV64_REG, 3 | 3 << 4,
                            request.BPF_ADDR_SPACE_CAST, 1)
        tail = instruction(request.BPF_MOV64_IMM, 0, 0, 7) + instruction(
            request.BPF_EXIT)
        root = (
            instruction(request.BPF_CALL, request.BPF_PSEUDO_CALL << 4,
                        immediate=0 - 3 - 1) +
            instruction(request.BPF_CALL, request.BPF_PSEUDO_CALL << 4,
                        immediate=1 - 4 - 1) +
            instruction(request.BPF_EXIT))
        metadata = {
            "component_layout": [
                {"component_identity": "sha256:first",
                 "entry_instruction": 0, "body_instruction": 0,
                 "canonical_instructions": 1, "packed_instructions": 1},
                {"component_identity": "sha256:tail",
                 "entry_instruction": 1, "body_instruction": 1,
                 "canonical_instructions": 2, "packed_instructions": 2},
                {"component_identity": "sha256:root",
                 "entry_instruction": 3, "body_instruction": 3,
                 "canonical_instructions": 3, "packed_instructions": 3},
            ],
            "btf_subprogram_instructions": [0, 1, 3],
            "upstream_kfunc_relocations": [],
            "authenticated_relations": [
                {"identity": "kop:user-address"},
                {"identity": "arena:bprm"},
            ],
            "slot1_arena_pointer_arena_slot": 1,
        }
        unit, manifest = request.component_verifier_unit(
            first + tail + root, metadata, contract("sha256:root"))
        restoration = manifest["restoration_instruction_map"]
        self.assertEqual(restoration.count(1), 2)
        entries = {0}
        for index in range(len(unit) // 8):
            opcode, registers, _, immediate = struct.unpack_from(
                "<BBhi", unit, index * 8)
            if (opcode == request.BPF_CALL and
                    registers >> 4 == request.BPF_PSEUDO_CALL):
                entries.add(index + 1 + immediate)
        for entry in sorted(entries)[1:]:
            previous, _, _, _ = struct.unpack_from(
                "<BBhi", unit, (entry - 1) * 8)
            self.assertIn(previous, (request.BPF_EXIT, 0x05))

    def test_rejects_a_chain_that_never_terminates(self):
        # The guard's real subject: a component that falls through with
        # nothing after it has no end at all and cannot be placed.
        program, metadata = self.fixture()
        damaged = bytearray(program)
        # The last component in the program: nothing follows it to continue
        # into, so its chain has no end.
        damaged[5 * 8:6 * 8] = instruction(request.BPF_MOV64_IMM, 0, 0, 0)
        with self.assertRaises(request.RequestError):
            request.component_verifier_unit(bytes(damaged), metadata,
                                            contract())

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
            "slot1_arena_pointer_arena_slot": 1,
        }
        unit, manifest = request.component_verifier_unit(
            program, metadata, contract())
        adapter = request.component_entrypoint_adapter(
            manifest["component_entrypoint_contract"],
            manifest["entry_adapter_arena_slot"])
        self.assertEqual(unit, adapter + program)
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
        self.assertEqual(len(unit), manifest["entry_adapter_instructions"] * 8 +
                         4 * 8)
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

    def test_entry_adapter_materializes_the_contracts_typed_arguments(self):
        """Each declared argument is one frame->input load into its register.

        The kernel enters a component with the 304-byte call frame in r1, so an
        argument-bearing entry needs a prologue that reads its arguments from
        the same slots the generated component caller writes.  A 32-bit scalar
        is a 32-bit load and a 64-bit handle or arena offset is a 64-bit load;
        the frame pointer must be consumed before argument 1 lands in r1.
        """
        adapter = request.component_entrypoint_adapter(contract(), arena_slot=3)
        self.assertEqual(len(adapter), 6 * 8)
        instructions = [struct.unpack_from("<BBhi", adapter, index * 8)
                        for index in range(6)]
        # Bind the arena first, then load arguments in descending register
        # order. The arena word in r3 is typed before the restored body can
        # dereference it.
        self.assertEqual(instructions, [
            (request.BPF_LDDW, request.BPF_PSEUDO_MAP_FD << 4, 0, 3),
            (0, 0, 0, 0),
            (request.BPF_LDX_DW, 3 | 1 << 4, 40 + 2 * 8, 0),
            (request.BPF_MOV64_REG, 3 | 3 << 4,
             request.BPF_ADDR_SPACE_CAST, 1),
            (request.BPF_LDX_DW, 2 | 1 << 4, 40 + 1 * 8, 0),
            (request.BPF_LDX_W, 1 | 1 << 4, 40 + 0 * 8, 0),
        ])

    def test_entry_adapter_rejects_arena_argument_without_arena_slot(self):
        with self.assertRaisesRegex(request.RequestError,
                                    "arena argument lacks arena slot"):
            request.component_entrypoint_adapter(contract())

    def test_entry_adapter_rejects_an_unbound_pointer_argument(self):
        """A pointer argument without an authenticated relation is refused."""
        unbound = contract()
        unbound["abi"] = [{"index": 0, "kind": "arena-offset",
                           "arena": "successor-runtime-layout", "extent": 8,
                           "writable": True}]
        with self.assertRaisesRegex(request.RequestError,
                                    "adapter handle ABI is unbound"):
            request.component_entrypoint_adapter(unbound, arena_slot=1)

    def test_entry_adapter_rejects_an_unsupported_argument_kind(self):
        unsupported = contract()
        unsupported["abi"] = [{"index": 0, "kind": "vector", "bits": 64}]
        with self.assertRaisesRegex(request.RequestError,
                                    "adapter ABI kind is unsupported"):
            request.component_entrypoint_adapter(unsupported)

    def test_entry_adapter_rejects_more_arguments_than_registers(self):
        oversized = contract()
        oversized["abi"] = [{"index": index, "kind": "integer", "bits": 64}
                            for index in range(6)]
        with self.assertRaisesRegex(request.RequestError,
                                    "exceeds the argument registers"):
            request.component_entrypoint_adapter(oversized)

    def test_entry_adapter_accepts_a_contract_without_arguments(self):
        """A no-argument entry needs no prologue and must not be refused."""
        empty = contract()
        empty["abi"] = []
        self.assertEqual(request.component_entrypoint_adapter(empty), b"")

    def test_entry_adapter_binds_the_arena_its_closure_casts_into(self):
        """An arena cast needs a map reference to associate the arena.

        The pinned verifier rejects ``addr_space_cast`` unless the program has
        an associated arena, and a program is associated with one only by a map
        reference in its instruction stream.  The binder is emitted ahead of
        the argument loads, so it costs no reachable-consumer obligation.
        """
        bound = request.component_entrypoint_adapter(contract(), arena_slot=3)
        self.assertEqual(len(bound), 6 * 8)
        self.assertEqual(struct.unpack_from("<BBhi", bound, 0),
                         (request.BPF_LDDW,
                          request.BPF_PSEUDO_MAP_FD << 4, 0, 3))
        self.assertEqual(bound[8:16], bytes(8))
        self.assertEqual(struct.unpack_from("<BBhi", bound, 3 * 8),
                         (request.BPF_MOV64_REG, 3 | 3 << 4,
                          request.BPF_ADDR_SPACE_CAST, 1))

    def test_entry_adapter_rejects_an_invalid_arena_slot(self):
        for slot in (0, request.MAX_ARENAS + 1):
            with self.assertRaisesRegex(request.RequestError,
                                        "adapter arena slot is invalid"):
                request.component_entrypoint_adapter(contract(), arena_slot=slot)

    def test_request_root_uses_the_independent_units_instruction_axis(self):
        metadata = {"compiler_call_relocations": [
            {"instruction": 42, "binding_kind": "kept"},
            {"instruction": 99, "binding_kind": "outside"},
        ]}
        unit = {
            "instructions": 9,
            "component_identities": ["sha256:root"],
            "component_layout": [{
                "component_identity": "sha256:root",
                "unit_entry_instruction": 4,
                "packed_instructions": 5,
            }],
        }
        root = request.component_verifier_request_root(
            metadata, unit, {42: [6, 7]})
        self.assertEqual(root["instructions"], 9)
        self.assertEqual(root["compiler_call_relocations"], [
            {"instruction": 6, "binding_kind": "kept"},
            {"instruction": 7, "binding_kind": "kept"}])
        self.assertEqual(root["component_layout"], [{
            "component_identity": "sha256:root",
            "body_instruction": 4,
            "packed_instructions": 5,
        }])

    def test_unproven_loop_names_its_component_and_source_instruction(self):
        """A backward edge no relation bounds is reported, not silently kept.

        The unit is the first program to run this closure from instruction 0, so
        a loop the aggregate never entered becomes a load-time jump-complexity
        failure with no cause named.  The obligation carries the owning
        component and the source instruction the edge came from.
        """
        # One component: a header, a back edge to it, and an exit.
        program = instruction(0xbf, 0 | 0 << 4, 0, 0) + \
            instruction(0xbf, 0 | 0 << 4, 0, 0) + \
            instruction(0xbf, 0 | 0 << 4, 0, 0) + \
            instruction(request.BPF_JA, 0, -3, 0) + \
            instruction(request.BPF_EXIT, 0, 0, 0)
        layout = [{"component_identity": "sha256:loopy",
                   "unit_entry_instruction": 0, "packed_instructions": 5}]
        metadata = {"component_layout": [{"component_identity": "sha256:loopy"}]}
        restoration = [100 + index for index in range(5)]
        found = request.component_unit_unproven_loops(
            program, layout, restoration, 0, metadata)
        self.assertEqual([value["unit_instruction"] for value in found], [3])
        self.assertEqual(found[0]["unit_target_instruction"], 1)
        self.assertEqual(found[0]["component_identity"], "sha256:loopy")
        self.assertEqual(found[0]["source_instruction"], 103)
        self.assertEqual(found[0]["missing_proof"],
                         "authenticated-bounded-loop-iteration-shape")

    def test_a_bounded_loop_projection_discharges_the_obligation(self):
        """A component an authenticated relation covers raises no obligation."""
        program = instruction(request.BPF_JA, 0, -1, 0) + \
            instruction(request.BPF_EXIT, 0, 0, 0)
        layout = [{"component_identity": "sha256:bounded",
                   "unit_entry_instruction": 0, "packed_instructions": 2}]
        metadata = {
            "component_layout": [{"component_identity": "sha256:bounded"}],
            "verifier_bounded_byte_scan_projections": [
                {"component_identity": "sha256:bounded",
                 "backedge_instruction": 0}],
        }
        self.assertEqual(request.component_unit_unproven_loops(
            program, layout, [0, 1], 0, metadata), [])

    def test_a_forward_branch_is_not_a_loop(self):
        program = instruction(request.BPF_JA, 0, 1, 0) + \
            instruction(request.BPF_EXIT, 0, 0, 0) + \
            instruction(request.BPF_EXIT, 0, 0, 0)
        layout = [{"component_identity": "sha256:straight",
                   "unit_entry_instruction": 0, "packed_instructions": 3}]
        self.assertEqual(request.component_unit_unproven_loops(
            program, layout, [0, 1, 2], 0,
            {"component_layout": layout}), [])

    def test_both_real_copy_loop_backedges_survive_a_continuation_cut(self):
        """The unit's two real obligations both survive the new relation.

        The measured unit has one component carrying two backward edges, to
        unit pc 81 and pc 65. An authenticated continuation cut describes what a
        decomposition would transport across such a cut; it proves no iteration
        shape, so both edges must still be reported. A cut whose crossing values
        are unresolved -- the live page and local mapping of the chunked copy --
        is exactly that case, and it must not change the obligation count.
        """
        program = instruction(0xbf, 0 | 0 << 4, 0, 0) + \
            instruction(0xbf, 0 | 0 << 4, 0, 0) + \
            instruction(request.BPF_JA, 0, -2, 0) + \
            instruction(request.BPF_EXIT, 0, 0, 0) + \
            instruction(0xbf, 0 | 0 << 4, 0, 0) + \
            instruction(request.BPF_JA, 0, -2, 0) + \
            instruction(request.BPF_EXIT, 0, 0, 0)
        # Source ordinals in the same shape the unit reports: the first edge
        # at unit 2 -> 1 and the second at unit 5 -> 4.
        restoration = [111800, 111843, 111889, 111801,
                       111827, 111924, 111802]
        layout = [{"component_identity": "sha256:copy",
                   "unit_entry_instruction": 0, "packed_instructions": 7}]
        cut = self.boundary(
            function="copy_source_loop",
            identity="llvm-continuation-boundary:copy_source_loop:30:60")
        metadata = {
            "component_layout": [{"component_identity": "sha256:copy"}],
            "continuation_boundaries": [cut],
            "continuation_boundary_candidates": [],
        }
        found = request.component_unit_unproven_loops(
            program, layout, restoration, 0, metadata)
        self.assertEqual([value["unit_instruction"] for value in found],
                         [2, 5])
        self.assertEqual([value["unit_target_instruction"]
                          for value in found], [1, 4])
        self.assertEqual({value["component_identity"] for value in found},
                         {"sha256:copy"})
        self.assertEqual([value["source_instruction"] for value in found],
                         [111889, 111924])
        self.assertEqual({value["missing_proof"] for value in found},
                         {"authenticated-bounded-loop-iteration-shape"})
        # A candidate, even a fully transportable one, is equally not a proof.
        scalar = self.crossing(
            pointer_typed=False, provenance="loop-carried-scalar-recurrence",
            role="cursor", scalar_bits=64, scalar_recurrence=True,
            unresolved=False, value_kind="scalar")
        candidate_metadata = {
            "component_layout": [{"component_identity": "sha256:copy"}],
            "continuation_boundaries": [self.boundary(
                decomposition_candidate=True,
                resource_ownership="sealed-linear-token",
                ordered_effects=[self.effect(
                    mapping_ownership=False, resource_release=False,
                    unresolved=False)],
                transition_values=[scalar])],
        }
        self.assertEqual(
            [value["unit_instruction"] for value in
             request.component_unit_unproven_loops(
                 program, layout, restoration, 0, candidate_metadata)],
            [2, 5])

    def crossing(self, **overrides):
        value = {
            "arena_relative": False, "definition_instruction_ordinal": 3,
            "incoming_index": 1, "pointer_typed": True,
            "provenance": "loop-carried-pointer-state", "relations": [],
            "role": "resource-or-mapping-ownership", "scalar_bits": 0,
            "scalar_recurrence": False, "sealed_linear_token": False,
            "unresolved": True, "value_kind": "live-pointer",
        }
        value.update(overrides)
        return value

    def effect(self, **overrides):
        value = {
            "callee": "get_arg_page", "effect_kind": "direct-call",
            "first_instruction_ordinal": 40, "mapping_ownership": True,
            "resource_release": True, "site_count": 1, "unresolved": True,
        }
        value.update(overrides)
        return value

    def boundary(self, **overrides):
        value = {
            "backedge_instruction_ordinal": 60, "backedge_successor_index": 1,
            "decomposition_candidate": False, "early_exit_count": 1,
            "early_exit_destinations": [90], "early_exit_terminators": [80],
            "enclosing_backedge_kind": "none", "enclosing_cycle": False,
            "entry_edge_count": 1, "fail_closed_on_ambiguity": True,
            "function": "copy_source_loop", "header_instruction_ordinal": 30,
            "identity": "llvm-continuation-boundary:copy_source_loop:30:60",
            "latch_instruction_ordinal": 50, "loop_block_count": 4,
            "loop_instruction_count": 41,
            "loop_metadata": "llvm.loop.mustprogress",
            "ordered_effects": [self.effect()],
            "relation_kind": "continuation-boundary",
            "resource_ownership": "unresolved-live-resource",
            "transform": "authentication-only-no-ir-rewrite",
            "transition_values": [self.crossing()],
        }
        value.update(overrides)
        return value

    def test_a_continuation_boundary_cannot_discharge_a_bounded_loop(self):
        """The cut is evidence for decomposition, never a bounded-loop proof.

        `BOUNDED_LOOP_PROJECTION_KEYS` discharges an obligation by component
        identity alone, so admitting a continuation cut there would silence
        both of the unit's real backedges while proving no iteration shape.
        The key must therefore be absent from that tuple, and a component whose
        only relation is an authenticated cut must still be reported unproven.
        """
        self.assertNotIn("continuation_boundaries",
                         request.BOUNDED_LOOP_PROJECTION_KEYS)
        self.assertNotIn("continuation_boundary_candidates",
                         request.BOUNDED_LOOP_PROJECTION_KEYS)
        # The real unit shape: a backward edge to the header, plus the cut.
        program = instruction(0xbf, 0 | 0 << 4, 0, 0) + \
            instruction(0xbf, 0 | 0 << 4, 0, 0) + \
            instruction(0xbf, 0 | 0 << 4, 0, 0) + \
            instruction(request.BPF_JA, 0, -3, 0) + \
            instruction(request.BPF_EXIT, 0, 0, 0)
        layout = [{"component_identity": "sha256:cut",
                   "unit_entry_instruction": 0, "packed_instructions": 5}]
        metadata = {
            "component_layout": [{"component_identity": "sha256:cut"}],
            "continuation_boundaries": [self.boundary()],
            "continuation_boundary_candidates": [],
        }
        found = request.component_unit_unproven_loops(
            program, layout, [100 + index for index in range(5)], 0,
            metadata)
        self.assertEqual([value["unit_instruction"] for value in found], [3])
        self.assertEqual(found[0]["component_identity"], "sha256:cut")
        self.assertEqual(found[0]["missing_proof"],
                         "authenticated-bounded-loop-iteration-shape")

    def test_a_live_mapping_boundary_yields_no_decomposition_candidate(self):
        """Live page state is reported unresolved, not claimed transportable."""
        record = self.boundary()
        records = request.validate_continuation_boundaries([record])
        self.assertEqual(records, [record])
        self.assertEqual(
            request.continuation_boundary_candidates(records), [])
        self.assertEqual(record["resource_ownership"],
                         "unresolved-live-resource")
        self.assertFalse(record["decomposition_candidate"])

    def test_a_fully_transportable_boundary_yields_a_candidate(self):
        scalar = self.crossing(
            pointer_typed=False, provenance="loop-carried-scalar-recurrence",
            role="cursor", scalar_bits=64, scalar_recurrence=True,
            unresolved=False, value_kind="scalar")
        record = self.boundary(
            decomposition_candidate=True,
            ordered_effects=[self.effect(
                mapping_ownership=False, resource_release=False,
                unresolved=False)],
            resource_ownership="sealed-linear-token",
            transition_values=[scalar])
        candidates = request.continuation_boundary_candidates([record])
        self.assertEqual(len(candidates), 1)
        self.assertEqual(candidates[0]["crossing_value_count"], 1)
        self.assertFalse(candidates[0]["discharges_bounded_loop"])
        self.assertEqual(candidates[0]["native_fallback"], 0)
        self.assertTrue(candidates[0]["identity"].startswith(
            "llvm-continuation-boundary:"))

    def test_an_unproven_decomposition_claim_is_refused(self):
        """The candidate flag is derived; asserting it must fail closed."""
        with self.assertRaisesRegex(request.RequestError,
                                    "decomposition claim is unproven"):
            request.validate_continuation_boundaries(
                [self.boundary(decomposition_candidate=True)])

    def test_an_unresolved_effect_still_blocks_a_candidate(self):
        """A call touching live pointer state keeps the cut unresolved."""
        record = self.boundary(
            decomposition_candidate=False,
            ordered_effects=[self.effect()],
            transition_values=[self.crossing(
                pointer_typed=False, provenance="loop-carried-scalar",
                role="cursor", scalar_bits=64, scalar_recurrence=True,
                unresolved=False, value_kind="scalar")])
        request.validate_continuation_boundaries([record])
        self.assertEqual(
            request.continuation_boundary_candidates([record]), [])

    def test_a_malformed_cut_is_refused(self):
        base = self.boundary()
        for broken in (
                {**base, "loop_block_count": 0},
                {**base, "entry_edge_count": 0},
                {**base, "identity": "llvm-continuation-boundary:other:30:60"},
                {**base, "early_exit_count": 2},
                {**base, "transform": "ir-rewrite"},
                {**base, "loop_metadata": "llvm.loop"},
                {k: v for k, v in base.items() if k != "transition_values"}):
            with self.assertRaisesRegex(
                    request.RequestError,
                    "continuation boundary sidecar is (incomplete|not admissible)"
                    "|early exits are inconsistent"):
                request.validate_continuation_boundaries([broken])

    def test_a_crossing_value_may_not_claim_two_kinds(self):
        record = self.boundary(transition_values=[self.crossing(
            scalar_recurrence=True, unresolved=False, value_kind="scalar")])
        with self.assertRaisesRegex(request.RequestError,
                                    "crossing value is (inconsistent|ambiguous)"
                                    "|scalar is inconsistent"):
            request.validate_continuation_boundaries([record])

    def test_cut_identities_must_be_unambiguous(self):
        record = self.boundary()
        with self.assertRaisesRegex(request.RequestError,
                                    "identity is ambiguous"):
            request.validate_continuation_boundaries([record, dict(record)])


if __name__ == "__main__":
    unittest.main()
