#!/usr/bin/env python3
"""Executable value/authority contract for the *real generated typed portal*
and the *deep-call* (continuation) portal, executed natively on the host.

Where ``test_postcall_continuation_values.py`` owns the *caller-body* value
core, this file owns the **generated portal C** itself - the layer between
that value core and the 4-vCPU KVM gate.  Both pieces must compose at the
KVM boundary, and this is the host-executable half: it compiles the real
``caller_source`` / ``continuation_caller_source`` portal C produced by
``source_component_graph`` with the host transport stubbed, and pins:

* the **argument** is marshalled at the caller width and reaches the transport
  intact, and the **post-call** live value the caller computes (``add``/``gep``/
  ``join``) is preserved - not a placeholder,
* the **return** value the portal publishes equals the independent post-call
  formula, for both tail and continuation portals,
* the **null path** (transport error, provider status, empty/stale manifest)
  publishes the error, never a computed value,
* the **object-identity** contract: a manifest-bound object id is an authority
  constant the frame cannot override, and only the unbound tail portal guards
  ``frame->object_id``.

No KVM, no artifact preconditions - a clang-compiled native call.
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

CALLER_METHOD, PROVIDER_METHOD, ROLE_TYPE, OBJECT_ID = 0x101, 0x202, 0x7, 0x11005500AA001100

# width -> host value mask.  The post-call op runs at the caller width.
_WIDTH = {"i8": 0xFF, "i16": 0xFFFF, "i32": 0xFFFFFFFF, "i64": 0xFFFFFFFFFFFFFFFF}

PROVIDER_A = 3
PROVIDER_B = 11
ADD_K = 7
GEP_SHIFT, GEP_RSHIFT, GEP_MASK = 6, 12, 0xFFF
JOIN_T, JOIN_K1, JOIN_K2 = 32, 5, 9
ERROR_BASE = 0x40000000


def provider_live(width, arg):
    """The provider's live value as the C type of ``width`` would wrap it."""
    return (arg * PROVIDER_A + PROVIDER_B) & _WIDTH[width]


def expected(kind, width, arg):
    """The independent post-call formula the caller value core computes."""
    live = provider_live(width, arg)
    if kind == "add":
        return (live + ADD_K) & _WIDTH[width]
    if kind == "gep":
        return ((live << GEP_SHIFT) >> GEP_RSHIFT & GEP_MASK) & _WIDTH[width]
    if kind == "join":
        k = JOIN_K1 if arg < JOIN_T else JOIN_K2
        return (live + k) & _WIDTH[width]
    raise ValueError(kind)


def _caller_ir(width, op="add"):
    """The caller's original LLVM body: one import, an explicit post-call op.

    ``op`` selects the op applied to the *returned* value so the post-call
    value core is injective and obviously not a placeholder.
    """
    w = width
    if op == "add":
        body = (f"  %r = call {w} @provided({w} %0)\n"
                f"  %p = add {w} %r, {ADD_K}\n"
                f"  ret {w} %p\n")
    elif op == "gep":
        body = (f"  %r = call {w} @provided({w} %0)\n"
                f"  %a = shl {w} %r, {GEP_SHIFT}\n"
                f"  %b = lshr {w} %a, {GEP_RSHIFT}\n"
                f"  %p = and {w} %b, {GEP_MASK}\n"
                f"  ret {w} %p\n")
    elif op == "join":
        body = ("entry:\n"
                f"  %r = call {w} @provided({w} %0)\n"
                f"  %c = icmp slt {w} %0, {JOIN_T}\n"
                "  br i1 %c, label %lo, label %hi\n"
                "lo:\n"
                f"  %p1 = add {w} %r, {JOIN_K1}\n"
                "  br label %end\n"
                "hi:\n"
                f"  %p2 = add {w} %r, {JOIN_K2}\n"
                "  br label %end\n"
                "end:\n"
                f"  %ps = phi {w} [ %p1, %lo ], [ %p2, %hi ]\n"
                f"  ret {w} %ps\n")
    elif op == "computed":
        body = (f"  %arg = add {w} %0, 2\n"
                f"  %r = call {w} @provided({w} %arg, i32 7)\n"
                f"  %p = add {w} %r, 1\n"
                f"  ret {w} %p\n")
    elif op == "widen":
        body = (f"  %r = call i32 @provided({w} %0)\n"
                f"  %wide = zext i32 %r to {w}\n"
                f"  %p = add {w} %wide, 1\n"
                f"  ret {w} %p\n")
    else:
        raise ValueError(op)
    return (f"define {w} @caller({w} %0) #0 {{\n{body}}}\n"
            f"declare {'i32' if op == 'widen' else w} @provided({w}"
            f"{', i32' if op == 'computed' else ''})\n"
            f"attributes #0 = {{ alwaysinline nounwind }}\n")


