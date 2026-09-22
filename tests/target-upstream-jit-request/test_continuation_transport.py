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
import struct
import sys
import tempfile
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


def direct_call(callee, ordinal=80):
    return {
        "callee": callee,
        "effect_kind": "direct-call",
        "first_instruction_ordinal": ordinal,
        "mapping_ownership": False,
        "resource_release": False,
        "site_count": 1,
        "unresolved": False,
    }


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


class NumericIteratorKfuncTest(unittest.TestCase):
    def lowering(self, **overrides):
        value = {
            "backedge_instruction_ordinal": 20,
            "effect_order": "source-cfg-preserved",
            "exit_edge_count": 2,
            "fail_closed_on_ambiguity": True,
            "function": "generic_countdown",
            "header_instruction_ordinal": 10,
            "minimum_progress": 1,
            "pointer_transport": "none-same-frame",
            "relation_kind": "upstream-numeric-iterator-countdown",
            "scalar_bits": 32,
            "transform": "llvm-upstream-numeric-iterator",
        }
        value.update(overrides)
        return value

    def records(self):
        values = []
        for index, symbol in enumerate((
                "bpf_iter_num_destroy", "bpf_iter_num_new",
                "bpf_iter_num_next"), 10):
            values.append({
                "fail_closed_on_ambiguity": True,
                "identity": "llvm-upstream-numeric-iterator-kfunc:" +
                            symbol + ":" + str(index),
                "kfunc_btf_id": index,
                "kfunc_call_count": 2,
                "kfunc_symbol": symbol,
                "relation_kind": "upstream-numeric-iterator-kfunc",
                "relocation_symbol": symbol,
            })
        return values

    def test_complete_upstream_iterator_vocabulary_is_accepted(self):
        records = self.records()
        self.assertEqual(request.validate_numeric_iterator_lowerings(
            [self.lowering()]), [self.lowering()])
        self.assertEqual(request.validate_numeric_iterator_kfuncs(
            records, [{"authenticated": True}]), records)

    def test_pointer_transport_claim_is_rejected(self):
        with self.assertRaisesRegex(request.RequestError,
                                    "sidecar is not admissible"):
            request.validate_numeric_iterator_lowerings([
                self.lowering(pointer_transport="raw-pointer")])

    def test_missing_destroy_is_rejected(self):
        with self.assertRaisesRegex(request.RequestError,
                                    "kfunc sidecar is not admissible"):
            request.validate_numeric_iterator_kfuncs(
                self.records()[1:], [{"authenticated": True}])

    def test_kfuncs_without_a_lowering_are_rejected(self):
        with self.assertRaisesRegex(request.RequestError,
                                    "kfunc sidecar is not admissible"):
            request.validate_numeric_iterator_kfuncs(self.records(), [])

    def test_canonical_call_is_bound_to_its_individual_btf_id(self):
        program = bytearray(struct.pack(
            "<BBhi", request.BPF_CALL, request.BPF_PSEUDO_CALL << 4,
            0, -1))
        record = self.records()[0]
        record["kfunc_btf_id"] = 0xF0000001
        request.bind_numeric_iterator_kfunc_call(program, 0, record)
        opcode, registers, offset, immediate = struct.unpack("<BBhi", program)
        self.assertEqual(opcode, request.BPF_CALL)
        self.assertEqual(registers >> 4, request.BPF_PSEUDO_KFUNC_CALL)
        self.assertEqual(offset, 0)
        self.assertEqual(immediate, 0xF0000001 - (1 << 32))

    def test_noncanonical_call_marker_is_rejected(self):
        program = bytearray(struct.pack(
            "<BBhi", request.BPF_CALL, 0, 0, -1))
        with self.assertRaisesRegex(request.RequestError,
                                    "relocation is not canonical"):
            request.bind_numeric_iterator_kfunc_call(
                program, 0, self.records()[0])


def edge(**overrides):
    """One encoded continuation edge, with exact authenticated identities."""
    value = {
        "ordinal": 1,
        "source_component_id": bytes(range(0x10, 0x20)),
        "destination_component_id": bytes(range(0x20, 0x30)),
        "destination_role_type": 0x43414c4c524f4c45,
        "destination_method_id": 16,
        "disposition": 1,
        "transport_kind": 1,
        "scalar_limit": [(1 << 32) - 1],
        "boundary_digest": bytes([0x22] * 32),
        "destination_content_digest": bytes([0x33] * 32),
        "destination_contract_digest": bytes([0x44] * 32),
    }
    value.update(overrides)
    return value


