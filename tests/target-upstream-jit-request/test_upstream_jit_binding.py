"""The binding is the only consumer that connects the upstream compiler's frozen
output to the runtime image that defers to it, so its classification and its
refusal to accept a mismatched or overclaiming report are both load bearing."""
import hashlib
import json
import struct
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools/component-gen"))
import upstream_jit_binding as binding
import target_successor_runtime as runtime


def insn(opcode, dst=0, src=0, off=0, imm=0):
    return binding.INSTRUCTION.pack(opcode, dst | src << 4, off, imm)


class ClassifyTest(unittest.TestCase):
    def program(self):
        return b"".join([
            insn(0xB7, 0, 0, 0, 0),                       # 0 filler
            insn(0x85, 0, 1, 0, 40),                      # 1 real pseudo-call
            insn(0x85, 0, 0, 0, 5),                       # 2 ktime placeholder
            insn(0xB7, 0, 0, 0, 0),                       # 3 MOV placeholder
            insn(0x85, 0, 2, 0, 9),                       # 4 kfunc call
            insn(0x85, 0, 0, 0, 1),                       # 5 helper call
        ])

    def manifest(self, relocations, layout):
        return {"root": {"compiler_call_relocations": relocations,
                         "component_layout": layout}}

    def test_each_shape_is_named_from_the_bytes(self):
        program = self.program()
        self.assertEqual(binding.classify_instruction(program, 1), "real_pseudo_call")
        self.assertEqual(binding.classify_instruction(program, 2), "placeholder_call")
        self.assertEqual(binding.classify_instruction(program, 3), "placeholder_mov")
        self.assertEqual(binding.classify_instruction(program, 4), "kfunc_call")
        self.assertEqual(binding.classify_instruction(program, 5), "helper_call")

    def test_a_component_with_one_placeholder_is_not_upstream_executable(self):
        layout = [{"component_identity": "sha256:a", "body_instruction": 1,
                   "packed_instructions": 1, "entry_instruction": 1,
                   "canonical_instructions": 1},
                  {"component_identity": "sha256:b", "body_instruction": 2,
                   "packed_instructions": 2, "entry_instruction": 2,
                   "canonical_instructions": 2}]
        report = binding.classify(self.program(), self.manifest([
            {"instruction": 1, "binding_kind": "generated-component-call-relocation"},
            {"instruction": 2, "binding_kind": "generated-component-call-relocation"},
            {"instruction": 3, "binding_kind": "generated-compiler-call-relocation"},
        ], layout))
        self.assertEqual(report["projected_call_sites"], 2)
        self.assertEqual(report["components"]["upstream_executable"], 1)
        self.assertEqual(report["components"]["projection_divergent"], 1)
        self.assertFalse(report["resolved"])

    def test_a_projected_site_without_an_obligation_is_counted_separately(self):
        layout = [{"component_identity": "sha256:a", "body_instruction": 2,
                   "packed_instructions": 2, "entry_instruction": 2,
                   "canonical_instructions": 2}]
        report = binding.classify(self.program(), self.manifest([
            {"instruction": 2, "binding_kind": "k"},
            {"instruction": 3, "binding_kind": "k",
             "publication_requires_hash_bound_native_emit": True},
        ], layout))
        self.assertEqual(report["projected_call_sites"], 2)
        self.assertEqual(report["projected_call_sites_without_obligation"], 1)
        self.assertEqual(report["recorded_obligations"],
                         {"publication_requires_hash_bound_native_emit": 1})

    def test_a_relocation_outside_the_program_is_a_hard_failure(self):
        with self.assertRaises(binding.BindingError):
            binding.classify(self.program(), self.manifest(
                [{"instruction": 99, "binding_kind": "k"}], []))

    def test_a_negative_index_is_a_hard_failure(self):
        """`unpack_from` would otherwise read the last instruction and report
        that shape for a site the generator never recorded."""
        with self.assertRaises(binding.BindingError):
            binding.classify_instruction(self.program(), -1)
        with self.assertRaises(binding.BindingError):
            binding.classify(self.program(), self.manifest(
                [{"instruction": -1, "binding_kind": "k"}], []))

    def test_a_boolean_index_is_a_hard_failure(self):
        """`isinstance(True, int)` holds, so a bool would index a real site."""
        with self.assertRaises(binding.BindingError):
            binding.classify(self.program(), self.manifest(
                [{"instruction": True, "binding_kind": "k"}], []))
        with self.assertRaises(binding.BindingError):
            binding.classify(self.program(), self.manifest(
                [{"instruction": False, "binding_kind": "k"}], []))

    def test_a_malformed_index_cannot_erase_a_projected_site(self):
        """A dropped record shrinks the totals, so a program that still carries
        a placeholder would report `resolved` and licence an execution claim."""
        layout = [{"component_identity": "sha256:a", "body_instruction": 0,
                   "packed_instructions": 6, "entry_instruction": 0,
                   "canonical_instructions": 6}]
        with self.assertRaises(binding.BindingError):
            binding.classify(self.program(), self.manifest(
                [{"instruction": "2", "binding_kind": "k"}], layout))
        with self.assertRaises(binding.BindingError):
            binding.classify(self.program(), self.manifest(
                [{"binding_kind": "k"}], layout))
        with self.assertRaises(binding.BindingError):
            binding.classify(self.program(), self.manifest([7], layout))

    def test_a_malformed_layout_record_is_a_hard_failure(self):
        for entry in ({"component_identity": "sha256:a", "body_instruction": "0",
                       "packed_instructions": 2},
                      {"component_identity": "sha256:a", "body_instruction": 0},
                      {"component_identity": "sha256:a", "body_instruction": -1,
                       "packed_instructions": 2},
                      {"component_identity": "sha256:a", "body_instruction": 0,
                       "packed_instructions": 0},
                      {"component_identity": "sha256:a", "body_instruction": 0,
                       "packed_instructions": True},
                      {"body_instruction": 0, "packed_instructions": 2},
                      "sha256:a"):
            with self.assertRaises(binding.BindingError):
                binding.classify(self.program(), self.manifest(
                    [{"instruction": 1, "binding_kind": "k"}], [entry]))

    def test_a_site_the_compiler_inlined_remains_accepted(self):
        """Real programs record call relocations whose verified bytes are
        neither a call nor a placeholder; that is a legitimate inlined site,
        not a malformed index, and must stay accepted."""
        inlined = b"".join([insn(0x79, 0xA5, 0, -128, 0), insn(0x95)])
        layout = [{"component_identity": "sha256:a", "body_instruction": 0,
                   "packed_instructions": 2, "entry_instruction": 0,
                   "canonical_instructions": 2}]
        report = binding.classify(inlined, self.manifest(
            [{"instruction": 0, "binding_kind":
              "generated-component-call-relocation"}], layout))
        self.assertEqual(report["call_sites"], {"total": 1, "other": 1})
        self.assertEqual(report["components"]["upstream_executable"], 1)
        self.assertTrue(report["resolved"])

    def test_a_report_without_an_artifact_cannot_claim_upstream_execution(self):
        report = binding.bind(self.manifest([], []), self.program(),
                              manifest_sha256="0" * 64)
        self.assertTrue(report["resolved"])
        self.assertFalse(report["artifact"]["present"])
        self.assertFalse(report["upstream_execution_claim_allowed"])


