#!/bin/sh
# SPDX-License-Identifier: MIT
# run.sh [kind] [seed] [nops] [adapter-a] [adapter-b]
#
# Generate a deterministic trace, replay it through both adapters, and report
# the first divergence. Exits 0 when the logs are identical, 1 on divergence.
#
# kind is pipe (default), eventfd, block, char, net or veth. net and veth are
# the same replay kind; veth selects a private veth pair instead of dummy0.
#   DIFTTEST_KIND          trace kind when the positional kind is omitted
#   DIFTTEST_OUT           output dir (default: a fresh mktemp -d, printed)
#   DIFTTEST_COMPONENT_OBJ host object(s) providing the lane's
#                          difftest_component_<kind>_adapter() symbol
#   CC                     compiler (default: cc)
set -eu
here=$(CDPATH='' cd -- "$(dirname -- "$0")" && pwd)
kind=${1:-${DIFTTEST_KIND:-pipe}}
seed=${2:-7}
nops=${3:-400}
a=${4:-linux}
b=${5:-buggy}
out=${DIFTTEST_OUT:-$(mktemp -d "${TMPDIR:-/tmp}/difftest.XXXXXX")}
cc=${CC:-cc}
mkdir -p "$out"

$cc -std=c11 -O2 -Wall -Wextra -Werror -o "$out/difftest-trace" "$here/trace.c"
# shellcheck disable=SC2086
$cc -std=c11 -O2 -Wall -Wextra -Werror -o "$out/difftest-replay" \
	"$here/replay.c" "$here/common.c" "$here/linux_adapter.c" \
	"$here/buggy_adapter.c" "$here/linux_eventfd_adapter.c" \
	"$here/buggy_eventfd_adapter.c" "$here/linux_block_adapter.c" \
	"$here/buggy_block_adapter.c" "$here/linux_char_adapter.c" \
	"$here/buggy_char_adapter.c" "$here/linux_net_adapter.c" \
	"$here/buggy_net_adapter.c" ${DIFTTEST_COMPONENT_OBJ:-}

rkind=$kind
[ "$kind" = veth ] && rkind=net
"$out/difftest-trace" "$kind" "$seed" "$nops" > "$out/trace.txt"
"$out/difftest-replay" --kind "$rkind" --adapter "$a" \
	< "$out/trace.txt" > "$out/$a.log"

if "$out/difftest-replay" --kind "$rkind" --adapter "$b" \
	--compare-other "$out/$a.log" < "$out/trace.txt" \
		> "$out/divergence.txt"; then
	printf 'DIFTTEST_PASS %s %s vs %s: 0 divergences ops=%s seed=%s out=%s\n' \
		"$kind" "$a" "$b" "$nops" "$seed" "$out"
else
	printf 'DIFTTEST_DIVERGENCE %s %s vs %s seed=%s\n' "$kind" "$a" "$b" "$seed"
	cat "$out/divergence.txt"
	exit 1
fi
