#!/usr/bin/env python3
"""Differentially check MC-lifted ordinary x86 memory stores."""
from pathlib import Path
import os
import subprocess
import tempfile

ROOT = Path(__file__).resolve().parents[3]
SOURCE = ROOT / "tools/componentizer/plan/x86_ir_pass.cpp"
IR = r'''
target triple = "x86_64-pc-linux-gnu"
define void @lift_reg32(ptr %p, i32 %n) {
  call void asm sideeffect "movl $0,$1", "r,*m,~{memory},~{dirflag},~{fpsr},~{flags}"(i32 %n, ptr elementtype(i32) %p)
  ret void
}
define void @lift_reg64(ptr %p, i64 %n) {
  call void asm sideeffect "movq $0,$1", "r,*m,~{memory},~{dirflag},~{fpsr},~{flags}"(i64 %n, ptr elementtype(i64) %p)
  ret void
}
define void @lift_imm32(ptr %p) {
  call void asm sideeffect "movl $0,$1", "i,*m,~{dirflag},~{fpsr},~{flags}"(i32 42, ptr elementtype(i32) %p)
  ret void
}
define void @lift_imm64(ptr %p) {
  call void asm sideeffect "movq $0,$1", "i,*m,~{dirflag},~{fpsr},~{flags}"(i64 -42, ptr elementtype(i64) %p)
  ret void
}
define void @lift_out32(ptr %p, i32 %n) {
  call void asm sideeffect "movl $1,$0", "=*m,r,~{dirflag},~{fpsr},~{flags}"(ptr elementtype(i32) %p, i32 %n)
  ret void
}
'''
NEGATIVE_IR = r'''
target triple = "x86_64-pc-linux-gnu"
define void @segment(ptr %p, i32 %n) {
  call void asm sideeffect "movl $0,%gs:$1", "r,*m,~{dirflag},~{fpsr},~{flags}"(i32 %n, ptr elementtype(i32) %p)
  ret void
}
define void @locked(ptr %p, i32 %n) {
  call void asm sideeffect "lock movl $0,$1", "r,*m,~{dirflag},~{fpsr},~{flags}"(i32 %n, ptr elementtype(i32) %p)
  ret void
}
define void @section(ptr %p, i32 %n) {
  call void asm sideeffect ".pushsection .discard.foo\0Amovl $0,$1\0A.popsection", "r,*m,~{dirflag},~{fpsr},~{flags}"(i32 %n, ptr elementtype(i32) %p)
  ret void
}
'''
HARNESS = r'''
#include <stdio.h>
typedef unsigned long long u64;
typedef unsigned u32;
extern void lift_reg32(u32 *, u32), native_reg32(u32 *, u32);
extern void lift_reg64(u64 *, u64), native_reg64(u64 *, u64);
extern void lift_imm32(u32 *), native_imm32(u32 *);
extern void lift_imm64(u64 *), native_imm64(u64 *);
extern void lift_out32(u32 *, u32), native_out32(u32 *, u32);
static u64 seed = 0x7491e2b32a730991ULL;
static u64 random_word(void) {
  seed ^= seed << 13; seed ^= seed >> 7; seed ^= seed << 17; return seed;
}
int main(void) {
  for (unsigned i=0; i<100000; ++i) {
    u64 a=random_word(), b=a, n=random_word();
    lift_reg64(&a,n); native_reg64(&b,n); if(a!=b) return 1;
    a=random_word(); b=a;
    lift_imm64(&a); native_imm64(&b); if(a!=b) return 2;
    u32 x=(u32)random_word(), y=x, m=(u32)random_word();
    lift_reg32(&x,m); native_reg32(&y,m); if(x!=y) return 3;
    x=(u32)random_word(); y=x;
    lift_imm32(&x); native_imm32(&y); if(x!=y) return 4;
    x=(u32)random_word(); y=x;
    lift_out32(&x,m); native_out32(&y,m); if(x!=y) return 5;
  }
  puts("memory MOV32/MOV64 register, immediate, output: 100000 inputs each");
}
'''


def run(*args, **kwargs):
    subprocess.run([str(arg) for arg in args], check=True, **kwargs)


def main():
    with tempfile.TemporaryDirectory(prefix="asm-memory-move-") as directory:
        out = Path(directory)
        flags = subprocess.check_output(
            ["llvm-config", "--cxxflags", "--ldflags", "--libs",
             "core", "passes", "mc", "mcparser"], text=True).split()
        run("clang++", "-fPIC", "-shared", SOURCE, "-o", out / "pass.so",
            *flags, "-Wl,-z,defs")
        (out / "native.ll").write_text(IR.replace("@lift_", "@native_"))
        (out / "input.ll").write_text(IR)
        (out / "table.tsv").write_text("")
        run("llc", "-mtriple=x86_64-pc-linux-gnu", "-filetype=obj",
            out / "native.ll", "-o", out / "native.o")
        run("opt", "-load-pass-plugin=" + str(out / "pass.so"),
            "-passes=p-x86-lower,verify", "-S", out / "input.ll", "-o",
            out / "lifted.ll", env=dict(os.environ, P_X86_TABLE=str(out / "table.tsv")))
        lifted = (out / "lifted.ll").read_text()
        if (lifted.count('asm sideeffect "", "~{memory}"') != 4 or
                'asm sideeffect "mov' in lifted):
            raise RuntimeError("a memory MOV fixture remained inline assembly")
        (out / "negative.ll").write_text(NEGATIVE_IR)
        run("opt", "-load-pass-plugin=" + str(out / "pass.so"),
            "-passes=p-x86-lower,verify", "-S", out / "negative.ll", "-o",
            out / "negative-lifted.ll",
            env=dict(os.environ, P_X86_TABLE=str(out / "table.tsv")))
        if (out / "negative-lifted.ll").read_text().count(" asm ") != 3:
            raise RuntimeError("a guarded memory MOV form was lifted")
        run("llc", "-mtriple=x86_64-pc-linux-gnu", "-filetype=obj",
            out / "lifted.ll", "-o", out / "lifted.o")
        run("llc", "-mtriple=bpf", "-mcpu=v3", "-filetype=obj",
            out / "lifted.ll", "-o", out / "lifted-bpf.o")
        (out / "harness.c").write_text(HARNESS)
        run("clang", "-O2", out / "harness.c", out / "native.o",
            out / "lifted.o", "-o", out / "compare")
        run(out / "compare")


if __name__ == "__main__":
    main()