class RoleProgramTest(unittest.TestCase):
    def test_unresolved_kfunc_self_call_is_not_a_subprogram_edge(self):
        program = b"".join([
            insn(0x85, src=1, imm=2),  # call the second subprogram
            insn(0xB7),
            insn(0x95),
            insn(0x85, src=1, imm=-1),  # unresolved kfunc relocation
            insn(0xB7),
            insn(0x95),
        ])
        manifest = {
            "entry_adapter_instructions": 0,
            "instructions": 6,
            "component_layout": [
                {"unit_entry_instruction": 0, "packed_instructions": 3},
                {"unit_entry_instruction": 3, "packed_instructions": 3},
            ],
        }
        entries = binding.unit_subprogram_entries(manifest, program)
        self.assertEqual(entries, [0, 3])
        role = binding.emit_role_program(program, 0, entries)
        self.assertEqual(role["source_subprograms"], [0, 3])
        self.assertEqual(role["program"], program)


class RequestPayloadTest(unittest.TestCase):
    """A digest says the artifact belongs to a request; only the payload says
    that request carries the program being classified."""

    def request(self, program, *, instruction_count=None, trailer=b""):
        header = binding.REQUEST_PREFIX.pack(
            binding.REQUEST_MAGIC, binding.REQUEST_VERSION, 2328,
            len(program) // 8 if instruction_count is None else instruction_count,
            0, 2328)
        return header + bytes(2328 - len(header)) + program + trailer

    def test_a_request_carrying_these_instructions_is_accepted(self):
        program = insn(0x95) * 3
        binding.require_request_carries_program(self.request(program), program)

    def test_a_longer_well_formed_request_is_refused(self):
        program = insn(0x95) * 3
        with self.assertRaises(binding.BindingError):
            binding.require_request_carries_program(
                self.request(program, trailer=insn(0xB7)), program)

    def test_different_instructions_of_the_same_length_are_refused(self):
        program = insn(0x95) * 3
        other = insn(0xB7) * 3
        with self.assertRaises(binding.BindingError):
            binding.require_request_carries_program(self.request(other), program)

    def test_a_miscounted_request_is_refused(self):
        program = insn(0x95) * 3
        with self.assertRaises(binding.BindingError):
            binding.require_request_carries_program(
                self.request(program, instruction_count=2), program)

    def test_another_request_abi_is_refused(self):
        program = insn(0x95)
        request = bytearray(self.request(program))
        request[:8] = b"EBPFJITX"
        with self.assertRaises(binding.BindingError):
            binding.require_request_carries_program(bytes(request), program)


