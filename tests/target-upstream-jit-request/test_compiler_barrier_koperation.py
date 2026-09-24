#!/usr/bin/env python3
"""Lower a portal call to Linux's barrier() onto its real KOperation.

`barrier()` is an empty asm with a memory clobber, no operands and no result.
The kernel exposes it as `bpf_ebpfos_kprog_compiler_barrier`, so a portal call
to it has a callable target and no longer has to be discarded.  What this pins
is that the operation is recognised by *that shape* rather than by the
generated `__ebpfos_koperation_<hash>` symbol, which names one build.
"""

from __future__ import annotations

import pathlib
import struct
import sys
import unittest

ROOT = pathlib.Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools/component-gen"))

import target_upstream_jit_request as request  # noqa: E402


def portal(**descriptor):
    return {"index": 0, "semantic_descriptor": descriptor}


class CompilerBarrierKOperationTest(unittest.TestCase):
    BARRIER = {
        "template": "",
        "constraints": "~{memory},~{dirflag},~{fpsr},~{flags}",
        "argument_profile": [],
        "signature": "void()",
    }

    def test_the_barrier_shape_is_recognised(self):
        self.assertTrue(request.compiler_barrier_portal(portal(**self.BARRIER)))

    def test_barrier_data_is_not_the_barrier(self):
        # Same empty template and clobber, but it takes a pointer, so it is a
        # different operation and the void() kfunc cannot stand for it.
        self.assertFalse(request.compiler_barrier_portal(portal(
            **dict(self.BARRIER,
                   argument_profile=["dynamic:ptr:dynamic:ptr"],
                   signature="void(ptr)"))))

    def test_an_operation_that_emits_something_is_not_the_barrier(self):
        self.assertFalse(request.compiler_barrier_portal(portal(
            **dict(self.BARRIER, template="movq (%rsp), $0"))))

    def test_an_empty_asm_without_a_memory_clobber_is_not_the_barrier(self):
        # Without the clobber it orders nothing, so it is not barrier().
        self.assertFalse(request.compiler_barrier_portal(portal(
            **dict(self.BARRIER, constraints="~{dirflag},~{fpsr},~{flags}"))))

    def test_a_portal_with_no_descriptor_is_not_the_barrier(self):
        self.assertFalse(request.compiler_barrier_portal(None))
        self.assertFalse(request.compiler_barrier_portal({"index": 0}))

    def test_the_payload_is_the_one_value_the_kernel_accepts(self):
        # kernel/ebpfos/koperation.c refuses any other payload for an
        # operation that has no operands.
        self.assertEqual(request.COMPILER_BARRIER_PAYLOAD, 1)
        sidecar = request.terminal_koperation_sidecar(
            request.COMPILER_BARRIER_PAYLOAD)
        opcode, registers, _, _ = struct.unpack_from("<BBhi", sidecar, 0)
        self.assertEqual(opcode, request.BPF_MOV64_IMM)
        self.assertEqual(registers >> 4, request.BPF_PSEUDO_KOP_SIDECAR)

    def test_the_real_portal_table_names_exactly_one_barrier(self):
        # Guard against the shape matching a family instead of an operation.
        table = ROOT / (".build/selfhost-successor-portals-entrypoint-e587ad8"
                        "/portal-table.ndjson")
        if not table.is_file():
            self.skipTest("no retained portal table to check against")
        import json
        records = [json.loads(line) for line in table.read_text().splitlines()
                   if line.strip()]
        matched = [value for value in records
                   if request.compiler_barrier_portal(value)]
        self.assertEqual(len(matched), 1, len(records))


if __name__ == "__main__":
    unittest.main()