class ContinuationAbiTest(unittest.TestCase):
    """The encoder's constants must be the kernel's, read from its own header.

    Pinning the numbers in this file alone would only catch a change on this
    side. Reading the committed kernel header makes a one-sided change fail
    here, which is the failure mode that matters: the generator and the
    dispatcher disagreeing about a field the kernel authenticates.
    """

    HEADER = ROOT / "kernel" / "include" / "linux" / "ebpfos.h"

    def macro(self, name):
        text = self.HEADER.read_text()
        match = __import__("re").search(
            r"#define\s+" + name + r"\s+([0-9]+)U?\b", text)
        self.assertIsNotNone(match, "kernel header lacks %s" % name)
        return int(match.group(1))

    def test_edge_and_slot_counts_match_the_kernel(self):
        self.assertEqual(request.CONTINUATION_EDGE_MAX_ENTRIES,
                         self.macro("EBPFOS_CONTINUATION_EDGE_MAX_ENTRIES"))
        self.assertEqual(request.CONTINUATION_SCALAR_SLOTS,
                         self.macro("EBPFOS_CONTINUATION_SCALAR_SLOTS"))
        self.assertEqual(request.CONTINUATION_SCALAR_SLOTS, 4)

    def test_transport_and_disposition_match_the_kernel(self):
        self.assertEqual(request.CONTINUATION_TRANSPORT_SCALAR, 1)
        self.assertEqual(request.CONTINUATION_DISPOSITION_CONTINUE, 1)
        self.assertEqual(request.CONTINUATION_DISPOSITION_COMPLETE, 2)

    def test_manifest_sizes_follow_from_the_kernel_edge_size(self):
        """192-byte edges in a 64-slot table, after a 48-byte header."""
        self.assertEqual(request.CONTINUATION_EDGE_SIZE, 192)
        self.assertEqual(request.CONTINUATION_MANIFEST_HEADER_SIZE, 48)
        self.assertEqual(request.CONTINUATION_MANIFEST_SIZE,
                         48 + 64 * request.CONTINUATION_EDGE_SIZE)
        self.assertEqual(request.CONTINUATION_MANIFEST_SIZE, 12336)


