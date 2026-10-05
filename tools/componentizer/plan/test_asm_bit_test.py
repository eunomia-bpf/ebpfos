#!/usr/bin/env python3
"""Native differential of memory BT opcodes and carry outputs."""
from pathlib import Path
import os
import subprocess
import tempfile

ROOT = Path(__file__).resolve().parents[3]
IR = r'''
target triple = "x86_64-pc-linux-gnu"
define i8 @lift_bt64(ptr %p, i64 %n) {
  %v = call i8 asm sideeffect " btq  $2,$1", "={@ccc},*m,Ir,~{memory},~{dirflag},~{fpsr},~{flags}"(ptr elementtype(i64) %p, i64 %n)
  ret i8 %v
}
define i8 @lift_bt64_volatile(ptr %p, i64 %n) {
  %v = call i8 asm sideeffect "btq $2, $1", "={@ccc},*m,r,~{memory},~{dirflag},~{fpsr},~{flags}"(ptr elementtype(i64) %p, i64 %n)
  ret i8 %v
}
define i8 @lift_bt64_imm(ptr %p) {
  %v = call i8 asm "btq $2,$1", "={@ccc},*m,i,~{dirflag},~{fpsr},~{flags}"(ptr elementtype(i64) %p, i64 75)
  ret i8 %v
}
define i8 @lift_bt64_small(ptr %p) {
  %v = call i8 asm "btq $2,$1", "={@ccc},*m,Ir,~{memory},~{dirflag},~{fpsr},~{flags}"(ptr elementtype(i64) %p, i64 7)
  ret i8 %v
}
define i8 @lift_bt32(ptr %p, i32 %n) {
  %v = call i8 asm "btl $2,$1", "={@ccc},*m,r,~{memory},~{dirflag},~{fpsr},~{flags}"(ptr elementtype(i32) %p, i32 %n)
  ret i8 %v
}
define i8 @lift_bt32_imm(ptr %p) {
  %v = call i8 asm "btl $2,$1", "={@ccc},*m,i,~{dirflag},~{fpsr},~{flags}"(ptr elementtype(i32) %p, i32 201)
  ret i8 %v
}
define i8 @lift_bt32_modifier(ptr %p, i64 %n) {
  %v = call i8 asm "btl ${2:k},$1", "={@ccc},*m,r,~{dirflag},~{fpsr},~{flags}"(ptr elementtype(i32) %p, i64 %n)
  ret i8 %v
}
define i8 @lift_bt_literal(ptr %p, i64 %unused) {
  %v = call i8 asm "btq $$127,$1", "={@ccc},*m,r,~{dirflag},~{fpsr},~{flags}"(ptr elementtype(i64) %p, i64 %unused)
  ret i8 %v
}
define i1 @negative_bt_bool(ptr %p, i64 %n) {
  %v = call i1 asm "btq $2,$1", "={@ccc},*m,r,~{dirflag},~{fpsr},~{flags}"(ptr elementtype(i64) %p, i64 %n)
  ret i1 %v
}
define i32 @negative_bt_integer(ptr %p, i64 %n) {
  %v = call i32 asm "btq $2,$1", "={@ccc},*m,r,~{dirflag},~{fpsr},~{flags}"(ptr elementtype(i64) %p, i64 %n)
  ret i32 %v
}
define i8 @negative_flags(ptr %p, i64 %n) {
  %v = call i8 asm "btq $2,$1", "={@ccz},*m,r,~{dirflag},~{fpsr},~{flags}"(ptr elementtype(i64) %p, i64 %n)
  ret i8 %v
}
define i8 @negative_stream(ptr %p, i64 %n) {
  %v = call i8 asm "btq $2,$1; stc", "={@ccc},*m,r,~{dirflag},~{fpsr},~{flags}"(ptr elementtype(i64) %p, i64 %n)
  ret i8 %v
}
define i8 @negative_segment(ptr %p, i64 %n) {
  %v = call i8 asm "btq $2,%fs:$1", "={@ccc},*m,r,~{dirflag},~{fpsr},~{flags}"(ptr elementtype(i64) %p, i64 %n)
  ret i8 %v
}
define i8 @negative_section(ptr %p, i64 %n) {
  %v = call i8 asm "btq $2,$1; .pushsection __ex_table; .long 0; .popsection", "={@ccc},*m,r,~{dirflag},~{fpsr},~{flags}"(ptr elementtype(i64) %p, i64 %n)
  ret i8 %v
}
define i8 @negative_byte(ptr %p, i64 %n) {
  %v = call i8 asm "btq $2,$1; .byte 0xfd", "={@ccc},*m,r,~{dirflag},~{fpsr},~{flags}"(ptr elementtype(i64) %p, i64 %n)
  ret i8 %v
}
define i8 @negative_value(ptr %p, i64 %n) {
  %v = call i8 asm "btq $2,$1; .long 0", "={@ccc},*m,r,~{dirflag},~{fpsr},~{flags}"(ptr elementtype(i64) %p, i64 %n)
  ret i8 %v
}
'''
HARNESS = r'''
#include <stdint.h>
#include <stdio.h>
#include <string.h>
#define DECLARE(name, args) extern unsigned char lift_##name args, native_##name args;
DECLARE(bt64, (void *, int64_t))
DECLARE(bt64_volatile, (void *, int64_t))
DECLARE(bt64_imm, (void *))
DECLARE(bt64_small, (void *))
DECLARE(bt32, (void *, int32_t))
DECLARE(bt32_imm, (void *))
DECLARE(bt32_modifier, (void *, int64_t))
DECLARE(bt_literal, (void *, int64_t))
static uint64_t seed = UINT64_C(0xeda75414a614579e);
static uint64_t random_word(void) {
  seed ^= seed << 13; seed ^= seed >> 7; seed ^= seed << 17; return seed;
}
#define CHECK(name, args) if (lift_##name args != native_##name args) { \
  fprintf(stderr, #name " mismatch case=%u index=%lld\n", id, (long long)index); return 1; }
int main(void) {
  static const int64_t edges[] = {-255,-129,-128,-65,-64,-63,-33,-32,-31,-1,0,1,31,32,63,64,65,127,128,255};
  for (unsigned id=0; id<100000; ++id) {
    unsigned char data[160], before[160];
    for (unsigned i=0; i<sizeof(data); ++i) data[i] = random_word();
    memcpy(before, data, sizeof(data));
    void *p=data+64+(id&1); // Alternate aligned and unaligned addresses.
    int64_t index=id<sizeof(edges)/sizeof(*edges) ? edges[id] : (int64_t)(random_word()%511)-255;
    CHECK(bt64, (p,index)); CHECK(bt64_volatile, (p,index));
    CHECK(bt64_imm, (p)); CHECK(bt64_small, (p));
    CHECK(bt32, (p,(int32_t)index)); CHECK(bt32_imm, (p));
    int64_t high = (int64_t)((random_word()&UINT64_C(0xffffffff00000000)) | (uint32_t)index);
    CHECK(bt32_modifier, (p,high)); CHECK(bt_literal, (p,index));
    if (memcmp(data, before, sizeof(data))) return 2;
  }
  puts("BIT_TEST_NATIVE_PASS comparisons=800000 signed_offsets=both immediate_modulo=yes");
}
'''


