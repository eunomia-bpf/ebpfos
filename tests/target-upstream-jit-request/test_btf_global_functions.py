import struct
import sys
import tempfile
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools/component-gen"))
import target_upstream_jit_request as request


class BtfGlobalFunctionTest(unittest.TestCase):
  def test_btf_request_version_is_opt_in(self) -> None:
    self.assertEqual(request.FORMAT_VERSION, 6)
    self.assertEqual(request.BTF_FORMAT_VERSION, 7)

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


if __name__ == "__main__":
  unittest.main()
