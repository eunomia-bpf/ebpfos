#!/usr/bin/env python3
"""Check MC-bound CR reads, image IDs, and negative source forms."""

import os
from pathlib import Path
import shlex
import subprocess
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[3]
SOURCE = r'''
typedef unsigned long u64;
#define READ_CR(n) do { __asm__ __volatile__("mov %%cr" #n ",%0" : "=r"(value)); } while (0)
u64 read_cr0(void) { u64 value; READ_CR(0); return value; }
u64 read_cr2(void) { u64 value; READ_CR(2); return value; }
u64 read_cr3(void) { u64 value; READ_CR(3); return value; }
u64 read_cr4(void) { u64 value; READ_CR(4); return value; }
u64 read_cr3_modifier(void) { u64 value; __asm__ __volatile__("mov %%cr3,%q0" : "=r"(value)); return value; }
u64 unrelated_modifier(void) { u64 value; __asm__ __volatile__("mov %%rax,%q0" : "=r"(value)); return value; }
u64 extra(void) { u64 value; __asm__ __volatile__("mov %%cr3,%0; nop" : "=r"(value)); return value; }
u64 unsupported(void) { u64 value; __asm__ __volatile__("mov %%cr8,%0" : "=r"(value)); return value; }
'''


class ReadCrBinding(unittest.TestCase):
    def test_source_binding_and_ready_inventory(self):
        with tempfile.TemporaryDirectory(dir=ROOT / ".build") as folder:
            path = Path(folder)
            (path / "fixture.c").write_text(SOURCE)
            (path / "table.tsv").write_text("")
            llvm = shlex.split(subprocess.check_output(
                ["llvm-config", "--cxxflags", "--ldflags", "--libs",
                 "core", "passes", "mc", "mcparser"], text=True))
            subprocess.run(["clang++", "-fPIC", "-shared",
                            str(ROOT / "tools/componentizer/plan/x86_ir_pass.cpp"),
                            "-o", str(path / "p.so"), *llvm, "-Wl,-z,defs"],
                           cwd=ROOT, check=True)
            subprocess.run(["clang", "-O1", "-S", "-emit-llvm",
                            str(path / "fixture.c"), "-o", str(path / "original.ll")],
                           cwd=ROOT, check=True)
            ids = {f"P_X86_KOP_READ_CR{n}_BTF_ID": str(10000 + n)
                   for n in (0, 2, 3, 4)}
            env = {**os.environ, **ids, "P_X86_TABLE": str(path / "table.tsv"),
                   "P_X86_RECORD": str(path / "forms.tsv"),
                   "P_X86_READY_RECORD": str(path / "ready.tsv")}
            subprocess.run(["opt", "-load-pass-plugin=" + str(path / "p.so"),
                            "-passes=p-x86-inventory", "-disable-output",
                            str(path / "original.ll")], env=env, cwd=ROOT,
                           check=True)
            forms = path.joinpath("forms.tsv").read_text().splitlines()
            ready = path.joinpath("ready.tsv").read_text().splitlines()
            self.assertEqual(len(forms), 8)
            self.assertEqual(ready, [f"{index}\t{forms[index]}" for index in (0, 1, 2, 3, 4)])
            subprocess.run(["opt", "-load-pass-plugin=" + str(path / "p.so"),
                            "-passes=p-x86-lower", "-S", str(path / "original.ll"),
                            "-o", str(path / "lowered.ll")], env=env, cwd=ROOT,
                           check=True)
            lowered = path.joinpath("lowered.ll").read_text()
            for number in (0, 2, 3, 4):
                body = lowered.split(f"@read_cr{number}(", 1)[1].split("}", 1)[0]
                self.assertIn(".byte 0x85,0x40", body)
                self.assertNotIn("mov %cr", body)
            self.assertIn("mov %cr3,$0; nop", lowered)
            self.assertIn("mov %cr8,$0", lowered)
            self.assertIn("mov %rax,${0:q}", lowered)
            env.pop("P_X86_KOP_READ_CR3_BTF_ID")
            subprocess.run(["opt", "-load-pass-plugin=" + str(path / "p.so"),
                            "-passes=p-x86-inventory", "-disable-output",
                            str(path / "original.ll")], env=env, cwd=ROOT,
                           check=True)
            self.assertEqual(path.joinpath("ready.tsv").read_text().splitlines(),
                             [f"{index}\t{forms[index]}" for index in (0, 1, 3)])


if __name__ == "__main__":
    unittest.main()
