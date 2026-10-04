#!/usr/bin/env python3
"""Check parsed GS memory opcodes against native x86 and U's per-CPU import."""
from pathlib import Path
import os
import re
import subprocess
import tempfile

ROOT = Path(__file__).resolve().parents[3]
P_PASS = ROOT / "tools/componentizer/plan/x86_ir_pass.cpp"
U_PASS = ROOT / "tools/componentizer/imports/machine.cpp"
SOURCE = r'''
typedef unsigned int u32;
typedef unsigned long long u64;
u32 named __attribute__((section(".data..percpu")));
u64 named64 __attribute__((section(".data..percpu")));
struct pair { u32 first, second; };
struct pair named_pair __attribute__((section(".data..percpu")));
extern u32 *volatile runtime;
void lift_add(u32 x) { asm volatile("addl %1, %%gs:%0" : "+m"(named) : "ri"(x)); }
void lift_add_plain(u32 x) { asm("addl %1, %%gs:%0" : "+m"(named) : "ri"(x)); }
void lift_add_one(void) { asm volatile("addl $1, %%gs:%0" : "+m"(named)); }
void lift_add_large(void) { asm volatile("addl $512, %%gs:%0" : "+m"(named)); }
void lift_add_negative(void) { asm volatile("addl $-65536, %%gs:%0" : "+m"(named)); }
void lift_sub_large(void) { asm volatile("subl $512, %%gs:%0" : "+m"(named)); }
void lift_or_large(void) { asm volatile("orl $512, %%gs:%0" : "+m"(named)); }
void lift_add64(u64 x) { asm volatile("addq %1, %%gs:%0" : "+m"(named64) : "re"(x)); }
void lift_add64_plain(u64 x) { asm("addq %1, %%gs:%0" : "+m"(named64) : "re"(x)); }
void lift_add64_one(void) { asm volatile("addq $1, %%gs:%0" : "+m"(named64)); }
void lift_add_field(u32 x) { asm volatile("addl %1, %%gs:%0" : "+m"(named_pair.second) : "ri"(x)); }
u32 lift_xadd32(u32 x) { asm volatile("xaddl %0, %%gs:%1" : "+r"(x), "+m"(named)); return x; }
u64 lift_xadd64(u64 x) { asm volatile("xaddq %0, %%gs:%1" : "+r"(x), "+m"(named64)); return x; }
u32 lift_xadd_field(u32 x) { asm volatile("xaddl %0, %%gs:%1" : "+r"(x), "+m"(named_pair.second)); return x; }
void lift_or32(u32 x) { asm volatile("orl %1, %%gs:%0" : "+m"(named) : "ri"(x)); }
void lift_or32_plain(u32 x) { asm("orl %1, %%gs:%0" : "+m"(named) : "ri"(x)); }
void lift_or64(u64 x) { asm volatile("orq %1, %%gs:%0" : "+m"(named64) : "re"(x)); }
void lift_or64_plain(u64 x) { asm("orq %1, %%gs:%0" : "+m"(named64) : "re"(x)); }
void lift_store(u32 x) { asm volatile("movl %1, %%gs:%0" : "=m"(named) : "ri"(x)); }
void lift_store_plain(u32 x) { asm("movl %1, %%gs:%0" : "=m"(named) : "ri"(x)); }
void lift_store_one(void) { asm volatile("movl $1, %%gs:%0" : "=m"(named)); }
u32 lift_read(void) { u32 x; asm volatile("movl %%gs:%1, %0" : "=r"(x) : "m"(named)); return x; }
void lift_unknown(u32 *p, u32 x) { asm volatile("movl %1, %%gs:%0" : "=m"(*p) : "ri"(x)); }
void lift_loaded(u32 x) { u32 *p = runtime; asm volatile("movl %1, %%gs:%0" : "=m"(*p) : "ri"(x)); }
void lift_other_segment(u32 x) { asm volatile("movl %1, %%fs:%0" : "=m"(named) : "ri"(x)); }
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
struct pair { uint32_t first, second; };
extern struct pair named_pair;
uint32_t *volatile runtime;
extern void native_add(uint32_t), lift_add(uint32_t);
extern void native_add_plain(uint32_t), lift_add_plain(uint32_t);
extern void native_add_one(void), lift_add_one(void);
extern void native_add_large(void), lift_add_large(void);
extern void native_add_negative(void), lift_add_negative(void);
extern void native_sub_large(void), lift_sub_large(void);
extern void native_or_large(void), lift_or_large(void);
extern void native_add64(uint64_t), lift_add64(uint64_t);
extern void native_add64_plain(uint64_t), lift_add64_plain(uint64_t);
extern void native_add64_one(void), lift_add64_one(void);
extern void native_add_field(uint32_t), lift_add_field(uint32_t);
extern uint32_t native_xadd32(uint32_t), lift_xadd32(uint32_t);
extern uint64_t native_xadd64(uint64_t), lift_xadd64(uint64_t);
extern uint32_t native_xadd_field(uint32_t), lift_xadd_field(uint32_t);
extern void native_or32(uint32_t), lift_or32(uint32_t);
extern void native_or32_plain(uint32_t), lift_or32_plain(uint32_t);
extern void native_or64(uint64_t), lift_or64(uint64_t);
extern void native_or64_plain(uint64_t), lift_or64_plain(uint64_t);
extern void native_store(uint32_t), lift_store(uint32_t);
extern void native_store_plain(uint32_t), lift_store_plain(uint32_t);
extern void native_store_one(void), lift_store_one(void);
extern uint32_t native_read(void), lift_read(void);
static uintptr_t gs_base;
void *test_this_cpu_ptr(void *offset) { return (void *)(gs_base + (uintptr_t)offset); }
static uint64_t seed = 0x45dfe90c39aab871ULL;
static uint64_t random_word(void) {
  seed ^= seed << 13; seed ^= seed >> 7; seed ^= seed << 17; return seed;
}
#define CHECK(name, arg) do { \
  cell = initial; native_##name arg; uint32_t original = cell; \
  cell = initial; lift_##name arg; \
  if (cell != original) { fprintf(stderr, #name " mismatch at %u\n", i); return 1; } \
} while (0)
int main(void) {
  uint32_t cell = 0;
  unsigned long old_gs = 0;
  if (syscall(SYS_arch_prctl, ARCH_GET_GS, &old_gs)) return 2;
  gs_base = (uintptr_t)&cell - (uintptr_t)&named;
  if (syscall(SYS_arch_prctl, ARCH_SET_GS, gs_base)) return 3;
  for (unsigned i = 0; i < 100000; ++i) {
    uint32_t initial = (uint32_t)random_word(), delta = (uint32_t)random_word();
    CHECK(add, (delta)); CHECK(add_plain, (delta)); CHECK(add_one, ());
    CHECK(add_large, ()); CHECK(add_negative, ());
    CHECK(sub_large, ()); CHECK(or_large, ());
    cell = initial; uint32_t native_old = native_xadd32(delta);
    uint32_t native_value = cell;
    cell = initial; uint32_t lifted_old = lift_xadd32(delta);
    if (native_old != lifted_old || cell != native_value) return 12;
    cell = initial; native_or32(delta); native_value = cell;
    cell = initial; lift_or32(delta);
    if (cell != native_value) return 15;
    cell = initial; native_or32_plain(delta); native_value = cell;
    cell = initial; lift_or32_plain(delta);
    if (cell != native_value) return 17;
    CHECK(store, (delta)); CHECK(store_plain, (delta)); CHECK(store_one, ());
    cell = initial; uint32_t original = native_read();
    cell = initial; uint32_t lifted = lift_read();
    if (original != lifted || lifted != initial) return 4;
  }
  gs_base = (uintptr_t)&cell - (uintptr_t)&named_pair.second;
  if (syscall(SYS_arch_prctl, ARCH_SET_GS, gs_base)) return 10;
  for (unsigned i = 0; i < 100000; ++i) {
    uint32_t initial = (uint32_t)random_word(), delta = (uint32_t)random_word();
    cell = initial; native_add_field(delta); uint32_t original = cell;
    cell = initial; lift_add_field(delta);
    if (cell != original) return 11;
    cell = initial; uint32_t native_old = native_xadd_field(delta);
    original = cell;
    cell = initial; uint32_t lifted_old = lift_xadd_field(delta);
    if (native_old != lifted_old || cell != original) return 13;
  }
  uint64_t cell64 = 0;
  gs_base = (uintptr_t)&cell64 - (uintptr_t)&named64;
  if (syscall(SYS_arch_prctl, ARCH_SET_GS, gs_base)) return 6;
  for (unsigned i = 0; i < 100000; ++i) {
    uint64_t initial = random_word(), delta = random_word();
    cell64 = initial; native_add64(delta); uint64_t original = cell64;
    cell64 = initial; lift_add64(delta);
    if (cell64 != original) return 7;
    cell64 = initial; uint64_t native_old = native_xadd64(delta);
    original = cell64;
    cell64 = initial; uint64_t lifted_old = lift_xadd64(delta);
    if (native_old != lifted_old || cell64 != original) return 14;
    cell64 = initial; native_or64(delta); original = cell64;
    cell64 = initial; lift_or64(delta);
    if (cell64 != original) return 16;
    cell64 = initial; native_or64_plain(delta); original = cell64;
    cell64 = initial; lift_or64_plain(delta);
    if (cell64 != original) return 18;
    cell64 = initial; native_add64_plain(delta); original = cell64;
    cell64 = initial; lift_add64_plain(delta);
    if (cell64 != original) return 9;
    cell64 = initial; native_add64_one(); original = cell64;
    cell64 = initial; lift_add64_one();
    if (cell64 != original) return 8;
  }
  if (syscall(SYS_arch_prctl, ARCH_SET_GS, old_gs)) return 5;
  puts("GS ADD32/64, SUB32, XADD32/64, OR32/64, fields, MOV32 and read: 100000 native differential inputs each");
}
'''


