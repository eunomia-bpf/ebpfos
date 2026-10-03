#!/usr/bin/env python3
"""Differential test for U's semantic machine-import lowering.

`imports/machine.cpp` (u-machine-imports) replaces exact x86 inline-asm forms
with IR.  This runs the original template natively in userspace and the
pass-lowered IR natively on the same random inputs, comparing the whole
result, so a mis-lowered machine operation is reported with its failing input.
"""
from pathlib import Path
import subprocess
import tempfile


ROOT = Path(__file__).resolve().parents[3]
SOURCE = ROOT / "tools/componentizer/imports/machine.cpp"
BODY = r'''
target datalayout = "e-m:e-p270:32:32-p271:32:32-p272:64:64-i64:64-i128:128-f80:128-n8:16:32:64-S128"
target triple = "x86_64-pc-linux-gnu"
define { i64, i64 } @lift_mul32(i64 %a, i64 %b) {
  %r = call { i64, i64 } asm "mull %edx", "={dx},=&{ax},1,0,~{dirflag},~{fpsr},~{flags}"(i64 %a, i64 %b)
  ret { i64, i64 } %r
}
!llvm.dbg.cu = !{!0}
!0 = distinct !DICompileUnit(language: DW_LANG_C99, file: !1, producer: "fixture", isOptimized: false, runtimeVersion: 0, emissionKind: FullDebug)
!1 = !DIFile(filename: "fixture.c", directory: "/")
!llvm.module.flags = !{!2, !3}
!2 = !{i32 2, !"Debug Info Version", i32 3}
!3 = !{i32 7, !"Dwarf Version", i32 5}
'''
HARNESS = r'''
#include <stdio.h>
typedef struct { unsigned long long hi, lo; } pair;
extern pair lift_mul32(unsigned long long, unsigned long long);
extern pair native_mul32(unsigned long long, unsigned long long);
static unsigned long long seed = 0x243f6a8885a308d3ULL;
static unsigned long long random_word(void) {
  seed ^= seed << 13; seed ^= seed >> 7; seed ^= seed << 17; return seed;
}
int main(void) {
  for (unsigned i = 0; i < 200000; ++i) {
    unsigned long long a = random_word(), b = random_word();
    pair L = lift_mul32(a, b), N = native_mul32(a, b);
    if (L.hi != N.hi || L.lo != N.lo) {
      fprintf(stderr, "mul32 mismatch: a=0x%016llx b=0x%016llx "
              "lift={0x%016llx,0x%016llx} native={0x%016llx,0x%016llx}\n",
              a, b, L.hi, L.lo, N.hi, N.lo);
      return 1;
    }
  }
  puts("1 machine-import template x 200000 inputs: match");
}
'''


def run(*args, **kwargs):
    subprocess.run([str(arg) for arg in args], check=True, **kwargs)


def main():
    with tempfile.TemporaryDirectory(prefix="machine-mul-") as folder:
        folder = Path(folder)
        plugin = folder / "machine.so"
        flags = subprocess.check_output(
            ["llvm-config", "--cxxflags", "--ldflags", "--libs", "core", "passes"],
            text=True).split()
        run("clang++", "-std=c++17", "-fPIC", "-shared", SOURCE, "-o", plugin,
            *flags, "-Wl,-z,defs")
        (folder / "input.ll").write_text(BODY)
        (folder / "native.ll").write_text(BODY.replace("@lift_", "@native_"))
        run("opt", "-load-pass-plugin=" + str(plugin),
            "-passes=u-machine-imports,verify", "-S", folder / "input.ll",
            "-o", folder / "lifted.ll")
        lowered = (folder / "lifted.ll").read_text()
        if ' asm "' in lowered:
            raise RuntimeError("mul32 template remained inline assembly")
        if "mul i64" not in lowered:
            raise RuntimeError("mul32 template was not lowered to a multiply")
        run("llc", "-mtriple=x86_64-pc-linux-gnu", "-filetype=obj",
            folder / "native.ll", "-o", folder / "native.o")
        run("llc", "-mtriple=x86_64-pc-linux-gnu", "-filetype=obj",
            folder / "lifted.ll", "-o", folder / "lifted.o")
        (folder / "harness.c").write_text(HARNESS)
        run("clang", "-O2", folder / "harness.c", folder / "native.o",
            folder / "lifted.o", "-o", folder / "compare")
        run(folder / "compare")


if __name__ == "__main__":
    main()
