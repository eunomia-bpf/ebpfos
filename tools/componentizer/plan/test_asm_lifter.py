#!/usr/bin/env python3
"""Compare native x86 inline asm with the same module after MC opcode lifting.

Every fixture is a real inline-asm template the lifter accepts; the native
module is the identical template with the function renamed, so a mismatch is a
defect in the lifter, reported with the exact failing input.
"""
from tools import toolchain
from pathlib import Path
import os
import json
import subprocess
import tempfile


ROOT = Path(__file__).resolve().parents[3]
SOURCE = ROOT / "tools/componentizer/plan/x86_ir_pass.cpp"
BODY = r'''
target datalayout = "e-m:e-p270:32:32-p271:32:32-p272:64:64-i64:64-i128:128-f80:128-n8:16:32:64-S128"
target triple = "x86_64-pc-linux-gnu"
define i32 @lift_bsf32(i32 %a, i32 %old) {
  %v = call i32 asm "bsfl $1,$0", "=r,r,0,~{dirflag},~{fpsr},~{flags}"(i32 %a, i32 %old)
  ret i32 %v
}
define i32 @lift_bsf32_simple(i32 %a) {
  %v = call i32 asm "bsfl $1,$0", "=r,r,~{dirflag},~{fpsr},~{flags}"(i32 %a)
  ret i32 %v
}
define i64 @lift_bsr64(i64 %a) {
  %v = call i64 asm "bsrq $1,$0", "=r,r,~{dirflag},~{fpsr},~{flags}"(i64 %a)
  ret i64 %v
}
define i32 @lift_tzcnt32(i32 %a) {
  %v = call i32 asm "tzcntl $1,$0", "=r,r,~{dirflag},~{fpsr},~{flags}"(i32 %a)
  ret i32 %v
}
define i64 @lift_tzcnt64(i64 %a) {
  %v = call i64 asm "tzcntq $1,$0", "=r,r,~{dirflag},~{fpsr},~{flags}"(i64 %a)
  ret i64 %v
}
define i32 @lift_lzcnt32(i32 %a) {
  %v = call i32 asm "lzcntl $1,$0", "=r,r,~{dirflag},~{fpsr},~{flags}"(i32 %a)
  ret i32 %v
}
define i64 @lift_lzcnt64(i64 %a) {
  %v = call i64 asm "lzcntq $1,$0", "=r,r,~{dirflag},~{fpsr},~{flags}"(i64 %a)
  ret i64 %v
}
define i32 @lift_bsr64_tied(i64 %a, i32 %old) {
  %v = call i32 asm "bsrq $1,${0:q}", "=r,r,0,~{dirflag},~{fpsr},~{flags}"(i64 %a, i32 %old)
  ret i32 %v
}
define i32 @lift_bsr32(i32 %a, i32 %old) {
  %v = call i32 asm "bsrl $1,$0", "=r,r,0,~{dirflag},~{fpsr},~{flags}"(i32 %a, i32 %old)
  ret i32 %v
}
define i32 @lift_mov(i32 %a) {
  %v = call i32 asm "movl $1,$0", "=r,r,~{dirflag},~{fpsr},~{flags}"(i32 %a)
  ret i32 %v
}
define i32 @lift_not32(i32 %a) {
  %v = call i32 asm "notl $0", "=r,0,~{dirflag},~{fpsr},~{flags}"(i32 %a)
  ret i32 %v
}
define i64 @lift_not64(i64 %a) {
  %v = call i64 asm "notq $0", "=r,0,~{dirflag},~{fpsr},~{flags}"(i64 %a)
  ret i64 %v
}
define i32 @lift_mov_not_constant() {
  %v = call i32 asm "mov $$~0xfa1e0ff3, $0\0A\09not $0\0A\09", "=&r,~{dirflag},~{fpsr},~{flags}"()
  ret i32 %v
}
define i64 @lift_mov64_imm() {
  %v = call i64 asm "movabsq $$0x123456789abcdef0, $0", "=r,~{dirflag},~{fpsr},~{flags}"()
  ret i64 %v
}
define i64 @lift_movq(i64 %a) {
  %v = call i64 asm "movq $1,$0", "=r,r,~{dirflag},~{fpsr},~{flags}"(i64 %a)
  ret i64 %v
}
define i32 @lift_add(i32 %a, i32 %old) {
  %v = call i32 asm "addl $1,$0", "=r,r,0,~{dirflag},~{fpsr},~{flags}"(i32 %a, i32 %old)
  ret i32 %v
}
define i32 @lift_sub(i32 %a, i32 %old) {
  %v = call i32 asm "subl $1,$0", "=r,r,0,~{dirflag},~{fpsr},~{flags}"(i32 %a, i32 %old)
  ret i32 %v
}
define i32 @lift_and(i32 %a, i32 %old) {
  %v = call i32 asm "andl $1,$0", "=r,r,0,~{dirflag},~{fpsr},~{flags}"(i32 %a, i32 %old)
  ret i32 %v
}
define i32 @lift_or(i32 %a, i32 %old) {
  %v = call i32 asm "orl $1,$0", "=r,r,0,~{dirflag},~{fpsr},~{flags}"(i32 %a, i32 %old)
  ret i32 %v
}
define i32 @lift_xor(i32 %a, i32 %old) {
  %v = call i32 asm "xorl $1,$0", "=r,r,0,~{dirflag},~{fpsr},~{flags}"(i32 %a, i32 %old)
  ret i32 %v
}
define i64 @lift_addq(i64 %a, i64 %old) {
  %v = call i64 asm "addq $1,$0", "=r,r,0,~{dirflag},~{fpsr},~{flags}"(i64 %a, i64 %old)
  ret i64 %v
}
define i64 @lift_subq(i64 %a, i64 %old) {
  %v = call i64 asm "subq $1,$0", "=r,r,0,~{dirflag},~{fpsr},~{flags}"(i64 %a, i64 %old)
  ret i64 %v
}
define i64 @lift_andq(i64 %a, i64 %old) {
  %v = call i64 asm "andq $1,$0", "=r,r,0,~{dirflag},~{fpsr},~{flags}"(i64 %a, i64 %old)
  ret i64 %v
}
define i64 @lift_orq(i64 %a, i64 %old) {
  %v = call i64 asm "orq $1,$0", "=r,r,0,~{dirflag},~{fpsr},~{flags}"(i64 %a, i64 %old)
  ret i64 %v
}
define i64 @lift_xorq(i64 %a, i64 %old) {
  %v = call i64 asm "xorq $1,$0", "=r,r,0,~{dirflag},~{fpsr},~{flags}"(i64 %a, i64 %old)
  ret i64 %v
}
define i32 @lift_addi(i32 %a) {
  %v = call i32 asm "addl $$7,$0", "=r,0,~{dirflag},~{fpsr},~{flags}"(i32 %a)
  ret i32 %v
}
define i32 @lift_subi(i32 %a) {
  %v = call i32 asm "subl $$7,$0", "=r,0,~{dirflag},~{fpsr},~{flags}"(i32 %a)
  ret i32 %v
}
define i32 @lift_andi(i32 %a) {
  %v = call i32 asm "andl $$15,$0", "=r,0,~{dirflag},~{fpsr},~{flags}"(i32 %a)
  ret i32 %v
}
define i32 @lift_ori(i32 %a) {
  %v = call i32 asm "orl $$9,$0", "=r,0,~{dirflag},~{fpsr},~{flags}"(i32 %a)
  ret i32 %v
}
define i32 @lift_xori(i32 %a) {
  %v = call i32 asm "xorl $$3,$0", "=r,0,~{dirflag},~{fpsr},~{flags}"(i32 %a)
  ret i32 %v
}
define i64 @lift_addqi(i64 %a) {
  %v = call i64 asm "addq $$7,$0", "=r,0,~{dirflag},~{fpsr},~{flags}"(i64 %a)
  ret i64 %v
}
define i64 @lift_andqi(i64 %a) {
  %v = call i64 asm "andq $$15,$0", "=r,0,~{dirflag},~{fpsr},~{flags}"(i64 %a)
  ret i64 %v
}
define i32 @lift_shl(i32 %old) {
  %v = call i32 asm "shll $$3,$0", "=r,0,~{dirflag},~{fpsr},~{flags}"(i32 %old)
  ret i32 %v
}
define i32 @lift_shr(i32 %old) {
  %v = call i32 asm "shrl $$3,$0", "=r,0,~{dirflag},~{fpsr},~{flags}"(i32 %old)
  ret i32 %v
}
define i32 @lift_sar(i32 %old) {
  %v = call i32 asm "sarl $$3,$0", "=r,0,~{dirflag},~{fpsr},~{flags}"(i32 %old)
  ret i32 %v
}
define i64 @lift_shlq(i64 %old) {
  %v = call i64 asm "shlq $$3,$0", "=r,0,~{dirflag},~{fpsr},~{flags}"(i64 %old)
  ret i64 %v
}
define i64 @lift_shrq(i64 %old) {
  %v = call i64 asm "shrq $$3,$0", "=r,0,~{dirflag},~{fpsr},~{flags}"(i64 %old)
  ret i64 %v
}
define i64 @lift_sarq(i64 %old) {
  %v = call i64 asm "sarq $$3,$0", "=r,0,~{dirflag},~{fpsr},~{flags}"(i64 %old)
  ret i64 %v
}
define i32 @lift_addneg(i32 %a) {
  %v = call i32 asm "addl $$-1,$0", "=r,0,~{dirflag},~{fpsr},~{flags}"(i32 %a)
  ret i32 %v
}
define i32 @lift_andneg(i32 %a) {
  %v = call i32 asm "andl $$-16,$0", "=r,0,~{dirflag},~{fpsr},~{flags}"(i32 %a)
  ret i32 %v
}
define i64 @lift_subqi(i64 %a) {
  %v = call i64 asm "subq $$7,$0", "=r,0,~{dirflag},~{fpsr},~{flags}"(i64 %a)
  ret i64 %v
}
define i64 @lift_orqi(i64 %a) {
  %v = call i64 asm "orq $$9,$0", "=r,0,~{dirflag},~{fpsr},~{flags}"(i64 %a)
  ret i64 %v
}
define i64 @lift_xorqi(i64 %a) {
  %v = call i64 asm "xorq $$3,$0", "=r,0,~{dirflag},~{fpsr},~{flags}"(i64 %a)
  ret i64 %v
}
define i64 @lift_addqneg(i64 %a) {
  %v = call i64 asm "addq $$-1,$0", "=r,0,~{dirflag},~{fpsr},~{flags}"(i64 %a)
  ret i64 %v
}
define i64 @lift_andqneg(i64 %a) {
  %v = call i64 asm "andq $$-16,$0", "=r,0,~{dirflag},~{fpsr},~{flags}"(i64 %a)
  ret i64 %v
}
define i64 @lift_bsf64(i64 %a, i64 %old) {
  %v = call i64 asm "bsfq $1,$0", "=r,r,0,~{dirflag},~{fpsr},~{flags}"(i64 %a, i64 %old)
  ret i64 %v
}
define i32 @lift_sequence(i32 %a, i32 %b) {
  %v = call i32 asm "movl $1,$0; addl $2,$0", "=r,r,r,~{dirflag},~{fpsr},~{flags}"(i32 %a, i32 %b)
  ret i32 %v
}
'''
HARNESS = r'''
#include <stdio.h>
#define DEC1_32(n) extern unsigned lift_##n(unsigned), native_##n(unsigned);
#define DEC2_32(n) extern unsigned lift_##n(unsigned,unsigned), native_##n(unsigned,unsigned);
#define DEC1_64(n) extern unsigned long long lift_##n(unsigned long long), native_##n(unsigned long long);
#define DEC2_64(n) extern unsigned long long lift_##n(unsigned long long,unsigned long long), native_##n(unsigned long long,unsigned long long);
DEC2_32(bsf32) DEC2_32(bsr32) DEC1_32(mov) DEC2_32(add) DEC2_32(sub)
DEC1_32(bsf32_simple)
DEC2_32(and) DEC2_32(or) DEC2_32(xor) DEC1_32(addi) DEC1_32(subi) DEC1_32(andi)
DEC1_32(ori) DEC1_32(xori) DEC1_32(shl) DEC1_32(shr) DEC1_32(sar) DEC2_32(sequence)
DEC1_32(addneg) DEC1_32(andneg)
DEC1_32(tzcnt32) DEC1_32(lzcnt32)
DEC1_32(not32)
extern unsigned lift_mov_not_constant(void), native_mov_not_constant(void);
extern unsigned long long lift_mov64_imm(void), native_mov64_imm(void);
DEC1_64(bsr64) DEC2_64(bsr64_tied) DEC1_64(movq) DEC2_64(addq) DEC2_64(subq)
DEC2_64(andq) DEC2_64(orq) DEC2_64(xorq) DEC1_64(addqi) DEC1_64(andqi)
DEC1_64(shlq) DEC1_64(shrq) DEC1_64(sarq)
DEC1_64(subqi) DEC1_64(orqi) DEC1_64(xorqi) DEC1_64(addqneg) DEC1_64(andqneg)
DEC2_64(bsf64)
DEC1_64(tzcnt64) DEC1_64(lzcnt64)
DEC1_64(not64)
static unsigned long long seed = 0x31a68c9de4b72f05ULL;
static unsigned long long random_word(void) {
  seed ^= seed << 13; seed ^= seed >> 7; seed ^= seed << 17; return seed;
}
#define CHECK1_32(name) do { unsigned v=(unsigned)random_word(); \
  unsigned L=lift_##name(v), N=native_##name(v); if (L!=N) { \
  fprintf(stderr,#name" mismatch: v=0x%08x lift=0x%08x native=0x%08x\n",v,L,N); return 1; } } while (0)
#define CHECK2_32(name) do { unsigned a=(unsigned)random_word(), b=(unsigned)random_word(); \
  unsigned L=lift_##name(a,b), N=native_##name(a,b); if (L!=N) { \
  fprintf(stderr,#name" mismatch: a=0x%08x b=0x%08x lift=0x%08x native=0x%08x\n",a,b,L,N); return 1; } } while (0)
#define CHECK1_64(name) do { unsigned long long v=random_word(); \
  unsigned long long L=lift_##name(v), N=native_##name(v); if (L!=N) { \
  fprintf(stderr,#name" mismatch: v=0x%016llx lift=0x%016llx native=0x%016llx\n",v,L,N); return 1; } } while (0)
#define CHECK2_64(name) do { unsigned long long a=random_word(), b=random_word(); \
  unsigned long long L=lift_##name(a,b), N=native_##name(a,b); if (L!=N) { \
  fprintf(stderr,#name" mismatch: a=0x%016llx b=0x%016llx lift=0x%016llx native=0x%016llx\n",a,b,L,N); return 1; } } while (0)
int main(void) {
  for (unsigned i = 0; i < 100000; ++i) {
    CHECK2_32(bsf32); CHECK2_32(bsr32); CHECK2_32(add); CHECK2_32(sub);
    CHECK1_32(bsf32_simple);
    CHECK2_32(and); CHECK2_32(or); CHECK2_32(xor); CHECK2_32(sequence);
    CHECK1_32(mov); CHECK1_32(addi); CHECK1_32(subi); CHECK1_32(andi);
    CHECK1_32(ori); CHECK1_32(xori); CHECK1_32(shl); CHECK1_32(shr); CHECK1_32(sar);
    CHECK1_32(addneg); CHECK1_32(andneg);
    CHECK1_32(tzcnt32); CHECK1_32(lzcnt32);
    CHECK1_32(not32);
    CHECK2_64(addq); CHECK2_64(subq); CHECK2_64(andq); CHECK2_64(orq); CHECK2_64(xorq);
    CHECK1_64(movq); CHECK1_64(addqi); CHECK1_64(andqi);
    CHECK1_64(shlq); CHECK1_64(shrq); CHECK1_64(sarq);
    CHECK2_64(bsf64);
    CHECK1_64(tzcnt64); CHECK1_64(lzcnt64);
    CHECK1_64(not64);
    CHECK1_64(subqi); CHECK1_64(orqi); CHECK1_64(xorqi);
    CHECK1_64(addqneg); CHECK1_64(andqneg);
    unsigned long long x = random_word();
    if (x && lift_bsr64(x) != native_bsr64(x)) {
      fprintf(stderr,"bsr64 mismatch: v=0x%016llx lift=0x%016llx native=0x%016llx\n",
              x, lift_bsr64(x), native_bsr64(x));
      return 1;
    }
    unsigned long long old = random_word();
    if (lift_bsr64_tied(x, (unsigned)old) != native_bsr64_tied(x, (unsigned)old)) {
      fprintf(stderr,"bsr64_tied mismatch: v=0x%016llx old=0x%08x\n",
              x, (unsigned)old);
      return 1;
    }
  }
  if (lift_tzcnt32(0) != native_tzcnt32(0) ||
      lift_lzcnt32(0) != native_lzcnt32(0) ||
      lift_tzcnt64(0) != native_tzcnt64(0) ||
      lift_lzcnt64(0) != native_lzcnt64(0)) {
    fputs("zero count mismatch\n", stderr);
    return 1;
  }
  if (lift_mov_not_constant() != native_mov_not_constant()) {
    fputs("mov/not constant mismatch\n", stderr);
    return 1;
  }
  if (lift_mov64_imm() != native_mov64_imm()) {
    fputs("mov64 immediate mismatch\n", stderr);
    return 1;
  }
  puts("MC opcode native differential fixtures: match");
}
'''



