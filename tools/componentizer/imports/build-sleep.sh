#!/bin/sh
set -eu
root=$(CDPATH='' cd -- "$(dirname -- "$0")/../../.." && pwd)
clang++ -O2 -Wall -Wextra -Werror -std=c++17 \
  "$root/tools/componentizer/imports/sleep.cpp" -o "${1:?output required}"
