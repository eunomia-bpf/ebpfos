#!/usr/bin/env python3
"""Only a direct same-block CR3 read/write pair may use the reload descriptor."""

import os
from pathlib import Path
import shlex
import subprocess
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[3]
SOURCE = r'''
typedef unsigned long u64;
void direct(void) {
  u64 value;
  __asm__ __volatile__("mov %%cr3,%0" : "=r"(value));
  __asm__ __volatile__("mov %0,%%cr3" :: "r"(value) : "memory");
}
void intervening(void) {
  u64 value;
  __asm__ __volatile__("mov %%cr3,%0" : "=r"(value));
  __asm__ __volatile__("nop" ::: "memory");
  __asm__ __volatile__("mov %0,%%cr3" :: "r"(value) : "memory");
}
u64 value_used(void) {
  u64 value;
  __asm__ __volatile__("mov %%cr3,%0" : "=r"(value));
  __asm__ __volatile__("mov %0,%%cr3" :: "r"(value) : "memory");
  return value;
}
void different_cr(void) {
  u64 value;
  __asm__ __volatile__("mov %%cr4,%0" : "=r"(value));
  __asm__ __volatile__("mov %0,%%cr3" :: "r"(value) : "memory");
}
'''


class ReloadCr3Binding(unittest.TestCase):
    def test_direct_pair_only(self):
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
            env = {**os.environ, "P_X86_KOP_RELOAD_CR3_BTF_ID": "10020",
                   "P_X86_KOP_READ_CR3_BTF_ID": "10003",
                   "P_X86_TABLE": str(path / "table.tsv"),
                   "P_X86_RECORD": str(path / "forms.tsv"),
                   "P_X86_READY_RECORD": str(path / "ready.tsv")}
            subprocess.run(["opt", "-load-pass-plugin=" + str(path / "p.so"),
                            "-passes=p-x86-inventory", "-disable-output",
                            str(path / "original.ll")], env=env, cwd=ROOT,
                           check=True)
            ready = (path / "ready.tsv").read_text().splitlines()
            self.assertEqual(sum("\tdirect\t" in row for row in ready), 2)
            self.assertEqual(sum("\tintervening\t" in row for row in ready), 1)
            self.assertEqual(sum("\tvalue_used\t" in row for row in ready), 1)
            self.assertEqual(sum("\tdifferent_cr\t" in row for row in ready), 0)
            subprocess.run(["opt", "-load-pass-plugin=" + str(path / "p.so"),
                            "-passes=p-x86-lower", "-S", str(path / "original.ll"),
                            "-o", str(path / "lowered.ll")], env=env, cwd=ROOT,
                           check=True)
            lowered = (path / "lowered.ll").read_text()
            bodies = {name: lowered.split(f"@{name}(", 1)[1].split("\n}", 1)[0]
                      for name in ("direct", "intervening", "value_used", "different_cr")}
            self.assertIn("0x24,0x27,0x00,0x00", bodies["direct"])
            self.assertNotIn("mov %cr3", bodies["direct"])
            self.assertNotIn("mov $0,%cr3", bodies["direct"])
            for name in ("intervening", "value_used", "different_cr"):
                self.assertNotIn("10020", bodies[name])
                self.assertIn("mov $0,%cr3", bodies[name])
            del env["P_X86_KOP_READ_CR3_BTF_ID"]
            subprocess.run(["opt", "-load-pass-plugin=" + str(path / "p.so"),
                            "-passes=p-x86-inventory", "-disable-output",
                            str(path / "original.ll")], env=env, cwd=ROOT,
                           check=True)
            ready = (path / "ready.tsv").read_text().splitlines()
            self.assertEqual(len(ready), 2)
            self.assertTrue(all("\tdirect\t" in row for row in ready))


if __name__ == "__main__":
    unittest.main()
