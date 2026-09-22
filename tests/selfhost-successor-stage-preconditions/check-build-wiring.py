#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
"""Keep the authentic stage tied to its independently verified programs."""

from pathlib import Path
import re


root = Path(__file__).resolve().parents[2]
makefile = (root / "Makefile").read_text()
match = re.search(
    r"^selfhost-successor-runtime:.*?(?=^[^\t#\n][^\n]*:|\Z)",
    makefile, re.MULTILINE | re.DOTALL)
assert match, "selfhost successor runtime recipe is absent"
recipe = match.group(0)

for variable, option in (
        ("SELFHOST_SUCCESSOR_ENTRYPOINT_PROGRAM_SET",
         "--entrypoint-program-set"),
        ("SELFHOST_SUCCESSOR_CONTINUATION_EDGES", "--continuation-edges")):
    assert re.search(rf"^{variable} \?=\s*$", makefile, re.MULTILINE)
    assert f'test -s "$({variable})"' in recipe
    assert f'{option} "$({variable})"' in recipe

assert "--cpu-count 4" in recipe
assert recipe.index("test -s") < recipe.index("target_successor_runtime.py")
assert "||" in recipe and "exit 2" in recipe
print("SELFHOST_SUCCESSOR_BUILD_WIRING_PASS programs=required "
      "continuations=required cpu_count=4 fallback=0")
