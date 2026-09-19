#!/usr/bin/env python3
"""Executable post-call value/authority regressions for the non-tail typed
portal continuation lowering.

``source_component_graph.thread_portal_error_ir`` lowers a non-tail scalar
import to the generic executor-root portal: it threads an internal
``ptr %ebpfos.portal.error`` channel through the *original caller LLVM body*
while retaining every post-call operation, and classifies the edge through
``scalar_import`` as ``linked-llvm-typed-portal-continuation-v1``.  The KVM
lane's open blocker is exactly this shape: a projected call (``do_tmpfile``'s
``path_lookupat``) omits the callee's output-pointer write, so the caller
reloads a *scalar* and the live value does not survive the call.

The upstream BPF verifier only *type-checks* the portal: it cannot tell a
live provider return from a placeholder, and it says nothing about the
concrete value the retained caller body computes after the call.  This file
owns that value/authority distinction, independently of the BPF portal:

* The *value core* is the original caller body after the call.  The
  production ``thread_portal_error_ir`` output is re-targeted to the host,
  linked against a host portal-transport stub (the same ``clang -shared`` +
  ``ctypes`` idiom ``test_memset_semantic_boundaries`` uses for a provider),
  and executed natively.  The native result is the ground truth the emitted
  BPF execution must match.

* The expected value is computed by an independent Python formula over the
  provider's live value.  A correct continuation makes the two agree for
  every arg width, post-call op, and path join; a semantic replacement
  (placeholder return, dropped post-call op, wrong marshalling width) makes
  them diverge - the executable counterexamples.

* The error (nullptr) edge mirrors the production contract: when the
  transport fails the entry publishes the error, and the transient computed
  scalar is *not* published.

Nothing here runs the BPF portal, the executor-root kfunc, or KVM - that
stays the KVM lane's.  The full BPF path is a type fact; this file is the
runtime output-equality fact.  Distinct from ``test_pointer_provenance.py``
and ``test_guarded_value_authority.py``.
"""
import ctypes
import pathlib
import subprocess
import sys
import tempfile
import unittest

ROOT = pathlib.Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools/component-gen"))
import source_component_graph as graph  # noqa: E402

CLANG = "/usr/bin/clang"

# width -> (host C type, value mask).  The caller arg is marshalled at this
# width, so a wrong marshalling width changes the live value the caller sees.
_WIDTH = {
    "i8": ("unsigned char", 0xFF),
    "i16": ("unsigned short", 0xFFFF),
    "i32": ("unsigned int", 0xFFFFFFFF),
    "i64": ("unsigned long long", 0xFFFFFFFFFFFFFFFF),
}
MASK64 = 0xFFFFFFFFFFFFFFFF

# The provider's live value and the post-call op are chosen to be injective
# over the test domain so a wrong/placeholder value is always distinguishable.
PROVIDER_A = 3
PROVIDER_B = 11
ADD_K = 7
GEP_SHIFT, GEP_RSHIFT, GEP_MASK = 6, 12, 0xFFF
JOIN_T, JOIN_K1, JOIN_K2 = 32, 5, 9
ERROR_MARKER_BASE = 0x40000000  # a marker band no legitimate (masked) value hits

# The production lowering key the non-tail edge must classify to.
NON_TAIL_KEY = "linked-llvm-typed-portal-continuation-v1"


def provider_value(arg, width_mask):
    """The provider's live value as the C type of ``width_mask`` would wrap it."""
    return (arg * PROVIDER_A + PROVIDER_B) & width_mask


def _caller_spec(width):
    return {"name": "caller", "return_type": width,
            "argument_types": [width], "argument_values": ["%0"]}


def _provider_spec(width):
    return {"name": "provided", "return_type": width, "argument_types": [width]}


