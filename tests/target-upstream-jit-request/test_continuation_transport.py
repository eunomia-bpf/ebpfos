#!/usr/bin/env python3
"""Which authenticated continuation cuts the P2 ABI can actually carry.

A P1 record authenticates *what a decomposition would transport across a loop
cut*. P2 carries only bounded scalars. This module decides which records cross
that line -- and, just as importantly, names why the others cannot yet.

The decision must be a property of the authenticated record, never of a
function name or an address, so every case below varies one authenticated field
and asserts the outcome follows it. Two directions matter:

  * a cut whose crossings are all resolved <=32-bit scalar recurrences becomes
    a transport candidate with inclusive limits taken from each width;
  * a cut still holding a live page or local mapping is refused, because
    carrying it would claim a mapping can outlive the provider invocation that
    established it.

The 64-bit case is the subtle one. It is resolved and scalar, yet it still
cannot cross: the kernel refuses a scalar limit of U64_MAX as vacuous, so a
64-bit crossing has no representable limit. Refusing here keeps the generator
from emitting a manifest the kernel is bound to reject.
"""
import importlib.util
import json
import pathlib
import sys
import unittest


ROOT = pathlib.Path(__file__).resolve().parents[2]
TOOLS = ROOT / "tools" / "component-gen"
sys.path.insert(0, str(TOOLS))
SPEC = importlib.util.spec_from_file_location(
    "target_upstream_jit_request", TOOLS / "target_upstream_jit_request.py")
request = importlib.util.module_from_spec(SPEC)
assert SPEC.loader is not None
SPEC.loader.exec_module(request)


def crossing(**overrides):
    """One authenticated crossing value, defaulting to an admissible scalar."""
    value = {
        "arena_relative": False,
        "definition_instruction_ordinal": 4,
        "incoming_index": 1,
        "pointer_typed": False,
        "provenance": "loop-carried-scalar-recurrence",
        "relations": [],
        "role": "cursor",
        "scalar_bits": 32,
        "scalar_recurrence": True,
        "sealed_linear_token": False,
        "unresolved": False,
        "value_kind": "scalar",
    }
    value.update(overrides)
    return value


def record(crossings, **overrides):
    """One authenticated continuation boundary carrying those crossings."""
    values = list(crossings)
    derived = bool(values) and not any(v["unresolved"] for v in values)
    boundary = {
        "backedge_instruction_ordinal": 120,
        "backedge_successor_index": 1,
        "decomposition_candidate": derived,
        "early_exit_count": 1,
        "early_exit_destinations": [130],
        "early_exit_terminators": [119],
        "enclosing_backedge_kind": "none",
        "enclosing_cycle": False,
        "entry_edge_count": 1,
        "fail_closed_on_ambiguity": True,
        "function": "source_loop",
        "header_instruction_ordinal": 46,
        "identity": "llvm-continuation-boundary:source_loop:46:120",
        "latch_instruction_ordinal": 111,
        "loop_block_count": 9,
        "loop_instruction_count": 61,
        "loop_metadata": "llvm.loop.mustprogress",
        "ordered_effects": [],
        "relation_kind": "continuation-boundary",
        "resource_ownership":
            "sealed-linear-token" if derived else "unresolved-live-resource",
        "transform": "authentication-only-no-ir-rewrite",
        "transition_values": values,
    }
    boundary.update(overrides)
    return boundary