def _specs(width, op="add"):
    caller = {"name": "caller", "return_type": width,
              "argument_types": [width], "argument_values": ["%0"]}
    provider = {"name": "provided", "return_type": "i32" if op == "widen" else width,
                "argument_types": [width] + (["i32"] if op == "computed" else [])}
    return caller, provider


# A host stand-in for the production transport.  ``map_lookup`` serves one
# import manifest whose version the test can perturb; the root call observes
# the frame the portal staged and can force every null path.
_STUB_PRELUDE = ('#include <string.h>\n'
                 'extern void *host_map_lookup(const void *, const void *);\n')
_STUB_TRANSPORT = f'''
struct probe_obs {{ u64 object_id, ctx_object_id, method_id, ctx_method_id, role_type;
 u64 ctx_input_size, ctx_output_capacity, in0, in1; int called; }};
struct probe_obs g_obs;
static struct import_manifest MANIFEST;
int g_error = 0, g_provider_status = 0, g_context_status = 0, g_output_size = 8;
int g_manifest_absent = 0, g_kind = 0;
u32 g_manifest_version = 1;
u64 g_output_value = 0;
void *host_map_lookup(const void *m, const void *k) {{
  (void)m; (void)k;
  if (g_manifest_absent) return 0;
  MANIFEST.version = g_manifest_version;
  return &MANIFEST;
}}
int bpf_ebpfos_executor_root_call(void *callp, u32 size) {{
  (void)size;
  struct portal *p = (struct portal *)callp;
  g_obs.called = 1;
  g_obs.object_id = p->object_id;
  g_obs.ctx_object_id = p->context.object_id;
  g_obs.method_id = p->method_id;
  g_obs.ctx_method_id = p->context.method_id;
  g_obs.role_type = p->role_type;
  g_obs.ctx_input_size = p->context.input_size;
  g_obs.ctx_output_capacity = p->context.output_capacity;
  __builtin_memcpy(&g_obs.in0, p->context.input, 8);
  g_obs.in1 = 0;
  if (p->context.input_size >= 16) __builtin_memcpy(&g_obs.in1, p->context.input + 8, 8);
  if (g_error) return g_error;
  p->provider_status = (u32)g_provider_status;
  p->context.status = (u32)g_context_status;
  p->context.output_size = (u32)g_output_size;
  u64 live = g_obs.in0 * {PROVIDER_A}ULL + {PROVIDER_B}ULL + g_obs.in1;
  u64 value = (g_kind == 1) ? g_output_value : live;
  if (g_output_size >= 8) __builtin_memcpy(p->context.output, &value, 8);
  return 0;
}}
'''


def _entry_source():
    return f'''
long long host_entry(long long a, u64 fo, u64 fm, u32 flags, u32 isz, u32 ocap) {{
  struct frame f; __builtin_memset(&f, 0, sizeof(f));
  f.version = 1; f.flags = flags; f.method_id = fm; f.object_id = fo;
  f.input_size = isz; f.output_capacity = ocap;
  u64 b0 = (u64)a; __builtin_memcpy(f.input, &b0, 8);
  int rc = ebpfos_source_graph_caller(&f);
  if (rc) return (long long)({ERROR_BASE} + rc);
  u64 out = 0; __builtin_memcpy(&out, f.output, 8);
  return (long long)out;
}}
'''


