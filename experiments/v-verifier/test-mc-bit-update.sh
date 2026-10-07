#!/bin/sh
# SPDX-License-Identifier: GPL-2.0-only
set -eu
build=${1:?usage: test-mc-bit-update.sh BUILD-DIRECTORY}
mkdir -p "$build"
clang-18 -O2 -DBIT64=original64 -DBIT32=original32 -c \
  experiments/v-verifier/test_mc_bit_update.c -o "$build/original.o"
clang-18 -O2 -DBIT64=lowered64 -DBIT32=lowered32 -emit-llvm -c \
  experiments/v-verifier/test_mc_bit_update.c -o "$build/lowered-source.bc"
opt-18 -load-pass-plugin "$build/closure_asm.so" -passes=v-closure-asm,verify \
  "$build/lowered-source.bc" -o "$build/lowered.bc"
clang-18 -O2 -c "$build/lowered.bc" -o "$build/lowered.o"
clang-18 -O2 -DDRIVER experiments/v-verifier/test_mc_bit_update.c \
  "$build/original.o" "$build/lowered.o" -o "$build/test-mc-bit-update"
"$build/test-mc-bit-update"
for mode in SHARED ESCAPED UNALIGNED LOCKED CHAIN_ESCAPE CHAIN_CALL ORIGINAL_VOLATILE; do
  clang-18 -O2 -DCASE_$mode -emit-llvm -c \
    experiments/v-verifier/test_mc_bit_update_reject.c -o "$build/reject-$mode.bc"
  if opt-18 -load-pass-plugin "$build/closure_asm.so" -passes=v-closure-asm,verify \
      "$build/reject-$mode.bc" -o "$build/reject-$mode-output.bc" \
      > "$build/reject-$mode.log" 2>&1; then
    echo "MC_BIT_UNSOUND_ACCEPT $mode"
    exit 1
  fi
  echo "MC_BIT_UNSUPPORTED $mode"
done
