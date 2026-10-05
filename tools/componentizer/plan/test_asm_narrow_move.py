#!/usr/bin/env python3
"""Compare MC-decoded byte/word MOV stores with native x86 instructions."""
import os
from pathlib import Path
import subprocess
import tempfile

ROOT = Path(__file__).resolve().parents[3]
SOURCE = r'''
#include <stdint.h>
#define JOIN_(a,b) a##b
#define JOIN(a,b) JOIN_(a,b)
#define FN(n) JOIN(PREFIX,n)
void FN(reg8)(uint8_t *p, uint8_t n) {
  asm volatile("movb %1, %%gs:%0" : "=m"(*p) : "qi"(n));
}
void FN(reg16)(uint16_t *p, uint16_t n) {
  asm volatile("movw %1, %%gs:%0" : "=m"(*p) : "ri"(n));
}
void FN(imm8)(uint8_t *p, uint8_t n) {
  asm volatile("movb %1,%%gs:%0" : "=m"(*p) : "i"(-1));
}
void FN(imm16)(uint16_t *p, uint16_t n) {
  asm volatile("movw %1,%%gs:%0" : "=m"(*p) : "i"(-42));
}
void FN(high8)(uint8_t *p, uint8_t n) {
  asm volatile("movb %1,%%gs:%0" : "=m"(*p) : "i"(255));
}
void FN(high16)(uint16_t *p, uint16_t n) {
  asm volatile("movw %1,%%gs:%0" : "=m"(*p) : "i"(65535));
}
void FN(fixed8)(uint8_t *p, uint8_t n) {
  asm volatile("movb %1,%%gs:%0" : "=m"(*p) : "q"((uint8_t)0xa5));
}
void FN(fixed16)(uint16_t *p, uint16_t n) {
  asm volatile("movw %1,%%gs:%0" : "=m"(*p) : "r"((uint16_t)0xa55a));
}
void FN(field8)(uint8_t *p, uint8_t n) {
  asm volatile("movb %1,%%gs:%0" : "=m"(p[1]) : "q"(n));
}
void FN(field16)(uint16_t *p, uint16_t n) {
  asm volatile("movw %1,%%gs:%0" : "=m"(p[1]) : "r"(n));
}
uint8_t FN(tied8)(uint8_t *p, uint8_t n) {
  asm volatile("movb %0,%%gs:%1" : "+q"(n), "=m"(*p)); return n;
}
uint16_t FN(tied16)(uint16_t *p, uint16_t n) {
  asm volatile("movw %0,%%gs:%1" : "+r"(n), "=m"(*p)); return n;
}
void FN(plain8)(uint8_t *p, uint8_t n) {
  asm volatile("movb %1,%0" : "=m"(*p) : "q"(n));
}
void FN(plain16)(uint16_t *p, uint16_t n) {
  asm volatile("movw %1,%0" : "=m"(*p) : "r"(n));
}
uint8_t FN(data8)[16] __attribute__((section(".data..percpu")));
uint16_t FN(data16)[8] __attribute__((section(".data..percpu")));
void FN(global8)(uint8_t n) {
  asm volatile("movb %1, %%gs:%0" : "=m"(FN(data8)[5]) : "qi"(n));
}
void FN(global16)(uint16_t n) {
  asm volatile("movw %1, %%gs:%0" : "=m"(FN(data16)[3]) : "ri"(n));
}
'''
HARNESS = r'''
#define _GNU_SOURCE
#include <stdint.h>
#include <stdio.h>
#include <string.h>
#include <unistd.h>
#include <sys/syscall.h>
#include <asm/prctl.h>
#define DECL(n,t) void native_##n(t *,t), lifted_##n(t *,t);
DECL(reg8,uint8_t) DECL(reg16,uint16_t) DECL(imm8,uint8_t) DECL(imm16,uint16_t)
DECL(high8,uint8_t) DECL(high16,uint16_t) DECL(fixed8,uint8_t) DECL(fixed16,uint16_t)
DECL(field8,uint8_t) DECL(field16,uint16_t) DECL(plain8,uint8_t) DECL(plain16,uint16_t)
uint8_t native_tied8(uint8_t *,uint8_t), lifted_tied8(uint8_t *,uint8_t);
uint16_t native_tied16(uint16_t *,uint16_t), lifted_tied16(uint16_t *,uint16_t);
extern uint8_t native_data8[16]; uint8_t lifted_data8[16];
extern uint16_t native_data16[8]; uint16_t lifted_data16[8];
void native_global8(uint8_t),lifted_global8(uint8_t);
void native_global16(uint16_t),lifted_global16(uint16_t);
static uintptr_t gs_base;
void *test_this_cpu_ptr(void *offset) { return (void *)(gs_base+(uintptr_t)offset); }
static uint64_t state=0x29815734afa6291ULL;
static uint64_t random_word(void) { state^=state<<13;state^=state>>7;state^=state<<17;return state; }
#define CHECK(n,t,base) do { \
  memcpy(expected,initial,128);memcpy(actual,initial,128); \
  native_##n((t *)((uintptr_t)(expected+offset)-(base)),(t)value); \
  lifted_##n((t *)((uintptr_t)(actual+offset)-(base)),(t)value); \
  if(memcmp(expected,actual,128)) return 10; \
} while(0)
#define TIED(n,t) do { \
  memcpy(expected,initial,128);memcpy(actual,initial,128); \
  t a=native_##n((t *)((uintptr_t)(expected+offset)-gs_base),(t)value); \
  t b=lifted_##n((t *)((uintptr_t)(actual+offset)-gs_base),(t)value); \
  if(a!=b || b!=(t)value || memcmp(expected,actual,128)) return 11; \
} while(0)
int main(void) {
  unsigned long previous=0;
  if(syscall(SYS_arch_prctl,ARCH_GET_GS,&previous)) return 1;
  _Alignas(64) unsigned char initial[128], expected[128], actual[128];
  for(unsigned i=0;i<100000;++i) {
    if(i%25000==0) {
      gs_base=0x100000+((uintptr_t)random_word() & 0xfffff);
      if(syscall(SYS_arch_prctl,ARCH_SET_GS,gs_base)) return 2;
    }
    for(unsigned j=0;j<128;++j) initial[j]=random_word();
    unsigned offset=8+random_word()%112; // Includes unaligned word stores.
    uint64_t value=random_word();
    CHECK(reg8,uint8_t,gs_base); CHECK(reg16,uint16_t,gs_base);
    CHECK(imm8,uint8_t,gs_base); CHECK(imm16,uint16_t,gs_base);
    CHECK(high8,uint8_t,gs_base); CHECK(high16,uint16_t,gs_base);
    CHECK(fixed8,uint8_t,gs_base); CHECK(fixed16,uint16_t,gs_base);
    CHECK(field8,uint8_t,gs_base); CHECK(field16,uint16_t,gs_base);
    CHECK(plain8,uint8_t,0); CHECK(plain16,uint16_t,0);
    TIED(tied8,uint8_t); TIED(tied16,uint16_t);
  }
  gs_base=0;
  if(syscall(SYS_arch_prctl,ARCH_SET_GS,0)) return 3;
  for(unsigned i=0;i<100000;++i) {
    for(unsigned j=0;j<16;++j) native_data8[j]=lifted_data8[j]=random_word();
    for(unsigned j=0;j<8;++j) native_data16[j]=lifted_data16[j]=random_word();
    uint64_t value=random_word();
    native_global8(value);lifted_global8(value);
    native_global16(value);lifted_global16(value);
    if(memcmp(native_data8,lifted_data8,16) ||
       memcmp(native_data16,lifted_data16,16)) return 12;
  }
  if(syscall(SYS_arch_prctl,ARCH_SET_GS,previous)) return 4;
  puts("1600000 byte/word MOV comparisons pass: qi/register/immediate/tied/field/global/guards");
}
'''


