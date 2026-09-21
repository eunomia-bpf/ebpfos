#!/usr/bin/env python3
"""Compile the percpu-slot-bound reproducer with the project's stock LLVM.

The live BusyBox frontier after the 8G run is a *state explosion*, not a
pointer reject and not identity:

    results/jit-publish-typed-write-priority-65ff-8g-kvm-20260920
    BPF program is too large. Processed 1000001 insn
    errno=28  max_states_per_insn 4  total_states 56971  peak_states 167788

The verifier spends the whole instruction budget in one loop inside
`pcpu_alloc_noprof` (packed 61830-61886):

    61827: r1 = <slot-1 map value + 7408464>   ; pcpu_free_slot
    61829: r9 = *(u32 *)(r1 + 0)               ; the bound, an unknown i32
    61830: w8 += 1
    61831: if w8 s<= w9 goto 61878             ; header test
    ...                                        ; body 61878-61885
    61886: if r7 == r2 goto 61830              ; backedge

`pcpu_free_slot` is `static int ... __ro_after_init` (mm/percpu.c:137) and is
assigned exactly once, at mm/percpu.c:2683.  The successor runtime already
materializes it as a 4-byte object in `.data..ro_after_init`
(`runtime-symbols.ndjson`: name=pcpu_free_slot, bytes=4, virtual_offset
7408464), and the request reads it at 11 packed sites.  The verifier cannot
bound a loop whose trip count is loaded from memory, so each backedge makes a
fresh state and the pinned verifier never converges before
`BPF_COMPLEXITY_LIMIT_INSNS`.

This is the same class as `upstream_repro_trip_extent.ll` (an unbounded trip
count), with a different *source* of the bound: a file-scope
`__ro_after_init` scalar rather than a heap object field.  Both are fixable
the same way -- prove the value's range before the loop -- and both are
*not* stock-LLVM or stock-verifier defects:

  * stock LLVM faithfully emits `load i32, ptr @pcpu_free_slot` with no range
    fact, because the IR carries none;
  * the stock verifier soundly caps the unbounded per-iteration state growth;
  * the project sidecar/runtime owns the fix: an `__ro_after_init` object's
    value is a runtime constant, so the request must either materialize it as
    an immediate or emit one dominating range guard before the loop.

The shared provider is a single noinline internal definition, byte-identical
for both callers, so the loop body is invariant; the only difference between
the two callers is the bound guard.  The test asserts that stock-LLVM codegen
difference (guard present vs absent at the provider call), which is what the
verifier keys on.
"""

import json
import re
import struct
import subprocess
import tempfile
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]
FIXTURE = Path(__file__).with_name("upstream_repro_slot_bound.ll")
# The retained request that reaches the instruction cap on the frozen boot
# kernel, and the runtime image that carries the bound as a 4-byte object.
REQUEST = ROOT / ".build/tujr-typed-write-priority-65ff"
RUNTIME = ROOT / ".build/selfhost-successor-runtime-snapshot-65ff"
SIDECAR = (ROOT / ".build/selfhost-successor-load-image-snapshot-65ff"
           / "llvm-pointer-provenance.json")
# Where the packed loop lives, as verified in the 8G gate's stdout.
SLOT_COMPONENT = 61723
BOUND_LOAD = 61829
LOOP_HEADER = 61830
LOOP_BACKEDGE = 61886
PCPU_FREE_SLOT_OFFSET = 7408464


def function(assembly: str, symbol: str) -> str:
  match = re.search(
      rf"(?ms)^{re.escape(symbol)}:.*?^\s*\.size\s+{re.escape(symbol)},",
      assembly)
  if match is None:
    raise AssertionError(f"missing BPF assembly function {symbol}")
  return match.group(0)


