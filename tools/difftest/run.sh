#!/bin/sh
# SPDX-License-Identifier: MIT
# run.sh [seed] [nops] [adapter-a] [adapter-b]
#
# Generate a deterministic trace, replay it through both adapters, and report
# the first divergence. Exits 0 when the logs are identical, 1 on divergence.
#
# Env:
#   DIFTTEST_OUT           output dir (default: a fresh mktemp -d, printed)
#   DIFTTEST_COMPONENT_OBJ host objects to link in that provide
#                          difftest_component_adapter() (lane C/Z)
#   CC                     compiler (default: cc)
set -eu
here=$(CDPATH='' cd -- "$(dirname -- "$0")" && pwd)
seed=${1:-1}
nops=${2:-400}
a=${3:-linux}
b=${4:-buggy}
out=${DIFTTEST_OUT:-$(mktemp -d "${TMPDIR:-/tmp}/difftest.XXXXXX")}
cc=${CC:-cc}
mkdir -p "$out"

$cc -std=c11 -O2 -Wall -Wextra -Werror -o "$out/difftest-trace" "$here/trace.c"
# shellcheck disable=SC2086
$cc -std=c11 -O2 -Wall -Wextra -Werror -o "$out/difftest-replay" \
	"$here/replay.c" "$here/linux_adapter.c" "$here/buggy_adapter.c" \
	${DIFTTEST_COMPONENT_OBJ:-}

"$out/difftest-trace" "$seed" "$nops" > "$out/trace.txt"
"$out/difftest-replay" --adapter "$a" < "$out/trace.txt" > "$out/$a.log"

if "$out/difftest-replay" --adapter "$b" --compare-other "$out/$a.log" \
		< "$out/trace.txt" > "$out/divergence.txt"; then
	printf 'DIFTTEST_PASS %s vs %s: 0 divergences ops=%s seed=%s out=%s\n' \
		"$a" "$b" "$nops" "$seed" "$out"
else
	printf 'DIFTTEST_DIVERGENCE %s vs %s seed=%s\n' "$a" "$b" "$seed"
	cat "$out/divergence.txt"
	exit 1
fi
