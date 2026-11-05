from tests.compiler.run_case import case_directory
import shutil
from tests.toolchain import build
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
define void @lift_reg32(ptr align 4 %p, i32 %n) {
  call void asm sideeffect "movl $0,$1", "r,*m,~{memory},~{dirflag},~{fpsr},~{flags}"(i32 %n, ptr elementtype(i32) %p)
  ret void
}
define void @lift_reg64(ptr align 8 %p, i64 %n) {
  call void asm sideeffect "movq $0,$1", "r,*m,~{memory},~{dirflag},~{fpsr},~{flags}"(i64 %n, ptr elementtype(i64) %p)
  ret void
}
define void @lift_imm32(ptr align 4 %p) {
  call void asm sideeffect "movl $0,$1", "i,*m,~{dirflag},~{fpsr},~{flags}"(i32 42, ptr elementtype(i32) %p)
  ret void
}
define void @lift_imm64(ptr align 8 %p) {
  call void asm sideeffect "movq $0,$1", "i,*m,~{dirflag},~{fpsr},~{flags}"(i64 -42, ptr elementtype(i64) %p)
  ret void
}
define void @lift_out32(ptr align 4 %p, i32 %n) {
  call void asm sideeffect "movl $1,$0", "=*m,r,~{dirflag},~{fpsr},~{flags}"(ptr elementtype(i32) %p, i32 %n)
  ret void
}
define i32 @lift_tied32(ptr align 4 %p, i32 %n) {
  %v = call i32 asm sideeffect "movl $0, $1", "=r,=*m,i,0,*m,~{dirflag},~{fpsr},~{flags}"(ptr elementtype(i32) %p, i32 0, i32 %n, ptr elementtype(i32) %p)
  ret i32 %v
}
define i64 @lift_tied64(ptr align 8 %p, i64 %n) {
  %v = call i64 asm sideeffect "movq $0, $1", "=r,=*m,0,*m,~{dirflag},~{fpsr},~{flags}"(ptr elementtype(i64) %p, i64 %n, ptr elementtype(i64) %p)
  ret i64 %v
}
define i32 @lift_tied_imm32(ptr align 4 %p, i32 %n) {
  %v = call i32 asm sideeffect "movl $2, $1", "=r,=*m,i,0,*m,~{dirflag},~{fpsr},~{flags}"(ptr elementtype(i32) %p, i32 -42, i32 %n, ptr elementtype(i32) %p)
  ret i32 %v
}
define i64 @lift_tied_imm64(ptr align 8 %p, i64 %n) {
  %v = call i64 asm sideeffect "movq $2, $1", "=r,=*m,i,0,*m,~{dirflag},~{fpsr},~{flags}"(ptr elementtype(i64) %p, i64 42, i64 %n, ptr elementtype(i64) %p)
  ret i64 %v
}
'''
NEGATIVE_IR = r'''
target triple = "x86_64-pc-linux-gnu"
define void @segment(ptr %p, i32 %n) {
  call void asm sideeffect "movl $0,%fs:$1", "r,*m,~{dirflag},~{fpsr},~{flags}"(i32 %n, ptr elementtype(i32) %p)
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
define i32 @untied(ptr %p) {
  %v = call i32 asm sideeffect "movl $0, $1", "=r,=*m,~{dirflag},~{fpsr},~{flags}"(ptr elementtype(i32) %p)
  ret i32 %v
}
define i32 @distinct_memory(ptr %p, ptr %q, i32 %n) {
  %v = call i32 asm sideeffect "movl $0, $1", "=r,=*m,0,*m,~{dirflag},~{fpsr},~{flags}"(ptr elementtype(i32) %p, i32 %n, ptr elementtype(i32) %q)
  ret i32 %v
}
define i32 @width_mismatch(ptr %p, i32 %n) {
  %v = call i32 asm sideeffect "movl $0, $1", "=r,=*m,0,*m,~{dirflag},~{fpsr},~{flags}"(ptr elementtype(i64) %p, i32 %n, ptr elementtype(i64) %p)
  ret i32 %v
}
define i32 @unsupported_stream(ptr %p, i32 %n) {
  %v = call i32 asm sideeffect "movl $0, $1\0Aincl $0", "=r,=*m,0,*m,~{dirflag},~{fpsr},~{flags}"(ptr elementtype(i32) %p, i32 %n, ptr elementtype(i32) %p)
  ret i32 %v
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
extern u32 lift_tied32(u32 *, u32), native_tied32(u32 *, u32);
extern u64 lift_tied64(u64 *, u64), native_tied64(u64 *, u64);
extern u32 lift_tied_imm32(u32 *, u32), native_tied_imm32(u32 *, u32);
extern u64 lift_tied_imm64(u64 *, u64), native_tied_imm64(u64 *, u64);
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
    u32 left[3]={(u32)random_word(),(u32)random_word(),(u32)random_word()};
    u32 right[3]={left[0],left[1],left[2]};
    u32 v=lift_tied32(&left[1],m), w=native_tied32(&right[1],m);
    if(v!=w || v!=m || left[0]!=right[0] || left[1]!=right[1] || left[2]!=right[2]) return 6;
    v=lift_tied_imm32(&left[1],m); w=native_tied_imm32(&right[1],m);
    if(v!=w || v!=m || left[0]!=right[0] || left[1]!=right[1] || left[2]!=right[2]) return 7;
    u64 large[3]={random_word(),random_word(),random_word()};
    u64 other[3]={large[0],large[1],large[2]};
    a=lift_tied64(&large[1],n); b=native_tied64(&other[1],n);
    if(a!=b || a!=n || large[0]!=other[0] || large[1]!=other[1] || large[2]!=other[2]) return 8;
    a=lift_tied_imm64(&large[1],n); b=native_tied_imm64(&other[1],n);
    if(a!=b || a!=n || large[0]!=other[0] || large[1]!=other[1] || large[2]!=other[2]) return 9;
  }
  puts("memory MOV32/MOV64: 900000 native comparisons; tied return and adjacent memory match");
}
'''


def run(*args, **kwargs):
    subprocess.run([str(arg) for arg in args], check=True, **kwargs)


def main():
    with case_directory() as directory:
        out = Path(directory)
        flags = subprocess.check_output(
            ["llvm-config", "--cxxflags", "--ldflags", "--libs",
             "core", "passes", "mc", "mcparser"], text=True).split()
        shutil.copy2(build('plan/x86_ir_pass.cpp', plugin=True), out / 'pass.so')
        (out / "native.ll").write_text(IR.replace("@lift_", "@native_"))
        (out / "input.ll").write_text(IR)
        (out / "table.tsv").write_text("")
        subprocess.run([str(arg) for arg in ('llc', '-mtriple=x86_64-pc-linux-gnu', '-filetype=obj', out / 'native.ll', '-o', out / 'native.o')], check=True)
        subprocess.run([str(arg) for arg in ('opt', '-load-pass-plugin=' + str(out / 'pass.so'), '-passes=p-x86-lower,verify', '-S', out / 'input.ll', '-o', out / 'lifted.ll')], check=True, env=dict(os.environ, P_X86_TABLE=str(out / 'table.tsv')))
        lifted = (out / "lifted.ll").read_text()
        if (lifted.count('asm sideeffect "", "~{memory}"') != 4 or
                'asm sideeffect "mov' in lifted):
            raise RuntimeError("a memory MOV fixture remained inline assembly")
        (out / "negative.ll").write_text(NEGATIVE_IR)
        subprocess.run([str(arg) for arg in ('opt', '-load-pass-plugin=' + str(out / 'pass.so'), '-passes=p-x86-lower,verify', '-S', out / 'negative.ll', '-o', out / 'negative-lifted.ll')], check=True, env=dict(os.environ, P_X86_TABLE=str(out / 'table.tsv')))
        if (out / "negative-lifted.ll").read_text().count(" asm ") != 3:
            raise RuntimeError("a guarded memory MOV form was lifted")
        subprocess.run([str(arg) for arg in ('llc', '-mtriple=x86_64-pc-linux-gnu', '-filetype=obj', out / 'lifted.ll', '-o', out / 'lifted.o')], check=True)
        subprocess.run([str(arg) for arg in ('llc', '-mtriple=bpf', '-mcpu=v3', '-filetype=obj', out / 'lifted.ll', '-o', out / 'lifted-bpf.o')], check=True)
        (out / "harness.c").write_text(HARNESS)
        subprocess.run([str(arg) for arg in ('clang', '-O2', out / 'harness.c', out / 'native.o', out / 'lifted.o', '-o', out / 'compare')], check=True)
        subprocess.run([str(arg) for arg in (out / 'compare',)], check=True)