class ContinuationManifestEncodingTest(unittest.TestCase):
    """The encoder must emit exactly the kernel's wire layout.

    A wrong offset here is not a cosmetic bug: the kernel would either refuse
    the manifest or, worse, read a different field than the one authenticated.
    These read the bytes back field by field at the offsets the kernel's own
    `struct ebpfos_continuation_*` declarations produce, so a drift in either
    side fails the test rather than the dispatcher.
    """

    SESSION = bytes([0x55] * 32)

    def test_manifest_shape_matches_the_kernel_abi(self):
        encoded = request.continuation_manifest_bytes([edge()], self.SESSION)
        self.assertEqual(len(encoded), 12336)
        version, count, flags, reserved = struct.unpack_from("<IIII", encoded, 0)
        self.assertEqual((version, count, flags, reserved), (1, 1, 0, 0))
        self.assertEqual(encoded[16:48], self.SESSION)

    def test_each_edge_field_lands_on_the_kernel_offset(self):
        encoded = request.continuation_manifest_bytes([edge()], self.SESSION)
        at = 48
        self.assertEqual(struct.unpack_from("<Q", encoded, at + 0)[0], 1)
        self.assertEqual(encoded[at + 8:at + 24], bytes(range(0x10, 0x20)))
        self.assertEqual(encoded[at + 24:at + 40], bytes(range(0x20, 0x30)))
        self.assertEqual(struct.unpack_from("<Q", encoded, at + 40)[0],
                         0x43414c4c524f4c45)
        self.assertEqual(struct.unpack_from("<I", encoded, at + 48)[0], 16)
        self.assertEqual(struct.unpack_from("<I", encoded, at + 52)[0], 1)
        self.assertEqual(struct.unpack_from("<I", encoded, at + 56)[0], 1)
        self.assertEqual(struct.unpack_from("<I", encoded, at + 60)[0], 0)
        self.assertEqual(struct.unpack_from("<Q", encoded, at + 64)[0],
                         (1 << 32) - 1)
        self.assertEqual(encoded[at + 96:at + 128], bytes([0x22] * 32))
        self.assertEqual(encoded[at + 128:at + 160], bytes([0x33] * 32))
        self.assertEqual(encoded[at + 160:at + 192], bytes([0x44] * 32))

    def test_a_second_edge_starts_exactly_one_edge_later(self):
        """Adjacent edges must not overlap, whatever the first carries."""
        second = edge(ordinal=2, destination_method_id=47,
                      scalar_limit=[(1 << 16) - 1, (1 << 8) - 1])
        encoded = request.continuation_manifest_bytes([edge(), second],
                                                      self.SESSION)
        self.assertEqual(struct.unpack_from("<I", encoded, 4)[0], 2)
        at = 48 + 192
        self.assertEqual(struct.unpack_from("<Q", encoded, at + 0)[0], 2)
        self.assertEqual(struct.unpack_from("<I", encoded, at + 48)[0], 47)
        self.assertEqual(struct.unpack_from("<Q", encoded, at + 64)[0], 65535)
        self.assertEqual(struct.unpack_from("<Q", encoded, at + 72)[0], 255)
        # The following slot is untouched: an unused limit stays zero, which is
        # the ABI's "this slot must be returned as zero".
        self.assertEqual(struct.unpack_from("<Q", encoded, at + 80)[0], 0)

    def test_ordinals_must_strictly_increase(self):
        """A repeated or regressed ordinal is refused, not reordered."""
        for ordinal in (1, 0):
            with self.assertRaisesRegex(
                    request.RequestError,
                    "ordinal is not strictly increasing"):
                request.continuation_manifest_bytes(
                    [edge(ordinal=2), edge(ordinal=ordinal)], self.SESSION)

    def test_a_vacuous_or_missing_limit_is_refused(self):
        """A limit of U64_MAX would prove nothing, so it cannot be encoded."""
        for limits in ([(1 << 64) - 1], [0], []):
            with self.assertRaisesRegex(
                    request.RequestError,
                    "scalar limit is not representable|scalar count is outside"
                    " the ABI"):
                request.continuation_manifest_bytes(
                    [edge(scalar_limit=limits)], self.SESSION)

    def test_an_empty_identity_is_refused(self):
        """An all-zero identity names nothing the kernel could authenticate."""
        for name in ("source_component_id", "destination_component_id",
                     "boundary_digest", "destination_content_digest",
                     "destination_contract_digest"):
            size = len(edge()[name])
            with self.assertRaisesRegex(
                    request.RequestError,
                    "continuation edge %s is not an identity" % name):
                request.continuation_manifest_bytes(
                    [edge(**{name: bytes(size)})], self.SESSION)

    def test_a_manifest_without_edges_is_refused(self):
        with self.assertRaisesRegex(request.RequestError,
                                    "carries no authenticated edge"):
            request.continuation_manifest_bytes([], self.SESSION)

    def test_an_all_zero_session_digest_is_refused(self):
        with self.assertRaisesRegex(request.RequestError,
                                    "session digest is not an identity"):
            request.continuation_manifest_bytes([edge()], bytes(32))

    def test_request_shape_matches_the_kernel_abi(self):
        """The request is 56 bytes: identity, disposition, reserved, boundary."""
        component = bytes(range(0x10, 0x20))
        boundary = bytes([0x22] * 32)
        encoded = request.continuation_request_bytes(component, boundary, 1)
        self.assertEqual(len(encoded), 56)
        self.assertEqual(encoded[0:16], component)
        self.assertEqual(struct.unpack_from("<II", encoded, 16), (1, 0))
        self.assertEqual(encoded[24:56], boundary)

    def test_a_malformed_request_identity_is_refused(self):
        for component, boundary in ((bytes(8), bytes(32)),
                                    (bytes(16), bytes(31))):
            with self.assertRaisesRegex(request.RequestError,
                                        "request identity is malformed"):
                request.continuation_request_bytes(component, boundary, 1)