def run(*args, **kwargs):
    subprocess.run([str(arg) for arg in args], check=True, **kwargs)


def main():
    with tempfile.TemporaryDirectory(prefix="p-bit-test-") as directory:
        work = Path(directory)
        flags = subprocess.check_output(["llvm-config", "--cxxflags", "--ldflags", "--libs",
                                       "core", "irreader", "bitwriter", "mc", "mcparser"], text=True).split()
        run("clang++", ROOT / "tools/componentizer/plan/test_asm_bit_test.cpp",
            "-o", work / "lift", *flags, "-Wl,-z,defs")
        (work / "input.ll").write_text(IR)
        run(work / "lift", work / "input.ll", work / "lifted.bc")
        run("opt", "-passes=instcombine,verify", work / "lifted.bc", "-o", work / "final.bc")
        run("llc", "-mtriple=bpf", "-mcpu=v3", "-filetype=obj", work / "final.bc", "-o", work / "bpf.o")
        # Negative functions are never called; compile only positive originals.
        native = IR.split("define i1 @negative_")[0].replace("@lift_", "@native_")
        (work / "native.ll").write_text(native)
        run("llc", "-mtriple=x86_64", "-filetype=obj", work / "native.ll", "-o", work / "native.o")
        run("llc", "-mtriple=x86_64", "-filetype=obj", work / "final.bc", "-o", work / "lifted.o")
        (work / "harness.c").write_text(HARNESS)
        run("cc", "-O2", work / "harness.c", work / "native.o", work / "lifted.o", "-o", work / "compare")
        run(work / "compare")
        if plugin := os.environ.get("P_BIT_TEST_PLUGIN"):
            (work / "table.tsv").write_text("")
            env = dict(os.environ, P_X86_TABLE=str(work / "table.tsv"))
            run("opt", f"-load-pass-plugin={plugin}", "-passes=p-x86-lower,verify",
                work / "native.ll", "-o", work / "producer.bc", env=env)
            run("llc", "-mtriple=bpf", "-mcpu=v3", "-filetype=obj",
                work / "producer.bc", "-o", work / "producer.o")


if __name__ == "__main__":
    main()