def _postcall_caller_ir(width, kind, k=ADD_K):
    """The original caller LLVM body whose post-call op the lowering must keep.

    ``kind`` selects the post-call op applied to the *returned* value ``%r``:
    ``add`` (``%r + k``), ``gep`` (the bounded shift/rotate/mask index), and
    ``join`` (a two-edge CFG join: branch on the arg, each edge adds a
    different k, both rejoin before the return).
    """
    w = width
    if kind == "add":
        body = (f"  %r = call {w} @provided({w} %0)\n"
                f"  %p = add {w} %r, {k}\n"
                f"  ret {w} %p\n")
    elif kind == "gep":
        body = (f"  %r = call {w} @provided({w} %0)\n"
                f"  %a = shl {w} %r, {GEP_SHIFT}\n"
                f"  %b = lshr {w} %a, {GEP_RSHIFT}\n"
                f"  %p = and {w} %b, {GEP_MASK}\n"
                f"  ret {w} %p\n")
    elif kind == "join":
        body = (
            f"entry:\n"
            f"  %r = call {w} @provided({w} %0)\n"
            f"  %c = icmp slt {w} %0, {JOIN_T}\n"
            f"  br i1 %c, label %lo, label %hi\n"
            f"lo:\n"
            f"  %p1 = add {w} %r, {JOIN_K1}\n"
            f"  br label %end\n"
            f"hi:\n"
            f"  %p2 = add {w} %r, {JOIN_K2}\n"
            f"  br label %end\n"
            f"end:\n"
            f"  %ps = phi {w} [ %p1, %lo ], [ %p2, %hi ]\n"
            f"  ret {w} %ps\n")
    else:
        raise ValueError(kind)
    return (f"define {w} @caller({w} %0) #0 {{\n"
            f"{body}}}\n"
            f"declare {w} @provided({w})\n"
            f"attributes #0 = {{ alwaysinline nounwind }}\n")


def _expected(kind, width, arg):
    """The independent formula: the post-call op over the provider's live value."""
    c_type, mask = _WIDTH[width]
    del c_type
    live = provider_value(arg, mask)
    if kind == "add":
        return (live + ADD_K) & mask
    if kind == "gep":
        return ((((live << GEP_SHIFT) & MASK64) >> GEP_RSHIFT) & GEP_MASK) & mask
    if kind == "join":
        addend = JOIN_K1 if (arg & mask) < JOIN_T else JOIN_K2
        return (live + addend) & mask
    raise ValueError(kind)


def _expected_placeholder(kind, width, placeholder, arg):
    """What a *placeholder* provider return would flow through the same op."""
    c_type, mask = _WIDTH[width]
    del c_type
    if kind == "add":
        return (placeholder + ADD_K) & mask
    if kind == "gep":
        return ((((placeholder << GEP_SHIFT) & MASK64) >> GEP_RSHIFT)
                & GEP_MASK) & mask
    if kind == "join":
        addend = JOIN_K1 if (arg & mask) < JOIN_T else JOIN_K2
        return (placeholder + addend) & mask
    raise ValueError(kind)


def _caller_body_dropped_ir(width):
    """Semantic replacement: the caller returns the raw value, dropping the
    post-call op.  The oracle must show this diverges from the add-k value."""
    w = width
    return (f"define {w} @caller({w} %0) #0 {{\n"
            f"  %r = call {w} @provided({w} %0)\n"
            f"  ret {w} %r\n"
            f"}}\n"
            f"declare {w} @provided({w})\n"
            f"attributes #0 = {{ alwaysinline nounwind }}\n")