class _Portal:
    """The generated portal C compiled natively, entered through its real symbol."""

    _cache = {}

    @classmethod
    def _build(cls, kind, width, op="add", object_id=OBJECT_ID):
        key = (kind, width, op, object_id)
        if key in cls._cache:
            return cls._cache[key]
        caller, provider = _specs(width, op)
        if kind == "tail":
            # The tail portal returns the transport output directly; no caller
            # value core is threaded, so the post-call op lives in the caller
            # body only where the continuation lowers it.
            portal = graph.caller_source(caller, CALLER_METHOD, PROVIDER_METHOD,
                                         ROLE_TYPE, object_id)
            caller_ll = None
        elif kind == "continuation":
            portal = graph.continuation_caller_source(
                caller, provider, CALLER_METHOD, PROVIDER_METHOD, ROLE_TYPE, object_id)
            caller_ll = graph.thread_portal_error_ir(_caller_ir(width, op),
                                                     caller, provider)
        else:
            raise ValueError(kind)
        assert "= (void *)1;" in portal, "portal no longer exposes map_lookup as a placeholder"
        portal = portal.replace("= (void *)1;", "= host_map_lookup;")
        source = _STUB_PRELUDE + portal + _STUB_TRANSPORT + _entry_source()
        with tempfile.TemporaryDirectory(prefix="ebpfos-portal-contract-") as tmp:
            stage = pathlib.Path(tmp)
            (stage / "portal.c").write_text(source)
            command = [CLANG, "-shared", "-fPIC", "-O1", str(stage / "portal.c")]
            if caller_ll is not None:
                (stage / "caller.ll").write_text(caller_ll)
                command.append(str(stage / "caller.ll"))
            library = stage / "portal.so"
            command += ["-o", str(library)]
            subprocess.run(command, check=True, capture_output=True)
            out = (pathlib.Path(tempfile.gettempdir())
                   / f"ebpfos-portal-{abs(hash(key)) % 10 ** 8}.so")
            out.write_bytes(library.read_bytes())
        cls._cache[key] = out
        return out

    @classmethod
    def load(cls, kind, width, op="add", object_id=OBJECT_ID):
        return ctypes.CDLL(str(cls._build(kind, width, op, object_id)))


class _Harness:
    """Wrap a loaded portal library with a typed entry and transport control."""

    _DEFAULTS = {"g_error": ctypes.c_int(0), "g_provider_status": ctypes.c_int(0),
                 "g_context_status": ctypes.c_int(0), "g_output_size": ctypes.c_int(8),
                 "g_manifest_absent": ctypes.c_int(0), "g_kind": ctypes.c_int(0),
                 "g_manifest_version": ctypes.c_uint(1), "g_output_value": ctypes.c_uint64(0)}

    def __init__(self, kind, width, op="add", object_id=OBJECT_ID):
        self.lib = _Portal.load(kind, width, op, object_id)
        self.kind, self.width = kind, width
        self._globals = {name: type(value).in_dll(self.lib, name)
                         for name, value in self._DEFAULTS.items()}
        self.reset_transport()
        self.entry = self.lib.host_entry
        self.entry.argtypes = [ctypes.c_longlong, ctypes.c_ulonglong, ctypes.c_ulonglong,
                               ctypes.c_uint32, ctypes.c_uint32, ctypes.c_uint32]
        self.entry.restype = ctypes.c_longlong
        self.obs = _Observations.in_dll(self.lib, "g_obs")

    def reset_transport(self):
        # The library is process-shared, so every harness starts from the
        # transport's defaults; otherwise one test's mutation leaks into the next.
        for name, default in self._DEFAULTS.items():
            self._globals[name].value = default.value

    def run(self, arg, object_id=OBJECT_ID, method=CALLER_METHOD, flags=0,
            input_size=8, output_capacity=8):
        return self.entry(arg, object_id, method, flags, input_size, output_capacity)

    def set(self, name, value):
        self._globals[name].value = value

    def get(self, name):
        return self._globals[name].value


