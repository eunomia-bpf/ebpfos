"""The native segment is the byte path from the upstream verifier/JIT into the
runtime image, so what it must get right is the layout: every function keeps its
distance from the entry and its offset within a page, and nothing is rewritten."""
import hashlib
import struct
import sys
import types
import unittest
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools/component-gen"))
import upstream_jit_artifact as artifact
import upstream_jit_segment as segment
import target_successor_runtime as runtime


def function(address, offset, code):
    return artifact.FrozenFunction(address, offset, code)


class LayoutTest(unittest.TestCase):
    def test_functions_keep_their_distance_and_gaps_become_traps(self):
        placed = segment.build(
            [function(0x1000, 0, b"\x01" * 16), function(0x1030, 16, b"\x02" * 8)],
            0x1000)
        self.assertEqual(placed["span_bytes"], 0x38)
        self.assertEqual(placed["code_bytes"], 24)
        self.assertEqual(placed["gap_bytes"], 0x38 - 24)
        body = placed["bytes"]
        self.assertEqual(body[:16], b"\x01" * 16)
        self.assertEqual(body[16:0x30], bytes([segment.TRAP]) * (0x30 - 16))
        self.assertEqual(body[0x30:], b"\x02" * 8)
        self.assertEqual(placed["functions"][1]["segment_offset"], 0x30)

    def test_the_emitters_alignment_is_reported_not_enforced(self):
        functions = [function(0x1028, 0, b"\x90" * 8)]
        kept = segment.build(functions, 0x1028, image_base=0xffff000000002028)
        self.assertTrue(kept["emitter_alignment_preserved"])
        self.assertEqual(kept["functions"][0]["image_address"],
                         0xffff000000002028)
        # The JIT allocator randomises the image start to a 4-byte residue, so
        # a different residue is what the kernel itself produces on the next
        # compile: it costs the emitter's padding, not correctness.
        moved = segment.build(functions, 0x1028, image_base=0xffff000000001020)
        self.assertFalse(moved["emitter_alignment_preserved"])

    def test_overlapping_functions_are_refused(self):
        with self.assertRaises(segment.SegmentError):
            segment.build([function(0x1000, 0, b"\x01" * 32),
                           function(0x1010, 32, b"\x02" * 8)], 0x1000)

    def test_an_entry_outside_the_placed_functions_is_refused(self):
        with self.assertRaises(segment.SegmentError):
            segment.build([function(0x1000, 0, b"\x01" * 8)], 0x2000)

    def test_dependencies_name_what_blocks_entry(self):
        call = lambda src, imm: struct.pack("<BBhi", 0x85, src << 4, 0, imm)
        ldimm = lambda src: struct.pack("<BBhi", 0x18, src << 4, 0, 7) + bytes(8)
        translated = call(0, 139574) + call(1, 1) + call(2, 3) + ldimm(2)
        found = segment.external_dependencies(translated)
        self.assertEqual(found["absolute_call_sites"], 1)
        self.assertEqual(found["absolute_call_targets"], [139574])
        self.assertEqual(found["internal_call_sites"], 1)
        self.assertEqual(found["kfunc_call_sites"], 1)
        self.assertEqual(found["pseudo_ldimm64_sites"], {2: 1})
        self.assertFalse(found["self_contained"])

    def test_a_program_with_only_internal_calls_is_self_contained(self):
        translated = struct.pack("<BBhi", 0x85, 1 << 4, 0, 1) + bytes(8)
        self.assertTrue(segment.external_dependencies(translated)["self_contained"])


