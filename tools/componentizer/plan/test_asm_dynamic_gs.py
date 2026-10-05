#!/usr/bin/env python3
"""Compare dynamic GS MOV opcodes with native x86; adapt IR through LLVM APIs."""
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
void FN(reg32)(uint32_t *p, uint32_t n) {
  asm volatile("movl %1,%%gs:%0" : "=m"(*p) : "ri"(n));
}
void FN(reg64)(uint64_t *p, uint64_t n) {
  asm volatile("movq %1,%%gs:%0" : "=m"(*p) : "r"(n));
}
void FN(imm32)(uint32_t *p, uint32_t n) {
  asm volatile("movl %1,%%gs:%0" : "=m"(*p) : "i"(-1));
}
void FN(imm64)(uint64_t *p, uint64_t n) {
  asm volatile("movq %1,%%gs:%0" : "=m"(*p) : "i"(-42LL));
}
void FN(field32)(uint32_t *p, uint32_t n) {
  asm volatile("movl %1,%%gs:%0" : "=m"(p[1]) : "r"(n));
}
uint32_t FN(tied32)(uint32_t *p, uint32_t n) {
  asm volatile("movl %0,%%gs:%1" : "+r"(n), "=m"(*p));
  return n;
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
DECL(reg32,uint32_t) DECL(reg64,uint64_t) DECL(imm32,uint32_t)
DECL(imm64,uint64_t) DECL(field32,uint32_t)
uint32_t native_tied32(uint32_t *,uint32_t), lifted_tied32(uint32_t *,uint32_t);
static uintptr_t gs_base;
void *test_this_cpu_ptr(void *offset) { return (void *)(gs_base+(uintptr_t)offset); }
static uint64_t state=0x29815734afa6291ULL;
static uint64_t random_word(void) { state^=state<<13;state^=state>>7;state^=state<<17;return state; }
#define CHECK(n,t) do { \
  memcpy(expected,initial,sizeof(initial));memcpy(actual,initial,sizeof(initial)); \
  native_##n((t *)((uintptr_t)(expected+offset)-gs_base),(t)value); \
  lifted_##n((t *)((uintptr_t)(actual+offset)-gs_base),(t)value); \
  if(memcmp(expected,actual,sizeof(actual))) return 10; \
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
    unsigned offset=8+(random_word()%13)*8;
    uint64_t value=random_word();
    CHECK(reg32,uint32_t); CHECK(reg64,uint64_t); CHECK(imm32,uint32_t);
    CHECK(imm64,uint64_t); CHECK(field32,uint32_t);
    memcpy(expected,initial,128);memcpy(actual,initial,128);
    uint32_t a=native_tied32((uint32_t *)((uintptr_t)(expected+offset)-gs_base),value);
    uint32_t b=lifted_tied32((uint32_t *)((uintptr_t)(actual+offset)-gs_base),value);
    if(a!=b || b!=(uint32_t)value || memcmp(expected,actual,128)) return 11;
  }
  if(syscall(SYS_arch_prctl,ARCH_SET_GS,previous)) return 3;
  puts("600000 dynamic GS MOV comparisons pass: register/immediate/tied/field/guards");
}
'''


def run(*args, **kwargs):
    subprocess.run(list(map(str, args)), check=True, **kwargs)


def main():
    with tempfile.TemporaryDirectory(prefix='p-dynamic-gs-') as directory:
        out = Path(directory)
        supplied = os.environ.get('P_DYNAMIC_GS_PLUGIN')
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
        run('opt', '-load-pass-plugin='+str(plugin), '-passes=p-x86-lower,verify',
            out/'lifted_.bc', '-o', out/'lowered.bc',
            env={**os.environ, 'P_X86_TABLE': str(out/'table.tsv')})
        flags = subprocess.check_output(['llvm-config','--cxxflags','--ldflags',
                                         '--libs','core','irreader','bitwriter'],text=True).split()
        run('clang++', ROOT/'tools/componentizer/plan/test_asm_dynamic_gs.cpp',
            '-o', out/'adapt', *flags)
        run(out/'adapt', out/'lowered.bc', out/'native-lowered.bc')
        for source,target in [('native_.bc','original.o'),('native-lowered.bc','lifted.o')]:
            run('llc','-mtriple=x86_64-pc-linux-gnu','-filetype=obj',out/source,'-o',out/target)
        run('llc','-mtriple=bpf','-mcpu=v3','-filetype=obj',out/'lowered.bc','-o',out/'bpf.o')
        run('clang','-O2','-no-pie',out/'harness.c',out/'original.o',out/'lifted.o','-o',out/'compare')
        run(out/'compare')


if __name__ == '__main__':
    main()
