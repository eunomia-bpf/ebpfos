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
role_source = makefile

contract_source = re.search(
    r"^selfhost-successor-contract-source-image:.*?"
    r"(?=^[^\t#\n][^\n]*:|\Z)", makefile, re.MULTILINE | re.DOTALL)
contract_emitter = re.search(
    r"^selfhost-successor-entrypoint-contracts:.*?"
    r"(?=^[^\t#\n][^\n]*:|\Z)", makefile, re.MULTILINE | re.DOTALL)
assert contract_source and contract_emitter
assert "target_successor_image.py" in contract_source.group(0)
assert "--entrypoint-continuation-contract-source-image" in \
    contract_emitter.group(0)
assert "SELFHOST_SUCCESSOR_ENTRYPOINT_CONTRACTS" in \
    contract_emitter.group(0)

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

load_image = re.search(
    r"^selfhost-successor-load-image:.*?"
    r"(?=^[^\t#\n][^\n]*:|\Z)", makefile, re.MULTILINE | re.DOTALL)
assert load_image
load_recipe = load_image.group(0)
assert "$(if $(strip $(SELFHOST_SUCCESSOR_ROLE_UNIT_DIR))" in load_recipe
assert "authenticated entrypoint role contract is required" not in load_recipe

assert "--cpu-count 4" in recipe
assert "selfhost-successor-component-inputs" in recipe.splitlines()[0]
assert "selfhost-successor-role-program-set" in recipe.splitlines()[0]
assert "||" in preflight and "exit 2" in preflight

role_set = re.search(
    r"^selfhost-successor-role-program-set:.*?"
    r"(?=^[^\t#\n][^\n]*:|\Z)", makefile, re.MULTILINE | re.DOTALL)
assert role_set, "role program-set target is absent"
role_recipe = role_set.group(0)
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

role_artifacts = re.search(
    r"^selfhost-successor-role-artifacts:.*?"
    r"(?=^[^\t#\n][^\n]*:|\Z)", makefile, re.MULTILINE | re.DOTALL)
assert role_artifacts
for value in ("build-successor-role-artifacts.py",
              "SELFHOST_SUCCESSOR_UPSTREAM_JIT_COMPILER",
              "SELFHOST_SUCCESSOR_COMPILER_OUT"):
    assert value in role_artifacts.group(0)

loader = (root / "scripts/build-selfhost-successor-donor-loader.sh").read_text()
for source in ("ebpfos-selfhost-stage.c", "ebpfos-elf.c", "ebpfos-package.c",
               "ebpfos-json.c", "ebpfos-sha256.c"):
    assert source in loader
print("SELFHOST_SUCCESSOR_BUILD_WIRING_PASS programs=required "
      "continuations=required contract_emitter=bound role_emitter=bound "
      "stage_loader=linked "
      "cpu_count=4 fallback=0")