class ContinuationEdgeContractTest(unittest.TestCase):
    """The contract the image stage consumes must match its schema exactly.

    The image authenticates every edge it is handed, so the producer has to
    supply precisely the closure-bound facts and nothing else: the destination
    role, method and contract digest belong to the image, because only the image
    knows which components it designated as roles. A producer that guessed them
    would be asserting something it cannot know.
    """

    def test_schema_matches_the_consumer_exactly(self):
        """Adding or omitting a field here would fail the image validator."""
        self.assertEqual(
            request.CONTINUATION_EDGE_CONTRACT_REQUIRED,
            {"boundary_digest", "destination_component_identity",
             "disposition", "scalar_limits", "source_component_identity",
             "transport_kind"})

    def test_no_authenticated_destination_yields_no_edges(self):
        """An unproved destination must not be invented.

        A P1 cut is a loop back edge and carries no destination component, so
        the honest contract is empty. Filling it with a plausible destination
        would state where control transfers without evidence.
        """
        source = "sha256:" + "1a" * 32
        self.assertEqual(request.authenticated_continuation_destinations(
            [record([crossing()])], {source: ["source_loop"]}, [source]), {})
        self.assertEqual(request.continuation_edge_contract(
            [record([crossing()])], {"sha256:a": ["source_loop"]}, {}), [])

    def test_a_proved_destination_emits_a_complete_record(self):
        """With a destination, the record carries every required field."""
        boundary = record([crossing(scalar_bits=16)])
        source = "sha256:" + "1a" * 32
        destination = "sha256:" + "2b" * 32
        emitted = request.continuation_edge_contract(
            [boundary], {source: ["source_loop"]},
            {boundary["identity"]: [destination]})
        self.assertEqual(len(emitted), 1)
        edge = emitted[0]
        self.assertEqual(set(edge), request.CONTINUATION_EDGE_CONTRACT_REQUIRED)
        self.assertEqual(edge["source_component_identity"], source)
        self.assertEqual(edge["destination_component_identity"], destination)
        self.assertEqual(edge["transport_kind"], 1)
        self.assertEqual(edge["disposition"], 1)
        # The consumer validates exactly the kernel's slot set, so the list is
        # padded with the ABI's unused-slot value rather than truncated.
        self.assertEqual(edge["scalar_limits"], [(1 << 16) - 1, 0, 0, 0])
        self.assertTrue(edge["boundary_digest"].startswith("sha256:"))

    def test_a_self_crossing_is_omitted_rather_than_emitted(self):
        """The image refuses a self-crossing, so it is not produced."""
        boundary = record([crossing()])
        identity = "sha256:" + "1a" * 32
        self.assertEqual(request.continuation_edge_contract(
            [boundary], {identity: ["source_loop"]},
            {boundary["identity"]: [identity]}), [])

    def test_a_cut_outside_the_closure_is_refused(self):
        """An endpoint the closure does not contain cannot be named."""
        boundary = record([crossing()])
        with self.assertRaisesRegex(request.RequestError,
                                    "source identity is missing"):
            request.continuation_edge_contract(
                [boundary], {"sha256:" + "1a" * 32: ["other_function"]},
                {boundary["identity"]: ["sha256:" + "2b" * 32]})

    def test_refused_cuts_never_reach_the_contract(self):
        """A cut P2 cannot transport has no edge, whatever destinations exist."""
        live = crossing(unresolved=True, value_kind="live-pointer",
                        scalar_recurrence=False, scalar_bits=0,
                        pointer_typed=True, role="resource-or-mapping-ownership")
        boundary = record([live])
        self.assertEqual(request.continuation_edge_contract(
            [boundary], {"sha256:" + "1a" * 32: ["source_loop"]},
            {boundary["identity"]: ["sha256:" + "2b" * 32]}), [])

    def test_an_ambiguous_alias_is_refused(self):
        """One symbol cannot authenticate two different components."""
        source = "sha256:" + "1a" * 32
        other = "sha256:" + "2b" * 32
        with self.assertRaisesRegex(request.RequestError,
                                    "component alias is ambiguous"):
            request.authenticated_continuation_destinations(
                [record([crossing()])],
                {source: ["source_loop"], other: ["source_loop"]})

    def test_multiple_authenticated_destinations_emit_matching_roles_and_edges(self):
        source = "sha256:" + "1a" * 32
        first = "sha256:" + "2b" * 32
        second = "sha256:" + "3c" * 32
        aliases = {source: ["source_loop"], first: ["callee_a"],
                   second: ["callee_b"]}
        boundary = record([crossing()], ordered_effects=[
            direct_call("callee_b", 81), direct_call("callee_a", 82)])
        destinations = request.authenticated_continuation_destinations(
            [boundary], aliases, list(aliases))
        self.assertEqual(destinations[boundary["identity"]], [first, second])
        edges = request.continuation_edge_contract(
            [boundary], aliases, destinations)
        roles = request.entrypoint_role_designation(
            [boundary], destinations, aliases)
        self.assertEqual([edge["destination_component_identity"]
                          for edge in edges], [first, second])
        self.assertEqual([role["component_identity"] for role in roles],
                         [first, second])

    def test_a_missing_direct_callee_identity_is_refused(self):
        source = "sha256:" + "1a" * 32
        boundary = record([crossing()],
                          ordered_effects=[direct_call("not_in_closure")])
        with self.assertRaisesRegex(request.RequestError,
                                    "destination identity is missing"):
            request.authenticated_continuation_destinations(
                [boundary], {source: ["source_loop"]}, [source])

    def test_llvm_intrinsics_are_not_component_destinations(self):
        source = "sha256:" + "1a" * 32
        boundary = record([crossing()], ordered_effects=[
            direct_call("llvm.assume"), direct_call("llvm.umin.i32", 81)])
        self.assertEqual(request.authenticated_continuation_destinations(
            [boundary], {source: ["source_loop"]}, [source]), {})

    def test_authenticated_external_declaration_is_not_a_component(self):
        source = "sha256:" + "1a" * 32
        boundary = record([crossing()], ordered_effects=[
            direct_call("bpf_iter_num_new")])
        self.assertEqual(request.authenticated_continuation_destinations(
            [boundary], {source: ["source_loop"]}, [source],
            {"source_loop": {"bpf_iter_num_new"}},
            {"bpf_iter_num_new"}), {})

    def test_unresolved_indirect_portal_is_not_a_destination_role(self):
        source = "sha256:" + "1a" * 32
        portal = "sha256:" + "2b" * 32
        boundary = record([crossing()], ordered_effects=[
            direct_call("__ebpfos_indirect_portal_4")])
        self.assertEqual(request.authenticated_continuation_destinations(
            [boundary], {
                source: ["source_loop"],
                portal: ["__ebpfos_indirect_portal_4"],
            }, [source, portal],
            {"source_loop": {"__ebpfos_indirect_portal_4"}}, set(),
            {"__ebpfos_indirect_portal_4"}), {})

    def test_typed_indirect_portal_names_come_from_the_sidecar(self):
        record = {
            "fail_closed_on_ambiguity": True,
            "identity":
                "llvm-typed-indirect-portal:__ebpfos_indirect_portal_4",
            "indirect_call_preserved": True,
            "portal": "__ebpfos_indirect_portal_4",
            "relation_kind": "typed-indirect-portal",
            "rewritten_sites": 12,
            "signature": "void (ptr)",
            "transform": "indirect-call-routed-through-portal",
        }
        self.assertEqual(request.unresolved_typed_indirect_portals([record]),
                         {"__ebpfos_indirect_portal_4"})
        record["indirect_call_preserved"] = False
        with self.assertRaisesRegex(request.RequestError, "sidecar is malformed"):
            request.unresolved_typed_indirect_portals([record])

    def test_external_declarations_are_derived_from_ir(self):
        with tempfile.TemporaryDirectory() as temporary:
            path = pathlib.Path(temporary) / "program.ll"
            path.write_text("define i32 @inside() { ret i32 0 }\n"
                            "declare i32 @outside(ptr, i32)\n")
            self.assertEqual(request.llvm_external_declarations((path,)),
                             {"outside"})

    def test_a_nontransportable_cut_never_claims_a_destination(self):
        source = "sha256:" + "1a" * 32
        live = crossing(unresolved=True, pointer_typed=True, scalar_bits=0,
                        scalar_recurrence=False, value_kind="live-pointer",
                        role="resource-or-mapping-ownership")
        boundary = record([live],
                          ordered_effects=[direct_call("missing_component")])
        self.assertEqual(request.authenticated_continuation_destinations(
            [boundary], {source: ["source_loop"]}, [source]), {})

    def test_image_emitter_publishes_one_atomic_nonempty_pair(self):
        source = "sha256:" + "1a" * 32
        destination = "sha256:" + "2b" * 32
        boundary = record([crossing()],
                          ordered_effects=[direct_call("callee")])
        with tempfile.TemporaryDirectory() as temporary:
            root = pathlib.Path(temporary)
            image = root / "image"
            image.mkdir()
            artifacts = {
                "load-symbols.ndjson": (
                    json.dumps({"id": source, "name": "source_loop"}) + "\n" +
                    json.dumps({"id": destination, "name": "callee"}) + "\n"),
                "assembly-load-symbols.ndjson": "",
                "koperation-load-symbols.ndjson": "",
                "llvm-pointer-provenance.json": json.dumps({
                    "continuation_boundaries": [boundary]}),
                "successor.resolved.ll": (
                    "define i32 @source_loop() {\n"
                    "  %x = call i32 @callee()\n"
                    "  ret i32 %x\n}\n"
                    "declare i32 @callee()\n"),
            }
            manifest = {"artifact_kind": "ebpfos-target-successor-load-image",
                        "artifacts": {}}
            for name, contents in artifacts.items():
                path = image / name
                path.write_text(contents)
                manifest["artifacts"][name] = {
                    "bytes": path.stat().st_size,
                    "sha256": request.source_component.sha256_file(path),
                }
            (image / "successor-load-image.manifest.json").write_text(
                json.dumps(manifest))
            output = root / "contracts"
            counts = request.emit_entrypoint_continuation_contracts(
                str(image), str(output))
            self.assertEqual(counts, {"roles": 1, "edges": 1})
            roles = json.loads((output / "entrypoint-role-contract.json").read_text())
            edges = json.loads((output / "continuation-edge-contract.json").read_text())
            self.assertEqual(roles[0]["component_identity"], destination)
            self.assertEqual(edges[0]["destination_component_identity"],
                             destination)

            unit = root / "destination-unit.json"
            unit.write_text(json.dumps({
                "artifact_kind":
                    "ebpfos-independent-component-verifier-unit-v1",
                "component_identities": [destination],
                "component_layout": [
                    {"component_identity": destination},
                ],
            }))
            scoped_output = root / "scoped-contracts"
            scoped_counts = request.emit_entrypoint_continuation_contracts(
                str(image), str(scoped_output), str(unit))
            self.assertEqual(scoped_counts, {"roles": 1, "edges": 1})
            self.assertEqual(json.loads(
                (scoped_output / "entrypoint-role-contract.json").read_text()
            )[0]["component_identity"], destination)

    def test_resolved_call_graph_omits_an_eliminated_source_effect(self):
        source = "sha256:" + "1a" * 32
        boundary = record([crossing()],
                          ordered_effects=[direct_call("source_only_call")])
        self.assertEqual(request.authenticated_continuation_destinations(
            [boundary], {source: ["source_loop"]}, [source],
            {"source_loop": set()}), {})

    def test_unit_scope_ignores_unrelated_image_boundaries(self):
        """An image-wide record cannot add an edge to a closed unit."""
        inside = "sha256:" + "1a" * 32
        destination = "sha256:" + "2b" * 32
        outside = "sha256:" + "3c" * 32
        outside_destination = "sha256:" + "4d" * 32
        records = [
            record([crossing()], function="inside",
                   identity="llvm-continuation-boundary:inside:46:120",
                   ordered_effects=[direct_call("destination")]),
            record([crossing()], function="outside",
                   identity="llvm-continuation-boundary:outside:46:120",
                   ordered_effects=[direct_call("outside_destination")]),
        ]
        aliases = {
            inside: ["inside"], destination: ["destination"],
            outside: ["outside"],
            outside_destination: ["outside_destination"],
        }
        resolved = request.authenticated_continuation_destinations(
            records, aliases, [inside, destination], {
                "inside": {"destination"},
                "outside": {"outside_destination"},
            })
        self.assertEqual(resolved, {
            records[0]["identity"]: [destination],
        })

    def test_destination_scope_keeps_the_authenticated_external_caller(self):
        source = "sha256:" + "1a" * 32
        destination = "sha256:" + "2b" * 32
        other = "sha256:" + "3c" * 32
        boundary = record([crossing()], function="source_loop",
                          ordered_effects=[direct_call("destination", 80),
                                           direct_call("other", 81)])
        aliases = {source: ["source_loop"],
                   destination: ["destination"], other: ["other"]}
        resolved = request.authenticated_continuation_destinations(
            [boundary], aliases, None,
            {"source_loop": {"destination", "other"}}, set(), set(),
            [destination])
        self.assertEqual(resolved, {
            boundary["identity"]: [destination],
        })

    def test_unit_scope_still_rejects_an_in_scope_escape(self):
        """Scoping never hides a call that escapes the selected program."""
        source = "sha256:" + "1a" * 32
        outside = "sha256:" + "2b" * 32
        boundary = record([crossing()],
                          ordered_effects=[direct_call("outside")])
        with self.assertRaisesRegex(request.RequestError,
                                    "outside the closure"):
            request.authenticated_continuation_destinations(
                [boundary], {source: ["source_loop"], outside: ["outside"]},
                [source], {"source_loop": {"outside"}})

    def test_unit_manifest_scope_requires_identity_layout_agreement(self):
        identity = "sha256:" + "1a" * 32
        with tempfile.TemporaryDirectory() as temporary:
            path = pathlib.Path(temporary) / "unit.json"
            path.write_text(json.dumps({
                "artifact_kind":
                    "ebpfos-independent-component-verifier-unit-v1",
                "component_identities": [identity],
                "component_layout": [{
                    "component_identity": "sha256:" + "2b" * 32,
                }],
            }))
            with self.assertRaisesRegex(request.RequestError,
                                        "disagrees with layout"):
                request.verifier_unit_component_scope(str(path))


