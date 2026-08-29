import json
import struct
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]
PASS = ROOT / "tools/component-gen/ebpfos_pointer_provenance_pass.cpp"
sys.path.insert(0, str(ROOT / "tools/component-gen"))
import target_upstream_jit_request as request


class PointerProvenanceTest(unittest.TestCase):
  def test_exact_sidecar_projects_one_access_to_zero(self) -> None:
    original = struct.pack("<BBhi", 0x61, 0x32, -152, 0)
    owner = {
        "name": "__dentry_kill",
        "donor_resource": False,
        "native_fallback": 0,
    }
    candidate = {
        "canonical_access_offset": -152,
        "projection_offset": 152,
        "projected_access_offset": 0,
    }
    record = {
        "canonical_access_offset": -152,
        "function": "__dentry_kill",
        "identity": "llvm-gep:__dentry_kill:103:-152",
        "projection_offset": 152,
    }
    sidecar = {
        "records": [record],
        "sidecar_sha256": "sha256:sidecar",
        "llvm_sha256": "sha256:llvm",
    }
    result = request.specialize_pointer_access_from_provenance(
        original, owner, candidate, sidecar)
    self.assertIsNotNone(result)
    specialized, identity = result
    self.assertEqual(struct.unpack_from("<h", specialized, 2)[0], -152)
    self.assertEqual(identity["identity"], record["identity"])

  def test_pointer_chain_guard_preserves_access_and_bounds_backedge(self) -> None:
    instructions = [
        struct.pack("<BBhi", 0xbf, 0x63, 0, 0),
        struct.pack("<BBhi", 0x15, 0x03, 5, 0),
        struct.pack("<BBhi", 0x61, 0x32, -152, 0),
        struct.pack("<BBhi", 0x57, 0x02, 0, 33554432),
        struct.pack("<BBhi", 0x15, 0x02, 2, 0),
        struct.pack("<BBhi", 0xbf, 0x33, 0, 0),
        struct.pack("<BBhi", 0x55, 0x03, -5, 0),
        struct.pack("<BBhi", 0x95, 0x00, 0, 0),
    ]
    metadata = {"instructions": len(instructions),
                "verifier_termination_instructions": 1}
    relation = {
        "identity": "llvm-pointer-chain:target:3:6",
        "component_identity": "component",
        "initial_load_instruction": 0,
        "destination_register": 3,
        "access_instruction": 2,
        "progress_load_instruction": 5,
        "projection_offset": 152,
        "canonical_access_offset": -152,
        "iteration_bound": 10,
        "allocator_cache_identity": "cache",
    }
    program, metadata = request.apply_pointer_progress_guards(
        b"".join(instructions), metadata, [relation])
    guard = metadata["verifier_pointer_progress_guards"][0]
    access = guard["access_instruction"]
    backedge = access + 4
    self.assertEqual(struct.unpack_from("<h", program, access * 8 + 2)[0],
                     -152)
    base_adjustment = guard["base_adjustment_instruction"]
    self.assertEqual(struct.unpack_from(
        "<BBhi", program, base_adjustment * 8), (0x07, 3, 0, 152))
    while program[backedge * 8] != 0x55:
      backedge += 1
    displacement = struct.unpack_from("<h", program, backedge * 8 + 2)[0]
    self.assertEqual(backedge + 1 + displacement, guard["guard_instruction"])
    self.assertEqual(guard["progress_load_instruction"] + 1, backedge)

  def test_exact_pointer_provenance_sidecar(self) -> None:
    with tempfile.TemporaryDirectory() as directory:
      tmp_path = Path(directory)
      plugin = tmp_path / "ebpfos-pointer-provenance"
      flags = subprocess.check_output(
        [
            "llvm-config",
            "--cxxflags",
            "--ldflags",
        ],
        text=True,
    ).split()
      subprocess.run(
        ["clang++", "-std=c++17", str(PASS), *flags,
         "-l:libLLVM.so.18.1",
         "-o", str(plugin)],
        check=True,
    )
      source = tmp_path / "origin.ll"
      source.write_text(
        """
        target datalayout = "e-m:e-p:64:64-i64:64-n32:64-S128"
        @__object_cache = internal global ptr null
        %struct.object = type { [152 x i8], ptr }
        define i64 @target(ptr %slot) {
        entry:
          %field = getelementptr %struct.object, ptr %slot, i64 0, i32 1
          %initial = load ptr, ptr %field, align 8
          br label %loop
        loop:
          %current = phi ptr [ %initial, %entry ], [ %next, %latch ]
          %base = getelementptr i8, ptr %current, i64 -152
          %value = load i64, ptr %base, align 8
          br label %latch
        latch:
          %next = load ptr, ptr %current, align 8
          %done = icmp eq ptr %next, null
          br i1 %done, label %exit, label %loop
        exit:
          ret i64 %value
        }
        """
    )
      sidecar = tmp_path / "provenance.json"
      subprocess.run(
        [
            str(plugin),
            str(source),
            "target",
            "-152",
            str(sidecar),
        ],
        check=True,
    )
      payload = json.loads(sidecar.read_text())
      self.assertEqual(
          payload["artifact_kind"], "ebpfos-llvm-pointer-provenance-v2")
      self.assertEqual(len(payload["records"]), 1)
      record = payload["records"][0]
      self.assertEqual(record["relation_kind"],
                       "null-terminated-pointer-chain")
      self.assertEqual(record["canonical_access_offset"], -152)
      self.assertEqual(record["projection_offset"], 152)
      self.assertEqual(record["verifier_object_span"], 160)
      self.assertEqual(record["comparison_predicate"], "eq-null")
      self.assertEqual(record["allocator_cache_global"], "__object_cache")
      self.assertEqual(record["object_type"], "struct.object")
      self.assertTrue(record["backedge_on_nonnull"])
      self.assertLess(record["initial_load_instruction_ordinal"],
                      record["progress_load_instruction_ordinal"])


if __name__ == "__main__":
    unittest.main()
