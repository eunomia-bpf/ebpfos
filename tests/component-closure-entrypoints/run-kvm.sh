#!/bin/sh
# SPDX-License-Identifier: MIT
# Retained closure oracle: two independently loaded entries, one direct publish.
set -eu

root=$(CDPATH='' cd -- "$(dirname -- "$0")/../.." && pwd)
kernel_out=${1:?kernel output directory required}
mode=${2:-default}
case "$mode" in
	default|package) ;;
	*) printf 'unknown closure mode: %s\n' "$mode" >&2; exit 2 ;;
esac
result=${3:-"$root/results/component-closure-$(date -u +%Y%m%dT%H%M%SZ)"}
exec "$root/tests/component-closure-entrypoints/run-dispatch-kvm.sh" \
	"$kernel_out" "$result"