def run(*args, **kwargs):
    subprocess.run([str(arg) for arg in args], check=True, **kwargs)


def build(source, output, libraries):
    flags = subprocess.check_output(
        ["llvm-config", "--cxxflags", "--ldflags", "--libs", *libraries],
        text=True).split()
    run("clang++", "-fPIC", "-shared", source, "-o", output,
        *flags, "-Wl,-z,defs")


def main():
    with tempfile.TemporaryDirectory(prefix="asm-gs-memory-") as directory:
        out = Path(directory)
        (out / "input.c").write_text(SOURCE)
        (out / "table.tsv").write_text("")
        build(P_PASS, out / "p.so", ["core", "passes", "mc", "mcparser"])
        build(U_PASS, out / "u.so", ["core", "passes"])
        run("clang-18", "-target", "x86_64-linux-gnu", "-O1", "-g",
            "-S", "-emit-llvm", out / "input.c", "-o", out / "input.ll")
        (out / "native.ll").write_text(
            (out / "input.ll").read_text().replace("@lift_", "@native_"))
        env = dict(os.environ, P_X86_TABLE=str(out / "table.tsv"))
        run("opt-18", "-load-pass-plugin=" + str(out / "u.so"),
            "-passes=u-machine-imports,verify", "-S", out / "input.ll",
            "-o", out / "u.ll")
        u_ir = (out / "u.ll").read_text()
        if u_ir.count("inttoptr (i64 154 to ptr)") != 3:
            raise RuntimeError("U helper count: " +
                               str(u_ir.count("inttoptr (i64 154 to ptr)")))
        run("opt-18", "-load-pass-plugin=" + str(out / "p.so"),
            "-passes=p-x86-lower,verify", "-S", out / "u.ll",
            "-o", out / "lowered.ll", env=env)
        lowered = (out / "lowered.ll").read_text()
        if lowered.count("inttoptr (i64 154 to ptr)") != 22 or \
                lowered.count(" asm sideeffect ") != 3 or \
                lowered.count('!ebpfos.percpu_ksym') != 3 or any(
                    not re.search(rf'@{name} = external[^\n]*section "\.ksyms"',
                                  lowered)
                    for name in ("named", "named64", "named_pair")):
            raise RuntimeError("P/U per-CPU lowering or guarded forms changed")
        lowered = lowered.replace("inttoptr (i64 154 to ptr)",
                                  "@test_this_cpu_ptr")
        lowered += "\ndeclare ptr @test_this_cpu_ptr(ptr)\n"
        (out / "native-lifted.ll").write_text(lowered)
        run("llc", "-mtriple=x86_64-pc-linux-gnu", "-filetype=obj",
            out / "native.ll", "-o", out / "native.o")
        run("llc", "-mtriple=x86_64-pc-linux-gnu", "-filetype=obj",
            out / "native-lifted.ll", "-o", out / "lifted.o")
        positive = (out / "lowered.ll").read_text()
        for name in ("lift_unknown", "lift_loaded", "lift_other_segment"):
            positive = re.sub(
                rf"(?ms)^define\b[^\n]*@{name}\b.*?^\}}", "", positive)
        (out / "positive-bpf.ll").write_text(positive)
        run("llc", "-mtriple=bpf", "-mcpu=v3", "-filetype=obj",
            out / "positive-bpf.ll", "-o", out / "lifted-bpf.o")
        (out / "harness.c").write_text(HARNESS)
        run("clang", "-O2", "-no-pie", out / "harness.c", out / "native.o",
            out / "lifted.o", "-o", out / "compare")
        run(out / "compare")


if __name__ == "__main__":
    main()