class UpstreamSlotBoundRepro(unittest.TestCase):
  def test_stock_backend_keys_the_loop_bound_on_the_caller_guard(self) -> None:
    with tempfile.TemporaryDirectory() as directory:
      assembly = Path(directory) / "upstream_repro_slot_bound.s"
      subprocess.run(
          ["/usr/bin/llc", "-march=bpfel", "-filetype=asm", str(FIXTURE),
           "-o", str(assembly)], check=True)
      text = assembly.read_text()

    provider = function(text, "upstream_repro_slot_provider")
    unbounded = function(text, "upstream_repro_slot_unbounded")
    bounded = function(text, "upstream_repro_slot_bounded")

    # The shared walk body is byte-identical for every caller.  It loads a
    # word from the indexed cell, advances the slot, carries the sentinel
    # backedge (`if r6 == r0`), and tests the advanced slot against the bound
    # register (`if r5 s> r3`).  That is the packed 61830-61886 shape the
    # verifier cannot converge on, so the body itself cannot carry the bound
    # fact -- only the caller can supply it.
    self.assertRegex(provider, r"\bLBB0_1\b")
    self.assertRegex(provider, r"r[0-9]+ \+= r[0-9]+")
    self.assertRegex(provider, r"if r[0-9]+ s> r[0-9]+ goto")
    self.assertRegex(provider, r"if r[0-9]+ == r[0-9]+ goto LBB0_1")
    self.assertRegex(provider, r"r[0-9]+ = \*\(u64 \*\)\(r[0-9]+ \+ 0\)")

    # The unbounded caller loads the 32-bit `__ro_after_init` word and hands
    # it straight to the provider: no compare against any constant, so the
    # verifier sees an unbounded trip count and the per-backedge state never
    # dedupes before the instruction cap.
    self.assertRegex(unbounded,
                     r"r[0-9]+ = \*\(u32 \*\)\(r[0-9]+ \+ 0\)")
    self.assertIn("call upstream_repro_slot_provider", unbounded)
    self.assertNotRegex(unbounded, r"if r[0-9]+ s> [0-9]+ goto")

    # The bounded caller proves the loaded value is within the constant slot
    # ceiling before the provider call -- the verifier-visible form of the
    # runtime fact for an `__ro_after_init` object -- and that compare
    # dominates the call.
    self.assertIn("call upstream_repro_slot_provider", bounded)
    self.assertRegex(bounded, r"if r[0-9]+ s> [0-9]+ goto")
    self.assertLess(
        bounded.index("if r") if "if r" in bounded else -1,
        bounded.index("call upstream_repro_slot_provider"),
        "the guard must dominate the provider call")



class RetainedRequestSlotBoundTest(unittest.TestCase):
  """The live frontier, recomputable from the retained request alone.

  Skipped unless the built request is present, so the numbers quoted in the
  tree stay measurable rather than believed.
  """

  def setUp(self):
    manifest = REQUEST / "upstream-jit-request.manifest.json"
    program = REQUEST / "program.bpf.bin"
    if not manifest.is_file() or not program.is_file():
      self.skipTest("the retained request is not present")
    self.root = json.loads(manifest.read_text())["root"]
    self.program = program.read_bytes()
    self.layout = {entry["component_identity"]: entry
                   for entry in self.root["component_layout"]}

  def component_at(self, index):
    for entry in self.root["component_layout"]:
      if (entry["body_instruction"] <= index <
          entry["body_instruction"] + entry["packed_instructions"]):
        return entry
    return None

  def test_the_exploding_loop_is_the_pcpu_slot_search(self):
    # The 8G gate spends the whole 1,000,001-instruction budget inside one
    # component.  Pin the exact loop: a header that advances the slot, a test
    # against the bound register, and a backward edge over the body.
    entry = self.component_at(LOOP_HEADER)
    self.assertIsNotNone(entry)
    self.assertEqual(entry["body_instruction"], SLOT_COMPONENT)
    # The loop must not be a forest root: it is reached as a real body, so
    # this is not the severed-call class.
    self.assertNotIn(entry["component_identity"],
                     set(self.root["upstream_call_forest_roots"]))
    back = struct.unpack_from("<BBhi", self.program, LOOP_BACKEDGE * 8)
    self.assertLess(back[2], 0, "the loop must carry a backward edge")
    self.assertEqual(LOOP_BACKEDGE + 1 + back[2], LOOP_HEADER)

  def test_the_loop_bound_is_a_runtime_global_with_no_declared_range(self):
    # The bound register is loaded once, before the loop, from the slot-1
    # runtime layout at the `pcpu_free_slot` offset, as a 32-bit word.  It is
    # an ordinary memory load: nothing in the request declares its range, so
    # the verifier can only see an unknown i32.
    load = struct.unpack_from("<BBhi", self.program, BOUND_LOAD * 8)
    self.assertEqual(load[0], 0x61, "the bound is a 32-bit load")
    self.assertEqual(load[3], 0, "the bound is read at offset zero")
    # The LDDW pair immediately before the bound load names the object; its
    # relocation is what ties the load to the runtime layout offset.
    low, high = BOUND_LOAD - 2, BOUND_LOAD - 1
    self.assertEqual(
        struct.unpack_from("<BBhi", self.program, low * 8)[0], 0x18)
    self.assertEqual(
        struct.unpack_from("<BBhi", self.program, low * 8)[3], 1)
    relocation = [record for record in self.root["address_relocations"]
                  if record.get("instruction") == low]
    self.assertTrue(relocation, "the bound load must carry a relocation")
    self.assertEqual(relocation[0]["arena_offset"], PCPU_FREE_SLOT_OFFSET)
    self.assertEqual(relocation[0]["arena"], "successor-runtime-layout")
    # No declared loop-bound relation covers it, which is why the verifier
    # cannot bound the trip count.
    for key in ("immutable_sentinel_loop_specializations",
                "verifier_pointer_traversal_projections",
                "verifier_constant_countdown_projections",
                "verifier_enclosing_countdown_cycle_projections"):
      self.assertEqual(self.root.get(key, []), [],
                       "no %s relation is declared for this request" % key)

  def test_the_bound_object_is_ro_after_init_in_the_runtime_symbols(self):
    # The claim that makes the fix sound: the bound is written once, before
    # any bpf() call.  The runtime symbol table records the object and its
    # section; `.data..ro_after_init` is the kernel's own statement that the
    # value does not change after init.
    symbols = RUNTIME / "runtime-symbols.ndjson"
    if not symbols.is_file():
      self.skipTest("the retained runtime symbol table is not present")
    matches = []
    for line in symbols.read_text().splitlines():
      record = json.loads(line)
      if record.get("virtual_offset") == PCPU_FREE_SLOT_OFFSET:
        matches.append(record)
    self.assertTrue(matches, "the bound offset must name a runtime object")
    self.assertEqual(matches[0]["name"], "pcpu_free_slot")
    self.assertEqual(matches[0]["bytes"], 4)
    self.assertEqual(matches[0]["section"], ".data..ro_after_init")
    self.assertEqual(matches[0]["implementation"], "canonical-bpf")

  def test_no_pointer_provenance_relation_declares_the_bound(self):
    # The gap: the sidecar that authenticates every other value class here has
    # nothing to say about this one, so no guard is emitted for it.
    if not SIDECAR.is_file():
      self.skipTest("the retained sidecar is not present")
    payload = json.loads(SIDECAR.read_text())
    self.assertNotIn("pcpu_free_slot", json.dumps(payload))