class KernelValidatorMirror:
    """A line-by-line mirror of the kernel's continuation manifest predicate.

    Layout tests check that bytes land on the right offsets. They cannot catch a
    manifest whose fields are laid out correctly but mean something the kernel
    refuses -- an out-of-vocabulary disposition, a vacuous limit, a nonzero
    trailing entry. This mirrors `ebpfos_continuation_manifest_validate()` as
    committed, so an encoder output can be run through the kernel's own decision
    before it ever reaches a dispatcher.

    The mirror is deliberately written from the kernel source rather than from
    the encoder, so a change on either side shows up as a disagreement here.
    """

    VERSION = 1
    EDGE_SIZE = 192
    HEADER = 48
    MAX_ENTRIES = 64
    SLOTS = 4
    DISPOSITIONS = (1, 2, 3)
    SCALAR_TRANSPORT = 1

    @classmethod
    def accepts(cls, encoded):
        """Return None when the kernel would accept, else the failing field."""
        if len(encoded) != cls.HEADER + cls.MAX_ENTRIES * cls.EDGE_SIZE:
            return "manifest size"
        version, count, flags, reserved = struct.unpack_from("<IIII", encoded, 0)
        if version != cls.VERSION:
            return "version"
        if not 0 < count <= cls.MAX_ENTRIES:
            return "edge_count"
        if flags or reserved:
            return "header flags"
        if not any(encoded[16:48]):
            return "session_digest"
        prior = 0
        for index in range(cls.MAX_ENTRIES):
            at = cls.HEADER + index * cls.EDGE_SIZE
            edge = encoded[at:at + cls.EDGE_SIZE]
            if index >= count:
                # A trailing entry that is not wholly zero means something the
                # count does not describe.
                if any(edge):
                    return "trailing entry %d" % index
                continue
            ordinal = struct.unpack_from("<Q", edge, 0)[0]
            if not ordinal or ordinal == (1 << 64) - 1:
                return "ordinal %d" % index
            if index and ordinal <= prior:
                return "ordinal order %d" % index
            if not any(edge[8:24]):
                return "source_component_id %d" % index
            if not any(edge[24:40]):
                return "destination_component_id %d" % index
            if not struct.unpack_from("<Q", edge, 40)[0]:
                return "destination_role_type %d" % index
            if not struct.unpack_from("<I", edge, 48)[0]:
                return "destination_method_id %d" % index
            if struct.unpack_from("<I", edge, 60)[0]:
                return "edge reserved %d" % index
            if struct.unpack_from("<I", edge, 52)[0] not in cls.DISPOSITIONS:
                return "disposition %d" % index
            if struct.unpack_from("<I", edge, 56)[0] != cls.SCALAR_TRANSPORT:
                return "transport_kind %d" % index
            if not any(edge[96:128]):
                return "boundary_digest %d" % index
            if not any(edge[128:160]):
                return "destination_content_digest %d" % index
            if not any(edge[160:192]):
                return "destination_contract_digest %d" % index
            for slot in range(cls.SLOTS):
                limit = struct.unpack_from("<Q", edge, 64 + slot * 8)[0]
                if limit == (1 << 64) - 1:
                    return "vacuous scalar_limit %d/%d" % (index, slot)
            prior = ordinal
        return None


