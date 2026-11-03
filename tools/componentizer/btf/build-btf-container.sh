# Sourced by tools/compiler.py; arguments and $0 retain the original recipe.
compiler_command() {
# SPDX-License-Identifier: GPL-2.0-only
set -eu
root=$(CDPATH='' cd -- "$(dirname -- "$0")/../../.." && pwd)
build=${1:?usage: build-btf-container.sh BUILD-DIRECTORY [LIBBPF-BUILD-DIRECTORY]}
libbpf_build=${2:-"$root/.build/libbpf-syscall-probe/build"}
mkdir -p "$build"
clang++ -O2 -shared -fPIC $(llvm-config --cxxflags) -std=c++17 \
  -I "$root/kernel/tools/lib" "$root/tools/componentizer/btf_container_pass.cpp" \
  -L "$libbpf_build" -lbpf -Wl,-rpath,"$(realpath "$libbpf_build")" \
  $(llvm-config --ldflags --system-libs --libs core passes) \
  -Wl,-z,defs -o "$build/container-reads.so"
}
