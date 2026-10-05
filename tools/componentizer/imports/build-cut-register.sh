#!/bin/sh
set -eu
root=$(CDPATH='' cd -- "$(dirname -- "$0")/../../.." && pwd)
cc -O2 -Wall -Wextra -Werror \
  -I"$root/kernel/tools/include/uapi" -I"$root/kernel/tools/include" \
  -I"$root/kernel/tools/lib" \
  -o "${1:?output binary}" "$root/tools/componentizer/imports/cut_register.c" \
  -l:libbpf.so.1 -lelf -lz
