#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
"""Keep the authentic stage tied to its independently verified programs."""

from pathlib import Path
import re


root = Path(__file__).resolve().parents[2]
makefile = (root / "Makefile").read_text()
inputs = re.search(
    r"^selfhost-successor-component-inputs:.*?"
    r"(?=^[^\t#\n][^\n]*:|\Z)", makefile, re.MULTILINE | re.DOTALL)
match = re.search(
    r"^selfhost-successor-runtime:.*?(?=^[^\t#\n][^\n]*:|\Z)",
    makefile, re.MULTILINE | re.DOTALL)
assert inputs and match, "selfhost successor input/runtime target is absent"
preflight = inputs.group(0)
recipe = match.group(0)

for variable, option in (
        ("SELFHOST_SUCCESSOR_ENTRYPOINT_ROLE_CONTRACT",
         "--entrypoint-role-contract"),
        ("SELFHOST_SUCCESSOR_CONTINUATION_EDGE_CONTRACT",
         "--continuation-edge-contract"),
        ("SELFHOST_SUCCESSOR_ENTRYPOINT_PROGRAM_SET",
         "--entrypoint-program-set"),
        ("SELFHOST_SUCCESSOR_CONTINUATION_EDGES", "--continuation-edges")):
    assert re.search(rf"^{variable} \?=\s*$", makefile, re.MULTILINE)
    assert f'test -s "$({variable})"' in preflight
    target = makefile if variable.endswith("CONTRACT") else recipe
    assert f'{option} "$({variable})"' in target

assert "--cpu-count 4" in recipe
assert "selfhost-successor-component-inputs" in recipe.splitlines()[0]
assert "||" in preflight and "exit 2" in preflight
print("SELFHOST_SUCCESSOR_BUILD_WIRING_PASS programs=required "
      "continuations=required cpu_count=4 fallback=0")
