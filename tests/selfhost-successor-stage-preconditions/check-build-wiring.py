#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
"""Keep the authentic stage tied to its independently verified programs."""

from pathlib import Path
import re

def target_block(text, name, message):
    """Every line of a target, including repeated declarations and lines
    guarded by a surrounding make conditional."""
    collected = []
    found = False
    for line in text.splitlines(keepends=True):
        if line.startswith(name + ":"):
            found = True
        elif not found:
            continue
        elif not (line.startswith(("\t", "#")) or not line.strip() or
                  re.match(r"^(?:ifeq|ifneq|else|endif)\b", line)):
            break
        collected.append(line)
    assert found, message
    return "".join(collected)


root = Path(__file__).resolve().parents[2]
makefile = (root / "Makefile").read_text()
inputs = target_block(
    makefile, "selfhost-successor-component-inputs",
    "selfhost successor input target is absent")
runtime = target_block(
    makefile, "selfhost-successor-runtime",
    "selfhost successor runtime target is absent")
assert inputs and runtime, "selfhost successor input/runtime target is absent"
preflight = inputs
recipe = runtime
role_source = makefile

contract_source = target_block(
    makefile, "selfhost-successor-contract-source-image",
    "contract source image target is absent")
contract_emitter = target_block(
    makefile, "selfhost-successor-entrypoint-contracts",
    "entrypoint contract emitter target is absent")
assert contract_source and contract_emitter
assert "target_successor_image.py" in contract_source
assert "--entrypoint-continuation-contract-source-image" in \
    contract_emitter
assert "SELFHOST_SUCCESSOR_ENTRYPOINT_CONTRACTS" in contract_emitter

for variable, option in (
        ("SELFHOST_SUCCESSOR_ENTRYPOINT_ROLE_CONTRACT",
         "--entrypoint-role-contract"),
        ("SELFHOST_SUCCESSOR_CONTINUATION_EDGE_CONTRACT",
         "--continuation-edge-contract"),
        ("SELFHOST_SUCCESSOR_ENTRYPOINT_PROGRAM_SET",
         "--entrypoint-program-set"),
        ("SELFHOST_SUCCESSOR_CONTINUATION_EDGES", "--continuation-edges")):
    assert re.search(rf"^{variable} \?=.*$", makefile, re.MULTILINE)
    target = makefile if variable.endswith("CONTRACT") else recipe
    assert f'{option} "$({variable})"' in target

load_recipe = target_block(
    makefile, "selfhost-successor-load-image",
    "selfhost successor load image target is absent")
assert "$(if $(strip $(SELFHOST_SUCCESSOR_ROLE_UNIT_DIR))" in load_recipe
assert "authenticated entrypoint role contract is required" not in load_recipe

assert "--cpu-count 4" in recipe
assert "selfhost-successor-component-inputs" in recipe.splitlines()[0]
assert "selfhost-successor-role-program-set" in recipe.splitlines()[0]
assert "||" in preflight and "exit 2" in preflight

role_recipe = target_block(
    makefile, "selfhost-successor-role-program-set",
    "role program-set target is absent")
for value in ("bind-successor-role-artifacts.py",
              "role-artifacts.json",
              "entrypoint-continuation-contract.json",
              "--unit-directory",
              "SELFHOST_SUCCESSOR_ENTRYPOINT_PROGRAM_SET",
              "SELFHOST_SUCCESSOR_CONTINUATION_EDGES"):
    assert value in role_recipe

binding = (root / "tools/component-gen/upstream_jit_binding.py").read_text()
for value in ("entrypoint-program-set.json",
              "entrypoint-program-members.json",
              "runtime-continuation-edges.json"):
    assert value in binding

role_artifacts = target_block(
    makefile, "selfhost-successor-role-artifacts",
    "role artifacts target is absent")
for value in ("build-successor-role-artifacts.py",
              "SELFHOST_SUCCESSOR_UPSTREAM_JIT_COMPILER",
              "SELFHOST_SUCCESSOR_COMPILER_OUT"):
    assert value in role_artifacts

loader = (root / "scripts/build-selfhost-successor-donor-loader.sh").read_text()
for source in ("ebpfos-selfhost-stage.c", "ebpfos-elf.c", "ebpfos-package.c",
               "ebpfos-json.c", "ebpfos-sha256.c"):
    assert source in loader
print("SELFHOST_SUCCESSOR_BUILD_WIRING_PASS programs=required "
      "continuations=required contract_emitter=bound role_emitter=bound "
      "stage_loader=linked "
      "cpu_count=4 fallback=0")
