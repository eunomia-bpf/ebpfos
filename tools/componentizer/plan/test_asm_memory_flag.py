#!/usr/bin/env python3
"""Compare MC-lifted memory arithmetic flags with native x86 asm."""
from pathlib import Path
import os
import subprocess
import tempfile

ROOT = Path(__file__).resolve().parents[3]
SOURCE = ROOT / "tools/componentizer/plan/x86_ir_pass.cpp"
IR = r'''
target triple = "x86_64-pc-linux-gnu"
define i8 @lift_add64(ptr %p, i64 %n) {
  %s = call i8 asm sideeffect " addq  $2, $0", "=*m,={@ccs},er,*m,~{memory},~{dirflag},~{fpsr},~{flags}"(ptr elementtype(i64) %p, i64 %n, ptr elementtype(i64) %p)
  ret i8 %s
}
define i8 @lift_add32(ptr %p, i32 %n) {
  %s = call i8 asm sideeffect "addl $2,$0", "=*m,={@ccs},er,*m,~{memory},~{dirflag},~{fpsr},~{flags}"(ptr elementtype(i32) %p, i32 %n, ptr elementtype(i32) %p)
  ret i8 %s
}
define i8 @lift_sub64(ptr %p, i64 %n) {
  %s = call i8 asm sideeffect "subq $2,$0", "=*m,={@ccs},er,*m,~{memory},~{dirflag},~{fpsr},~{flags}"(ptr elementtype(i64) %p, i64 %n, ptr elementtype(i64) %p)
  ret i8 %s
}
define i8 @lift_add64_imm(ptr %p) {
  %s = call i8 asm sideeffect "addq $2,$0", "=*m,={@ccs},ir,*m,~{memory},~{dirflag},~{fpsr},~{flags}"(ptr elementtype(i64) %p, i64 7, ptr elementtype(i64) %p)
  ret i8 %s
}
define i8 @lift_add64_zero(ptr %p, i64 %n) {
  %s = call i8 asm sideeffect "addq $2,$0", "=*m,={@ccz},er,*m,~{memory},~{dirflag},~{fpsr},~{flags}"(ptr elementtype(i64) %p, i64 %n, ptr elementtype(i64) %p)
  ret i8 %s
}
'''
NEGATIVE_IR = r'''
target triple = "x86_64-pc-linux-gnu"
define i8 @different_memory(ptr %write, ptr %read, i64 %n) {
  %s = call i8 asm sideeffect "addq $2,$0", "=*m,={@ccs},er,*m,~{memory},~{dirflag},~{fpsr},~{flags}"(ptr elementtype(i64) %write, i64 %n, ptr elementtype(i64) %read)
  ret i8 %s
}
define i8 @locked_memory(ptr %p, i64 %n) {
  %s = call i8 asm sideeffect "lock addq $2,$0", "=*m,={@ccs},er,*m,~{memory},~{dirflag},~{fpsr},~{flags}"(ptr elementtype(i64) %p, i64 %n, ptr elementtype(i64) %p)
  ret i8 %s
}
define i8 @carry_flag(ptr %p, i64 %n) {
  %s = call i8 asm sideeffect "addq $2,$0", "=*m,={@ccc},er,*m,~{memory},~{dirflag},~{fpsr},~{flags}"(ptr elementtype(i64) %p, i64 %n, ptr elementtype(i64) %p)
  ret i8 %s
}
'''
HARNESS = r'''
#include <stdio.h>
typedef unsigned long long u64;
typedef unsigned u32;
extern unsigned char lift_add64(u64 *, u64), native_add64(u64 *, u64);
extern unsigned char lift_add32(u32 *, u32), native_add32(u32 *, u32);
extern unsigned char lift_sub64(u64 *, u64), native_sub64(u64 *, u64);
extern unsigned char lift_add64_imm(u64 *), native_add64_imm(u64 *);
extern unsigned char lift_add64_zero(u64 *, u64), native_add64_zero(u64 *, u64);
static u64 seed = 0xd5127ab1e64c390fULL;
static u64 random_word(void) {
  seed ^= seed << 13; seed ^= seed >> 7; seed ^= seed << 17; return seed;
}
int main(void) {
  for (unsigned i=0; i<100000; ++i) {
    u64 a=random_word(), b=a, n=random_word();
    unsigned char x=lift_add64(&a,n), y=native_add64(&b,n);
    if(a!=b || x!=y) { fprintf(stderr,"add64 %u\n",i); return 1; }
    a=random_word(); b=a;
    x=lift_sub64(&a,n); y=native_sub64(&b,n);
    if(a!=b || x!=y) { fprintf(stderr,"sub64 %u\n",i); return 2; }
    a=random_word(); b=a;
    x=lift_add64_imm(&a); y=native_add64_imm(&b);
    if(a!=b || x!=y) { fprintf(stderr,"add64_imm %u\n",i); return 3; }
    a=random_word(); b=a;
    u64 zero_delta = i == 0 ? -a : n;
    x=lift_add64_zero(&a,zero_delta); y=native_add64_zero(&b,zero_delta);
    if(a!=b || x!=y) { fprintf(stderr,"add64_zero %u\n",i); return 5; }
    u32 c=(u32)random_word(), d=c, m=(u32)random_word();
    x=lift_add32(&c,m); y=native_add32(&d,m);
    if(c!=d || x!=y) { fprintf(stderr,"add32 %u\n",i); return 4; }
  }
  puts("memory ADD/SUB sign and zero flags 32/64: 100000 native differential inputs each");
}
'''


def run(*args, **kwargs):
    subprocess.run([str(arg) for arg in args], check=True, **kwargs)


def main():
    with tempfile.TemporaryDirectory(prefix="asm-memory-flag-") as directory:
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
        if (lifted.count('asm sideeffect "", "~{memory}"') != 10 or
            'asm sideeffect "add' in lifted or
            'asm sideeffect " add' in lifted or
            'asm sideeffect "sub' in lifted):
            raise RuntimeError("a memory sign-flag fixture remained inline asm")
        (out / "negative.ll").write_text(NEGATIVE_IR)
        run("opt", "-load-pass-plugin=" + str(out / "pass.so"),
            "-passes=p-x86-lower,verify", "-S", out / "negative.ll", "-o",
            out / "negative-lifted.ll",
            env=dict(os.environ, P_X86_TABLE=str(out / "table.tsv")))
        if (out / "negative-lifted.ll").read_text().count(" asm ") != 3:
            raise RuntimeError("a guarded memory-flag form was lifted")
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
