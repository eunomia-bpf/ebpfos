#!/usr/bin/env python3
"""Check the MC-bound, balanced RFLAGS read and its nonmatching neighbor."""

import os
from pathlib import Path
import shlex
import subprocess
import tempfile
import unittest
from io import StringIO
import sys

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT))
from tools.componentizer.whole_kernel.preflight import blocked_functions


SOURCE = r'''
#include <stdint.h>
uint64_t pair(void) {
    uint64_t value;
    __asm__ __volatile__("# __raw_save_flags\n\tpushf ; pop %0"
                         : "=r"(value) :: "memory");
    return value;
}
uint64_t extra(void) {
    uint64_t value;
    __asm__ __volatile__("pushf ; pop %0 ; nop"
                         : "=r"(value) :: "memory");
    return value;
}
void invalidate(uint64_t address) {
    __asm__ __volatile__("invlpg (%0)" :: "r"(address) : "memory");
}
'''


class PushfBinding(unittest.TestCase):
    def test_mc_pair_and_image_id(self):
        with tempfile.TemporaryDirectory(dir=ROOT / ".build") as folder:
            path = Path(folder)
            source = path / "fixture.c"
            original = path / "original.ll"
            lowered = path / "lowered.ll"
            absent = path / "absent.ll"
            plugin = path / "p.so"
            table = path / "empty.tsv"
            source.write_text(SOURCE)
            table.write_text("")
            llvm = subprocess.check_output(
                ["llvm-config", "--cxxflags", "--ldflags", "--libs",
                 "core", "passes", "mc", "mcparser"], text=True)
            subprocess.run(["clang++", "-fPIC", "-shared",
                            str(ROOT / "tools/componentizer/plan/x86_ir_pass.cpp"),
                            "-o", str(plugin), *shlex.split(llvm), "-Wl,-z,defs"],
                           cwd=ROOT, check=True)
            subprocess.run(["clang", "-O1", "-S", "-emit-llvm", str(source),
                            "-o", str(original)], cwd=ROOT, check=True)
            env = {**os.environ, "P_X86_TABLE": str(table),
                   "P_X86_KOP_PUSHF64_BTF_ID": "12345"}
            subprocess.run(["opt", "-load-pass-plugin=" + str(plugin),
                            "-passes=p-x86-lower", "-S", str(original),
                            "-o", str(lowered)], env=env, cwd=ROOT, check=True)
            result = lowered.read_text()
            pair = result.split("define dso_local i64 @pair", 1)[1].split(
                "define dso_local i64 @extra", 1)[0]
            extra = result.split("define dso_local i64 @extra", 1)[1]
            self.assertIn(".byte 0x85,0x40", pair)
            self.assertNotIn("pushf ; pop", pair)
            self.assertIn("pushf ; pop $0 ; nop", extra)
            env.pop("P_X86_KOP_PUSHF64_BTF_ID")
            subprocess.run(["opt", "-load-pass-plugin=" + str(plugin),
                            "-passes=p-x86-lower", "-S", str(original),
                            "-o", str(absent)], env=env, cwd=ROOT, check=True)
            self.assertIn("pushf ; pop $0", absent.read_text())

            forms = path / "forms.tsv"
            ready = path / "ready.tsv"
            env.update(P_X86_RECORD=str(forms), P_X86_READY_RECORD=str(ready),
                       P_X86_KOP_PUSHF64_BTF_ID="12345")
            subprocess.run(["opt", "-load-pass-plugin=" + str(plugin),
                            "-passes=p-x86-inventory", "-disable-output",
                            str(original)], env=env, cwd=ROOT, check=True)
            recorded = forms.read_text().splitlines()
            self.assertEqual(len(recorded), 3)
            self.assertEqual(ready.read_text().splitlines(),
                             ["0\t" + recorded[0]])
            functions = [{"id": "0", "function": "pair", "internal_callees": ""},
                         {"id": "1", "function": "extra", "internal_callees": ""},
                         {"id": "2", "function": "invalidate", "internal_callees": ""}]
            header = ("kind\tasm_or_intrinsic_b64\tconstraints_b64\t"
                      "signature_b64\tside_effect\tcall_kind\tlowering\n")
            with forms.open() as form_stream, ready.open() as ready_stream:
                blocked, direct = blocked_functions(
                    functions, form_stream, StringIO(header),
                    ready_forms=ready_stream)
            self.assertEqual((blocked, direct),
                             ({1: (1, ""), 2: (2, "")}, 2))
            # A repeated form is a distinct callsite; the sidecar cannot
            # clear an unbound neighbor merely because its row text matches.
            with ready.open() as ready_stream:
                blocked, direct = blocked_functions(
                    functions, StringIO(forms.read_text() + recorded[0] + "\n"),
                    StringIO(header), ready_forms=ready_stream)
            self.assertEqual((blocked, direct),
                             ({0: (0, ""), 1: (1, ""), 2: (2, "")}, 3))
            env["P_X86_KOP_INVLPG_BTF_ID"] = "54321"
            subprocess.run(["opt", "-load-pass-plugin=" + str(plugin),
                            "-passes=p-x86-inventory", "-disable-output",
                            str(original)], env=env, cwd=ROOT, check=True)
            self.assertEqual(ready.read_text().splitlines(),
                             ["0\t" + recorded[0], "2\t" + recorded[2]])
            env.pop("P_X86_KOP_PUSHF64_BTF_ID")
            env.pop("P_X86_KOP_INVLPG_BTF_ID")
            subprocess.run(["opt", "-load-pass-plugin=" + str(plugin),
                            "-passes=p-x86-inventory", "-disable-output",
                            str(original)], env=env, cwd=ROOT, check=True)
            self.assertEqual(ready.read_text(), "")


if __name__ == "__main__":
    unittest.main()
