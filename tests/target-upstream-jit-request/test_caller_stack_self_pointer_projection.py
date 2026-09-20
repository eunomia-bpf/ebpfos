import struct
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2] /
                       "tools/component-gen"))
import target_upstream_jit_request as request


def insn(opcode, destination=0, source=0, offset=0, immediate=0):
    return struct.pack("<BBhi", opcode,
                       destination | source << 4, offset, immediate)


class CallerStackSelfPointerStoreTest(unittest.TestCase):
    def owner(self, body):
        return {"id": "component", "arena_offset": 0,
                "bytes": len(body)}

    def canonical_body(self):
        return b"".join((
            insn(request.BPF_MOV64_REG, 7, 1),
            insn(request.BPF_MOV64_IMM, 0, 0, 0, 0),
            insn(request.BPF_MOV64_REG, 2, 7),
            insn(request.BPF_ADD64_IMM, 2, 0, 0, 48),
            insn(request.BPF_STX_DW, 7, 2, 40),
            insn(request.BPF_EXIT),
        ))

    def test_finds_exact_self_relative_store_from_stack_argument(self):
        body = self.canonical_body()
        self.assertEqual(
            request.bpf_caller_stack_self_pointer_stores(
                body, self.owner(body), 1 << 1),
            [{
                "place": 2 * 8,
                "argument_register": 1,
                "base_register": 7,
                "temporary_register": 2,
                "pointee_offset": 48,
                "destination_offset": 40,
                "original_sequence": body[2 * 8:5 * 8],
            }])

    def test_requires_all_incoming_edges_to_prove_stack_argument(self):
        body = self.canonical_body()
        self.assertEqual(
            request.bpf_caller_stack_self_pointer_stores(
                body, self.owner(body), 0), [])

    def test_rejects_relocation_or_branch_into_rewritten_sequence(self):
        body = self.canonical_body()
        self.assertEqual(
            request.bpf_caller_stack_self_pointer_stores(
                body, self.owner(body), 1 << 1, frozenset({3 * 8})), [])
        branched = bytearray(body)
        branched[8:16] = insn(request.BPF_JA, offset=1)
        self.assertEqual(
            request.bpf_caller_stack_self_pointer_stores(
                bytes(branched), self.owner(branched), 1 << 1), [])

    def test_rejects_base_clobber_after_argument_copy(self):
        body = bytearray(self.canonical_body())
        body[8:16] = insn(request.BPF_MOV64_IMM, 7, 0, 0, 0)
        self.assertEqual(
            request.bpf_caller_stack_self_pointer_stores(
                bytes(body), self.owner(body), 1 << 1), [])


if __name__ == "__main__":
    unittest.main()