class RealArtifactTest(unittest.TestCase):
    """Real compiler output. Its request was not retained, so the artifact is
    decoded directly rather than authenticated here; authentication is covered
    by test_jit_artifact.py and by the runtime placement test below."""
    path = ROOT / ("results/upstream-jit-busybox-compiler-20260908-"
                   "function-layout-v53/upstream-jit-artifact.bin")

    def frozen(self):
        data = self.path.read_bytes()
        header = artifact.HEADER_V2.unpack_from(data)
        count, stride = header[-3], header[-2]
        table = data[header[2]:header[2] + count * stride]
        code = data[header[2] + count * stride:
                    header[2] + count * stride + header[9]]
        translated = data[header[2] + count * stride + header[9]:]
        functions = tuple(function(address, offset, code[offset:offset + size])
                          for address, offset, size, _
                          in artifact.FUNCTION.iter_unpack(table))
        return artifact.FrozenArtifact(
            hashlib.sha256(data).hexdigest(), "", header[5], header[11:15],
            header[15], translated, functions), functions

    def test_real_jit_output_is_placed_byte_for_byte(self):
        if not self.path.exists():
            self.skipTest("the retained compiler artifact is not present")
        frozen, functions = self.frozen()
        base = 0xffffffff90800000 + (functions[0].address % 4096)
        placed = segment.placement(frozen, image_base=base)
        record, body = placed["record"], placed["bytes"]
        self.assertEqual(record["code_bytes"], 335)
        self.assertEqual(record["span_bytes"], 376)
        self.assertEqual(record["gap_bytes"], 41)
        self.assertEqual(body[:311], functions[0].code)
        self.assertEqual(body[311:352], bytes([segment.TRAP]) * 41)
        self.assertEqual(body[352:376], functions[1].code)
        self.assertTrue(record["emitter_alignment_preserved"])
        self.assertEqual(record["dependencies"]["absolute_call_sites"], 4)
        self.assertFalse(record["entry_capable"])
        self.assertIn("absolute helper call targets",
                      record["dependencies"]["entry_blocked_by"])


