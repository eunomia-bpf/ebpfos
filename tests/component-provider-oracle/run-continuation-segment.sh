#!/bin/sh
# SPDX-License-Identifier: MIT
#
# Drive the stage's continuation check against an image whose segment agrees
# with the donor contract, and against mutations of that image.
#
#   tests/component-provider-oracle/run-continuation-segment.sh <donor-contract-dir>
#
# The contract directory supplies a real header; the continuation section is
# spliced in with the donor generator's own emitters, so the constants the
# stage compiles against have the form the generator produces.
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
spec = importlib.util.spec_from_file_location(
    "target_successor_runtime",
    root / "tools/component-gen/target_successor_runtime.py")
module = importlib.util.module_from_spec(spec)
sys.path.insert(0, str(root / "tools/component-gen"))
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
	"$ROOT/tests/component-provider-oracle/test_continuation_segment.c" \
	"$ROOT/cmd/ebpfos-elf.c" \
	"$ROOT/cmd/ebpfos-package.c" "$ROOT/cmd/ebpfos-json.c" \
	"$ROOT/cmd/ebpfos-sha256.c"
"$WORK/test"
