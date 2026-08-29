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
    self.assertEqual(struct.unpack_from("<h", specialized, 2)[0], 0)
    self.assertEqual(identity["identity"], record["identity"])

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
        define i64 @target(ptr %field) {
        entry:
          %base = getelementptr i8, ptr %field, i64 -152
          %value = load i64, ptr %base, align 8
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
          payload["artifact_kind"], "ebpfos-llvm-pointer-provenance-v1")
      self.assertEqual(payload["records"], [
        {
            "canonical_access_offset": -152,
            "debug_column": 0,
            "debug_line": 0,
            "function": "target",
            "identity": "llvm-gep:target:1:-152",
            "instruction_ordinal": 1,
            "origin_argument": 0,
            "origin_kind": "argument",
            "projection_offset": 152,
        }
      ])


if __name__ == "__main__":
    unittest.main()