class RuntimePlacementTest(unittest.TestCase):
    """Exercises the runtime consumer itself: authentication, placement into the
    image buffer, and the page-offset invariant it must not lose."""
    request = b"authenticated request"

    def artifact_bytes(self):
        code = b"\x11" * 8 + b"\x22" * 8
        first, second = code[:8], code[8:]
        translated = struct.pack("<BBhi", 0x85, 1 << 4, 0, 1) + bytes(8)
        table = (artifact.FUNCTION.pack(0x1028, 0, 8, 0) +
                 artifact.FUNCTION.pack(0x1048, 8, 8, 0))
        sha = lambda data: hashlib.sha256(data).digest()
        verifier = hashlib.sha256(
            (ROOT / "kernel/kernel/bpf/verifier.c").read_bytes()).hexdigest()
        jit = hashlib.sha256(
            (ROOT / "kernel/arch/x86/net/bpf_jit_comp.c").read_bytes()).hexdigest()
        header = artifact.HEADER_V2.pack(
            b"EBPFJIT2", 2, artifact.HEADER_V2.size, 1, 1, 7, 0,
            len(self.request), len(translated), len(code), 0x1028,
            1, 2, 3, 4, bytes(8), sha(self.request), sha(translated), sha(code),
            verifier.encode() + b"\0", jit.encode() + b"\0", bytes(6),
            2, artifact.FUNCTION.size, sha(table))
        self.assertEqual(first + second, code)
        return header + table + code + translated

    def place(self, tmp, virtual_base):
        artifact_path = tmp / "artifact.bin"
        request_path = tmp / "request.bin"
        artifact_path.write_bytes(self.artifact_bytes())
        request_path.write_bytes(self.request)
        args = types.SimpleNamespace(
            upstream_jit_artifact=str(artifact_path),
            upstream_jit_request=str(request_path))
        buffer, segments = bytearray(b"\0" * 100), []
        record = runtime.place_upstream_jit_native(
            args, buffer, segments, virtual_base)
        return record, buffer, segments

    def test_the_bytes_land_in_the_image_keeping_the_emitters_alignment(self):
        import tempfile
        with tempfile.TemporaryDirectory() as directory:
            record, buffer, segments = self.place(Path(directory),
                                                  0xffffffff90000000)
            self.assertEqual(len(segments), 2)
            self.assertEqual(segments[1]["permissions"], "r")
            self.assertEqual(record["insnsi_bytes"], 16)
            self.assertEqual(record["insnsi_image_address"],
                             0xffffffff90000000 + segments[1]["virtual_offset"])
            start = segments[1]["virtual_offset"]
            self.assertEqual(bytes(buffer[start:start + 16]),
                             struct.pack("<BBhi", 0x85, 1 << 4, 0, 1) + bytes(8))
            self.assertEqual(segments[0]["permissions"], "rx")
            self.assertEqual(segments[0]["name"], "successor-upstream-jit-native")
            self.assertTrue(record["emitter_alignment_preserved"])
            self.assertEqual(record["entry_image_address"], record["image_base"])
            start = segments[0]["virtual_offset"]
            placed = bytes(buffer[start:start + segments[0]["bytes"]])
            lead = record["compiler_origin"] % segment.IMAGE_ALIGNMENT
            self.assertEqual(placed[:lead], bytes([segment.TRAP]) * lead)
            first, second = record["functions"]
            self.assertEqual(
                placed[lead + first["segment_offset"]:
                       lead + first["segment_offset"] + first["bytes"]],
                b"\x11" * 8)
            self.assertEqual(
                placed[lead + second["segment_offset"]:
                       lead + second["segment_offset"] + second["bytes"]],
                b"\x22" * 8)
            self.assertEqual(placed[lead + 8:lead + second["segment_offset"]],
                             bytes([segment.TRAP]) *
                             (second["segment_offset"] - 8))
            # A version 2 export carries no relocation table, so it can never
            # say where its absolute operands are and is never enterable.
            self.assertFalse(record["entry_capable"])
            self.assertIsNone(record["relocation_table"])

    def place_set(self, tmp, members, virtual_base=0xffffffff90000000):
        import json
        artifact_path = tmp / "artifact.bin"
        request_path = tmp / "request.bin"
        artifact_path.write_bytes(self.artifact_bytes())
        request_path.write_bytes(self.request)
        for member in members:
            member.setdefault("artifact", str(artifact_path))
            member.setdefault("request", str(request_path))
        members_path = tmp / "members.json"
        members_path.write_text(json.dumps(members))
        args = types.SimpleNamespace(
            upstream_jit_artifact=None,
            upstream_jit_artifact_set=str(members_path))
        buffer, segments = bytearray(b"\0" * 100), []
        record = runtime.place_upstream_jit_native(
            args, buffer, segments, virtual_base)
        return record, buffer, segments

    def test_every_published_member_gets_its_own_segment(self):
        import tempfile
        with tempfile.TemporaryDirectory() as directory:
            record, buffer, segments = self.place_set(Path(directory), [
                {"component_identity": "sha256:" + "11" * 32,
                 "role_type": 0x5150},
                {"component_identity": "sha256:" + "22" * 32,
                 "role_type": 0x5151}])
            # Two independent rx placements, not one packed segment: each
            # keeps its own page offset and its own base, which is what makes
            # every intra-program rel32 stay inside the export that emitted it.
            self.assertEqual(len(segments), 4)
            self.assertEqual([value["permissions"] for value in segments],
                             ["rx", "r", "rx", "r"])
            self.assertEqual([value["name"] for value in segments],
                             ["successor-upstream-jit-native-0000000000005150",
                              "successor-upstream-jit-native-0000000000005150-translated",
                              "successor-upstream-jit-native-0000000000005151",
                              "successor-upstream-jit-native-0000000000005151-translated"])
            self.assertEqual(record["member_count"], 2)
            self.assertEqual(len(record["members"]), 2)
            first, second = record["members"]
            self.assertNotEqual(first["image_base"], second["image_base"])
            self.assertTrue(first["emitter_alignment_preserved"])
            self.assertTrue(second["emitter_alignment_preserved"])
            # The published order is the image order.
            self.assertEqual([value["role_type"] for value in record["members"]],
                             [0x5150, 0x5151])
            self.assertEqual(
                record["native_bytes"],
                sum(value["bytes"] for value in segments if value["permissions"] == "rx"))
            # A version 2 export can never say where its operands are, so no
            # member is entry capable and the set says so rather than
            # reporting a clean placement as a usable one.
            self.assertEqual(record["entry_capable_members"], 0)
            self.assertEqual(
                [value["entry_capable"] for value in
                 record["entry_image_addresses"]], [False, False])
            for value in record["entry_image_addresses"]:
                self.assertTrue(value["entry_blocked_by"])

    def test_one_artifact_and_a_set_together_are_refused(self):
        import tempfile
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "artifact.bin"
            path.write_bytes(self.artifact_bytes())
            with self.assertRaises(runtime.RuntimeError):
                runtime.place_upstream_jit_native(
                    types.SimpleNamespace(
                        upstream_jit_artifact=str(path),
                        upstream_jit_request=str(path),
                        upstream_jit_artifact_set=str(path)),
                    bytearray(), [], 0)

    def test_a_malformed_member_set_is_refused(self):
        import tempfile
        for members in ([],
                        [{"component_identity": "sha256:" + "11" * 32,
                          "role_type": 1},
                         {"component_identity": "sha256:" + "11" * 32,
                          "role_type": 2}],
                        [{"role_type": 1}]):
            with tempfile.TemporaryDirectory() as directory:
                with self.assertRaises(runtime.RuntimeError):
                    self.place_set(Path(directory), list(members))

    def frozen_with_exception(self):
        """An export whose one function records a probe-memory fault fixup."""
        base = 0xffffffffc0000000
        return artifact.FrozenArtifact(
            sha256="0" * 64, request_sha256="1" * 64, program_id=7,
            cpu_features=(0, 0, 0, 0), program_tag=b"\0" * 8,
            translated_bpf=struct.pack("<BBhi", 0x95, 0, 0, 0),
            functions=(artifact.FrozenFunction(base, 0, b"\x90" * 16),),
            relocations=(),
            exceptions=(artifact.FrozenException(8, 0x80707008, 0, 0),),
            version=4)

    def test_a_member_with_a_fixup_stays_blocked_on_it(self):
        # Placement must keep naming the fixup as a blocker for as long as no
        # handler consults one; this is the regression that would let an
        # unrecoverable program read as enterable.
        placed = segment.placement(
            self.frozen_with_exception(), image_base=0xffffffff90000000,
            fault_table_sink=False)
        self.assertFalse(placed["record"]["entry_capable"])
        self.assertTrue(any("fault fixups" in reason for reason in
                            placed["record"]["entry_blocked_by"]))
        self.assertEqual(len(placed["record"]["exception_table"]), 1)

    def test_no_artifact_places_nothing(self):
        self.assertIsNone(runtime.place_upstream_jit_native(
            types.SimpleNamespace(upstream_jit_artifact=None),
            bytearray(), [], 0))

    def test_an_artifact_without_its_request_is_refused(self):
        import tempfile
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "artifact.bin"
            path.write_bytes(self.artifact_bytes())
            with self.assertRaises(runtime.RuntimeError):
                runtime.place_upstream_jit_native(
                    types.SimpleNamespace(upstream_jit_artifact=str(path),
                                          upstream_jit_request=None),
                    bytearray(), [], 0)