class _HostValueCore:
    """Builds a host value core from a production threaded caller IR.

    ``stub_kind`` selects the transport the native caller is linked against:
    ``live`` returns the provider's value, ``placeholder`` returns a fixed
    constant (the projected/placeholder-call shape), ``error`` sets the
    portal-error channel and returns 0 (the transport-failure edge).

    A caller that returns the provider's value *unchanged* (a dropped
    post-call op) classifies as a **tail** edge: the production
    ``thread_portal_error_ir`` refuses it, and the host core is the raw
    1-arg caller linked against a 1-arg provider - the post-call op is
    simply gone, so the value diverges from the add-k ground truth.
    """

    _cache: dict = {}

    @classmethod
    def _build(cls, caller_ir, width, stub_kind, placeholder=0, tail=False):
        key = (caller_ir, width, stub_kind, placeholder, tail)
        if key in cls._cache:
            return cls._cache[key]
        caller_spec, provider_spec = _caller_spec(width), _provider_spec(width)
        c_type = _WIDTH[width][0]
        provider_expr = {
            "live": f"({c_type})(({c_type})(a) * {PROVIDER_A} + {PROVIDER_B})",
            "placeholder": f"({c_type}){placeholder}",
            "error": "0",
        }[stub_kind]
        if tail:
            # A dropped post-call op leaves a 1-arg tail caller and 1-arg provider
            # (no error channel - that is precisely why the op may not be dropped).
            ir_text, provider_sig = caller_ir, f"{c_type} provided({c_type} a)"
            provider_body = (f"return {provider_expr};" if stub_kind != "error"
                             else "return 0;")
            host_c = (
                f"#include <stdint.h>\n"
                f"extern {c_type} caller({c_type} a);\n"
                f"{provider_sig} {{ {provider_body} }}\n"
                f"long long value_entry(long long arg) {{\n"
                f"  {c_type} a = ({c_type})arg;\n"
                f"  return (long long)caller(a);\n"
                f"}}\n"
            )
        else:
            threaded = graph.thread_portal_error_ir(caller_ir, caller_spec, provider_spec)
            ir_text, provider_sig = threaded, f"{c_type} provided({c_type} a, int *err)"
            host_c = (
                f"#include <stdint.h>\n"
                f"extern {c_type} caller({c_type} a, int *err);\n"
                f"{provider_sig} {{\n"
                + (f"  *err = 71; return 0;\n" if stub_kind == "error"
                   else f"  *err = 0; return {provider_expr};\n")
                + f"}}\n"
                f"long long value_entry(long long arg) {{\n"
                f"  int e = 0;\n"
                f"  {c_type} a = ({c_type})arg;\n"
                f"  long long r = (long long)caller(a, &e);\n"
                f"  if (e) return {ERROR_MARKER_BASE} + (long long)e;\n"
                f"  return r;\n"
                f"}}\n"
            )
        # The IR has no target lines, so clang compiles it as host code - the
        # value core is executed natively, not the BPF portal.
        with tempfile.TemporaryDirectory(prefix="ebpfos-postcall-value-") as tmp:
            stage = pathlib.Path(tmp)
            (stage / "core.ll").write_text(ir_text)
            (stage / "host.c").write_text(host_c)
            library = stage / "core.so"
            subprocess.run([CLANG, "-shared", "-fPIC", "-O2",
                            str(stage / "core.ll"), str(stage / "host.c"),
                            "-o", str(library)], check=True, capture_output=True)
            # The .so must outlive the temp dir to be loadable; copy out.
            out = (pathlib.Path(tempfile.gettempdir())
                   / f"ebpfos-pcv-{abs(hash(key)) % 10**8}.so")
            out.write_bytes(library.read_bytes())
        cls._cache[key] = out
        return out

    @classmethod
    def entry(cls, caller_ir, width, stub_kind, placeholder=0, tail=False):
        handle = cls._build(caller_ir, width, stub_kind, placeholder, tail)
        lib = ctypes.CDLL(str(handle))
        entry = lib.value_entry
        entry.argtypes = [ctypes.c_longlong]
        entry.restype = ctypes.c_longlong
        return entry