class RuntimeConstantRelationTest(unittest.TestCase):
  """The generic relation: classify reads by the object's section, not its name.

  Both live instances of the frontier -- the `pcpu_alloc_noprof` loop bound and
  the `page_offset_base` pointer offset -- are reads of an object in
  `.data..ro_after_init`, the kernel's own statement that the object is written
  once during setup and never after.  The relation is therefore derivable from
  the runtime symbol table alone; enumerating symbol names would be the
  special case this lane must avoid.

  Skipped unless the retained runtime request is present.
  """

  def setUp(self):
    manifest = REQUEST / "upstream-jit-request.manifest.json"
    symbols = RUNTIME / "runtime-symbols.ndjson"
    if not manifest.is_file() or not symbols.is_file():
      self.skipTest("the retained runtime inputs are not present")
    self.root = json.loads(manifest.read_text())["root"]
    self.ro_after_init = {
        record["virtual_offset"]: record
        for record in (json.loads(line)
                       for line in symbols.read_text().splitlines())
        if record.get("section") == ".data..ro_after_init"}

  def consumed_objects(self):
    """ro_after_init objects this request reads, derived by section alone."""
    consumed = {}
    for relocation in self.root["address_relocations"]:
      if relocation.get("binding_kind") != "upstream-map-value-relocation":
        continue
      record = self.ro_after_init.get(relocation.get("arena_offset"))
      if record is None:
        continue
      consumed.setdefault(record["name"], []).append(
          relocation["instruction"])
    return consumed

  def test_the_section_alone_finds_both_live_instances(self):
    # No symbol-name list: filter the runtime symbol table by section and
    # intersect with the request's own relocations.  Both frontier objects
    # fall out of that derivation, which is what makes the relation generic.
    consumed = self.consumed_objects()
    self.assertIn("pcpu_free_slot", consumed)
    self.assertIn("page_offset_base", consumed)
    # And the derivation is much broader than either instance: the request
    # reads many such constants, so a name-by-name fix would leave the rest.
    self.assertGreater(len(consumed), 20)

  def test_every_consumed_object_is_authenticated_immutable(self):
    # Soundness of the relation rests on the section, so every member must
    # carry it, and every one must be a canonical-BPF object rather than a
    # donor resource.
    consumed = self.consumed_objects()
    self.assertTrue(consumed)
    for name in consumed:
      record = next(record for record in self.ro_after_init.values()
                    if record["name"] == name)
      self.assertEqual(record["section"], ".data..ro_after_init")
      self.assertEqual(record["implementation"], "canonical-bpf")
      self.assertEqual(record["donor_resource"], False)

  def test_the_two_live_instances_are_distinct_consumption_kinds(self):
    # The point of pinning both: they are different *uses* of the same
    # relation.  pcpu_free_slot is a loop trip bound; page_offset_base is a
    # pointer-arithmetic offset.  A relation that only handles one would leave
    # the other failing, so both are pinned.
    consumed = self.consumed_objects()
    self.assertEqual(len(consumed["pcpu_free_slot"]), 11)
    self.assertEqual(len(consumed["page_offset_base"]), 123)
    self.assertNotEqual(consumed["pcpu_free_slot"],
                        consumed["page_offset_base"])


if __name__ == "__main__":
  unittest.main()
