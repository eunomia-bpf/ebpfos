from tests.compiler.ir import nonempty_assembly
from tests.compiler.run_case import case_directory
import shutil
from tests.toolchain import build
#!/usr/bin/env python3
"""Compare native x86 CMPXCHG with MC-lifted LLVM IR on matched memory."""
from pathlib import Path
import os
import subprocess
import tempfile

ROOT = Path(__file__).resolve().parents[3]
SOURCE = ROOT / "tools/componentizer/plan/x86_ir_pass.cpp"
IR = r'''
target triple = "x86_64-pc-linux-gnu"
define i64 @lift_cmpxchg64_flag(ptr align 8 %p, i64 %desired, i64 %expected, ptr %flag) {
  %v = call { i8, i64 } asm sideeffect "cmpxchgq $3, $1", "={@ccz},=*m,={ax},r,*m,2,~{memory},~{dirflag},~{fpsr},~{flags}"(ptr elementtype(i64) %p, i64 %desired, ptr elementtype(i64) %p, i64 %expected)
  %ok = extractvalue { i8, i64 } %v, 0
  store i8 %ok, ptr %flag
  %old = extractvalue { i8, i64 } %v, 1
  ret i64 %old
}
define i64 @lift_cmpxchg64_old(ptr align 8 %p, i64 %desired, i64 %expected) {
  %v = call i64 asm sideeffect "cmpxchgq $2, $1", "={ax},=*m,r,0,*m,~{memory},~{dirflag},~{fpsr},~{flags}"(ptr elementtype(i64) %p, i64 %desired, i64 %expected, ptr elementtype(i64) %p)
  ret i64 %v
}
define i64 @lift_cmpxchg64_old_locked(ptr align 8 %p, i64 %desired, i64 %expected) {
  %v = call i64 asm sideeffect ".pushsection .smp_locks,\22a\22\0A.balign 4\0A.long 671f - .\0A.popsection\0A671:\0A\09lock cmpxchgq $2, $1", "={ax},=*m,r,0,*m,~{memory},~{dirflag},~{fpsr},~{flags}"(ptr elementtype(i64) %p, i64 %desired, i64 %expected, ptr elementtype(i64) %p)
  ret i64 %v
}
define i64 @lift_cmpxchg64_flag_locked(ptr align 8 %p, i64 %desired, i64 %expected, ptr %flag) {
  %v = call { i8, i64 } asm sideeffect "lock cmpxchgq $3, $1", "={@ccz},=*m,={ax},r,*m,2,~{memory},~{dirflag},~{fpsr},~{flags}"(ptr elementtype(i64) %p, i64 %desired, ptr elementtype(i64) %p, i64 %expected)
  %ok = extractvalue { i8, i64 } %v, 0
  store i8 %ok, ptr %flag
  %old = extractvalue { i8, i64 } %v, 1
  ret i64 %old
}
define i32 @lift_cmpxchg32_flag(ptr align 4 %p, i32 %desired, i32 %expected, ptr %flag) {
  %v = call { i8, i32 } asm sideeffect "cmpxchgl $3, $1", "={@ccz},=*m,={ax},r,*m,2,~{memory},~{dirflag},~{fpsr},~{flags}"(ptr elementtype(i32) %p, i32 %desired, ptr elementtype(i32) %p, i32 %expected)
  %ok = extractvalue { i8, i32 } %v, 0
  store i8 %ok, ptr %flag
  %old = extractvalue { i8, i32 } %v, 1
  ret i32 %old
}
define i32 @lift_cmpxchg32_old(ptr align 4 %p, i32 %desired, i32 %expected) {
  %v = call i32 asm sideeffect "cmpxchgl $2, $1", "={ax},=*m,r,0,*m,~{memory},~{dirflag},~{fpsr},~{flags}"(ptr elementtype(i32) %p, i32 %desired, i32 %expected, ptr elementtype(i32) %p)
  ret i32 %v
}
'''
# Without a matching local descriptor, unlocked forms must stay unbound.
# This host control exercises LOCK lowering; local effects execute in KVM.
IR = IR.replace('"cmpxchg', '"lock cmpxchg')
NEGATIVE_IR = r'''
target triple = "x86_64-pc-linux-gnu"
define i64 @different_memory(ptr %write, ptr %read, i64 %desired, i64 %expected) {
  %v = call i64 asm sideeffect "cmpxchgq $2, $1", "={ax},=*m,r,0,*m,~{memory},~{dirflag},~{fpsr},~{flags}"(ptr elementtype(i64) %write, i64 %desired, i64 %expected, ptr elementtype(i64) %read)
  ret i64 %v
}
define i64 @unknown_clobber(ptr %p, i64 %desired, i64 %expected) {
  %v = call i64 asm sideeffect "cmpxchgq $2, $1", "={ax},=*m,r,0,*m,~{r14},~{memory},~{dirflag},~{fpsr},~{flags}"(ptr elementtype(i64) %p, i64 %desired, i64 %expected, ptr elementtype(i64) %p)
  ret i64 %v
}
define i64 @unbound_local64(ptr align 8 %p, i64 %desired, i64 %expected) {
  %v = call i64 asm sideeffect "cmpxchgq $2, $1", "={ax},=*m,r,0,*m,~{memory},~{dirflag},~{fpsr},~{flags}"(ptr elementtype(i64) %p, i64 %desired, i64 %expected, ptr elementtype(i64) %p)
  ret i64 %v
}
define i32 @unbound_local32(ptr align 4 %p, i32 %desired, i32 %expected) {
  %v = call i32 asm sideeffect "cmpxchgl $2, $1", "={ax},=*m,r,0,*m,~{memory},~{dirflag},~{fpsr},~{flags}"(ptr elementtype(i32) %p, i32 %desired, i32 %expected, ptr elementtype(i32) %p)
  ret i32 %v
}
'''
HARNESS = r'''
#include <stdio.h>
typedef unsigned long long u64;
typedef unsigned u32;
extern u64 lift_cmpxchg64_flag(u64 *, u64, u64, unsigned char *);
extern u64 native_cmpxchg64_flag(u64 *, u64, u64, unsigned char *);
extern u64 lift_cmpxchg64_old(u64 *, u64, u64);
extern u64 native_cmpxchg64_old(u64 *, u64, u64);
extern u64 lift_cmpxchg64_old_locked(u64 *, u64, u64);
extern u64 native_cmpxchg64_old_locked(u64 *, u64, u64);
extern u64 lift_cmpxchg64_flag_locked(u64 *, u64, u64, unsigned char *);
extern u64 native_cmpxchg64_flag_locked(u64 *, u64, u64, unsigned char *);
extern u32 lift_cmpxchg32_flag(u32 *, u32, u32, unsigned char *);
extern u32 native_cmpxchg32_flag(u32 *, u32, u32, unsigned char *);
extern u32 lift_cmpxchg32_old(u32 *, u32, u32);
extern u32 native_cmpxchg32_old(u32 *, u32, u32);
static u64 seed = 0x31a68c9de4b72f05ULL;
static u64 random_word(void) {
  seed ^= seed << 13; seed ^= seed >> 7; seed ^= seed << 17; return seed;
}
int main(void) {
  for (unsigned i = 0; i < 100000; ++i) {
    u64 initial = random_word();
    u64 expected = (i & 1) ? initial : random_word();
    u64 desired = random_word();
    u64 left = initial, right = initial;
    unsigned char left_ok = 0, right_ok = 0;
    u64 left_old = lift_cmpxchg64_flag(&left, desired, expected, &left_ok);
    u64 right_old = native_cmpxchg64_flag(&right, desired, expected, &right_ok);
    if (left_ok != right_ok || left_old != right_old || left != right) {
      fprintf(stderr, "CMPXCHG64rm flag mismatch at %u\n", i); return 1;
    }
    left = right = initial;
    left_old = lift_cmpxchg64_old(&left, desired, expected);
    right_old = native_cmpxchg64_old(&right, desired, expected);
    if (left_old != right_old || left != right) {
      fprintf(stderr, "CMPXCHG64rm old mismatch at %u\n", i); return 1;
    }
    left = right = initial;
    left_old = lift_cmpxchg64_old_locked(&left, desired, expected);
    right_old = native_cmpxchg64_old_locked(&right, desired, expected);
    if (left_old != right_old || left != right) {
      fprintf(stderr, "CMPXCHG64rm locked old mismatch at %u\n", i); return 1;
    }
    left = right = initial; left_ok = right_ok = 0;
    left_old = lift_cmpxchg64_flag_locked(&left, desired, expected, &left_ok);
    right_old = native_cmpxchg64_flag_locked(&right, desired, expected, &right_ok);
    if (left_ok != right_ok || left_old != right_old || left != right) {
      fprintf(stderr, "CMPXCHG64rm locked flag mismatch at %u\n", i); return 1;
    }
    u32 initial32 = (u32)random_word();
    u32 expected32 = (i & 1) ? initial32 : (u32)random_word();
    u32 desired32 = (u32)random_word();
    u32 left32 = initial32, right32 = initial32;
    left_ok = right_ok = 0;
    u32 left_old32 = lift_cmpxchg32_flag(&left32, desired32, expected32, &left_ok);
    u32 right_old32 = native_cmpxchg32_flag(&right32, desired32, expected32, &right_ok);
    if (left_ok != right_ok || left_old32 != right_old32 || left32 != right32) {
      fprintf(stderr, "CMPXCHG32rm flag mismatch at %u\n", i); return 1;
    }
    left32 = right32 = initial32;
    left_old32 = lift_cmpxchg32_old(&left32, desired32, expected32);
    right_old32 = native_cmpxchg32_old(&right32, desired32, expected32);
    if (left_old32 != right_old32 || left32 != right32) {
      fprintf(stderr, "CMPXCHG32rm old mismatch at %u\n", i); return 1;
    }
  }
  puts("LOCK CMPXCHG32rm/64rm flag/old: 100000 native differential inputs each (host diagnostic)");
}
'''


