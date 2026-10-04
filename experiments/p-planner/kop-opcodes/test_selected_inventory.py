#!/usr/bin/env python3
"""P inventory must use the same selected-alternative lookup key as P lowering."""

import base64
import csv
import os
from pathlib import Path
import shlex
import subprocess
import tempfile


ROOT = Path(__file__).resolve().parents[3]
IR = '''
target triple = "x86_64-pc-linux-gnu"
define void @selected() {
entry:
  call void asm sideeffect "nop", ""(), !u.original.asm !0
  call void asm sideeffect "sti", ""()
  ret void
}
!0 = !{!"cli"}
'''


def main():
    with tempfile.TemporaryDirectory() as folder_name:
        folder = Path(folder_name)
        source = folder / "input.ll"
        plugin = folder / "p.so"
        forms = folder / "forms.tsv"
        source.write_text(IR)
        flags = shlex.split(subprocess.check_output(
            ["llvm-config", "--cxxflags", "--ldflags", "--libs", "core", "passes"],
            text=True))
        subprocess.run(["clang++", "-std=c++17", "-fPIC", "-shared",
                        str(ROOT / "tools/componentizer/plan/x86_ir_pass.cpp"),
                        "-o", str(plugin), *flags], check=True, cwd=ROOT)
        subprocess.run(["opt", "-load-pass-plugin=" + str(plugin),
                        "-passes=p-x86-inventory", "-disable-output", str(source)],
                       check=True, env={**os.environ, "P_X86_RECORD": str(forms)})
        with forms.open() as stream:
            rows = list(csv.reader(stream, delimiter="\t"))
        assert [base64.b64decode(row[1]).decode() for row in rows] == ["cli", "sti"]
    print("selected inventory retains original lookup key")


if __name__ == "__main__":
    main()