class ContinuationValueCoreTest(unittest.TestCase):
    """The retained caller value core equals the independent post-call formula
    across arg widths, post-call ops, and path joins."""

    def _check(self, kind, width, arg, k=None):
        caller_ir = _postcall_caller_ir(width, kind, k) if k else _postcall_caller_ir(width, kind)
        entry = _HostValueCore.entry(caller_ir, width, "live")
        got = entry(arg)
        exp = _expected(kind, width, arg)
        self.assertEqual(got, exp, f"{kind}/{width}/arg={arg}: live value lost the post-call op")

    def test_add_preserves_live_value_across_arg_widths(self) -> None:
        for width in ("i8", "i16", "i32", "i64"):
            for arg in (0, 1, 5, 35, 100, 0x1234):
                self._check("add", width, arg)

    def test_gep_index_variant_stays_bounded(self) -> None:
        for arg in (0, 1, 35, 100, 0x1234567890):
            caller_ir = _postcall_caller_ir("i64", "gep")
            entry = _HostValueCore.entry(caller_ir, "i64", "live")
            got = entry(arg)
            exp = _expected("gep", "i64", arg)
            self.assertEqual(got, exp, f"gep index not the bounded post-call value at arg={arg:#x}")
            self.assertEqual(got & GEP_MASK, got, "gep index not bounded by mask")

    def test_two_edge_path_join_is_value_dependent(self) -> None:
        caller_ir = _postcall_caller_ir("i64", "join")
        entry = _HostValueCore.entry(caller_ir, "i64", "live")
        lo, hi = entry(1), entry(4096)
        self.assertEqual(lo, _expected("join", "i64", 1), "low edge must add k1")
        self.assertEqual(hi, _expected("join", "i64", 4096), "high edge must add k2")
        self.assertNotEqual(lo, hi, "the two edges must differ (the join is value-dependent)")

    def test_different_postcall_offsets_diverge(self) -> None:
        # Different k values must give different (correct) live values - the
        # caller body carries whatever post-call op it had, not a fixed one.
        for k in (0, 1, ADD_K):
            caller_ir = _postcall_caller_ir("i64", "add", k)
            entry = _HostValueCore.entry(caller_ir, "i64", "live")
            for arg in (35, 100):
                live = provider_value(arg, MASK64)
                self.assertEqual(entry(arg), (live + k) & MASK64, f"k={k} not carried")

    def test_varying_calling_object_preserves_value(self) -> None:
        # Object identity is a manifest-bound *authority* fact (the BPF portal
        # binds it as ``call.object_id``), never a value input.  Varying the
        # calling object must not corrupt the post-call value.
        width = "i64"
        caller_spec, provider_spec = _caller_spec(width), _provider_spec(width)
        sources = {}
        for object_id in (0x0116, 0x0216):
            source = graph.continuation_caller_source(
                caller_spec, provider_spec, caller_method=0x1, provider_method=0x2,
                role_type=0x3, object_id=object_id)
            sources[object_id] = source
            object_expression = f"0x{object_id:016x}ULL"
            self.assertIn(f"call.object_id = {object_expression};", source,
                          "each object must be carried by its own manifest constant")
        src_a, src_b = sources[0x0116], sources[0x0216]
        lines_a, lines_b = src_a.splitlines(), src_b.splitlines()
        self.assertEqual(len(lines_a), len(lines_b))
        differing = [(x, y) for x, y in zip(lines_a, lines_b) if x != y]
        self.assertTrue(differing, "distinct objects must bind distinct constants")
        for left, right in differing:
            self.assertIn("object_id", left, "a value line must not change with the object")
            self.assertIn("object_id", right, "a value line must not change with the object")
        # The value core is object-agnostic: the same caller IR through the
        # same host transport yields the same live value, and object never
        # enters the value flow.
        caller_ir = _postcall_caller_ir(width, "add")
        entry = _HostValueCore.entry(caller_ir, width, "live")
        for arg in (0, 35, 100):
            self.assertEqual(entry(arg), _expected("add", width, arg),
                             "the post-call value must not depend on the calling object")


class ContinuationErrorEdgeTest(unittest.TestCase):
    """The nullptr/transport-failure edge: the entry publishes the error, and
    the transient computed scalar is *not* published (mirrors the BPF
    wrapper's ``if (portal_error) return portal_error`` contract)."""

    def test_error_edge_publishes_error_not_value(self) -> None:
        caller_ir = _postcall_caller_ir("i64", "add")
        entry = _HostValueCore.entry(caller_ir, "i64", "error")
        for arg in (0, 35, 100):
            got = entry(arg)
            live_computed = provider_value(arg, MASK64) + ADD_K  # what a bug would publish
            self.assertEqual(got, ERROR_MARKER_BASE + 71, "error edge must publish the error code")
            self.assertNotEqual(got, live_computed & MASK64,
                                "the computed scalar must not be published on the error edge")


