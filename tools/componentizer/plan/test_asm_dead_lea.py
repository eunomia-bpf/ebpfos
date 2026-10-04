#!/usr/bin/env python3
"""Check dead RIP-relative LEA lifting and preserve live LEA results."""
from pathlib import Path
import os
import subprocess
import tempfile

ROOT = Path(__file__).resolve().parents[3]
IR = r'''
target triple = "x86_64-pc-linux-gnu"
define i64 @lift_dead_lea(i64 %x) {
  %ip = call i64 asm "lea 0(%rip), $0", "=r,~{dirflag},~{fpsr},~{flags}"()
  %result = mul i64 %x, 3
  ret i64 %result
}
'''
NEGATIVE = r'''
target triple = "x86_64-pc-linux-gnu"
define i64 @live_lea() {
  %ip = call i64 asm "lea 0(%rip), $0", "=r,~{dirflag},~{fpsr},~{flags}"()
  ret i64 %ip
}
define i64 @volatile_lea(i64 %x) {
  %ip = call i64 asm sideeffect "lea 0(%rip), $0", "=r,~{dirflag},~{fpsr},~{flags}"()
  ret i64 %x
}
define i64 @other_address(i64 %x) {
  %ip = call i64 asm "lea 8(%rip), $0", "=r,~{dirflag},~{fpsr},~{flags}"()
  ret i64 %x
}
'''
HARNESS = r'''
#include <stdint.h>
#include <stdio.h>
extern uint64_t native_dead_lea(uint64_t), lift_dead_lea(uint64_t);
static uint64_t seed = 0x3e14b8c921d607faULL;
static uint64_t random_word(void) {
  seed ^= seed << 13; seed ^= seed >> 7; seed ^= seed << 17; return seed;
}
int main(void) {
  for (unsigned i = 0; i < 100000; ++i) {
    uint64_t x = random_word();
    if (native_dead_lea(x) != lift_dead_lea(x)) {
      fprintf(stderr, "dead LEA mismatch at %u\n", i); return 1;
    }
  }
  puts("dead LEA64r: 100000 native differential inputs");
}
'''


def run(*argv, **kwargs):
    subprocess.run([str(arg) for arg in argv], check=True, **kwargs)


def main():
    with tempfile.TemporaryDirectory(prefix="asm-dead-lea-") as directory:
        out = Path(directory)
        # Force the native oracle to execute the original instruction even
        # though its result is dead; the lifted IR keeps the source's flag.
        native = IR.replace("@lift_", "@native_").replace(
            'asm "lea 0(%rip)', 'asm sideeffect "lea 0(%rip)')
        (out / "native.ll").write_text(native)
        (out / "input.ll").write_text(IR)
        (out / "negative.ll").write_text(NEGATIVE)
        (out / "table.tsv").write_text("")
        flags = subprocess.check_output(
            ["llvm-config", "--cxxflags", "--ldflags", "--libs",
             "core", "passes", "mc", "mcparser"], text=True).split()
        run("clang++", "-fPIC", "-shared",
            ROOT / "tools/componentizer/plan/x86_ir_pass.cpp", "-o",
            out / "p.so", *flags, "-Wl,-z,defs")
        env = {**os.environ, "P_X86_TABLE": str(out / "table.tsv")}
        run("opt-18", "-load-pass-plugin=" + str(out / "p.so"),
            "-passes=p-x86-lower,verify", "-S", out / "input.ll", "-o",
            out / "lifted.ll", env=env)
        if ' asm ' in (out / "lifted.ll").read_text():
            raise RuntimeError("dead LEA remained inline asm")
        run("opt-18", "-load-pass-plugin=" + str(out / "p.so"),
            "-passes=p-x86-lower,verify", "-S", out / "negative.ll", "-o",
            out / "negative-lifted.ll", env=env)
        if (out / "negative-lifted.ll").read_text().count(' asm ') != 3:
            raise RuntimeError("a live, volatile, or different LEA was dropped")
        run("llc", "-mtriple=x86_64-pc-linux-gnu", "-filetype=obj",
            out / "native.ll", "-o", out / "native.o")
        disassembly = subprocess.check_output(
            ["llvm-objdump", "-d", str(out / "native.o")], text=True)
        if "leaq" not in disassembly or "(%rip)" not in disassembly:
            raise RuntimeError("native oracle did not execute RIP-relative LEA")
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
