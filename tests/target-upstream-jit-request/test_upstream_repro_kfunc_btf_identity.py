#!/usr/bin/env python3
"""The 65ff canonical request fails at BPF_PROG_LOAD, before any placement.

`results/jit-publish-authentic-65ff-kvm-20260920` and
`results/upstream-jit-publish-65ff-kvm-20260920` both stop with

    EBPFOS_UPSTREAM_JIT_COMPILER_FAIL phase=upstream-bpf-prog-load errno=22
        log=kernel btf_id 23565 is not a function
    processed 0 insns (limit 1000000)

so this is a request/kernel identity defect, not a verifier frontier: the
kernel refuses the program before instruction 0.  The request carries three
kfunc-call BTF ids and they must all be FUNCs of the one vmlinux the request
is packed against.  For the frozen placement kernel sha256:65ff272b... the
bounded-memset id is stale -- it is the *compiler* kernel's id 23565, which in
the placement vmlinux is a FUNC_PROTO, while the registered
`bpf_ebpfos_kprog_bounded_memset` FUNC is 31969.

The executable check is `upstream_repro_kfunc_btf_identity.py`; this suite pins
it to the retained artifacts so the numbers quoted in the tree stay
measurable, and uses a synthetic header to prove the check itself both rejects
and accepts without depending on which artifacts happen to be present.
"""
import importlib.util
import shutil
import struct
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
REPRO_PATH = Path(__file__).with_name("upstream_repro_kfunc_btf_identity.py")

_spec = importlib.util.spec_from_file_location("repro_kfunc_btf_identity",
                                               REPRO_PATH)
repro = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(repro)

# The retained pair that reproduces the frontier, and the retained pair that is
# internally coherent (the earlier canonical request against the compiler
# kernel it was packed against).  Bound to the exact artifacts the tree keeps.
STALE_REQUEST = ROOT / ".build/tujr-return-effects-snapshot-65ff"
PLACEMENT_KERNEL = ROOT / ".build/kernel-x86_64-jitplace-snapshot-65ff"
COHERENT_REQUEST = ROOT / ".build/tujr-arena-output-v2"
COMPILER_KERNEL = ROOT / ".build/kernel-x86_64-selfhost-compiler-kvm"


def synthetic_request(kfunc: int, terminal: int, bounded: int,
                      object_id: int | None = None) -> bytes:
    """A request header whose kfunc fields agree with their provider counts.

    ``object_btf_id`` is meaningful only beside a kfunc relocation, and the
    compiler refuses a relocation count and identity pair that disagree.  The
    default derives the coherent object id from ``kfunc`` so a test only names
    a relocation count when it means to.
    """
    data = bytearray(repro.REQUEST_BYTES)
    data[0:8] = repro.REQUEST_MAGIC
    struct.pack_into("<II", data, 8, repro.REQUEST_VERSION, repro.REQUEST_BYTES)
    struct.pack_into("<I", data, repro.KFUNC_RELOCATION_COUNT_OFFSET,
                     int(kfunc != 0))
    struct.pack_into("<I", data, repro.KFUNC_BTF_ID_OFFSET, kfunc)
    struct.pack_into("<I", data, repro.OBJECT_BTF_ID_OFFSET,
                     int(kfunc != 0) if object_id is None else object_id)
    struct.pack_into("<I", data, repro.TERMINAL_KOP_BTF_ID_OFFSET, terminal)
    struct.pack_into("<I", data, repro.TERMINAL_KOP_PAIR_COUNT_OFFSET,
                     int(terminal != 0))
    struct.pack_into("<I", data, repro.BOUNDED_MEMORY_KOP_BTF_ID_OFFSET, bounded)
    struct.pack_into("<I", data, repro.BOUNDED_MEMORY_KOP_COUNT_OFFSET,
                     int(bounded != 0))
    return bytes(data)