class _Observations(ctypes.Structure):
    _fields_ = [("object_id", ctypes.c_uint64), ("ctx_object_id", ctypes.c_uint64),
                ("method_id", ctypes.c_uint64), ("ctx_method_id", ctypes.c_uint64),
                ("role_type", ctypes.c_uint64), ("ctx_input_size", ctypes.c_uint64),
                ("ctx_output_capacity", ctypes.c_uint64), ("in0", ctypes.c_uint64),
                ("in1", ctypes.c_uint64),
                ("called", ctypes.c_int)]


class RealPortalContractTest(unittest.TestCase):
    """Argument, return, post-call live-value, object and method contract of the
    real generated portal, executed natively."""

    def test_continuation_portal_argument_and_postcall_value(self) -> None:
        for width in ("i8", "i16", "i32", "i64"):
            harness = _Harness("continuation", width)
            for arg in (0, 1, 35, 1000):
                self.assertEqual(harness.run(arg), expected("add", width, arg),
                                 f"{width} arg={arg}: post-call value lost or wrapped")
                self.assertEqual(harness.obs.in0, arg & _WIDTH[width])
                # The frame is addressed to the caller method; the portal's
                # deep-call transport carries the *provider* method instead.
                self.assertEqual(harness.obs.method_id, PROVIDER_METHOD)
                self.assertEqual(harness.obs.role_type, ROLE_TYPE)

    def test_computed_two_argument_import_is_marshaled_and_resumed(self) -> None:
        harness = _Harness("continuation", "i64", op="computed")
        for arg in (0, 35, 1000):
            expected = (arg + 2) * PROVIDER_A + PROVIDER_B + 7 + 1
            self.assertEqual(harness.run(arg), expected)
            self.assertEqual(harness.obs.ctx_input_size, 16)
            self.assertEqual(harness.obs.in0, arg + 2)
            self.assertEqual(harness.obs.in1, 7)

    def test_provider_narrow_return_is_widened_by_original_caller(self) -> None:
        harness = _Harness("continuation", "i64", op="widen")
        for arg in (0, 35, 0x100000001):
            live = (arg * PROVIDER_A + PROVIDER_B) & 0xffffffff
            self.assertEqual(harness.run(arg), live + 1)
            self.assertEqual(harness.obs.in0, arg)
            self.assertEqual(harness.obs.ctx_input_size, 8)

    def test_continuation_preserves_a_masked_gep_postcall_value(self) -> None:
        # A masked GEP-style post-call value is the most obviously non-trivial
        # value core: if the portal substituted a raw/placeholder value, the
        # masked result would diverge from the independent formula.
        for width, arg in (("i32", 41), ("i64", 500)):
            harness = _Harness("continuation", width, op="gep")
            self.assertEqual(harness.run(arg), expected("gep", width, arg),
                             f"{width} arg={arg}: masked GEP post-call value lost")

    def test_continuation_preserves_a_join_postcall_value(self) -> None:
        # A two-edge CFG join: the portal must publish the rejoined value, not
        # a single edge's value.
        for arg in (10, 50):
            harness = _Harness("continuation", "i64", op="join")
            self.assertEqual(harness.run(arg), expected("join", "i64", arg),
                             f"arg={arg}: CFG join post-call value lost")

    def test_tail_portal_returns_the_transport_output(self) -> None:
        # The tail portal has no post-call op: it returns the provider's live
        # value (the transport output), never a recomputed or placeholder one.
        harness = _Harness("tail", "i64")
        for arg in (0, 35, 1000):
            self.assertEqual(harness.run(arg), provider_live("i64", arg),
                             f"tail arg={arg}: transport output must be returned verbatim")
        self.assertEqual(harness.obs.ctx_output_capacity, 8)

    def test_object_and_method_identity_reach_the_transport(self) -> None:
        for object_id in (OBJECT_ID, 0x2200, 0x11005500AA001100):
            harness = _Harness("continuation", "i64", object_id=object_id)
            self.assertEqual(harness.run(1), expected("add", "i64", 1))
            self.assertEqual(harness.obs.object_id, object_id)
            self.assertEqual(harness.obs.ctx_object_id, object_id)