class ContinuationTransportTest(unittest.TestCase):
    def test_scalar_cut_becomes_a_bounded_transport_candidate(self):
        """A resolved 32-bit cursor carries its width as an inclusive limit."""
        candidates = request.continuation_transport_candidates(
            [record([crossing(scalar_bits=32)])])
        self.assertEqual(len(candidates), 1)
        candidate = candidates[0]
        self.assertEqual(candidate["scalar_bits"], [32])
        self.assertEqual(candidate["scalar_limit"], [(1 << 32) - 1])
        self.assertEqual(candidate["transport_kind"], 1)
        self.assertEqual(candidate["ordinal"], 46)
        # A candidate is authorization to transport, never a loop proof.
        self.assertFalse(candidate["discharges_bounded_loop"])
        self.assertEqual(candidate["native_fallback"], 0)

    def test_each_width_contributes_its_own_limit(self):
        """Limits follow the recorded widths, so no constant is assumed."""
        candidates = request.continuation_transport_candidates(
            [record([crossing(scalar_bits=8), crossing(scalar_bits=16),
                     crossing(scalar_bits=1)])])
        self.assertEqual(candidates[0]["scalar_bits"], [8, 16, 1])
        self.assertEqual(candidates[0]["scalar_limit"], [255, 65535, 1])

    def test_a_64_bit_crossing_cannot_cross(self):
        """A resolved scalar still fails when its limit would be vacuous.

        The kernel refuses a limit of U64_MAX, so a 64-bit crossing has no
        representable bound. Emitting it would produce a manifest the kernel is
        bound to reject, so the generator refuses it instead.
        """
        self.assertEqual(request.continuation_transport_candidates(
            [record([crossing(scalar_bits=64)])]), [])
        refusals = request.continuation_transport_refusals(
            [record([crossing(scalar_bits=64)])])
        self.assertEqual([value["missing_proof"] for value in refusals],
                         ["scalar-limit-unrepresentable"])

    def test_a_live_mapping_is_refused(self):
        """An unresolved live pointer is exactly what P2 must not carry."""
        live = crossing(
            unresolved=True, pointer_typed=True, scalar_bits=0,
            scalar_recurrence=False, value_kind="live-pointer",
            provenance="loop-carried-pointer-state",
            role="resource-or-mapping-ownership")
        self.assertEqual(request.continuation_transport_candidates(
            [record([crossing(), live])]), [])
        refusals = request.continuation_transport_refusals(
            [record([live])])
        self.assertEqual(refusals[0]["missing_proof"],
                         "unresolved-live-resource")

    def test_an_arena_offset_is_refused_until_it_has_an_identity(self):
        """An offset is only an offset once an arena identity and extent bound it.

        Carrying the name before that proof would claim more than the ABI can
        enforce, because an arbitrary integer relabelled as an offset is
        indistinguishable from a smuggled address.
        """
        offset = crossing(
            value_kind="arena-relative", arena_relative=True,
            pointer_typed=True, scalar_bits=0, scalar_recurrence=False)
        self.assertEqual(request.continuation_transport_candidates(
            [record([offset])]), [])
        refusals = request.continuation_transport_refusals([record([offset])])
        self.assertEqual(refusals[0]["missing_proof"],
                         "non-scalar-transport-unauthenticated")

    def test_more_crossings_than_the_abi_slots_is_refused(self):
        """The kernel fixes four scalar slots; more cannot be represented."""
        five = [crossing() for _ in range(5)]
        self.assertEqual(request.continuation_transport_candidates(
            [record(five)]), [])
        refusals = request.continuation_transport_refusals([record(five)])
        self.assertEqual(refusals[0]["missing_proof"],
                         "too-many-crossing-values")
        # Four is representable, so the boundary is the slot count itself.
        self.assertEqual(len(request.continuation_transport_candidates(
            [record([crossing() for _ in range(4)])])), 1)

    def test_a_cut_without_crossings_is_refused(self):
        """A cut that transports nothing is not a transition.

        The record must still be internally consistent -- P1 derives the
        candidate verdict from the values it carries, so a cut with no values
        is not a candidate -- and it is refused for lacking crossings rather
        than for the coarser reason its empty value list would suggest.
        """
        empty = record([])
        self.assertFalse(empty["decomposition_candidate"])
        self.assertEqual(request.continuation_transport_candidates([empty]), [])
        refusals = request.continuation_transport_refusals([empty])
        self.assertEqual(refusals[0]["missing_proof"], "no-crossing-values")

    def test_every_record_is_either_a_candidate_or_a_named_refusal(self):
        """Nothing is silently dropped: each cut is carried or explained."""
        records = [
            record([crossing()], function="a",
                   identity="llvm-continuation-boundary:a:46:120"),
            record([crossing(scalar_bits=64)], function="b",
                   identity="llvm-continuation-boundary:b:46:120"),
            record([crossing(unresolved=True, value_kind="aggregate",
                             scalar_recurrence=False, scalar_bits=0,
                             role="resource-or-mapping-ownership")],
                   function="c",
                   identity="llvm-continuation-boundary:c:46:120"),
        ]
        candidates = request.continuation_transport_candidates(records)
        refusals = request.continuation_transport_refusals(records)
        self.assertEqual(len(candidates), 1)
        self.assertEqual(len(refusals), 2)
        self.assertEqual(
            {value["identity"] for value in candidates} |
            {value["identity"] for value in refusals},
            {value["identity"] for value in records})

    def test_the_decision_never_reads_the_function_name(self):
        """Renaming the function must not change eligibility.

        The qualification is a property of the authenticated record. If a name
        could change the outcome, the generator would be recognising a workload
        instead of trusting evidence.
        """
        crossings = [crossing(scalar_bits=16)]
        first = request.continuation_transport_candidates(
            [record(crossings, function="alpha",
                    identity="llvm-continuation-boundary:alpha:46:120")])
        second = request.continuation_transport_candidates(
            [record(crossings, function="zeta",
                    identity="llvm-continuation-boundary:zeta:46:120")])
        self.assertEqual(len(first), 1)
        self.assertEqual(len(second), 1)
        self.assertEqual(first[0]["scalar_limit"], second[0]["scalar_limit"])
        self.assertEqual(first[0]["transport_kind"], second[0]["transport_kind"])

    def test_a_malformed_record_is_refused_rather_than_ignored(self):
        """The underlying validator still fails closed on a bad record."""
        broken = record([crossing()])
        broken["loop_block_count"] = 0
        with self.assertRaisesRegex(request.RequestError,
                                    "continuation boundary sidecar is not"
                                    " admissible"):
            request.continuation_transport_candidates([broken])