class PlaceholderReturnCounterexampleTest(unittest.TestCase):
    """The KVM blocker shape, made executable: a projected/placeholder call
    whose return is not the provider's live value.  The BPF verifier type-
    checks the portal regardless, so only the runtime value equality catches
    the divergence."""

    def test_placeholder_return_diverges_from_live_value(self) -> None:
        for width, placeholder in (("i64", 0), ("i32", 0x1)):
            caller_ir = _postcall_caller_ir(width, "add")
            live_entry = _HostValueCore.entry(caller_ir, width, "live")
            ph_entry = _HostValueCore.entry(caller_ir, width, "placeholder", placeholder)
            for arg in (35, 100):
                self.assertNotEqual(ph_entry(arg), live_entry(arg),
                                    "a placeholder return must diverge from the live value")
                self.assertEqual(ph_entry(arg), _expected_placeholder("add", width, placeholder, arg),
                                 "placeholder flow through the retained op must be exact")
                self.assertEqual(live_entry(arg), _expected("add", width, arg))

    def test_dropped_postcall_op_diverges(self) -> None:
        width, arg = "i64", 35
        good = _HostValueCore.entry(_postcall_caller_ir(width, "add"), width, "live")
        bad = _HostValueCore.entry(_caller_body_dropped_ir(width), width, "live", tail=True)
        live = provider_value(arg, MASK64)
        self.assertEqual(good(arg), (live + ADD_K) & MASK64, "add-k value must be the ground truth")
        self.assertEqual(bad(arg), live, "dropped op returns the raw live value")
        self.assertNotEqual(good(arg), bad(arg),
                            "a dropped post-call op must be caught as a semantic replacement")
        # Production property: dropping the post-call op collapses the edge to a
        # **tail** import - the non-tail continuation path refuses it.
        dropped_ir = _caller_body_dropped_ir(width)
        edge = graph.scalar_import(dropped_ir, _caller_spec(width), _provider_spec(width))
        self.assertIs(edge["tail"], True, "dropped post-call op must classify as tail")
        with self.assertRaises(Exception):
            graph.thread_portal_error_ir(dropped_ir, _caller_spec(width), _provider_spec(width))


class ProductionLoweringContractTest(unittest.TestCase):
    """The verifier-side/type-level anchor the host runs depend on: the
    non-tail edge classifies to the continuation lowering key, and the
    threaded IR retains the post-call op plus threads the error channel."""

    def test_nontail_edge_classifies_to_continuation_key(self) -> None:
        width, kind = "i64", "add"
        caller_ir = _postcall_caller_ir(width, kind)
        edge = graph.scalar_import(caller_ir, _caller_spec(width), _provider_spec(width))
        self.assertEqual(edge["lowering"], NON_TAIL_KEY)
        self.assertIs(edge["tail"], False)

    def test_threaded_ir_retains_postcall_op_and_threads_error(self) -> None:
        caller_ir = _postcall_caller_ir("i64", "add")
        threaded = graph.thread_portal_error_ir(
            caller_ir, _caller_spec("i64"), _provider_spec("i64"))
        self.assertIn("define i64 @caller(i64 %0, ptr %ebpfos.portal.error)", threaded)
        self.assertIn("call i64 @provided(i64 %0, ptr %ebpfos.portal.error)", threaded)
        # The retained post-call op is still present in the threaded body.
        self.assertIn(f"add i64", threaded)
        self.assertNotIn("ret i64 %r\n", threaded, "the raw value must not be the return")

    def test_tail_edge_does_not_get_continuation_key(self) -> None:
        width = "i64"
        tail_ir = (f"define {width} @caller({width} %0) #0 {{\n"
                   f"  %r = tail call {width} @provided({width} %0)\n"
                   f"  ret {width} %r\n"
                   f"}}\n"
                   f"declare {width} @provided({width})\n"
                   f"attributes #0 = {{ alwaysinline nounwind }}\n")
        edge = graph.scalar_import(tail_ir, _caller_spec(width), _provider_spec(width))
        self.assertIs(edge["tail"], True)
        self.assertNotEqual(edge["lowering"], NON_TAIL_KEY)


if __name__ == "__main__":
    unittest.main()