class RelocationTest(unittest.TestCase):
    """A version 3 export says where every operand this kernel resolved lives,
    so a placement can rebind them or refuse."""
    origin = 0x1000

    def frozen(self, relocations, exceptions=(), version=4, translated=None):
        code = bytes(64)
        functions = (function(self.origin, 0, code[:32]),
                     function(self.origin + 0x40, 32, code[32:]))
        if translated is None:
            translated = struct.pack("<BBhi", 0x85, 1 << 4, 0, 1) + bytes(8)
        return artifact.FrozenArtifact(
            "0" * 64, "", 7, (0, 0, 0, 0), bytes(8), translated,
            functions, tuple(relocations), tuple(exceptions), version)

    def reloc(self, kind, offset, value, width=4, function_index=0, symbol=""):
        return artifact.FrozenRelocation(offset, kind, width, value, 0,
                                         function_index, symbol)

    def test_an_internal_call_is_recomputed_for_the_new_base(self):
        placed = segment.placement(
            self.frozen([self.reloc(artifact.RELOC_INTERNAL_CALL, 4,
                                    self.origin + 0x40)]),
            image_base=0xffffffff90001000)
        table = placed["record"]["relocation_table"]
        self.assertTrue(table["resolved"])
        self.assertEqual(table["applied"][0]["displacement"], 0x40 - 4 - 4)
        self.assertEqual(struct.unpack_from("<i", placed["bytes"], 4)[0],
                         0x40 - 8)
        self.assertTrue(placed["record"]["entry_capable"])

    def test_an_internal_target_outside_the_segment_is_refused(self):
        with self.assertRaises(segment.SegmentError):
            segment.placement(
                self.frozen([self.reloc(artifact.RELOC_INTERNAL_CALL, 4,
                                        self.origin + 0x4000)]),
                image_base=0xffffffff90001000)

    def test_a_helper_call_is_rebound_only_to_a_supplied_address(self):
        frozen = self.frozen([self.reloc(artifact.RELOC_HELPER_CALL, 8,
                                         0xffffffff81000000)])
        base = 0xffffffff90001000
        unbound = segment.placement(frozen, image_base=base)
        self.assertFalse(unbound["record"]["entry_capable"])
        self.assertEqual(
            unbound["record"]["relocation_table"]["unresolved"][0]["reason"],
            "no address was supplied for the value the JIT wrote")
        bound = segment.placement(
            frozen, image_base=base,
            bindings={0xffffffff81000000: 0xffffffff90002000})
        self.assertTrue(bound["record"]["entry_capable"])
        site = base + 8
        self.assertEqual(struct.unpack_from("<i", bound["bytes"], 8)[0],
                         0xffffffff90002000 - (site + 4))

    def test_unbound_map_load_is_ignored_only_if_overwritten_before_use(self):
        insn = lambda code, regs=0, off=0, imm=0: struct.pack(
            "<BBhi", code, regs, off, imm)
        binder = insn(0x18, 0x10, imm=3) + bytes(8)
        overwrite = insn(0xb4, imm=1)
        exit_insn = insn(0x95)
        reloc = artifact.FrozenRelocation(
            16, artifact.RELOC_PSEUDO_IMM64, 8,
            0xffff8880005f7800, 1, 0, "map:anon")
        cases = (
            ("dead", insn(0x79, 0x11, 40) + overwrite, True),
            ("read", insn(0xbc, 0x01) + overwrite, False),
            ("branch", insn(0x05, off=1) + overwrite, False),
        )
        for name, middle, safe in cases:
            with self.subTest(name=name):
                frozen = self.frozen(
                    [reloc], translated=binder + middle + exit_insn)
                placed = segment.placement(
                    frozen, image_base=0xffffffff90001000)
                self.assertEqual(placed["record"]["entry_capable"], safe)
                table = placed["record"]["relocation_table"]
                self.assertEqual(bool(table["applied"]), safe)
                self.assertEqual(bool(table["unresolved"]), not safe)

    def test_an_arena_base_immediate_is_rewritten_at_its_recorded_width(self):
        frozen = self.frozen([self.reloc(artifact.RELOC_ARENA_BASE, 16,
                                         0xffffc90000000000, width=8)])
        placed = segment.placement(
            frozen, image_base=0xffffffff90001000,
            bindings={0xffffc90000000000: 0xffff888000000000})
        self.assertEqual(struct.unpack_from("<Q", placed["bytes"], 16)[0],
                         0xffff888000000000)
        self.assertTrue(placed["record"]["entry_capable"])

    def test_runtime_binds_the_arena_kernel_base_to_its_primary_mapping(self):
        import tempfile
        frozen = self.frozen([
            self.reloc(artifact.RELOC_ARENA_BASE, 16,
                       0xffffc90000000000, width=8)])
        virtual_base = 0xffffffff90000000
        with tempfile.TemporaryDirectory() as directory:
            artifact_path = Path(directory) / "artifact.bin"
            request_path = Path(directory) / "request.bin"
            artifact_path.write_bytes(b"artifact")
            request_path.write_bytes(b"request")
            buffer, segments = bytearray(), []
            with mock.patch.object(artifact, "read_artifact",
                                   return_value=frozen):
                record = runtime.place_one_upstream_jit_artifact(
                    str(artifact_path), str(request_path), None, False,
                    buffer, segments, virtual_base, "jit")
        self.assertTrue(record["entry_capable"])
        self.assertEqual(
            record["relocation_table"]["applied"][0]["bound_to"],
            virtual_base)
        self.assertEqual(
            struct.unpack_from("<Q", buffer,
                               record["segment_virtual_offset"] + 16)[0],
            virtual_base)

    def test_the_arena_user_base_binds_only_its_emitted_high_half(self):
        value = 0x0000100002000000
        frozen = self.frozen([self.reloc(artifact.RELOC_ARENA_USER_BASE, 8,
                                         value)])
        placed = segment.placement(frozen, image_base=0xffffffff90001000,
                                   bindings={value: value},
                                   fault_table_sink=True)
        self.assertEqual(struct.unpack_from("<I", placed["bytes"], 8)[0],
                         value >> 32)
        self.assertTrue(placed["record"]["entry_capable"])

    def test_an_arena_user_base_at_the_wrong_width_is_refused(self):
        value = 0x0000100002000000
        with self.assertRaises(segment.SegmentError):
            segment.placement(
                self.frozen([self.reloc(artifact.RELOC_ARENA_USER_BASE, 8,
                                        value, width=8)]),
                image_base=0xffffffff90001000, bindings={value: value})

    def test_a_named_target_binds_by_name_not_by_its_old_address(self):
        frozen = self.frozen([self.reloc(artifact.RELOC_HELPER_CALL, 8,
                                         0xffffffff81000000,
                                         symbol="bpf_ktime_get_ns")])
        base = 0xffffffff90001000
        placed = segment.placement(frozen, image_base=base,
                                   symbols={"bpf_ktime_get_ns": base + 0x200},
                                   fault_table_sink=True)
        table = placed["record"]["relocation_table"]
        self.assertEqual(table["applied"][0]["bound_by_symbol"],
                         "bpf_ktime_get_ns")
        self.assertEqual(struct.unpack_from("<i", placed["bytes"], 8)[0],
                         (base + 0x200) - (base + 8 + 4))
        self.assertTrue(placed["record"]["entry_capable"])

    def test_a_name_nobody_supplied_is_named_in_the_refusal(self):
        frozen = self.frozen([self.reloc(artifact.RELOC_HELPER_CALL, 8, 1,
                                         symbol="bpf_ktime_get_ns")])
        placed = segment.placement(frozen, image_base=0xffffffff90001000,
                                   fault_table_sink=True)
        unresolved = placed["record"]["relocation_table"]["unresolved"][0]
        self.assertEqual(unresolved["symbol"], "bpf_ktime_get_ns")
        self.assertEqual(unresolved["reason"],
                         "no address was supplied for bpf_ktime_get_ns")

    def test_a_koperation_site_is_never_rebound(self):
        placed = segment.placement(
            self.frozen([self.reloc(artifact.RELOC_KOP_CALL, 0, 5, width=12)]),
            image_base=0xffffffff90001000)
        table = placed["record"]["relocation_table"]
        self.assertFalse(table["resolved"])
        self.assertEqual(table["unresolved"][0]["reason"],
                         "the KOperation's emitter owns these bytes")
        self.assertFalse(placed["record"]["entry_capable"])

    def test_an_export_without_a_fixup_table_is_never_enterable(self):
        placed = segment.placement(
            self.frozen([self.reloc(artifact.RELOC_INTERNAL_CALL, 4,
                                    self.origin + 0x40)], version=3),
            image_base=0xffffffff90001000)
        self.assertFalse(placed["record"]["entry_capable"])
        self.assertIn("the export predates the fault fixup table",
                      placed["record"]["entry_blocked_by"])

    def test_fault_fixups_are_carried_and_block_entry_until_installable(self):
        exception = artifact.FrozenException(8, 0x1234, 0x5678, 0)
        frozen = self.frozen([], exceptions=[exception])
        base = 0xffffffff90001000
        placed = segment.placement(frozen, image_base=base)
        carried = placed["record"]["exception_table"][0]
        self.assertEqual(carried["faulting_address"], base + 8)
        self.assertEqual(carried["fixup"], 0x1234)
        self.assertEqual(carried["data"], 0x5678)
        self.assertFalse(placed["record"]["entry_capable"])
        self.assertIn("1 fault fixups have nowhere to be installed",
                      placed["record"]["entry_blocked_by"])
        installed = segment.placement(frozen, image_base=base,
                                      fault_table_sink=True)
        self.assertTrue(installed["record"]["entry_capable"])

    def test_a_tail_call_cannot_be_placed_however_much_resolves(self):
        translated = struct.pack("<BBhi", 0x8c, 0, 0, 0) + bytes(0)
        placed = segment.placement(self.frozen([], translated=translated),
                                   image_base=0xffffffff90001000,
                                   fault_table_sink=True)
        self.assertEqual(placed["record"]["unsupported_classes"], ["tail call"])
        self.assertFalse(placed["record"]["entry_capable"])

    def test_relocating_without_a_placement_address_is_refused(self):
        with self.assertRaises(segment.SegmentError):
            segment.placement(
                self.frozen([self.reloc(artifact.RELOC_HELPER_CALL, 8, 1)]))


if __name__ == "__main__":
    unittest.main()
