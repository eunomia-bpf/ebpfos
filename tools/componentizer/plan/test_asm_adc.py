import shutil
from tests.toolchain import build
#!/usr/bin/env python3
"""Compare parsed ADD/ADC carry chains with native x86."""
from pathlib import Path
import os
import subprocess
import tempfile

ROOT = Path(__file__).resolve().parents[3]
PASS = ROOT / "tools/componentizer/plan/x86_ir_pass.cpp"
IR = r'''
target triple = "x86_64-pc-linux-gnu"
define i64 @lift_carry64(i64 %a, i64 %b) {
  %result = call i64 asm "addq $1,$0\0A\09adcq $$0,$0", "=r,r,0,~{dirflag},~{fpsr},~{flags}"(i64 %b, i64 %a)
  ret i64 %result
}
define i64 @lift_chain64(i64 %a, i64 %b, i64 %c) {
  %result = call i64 asm "addq $1,$0\0A\09adcq $2,$0", "=r,r,r,0,~{dirflag},~{fpsr},~{flags}"(i64 %b, i64 %c, i64 %a)
  ret i64 %result
}
define i32 @lift_carry32(i32 %a, i32 %b) {
  %result = call i32 asm "addl $1,$0\0A\09adcl $$0,$0", "=r,r,0,~{dirflag},~{fpsr},~{flags}"(i32 %b, i32 %a)
  ret i32 %result
}
define i32 @lift_wrap32(i32 %a, i32 %b) {
  %result = call i32 asm "  addl $1,$0\0A  adcl $$0xffff,$0", "=r,r,0,~{dirflag},~{fpsr},~{flags}"(i32 %b, i32 %a)
  ret i32 %result
}
'''
NEGATIVE = r'''
target triple = "x86_64-pc-linux-gnu"
define i64 @no_prior_flags(i64 %a) {
  %result = call i64 asm "adcq $$0,$0", "=r,0,~{dirflag},~{fpsr},~{flags}"(i64 %a)
  ret i64 %result
}
define i64 @section_chain(i64 %a, i64 %b) {
  %result = call i64 asm ".pushsection .discard.test\0A.popsection\0Aaddq $1,$0\0Aadcq $$0,$0", "=r,r,0,~{dirflag},~{fpsr},~{flags}"(i64 %b, i64 %a)
  ret i64 %result
}
'''
HARNESS = r'''
#include <stdint.h>
#include <stdio.h>
extern uint64_t native_carry64(uint64_t, uint64_t), lift_carry64(uint64_t, uint64_t);
extern uint64_t native_chain64(uint64_t, uint64_t, uint64_t), lift_chain64(uint64_t, uint64_t, uint64_t);
extern uint32_t native_carry32(uint32_t, uint32_t), lift_carry32(uint32_t, uint32_t);
extern uint32_t native_wrap32(uint32_t, uint32_t), lift_wrap32(uint32_t, uint32_t);
static uint64_t seed = 0x2f87d01ab6e49c35ULL;
static uint64_t random_word(void) {
  seed ^= seed << 13; seed ^= seed >> 7; seed ^= seed << 17; return seed;
}
static int check(uint64_t a, uint64_t b, uint64_t c) {
  if (native_carry64(a, b) != lift_carry64(a, b) ||
      native_carry32((uint32_t)a, (uint32_t)b) !=
          lift_carry32((uint32_t)a, (uint32_t)b) ||
      native_wrap32((uint32_t)a, (uint32_t)b) !=
          lift_wrap32((uint32_t)a, (uint32_t)b) ||
      native_chain64(a, b, c) != lift_chain64(a, b, c)) {
    fprintf(stderr, "ADD/ADC mismatch: %llx %llx %llx\n",
            (unsigned long long)a, (unsigned long long)b,
            (unsigned long long)c);
    return 1;
  }
  return 0;
}
int main(void) {
  const uint64_t edges[] = {0, 1, 2, UINT64_MAX, UINT64_MAX-1,
                            0x7fffffffffffffffULL, 0x8000000000000000ULL};
  for (unsigned i=0; i<sizeof(edges)/sizeof(edges[0]); ++i)
    for (unsigned j=0; j<sizeof(edges)/sizeof(edges[0]); ++j)
      for (unsigned k=0; k<sizeof(edges)/sizeof(edges[0]); ++k)
        if (check(edges[i], edges[j], edges[k])) return 1;
  for (unsigned i=0; i<100000; ++i)
    if (check(random_word(), random_word(), random_word())) return 1;
  puts("ADD/ADC 32/64: 100000 native differential inputs plus edges");
}
'''


def run(*args, **kwargs):
    subprocess.run([str(arg) for arg in args], check=True, **kwargs)


def main():
    with tempfile.TemporaryDirectory(prefix="asm-adc-") as directory:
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
            raise RuntimeError("an ADD/ADC fixture remained inline assembly")
        subprocess.run([str(arg) for arg in ('opt', '-load-pass-plugin=' + str(out / 'pass.so'), '-passes=p-x86-lower,verify', '-S', out / 'negative.ll', '-o', out / 'negative-lifted.ll')], check=True, env=env)
        if (out / "negative-lifted.ll").read_text().count(" asm ") != 1:
            raise RuntimeError("ADC without prior flags must remain native; empty discard sections may lower")
        subprocess.run([str(arg) for arg in ('llc', '-mtriple=x86_64-pc-linux-gnu', '-filetype=obj', out / 'lifted.ll', '-o', out / 'lifted.o')], check=True)
        subprocess.run([str(arg) for arg in ('llc', '-mtriple=bpf', '-mcpu=v3', '-filetype=obj', out / 'lifted.ll', '-o', out / 'lifted-bpf.o')], check=True)
        (out / "harness.c").write_text(HARNESS)
        subprocess.run([str(arg) for arg in ('clang', '-O2', out / 'harness.c', out / 'native.o', out / 'lifted.o', '-o', out / 'compare')], check=True)
        subprocess.run([str(arg) for arg in (out / 'compare',)], check=True)
