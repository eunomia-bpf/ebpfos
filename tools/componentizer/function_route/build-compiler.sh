#!/usr/bin/env bash
set -euo pipefail
root=$(cd "$(dirname "$0")/../../.." && pwd)
build=${1:?usage: build-compiler.sh BUILD-DIRECTORY [LIBBPF-BUILD-DIRECTORY]}
libbpf_build=${2:-"$root/.build/libbpf-syscall-probe/build"}
mkdir -p "$build"
for source in route_entry route_contracts route_native_abi route_slot route_publish route_binding route_globals; do
  clang++ -O2 -shared -fPIC $(llvm-config --cxxflags) -std=c++17 \
    -I "$root/kernel/tools/lib" -I "$root/tools/componentizer" "$root/tools/componentizer/function_route/$source.cpp" \
    -L "$libbpf_build" -lbpf -Wl,-rpath,"$(realpath "$libbpf_build")" \
    $(llvm-config --ldflags --system-libs --libs core passes) -o "$build/$source.so"
done
