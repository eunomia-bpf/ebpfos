#!/bin/sh
# SPDX-License-Identifier: MIT
set -eu
root=$(CDPATH='' cd -- "$(dirname -- "$0")/../.." && pwd)
build=${G_BUILD:-"$root/.build/g-migrate-kernel"}
run=${G_RUN:-"$root/results/g-migrate-m3-cutover-$(date -u +%Y%m%dT%H%M%SZ)"}
mkdir -p "$run"
run=$(CDPATH='' cd -- "$run" && pwd)
make -s -C "$root/kernel" O="$build" headers_install \
  INSTALL_HDR_PATH="$run/headers" > "$run/headers.log" 2>&1
cc -O2 -static -Wall -Wextra -Werror -D__EXPORTED_HEADERS__ \
  -I"$run/headers/include" \
  "$root/experiments/g-migrate/char-rollback.c" -o "$run/char-rollback"
M3_BUILD="$build" M3_SOURCE_PROVIDER=1 M3_RUN="$run/m3" \
  M3_POST_BIN="$run/char-rollback" \
  sh "$root/experiments/modules/char/run-native-kvm.sh"
grep -q '^G_CHAR_PUBLISH_ROLLBACK_PASS' "$run/m3/guest.log"
grep -q '^M3_POST_RC=0' "$run/m3/guest.log"
