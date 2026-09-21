#!/bin/sh
set -eu

root=$(CDPATH= cd -- "$(dirname -- "$0")/../.." && pwd)
out="$root/.build/tests/elf-program-set"

mkdir -p "$out"
${CC:-cc} -std=c11 -Wall -Wextra -Werror -I"$root/cmd" \
	"$root/tests/elf-program-set/test.c" "$root/cmd/ebpfos-sha256.c" \
	-o "$out/test"
"$out/test"
