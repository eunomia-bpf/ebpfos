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


def synthetic_request(kfunc: int, terminal: int, bounded: int) -> bytes:
    data = bytearray(repro.REQUEST_BYTES)
    data[0:8] = repro.REQUEST_MAGIC
    struct.pack_into("<II", data, 8, repro.REQUEST_VERSION, repro.REQUEST_BYTES)
    struct.pack_into("<I", data, repro.KFUNC_BTF_ID_OFFSET, kfunc)
    struct.pack_into("<I", data, repro.OBJECT_BTF_ID_OFFSET, 1)
    struct.pack_into("<I", data, repro.TERMINAL_KOP_BTF_ID_OFFSET, terminal)
    struct.pack_into("<I", data, repro.BOUNDED_MEMORY_KOP_BTF_ID_OFFSET, bounded)
    return bytes(data)


class KfuncBtfIdentityTest(unittest.TestCase):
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


if __name__ == "__main__":
    unittest.main()
