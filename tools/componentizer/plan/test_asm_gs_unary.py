#!/usr/bin/env python3
"""Differentially check parsed per-CPU INC/DEC and the zero-flag output."""
from pathlib import Path
import os
import subprocess
import tempfile

ROOT = Path(__file__).resolve().parents[3]
SOURCE = r'''
typedef unsigned int u32;
typedef unsigned long long u64;
u32 named __attribute__((section(".data..percpu")));
u64 named64 __attribute__((section(".data..percpu")));
void lift_inc32(void) { asm volatile("incl %%gs:%0" : "+m"(named)); }
void lift_dynamic(u32 *p) { asm volatile("incl %%gs:%0" : "+m"(*p)); }
void lift_dec32(void) { asm volatile("decl %%gs:%0" : "+m"(named)); }
u32 lift_dec_eq(void) {
  unsigned char z;
  asm volatile("decl %%gs:%0" : "+m"(named), "=@cce"(z) : : "memory");
  return z;
}
void lift_inc64(void) { asm volatile("incq %%gs:%0" : "+m"(named64)); }
void lift_dec64(void) { asm volatile("decq %%gs:%0" : "+m"(named64)); }
'''
NEGATIVE_SOURCE = r'''
typedef unsigned int u32;
u32 named __attribute__((section(".data..percpu")));
void lift_other_segment(void) { asm volatile("incl %%fs:%0" : "+m"(named)); }
'''
HARNESS = r'''
#define _GNU_SOURCE
#include <asm/prctl.h>
#include <stdint.h>
#include <stdio.h>
#include <sys/syscall.h>
#include <unistd.h>
extern uint32_t named;
extern uint64_t named64;
extern void native_inc32(void), lift_inc32(void);
extern void native_dynamic(uint32_t *), lift_dynamic(uint32_t *);
extern void native_dec32(void), lift_dec32(void);
extern uint32_t native_dec_eq(void), lift_dec_eq(void);
extern void native_inc64(void), lift_inc64(void);
extern void native_dec64(void), lift_dec64(void);
static uintptr_t gs_base;
void *test_this_cpu_ptr(void *offset) { return (void *)(gs_base + (uintptr_t)offset); }
static uint64_t seed = 0x925774168be673a1ULL;
static uint64_t random_word(void) {
  seed ^= seed << 13; seed ^= seed >> 7; seed ^= seed << 17; return seed;
}
int main(void) {
  uint64_t cell = 0;
  unsigned long old_gs = 0;
  if (syscall(SYS_arch_prctl, ARCH_GET_GS, &old_gs)) return 2;
  gs_base = (uintptr_t)&cell - (uintptr_t)&named;
  if (syscall(SYS_arch_prctl, ARCH_SET_GS, gs_base)) return 3;
  for (unsigned i = 0; i < 100000; ++i) {
    uint32_t initial = i == 0 ? 0 : i == 1 ? 1 :
                       i == 2 ? UINT32_MAX : (uint32_t)random_word();
#define CHECK32(name) do { \
    cell = initial; native_##name(); uint32_t expected = cell; \
    cell = initial; lift_##name(); \
    if ((uint32_t)cell != expected) { fprintf(stderr, #name " %u\n", i); return 4; } \
  } while (0)
    CHECK32(inc32); CHECK32(dec32);
    cell = initial; native_dynamic(&named); uint32_t dynamic_expected = cell;
    cell = initial; lift_dynamic(&named);
    if ((uint32_t)cell != dynamic_expected) return 9;
    cell = initial; uint32_t native_flag = native_dec_eq();
    uint32_t expected = cell;
    cell = initial; uint32_t lifted_flag = lift_dec_eq();
    if ((uint32_t)cell != expected || native_flag != lifted_flag) return 5;
  }
  gs_base = (uintptr_t)&cell - (uintptr_t)&named64;
  if (syscall(SYS_arch_prctl, ARCH_SET_GS, gs_base)) return 6;
  for (unsigned i = 0; i < 100000; ++i) {
    uint64_t initial = i == 0 ? 0 : i == 1 ? 1 :
                       i == 2 ? UINT64_MAX : random_word();
#define CHECK64(name) do { \
    cell = initial; native_##name(); uint64_t expected = cell; \
    cell = initial; lift_##name(); \
    if (cell != expected) { fprintf(stderr, #name " %u\n", i); return 7; } \
  } while (0)
    CHECK64(inc64); CHECK64(dec64);
  }
  if (syscall(SYS_arch_prctl, ARCH_SET_GS, old_gs)) return 8;
  puts("GS INC/DEC32/64 and DEC equality: 100000 random inputs each");
}
'''