class KfuncBtfIdentityTest(unittest.TestCase):
    def test_unused_terminal_provider_requires_zero_identity(self):
        data = synthetic_request(kfunc=1, terminal=0, bounded=2)
        advertised = repro.request_identity(data)
        self.assertEqual(advertised["terminal_kop_pair_count"], 0)
        self.assertEqual(advertised["terminal_kop_btf_id"], 0)

    def test_the_check_rejects_an_id_the_target_kernel_lacks(self):
        data = synthetic_request(kfunc=32741, terminal=31971, bounded=23565)
        with self.assertRaisesRegex(ValueError, "not an upstream JIT request"):
            repro.request_identity(b"NOTAREQ1" + data[8:])
        if not PLACEMENT_KERNEL.joinpath("vmlinux").exists():
            self.skipTest("the placement vmlinux is not present")
        result = repro.audit(data, PLACEMENT_KERNEL / "vmlinux")
        self.assertEqual(result["rejected"],
                         {"bounded_memory_kop_btf_id": 23565})

    def test_the_check_accepts_the_compiler_kernels_matching_ids(self):
        if not COMPILER_KERNEL.joinpath("vmlinux").exists():
            self.skipTest("the compiler vmlinux is not present")
        functions = repro.func_ids(COMPILER_KERNEL / "vmlinux")
        data = synthetic_request(
            kfunc=functions["bpf_rdonly_cast"],
            terminal=functions["bpf_ebpfos_kprog_terminal_effect"],
            bounded=functions["bpf_ebpfos_kprog_bounded_memset"])
        self.assertEqual(repro.audit(data, COMPILER_KERNEL / "vmlinux")
                         ["rejected"], {})

    def test_the_retained_65ff_request_mixes_two_kernels_ids(self):
        request = STALE_REQUEST / "upstream-jit-request.bin"
        vmlinux = PLACEMENT_KERNEL / "vmlinux"
        if not request.exists() or not vmlinux.exists():
            self.skipTest("the retained 65ff request is not present")
        advertised = repro.request_identity(request.read_bytes())
        functions = repro.func_ids(vmlinux)
        # The read-only-cast id and the terminal id are the placement kernel's;
        # only the bounded-memset id is stale, which is why the kernel names it.
        self.assertEqual(advertised["kfunc_btf_id"],
                         functions["bpf_rdonly_cast"])
        self.assertEqual(advertised["terminal_kop_btf_id"],
                         functions["bpf_ebpfos_kprog_terminal_effect"])
        self.assertEqual(advertised["bounded_memory_kop_btf_id"], 23565)
        self.assertEqual(functions["bpf_ebpfos_kprog_bounded_memset"], 31969)
        self.assertEqual(repro.audit(request.read_bytes(), vmlinux)["rejected"],
                         {"bounded_memory_kop_btf_id": 23565})

    def test_the_retained_coherent_request_still_verifies(self):
        request = COHERENT_REQUEST / "upstream-jit-request.bin"
        vmlinux = COMPILER_KERNEL / "vmlinux"
        if not request.exists() or not vmlinux.exists():
            self.skipTest("the retained coherent pair is not present")
        self.assertEqual(repro.audit(request.read_bytes(), vmlinux)["rejected"],
                         {})

    def test_absent_kfunc_relocations_require_absent_identity_pair(self):
        """A program with no kfunc call advertises no kfunc identity.

        The relocation count is what tells the target kernel to resolve a
        canonical PSEUDO_CALL marker, so zero relocations is coherent only
        beside a zero identity pair: a kfunc BTF id without a relocation
        claims a callee the request never calls.
        """
        advertised = repro.request_identity(
            synthetic_request(kfunc=0, terminal=0, bounded=0))
        self.assertEqual(advertised["kfunc_relocation_count"], 0)
        self.assertEqual(advertised["kfunc_btf_id"], 0)
        self.assertEqual(advertised["object_btf_id"], 0)

    def test_zero_relocations_with_a_kfunc_identity_is_rejected(self):
        """The rejection that the legacy unconditional clause used to hide."""
        data = synthetic_request(kfunc=0, terminal=0, bounded=0,
                                 object_id=30929)
        result = repro.audit(data, COMPILER_KERNEL / "vmlinux") \
            if COMPILER_KERNEL.joinpath("vmlinux").exists() else None
        if result is None:
            self.skipTest("the compiler vmlinux is not present")
        self.assertEqual(result["rejected"], {"object_btf_id": 30929})

    def test_a_kfunc_relocation_requires_its_identity_pair(self):
        """Relocations without an identity pair are unresolvable, not usable."""
        if not COMPILER_KERNEL.joinpath("vmlinux").exists():
            self.skipTest("the compiler vmlinux is not present")
        functions = repro.func_ids(COMPILER_KERNEL / "vmlinux")
        cast = functions["bpf_rdonly_cast"]
        with_ids = synthetic_request(kfunc=cast, terminal=0, bounded=0)
        self.assertEqual(
            repro.request_identity(with_ids)["kfunc_relocation_count"], 1)
        self.assertEqual(repro.request_identity(with_ids)["object_btf_id"], 1)
        orphan = synthetic_request(kfunc=cast, terminal=0, bounded=0,
                                   object_id=0)
        self.assertEqual(
            repro.audit(orphan, COMPILER_KERNEL / "vmlinux")["rejected"],
            {"object_btf_id": 0})

    def test_compiler_admits_absent_kfunc_relocations_and_refuses_markers(self):
        """The ABI gate itself, exercised through the real compiler.

        The legacy request-abi check required a nonzero kfunc relocation
        count unconditionally, which refused a program that legitimately
        calls no kfunc.  The repaired check instead demands agreement: zero
        relocations is coherent only with zero identity ids and no
        unresolved PSEUDO_CALL marker, and relocations without ids are
        refused.  Compiling the real compiler here keeps the C rule and the
        Python audit from drifting apart.
        """
        import subprocess
        import tempfile
        if shutil.which("cc") is None:
            self.skipTest("no C compiler is available")
        uapi = ROOT / "kernel/include/uapi"
        if not (uapi / "linux/ebpfos.h").is_file():
            self.skipTest("pinned Linux UAPI checkout is unavailable")
        identity = "11" * 32
        with tempfile.TemporaryDirectory() as directory:
            temporary = Path(directory)
            compiler = temporary / "ebpfos-upstream-jit-compiler"
            build = subprocess.run([
                "cc", "-Wall", "-Wextra", "-Werror", "-D__EXPORTED_HEADERS__",
                "-I", str(ROOT / "cmd"), "-I", str(uapi),
                f'-DEBPFOS_LINUX_VERIFIER_SOURCE_SHA256="{identity}"',
                f'-DEBPFOS_LINUX_X86_JIT_SOURCE_SHA256="{identity}"',
                str(ROOT / "cmd/ebpfos-upstream-jit-compiler.c"),
                str(ROOT / "cmd/ebpfos-sha256.c"), "-o", str(compiler),
            ], text=True, capture_output=True)
            self.assertEqual(build.returncode, 0, build.stderr)

            def phase(request_bytes: bytes) -> str:
                path = temporary / "request.bin"
                path.write_bytes(request_bytes)
                result = subprocess.run(
                    [str(compiler), str(path), str(temporary / "artifact.bin")],
                    text=True, capture_output=True)
                self.assertNotEqual(result.returncode, 0)
                self.assertIn("EBPFOS_UPSTREAM_JIT_COMPILER_FAIL", result.stderr)
                return result.stderr.split("phase=")[1].split()[0]

            program = bytearray(8)
            header = bytearray(repro.REQUEST_BYTES)
            header[0:8] = repro.REQUEST_MAGIC
            struct.pack_into("<II", header, 8, repro.REQUEST_VERSION,
                             repro.REQUEST_BYTES)
            struct.pack_into("<Q", header, 24, repro.REQUEST_BYTES)

            def pack(count: int, kfunc: int, obj: int) -> bytes:
                body = bytearray(header)
                struct.pack_into("<I", body, 16, len(program) // 8)
                struct.pack_into("<I", body, 96, count)
                struct.pack_into("<I", body, 100, kfunc)
                struct.pack_into("<I", body, 104, obj)
                return bytes(body) + bytes(program)

            # No relocation, no identity, no marker: the request-abi gate
            # passes and the run fails later for the arenas it lacks.
            self.assertNotEqual(phase(pack(0, 0, 0)), "request-abi")
            # Counting no relocation while advertising an identity claims a
            # callee the program never calls.
            self.assertEqual(phase(pack(0, 0, 19)), "request-abi")
            # A relocation with no identity cannot be resolved.
            self.assertEqual(phase(pack(1, 17, 0)), "request-abi")
            # Counting no relocation while leaving an unresolved canonical
            # marker would hand the verifier a displaced call.
            program[:8] = struct.pack("<BBhi", 0x85, 1 << 4, 0, -1)
            self.assertEqual(phase(pack(0, 0, 0)), "kfunc-relocation-absent")
            program[:8] = bytes(8)


if __name__ == "__main__":
    unittest.main()
