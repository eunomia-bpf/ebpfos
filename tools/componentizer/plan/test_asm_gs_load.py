#!/usr/bin/env python3
"""Compare MC-lifted per-CPU MOV loads with native x86 GS loads."""
from pathlib import Path
import os
import subprocess
import tempfile

ROOT = Path(__file__).resolve().parents[3]
PASS = ROOT / "tools/componentizer/plan/x86_ir_pass.cpp"
SOURCE = r'''
typedef unsigned long long u64;
typedef unsigned u32;
typedef unsigned short u16;
typedef unsigned char u8;
u8 byte __attribute__((section(".data..percpu")));
u16 half __attribute__((section(".data..percpu")));
u32 word __attribute__((section(".data..percpu")));
u64 wide __attribute__((section(".data..percpu")));
u64 this_cpu_off __attribute__((section(".data..percpu..hot..this_cpu_off")));
u8 read8(void) {
  u8 result;
  asm volatile("movb %%gs:%1, %0" : "=q"(result) : "m"(byte));
  return result;
}
u16 read16(void) {
  u16 result;
  asm volatile("movw %%gs:%1, %0" : "=r"(result) : "m"(half));
  return result;
}
u32 read32(void) {
  u32 result;
  asm volatile("movl %%gs:%1, %0" : "=r"(result) : "m"(word));
  return result;
}
u64 read64(void) {
  u64 result;
  asm volatile("movq %%gs:%1, %0" : "=r"(result) : "m"(wide));
  return result;
}
u64 read_offset(void) {
  u64 result;
  asm volatile("movq %%gs:%1, %0" : "=r"(result) : "m"(this_cpu_off));
  return result;
}
u8 address8(void) {
  u8 result;
  asm volatile("movb %%gs:%a1, %0" : "=q"(result) : "i"(&byte));
  return result;
}
u16 address16(void) {
  u16 result;
  asm volatile("movw %%gs:%a1, %0" : "=r"(result) : "i"(&half));
  return result;
}
u32 address32(void) {
  u32 result;
  asm volatile("movl %%gs:%a1, %0" : "=r"(result) : "i"(&word));
  return result;
}
u64 address64(void) {
  u64 result;
  asm volatile("movq %%gs:%a1, %0" : "=r"(result) : "i"(&wide));
  return result;
}
struct words { u64 before, field, after; };
struct words tuple __attribute__((section(".data..percpu")));
u64 address_field(void) {
  u64 result;
  asm volatile("movq %%gs:%a1, %0" : "=r"(result) : "i"(&tuple.field));
  return result;
}
extern u64 ordinary;
u64 address_ordinary(void) {
  u64 result;
  asm volatile("movq %%gs:%a1, %0" : "=r"(result) : "i"(&ordinary));
  return result;
}
u64 address_adjusted(void) {
  u64 result;
  asm volatile("movq %%gs:8+%a1, %0" : "=r"(result) : "i"(&wide));
  return result;
}
u32 unknown(u32 *address) {
  u32 result;
  asm volatile("movl %%gs:%1, %0" : "=r"(result) : "m"(*address));
  return result;
}
u32 other_segment(void) {
  u32 result;
  asm volatile("movl %%fs:%1, %0" : "=r"(result) : "m"(word));
  return result;
}
'''
HARNESS = r'''
#define _GNU_SOURCE
#include <asm/prctl.h>
#include <stdint.h>
#include <stdio.h>
#include <sys/syscall.h>
#include <unistd.h>
extern uint32_t word;
extern uint64_t wide;
extern uint64_t this_cpu_off;
extern uint8_t byte;
extern uint16_t half;
extern uint8_t original_read8(void), lifted_read8(void);
extern uint16_t original_read16(void), lifted_read16(void);
extern uint32_t original_read32(void), lifted_read32(void);
extern uint64_t original_read64(void), lifted_read64(void);
extern uint64_t original_read_offset(void), lifted_read_offset(void);
extern uint8_t original_address8(void), lifted_address8(void);
extern uint16_t original_address16(void), lifted_address16(void);
extern uint32_t original_address32(void), lifted_address32(void);
extern uint64_t original_address64(void), lifted_address64(void);
extern uint64_t original_address_field(void), lifted_address_field(void);
extern struct words { uint64_t before, field, after; } tuple;
uint64_t ordinary;
static uintptr_t gs_base;
void *test_this_cpu_ptr(void *offset) { return (void *)(gs_base + (uintptr_t)offset); }
static uint64_t seed = 0x946d792dca9ff701ULL;
static uint64_t random_word(void) {
  seed ^= seed << 13; seed ^= seed >> 7; seed ^= seed << 17; return seed;
}
int main(void) {
  unsigned long previous;
  uint64_t cell = 0;
  if (syscall(SYS_arch_prctl, ARCH_GET_GS, &previous)) return 2;
  gs_base = (uintptr_t)&cell - (uintptr_t)&byte;
  if (syscall(SYS_arch_prctl, ARCH_SET_GS, gs_base)) return 3;
  for (unsigned i = 0; i < 100000; ++i) {
    cell = random_word();
    if (original_read8() != lifted_read8() ||
        lifted_read8() != (uint8_t)cell) return 8;
    if (original_address8() != lifted_address8() ||
        lifted_address8() != (uint8_t)cell) return 13;
  }
  gs_base = (uintptr_t)&cell - (uintptr_t)&half;
  if (syscall(SYS_arch_prctl, ARCH_SET_GS, gs_base)) return 9;
  for (unsigned i = 0; i < 100000; ++i) {
    cell = random_word();
    if (original_read16() != lifted_read16() ||
        lifted_read16() != (uint16_t)cell) return 10;
    if (original_address16() != lifted_address16() ||
        lifted_address16() != (uint16_t)cell) return 14;
  }
  gs_base = (uintptr_t)&cell - (uintptr_t)&word;
  if (syscall(SYS_arch_prctl, ARCH_SET_GS, gs_base)) return 3;
  for (unsigned i = 0; i < 100000; ++i) {
    cell = random_word();
    if (original_read32() != lifted_read32() ||
        lifted_read32() != (uint32_t)cell) return 4;
    if (original_address32() != lifted_address32() ||
        lifted_address32() != (uint32_t)cell) return 15;
  }
  gs_base = (uintptr_t)&cell - (uintptr_t)&wide;
  if (syscall(SYS_arch_prctl, ARCH_SET_GS, gs_base)) return 5;
  for (unsigned i = 0; i < 100000; ++i) {
    cell = random_word();
    if (original_read64() != lifted_read64() ||
        lifted_read64() != cell) return 6;
    if (original_address64() != lifted_address64() ||
        lifted_address64() != cell) return 16;
  }
  gs_base = (uintptr_t)&cell - (uintptr_t)&this_cpu_off;
  if (syscall(SYS_arch_prctl, ARCH_SET_GS, gs_base)) return 11;
  for (unsigned i = 0; i < 100000; ++i) {
    cell = random_word();
    if (original_read_offset() != lifted_read_offset() ||
        lifted_read_offset() != cell) return 12;
  }
  gs_base = (uintptr_t)&cell - (uintptr_t)&tuple.field;
  if (syscall(SYS_arch_prctl, ARCH_SET_GS, gs_base)) return 17;
  for (unsigned i = 0; i < 100000; ++i) {
    cell = random_word();
    if (original_address_field() != lifted_address_field() ||
        lifted_address_field() != cell) return 18;
  }
  if (syscall(SYS_arch_prctl, ARCH_SET_GS, previous)) return 7;
  puts("10 MOV8/16/32/64rm GS memory/address fixtures: 100000 native differential inputs each");
}
'''


