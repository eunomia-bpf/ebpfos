#!/bin/sh
set -eu

ROOT=$(CDPATH='' cd -- "$(dirname -- "$0")/../.." && pwd)
mkdir -p "$ROOT/.build"
TMP=$(mktemp -d "$ROOT/.build/file-graph-test.XXXXXX")
cleanup()
{
	case "$TMP" in
		"$ROOT/.build/file-graph-test."*) rm -rf -- "$TMP" ;;
		*) echo "refusing unsafe cleanup: $TMP" >&2; exit 1 ;;
	esac
}
trap cleanup EXIT HUP INT TERM

${CC:-cc} -std=c11 -Wall -Wextra -Werror \
	-I"$ROOT/kernel/kernel/ebpfos" \
	"$ROOT/tests/file-graph/api-test.c" -o "$TMP/api-test"
"$TMP/api-test"
