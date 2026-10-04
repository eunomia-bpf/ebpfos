#!/usr/bin/env python3
"""Compare native x86 memory RMW with the MC-lifted volatile load/store."""
from pathlib import Path
import os
import subprocess
import tempfile

ROOT = Path(__file__).resolve().parents[3]
SOURCE = ROOT / "tools/componentizer/plan/x86_ir_pass.cpp"
IR = r'''
target triple = "x86_64-pc-linux-gnu"
define void @lift_add64(ptr %p, i64 %n) {
  call void asm sideeffect "addq $1,$0", "=*m,ir,*m,~{dirflag},~{fpsr},~{flags}"(ptr elementtype(i64) %p, i64 %n, ptr elementtype(i64) %p)
  ret void
}
define void @lift_sub64(ptr %p, i64 %n) {
  call void asm sideeffect "subq $1,$0", "=*m,ir,*m,~{dirflag},~{fpsr},~{flags}"(ptr elementtype(i64) %p, i64 %n, ptr elementtype(i64) %p)
  ret void
}
define void @lift_inc64(ptr %p) {
  call void asm sideeffect "incq $0", "=*m,*m,~{dirflag},~{fpsr},~{flags}"(ptr elementtype(i64) %p, ptr elementtype(i64) %p)
  ret void
}
define void @lift_dec64(ptr %p) {
  call void asm sideeffect "decq $0", "=*m,*m,~{dirflag},~{fpsr},~{flags}"(ptr elementtype(i64) %p, ptr elementtype(i64) %p)
  ret void
}
define void @lift_add64_imm(ptr %p) {
  call void asm sideeffect "addq $1,$0", "=*m,ir,*m,~{dirflag},~{fpsr},~{flags}"(ptr elementtype(i64) %p, i64 7, ptr elementtype(i64) %p)
  ret void
}
define void @lift_sub64_imm(ptr %p) {
  call void asm sideeffect "subq $1,$0", "=*m,ir,*m,~{dirflag},~{fpsr},~{flags}"(ptr elementtype(i64) %p, i64 -7, ptr elementtype(i64) %p)
  ret void
}
define void @lift_add32(ptr %p, i32 %n) {
  call void asm sideeffect "addl $1,$0", "=*m,ir,*m,~{dirflag},~{fpsr},~{flags}"(ptr elementtype(i32) %p, i32 %n, ptr elementtype(i32) %p)
  ret void
}
define void @lift_sub32(ptr %p, i32 %n) {
  call void asm sideeffect "subl $1,$0", "=*m,ir,*m,~{dirflag},~{fpsr},~{flags}"(ptr elementtype(i32) %p, i32 %n, ptr elementtype(i32) %p)
  ret void
}
define void @lift_inc32(ptr %p) {
  call void asm sideeffect "incl $0", "=*m,*m,~{dirflag},~{fpsr},~{flags}"(ptr elementtype(i32) %p, ptr elementtype(i32) %p)
  ret void
}
define void @lift_dec32(ptr %p) {
  call void asm sideeffect "decl $0", "=*m,*m,~{dirflag},~{fpsr},~{flags}"(ptr elementtype(i32) %p, ptr elementtype(i32) %p)
  ret void
}
'''
NEGATIVE_IR = r'''
target triple = "x86_64-pc-linux-gnu"
define void @different_memory(ptr %write, ptr %read, i64 %n) {
  call void asm sideeffect "addq $1,$0", "=*m,ir,*m,~{dirflag},~{fpsr},~{flags}"(ptr elementtype(i64) %write, i64 %n, ptr elementtype(i64) %read)
  ret void
}
define void @locked_memory(ptr %p, i64 %n) {
  call void asm sideeffect "lock addq $1,$0", "=*m,ir,*m,~{dirflag},~{fpsr},~{flags}"(ptr elementtype(i64) %p, i64 %n, ptr elementtype(i64) %p)
  ret void
}
define void @segment_memory(ptr %p, i64 %n) {
  call void asm sideeffect "addq $1,%gs:$0", "=*m,ir,*m,~{dirflag},~{fpsr},~{flags}"(ptr elementtype(i64) %p, i64 %n, ptr elementtype(i64) %p)
  ret void
}
define void @memory_clobber(ptr %p, i64 %n) {
  call void asm sideeffect "addq $1,$0", "=*m,ir,*m,~{memory},~{dirflag},~{fpsr},~{flags}"(ptr elementtype(i64) %p, i64 %n, ptr elementtype(i64) %p)
  ret void
}
'''
HARNESS = r'''
#include <stdio.h>
typedef unsigned long long u64;
typedef unsigned u32;
#define DECL64(name) extern void lift_##name(u64 *), native_##name(u64 *);
#define DECL64N(name) extern void lift_##name(u64 *, u64), native_##name(u64 *, u64);
#define DECL32(name) extern void lift_##name(u32 *), native_##name(u32 *);
#define DECL32N(name) extern void lift_##name(u32 *, u32), native_##name(u32 *, u32);
DECL64N(add64) DECL64N(sub64) DECL64(inc64) DECL64(dec64)
DECL64(add64_imm) DECL64(sub64_imm)
DECL32N(add32) DECL32N(sub32) DECL32(inc32) DECL32(dec32)
static u64 seed = 0x31a68c9de4b72f05ULL;
static u64 random_word(void) {
  seed ^= seed << 13; seed ^= seed >> 7; seed ^= seed << 17; return seed;
}
#define CHECK64(name, number) do { u64 a=initial, b=initial; \
  lift_##name(&a, number); native_##name(&b, number); \
  if (a!=b) { fprintf(stderr,#name" mismatch at %u\n",i); return 1; } } while (0)
#define CHECK64_ONE(name) do { u64 a=initial, b=initial; \
  lift_##name(&a); native_##name(&b); \
  if (a!=b) { fprintf(stderr,#name" mismatch at %u\n",i); return 1; } } while (0)
#define CHECK32(name, number) do { u32 a=(u32)initial, b=(u32)initial; \
  lift_##name(&a, (u32)number); native_##name(&b, (u32)number); \
  if (a!=b) { fprintf(stderr,#name" mismatch at %u\n",i); return 1; } } while (0)
#define CHECK32_ONE(name) do { u32 a=(u32)initial, b=(u32)initial; \
  lift_##name(&a); native_##name(&b); \
  if (a!=b) { fprintf(stderr,#name" mismatch at %u\n",i); return 1; } } while (0)
int main(void) {
  for (unsigned i=0; i<100000; ++i) {
    u64 initial=random_word(), number=random_word();
    CHECK64(add64, number); CHECK64(sub64, number);
    CHECK64_ONE(inc64); CHECK64_ONE(dec64);
    CHECK64_ONE(add64_imm); CHECK64_ONE(sub64_imm);
    CHECK32(add32, number); CHECK32(sub32, number);
    CHECK32_ONE(inc32); CHECK32_ONE(dec32);
  }
  puts("memory ADD/SUB/INC/DEC 32/64: 100000 native differential inputs each");
}
'''


def run(*argv, **kwargs):
    subprocess.run([str(arg) for arg in argv], check=True, **kwargs)


def main():
    with tempfile.TemporaryDirectory(prefix="asm-memory-rmw-") as directory:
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
        if ' asm ' in (out / "lifted.ll").read_text():
            raise RuntimeError("a memory RMW fixture remained inline assembly")
        (out / "negative.ll").write_text(NEGATIVE_IR)
        run("opt", "-load-pass-plugin=" + str(out / "pass.so"),
            "-passes=p-x86-lower,verify", "-S", out / "negative.ll", "-o",
            out / "negative-lifted.ll",
            env=dict(os.environ, P_X86_TABLE=str(out / "table.tsv")))
        negative = (out / "negative-lifted.ll").read_text()
        if negative.count(' asm ') != 3 or \
                'define void @segment_memory' not in negative or \
                'inttoptr (i64 154 to ptr)' not in negative:
            raise RuntimeError("a guarded memory RMW form was lifted")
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