class RuntimeConsumerTest(unittest.TestCase):
    image_sha = "sha256:" + "ab" * 32

    def report(self, **overrides):
        value = {
            "artifact_kind": "ebpfos-upstream-jit-binding",
            "format_version": 1,
            "inputs": {"successor_image_manifest_sha256": self.image_sha,
                       "request_manifest_sha256": "1" * 64,
                       "program_sha256": "2" * 64},
            "artifact": {"present": False},
            "call_sites": {"total": 3, "real_pseudo_call": 1,
                           "placeholder_call": 1, "placeholder_mov": 1},
            "projected_call_sites": 2,
            "projected_call_sites_without_obligation": 2,
            "components": {"total": 4, "with_calls": 3,
                           "upstream_executable": 1, "projection_divergent": 2},
            "resolved": False,
            "upstream_execution_claim_allowed": False,
        }
        value.update(overrides)
        return value

    def summary(self, report):
        with tempfile.NamedTemporaryFile("wb", suffix=".json", delete=False) as handle:
            handle.write(json.dumps(report).encode())
            path = handle.name
        return runtime.upstream_jit_binding_summary(path, self.image_sha)

    def test_no_binding_is_not_a_failure(self):
        self.assertIsNone(runtime.upstream_jit_binding_summary(None, self.image_sha))

    def test_an_honest_report_is_recorded_with_its_measured_counts(self):
        summary = self.summary(self.report())
        self.assertEqual(summary["projected_call_sites"], 2)
        self.assertEqual(summary["components_projection_divergent"], 2)
        self.assertFalse(summary["upstream_execution_claim_allowed"])
        self.assertFalse(summary["artifact_bound"])

    def test_a_report_from_another_successor_image_is_refused(self):
        report = self.report()
        report["inputs"]["successor_image_manifest_sha256"] = "sha256:" + "cd" * 32
        with self.assertRaises(runtime.RuntimeError):
            self.summary(report)

    def test_an_inconsistent_projected_count_is_refused(self):
        with self.assertRaises(runtime.RuntimeError):
            self.summary(self.report(projected_call_sites=0))

    def test_claiming_execution_without_a_resolved_artifact_is_refused(self):
        with self.assertRaises(runtime.RuntimeError):
            self.summary(self.report(upstream_execution_claim_allowed=True))

    def test_another_artifact_kind_is_refused(self):
        with self.assertRaises(runtime.RuntimeError):
            self.summary(self.report(artifact_kind="ebpfos-something-else"))


class RealRequestTest(unittest.TestCase):
    """Runs against the retained request if it is present, and is skipped
    otherwise, so the numbers quoted in the tree stay measurable."""
    request = ROOT / ".build/tujr-bounded-memory-v6-auth7"

    def test_the_current_request_is_not_upstream_executable(self):
        manifest_path = self.request / "upstream-jit-request.manifest.json"
        program_path = self.request / "program.bpf.bin"
        if not manifest_path.exists() or not program_path.exists():
            self.skipTest("the retained request is not present")
        data = manifest_path.read_bytes()
        report = binding.bind(json.loads(data), program_path.read_bytes(),
                              manifest_sha256=hashlib.sha256(data).hexdigest())
        self.assertFalse(report["resolved"])
        self.assertFalse(report["upstream_execution_claim_allowed"])
        self.assertGreater(report["projected_call_sites"], 0)
        self.assertGreater(report["components"]["projection_divergent"],
                           report["components"]["upstream_executable"])


if __name__ == "__main__":
    unittest.main()
