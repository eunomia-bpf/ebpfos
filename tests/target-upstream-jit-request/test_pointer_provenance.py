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
  def test_python_cannot_insert_pointer_progress_guards(self) -> None:
    self.assertFalse(hasattr(request, "apply_pointer_progress_guards"))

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
      transformed = tmp_path / "transformed.ll"
      subprocess.run(
        [
            str(plugin),
            str(source),
            "target",
            "-152",
            str(transformed),
            str(sidecar),
        ],
        check=True,
    )
      payload = json.loads(sidecar.read_text())
      self.assertEqual(
          payload["artifact_kind"], "ebpfos-llvm-pointer-provenance-v3")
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
      self.assertEqual(record["initial_cast"],
                       "bpf-addr-space-cast-1-to-0")
      self.assertEqual(record["progress_cast"],
                       "bpf-addr-space-cast-1-to-0")
      subprocess.run(
          ["opt", "-passes=verify", "-disable-output", str(transformed)],
          check=True)
      bpf_object = tmp_path / "transformed.o"
      subprocess.run(
          ["llc", "-march=bpf", "-filetype=obj", str(transformed),
           "-o", str(bpf_object)], check=True)
      text_section = tmp_path / "transformed.text"
      subprocess.run(
          ["llvm-objcopy", f"--dump-section=.text={text_section}",
           str(bpf_object)], check=True)
      code = text_section.read_bytes()
      instructions = [struct.unpack_from("<BBhi", code, offset)
                      for offset in range(0, len(code), 8)]
      casts = [index for index, (opcode, _, offset, immediate)
               in enumerate(instructions)
               if opcode == 0xbf and offset == 1 and immediate == 1]
      pointer_loads = [index for index, (opcode, _, _, _)
                       in enumerate(instructions) if opcode == 0x79]
      self.assertEqual(len(casts), 2)
      self.assertGreaterEqual(len(pointer_loads), 2)
      progress_load = pointer_loads[-1]
      progress_cast = casts[-1]
      termination = next(
          index for index in range(progress_cast + 1, len(instructions))
          if instructions[index][0] & 0x07 in (5, 6))
      self.assertLess(progress_load, progress_cast)
      self.assertLess(progress_cast, termination)
      self.assertEqual(sum(1 for opcode, _, offset, _ in instructions
                           if opcode == 0x79 and offset == 0), 1)


if __name__ == "__main__":
    unittest.main()
