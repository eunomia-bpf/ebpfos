#!/bin/sh
# SPDX-License-Identifier: MIT
#
# Build the selfhost stage exactly as the donor loader does, and report what
# stops it.
#
#   tests/component-provider-oracle/run-package-link-abi.sh <donor-contract-dir>
#
# 3b967de added cmd/ebpfos-elf.c, cmd/ebpfos-package.c and cmd/ebpfos-json.c to
# the stage's link, which is what the stage needs in order to prepare the
# published providers through the package transaction.  Those objects use C
# library functions the stage's freestanding toolchain does not provide, so the
# build does not currently complete.
#
# This drives scripts/build-selfhost-successor-donor-loader.sh itself rather
# than reproducing its flags, so the failure reported here is the one a real
# build hits, and it stops being reported the moment a real build succeeds.
set -eu
ROOT=$(CDPATH='' cd -- "$(dirname -- "$0")/../.." && pwd)
CONTRACT=${1:?donor contract directory required}
WORK=$(mktemp -d)
trap 'rm -rf -- "$WORK"' EXIT HUP INT TERM

test -f "$CONTRACT/successor-donor-contract.h"
mkdir -p "$WORK/contract"

# The stage requires the contract's continuation constants; splice them in with
# the donor generator's own emitters so the header has the produced form.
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

set +e
"$ROOT/scripts/build-selfhost-successor-donor-loader.sh" \
	"$WORK/contract" "$WORK/stage" >"$WORK/log" 2>&1
status=$?
set -e

if [ "$status" -eq 0 ]; then
	printf 'EBPFOS_STAGE_PACKAGE_BUILD_PASS\n'
	printf 'the stage links the package transaction; providers can be prepared\n'
	exit 0
fi

printf 'EBPFOS_STAGE_PACKAGE_BUILD_BLOCKED\n' >&2
sed -n 's|.*/cmd/\(.*error:.*\)|  cmd/\1|p' "$WORK/log" | sort -u >&2
printf '\n' >&2
# Name the freestanding symbols behind it, checked against nolibc rather than
# assumed, so the report stays true if nolibc gains them.
for symbol in qsort strcspn; do
	if grep -rq "\b$symbol\b" "$ROOT/kernel/tools/include/nolibc"; then
		printf '  %s: present in nolibc\n' "$symbol" >&2
	else
		printf '  %s: absent from nolibc, used by %s\n' "$symbol" \
			"$(grep -ln "\b$symbol(" "$ROOT"/cmd/ebpfos-elf.c \
				"$ROOT"/cmd/ebpfos-package.c 2>/dev/null \
				| sed "s|$ROOT/||" | tr '\n' ' ')" >&2
	fi
done
printf 'the stage builds -nostdlib -static -Werror against nolibc\n' >&2

# Even once it links, the binding the stage verifies has nowhere to go: the
# successor publication request carries an epoch and a digest only.
header="$ROOT/kernel/include/uapi/linux/ebpfos_runtime.h"
for request in successor_publish successor_commit; do
	fields=$(sed -n "/struct ebpfos_runtime_$request {/,/^};/p" "$header" \
		| grep -cE 'continuation|provider|role_type' || true)
	printf 'ebpfos_runtime_%s: continuation/provider fields=%s\n' \
		"$request" "$fields" >&2
done
exit 1
