#!/bin/sh
# SPDX-License-Identifier: MIT
set -eu
ROOT=$(CDPATH='' cd -- "$(dirname -- "$0")/../.." && pwd)
exec "$ROOT/tests/may-goto-loop-bound/run.sh" \
	"${1:?kernel output required}" "${2:?new result directory required}" \
	"$ROOT/tests/stack-pointer-caller-lifetime/probe.c"
