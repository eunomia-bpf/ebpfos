import hashlib
import json
import re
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
import target_successor_image as successor_image


def terminal_fixture(kfunc_btf_id: int = 4_000_000_000) -> tuple[
    bytes, dict, dict, dict, dict, dict]:
  descriptor_digest = "22" * 32
  descriptor_id = "sha256:" + descriptor_digest
  callee = "__ebpfos_koperation_" + descriptor_digest
  provider_id = "sha256:" + "11" * 32
  relocation_id = "sha256:" + "33" * 32
  template = "pause"
  semantics = {
      "descriptor_identity": descriptor_id,
      "abi": "direct",
      "signature": "void()",
      "qualifiers": "sideeffect",
      "symbol": callee,
      "template": template,
      "template_sha256": request.source_component.sha256_bytes(
          template.encode()),
  }
  portal = {
      "id": "sha256:" + "44" * 32,
      "sha256": "sha256:" + "55" * 32,
      "index": 3,
      "provider_id": provider_id,
      "provider_kind": "verified-koperation-leaf",
      "native_fallback": 0,
      "descriptor_identities": [descriptor_id],
      "relocation_ids": [relocation_id],
      "semantic_descriptor": semantics,
      "target_symbol": callee,
      "target_symbol_id": "sha256:" + "66" * 32,
  }
  relocation = {
      "id": relocation_id,
      "relocation": "R_BPF_64_32",
      "target_arena": "successor-code",
      "target_arena_offset": 0,
      "provider_id": provider_id,
      "symbol": callee,
      "native_fallback": 0,
  }
  component = {
      "id": "sha256:" + "77" * 32,
      "aliases": ["terminal_component"],
      "arena_offset": 0,
      "bytes": 16,
  }
  relation = {
      "backedge_instruction_ordinal": 3,
      "backedge_relation": "unconditional-self-loop-to-call-block",
      "call_instruction_ordinal": 2,
      "callee_function": callee,
      "callee_signature": "void()",
      "caller_function": "terminal_component",
      "caller_noreturn": True,
      "caller_parameter_count": 0,
      "caller_return_type": "void",
      "canonical_pair_instruction_count": 2,
      "descriptor_identity": descriptor_id,
      "direct_call": True,
      "entry_block_instruction_count": 1,
      "entry_branch_instruction_ordinal": 1,
      "fail_closed_on_ambiguity": True,
      "identity": (
          "llvm-terminal-effect-call:terminal_component:1:2->" + callee +
          ":3:" + descriptor_id),
      "kfunc_btf_id": kfunc_btf_id,
      "kfunc_symbol": "bpf_ebpfos_kprog_terminal_effect",
      "loop_block_instruction_count": 2,
      "payload": kfunc_btf_id,
      "payload_encoding": "terminal-kop-btf-id-v1",
      "relation_kind": "noreturn-void-direct-koperation-self-loop",
      "source_call_count": 1,
      "source_pair":
          "direct-koperation-call-plus-unconditional-self-loop",
      "transform": "authentication-only-no-ir-rewrite",
  }
  canonical = b"".join((
      struct.pack("<BBhi", request.BPF_CALL,
                  request.BPF_PSEUDO_CALL << 4, 0, -1),
      struct.pack("<BBhi", request.BPF_JA, 0, -2, 0),
  ))
  return canonical, component, relocation, portal, semantics, relation


def terminal_sink_fixture(
    function: str = "terminal_sink",
    kfunc_btf_id: int = 4_000_000_000) -> dict:
  return {
      "backedge_instruction_ordinal": 7,
      "backedge_relation": "unconditional-to-terminal-sink-header",
      "backedge_successor_index": 0,
      "entry_edge_count": 1,
      "fail_closed_on_ambiguity": True,
      "function": function,
      "function_noreturn": True,
      "function_return_type": "void",
      "header_instruction_ordinal": 2,
      "identity": f"llvm-terminal-sink-loop:{function}:2<-7:4:6",
      "kfunc_btf_id": kfunc_btf_id,
      "kfunc_symbol": "bpf_ebpfos_kprog_terminal_effect",
      "loop_block_count": 4,
      "loop_instruction_count": 6,
      "loop_metadata": "llvm.loop",
      "loop_mustprogress": False,
      "native_continuation": "exact-unconditional-backedge",
      "nested_mustprogress_backedge_count": 0,
      "payload": kfunc_btf_id,
      "payload_encoding": "terminal-kop-btf-id-v1",
      "relation_kind": "noreturn-void-terminal-sink-backedge",
      "sink_exit_edge_count": 0,
      "transform": "authentication-only-no-ir-rewrite",
  }


def read_consistency_retry_fixture(
    function: str = "read_consistent",
    kfunc_btf_id: int = 4_000_000_000) -> dict:
  return {
      "backedge_instruction_ordinal": 12,
      "backedge_relation": "volatile-nonzero-guard-to-loop-header",
      "backedge_successor_index": 1,
      "entry_edge_count": 1,
      "exit_edge_count": 2,
      "exit_successor_index": 0,
      "fail_closed_on_ambiguity": True,
      "function": function,
      "function_return_bits": 64,
      "guard_compare_instruction_ordinal": 11,
      "guard_compare_predicate": "eq-zero",
      "guard_load_bits": 64,
      "guard_load_instruction_ordinal": 2,
      "guard_load_ordering": "not-atomic",
      "guard_load_volatile": True,
      "header_instruction_ordinal": 2,
      "identity": (
          f"llvm-read-consistency-retry-loop:{function}:2:2:11:12:4:11"),
      "kfunc_btf_id": kfunc_btf_id,
      "kfunc_symbol": "bpf_ebpfos_kprog_terminal_effect",
      "koperation_call_count": 1,
      "loop_block_count": 4,
      "loop_instruction_count": 11,
      "loop_metadata": "absent",
      "loop_mustprogress": False,
      "native_continuation":
          "conditional-retry-plus-exact-native-backedge",
      "non_koperation_call_count": 0,
      "non_stack_store_count": 0,
      "payload": kfunc_btf_id,
      "payload_encoding": "terminal-kop-btf-id-v1",
      "relation_kind": "volatile-read-consistency-conditional-retry",
      "retry_effect": "pause-then-repeat-complete-snapshot",
      "stack_store_count": 1,
      "transform": "authentication-only-no-ir-rewrite",
      "volatile_load_count": 2,
  }


def quiescent_fixture(function: str = "cooperative_retry") -> dict:
  return {
      "backedge_instruction_ordinal": 30,
      "exhaustion_effect": "existing-source-exit-before-retry-effects",
      "exit_successor_index": 1,
      "fail_closed_on_ambiguity": True,
      "function": function,
      "header_instruction_ordinal": 4,
      "identity": (
          f"llvm-quiescent-retry-chunk:{function}:4:8:18:22:24:30:128"),
      "latch_state_store_count": 1,
      "loop_control_flow_branches": 32,
      "loop_metadata": "llvm.loop.mustprogress",
      "maximum_loop_retries": 128,
      "quiescent_exit_proof":
          "source-edge-avoids-retry-effect-region",
      "relation_kind": "quiescent-source-retry-loop",
      "retry_acquire_branch_instruction_ordinal": 24,
      "retry_acquire_call_instruction_ordinal": 22,
      "retry_acquire_failure_effect": "same-existing-source-exit",
      "retry_acquire_failure_successor_index": 1,
      "retry_acquire_result_contract": "direct-integer-call-zero-success",
      "retry_acquire_success_effect": "state-stores-and-backedge-only",
      "retry_acquire_successor_index": 0,
      "retry_condition": "source-condition-and-remaining-budget",
      "retry_effect_block_count": 3,
      "retry_effect_call_count": 2,
      "retry_effect_instruction_count": 5,
      "retry_effect_region":
          "retry-successor-to-latch-call-store-closure",
      "retry_gate_instruction_ordinal": 18,
      "retry_jump_sequence_budget": 4096,
      "retry_state_store_count": 3,
      "retry_successor_index": 0,
      "source_condition_call_instruction_ordinal": 8,
      "source_condition_contract": "direct-i1-call-single-branch-use",
      "source_state_effect": "retained-for-later-retry",
      "transform": "llvm-loop-carried-ssa-quiescent-exit",
  }


def scalar_pointer_offset_fixture(function: str = "offset_pointer") -> dict:
  return {
      "address_add_instruction_ordinal": 3,
      "fail_closed_on_ambiguity": True,
      "function": function,
      "identity": (
          f"llvm-loaded-scalar-pointer-offset:{function}:2:3:4:"
          "scalar_offsets->pointer_base"),
      "load_instruction_ordinal": 2,
      "load_ordering": "not-atomic",
      "load_use_count": 1,
      "load_volatile": False,
      "pointer_base_global": "pointer_base",
      "pointer_cast_instruction_ordinal": 4,
      "pointer_operand_index": 1,
      "projection_value": 0,
      "relation_kind": "loaded-scalar-pointer-offset",
      "scalar_bits": 64,
      "scalar_source_global": "scalar_offsets",
      "transform": "authentication-only-no-ir-rewrite",
  }


def koperation_induction_fixture(
    function: str = "walk_online_cpus") -> dict:
  digest = "ab" * 32
  descriptor = "sha256:" + digest
  callee = "__ebpfos_koperation_" + digest
  return {
      "backedge_instruction_ordinal": 13,
      "backedge_predicate": "unsigned-greater-than-bound-exits",
      "backedge_successor_index": 1,
      "bound_compare_instruction_ordinal": 12,
      "callee_function": callee,
      "callee_signature": "i64(i64)",
      "descriptor_identity": descriptor,
      "fail_closed_on_ambiguity": True,
      "function": function,
      "identity": (
          f"llvm-bounded-koperation-induction-loop:{function}:2:7->"
          f"{callee}:10:11:12:13:{descriptor}:0+1&4294967295<=3"),
      "inclusive_upper_bound": 3,
      "induction_incoming_count": 2,
      "induction_phi_instruction_ordinal": 2,
      "initial_value": 0,
      "loop_metadata": "llvm.loop.mustprogress",
      "progress_call_argument_relation":
          "ssa-depends-on-loop-induction",
      "progress_call_instruction_ordinal": 7,
      "progress_increment": 1,
      "progress_increment_instruction_ordinal": 10,
      "progress_normalization_instruction_ordinal": 11,
      "progress_normalization_mask": 0xffffffff,
      "relation_kind": "bounded-u32-koperation-induction-loop",
      "transform": "authentication-only-no-ir-rewrite",
  }


def constant_countdown_fixture(
    function: str = "constant_delay") -> dict:
  return {
      "backedge_instruction_ordinal": 6,
      "backedge_predicate": "decrement-equals-zero-exits",
      "backedge_successor_index": 1,
      "body_call_argument": 4295000,
      "body_call_argument_bits": 64,
      "body_call_function": "delay_once",
      "body_call_inline_instruction_budget": 32,
      "body_call_inlined": False,
      "body_call_instruction_ordinal": 4,
      "body_call_signature": "void(i64)",
      "body_call_source_instruction_count": 0,
      "caller_callee_call_count": 1,
      "countdown_decrement": 1,
      "countdown_decrement_instruction_ordinal": 3,
      "countdown_incoming_count": 2,
      "countdown_phi_instruction_ordinal": 2,
      "enclosing_backedge_instruction_ordinal": 0,
      "enclosing_backedge_kind": "none",
      "enclosing_backedge_successor_index": 0,
      "exit_compare_instruction_ordinal": 5,
      "enclosing_cycle": False,
      "enclosing_header_instruction_ordinal": 0,
      "enclosing_loop_block_count": 0,
      "enclosing_loop_entry_edge_count": 0,
      "enclosing_loop_exit_edge_count": 0,
      "enclosing_loop_metadata": "none",
      "enclosing_relation_identity": "none",
      "fail_closed_on_ambiguity": True,
      "function": function,
      "identity": (
          f"llvm-constant-countdown-call-loop:{function}:2:100-1:3:"
          "4->delay_once(4295000):5:6"),
      "initial_value": 100,
      "loop_instruction_count": 5,
      "loop_metadata": "llvm.loop.mustprogress",
      "relation_kind": "finite-constant-countdown-call-loop",
      "transform": "authentication-only-no-ir-rewrite",
  }


def bounded_byte_scan_fixture(function: str = "bounded_scan") -> dict:
  ordinals = (2, 3, 4, 5, 7, 8, 9, 10)
  return {
      "access_bytes": 1,
      "backedge_instruction_ordinal": ordinals[7],
      "backedge_successor_index": 1,
      "bound_compare_instruction_ordinal": ordinals[6],
      "bound_parameter_index": 1,
      "byte_load_instruction_ordinal": ordinals[2],
      "countdown_decrement": 1,
      "countdown_decrement_instruction_ordinal": ordinals[5],
      "countdown_phi_instruction_ordinal": ordinals[1],
      "fail_closed_on_ambiguity": True,
      "function": function,
      "identity": (
          f"llvm-bounded-byte-sentinel-scan:{function}:ptrarg=0:boundarg=1:"
          + ":".join(str(value) for value in ordinals)),
      "loop_metadata": "llvm.loop.mustprogress",
      "pointer_increment": 1,
      "pointer_increment_instruction_ordinal": ordinals[4],
      "pointer_parameter_index": 0,
      "pointer_phi_instruction_ordinal": ordinals[0],
      "relation_kind": "bounded-byte-sentinel-countdown-loop",
      "return_semantics": "pointer-distance-from-entry",
      "sentinel_compare_instruction_ordinal": ordinals[3],
      "sentinel_value": 0,
      "transform": "authentication-only-no-ir-rewrite",
  }


def bounded_koperation_word_scan_fixture(
    function: str = "bounded_word_scan") -> dict:
  descriptor = "sha256:" + "94" * 32
  ordinals = tuple(range(2, 12))
  return {
      "access_bytes": 8,
      "backedge_instruction_ordinal": ordinals[9],
      "backedge_successor_index": 0,
      "bound_compare_instruction_ordinal": ordinals[6],
      "bound_parameter_index": 1,
      "countdown_decrement": 8,
      "countdown_decrement_instruction_ordinal": ordinals[4],
      "countdown_phi_instruction_ordinal": ordinals[1],
      "fail_closed_on_ambiguity": True,
      "function": function,
      "identity": (
          f"llvm-bounded-koperation-word-scan:{function}:boundarg=1:"
          f"descriptor={descriptor}:" +
          ":".join(str(value) for value in ordinals)),
      "koperation_descriptor_identity": descriptor,
      "koperation_call_instruction_ordinal": ordinals[7],
      "offset_increment": 8,
      "offset_increment_instruction_ordinal": ordinals[5],
      "offset_phi_instruction_ordinal": ordinals[2],
      "progress_load_instruction_ordinal": ordinals[8],
      "relation_kind": "bounded-koperation-word-sentinel-scan",
      "sentinel_compare_instruction_ordinal": ordinals[3],
      "sentinel_value": 0,
      "transform": "authentication-only-no-ir-rewrite",
      "word_phi_instruction_ordinal": ordinals[0],
  }


def masked_pointer_index_fixture(
    function: str = "masked_ring_lookup") -> dict:
  return {
      "base_pointer_field_offset_bytes": 8,
      "base_pointer_load_instruction_ordinal": 8,
      "count_bits": 32,
      "count_field_offset_bytes": 0,
      "count_load_instruction_ordinal": 3,
      "element_bytes": 24,
      "fail_closed_on_ambiguity": True,
      "function": function,
      "gep_instruction_ordinal": 10,
      "identity": (
          f"llvm-masked-pointer-index:{function}:arg0:3@0:8@8:5:6:9:10:24"),
      "mask_expression":
          "dynamic-index-and-not-all-ones-shift-count",
      "mask_invert_instruction_ordinal": 6,
      "mask_shift_instruction_ordinal": 5,
      "masked_index_instruction_ordinal": 9,
      "relation_kind": "same-object-power-of-two-masked-pointer-index",
      "root_parameter_index": 0,
      "transform": "authentication-only-no-ir-rewrite",
  }


