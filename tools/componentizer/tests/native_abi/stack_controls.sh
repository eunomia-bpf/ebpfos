#!/bin/sh
# The native stack control, as one command: lowers stack.c, insmods the fixture
# and executes seven compiled stack entries in a real KVM guest, asserting each
# row passed and its execution tier. This is the positive control for the
# native stack model -- in particular for `native_kop_scalar_stack`, whose
# bound is `first/last + offset` with the register's base already inside
# first/last (verifier.c:9431, check_stack_access_within_bounds, is the
# authority: var_off.value + off, base once and the instruction offset once).
#
# usage: stack_controls.sh TREE RAW [--trusted]
#   TREE  a built tree (/workspaces/store/trees/edit-loop-native)
#   RAW   where the guest receipts go; raw is never deleted
# Queue it with tools.jobs submit --kvm; it boots one guest.
set -eu
# pytest lives in the agent-state user base, not the system one.
export PYTHONUSERBASE=${PYTHONUSERBASE:-/workspaces/.agent-state/python}
tree=$(realpath "$1")
raw=$(realpath "$2")
trusted=${3:-}
mkdir -p "$raw"
# Four levels up: native_abi -> tests -> componentizer -> tools -> repository.
# conftest.py lives at the repository root and supplies --guest, so pytest has
# to run from there.
cd "$(dirname "$0")/../../../.."

python3 - "$tree" "$raw" "$trusted" <<'PY'
import json, sys
from pathlib import Path
tree, raw, trusted = Path(sys.argv[1]), Path(sys.argv[2]), sys.argv[3]
case = 'tools/componentizer/tests/native_abi'
arguments = ['--work', str(raw / 'work'), '--out', str(raw / 'out'),
             '--image', str(tree / 'inputs/native.bzImage'),
             '--kernel-build', str(tree / 'build'),
             '--codegen', str(tree / 'compiler/bpf-codegen')]
if trusted:
    arguments.append('--trusted')
(raw / 'guest-config.json').write_text(json.dumps({case: arguments}))
PY

python3 -m pytest -q --guest --guest-config "$raw/guest-config.json" \
  --guest-results "$raw" -p no:cacheprovider \
  "tools/componentizer/tests/native_abi/test_stack_guest.py::test_stack"