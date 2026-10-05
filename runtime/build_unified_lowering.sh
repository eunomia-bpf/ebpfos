#!/bin/sh
# Build retained C++ passes; no generated source, IR text or object repair.
set -eu
out=${1:-.build/r-unified/lowering}
mkdir -p "$out"
build() {
    source=$1
    name=$2
    shift 2
    nice -n 10 clang++ -fPIC -shared "$source" -o "$out/$name.so" \
        $(llvm-config --cxxflags --ldflags --libs core passes "$@") -Wl,-z,defs
}
build tools/componentizer/sections/pass.cpp sections
build tools/componentizer/imports/machine.cpp machine
build tools/componentizer/plan/x86_ir_pass.cpp lifter mc mcparser
build tools/componentizer/plan/loop_steps.cpp loops analysis
