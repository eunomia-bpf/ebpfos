#!/usr/bin/env python3
"""Differential for volatile register MOVs, including selected alternatives."""
from pathlib import Path
import os
import subprocess
import tempfile


ROOT = Path(__file__).resolve().parents[3]
BODY = r'''
target triple = "x86_64-pc-linux-gnu"
define i32 @lift_move32(i32 %x) {
  %v = call i32 asm sideeffect "movl $1,$0", "=r,r,~{dirflag},~{fpsr},~{flags}"(i32 %x)
  ret i32 %v
}
define i64 @lift_move64(i64 %x) {
  %v = call i64 asm sideeffect "movq $1,$0", "=r,r,~{dirflag},~{fpsr},~{flags}"(i64 %x)
  ret i64 %v
}
define i64 @lift_alternative() {
  %v = call i64 asm sideeffect "movq $2,$0", "=r,i,i,i,~{dirflag},~{fpsr},~{flags}"(i32 0, i64 140737488351232, i64 72057594037923840)
  ret i64 %v
}
'''
REJECTED = r'''
define i32 @volatile_arithmetic(i32 %x, i32 %old) {
  %v = call i32 asm sideeffect "addl $1,$0", "=r,r,0,~{dirflag},~{fpsr},~{flags}"(i32 %x, i32 %old)
  ret i32 %v
}
define i64 @memory_barrier(i64 %x) {
  %v = call i64 asm sideeffect "movq $1,$0", "=r,r,~{memory},~{dirflag},~{fpsr},~{flags}"(i64 %x)
  ret i64 %v
}
'''
HARNESS = r'''
#include <stdint.h>
#include <stdio.h>
extern uint32_t lift_move32(uint32_t), native_move32(uint32_t);
extern uint64_t lift_move64(uint64_t), native_move64(uint64_t);
extern uint64_t lift_alternative(void), native_alternative(void);
int main(void) {
  uint64_t x = 0;
  for (unsigned i = 0; i < 1024; ++i) {
    if (lift_move32(x) != native_move32(x) ||
        lift_move64(x) != native_move64(x)) return 1;
    x = x * UINT64_C(6364136223846793005) + 1;
  }
  const uint64_t edges[] = {0, UINT32_MAX, UINT64_MAX, UINT64_C(1) << 63};
  for (unsigned i = 0; i < sizeof(edges) / sizeof(edges[0]); ++i)
    if (lift_move32(edges[i]) != native_move32(edges[i]) ||
        lift_move64(edges[i]) != native_move64(edges[i])) return 1;
  if (lift_alternative() != native_alternative() ||
      lift_alternative() != UINT64_C(140737488351232)) return 1;
  puts("volatile MOV native differential: match");
}
'''


def run(*args, **kwargs):
    subprocess.run([str(arg) for arg in args], check=True, **kwargs)


def main():
    with tempfile.TemporaryDirectory(prefix="volatile-mov-") as directory:
        out = Path(directory)
        flags = subprocess.check_output(
            ["llvm-config", "--cxxflags", "--ldflags", "--libs",
             "core", "passes", "mc", "mcparser"], text=True).split()
        plugin = out / "pass.so"
        run("clang++", "-fPIC", "-shared",
            ROOT / "tools/componentizer/plan/x86_ir_pass.cpp",
            "-o", plugin, *flags, "-Wl,-z,defs")
        (out / "table.tsv").write_text("")
        env = {**os.environ, "P_X86_TABLE": str(out / "table.tsv")}
        for name, text in (("input", BODY), ("rejected", REJECTED)):
            (out / (name + ".ll")).write_text(text)
            run("opt", "-load-pass-plugin=" + str(plugin),
                "-passes=p-x86-lower,verify", "-S", out / (name + ".ll"),
                "-o", out / (name + "-lowered.ll"), env=env)
        assert " asm " not in (out / "input-lowered.ll").read_text()
        assert (out / "rejected-lowered.ll").read_text().count(" asm sideeffect ") == 2
        (out / "native.ll").write_text(BODY.replace("@lift_", "@native_"))
        for name in ("native", "input-lowered"):
            run("llc", "-mtriple=x86_64-pc-linux-gnu", "-filetype=obj",
                out / (name + ".ll"), "-o", out / (name + ".o"))
        run("llc", "-mtriple=bpf", "-mcpu=v3", "-filetype=obj",
            out / "input-lowered.ll", "-o", out / "bpf.o")
        (out / "harness.c").write_text(HARNESS)
        run("clang", "-O2", out / "harness.c", out / "native.o",
            out / "input-lowered.o", "-o", out / "compare")
        run(out / "compare")


if __name__ == "__main__":
    main()
