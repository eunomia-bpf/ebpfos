#!/usr/bin/env python3
"""Native differentials for MC-bound REP STOS and its returned operands."""
import os
from pathlib import Path
import subprocess
import tempfile

ROOT = Path(__file__).resolve().parents[3]
SOURCE = r'''
#include <stdint.h>
#define JOIN_(a,b) a##b
#define JOIN(a,b) JOIN_(a,b)
#define NAME(n) JOIN(PREFIX,n)
#define FILL(name, instruction) \
uintptr_t NAME(name)(unsigned char *p, uint64_t count, uint64_t value) { \
  unsigned char *start = p; \
  __asm__ volatile(instruction : "+c"(count), "+D"(p) : "a"(value) : "memory", "cc"); \
  return ((uintptr_t)p - (uintptr_t)start) ^ count; \
}
FILL(byte, "rep stosb")
FILL(word, "rep stosw")
FILL(longword, "rep stosl")
FILL(quad, "rep stosq")
FILL(shifted, "shrq $67, %%rcx; rep stosq")
uintptr_t NAME(quad32)(unsigned char *p, uint64_t count, uint64_t value) {
  unsigned char *start = p;
  __asm__ volatile("rep stosq" : "+c"(count), "+D"(p) : "a"(0U) : "memory", "cc");
  return ((uintptr_t)p - (uintptr_t)start) ^ count;
}
uintptr_t NAME(stack)(unsigned char *p, uint64_t count, uint64_t value) {
  unsigned char *start = p;
  register uintptr_t sp __asm__("rsp");
  uintptr_t saved;
  __asm__ volatile("movq %%rsp,%0" : "=r"(saved));
  sp = saved;
  __asm__ volatile("shrq $3, %%rcx; rep stosq"
                   : "+r"(sp), "+D"(p), "+c"(count) : "a"(value) : "memory", "cc");
  return ((uintptr_t)p - (uintptr_t)start) ^ count ^ (sp ^ saved);
}
// The pinned kernel's ready form has independent fixed-SP input/output,
// rather than a numbered tie, and materializes zero through an i32 input.
uintptr_t NAME(pinned)(unsigned char *p, uint64_t count, uint64_t value) {
  unsigned char *start = p;
  register uintptr_t sp __asm__("rsp");
  uintptr_t saved;
  __asm__ volatile("movq %%rsp,%0" : "=r"(saved));
  sp = saved;
  __asm__ volatile("shrq $3, %%rcx; rep stosq"
                   : "=c"(count), "=D"(p), "=r"(sp)
                   : "a"(0U), "0"(count), "1"(p), "r"(sp) : "memory", "cc");
  return ((uintptr_t)p - (uintptr_t)start) ^ count ^ (sp ^ saved);
}
'''
HARNESS = r'''
#include <stdint.h>
#include <stdio.h>
#include <string.h>
typedef uintptr_t (*fill)(unsigned char *, uint64_t, uint64_t);
#define DECL(n) uintptr_t original_##n(unsigned char *,uint64_t,uint64_t); \
                uintptr_t lifted_##n(unsigned char *,uint64_t,uint64_t);
DECL(byte) DECL(word) DECL(longword) DECL(quad) DECL(shifted) DECL(stack) DECL(quad32) DECL(pinned) DECL(pair)
int main(void) {
  fill original[] = {original_byte,original_word,original_longword,original_quad,original_quad32,original_shifted,original_stack,original_pinned,original_pair};
  fill lifted[] = {lifted_byte,lifted_word,lifted_longword,lifted_quad,lifted_quad32,lifted_shifted,lifted_stack,lifted_pinned,lifted_pair};
  unsigned widths[] = {1,2,4,8,8};
  uint64_t seed = 7;
  const unsigned edges[] = {0,1,7,8,63,64,65,127,128,129,511,512};
  unsigned char a[4224], b[4224];
  for (unsigned i=0;i<10000;++i) {
    seed ^= seed << 13; seed ^= seed >> 7; seed ^= seed << 17;
    unsigned count = i < sizeof(edges)/sizeof(edges[0]) ? edges[i] : seed % 513;
    unsigned offset = 32 + (seed >> 16) % 32;
    for (unsigned f=0;f<9;++f) {
      memset(a,0xa7,sizeof(a)); memcpy(b,a,sizeof(a));
      unsigned n = f < 5 ? count : count*8 + (seed & 7);
      uintptr_t x = original[f](a+offset,n,seed), y = lifted[f](b+offset,n,seed);
      uintptr_t end = count * (f < 5 ? widths[f] : 8);
      if (x != y || x != end || memcmp(a,b,sizeof(a))) {
        fprintf(stderr,"STOS mismatch opcode=%u case=%u count=%u returns=%lu/%lu\n",f,i,n,x,y);
        return 1;
      }
    }
  }
  for (unsigned f=0;f<9;++f)
    if (original[f](0,0,seed) || lifted[f](0,0,seed)) return 2;
  puts("STOS_NATIVE_PASS comparisons=90009 widths=8/16/32/64 zero/tails/unaligned/guards/returns/SP/EAX/pinned/identity");
}
'''
PAIR = r'''
target triple = "x86_64-pc-linux-gnu"
declare i64 @llvm.read_register.i64(metadata)
declare void @llvm.write_register.i64(metadata, i64)
define i64 @lifted_pair(ptr %p, i64 %n, i64 %unused) {
 %sp = call i64 @llvm.read_register.i64(metadata !0)
 %r = call {i64,ptr,i64} asm sideeffect "shrq $$3, %rcx; rep stosq", "={cx},={di},={rsp},{ax},0,1,{rsp},~{memory},~{dirflag},~{fpsr},~{flags}"(i32 0,i64 %n,ptr %p,i64 %sp)
 %restored = extractvalue {i64,ptr,i64} %r, 2
 call void @llvm.write_register.i64(metadata !0, i64 %restored)
 %end = extractvalue {i64,ptr,i64} %r, 1
 %left = extractvalue {i64,ptr,i64} %r, 0
 %a = ptrtoint ptr %end to i64
 %b = ptrtoint ptr %p to i64
 %advanced = sub i64 %a, %b
 %value = xor i64 %advanced, %left
 ret i64 %value
}
!0 = !{!"rsp"}
'''
OPEN_STACK = PAIR.replace('@lifted_pair', '@live_stack').replace(
    '%value = xor i64 %advanced, %left', '%value = xor i64 %advanced, %restored') + r'''
define i64 @stack_change(ptr %p, i64 %n, i64 %unused) {
 %sp = call i64 @llvm.read_register.i64(metadata !0)
 %storage = alloca i8, i64 %n
 %r = call {i64,ptr,i64} asm sideeffect "rep stosb", "={cx},={di},={rsp},{ax},0,1,{rsp},~{memory}"(i8 0,i64 %n,ptr %p,i64 %sp)
 %restored = extractvalue {i64,ptr,i64} %r, 2
 call void @llvm.write_register.i64(metadata !0, i64 %restored)
 ret i64 0
}
'''
NEGATIVE = r'''
define {i64,ptr} @no_repeat(ptr %p, i64 %n, i64 %v) {
 %r = call {i64,ptr} asm sideeffect "stosq", "={cx},={di},{ax},0,1,~{memory}"(i64 %v,i64 %n,ptr %p)
 ret {i64,ptr} %r
}
define {i64,ptr} @direction(ptr %p, i64 %n, i64 %v) {
 %r = call {i64,ptr} asm sideeffect "std; rep stosq", "={cx},={di},{ax},0,1,~{memory}"(i64 %v,i64 %n,ptr %p)
 ret {i64,ptr} %r
}
define {i64,ptr} @exception(ptr %p, i64 %n, i64 %v) {
 %r = call {i64,ptr} asm sideeffect "rep stosq\0A.pushsection __ex_table\0A.popsection", "={cx},={di},{ax},0,1,~{memory}"(i64 %v,i64 %n,ptr %p)
 ret {i64,ptr} %r
}
define {i64,ptr} @address32(ptr %p, i64 %n, i64 %v) {
 %r = call {i64,ptr} asm sideeffect "addr32 rep stosq", "={cx},={di},{ax},0,1,~{memory}"(i64 %v,i64 %n,ptr %p)
 ret {i64,ptr} %r
}
define {i64,ptr} @missing_count(ptr %p, i64 %v) {
 %r = call {i64,ptr} asm sideeffect "rep stosq", "={cx},={di},{ax},1,~{memory}"(i64 %v,ptr %p)
 ret {i64,ptr} %r
}
define {i64,ptr} @other_shift(ptr %p, i64 %n, i64 %v) {
 %r = call {i64,ptr} asm sideeffect "shlq $$3,%rcx; rep stosq", "={cx},={di},{ax},0,1,~{memory}"(i64 %v,i64 %n,ptr %p)
 ret {i64,ptr} %r
}
define {i64,ptr} @narrow_accumulator(ptr %p, i64 %n, i8 %v) {
 %r = call {i64,ptr} asm sideeffect "rep stosq", "={cx},={di},{ax},0,1,~{memory}"(i8 %v,i64 %n,ptr %p)
 ret {i64,ptr} %r
}
define {i64,ptr} @repne(ptr %p, i64 %n, i64 %v) {
 %r = call {i64,ptr} asm sideeffect "repne stosq", "={cx},={di},{ax},0,1,~{memory}"(i64 %v,i64 %n,ptr %p)
 ret {i64,ptr} %r
}
define {i64,ptr} @live_eax(ptr %p, i64 %n, i32 %v) {
 %r = call {i64,ptr} asm sideeffect "rep stosq", "={cx},={di},{ax},0,1,~{memory}"(i32 %v,i64 %n,ptr %p)
 ret {i64,ptr} %r
}
'''