class KernelAcceptanceTest(unittest.TestCase):
    """Every manifest the encoder emits must survive the kernel's own decision.

    This is the soundness property that matters for this slice: the generator
    must never produce a manifest the dispatcher is bound to reject. Layout
    correctness alone does not establish it, because a field can be at the right
    offset and still carry a value the kernel refuses.
    """

    SESSION = bytes([0x55] * 32)

    def assert_kernel_accepts(self, encoded):
        self.assertIsNone(KernelValidatorMirror.accepts(encoded))

    def test_a_real_derived_manifest_survives_the_kernel_predicate(self):
        """The derivation's own limits, encoded, are kernel-acceptable."""
        encoded = request.continuation_manifest_bytes([edge()], self.SESSION)
        self.assert_kernel_accepts(encoded)
        # And the trailing table really is zero, which the kernel checks.
        self.assertEqual(encoded[48 + 192:], bytes(len(encoded) - 48 - 192))

    def test_every_derived_limit_width_is_kernel_acceptable(self):
        """Each width the derivation admits produces an acceptable limit.

        The derivation caps widths at 32 bits precisely so the inclusive limit
        stays below U64_MAX; this asserts the encoded result against the
        kernel's actual refusal rather than against the cap alone.
        """
        for bits in (1, 8, 16, 32):
            encoded = request.continuation_manifest_bytes(
                [edge(scalar_limit=[(1 << bits) - 1])], self.SESSION)
            self.assert_kernel_accepts(encoded)

    def test_a_chain_of_edges_survives_the_kernel_predicate(self):
        """Multiple edges keep strictly increasing ordinals and zero padding."""
        edges = [edge(ordinal=index + 1,
                      scalar_limit=[(1 << 16) - 1])
                 for index in range(4)]
        self.assert_kernel_accepts(
            request.continuation_manifest_bytes(edges, self.SESSION))

    def test_the_encoder_never_emits_a_vacuous_limit(self):
        """The kernel refuses U64_MAX; the encoder refuses to produce it.

        This is the asymmetry that motivates the 32-bit cap: a 64-bit width has
        no representable limit, so it is refused at generation instead of
        reaching the kernel's refusal at dispatch.
        """
        with self.assertRaisesRegex(request.RequestError,
                                    "scalar limit is not representable"):
            request.continuation_manifest_bytes(
                [edge(scalar_limit=[(1 << 64) - 1])], self.SESSION)
        self.assertEqual(
            KernelValidatorMirror.accepts(request.continuation_manifest_bytes(
                [edge()], self.SESSION)), None)
        # Prove the mirror is load-bearing: a vacuous limit really is refused.
        vacuous = bytearray(
            request.continuation_manifest_bytes([edge()], self.SESSION))
        struct.pack_into("<Q", vacuous, 48 + 64, (1 << 64) - 1)
        self.assertEqual(KernelValidatorMirror.accepts(bytes(vacuous)),
                         "vacuous scalar_limit 0/0")

    def test_the_mirror_catches_each_field_the_kernel_checks(self):
        """Each corruption the kernel refuses is detected by the mirror.

        A mirror that accepted everything would make the soundness assertion
        above vacuous, so each branch is exercised with a minimal corruption.
        """
        baseline = request.continuation_manifest_bytes([edge()], self.SESSION)
        corruptions = [
            (0, "<I", 2, "version"),
            (4, "<I", 0, "edge_count"),
            (4, "<I", 65, "edge_count"),
            (8, "<I", 1, "header flags"),
            (48 + 0, "<Q", 0, "ordinal 0"),
            (48 + 52, "<I", 9, "disposition 0"),
            (48 + 56, "<I", 2, "transport_kind 0"),
            (48 + 60, "<I", 1, "edge reserved 0"),
            (48 + 40, "<Q", 0, "destination_role_type 0"),
            (48 + 48, "<I", 0, "destination_method_id 0"),
        ]
        for offset, fmt, value, expected in corruptions:
            mutated = bytearray(baseline)
            struct.pack_into(fmt, mutated, offset, value)
            self.assertEqual(KernelValidatorMirror.accepts(bytes(mutated)),
                             expected, expected)
        # An all-zero identity is refused for each identity field in turn.
        for start, size, expected in ((8, 16, "source_component_id 0"),
                                      (24, 16, "destination_component_id 0"),
                                      (96, 32, "boundary_digest 0"),
                                      (128, 32, "destination_content_digest 0"),
                                      (160, 32, "destination_contract_digest 0")):
            mutated = bytearray(baseline)
            mutated[48 + start:48 + start + size] = bytes(size)
            self.assertEqual(KernelValidatorMirror.accepts(bytes(mutated)),
                             expected, expected)
        # An all-zero session digest, and a nonzero trailing entry.
        mutated = bytearray(baseline)
        mutated[16:48] = bytes(32)
        self.assertEqual(KernelValidatorMirror.accepts(bytes(mutated)),
                         "session_digest")
        mutated = bytearray(baseline)
        mutated[48 + 192] = 1
        self.assertEqual(KernelValidatorMirror.accepts(bytes(mutated)),
                         "trailing entry 1")

    def test_an_ordinal_regression_is_refused_by_the_kernel(self):
        """Strictly increasing ordinals are the kernel's rule, not a style."""
        edges = [edge(ordinal=1), edge(ordinal=2)]
        encoded = bytearray(
            request.continuation_manifest_bytes(edges, self.SESSION))
        self.assertIsNone(KernelValidatorMirror.accepts(bytes(encoded)))
        struct.pack_into("<Q", encoded, 48 + 192, 1)
        self.assertEqual(KernelValidatorMirror.accepts(bytes(encoded)),
                         "ordinal order 1")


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

    def test_real_derived_limits_are_kernel_legal_and_nonzero(self):
        """Every real limit is one the kernel accepts, and none is zero.

        The encoder is stricter than the kernel on one point: the kernel treats
        a zero limit as "this slot must be returned as zero", while the encoder
        refuses zero outright. That is only safe because the derivation never
        produces one -- a recurrence has a real width, so its limit is at least
        1. This pins that, so the stricter rule can never silently refuse a real
        edge.
        """
        limits = [limit for value in
                  request.continuation_transport_candidates(self.records)
                  for limit in value["scalar_limit"]]
        self.assertTrue(limits)
        for limit in limits:
            self.assertGreater(limit, 0)
            self.assertLess(limit, (1 << 64) - 1)
            self.assertLessEqual(limit, (1 << 32) - 1)

    def test_real_candidates_encode_into_a_kernel_accepted_manifest(self):
        """A real derived chain encodes into bytes the kernel predicate accepts.

        This closes the loop for this slice: real authenticated records become
        edges, and those edges become a manifest that survives the kernel's own
        decision rather than being refused at dispatch.
        """
        candidates = request.continuation_transport_candidates(self.records)[:3]
        self.assertTrue(candidates)
        edges = []
        for ordinal, candidate in enumerate(candidates, start=1):
            edges.append({
                "ordinal": ordinal,
                "source_component_id": bytes([ordinal & 0xff] * 16),
                "destination_component_id": bytes([(ordinal + 1) & 0xff] * 16),
                "destination_role_type": 0x43414c4c524f4c45 + ordinal,
                "destination_method_id": 16 + ordinal,
                "disposition": candidate["disposition"],
                "transport_kind": candidate["transport_kind"],
                "scalar_limit": list(candidate["scalar_limit"]),
                "boundary_digest": bytes([0x22] * 32),
                "destination_content_digest": bytes([0x33] * 32),
                "destination_contract_digest": bytes([0x44] * 32),
            })
        encoded = request.continuation_manifest_bytes(
            edges, bytes([0x55] * 32))
        self.assertIsNone(KernelValidatorMirror.accepts(encoded))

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
