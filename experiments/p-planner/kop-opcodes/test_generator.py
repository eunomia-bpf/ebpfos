#!/usr/bin/env python3
"""Check that MC identity and proof scope gate descriptor generation."""

import json
import pathlib
import sys
import tempfile
import unittest

ROOT = pathlib.Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "tools/componentizer/plan"))
from opcode_koperation import (emit_candidates, emit_header, emit_manifest,
                               intrinsic_assembly, mc_instruction,
                               validated_recipes)  # noqa: E402


class GeneratorTest(unittest.TestCase):
    def test_pause_encoding(self):
        self.assertEqual(mc_instruction("pause"), ("PAUSE", bytes.fromhex("f390")))
        recipes = validated_recipes(pathlib.Path(__file__).with_name("recipes.json"))
        self.assertEqual(len(recipes), 8)
        self.assertEqual(recipes[0]["native"], bytes.fromhex("f39031c0"))
        self.assertEqual(recipes[1]["native"],
                         bytes.fromhex("0f3148c1e2204809d0"))
        self.assertTrue(recipes[2]["native"].startswith(bytes.fromhex("0f01f9")))
        self.assertIn(bytes.fromhex("0fa2"), recipes[3]["native"])
        self.assertEqual(recipes[4]["native"], bytes.fromhex("0fae3f31c0"))
        self.assertEqual(recipes[5]["native"], bytes.fromhex("660fae3f31c0"))
        self.assertEqual(recipes[6]["native"], bytes.fromhex("660fae3731c0"))
        self.assertEqual(recipes[7]["native"], bytes.fromhex("0f013f31c0"))
        for recipe in recipes[1:]:
            self.assertEqual(recipe["proof_kind"], 2)
            self.assertEqual(recipe["proof_insns"], (
                "BPF_RAW_INSN(BPF_JMP | BPF_CALL, 0, "
                "BPF_PSEUDO_KFUNC_CALL, 0, 0)",))
        with tempfile.TemporaryDirectory() as temporary:
            generated = pathlib.Path(temporary) / "opcode.h"
            emit_header(recipes, generated)
            pinned = ROOT / "kernel/kernel/ebpfos/koperation_opcode.generated.h"
            self.assertEqual(generated.read_bytes(), pinned.read_bytes())
            self.assertIn(
                "X(rdtsc, RDTSC, true);",
                generated.read_text())
            self.assertIn(
                "X(invlpg, INVLPG, true);",
                generated.read_text())
            self.assertEqual(generated.read_text().count(
                "X(clflush, CLFLUSH, EBPFOS_KOP_HOST_CLFLUSH);"), 1)
            manifest = pathlib.Path(temporary) / "manifest.tsv"
            emit_manifest(recipes, manifest)
            rows = manifest.read_text().splitlines()
            self.assertIn("kfunc_name\tkfunc_abi", rows[0])
            self.assertTrue(rows[4].endswith(
                "bpf_ebpfos_kop_cpuid\tu64(u32,u32,u64*)"))

    def test_privileged_opcode_cannot_borrow_pause_proof(self):
        path = pathlib.Path(__file__).with_name("recipes.json")
        recipe = json.loads(path.read_text())[0]
        recipe.update(opcode="CLI", abi_asm="cli")
        with tempfile.TemporaryDirectory() as temporary:
            candidate = pathlib.Path(temporary) / "recipes.json"
            candidate.write_text(json.dumps([recipe]))
            with self.assertRaisesRegex(ValueError, "proof does not model"):
                validated_recipes(candidate)

    def test_rejects_unbound_encoding(self):
        with self.assertRaises(ValueError):
            mc_instruction("invlpg (%rax); cli")

    def test_rsp_intrinsics_bind_to_one_mc_opcode(self):
        read = intrinsic_assembly("llvm.read_register.i64", "rsp")
        write = intrinsic_assembly("llvm.write_register.i64", "rsp")
        self.assertEqual(mc_instruction(read)[0], "MOV64rr")
        self.assertEqual(mc_instruction(write)[0], "MOV64rr")
        with self.assertRaisesRegex(ValueError, "unsupported register"):
            intrinsic_assembly("llvm.write_register.i64", "cr3")

    def test_candidate_requires_bound_encoding(self):
        opcode, encoded = mc_instruction("mov %rax, %rbx")
        with tempfile.TemporaryDirectory() as temporary:
            folder = pathlib.Path(temporary)
            candidates = folder / "candidates.json"
            output = folder / "candidates.tsv"
            candidates.write_text(json.dumps([
                {"family": "register", "bound_assembly": "mov %rax, %rbx"},
                {"family": "register", "bound_assembly": "mov %rax, %rcx"},
            ]))
            emit_candidates(candidates, [{"opcode": opcode,
                                          "instruction": encoded}], output,
                            "llvm-mc")
            rows = output.read_text().splitlines()
            self.assertTrue(rows[1].endswith("\tready"))
            self.assertTrue(rows[2].endswith("\tsemantic_proof_needed"))


if __name__ == "__main__":
    unittest.main()
