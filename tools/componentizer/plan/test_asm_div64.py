#!/usr/bin/env python3
"""Compare the MC DIV64r lift with native x86 divq on its defined domain."""
from pathlib import Path
from contextlib import nullcontext
import argparse
import os
import subprocess
import tempfile

ROOT = Path(__file__).resolve().parents[3]
PASS = ROOT / "tools/componentizer/plan/x86_ir_pass.cpp"
IR = r'''
target triple = "x86_64-pc-linux-gnu"
define i64 @lift_div64(i64 %high, i64 %low, i64 %divisor, ptr %rem_out) {
  %pair = call { i64, i64 } asm "divq $2", "={ax},={dx},rm,0,1,~{dirflag},~{fpsr},~{flags}"(i64 %divisor, i64 %low, i64 %high)
  %quotient = extractvalue { i64, i64 } %pair, 0
  %remainder = extractvalue { i64, i64 } %pair, 1
  store i64 %remainder, ptr %rem_out
  ret i64 %quotient
}
define i64 @lift_conditional_div64(i64 %high, i64 %low, i64 %divisor, ptr %rem_out, i1 %divide) {
entry:
  br i1 %divide, label %division, label %bypass
division:
  %pair = call { i64, i64 } asm "divq $2", "={ax},={dx},rm,0,1,~{dirflag},~{fpsr},~{flags}"(i64 %divisor, i64 %low, i64 %high)
  %quotient = extractvalue { i64, i64 } %pair, 0
  %remainder = extractvalue { i64, i64 } %pair, 1
  store i64 %remainder, ptr %rem_out
  ret i64 %quotient
bypass:
  store i64 %high, ptr %rem_out
  ret i64 %low
}
'''
NEGATIVE = r'''
target triple = "x86_64-pc-linux-gnu"
define { i64, i64 } @wrong_opcode(i64 %high, i64 %low, i64 %divisor) {
  %pair = call { i64, i64 } asm "idivq $2", "={ax},={dx},rm,0,1,~{dirflag},~{fpsr},~{flags}"(i64 %divisor, i64 %low, i64 %high)
  ret { i64, i64 } %pair
}
define { i64, i64 } @section_opcode(i64 %high, i64 %low, i64 %divisor) {
  %pair = call { i64, i64 } asm ".pushsection .discard.test\0A.popsection\0Adivq $2", "={ax},={dx},rm,0,1,~{dirflag},~{fpsr},~{flags}"(i64 %divisor, i64 %low, i64 %high)
  ret { i64, i64 } %pair
}
'''
HARNESS = r'''
#include <stdint.h>
#include <stdbool.h>
#include <stdio.h>
extern uint64_t native_div64(uint64_t, uint64_t, uint64_t, uint64_t *);
extern uint64_t lift_div64(uint64_t, uint64_t, uint64_t, uint64_t *);
extern uint64_t native_conditional_div64(uint64_t, uint64_t, uint64_t, uint64_t *, bool);
extern uint64_t lift_conditional_div64(uint64_t, uint64_t, uint64_t, uint64_t *, bool);
static uint64_t seed = 0x679e852d9a106b43ULL;
static uint64_t random_word(void) {
  seed ^= seed << 13; seed ^= seed >> 7; seed ^= seed << 17; return seed;
}
int main(void) {
  for (unsigned i = 0; i < 100000; ++i) {
    const uint64_t edges[] = {1, 2, 3, UINT32_MAX, 1ULL << 32,
                             1ULL << 63, UINT64_MAX};
    uint64_t divisor = i % 9 < 7 ? edges[i % 9] : random_word() | 1;
    uint64_t high = i % 4 < 2 ? 0 : i % 3 == 0 ? divisor - 1 : random_word() % divisor;
    uint64_t low = i % 5 == 0 ? UINT64_MAX : random_word();
    uint64_t native_rem = 0, lift_rem = 0;
    uint64_t native_q = native_div64(high, low, divisor, &native_rem);
    uint64_t lift_q = lift_div64(high, low, divisor, &lift_rem);
    if (native_q != lift_q || native_rem != lift_rem) {
      fprintf(stderr, "DIV64r mismatch at %u\n", i); return 1;
    }
    bool divide = i & 1;
    native_q = native_conditional_div64(high, low, divisor, &native_rem, divide);
    lift_q = lift_conditional_div64(high, low, divisor, &lift_rem, divide);
    if (native_q != lift_q || native_rem != lift_rem) {
      fprintf(stderr, "conditional DIV64r mismatch at %u\n", i); return 1;
    }
  }
  puts("DIV64r: 200000 native differential inputs including zero-high and conditional sites");
}
'''


def run(*args, **kwargs):
    subprocess.run([str(arg) for arg in args], check=True, **kwargs)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--out', type=Path, help='retain compiler and differential artifacts')
    args = parser.parse_args()
    if args.out:
        args.out.mkdir(parents=True, exist_ok=True)
    with nullcontext(args.out) if args.out else tempfile.TemporaryDirectory(prefix="asm-div64-") as directory:
        out = Path(directory)
        flags = subprocess.check_output(
            ["llvm-config", "--cxxflags", "--ldflags", "--libs",
             "core", "passes", "mc", "mcparser"], text=True).split()
        subprocess.run([str(arg) for arg in ('clang++', '-fPIC', '-shared', PASS, '-o', out / 'pass.so', *flags, '-I' + str(ROOT / 'kernel/tools/lib'), '-l:libbpf.so.1', '-lelf', '-lz', '-Wl,-z,defs')], check=True)
        (out / "native.ll").write_text(IR.replace("@lift_", "@native_"))
        (out / "input.ll").write_text(IR)
        (out / "negative.ll").write_text(NEGATIVE)
        (out / "table.tsv").write_text("")
        subprocess.run([str(arg) for arg in ('llc', '-mtriple=x86_64-pc-linux-gnu', '-filetype=obj', out / 'native.ll', '-o', out / 'native.o')], check=True)
        env = dict(os.environ, P_X86_TABLE=str(out / "table.tsv"))
        subprocess.run([str(arg) for arg in ('opt', '-load-pass-plugin=' + str(out / 'pass.so'), '-passes=p-x86-lower,verify', '-S', out / 'input.ll', '-o', out / 'lifted.ll')], check=True, env=env)
        if " asm " in (out / "lifted.ll").read_text():
            raise RuntimeError("DIV64r remained inline assembly")
        subprocess.run([str(arg) for arg in ('opt', '-load-pass-plugin=' + str(out / 'pass.so'), '-passes=p-x86-lower,verify', '-S', out / 'negative.ll', '-o', out / 'negative-lifted.ll')], check=True, env=env)
        if (out / "negative-lifted.ll").read_text().count(" asm ") != 2:
            raise RuntimeError("guarded DIV64r was lifted")
        subprocess.run([str(arg) for arg in ('llc', '-mtriple=x86_64-pc-linux-gnu', '-filetype=obj', out / 'lifted.ll', '-o', out / 'lifted.o')], check=True)
        subprocess.run([str(arg) for arg in ('llc', '-mtriple=bpf', '-mcpu=v3', '-filetype=obj', out / 'lifted.ll', '-o', out / 'lifted-bpf.o')], check=True)
        (out / "harness.c").write_text(HARNESS)
        subprocess.run([str(arg) for arg in ('clang', '-O2', out / 'harness.c', out / 'native.o', out / 'lifted.o', '-o', out / 'compare')], check=True)
        subprocess.run([str(arg) for arg in (out / 'compare',)], check=True)
