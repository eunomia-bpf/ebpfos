#!/bin/busybox sh
# Exercise the real sysctl callback, including rounded writes and refused input.
set -eu
path=/proc/sys/fs/pipe-max-size
original=$(cat "$path")
trap 'printf "%s\n" "$original" > "$path"' EXIT
iteration=0
while [ "$iteration" -lt 4 ]; do
 for item in 1:4096 4095:4096 4096:4096 4097:8192 65535:65536 65536:65536 1048576:1048576 4294967296:4096; do
  value=${item%:*}
  expected=${item#*:}
  printf '%s\n' "$value" > "$path"
  actual=$(cat "$path")
  test "$actual" = "$expected"
  printf 'round,%s,%s\n' "$value" "$actual"
 done
 for value in -1 2147483649 invalid; do
  before=$(cat "$path")
  if (printf '%s\n' "$value" > "$path") 2>/dev/null; then
   echo 'unexpected successful invalid write' >&2
   exit 1
  fi
  actual=$(cat "$path")
  test "$actual" = "$before"
  printf 'refused,%s,%s\n' "$value" "$actual"
 done
 iteration=$((iteration+1))
done
printf '%s\n' "$original" > "$path"
test "$(cat "$path")" = "$original"
echo restored
