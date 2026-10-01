#!/bin/sh
set -eu

root=$(CDPATH= cd -- "$(dirname -- "$0")/../.." && pwd)
raw=${1:-"$root/results/m2-busybox-frontier-20261001"}
mkdir -p "$raw"
python3 "$root/experiments/m2-busybox-set/frontier.py" \
  --executed "$root/results/m2-busybox-set-20261001/executed-functions.tsv" \
  --census "$root/results/m2-whole-kernel-20261001/vmlinux" \
  --base-table "$root/experiments/p-planner/x86-asm-table.tsv" \
  --out "$raw" \
  --report "$root/experiments/m2-busybox-set/frontier.md"