def run(*argv, **kwargs):
    subprocess.run([str(arg) for arg in argv], check=True, **kwargs)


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
        shutil.copy2(build('sections/pass.cpp', plugin=True), out / 'sections.so')
        subprocess.run([str(arg) for arg in ('llc', '-mtriple=x86_64-pc-linux-gnu', '-filetype=obj', out / 'native.ll', '-o', out / 'native.o')], check=True)
        subprocess.run([str(arg) for arg in ('opt', '-load-pass-plugin=' + str(out / 'sections.so'), '-passes=u-section-conventions,verify', '-S', out / 'input.ll', '-o', out / 'sections.ll')], check=True)
        subprocess.run([str(arg) for arg in ('opt', '-load-pass-plugin=' + str(out / 'pass.so'), '-passes=p-x86-lower,verify', '-S', out / 'sections.ll', '-o', out / 'lifted.ll')], check=True, env=dict(os.environ, P_X86_TABLE=str(out / 'table.tsv')))
        if nonempty_assembly((out / "lifted.ll").read_text()):
            raise RuntimeError("CMPXCHG64rm remained inline assembly")
        (out / "negative.ll").write_text(NEGATIVE_IR)
        subprocess.run([str(arg) for arg in ('opt', '-load-pass-plugin=' + str(out / 'pass.so'), '-passes=p-x86-lower,verify', '-S', out / 'negative.ll', '-o', out / 'negative-lifted.ll')], check=True, env=dict(os.environ, P_X86_TABLE=str(out / 'table.tsv')))
        if len(nonempty_assembly((out / "negative-lifted.ll").read_text())) != 4:
            raise RuntimeError("a guarded CMPXCHG form was lifted")
        subprocess.run([str(arg) for arg in ('llc', '-mtriple=x86_64-pc-linux-gnu', '-filetype=obj', out / 'lifted.ll', '-o', out / 'lifted.o')], check=True)
        subprocess.run([str(arg) for arg in ('llc', '-mtriple=bpf', '-mcpu=v3', '-filetype=obj', out / 'lifted.ll', '-o', out / 'lifted-bpf.o')], check=True)
        (out / "harness.c").write_text(HARNESS)
        subprocess.run([str(arg) for arg in ('clang', '-O2', out / 'harness.c', out / 'native.o', out / 'lifted.o', '-o', out / 'compare')], check=True)
        subprocess.run([str(arg) for arg in (out / 'compare',)], check=True)