def run(*args, **kwargs):
    subprocess.run([str(arg) for arg in args], check=True, **kwargs)


def main():
    with tempfile.TemporaryDirectory(prefix="asm-gs-unary-") as directory:
        out = Path(directory)
        (out / "fixture.c").write_text(SOURCE)
        (out / "harness.c").write_text(HARNESS)
        (out / "table.tsv").write_text("")
        flags = subprocess.check_output(
            ["llvm-config", "--cxxflags", "--ldflags", "--libs",
             "core", "passes", "mc", "mcparser"], text=True).split()
        run("clang++", "-fPIC", "-shared",
            ROOT / "tools/componentizer/plan/x86_ir_pass.cpp",
            "-o", out / "p.so", *flags, "-Wl,-z,defs")
        run("clang-18", "-target", "x86_64-linux-gnu", "-O1", "-S",
            "-emit-llvm", out / "fixture.c", "-o", out / "fixture.ll")
        original = (out / "fixture.ll").read_text()
        (out / "native.ll").write_text(original.replace("@lift_", "@native_"))
        run("opt-18", "-load-pass-plugin=" + str(out / "p.so"),
            "-passes=p-x86-lower,verify", "-S", out / "fixture.ll", "-o",
            out / "lifted.ll", env={**os.environ, "P_X86_TABLE":
                                    str(out / "table.tsv")})
        lifted = (out / "lifted.ll").read_text()
        if lifted.count("atomicrmw add") != 3 or \
                lifted.count("atomicrmw sub") != 3 or \
                "define dso_local void @lift_dynamic" not in lifted or \
                "icmp eq i32" not in lifted or \
                'section ".ksyms"' not in lifted:
            raise RuntimeError("per-CPU unary lowering missing")
        (out / "negative.c").write_text(NEGATIVE_SOURCE)
        run("clang-18", "-target", "x86_64-linux-gnu", "-O1", "-S",
            "-emit-llvm", out / "negative.c", "-o", out / "negative.ll")
        run("opt-18", "-load-pass-plugin=" + str(out / "p.so"),
            "-passes=p-x86-lower,verify", "-S", out / "negative.ll", "-o",
            out / "negative-lifted.ll", env={**os.environ, "P_X86_TABLE":
                                             str(out / "table.tsv")})
        if (out / "negative-lifted.ll").read_text().count(" asm sideeffect ") != 1:
            raise RuntimeError("other segment was lifted")
        (out / "native-lifted.ll").write_text(
            lifted.replace("inttoptr (i64 154 to ptr)",
                           "@test_this_cpu_ptr") +
            "\ndeclare ptr @test_this_cpu_ptr(ptr)\n")
        run("llc", "-mtriple=x86_64-pc-linux-gnu", "-filetype=obj",
            out / "native.ll", "-o", out / "native.o")
        run("llc", "-mtriple=x86_64-pc-linux-gnu", "-filetype=obj",
            out / "native-lifted.ll", "-o", out / "lifted.o")
        run("llc", "-mtriple=bpf", "-mcpu=v3", "-filetype=obj",
            out / "lifted.ll", "-o", out / "lifted-bpf.o")
        run("clang", "-O2", "-no-pie", out / "harness.c", out / "native.o",
            out / "lifted.o", "-o", out / "compare")
        run(out / "compare")


if __name__ == "__main__":
    main()
