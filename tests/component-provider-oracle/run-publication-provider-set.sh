#!/bin/sh
# SPDX-License-Identifier: MIT
#
# Drive the selfhost stage's publication validator over a real published
# transaction and over mutations of it.  The validator is compiled from the
# stage's own source with its entry point renamed, so the shipping code path is
# what answers.
#
#   tests/component-provider-oracle/run-publication-provider-set.sh \
#       <donor-contract-dir> <result-dir-with-root-publication-transaction.bin>
set -eu
ROOT=$(CDPATH='' cd -- "$(dirname -- "$0")/../.." && pwd)
CONTRACT=${1:?donor contract directory required}
RESULT=${2:?result directory required}
TRANSACTION="$RESULT/root-publication-transaction.bin"
WORK=$(mktemp -d)
trap 'rm -rf -- "$WORK"' EXIT HUP INT TERM

test -f "$CONTRACT/successor-donor-contract.h"
test -f "$TRANSACTION"
mkdir -p "$WORK/linux" "$WORK/contract"
cp "$ROOT/kernel/include/uapi/linux/ebpfos_runtime.h" "$WORK/linux/"

# The stage requires the contract's continuation constants, so the header it
# is compiled against here carries them, produced by the donor generator's own
# emitters rather than written out by hand.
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

# The header pins the image the transaction is for; read it from the
# transaction rather than from a sibling file, so the two cannot drift.
digest=$(od -An -tx1 -j 40 -N 32 -v "$TRANSACTION" | tr -d ' \n')

cc -Wall -Wextra -Werror -O1 \
	-I"$ROOT/cmd" -I"$WORK/contract" -I"$WORK" \
	-o "$WORK/test" \
	"$ROOT/tests/component-provider-oracle/test_publication_provider_set.c" \
	"$ROOT/cmd/ebpfos-elf.c" \
	"$ROOT/cmd/ebpfos-package.c" "$ROOT/cmd/ebpfos-json.c" \
	"$ROOT/cmd/ebpfos-sha256.c"
"$WORK/test" "$TRANSACTION" "$digest"
