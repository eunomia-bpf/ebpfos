#!/bin/sh
set -eu
root=$(CDPATH='' cd -- "$(dirname -- "$0")/../.." && pwd)
source=$(realpath "${1:?kernel source snapshot required}")
build=$(realpath "${2:?existing minimal kernel output required}")
bpftool=$(realpath "${3:?bpftool executable required}")
shift 3
test "$#" -gt 0
bench=$root/.build/tools/s-kernel-bench
mkdir -p "$bench"
python3 "$root/experiments/s-composed-perf/generate-bench.py" --vmlinux "$build/vmlinux" \
  --bpftool "$bpftool" --out "$bench/s-bench.c" "$@"
printf '%s\n' 'obj-y := s-bench.o' "ccflags-y := -I$root/experiments/s-composed-perf" > "$bench/Makefile"
make -C "$source" O="$build" LLVM=1 M="$bench" s-bench.o > "$bench/build.log" 2>&1
# The existing minimal x86 variant's archive list; override for other builds.
objects=${S_KERNEL_LINK_OBJECTS:-'built-in.a lib/lib.a arch/x86/lib/lib.a'}
make -C "$source" O="$build" LLVM=1 -j4 \
  KBUILD_VMLINUX_OBJS="$objects $bench/s-bench.o" bzImage > "$bench/image-build.log" 2>&1
