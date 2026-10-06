#!/bin/sh
# SPDX-License-Identifier: GPL-2.0-only
set -eu
root=$(CDPATH='' cd -- "$(dirname -- "$0")/../.." && pwd)
build=${1:?usage: build-native-pointer-reads.sh BUILD-DIRECTORY [LIBBPF-BUILD-DIRECTORY]}
libbpf_build=${2:-"$root/.build/libbpf-syscall-probe/build"}
mkdir -p "$build"
clang++ -O2 -shared -fPIC $(llvm-config --cxxflags) -std=c++17 \
  -I "$root/kernel/tools/lib" "$root/experiments/v-verifier/native_pointer_reads.cpp" \
  -L "$libbpf_build" -lbpf -Wl,-rpath,"$(realpath "$libbpf_build")" \
  $(llvm-config --ldflags --system-libs --libs core passes) \
  -Wl,-z,defs -o "$build/native-pointer-reads.so"
