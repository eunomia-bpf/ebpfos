import copy
import struct
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "tools/component-gen"))
import runtime_object_roots
import target_upstream_jit_request as request
import target_successor_runtime as runtime


def fixture():
    record = dict(identity="llvm-runtime-object-root:boot", arena_root_symbol="boot",
                  runtime_segment="boot-storage", minimum_bytes=64,
                  runtime_virtual_base=0x100000, runtime_arena_bytes=65536,
                  mutability="successor-owned-writable-arena",
                  object_lifetime="runtime-segment")
    segment = dict(name="boot-storage", id="sha256:" + "a" * 64,
                   virtual_offset=4096, virtual_address=0x101000, bytes=4096,
                   donor_resource=False, permissions="rw")
    return record, segment


class RuntimeObjectRootsTest(unittest.TestCase):
    def test_bound_root_has_exact_successor_arena_address(self):
        record, segment = fixture()
        binding = runtime_object_roots.bind_roots(
            [record], [segment], 0x100000, 65536)[record["identity"]]
        self.assertEqual(
            runtime_object_roots.arena_user_address(binding, 0x100002000000),
            0x100002001000)
        for bad in (dict(binding, offset=-1),
                    dict(binding, bytes=65537),
                    dict(binding, runtime_arena_bytes=None)):
            with self.subTest(binding=bad), self.assertRaises(ValueError):
                runtime_object_roots.arena_user_address(
                    bad, 0x100002000000)
        self.assertEqual(runtime_object_roots.arena_user_offset_address(
            4096, 65536, 0x100002000000), 0x100002001000)
        for offset in (-1, 65536):
            with self.subTest(offset=offset), self.assertRaises(ValueError):
                runtime_object_roots.arena_user_offset_address(
                    offset, 65536, 0x100002000000)

    def test_storage_contract_rejects_wrong_authority_and_extent(self):
        record, segment = fixture()
        bound = runtime_object_roots.bind_roots([record], [segment], 0x100000, 65536)
        self.assertEqual(bound[record["identity"]]["bytes"], 4096)
        self.assertEqual(bound[record["identity"]]["offset"], 4096)
        for change in ({"permissions": "r"}, {"donor_resource": True},
                       {"bytes": 32}, {"bytes": 65536},
                       {"virtual_address": 0x102000}):
            with self.subTest(change=change), self.assertRaises(ValueError):
                runtime_object_roots.bind_roots([record], [dict(segment, **change)],
                                               0x100000, 65536)
        with self.assertRaises(ValueError):
            runtime_object_roots.bind_roots([record], [segment, segment], 0x100000, 65536)
        with self.assertRaises(ValueError):
            runtime_object_roots.bind_roots([dict(record, object_lifetime="unknown")],
                                           [segment], 0x100000, 65536)

    def test_packer_binds_real_root_to_its_authenticated_arena_address(self):
        record, segment = fixture()
        code = (struct.pack("<BBhi", request.BPF_LDDW, 1, 0, 0) + bytes(8) +
                struct.pack("<BBhi", request.BPF_LDX_DW, 0x10, 56, 0) +
                struct.pack("<BBhi", request.BPF_EXIT, 0, 0, 0))
        symbol = dict(id="sha256:" + "1" * 64, name="entry", arena="successor-code",
                      arena_offset=0, bytes=len(code), symbol_type=2, bind=1,
                      donor_resource=False)
        relocation = dict(record, id="sha256:" + "2" * 64,
                          provider_id=record["identity"], symbol="boot",
                          target_arena="successor-code", target_arena_offset=0,
                          relocation="R_BPF_64_64", addend=0, donor_resource=False,
                          native_fallback=0, provenance="llvm-mutable-arena-root-provenance")
        provenance = {key: [] for key in (
            "bounded_scalar_address_offsets", "constant_countdown_loops",
            "koperation_induction_loops", "masked_pointer_indices",
            "pointer_traversal_loops", "quiescent_retry_chunks",
            "read_consistency_retry_loops", "read_only_pointer_returns",
            "records", "scalar_pointer_offsets", "terminal_effect_calls",
            "terminal_sink_loops", "typed_aggregate_copies",
            "typed_aggregate_call_outputs")}
        provenance.update(llvm_sha256="sha256:" + "3" * 64,
                          sidecar_sha256="sha256:" + "4" * 64,
                          mutable_root_relations=[record],
                          runtime_object_bindings=runtime_object_roots.bind_roots(
                              [record], [segment], 0x100000, 65536))
        args = [code, [symbol], [relocation], [], {}, {}, [], [], [], [], [],
                bytes(8), 0x100000, 65536, set(), set(), {}, set(), [], [],
                [], provenance, 0, 0, "entry"]
        program, metadata = request.pack_program(*args)
        address = metadata["address_relocations"][0]
        start = address["instruction"] * 8
        low = struct.unpack_from("<I", program, start + 4)[0]
        high = struct.unpack_from("<I", program, start + 12)[0]
        self.assertEqual(program[start + 1] >> 4, 0)
        self.assertEqual(
            low | high << 32,
            runtime.RUNTIME_LAYOUT_ARENA_USER_BASE + segment["virtual_offset"])
        self.assertEqual(address["binding_kind"],
                         "llvm-successor-mutable-arena-address")
        self.assertEqual(address["runtime_object"]["offset"], 4096)
        self.assertEqual(metadata["slot1_arena_pointer_casts"], 1)
        self.assertNotIn("boot-storage", [arena["name"]
                                          for arena in metadata["arenas"]])
        bad = copy.deepcopy(provenance)
        bad["runtime_object_bindings"] = {}
        args[-4] = bad
        with self.assertRaisesRegex(request.RequestError, "storage binding"):
            request.pack_program(*args)

    def test_legacy_runtime_cannot_substitute_the_whole_arena(self):
        record, _ = fixture()
        with self.assertRaisesRegex(runtime.RuntimeError, "object-specific"):
            runtime.successor_mutable_arena_root_address(bytes(16), 0, 0x100000,
                dict(record, provenance="llvm-mutable-arena-root-provenance"))
