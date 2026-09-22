#!/bin/sh
# SPDX-License-Identifier: MIT
#
# Bind a real parsed package to the contract's published provider set.
#
#   tests/component-provider-oracle/run-package-contract-binding.sh <donor-contract-dir>
#
# Built hosted, not freestanding: the stage's own build is blocked on nolibc
# (run-package-link-abi.sh reports it), and this check is about the binding the
# stage performs, not about that toolchain gap.  It links the real parser, so
# the package it binds is one cmd/ebpfos-package.c accepted.
set -eu
ROOT=$(CDPATH='' cd -- "$(dirname -- "$0")/../.." && pwd)
CONTRACT=${1:?donor contract directory required}
WORK=$(mktemp -d)
trap 'rm -rf -- "$WORK"' EXIT HUP INT TERM

test -f "$CONTRACT/successor-donor-contract.h"
mkdir -p "$WORK/linux" "$WORK/contract"
cp "$ROOT/kernel/include/uapi/linux/ebpfos_runtime.h" "$WORK/linux/"

manifest_bytes=$(python3 - "$ROOT" <<'PY'
import importlib.util, pathlib, sys
root = pathlib.Path(sys.argv[1])
sys.path.insert(0, str(root / "tools/component-gen"))
spec = importlib.util.spec_from_file_location(
    "target_successor_runtime",
    root / "tools/component-gen/target_successor_runtime.py")
module = importlib.util.module_from_spec(spec)
spec.loader.exec_module(module)
print(module.CONTINUATION_MANIFEST_BYTES)
PY
)
python3 "$ROOT/tests/component-provider-oracle/make_continuation_contract.py" \
	"$CONTRACT/successor-donor-contract.h" \
	"$WORK/contract/successor-donor-contract.h" \
	--manifest-bytes "$manifest_bytes"

cc -Wall -Wextra -Werror -O1 \
	-I"$ROOT/cmd" -I"$WORK/contract" -I"$WORK" \
	-o "$WORK/test" \
	"$ROOT/tests/component-provider-oracle/test_package_contract_binding.c" \
	"$ROOT/cmd/ebpfos-elf.c" \
	"$ROOT/cmd/ebpfos-package.c" "$ROOT/cmd/ebpfos-json.c" \
	"$ROOT/cmd/ebpfos-sha256.c"
"$WORK/test"