def run(*args, **kwargs):
    subprocess.run(list(map(str, args)), check=True, **kwargs)


def main():
    with tempfile.TemporaryDirectory(prefix='p-narrow-mov-') as directory:
        out = Path(directory)
        supplied = os.environ.get('P_NARROW_MOV_PLUGIN')
        plugin = Path(supplied).resolve() if supplied else out/'pass.so'
        if not supplied:
            flags = subprocess.check_output(['llvm-config','--cxxflags','--ldflags',
                                             '--libs','core','passes','mc','mcparser'],text=True).split()
            run('clang++','-fPIC','-shared',ROOT/'tools/componentizer/plan/x86_ir_pass.cpp',
                '-o',plugin,*flags,'-Wl,-z,defs')
        (out/'source.c').write_text(SOURCE)
        (out/'harness.c').write_text(HARNESS)
        (out/'table.tsv').write_text('')
        for prefix in ('native_', 'lifted_'):
            run('clang', '-O1', '-g', '-fno-pic', '-fno-pie', '-DPREFIX='+prefix,
                '-emit-llvm', '-c', out/'source.c', '-o', out/(prefix+'.bc'))
        machine = os.environ.get('P_NARROW_MOV_MACHINE_PLUGIN')
        pipeline = 'u-machine-imports,p-x86-lower,verify' if machine else 'p-x86-lower,verify'
        run('opt', '-load-pass-plugin='+str(plugin),
            *(['-load-pass-plugin='+str(Path(machine).resolve())] if machine else []),
            '-passes='+pipeline,
            out/'lifted_.bc', '-o', out/'lowered.bc',
            env={**os.environ, 'P_X86_TABLE': str(out/'table.tsv')})
        flags = subprocess.check_output(['llvm-config','--cxxflags','--ldflags',
                                         '--libs','core','irreader','bitwriter'],text=True).split()
        run('clang++', ROOT/'tools/componentizer/plan/test_asm_dynamic_gs.cpp',
            '-o', out/'adapt', *flags)
        run(out/'adapt', out/'lowered.bc', out/'native-lowered.bc', 14, 16)
        for source,target in [('native_.bc','original.o'),('native-lowered.bc','lifted.o')]:
            run('llc','-mtriple=x86_64-pc-linux-gnu','-filetype=obj',out/source,'-o',out/target)
        run('llc','-mtriple=bpf','-mcpu=v3','-filetype=obj',out/'lowered.bc','-o',out/'bpf.o')
        run('clang','-O2','-no-pie',out/'harness.c',out/'original.o',out/'lifted.o','-o',out/'compare')
        run(out/'compare')


if __name__ == '__main__':
    main()
