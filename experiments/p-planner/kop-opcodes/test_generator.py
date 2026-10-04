#!/usr/bin/env python3
"""Check that MC identity and proof scope gate descriptor generation."""

import csv
import json
import pathlib
import sys
import tempfile
import unittest

ROOT = pathlib.Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "tools/componentizer/plan"))
from opcode_koperation import (decoded_mc_instruction, emit_candidates,
                               emit_header, emit_manifest, intrinsic_assembly,
                               literal_byte_directive,
                               mc_instruction,
                               validated_recipes)  # noqa: E402


class GeneratorTest(unittest.TestCase):
    def test_pause_encoding(self):
        self.assertEqual(mc_instruction("pause"), ("PAUSE", bytes.fromhex("f390")))
        recipes = validated_recipes(pathlib.Path(__file__).with_name("recipes.json"))
        self.assertEqual(len(recipes), 20)
        by_opcode = {recipe["id"]: recipe for recipe in recipes}
        self.assertEqual(by_opcode["PAUSE"]["native"], bytes.fromhex("f39031c0"))
        self.assertEqual(by_opcode["PUSHF64"]["native"], bytes.fromhex("9c58"))
        self.assertEqual(by_opcode["CLI"]["native"], bytes.fromhex("9c58488907fa"))
        self.assertEqual(by_opcode["POPF64"]["native"], bytes.fromhex("488b07509d"))
        self.assertEqual(by_opcode["STI"]["native"], bytes.fromhex("fbb800000000"))
        self.assertEqual(by_opcode["MOV64rc"]["native"], bytes.fromhex("0f20d8"))
        self.assertEqual(by_opcode["READ_CR0"]["native"], bytes.fromhex("0f20c0"))
        self.assertEqual(by_opcode["READ_CR2"]["native"], bytes.fromhex("0f20d0"))
        self.assertEqual(by_opcode["READ_CR4"]["native"], bytes.fromhex("0f20e0"))
        self.assertEqual(by_opcode["RELOAD_CR3"]["native"],
                         bytes.fromhex("0f20d80f22d831c0"))
        self.assertEqual(by_opcode["RDTSC"]["native"],
                         bytes.fromhex("0f3148c1e2204809d0"))
        self.assertTrue(by_opcode["RDTSCP"]["native"].startswith(bytes.fromhex("0f01f9")))
        self.assertEqual(by_opcode["RDSEED64"]["native"],
                         bytes.fromhex("480fc7f80f9207"))
        self.assertIn(bytes.fromhex("0fa2"), by_opcode["CPUID"]["native"])
        self.assertEqual(by_opcode["CLFLUSH"]["native"], bytes.fromhex("0fae3f31c0"))
        self.assertEqual(by_opcode["CLFLUSHOPT"]["native"], bytes.fromhex("660fae3f31c0"))
        self.assertEqual(by_opcode["CLWB"]["native"], bytes.fromhex("660fae3731c0"))
        self.assertEqual(by_opcode["INVLPG"]["native"], bytes.fromhex("0f013f31c0"))
        self.assertEqual(by_opcode["PREFETCHT0"]["native"],
                         bytes.fromhex("0f180f31c0"))
        self.assertEqual(by_opcode["PREFETCHW"]["native"],
                         bytes.fromhex("0f0d0f31c0"))
        for recipe in recipes:
            if recipe["opcode"] == "PAUSE":
                continue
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
                "X(pushf64, PUSHF64, true);",
                generated.read_text())
            self.assertIn("X(cli_save, CLI, true);", generated.read_text())
            self.assertIn("X(popf64_restore, POPF64, true);", generated.read_text())
            self.assertIn("X(sti_restore, STI, true);", generated.read_text())
            self.assertIn(
                "X(read_cr3, MOV64rc, true);",
                generated.read_text())
            for number in (0, 2, 4):
                self.assertIn(f"X(read_cr{number}, READ_CR{number}, true);",
                              generated.read_text())
            self.assertIn(
                "X(invlpg, INVLPG, true);",
                generated.read_text())
            self.assertIn(
                "X(rdseed64, RDSEED64, EBPFOS_KOP_HOST_RDSEED);",
                generated.read_text())
            self.assertIn(
                "X(prefetcht0, PREFETCHT0, true);",
                generated.read_text())
            self.assertIn(
                "X(prefetchw, PREFETCHW, boot_cpu_has(X86_FEATURE_3DNOWPREFETCH));",
                generated.read_text())
            self.assertEqual(generated.read_text().count(
                "X(clflush, CLFLUSH, EBPFOS_KOP_HOST_CLFLUSH);"), 1)
            manifest = pathlib.Path(temporary) / "manifest.tsv"
            emit_manifest(recipes, manifest)
            with manifest.open() as stream:
                rows = {row["recipe_id"]: row for row in
                        csv.DictReader(stream, delimiter="\t")}
            self.assertEqual(rows["CPUID"]["kfunc_name"], "bpf_ebpfos_kop_cpuid")
            self.assertEqual(rows["CPUID"]["kfunc_abi"], "u64(u32,u32,u64*)")
            self.assertEqual(rows["RDSEED64"]["kfunc_abi"], "u64(u8*)")
            self.assertEqual(rows["INVLPG"]["kfunc_abi"], "u64(u64)")
            self.assertEqual(rows["INVLPG"]["source_requirement"],
                             "address_scalar_preserved")
            self.assertEqual(rows["CLI"]["source_requirement"],
                             "matched_irq_save_restore_region")
            self.assertEqual(rows["STI"]["source_requirement"],
                             "same_verified_irq_token_and_initial_IF_enabled")
            self.assertEqual(rows["CLFLUSHOPT"]["host_guard"],
                             "boot_cpu_has(X86_FEATURE_CLFLUSHOPT)")

    def test_privileged_opcode_cannot_borrow_pause_proof(self):
        path = pathlib.Path(__file__).with_name("recipes.json")
        recipe = json.loads(path.read_text())[0]
        recipe.update(opcode="CLI", abi_asm="cli", encoding_hex="fa")
        with tempfile.TemporaryDirectory() as temporary:
            candidate = pathlib.Path(temporary) / "recipes.json"
            candidate.write_text(json.dumps([recipe]))
            with self.assertRaisesRegex(ValueError, "proof does not model"):
                validated_recipes(candidate)

    def test_control_register_encoding_is_bound(self):
        path = pathlib.Path(__file__).with_name("recipes.json")
        recipe = next(item for item in json.loads(path.read_text())
                      if item["opcode"] == "MOV64rc")
        recipe["abi_asm"] = "mov %cr0, %rax"
        with tempfile.TemporaryDirectory() as temporary:
            candidate = pathlib.Path(temporary) / "recipes.json"
            candidate.write_text(json.dumps([recipe]))
            with self.assertRaisesRegex(ValueError, "bound encoding changed"):
                validated_recipes(candidate)

    def test_rejects_unbound_encoding(self):
        with self.assertRaises(ValueError):
            mc_instruction("invlpg (%rax); cli")

    def test_raw_tlb_bytes_decode_to_one_bound_mc_instruction(self):
        self.assertEqual(literal_byte_directive(".byte 0x0f, 1, 254"),
                         bytes.fromhex("0f01fe"))
        with self.assertRaisesRegex(ValueError, "nonliteral byte"):
            literal_byte_directive(".byte 0x0f, target")
        with self.assertRaisesRegex(ValueError, "exceeds one byte"):
            literal_byte_directive(".byte 256")
        self.assertEqual(decoded_mc_instruction(bytes.fromhex("0f01fe")),
                         "INVLPGB64")
        self.assertEqual(decoded_mc_instruction(bytes.fromhex("0f01ff")),
                         "TLBSYNC")
        with self.assertRaisesRegex(ValueError, "one decoded MC instruction"):
            decoded_mc_instruction(bytes.fromhex("0f01fe90"))
        with tempfile.TemporaryDirectory() as temporary:
            folder = pathlib.Path(temporary)
            candidates = folder / "candidates.json"
            output = folder / "candidates.tsv"
            candidates.write_text(json.dumps([{
                "family": "tlb", "source_form": ".byte 0x0f, 0x01, 0xfe",
                "source_encoding_hex": "0f01fe", "bound_assembly": "invlpgb"
            }]))
            emit_candidates(candidates, [], output, "llvm-mc")
            with output.open() as stream:
                row = next(csv.DictReader(stream, delimiter="\t"))
            self.assertEqual(row["source_name"], ".byte 0x0f, 0x01, 0xfe")
            self.assertEqual(row["mc_opcode"], "INVLPGB64")
            self.assertEqual(row["descriptor_status"], "semantic_proof_needed")
            candidates.write_text(json.dumps([{
                "family": "tlb", "source_form": ".byte 0x0f, 0x01, 0xfe",
                "bound_assembly": "invlpgb"
            }]))
            emit_candidates(candidates, [], output, "llvm-mc")
            with output.open() as stream:
                self.assertEqual(next(csv.DictReader(stream, delimiter="\t"))["mc_opcode"],
                                 "INVLPGB64")
            candidates.write_text(json.dumps([{
                "family": "tlb", "source_form": ".byte 0x0f, 0x01, 0xff",
                "bound_assembly": "invlpgb"
            }]))
            with self.assertRaisesRegex(ValueError, "source .byte disagrees"):
                emit_candidates(candidates, [], output, "llvm-mc")
            candidates.write_text(json.dumps([{
                "family": "tlb", "source_form": ".byte 0x0f, 0x01, 0xfe",
                "source_encoding_hex": "0f01fe", "bound_assembly": "invlpgb"
            }]))
            candidates.write_text(candidates.read_text().replace("0f01fe", "0f01ff"))
            with self.assertRaisesRegex(ValueError, "source bytes disagree"):
                emit_candidates(candidates, [], output, "llvm-mc")
            candidates.write_text(json.dumps([{
                "family": "tlb", "source_form": ".byte 0x0f, 0x01, 0xff",
                "source_encoding_hex": "0f01fe", "bound_assembly": "invlpgb"
            }]))
            with self.assertRaisesRegex(ValueError, "source .byte disagrees"):
                emit_candidates(candidates, [], output, "llvm-mc")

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
            emit_candidates(candidates, [{"id": "SYNTHETIC", "opcode": opcode,
                                          "instruction": encoded}], output,
                            "llvm-mc")
            with output.open() as stream:
                rows = list(csv.DictReader(stream, delimiter="\t"))
            self.assertEqual(rows[0]["descriptor_status"], "ready")
            self.assertEqual(rows[0]["source_requirement"], "bind_recipe_abi")
            self.assertEqual(rows[1]["descriptor_status"], "semantic_proof_needed")

    def test_irq_and_intrinsic_candidates_retain_source_contract(self):
        recipes = validated_recipes(pathlib.Path(__file__).with_name("recipes.json"))
        with tempfile.TemporaryDirectory() as temporary:
            folder = pathlib.Path(temporary)
            candidates = folder / "candidates.json"
            output = folder / "candidates.tsv"
            candidates.write_text(json.dumps([
                {"family": "irq_flags", "bound_assembly": "cli"},
                {"family": "irq_flags", "bound_assembly": "popfq"},
                {"family": "irq_flags", "bound_assembly": "pushfq"},
                {"family": "irq_flags", "bound_assembly": "sti"},
                {"family": "register_intrinsic", "intrinsic": "llvm.read_register.i64",
                 "register": "rsp"},
                {"family": "register_intrinsic", "intrinsic": "llvm.write_register.i64",
                 "register": "rsp"},
            ]))
            emit_candidates(candidates, recipes, output, "llvm-mc")
            with output.open() as stream:
                rows = list(csv.DictReader(stream, delimiter="\t"))
        self.assertEqual([row["source_requirement"] for row in rows[:4]],
                         ["matched_irq_save_restore_region", "same_verified_irq_token",
                          "modeled_stack_push",
                          "same_verified_irq_token_and_initial_IF_enabled"])
        self.assertTrue(all(row["descriptor_status"] == "source_proof_required"
                            for row in rows[:4]))
        self.assertEqual([row["source_name"] for row in rows[4:]],
                         ["llvm.read_register.i64", "llvm.write_register.i64"])
        self.assertTrue(all(row["bound_register"] == "rsp" for row in rows[4:]))
        self.assertTrue(all(row["source_requirement"] ==
                            "stack_ownership_and_continuation_proof"
                            for row in rows[4:]))

    def test_hub_system_instructions_are_bound_but_unready(self):
        recipes = validated_recipes(pathlib.Path(__file__).with_name("recipes.json"))
        candidates = pathlib.Path(__file__).with_name("candidates.json")
        with tempfile.TemporaryDirectory() as temporary:
            output = pathlib.Path(temporary) / "candidates.tsv"
            emit_candidates(candidates, recipes, output, "llvm-mc")
            with output.open() as stream:
                rows = {row["bound_assembly"]: row for row in
                        csv.DictReader(stream, delimiter="\t")}
        expected = {
            "mov %rax, %cr3": ("MOV64cr", "0f22d8"),
            "mov %rax, %cr4": ("MOV64cr", "0f22e0"),
            "invpcid (%rdi), %rax": ("INVPCID64", "660f388207"),
            "invlpgb": ("INVLPGB64", "0f01fe"),
            "tlbsync": ("TLBSYNC", "0f01ff"),
            "rdpkru": ("RDPKRUr", "0f01ee"),
            "wrpkru": ("WRPKRUr", "0f01ef"),
        }
        for assembly, (opcode, encoding) in expected.items():
            with self.subTest(assembly=assembly):
                row = rows[assembly]
                self.assertEqual((row["mc_opcode"], row["encoding_hex"]),
                                 (opcode, encoding))
                self.assertEqual(row["descriptor_status"],
                                 "source_proof_required" if assembly == "mov %rax, %cr3"
                                 else "semantic_proof_needed")


if __name__ == "__main__":
    unittest.main()