def run(*args, **kwargs):
    return subprocess.run(list(map(str, args)), check=True, **kwargs)


def main():
    plugin = Path(os.environ.get('P_STOS_PLUGIN', '.build/p-x86-active/string-store-final.so')).resolve()
    with tempfile.TemporaryDirectory(prefix='p-string-store-') as temporary:
        work = Path(temporary)
        (work/'source.c').write_text(SOURCE)
        (work/'harness.c').write_text(HARNESS)
        (work/'table.tsv').write_text('')
        env = dict(os.environ, P_X86_TABLE=str(work/'table.tsv'))
        subprocess.run(list(map(str, ('clang-18', '-O1', '-g', '-DPREFIX=original_', '-c', work / 'source.c', '-o', work / 'original.o'))), check=True)
        subprocess.run(list(map(str, ('clang-18', '-O1', '-g', '-DPREFIX=lifted_', '-emit-llvm', '-c', work / 'source.c', '-o', work / 'input.bc'))), check=True)
        (work/'pair.ll').write_text(PAIR)
        (work/'original-pair.ll').write_text(PAIR.replace('@lifted_pair', '@original_pair'))
        subprocess.run(list(map(str, ('llc-18', '-filetype=obj', work / 'original-pair.ll', '-o', work / 'original-pair.o'))), check=True)
        pair = subprocess.run(list(map(str, ('opt-18', '-load-pass-plugin=' + str(plugin), '-passes=p-x86-lower,verify', work / 'pair.ll', '-o', work / 'pair.bc'))), check=True, env=env, capture_output=True, text=True)
        if pair.stderr.count('P_ASM_SP_IDENTITY') != 1:
            raise RuntimeError(pair.stderr)
        subprocess.run(list(map(str, ('clang-18', '-O2', '-c', work / 'pair.bc', '-o', work / 'pair.o'))), check=True)
        subprocess.run(list(map(str, ('llc-18', '-mtriple=bpf', '-mcpu=v3', '-filetype=obj', work / 'pair.bc', '-o', work / 'pair-bpf.o'))), check=True)
        result = subprocess.run(list(map(str, ('opt-18', '-load-pass-plugin=' + str(plugin), '-passes=p-x86-lower,verify', work / 'input.bc', '-o', work / 'lifted.bc'))), check=True, env=env, capture_output=True, text=True)
        if result.stderr.count('P_ASM_STOS\t') != 8:
            raise RuntimeError(result.stderr)
        subprocess.run(list(map(str, ('clang-18', '-O2', '-c', work / 'lifted.bc', '-o', work / 'lifted.o'))), check=True)
        subprocess.run(list(map(str, ('clang-18', '-O2', work / 'harness.c', work / 'original.o', work / 'lifted.o', work / 'original-pair.o', work / 'pair.o', '-o', work / 'compare'))), check=True)
        subprocess.run(list(map(str, (work / 'compare',))), check=True)
        # Native stack-address reads have no BPF meaning. The other six
        # opcode fixtures emit BPF directly; their admission is measured by R.
        subprocess.run(list(map(str, ('llvm-extract-18', '--delete', '--func=lifted_stack', '--func=lifted_pinned', work / 'lifted.bc', '-o', work / 'bpf.bc'))), check=True)
        subprocess.run(list(map(str, ('llc-18', '-mtriple=bpf', '-mcpu=v3', '-filetype=obj', work / 'bpf.bc', '-o', work / 'bpf.o'))), check=True)
        (work/'negative.ll').write_text(NEGATIVE)
        result = subprocess.run(list(map(str, ('opt-18', '-load-pass-plugin=' + str(plugin), '-passes=p-x86-lower,verify', work / 'negative.ll', '-disable-output'))), check=True, env=env, capture_output=True, text=True)
        if 'P_ASM_STOS\t' in result.stderr or 'changed=0 unmapped=9' not in result.stderr:
            raise RuntimeError(result.stderr)
        (work/'open-stack.ll').write_text(OPEN_STACK)
        result = subprocess.run(list(map(str, ('opt-18', '-load-pass-plugin=' + str(plugin), '-passes=p-x86-lower,verify', work / 'open-stack.ll', '-S', '-o', work / 'open-stack-out.ll'))), check=True, env=env, capture_output=True, text=True)
        if 'P_ASM_SP_IDENTITY' in result.stderr:
            raise RuntimeError('live/intervening SP was erased')
        output = (work/'open-stack-out.ll').read_text()
        if output.count('call i64 @llvm.read_register') != 2 or output.count('call void @llvm.write_register') != 2:
            raise RuntimeError('open SP pair was changed')
        print('STOS_PASS exclusions=9 SP_exclusions=2 LLVM_verified=1 BPF_codegen=7')
