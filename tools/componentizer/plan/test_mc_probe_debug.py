#!/usr/bin/env python3
"""Regression for the inventory XADD16 abort without a debug compile unit."""

import base64
from pathlib import Path
import shlex
import subprocess
import tempfile
import unittest


class ProbeDebugTest(unittest.TestCase):
    def test_word_effect_and_rejected_constraint(self):
        source = Path(__file__).with_name("mc_form_probe.cpp")
        with tempfile.TemporaryDirectory(prefix="mc-probe-debug-") as directory:
            probe = Path(directory) / "probe"
            flags = subprocess.check_output([
                "llvm-config", "--cxxflags", "--ldflags", "--libs",
                "core", "mc", "mcparser"], text=True)
            subprocess.run(["clang++", str(source), "-o", str(probe),
                            *shlex.split(flags), "-Wl,-z,defs"], check=True)
            encode = lambda text: base64.b64encode(text.encode()).decode()
            asm = encode("xaddw $0, %gs:$1")
            signature = encode("i16 (ptr, i16, ptr)")
            good = "=r,=*m,0,*m,~{memory},~{dirflag},~{fpsr},~{flags}"
            rows = ["\t".join((ident, asm, encode(constraints), signature, "1", "call"))
                    for ident, constraints in (("1", good),
                                                ("2", good.replace("=r", "={made_up}")))]
            for ident, body, signature in (
                    ("3", "rep stosq", "{ i64, ptr } (i64, i64, ptr)"),
                    ("4", "rep stosb", "{ i64, ptr, i64 } (i64, i64, ptr, i64)")):
                constraints = ("={cx},={di},{ax},0,1,~{memory}" if ident == "3" else
                               "={cx},={di},={rsp},{ax},0,1,2,~{memory}")
                rows.append("\t".join((ident, encode(body), encode(constraints),
                                       encode(signature), "1", "call")))
            rows.append("\t".join(("5", encode("callq arbitrary.wrapper"),
                encode("={rsp},0,~{flags}"), encode("i64 (i64)"), "1", "call")))
            result = subprocess.run([str(probe)], input="\n".join(rows) + "\n",
                                    text=True, capture_output=True, check=True)
            verdicts = [line.split("\t") for line in result.stdout.splitlines()]
            self.assertEqual(verdicts[0][:2], ["1", "yes"])
            self.assertIn("XADD16", verdicts[0][2])
            self.assertEqual(verdicts[1][:2], ["2", "no"])
            self.assertEqual(verdicts[2], ["3", "yes", "STOSQ"])
            self.assertEqual(verdicts[3], ["4", "yes", "STOSB"])
            self.assertEqual(verdicts[4], ["5", "no", "CALL64pcrel32"])


if __name__ == "__main__":
    unittest.main()