class PointerProvenanceTest(unittest.TestCase):
  def test_typed_aggregate_relations_may_be_empty(self):
    self.assertEqual(
        successor_image.validate_typed_aggregate_copies([], []), [])
    self.assertEqual(
        successor_image.validate_typed_aggregate_call_outputs([]), [])

  def test_typed_aggregate_copy_schema_binds_every_pointer_field(self):
    exact = [{
        "caller_function": "copy_pair",
        "call_instruction_ordinal": 7,
        "callee_function": "__ebpfos_component_llvm_memcpy_p0_p0_i64",
        "copy_length": 24,
        "destination_alignment": 8,
        "destination_dereferenceable_bytes": 24,
        "source_alignment": 8,
        "source_dereferenceable_bytes": 24,
    }]
    relation = {
        "aggregate_type": (
            "llvm-abi-aggregate-v1:size=24;pointers=0:8:0,16:8:0"),
        "call_instruction_ordinal": 7,
        "callee_function": "__ebpfos_component_llvm_memcpy_p0_p0_i64",
        "caller_function": "copy_pair",
        "copy_length": 24,
        "destination_alignment": 8,
        "destination_dereferenceable_bytes": 24,
        "fail_closed_on_ambiguity": True,
        "identity": (
            "llvm-typed-aggregate-copy:copy_pair:7->"
            "__ebpfos_component_llvm_memcpy_p0_p0_i64:24"),
        "output_parameter_index": -1,
        "pointer_fields": [
            {"address_space": 0, "offset": 0, "width": 8},
            {"address_space": 0, "offset": 16, "width": 8},
        ],
        "relation_kind": "typed-aggregate-pointer-copy",
        "source_alignment": 8,
        "source_dereferenceable_bytes": 24,
        "transform": "authentication-only-no-ir-rewrite",
        "write_effect": "exact-source-pointer-field-copy",
    }
    self.assertEqual(
        successor_image.validate_typed_aggregate_copies([relation], exact),
        [relation])
    for fields in (
        relation["pointer_fields"][:1],
        list(reversed(relation["pointer_fields"])),
        relation["pointer_fields"] + [relation["pointer_fields"][0]],
        [{"address_space": 0, "offset": 24, "width": 8}],
    ):
      rejected = dict(relation, pointer_fields=fields)
      with self.assertRaises(successor_image.ImageError):
        successor_image.validate_typed_aggregate_copies([rejected], exact)

  def test_typed_aggregate_call_output_binds_callee_copy(self):
    relation = {
        "aggregate_type": (
            "llvm-abi-aggregate-v1:size=16;pointers=0:8:0,8:8:0"),
        "call_instruction_ordinal": 11,
        "callee_function": "fill_pair",
        "caller_function": "consume_pair",
        "copy_length": 16,
        "fail_closed_on_ambiguity": True,
        "identity": (
            "llvm-typed-aggregate-call-output:consume_pair:11->"
            "fill_pair:2:7"),
        "output_parameter_index": 2,
        "pointer_fields": [
            {"address_space": 0, "offset": 0, "width": 8},
            {"address_space": 0, "offset": 8, "width": 8},
        ],
        "relation_kind": "typed-aggregate-call-output",
        "source_copy_instruction_ordinal": 7,
        "transform": "authentication-only-no-ir-rewrite",
        "write_effect": "callee-source-exact-pointer-field-copy",
    }
    self.assertEqual(
        successor_image.validate_typed_aggregate_call_outputs([relation]),
        [relation])
    for field, value in (
        ("output_parameter_index", -1),
        ("source_copy_instruction_ordinal", 0),
        ("aggregate_type", "llvm-abi-aggregate-v1:size=16;pointers=0:8:0"),
        ("write_effect", "invented-output"),
    ):
      rejected = dict(relation, **{field: value})
      with self.assertRaises(successor_image.ImageError):
        successor_image.validate_typed_aggregate_call_outputs([rejected])

  def test_arena_member_cast_reuses_source_failure_effect(self):
    source = PASS.read_text()
    member_discovery = source[
        source.index("std::vector<ArenaMemberPointer> discover_arena_member_pointers"):
        source.index("std::string arena_member_pointer_identity")]
    self.assertIn("if (!failure_block || !failure_effect)", member_discovery)
    self.assertNotIn("LLVMBuildRet", member_discovery)
    self.assertNotIn("-14", member_discovery)
    self.assertNotIn("bounded-i32-efault-return", source)

  def test_pointer_load_lowering_preserves_alignment_and_volatility(self):
    source = '''target triple = "bpf"
@slot = external global ptr
define ptr @aligned() {
  %p = load volatile ptr, ptr @slot, align 8
  ret ptr %p
}
define ptr @unaligned() {
  %p = load volatile ptr, ptr @slot, align 1
  ret ptr %p
}
define ptr @implicit() {
  %p = load ptr, ptr @slot
  ret ptr %p
}
'''
    lowered, records = successor_image.lower_direct_runtime_pointer_loads(source)
    self.assertEqual({(r["volatile"], r["alignment"]) for r in records},
                     {(True, 8), (True, 1), (False, None)})
    self.assertIn("load volatile ptr, ptr %slot, align 8", lowered)
    self.assertIn("load volatile ptr, ptr %slot, align 1", lowered)
    self.assertIn("load ptr, ptr %slot\n", lowered)
    with tempfile.TemporaryDirectory() as directory:
      ir, obj = Path(directory) / "loads.ll", Path(directory) / "loads.o"
      ir.write_text(lowered)
      subprocess.run(["clang", "-target", "bpf", "-O2", "-Xclang",
                      "-disable-llvm-passes", "-c", str(ir), "-o", str(obj)],
                     check=True, capture_output=True)
      parsed = successor_image.elf_audit.parse_elf(obj)
    for record in records:
      symbol = next(s for s in parsed["symbols"] if s["name"] == record["symbol"])
      section = parsed["sections"][symbol["section_index"]]
      start = section["offset"] + symbol["value"]
      body = parsed["data"][start:start + symbol["size"]]
      loads = [body[i] for i in range(0, len(body), 8) if body[i] & 7 == 1]
      self.assertEqual(loads, [0x71] * 8 if record["alignment"] == 1 else [0x79])

  def test_llvm_adapter_imports_link_private_definitions(self):
    primary = '''target triple = "bpf"
@"boot.state" = internal global i64 7
@other = private global i64 9
define internal i64 @"read.value"(ptr %p) {
  %value = load i64, ptr %p
  ret i64 %value
}
define internal i64 @unrelated() {
  ret i64 13
}
'''
    adapter = '''target triple = "bpf"
@"boot.state" = external global i64
declare i64 @"read.value"(ptr)
define i64 @launch() {
  %result = call i64 @"read.value"(ptr @"boot.state")
  ret i64 %result
}
'''
    exposed = successor_image.expose_llvm_imports(primary, adapter)
    self.assertIn('@"boot.state" = hidden global i64 7', exposed)
    self.assertIn('define hidden i64 @"read.value"', exposed)
    self.assertIn('@other = private global i64 9', exposed)
    self.assertIn('define internal i64 @unrelated()', exposed)
    self.assertIn('%value = load i64, ptr %p', exposed)
    with tempfile.TemporaryDirectory() as directory:
      directory = Path(directory)
      first, second = directory / "primary.ll", directory / "adapter.ll"
      first.write_text(exposed)
      second.write_text(adapter)
      linked, obj = directory / "linked.ll", directory / "linked.o"
      subprocess.run(["/usr/bin/llvm-link-18", "-S", str(first), str(second),
                      "-o", str(linked)], check=True, capture_output=True)
      subprocess.run(["/usr/bin/opt-18", "--passes=verify", "-disable-output",
                      str(linked)], check=True, capture_output=True)
      subprocess.run(["/usr/bin/clang", "-target", "bpf", "-O2", "-c",
                      str(linked), "-o", str(obj)], check=True,
                     capture_output=True)
      self.assertGreater(obj.stat().st_size, 0)
      self.assertNotRegex(linked.read_text(), r"declare.*@read.value")

  def test_runtime_pointer_loader_preserves_actual_read(self):
    for relocated in (False, True):
      for volatile in (False, True):
        with self.subTest(relocated=relocated, volatile=volatile):
          load = struct.pack("<BBhi", request.BPF_LDX_DW, 0x10, 0, 0)
          exit_insn = struct.pack("<BBhi", request.BPF_EXIT, 0, 0, 0)
          code = (struct.pack("<BBhi", request.BPF_CALL, 0x10, 0,
                              -1 if relocated else 1) + exit_insn +
                  load + exit_insn)
          symbols = [dict(id="sha256:" + digest * 64, name=name,
                          arena="successor-code", arena_offset=offset,
                          bytes=16, symbol_type=2, bind=1,
                          donor_resource=False)
                     for digest, name, offset in (("1", "entry", 0),
                                                  ("2", "loader", 16))]
          relocation = dict(id="sha256:" + "3" * 64,
                            relocation="R_BPF_64_32",
                            target_arena="successor-code",
                            target_arena_offset=0, provider_id=symbols[1]["id"])
          provenance = {key: [] for key in (
              "bounded_byte_scan_loops", "bounded_scalar_address_offsets",
              "constant_countdown_loops",
              "koperation_induction_loops", "masked_pointer_indices",
              "pointer_traversal_loops", "quiescent_retry_chunks",
              "read_consistency_retry_loops", "read_only_pointer_returns",
              "records", "scalar_pointer_offsets", "terminal_effect_calls",
              "terminal_sink_loops", "typed_aggregate_copies",
              "typed_aggregate_call_outputs")}
          provenance.update(llvm_sha256="sha256:" + "4" * 64,
                            sidecar_sha256="sha256:" + "5" * 64)
          args = dict(code=code, symbols=symbols,
                      relocations=[relocation] if relocated else [],
                      portals=[], provider_semantics={},
                      pointer_load_providers={symbols[1]["id"]: dict(
                          provider_id=symbols[1]["id"], volatile=volatile)},
                      sections=[], linker_instances=[], runtime_symbols=[],
                      applied_relocations=[], runtime_layout=[],
                      runtime_image=bytes(8), runtime_virtual_base=0x100000,
                      runtime_arena_bytes=4096, pointer_symbol_ids=set(),
                      pointer_function_names={"loader"}, llvm_return_profiles={},
                      ptrtoint_function_names=set(), pointer_integer_relations=[],
                      pointer_provenance=provenance,
                      llvm_call_map={}, nonnull_select_pointer_calls=[],
                      cpu=0, percpu_delta=0, root="entry")
          program, metadata = request.pack_program(**args)
          start = next(item["body_instruction"] * 8 for item in
                       metadata["component_layout"] if
                       item["component_identity"] == symbols[0]["id"])
          opcode, registers, offset, displacement = struct.unpack_from(
              "<BBhi", program, start)
          self.assertEqual((opcode, registers, offset),
                           (request.BPF_CALL, 0x10, 0))
          target = start + 8 + displacement * 8
          loader_start = next(item["body_instruction"] * 8 for item in
                              metadata["component_layout"] if
                              item["component_identity"] == symbols[1]["id"])
          # A real callee may have an entry prologue.  Check both the target
          # identity and the unmodified memory-read body.
          loader_entry = next(item["entry_instruction"] * 8 for item in
                              metadata["component_layout"] if
                              item["component_identity"] == symbols[1]["id"])
          self.assertEqual(target, loader_entry)
          self.assertEqual(program[loader_start:loader_start + 16],
                           load + exit_insn)

  def test_packer_preserves_loaded_pointer_instead_of_container(self):
    canonical = b"".join((
        struct.pack("<BBhi", request.BPF_LDX_DW, 0x11, 16, 0),
        struct.pack("<BBhi", request.BPF_LDX_DW, 0x10, 0, 0),
        struct.pack("<BBhi", request.BPF_EXIT, 0, 0, 0)))
    symbol = dict(id="sha256:" + "12" * 32, name="load_pointee",
                  arena="successor-code", arena_offset=0,
                  bytes=len(canonical), symbol_type=2, bind=1,
                  donor_resource=False)
    provenance = {key: [] for key in (
        "bounded_byte_scan_loops", "bounded_scalar_address_offsets",
        "constant_countdown_loops",
        "koperation_induction_loops", "masked_pointer_indices",
        "pointer_traversal_loops", "quiescent_retry_chunks",
        "read_consistency_retry_loops", "read_only_pointer_returns",
        "records", "scalar_pointer_offsets", "terminal_effect_calls",
        "terminal_sink_loops", "typed_aggregate_copies",
        "typed_aggregate_call_outputs")}
    provenance.update(llvm_sha256="sha256:" + "56" * 32,
                      sidecar_sha256="sha256:" + "34" * 32)
    program, metadata = request.pack_program(
        canonical, [symbol], [], [], {}, {}, [], [], [], [], [], b"\0",
        0xffffffff90000000, 4096, set(), set(), {}, set(), [], [], [],
        provenance, 0, 0, "load_pointee")
    start = metadata["component_layout"][0]["body_instruction"] * 8
    self.assertEqual(program[start:start + len(canonical)], canonical)
    self.assertEqual(metadata["verifier_pointer_load_relocations"], [])
    self.assertEqual(metadata["verifier_pointer_traversal_projections"], [])

  def test_frame_budget_preserves_entry_calls_before_deep_overflow(self):
    symbols, relocations, code = [], [], bytearray()
    for index in range(10):
      identity = "sha256:" + f"{index + 1:064x}"
      symbols.append(dict(id=identity, name=f"f{index}", arena="successor-code",
                          arena_offset=len(code), bytes=16, symbol_type=2,
                          bind=1, donor_resource=False))
      if index < 9:
        relocations.append(dict(
            id="sha256:" + f"{index + 100:064x}",
            relocation="R_BPF_64_32", target_arena="successor-code",
            target_arena_offset=len(code),
            provider_id="sha256:" + f"{index + 2:064x}"))
        code.extend(struct.pack("<BBhi", request.BPF_CALL, 16, 0, -1))
      else:
        code.extend(struct.pack("<BBhi", request.BPF_MOV64_IMM, 0, 0, 0))
      code.extend(struct.pack("<BBhi", request.BPF_EXIT, 0, 0, 0))
    provenance = {key: [] for key in (
        "bounded_byte_scan_loops", "bounded_scalar_address_offsets",
        "constant_countdown_loops",
        "koperation_induction_loops", "masked_pointer_indices",
        "pointer_traversal_loops", "quiescent_retry_chunks",
        "read_consistency_retry_loops", "read_only_pointer_returns",
        "records", "scalar_pointer_offsets", "terminal_effect_calls",
        "terminal_sink_loops", "typed_aggregate_copies",
        "typed_aggregate_call_outputs")}
    provenance.update(llvm_sha256="sha256:" + "56" * 32,
                      sidecar_sha256="sha256:" + "34" * 32)
    program, metadata = request.pack_program(
        bytes(code), symbols, relocations, [], {}, {}, [], [], [], [], [], b"\0",
        0xffffffff90000000, 4096, set(), set(), {}, set(), [], [], [],
        provenance, 0, 0, "f0")
    layout = {value["component_identity"]: value
              for value in metadata["component_layout"]}
    for caller, callee in zip(symbols[:3], symbols[1:4]):
      place = layout[caller["id"]]["body_instruction"]
      opcode, registers, _, immediate = struct.unpack_from("<BBhi", program,
                                                          place * 8)
      self.assertEqual((opcode, registers >> 4), (request.BPF_CALL, 1))
      self.assertEqual(place + 1 + immediate,
                       layout[callee["id"]]["entry_instruction"])
    self.assertLessEqual(metadata["upstream_call_frames_max"], 8)

  def test_section_call_relocation_uses_exact_compiler_target(self) -> None:
    # A local callee in another section uses STT_SECTION and an implicit
    # (callee_offset / 8 - 1) addend.  The old decoder selected preceding.
    with tempfile.TemporaryDirectory() as directory:
      source = Path(directory) / "calls.ll"
      obj = source.with_suffix(".o")
      source.write_text('''target triple = "bpf"
define i64 @preceding(i64 %x) { ret i64 42 }
define internal i64 @callee(i64 %x) noinline {
  %y = add i64 %x, 7
  ret i64 %y
}
define i64 @entry(i64 %x) section ".entry" {
  %y = call i64 @callee(i64 %x)
  ret i64 %y
}
''', encoding="utf-8")
      subprocess.run(["clang", "-target", "bpf", "-O0", "-c", str(source),
                      "-o", str(obj)], check=True, capture_output=True)
      parsed = successor_image.elf_audit.parse_elf(obj)
    code = bytearray()
    bases = {}
    for section in parsed["sections"]:
      if section["flags"] & 4:
        bases[section["index"]] = len(code)
        code.extend(parsed["data"][section["offset"]:
                                   section["offset"] + section["size"]])
    symbols = [{
        "id": "sha256:" + f'{symbol["index"]:064x}',
        "name": symbol["name"], "arena": "successor-code",
        "arena_offset": bases[symbol["section_index"]] + symbol["value"],
        "section_id": str(symbol["section_index"]),
        "bytes": symbol["size"], "symbol_type": symbol["type"],
        "bind": symbol["bind"], "donor_resource": False,
    } for symbol in parsed["symbols"]
        if symbol["section_index"] in bases]
    relocations = [{
        "id": "sha256:" + "ab" * 32,
        "relocation": "R_BPF_64_32", "target_arena": "successor-code",
        "target_arena_offset": bases[relocation["target_index"]] +
                               relocation["offset"],
        "provider_id": "sha256:" + f'{relocation["symbol_index"]:064x}',
    } for relocation in parsed["relocations"] if relocation["type"] == 10]
    self.assertEqual(len(relocations), 1)
    provenance = {key: [] for key in (
        "bounded_byte_scan_loops", "bounded_scalar_address_offsets",
        "constant_countdown_loops",
        "koperation_induction_loops", "masked_pointer_indices",
        "pointer_traversal_loops", "quiescent_retry_chunks",
        "read_consistency_retry_loops", "read_only_pointer_returns",
        "records", "scalar_pointer_offsets", "terminal_effect_calls",
        "terminal_sink_loops", "typed_aggregate_copies",
        "typed_aggregate_call_outputs")}
    provenance.update(llvm_sha256="sha256:" + "56" * 32,
                      sidecar_sha256="sha256:" + "34" * 32)

    def pack(body):
      return request.pack_program(
          body, symbols, relocations, [], {}, {}, [], [], [], [], [], b"\0",
          0xffffffff90000000, 4096, set(), set(), {}, set(), [], [], [],
          provenance, 0, 0, "entry")

    program, metadata = pack(bytes(code))
    identities = {symbol["name"]: symbol["id"] for symbol in symbols}
    layout = {item["component_identity"]: item
              for item in metadata["component_layout"]}
    self.assertEqual(set(layout), {identities["entry"], identities["callee"]})
    call = layout[identities["entry"]]["body_instruction"]
    opcode, registers, _, immediate = struct.unpack_from("<BBhi", program,
                                                        call * 8)
    self.assertEqual((opcode, registers >> 4),
                     (request.BPF_CALL, request.BPF_PSEUDO_CALL))
    self.assertEqual(call + 1 + immediate,
                     layout[identities["callee"]]["body_instruction"])
    # An interior address must fail, even when it lies in a known function.
    place = relocations[0]["target_arena_offset"]
    original = struct.unpack_from("<i", code, place + 4)[0]
    struct.pack_into("<i", code, place + 4, original + 1)
    with self.assertRaisesRegex(request.RequestError, "exact function entry"):
      pack(bytes(code))

  def test_request_abi_carries_canonical_kfunc_closure(self) -> None:
    self.assertEqual(request.FORMAT_VERSION, 8)
    self.assertEqual(request.MAX_KFUNC_RELOCATIONS, 512)
    self.assertEqual(request.MAX_TERMINAL_KOP_PAIRS, 32)
    self.assertEqual(request.HEADER.size, 4392)
    self.assertEqual(request.VERIFIER_POINTER_RESULT_CALL_FRAMES, 1)
    self.assertEqual(request.VERIFIER_BOUNDED_SCALAR_CALL_FRAMES, 1)
    self.assertEqual(request.MAX_COMPONENT_CALL_DEPTH, 6)
    terminal_btf_id = 4_000_000_000
    packed = request.HEADER.pack(
        request.MAGIC, request.FORMAT_VERSION, request.HEADER.size, 9, 1,
        request.HEADER.size, *([4096] + [0] * 7),
        1, 17, 19, 0, *([3] + [0] * 511),
        1, terminal_btf_id, terminal_btf_id, *([7] + [0] * 31),
    1, 23, 4096, 8, 0, 0, 0, *([0] * 512), 0)
    fields = request.HEADER.unpack(packed)
    self.assertEqual(fields[530:533],
                     (1, terminal_btf_id, terminal_btf_id))
    self.assertEqual(fields[533], 7)
    self.assertEqual(fields[565:569], (1, 23, 4096, 8))
    self.assertEqual(fields[569:572], (0, 0, 0))
    self.assertEqual(fields[572:1084], (0,) * 512)
    self.assertEqual(fields[1084], 0)
    zero_terminal = request.HEADER.pack(
        request.MAGIC, request.FORMAT_VERSION, request.HEADER.size, 2, 1,
        request.HEADER.size, *([4096] + [0] * 7),
        1, 17, 19, 0, *([0] * 512),
    0, 0, 0, *([0] * 32), 0, 0, 0, 0, 0, 0, 0, *([0] * 512), 0)
    zero_fields = request.HEADER.unpack(zero_terminal)
    self.assertEqual(zero_fields[530:533], (0, 0, 0))
    self.assertEqual(zero_fields[533:], (0,) * 552)

  def test_c_compiler_hashes_original_request_before_relocations(self) -> None:
    kernel = next((candidate for candidate in (
        ROOT / "kernel",
        ROOT.parent / "kernel-authoritative-worktree",
    ) if (candidate / "include/uapi/linux/bpf.h").is_file()), None)
    self.assertIsNotNone(kernel, "pinned Linux UAPI checkout is unavailable")

    terminal_btf_id = 4_000_000_000
    program = bytearray(b"".join((
        struct.pack("<BBhi", request.BPF_CALL,
                    request.BPF_PSEUDO_CALL << 4, 0, -1),
        struct.pack("<BBhi", request.BPF_JA, 0, -2, 0),
        bytes(8),
    )))
    request.bind_terminal_effect_koperation_pair(
        program, 0, 0, 24, terminal_btf_id, terminal_btf_id)
    program.extend(b"".join((
        struct.pack("<BBhi", request.BPF_CALL,
                    request.BPF_PSEUDO_CALL << 4, 0, -1),
        struct.pack("<BBhi", request.BPF_LDDW,
                    1 | request.BPF_PSEUDO_MAP_VALUE << 4, 0, 1),
        struct.pack("<BBhi", 0, 0, 0, 0),
        struct.pack("<BBhi", request.BPF_EXIT, 0, 0, 0),
    )))
    header = request.HEADER.pack(
        request.MAGIC, request.FORMAT_VERSION, request.HEADER.size,
        len(program) // 8, 1, request.HEADER.size,
        *([8] + [0] * 7),
        1, 17, 19, 0, *([3] + [0] * 511),
        1, terminal_btf_id, terminal_btf_id, *([1] + [0] * 31),
    0, 0, 0, 0, 0, 0, 0, *([0] * 512), 0)
    original_request = header + bytes(program)
    zero_terminal_program = b"".join((
        struct.pack("<BBhi", request.BPF_CALL,
                    request.BPF_PSEUDO_CALL << 4, 0, -1),
        struct.pack("<BBhi", request.BPF_LDDW,
                    1 | request.BPF_PSEUDO_MAP_VALUE << 4, 0, 1),
        struct.pack("<BBhi", 0, 0, 0, 0),
        struct.pack("<BBhi", request.BPF_EXIT, 0, 0, 0),
    ))
    zero_terminal_header = request.HEADER.pack(
        request.MAGIC, request.FORMAT_VERSION, request.HEADER.size,
        len(zero_terminal_program) // 8, 1, request.HEADER.size,
        *([8] + [0] * 7),
        1, 17, 19, 0, *([0] * 512),
    0, 0, 0, *([0] * 32), 0, 0, 0, 0, 0, 0, 0, *([0] * 512), 0)
    zero_terminal_request = zero_terminal_header + zero_terminal_program
    unlisted_terminal_header = request.HEADER.pack(
        request.MAGIC, request.FORMAT_VERSION, request.HEADER.size,
        len(program) // 8, 1, request.HEADER.size,
        *([8] + [0] * 7),
        1, 17, 19, 0, *([3] + [0] * 511),
    0, 0, 0, *([0] * 32), 0, 0, 0, 0, 0, 0, 0, *([0] * 512), 0)
    unlisted_terminal_request = unlisted_terminal_header + bytes(program)
    unlisted_call_program = bytearray(program)
    unlisted_call_program[:8] = struct.pack(
        "<BBhi", request.BPF_MOV64_IMM, 0, 0, 0)
    unlisted_call_request = (
        unlisted_terminal_header + bytes(unlisted_call_program))
    malformed_zero_identity_header = request.HEADER.pack(
        request.MAGIC, request.FORMAT_VERSION, request.HEADER.size,
        len(zero_terminal_program) // 8, 1, request.HEADER.size,
        *([8] + [0] * 7),
        1, 17, 19, 0, *([0] * 512),
        0, terminal_btf_id, terminal_btf_id, *([0] * 32),
    0, 0, 0, 0, 0, 0, 0, *([0] * 512), 0)
    malformed_zero_identity_request = (
        malformed_zero_identity_header + zero_terminal_program)

    mock_source = r"""
#include <errno.h>
#include <linux/bpf.h>
#include <stdarg.h>
#include <stddef.h>
#include <stdint.h>
#include <string.h>
#include <sys/mman.h>
#include <sys/syscall.h>
#include <sys/types.h>

static int saw_relocations;

static long reject_mock_call(void)
{
	errno = EINVAL;
	return -1;
}

void *
__real_mmap(void *address, size_t length, int prot, int flags,
	    int fd, off_t offset);

void *
__wrap_mmap(void *address, size_t length, int prot, int flags,
	     int fd, off_t offset)
{
	if (flags & MAP_FIXED)
		return address;
	return __real_mmap(address, length, prot, flags, fd, offset);
}

long __wrap_syscall(long number, ...)
{
	static const unsigned char xlated_bytes[8] = {
		0x95, 0, 0, 0, 0, 0, 0, 0,
	};
	static const unsigned char jited_bytes[8] = {
		0x48, 0x31, 0xc0, 0xc3, 0, 0, 0, 0,
	};
	union bpf_attr *attr;
	struct bpf_prog_info *info;
	const struct bpf_insn *instructions;
	size_t attr_bytes;
	va_list arguments;
	int command;

	if (number != __NR_bpf)
		return reject_mock_call();
	va_start(arguments, number);
	command = va_arg(arguments, int);
	attr = va_arg(arguments, union bpf_attr *);
	attr_bytes = va_arg(arguments, size_t);
	va_end(arguments);
	if (attr_bytes != sizeof(*attr))
		return reject_mock_call();

	switch (command) {
	case BPF_MAP_CREATE:
		if (attr->map_type == BPF_MAP_TYPE_ARENA) {
			if (attr->max_entries != 1 ||
			    attr->map_flags != BPF_F_MMAPABLE ||
			    attr->map_extra !=
				((uint64_t)1 << 44) + ((uint64_t)1 << 25))
				return reject_mock_call();
			return 401;
		}
		if (attr->map_type != BPF_MAP_TYPE_ARRAY ||
		    attr->key_size != sizeof(uint32_t) ||
		    attr->value_size != 8 || attr->max_entries != 1)
			return reject_mock_call();
		return 401;
	case BPF_PROG_LOAD:
		if (attr->prog_type != BPF_PROG_TYPE_SYSCALL ||
		    !(attr->prog_flags & BPF_F_SLEEPABLE))
			return reject_mock_call();
		instructions = (const void *)(uintptr_t)attr->insns;
		if (attr->insn_cnt == 7) {
			if (instructions[1].code != (BPF_JMP | BPF_CALL) ||
			    instructions[1].src_reg != BPF_PSEUDO_KOP_CALL ||
			    (uint32_t)instructions[1].imm !=
				UINT32_C(4000000000) ||
			    instructions[2].code != (BPF_JMP | BPF_JA) ||
			    instructions[2].off != -3 ||
			    instructions[3].code != (BPF_JMP | BPF_CALL) ||
			    instructions[3].src_reg != BPF_PSEUDO_KFUNC_CALL ||
			    instructions[3].imm != 17 ||
			    instructions[4].code != (BPF_LD | BPF_DW | BPF_IMM) ||
			    instructions[4].src_reg != BPF_PSEUDO_MAP_VALUE ||
			    instructions[4].imm != 401)
				return reject_mock_call();
		} else if (attr->insn_cnt == 4) {
			if (instructions[0].code != (BPF_JMP | BPF_CALL) ||
			    instructions[0].src_reg != BPF_PSEUDO_KFUNC_CALL ||
			    instructions[0].imm != 17 ||
			    instructions[1].code != (BPF_LD | BPF_DW | BPF_IMM) ||
			    instructions[1].src_reg != BPF_PSEUDO_MAP_VALUE ||
			    instructions[1].imm != 401)
				return reject_mock_call();
		} else {
			return reject_mock_call();
		}
		saw_relocations = 1;
		return 402;
	case BPF_OBJ_GET_INFO_BY_FD:
		if (!saw_relocations || attr->info.bpf_fd != 402 ||
		    attr->info.info_len != sizeof(struct bpf_prog_info))
			return reject_mock_call();
		info = (void *)(uintptr_t)attr->info.info;
		if (!info->xlated_prog_insns && !info->jited_prog_insns) {
			info->id = 73;
			info->xlated_prog_len = sizeof(xlated_bytes);
			info->jited_prog_len = sizeof(jited_bytes);
			info->nr_jited_ksyms = 1;
			info->nr_jited_func_lens = 1;
			info->nr_map_ids = 1;
			info->nr_prog_tags = 1;
			memcpy(info->tag, "REQHASH1", sizeof(info->tag));
			return 0;
		}
		if (!info->xlated_prog_insns || !info->jited_prog_insns ||
		    !info->jited_ksyms || !info->jited_func_lens ||
		    info->nr_jited_ksyms != 1 || info->nr_jited_func_lens != 1 ||
		    info->nr_map_ids || info->nr_prog_tags ||
		    info->xlated_prog_len != sizeof(xlated_bytes) ||
		    info->jited_prog_len != sizeof(jited_bytes))
			return reject_mock_call();
		memcpy((void *)(uintptr_t)info->xlated_prog_insns,
		       xlated_bytes, sizeof(xlated_bytes));
		memcpy((void *)(uintptr_t)info->jited_prog_insns,
		       jited_bytes, sizeof(jited_bytes));
		*(uint64_t *)(uintptr_t)info->jited_ksyms = 0x1000;
		*(uint32_t *)(uintptr_t)info->jited_func_lens = sizeof(jited_bytes);
		info->id = 73;
		return 0;
	default:
		return reject_mock_call();
	}
}
"""

    with tempfile.TemporaryDirectory() as directory:
      temporary = Path(directory)
      mock = temporary / "bpf-syscall-mock.c"
      compiler = temporary / "ebpfos-upstream-jit-compiler"
      request_path = temporary / "request.bin"
      artifact_path = temporary / "artifact.bin"
      mock.write_text(mock_source, encoding="utf-8")
      request_path.write_bytes(original_request)
      source_identity = "11" * 32
      build = subprocess.run([
          "cc", "-Wall", "-Wextra", "-Werror", "-D__EXPORTED_HEADERS__",
          "-I", str(ROOT / "cmd"),
          "-I", str(kernel / "include/uapi"),
          ("-DEBPFOS_LINUX_VERIFIER_SOURCE_SHA256=\"" +
           source_identity + "\""),
          ("-DEBPFOS_LINUX_X86_JIT_SOURCE_SHA256=\"" +
           source_identity + "\""),
          str(ROOT / "cmd/ebpfos-upstream-jit-compiler.c"),
          str(ROOT / "cmd/ebpfos-sha256.c"), str(mock),
          "-Wl,--wrap=syscall", "-Wl,--wrap=mmap", "-o", str(compiler),
      ], text=True, capture_output=True)
      self.assertEqual(build.returncode, 0, build.stderr)
      execution = subprocess.run(
          [str(compiler), str(request_path), str(artifact_path)],
          text=True, capture_output=True)
      self.assertEqual(execution.returncode, 0, execution.stderr)
      self.assertIn("EBPFOS_UPSTREAM_JIT_COMPILER_PASS", execution.stdout)
      self.assertIn("terminal_kop_pairs=1", execution.stdout)
      self.assertEqual(request_path.read_bytes(), original_request)

      artifact = artifact_path.read_bytes()
      self.assertEqual(artifact[:8], b"EBPFJIT4")
      artifact_header_bytes = struct.unpack_from("<I", artifact, 12)[0]
      self.assertEqual(struct.unpack_from("<Q", artifact, 32)[0],
                       len(original_request))
      self.assertEqual(struct.unpack_from("<Q", artifact, 40)[0], 8)
      self.assertEqual(struct.unpack_from("<Q", artifact, 48)[0], 8)
      self.assertEqual(len(artifact), artifact_header_bytes + 24 + 16)
      import upstream_jit_artifact
      frozen = upstream_jit_artifact.read_artifact(
          artifact, original_request,
          artifact_sha256=hashlib.sha256(artifact).hexdigest(),
          verifier_source_sha256=source_identity,
          jit_source_sha256=source_identity)
      self.assertEqual(frozen.functions[0].address, 0x1000)
      self.assertEqual(len(frozen.functions[0].code), 8)
      self.assertEqual(
          artifact[104:136], hashlib.sha256(original_request).digest())

      zero_request_path = temporary / "zero-terminal-request.bin"
      zero_artifact_path = temporary / "zero-terminal-artifact.bin"
      zero_request_path.write_bytes(zero_terminal_request)
      zero_execution = subprocess.run(
          [str(compiler), str(zero_request_path), str(zero_artifact_path)],
          text=True, capture_output=True)
      self.assertEqual(zero_execution.returncode, 0, zero_execution.stderr)
      self.assertIn("terminal_kop_pairs=0", zero_execution.stdout)
      zero_artifact = zero_artifact_path.read_bytes()
      self.assertEqual(
          zero_artifact[104:136],
          hashlib.sha256(zero_terminal_request).digest())

      unlisted_request_path = temporary / "unlisted-terminal-request.bin"
      unlisted_artifact_path = temporary / "unlisted-terminal-artifact.bin"
      unlisted_request_path.write_bytes(unlisted_terminal_request)
      unlisted_execution = subprocess.run(
          [str(compiler), str(unlisted_request_path),
           str(unlisted_artifact_path)], text=True, capture_output=True)
      self.assertNotEqual(unlisted_execution.returncode, 0)
      self.assertIn("phase=terminal-kop-unlisted", unlisted_execution.stderr)
      self.assertFalse(unlisted_artifact_path.exists())
      unlisted_call_path = temporary / "unlisted-terminal-call-request.bin"
      unlisted_call_artifact = temporary / "unlisted-terminal-call.bin"
      unlisted_call_path.write_bytes(unlisted_call_request)
      unlisted_call_execution = subprocess.run(
          [str(compiler), str(unlisted_call_path),
           str(unlisted_call_artifact)], text=True, capture_output=True)
      self.assertNotEqual(unlisted_call_execution.returncode, 0)
      self.assertIn(
          "phase=terminal-kop-unlisted", unlisted_call_execution.stderr)
      self.assertFalse(unlisted_call_artifact.exists())

      malformed_zero_path = temporary / "malformed-zero-terminal-request.bin"
      malformed_zero_artifact = temporary / "malformed-zero-terminal.bin"
      malformed_zero_path.write_bytes(malformed_zero_identity_request)
      malformed_zero_execution = subprocess.run(
          [str(compiler), str(malformed_zero_path),
           str(malformed_zero_artifact)], text=True, capture_output=True)
      self.assertNotEqual(malformed_zero_execution.returncode, 0)
      self.assertIn("phase=request-abi", malformed_zero_execution.stderr)
      self.assertFalse(malformed_zero_artifact.exists())

  def test_bounded_scalar_stub_is_exact(self) -> None:
    program = bytearray(bytes([request.BPF_EXIT]) + bytes(7))
    entry = request.append_verifier_bounded_scalar_stub(program, 4096)
    self.assertEqual(entry, 8)
    self.assertEqual(program[entry:], b"".join((
        struct.pack("<BBhi", request.BPF_LDX_B, 1 << 4, 0, 0),
        struct.pack("<BBhi", request.BPF_ADD64_IMM, 1, 0, 4095),
        struct.pack("<BBhi", request.BPF_LDX_B, 1 << 4, 0, 0),
        struct.pack("<BBhi", request.BPF_CALL, 0, 0,
                    request.BPF_FUNC_KTIME_GET_NS),
        struct.pack("<BBhi", request.BPF_JLT_IMM, 0, 1, 4096),
        struct.pack("<BBhi", request.BPF_MOV64_IMM, 0, 0, 0),
        struct.pack("<BBhi", request.BPF_EXIT, 0, 0, 0),
    )))
    for bound in (0, -1, 0x80000000, True):
      with self.assertRaisesRegex(
          request.RequestError, "bounded scalar stub is malformed"):
        request.append_verifier_bounded_scalar_stub(bytearray(), bound)
    with self.assertRaisesRegex(
        request.RequestError, "bounded scalar stub is malformed"):
      request.append_verifier_bounded_scalar_stub(bytearray(b"x"), 8)

  def test_llvm_void_return_profiles_bind_definitions_and_aliases(self) -> None:
    with tempfile.TemporaryDirectory() as directory:
      source = Path(directory) / "returns.ll"
      source.write_text(
          "@void_alias = alias void (), ptr @void_body\n"
          "@terminal_alias = alias void (), ptr @terminal_body\n"
          "define dso_local void @void_body(ptr %value) {\n"
          "  ret void\n"
          "}\n"
          "define dso_local void @terminal_body() #7 {\n"
          "  unreachable\n"
          "}\n"
          "define dso_local void @quoted_body() #8 {\n"
          "  ret void\n"
          "}\n"
          "define dso_local void @comment_body() { ; noreturn\n"
          "  ret void\n"
          "}\n"
          "define dso_local i64 @scalar_body() {\n"
          "  ret i64 0\n"
          "}\n"
          "declare void @void_declaration()\n"
          "attributes #7 = { noreturn nounwind }\n"
          "attributes #8 = { \"proof\"=\"not really noreturn\" }\n",
          encoding="utf-8")
      profiles = request.llvm_function_return_profiles((source,))
      self.assertEqual(set(profiles), {
          "void_alias", "void_body", "terminal_alias", "terminal_body",
          "quoted_body", "comment_body", "scalar_body"})
      self.assertTrue(profiles["void_body"]["returns_void"])
      self.assertFalse(profiles["void_body"]["does_not_return"])
      self.assertEqual(
          profiles["void_alias"]["definition_function"], "void_body")
      self.assertEqual(profiles["void_alias"]["alias_chain"], ["void_alias"])
      self.assertEqual(
          profiles["void_alias"]["definition_sha256"],
          profiles["void_body"]["definition_sha256"])
      self.assertTrue(profiles["terminal_body"]["does_not_return"])
      self.assertEqual(
          profiles["terminal_body"]["noreturn_proof"],
          "function-attribute-group")
      self.assertEqual(
          profiles["terminal_body"]["function_attribute_group"], 7)
      self.assertEqual(
          profiles["terminal_alias"]["function_attribute_group_sha256"],
          profiles["terminal_body"]["function_attribute_group_sha256"])
      self.assertFalse(profiles["quoted_body"]["does_not_return"])
      self.assertFalse(profiles["comment_body"]["does_not_return"])
      self.assertFalse(profiles["scalar_body"]["returns_void"])
      self.assertNotIn("void_declaration", profiles)
      selected = request.llvm_void_component_profiles(
          {"aliases": ["void_alias", "void_body"]}, profiles)
      self.assertEqual(
          [profile["function"] for profile in selected],
          ["void_alias", "void_body"])
      with self.assertRaisesRegex(
          request.RequestError, "ambiguous LLVM void ABI"):
        request.llvm_void_component_profiles(
            {"aliases": ["void_body", "scalar_body"]}, profiles)
      with self.assertRaisesRegex(
          request.RequestError, "ambiguous LLVM void ABI"):
        request.llvm_void_component_profiles(
            {"aliases": ["void_body", "missing_body"]}, profiles)
      self.assertEqual(
          request.llvm_void_component_profiles(
              {"aliases": ["scalar_body", "missing_body"]}, profiles), [])
      cycle = Path(directory) / "cycle.ll"
      cycle.write_text(
          "@cycle_a = alias void (), ptr @cycle_b\n"
          "@cycle_b = alias void (), ptr @cycle_a\n",
          encoding="utf-8")
      with self.assertRaisesRegex(
          request.RequestError, "alias cycle is ambiguous"):
        request.llvm_function_return_profiles((cycle,))

      duplicate = Path(directory) / "duplicate.ll"
      duplicate.write_text(
          "define void @void_body() {\n  ret void\n}\n",
          encoding="utf-8")
      with self.assertRaisesRegex(
          request.RequestError, "return identity is ambiguous"):
        request.llvm_function_return_profiles((source, duplicate))

      missing_group = Path(directory) / "missing-group.ll"
      missing_group.write_text(
          "define void @missing_group() #91 {\n  unreachable\n}\n",
          encoding="utf-8")
      with self.assertRaisesRegex(
          request.RequestError, "attribute identity is incomplete"):
        request.llvm_function_return_profiles((missing_group,))

      duplicate_group = Path(directory) / "duplicate-group.ll"
      duplicate_group.write_text(
          "define void @duplicate_group() #2 {\n  unreachable\n}\n"
          "attributes #2 = { noreturn }\n"
          "attributes #2 = { nounwind }\n",
          encoding="utf-8")
      with self.assertRaisesRegex(
          request.RequestError, "attribute identity is ambiguous"):
        request.llvm_function_return_profiles((duplicate_group,))

      module_local = Path(directory) / "module-local.ll"
      module_local.write_text(
          "define void @module_local() #7 {\n  ret void\n}\n"
          "attributes #7 = { nounwind }\n",
          encoding="utf-8")
      combined = request.llvm_function_return_profiles(
          (source, module_local))
      self.assertTrue(combined["terminal_body"]["does_not_return"])
      self.assertFalse(combined["module_local"]["does_not_return"])

  def test_bounded_scalar_call_mapping_is_exact(self) -> None:
    caller = {"id": "caller-id", "aliases": ["copy_string"]}
    length = {"id": "length-id", "aliases": ["strlen"]}
    allocation = {
        "id": "allocation-id",
        "aliases": ["__kmalloc_node_track_caller_noprof"],
    }
    copy = {
        "id": "copy-id",
        "aliases": ["__ebpfos_component_llvm_memcpy_p0_p0_i64"],
    }
    owners = [caller, length, allocation, copy]
    direct = {"caller-id": {8: length, 24: allocation, 40: copy}}
    relation = {
        "identity": "relation-id",
        "caller_function": "copy_string",
        "length_function": "strlen",
        "allocation_function": "__kmalloc_node_track_caller_noprof",
        "copy_function": "__ebpfos_component_llvm_memcpy_p0_p0_i64",
        "runtime_arena_bytes": 4096,
    }
    mapped = request.bpf_bounded_scalar_address_offset_call_sites(
        owners, direct, set(), [relation], 4096)
    self.assertEqual(len(mapped), 1)
    self.assertEqual(mapped[0]["caller_component_identity"], "caller-id")
    self.assertEqual(mapped[0]["length_component_identity"], "length-id")
    self.assertEqual(mapped[0]["allocation_component_identity"],
                     "allocation-id")
    self.assertEqual(mapped[0]["copy_component_identity"], "copy-id")
    self.assertEqual(mapped[0]["length_call_place"], 8)
    self.assertEqual(mapped[0]["allocation_call_place"], 24)
    self.assertEqual(mapped[0]["copy_call_place"], 40)
    with self.assertRaisesRegex(
        request.RequestError, "call relation is not admissible"):
      request.bpf_bounded_scalar_address_offset_call_sites(
          owners, direct, {8}, [relation], 4096)
    with self.assertRaisesRegex(
        request.RequestError, "does not bind one BPF call"):
      request.bpf_bounded_scalar_address_offset_call_sites(
          owners, {"caller-id": {8: length, 16: length,
                                  24: allocation, 40: copy}},
          set(), [relation], 4096)

  def test_packed_call_depth_reserves_pointer_result_frame(self) -> None:
    self.assertEqual(request.UPSTREAM_MAX_CALL_FRAMES, 8)
    self.assertEqual(request.VERIFIER_POINTER_RESULT_CALL_FRAMES, 1)
    self.assertEqual(request.MAX_COMPONENT_CALL_DEPTH, 6)

    def call_chain(frames: int) -> tuple[bytes, list[int]]:
      program = bytearray()
      entries = []
      for index in range(frames):
        entries.append(len(program) // 8)
        if index + 1 < frames:
          program.extend(struct.pack(
              "<BBhi", request.BPF_CALL,
              request.BPF_PSEUDO_CALL << 4, 0, 1))
        program.extend(struct.pack("<BBhi", request.BPF_EXIT, 0, 0, 0))
      return bytes(program), entries

    accepted, accepted_entries = call_chain(8)
    self.assertEqual(
        request.maximum_verifier_call_frames(
            accepted, accepted_entries, set()),
        request.UPSTREAM_MAX_CALL_FRAMES)
    rejected, rejected_entries = call_chain(9)
    self.assertEqual(
        request.maximum_verifier_call_frames(
            rejected, rejected_entries, set()),
        request.UPSTREAM_MAX_CALL_FRAMES + 1)

  def test_noreturn_projection_uses_local_zero_result_stub(self) -> None:
    def instruction(opcode: int, destination: int = 0, source: int = 0,
                    offset: int = 0, immediate: int = 0) -> bytes:
      return struct.pack(
          "<BBhi", opcode, destination | source << 4, offset, immediate)

    original = b"".join([
        instruction(request.BPF_CALL,
                    source=request.BPF_PSEUDO_CALL, immediate=-1),
        instruction(request.BPF_MOV64_IMM, 1, immediate=7),
        instruction(request.BPF_CALL,
                    source=request.BPF_PSEUDO_CALL, immediate=-1),
        instruction(request.BPF_MOV64_IMM, 0, immediate=1),
        instruction(request.BPF_EXIT),
    ])
    program = bytearray(original)
    stub = request.append_verifier_noreturn_stub(program)
    component_end = len(program)
    for place in (0, 16):
      displacement = request.bind_verifier_noreturn_stub(
          program, place, stub, 0, component_end)
      opcode, registers, offset, immediate = struct.unpack_from(
          "<BBhi", program, place)
      self.assertEqual((opcode, registers, immediate),
                       (request.BPF_JA, 0, 0))
      self.assertEqual(place // 8 + 1 + offset, stub // 8)
      self.assertEqual(offset, displacement)
    self.assertEqual(program[8:16], original[8:16])
    self.assertEqual(program[24:40], original[24:40])
    self.assertEqual(program[stub:], b"".join([
        instruction(request.BPF_MOV64_IMM, 0),
        instruction(request.BPF_EXIT),
    ]))

    with self.assertRaisesRegex(
        request.RequestError, "escapes its component"):
      request.bind_verifier_noreturn_stub(
          bytearray(original + program[stub:]), 0, len(original),
          0, len(original))

    for malformed in (
        instruction(request.BPF_CALL, immediate=-1),
        instruction(request.BPF_CALL,
                    source=request.BPF_PSEUDO_CALL, offset=1, immediate=-1),
        instruction(request.BPF_CALL,
                    source=request.BPF_PSEUDO_CALL, immediate=0),
        instruction(request.BPF_EXIT),
    ):
      malformed_program = bytearray(original)
      malformed_program[:8] = malformed
      malformed_stub = request.append_verifier_noreturn_stub(
          malformed_program)
      with self.assertRaisesRegex(
          request.RequestError, "source call is not canonical"):
        request.bind_verifier_noreturn_stub(
            malformed_program, 0, malformed_stub, 0,
            len(malformed_program))

    oversized = bytearray(((1 << 15) + 2) * 8)
    oversized[:8] = instruction(
        request.BPF_CALL, source=request.BPF_PSEUDO_CALL, immediate=-1)
    oversized_stub = request.append_verifier_noreturn_stub(oversized)
    with self.assertRaisesRegex(
        request.RequestError, "exceeds BPF jump range"):
      request.bind_verifier_noreturn_stub(
          oversized, 0, oversized_stub, 0, len(oversized))

  def test_verified_void_sideeffect_koperation_is_exact(self) -> None:
    provider_id = "sha256:" + "11" * 32
    descriptor_id = "sha256:" + "22" * 32

    def descriptor(template: str) -> dict[str, object]:
      return {
          "descriptor_identity": descriptor_id,
          "abi": "direct",
          "signature": "void()",
          "qualifiers": "sideeffect",
          "symbol": "effect_symbol",
          "template": template,
          "template_sha256": request.source_component.sha256_bytes(
              template.encode()),
      }

    semantics = descriptor("pause")
    portal = {
        "id": "sha256:" + "33" * 32,
        "sha256": "sha256:" + "44" * 32,
        "index": 7,
        "provider_id": provider_id,
        "provider_kind": "verified-koperation-leaf",
        "native_fallback": 0,
        "descriptor_identities": [descriptor_id],
        "semantic_descriptor": semantics,
    }
    self.assertEqual(
        request.verified_void_sideeffect_koperation(
            portal, {provider_id: semantics}),
        semantics)

    alternate = descriptor("sti")
    alternate_portal = dict(portal, semantic_descriptor=alternate)
    self.assertEqual(
        request.verified_void_sideeffect_koperation(
            alternate_portal, {provider_id: alternate}),
        alternate)

    for rejected in (
        dict(portal, native_fallback=1),
        dict(portal, provider_kind="native-component"),
        dict(portal, descriptor_identities=[]),
        dict(portal, descriptor_identities=[descriptor_id, descriptor_id]),
        dict(portal, semantic_descriptor=dict(
            semantics, signature="i64()")),
        dict(portal, semantic_descriptor=dict(
            semantics, template_sha256="sha256:" + "55" * 32)),
    ):
      provider_descriptor = rejected.get("semantic_descriptor", semantics)
      self.assertIsNone(request.verified_void_sideeffect_koperation(
          rejected, {provider_id: provider_descriptor}))

  def test_terminal_effect_sidecar_is_the_only_pair_authority(self) -> None:
    canonical, component, relocation, portal, semantics, relation = \
        terminal_fixture()
    self.assertEqual(request.validate_terminal_effect_calls([]), [])
    self.assertEqual(request.validate_terminal_effect_calls([relation]),
                     [relation])
    candidate = request.llvm_terminal_effect_koperation_pair(
        canonical, component, [relocation], {relocation["id"]: portal},
        {portal["provider_id"]: semantics}, relation)
    self.assertEqual(candidate["canonical_body"], canonical)
    self.assertEqual(candidate["relation"]["identity"], relation["identity"])
    self.assertEqual(candidate["semantics"]["template"], "pause")
    self.assertEqual(
        candidate["semantic_equivalence_contract"],
        request.TERMINAL_EFFECT_EQUIVALENCE_CONTRACT)
    self.assertFalse(hasattr(request, "llvm_noreturn_component_profiles"))
    self.assertFalse(hasattr(request,
                             "llvm_noreturn_koperation_self_loop"))

    mismatched_relation = dict(
        relation, descriptor_identity="sha256:" + "99" * 32)
    with self.assertRaisesRegex(
        request.RequestError, "binding is incomplete"):
      request.llvm_terminal_effect_koperation_pair(
          canonical, component, [relocation], {relocation["id"]: portal},
          {portal["provider_id"]: semantics}, mismatched_relation)
    with self.assertRaisesRegex(
        request.RequestError, "canonical BPF pair differs"):
      request.llvm_terminal_effect_koperation_pair(
          canonical[:8] + struct.pack(
              "<BBhi", request.BPF_JA, 0, -1, 0),
          component, [relocation], {relocation["id"]: portal},
          {portal["provider_id"]: semantics}, relation)
    with self.assertRaisesRegex(
        request.RequestError, "binding is ambiguous"):
      request.llvm_terminal_effect_koperation_pair(
          canonical, component, [], {relocation["id"]: portal},
          {portal["provider_id"]: semantics}, relation)
    alternate_template = "sti"
    alternate_semantics = dict(
        semantics, template=alternate_template,
        template_sha256=request.source_component.sha256_bytes(
            alternate_template.encode()))
    alternate_portal = dict(portal, semantic_descriptor=alternate_semantics)
    with self.assertRaisesRegex(
        request.RequestError, "semantic equivalence is not proved"):
      request.llvm_terminal_effect_koperation_pair(
          canonical, component, [relocation],
          {relocation["id"]: alternate_portal},
          {portal["provider_id"]: alternate_semantics}, relation)

  def test_quiescent_retry_sidecar_is_strict_and_bounded(self) -> None:
    relation = quiescent_fixture()
    self.assertEqual(request.validate_quiescent_retry_chunks([]), [])
    self.assertEqual(
        request.validate_quiescent_retry_chunks([relation]), [relation])
    malformed = dict(relation, maximum_loop_retries=127)
    with self.assertRaisesRegex(
        request.RequestError, "sidecar is not admissible"):
      request.validate_quiescent_retry_chunks([malformed])
    malformed = dict(relation, retry_successor_index=1)
    with self.assertRaisesRegex(
        request.RequestError, "sidecar is not admissible"):
      request.validate_quiescent_retry_chunks([malformed])
    for field, value in (
        ("retry_acquire_result_contract", "guessed-scalar-result"),
        ("source_condition_contract", "name-matched-condition"),
        ("quiescent_exit_proof", "synthetic-exit"),
        ("retry_effect_instruction_count", 4),
        ("latch_state_store_count", 0),
    ):
      malformed = dict(relation, **{field: value})
      with self.assertRaisesRegex(
          request.RequestError, "sidecar is not admissible"):
        request.validate_quiescent_retry_chunks([malformed])
    malformed = dict(relation, inferred_bpf_backedge=7)
    with self.assertRaisesRegex(
        request.RequestError, "sidecar is incomplete"):
      request.validate_quiescent_retry_chunks([malformed])

  def test_pointer_traversal_sidecar_and_projection_are_exact(self) -> None:
    relation = {
        "backedge_instruction_ordinal": 9,
        "backedge_successor_index": 0,
        "fail_closed_on_ambiguity": True,
        "function": "walk_nodes",
        "identity": "llvm-pointer-traversal-loop:walk_nodes:2:2:7:9:0+8/8",
        "induction_incoming_count": 2,
        "induction_phi_instruction_ordinal": 2,
        "loop_metadata": "llvm.loop.mustprogress",
        "progress_kind": "pointer-load",
        "progress_access_bytes": 8,
        "progress_address_instruction_ordinal": 2,
        "progress_load_instruction_ordinal": 7,
        "progress_load_offset_bytes": 0,
        "progress_load_source": "loop-carried-pointer-phi",
        "progress_load_volatile": True,
        "progress_object_span_bytes": 8,
        "relation_kind": "volatile-pointer-induction-loop",
        "transform": "authentication-only-no-ir-rewrite",
    }
    self.assertEqual(
        request.validate_pointer_traversal_loops([relation]), [relation])
    self.assertEqual(
        successor_image.validate_pointer_traversal_loops([relation]),
        [relation])
    malformed = dict(relation, progress_load_volatile=False)
    with self.assertRaisesRegex(
        request.RequestError, "pointer-traversal sidecar is not admissible"):
      request.validate_pointer_traversal_loops([malformed])
    bounded_relation = dict(
        relation,
        identity="llvm-pointer-traversal-loop:walk_nodes:2:6:7:9:32+8/40",
        progress_address_instruction_ordinal=6,
        progress_load_offset_bytes=32,
        progress_load_source="loop-carried-pointer-constant-gep",
        progress_load_volatile=False,
        progress_object_span_bytes=40,
        relation_kind="bounded-field-pointer-induction-loop")
    self.assertEqual(
        request.validate_pointer_traversal_loops([bounded_relation]),
        [bounded_relation])
    self.assertEqual(
        successor_image.validate_pointer_traversal_loops([bounded_relation]),
        [bounded_relation])
    malformed = dict(bounded_relation, progress_object_span_bytes=39)
    with self.assertRaisesRegex(
        request.RequestError, "pointer-traversal sidecar is not admissible"):
      request.validate_pointer_traversal_loops([malformed])

    call_relation = {
        "backedge_instruction_ordinal": 12,
        "backedge_successor_index": 1,
        "caller_state_parameter_index": 0,
        "fail_closed_on_ambiguity": True,
        "function": "walk_call_results",
        "identity": "llvm-pointer-traversal-loop:walk_call_results:2:call:9->"
                    "next_owned:arg0=caller-arg0:12",
        "induction_incoming_count": 2,
        "induction_phi_instruction_ordinal": 2,
        "loop_metadata": "llvm.loop.mustprogress",
        "progress_call_instruction_ordinal": 9,
        "progress_callee_arena_owned_return": True,
        "progress_callee_function": "next_owned",
        "progress_callee_writes_state_argument": True,
        "progress_kind": "state-mutating-arena-pointer-call",
        "progress_state_argument_index": 0,
        "relation_kind":
            "state-mutating-call-result-pointer-induction-loop",
        "transform": "authentication-only-no-ir-rewrite",
    }
    self.assertEqual(
        request.validate_pointer_traversal_loops([call_relation]),
        [call_relation])
    self.assertEqual(
        successor_image.validate_pointer_traversal_loops([call_relation]),
        [call_relation])
    malformed_call = dict(
        call_relation, progress_callee_writes_state_argument=False)
    with self.assertRaisesRegex(
        request.RequestError, "pointer-traversal sidecar is not admissible"):
      request.validate_pointer_traversal_loops([malformed_call])

    owner_id = "sha256:" + "12" * 32
    original_load = struct.pack(
        "<BBhi", request.BPF_LDX_DW, 8 | 8 << 4, 0, 0)
    program = bytearray(b"".join((
        struct.pack("<BBhi", request.BPF_MOV64_REG, 8 | 1 << 4, 0, 0),
        struct.pack("<BBhi", request.BPF_MOV64_REG, 8 | 8 << 4, 0, 0),
        struct.pack("<BBhi", request.BPF_CALL, 0, 0,
                    request.BPF_FUNC_KTIME_GET_NS),
        struct.pack("<BBhi", request.BPF_JNE_IMM, 8, -3, 0),
        struct.pack("<BBhi", request.BPF_EXIT, 0, 0, 0),
    )))
    load_id = "sha256:" + "34" * 32
    projected = request.project_pointer_traversal_loops(
        program,
        [{"id": owner_id, "aliases": ["walk_nodes"],
          "bytes": len(program)}],
        {owner_id: 0},
        [{"owner_component_identity": owner_id, "instruction": 1,
          "identity": load_id,
          "original_bpf_instruction": original_load.hex()}],
        [], [relation], set(), "sha256:" + "56" * 32,
        "sha256:" + "78" * 32)
    self.assertEqual(len(projected), 1)
    self.assertEqual(projected[0]["pointer_load_identity"], load_id)
    self.assertEqual(projected[0]["backedge_instructions"], [3])
    self.assertEqual(
        bytes(program[24:32]),
        struct.pack("<BBhi", request.BPF_JA, 0, 0, 0))
    self.assertTrue(
        projected[0][
            "publication_requires_identity_bound_native_traversal_restoration"])

    callee_id = "sha256:" + "9a" * 32
    call_program = bytearray(b"".join((
        struct.pack("<BBhi", request.BPF_MOV64_REG, 8 | 1 << 4, 0, 0),
        struct.pack("<BBhi", request.BPF_CALL,
                    request.BPF_PSEUDO_CALL << 4, 0, 3),
        struct.pack("<BBhi", request.BPF_JEQ_IMM, 0, 1, 0),
        struct.pack("<BBhi", request.BPF_JA, 0, -3, 0),
        struct.pack("<BBhi", request.BPF_EXIT, 0, 0, 0),
        struct.pack("<BBhi", request.BPF_EXIT, 0, 0, 0),
    )))
    call_projection = request.project_pointer_traversal_loops(
        call_program,
        [{"id": owner_id, "aliases": ["walk_call_results"], "bytes": 40},
         {"id": callee_id, "aliases": ["next_owned"], "bytes": 8}],
        {owner_id: 0, callee_id: 40}, [],
        [{"instruction": 1,
          "binding_kind":
              "generated-pointer-result-component-call-relocation",
          "arena_owned_return_model": True,
          "target_component_identity": callee_id,
          "relocation_id": "sha256:" + "ab" * 32}],
        [call_relation], set(), "sha256:" + "56" * 32,
        "sha256:" + "78" * 32)
    self.assertEqual(len(call_projection), 1)
    self.assertEqual(call_projection[0]["backedge_instructions"], [3])
    self.assertEqual(
        call_projection[0]["pointer_progress_callee_function"], "next_owned")

    nested_program = bytearray(b"".join((
        struct.pack("<BBhi", request.BPF_JNE_IMM, 1, 5, 0),
        struct.pack("<BBhi", request.BPF_MOV64_REG, 0, 0, 0),
        struct.pack("<BBhi", request.BPF_MOV64_REG, 8 | 8 << 4, 0, 0),
        struct.pack("<BBhi", request.BPF_JNE_IMM, 8, -2, 0),
        struct.pack("<BBhi", request.BPF_ADD64_IMM, 7, 0, 1),
        struct.pack("<BBhi", request.BPF_JA, 0, -5, 0),
        struct.pack("<BBhi", request.BPF_EXIT, 0, 0, 0),
    )))
    nested_projection = request.project_pointer_traversal_loops(
        nested_program,
        [{"id": owner_id, "aliases": ["walk_nodes"],
          "bytes": len(nested_program)}],
        {owner_id: 0},
        [{"owner_component_identity": owner_id, "instruction": 2,
          "identity": load_id,
          "original_bpf_instruction": original_load.hex()}],
        [], [relation], set(), "sha256:" + "56" * 32,
        "sha256:" + "78" * 32)
    self.assertEqual(nested_projection[0]["backedge_instructions"], [3, 5])
    self.assertEqual(
        nested_projection[0]["loop_start_instructions"], [2, 1])
    self.assertEqual(
        bytes(nested_program[3 * 8:4 * 8]),
        struct.pack("<BBhi", request.BPF_JA, 0, 0, 0))
    self.assertEqual(
        bytes(nested_program[5 * 8:6 * 8]),
        struct.pack("<BBhi", request.BPF_JA, 0, 0, 0))

    field_load = struct.pack(
        "<BBhi", request.BPF_LDX_DW, 8 | 8 << 4, 32, 0)
    field_program = bytearray(b"".join((
        struct.pack("<BBhi", request.BPF_MOV64_REG, 8 | 1 << 4, 0, 0),
        struct.pack("<BBhi", request.BPF_MOV64_REG, 8 | 8 << 4, 0, 0),
        struct.pack("<BBhi", request.BPF_CALL, 0, 0,
                    request.BPF_FUNC_KTIME_GET_NS),
        struct.pack("<BBhi", request.BPF_JNE_IMM, 8, -3, 0),
        struct.pack("<BBhi", request.BPF_EXIT, 0, 0, 0),
    )))
    field_projection = request.project_pointer_traversal_loops(
        field_program,
        [{"id": owner_id, "aliases": ["walk_nodes"],
          "bytes": len(field_program)}],
        {owner_id: 0},
        [{"owner_component_identity": owner_id, "instruction": 1,
          "identity": load_id,
          "original_bpf_instruction": field_load.hex()}],
        [], [bounded_relation], set(), "sha256:" + "56" * 32,
        "sha256:" + "78" * 32)
    self.assertEqual(len(field_projection), 1)
    self.assertEqual(
        field_projection[0]["pointer_progress_load_offset_bytes"], 32)
    mismatched_program = bytearray(field_program)
    struct.pack_into(
        "<BBhi", mismatched_program, 3 * 8,
        request.BPF_JNE_IMM, 8, -3, 0)
    self.assertEqual(
        request.project_pointer_traversal_loops(
            mismatched_program,
            [{"id": owner_id, "aliases": ["walk_nodes"],
              "bytes": len(mismatched_program)}],
            {owner_id: 0},
            [{"owner_component_identity": owner_id, "instruction": 1,
              "identity": load_id,
              "original_bpf_instruction": field_load.hex()}],
            [], [relation], set(), "sha256:" + "56" * 32,
            "sha256:" + "78" * 32), [])

    terminal_program = bytearray(b"".join((
        struct.pack("<BBhi", request.BPF_MOV64_IMM, 0, 0, 0),
        struct.pack("<BBhi", request.BPF_MOV64_REG, 8 | 8 << 4, 0, 0),
        struct.pack("<BBhi", request.BPF_CALL, 0, 0,
                    request.BPF_FUNC_KTIME_GET_NS),
        struct.pack("<BBhi", request.BPF_JNE_IMM, 8, -3, 0),
    )))
    terminal_projection = request.project_pointer_traversal_loops(
        terminal_program,
        [{"id": owner_id, "aliases": ["walk_nodes"],
          "bytes": len(terminal_program)}],
        {owner_id: 0},
        [{"owner_component_identity": owner_id, "instruction": 1,
          "identity": load_id,
          "original_bpf_instruction": original_load.hex()}],
        [], [relation], set(), "sha256:" + "56" * 32,
        "sha256:" + "78" * 32)
    self.assertEqual(len(terminal_projection), 1)
    self.assertEqual(
        bytes(terminal_program[-8:]),
        struct.pack("<BBhi", request.BPF_EXIT, 0, 0, 0))

    bridged_program = bytearray(b"".join((
        struct.pack("<BBhi", request.BPF_JA, 0, 1, 0),
        struct.pack("<BBhi", request.BPF_MOV64_REG, 8 | 8 << 4, 0, 0),
        struct.pack("<BBhi", request.BPF_JNE_IMM, 8, -2, 0),
        struct.pack("<BBhi", request.BPF_EXIT, 0, 0, 0),
    )))
    bridged_projection = request.project_pointer_traversal_loops(
        bridged_program,
        [{"id": owner_id, "aliases": ["walk_nodes"],
          "bytes": len(bridged_program)}],
        {owner_id: 0},
        [{"owner_component_identity": owner_id, "instruction": 1,
          "identity": load_id,
          "original_bpf_instruction": original_load.hex()}],
        [], [relation], set(), "sha256:" + "56" * 32,
        "sha256:" + "78" * 32)
    self.assertEqual(len(bridged_projection), 1)
    self.assertEqual(
        bridged_projection[0]["backedge_instructions"], [1])
    self.assertEqual(
        bridged_projection[0]["loop_start_instructions"], [2])
    self.assertEqual(
        bridged_projection[0]["forward_bridge_instructions"], [])
    self.assertEqual(
        bytes(bridged_program[8:16]),
        struct.pack("<BBhi", request.BPF_EXIT, 0, 0, 0))

    initialized_bridge_program = bytearray(b"".join((
        struct.pack("<BBhi", request.BPF_MOV64_REG, 8 | 1 << 4, 0, 0),
        struct.pack("<BBhi", request.BPF_JA, 0, 1, 0),
        struct.pack("<BBhi", request.BPF_MOV64_REG, 8 | 8 << 4, 0, 0),
        struct.pack("<BBhi", request.BPF_JNE_IMM, 8, -2, 0),
        struct.pack("<BBhi", request.BPF_EXIT, 0, 0, 0),
    )))
    initialized_bridge_projection = request.project_pointer_traversal_loops(
        initialized_bridge_program,
        [{"id": owner_id, "aliases": ["walk_nodes"],
          "bytes": len(initialized_bridge_program)}],
        {owner_id: 0},
        [{"owner_component_identity": owner_id, "instruction": 2,
          "identity": load_id,
          "original_bpf_instruction": original_load.hex()}],
        [], [relation], set(), "sha256:" + "56" * 32,
        "sha256:" + "78" * 32)
    self.assertEqual(len(initialized_bridge_projection), 1)
    self.assertEqual(
        initialized_bridge_projection[0][
            "forward_bridge_scalar_initializations"], [])
    self.assertEqual(
        bytes(initialized_bridge_program[8:16]),
        struct.pack("<BBhi", request.BPF_JA, 0, 1, 0))
    self.assertEqual(
        bytes(initialized_bridge_program[16:24]),
        struct.pack("<BBhi", request.BPF_EXIT, 0, 0, 0))

    layout_entry_program = bytearray(b"".join((
        struct.pack("<BBhi", request.BPF_JA, 0, 4, 0),
        struct.pack("<BBhi", request.BPF_MOV64_REG, 8 | 8 << 4, 0, 0),
        struct.pack("<BBhi", request.BPF_CALL, 0, 0,
                    request.BPF_FUNC_KTIME_GET_NS),
        struct.pack("<BBhi", request.BPF_JNE_IMM, 8, -3, 0),
        struct.pack("<BBhi", request.BPF_EXIT, 0, 0, 0),
        struct.pack("<BBhi", request.BPF_MOV64_REG, 8 | 1 << 4, 0, 0),
        struct.pack("<BBhi", request.BPF_JA, 0, -6, 0),
    )))
    layout_entry_projection = request.project_pointer_traversal_loops(
        layout_entry_program,
        [{"id": owner_id, "aliases": ["walk_nodes"],
          "bytes": len(layout_entry_program)}],
        {owner_id: 0},
        [{"owner_component_identity": owner_id, "instruction": 1,
          "identity": load_id,
          "original_bpf_instruction": original_load.hex()}],
        [], [relation], set(), "sha256:" + "56" * 32,
        "sha256:" + "78" * 32)
    self.assertEqual(
        layout_entry_projection[0]["backedge_instructions"], [3])
    self.assertEqual(
        layout_entry_projection[0]["loop_start_instructions"], [1])
    self.assertEqual(
        layout_entry_projection[0]["forward_bridge_instructions"], [])
    self.assertEqual(
        bytes(layout_entry_program[6 * 8:7 * 8]),
        struct.pack("<BBhi", request.BPF_JA, 0, -6, 0))

    forward_latch_program = bytearray(b"".join((
        struct.pack("<BBhi", request.BPF_JA, 0, 2, 0),
        struct.pack("<BBhi", request.BPF_JNE_IMM, 8, 1, 0),
        struct.pack("<BBhi", request.BPF_EXIT, 0, 0, 0),
        struct.pack("<BBhi", request.BPF_MOV64_REG, 8 | 8 << 4, 0, 0),
        struct.pack("<BBhi", request.BPF_JA, 0, -4, 0),
    )))
    forward_latch_projection = request.project_pointer_traversal_loops(
        forward_latch_program,
        [{"id": owner_id, "aliases": ["walk_nodes"],
          "bytes": len(forward_latch_program)}],
        {owner_id: 0},
        [{"owner_component_identity": owner_id, "instruction": 3,
          "identity": load_id,
          "original_bpf_instruction": original_load.hex()}],
        [], [relation], set(), "sha256:" + "56" * 32,
        "sha256:" + "78" * 32)
    self.assertEqual(
        forward_latch_projection[0]["backedge_instructions"], [1])
    self.assertEqual(
        forward_latch_projection[0]["loop_start_instructions"], [3])
    self.assertEqual(
        bytes(forward_latch_program[8:16]),
        struct.pack("<BBhi", request.BPF_JA, 0, 0, 0))

    fallthrough_latch_program = bytearray(b"".join((
        struct.pack("<BBhi", request.BPF_JA, 0, 2, 0),
        struct.pack("<BBhi", request.BPF_EXIT, 0, 0, 0),
        struct.pack("<BBhi", request.BPF_JNE_IMM, 8, -2, 0),
        struct.pack("<BBhi", request.BPF_MOV64_REG, 8 | 8 << 4, 0, 0),
        struct.pack("<BBhi", request.BPF_JA, 0, -3, 0),
    )))
    fallthrough_latch_projection = request.project_pointer_traversal_loops(
        fallthrough_latch_program,
        [{"id": owner_id, "aliases": ["walk_nodes"],
          "bytes": len(fallthrough_latch_program)}],
        {owner_id: 0},
        [{"owner_component_identity": owner_id, "instruction": 3,
          "identity": load_id,
          "original_bpf_instruction": original_load.hex()}],
        [], [relation], set(), "sha256:" + "56" * 32,
        "sha256:" + "78" * 32)
    self.assertEqual(
        fallthrough_latch_projection[0]["backedge_instructions"], [2])
    self.assertEqual(
        fallthrough_latch_projection[0]["loop_start_instructions"], [3])
    self.assertEqual(
        bytes(fallthrough_latch_program[2 * 8:3 * 8]),
        struct.pack("<BBhi", request.BPF_JA, 0, -2, 0))

    rotated_program = bytearray(b"".join((
        struct.pack("<BBhi", request.BPF_JA, 0, 4, 0),
        struct.pack("<BBhi", request.BPF_MOV64_REG, 8 | 8 << 4, 0, 0),
        struct.pack("<BBhi", request.BPF_LDX_DW, 9 | 10 << 4, -64, 0),
        struct.pack("<BBhi", request.BPF_JNE_IMM, 7, -3, 8),
        struct.pack("<BBhi", request.BPF_EXIT, 0, 0, 0),
        struct.pack("<BBhi", request.BPF_MOV64_REG, 8 | 1 << 4, 0, 0),
        struct.pack("<BBhi", request.BPF_STX_DW, 10, 8, -64),
        struct.pack("<BBhi", request.BPF_JA, 0, -7, 0),
    )))
    rotated_projection = request.project_pointer_traversal_loops(
        rotated_program,
        [{"id": owner_id, "aliases": ["walk_nodes"],
          "bytes": len(rotated_program)}],
        {owner_id: 0},
        [{"owner_component_identity": owner_id, "instruction": 1,
          "identity": load_id,
          "original_bpf_instruction": original_load.hex()}],
        [], [relation], set(), "sha256:" + "56" * 32,
        "sha256:" + "78" * 32)
    self.assertEqual(rotated_projection[0]["backedge_instructions"], [3])
    self.assertEqual(rotated_projection[0]["loop_start_instructions"], [1])
    self.assertEqual(
        rotated_projection[0]["forward_bridge_instructions"], [])
    self.assertEqual(
        bytes(rotated_program[7 * 8:8 * 8]),
        struct.pack("<BBhi", request.BPF_JA, 0, -7, 0))

    def reaching_definitions(body: bytes, reload: int, spill: int,
                             slots: int) -> bool:
        starts = set(range(slots)) - {
            index + 1 for index in range(slots - 1)
            if body[index * 8] == request.BPF_LDDW}

        def successors(index: int) -> list[int]:
            opcode, _, offset, _ = struct.unpack_from(
                "<BBhi", body, index * 8)
            if opcode == request.BPF_EXIT:
                return []
            if opcode == request.BPF_LDDW:
                return [index + 2]
            if opcode & 0x07 in (5, 6) and opcode not in (
                    request.BPF_CALL, 0x8d):
                result = [index + 1 + offset]
                if opcode & 0xf0:
                    result.append(index + 1)
                return result
            return [index + 1]

        pending = [0]
        reached = set()
        while pending:
            index = pending.pop()
            if index == reload:
                return False
            if index in reached or index == spill or index not in starts:
                continue
            reached.add(index)
            pending.extend(successors(index))
        return True

    self.assertTrue(
        reaching_definitions(bytes(rotated_program), 2, 6,
                             len(rotated_program) // 8))

    shared_latch_program = bytearray(b"".join((
        struct.pack("<BBhi", request.BPF_MOV64_REG, 1 | 1 << 4, 0, 0),
        struct.pack("<BBhi", request.BPF_MOV64_REG, 8 | 8 << 4, 0, 0),
        struct.pack("<BBhi", request.BPF_JNE_IMM, 7, -2, 0),
        struct.pack("<BBhi", request.BPF_ADD64_IMM, 7, 0, 1),
        struct.pack("<BBhi", request.BPF_JNE_IMM, 7, -2, 8),
        struct.pack("<BBhi", request.BPF_EXIT, 0, 0, 0),
    )))
    shared_latch_projection = request.project_pointer_traversal_loops(
        shared_latch_program,
        [{"id": owner_id, "aliases": ["walk_nodes"],
          "bytes": len(shared_latch_program)}],
        {owner_id: 0},
        [{"owner_component_identity": owner_id, "instruction": 1,
          "identity": load_id,
          "original_bpf_instruction": original_load.hex()}],
        [], [relation], set(), "sha256:" + "56" * 32,
        "sha256:" + "78" * 32)
    self.assertEqual(len(shared_latch_projection), 1)
    self.assertEqual(
        shared_latch_projection[0]["backedge_instructions"], [2])
    self.assertEqual(
        shared_latch_projection[0]["loop_start_instructions"], [1])
    self.assertEqual(
        shared_latch_projection[0]["forward_bridge_instructions"], [])
    self.assertEqual(
        bytes(shared_latch_program[2 * 8:3 * 8]),
        struct.pack("<BBhi", request.BPF_JA, 0, 0, 0))
    self.assertEqual(
        bytes(shared_latch_program[4 * 8:5 * 8]),
        struct.pack("<BBhi", request.BPF_JNE_IMM, 7, -2, 8))

    irreducible_program = bytearray(b"".join((
        struct.pack("<BBhi", request.BPF_MOV64_REG, 8 | 1 << 4, 0, 0),
        struct.pack("<BBhi", request.BPF_JA, 0, 2, 0),
        struct.pack("<BBhi", request.BPF_MOV64_REG, 8 | 8 << 4, 0, 0),
        struct.pack("<BBhi", request.BPF_JGT_IMM, 1, 4, 0),
        struct.pack("<BBhi", request.BPF_MOV64_REG, 1 | 8 << 4, 0, 0),
        struct.pack("<BBhi", request.BPF_ADD64_IMM, 7, 0, 1),
        struct.pack("<BBhi", request.BPF_ADD64_IMM, 6, 0, 0),
        struct.pack("<BBhi", request.BPF_JA, 0, -6, 0),
        struct.pack("<BBhi", request.BPF_EXIT, 0, 0, 0),
    )))
    irreducible_projection = request.project_pointer_traversal_loops(
        irreducible_program,
        [{"id": owner_id, "aliases": ["walk_nodes"],
          "bytes": len(irreducible_program)}],
        {owner_id: 0},
        [{"owner_component_identity": owner_id, "instruction": 2,
          "identity": load_id,
          "original_bpf_instruction": original_load.hex()}],
        [], [relation], set(), "sha256:" + "56" * 32,
        "sha256:" + "78" * 32)
    self.assertEqual(len(irreducible_projection), 1)
    self.assertEqual(
        irreducible_projection[0]["backedge_instructions"], [3])
    self.assertEqual(
        irreducible_projection[0]["loop_start_instructions"], [4])
    self.assertEqual(
        irreducible_projection[0]["forward_bridge_instructions"], [])
    self.assertEqual(
        bytes(irreducible_program[3 * 8:4 * 8]),
        struct.pack("<BBhi", request.BPF_JA, 0, 4, 0))
    self.assertEqual(
        bytes(irreducible_program[7 * 8:8 * 8]),
        struct.pack("<BBhi", request.BPF_JA, 0, -6, 0))

    field_relation = dict(
        relation,
        identity="llvm-pointer-traversal-loop:walk_nodes:2:6:7:9:8+8/24",
        progress_address_instruction_ordinal=6,
        progress_load_offset_bytes=8,
        progress_load_source="loop-carried-pointer-constant-gep",
        progress_load_volatile=False,
        progress_object_span_bytes=24,
        relation_kind="bounded-field-pointer-induction-loop")
    field_load = struct.pack(
        "<BBhi", request.BPF_LDX_DW, 9 | 1 << 4, 8, 0)
    field_program = bytearray(b"".join((
        struct.pack("<BBhi", request.BPF_MOV64_REG, 1 | 1 << 4, 0, 0),
        struct.pack("<BBhi", request.BPF_MOV64_REG, 9 | 1 << 4, 0, 0),
        struct.pack("<BBhi", request.BPF_JEQ_IMM, 9, 2, 0),
        struct.pack("<BBhi", request.BPF_ADD64_IMM, 1, 0, 1),
        struct.pack("<BBhi", request.BPF_JA, 0, -4, 0),
        struct.pack("<BBhi", request.BPF_EXIT, 0, 0, 0),
    )))
    field_owner = [{"id": owner_id, "aliases": ["walk_nodes"],
                    "bytes": len(field_program)}]
    field_pristine = bytes(field_program)
    field_loads = [{"owner_component_identity": owner_id, "instruction": 1,
                    "identity": load_id,
                    "original_bpf_instruction": field_load.hex()}]
    field_projection = request.project_pointer_traversal_loops(
        field_program, field_owner, {owner_id: 0}, field_loads,
        [], [field_relation], set(), "sha256:" + "56" * 32,
        "sha256:" + "78" * 32)
    self.assertEqual(len(field_projection), 1)
    self.assertEqual(
        field_projection[0]["backedge_instructions"], [4])
    self.assertEqual(
        field_projection[0]["loop_start_instructions"], [1])
    self.assertEqual(
        field_projection[0]["forward_bridge_instructions"], [])
    self.assertEqual(
        bytes(field_program[4 * 8:5 * 8]),
        struct.pack("<BBhi", request.BPF_JA, 0, 0, 0))
    self.assertEqual(
        bytes(field_program[1 * 8:2 * 8]),
        struct.pack("<BBhi", request.BPF_MOV64_REG, 9 | 1 << 4, 0, 0))

    zero_offset_field_load_program = bytearray(field_pristine)
    zero_offset_rejections = request.project_pointer_traversal_loops(
        zero_offset_field_load_program, field_owner, {owner_id: 0},
        [dict(field_loads[0], original_bpf_instruction=struct.pack(
            "<BBhi", request.BPF_LDX_DW, 9 | 1 << 4, 0, 0).hex())],
        [], [relation], set(), "sha256:" + "56" * 32,
        "sha256:" + "78" * 32)
    self.assertEqual(zero_offset_rejections, [])
    self.assertEqual(
        bytes(zero_offset_field_load_program), field_pristine)

  def test_koperation_induction_projection_is_source_and_semantics_bound(
      self) -> None:
    relation = koperation_induction_fixture()
    self.assertEqual(
        request.validate_koperation_induction_loops([relation]), [relation])
    self.assertEqual(
        successor_image.validate_koperation_induction_loops([relation]),
        [relation])
    malformed = dict(relation, progress_normalization_mask=0xffff)
    with self.assertRaisesRegex(
        request.RequestError, "sidecar is not admissible"):
      request.validate_koperation_induction_loops([malformed])
    latch_first = dict(
        relation,
        identity=(
            "llvm-bounded-koperation-induction-loop:walk_online_cpus:"
            f"14:18->{relation['callee_function']}:2:3:4:5:"
            f"{relation['descriptor_identity']}:0+1&4294967295<=3"),
        induction_phi_instruction_ordinal=14,
        progress_call_instruction_ordinal=18,
        progress_increment_instruction_ordinal=2,
        progress_normalization_instruction_ordinal=3,
        bound_compare_instruction_ordinal=4,
        backedge_instruction_ordinal=5)
    self.assertEqual(
        request.validate_koperation_induction_loops([latch_first]),
        [latch_first])
    self.assertEqual(
        successor_image.validate_koperation_induction_loops([latch_first]),
        [latch_first])

    def instruction(opcode: int, destination: int = 0, source: int = 0,
                    offset: int = 0, immediate: int = 0) -> bytes:
      return struct.pack(
          "<BBhi", opcode, destination | source << 4, offset, immediate)

    program = bytearray(b"".join((
        instruction(request.BPF_MOV64_IMM, 8, immediate=4),
        instruction(request.BPF_MOV64_IMM, 6),
        instruction(request.BPF_MOV64_IMM, 1, immediate=-1),
        instruction(0x6f, 1, 6),
        instruction(request.BPF_AND64_IMM, 1, immediate=15),
        instruction(request.BPF_MOV64_IMM, 0),
        instruction(request.BPF_MOV64_REG, 6, 0),
        instruction(request.BPF_MOV64_REG, 1, 6),
        instruction(request.BPF_LSH64_IMM, 1, immediate=32),
        instruction(request.BPF_RSH64_IMM, 1, immediate=32),
        instruction(request.BPF_JGT_IMM, 1, offset=5, immediate=3),
        instruction(request.BPF_MOV64_REG, 0, 0),
        instruction(request.BPF_ADD64_IMM, 6, immediate=1),
        instruction(request.BPF_LSH64_IMM, 6, immediate=32),
        instruction(request.BPF_RSH64_IMM, 6, immediate=32),
        instruction(request.BPF_JGT_REG, 8, 6, offset=-14),
        instruction(request.BPF_EXIT),
    )))
    owner_id = "sha256:" + "12" * 32
    descriptor = relation["descriptor_identity"]
    provider_id = "sha256:" + "34" * 32
    portal_id = "sha256:" + "56" * 32
    semantics = {
        "abi": "direct",
        "constraints": "=r,r,~{dirflag},~{fpsr},~{flags}",
        "descriptor_identity": descriptor,
        "qualifiers": "",
        "signature": "i64(i64)",
        "symbol": relation["callee_function"],
        "template": "tzcnt $1,$0",
        "template_sha256": request.source_component.sha256_bytes(
            b"tzcnt $1,$0"),
    }
    binding = {
        "descriptor_identities": [descriptor],
        "instruction": 5,
        "portal_identity": portal_id,
        "provider_id": provider_id,
        "publication_requires_hash_bound_native_emit": True,
        "verifier_result_classification": "scalar-address-offset",
    }
    projections = request.project_koperation_induction_loops(
        program,
        [{"id": owner_id, "aliases": [relation["function"]],
          "bytes": len(program)}],
        {owner_id: 0}, [binding], [relation], {provider_id: semantics},
        "sha256:" + "78" * 32, "sha256:" + "9a" * 32)
    self.assertEqual(len(projections), 1)
    self.assertEqual(projections[0]["backedge_instruction"], 15)
    self.assertEqual(projections[0]["compiler_call_instruction"], 5)
    self.assertEqual(
        bytes(program[15 * 8:16 * 8]),
        instruction(request.BPF_MOV64_REG, 6, 6))
    self.assertTrue(projections[0][
        "publication_requires_exact_native_control_flow_restoration"])

    unbound_program = bytearray(program)
    unbound_program[15 * 8:16 * 8] = instruction(
        request.BPF_JGT_REG, 8, 6, offset=-14)
    wrong_semantics = dict(semantics, template="bsf $1,$0")
    self.assertEqual(
        request.project_koperation_induction_loops(
            unbound_program,
            [{"id": owner_id, "aliases": [relation["function"]],
              "bytes": len(unbound_program)}],
            {owner_id: 0}, [binding], [relation],
            {provider_id: wrong_semantics},
            "sha256:" + "78" * 32, "sha256:" + "9a" * 32), [])

  def test_bounded_byte_scan_projection_is_shape_and_source_bound(self) -> None:
    relation = bounded_byte_scan_fixture()
    self.assertEqual(request.validate_bounded_byte_scan_loops([relation]),
                     [relation])
    self.assertEqual(
        successor_image.validate_bounded_byte_scan_loops([relation]),
        [relation])

    def insn(opcode: int, destination: int = 0, source: int = 0,
             offset: int = 0, immediate: int = 0) -> bytes:
      return struct.pack("<BBhi", opcode, destination | source << 4,
                         offset, immediate)

    canonical = b"".join((
        insn(request.BPF_MOV64_REG, 0, 1),
        insn(request.BPF_JEQ_IMM, 2, offset=11),
        insn(request.BPF_MOV64_REG, 3, 1),
        insn(request.BPF_ADD64_REG, 3, 2),
        insn(request.BPF_MOV64_REG, 4, 1),
        insn(request.BPF_MOV64_REG, 4, 4,
             offset=request.BPF_ADDR_SPACE_CAST, immediate=1),
        insn(request.BPF_LDX_B, 5, 4),
        insn(request.BPF_MOV64_REG, 0, 4),
        insn(request.BPF_JMP32_JEQ, 5, offset=4),
        insn(request.BPF_ADD64_IMM, 4, immediate=1),
        insn(request.BPF_ADD64_IMM, 2, immediate=-1),
        insn(request.BPF_MOV64_REG, 0, 3),
        insn(request.BPF_JNE_IMM, 2, offset=-8),
        insn(request.BPF_SUB64_REG, 0, 1),
        insn(request.BPF_EXIT),
    ))
    owner_id = "sha256:" + "bc" * 32
    owner = {"id": owner_id, "aliases": [relation["function"]],
             "bytes": len(canonical) - 8}
    program = bytearray(canonical)
    projections = request.project_bounded_byte_scan_loops(
        program, [owner], {owner_id: 0}, [relation], set(),
        "sha256:" + "12" * 32, "sha256:" + "34" * 32)
    self.assertEqual(len(projections), 1)
    self.assertEqual(projections[0]["backedge_instruction"], 12)
    self.assertEqual(bytes(program[12 * 8:13 * 8]),
                     insn(request.BPF_MOV64_REG, 2, 2))
    self.assertTrue(projections[0][
        "publication_requires_exact_native_control_flow_restoration"])

    for index, unsafe in ((5, insn(request.BPF_MOV64_REG, 4, 4)),
                          (6, insn(request.BPF_LDX_H, 5, 4)),
                          (9, insn(request.BPF_ADD64_IMM, 4, immediate=2)),
                          (10, insn(request.BPF_ADD64_IMM, 2, immediate=-2)),
                          (13, insn(request.BPF_MOV64_IMM, 0))):
      near_miss = bytearray(canonical)
      near_miss[index * 8:(index + 1) * 8] = unsafe
      self.assertEqual(request.project_bounded_byte_scan_loops(
          near_miss, [owner], {owner_id: 0}, [relation], set(),
          "sha256:" + "12" * 32, "sha256:" + "34" * 32), [])

    with self.assertRaisesRegex(request.RequestError,
                                "sidecar is not admissible"):
      request.validate_bounded_byte_scan_loops([
          dict(relation, sentinel_value=1)])

  def test_bounded_koperation_word_scan_projection_is_shape_bound(self) -> None:
    relation = bounded_koperation_word_scan_fixture()
    self.assertEqual(
        request.validate_bounded_koperation_word_scan_loops([relation]),
        [relation])
    self.assertEqual(
        successor_image.validate_bounded_koperation_word_scan_loops(
            [relation]), [relation])

    def insn(opcode: int, destination: int = 0, source: int = 0,
             offset: int = 0, immediate: int = 0) -> bytes:
      return struct.pack("<BBhi", opcode, destination | source << 4,
                         offset, immediate)

    canonical = b"".join((
        insn(request.BPF_JA, offset=11),
        insn(request.BPF_JLT_IMM, 6, offset=28, immediate=9),
        insn(request.BPF_MOV64_REG, 0, 0),
        insn(request.BPF_MOV64_REG, 0, 0),
        insn(request.BPF_MOV64_REG, 0, 0),
        insn(request.BPF_MOV64_REG, 0, 0),
        insn(request.BPF_CALL, immediate=request.BPF_FUNC_KTIME_GET_NS),
        insn(request.BPF_ADD64_IMM, 9, immediate=8),
        insn(request.BPF_ADD64_IMM, 6, immediate=-8),
        insn(request.BPF_LDX_DW, 1, request.BPF_REG_FP, offset=-32),
        insn(request.BPF_LDX_W, 2, request.BPF_REG_FP, offset=-24),
        insn(request.BPF_JMP32_JEQ, 2, offset=14, immediate=1),
        insn(request.BPF_MOV64_REG, 2, 1),
        insn(request.BPF_LDDW, 3, immediate=-16843009),
        insn(0, immediate=-16843010),
        insn(request.BPF_ADD64_REG, 2, 3),
        insn(request.BPF_XOR64_IMM, 1, immediate=-1),
        insn(0x5f, 1, 2),
        insn(0x5f, 1, 8),
        insn(request.BPF_JEQ_IMM, 1, offset=-19),
        insn(request.BPF_EXIT),
    ))
    owner_id = "sha256:" + "ce" * 32
    owner = {"id": owner_id, "aliases": [relation["function"]],
             "bytes": len(canonical)}
    call = {
        "instruction": 6,
        "descriptor_identities": [
            relation["koperation_descriptor_identity"]],
        "provider_kind": "verified-koperation-leaf",
        "native_fallback": 0,
    }
    program = bytearray(canonical)
    projections = request.project_bounded_koperation_word_scan_loops(
        program, [owner], {owner_id: 0}, [relation], [call],
        "sha256:" + "12" * 32, "sha256:" + "34" * 32)
    self.assertEqual(len(projections), 1)
    self.assertEqual(bytes(program[:8]), insn(request.BPF_JA))
    self.assertEqual(bytes(program[19 * 8:20 * 8]),
                     insn(request.BPF_MOV64_REG, 1, 1))
    self.assertTrue(projections[0][
        "publication_requires_exact_native_control_flow_restoration"])

    for index, unsafe in (
        (1, insn(request.BPF_JLT_IMM, 6, offset=28, immediate=8)),
        (7, insn(request.BPF_ADD64_IMM, 9, immediate=16)),
        (8, insn(request.BPF_ADD64_IMM, 6, immediate=-16)),
        (19, insn(request.BPF_JEQ_IMM, 1, offset=-18))):
      near_miss = bytearray(canonical)
      near_miss[index * 8:(index + 1) * 8] = unsafe
      self.assertEqual(
          request.project_bounded_koperation_word_scan_loops(
              near_miss, [owner], {owner_id: 0}, [relation], [call],
              "sha256:" + "12" * 32, "sha256:" + "34" * 32), [])
    wrong_call = dict(call, descriptor_identities=["sha256:" + "ab" * 32])
    self.assertEqual(
        request.project_bounded_koperation_word_scan_loops(
            bytearray(canonical), [owner], {owner_id: 0}, [relation],
            [wrong_call], "sha256:" + "12" * 32,
            "sha256:" + "34" * 32), [])
    with self.assertRaisesRegex(request.RequestError, "not admissible"):
      request.validate_bounded_koperation_word_scan_loops([
          dict(relation, offset_increment=16)])

  def test_constant_countdown_projection_is_source_bound(self) -> None:
    relation = constant_countdown_fixture()
    self.assertEqual(
        request.validate_constant_countdown_loops([relation]), [relation])
    self.assertEqual(
        successor_image.validate_constant_countdown_loops([relation]),
        [relation])
    malformed = dict(relation, initial_value=0)
    with self.assertRaisesRegex(
        request.RequestError, "sidecar is not admissible"):
      request.validate_constant_countdown_loops([malformed])
    with self.assertRaisesRegex(
        request.RequestError, "sidecar is not admissible"):
      request.validate_constant_countdown_loops([
          dict(relation, body_call_inlined=True)])

    def instruction(opcode: int, destination: int = 0, source: int = 0,
                    offset: int = 0, immediate: int = 0) -> bytes:
      return struct.pack(
          "<BBhi", opcode, destination | source << 4, offset, immediate)

    program = bytearray(b"".join((
        instruction(request.BPF_MOV64_IMM, 9, immediate=-100),
        instruction(request.BPF_MOV64_IMM, 1, immediate=4295000),
        instruction(request.BPF_CALL, immediate=request.BPF_FUNC_KTIME_GET_NS),
        instruction(request.BPF_ADD64_IMM, 9, immediate=1),
        instruction(request.BPF_MOV64_IMM, 1, immediate=1),
        instruction(request.BPF_JEQ_IMM, 9, offset=1),
        instruction(request.BPF_MOV64_IMM, 1),
        instruction(request.BPF_JNE_IMM, 1, offset=-7, immediate=1),
        instruction(request.BPF_EXIT),
    )))
    owner_id = "sha256:" + "fe" * 32
    callee_id = "sha256:" + "fd" * 32
    relocation_id = "sha256:" + "fc" * 32
    owners = [
        {"id": owner_id, "aliases": [relation["function"]],
         "bytes": len(program)},
        {"id": callee_id, "aliases": [relation["body_call_function"]],
         "bytes": 8},
    ]
    calls = [{
        "binding_kind": "generated-component-call-relocation",
        "instruction": 2,
        "relocation_id": relocation_id,
        "target_component_identity": callee_id,
    }]
    entry_offsets = {owner_id: 0, callee_id: len(program)}
    projections = request.project_constant_countdown_loops(
        program, owners, entry_offsets, {owner_id: 0}, calls, [relation], set(),
        "sha256:" + "dc" * 32,
        "sha256:" + "ba" * 32)
    self.assertEqual(len(projections), 1)
    self.assertEqual(projections[0]["countdown_initialization_instruction"], 0)
    self.assertEqual(projections[0]["body_call_instruction"], 2)
    self.assertEqual(projections[0]["backedge_instruction"], 7)
    self.assertEqual(
        bytes(program[7 * 8:8 * 8]),
        instruction(request.BPF_MOV64_REG, 1, 1))
    self.assertTrue(projections[0][
        "publication_requires_exact_native_control_flow_restoration"])
    self.assertEqual(
        projections[0]["body_call_component_identity"], callee_id)
    self.assertEqual(projections[0]["body_call_relocation_id"], relocation_id)

    inline_relation = dict(
        relation,
        body_call_inlined=True,
        body_call_source_instruction_count=2,
        caller_callee_call_count=1,
        enclosing_backedge_instruction_ordinal=7,
        enclosing_backedge_kind="conditional",
        enclosing_backedge_successor_index=1,
        enclosing_cycle=True,
        enclosing_header_instruction_ordinal=1,
        enclosing_loop_block_count=2,
        enclosing_loop_entry_edge_count=1,
        enclosing_loop_exit_edge_count=1,
        enclosing_loop_metadata="llvm.loop",
        enclosing_relation_identity=(
            "llvm-enclosing-cycle:constant_delay:1:7:1:conditional:"
            "blocks=2:entries=1:exits=1"),
        transform="llvm-callsite-always-inline")
    self.assertEqual(
        request.validate_constant_countdown_loops([inline_relation]),
        [inline_relation])
    self.assertEqual(
        successor_image.validate_constant_countdown_loops([inline_relation]),
        [inline_relation])
    canonical_inlined_loop = b"".join((
        instruction(request.BPF_MOV64_IMM, 0),
        instruction(request.BPF_EXIT),
        instruction(request.BPF_EXIT),
    ))
    inlined_program = canonical_inlined_loop
    inline_owners = [
        {"id": owner_id, "aliases": [relation["function"]], "bytes": 16},
        {"id": callee_id, "aliases": [relation["body_call_function"]],
         "bytes": 8},
    ]
    inlinings = request.authenticate_nested_countdown_call_inlinings(
        inlined_program, inline_owners,
        {owner_id: 0, callee_id: 16}, {owner_id: 0, callee_id: 16}, [],
        [inline_relation], "sha256:" + "dc" * 32,
        "sha256:" + "ba" * 32)
    self.assertEqual(len(inlinings), 1)
    self.assertEqual(inlinings[0]["canonical_remaining_direct_call_count"], 0)
    self.assertEqual(inlinings[0]["runtime_semantics"],
                     "exact-inlined-callee-body")
    canonical_inlined_loop = b"".join((
        instruction(request.BPF_MOV64_IMM, 9, immediate=-100),
        instruction(request.BPF_MOV64_IMM, 1, immediate=7),
        instruction(request.BPF_CALL,
                    immediate=request.BPF_FUNC_KTIME_GET_NS),
        instruction(request.BPF_MOV64_REG, 2, 0),
        instruction(request.BPF_ADD64_IMM, 9, immediate=1),
        instruction(request.BPF_MOV64_IMM, 1, immediate=1),
        instruction(request.BPF_JEQ_IMM, 9, offset=1),
        instruction(request.BPF_MOV64_IMM, 1),
        instruction(request.BPF_JNE_IMM, 1, offset=-8, immediate=1),
        instruction(request.BPF_EXIT),
    ))
    inlined_loop = bytearray(canonical_inlined_loop)
    inline_owners[0]["bytes"] = len(inlined_loop)
    inline_offsets = {owner_id: 0, callee_id: len(inlined_loop)}
    inline_projections = request.project_inlined_constant_countdown_loops(
        inlined_loop, inline_owners, inline_offsets, {owner_id: 0},
        [inline_relation], set(), "sha256:" + "dc" * 32,
        "sha256:" + "ba" * 32)
    self.assertEqual(len(inline_projections), 1)
    self.assertEqual(inline_projections[0]["backedge_instruction"], 8)
    self.assertEqual(inline_projections[0]["inlined_body_start_instruction"],
                     1)
    self.assertEqual(inline_projections[0]["inlined_body_end_instruction"], 4)
    self.assertEqual(inline_projections[0]["inlined_body_instruction_count"],
                     3)
    self.assertEqual(inline_projections[0]["body_call_binding_kind"],
                     "llvm-callsite-always-inline")
    self.assertEqual(
        bytes(inlined_loop[8 * 8:9 * 8]),
        instruction(request.BPF_MOV64_REG, 1, 1))
    escaped_loop = bytearray(inlined_loop)
    escaped_loop[8 * 8:9 * 8] = instruction(
        request.BPF_JNE_IMM, 1, offset=-8, immediate=1)
    escaped_loop[1 * 8:2 * 8] = instruction(request.BPF_JA, offset=8)
    self.assertEqual(
        request.project_inlined_constant_countdown_loops(
            escaped_loop, inline_owners, inline_offsets, {owner_id: 0},
            [inline_relation], set(), "sha256:" + "dc" * 32,
            "sha256:" + "ba" * 32), [])
    outer_loop = bytearray(b"".join((
        instruction(request.BPF_MOV64_IMM, 6),
        instruction(request.BPF_MOV64_IMM, 7, immediate=1),
        canonical_inlined_loop[:-8],
        instruction(request.BPF_ADD64_IMM, 6, immediate=1),
        instruction(request.BPF_JLT_IMM, 6, offset=-12, immediate=4),
        instruction(request.BPF_EXIT),
    )))
    inline_owners[0]["bytes"] = len(outer_loop)
    outer_offsets = {owner_id: 0, callee_id: len(outer_loop)}
    outer_inner_projections = \
        request.project_inlined_constant_countdown_loops(
            outer_loop, inline_owners, outer_offsets, {owner_id: 0},
            [inline_relation], set(), "sha256:" + "dc" * 32,
            "sha256:" + "ba" * 32)
    self.assertEqual(len(outer_inner_projections), 1)
    outer_projections = request.project_enclosing_countdown_cycles(
        outer_loop, inline_owners, {owner_id: 0}, [inline_relation],
        outer_inner_projections,
        {outer_inner_projections[0]["backedge_instruction"]},
        "sha256:" + "dc" * 32, "sha256:" + "ba" * 32)
    self.assertEqual(len(outer_projections), 1)
    self.assertEqual(outer_projections[0]["loop_start_instruction"], 1)
    self.assertEqual(outer_projections[0]["backedge_instruction"], 12)
    self.assertEqual(outer_projections[0]["bpf_loop_entry_edge_count"], 1)
    self.assertEqual(outer_projections[0]["bpf_loop_exit_edge_count"], 1)
    self.assertEqual(
        bytes(outer_loop[12 * 8:13 * 8]),
        instruction(request.BPF_MOV64_REG, 6, 6))
    residual_call = b"".join((
        instruction(request.BPF_CALL, source=request.BPF_PSEUDO_CALL,
                    immediate=1),
        instruction(request.BPF_EXIT),
        instruction(request.BPF_EXIT),
    ))
    with self.assertRaisesRegex(
        request.RequestError, "callsite was not inlined"):
      request.authenticate_nested_countdown_call_inlinings(
          residual_call, inline_owners,
          {owner_id: 0, callee_id: 16}, {owner_id: 0, callee_id: 16}, [],
          [inline_relation], "sha256:" + "dc" * 32,
          "sha256:" + "ba" * 32)

    unmatched = bytearray(program)
    unmatched[7 * 8:8 * 8] = instruction(
        request.BPF_JNE_IMM, 1, offset=-7, immediate=1)
    wrong_relation = dict(
        relation, body_call_argument=1,
        identity=(
            "llvm-constant-countdown-call-loop:constant_delay:2:100-1:3:"
            "4->delay_once(1):5:6"))
    self.assertEqual(
        request.project_constant_countdown_loops(
            unmatched, owners, entry_offsets, {owner_id: 0}, calls,
            [wrong_relation], set(),
            "sha256:" + "dc" * 32, "sha256:" + "ba" * 32), [])

    wrong_call = [dict(calls[0], target_component_identity=owner_id)]
    self.assertEqual(
        request.project_constant_countdown_loops(
            unmatched, owners, entry_offsets, {owner_id: 0}, wrong_call,
            [relation], set(),
            "sha256:" + "dc" * 32, "sha256:" + "ba" * 32), [])
    with self.assertRaisesRegex(
        request.RequestError, "call binding is ambiguous"):
      request.project_constant_countdown_loops(
          unmatched, owners, entry_offsets, {owner_id: 0},
          [calls[0], dict(calls[0])], [relation], set(),
          "sha256:" + "dc" * 32,
          "sha256:" + "ba" * 32)

    direct = bytearray(unmatched)
    direct[2 * 8:3 * 8] = instruction(
        request.BPF_CALL, source=request.BPF_PSEUDO_CALL,
        immediate=len(program) // 8 - 3)
    direct_projections = request.project_constant_countdown_loops(
        direct, owners, entry_offsets, {owner_id: 0}, [], [relation], set(),
        "sha256:" + "dc" * 32, "sha256:" + "ba" * 32)
    self.assertEqual(len(direct_projections), 1)
    self.assertEqual(
        direct_projections[0]["body_call_binding_kind"],
        "packed-bpf-pseudo-component-call")
    self.assertIsNone(direct_projections[0]["body_call_relocation_id"])

  def test_loaded_scalar_pointer_offset_projection_is_llvm_bound(self) -> None:
    relation = scalar_pointer_offset_fixture()
    self.assertEqual(
        request.validate_scalar_pointer_offsets([relation]), [relation])
    self.assertEqual(
        successor_image.validate_scalar_pointer_offsets([relation]),
        [relation])
    malformed = dict(relation, scalar_bits=32)
    with self.assertRaisesRegex(
        request.RequestError, "sidecar is not admissible"):
      request.validate_scalar_pointer_offsets([malformed])

    owner_id = "sha256:" + "91" * 32
    original = struct.pack("<BBhi", request.BPF_LDX_DW, 6 | 2 << 4, 0, 0)
    program = bytearray(b"".join((
        original,
        struct.pack("<BBhi", request.BPF_LDDW, 1, 0, 0),
        bytes(8),
        struct.pack("<BBhi", request.BPF_ADD64_REG, 6 | 1 << 4, 0, 0),
        struct.pack("<BBhi", request.BPF_LDX_W, 0 | 6 << 4, 0, 0),
        struct.pack("<BBhi", request.BPF_EXIT, 0, 0, 0),
    )))
    projections = request.project_scalar_pointer_offsets(
        program,
        [{"id": owner_id, "aliases": ["offset_pointer"],
          "arena_offset": 0, "bytes": len(program)}],
        {owner_id: 0},
        [{"place": 0, "owner_component_identity": owner_id,
          "destination_register": 6, "source_register": 2,
          "original_instruction": original}],
        [relation], "sha256:" + "92" * 32, "sha256:" + "93" * 32)
    self.assertEqual(len(projections), 1)
    self.assertEqual(projections[0]["instruction"], 0)
    self.assertEqual(
        bytes(program[:8]),
        struct.pack("<BBhi", request.BPF_MOV64_IMM, 6, 0, 0))
    self.assertTrue(projections[0][
        "publication_requires_identity_bound_native_scalar_load_restoration"])

  def test_masked_pointer_index_projection_is_llvm_bound(self) -> None:
    relation = masked_pointer_index_fixture()
    self.assertEqual(
        request.validate_masked_pointer_indices([relation]), [relation])
    self.assertEqual(
        successor_image.validate_masked_pointer_indices([relation]),
        [relation])
    malformed = dict(relation, count_bits=64)
    with self.assertRaisesRegex(
        request.RequestError, "sidecar is not admissible"):
      request.validate_masked_pointer_indices([malformed])

    def instruction(opcode: int, destination: int = 0, source: int = 0,
                    offset: int = 0, immediate: int = 0) -> bytes:
      return struct.pack(
          "<BBhi", opcode, destination | source << 4, offset, immediate)

    owner_id = "sha256:" + "bc" * 32
    original_load = instruction(request.BPF_LDX_DW, 8, 7, offset=8)
    program = bytearray(b"".join((
        instruction(request.BPF_MOV64_REG, 7, 1),
        instruction(request.BPF_MOV64_REG, 8, 7),
        instruction(request.BPF_MUL64_IMM, 2, immediate=24),
        instruction(request.BPF_MOV64_REG, 3, 8),
        instruction(request.BPF_ADD64_REG, 3, 2),
        instruction(request.BPF_LDX_DW, 0, 3),
        instruction(request.BPF_EXIT),
    )))
    pointer_load_id = "sha256:" + "de" * 32
    projections = request.project_masked_pointer_indices(
        program,
        [{"id": owner_id, "aliases": [relation["function"]],
          "bytes": len(program)}],
        {owner_id: 0},
        [{"owner_component_identity": owner_id, "instruction": 1,
          "identity": pointer_load_id,
          "original_bpf_instruction": original_load.hex()}],
        [relation], "sha256:" + "f0" * 32,
        "sha256:" + "12" * 32)
    self.assertEqual(len(projections), 1)
    self.assertEqual(projections[0]["pointer_load_identity"], pointer_load_id)
    self.assertEqual(projections[0]["pointer_add_instruction"], 4)
    self.assertEqual(projections[0]["scaled_index_instruction"], 2)
    self.assertEqual(
        bytes(program[2 * 8:3 * 8]),
        instruction(request.BPF_MOV64_IMM, 2))
    self.assertTrue(projections[0][
        "publication_requires_exact_native_index_restoration"])

    unmatched = dict(
        relation, base_pointer_field_offset_bytes=16,
        identity=(
            f"llvm-masked-pointer-index:{relation['function']}:arg0:3@0:"
            "8@16:5:6:9:10:24"))
    unprojected = bytearray(program)
    unprojected[2 * 8:3 * 8] = instruction(
        request.BPF_MUL64_IMM, 2, immediate=24)
    self.assertEqual(
        request.project_masked_pointer_indices(
            unprojected,
            [{"id": owner_id, "aliases": [relation["function"]],
              "bytes": len(unprojected)}],
            {owner_id: 0},
            [{"owner_component_identity": owner_id, "instruction": 1,
              "identity": pointer_load_id,
              "original_bpf_instruction": original_load.hex()}],
            [unmatched], "sha256:" + "f0" * 32,
            "sha256:" + "12" * 32), [])

  def test_successor_terminal_effect_sidecar_optional_and_bounded(self) -> None:
    _, _, _, _, _, relation = terminal_fixture()

    def numbered(index: int) -> dict:
      caller = f"terminal_component_{index:02d}"
      record = dict(relation, caller_function=caller)
      record["identity"] = (
          "llvm-terminal-effect-call:" + caller + ":1:2->" +
          record["callee_function"] + ":3:" +
          record["descriptor_identity"])
      return record

    self.assertEqual(successor_image.validate_terminal_effect_calls([]), [])
    maximum = [numbered(index) for index in range(
        successor_image.MAX_TERMINAL_EFFECT_CALLS)]
    self.assertEqual(
        successor_image.validate_terminal_effect_calls(maximum), maximum)
    with self.assertRaisesRegex(
        successor_image.ImageError, "sidecar is incomplete"):
      successor_image.validate_terminal_effect_calls(
          maximum + [numbered(len(maximum))])
    overflow = dict(
        numbered(0), kfunc_btf_id=1 << 32, payload=1 << 32)
    with self.assertRaisesRegex(
        successor_image.ImageError, "sidecar is not admissible"):
      successor_image.validate_terminal_effect_calls([overflow])

  def test_terminal_pair_preserves_shared_ordinary_effect_sites(self) -> None:
    canonical, _, _, _, _, relation = terminal_fixture()
    ordinary = b"".join((
        struct.pack("<BBhi", request.BPF_CALL,
                    request.BPF_PSEUDO_CALL << 4, 0, -1),
        struct.pack("<BBhi", request.BPF_EXIT, 0, 0, 0),
    ))
    program = bytearray(canonical + bytes(8) + ordinary)
    before_bytes = len(program)
    terminal_sequence = request.bind_terminal_effect_koperation_pair(
        program, 0, 0, 24, relation["kfunc_btf_id"], relation["payload"])
    self.assertEqual(len(program), before_bytes)
    self.assertEqual(bytes(program[:24]), terminal_sequence)
    self.assertEqual(bytes(program[24:]), ordinary)
    self.assertNotIn(bytes([request.BPF_EXIT]), terminal_sequence)
    self.assertEqual(
        struct.unpack_from("<BBhi", terminal_sequence, 8),
        (request.BPF_CALL, request.BPF_PSEUDO_KOP_CALL << 4, 0,
         relation["kfunc_btf_id"] - (1 << 32)))
    self.assertEqual(
        struct.unpack_from("<BBhi", terminal_sequence, 16),
        (request.BPF_JA, 0, -3, 0))
    source = (ROOT / "tools/component-gen/target_upstream_jit_request.py").read_text()
    self.assertNotIn("verifier_noreturn_self_loop_specializations", source)

  def test_terminal_pair_mismatches_and_abi_bounds_fail_closed(self) -> None:
    canonical, _, _, _, _, relation = terminal_fixture()
    program = bytearray(canonical + bytes(8))
    sequence = request.bind_terminal_effect_koperation_pair(
        program, 0, 0, 24, relation["kfunc_btf_id"], relation["payload"])
    record = {
        "sidecar_instruction": 0,
        "call_instruction": 1,
        "native_backedge_instruction": 2,
        "native_backedge_target_instruction": 0,
        "terminal_kfunc_btf_id": relation["kfunc_btf_id"],
        "terminal_payload": relation["payload"],
        "terminal_koperation_sequence_bpf_hex": sequence.hex(),
        "terminal_koperation_sequence_sha256":
            request.source_component.sha256_bytes(sequence),
        "semantics_preserving": True,
        "projected_bytes_executable": True,
        "publication_retains_terminal_sequence": True,
        "native_fallback": 0,
    }
    self.assertEqual(
        request.validate_terminal_koperation_pairs(bytes(program), [record], []),
        (relation["kfunc_btf_id"], relation["payload"], [1]))
    ordinary = struct.pack("<BBhi", request.BPF_EXIT, 0, 0, 0)
    self.assertEqual(
        request.validate_terminal_koperation_pairs(ordinary, [], []),
        (0, 0, []))
    for malformed in (
        dict(record, terminal_payload=relation["payload"] + 1),
        dict(record, call_instruction=0),
        dict(record, semantics_preserving=False),
        dict(record, publication_requires_backedge_restoration=True),
    ):
      with self.assertRaises(request.RequestError):
        request.validate_terminal_koperation_pairs(
            bytes(program), [malformed], [])
    changed = bytearray(program)
    changed[-1] ^= 1
    with self.assertRaisesRegex(request.RequestError, "sequence bytes differ"):
      request.validate_terminal_koperation_pairs(bytes(changed), [record], [])
    with self.assertRaisesRegex(request.RequestError, "indices overlap"):
      request.validate_terminal_koperation_pairs(bytes(program), [record], [0])
    for unlisted in (
        request.terminal_koperation_sidecar(relation["payload"]),
        struct.pack(
            "<BBhi", request.BPF_CALL,
            request.BPF_PSEUDO_KOP_CALL << 4, 0,
            relation["kfunc_btf_id"] - (1 << 32)),
    ):
      with self.assertRaisesRegex(
          request.RequestError,
          "unlisted terminal KOperation pseudo-instruction"):
        request.validate_terminal_koperation_pairs(ordinary + unlisted, [], [])
      with self.assertRaisesRegex(
          request.RequestError,
          "unlisted terminal KOperation pseudo-instruction"):
        request.validate_terminal_koperation_pairs(
            bytes(program) + unlisted, [record], [])

    maximum = bytearray()
    records = []
    for index in range(request.MAX_TERMINAL_KOP_PAIRS):
      sidecar = len(maximum) // 8
      maximum.extend(sequence)
      records.append(dict(record, sidecar_instruction=sidecar,
                          call_instruction=sidecar + 1,
                          native_backedge_instruction=sidecar + 2,
                          native_backedge_target_instruction=sidecar,
                          terminal_koperation_sequence_bpf_hex=
                              sequence.hex()))
    self.assertEqual(len(request.validate_terminal_koperation_pairs(
        bytes(maximum), records, [])[2]), request.MAX_TERMINAL_KOP_PAIRS)
    maximum.extend(sequence)
    records.append(dict(record,
                        sidecar_instruction=request.MAX_TERMINAL_KOP_PAIRS * 3,
                        call_instruction=request.MAX_TERMINAL_KOP_PAIRS * 3 + 1,
                        native_backedge_instruction=
                            request.MAX_TERMINAL_KOP_PAIRS * 3 + 2,
                        native_backedge_target_instruction=
                            request.MAX_TERMINAL_KOP_PAIRS * 3))
    with self.assertRaisesRegex(request.RequestError, "closure is incomplete"):
      request.validate_terminal_koperation_pairs(bytes(maximum), records, [])
    with self.assertRaisesRegex(
        request.RequestError, "escapes its canonical component"):
      request.bind_terminal_effect_koperation_pair(
          bytearray(canonical + bytes(8)), 0, 0, 24,
          relation["kfunc_btf_id"], relation["payload"] + 1)

  def test_compiler_barrier_kop_channel_recognized_by_completeness_net(self) -> None:
    # A KOP pseudo-instruction pair that belongs to neither a terminal pair
    # nor the bounded-memset pair is admitted only through the dedicated
    # compiler-barrier channel.  Listing its KOP_CALL index recognizes it;
    # leaving it unlisted still trips the completeness net, and a malformed
    # index is rejected fail-closed.
    sequence = request.compiler_barrier_koperation_sequence(
        0, 0, 27632, request.COMPILER_BARRIER_PAYLOAD)
    program = bytearray(sequence + struct.pack(
        "<BBhi", request.BPF_EXIT, 0, 0, 0))
    self.assertEqual(len(sequence), 24)
    self.assertEqual(len(program), 32)
    # The pair's KOP_CALL is instruction 1; listing it passes the net.
    self.assertEqual(
        request.validate_terminal_koperation_pairs(
            bytes(program), [], [], [], [1]),
        (0, 0, []))
    # Unlisted, the same bytes are an unlisted KOperation pseudo-instruction.
    with self.assertRaisesRegex(
            request.RequestError,
            "unlisted terminal KOperation pseudo-instruction"):
      request.validate_terminal_koperation_pairs(
          bytes(program), [], [], [], [])
    # An out-of-range or duplicated index is ambiguous, not dropped silently.
    for malformed in ([7], [1, 1]):
      with self.assertRaisesRegex(
              request.RequestError,
              "compiler-barrier KOperation indices are ambiguous"):
        request.validate_terminal_koperation_pairs(
            bytes(program), [], [], [], malformed)

  def test_terminal_sink_maps_to_one_exact_native_backedge(self) -> None:
    relation = terminal_sink_fixture()
    self.assertEqual(request.validate_terminal_sink_loops([relation]),
                     [relation])
    self.assertEqual(successor_image.validate_terminal_sink_loops([relation]),
                     [relation])
    with self.assertRaisesRegex(
        request.RequestError, "sidecar is not admissible"):
      request.validate_terminal_sink_loops([
          dict(relation, sink_exit_edge_count=1)])

    def instruction(opcode: int, destination: int = 0, source: int = 0,
                    offset: int = 0, immediate: int = 0) -> bytes:
      return struct.pack(
          "<BBhi", opcode, destination | source << 4, offset, immediate)

    canonical = b"".join((
        instruction(request.BPF_MOV64_IMM, 0),
        instruction(request.BPF_JA),
        instruction(request.BPF_CALL,
                    immediate=request.BPF_FUNC_KTIME_GET_NS),
        instruction(request.BPF_JEQ_IMM, 0, offset=1),
        instruction(request.BPF_MOV64_IMM, 1, immediate=1),
        instruction(request.BPF_MOV64_IMM, 1, immediate=2),
        instruction(request.BPF_JA, offset=-5),
    ))
    self.assertEqual(request.bpf_terminal_sink_backedges(canonical), [{
        "backedge": 6,
        "target": 2,
        "entry_edge_count": 1,
        "loop_instruction_count": 5,
    }])
    program = bytearray(canonical + bytes(24))
    bindings = request.bind_terminal_sink_koperation_sequences(
        program, canonical, 0, len(program), [len(canonical)], [relation])
    self.assertEqual(len(bindings), 1)
    binding = bindings[0]
    sequence = bytes.fromhex(
        binding["terminal_koperation_sequence_bpf_hex"])
    record = {
        "sidecar_instruction": binding["terminal_sidecar_instruction"],
        "call_instruction": binding["terminal_call_instruction"],
        "native_backedge_instruction":
            binding["terminal_native_backedge_instruction"],
        "native_backedge_target_instruction":
            binding["terminal_native_backedge_target_instruction"],
        "terminal_kfunc_btf_id": relation["kfunc_btf_id"],
        "terminal_payload": relation["payload"],
        "terminal_koperation_sequence_bpf_hex": sequence.hex(),
        "terminal_koperation_sequence_sha256":
            request.source_component.sha256_bytes(sequence),
        "semantics_preserving": True,
        "projected_bytes_executable": True,
        "publication_retains_terminal_sequence": True,
        "native_fallback": 0,
    }
    self.assertEqual(
        request.validate_terminal_koperation_pairs(
            bytes(program), [record], []),
        (relation["kfunc_btf_id"], relation["payload"],
         [binding["terminal_call_instruction"]]))
    bypass = bytearray(program)
    bypass[:8] = instruction(
        request.BPF_JA,
        offset=binding["terminal_native_backedge_instruction"] - 1)
    with self.assertRaisesRegex(
        request.RequestError, "continuation is bypassed"):
      request.validate_terminal_koperation_pairs(bytes(bypass), [record], [])

    component_id = "sha256:" + "12" * 32
    provenance = {
        "bounded_byte_scan_loops": [],
        "bounded_scalar_address_offsets": [],
        "constant_countdown_loops": [],
        "koperation_induction_loops": [],
        "llvm_sha256": "sha256:" + "56" * 32,
        "masked_pointer_indices": [],
        "pointer_traversal_loops": [],
        "quiescent_retry_chunks": [],
        "read_consistency_retry_loops": [],
        "read_only_pointer_returns": [],
        "records": [],
        "scalar_pointer_offsets": [],
        "sidecar_sha256": "sha256:" + "34" * 32,
        "terminal_effect_calls": [],
        "terminal_sink_loops": [relation],
        "typed_aggregate_copies": [],
        "typed_aggregate_call_outputs": [],
    }
    symbols = [{
        "id": component_id,
        "name": relation["function"],
        "arena": "successor-code",
        "arena_offset": 0,
        "bytes": len(canonical),
        "symbol_type": request.STT_FUNC,
        "bind": 1,
        "donor_resource": False,
    }]
    packed, metadata = request.pack_program(
        canonical, symbols, [], [], {}, {}, [], [], [], [], [], b"\0",
        0xffffffff90000000, 4096, set(), set(), {}, set(), [], [], [],
        provenance, 0, 0, relation["function"])
    terminal_records = metadata["terminal_effect_koperation_pairs"]
    self.assertEqual(len(terminal_records), 1)
    packaged = terminal_records[0]
    self.assertEqual(packaged["terminal_binding_kind"],
                     "llvm-terminal-sink-backedge")
    self.assertEqual(packaged["source_relation"], relation)
    self.assertEqual(packaged["native_backedge_target_instruction"],
                     metadata["component_layout"][0]["body_instruction"] + 2)
    self.assertEqual(
        request.validate_terminal_koperation_pairs(
            packed, terminal_records, []),
        (relation["kfunc_btf_id"], relation["payload"],
         [packaged["call_instruction"]]))

  def test_read_consistency_retry_maps_only_retry_edge_to_terminal_pair(
      self) -> None:
    relation = read_consistency_retry_fixture()
    self.assertEqual(
        request.validate_read_consistency_retry_loops([relation]),
        [relation])
    self.assertEqual(
        successor_image.validate_read_consistency_retry_loops([relation]),
        [relation])
    with self.assertRaisesRegex(
        request.RequestError, "sidecar is not admissible"):
      request.validate_read_consistency_retry_loops([
          dict(relation, non_stack_store_count=1)])

    def instruction(opcode: int, destination: int = 0, source: int = 0,
                    offset: int = 0, immediate: int = 0) -> bytes:
      return struct.pack(
          "<BBhi", opcode, destination | source << 4, offset, immediate)

    canonical = b"".join((
        instruction(request.BPF_JA, offset=4),
        instruction(request.BPF_MOV64_IMM, destination=3, immediate=1),
        instruction(request.BPF_JEQ_IMM, destination=1,
                    offset=5, immediate=0),
        instruction(request.BPF_JNE_IMM, destination=0,
                    offset=1, immediate=0),
        instruction(request.BPF_EXIT),
        instruction(request.BPF_MOV64_IMM, destination=2, immediate=1),
        instruction(request.BPF_JNE_IMM, destination=2,
                    offset=-6, immediate=0),
        instruction(request.BPF_JA, offset=-7),
        instruction(request.BPF_EXIT),
    ))
    self.assertEqual(
        request.bpf_read_consistency_retry_backedges(canonical), [{
            "gate": 3,
            "target": 5,
            "entry_edge_count": 1,
            "exit_edge_count": 2,
            "loop_instruction_count": 6,
        }])
    program = bytearray(canonical + bytes(24))
    bindings = request.bind_read_consistency_retry_koperation_sequences(
        program, canonical, 0, len(program), [len(canonical)], [relation])
    self.assertEqual(len(bindings), 1)
    binding = bindings[0]
    sequence = bytes.fromhex(
        binding["terminal_koperation_sequence_bpf_hex"])
    record = {
        "sidecar_instruction": binding["terminal_sidecar_instruction"],
        "call_instruction": binding["terminal_call_instruction"],
        "native_backedge_instruction":
            binding["terminal_native_backedge_instruction"],
        "native_backedge_target_instruction":
            binding["terminal_native_backedge_target_instruction"],
        "terminal_kfunc_btf_id": relation["kfunc_btf_id"],
        "terminal_payload": relation["payload"],
        "terminal_koperation_sequence_bpf_hex": sequence.hex(),
        "terminal_koperation_sequence_sha256":
            request.source_component.sha256_bytes(sequence),
        "semantics_preserving": True,
        "projected_bytes_executable": True,
        "publication_retains_terminal_sequence": True,
        "native_fallback": 0,
    }
    self.assertEqual(
        request.validate_terminal_koperation_pairs(
            bytes(program), [record], []),
        (relation["kfunc_btf_id"], relation["payload"],
         [binding["terminal_call_instruction"]]))
    opcode, registers, offset, immediate = struct.unpack_from(
        "<BBhi", program, binding["canonical_retry_gate_instruction"] * 8)
    self.assertEqual(
        (opcode, registers, offset, immediate),
        (request.BPF_JNE_IMM, 0, 5, 0))

    component_id = "sha256:" + "13" * 32
    provenance = {
        "bounded_byte_scan_loops": [],
        "bounded_scalar_address_offsets": [],
        "constant_countdown_loops": [],
        "koperation_induction_loops": [],
        "llvm_sha256": "sha256:" + "57" * 32,
        "masked_pointer_indices": [],
        "pointer_traversal_loops": [],
        "quiescent_retry_chunks": [],
        "read_consistency_retry_loops": [relation],
        "read_only_pointer_returns": [],
        "records": [],
        "scalar_pointer_offsets": [],
        "sidecar_sha256": "sha256:" + "35" * 32,
        "terminal_effect_calls": [],
        "typed_aggregate_copies": [],
        "typed_aggregate_call_outputs": [],
        "terminal_sink_loops": [],
    }
    symbols = [{
        "id": component_id,
        "name": relation["function"],
        "arena": "successor-code",
        "arena_offset": 0,
        "bytes": len(canonical),
        "symbol_type": request.STT_FUNC,
        "bind": 1,
        "donor_resource": False,
    }]
    packed, metadata = request.pack_program(
        canonical, symbols, [], [], {}, {}, [], [], [], [], [], b"\0",
        0xffffffff90000000, 4096, set(), set(), {}, set(), [], [], [],
        provenance, 0, 0, relation["function"])
    terminal_records = metadata["terminal_effect_koperation_pairs"]
    self.assertEqual(len(terminal_records), 1)
    packaged = terminal_records[0]
    self.assertEqual(
        packaged["terminal_binding_kind"],
        "llvm-read-consistency-retry-backedge")
    self.assertEqual(packaged["source_relation"], relation)
    self.assertEqual(
        packaged["native_backedge_target_instruction"],
        metadata["component_layout"][0]["body_instruction"] + 5)
    self.assertEqual(
        request.validate_terminal_koperation_pairs(
            packed, terminal_records, []),
        (relation["kfunc_btf_id"], relation["payload"],
         [packaged["call_instruction"]]))

  def test_void_return_projection_uses_one_local_scalar_stub(self) -> None:
    def instruction(opcode: int, destination: int = 0, source: int = 0,
                    offset: int = 0, immediate: int = 0) -> bytes:
      return struct.pack(
          "<BBhi", opcode, destination | source << 4, offset, immediate)

    original = b"".join((
        instruction(request.BPF_MOV64_IMM, destination=0, immediate=9),
        instruction(request.BPF_JEQ_IMM, destination=0,
                    offset=2, immediate=0),
        instruction(request.BPF_LDDW, destination=1, immediate=7),
        instruction(0, immediate=11),
        instruction(request.BPF_EXIT),
        instruction(request.BPF_MOV64_IMM, destination=0, immediate=3),
        instruction(request.BPF_EXIT),
    ))
    program = bytearray(original)
    exits = request.verifier_void_return_exit_places(
        program, 0, len(program))
    self.assertEqual(exits, [32, 48])
    stub = request.append_verifier_void_return_stub(program)
    component_end = len(program)
    for place in exits:
      displacement = request.bind_verifier_void_return_stub(
          program, place, stub, 0, component_end)
      opcode, registers, offset, immediate = struct.unpack_from(
          "<BBhi", program, place)
      self.assertEqual((opcode, registers, immediate),
                       (request.BPF_JA, 0, 0))
      self.assertEqual(offset, displacement)
      self.assertEqual(place // 8 + 1 + offset, stub // 8)
    self.assertEqual(program[stub:], b"".join((
        instruction(request.BPF_MOV64_IMM, destination=0, immediate=0),
        instruction(request.BPF_EXIT),
    )))

    loop = bytearray(instruction(request.BPF_JA, offset=-1))
    self.assertEqual(
        request.verifier_void_return_exit_places(loop, 0, len(loop)), [])
    with self.assertRaisesRegex(
        request.RequestError, "malformed LDDW"):
      malformed_lddw = bytearray(
          instruction(request.BPF_LDDW) + instruction(request.BPF_EXIT))
      request.verifier_void_return_exit_places(
          malformed_lddw, 0, len(malformed_lddw))
    with self.assertRaisesRegex(
        request.RequestError, "branch escapes"):
      escaped = bytearray(instruction(request.BPF_JA, offset=1))
      request.verifier_void_return_exit_places(escaped, 0, len(escaped))
    with self.assertRaisesRegex(
        request.RequestError, "source exit is not canonical"):
      malformed_exit = bytearray(
          instruction(request.BPF_EXIT, destination=1))
      request.verifier_void_return_exit_places(
          malformed_exit, 0, len(malformed_exit))
    with self.assertRaisesRegex(
        request.RequestError, "not instruction aligned"):
      request.append_verifier_void_return_stub(bytearray(b"x"))
    oversized = bytearray(((1 << 15) + 2) * 8)
    oversized[:8] = instruction(request.BPF_EXIT)
    oversized_stub = request.append_verifier_void_return_stub(oversized)
    with self.assertRaisesRegex(
        request.RequestError, "exceeds BPF jump range"):
      request.bind_verifier_void_return_stub(
          oversized, 0, oversized_stub, 0, len(oversized))

  def test_retry_projection_requires_verified_scalar_koperation_result(
      self) -> None:
    descriptor = "sha256:test-descriptor"
    provider = "sha256:test-provider"
    binding = {
        "binding_kind": "generated-compiler-call-relocation",
        "provider_kind": "verified-koperation-leaf",
        "provider_id": provider,
        "descriptor_identities": [descriptor],
        "relocation_id": "sha256:test-relocation",
        "portal_identity": "sha256:test-portal",
        "native_fallback": 0,
    }
    semantics = {
        provider: {
            "descriptor_identity": descriptor,
            "abi": "direct",
            "qualifiers": "sideeffect",
            "signature": "i8(ptr,i64,ptr)",
        },
    }
    self.assertEqual(
        request.verified_koperation_retry_result(binding, semantics),
        ("i8", 255, descriptor))

    for update in (
        {"binding_kind": "generated-component-call-relocation"},
        {"provider_kind": "native-function"},
        {"provider_id": []},
        {"provider_id": ""},
        {"relocation_id": ""},
        {"portal_identity": ""},
        {"descriptor_identities": [""]},
        {"descriptor_identities": ["sha256:different"]},
        {"descriptor_identities": [descriptor, "sha256:extra"]},
        {"native_fallback": 1},
    ):
      rejected = dict(binding)
      rejected.update(update)
      self.assertIsNone(
          request.verified_koperation_retry_result(rejected, semantics))
    for update in (
        {"abi": "sret"},
        {"qualifiers": "readnone"},
        {"signature": "i1(ptr,i64,ptr)"},
        {"signature": "i16(ptr,i64,ptr)"},
        {"signature": "i32(ptr,i64,ptr)"},
        {"signature": "ptr(ptr,i64,ptr)"},
    ):
      rejected_semantics = {provider: dict(semantics[provider])}
      rejected_semantics[provider].update(update)
      self.assertIsNone(request.verified_koperation_retry_result(
          binding, rejected_semantics))

  def test_verified_koperation_retry_latch_is_exact(self) -> None:
    def instruction(opcode: int, destination: int = 0, source: int = 0,
                    offset: int = 0, immediate: int = 0) -> bytes:
      return struct.pack(
          "<BBhi", opcode, destination | source << 4, offset, immediate)

    binding = {
        "relocation_id": "sha256:test-relocation",
        "portal_identity": "sha256:test-portal",
        "provider_id": "sha256:test-provider",
    }
    retry = (binding, "i8", 255, "sha256:test-descriptor")
    base = 100
    body = b"".join((
        instruction(request.BPF_CALL,
                    immediate=request.BPF_FUNC_KTIME_GET_NS),
        instruction(request.BPF_AND64_IMM, immediate=255),
        instruction(request.BPF_JNE_IMM, offset=-3),
        instruction(request.BPF_EXIT),
    ))
    self.assertEqual(
        request.verified_koperation_result_retry_latch(
            body, 2, base, {base: retry}),
        retry)

    malformed = (
        instruction(request.BPF_CALL, immediate=6),
        instruction(request.BPF_AND64_IMM, destination=1, immediate=255),
        instruction(request.BPF_AND64_IMM, immediate=1),
        instruction(request.BPF_JEQ_IMM, offset=-3),
        instruction(request.BPF_JNE_IMM, destination=1, offset=-3),
        instruction(request.BPF_JNE_IMM, offset=-3, immediate=1),
        instruction(request.BPF_JNE_IMM, offset=1),
        instruction(request.BPF_JNE_IMM, offset=-4),
    )
    replacements = (0, 8, 8, 16, 16, 16, 16, 16)
    for replacement, offset in zip(malformed, replacements):
      candidate = bytearray(body)
      candidate[offset:offset + 8] = replacement
      self.assertIsNone(
          request.verified_koperation_result_retry_latch(
              bytes(candidate), 2, base, {base: retry}))
    self.assertIsNone(request.verified_koperation_result_retry_latch(
        body, 2, base, {}))

  def test_verified_koperation_sret_retry_latch_is_exact(self) -> None:
    def instruction(opcode: int, destination: int = 0, source: int = 0,
                    offset: int = 0, immediate: int = 0) -> bytes:
      return struct.pack(
          "<BBhi", opcode, destination | source << 4, offset, immediate)

    descriptor = "sha256:test-descriptor"
    provider = "sha256:test-provider"
    binding = {
        "binding_kind": "generated-compiler-call-relocation",
        "provider_kind": "verified-koperation-leaf",
        "provider_id": provider,
        "descriptor_identities": [descriptor],
        "relocation_id": "sha256:test-relocation",
        "portal_identity": "sha256:test-portal",
        "native_fallback": 0,
    }
    semantics = {
        provider: {
            "descriptor_identity": descriptor,
            "abi": "direct",
            "qualifiers": "sideeffect",
            "signature": "sret:{ i8, i32 }(ptr,i32,ptr,i32)",
        },
    }
    result = (binding, "sret:{ i8, i32 }", 255, descriptor)
    self.assertEqual(
        request.verified_koperation_sret_retry_result(binding, semantics),
        result[1:])

    base = 100
    body = b"".join((
        instruction(request.BPF_MOV64_REG, 1, 10),
        instruction(request.BPF_ADD64_IMM, 1, immediate=-8),
        instruction(request.BPF_MOV64_REG, 2, 8),
        instruction(request.BPF_MOV64_REG, 4, 8),
        instruction(request.BPF_CALL,
                    immediate=request.BPF_FUNC_KTIME_GET_NS),
        instruction(request.BPF_LDX_B, 1, 10, -8),
        instruction(request.BPF_JNE_IMM, 1, offset=-7),
        instruction(request.BPF_EXIT),
    ))
    self.assertEqual(
        request.verified_koperation_sret_result_retry_latch(
            body, 6, base, {base + 4: result}),
        (*result, 0, -8, 0))
    self.assertIsNone(
        request.verified_koperation_sret_result_retry_latch(
            body, 6, base, {}))

    malformed = (
        (4, instruction(request.BPF_CALL, immediate=6)),
        (5, instruction(request.BPF_LDX_W, 1, 10, -8)),
        (5, instruction(request.BPF_LDX_B, 1, 9, -8)),
        (5, instruction(request.BPF_LDX_B, 1, 10, -16)),
        (6, instruction(request.BPF_JNE_IMM, 2, offset=-7)),
        (6, instruction(request.BPF_JNE_IMM, 1, offset=1)),
    )
    for index, replacement in malformed:
      candidate = bytearray(body)
      candidate[index * 8:(index + 1) * 8] = replacement
      self.assertIsNone(
          request.verified_koperation_sret_result_retry_latch(
              bytes(candidate), 6, base, {base + 4: result}))

    for frame_offset in (-4, -10):
      candidate = bytearray(body)
      candidate[8:16] = instruction(
          request.BPF_ADD64_IMM, 1, immediate=frame_offset)
      candidate[5 * 8:6 * 8] = instruction(
          request.BPF_LDX_B, 1, 10, frame_offset)
      self.assertIsNone(
          request.verified_koperation_sret_result_retry_latch(
              bytes(candidate), 6, base, {base + 4: result}))

    call_clobbered = bytearray(body)
    call_clobbered[3 * 8:4 * 8] = instruction(
        request.BPF_CALL, immediate=request.BPF_FUNC_KTIME_GET_NS)
    self.assertIsNone(
        request.verified_koperation_sret_result_retry_latch(
            bytes(call_clobbered), 6, base, {base + 4: result}))

    bypassed_setup = b"".join((
        instruction(request.BPF_JEQ_IMM, offset=2),
        instruction(request.BPF_MOV64_REG, 1, 10),
        instruction(request.BPF_ADD64_IMM, 1, immediate=-8),
        instruction(request.BPF_MOV64_REG, 2, 8),
        instruction(request.BPF_MOV64_REG, 4, 8),
        instruction(request.BPF_CALL,
                    immediate=request.BPF_FUNC_KTIME_GET_NS),
        instruction(request.BPF_LDX_B, 1, 10, -8),
        instruction(request.BPF_JNE_IMM, 1, offset=-8),
        instruction(request.BPF_EXIT),
    ))
    self.assertIsNone(
        request.verified_koperation_sret_result_retry_latch(
            bypassed_setup, 7, base, {base + 5: result}))

    for update in (
        {"signature": "i8(ptr,i32,ptr,i32)"},
        {"signature": "sret:{ i8 }(ptr,i32,ptr,i32)"},
        {"signature": "sret:{ i8, ptr }(ptr,i32,ptr,i32)"},
        {"signature": "sret:{ i32, i8 }(ptr,i32,ptr,i32)"},
        {"signature": "sret:{ i8, float }(ptr,i32,ptr,i32)"},
        {"abi": "sret"},
        {"qualifiers": "readnone"},
        {"descriptor_identity": "sha256:different"},
    ):
      rejected_semantics = {provider: dict(semantics[provider])}
      rejected_semantics[provider].update(update)
      self.assertIsNone(request.verified_koperation_sret_retry_result(
          binding, rejected_semantics))

  def test_mutable_retry_countdown_is_exact_and_dominated(self) -> None:
    def instruction(opcode: int, destination: int = 0, source: int = 0,
                    offset: int = 0, immediate: int = 0) -> bytes:
      return struct.pack(
          "<BBhi", opcode, destination | source << 4, offset, immediate)

    tail = (
        instruction(request.BPF_MOV64_REG, 1, 9),
        instruction(request.BPF_ADD64_IMM, 1, immediate=-1),
        instruction(request.BPF_LSH64_IMM, 9, immediate=32),
        instruction(request.BPF_MOV64_REG, 2, 9),
        instruction(request.BPF_RSH64_IMM, 2, immediate=32),
        instruction(request.BPF_JNE_IMM, 2, offset=1),
        instruction(request.BPF_MOV64_IMM, 1),
        instruction(request.BPF_MOV64_REG, 9, 1),
        instruction(request.BPF_JNE_IMM, 2, offset=-10),
    )
    body = b"".join((
        instruction(request.BPF_MOV64_IMM, 9, immediate=59),
        instruction(request.BPF_MOV64_REG, 0, 0),
        *tail,
        instruction(request.BPF_EXIT),
    ))
    self.assertEqual(request.bpf_mutable_retry_countdown(body, 10, 59),
                     (9, 0, 1))
    self.assertIsNone(request.bpf_mutable_retry_countdown(body, 10, 58))

    clobbered = bytearray(body)
    clobbered[8:16] = instruction(
        request.BPF_MOV64_IMM, 9, immediate=1)
    self.assertIsNone(request.bpf_mutable_retry_countdown(
        bytes(clobbered), 10, 59))

    observed = bytearray(body)
    observed[8:16] = instruction(request.BPF_MOV64_REG, 0, 9)
    self.assertIsNone(request.bpf_mutable_retry_countdown(
        bytes(observed), 10, 59))

    malformed_tail = bytearray(body)
    malformed_tail[9 * 8:10 * 8] = instruction(
        request.BPF_MOV64_REG, 8, 1)
    self.assertIsNone(request.bpf_mutable_retry_countdown(
        bytes(malformed_tail), 10, 59))

    bypassed_initialization = b"".join((
        instruction(request.BPF_JEQ_IMM, offset=1),
        instruction(request.BPF_MOV64_IMM, 9, immediate=59),
        instruction(request.BPF_MOV64_REG, 0, 0),
        *tail[:-1],
        instruction(request.BPF_JNE_IMM, 2, offset=-10),
        instruction(request.BPF_EXIT),
    ))
    self.assertIsNone(request.bpf_mutable_retry_countdown(
        bypassed_initialization, 11, 59))

  def test_quiescent_retry_chunk_binds_retained_bounded_bpf(self) -> None:
    def instruction(opcode: int, destination: int = 0, source: int = 0,
                    offset: int = 0, immediate: int = 0) -> bytes:
      return struct.pack(
          "<BBhi", opcode, destination | source << 4, offset, immediate)

    direct = b"".join((
        instruction(request.BPF_MOV64_IMM, 6),
        instruction(request.BPF_CALL, immediate=1),
        instruction(request.BPF_AND64_IMM, 0, immediate=1),
        instruction(request.BPF_JEQ_IMM, 0, offset=7),
        instruction(request.BPF_MOV64_REG, 1, 6),
        instruction(request.BPF_LSH64_IMM, 1, immediate=32),
        instruction(request.BPF_RSH64_IMM, 1, immediate=32),
        instruction(request.BPF_JGT_IMM, 1, offset=3, immediate=126),
        instruction(request.BPF_CALL, immediate=2),
        instruction(request.BPF_ADD64_IMM, 6, immediate=1),
        instruction(request.BPF_JA, offset=-10),
        instruction(request.BPF_EXIT),
    ))
    before = bytes(direct)
    bound = request.bpf_quiescent_retry_chunk(direct, 128)
    self.assertIsNotNone(bound)
    self.assertEqual(direct, before)
    self.assertEqual(bound["loop_start_instruction"], 1)
    self.assertEqual(bound["retry_gate_instruction"], 7)
    self.assertEqual(bound["backedge_instructions"], [10])
    self.assertEqual(bound["counter_register"], 6)
    self.assertEqual(bound["counter_storage"], "register")
    self.assertEqual(bound["counter_spill_offset"], None)
    self.assertEqual(bound["retry_gate_form"], "direct-exit")
    materialized = b"".join((
        instruction(request.BPF_MOV64_IMM, 9),
        instruction(request.BPF_JA, offset=1),
        instruction(request.BPF_ADD64_IMM, 9, immediate=1),
        instruction(request.BPF_CALL, immediate=1),
        instruction(request.BPF_MOV64_REG, 7, 0),
        instruction(request.BPF_MOV64_REG, 2, 9),
        instruction(request.BPF_LSH64_IMM, 2, immediate=32),
        instruction(request.BPF_RSH64_IMM, 2, immediate=32),
        instruction(request.BPF_MOV64_IMM, 1, immediate=1),
        instruction(request.BPF_JGT_IMM, 2, offset=1, immediate=126),
        instruction(request.BPF_MOV64_IMM, 1),
        instruction(request.BPF_XOR64_IMM, 7, immediate=-1),
        instruction(request.BPF_OR64_REG, 7, 1),
        instruction(request.BPF_AND64_IMM, 7, immediate=1),
        instruction(request.BPF_JNE_IMM, 7, offset=2),
        instruction(request.BPF_CALL, immediate=2),
        instruction(request.BPF_JA, offset=-15),
        instruction(request.BPF_EXIT),
    ))
    materialized_bound = request.bpf_quiescent_retry_chunk(
        materialized, 128)
    self.assertIsNotNone(materialized_bound)
    self.assertEqual(materialized_bound["loop_start_instruction"], 2)
    self.assertEqual(materialized_bound["retry_gate_instruction"], 9)
    self.assertEqual(materialized_bound["backedge_instructions"], [16])
    self.assertEqual(materialized_bound["counter_register"], 9)
    self.assertEqual(materialized_bound["retry_gate_form"],
                     "materialized-boolean-exit")
    malformed_materialized = bytearray(materialized)
    malformed_materialized[12 * 8:13 * 8] = instruction(
        request.BPF_OR64_REG, 7, 2)
    self.assertIsNone(request.bpf_quiescent_retry_chunk(
        bytes(malformed_materialized), 128))
    split_latch = b"".join((
        instruction(request.BPF_MOV64_IMM, 6),
        instruction(request.BPF_CALL, immediate=1),
        instruction(request.BPF_AND64_IMM, 0, immediate=1),
        instruction(request.BPF_JEQ_IMM, 0, offset=8),
        instruction(request.BPF_MOV64_REG, 1, 6),
        instruction(request.BPF_LSH64_IMM, 1, immediate=32),
        instruction(request.BPF_RSH64_IMM, 1, immediate=32),
        instruction(request.BPF_JGT_IMM, 1, offset=4, immediate=126),
        instruction(request.BPF_ADD64_IMM, 6, immediate=1),
        instruction(request.BPF_JEQ_IMM, 0, offset=-9),
        instruction(request.BPF_CALL, immediate=2),
        instruction(request.BPF_JA, offset=-11),
        instruction(request.BPF_EXIT),
    ))
    split = request.bpf_quiescent_retry_chunk(split_latch, 128)
    self.assertIsNotNone(split)
    self.assertEqual(split["counter_increment_instructions"], [8])
    self.assertEqual(split["backedge_instructions"], [9, 11])
    divergent_backedge = bytearray(split_latch)
    divergent_backedge[11 * 8:12 * 8] = instruction(
        request.BPF_JA, offset=-10)
    self.assertIsNone(request.bpf_quiescent_retry_chunk(
        bytes(divergent_backedge), 128))
    relation = quiescent_fixture("f")
    component = {
        "id": "sha256:" + "12" * 32,
        "aliases": ["f"],
        "bytes": len(direct),
    }
    packaged = request.llvm_quiescent_retry_chunk(
        direct, component, relation, "sha256:" + "34" * 32,
        "sha256:" + "56" * 32)
    self.assertEqual(packaged["backedge_instructions"], [10])
    self.assertEqual(packaged["verifier_projection"],
                     "retained-canonical-bounded-retry")
    self.assertTrue(packaged["publication_retains_canonical_bounded_bpf"])
    self.assertFalse(packaged["publication_requires_native_restoration"])
    self.assertTrue(packaged["executable"])
    self.assertNotIn("semantics_preserving", packaged)
    self.assertEqual(packaged["source_relation"], relation)
    self.assertEqual(packaged["source_sidecar_sha256"],
                     "sha256:" + "34" * 32)
    self.assertEqual(packaged["resolved_llvm_sha256"],
                     "sha256:" + "56" * 32)
    self.assertEqual(packaged["native_fallback"], 0)

    spilled = b"".join((
        instruction(request.BPF_MOV64_IMM, 1),
        instruction(request.BPF_STX_DW, 10, 1, -8),
        instruction(request.BPF_CALL, immediate=1),
        instruction(request.BPF_LDX_DW, 2, 10, -8),
        instruction(request.BPF_LSH64_IMM, 2, immediate=32),
        instruction(request.BPF_RSH64_IMM, 2, immediate=32),
        instruction(request.BPF_JGT_IMM, 2, offset=4, immediate=126),
        instruction(request.BPF_CALL, immediate=2),
        instruction(request.BPF_LDX_DW, 1, 10, -8),
        instruction(request.BPF_ADD64_IMM, 1, immediate=1),
        instruction(request.BPF_JA, offset=-10),
        instruction(request.BPF_EXIT),
    ))
    bound = request.bpf_quiescent_retry_chunk(spilled, 128)
    self.assertIsNotNone(bound)
    self.assertEqual(bound["counter_storage"], "stack-spill")
    self.assertEqual(bound["counter_spill_offset"], -8)
    self.assertEqual(bound["counter_spill_store_instruction"], 1)
    self.assertEqual(bound["counter_spill_reload_instruction"], 8)

    malformed = bytearray(spilled)
    malformed[9 * 8:10 * 8] = instruction(
        request.BPF_ADD64_IMM, 1, immediate=2)
    self.assertIsNone(
        request.bpf_quiescent_retry_chunk(bytes(malformed), 128))
    with self.assertRaisesRegex(
        request.RequestError, "bounded BPF is not unique"):
      request.llvm_quiescent_retry_chunk(
          bytes(malformed), component, relation,
          "sha256:" + "34" * 32, "sha256:" + "56" * 32)

  def test_pack_program_retains_authenticated_quiescent_retry_bytes(self) \
      -> None:
    def instruction(opcode: int, destination: int = 0, source: int = 0,
                    offset: int = 0, immediate: int = 0) -> bytes:
      return struct.pack(
          "<BBhi", opcode, destination | source << 4, offset, immediate)

    canonical = b"".join((
        instruction(request.BPF_MOV64_IMM, 6),
        instruction(request.BPF_MOV64_IMM, 0, immediate=1),
        instruction(request.BPF_AND64_IMM, 0, immediate=1),
        instruction(request.BPF_JEQ_IMM, 0, offset=8),
        instruction(request.BPF_MOV64_REG, 1, 6),
        instruction(request.BPF_LSH64_IMM, 1, immediate=32),
        instruction(request.BPF_RSH64_IMM, 1, immediate=32),
        instruction(request.BPF_JGT_IMM, 1, offset=4, immediate=126),
        instruction(request.BPF_ADD64_IMM, 6, immediate=1),
        instruction(request.BPF_JEQ_IMM, 0, offset=-9),
        instruction(request.BPF_MOV64_IMM, 0),
        instruction(request.BPF_JA, offset=-11),
        instruction(request.BPF_EXIT),
    ))
    component_id = "sha256:" + "12" * 32
    relation = quiescent_fixture("f")
    provenance = {
        "bounded_byte_scan_loops": [],
        "bounded_scalar_address_offsets": [],
        "constant_countdown_loops": [],
        "koperation_induction_loops": [],
        "llvm_sha256": "sha256:" + "56" * 32,
        "masked_pointer_indices": [],
        "pointer_traversal_loops": [],
        "quiescent_retry_chunks": [relation],
        "read_only_pointer_returns": [],
        "records": [],
        "scalar_pointer_offsets": [],
        "sidecar_sha256": "sha256:" + "34" * 32,
        "terminal_effect_calls": [],
        "terminal_sink_loops": [],
        "typed_aggregate_copies": [],
        "typed_aggregate_call_outputs": [],
        "read_consistency_retry_loops": [],
    }
    symbols = [{
        "id": component_id,
        "name": "f",
        "arena": "successor-code",
        "arena_offset": 0,
        "bytes": len(canonical),
        "symbol_type": request.STT_FUNC,
        "bind": 1,
        "donor_resource": False,
    }]
    program, metadata = request.pack_program(
        canonical, symbols, [], [], {}, {}, [], [], [], [], [], b"\0",
        0xffffffff90000000, 4096, set(), set(), {}, set(), [], [], [], provenance,
        0, 0, "f")
    self.assertEqual(metadata["arenas"][0]["bytes"], 4096)
    layout = metadata["component_layout"][0]
    body = layout["body_instruction"] * 8
    self.assertEqual(program[body:body + len(canonical)], canonical)
    self.assertEqual(len(metadata["verifier_quiescent_retry_chunks"]), 1)
    packaged = metadata["verifier_quiescent_retry_chunks"][0]
    bound_backedges = set(packaged["backedge_instructions"])
    self.assertEqual(bound_backedges,
                     {layout["body_instruction"] + 9,
                      layout["body_instruction"] + 11})
    self.assertFalse(packaged["publication_requires_native_restoration"])
    self.assertEqual(packaged["source_relation"], relation)
    self.assertEqual(packaged["canonical_component_bpf_sha256"],
                     request.source_component.sha256_bytes(canonical))
    self.assertEqual(packaged["program_canonical_bpf_sha256"],
                     request.source_component.sha256_bytes(program))
    self.assertEqual(packaged["identity"],
                     packaged["source_binding_identity"])
    self.assertEqual(
        metadata["verifier_mutable_retry_specializations"], [])
    self.assertEqual(metadata["verifier_retry_loop_specializations"], [])
    self.assertEqual(
        metadata["verifier_conditional_retry_specializations"], [])
    self.assertEqual(metadata["verifier_nested_retry_specializations"], [])
    normalized, normalized_metadata = request.pack_program(
        canonical, symbols, [], [], {}, {}, [], [], [], [], [], b"\0",
        0xffffffff90000000, 1, set(), set(),
        {"f": {"function": "f", "returns_void": True}}, set(), [], [], [],
        provenance, 0, 0, "f")
    normalized_layout = normalized_metadata["component_layout"][0]
    normalized_body = normalized_layout["body_instruction"] * 8
    self.assertEqual(normalized[normalized_body:normalized_body + 12 * 8],
                     canonical[:12 * 8])
    self.assertEqual(
        normalized_metadata["verifier_quiescent_retry_chunks"][0]
        ["backedge_instructions"],
        [normalized_layout["body_instruction"] + 9,
         normalized_layout["body_instruction"] + 11])

  def test_pointer_use_tracks_exact_stack_spill_and_clobber(self) -> None:
    def instruction(opcode: int, destination: int = 0, source: int = 0,
                    offset: int = 0, immediate: int = 0) -> bytes:
      return struct.pack(
          "<BBhi", opcode, destination | source << 4, offset, immediate)

    prefix = [
        instruction(request.BPF_MOV64_REG, 1, 1),
        instruction(request.BPF_STX_DW, 10, 1, -16),
        instruction(request.BPF_MOV64_IMM, 1),
        instruction(request.BPF_CALL, immediate=request.BPF_FUNC_KTIME_GET_NS),
    ]
    suffix = [
        instruction(request.BPF_LDX_DW, 2, 10, -16),
        instruction(request.BPF_LDX_W, 3, 2, 88),
        instruction(request.BPF_EXIT),
    ]

    def classified(
        body: bytes,
        pointer_add_must: dict[int, int] | None = None,
    ) -> bool:
      owner = {
          "arena_offset": 0,
          "bytes": len(body),
          "id": "test-component",
      }
      return request.bpf_register_result_is_dereferenced(
          body, {owner["id"]: owner}, {owner["id"]: {}}, owner, 0, 1,
          pointer_add_must)

    self.assertTrue(classified(b"".join([*prefix, *suffix])))
    self.assertFalse(classified(
        b"".join([*prefix, *suffix]), pointer_add_must={}))
    nonoverlapping_store = instruction(0x62, 10, offset=-24)
    self.assertTrue(classified(
        b"".join([*prefix, nonoverlapping_store, *suffix])))
    overlapping_store = instruction(0x62, 10, offset=-12)
    self.assertFalse(classified(
        b"".join([*prefix, overlapping_store, *suffix])))

    pointer_offset = [
        instruction(request.BPF_MOV64_IMM, 7),
        instruction(request.BPF_LSH64_IMM, 1, immediate=3),
        instruction(request.BPF_ADD64_REG, 7, 1),
        instruction(request.BPF_JEQ_IMM, offset=1),
        instruction(request.BPF_MOV64_IMM, 2),
        instruction(request.BPF_LDX_W, 3, 7),
        instruction(request.BPF_EXIT),
    ]
    self.assertFalse(classified(b"".join(pointer_offset)))
    self.assertFalse(classified(b"".join(pointer_offset), {}))
    pointer_offset[2] = instruction(request.BPF_ADD64_IMM, 7)
    self.assertFalse(classified(b"".join(pointer_offset), {}))

  def test_stack_cursor_loop_offset_rejects_scalar_retag_fixes(self) -> None:
    """Pin the upstream-jit-busybox v44 fp-64 cursor blocker generically.

    The real failure dereferenced a cursor register whose only pointer
    lineage was ``LDX_DW r9 = *(r10 -64)`` followed by a scaled loop-offset
    projection (``r1 <<= 6; r9 += r1``).  Pointer authority must come from
    the exact spill/reload slot lineage that the source/LLVM sidecar chain
    proves, and it must never be granted or reinterpreted by Python-side
    BPF opcode, branch, or scalar retagging.
    """
    def instruction(opcode: int, destination: int = 0, source: int = 0,
                    offset: int = 0, immediate: int = 0) -> bytes:
      return struct.pack(
          "<BBhi", opcode, destination | source << 4, offset, immediate)

    def slot_lineage_chain(
        spill_slot: int = -64, reload_slot: int = -64,
        spill: bool = True, slot_load: bool = True,
        clobber_slot: bool = False, enumerated_backedge: bool = True,
    ) -> bytes:
      cursor_call = instruction(
          request.BPF_CALL, immediate=request.BPF_FUNC_KTIME_GET_NS)
      parts = [
          cursor_call,
          instruction(request.BPF_MOV64_REG, 9, 0),
          (instruction(request.BPF_STX_DW, 10, 9, spill_slot)
           if spill else instruction(request.BPF_ADD64_IMM, 6, immediate=0)),
          instruction(request.BPF_CALL,
                      immediate=request.BPF_FUNC_KTIME_GET_NS),
      ]
      if clobber_slot:
        parts.append(
            instruction(request.BPF_ST_MEM_DW, 10, offset=spill_slot))
        parts.append(cursor_call)
      parts.append(
          instruction(request.BPF_LDX_DW, 9, 10, reload_slot)
          if slot_load else instruction(request.BPF_MOV64_REG, 9, 7))
      parts.extend((
          instruction(request.BPF_MOV64_REG, 1, 7),
          instruction(request.BPF_LSH64_IMM, 1, immediate=6),
          instruction(request.BPF_ADD64_REG, 9, 1),
          instruction(request.BPF_LDX_W, 1, 9, 8),
          instruction(request.BPF_ADD64_IMM, 7, immediate=1),
          instruction(request.BPF_JLT_IMM if enumerated_backedge
                      else request.BPF_JA, 7,
                      offset=-10 if enumerated_backedge else -11,
                      immediate=8 if enumerated_backedge else 0),
          instruction(request.BPF_EXIT),
      ))
      return b"".join(parts)

    owner = {"arena_offset": 0, "bytes": 0, "id": "cursor-walk-component"}

    def slot_classified(body: bytes) -> bool:
      owner["bytes"] = len(body)
      return request.bpf_register_result_is_dereferenced(
          body, {owner["id"]: owner}, {owner["id"]: {}}, owner, 0, 0)

    authentic = slot_lineage_chain()
    self.assertTrue(slot_classified(authentic))
    self.assertFalse(slot_classified(slot_lineage_chain(clobber_slot=True)))
    self.assertFalse(slot_classified(slot_lineage_chain(spill=False)))
    self.assertFalse(
        slot_classified(slot_lineage_chain(slot_load=False)))
    self.assertFalse(
        slot_classified(slot_lineage_chain(spill_slot=-64, reload_slot=-56)))
    self.assertTrue(slot_classified(
        slot_lineage_chain(spill_slot=-32, reload_slot=-32)))
    self.assertTrue(
        slot_classified(slot_lineage_chain(enumerated_backedge=False)))
    self.assertFalse(
        slot_classified(slot_lineage_chain(
            spill=False, enumerated_backedge=False)))

    def scalar_relation(function: str, load: int, add: int,
                        cast: int) -> dict:
      return {
          "address_add_instruction_ordinal": add,
          "fail_closed_on_ambiguity": True,
          "function": function,
          "identity": (
              "llvm-loaded-scalar-pointer-offset:" + function +
              f":{load}:{add}:{cast}:scalar_offsets->pointer_base"),
          "load_instruction_ordinal": load,
          "load_ordering": "not-atomic",
          "load_use_count": 1,
          "load_volatile": False,
          "pointer_base_global": "pointer_base",
          "pointer_cast_instruction_ordinal": cast,
          "pointer_operand_index": 1,
          "projection_value": 0,
          "relation_kind": "loaded-scalar-pointer-offset",
          "scalar_bits": 64,
          "scalar_source_global": "scalar_offsets",
          "transform": "authentication-only-no-ir-rewrite",
      }

    reload_instruction = 4
    reload_place = reload_instruction * 8
    self.assertEqual(
        struct.unpack_from("<BBhi", authentic, reload_place),
        (request.BPF_LDX_DW, 9 | 10 << 4, -64, 0))
    loading_ordinal, scaling_ordinal, exit_ordinal = (5, 8, 12)
    bogus_relation = scalar_relation(
        owner["id"], loading_ordinal, scaling_ordinal, exit_ordinal)
    self.assertEqual(
        request.validate_scalar_pointer_offsets([bogus_relation]),
        [bogus_relation])
    self.assertEqual(
        successor_image.validate_scalar_pointer_offsets([bogus_relation]),
        [bogus_relation])
    bogus_candidate = {
        "place": reload_place,
        "owner_component_identity": owner["id"],
        "destination_register": 9,
        "source_register": 10,
        "original_instruction": bytes(
            authentic[reload_place:reload_place + 8]),
    }
    owners = [dict(owner, aliases=[owner["id"]])]
    retagged_program = bytearray(authentic)
    try:
      retag_projections = request.project_scalar_pointer_offsets(
          retagged_program, owners, {owner["id"]: 0}, [bogus_candidate],
          [bogus_relation], "sha256:" + "92" * 32, "sha256:" + "93" * 32)
    except request.RequestError:
      retag_projections = []
    self.assertFalse(retag_projections)
    self.assertEqual(
        bytes(retagged_program[reload_place:reload_place + 8]),
        bytes(authentic[reload_place:reload_place + 8]))

    loaded_offset = b"".join((
        instruction(request.BPF_LDDW, 2),
        instruction(0, immediate=0),
        instruction(request.BPF_LDX_DW, 6, 2),
        instruction(request.BPF_LDDW, 1),
        instruction(0, immediate=0),
        instruction(request.BPF_ADD64_REG, 6, 1),
        instruction(request.BPF_LDX_W, 0, 6),
        instruction(request.BPF_EXIT),
    ))
    loaded_owner = {
        "id": "loaded-offset-component",
        "arena_offset": 0,
        "bytes": len(loaded_offset),
    }
    legit_candidate = {
        "place": 2 * 8,
        "owner_component_identity": loaded_owner["id"],
        "destination_register": 6,
        "source_register": 2,
        "original_instruction": bytes(loaded_offset[2 * 8:3 * 8]),
    }
    legit_projection = request.project_scalar_pointer_offsets(
        bytearray(loaded_offset), [dict(loaded_owner, aliases=["f"])],
        {loaded_owner["id"]: 0}, [legit_candidate],
        [scalar_relation("f", 2, 3, 4)],
        "sha256:" + "92" * 32, "sha256:" + "93" * 32)
    self.assertEqual(len(legit_projection), 1)
    self.assertEqual(legit_projection[0]["instruction"], 2)
    self.assertTrue(legit_projection[0][
        "publication_requires_identity_bound_native_scalar_load_restoration"])

  def test_pointer_use_tracks_exact_caller_stack_argument(self) -> None:
    def instruction(opcode: int, destination: int = 0, source: int = 0,
                    offset: int = 0, immediate: int = 0) -> bytes:
      return struct.pack(
          "<BBhi", opcode, destination | source << 4, offset, immediate)

    caller = b"".join((
        instruction(request.BPF_MOV64_REG, 2, 2),
        instruction(request.BPF_MOV64_REG, 1, 10),
        instruction(request.BPF_ADD64_IMM, 1, immediate=-16),
        instruction(request.BPF_STX_DW, 1, 2, offset=8),
        instruction(request.BPF_CALL, source=request.BPF_PSEUDO_CALL,
                    immediate=1),
        instruction(request.BPF_EXIT),
    ))
    callee = b"".join((
        instruction(request.BPF_MOV64_REG, 6, 1),
        instruction(request.BPF_LDX_DW, 7, 6, offset=8),
        instruction(request.BPF_LDX_W, 0, 7),
        instruction(request.BPF_EXIT),
    ))
    caller_owner = {
        "arena_offset": 0,
        "bytes": len(caller),
        "id": "caller-component",
    }
    callee_owner = {
        "arena_offset": len(caller),
        "bytes": len(callee),
        "id": "callee-component",
    }
    def classified(caller_body: bytes, callee_body: bytes = callee,
                   call_index: int = 4) -> bool:
      caller_value = dict(caller_owner, bytes=len(caller_body))
      callee_value = dict(
          callee_owner, arena_offset=len(caller_body), bytes=len(callee_body))
      selected = {
          caller_value["id"]: caller_value,
          callee_value["id"]: callee_value,
      }
      sites = {
          caller_value["id"]: {call_index * 8: callee_value},
          callee_value["id"]: {},
      }
      return request.bpf_register_result_is_dereferenced(
          caller_body + callee_body, selected, sites,
          caller_value, 0, 2)

    self.assertTrue(classified(caller))
    wrong_slot = bytearray(caller)
    wrong_slot[3 * 8:4 * 8] = instruction(
        request.BPF_STX_DW, 1, 2, offset=0)
    self.assertFalse(classified(bytes(wrong_slot)))
    clobbered = b"".join((
        caller[:4 * 8],
        instruction(request.BPF_ST_MEM_DW, 1, offset=8),
        caller[4 * 8:],
    ))
    self.assertFalse(classified(clobbered, call_index=5))
    own_stack_load = b"".join((
        instruction(request.BPF_LDX_DW, 7, 10, offset=-8),
        instruction(request.BPF_LDX_W, 0, 7),
        instruction(request.BPF_EXIT),
    ))
    self.assertFalse(classified(caller, own_stack_load))

    direct_caller = b"".join((
        instruction(request.BPF_MOV64_REG, 2, 2),
        instruction(request.BPF_MOV64_REG, 1, 2),
        instruction(request.BPF_CALL, source=request.BPF_PSEUDO_CALL,
                    immediate=1),
        instruction(request.BPF_EXIT),
    ))
    direct_callee = b"".join((
        instruction(request.BPF_STX_DW, 10, 1, offset=-8),
        instruction(request.BPF_MOV64_IMM, 1),
        instruction(request.BPF_LDX_DW, 6, 10, offset=-8),
        instruction(request.BPF_LDX_W, 0, 6),
        instruction(request.BPF_EXIT),
    ))
    self.assertTrue(classified(
        direct_caller, direct_callee, call_index=2))

  def test_scalar_offset_requires_must_pointer_operand(self) -> None:
    def instruction(opcode: int, destination: int = 0, source: int = 0,
                    offset: int = 0, immediate: int = 0) -> bytes:
      return struct.pack(
          "<BBhi", opcode, destination | source << 4, offset, immediate)

    def classified(
        body: bytes,
        pointer_calls: set[int],
        pointer_addresses: set[int] | None = None,
    ) -> bool:
      owner = {
          "arena_offset": 0,
          "bytes": len(body),
          "id": "test-component",
      }
      must = request.bpf_must_pointer_registers_before(
          body, owner, pointer_calls, pointer_addresses)
      return request.bpf_register_result_is_dereferenced(
          body, {owner["id"]: owner}, {owner["id"]: {}}, owner, 0, 0,
          must)

    pointer_call = 2 * 8
    positive = [
        instruction(request.BPF_CALL,
                    immediate=request.BPF_FUNC_KTIME_GET_NS),
        instruction(request.BPF_MOV64_REG, 7, 0),
        instruction(request.BPF_CALL,
                    immediate=request.BPF_FUNC_KTIME_GET_NS),
        instruction(request.BPF_MOV64_REG, 8, 0),
        instruction(request.BPF_LSH64_IMM, 7, immediate=3),
        instruction(request.BPF_ADD64_REG, 8, 7),
        instruction(request.BPF_JEQ_IMM, offset=1),
        instruction(request.BPF_MOV64_IMM, 2),
        instruction(request.BPF_LDX_W, 3, 8),
        instruction(request.BPF_EXIT),
    ]
    positive_body = b"".join(positive)
    self.assertFalse(classified(positive_body, set()))
    self.assertTrue(classified(positive_body, {pointer_call}))

    reversed_operands = list(positive)
    reversed_operands[5] = instruction(request.BPF_ADD64_REG, 7, 8)
    reversed_operands[8] = instruction(request.BPF_LDX_W, 3, 7)
    self.assertTrue(classified(b"".join(reversed_operands), {pointer_call}))

    clobbered = list(positive)
    clobbered[4] = instruction(request.BPF_MOV64_IMM, 8)
    self.assertFalse(classified(b"".join(clobbered), {pointer_call}))

    immediate_add = list(positive)
    immediate_add[5] = instruction(request.BPF_ADD64_IMM, 8)
    self.assertFalse(classified(b"".join(immediate_add), {pointer_call}))

    branch_join = [
        instruction(request.BPF_CALL,
                    immediate=request.BPF_FUNC_KTIME_GET_NS),
        instruction(request.BPF_MOV64_REG, 7, 0),
        instruction(request.BPF_JEQ_IMM, offset=2),
        instruction(request.BPF_CALL,
                    immediate=request.BPF_FUNC_KTIME_GET_NS),
        instruction(request.BPF_MOV64_REG, 8, 0),
        instruction(request.BPF_ADD64_REG, 8, 7),
        instruction(request.BPF_LDX_W, 3, 8),
        instruction(request.BPF_EXIT),
    ]
    self.assertFalse(classified(b"".join(branch_join), {3 * 8}))

    address_base = [
        instruction(request.BPF_CALL,
                    immediate=request.BPF_FUNC_KTIME_GET_NS),
        instruction(request.BPF_MOV64_REG, 7, 0),
        instruction(request.BPF_LDDW, 8),
        instruction(0),
        instruction(request.BPF_LSH64_IMM, 7, immediate=3),
        instruction(request.BPF_ADD64_REG, 8, 7),
        instruction(request.BPF_LDX_W, 3, 8),
        instruction(request.BPF_EXIT),
    ]
    address_body = b"".join(address_base)
    self.assertFalse(classified(address_body, set()))
    self.assertTrue(classified(address_body, set(), {2 * 8}))

    loaded_offset = b"".join((
        instruction(request.BPF_LDDW, 2),
        instruction(0),
        instruction(request.BPF_LDX_DW, 6, 2),
        instruction(request.BPF_LDDW, 1),
        instruction(0),
        instruction(request.BPF_ADD64_REG, 6, 1),
        instruction(request.BPF_LDX_W, 0, 6),
        instruction(request.BPF_EXIT),
    ))
    loaded_owner = {
        "arena_offset": 0,
        "bytes": len(loaded_offset),
        "id": "loaded-offset-component",
    }
    loaded_selected = {loaded_owner["id"]: loaded_owner}
    loaded_sites = {loaded_owner["id"]: {}}
    self.assertTrue(request.bpf_register_result_is_dereferenced(
        loaded_offset, loaded_selected, loaded_sites,
        loaded_owner, 2 * 8, 6))
    loaded_pointer_must = request.bpf_must_pointer_registers_before(
        loaded_offset, loaded_owner, set(), {0, 3 * 8})
    self.assertTrue(request.bpf_register_result_is_dereferenced(
        loaded_offset, loaded_selected, loaded_sites,
        loaded_owner, 2 * 8, 6, loaded_pointer_must))

  def test_call_forest_propagates_exact_must_pointer_arguments(self) -> None:
    def instruction(opcode: int, destination: int = 0, source: int = 0,
                    offset: int = 0, immediate: int = 0) -> bytes:
      return struct.pack(
          "<BBhi", opcode, destination | source << 4, offset, immediate)

    caller = b"".join((
        instruction(request.BPF_LDDW, 6),
        instruction(0),
        instruction(request.BPF_MOV64_REG, 3, 6),
        instruction(request.BPF_CALL,
                    source=request.BPF_PSEUDO_CALL, immediate=1),
        instruction(request.BPF_EXIT),
    ))
    callee = b"".join((
        instruction(request.BPF_MOV64_REG, 8, 3),
        instruction(request.BPF_MOV64_REG, 1, 8),
        instruction(request.BPF_AND64_IMM, 1, immediate=3),
        instruction(request.BPF_EXIT),
    ))
    code = caller + callee
    owners = [
        {"id": "caller", "arena_offset": 0, "bytes": len(caller)},
        {"id": "callee", "arena_offset": len(caller),
         "bytes": len(callee)},
    ]
    call_place = 3 * 8
    direct_sites = {
        "caller": {call_place: owners[1]},
        "callee": {},
    }
    before, entries, edges = \
        request.bpf_call_forest_must_pointer_registers(
            code, owners, direct_sites, {call_place}, {"caller"}, set(), {0})
    self.assertEqual(entries, {"caller": 0, "callee": 1 << 3})
    self.assertEqual(edges, [("caller", "callee", call_place, 1 << 3)])
    self.assertEqual(before[len(caller)], 1 << 3)
    self.assertTrue(before[len(caller) + 8] & (1 << 8))

    clobbered = bytearray(code)
    clobbered[2 * 8:3 * 8] = instruction(request.BPF_MOV64_IMM, 3)
    clobbered_before, clobbered_entries, _ = \
        request.bpf_call_forest_must_pointer_registers(
            bytes(clobbered), owners, direct_sites, {call_place},
            {"caller"}, set(), {0})
    self.assertEqual(clobbered_entries["callee"], 0)
    self.assertFalse(clobbered_before[len(caller) + 8] & (1 << 8))

    with self.assertRaisesRegex(
        request.RequestError, "pointer argument provenance is malformed"):
      request.bpf_must_pointer_registers_before(
          code, owners[0], set(), set(), 1 << 6)

  @unittest.expectedFailure
  def test_object_pointer_must_provenance_survives_exact_spill_reload(
      self) -> None:
    """An authenticated pointer spill must reach a retained callee exactly.

    This is an expected failure until the object-pointer must analysis carries
    spill-slot state.  Keeping it separate from stack-pointer provenance pins
    the missing repair without treating an arbitrary scalar reload as a
    pointer.
    """
    def instruction(opcode: int, destination: int = 0, source: int = 0,
                    offset: int = 0, immediate: int = 0) -> bytes:
      return struct.pack(
          "<BBhi", opcode, destination | source << 4, offset, immediate)

    caller = b"".join((
        instruction(request.BPF_CALL,
                    immediate=request.BPF_FUNC_KTIME_GET_NS),
        instruction(request.BPF_STX_DW, 10, 0, offset=-8),
        instruction(request.BPF_CALL,
                    immediate=request.BPF_FUNC_KTIME_GET_NS),
        instruction(request.BPF_LDX_DW, 3, 10, offset=-8),
        instruction(request.BPF_CALL,
                    source=request.BPF_PSEUDO_CALL, immediate=1),
        instruction(request.BPF_EXIT),
    ))
    callee = b"".join((
        instruction(request.BPF_MOV64_REG, 8, 3),
        instruction(request.BPF_LDX_W, 0, 8),
        instruction(request.BPF_EXIT),
    ))
    def analyze(caller_body: bytes) -> tuple[
        dict[int, int], dict[str, int], list[tuple[str, str, int, int]]]:
      code = caller_body + callee
      owners = [
          {"id": "spill-caller", "arena_offset": 0,
           "bytes": len(caller_body)},
          {"id": "spill-callee", "arena_offset": len(caller_body),
           "bytes": len(callee)},
      ]
      call_place = len(caller_body) - 2 * 8
      return request.bpf_call_forest_must_pointer_registers(
          code, owners,
          {"spill-caller": {call_place: owners[1]}, "spill-callee": {}},
          {call_place}, {"spill-caller"}, {0}, set())

    wrong_slot = bytearray(caller)
    wrong_slot[3 * 8:4 * 8] = instruction(
        request.BPF_LDX_DW, 3, 10, offset=-16)
    self.assertEqual(analyze(bytes(wrong_slot))[1]["spill-callee"], 0)
    scalar_overwrite = bytearray(caller)
    scalar_overwrite[1 * 8:2 * 8] = instruction(
        request.BPF_ST_MEM_DW, 10, offset=-8)
    self.assertEqual(
        analyze(bytes(scalar_overwrite))[1]["spill-callee"], 0)
    partial_overwrite = b"".join((
        caller[:3 * 8],
        instruction(request.BPF_ST_MEM_W, 10, offset=-4),
        caller[3 * 8:],
    ))
    self.assertEqual(
        analyze(partial_overwrite)[1]["spill-callee"], 0)

    call_place = 4 * 8
    before, entries, edges = analyze(caller)
    self.assertEqual(entries["spill-callee"], 1 << 3)
    self.assertEqual(
        edges, [("spill-caller", "spill-callee", call_place, 1 << 3)])
    self.assertTrue(before[len(caller) + 8] & (1 << 8))

  def test_object_pointer_join_is_must_not_may(self) -> None:
    def instruction(opcode: int, destination: int = 0, source: int = 0,
                    offset: int = 0, immediate: int = 0) -> bytes:
      return struct.pack(
          "<BBhi", opcode, destination | source << 4, offset, immediate)

    body = b"".join((
        instruction(request.BPF_JEQ_IMM, 2, offset=2),
        instruction(request.BPF_CALL,
                    immediate=request.BPF_FUNC_KTIME_GET_NS),
        instruction(request.BPF_MOV64_REG, 6, 0),
        instruction(request.BPF_MOV64_REG, 3, 6),
        instruction(request.BPF_EXIT),
    ))
    owner = {"id": "may-join", "arena_offset": 0, "bytes": len(body)}
    before = request.bpf_must_pointer_registers_before(
        body, owner, {8}, set())
    self.assertFalse(before[3 * 8] & (1 << 6))
    self.assertFalse(before[4 * 8] & (1 << 3))

  def test_object_pointer_null_path_clears_must_provenance(self) -> None:
    def instruction(opcode: int, destination: int = 0, source: int = 0,
                    offset: int = 0, immediate: int = 0) -> bytes:
      return struct.pack(
          "<BBhi", opcode, destination | source << 4, offset, immediate)

    body = b"".join((
        instruction(request.BPF_CALL,
                    immediate=request.BPF_FUNC_KTIME_GET_NS),
        instruction(request.BPF_MOV64_REG, 6, 0),
        instruction(request.BPF_JEQ_IMM, 2, offset=2),
        instruction(request.BPF_MOV64_IMM, 6, immediate=0),
        instruction(request.BPF_JA),
        instruction(request.BPF_MOV64_REG, 3, 6),
        instruction(request.BPF_EXIT),
    ))
    owner = {"id": "null-join", "arena_offset": 0, "bytes": len(body)}
    before = request.bpf_must_pointer_registers_before(
        body, owner, {0}, set())
    self.assertFalse(before[5 * 8] & (1 << 6))
    self.assertFalse(before[6 * 8] & (1 << 3))

  def test_shared_callee_intersects_object_pointer_caller_identities(
      self) -> None:
    def instruction(opcode: int, destination: int = 0, source: int = 0,
                    offset: int = 0, immediate: int = 0) -> bytes:
      return struct.pack(
          "<BBhi", opcode, destination | source << 4, offset, immediate)

    pointer_caller = b"".join((
        instruction(request.BPF_CALL,
                    immediate=request.BPF_FUNC_KTIME_GET_NS),
        instruction(request.BPF_MOV64_REG, 3, 0),
        instruction(request.BPF_CALL,
                    source=request.BPF_PSEUDO_CALL, immediate=1),
        instruction(request.BPF_EXIT),
    ))
    null_caller = b"".join((
        instruction(request.BPF_MOV64_IMM, 3, immediate=0),
        instruction(request.BPF_CALL,
                    source=request.BPF_PSEUDO_CALL, immediate=1),
        instruction(request.BPF_EXIT),
    ))
    callee = instruction(request.BPF_EXIT)
    code = pointer_caller + null_caller + callee
    owners = [
        {"id": "pointer-caller", "arena_offset": 0,
         "bytes": len(pointer_caller)},
        {"id": "null-caller", "arena_offset": len(pointer_caller),
         "bytes": len(null_caller)},
        {"id": "shared-callee",
         "arena_offset": len(pointer_caller) + len(null_caller),
         "bytes": len(callee)},
    ]
    pointer_call = 2 * 8
    null_call = len(pointer_caller) + 8
    sites = {
        "pointer-caller": {pointer_call: owners[2]},
        "null-caller": {null_call: owners[2]},
        "shared-callee": {},
    }
    analyze = request.bpf_call_forest_must_pointer_registers
    _, entries, edges = analyze(
        code, owners, sites, {pointer_call, null_call},
        {"pointer-caller", "null-caller"}, {0}, set())
    self.assertEqual(entries["shared-callee"], 0)
    self.assertEqual(edges, [
        ("null-caller", "shared-callee", null_call, 0),
        ("pointer-caller", "shared-callee", pointer_call, 1 << 3),
    ])

    _, one_entry, one_edge = analyze(
        code, owners, sites, {pointer_call},
        {"pointer-caller", "null-caller"}, {0}, set())
    self.assertEqual(one_entry["shared-callee"], 1 << 3)
    self.assertEqual(
        one_edge,
        [("pointer-caller", "shared-callee", pointer_call, 1 << 3)])

  def test_register_survival_ignores_disjoint_block_clobbers(self) -> None:
    def instruction(opcode: int, destination: int = 0, source: int = 0,
                    offset: int = 0, immediate: int = 0) -> bytes:
      return struct.pack(
          "<BBhi", opcode, destination | source << 4, offset, immediate)

    disjoint_clobber = b"".join((
        instruction(request.BPF_LDX_DW, 6, 1),
        instruction(request.BPF_JEQ_IMM, offset=2),
        instruction(request.BPF_MOV64_IMM, 6),
        instruction(request.BPF_EXIT),
        instruction(request.BPF_MOV64_REG, 1, 6),
        instruction(request.BPF_EXIT),
    ))
    self.assertTrue(request.instruction_dominates_in_body(
        disjoint_clobber, 0, 4))
    self.assertTrue(request.register_survives_in_body(
        disjoint_clobber, 0, 4, 6))

    reaching_clobber = bytearray(disjoint_clobber)
    reaching_clobber[3 * 8:4 * 8] = instruction(request.BPF_JA)
    self.assertFalse(request.register_survives_in_body(
        bytes(reaching_clobber), 0, 4, 6))

    restarting_definition = bytearray(reaching_clobber)
    restarting_definition[3 * 8:4 * 8] = instruction(
        request.BPF_JA, offset=-4)
    self.assertFalse(request.register_survives_in_body(
        bytes(restarting_definition), 0, 4, 6))
    self.assertTrue(request.register_survives_in_body(
        bytes(restarting_definition), 0, 4, 6,
        definition_at_first=True))

    unreachable_consumer = b"".join((
        instruction(request.BPF_LDX_DW, 6, 1),
        instruction(request.BPF_EXIT),
        instruction(request.BPF_MOV64_REG, 1, 6),
    ))
    self.assertFalse(request.register_survives_in_body(
        unreachable_consumer, 0, 2, 6, definition_at_first=True))
    with self.assertRaisesRegex(
        request.RequestError, "register-survival extent is malformed"):
      request.register_survives_in_body(disjoint_clobber, 4, 4, 6)

  def test_llvm_pointer_integer_relations_bind_masks_tags_and_sentinels(
      self) -> None:
    with tempfile.TemporaryDirectory() as tmp:
      llvm = Path(tmp) / "tagged-pointer.ll"
      llvm.write_text("""\
define ptr @tagged_pointer(ptr %value, i1 %condition) {
  %raw = ptrtoint ptr %value to i64
  %low = and i64 %raw, 3
  %tagged = or i64 %raw, 2
  %pointer = inttoptr i64 %tagged to ptr
  %selected = select i1 %condition, ptr %pointer, ptr inttoptr (i64 1030 to ptr)
  ret ptr %selected
}
""", encoding="utf-8")
      relations = request.llvm_pointer_integer_relations((llvm,))

    self.assertEqual(
        [(value["relation_kind"], value["constant"])
         for value in relations], [
             ("llvm-pointer-low-mask", 3),
             ("llvm-immediate-pointer-tag", 2),
             ("llvm-pointer-phi-sentinel", 1030),
         ])
    self.assertTrue(all(value["function"] == "tagged_pointer"
                        for value in relations))
    self.assertEqual(len({value["identity"] for value in relations}), 3)
    self.assertTrue(all(value["fail_closed_on_ambiguity"] is True
                        for value in relations))

  def test_tagged_pointer_lineage_joins_pointer_and_sentinel_paths(
      self) -> None:
    def instruction(opcode: int, destination: int = 0, source: int = 0,
                    offset: int = 0, immediate: int = 0) -> bytes:
      return struct.pack(
          "<BBhi", opcode, destination | source << 4, offset, immediate)

    body = b"".join((
        instruction(request.BPF_LDX_DW, 6, 1),
        instruction(request.BPF_JEQ_IMM, offset=1),
        instruction(request.BPF_JA, offset=1),
        instruction(request.BPF_MOV64_IMM, 6, immediate=1030),
        instruction(request.BPF_MOV64_REG, 2, 6),
        instruction(request.BPF_AND64_IMM, 2, immediate=3),
        instruction(request.BPF_OR64_IMM, 6, immediate=2),
        instruction(request.BPF_EXIT),
    ))
    lineage = request.bpf_tagged_pointer_lineage_before(
        body, {0: ["typed-load"]}, {}, {3: ["llvm-sentinel"]},
        {6: ["llvm-tag"]})
    self.assertEqual(
        lineage[4][6], frozenset(("typed-load", "llvm-sentinel")))
    self.assertEqual(lineage[5][2], lineage[4][6])
    self.assertEqual(
        lineage[7][6],
        frozenset(("typed-load", "llvm-sentinel", "llvm-tag")))

    unbound = request.bpf_tagged_pointer_lineage_before(
        body, {0: ["typed-load"]}, {}, {}, {})
    self.assertEqual(unbound[4][6], frozenset())
    with self.assertRaisesRegex(
        request.RequestError, "merge lacks an authenticated pointer"):
      request.bpf_tagged_pointer_lineage_before(
          body, {}, {}, {3: ["llvm-sentinel"]}, {6: ["llvm-tag"]})

  def test_llvm_nonnull_select_pointer_calls(self) -> None:
    with tempfile.TemporaryDirectory() as tmp:
      llvm = Path(tmp) / "nonnull-select.ll"
      llvm.write_text(
          """define ptr @eq_caller(ptr %source, i64 %unused) {
  %cmp = icmp eq ptr %source, null
  %selected = select i1 %cmp, ptr inttoptr (i64 1030 to ptr), ptr %source
  %result = call ptr @callee(ptr nonnull %selected)
  ret ptr %result
}
define ptr @ne_caller(ptr %source) {
  %cmp = icmp ne ptr %source, null
  %selected = select i1 %cmp, ptr %source, ptr inttoptr (i64 -62 to ptr)
  %result = call ptr @other(ptr noundef nonnull %selected)
  ret ptr %result
}
define ptr @missing_nonnull(ptr %source) {
  %cmp = icmp eq ptr %source, null
  %selected = select i1 %cmp, ptr inttoptr (i64 1030 to ptr), ptr %source
  %result = call ptr @callee(ptr %selected)
  ret ptr %result
}
define ptr @multiple_uses(ptr %source, ptr %sink) {
  %cmp = icmp eq ptr %source, null
  %selected = select i1 %cmp, ptr inttoptr (i64 1030 to ptr), ptr %source
  store ptr %selected, ptr %sink
  %result = call ptr @callee(ptr nonnull %selected)
  ret ptr %result
}
""",
          encoding="utf-8")
      relations = request.llvm_nonnull_select_pointer_calls((llvm,))

    self.assertEqual(
        [(value["caller_function"], value["callee_function"])
         for value in relations],
        [("eq_caller", "callee"), ("ne_caller", "other")])
    eq_relation, ne_relation = relations
    self.assertEqual(eq_relation["source_parameter_index"], 0)
    self.assertEqual(eq_relation["callee_parameter_index"], 0)
    self.assertEqual(eq_relation["comparison_predicate"], "eq-null")
    self.assertEqual(eq_relation["null_sentinel"], 1030)
    self.assertEqual(ne_relation["comparison_predicate"], "ne-null")
    self.assertEqual(ne_relation["null_sentinel"], -62)
    self.assertNotEqual(eq_relation["identity"], ne_relation["identity"])

    owners = [
        {"id": "caller", "aliases": ["eq_caller"]},
        {"id": "callee", "aliases": ["callee"]},
    ]
    call_place = 24
    direct_sites = {
        "caller": {call_place: owners[1]},
        "callee": {},
    }
    mapped = request.bpf_nonnull_select_pointer_call_sites(
        owners, direct_sites, {call_place}, relations)
    self.assertEqual(len(mapped), 1)
    self.assertEqual(mapped[0]["caller_component_identity"], "caller")
    self.assertEqual(mapped[0]["callee_component_identity"], "callee")
    self.assertEqual(mapped[0]["source_argument_register"], 1)
    self.assertEqual(mapped[0]["argument_register"], 1)
    self.assertEqual(
        request.bpf_nonnull_select_pointer_call_sites(
            owners, direct_sites, set(), relations),
        [])

    repeated_sites = {
        "caller": {call_place: owners[1], call_place + 8: owners[1]},
        "callee": {},
    }
    with self.assertRaisesRegex(
        request.RequestError, "does not bind one BPF call"):
      request.bpf_nonnull_select_pointer_call_sites(
          owners, repeated_sites, {call_place}, relations)

  def test_call_forest_preserves_inherited_stack_pointer_fills(self) -> None:
    def instruction(opcode: int, destination: int = 0, source: int = 0,
                    offset: int = 0, immediate: int = 0) -> bytes:
      return struct.pack(
          "<BBhi", opcode, destination | source << 4, offset, immediate)

    caller = b"".join((
        instruction(request.BPF_MOV64_REG, 1, 10),
        instruction(request.BPF_ADD64_IMM, 1, immediate=-56),
        instruction(request.BPF_CALL,
                    source=request.BPF_PSEUDO_CALL, immediate=1),
        instruction(request.BPF_EXIT),
    ))
    callee = b"".join((
        instruction(request.BPF_MOV64_REG, 5, 1),
        instruction(request.BPF_LDX_DW, 1, 5),
        instruction(request.BPF_LDX_W, 2, 1, 4),
        instruction(request.BPF_EXIT),
    ))
    code = caller + callee
    owners = [
        {"id": "caller", "arena_offset": 0, "bytes": len(caller)},
        {"id": "callee", "arena_offset": len(caller),
         "bytes": len(callee)},
    ]
    call_place = 2 * 8
    direct_sites = {
        "caller": {call_place: owners[1]},
        "callee": {},
    }
    before, entries, edges = \
        request.bpf_call_forest_must_stack_pointer_registers(
            code, owners, direct_sites, {call_place}, {"caller"})
    self.assertEqual(entries, {"caller": 0, "callee": 1 << 1})
    self.assertEqual(edges, [("caller", "callee", call_place, 1 << 1)])
    load_place = len(caller) + 8
    self.assertTrue(before[load_place] & (1 << 5))
    self.assertFalse(before[load_place + 8] & (1 << 1))

    clobbered = bytearray(code)
    clobbered[len(caller):len(caller) + 8] = instruction(
        request.BPF_MOV64_IMM, 5)
    clobbered_before, _, _ = \
        request.bpf_call_forest_must_stack_pointer_registers(
            bytes(clobbered), owners, direct_sites, {call_place}, {"caller"})
    self.assertFalse(clobbered_before[load_place] & (1 << 5))

    joined_callee = b"".join((
        instruction(request.BPF_JEQ_IMM, offset=1),
        instruction(request.BPF_MOV64_IMM, 1),
        instruction(request.BPF_MOV64_REG, 5, 1),
        instruction(request.BPF_LDX_DW, 1, 5),
        instruction(request.BPF_EXIT),
    ))
    joined_code = caller + joined_callee
    joined_owners = [owners[0], {
        "id": "callee", "arena_offset": len(caller),
        "bytes": len(joined_callee),
    }]
    joined_sites = {
        "caller": {call_place: joined_owners[1]},
        "callee": {},
    }
    joined_before, _, _ = \
        request.bpf_call_forest_must_stack_pointer_registers(
            joined_code, joined_owners, joined_sites, {call_place},
            {"caller"})
    self.assertFalse(joined_before[len(caller) + 3 * 8] & (1 << 5))

    with self.assertRaisesRegex(
        request.RequestError, "stack argument provenance is malformed"):
      request.bpf_must_stack_pointer_registers_before(
          code, owners[0], 1 << 6)

  def test_shared_callee_intersects_incoming_stack_arguments(self) -> None:
    def ins(op: int, dst: int = 0, src: int = 0) -> bytes:
      return struct.pack("<BBhi", op, dst | src << 4, 0, 0)

    caller = (ins(request.BPF_MOV64_REG, 1, 10) +
              ins(request.BPF_CALL, src=request.BPF_PSEUDO_CALL) +
              ins(request.BPF_EXIT))
    code = caller + caller + ins(request.BPF_EXIT)
    owners = [{"id": name, "arena_offset": offset, "bytes": size}
              for name, offset, size in
              (("a", 0, 24), ("b", 24, 24), ("c", 48, 8))]
    sites = {"a": {8: owners[2]}, "b": {32: owners[2]}, "c": {}}
    analyze = request.bpf_call_forest_must_stack_pointer_registers
    _, entries, edges = analyze(code, owners, sites, {8, 32}, {"a", "b"})
    self.assertEqual(entries["c"], 1 << 1)
    self.assertEqual(len(edges), 2)
    mixed = code[:24] + ins(request.BPF_MOV64_IMM, 1) + code[32:]
    before, entries, _ = analyze(mixed, owners, sites, {8, 32}, {"a", "b"})
    self.assertEqual(entries["c"], 0)
    self.assertFalse(before[48] & (1 << 1))
    # Synthetic registration may also enter the shared callee with no ABI
    # arguments, even when both retained callers carry a stack pointer.
    _, entries, _ = analyze(code, owners, sites, {8, 32}, {"a", "b", "c"})
    self.assertEqual(entries["c"], 0)

  def test_python_cannot_insert_pointer_progress_guards(self) -> None:
    self.assertFalse(hasattr(request, "apply_pointer_progress_guards"))

  def test_exact_pointer_provenance_sidecar(self) -> None:
    with tempfile.TemporaryDirectory() as directory:
      tmp_path = Path(directory)
      authenticated_dir = tmp_path / "authenticated-image"
      authenticated_dir.mkdir()
      authenticated_sidecar = \
          authenticated_dir / "llvm-pointer-provenance.json"
      authenticated_sidecar.write_bytes(b'{"authenticated":true}\n')
      authenticated_manifest = {"artifacts": {
          authenticated_sidecar.name: {
              "bytes": authenticated_sidecar.stat().st_size,
              "sha256": request.source_component.sha256_file(
                  authenticated_sidecar),
          },
      }}
      identical_sidecar = tmp_path / "identical-provenance.json"
      identical_sidecar.write_bytes(authenticated_sidecar.read_bytes())
      self.assertEqual(
          request.authenticated_pointer_provenance(
              authenticated_dir, authenticated_manifest, identical_sidecar),
          authenticated_sidecar)
      mismatched_sidecar = tmp_path / "mismatched-provenance.json"
      mismatched_sidecar.write_bytes(b'{"authenticated":null}\n')
      with self.assertRaisesRegex(
          request.RequestError,
          "provided LLVM pointer provenance differs from the load image"):
        request.authenticated_pointer_provenance(
            authenticated_dir, authenticated_manifest, mismatched_sidecar)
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
      repository_bpftool = ROOT / "kernel/tools/bpf/bpftool/bpftool"
      bpftool = tmp_path / "bpftool-with-terminal"
      bpftool.write_text(
          "#!/bin/bash\n"
          "set -o pipefail\n"
          f"\"{repository_bpftool}\" \"$@\" | "
          "sed \"/FUNC 'bpf_ebpfos_kprog_terminal_effect'/d\"\n"
          "status=${PIPESTATUS[0]}\n"
          "if (( status != 0 )); then exit \"$status\"; fi\n"
          "printf '%s\\n' \"[4000000000] FUNC "
          "'bpf_ebpfos_kprog_terminal_effect' type_id=1 linkage=static\"\n")
      bpftool.chmod(0o755)
      c_source = tmp_path / "origin.c"
      c_source.write_text(
        """
        struct node { struct node *next; };
        struct list_head {
          struct list_head *next;
          unsigned long value;
        };
        struct local_link {
          struct local_link *next;
          struct local_link *prev;
        };
        struct local_wait {
          void *key;
          struct local_link entry;
        };
        struct local_fill {
          unsigned long prefix[4];
          unsigned long slice[3];
        };
        struct owner_operations {
          char padding[48];
          unsigned long value;
        };
        struct super_block {
          char padding[24];
          struct list_head lru;
          struct owner_operations * volatile operations;
        };
        struct inode {
          char padding[288];
          unsigned int state;
          struct backing_dev_info *backing;
          struct super_block *owner;
        };
        struct backing_dev_info {
          char padding[192];
          unsigned int capabilities;
        };
        struct wait_bucket {
          unsigned long value;
        };
        struct dentry {
          unsigned long flags;
          struct list_head *pending;
          struct dentry *parent;
          struct super_block *owner;
          char padding[120];
          struct node sibling;
          struct inode *inode;
        };
        void *__dentry_cache;
        struct wait_bucket wait_table[256];
        extern void __ebpfos_koperation_test_fail(void);
        extern void __ebpfos_component_llvm_memset_p0_i64(
            void *, unsigned char, unsigned long, _Bool);
        __attribute__((noinline))
        static void touch_owner(struct list_head *lru) {
          lru->value |= 1;
        }
        __attribute__((noinline))
        static void init_local_wait(struct local_wait *wait, void *key) {
          wait->key = key;
          wait->entry.next = &wait->entry;
          wait->entry.prev = &wait->entry;
        }
        __attribute__((noinline))
        static void mark_inode_state(struct inode *inode) {
          inode->state &= ~4U;
        }
        __attribute__((noinline))
        static _Bool settle_inode(struct inode *inode) {
          if (!(inode->state & 4))
            return 0;
          mark_inode_state(inode);
          return 1;
        }
        __attribute__((noinline))
        static struct backing_dev_info *inode_backing(struct inode *inode) {
          if (!inode)
            return 0;
          return inode->backing;
        }
        __attribute__((noinline))
        static struct wait_bucket *pointer_bucket(void *pointer) {
          unsigned long identity = (unsigned long)pointer;
          return &wait_table[(identity * 7046029254386353131UL) >> 56];
        }
        __attribute__((noinline))
        static void consume_inode(struct inode *inode) {
          if (!inode) {
            __ebpfos_koperation_test_fail();
            __builtin_unreachable();
          }
          struct super_block *owner = inode->owner;
          struct owner_operations *operations = owner->operations;
          if (inode->state & 1)
            touch_owner(&owner->lru);
          inode->state |= operations->value;
          inode->state |= pointer_bucket(&inode->state)->value;
          struct backing_dev_info *backing = inode_backing(inode);
          if (backing)
            inode->state |= backing->capabilities;
          inode->state |= 6;
          while (settle_inode(inode)) {
          }
        }
        __attribute__((section("negative"), noinline, used))
        void reject_mutable_backing(struct inode *inode) {
          struct backing_dev_info *backing = inode_backing(inode);
          if (backing)
            backing->capabilities |= 2;
        }
        __attribute__((section("negative"), noinline, used))
        unsigned long reject_stack_pointer_identity(void) {
          unsigned long local = 0;
          return pointer_bucket(&local)->value;
        }
        __attribute__((section("fill"), noinline, optnone, used))
        unsigned long exact_stack_fill(void) {
          struct local_fill local;
          __ebpfos_component_llvm_memset_p0_i64(
              &local.slice, 0, sizeof(local.slice), 0);
          return local.slice[0];
        }
        __attribute__((section("fill"), noinline, optnone, used))
        unsigned long exact_nonzero_stack_fill(void) {
          struct local_fill local;
          __ebpfos_component_llvm_memset_p0_i64(
              &local.slice, 0xa5, sizeof(local.slice), 0);
          return local.slice[0];
        }
        __attribute__((section("negative"), noinline, optnone, used))
        void reject_dynamic_stack_fill(unsigned long length) {
          struct local_fill local;
          __ebpfos_component_llvm_memset_p0_i64(
              &local.slice, 0, length, 0);
        }
        __attribute__((section("negative"), noinline, optnone, used))
        void reject_ambiguous_stack_fill(_Bool select_right) {
          struct local_fill left;
          struct local_fill right;
          void *slice = select_right ? &right.slice : &left.slice;
          __ebpfos_component_llvm_memset_p0_i64(
              slice, 0, sizeof(left.slice), 0);
        }
        __attribute__((section("negative"), noinline, optnone, used))
        void reject_out_of_bounds_stack_fill(void) {
          struct local_fill local;
          __ebpfos_component_llvm_memset_p0_i64(
              (unsigned char *)&local + 48, 0, 16, 0);
        }
        __attribute__((section("negative"), noinline, optnone, used))
        void reject_volatile_stack_fill(void) {
          struct local_fill local;
          __ebpfos_component_llvm_memset_p0_i64(
              &local.slice, 0, sizeof(local.slice), 1);
        }
        __attribute__((section("negative"), noinline, optnone, used))
        void reject_misaligned_stack_fill(void) {
          struct local_fill local;
          __ebpfos_component_llvm_memset_p0_i64(
              (unsigned char *)&local + 33, 0, 16, 0);
        }
        __attribute__((section("negative"), noinline, optnone, used))
        void reject_non_multiple_stack_fill(void) {
          struct local_fill local;
          __ebpfos_component_llvm_memset_p0_i64(
              &local.slice, 0, 15, 0);
        }
        __attribute__((noinline))
        static void drop_inode(struct dentry *slot) {
          struct inode *inode = slot->inode;
          inode->state |= 1;
          consume_inode(inode);
        }
        __attribute__((section("program"), noinline))
        static struct dentry *target(struct dentry *slot) {
          struct local_wait wait;
          init_local_wait(&wait, slot);
          if (wait.entry.next == &wait.entry)
            slot->flags |= 8;
          struct dentry *parent = slot->parent;
          drop_inode(slot);
          if (slot->flags & 4)
            touch_owner(&slot->owner->lru);
          struct node *current = slot->sibling.next;
          unsigned long value = 0;
          struct list_head *pending = slot->pending;
          while (pending) {
            struct list_head *next = pending->next;
            value += pending->value;
            pending->value = value;
            pending = next;
          }
          while (current) {
            struct dentry *object =
                (struct dentry *)((char *)current - 152);
            value = object->flags;
            struct node *next = current->next;
            slot->sibling.next = next;
            current = next;
          }
          if (parent == slot)
            return 0;
          parent->flags |= 2;
          return value ? parent : 0;
        }
        __attribute__((section("program"), noinline, used))
        struct dentry *publish_waiter(struct dentry *slot) {
          struct list_head waiter = {0, 0};
          slot->pending = &waiter;
          return target(slot);
        }

        __attribute__((noinline))
        static _Bool lock_for_progress(struct dentry *slot) {
          return slot->flags != 0;
        }

        __attribute__((section("program"), noinline, used))
        struct dentry *finish_progress(struct dentry *slot) {
          while (lock_for_progress(slot)) {
            slot = target(slot);
            if (!slot)
              return 0;
          }
          return slot;
        }
        """
    )
      source = tmp_path / "origin.ll"
      subprocess.run(
          ["clang", "-target", "bpf", "-O1", "-g", "-S", "-emit-llvm",
           str(c_source), "-o", str(source)], check=True)
      source_ir = source.read_text()
      bounded_declarations = """
@bounded_length_sink = internal global i64 0
@scalar_offsets = internal global [4 x i64] zeroinitializer
@pointer_base = internal global [4096 x i8] zeroinitializer
declare i64 @strlen(ptr)
declare i32 @bad_strlen_i32(ptr)
declare ptr @source_size_allocator(i64, i32, i32, i64) allocsize(0)
declare noalias ptr @index_one_allocator(i32, i64) allocsize(1)
declare noalias ptr @product_allocator(i64, i64) allocsize(0, 1)
declare ptr @uncontracted_allocator(i64, i32, i32, i64)
declare void @__ebpfos_component_llvm_memcpy_p0_p0_i64(ptr, ptr, i64, i1)
declare void @bad_component_memcpy(ptr, ptr, i32, i1)
declare void @bounded_intervening_effect()
declare void @delay_once(i64)
declare void @__ebpfos_koperation_a91ebb3a4a6283bb102dc9149110052335d5fb24cf2033a0995b949851c865bb()
declare i64 @__ebpfos_koperation_abababababababababababababababababababababababababababababababab(i64)

define internal void @nested_countdown_body(i64 %value) #995 {
entry:
  call void @delay_once(i64 %value)
  ret void
}

define i64 @exact_nested_countdown_inline(i64 %limit) {
entry:
  br label %outer

outer:
  %outer.index = phi i64 [ 0, %entry ], [ %outer.next, %inner.exit ]
  br label %inner

inner:
  %remaining = phi i64 [ 100, %outer ], [ %decremented, %inner ]
  %decremented = add nsw i64 %remaining, -1
  call void @nested_countdown_body(i64 4295000)
  %exhausted = icmp eq i64 %decremented, 0
  br i1 %exhausted, label %inner.exit, label %inner, !llvm.loop !999997

inner.exit:
  %outer.next = add nuw i64 %outer.index, 1
  %done = icmp uge i64 %outer.next, %limit
  br i1 %done, label %exit, label %outer, !llvm.loop !999997

exit:
  ret i64 %outer.next
}

define void @exact_constant_countdown() {
entry:
  br label %loop

loop:
  %remaining = phi i64 [ 100, %entry ], [ %decremented, %loop ]
  %decremented = add nsw i64 %remaining, -1
  call void @delay_once(i64 4295000)
  %exhausted = icmp eq i64 %decremented, 0
  br i1 %exhausted, label %exit, label %loop, !llvm.loop !999997

exit:
  ret void
}

define i64 @exact_bounded_byte_scan(ptr %start, i64 %bound) {
entry:
  %empty = icmp eq i64 %bound, 0
  br i1 %empty, label %exit, label %loop

loop:
  %remaining = phi i64 [ %bound, %entry ], [ %decremented, %latch ]
  %current = phi ptr [ %start, %entry ], [ %next, %latch ]
  %byte = load i8, ptr %current, align 1
  %sentinel = icmp eq i8 %byte, 0
  br i1 %sentinel, label %exit, label %latch

latch:
  %decremented = add i64 %remaining, -1
  %next = getelementptr i8, ptr %current, i64 1
  %exhausted = icmp eq i64 %decremented, 0
  br i1 %exhausted, label %exit, label %loop, !llvm.loop !999997

exit:
  %result.ptr = phi ptr [ %start, %entry ], [ %current, %loop ], [ %next, %latch ]
  %result.int = ptrtoint ptr %result.ptr to i64
  %start.int = ptrtoint ptr %start to i64
  %distance = sub i64 %result.int, %start.int
  ret i64 %distance
}

define i64 @reject_stride_two_byte_scan(ptr %start, i64 %bound) {
entry:
  br label %loop
loop:
  %remaining = phi i64 [ %bound, %entry ], [ %decremented, %loop ]
  %current = phi ptr [ %start, %entry ], [ %next, %loop ]
  %byte = load i8, ptr %current, align 1
  %decremented = add i64 %remaining, -1
  %next = getelementptr i8, ptr %current, i64 2
  %exhausted = icmp eq i64 %decremented, 0
  br i1 %exhausted, label %exit, label %loop, !llvm.loop !999997
exit:
  ret i64 0
}

define ptr @exact_loaded_scalar_pointer_offset(i64 %index) {
entry:
  %slot = getelementptr [4 x i64], ptr @scalar_offsets, i64 0, i64 %index
  %offset = load i64, ptr %slot
  %address = add i64 %offset, ptrtoint (ptr @pointer_base to i64)
  %pointer = inttoptr i64 %address to ptr
  ret ptr %pointer
}

define ptr @exact_bounded_field_pointer_traversal(ptr %start, i64 %limit) {
entry:
  br label %loop

loop:
  %current = phi ptr [ %start, %entry ], [ %next, %loop ]
  %index = phi i64 [ 0, %entry ], [ %incremented, %loop ]
  %next.slot = getelementptr inbounds { [4 x i64], ptr }, ptr %current,
      i64 0, i32 1
  %next = load ptr, ptr %next.slot, align 8
  %incremented = add nuw i64 %index, 1
  %not.null = icmp ne ptr %next, null
  %within.limit = icmp ult i64 %incremented, %limit
  %continue = and i1 %not.null, %within.limit
  br i1 %continue, label %loop, label %exit, !llvm.loop !999997

exit:
  ret ptr %next
}

@owned_traversal_result = internal global i8 0

define ptr @exact_state_mutating_owned_pointer_result(ptr %state) {
entry:
  store i64 1, ptr %state, align 8
  ret ptr @owned_traversal_result
}

define ptr @exact_call_result_pointer_traversal(ptr %state, ptr %start) {
entry:
  br label %loop

loop:
  %current = phi ptr [ %start, %entry ], [ %next, %continue ]
  %next = call ptr @exact_state_mutating_owned_pointer_result(ptr %state)
  %not.null = icmp ne ptr %next, null
  br i1 %not.null, label %continue, label %exit

continue:
  br label %loop, !llvm.loop !999997

exit:
  ret ptr %current
}

define i64 @exact_koperation_induction(i64 %mask) {
entry:
  br label %loop

loop:
  %induction = phi i64 [ 0, %entry ], [ %normalized, %loop ]
  %remaining = shl i64 -1, %induction
  %bounded = and i64 %remaining, %mask
  %progress = call i64 @__ebpfos_koperation_abababababababababababababababababababababababababababababababab(i64 %bounded)
  %incremented = add i64 %progress, 1
  %normalized = and i64 %incremented, 4294967295
  %exhausted = icmp ugt i64 %normalized, 3
  br i1 %exhausted, label %exit, label %loop, !llvm.loop !999997

exit:
  ret i64 0
}

define ptr @reject_out_of_bounds_field_pointer_traversal(
    ptr %start, i64 %limit) {
entry:
  br label %loop

loop:
  %current = phi ptr [ %start, %entry ], [ %next, %loop ]
  %index = phi i64 [ 0, %entry ], [ %incremented, %loop ]
  %next.slot = getelementptr inbounds i8, ptr %current, i64 40
  %next = load ptr, ptr %next.slot, align 8
  %incremented = add nuw i64 %index, 1
  %not.null = icmp ne ptr %next, null
  %within.limit = icmp ult i64 %incremented, %limit
  %continue = and i1 %not.null, %within.limit
  br i1 %continue, label %loop, label %exit, !llvm.loop !999997

exit:
  ret ptr %next
}

!999997 = distinct !{!999997, !999998}
!999998 = !{!"llvm.loop.mustprogress"}

attributes #995 = { noinline }
"""

      terminal_definition = """
define void @exact_terminal_effect() #997 {
entry:
  br label %loop
loop:
  call void @__ebpfos_koperation_a91ebb3a4a6283bb102dc9149110052335d5fb24cf2033a0995b949851c865bb()
  br label %loop
}

attributes #997 = { noreturn }
"""

      terminal_sink_definition = """
define void @exact_terminal_sink(i1 %condition) #996 {
entry:
  br label %header

header:
  br i1 %condition, label %left, label %right

left:
  call void @delay_once(i64 1)
  br label %latch

right:
  call void @delay_once(i64 2)
  br label %latch

latch:
  br label %header, !llvm.loop !999996
}

attributes #996 = { noreturn }
!999996 = distinct !{!999996}
"""

      read_consistency_retry_definition = """
define i64 @exact_read_consistency_retry(ptr %state) {
entry:
  %scratch = alloca i64, align 8
  br label %header

header:
  %guard = load volatile i64, ptr %state, align 8
  call void @__ebpfos_koperation_a91ebb3a4a6283bb102dc9149110052335d5fb24cf2033a0995b949851c865bb()
  %snapshot = load volatile i64, ptr %state, align 8
  %stable = icmp eq i64 %snapshot, %guard
  br i1 %stable, label %done, label %latch

latch:
  store volatile i64 %snapshot, ptr %scratch, align 8
  %empty = icmp eq i64 %guard, 0
  br i1 %empty, label %empty.exit, label %header

done:
  ret i64 %snapshot

empty.exit:
  ret i64 0
}
"""

      def bounded_function(
          function_name: str, *, parameters: str = "ptr %source",
          length_sequence: str = "%len = call i64 @strlen(ptr %source)",
          after_length: str = "", allocator: str =
          "source_size_allocator",
          allocation_noalias: str = "noalias ",
          allocation_arguments: str = "i64 %size, i32 0, i32 -1, i64 0",
          allocation_attributes: str = "",
          copy_instruction: str =
          "call void @__ebpfos_component_llvm_memcpy_p0_p0_i64("
          "ptr %dst, ptr %source, i64 %len, i1 false)",
          gep_destination: str = "%dst", between_gep_store: str = "",
          store_instruction: str = "store i8 0, ptr %end") -> str:
        return f"""
define ptr @{function_name}({parameters}) {{
entry:
  {length_sequence}
  %size = add i64 %len, 1
  {after_length}
  %dst = call {allocation_noalias}ptr @{allocator}(
      {allocation_arguments}) {allocation_attributes}
  %is_null = icmp eq ptr %dst, null
  br i1 %is_null, label %failure, label %success

success:
  {copy_instruction}
  %end = getelementptr i8, ptr {gep_destination}, i64 %len
  {between_gep_store}
  {store_instruction}
  br label %done

failure:
  br label %done

done:
  %result = phi ptr [ null, %failure ], [ %dst, %success ]
  ret ptr %result
}}
"""

      bounded_definitions = [
          bounded_function("exact_bounded_scalar_offset"),
          bounded_function("exact_index_one", allocator="index_one_allocator",
                           allocation_noalias="", allocation_arguments="i32 0, i64 %size"),
          bounded_function("exact_call_attribute", allocator="uncontracted_allocator",
                           allocation_attributes="allocsize(0)"),
          bounded_function("reject_signature_mismatch",
                           allocation_arguments="i64 %size, i64 0, i32 -1, i64 0"),
          bounded_function("reject_product", allocator="product_allocator",
                           allocation_arguments="i64 %size, i64 1"),
          bounded_function("reject_conflicting_contract", allocator="index_one_allocator",
                           allocation_arguments="i32 0, i64 %size",
                           allocation_attributes="allocsize(0)"),
          bounded_function(
              "reject_bounded_source_mismatch",
              parameters="ptr %source, ptr %other",
              copy_instruction=
              "call void @__ebpfos_component_llvm_memcpy_p0_p0_i64("
              "ptr %dst, ptr %other, i64 %len, i1 false)"),
          bounded_function(
              "reject_bounded_destination_mismatch",
              parameters="ptr %source, ptr %other",
              gep_destination="%other"),
          bounded_function(
              "reject_bounded_nonzero_store",
              store_instruction="store i8 1, ptr %end"),
          bounded_function(
              "reject_bounded_volatile_store",
              store_instruction="store volatile i8 0, ptr %end"),
          bounded_function(
              "reject_bounded_uncontracted_allocator",
              allocator="uncontracted_allocator"),
          bounded_function(
              "reject_bounded_missing_noalias", allocation_noalias=""),
          bounded_function(
              "reject_bounded_extra_length_use",
              after_length="store i64 %len, ptr @bounded_length_sink"),
          bounded_function(
              "reject_bounded_intervening_instruction",
              between_gep_store="call void @bounded_intervening_effect()"),
          bounded_function(
              "reject_bounded_length_signature",
              length_sequence=(
                  "%short = call i32 @bad_strlen_i32(ptr %source)\n"
                  "  %len = zext i32 %short to i64")),
          bounded_function(
              "reject_bounded_copy_signature",
              copy_instruction=(
                  "%short_copy = trunc i64 %len to i32\n"
                  "  call void @bad_component_memcpy("
                  "ptr %dst, ptr %source, i32 %short_copy, i1 false)")),
      ]
      stack_copy_definitions = """
define i64 @exact_stack_copy(ptr align 16 %source) {
entry:
  %local = alloca %struct.local_fill, align 16
  %slice = getelementptr inbounds %struct.local_fill, ptr %local, i64 0, i32 1
  call void @__ebpfos_component_llvm_memcpy_p0_p0_i64(
      ptr align 16 %slice, ptr align 16 %source, i64 24, i1 false)
  %result = load i64, ptr %slice, align 16
  ret i64 %result
}

define i64 @exact_full_stack_copy(ptr align 8 %source) {
entry:
  %local = alloca [3 x i64], align 8
  call void @__ebpfos_component_llvm_memcpy_p0_p0_i64(
      ptr align 8 %local, ptr align 8 %source, i64 24, i1 false)
  %result = load i64, ptr %local, align 8
  ret i64 %result
}

define void @reject_dynamic_stack_copy(ptr align 8 %source, i64 %length) {
entry:
  %local = alloca [3 x i64], align 8
  call void @__ebpfos_component_llvm_memcpy_p0_p0_i64(
      ptr align 8 %local, ptr align 8 %source, i64 %length, i1 false)
  ret void
}

define void @reject_ambiguous_stack_copy(
    ptr align 8 %source, i1 %choose) {
entry:
  %left = alloca [3 x i64], align 8
  %right = alloca [3 x i64], align 8
  %destination = select i1 %choose, ptr %left, ptr %right
  call void @__ebpfos_component_llvm_memcpy_p0_p0_i64(
      ptr align 8 %destination, ptr align 8 %source, i64 24, i1 false)
  ret void
}

define void @reject_out_of_bounds_stack_copy(ptr align 8 %source) {
entry:
  %local = alloca %struct.local_fill, align 8
  %destination = getelementptr inbounds i8, ptr %local, i64 48
  call void @__ebpfos_component_llvm_memcpy_p0_p0_i64(
      ptr align 8 %destination, ptr align 8 %source, i64 16, i1 false)
  ret void
}

define void @reject_volatile_stack_copy(ptr align 8 %source) {
entry:
  %local = alloca [3 x i64], align 8
  call void @__ebpfos_component_llvm_memcpy_p0_p0_i64(
      ptr align 8 %local, ptr align 8 %source, i64 24, i1 true)
  ret void
}

define void @reject_misaligned_destination_stack_copy(ptr align 8 %source) {
entry:
  %local = alloca %struct.local_fill, align 8
  %destination = getelementptr inbounds i8, ptr %local, i64 33
  call void @__ebpfos_component_llvm_memcpy_p0_p0_i64(
      ptr align 1 %destination, ptr align 8 %source, i64 16, i1 false)
  ret void
}

define void @reject_misaligned_source_stack_copy(ptr align 4 %source) {
entry:
  %local = alloca [3 x i64], align 8
  call void @__ebpfos_component_llvm_memcpy_p0_p0_i64(
      ptr align 8 %local, ptr align 4 %source, i64 24, i1 false)
  ret void
}

define void @reject_non_multiple_stack_copy(ptr align 8 %source) {
entry:
  %local = alloca [3 x i64], align 8
  call void @__ebpfos_component_llvm_memcpy_p0_p0_i64(
      ptr align 8 %local, ptr align 8 %source, i64 15, i1 false)
  ret void
}

define void @reject_zero_stack_copy(ptr align 8 %source) {
entry:
  %local = alloca [3 x i64], align 8
  call void @__ebpfos_component_llvm_memcpy_p0_p0_i64(
      ptr align 8 %local, ptr align 8 %source, i64 0, i1 false)
  ret void
}
"""
      exact_aligned_copy_definitions = """
define void @exact_aligned_copy(ptr %destination, ptr %source) {
entry:
  call void @__ebpfos_component_llvm_memcpy_p0_p0_i64(
      ptr align 16 dereferenceable(32) %destination,
      ptr align 8 dereferenceable(16) %source, i64 16, i1 false)
  ret void
}

define void @reject_dynamic_aligned_copy(
    ptr %destination, ptr %source, i64 %length) {
entry:
  call void @__ebpfos_component_llvm_memcpy_p0_p0_i64(
      ptr align 8 dereferenceable(24) %destination,
      ptr align 8 dereferenceable(24) %source, i64 %length, i1 false)
  ret void
}

define void @reject_oversized_aligned_copy(ptr %destination, ptr %source) {
entry:
  call void @__ebpfos_component_llvm_memcpy_p0_p0_i64(
      ptr align 8 dereferenceable(520) %destination,
      ptr align 8 dereferenceable(520) %source, i64 520, i1 false)
  ret void
}

define void @reject_volatile_aligned_copy(ptr %destination, ptr %source) {
entry:
  call void @__ebpfos_component_llvm_memcpy_p0_p0_i64(
      ptr align 8 dereferenceable(24) %destination,
      ptr align 8 dereferenceable(24) %source, i64 24, i1 true)
  ret void
}

define void @reject_misaligned_destination_aligned_copy(
    ptr %destination, ptr %source) {
entry:
  call void @__ebpfos_component_llvm_memcpy_p0_p0_i64(
      ptr align 4 dereferenceable(24) %destination,
      ptr align 8 dereferenceable(24) %source, i64 24, i1 false)
  ret void
}

define void @reject_misaligned_source_aligned_copy(
    ptr %destination, ptr %source) {
entry:
  call void @__ebpfos_component_llvm_memcpy_p0_p0_i64(
      ptr align 8 dereferenceable(24) %destination,
      ptr align 4 dereferenceable(24) %source, i64 24, i1 false)
  ret void
}

define void @reject_short_destination_aligned_copy(
    ptr %destination, ptr %source) {
entry:
  call void @__ebpfos_component_llvm_memcpy_p0_p0_i64(
      ptr align 8 dereferenceable(16) %destination,
      ptr align 8 dereferenceable(24) %source, i64 24, i1 false)
  ret void
}

define void @reject_short_source_aligned_copy(
    ptr %destination, ptr %source) {
entry:
  call void @__ebpfos_component_llvm_memcpy_p0_p0_i64(
      ptr align 8 dereferenceable(24) %destination,
      ptr align 8 dereferenceable(16) %source, i64 24, i1 false)
  ret void
}

define void @reject_missing_destination_dereferenceable_aligned_copy(
    ptr %destination, ptr %source) {
entry:
  call void @__ebpfos_component_llvm_memcpy_p0_p0_i64(
      ptr align 8 %destination,
      ptr align 8 dereferenceable(24) %source, i64 24, i1 false)
  ret void
}

define void @reject_missing_source_dereferenceable_aligned_copy(
    ptr %destination, ptr %source) {
entry:
  call void @__ebpfos_component_llvm_memcpy_p0_p0_i64(
      ptr align 8 dereferenceable(24) %destination,
      ptr align 8 %source, i64 24, i1 false)
  ret void
}

define void @reject_non_multiple_aligned_copy(
    ptr %destination, ptr %source) {
entry:
  call void @__ebpfos_component_llvm_memcpy_p0_p0_i64(
      ptr align 8 dereferenceable(15) %destination,
      ptr align 8 dereferenceable(15) %source, i64 15, i1 false)
  ret void
}

define void @reject_zero_aligned_copy(ptr %destination, ptr %source) {
entry:
  call void @__ebpfos_component_llvm_memcpy_p0_p0_i64(
      ptr align 8 dereferenceable(8) %destination,
      ptr align 8 dereferenceable(8) %source, i64 0, i1 false)
  ret void
}
"""
      attribute_start = re.search(r"(?m)^attributes #", source_ir)
      self.assertIsNotNone(attribute_start)
      source_ir = (source_ir[:attribute_start.start()] +
                   bounded_declarations +
                   "".join(bounded_definitions) + "\n" +
                   stack_copy_definitions + "\n" +
                   exact_aligned_copy_definitions + "\n" +
                   terminal_definition + "\n" +
                   terminal_sink_definition + "\n" +
                   read_consistency_retry_definition + "\n" +
                   source_ir[attribute_start.start():])
      source.write_text(source_ir)
      malformed_ir, malformed_declarations = re.subn(
          r"(declare[^\n]*@__ebpfos_component_llvm_memset_p0_i64\("
          r"[^\n]*i1 noundef zeroext)(\))",
          r"\1, ...\2", source_ir)
      self.assertEqual(malformed_declarations, 1)
      malformed_source = tmp_path / "malformed-signature.ll"
      malformed_source.write_text(malformed_ir)
      malformed_result = subprocess.run(
        [
            str(plugin),
            str(malformed_source),
            "/sys/kernel/btf/vmlinux",
            str(bpftool),
            "0xffffffff90000000",
            "33554432",
            str(tmp_path / "malformed-transformed.ll"),
            str(tmp_path / "malformed-provenance.json"),
        ],
        text=True,
        capture_output=True,
    )
      self.assertNotEqual(malformed_result.returncode, 0)
      self.assertIn(
          "eBPFOS exact stack-local subobject fill is absent",
          malformed_result.stderr)
      source_consumer = re.search(
          r"define[^@]*@consume_inode\([^}]+\}", source_ir)
      self.assertIsNotNone(source_consumer)
      nested_gep = re.search(
          r"getelementptr inbounds %struct\.owner_operations, ptr "
          r"%(?P<pointer>[-A-Za-z$._0-9]+)", source_consumer.group(0))
      self.assertIsNotNone(nested_gep)
      nested_load = re.search(
          rf"(?m)^\s*%{re.escape(nested_gep.group('pointer'))} = "
          r"load volatile ptr,",
          source_consumer.group(0))
      self.assertIsNotNone(nested_load)
      block_labels = re.compile(r"(?m)^([-A-Za-z$._0-9]+):")
      load_blocks = list(block_labels.finditer(
          source_consumer.group(0), 0, nested_load.start()))
      use_blocks = list(block_labels.finditer(
          source_consumer.group(0), 0, nested_gep.start()))
      self.assertTrue(use_blocks)
      self.assertNotEqual(
          load_blocks[-1].group(1) if load_blocks else "entry",
          use_blocks[-1].group(1))
      sidecar = tmp_path / "provenance.json"
      transformed = tmp_path / "transformed.ll"
      subprocess.run(
        [
            str(plugin),
            str(source),
            "/sys/kernel/btf/vmlinux",
            str(bpftool),
            "0xffffffff90000000",
            "33554432",
            str(transformed),
            str(sidecar),
        ],
        check=True,
    )
      subprocess.run(
          ["opt", "--passes=verify", "-disable-output", str(transformed)],
          check=True)
      inlined = tmp_path / "inlined.ll"
      subprocess.run(
          ["opt", "--passes=always-inline,verify", "-S", str(transformed),
           "-o", str(inlined)],
          check=True)
      payload = json.loads(sidecar.read_text())
      pre_inline_ir = transformed.read_text()
      inlined_ir = inlined.read_text()
      self.assertEqual(
          payload["artifact_kind"], "ebpfos-llvm-pointer-provenance-v42")
      self.assertEqual(
          request.validate_bounded_byte_scan_loops(
              payload["bounded_byte_scan_loops"]),
          payload["bounded_byte_scan_loops"])
      self.assertEqual(
          [record["function"]
           for record in payload["bounded_byte_scan_loops"]],
          ["exact_bounded_byte_scan"])
      self.assertEqual(
          request.validate_quiescent_retry_chunks(
              payload["quiescent_retry_chunks"]),
          payload["quiescent_retry_chunks"])
      self.assertEqual(
          request.validate_pointer_traversal_loops(
              payload["pointer_traversal_loops"]),
          payload["pointer_traversal_loops"])
      self.assertEqual(
          request.validate_constant_countdown_loops(
              payload["constant_countdown_loops"]),
          payload["constant_countdown_loops"])
      countdowns = [
          relation for relation in payload["constant_countdown_loops"]
          if relation["function"] == "exact_constant_countdown"]
      self.assertEqual(len(countdowns), 1)
      self.assertEqual(
          (countdowns[0]["initial_value"],
           countdowns[0]["countdown_decrement"],
           countdowns[0]["body_call_function"],
           countdowns[0]["body_call_argument"]),
          (100, 1, "delay_once", 4295000))
      self.assertFalse(countdowns[0]["body_call_inlined"])
      nested_countdowns = [
          relation for relation in payload["constant_countdown_loops"]
          if relation["function"] == "exact_nested_countdown_inline"]
      self.assertEqual(len(nested_countdowns), 1)
      nested_countdown = nested_countdowns[0]
      self.assertEqual(nested_countdown["body_call_function"],
                       "nested_countdown_body")
      self.assertEqual(nested_countdown["body_call_source_instruction_count"],
                       2)
      self.assertEqual(nested_countdown["caller_callee_call_count"], 1)
      self.assertTrue(nested_countdown["enclosing_cycle"])
      self.assertEqual(
          (nested_countdown["enclosing_header_instruction_ordinal"],
           nested_countdown["enclosing_backedge_instruction_ordinal"],
           nested_countdown["enclosing_backedge_successor_index"],
           nested_countdown["enclosing_backedge_kind"],
           nested_countdown["enclosing_loop_block_count"],
           nested_countdown["enclosing_loop_entry_edge_count"],
           nested_countdown["enclosing_loop_exit_edge_count"],
           nested_countdown["enclosing_loop_metadata"]),
          (2, 11, 1, "conditional", 3, 1, 1, "llvm.loop"))
      self.assertEqual(
          nested_countdown["enclosing_relation_identity"],
          "llvm-enclosing-cycle:exact_nested_countdown_inline:2:11:1:"
          "conditional:blocks=3:entries=1:exits=1")
      self.assertTrue(nested_countdown["body_call_inlined"])
      self.assertEqual(nested_countdown["transform"],
                       "llvm-callsite-always-inline")
      nested_pre_inline = re.search(
          r"define[^@]*@exact_nested_countdown_inline\([^}]+\}",
          pre_inline_ir)
      nested_inlined = re.search(
          r"define[^@]*@exact_nested_countdown_inline\([^}]+\}",
          inlined_ir)
      self.assertIsNotNone(nested_pre_inline)
      self.assertIsNotNone(nested_inlined)
      self.assertIn("@nested_countdown_body", nested_pre_inline.group(0))
      self.assertNotIn("@nested_countdown_body", nested_inlined.group(0))
      self.assertEqual(
          request.validate_koperation_induction_loops(
              payload["koperation_induction_loops"]),
          payload["koperation_induction_loops"])
      koperation_inductions = [
          relation for relation in payload["koperation_induction_loops"]
          if relation["function"] == "exact_koperation_induction"]
      self.assertEqual(len(koperation_inductions), 1)
      self.assertEqual(
          (koperation_inductions[0]["initial_value"],
           koperation_inductions[0]["progress_increment"],
           koperation_inductions[0]["progress_normalization_mask"],
           koperation_inductions[0]["inclusive_upper_bound"]),
          (0, 1, 0xffffffff, 3))
      self.assertEqual(
          koperation_inductions[0]["descriptor_identity"],
          "sha256:" + "ab" * 32)
      bounded_traversals = [
          relation for relation in payload["pointer_traversal_loops"]
          if relation["function"] ==
          "exact_bounded_field_pointer_traversal"]
      self.assertEqual(len(bounded_traversals), 1)
      self.assertEqual(
          (bounded_traversals[0]["progress_load_source"],
           bounded_traversals[0]["progress_load_offset_bytes"],
           bounded_traversals[0]["progress_access_bytes"],
           bounded_traversals[0]["progress_object_span_bytes"],
           bounded_traversals[0]["progress_load_volatile"]),
          ("loop-carried-pointer-constant-gep", 32, 8, 40, False))
      self.assertFalse(any(
          relation["function"] ==
          "reject_out_of_bounds_field_pointer_traversal"
          for relation in payload["pointer_traversal_loops"]))
      call_traversals = [
          relation for relation in payload["pointer_traversal_loops"]
          if relation["function"] == "exact_call_result_pointer_traversal"]
      self.assertEqual(len(call_traversals), 1)
      self.assertEqual(
          (call_traversals[0]["progress_kind"],
           call_traversals[0]["progress_callee_function"],
           call_traversals[0]["progress_state_argument_index"],
           call_traversals[0]["caller_state_parameter_index"],
           call_traversals[0]["progress_callee_arena_owned_return"],
           call_traversals[0]["progress_callee_writes_state_argument"]),
          ("state-mutating-arena-pointer-call",
           "exact_state_mutating_owned_pointer_result", 0, 0, True, True))
      self.assertEqual(
          request.validate_scalar_pointer_offsets(
              payload["scalar_pointer_offsets"]),
          payload["scalar_pointer_offsets"])
      loaded_offsets = [
          relation for relation in payload["scalar_pointer_offsets"]
          if relation["function"] ==
          "exact_loaded_scalar_pointer_offset"]
      self.assertEqual(len(loaded_offsets), 1)
      self.assertEqual(loaded_offsets[0]["scalar_source_global"],
                       "scalar_offsets")
      self.assertEqual(loaded_offsets[0]["pointer_base_global"],
                       "pointer_base")
      self.assertEqual(loaded_offsets[0]["projection_value"], 0)
      self.assertEqual(len(payload["terminal_effect_calls"]), 1)
      terminal = payload["terminal_effect_calls"][0]
      self.assertEqual(terminal["caller_function"], "exact_terminal_effect")
      self.assertEqual(terminal["kfunc_btf_id"], 4_000_000_000)
      self.assertEqual(terminal["payload"], terminal["kfunc_btf_id"])
      self.assertEqual(
          terminal["descriptor_identity"],
          "sha256:a91ebb3a4a6283bb102dc9149110052335d5fb24cf2033a0995b949851c865bb")
      self.assertEqual(
          (terminal["entry_branch_instruction_ordinal"],
           terminal["call_instruction_ordinal"],
           terminal["backedge_instruction_ordinal"]),
          (1, 2, 3))
      self.assertEqual(
          request.validate_terminal_effect_calls(
              payload["terminal_effect_calls"]),
          payload["terminal_effect_calls"])
      self.assertEqual(
          request.validate_terminal_sink_loops(
              payload["terminal_sink_loops"]),
          payload["terminal_sink_loops"])
      self.assertEqual(len(payload["terminal_sink_loops"]), 1)
      terminal_sink = payload["terminal_sink_loops"][0]
      self.assertEqual(terminal_sink["function"], "exact_terminal_sink")
      self.assertEqual(
          (terminal_sink["header_instruction_ordinal"],
           terminal_sink["backedge_instruction_ordinal"],
           terminal_sink["loop_block_count"],
           terminal_sink["loop_instruction_count"],
           terminal_sink["entry_edge_count"],
           terminal_sink["nested_mustprogress_backedge_count"]),
          (2, 7, 4, 6, 1, 0))
      self.assertEqual(
          request.validate_read_consistency_retry_loops(
              payload["read_consistency_retry_loops"]),
          payload["read_consistency_retry_loops"])
      self.assertEqual(len(payload["read_consistency_retry_loops"]), 1)
      read_retry = payload["read_consistency_retry_loops"][0]
      self.assertEqual(read_retry["function"],
                       "exact_read_consistency_retry")
      self.assertEqual(
          (read_retry["header_instruction_ordinal"],
           read_retry["guard_load_instruction_ordinal"],
           read_retry["guard_compare_instruction_ordinal"],
           read_retry["backedge_instruction_ordinal"],
           read_retry["backedge_successor_index"],
           read_retry["exit_successor_index"],
           read_retry["loop_block_count"],
           read_retry["loop_instruction_count"],
           read_retry["entry_edge_count"],
           read_retry["exit_edge_count"],
           read_retry["volatile_load_count"],
           read_retry["stack_store_count"],
           read_retry["koperation_call_count"]),
          (3, 3, 9, 10, 1, 0, 2, 8, 1, 2, 2, 1, 1))
      no_terminal_source = tmp_path / "no-terminal.ll"
      no_terminal_ir, noreturn_replacements = source_ir.replace(
          "attributes #997 = { noreturn }",
          "attributes #997 = { nounwind }"), source_ir.count(
              "attributes #997 = { noreturn }")
      self.assertEqual(noreturn_replacements, 1)
      no_terminal_source.write_text(no_terminal_ir)
      no_terminal_sidecar = tmp_path / "no-terminal-provenance.json"
      subprocess.run(
        [
            str(plugin),
            str(no_terminal_source),
            "/sys/kernel/btf/vmlinux",
            str(bpftool),
            "0xffffffff90000000",
            "33554432",
            str(tmp_path / "no-terminal-transformed.ll"),
            str(no_terminal_sidecar),
        ],
        check=True,
    )
      no_terminal_payload = json.loads(no_terminal_sidecar.read_text())
      self.assertEqual(no_terminal_payload["terminal_effect_calls"], [])
      self.assertEqual(len(no_terminal_payload["terminal_sink_loops"]), 1)
      self.assertEqual(
          len(no_terminal_payload["read_consistency_retry_loops"]), 1)
      relations = {item["caller_function"]: item for item in payload["bounded_scalar_address_offsets"]}
      self.assertEqual(set(relations), {"exact_bounded_scalar_offset", "exact_index_one", "exact_call_attribute"})
      self.assertEqual(relations["exact_index_one"]["allocation_size_argument_index"], 1)
      scalar_offset = relations["exact_bounded_scalar_offset"]
      self.assertEqual(scalar_offset["caller_function"],
                       "exact_bounded_scalar_offset")
      self.assertEqual(scalar_offset["length_function"], "strlen")
      self.assertEqual(
          scalar_offset["length_contract"],
          "pinned-linux-strlen-valid-nul-object-byte-distance-v1")
      self.assertEqual(
          scalar_offset["allocation_function"],
          "source_size_allocator")
      self.assertEqual(
          scalar_offset["allocation_contract"],
          "llvm-allocsize-noalias-return-v1")
      self.assertEqual(scalar_offset["allocation_size_argument_index"], 0)
      self.assertTrue(scalar_offset["allocation_result_noalias"])
      self.assertEqual(scalar_offset["allocation_result_use_count"], 4)
      self.assertEqual(
          scalar_offset["allocation_result_use_closure"],
          "null-check-copy-gep-success-phi-return")
      self.assertEqual(scalar_offset["length_result_use_count"], 3)
      self.assertEqual(scalar_offset["length_result_bits"], 64)
      self.assertEqual(scalar_offset["length_increment"], 1)
      self.assertEqual(scalar_offset["allocation_size_relation"],
                       "exact-length-plus-one")
      self.assertEqual(scalar_offset["copy_function"],
                       "__ebpfos_component_llvm_memcpy_p0_p0_i64")
      self.assertEqual(scalar_offset["copy_length_relation"],
                       "exact-length-result")
      self.assertEqual(scalar_offset["copy_source_relation"],
                       "same-ssa-source-as-length")
      self.assertEqual(scalar_offset["destination_relation"],
                       "same-noalias-allocation-result")
      self.assertEqual(
          scalar_offset["nonnull_allocation_span"],
          "length-plus-one-within-successor-runtime-arena")
      self.assertEqual(
          scalar_offset["nonnull_successor_relation"],
          "direct-false-edge-unique-predecessor")
      self.assertEqual(
          scalar_offset["nonwrapping_premise"],
          "valid-nul-terminated-object-plus-successful-successor-sized-allocation")
      self.assertEqual(scalar_offset["runtime_arena_bytes"], 33554432)
      self.assertEqual(
          scalar_offset["successful_path_length_upper_bound"], 33554431)
      self.assertFalse(scalar_offset["copy_input_is_volatile"])
      self.assertFalse(scalar_offset["terminator_store_volatile"])
      self.assertEqual(scalar_offset["terminator_value"], 0)
      self.assertEqual(scalar_offset["terminator_width_bytes"], 1)
      self.assertEqual(scalar_offset["relation_kind"],
                       "bounded-scalar-address-offset")
      self.assertEqual(scalar_offset["transform"],
                       "authentication-only-no-ir-rewrite")
      scalar_ordinals = [
          scalar_offset["length_call_instruction_ordinal"],
          scalar_offset["length_increment_instruction_ordinal"],
          scalar_offset["allocation_call_instruction_ordinal"],
          scalar_offset["allocation_null_compare_instruction_ordinal"],
          scalar_offset["allocation_null_branch_instruction_ordinal"],
          scalar_offset["copy_call_instruction_ordinal"],
          scalar_offset["terminator_gep_instruction_ordinal"],
          scalar_offset["terminator_store_instruction_ordinal"],
          scalar_offset["allocation_success_phi_instruction_ordinal"],
          scalar_offset["allocation_success_return_instruction_ordinal"],
      ]
      self.assertEqual(scalar_ordinals, [1, 2, 3, 4, 5, 6, 7, 8, 11, 12])
      self.assertEqual(
          scalar_offset["identity"],
          "llvm-bounded-scalar-address-offset:"
          "exact_bounded_scalar_offset:1->strlen:2:3->"
          "source_size_allocator[0]:4:5:6->"
          "__ebpfos_component_llvm_memcpy_p0_p0_i64:7:8:11:12:33554432")
      self.assertTrue(scalar_offset["fail_closed_on_ambiguity"])
      exact_scalar_ir = re.search(
          r"define[^@]*@exact_bounded_scalar_offset\([^}]+\}",
          pre_inline_ir)
      self.assertIsNotNone(exact_scalar_ir)
      self.assertIn("i64 %len, i1 false", exact_scalar_ir.group(0))
      self.assertIn("getelementptr i8, ptr %dst, i64 %len",
                    exact_scalar_ir.group(0))
      self.assertIn("store i8 0, ptr %end", exact_scalar_ir.group(0))
      for rejected_function in (
          "reject_bounded_source_mismatch",
          "reject_bounded_destination_mismatch",
          "reject_bounded_nonzero_store",
          "reject_bounded_volatile_store",
          "reject_bounded_uncontracted_allocator",
          "reject_bounded_missing_noalias",
          "reject_bounded_extra_length_use",
          "reject_bounded_intervening_instruction",
          "reject_bounded_length_signature",
          "reject_bounded_copy_signature"):
        self.assertNotEqual(
            scalar_offset["caller_function"], rejected_function)
      self.assertEqual(len(payload["call_depth_reductions"]), 1)
      depth_reduction = payload["call_depth_reductions"][0]
      self.assertEqual(depth_reduction["caller_function"], "consume_inode")
      self.assertEqual(depth_reduction["callee_function"], "inode_backing")
      self.assertGreater(depth_reduction["call_instruction_ordinal"], 0)
      self.assertEqual(depth_reduction["tracked_parameter_index"], 0)
      self.assertEqual(depth_reduction["inline_instruction_budget"], 16)
      self.assertGreater(depth_reduction["source_instruction_count"], 0)
      self.assertLessEqual(depth_reduction["source_instruction_count"],
                           depth_reduction["inline_instruction_budget"])
      self.assertEqual(
          depth_reduction["relation_kind"],
          "identity-bound-read-only-pointer-projection")
      self.assertEqual(depth_reduction["side_effect"], "read-only")
      self.assertEqual(depth_reduction["transform"],
                       "llvm-callsite-always-inline")
      self.assertEqual(depth_reduction["call_depth_effect"],
                       "remove-one-source-call-frame")
      self.assertTrue(depth_reduction["fail_closed_on_ambiguity"])
      self.assertEqual(len(payload["read_only_pointer_returns"]), 1)
      read_only_return = payload["read_only_pointer_returns"][0]
      self.assertEqual(read_only_return["caller_function"], "consume_inode")
      self.assertEqual(read_only_return["callee_function"], "inode_backing")
      self.assertGreater(read_only_return["call_instruction_ordinal"], 0)
      self.assertEqual(read_only_return["object_type"],
                       "struct.backing_dev_info")
      self.assertGreaterEqual(read_only_return["verifier_object_span"], 196)
      self.assertGreater(read_only_return["object_btf_id"], 0)
      self.assertGreater(read_only_return["kfunc_btf_id"], 0)
      self.assertEqual(read_only_return["kfunc_symbol"], "bpf_rdonly_cast")
      self.assertEqual(read_only_return["source_call_count"], 1)
      self.assertEqual(read_only_return["lowering_count_policy"],
                       "canonical-bpf-relocation-closure")
      self.assertGreater(read_only_return["load_use_count"], 0)
      self.assertEqual(read_only_return["mutability"],
                       "read-only-kernel-btf")
      self.assertEqual(read_only_return["use_effect"], "load-only")
      self.assertEqual(
          read_only_return["relation_kind"],
          "identity-bound-read-only-pointer-return")
      self.assertEqual(read_only_return["transform"],
                       "llvm-btf-readonly-cast")
      self.assertTrue(read_only_return["fail_closed_on_ambiguity"])
      self.assertEqual(len(payload["stack_local_initializers"]), 1)
      stack_initializer = payload["stack_local_initializers"][0]
      self.assertEqual(stack_initializer["caller_function"], "target")
      self.assertEqual(stack_initializer["callee_function"],
                       "init_local_wait")
      self.assertGreater(stack_initializer["call_instruction_ordinal"], 0)
      self.assertEqual(stack_initializer["alloca_object_span"], 24)
      self.assertEqual(stack_initializer["tracked_parameter_index"], 0)
      self.assertEqual(stack_initializer["inline_instruction_budget"], 32)
      self.assertGreater(stack_initializer["source_instruction_count"], 0)
      self.assertLessEqual(stack_initializer["source_instruction_count"], 32)
      self.assertEqual(stack_initializer["koperation_call_count"], 0)
      self.assertGreaterEqual(
          stack_initializer["self_reference_store_count"], 2)
      self.assertEqual(
          stack_initializer["relation_kind"],
          "stack-local-self-reference-initializer")
      self.assertEqual(stack_initializer["transform"],
                       "llvm-callsite-always-inline")
      self.assertEqual(stack_initializer["write_effect"],
                       "caller-stack-local-initialization")
      self.assertTrue(stack_initializer["fail_closed_on_ambiguity"])
      self.assertEqual(len(payload["stack_local_fills"]), 2)
      stack_fills = {
          record["caller_function"]: record
          for record in payload["stack_local_fills"]}
      stack_fill = stack_fills["exact_stack_fill"]
      self.assertEqual(stack_fill["caller_function"], "exact_stack_fill")
      self.assertEqual(
          stack_fill["callee_function"],
          "__ebpfos_component_llvm_memset_p0_i64")
      self.assertGreater(stack_fill["call_instruction_ordinal"], 0)
      self.assertEqual(stack_fill["alloca_object_span"], 56)
      self.assertEqual(stack_fill["slice_offset"], 32)
      self.assertEqual(stack_fill["slice_length"], 24)
      self.assertEqual(stack_fill["fill_value"], 0)
      self.assertEqual(stack_fill["slice_alignment"], 8)
      self.assertEqual(stack_fill["store_width_bytes"], 8)
      self.assertEqual(stack_fill["store_count"], 3)
      self.assertFalse(stack_fill["input_is_volatile"])
      self.assertTrue(stack_fill["emitted_stores_volatile"])
      self.assertEqual(
          stack_fill["identity"],
          "llvm-exact-stack-local-fill:exact_stack_fill:"
          f"{stack_fill['call_instruction_ordinal']}->"
          "__ebpfos_component_llvm_memset_p0_i64:32:24:0")
      self.assertEqual(
          stack_fill["relation_kind"],
          "bounded-stack-local-subobject-fill")
      self.assertEqual(
          stack_fill["transform"], "llvm-exact-stack-fill-stores")
      self.assertEqual(
          stack_fill["write_effect"],
          "caller-stack-local-subobject-fill")
      self.assertTrue(stack_fill["fail_closed_on_ambiguity"])
      nonzero_stack_fill = stack_fills["exact_nonzero_stack_fill"]
      self.assertEqual(nonzero_stack_fill["alloca_object_span"], 56)
      self.assertEqual(nonzero_stack_fill["slice_offset"], 32)
      self.assertEqual(nonzero_stack_fill["slice_length"], 24)
      self.assertEqual(nonzero_stack_fill["fill_value"], 0xa5)
      self.assertEqual(nonzero_stack_fill["slice_alignment"], 8)
      self.assertEqual(nonzero_stack_fill["store_count"], 3)
      self.assertFalse(nonzero_stack_fill["input_is_volatile"])
      self.assertTrue(nonzero_stack_fill["emitted_stores_volatile"])
      exact_fill_ir = re.search(
          r"define[^@]*@exact_stack_fill\([^}]+\}", pre_inline_ir)
      self.assertIsNotNone(exact_fill_ir)
      self.assertNotIn(
          "call void @__ebpfos_component_llvm_memset_p0_i64",
          exact_fill_ir.group(0))
      self.assertEqual(
          exact_fill_ir.group(0).count("store volatile i64 0"), 3)
      nonzero_fill_ir = re.search(
          r"define[^@]*@exact_nonzero_stack_fill\([^}]+\}", pre_inline_ir)
      self.assertIsNotNone(nonzero_fill_ir)
      self.assertNotIn(
          "call void @__ebpfos_component_llvm_memset_p0_i64",
          nonzero_fill_ir.group(0))
      self.assertEqual(
          nonzero_fill_ir.group(0).count(
              "store volatile i64 -6510615555426900571"), 3)
      for rejected_function in (
          "reject_dynamic_stack_fill", "reject_ambiguous_stack_fill",
          "reject_out_of_bounds_stack_fill", "reject_volatile_stack_fill",
          "reject_misaligned_stack_fill",
          "reject_non_multiple_stack_fill"):
        rejected_ir = re.search(
            rf"define[^@]*@{rejected_function}\([^}}]+\}}", pre_inline_ir)
        self.assertIsNotNone(rejected_ir)
        self.assertIn(
            "call void @__ebpfos_component_llvm_memset_p0_i64",
            rejected_ir.group(0))
      self.assertEqual(len(payload["stack_local_copies"]), 2)
      stack_copies = {
          record["caller_function"]: record
          for record in payload["stack_local_copies"]}
      stack_copy = stack_copies["exact_stack_copy"]
      self.assertEqual(
          stack_copy["callee_function"],
          "__ebpfos_component_llvm_memcpy_p0_p0_i64")
      self.assertEqual(stack_copy["call_instruction_ordinal"], 3)
      self.assertEqual(stack_copy["alloca_object_span"], 56)
      self.assertEqual(stack_copy["slice_offset"], 32)
      self.assertEqual(stack_copy["slice_length"], 24)
      self.assertEqual(stack_copy["destination_alignment"], 16)
      self.assertEqual(stack_copy["source_alignment"], 16)
      self.assertEqual(stack_copy["load_width_bytes"], 0)
      self.assertEqual(stack_copy["store_width_bytes"], 0)
      self.assertEqual(stack_copy["load_count"], 0)
      self.assertEqual(stack_copy["store_count"], 0)
      self.assertEqual(stack_copy["emitted_load_alignment"], 0)
      self.assertEqual(stack_copy["emitted_store_alignment"], 0)
      self.assertFalse(stack_copy["input_is_volatile"])
      self.assertFalse(stack_copy["emitted_loads_volatile"])
      self.assertFalse(stack_copy["emitted_stores_volatile"])
      self.assertEqual(
          stack_copy["identity"],
          "llvm-exact-aligned-stack-local-copy:exact_stack_copy:3->"
          "__ebpfos_component_llvm_memcpy_p0_p0_i64:56:32:24:16:16:0:0:0")
      self.assertEqual(
          stack_copy["relation_kind"],
          "bounded-stack-local-subobject-copy")
      self.assertEqual(
          stack_copy["transform"], "llvm-stack-local-copy-intrinsic")
      self.assertEqual(
          stack_copy["write_effect"],
          "caller-stack-local-subobject-copy")
      self.assertTrue(stack_copy["fail_closed_on_ambiguity"])
      full_stack_copy = stack_copies["exact_full_stack_copy"]
      self.assertEqual(full_stack_copy["call_instruction_ordinal"], 2)
      self.assertEqual(full_stack_copy["alloca_object_span"], 24)
      self.assertEqual(full_stack_copy["slice_offset"], 0)
      self.assertEqual(full_stack_copy["slice_length"], 24)
      self.assertEqual(full_stack_copy["destination_alignment"], 8)
      self.assertEqual(full_stack_copy["source_alignment"], 8)
      self.assertEqual(full_stack_copy["load_count"], 0)
      self.assertEqual(full_stack_copy["store_count"], 0)
      self.assertEqual(
          full_stack_copy["identity"],
          "llvm-exact-aligned-stack-local-copy:exact_full_stack_copy:2->"
          "__ebpfos_component_llvm_memcpy_p0_p0_i64:24:0:24:8:8:0:0:0")
      for accepted_function in (
          "exact_stack_copy", "exact_full_stack_copy"):
        accepted_ir = re.search(
            rf"define[^@]*@{accepted_function}\([^}}]+\}}", pre_inline_ir)
        self.assertIsNotNone(accepted_ir)
        self.assertNotIn(
            "call void @__ebpfos_component_llvm_memcpy_p0_p0_i64",
            accepted_ir.group(0))
        self.assertIn("call void @llvm.memcpy.p0.p0.i64(", accepted_ir.group(0))
        self.assertIn("i64 24, i1 false", accepted_ir.group(0))
        self.assertNotIn("load volatile i64", accepted_ir.group(0))
        self.assertNotIn("store volatile i64", accepted_ir.group(0))
      for rejected_function in (
          "reject_dynamic_stack_copy", "reject_ambiguous_stack_copy",
          "reject_out_of_bounds_stack_copy",
          "reject_volatile_stack_copy",
          "reject_misaligned_destination_stack_copy",
          "reject_misaligned_source_stack_copy",
          "reject_non_multiple_stack_copy", "reject_zero_stack_copy"):
        rejected_ir = re.search(
            rf"define[^@]*@{rejected_function}\([^}}]+\}}", pre_inline_ir)
        self.assertIsNotNone(rejected_ir)
        self.assertIn(
            "call void @__ebpfos_component_llvm_memcpy_p0_p0_i64",
            rejected_ir.group(0))
      self.assertEqual(len(payload["exact_aligned_copies"]), 1)
      exact_copy = payload["exact_aligned_copies"][0]
      self.assertEqual(set(exact_copy), {
          "call_instruction_ordinal", "callee_function", "caller_function",
          "copy_length", "destination_alignment",
          "destination_dereferenceable_bytes", "emitted_load_alignment",
          "emitted_loads_volatile", "emitted_store_alignment",
          "emitted_stores_volatile", "fail_closed_on_ambiguity", "identity",
          "input_is_volatile", "load_count", "load_width_bytes",
          "relation_kind", "source_alignment",
          "source_dereferenceable_bytes", "store_count", "store_width_bytes",
          "transform", "write_effect",
      })
      self.assertEqual(exact_copy["call_instruction_ordinal"], 1)
      self.assertEqual(
          exact_copy["callee_function"],
          "__ebpfos_component_llvm_memcpy_p0_p0_i64")
      self.assertEqual(exact_copy["caller_function"], "exact_aligned_copy")
      self.assertEqual(exact_copy["copy_length"], 16)
      self.assertEqual(exact_copy["destination_alignment"], 16)
      self.assertEqual(exact_copy["destination_dereferenceable_bytes"], 32)
      self.assertEqual(exact_copy["source_alignment"], 8)
      self.assertEqual(exact_copy["source_dereferenceable_bytes"], 16)
      self.assertEqual(exact_copy["load_width_bytes"], 0)
      self.assertEqual(exact_copy["store_width_bytes"], 0)
      self.assertEqual(exact_copy["load_count"], 0)
      self.assertEqual(exact_copy["store_count"], 0)
      self.assertEqual(exact_copy["emitted_load_alignment"], 0)
      self.assertEqual(exact_copy["emitted_store_alignment"], 0)
      self.assertFalse(exact_copy["input_is_volatile"])
      self.assertFalse(exact_copy["emitted_loads_volatile"])
      self.assertFalse(exact_copy["emitted_stores_volatile"])
      self.assertTrue(exact_copy["fail_closed_on_ambiguity"])
      self.assertEqual(
          exact_copy["identity"],
          "llvm-exact-aligned-copy:exact_aligned_copy:1->"
          "__ebpfos_component_llvm_memcpy_p0_p0_i64:16:16:32:8:16:0:0:0")
      self.assertEqual(
          exact_copy["relation_kind"], "bounded-exact-aligned-copy")
      self.assertEqual(
          exact_copy["transform"],
          "llvm-exact-aligned-copy-intrinsic")
      self.assertEqual(
          exact_copy["write_effect"], "exact-aligned-object-copy")
      exact_copy_ir = re.search(
          r"define[^@]*@exact_aligned_copy\([^}]+\}", pre_inline_ir)
      self.assertIsNotNone(exact_copy_ir)
      self.assertNotIn(
          "call void @__ebpfos_component_llvm_memcpy_p0_p0_i64",
          exact_copy_ir.group(0))
      self.assertIn("call void @llvm.memcpy.p0.p0.i64(", exact_copy_ir.group(0))
      self.assertIn("ptr align 16 dereferenceable(32) %destination",
                    exact_copy_ir.group(0))
      self.assertIn("ptr align 8 dereferenceable(16) %source",
                    exact_copy_ir.group(0))
      self.assertIn("i64 16, i1 false", exact_copy_ir.group(0))
      self.assertNotIn("load volatile i64", exact_copy_ir.group(0))
      self.assertNotIn("store volatile i64", exact_copy_ir.group(0))
      legacy_copy = dict(exact_copy)
      legacy_copy.update({
          "transform": "llvm-exact-aligned-copy-load-stores",
          "load_count": 2, "store_count": 2,
          "load_width_bytes": 8, "store_width_bytes": 8,
          "emitted_load_alignment": 8, "emitted_store_alignment": 8,
          "emitted_loads_volatile": True, "emitted_stores_volatile": True,
          "identity": exact_copy["identity"].removesuffix(":0:0:0") + ":8:2:2",
      })
      for validator, error in (
          (request.validate_exact_aligned_copies, request.RequestError),
          (successor_image.validate_exact_aligned_copies, successor_image.ImageError),
      ):
        self.assertEqual(validator([exact_copy]), [exact_copy])
        self.assertEqual(validator([legacy_copy]), [legacy_copy])
        for original, replacement in ((exact_copy, legacy_copy),
                                      (legacy_copy, exact_copy)):
          for field in (
              "transform", "load_count", "store_count", "load_width_bytes",
              "store_width_bytes", "emitted_load_alignment",
              "emitted_store_alignment", "emitted_loads_volatile",
              "emitted_stores_volatile", "identity",
          ):
            with self.subTest(validator=validator.__module__, field=field):
              hybrid = dict(original)
              hybrid[field] = replacement[field]
              with self.assertRaises(error):
                validator([hybrid])
        unknown = dict(exact_copy, transform="unknown")
        with self.assertRaises(error):
          validator([unknown])
      for rejected_function in (
          "reject_dynamic_aligned_copy", "reject_oversized_aligned_copy",
          "reject_volatile_aligned_copy",
          "reject_misaligned_destination_aligned_copy",
          "reject_misaligned_source_aligned_copy",
          "reject_short_destination_aligned_copy",
          "reject_short_source_aligned_copy",
          "reject_missing_destination_dereferenceable_aligned_copy",
          "reject_missing_source_dereferenceable_aligned_copy",
          "reject_non_multiple_aligned_copy", "reject_zero_aligned_copy"):
        rejected_ir = re.search(
            rf"define[^@]*@{rejected_function}\([^}}]+\}}", pre_inline_ir)
        self.assertIsNotNone(rejected_ir)
        self.assertIn(
            "call void @__ebpfos_component_llvm_memcpy_p0_p0_i64",
            rejected_ir.group(0))
      self.assertEqual(len(payload["arena_pointer_identities"]), 1)
      pointer_identity = payload["arena_pointer_identities"][0]
      self.assertEqual(pointer_identity["caller_function"], "consume_inode")
      self.assertEqual(pointer_identity["callee_function"], "pointer_bucket")
      self.assertEqual(pointer_identity["object_type"], "struct.inode")
      self.assertEqual(pointer_identity["source_functions"], ["consume_inode"])
      self.assertEqual(pointer_identity["source_parameter_index"], 0)
      self.assertEqual(pointer_identity["lowering_count_policy"],
                       "canonical-bpf-relocation-closure")
      self.assertEqual(pointer_identity["canonical_address"],
                       "runtime-base-plus-map-value-offset")
      self.assertEqual(pointer_identity["pointer_integer_use"],
                       "pure-returned-global-bucket-index")
      self.assertEqual(pointer_identity["ownership_proof"],
                       "source-mutable-object-propagation-call-chain")
      self.assertEqual(pointer_identity["transform"],
                       "llvm-canonical-arena-address-token")
      self.assertTrue(pointer_identity["fail_closed_on_ambiguity"])
      self.assertEqual(len(payload["arena_member_pointers"]), 2)
      member_pointer = next(
          record for record in payload["arena_member_pointers"]
          if record["object_type"] == "struct.super_block")
      nested_member_pointer = next(
          record for record in payload["arena_member_pointers"]
          if record["object_type"] == "struct.owner_operations")
      self.assertEqual(member_pointer["function"], "consume_inode")
      self.assertEqual(member_pointer["source_functions"],
                       ["consume_inode"])
      self.assertEqual(member_pointer["source_parameter_index"], 0)
      self.assertEqual(member_pointer["source_object_type"], "struct.inode")
      self.assertEqual(member_pointer["object_type"], "struct.super_block")
      self.assertGreaterEqual(member_pointer["verifier_object_span"], 40)
      self.assertGreaterEqual(member_pointer["typed_gep_use_count"], 1)
      self.assertEqual(member_pointer["member_pointer_depth"], 1)
      self.assertEqual(member_pointer["failure_effect"],
                       "__ebpfos_koperation_test_fail")
      self.assertEqual(member_pointer["invalid_pointer_effect"],
                       "source-invariant-failure-effect")
      self.assertEqual(member_pointer["lowering_count_policy"],
                       "canonical-bpf-relocation-closure")
      self.assertEqual(member_pointer["ownership_proof"],
                       "source-mutable-object-call-chain-and-runtime-arena-bound")
      self.assertEqual(member_pointer["relation_kind"],
                       "source-arena-member-pointer")
      self.assertEqual(member_pointer["transform"],
                       "llvm-arena-member-pointer")
      self.assertEqual(member_pointer["use_effect"], "typed-gep-only")
      self.assertTrue(member_pointer["fail_closed_on_ambiguity"])
      self.assertEqual(nested_member_pointer["function"], "consume_inode")
      self.assertEqual(nested_member_pointer["source_functions"],
                       ["consume_inode"])
      self.assertEqual(nested_member_pointer["source_parameter_index"], 0)
      self.assertEqual(nested_member_pointer["source_object_type"],
                       "struct.super_block")
      self.assertEqual(nested_member_pointer["object_type"],
                       "struct.owner_operations")
      self.assertGreaterEqual(
          nested_member_pointer["verifier_object_span"], 56)
      self.assertEqual(nested_member_pointer["typed_gep_use_count"], 1)
      self.assertEqual(nested_member_pointer["member_pointer_depth"], 2)
      self.assertEqual(nested_member_pointer["source_relation_identity"],
                       member_pointer["identity"])
      self.assertEqual(nested_member_pointer["failure_effect"],
                       "__ebpfos_koperation_test_fail")
      self.assertEqual(nested_member_pointer["lowering_count_policy"],
                       "canonical-bpf-relocation-closure")
      self.assertEqual(
          nested_member_pointer["ownership_proof"],
          "source-mutable-object-call-chain-and-runtime-arena-bound")
      self.assertEqual(nested_member_pointer["relation_kind"],
                       "source-arena-member-pointer")
      self.assertEqual(nested_member_pointer["transform"],
                       "llvm-arena-member-pointer")
      self.assertEqual(nested_member_pointer["use_effect"],
                       "typed-gep-only")
      self.assertTrue(nested_member_pointer["fail_closed_on_ambiguity"])
      request.load_pointer_provenance(sidecar, transformed)
      legacy_stack = dict(stack_copy)
      legacy_stack.update({
          "transform": "llvm-exact-stack-copy-load-stores",
          "load_count": 3, "store_count": 3,
          "load_width_bytes": 8, "store_width_bytes": 8,
          "emitted_load_alignment": 8, "emitted_store_alignment": 8,
          "emitted_loads_volatile": True, "emitted_stores_volatile": True,
          "identity": stack_copy["identity"].removesuffix(":0:0:0") + ":8:3:3",
      })
      def validate_stack_copy(record):
        copy_payload = json.loads(json.dumps(payload))
        copy_payload["stack_local_copies"] = [record]
        copy_sidecar = tmp_path / "stack-copy-variant.json"
        copy_sidecar.write_text(json.dumps(copy_payload))
        return request.load_pointer_provenance(copy_sidecar, transformed)
      validate_stack_copy(stack_copy)
      validate_stack_copy(legacy_stack)
      for original, replacement in ((stack_copy, legacy_stack),
                                    (legacy_stack, stack_copy)):
        for field in (
            "transform", "load_count", "store_count", "load_width_bytes",
            "store_width_bytes", "emitted_load_alignment",
            "emitted_store_alignment", "emitted_loads_volatile",
            "emitted_stores_volatile", "identity",
        ):
          with self.subTest(stack_copy_field=field):
            hybrid = dict(original)
            hybrid[field] = replacement[field]
            with self.assertRaises(request.RequestError):
              validate_stack_copy(hybrid)
      for field, value in (("load_count", 0.0), ("store_width_bytes", False),
                           ("transform", "unknown")):
        with self.assertRaises(request.RequestError):
          validate_stack_copy(dict(stack_copy, **{field: value}))
      for field in (
          "load_width_bytes", "store_width_bytes",
          "emitted_load_alignment", "emitted_store_alignment"):
        malformed_payload = json.loads(json.dumps(payload))
        malformed_payload["exact_aligned_copies"][0][field] = 8.0
        malformed_sidecar = tmp_path / f"malformed-{field}.json"
        malformed_sidecar.write_text(json.dumps(malformed_payload))
        with self.assertRaisesRegex(
            request.RequestError, "exact aligned copy identity is invalid"):
          request.load_pointer_provenance(malformed_sidecar, transformed)
      for field in ("caller_function", "identity"):
        malformed_payload = json.loads(json.dumps(payload))
        malformed_payload["exact_aligned_copies"][0][field] = ["invalid"]
        malformed_sidecar = tmp_path / f"malformed-{field}.json"
        malformed_sidecar.write_text(json.dumps(malformed_payload))
        with self.assertRaisesRegex(
            request.RequestError, "exact aligned copy identity is invalid"):
          request.load_pointer_provenance(malformed_sidecar, transformed)
      self.assertEqual(len(payload["records"]), 2)
      self.assertEqual(len(payload["mutable_propagations"]), 1)
      propagation = payload["mutable_propagations"][0]
      self.assertEqual(member_pointer["source_relation_identity"],
                       propagation["identity"])
      self.assertEqual(propagation["source_object_type"], "struct.dentry")
      self.assertEqual(propagation["object_type"], "struct.inode")
      self.assertEqual(propagation["consumer_functions"], ["consume_inode"])
      self.assertEqual(propagation["consumer_inline_function"],
                       "consume_inode")
      self.assertEqual(propagation["consumer_inline_call_count"], 1)
      self.assertEqual(propagation["consumer_inline_transform"],
                       "llvm-callsite-always-inline")
      self.assertEqual(propagation["call_depth_effect"],
                       "remove-one-propagation-consumer-frame")
      self.assertEqual(propagation["loop_progress_functions"],
                       ["mark_inode_state", "settle_inode"])
      self.assertEqual(propagation["loop_progress_call_count"], 2)
      self.assertEqual(propagation["loop_progress_transform"],
                       "llvm-always-inline-state-transition")
      self.assertGreater(propagation["loop_control_flow_branches"], 0)
      self.assertEqual(propagation["retry_jump_sequence_budget"], 4096)
      self.assertEqual(
          propagation["maximum_loop_retries"],
          min(256, 4096 // propagation["loop_control_flow_branches"]))
      self.assertEqual(
          propagation["loop_retry_bound"],
          "source-state-transition-and-upstream-jump-sequence-budget")
      self.assertEqual(propagation["loop_retry_bound_transform"],
                       "llvm-loop-carried-ssa")
      self.assertEqual(
          propagation["loop_retry_exhaustion"],
          "return-with-successor-owned-object-retained")
      self.assertEqual(propagation["arena_root_binding_count"], 1)
      self.assertEqual(propagation["mutability"],
                       "successor-owned-writable-arena")
      self.assertEqual(propagation["ownership_proof"],
                       "source-member-load-with-successor-arena-bound")
      self.assertEqual(propagation["relation_kind"],
                       "source-mutable-object-propagation")
      self.assertEqual(propagation["invalid_pointer_effect"],
                       "skip-source-function")
      self.assertEqual(propagation["write_effect"],
                       "source-function-preserved-on-valid-object")
      self.assertTrue(propagation["fail_closed_on_ambiguity"])
      self.assertGreater(propagation["load_instruction_ordinal"], 0)
      self.assertGreaterEqual(propagation["verifier_object_span"], 292)
      progress = payload["progress_induction"]
      self.assertEqual(len(payload["pointer_links"]), 1)
      pointer_link = payload["pointer_links"][0]
      direct = next(record for record in payload["records"]
                    if record["representation"] == "typed-object-chain")
      record = next(record for record in payload["records"]
                    if record["representation"] ==
                    "embedded-node-to-object-base")
      for record in payload["records"]:
        self.assertEqual(
            record["chain_bound"],
            "successor-cache-and-upstream-jump-sequence-budget")
        self.assertEqual(record["chain_bound_transform"],
                         "llvm-loop-carried-ssa")
        self.assertEqual(record["maximum_chain_iterations"], 1)
        self.assertEqual(record["function"], "target")
        self.assertEqual(record["progress_callers"], ["finish_progress"])
        self.assertEqual(
            record["terminating_condition_function"], "lock_for_progress")
        self.assertEqual(record["terminating_condition_call_count"], 1)
        self.assertEqual(
            record["terminating_condition_progress_edge_count"], 1)
        self.assertEqual(
            record["terminating_condition_argument"], "progress-result")
        self.assertEqual(
            record["terminating_condition_transform"], "llvm-always-inline")
        self.assertEqual(
            record["control_flow_identity"],
            "target->[finish_progress]->lock_for_progress=>inline[finish_progress]")
      for provenance_record in payload["records"]:
        self.assertEqual(provenance_record["progress_function_transform"],
                         "llvm-callsite-always-inline")
        self.assertEqual(provenance_record["lowered_instance_count"], 2)
        self.assertEqual(provenance_record["progress_inline_caller"],
                         "finish_progress")
        self.assertEqual(provenance_record["progress_function_call_count"], 2)
      self.assertIsNone(direct["allocator_cache_global"])
      self.assertEqual(direct["object_type"], "struct.list_head")
      self.assertEqual(direct["canonical_access_offset"], 0)
      self.assertEqual(direct["projection_offset"], 0)
      self.assertEqual(direct["progress_source_offset"], 0)
      self.assertEqual(direct["verifier_object_span"], 16)
      self.assertEqual(direct["comparison_predicate"], "eq-null")
      self.assertTrue(direct["backedge_on_nonnull"])
      self.assertEqual(direct["mutability"],
                       "successor-owned-writable-arena")
      self.assertEqual(direct["ownership_proof"],
                       "unique-successor-stack-alloca-store")
      self.assertEqual(direct["write_effect"],
                       "callee-mutates-embedded-object")
      self.assertEqual(direct["initial_cast"],
                       "successor-mutable-map-value")
      self.assertEqual(direct["progress_cast"],
                       "successor-mutable-map-value")
      self.assertEqual(direct["kfunc_call_count"], 0)
      self.assertEqual(direct["arena_root_binding_count"], 4)
      self.assertIsNone(direct["kfunc_symbol"])
      self.assertEqual(direct["runtime_virtual_base"], 0xffffffff90000000)
      self.assertEqual(direct["runtime_arena_bytes"], 33554432)
      self.assertLess(direct["initial_load_instruction_ordinal"],
                      direct["progress_load_instruction_ordinal"])
      self.assertEqual(record["relation_kind"],
                       "null-terminated-pointer-chain")
      self.assertEqual(record["canonical_access_offset"], -152)
      self.assertEqual(record["projection_offset"], 152)
      self.assertEqual(record["verifier_object_span"], 160)
      self.assertEqual(record["comparison_predicate"], "eq-null")
      self.assertEqual(record["allocator_cache_global"], "__dentry_cache")
      self.assertEqual(record["object_type"], "struct.dentry")
      self.assertTrue(record["backedge_on_nonnull"])
      self.assertLess(record["initial_load_instruction_ordinal"],
                      record["progress_load_instruction_ordinal"])
      self.assertEqual(record["initial_cast"],
                       "bpf-rdonly-cast-btf")
      self.assertEqual(record["progress_cast"],
                       "bpf-rdonly-cast-btf")
      self.assertEqual(record["emitted_access_offset"], 0)
      self.assertEqual(record["progress_source_offset"], 152)
      self.assertEqual(record["kfunc_symbol"], "bpf_rdonly_cast")
      self.assertEqual(record["kfunc_call_count"], 4)
      self.assertEqual(record["arena_root_binding_count"], 0)
      self.assertGreater(record["object_btf_id"], 0)
      self.assertGreater(record["kfunc_btf_id"], 0)
      self.assertEqual(progress["function"], "target")
      self.assertEqual(progress["object_type"], "struct.dentry")
      self.assertEqual(progress["allocator_cache_global"], "__dentry_cache")
      self.assertEqual(progress["verifier_object_span"], 168)
      self.assertEqual(progress["lowered_instance_count"], 2)
      self.assertEqual(progress["arena_root_binding_count"], 2)
      self.assertEqual(progress["mutability"],
                       "successor-owned-writable-arena")
      self.assertEqual(progress["ownership_proof"],
                       "source-member-load-with-successor-arena-bound")
      self.assertEqual(progress["pointer_control"],
                       "progress-pointer-source-condition-and-arena-bound")
      self.assertEqual(progress["progress_bound"],
                       "successor-cache-and-upstream-jump-sequence-budget")
      self.assertEqual(progress["progress_bound_transform"],
                       "llvm-loop-carried-ssa")
      self.assertGreater(progress["progress_control_flow_branches"], 0)
      self.assertEqual(progress["progress_jump_sequence_budget"], 4096)
      self.assertEqual(progress["relation_kind"],
                       "returned-progress-induction")
      self.assertEqual(progress["representation"],
                       "source-loaded-mutable-object")
      self.assertEqual(progress["root_comparison"], "eq-current-object")
      self.assertEqual(progress["termination_transform"],
                       "llvm-visible-source-condition-pointer-and-ssa-arena-bound")
      self.assertTrue(progress["fail_closed_on_ambiguity"])
      self.assertGreater(progress["load_instruction_ordinal"], 0)
      self.assertEqual(progress["runtime_virtual_base"], 0xffffffff90000000)
      self.assertEqual(progress["runtime_arena_bytes"], 33554432)
      self.assertEqual(
          progress["maximum_progress_iterations"],
          min(256, 4096 // progress["progress_control_flow_branches"]))
      self.assertEqual(progress["relocation_symbol"],
                       progress["arena_root_symbol"])
      self.assertNotEqual(progress["arena_root_symbol"],
                          direct["arena_root_symbol"])
      self.assertEqual(
          len({record["identity"] for record in payload["records"]} |
              {progress["identity"], pointer_link["identity"]}), 4)
      self.assertEqual(pointer_link["function"], "target")
      self.assertEqual(pointer_link["source_object_type"], "struct.dentry")
      self.assertEqual(pointer_link["object_type"], "struct.super_block")
      self.assertEqual(pointer_link["verifier_object_span"], 48)
      self.assertEqual(pointer_link["lowered_instance_count"], 2)
      self.assertEqual(pointer_link["arena_root_binding_count"], 2)
      self.assertEqual(pointer_link["mutability"],
                       "successor-owned-writable-arena")
      self.assertEqual(pointer_link["ownership_proof"],
                       "source-member-load-with-successor-arena-bound")
      self.assertEqual(pointer_link["relation_kind"],
                       "source-mutable-object-link")
      self.assertEqual(pointer_link["invalid_pointer_effect"],
                       "skip-source-effect")
      self.assertEqual(pointer_link["write_effect"],
                       "source-call-preserved-on-valid-object")
      self.assertTrue(pointer_link["fail_closed_on_ambiguity"])
      self.assertGreater(pointer_link["load_instruction_ordinal"], 0)
      self.assertGreater(pointer_link["call_instruction_ordinal"],
                         pointer_link["load_instruction_ordinal"])
      self.assertEqual(pointer_link["relocation_symbol"],
                       pointer_link["arena_root_symbol"])
      self.assertNotIn(pointer_link["arena_root_symbol"],
                       {direct["arena_root_symbol"],
                        progress["arena_root_symbol"]})
      inlined = tmp_path / "inlined.ll"
      subprocess.run([
          "opt", "--passes=always-inline,verify", "-S", str(transformed),
          "-o", str(inlined),
      ], check=True)
      inlined.replace(transformed)
      transformed_ir = transformed.read_text()
      self.assertIn("__ebpfos_successor_mutable_progress_arena_root",
                    transformed_ir)
      self.assertIn("__ebpfos_successor_mutable_link_arena_root",
                    transformed_ir)
      self.assertIn("__ebpfos_successor_mutable_propagation_arena_root",
                    transformed_ir)
      self.assertIn(pointer_identity["arena_root_symbol"], pre_inline_ir)
      self.assertIn(member_pointer["arena_root_symbol"], pre_inline_ir)
      self.assertIn(nested_member_pointer["arena_root_symbol"], pre_inline_ir)
      self.assertGreaterEqual(
          pre_inline_ir.count("ebpfos.member.pointer.outside.arena"), 2)
      self.assertRegex(
          pre_inline_ir,
          re.compile(
              r"getelementptr inbounds %struct\.owner_operations, ptr "
              r"%ebpfos\.member\.mutable\.object(?:\.[0-9]+)?"))
      member_body = re.search(
          r"define[^@]*@consume_inode\([^}]+\}", pre_inline_ir)
      self.assertIsNotNone(member_body)
      member_failure_branch = re.search(
          r"br i1 %ebpfos\.member\.pointer\.outside\.arena, "
          r"label %(?P<label>[-A-Za-z$._0-9]+),",
          member_body.group(0))
      self.assertIsNotNone(member_failure_branch)
      self.assertRegex(
          member_body.group(0),
          re.compile(
              rf"(?:^|\n){re.escape(member_failure_branch.group('label'))}:"
              r"[^}]+call .*@__ebpfos_koperation_test_fail",
              re.S))
      self.assertIn("ebpfos.propagated.object.outside.arena", transformed_ir)
      self.assertIn("volatile", transformed_ir)
      self.assertIn("ebpfos.progress.termination.condition", transformed_ir)
      self.assertIn("ebpfos.progress.termination.bounded", transformed_ir)
      self.assertIn("ebpfos.progress.budget.next", transformed_ir)
      self.assertIn("ebpfos.pointer.chain.exhausted", transformed_ir)
      self.assertIn("ebpfos.pointer.chain.stop", transformed_ir)
      self.assertIn("ebpfos.mutable.retry.budget", transformed_ir)
      self.assertIn("ebpfos.mutable.retry.available", transformed_ir)
      self.assertIn("ebpfos.mutable.retry.next", transformed_ir)
      self.assertRegex(transformed_ir,
                       re.compile(r"ebpfos\.progress\.budget = phi i32"))
      self.assertRegex(
          transformed_ir,
          re.compile(r"phi ptr .*%ebpfos\.progress\.object.*"
                     r"%ebpfos\.pointer\.progress"))
      self.assertIn("icmp eq ptr", transformed_ir)
      self.assertNotRegex(
          transformed_ir, re.compile(r"call .*@lock_for_progress"))
      self.assertNotRegex(
          transformed_ir, re.compile(r"call .*@settle_inode"))
      self.assertNotRegex(
          transformed_ir, re.compile(r"call .*@mark_inode_state"))
      self.assertNotRegex(
          transformed_ir, re.compile(r"call .*@consume_inode"))
      self.assertNotRegex(
          transformed_ir, re.compile(r"call .*@init_local_wait"))
      mutable_body = re.search(
          r"define[^@]*@reject_mutable_backing\([^}]+\}", transformed_ir)
      self.assertIsNotNone(mutable_body)
      self.assertRegex(mutable_body.group(0),
                       re.compile(r"call .*@inode_backing"))
      self.assertNotIn("__ebpfos_bpf_rdonly_cast_return_",
                       mutable_body.group(0))
      stack_identity_body = re.search(
          r"define[^@]*@reject_stack_pointer_identity\([^}]+\}",
          transformed_ir)
      self.assertIsNotNone(stack_identity_body)
      # The stack-derived-pointer negative is a value property, not a
      # call-boundary shape: the pass inliners may erase the pointer_bucket
      # boundary, so assert the substance at the payload level (robust to
      # inlining), not by regex on a transient IR shape.
      self.assertNotIn("ebpfos.identity", stack_identity_body.group(0))
      self.assertFalse(
          any(
              "reject_stack_pointer_identity" in record.get(
                  "source_functions", [])
              or record.get("caller_function") ==
              "reject_stack_pointer_identity"
              for record in payload["arena_pointer_identities"]),
          "an arena pointer identity was minted for the stack-derived pointer")
      self.assertIn(read_only_return["relocation_symbol"], transformed_ir)
      bpf_object = tmp_path / "transformed.o"
      subprocess.run(
          ["llc", "-march=bpf", "-filetype=obj", str(transformed),
           "-o", str(bpf_object)], check=True)
      text_section = tmp_path / "transformed.text"
      subprocess.run(
          ["llvm-objcopy", f"--dump-section=program={text_section}",
           str(bpf_object)], check=True)
      code = text_section.read_bytes()
      instructions = [struct.unpack_from("<BBhi", code, offset)
                      for offset in range(0, len(code), 8)]
      self.assertTrue(any(immediate == progress["maximum_progress_iterations"]
                          for _, _, _, immediate in instructions))
      self.assertTrue(all(offset == 0 and immediate == 0
                          for opcode, _, offset, immediate in instructions
                          if opcode == 0xbf))
      self.assertGreaterEqual(
          sum(1 for _, _, _, immediate in instructions
              if immediate == 33554416),
          2,
      )
      pointer_loads = [index for index, (opcode, _, _, _)
                       in enumerate(instructions) if opcode == 0x79]
      calls = [index for index, (opcode, _, _, _)
               in enumerate(instructions) if opcode == 0x85]
      self.assertGreaterEqual(len(calls), 2)
      self.assertGreaterEqual(len(pointer_loads), 4)
      progress_loads = [index for index, (opcode, _, offset, _)
                        in enumerate(instructions)
                        if opcode == 0x79 and offset == 152]
      self.assertEqual(len(progress_loads), 4)
      progress_load = progress_loads[-1]
      termination = next(
          index for index in range(progress_load + 1, len(instructions))
          if instructions[index][0] & 0x07 in (5, 6) and
          instructions[index][0] != 0x85)
      self.assertLess(progress_load, termination)
      direct_progress = [index for index, (opcode, _, offset, _)
                         in enumerate(instructions)
                         if opcode == 0x79 and offset == 0]
      self.assertTrue(direct_progress)
      direct_backedges = [index for index, instruction in
                          enumerate(instructions)
                          if instruction[0] & 0x07 in (5, 6) and
                          instruction[2] < 0]
      self.assertTrue(direct_backedges)
      subprogram_text = tmp_path / "transformed.subprograms.text"
      subprocess.run(
          ["llvm-objcopy", f"--dump-section=.text={subprogram_text}",
           str(bpf_object)], check=True)
      subprogram_code = subprogram_text.read_bytes()
      subprogram_instructions = [
          struct.unpack_from("<BBhi", subprogram_code, offset)
          for offset in range(0, len(subprogram_code), 8)
      ]
      all_instructions = [*instructions, *subprogram_instructions]
      self.assertTrue(any(opcode == 0x1f
                          for opcode, _, _, _ in all_instructions))
      self.assertTrue(any(opcode == 0x2f
                          for opcode, _, _, _ in all_instructions))
      self.assertTrue(all(offset == 0 and immediate == 0
                          for opcode, _, offset, immediate in all_instructions
                          if opcode == 0xbf))
      state_stores = [
          index for index, (opcode, _, offset, _) in
          enumerate(subprogram_instructions)
          if opcode in {0x62, 0x63} and offset == 288
      ]
      state_backedges = [
          index for index, instruction in enumerate(subprogram_instructions)
          if instruction[0] & 0x07 in (5, 6) and instruction[2] < 0
      ]
      self.assertTrue(any(
          store < backedge and backedge - store < 32
          for store in state_stores for backedge in state_backedges
      ))
      self.assertTrue(any(
          immediate == propagation["maximum_loop_retries"]
          for _, _, _, immediate in subprogram_instructions
      ))
      self.assertIn("store i64", transformed_ir)
      self.assertIn("%ebpfos.pointer.object", transformed_ir)
      self.assertNotRegex(
          transformed_ir,
          re.compile(r"store .*%ebpfos\.(?:initial|progress)\.object"))
      relocations = subprocess.check_output(
          ["llvm-readelf", "-r", str(bpf_object)], text=True)
      self.assertEqual(relocations.count("bpf_rdonly_cast"), 6)
      self.assertNotIn("lock_for_progress", relocations)
      self.assertNotIn("settle_inode", relocations)
      self.assertNotIn("mark_inode_state", relocations)
      self.assertNotRegex(relocations, re.compile(r"\sconsume_inode(?:\n|$)"))
      self.assertEqual(
          relocations.count("__ebpfos_successor_mutable_arena_root"), 4)
      self.assertEqual(
          relocations.count(
              "__ebpfos_successor_mutable_progress_arena_root"), 2)
      self.assertEqual(
          relocations.count(
              "__ebpfos_successor_mutable_link_arena_root"), 2)
      self.assertEqual(
          relocations.count(
              "__ebpfos_successor_mutable_propagation_arena_root"), 1)
      self.assertGreaterEqual(
          relocations.count(pointer_identity["arena_root_symbol"]), 1)
      self.assertGreaterEqual(
          relocations.count(member_pointer["arena_root_symbol"]), 1)
      self.assertGreaterEqual(
          relocations.count(nested_member_pointer["arena_root_symbol"]), 1)


if __name__ == "__main__":
    unittest.main()