class RealPortalNullPathTest(unittest.TestCase):
    """The null/authority paths: every one publishes an error, never a value."""

    def test_transport_error_publishes_error(self) -> None:
        harness = _Harness("continuation", "i64")
        for code in (1, 5, 71):
            harness.set("g_error", code)
            self.assertEqual(harness.run(35), ERROR_BASE + code,
                             f"kfunc error {code} must be published, not a value")
            harness.set("g_error", 0)

    def test_provider_status_and_empty_output_are_rejected(self) -> None:
        # The portal maps provider_status / context.status / a short output to
        # -71, and the entry returns that error, never the computed value.
        harness = _Harness("continuation", "i64")
        harness.set("g_provider_status", 1)
        self.assertEqual(harness.run(35), ERROR_BASE - 71)
        harness.set("g_provider_status", 0)
        harness.set("g_context_status", 1)
        self.assertEqual(harness.run(35), ERROR_BASE - 71)
        harness.set("g_context_status", 0)
        harness.set("g_output_size", 0)
        self.assertEqual(harness.run(35), ERROR_BASE - 71)
        harness.set("g_output_size", 8)

    def test_frame_guard_rejections(self) -> None:
        harness = _Harness("continuation", "i64")
        self.assertEqual(harness.run(35, method=CALLER_METHOD + 1), ERROR_BASE - 22)
        self.assertEqual(harness.run(35, flags=1), ERROR_BASE - 22)
        self.assertEqual(harness.run(35, input_size=7), ERROR_BASE - 22)
        self.assertEqual(harness.run(35, input_size=16), ERROR_BASE - 22)
        self.assertEqual(harness.run(35, output_capacity=4), ERROR_BASE - 22)

    def test_manifest_bound_object_ignores_the_frame_object(self) -> None:
        # A manifest-bound object id is an *authority* constant: the portal
        # emits no ``frame->object_id`` guard, so a stale frame object is
        # accepted and the transport still sees the bound constant - and the
        # continuation path rejects a None object outright.
        harness = _Harness("continuation", "i64")
        self.assertEqual(harness.run(35, object_id=OBJECT_ID + 1),
                         expected("add", "i64", 35))
        self.assertEqual(harness.obs.object_id, OBJECT_ID)
        self.assertEqual(harness.obs.ctx_object_id, OBJECT_ID)
        with self.assertRaises(Exception):
            graph.continuation_caller_source(
                _specs("i64")[0], _specs("i64")[1],
                CALLER_METHOD, PROVIDER_METHOD, ROLE_TYPE, None)

    def test_unbound_tail_portal_guards_and_passes_the_frame_object(self) -> None:
        # ``caller_source`` with object_id=None is the only place the frame
        # object is authoritative: it rejects a zero object and forwards the
        # frame's object to the transport.
        harness = _Harness("tail", "i64", object_id=None)
        self.assertEqual(harness.run(35, object_id=0), ERROR_BASE - 22)
        self.assertEqual(harness.run(35, object_id=0xABCDEF),
                         provider_live("i64", 35))
        self.assertEqual(harness.obs.object_id, 0xABCDEF)

    def test_missing_or_stale_manifest_is_rejected(self) -> None:
        harness = _Harness("continuation", "i64")
        harness.set("g_manifest_absent", 1)
        self.assertEqual(harness.run(35), ERROR_BASE - 71)
        harness.set("g_manifest_absent", 0)
        harness.set("g_manifest_version", 2)
        self.assertEqual(harness.run(35), ERROR_BASE - 71)
        harness.set("g_manifest_version", 1)

    def test_null_paths_never_publish_a_computed_value(self) -> None:
        harness = _Harness("continuation", "i64")
        computed = harness.run(35)
        self.assertEqual(harness.run(35), computed, "stable value path")
        for name, rc in (("g_error", 5), ("g_provider_status", -71),
                         ("g_manifest_absent", -71), ("g_context_status", -71)):
            harness.set(name, 1 if name != "g_error" else rc)
            got = harness.run(35)
            self.assertEqual(got, ERROR_BASE + rc, name)
            # An error marker lives in the 0x40000000 band (a masked value is
            # far below it): a null path must publish the error, not the value.
            self.assertNotEqual(got, computed, f"{name} leaked a computed value")
            harness.reset_transport()
if __name__ == "__main__":
    unittest.main()