class RealContinuationRecordTest(unittest.TestCase):
    """The decision applied to the real P1 sidecar the pipeline produced.

    These cases are skipped when the sidecar is absent, so the suite stays
    runnable on a tree that has not built the provenance pass. When it is
    present, the assertions pin the two facts that matter for this slice: the
    live-mapping cut really is refused, and the eligible set really is
    non-empty and bounded by the ABI's slot count.
    """

    SIDECAR = (ROOT / ".build" / "p1-continuation" / "provenanceF.json")

    def setUp(self):
        if not self.SIDECAR.exists():
            self.skipTest("real continuation sidecar is not present")
        self.records = json.loads(self.SIDECAR.read_text())[
            "continuation_boundaries"]

    def test_real_copy_loop_cuts_are_refused_as_live_mappings(self):
        """Both real copy_strings cuts still hold live page/mapping state."""
        # A list, not a dict: the real closure has two cuts in one function,
        # and keying by name would silently collapse them into one.
        refusals = [value for value in
                    request.continuation_transport_refusals(self.records)
                    if value["function"] == "copy_strings"]
        self.assertEqual(len(refusals), 2)
        for value in refusals:
            self.assertEqual(value["missing_proof"],
                             "unresolved-live-resource")
        candidates = request.continuation_transport_candidates(self.records)
        self.assertNotIn("copy_strings",
                         {value["function"] for value in candidates})

    def test_real_candidates_exist_and_fit_the_abi(self):
        """The real closure yields admissible cuts, none exceeding four slots."""
        candidates = request.continuation_transport_candidates(self.records)
        self.assertTrue(candidates)
        for value in candidates:
            self.assertTrue(1 <= len(value["scalar_limit"]) <= 4)
            for bits, limit in zip(value["scalar_bits"],
                                   value["scalar_limit"]):
                self.assertTrue(0 < bits <= 32)
                self.assertEqual(limit, (1 << bits) - 1)
                self.assertNotEqual(limit, (1 << 64) - 1)

    def test_real_records_are_all_accounted_for(self):
        """Every authenticated cut is either carried or explained, none dropped."""
        candidates = request.continuation_transport_candidates(self.records)
        refusals = request.continuation_transport_refusals(self.records)
        self.assertEqual(
            {value["identity"] for value in candidates} |
            {value["identity"] for value in refusals},
            {value["identity"] for value in self.records})


if __name__ == "__main__":
    unittest.main()