def main():
    with tempfile.TemporaryDirectory(prefix="asm-lifter-") as directory:
        out = Path(directory)
        plugin = toolchain.path('test-plan-x86_ir_pass-plugin')
        inventory_input = out/'inventory.ll'
        inventory_input.write_text(BODY + '''
define void @inventory_one() {
  call void asm sideeffect "cli; sti", "~{memory}"()
  call void asm sideeffect "cli; sti", "~{memory}"()
  ret void
}
define void @inventory_two() {
  call void asm sideeffect "cli; sti", "~{memory}"()
  ret void
}
define void @inventory_unknown() {
  call void asm sideeffect "this_is_not_an_x86_opcode", "~{memory}"()
  ret void
}
''')
        reports = []
        for jobs in (1, 4):
            report = out/f'inventory-{jobs}.json'
            subprocess.run(['opt', '-load-pass-plugin='+str(plugin),
                '-passes=p-x86-inline-mc-inventory,verify', '-disable-output', str(inventory_input)],
                check=True, env=dict(os.environ, JOBS=str(jobs), P_X86_INLINE_MC_REPORT=str(report)))
            result = json.loads(report.read_text())
            assert result.pop('decode_workers') == jobs
            reports.append(result)
        assert reports[0] == reports[1]
        form, = [row for row in reports[0]['templates'] if row['asm'] == 'cli; sti']
        assert form['opcodes'] == ['CLI', 'STI'] and form['sites'] == 3
        assert form['function_sites'] == {'inventory_one': 2, 'inventory_two': 1}
        failed, = [row for row in reports[0]['templates'] if row['asm'] == 'this_is_not_an_x86_opcode']
        assert failed['status'] == 'MC parse failed' and not failed['opcodes']
        (out / "native.ll").write_text(BODY.replace("@lift_", "@native_"))
        (out / "input.ll").write_text(BODY)
        (out / "table.tsv").write_text("")
        subprocess.run([str(arg) for arg in ('llc', '-mtriple=x86_64-pc-linux-gnu', '-filetype=obj', out / 'native.ll', '-o', out / 'native.o')], check=True)
        subprocess.run([str(arg) for arg in ('opt', '-load-pass-plugin=' + str(plugin), '-passes=p-x86-lower,verify', '-S', out / 'input.ll', '-o', out / 'lifted.ll')], check=True, env=dict(os.environ, P_X86_TABLE=str(out / 'table.tsv')))
        remaining = [line for line in (out / "lifted.ll").read_text().splitlines()
                     if ' asm "' in line]
        if remaining:
            raise RuntimeError("a differential fixture remained inline assembly: " +
                               remaining[0])
        subprocess.run([str(arg) for arg in ('llc', '-mtriple=x86_64-pc-linux-gnu', '-filetype=obj', out / 'lifted.ll', '-o', out / 'lifted.o')], check=True)
        counts = toolchain.path('test-whole_kernel-lower_cttz-plugin')
        subprocess.run([str(arg) for arg in ('opt-18', '-load-pass-plugin=' + str(counts), '-passes=ebpfos-lower-cttz,verify', out / 'lifted.ll', '-o', out / 'bpf.bc')], check=True)
        subprocess.run([str(arg) for arg in ('llc', '-mtriple=bpf', '-mcpu=v3', '-filetype=obj', out / 'bpf.bc', '-o', out / 'lifted-bpf.o')], check=True)
        (out / "harness.c").write_text(HARNESS)
        subprocess.run([str(arg) for arg in ('clang', '-O2', out / 'harness.c', out / 'native.o', out / 'lifted.o', '-o', out / 'compare')], check=True)
        subprocess.run([str(arg) for arg in (out / 'compare',)], check=True)