def run(*args, **kwargs):
    subprocess.run([str(arg) for arg in args], check=True, **kwargs)


def main():
    with tempfile.TemporaryDirectory(prefix="asm-gs-load-") as directory:
        out = Path(directory)
        flags = subprocess.check_output(
            ["llvm-config", "--cxxflags", "--ldflags", "--libs",
             "core", "passes", "mc", "mcparser"], text=True).split()
        plugin = os.environ.get("P_ASM_LOAD_PLUGIN")
        if not plugin:
            run("clang++", "-fPIC", "-shared", PASS, "-o", out / "pass.so",
                *flags, "-Wl,-z,defs")
            plugin = str(out / "pass.so")
        (out / "source.c").write_text(SOURCE)
        run("clang-18", "-O1", "-S", "-emit-llvm", "-g", "-fno-pic", "-fno-pie",
            out / "source.c", "-o", out / "source.ll")
        adapter_flags = subprocess.check_output(
            ["llvm-config", "--cxxflags", "--ldflags", "--libs", "core", "irreader", "bitwriter"],
            text=True).split()
        run("clang++", PASS.with_name("test_asm_gs_load.cpp"), "-o", out / "adapter", *adapter_flags)
        run(out / "adapter", "original", out / "source.ll", out / "original.bc")
        (out / "table.tsv").write_text("")
        run("opt-18", "-load-pass-plugin=" + plugin,
            "-passes=p-x86-lower,verify", "-S", out / "source.ll",
            "-o", out / "lifted.ll",
            env=dict(os.environ, P_X86_TABLE=str(out / "table.tsv")))
        run(out / "adapter", "positive", out / "lifted.ll", out / "positive.bc")
        run(out / "adapter", "native", out / "lifted.ll", out / "native-lifted.bc")
        run("llc", "-mtriple=x86_64-pc-linux-gnu", "-filetype=obj",
            out / "original.bc", "-o", out / "original.o")
        run("llc", "-mtriple=x86_64-pc-linux-gnu", "-filetype=obj",
            out / "native-lifted.bc", "-o", out / "lifted.o")
        run("llc", "-mtriple=bpf", "-mcpu=v3", "-filetype=obj",
            out / "positive.bc", "-o", out / "lifted-bpf.o")
        (out / "harness.c").write_text(HARNESS)
        run("clang", "-O2", "-no-pie", out / "harness.c",
            out / "original.o", out / "lifted.o", "-o", out / "compare")
        run(out / "compare")


if __name__ == "__main__":
    main()
