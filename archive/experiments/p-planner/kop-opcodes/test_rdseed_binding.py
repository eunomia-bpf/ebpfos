#!/usr/bin/env python3
"""Check the MC-bound RDSEED value/CF pair and its unbound neighbor."""

import os
from pathlib import Path
import shlex
import subprocess
import tempfile
import unittest


ROOT = Path(__file__).resolve().parents[3]
SOURCE = r'''
#include <stdint.h>
struct result { unsigned char success; uint64_t value; };
uint64_t seed(void) {
  struct result r;
  __asm__ __volatile__("rdseed %1" : "=@ccc"(r.success), "=r"(r.value));
  return r.value ^ r.success;
}
uint64_t extra(void) {
  struct result r;
  __asm__ __volatile__("rdseed %1; nop" : "=@ccc"(r.success), "=r"(r.value));
  return r.value ^ r.success;
}
'''


class RdseedBinding(unittest.TestCase):
    def test_opcode_and_image_id(self):
        with tempfile.TemporaryDirectory(dir=ROOT / ".build") as folder:
            path = Path(folder)
            (path / "fixture.c").write_text(SOURCE)
            (path / "empty.tsv").write_text("")
            flags = shlex.split(subprocess.check_output(
                ["llvm-config", "--cxxflags", "--ldflags", "--libs",
                 "core", "passes", "mc", "mcparser"], text=True))
            subprocess.run(["clang++", "-fPIC", "-shared",
                            str(ROOT / "tools/componentizer/plan/x86_ir_pass.cpp"),
                            "-o", str(path / "p.so"), *flags, "-Wl,-z,defs"],
                           cwd=ROOT, check=True)
            subprocess.run(["clang", "-O1", "-S", "-emit-llvm",
                            str(path / "fixture.c"), "-o", str(path / "fixture.ll")],
                           cwd=ROOT, check=True)
            env = {**os.environ, "P_X86_TABLE": str(path / "empty.tsv"),
                   "P_X86_KOP_RDSEED64_BTF_ID": "12345",
                   "P_X86_RECORD": str(path / "forms.tsv"),
                   "P_X86_READY_RECORD": str(path / "ready.tsv")}
            plugin = "-load-pass-plugin=" + str(path / "p.so")
            subprocess.run(["opt", plugin, "-passes=p-x86-inventory",
                            "-disable-output", str(path / "fixture.ll")],
                           cwd=ROOT, env=env, check=True)
            rows = (path / "forms.tsv").read_text().splitlines()
            self.assertEqual(len(rows), 2)
            self.assertEqual((path / "ready.tsv").read_text(),
                             "0\t" + rows[0] + "\n")
            subprocess.run(["opt", plugin, "-passes=p-x86-lower", "-S",
                            str(path / "fixture.ll"), "-o", str(path / "lowered.ll")],
                           cwd=ROOT, env=env, check=True)
            text = (path / "lowered.ll").read_text()
            seed = text.split("define dso_local i64 @seed", 1)[1].split(
                "define dso_local i64 @extra", 1)[0]
            extra = text.split("define dso_local i64 @extra", 1)[1]
            self.assertIn(".byte 0x85,0x40", seed)
            self.assertNotIn("rdseed $1", seed)
            self.assertIn("rdseed $1; nop", extra)
            env.pop("P_X86_KOP_RDSEED64_BTF_ID")
            subprocess.run(["opt", plugin, "-passes=p-x86-inventory",
                            "-disable-output", str(path / "fixture.ll")],
                           cwd=ROOT, env=env, check=True)
            self.assertEqual((path / "ready.tsv").read_text(), "")


if __name__ == "__main__":
    unittest.main()
