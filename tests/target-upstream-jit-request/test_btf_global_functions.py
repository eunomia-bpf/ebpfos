import struct
import sys
import tempfile
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools/component-gen"))
import target_upstream_jit_request as request


class BtfGlobalFunctionTest(unittest.TestCase):
  def test_invariant_admission_allows_only_function_btf_metadata(self) -> None:
    syscall = (ROOT / "kernel/kernel/bpf/syscall.c").read_text()
    admission = syscall[syscall.index(
        "Invariant programs use the normal verifier's BTF function contracts"):]
    match = request.re.search(
        r"if \(\(attr->prog_flags & BPF_F_EBPFOS_INVARIANTS\) &&\n"
        r"(?P<rejected>.*?)\)\)\n\s*return -EINVAL;",
        admission, request.re.S)
    self.assertIsNotNone(match)
    rejected = match.group("rejected")
    for field in ("expected_attach_type", "prog_ifindex", "line_info",
                  "attach_btf_id", "attach_prog_fd", "core_relos",
                  "fd_array"):
      self.assertIn("attr->" + field, rejected)
    for field in ("prog_btf_fd", "func_info_rec_size", "func_info_cnt"):
      self.assertNotIn("attr->" + field, rejected)
    self.assertIn("bpf_check_btf_info(env, attr, uattr)",
                  (ROOT / "kernel/kernel/bpf/verifier.c").read_text())

  def test_koperation_lowering_preserves_original_btf_layout_check(self) -> None:
    verifier = (ROOT / "kernel/kernel/bpf/verifier.c").read_text()
    discover = verifier.index("ret = add_subprog_and_kfunc(env);")
    authenticate = verifier.index(
        "ret = check_btf_subprog_layout_before_kop_lowering(env);",
        discover)
    lower = verifier.index("ret = lower_kop_proof_regions(env);", authenticate)
    synchronize = verifier.index(
        "sync_btf_subprog_layout_after_kop_lowering(env);", lower)
    normal_btf = verifier.index("ret = bpf_check_btf_info(env, attr, uattr);",
                                synchronize)
    self.assertLess(discover, authenticate)
    self.assertLess(authenticate, lower)
    self.assertLess(lower, synchronize)
    self.assertLess(synchronize, normal_btf)

  def test_btf_request_version_is_opt_in(self) -> None:
    self.assertEqual(request.FORMAT_VERSION, 8)
    self.assertEqual(request.BTF_FORMAT_VERSION, 9)

  def test_llvm_scalar_abi_is_source_authenticated(self) -> None:
    with tempfile.TemporaryDirectory() as directory:
      llvm = Path(directory) / "input.ll"
      llvm.write_text("""\
define i64 @scalar(i32 %a, i64 %b) { ret i64 0 }
define void @pointer(ptr %out) { ret void }
define ptr @pointer_return(i64 %a) { ret ptr null }
""")
      profiles = request.llvm_function_abi_profiles([llvm])
    self.assertTrue(profiles["scalar"]["global_scalar_abi_eligible"])
    self.assertEqual([value["bits"] for value in
                      profiles["scalar"]["arguments"]], [32, 64])
    self.assertFalse(profiles["pointer"]["global_scalar_abi_eligible"])
    self.assertFalse(profiles["pointer_return"]["global_scalar_abi_eligible"])
    self.assertRegex(profiles["scalar"]["definition_line_sha256"],
                     r"^sha256:[0-9a-f]{64}$")

  def test_btf_emits_real_global_func_prototype_and_func_info(self) -> None:
    btf, info = request.program_btf([{
        "instruction": 41,
        "returns_void": False,
        "arguments": [{"kind": "integer", "bits": 32}],
    }])
    magic, version, flags, header_bytes, type_off, type_len, str_off, str_len = \
        struct.unpack_from("<HBBIIIII", btf)
    self.assertEqual((magic, version, flags, header_bytes, type_off),
                     (request.BTF_MAGIC, 1, 0, 24, 0))
    self.assertEqual(str_off, type_len)
    self.assertEqual(len(btf), header_bytes + type_len + str_len)
    records = [struct.unpack_from("<II", info, offset)
               for offset in range(0, len(info), 8)]
    self.assertEqual([record[0] for record in records], [0, 41])
    # u64, main proto/FUNC, global proto/FUNC => global FUNC is type id 5.
    self.assertEqual(records[1][1], 5)
    type_cursor = 24
    kinds = []
    vlens = []
    for extra_words in (1, 0, 0, 2, 0):
      _, encoded, _ = struct.unpack_from("<III", btf, type_cursor)
      kinds.append(encoded >> 24)
      vlens.append(encoded & 0xffff)
      type_cursor += 12 + extra_words * 4
    self.assertEqual(kinds, [request.BTF_KIND_INT,
                             request.BTF_KIND_FUNC_PROTO,
                             request.BTF_KIND_FUNC,
                             request.BTF_KIND_FUNC_PROTO,
                             request.BTF_KIND_FUNC])
    self.assertEqual(vlens[-1], request.BTF_FUNC_GLOBAL)

  def test_global_func_info_uses_final_packed_component_offset(self) -> None:
    profile = {
        "returns_void": False,
        "arguments": [{"kind": "integer", "bits": 64}],
    }
    functions = request.projected_global_btf_functions(
        {"component"}, {"component": profile}, {"component": 48 * 8},
        {0, 48})
    self.assertEqual(len(functions), 1)
    self.assertEqual(functions[0]["instruction"], 48)
    self.assertEqual(functions[0]["component_identity"], "component")
    _, info = request.program_btf(functions, [0, 48])
    self.assertEqual([struct.unpack_from("<I", info, offset)[0]
                      for offset in range(0, len(info), 8)], [0, 48])

  def test_arena_lowering_remaps_global_and_func_info_entries_together(self) -> None:
    metadata = {
        "btf_global_functions": [{"instruction": 2}],
        "btf_subprogram_instructions": [0, 2],
    }
    request.remap_arena_pointer_indexes(metadata, [2, 3, 4])
    self.assertEqual(metadata["btf_global_functions"][0]["instruction"], 4)
    self.assertEqual(metadata["btf_subprogram_instructions"], [0, 4])


if __name__ == "__main__":
  unittest.main()
