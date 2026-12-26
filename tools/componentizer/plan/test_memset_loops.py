#!/usr/bin/env python3
"""Compare native memset with the C++ LLVM loop lowering, including guards."""
import os
from pathlib import Path
import subprocess
import tempfile

from tools import toolchain

SOURCE = r'''
#include <stddef.h>
#define JOIN_(a,b) a##b
#define JOIN(a,b) JOIN_(a,b)
#define NAME(n) JOIN(PREFIX,n)
void NAME(dynamic)(unsigned char *d, int value, unsigned n) {
    __builtin_memset(d, value, n);
}
void NAME(bounded)(unsigned char *d, int value, unsigned n) {
    __builtin_memset(d, value, n & 2047);
}
void NAME(large)(unsigned char *d, int value, unsigned n) {
    d = __builtin_assume_aligned(d, 64);
    __builtin_memset(d, value, 1216);
}
void NAME(short_fill)(unsigned char *d, int value, unsigned n) {
    __builtin_memset(d, value, 64);
}
void NAME(tail)(unsigned char *d, int value, unsigned n) {
    __builtin_memset(d, value, 1043);
}
void NAME(zero)(unsigned char *d, int value, unsigned n) {
    __builtin_memset(d, 0, n);
}
void NAME(page)(unsigned char *d, int value, unsigned n) {
    __builtin_memset(d, 0, 4096);
}
void NAME(page_value)(unsigned char *d, int value, unsigned n) {
    __builtin_memset(d, value, 4096 + 8);
}
#define LOCAL_FILL(name, offset) \
void NAME(name)(unsigned char *d, int value, unsigned n) { \
    _Alignas(8) unsigned char local[32]; \
    __builtin_memcpy(local, d, sizeof(local)); \
    __builtin_memset(local + offset, value, n & 31); \
    __builtin_memcpy(d, local, sizeof(local)); \
}
LOCAL_FILL(aligned, 0)
LOCAL_FILL(odd, 1)
void NAME(suffix)(unsigned char *d, int value, unsigned n) {
    _Alignas(16) unsigned char local[16];
    __builtin_memcpy(local, d, 16);
    unsigned at = n & 7;
    __builtin_memset(local + at, 0, 16 - at);
    __builtin_memcpy(d, local, 16);
}
void NAME(page_tail)(unsigned char *d, int value, unsigned n) {
    __builtin_memset(d, value, 4096 + 5);
}
'''
HARNESS = r'''
#include <stdint.h>
#include <stdio.h>
#include <string.h>
typedef void (*fill_fn)(unsigned char *, int, unsigned);
#define DECL(n) void original_##n(unsigned char *,int,unsigned); \
                void lifted_##n(unsigned char *,int,unsigned);
DECL(dynamic) DECL(bounded) DECL(large) DECL(short_fill) DECL(tail) DECL(zero) DECL(page) DECL(page_value) DECL(page_tail)
DECL(aligned) DECL(odd) DECL(suffix)
static uint64_t state = 0x392cdf136807ULL;
static uint64_t random_word(void) { state^=state<<13;state^=state>>7;state^=state<<17;return state; }
int main(void) {
    fill_fn original[]={original_dynamic,original_bounded,original_large,original_short_fill,original_tail,original_zero,original_page,original_page_value,original_page_tail,original_aligned,original_odd,original_suffix};
    fill_fn lifted[]={lifted_dynamic,lifted_bounded,lifted_large,lifted_short_fill,lifted_tail,lifted_zero,lifted_page,lifted_page_value,lifted_page_tail,lifted_aligned,lifted_odd,lifted_suffix};
    static const unsigned edges[]={0,1,7,8,127,128,129,1023,1024,1043,1216,2047,4095,4096,4097,4200};
    _Alignas(64) unsigned char initial[4352], expected[4352], actual[4352];
    for(unsigned i=0;i<10000;++i) {
        for(unsigned j=0;j<sizeof(initial);++j) initial[j]=random_word();
        unsigned n=i<sizeof(edges)/sizeof(edges[0])?edges[i]:(unsigned)random_word()%4200;
        int value=(int)random_word();
        for(unsigned f=0;f<sizeof(original)/sizeof(original[0]);++f) {
            memcpy(expected,initial,sizeof(initial));memcpy(actual,initial,sizeof(initial));
            unsigned shift=(unsigned)(i%8);original[f](expected+64+shift,value,n);lifted[f](actual+64+shift,value,n);
            if(memcmp(expected,actual,sizeof(actual))) {
                fprintf(stderr,"fill mismatch fixture=%u case=%u length=%u value=%d\n",f,i,n,value);return 1;
            }
        }
    }
    puts("110000 native memset comparisons passed");
}
'''



def main():
    plugin = toolchain.path('test-plan-x86_ir_pass-plugin')
    with tempfile.TemporaryDirectory(prefix='p-memset-loops-') as directory:
        out = Path(directory)
        (out / 'source.c').write_text(SOURCE)
        (out / 'harness.c').write_text(HARNESS)
        (out / 'table.tsv').write_text('')
        for prefix in ('original_', 'lifted_'):
            subprocess.run(list(map(str, ('clang', '-O1', '-g', '-fno-builtin', '-fno-vectorize', '-fno-slp-vectorize', '-DPREFIX=' + prefix, '-emit-llvm', '-c', out / 'source.c', '-o', out / (prefix + '.bc')))), check=True)
        subprocess.run(list(map(str, ('opt', '-load-pass-plugin=' + str(plugin), '-passes=p-x86-lower,verify', out / 'lifted_.bc', '-o', out / 'lowered.bc'))), check=True, env={**os.environ, 'P_X86_TABLE': str(out / 'table.tsv')})
        # The two lowerings of a memset: the x86 plugin's, and the optimizer's own expansion of the
        # memsets that remain after it (eight-byte words, then bytes), here run on the source IR.
        subprocess.run(list(map(str, ('opt', '-load-pass-plugin=' + str(toolchain.path('memory.so')), '-passes=ebpfos-memory-loops,verify', out / 'lifted_.bc', '-o', out / 'looped.bc'))), check=True)
        ir = subprocess.check_output(['llvm-dis', out / 'looped.bc', '-o', '-'], text=True)
        aligned = ir.split('@lifted_aligned(', 1)[1].split('\n}', 1)[0]
        odd = ir.split('@lifted_odd(', 1)[1].split('\n}', 1)[0]
        assert 'store i64 ' in aligned
        assert 'store i8 ' in odd and 'store i64 ' not in odd
        suffix = ir.split('@lifted_suffix(', 1)[1].split('\n}', 1)[0]
        assert 'store i64 ' not in suffix
        assert 'store i8 ' in suffix
        subprocess.run(list(map(str, ('llc', '-mtriple=x86_64-pc-linux-gnu', '-filetype=obj', out / 'original_.bc', '-o', out / 'original.o'))), check=True)
        for source in ('lowered.bc', 'looped.bc'):
            subprocess.run(list(map(str, ('llc', '-mtriple=x86_64-pc-linux-gnu', '-filetype=obj', out / source, '-o', out / 'lifted.o'))), check=True)
            subprocess.run(list(map(str, ('llc', '-mtriple=bpf', '-mcpu=v3', '-filetype=obj', out / source, '-o', out / 'bpf.o'))), check=True)
            subprocess.run(list(map(str, ('clang', '-O2', out / 'harness.c', out / 'original.o', out / 'lifted.o', '-o', out / 'compare'))), check=True)
            subprocess.run(list(map(str, (out / 'compare',))), check=True)


if __name__ == '__main__':
    main()

