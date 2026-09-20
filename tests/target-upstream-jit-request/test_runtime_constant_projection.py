import importlib.util
import pathlib
import struct
import sys
import tempfile
import unittest


ROOT = pathlib.Path(__file__).resolve().parents[2]
TOOLS = ROOT / "tools/component-gen"
sys.path.insert(0, str(TOOLS))
SPEC = importlib.util.spec_from_file_location(
    "target_upstream_jit_request",
    TOOLS / "target_upstream_jit_request.py")
request = importlib.util.module_from_spec(SPEC)
assert SPEC.loader is not None
SPEC.loader.exec_module(request)


def instruction(opcode, dst=0, src=0, offset=0, immediate=0):
    return struct.pack("<BBhi", opcode, dst | src << 4, offset, immediate)


class RuntimeConstantRelationTest(unittest.TestCase):
    def relations(self, body):
        source = (
            '@bound = internal global i32 0, section ".data..ro_after_init"\n'
            '@base = global i64 0, section ".data..ro_after_init"\n' + body)
        with tempfile.TemporaryDirectory() as directory:
            path = pathlib.Path(directory) / "input.ll"
            path.write_text(source)
            return request.llvm_runtime_constant_relations((path,))

    def test_extracts_exact_and_pointer_offset_relations(self):
        records = self.relations("""
define void @walk(ptr %p) {
  %n = load i32, ptr @bound
  %q = ptrtoint ptr %p to i64
  %b = load i64, ptr @base
  %d = sub i64 -2147483648, %b
  %a = add i64 %q, %d
  ret void
}
""")
        by_global = {record["source_global"]: record for record in records}
        self.assertEqual(by_global["bound"]["projection_kind"],
                         "exact-frozen-value")
        self.assertEqual(by_global["base"]["projection_kind"],
                         "zero-derived-offset")
        self.assertEqual(by_global["base"]["projection_value"], -2147483648)

    def test_does_not_invent_a_pointer_offset_without_ptrtoint_lineage(self):
        records = self.relations("""
define i64 @arithmetic(i64 %x) {
  %b = load i64, ptr @base
  %d = sub i64 -7, %b
  %a = add i64 %x, %d
  ret i64 %a
}
""")
        self.assertEqual(records[0]["projection_kind"], "exact-frozen-value")


class RuntimeConstantProjectionTest(unittest.TestCase):
    def project(self, *, width, value, kind, projection=None,
                section=".data..ro_after_init"):
        load_opcode = {4: request.BPF_LDX_W, 8: request.BPF_LDX_DW}[width]
        program = bytearray(
            instruction(request.BPF_LDDW, dst=1, src=request.BPF_PSEUDO_MAP_VALUE,
                        immediate=1) + bytes(8) +
            instruction(load_opcode, dst=2, src=1))
        if kind == "zero-derived-offset":
            program.extend(instruction(request.BPF_MOV64_IMM, dst=3,
                                       immediate=projection))
            program.extend(instruction(request.BPF_SUB64_REG, dst=3, src=2))
        owner = {"id": "owner", "aliases": ["walk"],
                 "arena_offset": 0, "bytes": len(program)}
        symbol = {"id": "symbol", "name": "bound", "bytes": width,
                  "virtual_offset": 0, "section": section,
                  "implementation": "canonical-bpf", "donor_resource": False}
        relation = {"identity": "relation", "function": "walk",
                    "source_global": "bound", "scalar_bits": width * 8,
                    "load_instruction_ordinal": 1,
                    "projection_kind": kind, "projection_value": projection}
        image = value.to_bytes(width, "little")
        projections = request.project_runtime_constants(
            program, [owner], {"owner": 0},
            [{"instruction": 0, "provider_id": "symbol"}],
            [symbol], image, [relation])
        return program, projections

    def test_materializes_a_small_authenticated_value(self):
        program, records = self.project(
            width=4, value=31, kind="exact-frozen-value")
        self.assertEqual(struct.unpack_from("<BBhi", program, 16),
                         (request.BPF_MOV32_IMM, 2, 0, 31))
        self.assertEqual(records[0]["runtime_value"], 31)
        self.assertTrue(records[0][
            "publication_requires_identity_bound_native_scalar_load_restoration"])

    def test_projects_a_pointer_difference_to_zero(self):
        program, records = self.project(
            width=8, value=1 << 44, kind="zero-derived-offset",
            projection=-2147483648)
        self.assertEqual(struct.unpack_from("<BBhi", program, 16),
                         (request.BPF_MOV64_IMM, 2, 0, -2147483648))
        self.assertEqual(records[0]["projection_kind"], "zero-derived-offset")

    def test_mutable_section_is_not_projected(self):
        program, records = self.project(
            width=4, value=31, kind="exact-frozen-value", section=".data")
        self.assertEqual(records, [])
        self.assertEqual(program[16], request.BPF_LDX_W)


if __name__ == "__main__":
    unittest.main()
