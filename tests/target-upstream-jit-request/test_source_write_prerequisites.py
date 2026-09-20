import struct
import sys
import tempfile
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools/component-gen"))
import target_upstream_jit_request as request


def instruction(opcode, destination=0, source=0, offset=0, immediate=0):
    return struct.pack(
        "<BBhi", opcode, destination | source << 4, offset, immediate)


class SourceWritePrerequisiteTests(unittest.TestCase):
    def test_resolved_ir_call_map_keeps_direct_source_edges(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "resolved.ll"
            path.write_text(
                "define i32 @output(ptr %p) {\n"
                "  %v = call i32 @write_first(ptr %p)\n"
                "  ret i32 %v\n}\n"
                "define i32 @write_first(ptr %p) {\n"
                "  %v = call i32 @write_second(ptr %p)\n"
                "  ret i32 %v\n}\n"
                "define i32 @write_second(ptr %p) {\n"
                "  ret i32 0\n}\n",
                encoding="utf-8")
            calls = request.llvm_direct_call_map([path])
        self.assertEqual(calls["output"], {"write_first"})
        self.assertEqual(calls["write_first"], {"write_second"})

    def test_only_a_provably_overwritten_pointer_result_is_unused(self):
        unused = b"".join([
            instruction(request.BPF_CALL),
            instruction(request.BPF_MOV64_REG, 1, 7),
            instruction(request.BPF_CALL),
            instruction(request.BPF_MOV64_IMM, 0),
            instruction(request.BPF_EXIT),
        ])
        returned = b"".join([
            instruction(request.BPF_CALL),
            instruction(request.BPF_EXIT),
        ])
        owner = {"arena_offset": 0, "bytes": len(unused), "id": "owner"}
        self.assertTrue(request.bpf_register_result_is_unused(
            unused, owner, 0))
        owner["bytes"] = len(returned)
        self.assertFalse(request.bpf_register_result_is_unused(
            returned, owner, 0))


if __name__ == "__main__":
    unittest.main()
