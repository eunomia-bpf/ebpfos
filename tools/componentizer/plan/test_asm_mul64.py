import shutil
from tests.toolchain import build
#!/usr/bin/env python3
"""Compare parsed MUL64r lowering with native x86 mulq."""
from pathlib import Path
import os
import subprocess
import tempfile

ROOT = Path(__file__).resolve().parents[3]
PASS = ROOT / "tools/componentizer/plan/x86_ir_pass.cpp"
IR = r'''
target triple = "x86_64-pc-linux-gnu"
define i64 @lift_mul64(i64 %a, i64 %b, ptr %high_out) {
  %pair = call { i64, i64 } asm "mulq $2", "={ax},={dx},rm,0,~{dirflag},~{fpsr},~{flags}"(i64 %b, i64 %a)
  %low = extractvalue { i64, i64 } %pair, 0
  %high = extractvalue { i64, i64 } %pair, 1
  store i64 %high, ptr %high_out
  ret i64 %low
}
'''
NEGATIVE = r'''
target triple = "x86_64-pc-linux-gnu"
define { i64, i64 } @wrong_opcode(i64 %a, i64 %b) {
  %pair = call { i64, i64 } asm "imulq $2", "={ax},={dx},rm,0,~{dirflag},~{fpsr},~{flags}"(i64 %b, i64 %a)
  ret { i64, i64 } %pair
}
define { i64, i64 } @section_opcode(i64 %a, i64 %b) {
  %pair = call { i64, i64 } asm ".pushsection .discard.test\0A.popsection\0Amulq $2", "={ax},={dx},rm,0,~{dirflag},~{fpsr},~{flags}"(i64 %b, i64 %a)
  ret { i64, i64 } %pair
}
'''
HARNESS = r'''
#include <stdint.h>
#include <stdio.h>
extern uint64_t native_mul64(uint64_t, uint64_t, uint64_t *);
extern uint64_t lift_mul64(uint64_t, uint64_t, uint64_t *);
static uint64_t seed = 0x54e901abff208c71ULL;
static uint64_t random_word(void) {
  seed ^= seed << 13; seed ^= seed >> 7; seed ^= seed << 17; return seed;
}
int main(void) {
  for (unsigned i = 0; i < 100000; ++i) {
    uint64_t a = random_word(), b = random_word();
    uint64_t native_high = 0, lift_high = 0;
    uint64_t native_low = native_mul64(a, b, &native_high);
    uint64_t lift_low = lift_mul64(a, b, &lift_high);
    if (native_low != lift_low || native_high != lift_high) {
      fprintf(stderr, "MUL64r mismatch at %u\n", i); return 1;
    }
  }
  puts("MUL64r: 100000 native differential inputs");
}
'''


def run(*args, **kwargs):
    subprocess.run([str(arg) for arg in args], check=True, **kwargs)


def main():
    with tempfile.TemporaryDirectory(prefix="asm-mul64-") as directory:
        out = Path(directory)
        flags = subprocess.check_output(
            ["llvm-config", "--cxxflags", "--ldflags", "--libs",
             "core", "passes", "mc", "mcparser"], text=True).split()
        shutil.copy2(build('plan/x86_ir_pass.cpp', plugin=True), out / 'pass.so')
        (out / "native.ll").write_text(IR.replace("@lift_", "@native_"))
        (out / "input.ll").write_text(IR)
        (out / "negative.ll").write_text(NEGATIVE)
        (out / "table.tsv").write_text("")
        subprocess.run([str(arg) for arg in ('llc', '-mtriple=x86_64-pc-linux-gnu', '-filetype=obj', out / 'native.ll', '-o', out / 'native.o')], check=True)
        env = dict(os.environ, P_X86_TABLE=str(out / "table.tsv"))
        subprocess.run([str(arg) for arg in ('opt', '-load-pass-plugin=' + str(out / 'pass.so'), '-passes=p-x86-lower,verify', '-S', out / 'input.ll', '-o', out / 'lifted.ll')], check=True, env=env)
        if " asm " in (out / "lifted.ll").read_text():
            raise RuntimeError("MUL64r remained inline assembly")
        subprocess.run([str(arg) for arg in ('opt', '-load-pass-plugin=' + str(out / 'pass.so'), '-passes=p-x86-lower,verify', '-S', out / 'negative.ll', '-o', out / 'negative-lifted.ll')], check=True, env=env)
        if (out / "negative-lifted.ll").read_text().count(" asm ") != 1:
            raise RuntimeError("signed multiply must remain native; empty discard sections may lower")
        subprocess.run([str(arg) for arg in ('llc', '-mtriple=x86_64-pc-linux-gnu', '-filetype=obj', out / 'lifted.ll', '-o', out / 'lifted.o')], check=True)
        subprocess.run([str(arg) for arg in ('llc', '-mtriple=bpf', '-mcpu=v3', '-filetype=obj', out / 'lifted.ll', '-o', out / 'lifted-bpf.o')], check=True)
        (out / "harness.c").write_text(HARNESS)
        subprocess.run([str(arg) for arg in ('clang', '-O2', out / 'harness.c', out / 'native.o', out / 'lifted.o', '-o', out / 'compare')], check=True)
        subprocess.run([str(arg) for arg in (out / 'compare',)], check=True)
